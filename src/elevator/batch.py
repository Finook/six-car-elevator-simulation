"""Run one or more saved inputs under selected policies."""

import argparse
from pathlib import Path

from .export import code_version, export_run, verified_run
from .run import execute
from .scenario import POLICIES, load_scenario


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenarios", nargs="+", type=Path, metavar="SCENARIO.json")
    parser.add_argument("--policies", nargs="+", choices=POLICIES, default=list(POLICIES))
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    parser.add_argument("--resume", action="store_true", help="reuse verified terminal runs")
    args = parser.parse_args(argv)
    version = code_version()
    try:
        for path in args.scenarios:
            scenario = load_scenario(path)
            for policy in args.policies:
                scenario.check_policy(policy)
            for policy in dict.fromkeys(args.policies):
                if args.resume and (found := verified_run(args.output, scenario, policy, version)):
                    print(f"{scenario.name} {policy} reused {found}", flush=True)
                    continue
                run = execute(scenario, policy)
                dest = export_run(args.output, scenario, run, version)
                print(f"{scenario.name} {policy} {run.status} {dest}", flush=True)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
