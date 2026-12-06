import pytest

from src.elevator.engine import Engine
from src.elevator.model import Assignment, Passenger, Settings


class FirstTrip:
    def choose_assignment(self, snapshot, request):
        return Assignment(1, 0, 1)


@pytest.mark.parametrize(("floors", "seconds"), [(0, 0), (1, 4), (4, 8), (18, 22)])
def test_rest_to_rest(floors, seconds):
    assert Settings().travel_time(1, 1 + floors) == seconds
    assert Settings().travel_time(1 + floors, 1) == seconds


def test_single_trip_conserves_passengers_at_each_timestamp():
    engine = Engine([Passenger(1, 0, 1, 5, 75)], FirstTrip(), Settings(cars=1))
    while engine.step():
        assert sum(engine.counts()) == 1
        car = engine.snapshot().cars[0]
        assert engine.counts()[1] == len(car.onboard)
        assert car.load_kg == 75 * len(car.onboard)
    assert engine.timestamps(1) == (0, 3, 17)
    assert engine.counts() == (0, 0, 1)
    assert [(e.kind, e.time, e.floor) for e in engine.events
            if e.kind in {"boarded", "closed", "departed", "arrived", "completed"}] == [
        ("boarded", 3, 1), ("closed", 6, 1), ("departed", 6, 1),
        ("arrived", 14, 5), ("completed", 17, 5), ("closed", 20, 5)]
