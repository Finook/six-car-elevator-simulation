import pytest

from src.elevator.controllers import FixedServiceCost, NearestCar, TimeAdaptive, best_insertion
from src.elevator.engine import Engine
from src.elevator.model import Passenger, Period, Phase, Settings
from src.elevator.prediction import RoutePredictor


POLICIES = (NearestCar, FixedServiceCost, TimeAdaptive)


class RecordedPolicy:
    """Capture the public inputs and results of the research policy."""

    def __init__(self, policy):
        self.policy = policy()
        self.choose_standby = self.policy.choose_standby
        self.calls = []

    def choose_assignment(self, snapshot, request):
        assignment = self.policy.choose_assignment(snapshot, request)
        self.calls.append((snapshot, request, assignment))
        return assignment


@pytest.mark.parametrize("policy", POLICIES)
def test_hidden_entrant_mass_cannot_change_assignment_before_weighing(policy):
    def run(mass):
        dispatcher = RecordedPolicy(policy)
        people = [Passenger(1, 0, 1, 5, 80), Passenger(2, 0, 1, 5, mass)]
        engine = Engine(people, dispatcher, Settings(cars=1, max_kg=150))
        engine.run(3.5)
        return engine, dispatcher

    light, first = run(60)
    heavy, second = run(90)
    assert first.calls == second.calls and light.events == heavy.events
    assert light.snapshot() == heavy.snapshot()
    light.run()
    heavy.run()
    assert light.timestamps(2)[1] == 4
    assert [(e.time, e.load_kg) for e in heavy.events if e.kind == "rejected"] == [(4, 170)]
    assert [e.time for e in heavy.events if e.kind == "recovery_eligible"] == [4]
    assert [e.time for e in heavy.events if e.kind == "rejected_exit_complete"] == [5]
    assert heavy.timestamps(1)[2] == 18
    assert [(e.time, e.car_id, e.passenger_id) for e in heavy.events
            if e.kind == "recovery_assigned"] == [(18, 1, 2)]
    assert heavy.timestamps(2)[0] == 0 and heavy.counts() == (0, 0, 2)


@pytest.mark.parametrize("policy", POLICIES)
def test_swapped_onboard_masses_and_future_arrivals_give_equal_candidate_scores(policy):
    def observed(masses, extra):
        dispatcher = RecordedPolicy(policy)
        people = [Passenger(1, 0, 1, 5, masses[0]), Passenger(2, 0, 1, 9, masses[1]),
                  Passenger(3, 6, 5, 9, 75), *extra]
        engine = Engine(people, dispatcher, Settings(cars=1))
        engine.run(6)
        snapshot, request, choice = dispatcher.calls[-1]
        assert request.id == 3 and snapshot.cars[0].onboard == (1, 2)
        assert snapshot.cars[0].load_kg == 150
        score = best_insertion(snapshot.cars[0], request, RoutePredictor(snapshot))
        assert score.assignment == choice
        return snapshot, score, dispatcher.calls

    original = observed((60, 90), [])
    assert observed((90, 60), []) == original
    assert observed((60, 90), [Passenger(4, 15, 2, 8, 75)]) == original


@pytest.mark.parametrize("policy", POLICIES)
def test_exclusive_deadline_pickup_precedes_soft_zones_and_keeps_motion(policy):
    # Both calls reach 120 s before boarding. Floor 19 belongs to car 2
    # for an evening outgoing trip, but recovery assigns by age and IDs.
    settings = Settings(cars=2, speed=0.4, period=Period.EVENING)
    engine = Engine([Passenger(7, 0, 19, 1, 75), Passenger(2, 0, 19, 1, 75)], policy(), settings)
    engine.run(119)
    if policy is TimeAdaptive:
        assert engine.snapshot().requests[0].car_id == 2
    before = [c.route[0].floor if c.phase == Phase.MOVING else None for c in engine.snapshot().cars]
    engine.run(120)
    assert [(e.car_id, e.passenger_id) for e in engine.events if e.kind == "recovery_assigned"] == [(1, 2), (2, 7)]
    for car, target in zip(engine.snapshot().cars, before):
        if target is not None:
            assert car.route[0].floor == target
        assert [pid for stop in car.route for pid in stop.pickups] == [car.exclusive]
    engine.run()
    assert engine.counts() == (0, 0, 2)
    assert all(engine.timestamps(i)[0] == 0 for i in (2, 7))


@pytest.mark.parametrize("policy", POLICIES)
def test_reordered_inputs_and_pauses_preserve_complete_policy_trace(policy):
    settings = Settings(period=Period.LUNCH)
    people = [Passenger(i, t, origin, dest, 75) for i, t, origin, dest in (
        (8, 0, 1, 10), (3, 0, 5, 1), (9, 1797, 19, 1), (7, 1800, 2, 13), (4, 1800, 1, 7))]
    uninterrupted = Engine(people, policy(), settings)
    paused = Engine(reversed(people), policy(), settings)
    uninterrupted.run()
    for horizon in (3.5, 1799.5, 1800):
        paused.run(horizon)
    paused.run()
    assert paused.events == uninterrupted.events
    assert paused.counts() == (0, 0, len(people))
