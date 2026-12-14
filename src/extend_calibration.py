"""Carry verified F trials into a grid with a higher ceiling only."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

from .elevator.calibrate import environment
from .elevator.calibration import REPLICATES, WARMUP, Grid, Window
from .elevator.checkpoint import cached, checksum, publish
from .elevator.export import code_version
from .elevator.scenario import digest
from .elevator.traffic import MIXES, generate


def extend(source, grid):
    old = json.loads((source / "plan.json").read_text(encoding="utf-8"))
    prior = Grid(**old["grid"])
    version = code_version()
    if source.name != checksum(old)[:16] or old != environment(prior, version):
        raise ValueError("source plan, Python or simulation code differs")
    if grid.limit_per_hour <= prior.limit_per_hour or replace(grid, limit_per_hour=prior.limit_per_hour) != prior:
        raise ValueError("only an increase of the upper limit is permitted")
    plan = environment(grid, version)
    target = source.parent / checksum(plan)[:16]
    records = []
    for path in sorted(source.glob("*/*.json")):
        profile = path.parent.name
        if profile not in MIXES:
            continue
        purpose, rate, rep = path.stem.split("-")
        rate, rep = int(rate), int(rep)
        if purpose not in ("search", "check") or rep not in REPLICATES or rate > prior.limit_per_hour:
            raise ValueError(f"unexpected trial: {path}")
        scenario = generate(profile, rate, purpose, rep)
        key = dict(plan=old, scenario=scenario.config(), input_sha256=digest(scenario.input_bytes),
                   policy="F")
        data = cached(path, key)
        if data is None:
            raise ValueError(f"invalid source record: {path}")
        window = Window(**data["counts"])
        arrivals = sum(p.arrival > WARMUP for p in scenario.passengers)
        if window.arrivals != arrivals or window.start_waiting + window.start_onboard > len(scenario.passengers) - arrivals:
            raise ValueError(f"inconsistent window: {path}")
        relative = path.relative_to(source)
        record = {**data, "key": {**key, "plan": plan},
                  "origin": dict(plan_id=source.name, path=relative.as_posix(), data_sha256=checksum(data))}
        dest = target / relative
        if dest.exists() and cached(dest, record["key"]) != record:
            raise ValueError(f"refusing to overwrite a different record: {dest}")
        records.append((dest, record))
    if not records:
        raise ValueError("no source trials")
    publish(target / "plan.json", plan)
    for dest, record in records:
        if not dest.exists():
            publish(dest, {"sha256": checksum(record), "data": record})
    publish(target / "extension.json", dict(source_plan=old, target_plan=plan, reused=len(records)))
    return target, len(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--grid", type=Path, default=Path("configs/calibration.json"))
    args = parser.parse_args()
    destination, count = extend(args.source, Grid(**json.loads(args.grid.read_text(encoding="utf-8-sig"))))
    print(f"{count} verified trials available in {destination}")
