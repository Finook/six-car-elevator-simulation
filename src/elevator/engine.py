"""Shared-clock physical service, recovery and dispatch."""

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from enum import IntEnum
from heapq import heappop, heappush
from itertools import count
from math import fsum, isfinite

from .model import (LUNCH_SWITCH, Assignment, AssignmentDispatcher, CarView, Event, Passenger,
                    Period, Phase, Request, Settings, Snapshot, State, Stop)
from .routes import feasible_route


class Priority(IntEnum):
    PHYSICAL = 0
    ARRIVAL = 1
    DEADLINE = 2
    CLOCK = 3


@dataclass
class _Journey:
    passenger: Passenger
    state: State = State.WAITING
    car_id: int | None = None
    boarded: float | None = None
    completed: float | None = None
    recovery: bool = False

    def view(self):
        p = self.passenger
        return Request(p.id, p.arrival, p.origin, p.destination, self.state, self.car_id, self.recovery)


@dataclass
class _Car:
    id: int
    floor: int = 1
    phase: Phase = Phase.IDLE
    since: float = 0.0
    due: float = 0.0
    earliest_close: float = 0.0
    route: tuple[Stop, ...] = ()
    onboard: list[int] = field(default_factory=list)
    load: float = 0.0
    trial_kg: float | None = None
    locked: bool = False
    transfer_id: int | None = None
    exclusive: int | None = None


