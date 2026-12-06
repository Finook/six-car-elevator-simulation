"""Forecast completion times from the current visible reservations."""

from dataclasses import dataclass, field

from .model import CarView, Phase, Request, Snapshot, Stop


@dataclass
class ServiceTimes:
    boarded: dict[int, float] = field(default_factory=dict)
    alighted: dict[int, float] = field(default_factory=dict)


class RoutePredictor:
    def __init__(self, snapshot: Snapshot):
        self.now = snapshot.now
        self.settings = snapshot.settings
        self.order = {r.id: (r.arrival, r.id) for r in snapshot.requests}

    def _transfers(self, times, stop, start, earliest_close, phase, remaining):
        """Advance from the first outstanding transfer to door closure."""
        cfg = self.settings
        time = start
        for index, pid in enumerate(sorted(stop.dropoffs)):
            time += remaining if phase == Phase.ALIGHTING and index == 0 else cfg.transfer
            times.alighted[pid] = time
        for index, pid in enumerate(sorted(stop.pickups, key=self.order.__getitem__)):
            time += remaining if phase == Phase.BOARDING and index == 0 else cfg.transfer
            times.boarded[pid] = time
        return max(time, earliest_close) + cfg.closing

    def predict(self, car: CarView, route: tuple[Stop, ...]) -> ServiceTimes:
        times = ServiceTimes()
        time, floor = self.now, car.position
        cfg = self.settings
        for index, stop in enumerate(route):
            phase = car.phase if index == 0 else Phase.IDLE
            if phase in (Phase.IDLE, Phase.MOVING):
                time += car.remaining if phase == Phase.MOVING else cfg.travel_time(floor, stop.floor)
                floor = stop.floor
                if not stop.pickups and not stop.dropoffs:
                    continue  # Finish committed motion without opening the doors.
                time += cfg.opening
                earliest_close = time + cfg.dwell
            elif phase == Phase.OPENING:
                time += car.remaining
                earliest_close = time + cfg.dwell
            elif phase == Phase.CLOSING:
                time += car.remaining
                continue
            else:
                earliest_close = time + car.dwell_remaining
                if phase == Phase.EXITING:
                    time += car.remaining
            time = self._transfers(times, stop, time, earliest_close, phase, car.remaining)
        return times


def service_cost(request: Request, car: CarView, original: ServiceTimes,
                 proposed: ServiceTimes, ride_weight: float) -> float:
    """Equation (3-2), measured at successful transfer completions."""
    pickup = proposed.boarded[request.id]
    wait = pickup - request.arrival
    ride = proposed.alighted[request.id] - pickup
    pickup_delay = sum(max(0.0, proposed.boarded[i] - t) for i, t in original.boarded.items())
    alight_delay = sum(max(0.0, proposed.alighted[i] - original.alighted[i]) for i in car.onboard)
    return wait + pickup_delay + ride_weight * (ride + alight_delay)
