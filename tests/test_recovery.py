from dataclasses import FrozenInstanceError

import pytest

from src.elevator.engine import Engine
from src.elevator.model import Assignment, Passenger, Phase, Settings, State
from src.elevator.routes import feasible_route, project_loads


class RecordedDispatch:
    def __init__(self, choose):
        self.choose = choose
        self.calls = []

    def choose_assignment(self, snapshot, request):
        self.calls.append((snapshot, request))
        return self.choose(snapshot, request)


def events(engine, kind):
    return [e for e in engine.events if e.kind == kind]


def load_case(entrant_mass):
    # All 23 board at floor 1. The entrant registers while the doors are closing.
    people = [Passenger(i, 0, 1, 5, 70 if i == 23 else 75) for i in range(1, 24)]
    people.append(Passenger(24, 25.5, 2, 5, entrant_mass))
    dispatch = RecordedDispatch(lambda s, r: Assignment(1, 0, 1) if r.id < 24 else Assignment(1, 1, 2))
    return Engine(people, dispatch, Settings(cars=2)), dispatch


def test_equal_visible_inputs_then_actual_load_and_exclusive_recovery():
    light, light_policy = load_case(60)
    heavy, heavy_policy = load_case(90)
    for engine in (light, heavy):
        engine.run(33)
        assert engine.counts() == (1, 23, 0)
    assert light.events == heavy.events
    assert light_policy.calls == heavy_policy.calls
    snapshot, request = heavy_policy.calls[-1]
    car = snapshot.cars[0]
    route = feasible_route(car, request, Assignment(1, 1, 2), snapshot.settings)
    forecast = project_loads(car, route, snapshot.settings)[1]
    assert (car.load_kg, forecast.count, forecast.kg) == (1720, 24, 1795)
    light.run(34)
    heavy.run(34)
    assert (light.timestamps(24)[1], light.snapshot().cars[0].load_kg) == (34, 1780)
    assert [(e.time, e.load_kg) for e in events(heavy, "rejected")] == [(34, 1810)]
    assert events(heavy, "rejected_exiting")[0].load_kg == 1810
    assert heavy.counts() == (1, 23, 0)
    assert heavy.snapshot().cars[0].phase == Phase.EXITING
    assert heavy.timestamps(24) == (25.5, None, None)
    assert events(heavy, "recovery_eligible")[0].time == 34
    assert not events(heavy, "recovery_assigned")
    heavy.run(35)
    assert events(heavy, "rejected_exit_complete")[0].load_kg == 1720
    assert [(e.time, e.car_id) for e in events(heavy, "recovery_assigned")] == [(35, 2)]
    heavy.run()
    # Recovered at 42, departs floor 2 at 45, alights three seconds after arrival.
    assert heavy.timestamps(24) == (25.5, 42, 45 + heavy.settings.travel_time(2, 5) + 3)
    assert heavy.counts() == (0, 0, 24)
    assert len(events(heavy, "rejected")) == 1


def test_rejection_releases_remaining_boarders_and_their_dropoffs():
    people = [Passenger(i, 0, 1, 5, 120) for i in range(1, 19)]
    engine = Engine(people, RecordedDispatch(lambda s, r: Assignment(1, 0, 1)), Settings(cars=1))
    engine.run(18)
    assert engine.counts() == (3, 15, 0)
    assert engine.snapshot().cars[0].route[0].pickups == ()
    assert engine.snapshot().cars[0].route[1].dropoffs == tuple(range(1, 16))
    assert [(e.passenger_id, e.time) for e in events(engine, "released")] == [
        (16, 18), (17, 18), (18, 18)]
    assert events(engine, "boarded")[-1].load_kg == 1800
    engine.run()
    assert engine.counts() == (0, 0, 18)
    assert len(events(engine, "rejected")) == 1
    assert all(engine.timestamps(i)[0] == 0 for i in range(1, 19))


def test_exact_deadline_runs_after_physics_and_registration():
    people = [Passenger(i, t, 1, 5, 75) for i, t in [(1, 0), (2, 0), (3, 117), (4, 120), (5, 135)]]
    policy = RecordedDispatch(lambda s, r: Assignment(1, 0, 1) if s.now == 117 and r.id == 1 else None)
    engine = Engine(people, policy, Settings(cars=2))
    engine.run(120)
    assert engine.timestamps(1) == (0, 120, None)
    timeline = [(e.kind, e.passenger_id) for e in engine.events if e.time == 120]
    assert timeline.index(("boarded", 1)) < timeline.index(("registered", 4))
    assert timeline.index(("registered", 4)) < timeline.index(("recovery_eligible", 2))
    assert [(e.time, e.car_id, e.passenger_id) for e in events(engine, "recovery_assigned")] == [(120, 2, 2)]
    assert all(e.passenger_id != 1 for e in events(engine, "recovery_eligible"))
    assert [r.id for s, r in policy.calls if s.now == 120] == [3, 4]
    assert 5 not in {r.id for r in engine.snapshot().requests}