class Engine:
    def __init__(self, passengers: Iterable[Passenger], dispatcher: AssignmentDispatcher,
                 settings: Settings = Settings()):
        self.settings = settings
        self._dispatcher = dispatcher
        self._choose_standby = getattr(dispatcher, "choose_standby", None)
        self.now = 0.0
        self.events: list[Event] = []
        self._calendar = []
        self._sequence = count()
        self._inputs = {}
        self._active: dict[int, _Journey] = {}
        self._completed: dict[int, _Journey] = {}
        self._cars = [_Car(i + 1) for i in range(settings.cars)]
        if self._choose_standby is not None:
            self._schedule(0.0, Priority.CLOCK, 0)
            if settings.period == Period.LUNCH:
                self._schedule(LUNCH_SWITCH, Priority.CLOCK, 0)
        for p in passengers:
            if type(p.id) is not int or p.id in self._inputs:
                raise ValueError(f"invalid or duplicate passenger ID: {p.id}")
            if not isfinite(p.arrival) or p.arrival < 0:
                raise ValueError(f"invalid arrival for passenger {p.id}")
            if not settings.serves(p.origin) or not settings.serves(p.destination) or p.origin == p.destination:
                raise ValueError(f"invalid journey floors for passenger {p.id}")
            if not isfinite(p.mass) or not 0 < p.mass <= settings.max_kg:
                raise ValueError(f"passenger {p.id} must fit an empty car")
            self._inputs[p.id] = p
            self._schedule(p.arrival, Priority.ARRIVAL, p.id)

    def _schedule(self, time, priority, actor):
        heappush(self._calendar, (time, priority, actor, next(self._sequence)))

    def _log(self, kind, car=None, passenger=None):
        load = None
        if car is not None:
            load = car.trial_kg if car.trial_kg is not None else car.load
        target = car.route[0].floor if kind in ("departed", "standby_selected") else None
        self.events.append(Event(self.now, kind, car.id if car else None,
                                 car.floor if car else None, passenger, load, target))

    def _view(self, car):
        position = float(car.floor)
        direction = 0
        if car.phase == Phase.MOVING:
            target = car.route[0].floor
            direction = 1 if target > car.floor else -1
            position = self.settings.position(car.floor, target, self.now - car.since)
        return CarView(car.id, position, direction, car.phase, max(0.0, car.due - self.now),
                       car.route, tuple(car.onboard), car.load, car.locked,
                       max(0.0, car.earliest_close - self.now), car.exclusive)

    def snapshot(self):
        return Snapshot(self.now, self.settings, tuple(self._view(c) for c in self._cars),
                        tuple(j.view() for j in self._active.values()))

    def timestamps(self, passenger_id):
        journey = self._active.get(passenger_id) or self._completed[passenger_id]
        return journey.passenger.arrival, journey.boarded, journey.completed

    def counts(self):
        """Registered passengers in waiting, onboard and completed order."""
        onboard = sum(len(car.onboard) for car in self._cars)
        return len(self._active) - onboard, onboard, len(self._completed)

    def next_time(self):
        """Return the next effective timestamp, or None when the calendar is empty."""
        # A served passenger's old deadline must not wake an idle simulation.
        while self._calendar:
            time, priority, actor, _ = self._calendar[0]
            if priority != Priority.DEADLINE:
                return time
            journey = self._active.get(actor)
            if journey and journey.state == State.WAITING and not journey.recovery:
                return time
            heappop(self._calendar)
        return None

    def step(self):
        """Process one timestamp atomically, including one dispatch round."""
        time = self.next_time()
        if time is None:
            return False
        self.now = time
        while self._calendar and self._calendar[0][0] == self.now:
            _, priority, actor, _ = heappop(self._calendar)
            if priority == Priority.PHYSICAL:
                self._finish(self._cars[actor - 1])
            elif priority == Priority.ARRIVAL:
                self._active[actor] = _Journey(self._inputs[actor])
                self._log("registered", passenger=actor)
                self._schedule(self.now + self.settings.recovery_wait, Priority.DEADLINE, actor)
            elif priority == Priority.DEADLINE:
                if actor in self._active and self._active[actor].state == State.WAITING:
                    self._qualify(actor)
            elif self.now == LUNCH_SWITCH:
                self._log("lunch_switch")
        self._dispatch()
        for car in self._cars:
            if car.phase == Phase.IDLE and car.route:
                self._start_stop(car)
        return True

    def run(self, until=None):
        """Process all scheduled events up to and including an optional horizon."""
        if until is not None and (not isfinite(until) or until < self.now):
            raise ValueError("until must be finite and at or after the current time")
        while (time := self.next_time()) is not None and (until is None or time <= until):
            self.step()
        if until is not None:
            self.now = until

    def _dispatch(self):
        self._recover()
        for car in self._cars:
            if car.phase == Phase.READY:
                self._board_or_dwell(car)
        for journey in self._active.values():
            if journey.state != State.WAITING or journey.car_id is not None or journey.recovery:
                continue
            request = journey.view()
            proposal = self._dispatcher.choose_assignment(self.snapshot(), request)
            if (proposal is None or type(proposal.car_id) is not int
                    or not 1 <= proposal.car_id <= len(self._cars)):
                continue
            car = self._cars[proposal.car_id - 1]
            route = feasible_route(self._view(car), request, proposal, self.settings)
            if route is not None:
                car.route = route
                journey.car_id = car.id
                self._log("assigned", car, request.id)
        self._standby()

    def _standby(self):
        if self._choose_standby is None:
            return
        idle = [car for car in self._cars if car.phase == Phase.IDLE and not car.route
                and not car.onboard and car.exclusive is None]
        if not idle:
            return
        snapshot = self.snapshot()
        for car in idle:
            target = self._choose_standby(snapshot, snapshot.cars[car.id - 1])
            if self.settings.serves(target) and target != car.floor:
                car.route = (Stop(target),)
                self._log("standby_selected", car)

    def _qualify(self, pid):
        journey = self._active[pid]
        if not journey.recovery:
            journey.recovery = True
            self._log("recovery_eligible", passenger=pid)

    def _release(self, car, ids):
        """Remove both halves of each unused reservation, retaining the active stop."""
        if not ids:
            return
        retained = []
        for index, stop in enumerate(car.route):
            pickups = tuple(i for i in stop.pickups if i not in ids)
            dropoffs = tuple(i for i in stop.dropoffs if i not in ids)
            if pickups or dropoffs or (index == 0 and car.phase != Phase.IDLE):
                retained.append(Stop(stop.floor, pickups, dropoffs))
        car.route = tuple(retained)
        for pid in sorted(ids):
            self._active[pid].car_id = None
            if car.exclusive == pid:
                car.exclusive = None
            self._log("released", car, pid)

    def _recover(self):
        protected = {pid for car in self._cars for pid in (car.transfer_id, car.exclusive)
                     if pid is not None}
        # Registration order is chronological, then numeric ID for simultaneous arrivals.
        waiting = [j for j in self._active.values()
                   if j.state == State.WAITING and j.recovery and j.passenger.id not in protected]
        available = [c for c in self._cars if not c.onboard and c.exclusive is None
                     and c.phase not in (Phase.BOARDING, Phase.EXITING)]
        for journey, car in zip(waiting, available):
            pid = journey.passenger.id
            reservations = {i for stop in car.route for i in stop.pickups}
            if car.locked and pid in car.route[0].pickups:
                # Promotion preserves a place on the already locked list.
                self._release(car, reservations - {pid})
            else:
                if journey.car_id is not None and journey.car_id != car.id:
                    self._release(self._cars[journey.car_id - 1], {pid})
                self._release(car, reservations)
                self._reserve_empty_car(car, journey)
            car.exclusive, journey.car_id = pid, car.id
            self._log("recovery_assigned", car, pid)

    def _reserve_empty_car(self, car, journey):
        # After release only an active physical target can remain in the route.
        pickup = len(car.route)
        if car.route and not car.locked and car.route[0].floor == journey.passenger.origin:
            pickup = 0
        proposal = Assignment(car.id, pickup, pickup + 1)
        route = feasible_route(self._view(car), journey.view(), proposal, self.settings)
        if route is None:
            raise RuntimeError("exclusive empty-car reservation failed")
        car.route = route

    def _begin(self, car, phase, duration, event, passenger=None):
        car.phase = phase
        car.since = self.now
        car.due = self.now + duration
        car.transfer_id = passenger
        self._log(event, car, passenger)
        self._schedule(car.due, Priority.PHYSICAL, car.id)

    def _start_stop(self, car):
        target = car.route[0].floor
        if target != car.floor:
            self._begin(car, Phase.MOVING, self.settings.travel_time(car.floor, target), "departed")
        else:
            self._begin(car, Phase.OPENING, self.settings.opening, "opening")

    def _finish(self, car):
        match car.phase:
            case Phase.MOVING:
                car.floor = car.route[0].floor
                self._log("arrived", car)
                if car.route[0].pickups or car.route[0].dropoffs:
                    self._begin(car, Phase.OPENING, self.settings.opening, "opening")
                else:
                    car.route = car.route[1:]
                    car.phase = Phase.IDLE
            case Phase.OPENING:
                self._log("opened", car)
                car.earliest_close = self.now + self.settings.dwell
                self._alight_or_lock(car)
            case Phase.ALIGHTING:
                pid = car.transfer_id
                journey = self._active.pop(pid)
                self._completed[pid] = journey
                car.onboard.remove(pid)
                self._weigh(car)
                journey.state, journey.completed = State.COMPLETED, self.now
                head = car.route[0]
                car.route = (replace(head, dropoffs=tuple(i for i in head.dropoffs if i != pid)), *car.route[1:])
                self._log("completed", car, pid)
                self._alight_or_lock(car)
            case Phase.BOARDING:
                self._finish_boarding(car)
            case Phase.EXITING:
                car.trial_kg = None
                self._log("rejected_exit_complete", car, car.transfer_id)
                car.phase, car.transfer_id = Phase.READY, None
            case Phase.DWELL:
                self._begin(car, Phase.CLOSING, self.settings.closing, "closing")
            case Phase.CLOSING:
                self._log("closed", car)
                car.route = car.route[1:]
                car.phase, car.locked = Phase.IDLE, False

    def _weigh(self, car):
        car.load = fsum(self._inputs[i].mass for i in car.onboard)

    def _finish_boarding(self, car):
        pid = car.transfer_id
        trial_kg = fsum(self._inputs[i].mass for i in (*car.onboard, pid))
        head = car.route[0]
        if trial_kg > self.settings.max_kg or len(car.onboard) >= self.settings.max_people:
            car.trial_kg = trial_kg
            self._log("rejected", car, pid)
            self._qualify(pid)
            self._release(car, set(head.pickups))
            self._begin(car, Phase.EXITING, self.settings.transfer, "rejected_exiting", pid)
            return
        car.onboard.append(pid)
        car.load = trial_kg
        journey = self._active[pid]
        journey.state, journey.boarded, journey.recovery = State.ONBOARD, self.now, False
        if car.exclusive == pid:
            car.exclusive = None
        car.route = (replace(head, pickups=head.pickups[1:]), *car.route[1:])
        self._log("boarded", car, pid)
        car.phase, car.transfer_id = Phase.READY, None

    def _alight_or_lock(self, car):
        head = car.route[0]
        if head.dropoffs:
            self._begin(car, Phase.ALIGHTING, self.settings.transfer, "alighting", min(head.dropoffs))
            return
        car.locked = True
        ordered = sorted(head.pickups, key=lambda i: (self._inputs[i].arrival, i))
        car.route = (replace(head, pickups=tuple(ordered)), *car.route[1:])
        self._log("boarding_list_locked", car)
        # D3 closes the list now. D2 can release reservations before a new transfer starts.
        car.phase, car.transfer_id = Phase.READY, None

    def _board_or_dwell(self, car):
        head = car.route[0]
        if head.pickups:
            self._begin(car, Phase.BOARDING, self.settings.transfer, "boarding", head.pickups[0])
        elif car.earliest_close > self.now:
            self._begin(car, Phase.DWELL, car.earliest_close - self.now, "dwelling")
        else:
            self._begin(car, Phase.CLOSING, self.settings.closing, "closing")
