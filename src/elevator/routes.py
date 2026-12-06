"""Insert a registered journey without reordering existing stops."""

from dataclasses import dataclass, replace

from .model import Assignment, CarView, Phase, Request, Settings, State, Stop


@dataclass(frozen=True, slots=True)
class ProjectedLoad:
    count: int
    kg: float


def project_loads(car: CarView, route: tuple[Stop, ...], settings: Settings) -> tuple[ProjectedLoad, ...]:
    """Forecast the departing load at each stop using only the visible ledger."""
    count, kg = len(car.onboard), car.load_kg
    loads = []
    for stop in route:
        count -= len(stop.dropoffs)
        kg = max(0.0, kg - settings.estimate_kg * len(stop.dropoffs)) if count else 0.0
        count += len(stop.pickups)
        kg += settings.estimate_kg * len(stop.pickups)
        loads.append(ProjectedLoad(count, kg))
    return tuple(loads)


def feasible_route(car: CarView, request: Request, proposal: Assignment,
                   settings: Settings) -> tuple[Stop, ...] | None:
    """Merge at an equal floor, otherwise insert before the specified index.

    Pickup indexes the old route. Dropoff indexes the route after pickup.
    An index equal to the route length appends a visit.
    """
    if (request.state != State.WAITING or request.car_id is not None or
            car.id != proposal.car_id or car.exclusive is not None):
        return None
    stops = list(car.route)
    pickup, dropoff = proposal.pickup, proposal.dropoff
    if type(pickup) is not int or type(dropoff) is not int or not 0 <= pickup <= len(stops):
        return None
    reuse = pickup < len(stops) and stops[pickup].floor == request.origin
    if pickup == 0 and car.phase != Phase.IDLE and (not reuse or car.boarding_locked):
        return None
    if not reuse:
        stops.insert(pickup, Stop(request.origin))
    stop = stops[pickup]
    stops[pickup] = replace(stop, pickups=stop.pickups + (request.id,))
    if not pickup < dropoff <= len(stops):
        return None
    if dropoff == len(stops) or stops[dropoff].floor != request.destination:
        stops.insert(dropoff, Stop(request.destination))
    stop = stops[dropoff]
    stops[dropoff] = replace(stop, dropoffs=stop.dropoffs + (request.id,))
    route = tuple(stops)
    if any(load.count > settings.max_people or load.kg > settings.max_kg
           for load in project_loads(car, route, settings)):
        return None
    return route
