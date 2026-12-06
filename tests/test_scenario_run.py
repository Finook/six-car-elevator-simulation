import json
from dataclasses import replace
from pathlib import Path

import pytest

from src.elevator.run import execute
from src.elevator.model import Passenger
from src.elevator.scenario import load_scenario


ROOT = Path(__file__).resolve().parents[1]


def sample():
    return load_scenario(ROOT / "configs/short-journey.json")


@pytest.mark.parametrize("policy,drained,standby", [("N", 20, None), ("F", 20, None), ("T", 28, 28)])
def test_service_window_and_calendar_tail(policy, drained, standby):
    run = execute(sample(), policy)
    assert run.status == "complete"
    assert (run.journeys[0].registered_s, run.journeys[0].boarded_s, run.journeys[0].completed_s) == (0, 3, 17)
    assert run.service_state.now == run.metrics["completion_s"] == 17
    assert (run.last_standby_arrival_s, run.calendar_empty_s) == (standby, drained)
    assert run.metrics["distance_m"] == 16
    assert run.metrics["empty_distance_m"] == 0
    assert run.metrics["occupied_utilisation"] == pytest.approx(14 / (6 * 17))
    assert (run.metrics["mean_wait_s"], run.metrics["p95_wait_s"], run.metrics["mean_journey_s"]) == (3, 3, 17)
    assert run.metrics["peak_queue"] == 1 and run.metrics["stops"] == 2
    assert run.decision_ns > 0 and run.decision_calls > 0


@pytest.mark.parametrize("cutoff,counts,status", [
    (2.9, (1, 0, 0), "cutoff"), (3, (0, 1, 0), "cutoff"),
    (16.9, (0, 1, 0), "cutoff"), (17, (0, 0, 1), "complete")])
def test_cutoff_on_each_side_of_transfer(cutoff, counts, status):
    run = execute(replace(sample(), cutoff_s=cutoff), "T")
    assert run.service_state.now == run.trace_end_s == cutoff
    assert run.calendar_empty_s is None and run.last_standby_arrival_s is None
    assert tuple(run.metrics[k] for k in ("waiting", "onboard", "completed")) == counts
    assert run.status == status
    assert (run.metrics["mean_wait_s"] is None) == bool(counts[0])
    assert (run.metrics["mean_journey_s"] is not None) == bool(counts[2])
    assert max(e.time for e in run.events) <= cutoff


def test_cutoff_in_motion_counts_partial_loaded_and_empty_distance():
    run = execute(load_scenario(ROOT / "configs/cutoff.json"), "N")
    assert (run.status, run.metrics["waiting"], run.metrics["onboard"]) == ("cutoff", 1, 1)
    assert run.metrics["distance_m"] == 40 and run.metrics["empty_distance_m"] == 32
    assert run.metrics["occupied_utilisation"] == pytest.approx(7 / 60)
    assert [r.state.value for r in run.service_state.requests] == ["onboard", "waiting"]
    assert [c.position for c in run.service_state.cars[:2]] == [3, 9]
    assert run.journeys[1].boarded_s is None


@pytest.mark.parametrize("overrides,reason", [
    ({"cutoff_s": 0.5}, "cutoff_s"), ({"settings": {"speed": -1}}, "speed"),
    ({"settings": {"floors": 2.5}}, "floors"), ({"settings": {"speed": True}}, "speed"),
    ({"settings": {"period": "night"}}, "Period"), ({"typo": 1}, "typo")])
def test_invalid_config_before_run(tmp_path, overrides, reason):
    config = sample().config() | overrides
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match=reason):
        load_scenario(path)


@pytest.mark.parametrize("rows,reason", [
    ("1,0,1,5,75\n1,0,1,2,65", "duplicate"), ("1,0,1,20,75", "floors"),
    ("1,0,1,1,75", "floors"), ("1,1,1,5,75", "arrival_s"),
    ("1,nan,1,5,75", "arrival_s"), ("1,0,1,5,nan", "mass_kg"),
    ("1,0,1", "fields"), ("1,0,1,5,75,6", "fields")])
def test_csv_diagnostics_include_line(tmp_path, rows, reason):
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(sample().config()))
    (tmp_path / "input.csv").write_text("id,arrival_s,origin,destination,mass_kg\n" + rows)
    with pytest.raises(ValueError, match=f"CSV line .*{reason}"):
        load_scenario(path)


def test_empty_cohort_and_lunch_clock():
    cfg = sample()
    run = execute(replace(cfg, passengers=(), cutoff_s=2000,
                          settings=replace(cfg.settings, period="lunch")), "N")
    assert run.status == "complete" and run.service_state.now == 0
    assert run.calendar_empty_s == 1800
    assert run.metrics["completion_s"] is run.metrics["mean_wait_s"] is None


def test_nonreference_sectors_report_before_running():
    cfg = sample()
    cfg = replace(cfg, settings=replace(cfg.settings, floors=8))
    assert execute(cfg, "F").status == "complete"
    with pytest.raises(ValueError, match="19 floors"):
        execute(cfg, "T")


def test_wait_percentile_and_strict_threshold_from_two_boardings():
    cfg = sample()
    cfg = replace(cfg, passengers=(*cfg.passengers, Passenger(2, 0, 1, 5, 75)), cutoff_s=1000,
                  settings=replace(cfg.settings, opening=119, cars=1))
    run = execute(cfg, "N")
    assert [p.boarded_s for p in run.journeys] == [120, 121]
    assert run.metrics["wait_over_120_fraction"] == .5
    assert run.metrics["mean_wait_s"] == 120.5 and run.metrics["p95_wait_s"] == pytest.approx(120.95)
