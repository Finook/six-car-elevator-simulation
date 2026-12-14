"""Independent timing and evening start-up diagnostics at provisional rates."""

from dataclasses import asdict
from statistics import fmean
from time import perf_counter

from .checkpoint import cached, publish, save
from .clock import elapsed
from .export import Version, export_run, verified_run
from .run import execute, fleet_metrics
from .scenario import POLICIES, digest
from .traffic import generate


def evening_segments(run):
    """Group waits by registration time and empty metres by movement time."""
    rows = []
    previous_distance = 0.0
    for left, right in ((0, 300), (300, 900), (900, 3600)):
        group = [j for j in run.journeys if left <= j.registered_s < right]
        waits = [elapsed(j.boarded_s, j.registered_s) for j in group if j.boarded_s is not None]
        events = [e for e in run.events if e.time <= right]
        cars = fleet_metrics(run.service_state.settings, events, right)
        distance = sum(car["empty_distance_m"] for car in cars)
        rows.append(dict(from_s=left, until_s=right, arrivals=len(group), boarded=len(waits),
                         mean_wait_s=fmean(waits) if waits and len(waits) == len(group) else None,
                         empty_m=distance - previous_distance))
        previous_distance = distance
    return rows


def estimate(rows, field):
    """Project serial cost using baseline timings as proxies for changed settings."""
    main = extra = 0.0
    for row in rows:
        value = row[field]
        main += 30 * value
        if row["level"] == "high":
            variants = 6
            if row["policy"] in ("F", "T"):
                variants += 2
            if row["policy"] == "T" and row["period"] != "lunch":
                variants += 2
            extra += variants * value
    return {"main_540": main, "total_2640": main + 30 * extra, "total_1240": main + 10 * extra}


def timed_run(parent, version, scenario, policy, level):
    start = perf_counter()
    run = execute(scenario, policy)
    simulation = perf_counter() - start
    dest = export_run(parent, scenario, run, version)
    total = perf_counter() - start
    result = dict(period=scenario.settings.period.value, level=level,
                  policy=policy, status=run.status, input_sha256=digest(scenario.input_bytes),
                  simulation_s=simulation, total_s=total, decision_ns=run.decision_ns,
                  export_bytes=sum(p.stat().st_size for p in dest.iterdir()),
                  export_dir=dest.name, metrics=run.metrics)
    if result["period"] == "evening":
        result["segments"] = evening_segments(run)
    return result


def profile_runs(folder, version, rates):
    rows = []
    for period, levels in rates.items():
        for level, rate in levels.items():
            scenario = generate(period, rate, "timing", 1, level=level)
            for policy in POLICIES:
                parent = folder / "timing" / scenario.name / policy
                path = parent / "record.json"
                key = dict(config_sha256=scenario.config_hash, source_sha256=version.source_sha256,
                           input_sha256=digest(scenario.input_bytes), policy=policy)
                entry = cached(path, key)
                if entry:
                    prior = Version(entry["commit"], version.source_sha256)
                    valid = verified_run(parent, scenario, policy, prior)
                    if valid and valid.name == entry["result"]["export_dir"]:
                        rows.append(entry["result"])
                        print(f"{scenario.name} {policy} reused", flush=True)
                        continue
                print(f"{scenario.name} {policy} timing", flush=True)
                result = timed_run(parent, version, scenario, policy, level)
                save(path, key, version.commit, {"result": result})
                rows.append(result)
    report = {"version": asdict(version), "provisional_rates_per_hour": rates, "runs": rows,
              "estimated_serial_seconds": estimate(rows, "total_s"),
              "estimated_export_bytes": estimate(rows, "export_bytes")}
    publish(folder / "timing.json", report)
    print(f"Timing summary: {folder / 'timing.json'}", flush=True)
    return report
