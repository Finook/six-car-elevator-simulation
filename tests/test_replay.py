from dataclasses import replace
from pathlib import Path

import pytest

from src.elevator.engine import Engine
from src.elevator.model import Passenger, Phase
from src.elevator.replay import Replay
from src.elevator.run import execute
from src.elevator.scenario import POLICIES, load_scenario


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("policy", POLICIES)
@pytest.mark.parametrize("config", ["short-journey", "cutoff"])
def test_replay_matches_live_engine_at_events_and_between_them(policy, config):
    cfg = load_scenario(ROOT / f"configs/{config}.json")
    run = execute(cfg, policy)
    engine = Engine(cfg.passengers, POLICIES[policy](), cfg.settings)
    replay = Replay(run)
    times = sorted({e.time for e in run.events} | {0.1, 2.9, 7.4, run.trace_end_s})
    for at in times:
        engine.run(until=at)
        replay.seek(at)
        snapshot = engine.snapshot()
        assert (replay.queues.total(), sum(c.onboard for c in replay.cars), replay.completed) == engine.counts()
        for display, live in zip(replay.cars, snapshot.cars, strict=True):
            assert display.position(cfg.settings, at) == pytest.approx(live.position)
            assert (display.phase, display.onboard, display.load_kg) == (live.phase, len(live.onboard), live.load_kg)
    assert tuple(engine.events) == run.events
    replay.seek(0)
    replay.seek(run.service_state.now)
    assert replay.cursor == run.service_event_count


def test_passenger_completion_standby_and_calendar_are_separate():
    cfg = load_scenario(ROOT / "configs/short-journey.json")
    cfg = replace(cfg, cutoff_s=1850, settings=replace(cfg.settings, period="lunch"))
    run = execute(cfg, "N")
    assert (run.metrics["completion_s"], run.last_standby_arrival_s, run.calendar_empty_s) == (17, None, 1800)
    run = execute(replace(cfg, cutoff_s=1790), "T")
    assert run.metrics["completion_s"] < run.last_standby_arrival_s < run.trace_end_s == 1790
    assert run.calendar_empty_s is None


def test_three_distinct_finite_milestones():
    cfg = load_scenario(ROOT / "configs/short-journey.json")
    people = (*cfg.passengers, Passenger(2, 100, 5, 1, 75))
    run = execute(replace(cfg, passengers=people, arrivals_until_s=101, cutoff_s=130), "T")
    assert (run.last_standby_arrival_s, run.metrics["completion_s"], run.calendar_empty_s) == (28, 125, 128)


def test_six_simultaneous_departures_replay_each_passenger_once():
    cfg = load_scenario(ROOT / "configs/six-car-morning.json")
    rp = Replay(execute(cfg, "T"))
    for at in sorted({e.time for e in rp.run.events} | {7}):
        rp.seek(at)
        assert rp.queues.total() + sum(c.onboard for c in rp.cars) + rp.completed == 6
        if at == 7:
            assert all(c.phase == Phase.MOVING and c.onboard == 1 and c.load_kg == 75 for c in rp.cars)
            assert all(c.position(cfg.settings, at) == pytest.approx(1.125) for c in rp.cars)
    assert rp.completed == 6
