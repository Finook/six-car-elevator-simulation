"""End-to-end regressions for the stage 4 decimal time audit."""

import json

import pytest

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
