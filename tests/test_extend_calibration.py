from dataclasses import replace

import pytest

from src.elevator import calibrate
from src.elevator.calibration import Grid
from src.elevator.checkpoint import checksum, publish
from src.elevator.export import code_version
from src.extend_calibration import extend


def test_extension_reuses_only_verified_trials_and_preserves_source(tmp_path, monkeypatch):
    version = code_version()
    old = Grid(100, 200, 50, 10)
    new = replace(old, limit_per_hour=300)
    plan = calibrate.environment(old, version)
    source = tmp_path / checksum(plan)[:16]
    publish(source / "plan.json", plan)
    job = (source, version, plan, "evening", "search", 100, 1)
    window, original, _ = calibrate.trial(job)
    path = source / "evening/search-100-1.json"
    before = path.read_bytes()
    with pytest.raises(ValueError, match="only an increase"):
        extend(source, replace(new, fine_step=5))
    target, count = extend(source, new)
    assert count == 1 and target != source and path.read_bytes() == before
    assert extend(source, new) == (target, 1)
    monkeypatch.setattr(calibrate, "measure", lambda s: pytest.fail("unexpected simulation"))
    w, data, reused = calibrate.trial((target, version, calibrate.environment(new, version), *job[3:]))
    assert reused and w == window
    assert data["origin"]["data_sha256"] == checksum(original)
    assert data["finished_utc"] == original["finished_utc"]
    other = target / "evening/search-100-1.json"
    other.write_text("{}")
    with pytest.raises(ValueError, match="refusing"):
        extend(source, new)
    path.write_text("{}")
    with pytest.raises(ValueError, match="invalid source"):
        extend(source, new)


def test_extension_rejects_incompatible_environment(tmp_path):
    old = Grid(100, 200, 50, 10)
    plan = {**calibrate.environment(old, code_version()), "source_sha256": "other"}
    source = tmp_path / checksum(plan)[:16]
    publish(source / "plan.json", plan)
    with pytest.raises(ValueError, match="simulation code differs"):
        extend(source, replace(old, limit_per_hour=300))
