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


def test_switching_profile_and_truncated_mass_sample():
    people = generate("lunch", 12000, "timing", 7, level="high").passengers
    for half, expected in ((0, (0.2, 0.6)), (1, (0.6, 0.2))):
        group = [p for p in people if int(p.arrival // 1800) == half]
        assert len(group) == pytest.approx(6000, abs=400)
        assert mean(p.origin == 1 for p in group) == pytest.approx(expected[0], abs=0.03)
        assert mean(p.destination == 1 for p in group) == pytest.approx(expected[1], abs=0.03)
    masses = [p.mass for p in people]
    assert mean(masses) == pytest.approx(75.3, abs=0.75)
    assert pstdev(masses) == pytest.approx(14.4, abs=0.75)
    assert min(masses) > 40 and max(masses) < 120


def test_formal_seed_namespace_is_unique_and_disjoint_from_calibration():
    def seed(profile, purpose, repeat, level=None):
        return generate(profile, 1, purpose, repeat, level=level).traffic["seed"]

    official = {seed(p, "formal", i, level) for p in ("morning", "evening", "lunch")
                for level in ("light", "high") for i in range(1, 31)}
    calibration = {seed(p, purpose, i) for p in MIXES
                   for purpose in ("search", "pilot", "check") for i in range(1, 6)}
    assert len(official) == 180 and len(calibration) == 60
    assert official.isdisjoint(calibration)
