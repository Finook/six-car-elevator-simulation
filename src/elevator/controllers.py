"""Nearest-car, fixed service-cost and time-adaptive dispatch policies."""

from dataclasses import dataclass

from .model import LUNCH_SWITCH, Assignment, CarView, Period, Phase, Request, Settings, Snapshot, State
from .prediction import RoutePredictor, service_cost
from .routes import feasible_route


@dataclass(frozen=True, slots=True)
class Insertion:
    assignment: Assignment
    cost: float
    pickup_time: float


def best_insertion(car: CarView, request: Request, predictor: RoutePredictor) -> Insertion | None:
    """Find the minimum-cost feasible insertion for this car."""
    if car.exclusive is not None:
        return None
    cfg = predictor.settings
    original = predictor.predict(car, car.route)
    best = None
    best_key = None
    for pickup in range(len(car.route) + 1):
        merge = pickup < len(car.route) and car.route[pickup].floor == request.origin
        length = len(car.route) + (0 if merge else 1)
        for dropoff in range(pickup + 1, length + 1):
            assignment = Assignment(car.id, pickup, dropoff)
            route = feasible_route(car, request, assignment, cfg)
            if route is None:
                continue
            times = predictor.predict(car, route)
            cost = service_cost(request, car, original, times, cfg.ride_weight)
            key = (cost, times.boarded[request.id], pickup, dropoff)
            if best_key is None or key < best_key:
                best_key = key
                best = Insertion(assignment, cost, times.boarded[request.id])
    return best


class FixedServiceCost:
    def _rank(self, snapshot, request, car, insertion):
        return insertion.cost, car.id

    def choose_assignment(self, snapshot: Snapshot, request: Request) -> Assignment | None:
        if request.state != State.WAITING or request.car_id is not None or request.recovery:
            return None
        predictor = RoutePredictor(snapshot)
        best_key, best = None, None
        for car in snapshot.cars:
            insertion = best_insertion(car, request, predictor)
            if insertion is None:
                continue
            key = self._rank(snapshot, request, car, insertion)
            if best_key is None or key < best_key:
                best_key, best = key, insertion.assignment
        return best

    def choose_standby(self, snapshot: Snapshot, car: CarView) -> int | None:
        return None


class NearestCar(FixedServiceCost):
    def _rank(self, snapshot, request, car, insertion):
        return abs(car.position - request.origin), insertion.pickup_time, car.id


def sector(settings: Settings, car_id: int) -> tuple[int, int]:
    """Inclusive reference floors from proposal section 3.3.5."""
    if settings.floors != 19 or settings.cars > 18:
        raise ValueError("reference sectors require 19 floors and at most 18 cars")
    return 2 + 18 * (car_id - 1) // settings.cars, 1 + 18 * car_id // settings.cars


class TimeAdaptive(FixedServiceCost):
    def _rank(self, snapshot, request, car, insertion):
        cfg = snapshot.settings
        lower, upper = sector(cfg, car.id)
        penalty = 0.0
        if cfg.period == Period.MORNING and request.origin == 1:
            if not lower <= request.destination <= upper:
                penalty = cfg.sector_penalty
        elif cfg.period == Period.EVENING and request.destination == 1:
            if not lower <= request.origin <= upper:
                penalty = cfg.sector_penalty
        return insertion.cost + penalty, car.id

    def choose_standby(self, snapshot: Snapshot, car: CarView) -> int | None:
        if car.phase != Phase.IDLE or car.route or car.onboard or car.exclusive is not None:
            return None
        cfg = snapshot.settings
        lower, upper = sector(cfg, car.id)
        distributed = cfg.period == Period.EVENING or (cfg.period == Period.LUNCH and snapshot.now < LUNCH_SWITCH)
        target = (lower + upper) // 2 if distributed else 1
        return target if target != car.position else None
