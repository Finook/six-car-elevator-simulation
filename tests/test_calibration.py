import pytest

from src.elevator.calibration import Grid, Window, demand_levels, measure, passes, search
from src.elevator.model import Settings
from src.elevator.scenario import Scenario, read_passengers


def test_window_events_at_both_boundaries_and_preexisting_journeys():
    # The first 1->5 trip ends exactly at 1800. The second starts at 1800.
    # The third ends at 5400. The last two are onboard and waiting at cutoff.
    raw = (b"id,arrival_s,origin,destination,mass_kg\n"
           b"1,1783,1,5,75\n2,1800,1,5,75\n3,5383,1,5,75\n"
           b"4,5396,1,5,75\n5,5399.999999999,1,5,75\n")
    people = read_passengers(raw, Settings(), 5400)
    s = Scenario("boundary", Settings(), 5400, 5400, people, raw, {})
    assert measure(s) == Window(3, 2, 1, 0, 1, 1)


def test_five_separate_passes_and_exact_threshold():
    exact = Window(100, 95, 0, 1, 4, 2)
    assert exact.growth == 5 and exact.passed
    assert passes([exact] * 5)
    assert not passes([Window(100, 100, 0, 0, 0, 0)] * 4 + [Window(100, 75, 0, 0, 25, 0)])
    assert Window(10, 11, 1, 1, 1, 0).passed
    with pytest.raises(ValueError, match="five"):
        passes([exact] * 4)


@pytest.mark.parametrize("counts", [(100, 95, 0, 0, 4, 0), (0, 0, 0, 0, 0, 0),
                                    (1, 2, 0, 0, -1, 0)])
def test_invalid_window(counts):
    with pytest.raises(ValueError):
        Window(*counts)


@pytest.mark.parametrize("check_limit, review", [(730, False), (720, True), (740, True)])
def test_search_first_failure_and_independent_checks(check_limit, review):
    calls = []

    def evaluate(stage, rate):
        calls.append((stage, rate))
        if stage == "check":
            return rate <= check_limit
        return rate <= 730 or rate == 750

    result = search(Grid(600, 900, 100, 10), evaluate)
    assert result["candidate_per_hour"] == 730 and result["review_required"] is review
    assert calls == ([("search", r) for r in (600, 700, 800, 710, 720, 730, 740)]
                     + [("check", r) for r in (720, 730, 740)])


@pytest.mark.parametrize("verdict", [True, False])
def test_missing_bracket(verdict):
    with pytest.raises(ValueError, match="bracket"):
        search(Grid(600, 900, 100, 10), lambda *_: verdict)


def test_coarse_endpoint_reused_and_lunch_lower_reference():
    calls = []

    def evaluate(stage, rate):
        calls.append((stage, rate))
        return rate < 700

    result = search(Grid(600, 800, 100, 10), evaluate)
    assert result["candidate_per_hour"] == 690
    assert len(set(calls)) == len(calls)
    assert demand_levels(dict(morning=900, evening=800, lunch_first=760, lunch_second=710)) == {
        "morning": {"light": 450, "high": 810},
        "evening": {"light": 400, "high": 720},
        "lunch": {"light": 355, "high": 639}}
