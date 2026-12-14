"""Exercise the real Tk widgets, Windows-compatible spawned worker and disk exports."""

import csv
import json
import time
import tkinter as tk
from pathlib import Path

import pytest

from src.elevator.batch import main as batch_main
from src.elevator.gui import Application


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def desktop():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        if "display" in str(exc).lower():
            pytest.skip(f"Tk desktop unavailable: {exc}")
        raise
    root.withdraw()
    try:
        yield root
    finally:
        root.destroy()


@pytest.fixture
def app(desktop, tmp_path):
    root = tk.Toplevel(desktop)
    client = Application(root, ROOT / "configs/short-journey.json", "T", tmp_path / "gui")
    root.update()
    try:
        yield client
    finally:
        client.close()


def wait_for(app, condition):
    deadline = time.monotonic() + 10
    while not condition():
        app.root.update()
        if time.monotonic() > deadline:
            pytest.fail(f"Tk timeout: {app.status.get()}")
        time.sleep(.005)


def summary(directory):
    with (directory / "summary.csv").open(encoding="utf-8", newline="") as f:
        row, = csv.DictReader(f)
    assert int(row.pop("decision_ns")) > 0
    return row


def set_speed(app, speed):
    app.speed_box.set(speed)
    app.speed_box.event_generate("<<ComboboxSelected>>")
    app.root.update()


def test_toolbar_visibility(app, monkeypatch, tmp_path):
    config = json.loads(app.path.read_text(encoding="utf-8"))
    config["passengers"] = str((app.path.parent / config["passengers"]).resolve())
    for width, name in [(850, "morning-experiment-configuration-version-01-block-0001.json"),
                        (1110, "a" * 95 + ".json")]:
        path = tmp_path / name
        config["scenario_id"] = f"toolbar-{width}"
        path.write_text(json.dumps(config), encoding="utf-8")
        monkeypatch.setattr("src.elevator.gui.filedialog.askopenfilename", lambda **_: str(path))
        app.browse.invoke()
        app.root.geometry(f"{width}x730")
        app.root.update()
        assert app.path == path
        assert name in app.status.get()
        assert 0 < app.file_label.winfo_width() < app.root.winfo_width()
        for button in (app.run_button, app.batch_button, app.export_button):
            assert button.winfo_ismapped()
            assert button.winfo_width() >= button.winfo_reqwidth()
            assert button.winfo_x() + button.winfo_width() <= button.master.winfo_width()
        app.run_button.invoke()
        wait_for(app, lambda: app.replay is not None)
        app.export_button.invoke()
        wait_for(app, lambda: not app.busy)
        assert summary(app.last_export)["scenario_id"] == config["scenario_id"]


def test_pause_change_speed_replay_and_export_same_as_batch(app, tmp_path):
    outputs = []
    for speed in ("1", "64"):
        set_speed(app, speed)
        app.run_button.invoke()
        app.run_button.invoke()
        wait_for(app, lambda: app.replay is not None)
        assert len(app.table.get_children()) == 6
        app.play_button.invoke()
        assert not app.playing
        paused = (app.replay.now, app.replay.cursor)
        ready = tk.BooleanVar(app.root, False)
        app.root.after(100, lambda: ready.set(True))
        app.root.wait_variable(ready)
        assert (app.replay.now, app.replay.cursor) == paused
        app.rewind_button.invoke()
        wait_for(app, lambda: app.replay.now > .05)
        set_speed(app, "16" if speed == "1" else "64")
        wait_for(app, lambda: not app.playing)
        assert app.replay.now == 28 and app.replay.completed == 1
        app.endpoint.invoke()
        assert app.replay.now == 17 and app.replay.cars[1].floor == 5
        app.step_button.invoke()
        assert app.replay.now == 18
        app.export_button.invoke()
        wait_for(app, lambda: not app.busy)
        outputs.append(app.last_export)
    batch_main([str(app.path), "--policies", "T", "--output", str(tmp_path / "batch")])
    reference, = (tmp_path / "batch").iterdir()
    for output in outputs:
        for filename in ("events.jsonl", "cars.csv", "passengers.csv", "service-state.json"):
            assert (output / filename).read_bytes() == (reference / filename).read_bytes()
        assert summary(output) == summary(reference)


def test_select_cutoff_batch_and_recover_from_invalid_input(app, tmp_path, monkeypatch):
    bad = tmp_path / "invalid.json"
    bad.write_text("{}")
    paths = iter([str(bad), str(ROOT / "configs/cutoff.json")])
    monkeypatch.setattr("src.elevator.gui.filedialog.askopenfilename", lambda **_: next(paths))
    app.browse.invoke()
    app.run_button.invoke()
    wait_for(app, lambda: not app.busy)
    assert "scenario_id" in app.status.get() and app.replay is None
    app.browse.invoke()
    app.selector.set("N")
    app.selector.event_generate("<<ComboboxSelected>>")
    app.batch_button.invoke()
    wait_for(app, lambda: app.replay is not None)
    app.endpoint.invoke()
    assert app.replay.now == 10 and (app.replay.queues.total(), app.replay.completed) == (1, 0)
    assert len(app.table.get_children()) == 6
    assert app.table.set("0", "count") == "1" and app.table.set("1", "floor").startswith("9.0")
    assert "服务未完成" in app.outcome.get()
    runs = sorted(app.output.glob("run-*"))
    assert len(runs) == 3
    for dest in runs:
        row = summary(dest)
        assert [row[k] for k in ("status", "waiting", "onboard")] == ["cutoff", "1", "1"]
        assert len(json.loads((dest / "service-state.json").read_text())["cars"]) == 6
