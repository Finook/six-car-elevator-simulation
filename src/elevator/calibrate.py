"""Run or resume the independent stage-five F calibration from the repository root."""

import argparse
import json
import os
import platform
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from .calibration import REPLICATES, Grid, Window, demand_levels, measure, passes, search
from .export import code_version, write_csv, write_json
from .scenario import digest
from .traffic import MIXES, generate


def checksum(value):
    return digest(json.dumps(value, sort_keys=True, allow_nan=False).encode())


def publish(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{uuid4().hex}.tmp")
    write_json(temp, value)
    os.replace(temp, path)


def cached(path, key):
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        data = record["data"]
        if data["key"] == key and record["sha256"] == checksum(data):
            return data
    except (ValueError, KeyError, OSError, TypeError):
        pass
    return None


def save(path, key, commit, result):
    data = {"key": key, "commit": commit, "finished_utc": datetime.now(timezone.utc).isoformat(),
            **result}
    publish(path, {"sha256": checksum(data), "data": data})
    return data


def environment(grid, version):
    return {"grid": asdict(grid), "source_sha256": version.source_sha256,
            "python": platform.python_version(), "implementation": platform.python_implementation()}


def trial(job):
    folder, version, plan, profile, purpose, rate, rep = job
    s = generate(profile, rate, purpose, rep)
    path = folder / profile / f"{purpose}-{rate}-{rep}.json"
    key = {"plan": plan, "scenario": s.config(), "input_sha256": digest(s.input_bytes),
           "policy": "F"}
    data = cached(path, key)
    if data is not None:
        try:
            return Window(**data["counts"]), data, True
        except (KeyError, ValueError, TypeError):
            pass
    start = perf_counter()
    w = measure(s)
    data = save(path, key, version.commit, {"counts": asdict(w), "elapsed_s": perf_counter() - start})
    return w, data, False


def evaluate_rate(folder, version, plan, profile, purpose, rate, mapper, rows):
    jobs = [(folder, version, plan, profile, purpose, rate, i) for i in REPLICATES]
    print(f"{profile} {purpose} {rate}/h", flush=True)
    results = list(mapper(trial, jobs))
    windows = []
    for i, (w, data, reused) in zip(REPLICATES, results, strict=True):
        windows.append(w)
        rows.append(dict(profile=profile, purpose=purpose, rate_per_hour=rate, replicate=i,
                         **asdict(w), growth=w.growth, passed=w.passed, elapsed_s=data["elapsed_s"],
                         input_sha256=data["key"]["input_sha256"], commit=data["commit"]))
    ok = passes(windows)
    print(f"  {sum(w.passed for w in windows)}/5 passed, "
          f"{sum(r[2] for r in results)} reused", flush=True)
    return ok


def calibrate(folder, version, grid, mapper, first_rate=False):
    plan = environment(grid, version)
    folder = folder / checksum(plan)[:16]
    publish(folder / "plan.json", plan)
    rows, results = [], {}
    for profile in MIXES:
        def evaluate(purpose, rate):
            return evaluate_rate(folder, version, plan, profile, purpose, rate, mapper, rows)

        if first_rate:
            evaluate("search", grid.start_per_hour)
            return None
        try:
            results[profile] = search(grid, evaluate)
        except ValueError as exc:
            raise ValueError(f"{profile}: {exc}") from exc
        print(profile, results[profile], flush=True)

    rates = {p: result["candidate_per_hour"] for p, result in results.items()}
    summary = {"plan": plan, "mixtures": results, "provisional_rates_per_hour": demand_levels(rates),
               "review_required": any(r["review_required"] for r in results.values())}
    write_csv(folder / "trials.csv", rows[0].keys(), rows)
    summary["trials_sha256"] = digest((folder / "trials.csv").read_bytes())
    publish(folder / "summary.json", summary)
    print(f"Calibration summary: {folder / 'summary.json'}", flush=True)
    if summary["review_required"]:
        print("Independent checks disagree with the search boundary. Review before freezing.")
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, default=Path("configs/calibration.json"))
    parser.add_argument("--output", type=Path, default=Path("outputs/calibration"))
    parser.add_argument("--workers", type=int, choices=REPLICATES, default=1)
    parser.add_argument("--first-rate", action="store_true",
                        help="only run the first morning rate as a restart check")
    args = parser.parse_args(argv)
    try:
        grid = Grid(**json.loads(args.grid.read_text(encoding="utf-8-sig")))
        version = code_version()
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            calibrate(args.output, version, grid, pool.map, args.first_rate)
    except (ValueError, TypeError, OSError) as exc:
        parser.exit(2, f"Calibration stopped: {exc}\n")


if __name__ == "__main__":
    main()
