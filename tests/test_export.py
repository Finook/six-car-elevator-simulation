import csv
import json
from dataclasses import asdict, replace
from pathlib import Path

from src.elevator.batch import main
from src.elevator.export import Version, export_run, verified_run
from src.elevator.model import Phase
from src.elevator.replay import Replay
from src.elevator.run import execute
from src.elevator.scenario import digest, load_scenario


ROOT = Path(__file__).resolve().parents[1]
VERSION = Version("example-commit", "source-digest")


def test_export_round_trip_and_resume_integrity(tmp_path):
    cfg = load_scenario(ROOT / "configs/cutoff.json")
    run = execute(cfg, "N")
    dest = export_run(tmp_path, cfg, run, VERSION)
    with (dest / "summary.csv").open(newline="") as f:
        summary, = csv.DictReader(f)
    assert summary["input_sha256"] == digest(cfg.input_bytes)
    assert summary["status"] == "cutoff" and summary["completion_s"] == summary["mean_wait_s"] == ""
    assert [summary[k] for k in ("registered", "waiting", "onboard", "completed")] == ["2", "1", "1", "0"]
    assert load_scenario(dest / "scenario.json") == cfg
    assert json.loads((dest / "service-state.json").read_text())["cars"][1]["position"] == 9
    events = [json.loads(s) for s in (dest / "events.jsonl").read_text().splitlines()]
    assert events == [asdict(e) for e in run.events]
    assert verified_run(tmp_path, cfg, "N", VERSION) == dest
    assert verified_run(tmp_path, cfg, "T", VERSION) is None
    assert verified_run(tmp_path, replace(cfg, cutoff_s=9), "N", VERSION) is None
    assert verified_run(tmp_path, replace(cfg, input_bytes=b"other"), "N", VERSION) is None
    assert verified_run(tmp_path, cfg, "N", replace(VERSION, commit="new")) is None
    (dest / "events.jsonl").write_text("")
    assert verified_run(tmp_path, cfg, "N", VERSION) is None
    assert export_run(tmp_path, cfg, run, VERSION) != dest


def test_batch_triplet_reuses_only_verified_outputs(tmp_path):
    args = [str(ROOT / "configs/short-journey.json"), "--output", str(tmp_path), "--resume"]
    main(args)
    main(args)
    exports = sorted(tmp_path.glob("run-*"))
    assert len(exports) == 3
    manifests = [json.loads((p / "manifest.json").read_text()) for p in exports]
    assert {m["policy"] for m in manifests} == {"N", "F", "T"}
    assert len({m["input_sha256"] for m in manifests}) == len({m["config_sha256"] for m in manifests}) == 1
    with (exports[-1] / "summary.csv").open(newline="") as f:
        row, = csv.DictReader(f)
    assert (float(row["distance_m"]), float(row["trace_distance_m"]), float(row["trace_empty_distance_m"])) == (16, 32, 16)


def test_rejection_at_cutoff_preserves_both_scale_and_confirmed_load(tmp_path):
    cfg = load_scenario(ROOT / "configs/short-journey.json")
    config = cfg.config()
    config["settings"].update(cars=1, max_kg=150)
    config["cutoff_s"] = 4.5
    (tmp_path / "test.json").write_text(json.dumps(config))
    (tmp_path / "input.csv").write_text("id,arrival_s,origin,destination,mass_kg\n1,0,1,5,80\n2,0,1,5,90\n")
    cfg = load_scenario(tmp_path / "test.json")
    run = execute(cfg, "F")
    rp = Replay(run)
    rp.seek(4.5)
    assert rp.cars[0].phase == Phase.EXITING and rp.cars[0].load_kg == 170
    dest = export_run(tmp_path, cfg, run, VERSION)
    state = json.loads((dest / "service-state.json").read_text())
    car, = state["cars"]
    assert (car["load_kg"], car["scale_kg"], car["onboard"]) == (80, 170, [1])
    assert (run.metrics["waiting"], run.metrics["onboard"], run.metrics["rejections"]) == (1, 1, 1)
