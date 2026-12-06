from dataclasses import replace

from src.elevator.engine import Engine
from src.elevator.model import Assignment, CarView, Passenger, Phase, Settings, Stop
from src.elevator.routes import project_loads


class Script:
    def __init__(self, choose):
        self.choose_assignment = choose


def test_d1_resets_only_after_the_last_alighter():
    car = CarView(1, 1, 0, Phase.IDLE, 0, (), tuple(range(10)), 1100, False, 0, None)
    stop = Stop(3, tuple(range(10, 30)), tuple(range(10)))
    full, = project_loads(car, (stop,), Settings())
    partial, = project_loads(car, (replace(stop, pickups=(), dropoffs=tuple(range(9))),), Settings())
    assert (full.count, full.kg) == (20, 1500)
    assert (partial.count, partial.kg) == (1, 425)


def test_same_time_reservations_consume_the_last_place_only_once():
    people = [Passenger(i, 0, 1, 5, 45) for i in range(25)]
    engine = Engine(reversed(people), Script(lambda s, r: Assignment(1, 0, 1)))
    engine.run(0)
    car = engine.snapshot().cars[0]
    assert car.route[0].pickups == tuple(range(24))
    assert engine.snapshot().requests[-1].car_id is None
    engine.run(26)
    assert engine.counts() == (1, 24, 0)
    assert engine.snapshot().cars[0].load_kg == 1080


def test_later_overlap_blocks_a_pickup_that_initially_fits():
    people = [Passenger(1, 0, 3, 5, 70), Passenger(2, 0, 1, 7, 70)]
    def choose(snapshot, request):
        return Assignment(1, 0, 1 if request.id == 1 else 3)
    engine = Engine(people, Script(choose), Settings(cars=1, max_people=1))
    engine.run(0)
    assert engine.snapshot().requests[-1].car_id is None
    assert engine.snapshot().cars[0].route == (Stop(3, (1,)), Stop(5, (), (1,)))


def test_measured_load_blocks_a_reservation_with_spare_seats():
    people = [Passenger(i, 0, 1, 5, 120) for i in range(15)]
    people.append(Passenger(15, 17.5, 2, 5, 60))
    def choose(snapshot, request):
        return Assignment(1, 0, 1) if request.id < 15 else Assignment(1, 1, 2)
    engine = Engine(people, Script(choose))
    engine.run(17.5)
    car = engine.snapshot().cars[0]
    assert (len(car.onboard), car.load_kg) == (15, 1800)
    assert engine.snapshot().requests[-1].car_id is None
    assert not any(e.kind == "rejected" for e in engine.events)


def test_boarding_order_uses_registration_age_even_if_reserved_later():
    people = [Passenger(1, 0, 1, 5, 60), Passenger(2, 0.5, 1, 5, 60),
              Passenger(3, 1, 1, 5, 60)]
    def choose(snapshot, request):
        if request.id == 1 and snapshot.now < 1:
            return None
        return Assignment(1, 0, 1)
    engine = Engine(people, Script(choose))
    engine.run(6)
    assert [e.passenger_id for e in engine.events if e.kind == "assigned"] == [2, 1, 3]
    assert [e.passenger_id for e in engine.events if e.kind == "boarded"] == [1, 2, 3]


def test_new_pickup_cannot_divert_a_moving_car():
    people = [Passenger(1, 0, 5, 9, 75), Passenger(2, 4, 3, 7, 75)]
    engine = Engine(people, Script(lambda s, r: Assignment(1, 0, 1)))
    engine.run(4)
    car = engine.snapshot().cars[0]
    assert (car.position, car.remaining, car.route[0].floor, car.direction) == (3, 4, 5, 1)
    assert engine.snapshot().requests[-1].car_id is None
    engine.run(8)
    assert [e.floor for e in engine.events if e.kind == "arrived"] == [5]


def test_six_cars_share_one_clock_and_repeat_the_same_trace():
    people = [Passenger(i, 0, 1, i + 1, 60 + i) for i in range(1, 7)]
    def simulate(inputs):
        engine = Engine(inputs, Script(lambda s, r: Assignment(r.id, 0, 1)))
        while engine.step():
            waiting, onboard, done = engine.counts()
            cars = engine.snapshot().cars
            assert waiting + onboard + done == 6
            assert sum(len(c.onboard) for c in cars) == onboard
            assert all(c.load_kg == sum(60 + i for i in c.onboard) for c in cars)
        assert engine.counts() == (0, 0, 6)
        return engine.events
    trace = simulate(people)
    assert simulate(reversed(people)) == trace
    assert [(e.car_id, e.time) for e in trace if e.kind == "departed"] == [
        (i, 6) for i in range(1, 7)]


def test_d3_locks_before_registrations_at_opening_or_afterwards():
    people = [Passenger(i, at, 1, 5, 65) for i, at in enumerate([0, 2, 3.5], 1)]
    def choose(snapshot, request):
        car = snapshot.cars[0]
        if not car.boarding_locked:
            return Assignment(1, 0, 1)
        if request.id == 3:
            return Assignment(1, 1, 2)
        return Assignment(1, 0, 1)
    engine = Engine(people, Script(choose), Settings(cars=1))
    engine.run(4)
    assert engine.timestamps(1) == (0, 3, None)
    assert engine.snapshot().requests[1].car_id is None
    assert engine.snapshot().cars[0].route[1].pickups == (3,)
    assert [(e.kind, e.time) for e in engine.events if e.kind == "closing"] == [("closing", 4)]


def test_one_alighter_two_boarders_take_seven_seconds_and_free_the_seat_first():
    people = [Passenger(1, 0, 1, 5, 80), Passenger(2, 15, 5, 6, 70),
              Passenger(3, 16.5, 5, 6, 60), Passenger(4, 17, 5, 6, 90)]
    engine = Engine(people, Script(lambda s, r: Assignment(1, 0, 1)), Settings(cars=1))
    engine.run(21)
    assert [(e.kind, e.time, e.passenger_id) for e in engine.events if e.floor == 5
            and e.kind in {"opening", "completed", "boarded", "closed"}] == [
        ("opening", 14, None), ("completed", 17, 1), ("boarded", 18, 2),
        ("boarded", 19, 3), ("closed", 21, None), ("opening", 21, None)]
    assert engine.timestamps(4) == (17, None, None)
    assert engine.counts() == (1, 2, 1)
