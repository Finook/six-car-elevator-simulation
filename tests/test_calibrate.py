import json
from dataclasses import replace

import pytest

from src.elevator import calibrate
from src.elevator.calibration import Grid, Window
from src.elevator.export import Version
from src.elevator.scenario import digest


VERSION = Version("commit1", "source1")
GRID = Grid(20, 40, 10, 5)
PASS = Window(100, 95, 0, 0, 5, 0)
FAIL = Window(100, 94, 0, 0, 6, 0)


def test_resume_source_checks_and_corruption(tmp_path, monkeypatch):
    job = (tmp_path, VERSION, calibrate.environment(GRID, VERSION), "morning", "search", 100, 1)
    w, data, reused = calibrate.trial(job)
    assert not reused and w.passed
    assert calibrate.trial(job) == (w, data, True)
    path, = tmp_path.rglob("*.json")
    monkeypatch.setattr(calibrate, "measure", lambda s: FAIL)
    record = json.loads(path.read_text())
    record["data"]["counts"]["arrivals"] += 1
    path.write_text(json.dumps(record))
    assert calibrate.trial(job)[0] == FAIL
    path.write_text("{")
    assert not calibrate.trial(job)[2]
    assert calibrate.trial(job)[2]
    new = replace(VERSION, source_sha256="source2")
    changed = (tmp_path, new, calibrate.environment(GRID, new), *job[3:])
    assert not calibrate.trial(changed)[2]


def test_interrupted_grid_completes_from_saved_seeds(tmp_path, monkeypatch):
    calls = []

    def fake(s):
        calls.append(s.traffic["seed"])
        if len(calls) == 4:
            raise RuntimeError("interrupted")
        return PASS if s.traffic["rate_per_hour"] < 30 else FAIL

    monkeypatch.setattr(calibrate, "measure", fake)
    with pytest.raises(RuntimeError, match="interrupted"):
        calibrate.calibrate(tmp_path, VERSION, GRID, map)
    assert len(list(tmp_path.rglob("search-*.json"))) == 3
    assert not list(tmp_path.rglob("summary.json"))
    result = calibrate.calibrate(tmp_path, VERSION, GRID, map)
    assert not result["review_required"]
    assert len(calls) == 4 * 6 * 5 + 1
    assert result["provisional_rates_per_hour"]["lunch"] == {"light": 12.5, "high": 22.5}
    csv, = tmp_path.rglob("trials.csv")
    assert result["trials_sha256"] == digest(csv.read_bytes())
    assert len(csv.read_text().splitlines()) == 121
    assert calibrate.calibrate(tmp_path, VERSION, GRID, map) == result
    assert len(calls) == 121


def test_conflicting_check_is_flagged(tmp_path, monkeypatch):
    def fake(s):
        return PASS if s.traffic["rate_per_hour"] < 30 or "/check/" in s.traffic["seed"] else FAIL

    monkeypatch.setattr(calibrate, "measure", fake)
    result = calibrate.calibrate(tmp_path, VERSION, GRID, map)
    assert result["review_required"]
    assert result["mixtures"]["morning"]["candidate_per_hour"] == 25


def test_cli_connects_summary_to_timing(tmp_path, monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace

    grid = tmp_path / "test-grid.json"
    grid.write_text(json.dumps(vars(GRID)))
    monkeypatch.setattr(calibrate, "ProcessPoolExecutor",
                        lambda **kw: nullcontext(SimpleNamespace(map=map)))
    monkeypatch.setattr(calibrate, "code_version", lambda: VERSION)
    monkeypatch.setattr(calibrate, "measure",
                        lambda s: PASS if s.traffic["rate_per_hour"] < 30 else FAIL)
    args = ["--grid", str(grid), "--output", str(tmp_path), "--timing"]
    calibrate.main(args)
    summary, = tmp_path.rglob("summary.json")
    timing = json.loads(summary.with_name("timing.json").read_text())
    assert timing["provisional_rates_per_hour"] == json.loads(summary.read_text())["provisional_rates_per_hour"]
    assert len(timing["runs"]) == 18
    with pytest.raises(SystemExit):
        calibrate.main(args + ["--first-rate"])
