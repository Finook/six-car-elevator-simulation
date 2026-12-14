"""End-to-end regressions for the stage 4 decimal time audit."""

import json
from dataclasses import replace

import pytest

from src.elevator.controllers import FixedServiceCost, TimeAdaptive
from src.elevator.engine import Engine
from src.elevator.model import Passenger, Period, Settings
from src.elevator.prediction import RoutePredictor
from src.elevator.replay import Replay
from src.elevator.run import execute
from src.elevator.scenario import POLICIES, load_scenario


def simulate(tmp_path, policy, times, *, cutoff=500, opening=2):
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps({
        "scenario_id": "boundary", "settings": {"opening": opening},
        "passengers": "input.csv", "arrivals_until_s": 10, "cutoff_s": cutoff,
    }), encoding="utf-8")
    rows = [f"{i},{t},1,5,75" for i, t in enumerate(times, 1)]
    (tmp_path / "input.csv").write_text(
        "id,arrival_s,origin,destination,mass_kg\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return execute(load_scenario(path), policy)


@pytest.mark.parametrize("policy", POLICIES)
def test_inclusive_cutoff(tmp_path, policy):
    assert simulate(tmp_path, policy, [0], cutoff=17).status == "complete"
    shifted = simulate(tmp_path, policy, [0.06], cutoff=17.06)
    assert shifted.status == "complete"
    assert shifted.journeys[0].completed_s == 17.06
    assert shifted.metrics["mean_journey_s"] == 17
    for earlier in (17.059999, 17.059999999):
        assert simulate(tmp_path, policy, [0.06], cutoff=earlier).status == "cutoff"


@pytest.mark.parametrize("policy", POLICIES)
def test_lock_before_registration(tmp_path, policy):
    ref = simulate(tmp_path, policy, [0, 2])
    shifted = simulate(tmp_path, policy, [0.28, 2.28])
    assert ref.journeys[1].boarded_s == (9 if policy == "T" else 5)
    assert shifted.journeys[1].boarded_s == (9.28 if policy == "T" else 5.28)
    kinds = [e.kind for e in shifted.events if e.time == 2.28]
    assert kinds.index("boarding_list_locked") < kinds.index("registered")
    earlier = simulate(tmp_path, policy, [0.28, 2.279999999])
    assert earlier.journeys[1].boarded_s == 4.28


@pytest.mark.parametrize("policy", POLICIES)
def test_strict_long_wait(tmp_path, policy):
    assert simulate(tmp_path, policy, [0], opening=119).metrics["wait_over_120_fraction"] == 0
    for opening in (119.000001, 119.000000001):
        late = simulate(tmp_path, policy, [8.3], opening=opening)
        assert late.metrics["wait_over_120_fraction"] == 1
        assert any(e.kind == "recovery_eligible" and e.time == 128.3 for e in late.events)
    run = simulate(tmp_path, policy, [8.3], opening=119)
    assert run.journeys[0].boarded_s == 128.3
    assert not any(e.kind == "recovery_eligible" for e in run.events)
    assert run.metrics["wait_over_120_fraction"] == 0
    assert run.metrics["mean_wait_s"] == run.metrics["p95_wait_s"] == 120


def test_partial_phases_and_irrational_travel_predict_the_same_tick():
    cfg = Settings(cars=1, opening=1.6, closing=2.4)
    engine = Engine([Passenger(1, 0.28, 1, 3, 75)], FixedServiceCost(), cfg)
    # Departure at 6.28 s, then 2 * sqrt(8) s of motion and 2.6 s for opening and alighting.
    for at in (0.6, 2.4, 3.1, 4.9, 7.4, 11.936854248, 12.8, 14.536854248):
        engine.run(until=at)
        snapshot = engine.snapshot()
        car, = snapshot.cars
        predicted = RoutePredictor(snapshot).predict(car, car.route)
        assert predicted.alighted[1] == 14.536854249
    assert engine.counts() == (0, 1, 0)
    engine.run(until=14.536854249)
    assert engine.timestamps(1) == (0.28, 2.88, 14.536854249)
    assert engine.counts() == (0, 0, 1)


def test_replay_seeks_both_sides_of_last_alighting(tmp_path):
    run = simulate(tmp_path, "T", [0.06])
    replay = Replay(run)
    for at, done in ((17.06, 1), (17.059999999, 0), (17.06 - 1e-12, 1)):
        replay.seek(at)
        assert replay.completed == done
        assert (replay.cursor == run.service_event_count) == bool(done)


def test_lunch_switch_groups_physics_and_registration():
    cfg = Settings(cars=1, period=Period.LUNCH, opening=1.6)
    # The one-car standby target is floor 10. Opening finishes at the mode change.
    people = [Passenger(1, 1798.4, 10, 5, 75), Passenger(2, 1800, 10, 5, 75)]
    engine = Engine(people, TimeAdaptive(), cfg)
    engine.run(until=1799.999999999)
    assert engine.next_time() == 1800
    engine.step()
    assert [e.kind for e in engine.events if e.time == 1800][:4] == [
        "opened", "boarding_list_locked", "registered", "lunch_switch"]
    assert engine.snapshot().cars[0].route[0].pickups == (1,)


def test_rounding_preserves_raw_input_and_enforces_arrival_window(tmp_path):
    simulate(tmp_path, "N", [0.2800000001])
    path = tmp_path / "scenario.json"
    cfg = load_scenario(path)
    assert cfg.input_bytes == (tmp_path / "input.csv").read_bytes()
    assert b"0.2800000001" in cfg.input_bytes
    run = execute(replace(cfg, cutoff_s=17.2799999999), "N")
    assert run.journeys[0].registered_s == 0.28
    assert run.service_state.now == 17.28 and run.status == "complete"
    with pytest.raises(ValueError, match="arrival_s"):
        simulate(tmp_path, "N", [9.9999999999])


@pytest.mark.parametrize("field", ["opening", "closing", "transfer", "recovery_wait", "dwell"])
def test_positive_duration_cannot_disappear_on_clock(field):
    with pytest.raises(ValueError, match=field):
        Settings(**{field: 1e-10})
