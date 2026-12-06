"""Insert a registered journey without reordering existing stops."""

from dataclasses import replace

from .model import Assignment, CarView, Phase, Request, Stop


def insert_request(car: CarView, request: Request, proposal: Assignment) -> tuple[Stop, ...] | None:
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
    return tuple(stops)
