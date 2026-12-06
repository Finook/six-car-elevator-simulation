import pytest

from src.elevator.controllers import FixedServiceCost, NearestCar, TimeAdaptive
from src.elevator.engine import Engine
from src.elevator.model import Passenger, Period, Phase, Settings, Stop


@pytest.mark.parametrize("policy", [NearestCar, FixedServiceCost])
def test_n_and_f_stay_at_the_last_service_floor(policy):
    engine = Engine([Passenger(1, 0, 1, 5, 75)], policy(), Settings(period=Period.EVENING))
    engine.run()
    assert engine.snapshot().cars[0].position == 5
    assert not any(e.kind == "standby_selected" for e in engine.events)


def test_call_at_start_precedes_parking_and_morning_idle_car_returns_to_lobby():
    engine = Engine([Passenger(1, 0, 1, 5, 75)], TimeAdaptive())
    engine.run()
    assert engine.timestamps(1) == (0, 3, 17)
    parks = [e for e in engine.events if e.kind == "standby_selected"]
    assert [(e.time, e.car_id, e.floor, e.target_floor) for e in parks] == [(20, 2, 5, 1)]
    assert [e.time for e in engine.events if e.kind == "arrived"] == [14, 28]
    assert engine.snapshot().cars[1].phase == Phase.IDLE


@pytest.mark.parametrize(("origin", "pickup_time"), [(10, 16), (1, 29)])
def test_real_call_during_standby_keeps_departed_target(origin, pickup_time):
    # The 13 s segment ends at floor 10. An empty target has no door cycle.
    engine = Engine([Passenger(1, 2, origin, 5, 75)], TimeAdaptive(),
                    Settings(cars=1, period=Period.EVENING))
    engine.run(2)
    car = engine.snapshot().cars[0]
    assert car.phase == Phase.MOVING and car.route[0].floor == 10
    assert car.remaining == 11
    engine.run()
    assert engine.timestamps(1)[1] == pickup_time
    assert [e.floor for e in engine.events if e.kind == "opening"] == [origin, 5]


def test_lunch_clock_wakes_parked_cars_and_preserves_a_committed_pickup():
    engine = Engine([Passenger(1, 1797, 19, 5, 75)], TimeAdaptive(), Settings(period=Period.LUNCH))
    engine.run(1799)
    before = engine.snapshot().cars[5]
    assert before.route == (Stop(19, (1,)), Stop(5, (), (1,)))
    engine.run(1800)
    after = engine.snapshot().cars[5]
    assert after.route == before.route and after.phase == Phase.MOVING
    assert after.remaining == before.remaining - 1
    assert engine.snapshot().requests[0].car_id == 6
    assert [(e.car_id, e.target_floor) for e in engine.events
            if e.time == 1800 and e.kind == "standby_selected"] == [(i, 1) for i in range(1, 6)]
    engine.run()
    assert engine.timestamps(1) == (1797, 1804, 1828)
    assert all(c.position == 1 for c in engine.snapshot().cars)
    assert not any(e.kind == "released" for e in engine.events)


def test_lunch_boundary_respects_in_flight_parking_and_calls_at_the_boundary():
    # The slow car is still on its first standby segment at 1800 s.
    settings = Settings(cars=1, period=Period.LUNCH, speed=0.02)
    engine = Engine([Passenger(1, 1800, 10, 8, 70)], TimeAdaptive(), settings)
    engine.run(1800)
    car = engine.snapshot().cars[0]
    assert car.phase == Phase.MOVING and car.route == (Stop(10, (1,)), Stop(8, (), (1,)))
    assert car.remaining == pytest.approx(0.02)
    assert [e.kind for e in engine.events if e.time == 1800] == ["registered", "lunch_switch", "assigned"]
    engine.run()
    assert engine.timestamps(1)[1] == pytest.approx(1803.02)
    assert [e.target_floor for e in engine.events if e.kind == "standby_selected"] == [10, 1]


def test_uncommitted_car_completes_old_standby_segment_before_reversing_at_lunch():
    engine = Engine([], TimeAdaptive(), Settings(cars=1, period=Period.LUNCH, speed=0.02))
    engine.run(1800)
    assert engine.snapshot().cars[0].route == (Stop(10),)
    engine.run()
    choices = [(e.time, e.target_floor) for e in engine.events if e.kind == "standby_selected"]
    assert choices == [(0, 10), (pytest.approx(1800.02), 1)]
    assert not any(e.kind == "opening" for e in engine.events)


def test_invalid_custom_standby_target_is_ignored_by_engine():
    class OutsideBuilding(FixedServiceCost):
        def choose_standby(self, snapshot, car):
            return 20

    engine = Engine([], OutsideBuilding())
    engine.run()
    assert not engine.events and not any(c.route for c in engine.snapshot().cars)
