"""Spawn-safe worker; private passenger inputs stay outside the Tk process."""

from .export import code_version, export_run
from .run import execute
from .scenario import POLICIES, load_scenario


def work(path, policy, batch, output, replies, commands):
    try:
        scenario = load_scenario(path)
        policies = list(POLICIES) if batch else [policy]
        for choice in policies:
            scenario.check_policy(choice)
        version = code_version()
        selected = None
        for choice in policies:
            replies.put(("status", f"正在计算 {scenario.name} · {choice}"))
            result = execute(scenario, choice)
            if batch:
                dest = export_run(output, scenario, result, version)
                replies.put(("batch_export", str(dest)))
            if choice == policy:
                selected = result
        replies.put(("ready", (scenario.name, selected)))
        while (directory := commands.get()) is not None:
            try:
                dest = export_run(directory, scenario, selected, version)
                replies.put(("exported", str(dest)))
            except OSError as exc:
                replies.put(("export_error", str(exc)))
    except Exception as exc:
        replies.put(("error", f"{type(exc).__name__}: {exc}"))
