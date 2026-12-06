from dataclasses import replace

import pytest

from src.elevator.engine import Engine
from src.elevator.model import Assignment, CarView, Passenger, Phase, Request, Settings, Snapshot, State, Stop
from src.elevator.prediction import RoutePredictor, ServiceTimes, service_cost
from src.elevator.routes import feasible_route


def test_hand_calculated_existing_reservation_and_onboard_delay():
    route = (Stop(5, pickups=(2,)), Stop(9, dropoffs=(1,)), Stop(13, dropoffs=(2,)))
    car = CarView(1, 1, 0, Phase.IDLE, 0, route, (1,), 80, False, 0, None)
    people = (Request(1, 0, 1, 9, State.ONBOARD, 1, False),
              Request(2, 5, 5, 13, State.WAITING, 1, False),
              Request(3, 10, 1, 5, State.WAITING, None, False))
    snapshot = Snapshot(10, Settings(), (car,), people)
    forecast = RoutePredictor(snapshot)
    original = forecast.predict(car, route)
    inserted = feasible_route(car, people[2], Assignment(1, 0, 1), snapshot.settings)
    proposed = forecast.predict(car, inserted)
    assert original == ServiceTimes({2: 21}, {1: 35, 2: 49})
    assert proposed == ServiceTimes({3: 13, 2: 28}, {3: 27, 1: 41, 2: 55})
    assert service_cost(people[2], car, original, proposed, 0.25) == 15
    # Earlier completion of another commitment cannot buy a negative delay.
    later_baseline = ServiceTimes({2: 29}, {1: 42, 2: 49})
    assert service_cost(people[2], car, later_baseline, proposed, 0.25) == 6.5


class SharedStops:
    def choose_assignment(self, snapshot, request):
        return Assignment(1, 0, 1) if request.id <= 2 else Assignment(1, 1, 2)


def test_partial_phases_forecast_the_same_transfers_as_the_event_engine():
    people = [Passenger(i, 0, 1, 5, 75) for i in (1, 2)]
    people += [Passenger(i, 0, 5, 9, 75) for i in (3, 4)]
    engine = Engine(people, SharedStops())
    observed_phases = set()
    predictions = []
    for time in (0.5, 2.5, 3.5, 4.5, 9, 16.5, 17.5, 18.5):
        engine.run(time)
        s = engine.snapshot()
        car = s.cars[0]
        observed_phases.add(car.phase)
        predictions.append(RoutePredictor(s).predict(car, car.route))
    engine.run()
    assert observed_phases == {Phase.OPENING, Phase.BOARDING, Phase.CLOSING, Phase.MOVING, Phase.ALIGHTING}
    assert predictions[0] == ServiceTimes({1: 3, 2: 4, 3: 19, 4: 20}, {1: 17, 2: 18, 3: 33, 4: 34})
    for prediction in predictions:
        for pid, time in prediction.boarded.items():
            assert time == engine.timestamps(pid)[1]
        for pid, time in prediction.alighted.items():
            assert time == engine.timestamps(pid)[2]


@pytest.mark.parametrize(("phase", "remaining", "dwell", "pickup"), [
    (Phase.DWELL, 1, 1, 20),
    (Phase.EXITING, 1.5, 1, 20.5),
    (Phase.READY, 0, 2, 21),
    (Phase.MOVING, 4, 0, 21),
])
def test_unused_current_target_accounts_for_residual_motion_or_door_service(phase, remaining, dwell, pickup):
    req = Request(1, 0, 5, 9, State.WAITING, 1, False)
    car = CarView(1, 1, 0, phase, remaining, (Stop(1), Stop(5, (1,)), Stop(9, (), (1,))),
                  (), 0, True, dwell, None)
    if phase == Phase.MOVING:
        car = replace(car, position=2.5, direction=-1, boarding_locked=False)
    times = RoutePredictor(Snapshot(6, Settings(), (car,), (req,))).predict(car, car.route)
    assert times.boarded == {1: pickup}
    assert times.alighted == {1: pickup + 14}
