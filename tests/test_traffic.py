import json
from statistics import mean, pstdev

import pytest

from src.elevator.model import Period
from src.elevator.scenario import load_scenario
from src.elevator.traffic import MIXES, generate, mixture


def test_shared_loader_and_replayable_seed(tmp_path):
    s = generate("lunch", 500, "timing", 1, level="light")
    assert s == generate("lunch", 500, "timing", 1, level="light")
    (tmp_path / "input.csv").write_bytes(s.input_bytes)
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(s.config()), encoding="utf-8")
    assert load_scenario(path) == s
    assert s.settings.period == Period.LUNCH
    assert s.arrivals_until_s == 3600 and s.cutoff_s == 10800
    assert all(0 <= p.arrival < 3600 for p in s.passengers)
    assert mixture("lunch", 1799.999999999) == (20, 60, 20)
    assert mixture("lunch", 1800) == (60, 20, 20)
    for p in s.passengers:
        assert 40 <= p.mass <= 120


def test_stream_separation_and_common_random_numbers():
    samples = [generate("morning", 400, purpose, 1, level=level)
               for purpose, level in [("pilot", None), ("search", None), ("check", None),
                                      ("formal", "light"), ("formal", "high"), ("timing", "high")]]
    assert len({s.input_bytes for s in samples}) == len(samples)
    assert len({s.traffic["seed"] for s in samples}) == len(samples)
    base = samples[1]
    assert base.input_bytes != generate("morning", 400, "search", 2).input_bytes
    faster = generate("morning", 800, "search", 1)
    heavier = generate("morning", 400, "search", 1, location=90)
    assert base.input_bytes != heavier.input_bytes
    assert len(base.passengers) == len(heavier.passengers) < len(faster.passengers)
    for a, b, c in zip(base.passengers, faster.passengers, heavier.passengers):
        assert abs(a.arrival - b.arrival * 2) < 2e-9
        assert a.arrival == c.arrival and a.mass == b.mass
        assert a.origin == b.origin == c.origin
        assert a.destination == b.destination == c.destination


@pytest.mark.parametrize("profile", MIXES)
def test_stationary_generation(profile):
    s = generate(profile, 6000, "pilot", 1)
    assert s.arrivals_until_s == s.cutoff_s == 5400
    people = s.passengers
    assert abs(len(people) - 9000) < 500
    gaps = [b.arrival - a.arrival for a, b in zip(people, people[1:])]
    assert mean(gaps) == pytest.approx(0.6, abs=0.04)
    assert pstdev(gaps) == pytest.approx(0.6, abs=0.06)
    assert all(0 <= p.arrival < 5400 and 1 <= p.origin <= 19
               and 1 <= p.destination <= 19 and p.origin != p.destination
               and 40 <= p.mass <= 120 for p in people)
    for group in (people[:3000], people[3000:]):
        incoming = sum(p.origin == 1 for p in group)
        outgoing = sum(p.destination == 1 for p in group)
        counts = incoming, outgoing, len(group) - incoming - outgoing
        for n, percent in zip(counts, MIXES[profile]):
            assert abs(n / len(group) - percent / 100) < 0.04


@pytest.mark.parametrize("args", [("lunch", 1, "search", 1), ("morning", 0, "pilot", 1),
                                  ("evening", 1, "formal", 1), ("morning", 1, "check", 0)])
def test_invalid_generation(args):
    with pytest.raises(ValueError):
        generate(*args)
