"""Write self-contained, verifiable run directories for the GUI and batch runner."""

import csv
import json
import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import uuid4

from .run import Journey, fleet_metrics
from .scenario import digest


ROOT = Path(__file__).resolve().parents[2]
FILES = ("scenario.json", "input.csv", "summary.csv", "cars.csv", "passengers.csv",
         "service-state.json", "events.jsonl")


@dataclass(frozen=True)
class Version:
    commit: str
    source_sha256: str


def code_version():
    folder = Path(__file__).resolve().parent
    files = sorted(folder.glob("*.py"))
    source = b"".join(p.name.encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n") + b"\0"
                      for p in files)
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                         stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = "unavailable"
    return Version(commit, digest(source))


def identity(scenario, policy, version):
    return {"format_version": 1, "policy": policy, "config_sha256": scenario.config_hash,
            "input_sha256": digest(scenario.input_bytes), **asdict(version)}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def write_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def export_run(parent, scenario, run, version):
    parent = Path(parent)
    parent.mkdir(parents=True, exist_ok=True)
    name = f"run-{run.policy}-{uuid4().hex}"
    staging, final = parent / ("." + name), parent / name
    staging.mkdir()
    try:
        key = identity(scenario, run.policy, version)
        summary = {"scenario_id": scenario.name, **key, "status": run.status,
                   "service_end_s": run.service_state.now, **run.metrics,
                   "service_event_count": run.service_event_count, "trace_end_s": run.trace_end_s,
                   "last_standby_arrival_s": run.last_standby_arrival_s,
                   "calendar_empty_s": run.calendar_empty_s, "decision_ns": run.decision_ns,
                   "decision_calls": run.decision_calls}
        full = fleet_metrics(scenario.settings, run.events, run.trace_end_s)
        summary["trace_distance_m"] = sum(c["distance_m"] for c in full)
        summary["trace_empty_distance_m"] = sum(c["empty_distance_m"] for c in full)
        write_csv(staging / "summary.csv", summary.keys(), [summary])
        write_csv(staging / "cars.csv", run.car_metrics[0].keys(), run.car_metrics)
        write_csv(staging / "passengers.csv", Journey.__dataclass_fields__,
                  (asdict(j) for j in run.journeys))
        state = asdict(run.service_state)
        readings = {car.id: car.load_kg for car in run.service_state.cars}
        for event in run.events[:run.service_event_count]:
            if event.car_id is not None and event.load_kg is not None:
                readings[event.car_id] = event.load_kg
        for car in state["cars"]:
            car["scale_kg"] = readings[car["id"]]
        write_json(staging / "service-state.json", state)
        write_json(staging / "scenario.json", scenario.config())
        (staging / "input.csv").write_bytes(scenario.input_bytes)
        with (staging / "events.jsonl").open("w", encoding="utf-8", newline="\n") as output:
            for event in run.events:
                output.write(json.dumps(asdict(event), allow_nan=False) + "\n")
        hashes = {file: digest((staging / file).read_bytes()) for file in FILES}
        write_json(staging / "manifest.json", {**key, "status": run.status, "files": hashes})
        os.rename(staging, final)
    except BaseException:
        shutil.rmtree(staging)
        raise
    return final


def verified_run(parent, scenario, policy, version):
    """Reuse only a published terminal run with its entire export still intact."""
    key = identity(scenario, policy, version)
    for directory in sorted(Path(parent).glob(f"run-{policy}-*")):
        try:
            manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
            if not isinstance(manifest, dict) or any(manifest.get(k) != v for k, v in key.items()):
                continue
            if manifest.get("status") not in ("complete", "cutoff"):
                continue
            if manifest["files"] != {f: digest((directory / f).read_bytes()) for f in FILES}:
                continue
            with (directory / "summary.csv").open(encoding="utf-8", newline="") as stream:
                row, = csv.DictReader(stream)
            if row["status"] == manifest["status"] and all(row[k] == str(v) for k, v in key.items()):
                return directory
        except (ValueError, KeyError, OSError, csv.Error):
            continue
    return None
