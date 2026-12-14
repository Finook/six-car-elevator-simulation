"""Project an ordered event stream onto a movable presentation clock."""

from collections import Counter
from dataclasses import dataclass

from .clock import elapsed, on_clock
from .model import Phase


PHASE_EVENTS = {
    "opening": Phase.OPENING, "opened": Phase.READY, "alighting": Phase.ALIGHTING,
    "boarding_list_locked": Phase.READY, "boarding": Phase.BOARDING,
    "rejected_exiting": Phase.EXITING, "dwelling": Phase.DWELL,
    "closing": Phase.CLOSING, "closed": Phase.IDLE,
}


@dataclass
class DisplayCar:
    floor: int = 1
    phase: Phase = Phase.IDLE
    target: int | None = None
    departed_s: float = 0
    onboard: int = 0
    load_kg: float = 0

    def position(self, settings, at):
        if self.target is None:
            return float(self.floor)
        return settings.position(self.floor, self.target, elapsed(at, self.departed_s))


class Replay:
    def __init__(self, run):
        self.run = run
        self.settings = run.service_state.settings
        self.people = {j.id: j for j in run.journeys}
        self.reset()
        self.seek(0)

    def reset(self):
        self.now = 0.0
        self.cursor = 0
        self.cars = [DisplayCar() for _ in range(self.settings.cars)]
        self.queues = Counter()
        self.completed = 0

    def seek(self, at):
        at = on_clock(min(max(0.0, at), self.run.trace_end_s))
        if at < self.now:
            self.reset()
        events = self.run.events
        while self.cursor < len(events) and events[self.cursor].time <= at:
            self.apply(events[self.cursor])
            self.cursor += 1
        self.now = at

    def apply(self, event):
        if event.kind == "registered":
            self.queues[self.people[event.passenger_id].origin] += 1
        if event.car_id is None:
            return
        car = self.cars[event.car_id - 1]
        car.load_kg = event.load_kg
        if event.kind == "departed":
            car.phase, car.target, car.departed_s = Phase.MOVING, event.target_floor, event.time
        elif event.kind == "arrived":
            car.floor, car.phase, car.target = event.floor, Phase.IDLE, None
        elif event.kind == "boarded":
            car.onboard += 1
            self.queues[self.people[event.passenger_id].origin] -= 1
        elif event.kind == "completed":
            car.onboard -= 1
            self.completed += 1
        elif event.kind in PHASE_EVENTS:
            car.phase = PHASE_EVENTS[event.kind]
