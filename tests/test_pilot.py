from dataclasses import replace

import pytest

from src.elevator import pilot
from src.elevator.calibration import demand_levels
from src.elevator.export import Version
from src.elevator.model import Event
from src.elevator.run import Journey, execute
from src.elevator.traffic import generate


def test_timing_projections_resume_and_integrity(tmp_path, monkeypatch):
    rates = demand_levels(dict(morning=20, evening=30, lunch_first=20, lunch_second=30))
    version = Version("test", "source")
    report = pilot.profile_runs(tmp_path, version, rates)
    assert len(report["runs"]) == 18
    assert all(r["export_bytes"] > 0 and r["total_s"] >= r["simulation_s"] > 0 for r in report["runs"])
    assert len({r["input_sha256"] for r in report["runs"]}) == 6
    assert pilot.estimate([dict(**r, unit=1) for r in report["runs"]], "unit") == {
        "main_540": 540, "total_2640": 2640, "total_1240": 1240}
    original = pilot.execute
    calls = []

    def trace(scenario, policy):
        calls.append(policy)
        return original(scenario, policy)

    monkeypatch.setattr(pilot, "execute", trace)
    assert pilot.profile_runs(tmp_path, version, rates) == report
    assert calls == []
    next(tmp_path.rglob("input.csv")).write_bytes(b"corrupt")
    pilot.profile_runs(tmp_path, version, rates)
    assert len(calls) == 1


def test_evening_cohorts_and_partial_empty_motion():
    scenario = generate("evening", 10, "timing", 1, level="light")
    run = execute(scenario, "T")
    journeys = (Journey(1, 2, 1, 299, 301, 330), Journey(2, 3, 1, 300, 310, 350),
                Journey(3, 2, 1, 900, None, None))
    events = (Event(298, "departed", 1, 1, target_floor=2), Event(302, "arrived", 1, 2))
    rows = pilot.evening_segments(replace(run, journeys=journeys, events=events))
    assert [r["mean_wait_s"] for r in rows] == [2, 10, None]
    assert [r["empty_m"] for r in rows] == pytest.approx([2, 2, 0])