def test_deadline_during_entry_does_not_transfer_the_passenger_to_an_empty_car():
    people = [Passenger(1, 0, 1, 5, 80), Passenger(2, 117.5, 2, 4, 70)]
    policy = RecordedDispatch(lambda s, r: Assignment(1, 0, 1) if s.now == 117.5 and r.id == 1 else None)
    engine = Engine(people, policy, Settings(cars=2))
    engine.run(120)
    assert engine.snapshot().requests[0].recovery
    assert engine.snapshot().cars[0].phase == Phase.BOARDING
    assert not events(engine, "recovery_assigned")
    engine.run(120.5)
    assert engine.timestamps(1) == (0, 120.5, None)
    assert engine.snapshot().requests[0].state == State.ONBOARD


def test_deadline_interrupts_an_event_gap_and_preempts_only_unboarded_work():
    # Both cars are moving on ordinary assignments at 120, with targets due at 121.
    people = [Passenger(i, 0, 1, 2, 60) for i in (9, 2, 4)]
    people += [Passenger(i, 99, 19, 18, 80) for i in (10, 11)]
    policy = RecordedDispatch(lambda s, r: Assignment(r.id - 9, 0, 1) if r.id >= 10 else None)
    engine = Engine(people, policy, Settings(cars=2))
    engine.run(120)
    assert [(e.car_id, e.passenger_id) for e in events(engine, "recovery_assigned")] == [(1, 2), (2, 4)]
    for car in engine.snapshot().cars:
        assert (car.route[0].floor, car.remaining) == (19, 1)
        assert car.route[0].pickups == ()
        assert [s.floor for s in car.route] == [19, 1, 2]
    assert [e.passenger_id for e in events(engine, "released")] == [10, 11]
    engine.run(122)
    assert not [e for e in events(engine, "opening") if e.floor == 19]
    assert [c.exclusive for c in engine.snapshot().cars] == [2, 4]
    engine.run()
    assert engine.counts() == (0, 0, 5)
    assert [e.passenger_id for e in events(engine, "recovery_assigned")][:3] == [2, 4, 9]


def test_future_requests_and_individual_onboard_masses_are_hidden():
    def case(masses, extra):
        people = [Passenger(1, 0, 1, 2, masses[0]), Passenger(2, 0, 1, 4, masses[1])] + extra
        policy = RecordedDispatch(lambda s, r: Assignment(1, 0, r.id))
        engine = Engine(people, policy)
        engine.run(6)
        return engine, policy
    a, pa = case((60, 90), [])
    b, pb = case((90, 60), [Passenger(3, 50, 3, 4, 75)])
    assert a.snapshot() == b.snapshot()
    assert pa.calls == pb.calls
    assert not hasattr(a.snapshot().requests[0], "mass")
    with pytest.raises(FrozenInstanceError):
        a.snapshot().cars[0].route = ()
    a.run(13)
    b.run(13)
    assert [x.snapshot().cars[0].load_kg for x in (a, b)] == [90, 60]


@pytest.mark.parametrize("already_on_list", [False, True])
def test_recovery_claims_a_newly_empty_car_before_an_unstarted_transfer(already_on_list):
    people = [Passenger(1, 0, 1, 5, 75), Passenger(2, 0, 5 if already_on_list else 2, 7, 80),
              Passenger(3, 15, 5, 6, 70)]
    def choose(snapshot, request):
        if request.id == 2:
            return Assignment(1, 1, 2) if already_on_list else None
        return Assignment(1, 0, 1)
    engine = Engine(people, RecordedDispatch(choose), Settings(cars=1, recovery_wait=12))
    engine.run(17)
    assert engine.timestamps(1) == (0, 3, 17)
    assert [(e.time, e.passenger_id) for e in events(engine, "recovery_assigned")] == [(17, 2)]
    assert engine.snapshot().cars[0].exclusive == 2
    assert not [e for e in events(engine, "boarding") if e.passenger_id == 3]
    engine.run(18)
    if already_on_list:
        assert engine.timestamps(2) == (0, 18, None)
    engine.run()
    assert engine.counts() == (0, 0, 3)
