"""Forecast completion times from the current visible reservations."""

from dataclasses import dataclass, field

from .clock import seconds, ticks
from .model import CarView, Phase, Request, Snapshot, Stop


@dataclass
class ServiceTimes:
    boarded: dict[int, float] = field(default_factory=dict)
    alighted: dict[int, float] = field(default_factory=dict)


class RoutePredictor:
    def __init__(self, snapshot: Snapshot):
        self.start_tick = ticks(snapshot.now)
        self.settings = snapshot.settings
        self.opening = ticks(self.settings.opening)
        self.dwell = ticks(self.settings.dwell)
        self.closing = ticks(self.settings.closing)
        self.transfer = ticks(self.settings.transfer)
        self.order = {r.id: (r.arrival, r.id) for r in snapshot.requests}

    def _transfers(self, times, stop, start, earliest_close, phase, remaining):
        """Advance in ticks, publishing transfer completions in seconds."""
        tick = start
        for index, pid in enumerate(sorted(stop.dropoffs)):
            tick += remaining if phase == Phase.ALIGHTING and index == 0 else self.transfer
            times.alighted[pid] = seconds(tick)
        for index, pid in enumerate(sorted(stop.pickups, key=self.order.__getitem__)):
            tick += remaining if phase == Phase.BOARDING and index == 0 else self.transfer
            times.boarded[pid] = seconds(tick)
        return max(tick, earliest_close) + self.closing

    def predict(self, car: CarView, route: tuple[Stop, ...]) -> ServiceTimes:
        times = ServiceTimes()
        tick, floor = self.start_tick, car.position
        remaining = ticks(car.remaining)
        for index, stop in enumerate(route):
            phase = car.phase if index == 0 else Phase.IDLE
            if phase in (Phase.IDLE, Phase.MOVING):
                tick += remaining if phase == Phase.MOVING else self.settings.travel_ticks(floor, stop.floor)
                floor = stop.floor
                if not stop.pickups and not stop.dropoffs:
                    continue  # Finish committed motion without opening the doors.
                tick += self.opening
                earliest_close = tick + self.dwell
            elif phase == Phase.OPENING:
                tick += remaining
                earliest_close = tick + self.dwell
            elif phase == Phase.CLOSING:
                tick += remaining
                continue
            else:
                earliest_close = tick + ticks(car.dwell_remaining)
                if phase == Phase.EXITING:
                    tick += remaining
            tick = self._transfers(times, stop, tick, earliest_close, phase, remaining)
        return times


def service_cost(request: Request, car: CarView, original: ServiceTimes,
                 proposed: ServiceTimes, ride_weight: float) -> float:
    """Equation (3-2), measured at successful transfer completions."""
    pickup = ticks(proposed.boarded[request.id])
    wait = pickup - ticks(request.arrival)
    ride = ticks(proposed.alighted[request.id]) - pickup
    pickup_delay = sum(max(0, ticks(proposed.boarded[i]) - ticks(t)) for i, t in original.boarded.items())
    alight_delay = sum(max(0, ticks(proposed.alighted[i]) - ticks(original.alighted[i])) for i in car.onboard)
    return seconds(wait + pickup_delay) + ride_weight * seconds(ride + alight_delay)
