from dataclasses import replace

import pytest

from src.elevator.controllers import FixedServiceCost, NearestCar, TimeAdaptive, best_insertion, sector
from src.elevator.engine import Engine
from src.elevator.model import Assignment, CarView, Passenger, Period, Phase, Request, Settings, Snapshot, State, Stop
from src.elevator.prediction import RoutePredictor
from src.elevator.routes import feasible_route, project_loads


POLICIES = (NearestCar, FixedServiceCost, TimeAdaptive)


def idle(number, floor):
    return CarView(number, floor, 0, Phase.IDLE, 0, (), (), 0, False, 0, None)


def test_one_snapshot_distinguishes_all_policies_and_exact_sector_reversal():
    request = Request(11, 8.5, 1, 5, State.WAITING, None, False)
    moving = replace(idle(3, 6), direction=1, phase=Phase.MOVING, remaining=15, route=(Stop(19),))
    cars = (idle(1, 9), idle(2, 17), moving, *(idle(i, 19) for i in (4, 5, 6)))
    snapshot = Snapshot(30, Settings(), cars, (request,))
    predictor = RoutePredictor(snapshot)
    costs = [best_insertion(c, request, predictor).cost for c in cars]
    assert costs[:3] == [40, 48, 65]
    assert [policy().choose_assignment(snapshot, request).car_id for policy in POLICIES] == [3, 1, 2]
    # A soft zone still permits the outside car when the complete cost is lower.
    cheap_outside = replace(snapshot, cars=(idle(1, 1), *cars[1:]))
    assert TimeAdaptive().choose_assignment(cheap_outside, request).car_id == 1
    for period in (Period.LUNCH, Period.EVENING):
        other = replace(snapshot, settings=replace(snapshot.settings, period=period))
        assert TimeAdaptive().choose_assignment(other, request).car_id == 1


@pytest.mark.parametrize(("period", "origin", "destination", "car_id"), [
    (Period.MORNING, 1, 19, 6), (Period.MORNING, 19, 1, 1),
    (Period.EVENING, 19, 1, 6), (Period.EVENING, 1, 19, 1),
    (Period.EVENING, 19, 2, 1), (Period.LUNCH, 19, 1, 1),
])
def test_only_dominant_peak_direction_uses_sectors(period, origin, destination, car_id):
    settings = Settings(period=period)
    request = Request(1, 0, origin, destination, State.WAITING, None, False)
    snapshot = Snapshot(0, settings, tuple(idle(i, 1) for i in range(6, 0, -1)), (request,))
    assert TimeAdaptive().choose_assignment(snapshot, request) == Assignment(car_id, 0, 1)


def test_nearest_breaks_distance_ties_by_predicted_pickup_before_numeric_id():
    request = Request(1, 0, 5, 1, State.WAITING, None, False)
    travelling = replace(idle(1, 3), phase=Phase.MOVING, direction=1, remaining=4, route=(Stop(7),))
    snapshot = Snapshot(4, Settings(cars=2), (travelling, idle(2, 7)), (request,))
    assert NearestCar().choose_assignment(snapshot, request) == Assignment(2, 0, 1)


@pytest.mark.parametrize("policy", POLICIES)
def test_simultaneous_ties_reserve_in_id_order_before_the_next_call(policy):
    people = [Passenger(i, 0, 1, 2, 75) for i in (7, 2)]
    # One place per car, with matching costs at the common initial floor.
    settings = Settings(cars=2, max_people=1, period=Period.LUNCH)
    engine = Engine(people, policy(), settings)
    engine.run(0)
    assert [(e.passenger_id, e.car_id) for e in engine.events if e.kind == "assigned"] == [(2, 1), (7, 2)]
    engine.run()
    assert engine.counts() == (0, 0, 2)


@pytest.mark.parametrize("policy", POLICIES)
def test_locked_list_requires_a_later_pickup_and_exclusive_car_is_unavailable(policy):
    people = [Passenger(1, 0, 1, 5, 75), Passenger(2, 2, 1, 9, 75)]
    engine = Engine(people, policy(), Settings(cars=1))
    engine.run(2)
    snapshot = engine.snapshot()
    car = snapshot.cars[0]
    assert car.boarding_locked and car.route[0].pickups == (1,)
    expected = RoutePredictor(snapshot).predict(car, car.route).boarded[2]
    assert expected >= 9
    req = Request(9, 2, 1, 6, State.WAITING, None, False)
    reserved = replace(snapshot, cars=(replace(car, exclusive=1),), requests=(*snapshot.requests, req))
    assert policy().choose_assignment(reserved, req) is None
    engine.run()
    assert engine.timestamps(2)[1] == expected


@pytest.mark.parametrize(("count", "bounds"), [
    (4, [(2, 5), (6, 10), (11, 14), (15, 19)]),
    (6, [(2, 4), (5, 7), (8, 10), (11, 13), (14, 16), (17, 19)]),
    (8, [(2, 3), (4, 5), (6, 7), (8, 10), (11, 12), (13, 14), (15, 16), (17, 19)]),
])
def test_reference_sectors_and_lower_midpoint(count, bounds):
    settings = Settings(cars=count, period=Period.EVENING)
    cars = tuple(idle(i, 1) for i in range(1, count + 1))
    snapshot = Snapshot(0, settings, cars, ())
    assert [sector(settings, c.id) for c in cars] == bounds
    assert [TimeAdaptive().choose_standby(snapshot, c) for c in cars] == [(a + b) // 2 for a, b in bounds]


@pytest.mark.parametrize("policy", POLICIES)
def test_d1_allows_twentieth_reservation_at_the_same_future_stop(policy):
    onboard, waiting = tuple(range(10)), tuple(range(10, 29))
    car = replace(idle(1, 1), phase=Phase.MOVING, direction=1, remaining=8,
                  route=(Stop(5, waiting, onboard), Stop(9, (), waiting)),
                  onboard=onboard, load_kg=1100)
    requests = [Request(i, 0, 1, 5, State.ONBOARD, 1, False) for i in onboard]
    requests += [Request(i, 0, 5, 9, State.WAITING, 1, False) for i in waiting]
    request = Request(29, 5, 5, 9, State.WAITING, None, False)
    snapshot = Snapshot(5, Settings(cars=1), (car,), (*requests, request))
    choice = policy().choose_assignment(snapshot, request)
    assert choice == Assignment(1, 0, 1)
    route = feasible_route(car, request, choice, snapshot.settings)
    load = project_loads(car, route, snapshot.settings)[0]
    assert (load.count, load.kg) == (20, 1500)
