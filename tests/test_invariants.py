from collections import Counter
from random import Random

import pytest

from src.elevator.controllers import FixedServiceCost, NearestCar, TimeAdaptive
from src.elevator.engine import Engine
from src.elevator.model import Assignment, Passenger, Period, Phase, Settings, State
from src.elevator.routes import feasible_route


class FixtureDispatcher:
    """Try a preferred test car, then its neighbours. No research policy scoring."""

    def choose_assignment(self, snapshot, request):
        start = request.id % len(snapshot.cars)
        for car in snapshot.cars[start:] + snapshot.cars[:start]:
            for pickup in range(len(car.route) + 1):
                for dropoff in range(pickup + 1, len(car.route) + 2):
                    proposal = Assignment(car.id, pickup, dropoff)
                    if feasible_route(car, request, proposal, snapshot.settings):
                        return proposal
        return None


@pytest.mark.parametrize("policy", [FixtureDispatcher, NearestCar, FixedServiceCost, TimeAdaptive])
def test_mixed_six_car_service_conserves_ids_loads_and_commitments(policy):
    rng = Random(642)
    people = []
    for i in range(60):
        origin, destination = rng.sample(range(1, 20), 2)
        people.append(Passenger(i, rng.randrange(20) * 3, origin, destination, rng.randint(40, 120)))
    inputs = {p.id: p for p in people}
    engine = Engine(people, policy(), Settings(period=Period.EVENING))
    seen, boarded, done = set(), set(), set()
    cursor = 0
    while engine.step():
        for e in engine.events[cursor:]:
            pid = e.passenger_id
            if e.kind == "registered":
                assert pid not in seen
                seen.add(pid)
            elif e.kind == "boarded":
                assert pid in seen - boarded
                boarded.add(pid)
            elif e.kind == "completed":
                assert pid in boarded - done
                done.add(pid)
        cursor = len(engine.events)
        snapshot = engine.snapshot()
        active = {r.id: r for r in snapshot.requests}
        assert set(active) == seen - done
        assert {r.id for r in active.values() if r.state == State.ONBOARD} == boarded - done
        assert engine.counts() == (len(seen - boarded), len(boarded - done), len(done))
        occupants = []
        reserved = []
        for car in snapshot.cars:
            occupants.extend(car.onboard)
            assert car.load_kg == sum(inputs[i].mass for i in car.onboard)
            assert car.load_kg <= snapshot.settings.max_kg
            assert len(car.onboard) <= snapshot.settings.max_people
            pickups = [i for s in car.route for i in s.pickups]
            dropoffs = [i for s in car.route for i in s.dropoffs]
            assert Counter(dropoffs) == Counter(car.onboard + tuple(pickups))
            projected = set(car.onboard)
            for stop in car.route:
                for pid in stop.dropoffs:
                    assert inputs[pid].destination == stop.floor
                    projected.remove(pid)
                for pid in stop.pickups:
                    assert inputs[pid].origin == stop.floor
                    projected.add(pid)
                assert len(projected) <= snapshot.settings.max_people
            assert not projected
            assert all(active[i].car_id == car.id for i in pickups + list(car.onboard))
            reserved.extend(pickups)
            if car.exclusive is not None:
                assert pickups == [car.exclusive]
        assert Counter(occupants) == Counter(boarded - done)
        assert Counter(reserved) == Counter(
            i for i in seen - boarded if active[i].car_id is not None)
    assert done == set(inputs)


def test_cutoff_inside_motion_resumes_with_identical_trace():
    passengers = [Passenger(1, 0, 1, 19, 55), Passenger(2, 0, 19, 1, 80)]
    engine = Engine(passengers, FixtureDispatcher())
    engine.run(10)
    assert engine.counts() == (1, 1, 0)
    assert any(c.phase == Phase.MOVING for c in engine.snapshot().cars)
    engine.run()
    uninterrupted = Engine(passengers, FixtureDispatcher())
    uninterrupted.run()
    assert engine.events == uninterrupted.events
    assert engine.now == uninterrupted.now < 120
    assert engine.counts() == (0, 0, 2)


@pytest.mark.parametrize("passengers, reason", [
    ([Passenger(1, 0, 1, 20, 80)], "floors"),
    ([Passenger(1, 0, 1, 1, 80)], "floors"),
    ([Passenger(1, 0, 1, 2, 80)] * 2, "duplicate"),
    ([Passenger(1, float("nan"), 1, 2, 80)], "arrival"),
    ([Passenger(1, 0, 1, 2, 1801)], "empty car"),
])
def test_invalid_input_is_rejected_before_execution(passengers, reason):
    with pytest.raises(ValueError, match=reason):
        Engine(passengers, FixtureDispatcher())


def test_invalid_configuration():
    with pytest.raises(ValueError, match="speed"):
        Settings(speed=0)
