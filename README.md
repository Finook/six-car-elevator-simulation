# Six-Car Elevator Simulation

This project will simulate six elevator cars serving 19 floors and compare three dispatch policies under morning, evening and lunchtime traffic. The comparison will measure passenger waiting time, journey time and car movement using the same synthetic passenger inputs for all three policies.

The desktop application and command-line runner replay and export nearest-car (N), fixed service-cost (F) and time-adaptive (T) runs on the same event engine. Each policy uses the same route reservations, transfer timing, aggregate weighing and exclusive recovery.

## Project materials

- [Original proposal (Word)](docs/proposal/202307090109_Project_Proposal_Six_Elevator_Zotero_Gantt_Revised.docx)
- [Proposal with equations, figures and references (Markdown)](docs/proposal/proposal.md)
- [Initial risk review (Chinese)](docs/proposal/review.md)
- [Requirements and system model](docs/requirements/system-model.md), [controller contract](docs/requirements/controller-contract.md) and [methodology chapter](docs/report/03-methodology.md)
- [Implementation chapter](docs/report/04-implementation.md), [verification chapter](docs/report/05-testing-and-evaluation.md) and [Stage 2 acceptance record](docs/progress/stage-2-event-engine.md)
- [Stage 3 hand calculation, dispatch examples and acceptance record](docs/progress/stage-3-controllers.md)
- [Stage 4 desktop, replay and export acceptance record (Chinese)](docs/progress/stage-4-replay-export.md)
- [Stage 4 boundary fixes and regression results (Chinese)](docs/progress/stage-4-boundary-fixes.md)
- [Stage 5 calibration plan, pilot evidence and handover (Chinese)](docs/progress/stage-5-calibration.md)
- [Project progress](docs/progress/PROGRESS.md) and [decision log](docs/progress/DECISIONS.md)
- [Contributor handover and project layout](AGENTS.md)

## Development environment

The proposal uses Python 3.13 on Windows with Tkinter, NumPy, Matplotlib and pytest. From the repository root in PowerShell, create an environment and install the recorded package versions.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the test suite with `.\.venv\Scripts\python.exe -m pytest`. To reproduce the hand-calculated 1-to-5 journey, run `.\.venv\Scripts\python.exe -m pytest -v tests/test_motion.py`.

Run `.\.venv\Scripts\python.exe -m pytest -q tests/test_time_boundaries.py tests/test_gui.py` for the decimal time and desktop checks. The desktop tests use a real Tk window and a spawned worker.

## Independent calibration and timing

Run this command in PowerShell at the repository root. The project owner runs the long job locally. Keep the source files and [grid](configs/calibration.json) unchanged during the job.

```powershell
.\.venv\Scripts\python.exe -m src.elevator.calibrate --workers 3 --timing
```

The F search uses five seeds for each stationary mixture and five separate seeds for boundary checks. Up to three seeds run concurrently in this example. Change the worker count to any integer from 1 to 5 as needed. For a short restart check, replace `--timing` with `--first-rate` to run only the first morning rate.

Repeat the same command after an interruption. The runner checks the source digest, Python version, grid, scenario, passenger bytes and record checksum before reusing each completed seed. A model error interrupts the job. A measured rate that misses the threshold is a valid observation. The runner stops with a diagnostic if the grid contains no bracket.

The command prints the output paths under `outputs/calibration/<plan-id>/`. Inspect `trials.csv` for individual counts and `summary.json` for the candidate rates and independent checks. A true `review_required` flag calls for investigation. With `--timing`, 18 serial pilot runs use independent inputs at the provisional rates. Their full exports and `timing.json` provide approximate runtime and storage budgets. The projections reuse baseline timings for changed settings, so heavily congested variants may cost more. The command leaves the formal benchmark unfrozen.

The initial evening search passed at its original ceiling of 3,000 arrivals per hour. The approved grid now extends to 4,500. For existing runs from the original grid, `python -m src.extend_calibration outputs/calibration/<old-plan-id>` verifies the previous trials and copies them into the extended plan with their original provenance. This migration has already been performed on the project machine. Continue with the normal calibration command above.

## Desktop replay

Launch the application from the repository root.

```powershell
.\.venv\Scripts\python.exe -m src.elevator.gui --policy T
```

Click **执行** to run the selected JSON and policy. The default input has one passenger travelling from floor 1 to floor 5. The worker computes the run and the window starts playback. **暂停 / 继续** controls the presentation clock, **重播** returns to the start, **下一时刻** processes all recorded events at the next instant and **服务终点** selects the exact service endpoint. Drag the time slider to inspect a door or motion phase. The speed selector supports 0.5× to 64×. The table gives continuous floor, direction, door or service phase, confirmed occupants and current scale reading.

Use **选择场景…** to open `configs/cutoff.json` for the ten-second two-passenger cutoff or `configs/six-car-morning.json` with T for six simultaneous departures. **导出本次运行** writes the entire computed run even while playback is paused. **批量运行 N / F / T** exports all three policies and opens the selected policy for replay. The status line gives the output location. Set a different destination with `--output DIRECTORY`.

## Scenario files and batch export

Copy an example JSON to change a scenario. Its `passengers` path is relative to the JSON file. The UTF-8 CSV header is `id,arrival_s,origin,destination,mass_kg`. Arrival times satisfy `0 <= arrival_s < arrivals_until_s <= cutoff_s`. IDs must be unique, origin and destination distinct and served, and each passenger must fit in an empty car.

Times are supplied and reported in seconds. The engine rounds each timestamp and action duration to the nearest nanosecond, with ties to even. The arrival window is exclusive at its upper bound and the cutoff is inclusive on that grid. Positive service durations must survive rounding. The minimum dwell may be set to zero. The export preserves the original input bytes even when a registration time is rounded. The controller runtime field `decision_ns` measures wall time separately.

The `settings` object accepts the [model fields](src/elevator/model.py), including car and floor counts, floor height, motion limits, door timings, capacity and period (`morning`, `evening`, `lunch`). Missing fields take the model defaults. T uses the confirmed 19-floor sector formula for up to 18 cars. The `traffic` object carries input provenance, such as a generator seed, rate and profile proportions when available. The examples use hand-specified requests. Formal benchmark inputs will be generated after calibration.

```powershell
.\.venv\Scripts\python.exe -m src.elevator.batch configs/short-journey.json configs/cutoff.json --policies N F T --output outputs/demo --resume
```

Each new run gets a separate directory. With `--resume`, both completed and cutoff records are reusable when their policy, version, effective configuration, input, terminal status and file checksums match. A changed or incomplete record produces a new directory. An exported `scenario.json` can be opened directly in the GUI or batch runner.

| Export | Contents |
| --- | --- |
| `scenario.json`, `input.csv` | Effective settings and time windows, original input bytes and traffic provenance |
| `summary.csv` | Status, cohort counts, service metrics, decision timing in ns, service endpoint, last observed standby arrival, trace endpoint and calendar exhaustion |
| `passengers.csv`, `cars.csv` | Registration, boarding and alighting times, plus each car's distance, empty distance, occupied seconds and service stops |
| `service-state.json` | Car positions, physical phases, routes, reservations and active passengers at the service endpoint. Each car has confirmed load and physical scale reading |
| `events.jsonl` | Chronological engine trace, one event per line. The first `service_event_count` lines cover the service window |
| `manifest.json` | Git commit, simulation source SHA-256, configuration and passenger-input SHA-256, terminal status and checksums for all data files |

Service metrics cover time zero to the last passenger's alighting completion or the inclusive absolute cutoff. Missing timestamps and unavailable full-cohort means have empty CSV cells. With everyone boarded, wait measures are available even if a journey is unfinished. Use `status` when selecting completed runs. The trace also shows subsequent door and empty standby actions through calendar exhaustion or the cutoff. The two `trace_*distance_m` fields include that tail. See the [measurement definitions](docs/report/04-implementation.md#46-service-measures-and-export).

## Running a short journey

Run the following Python code from the repository root. Each policy receives the same passenger input. Times are in simulated seconds.

```python
from src.elevator.controllers import FixedServiceCost, NearestCar, TimeAdaptive
from src.elevator.engine import Engine
from src.elevator.model import Passenger, Period, Settings

for policy in (NearestCar(), FixedServiceCost(), TimeAdaptive()):
    engine = Engine([Passenger(1, 0, 1, 5, 75)], policy, Settings(period=Period.MORNING))
    engine.run()
    assignment = next(e for e in engine.events if e.kind == "assigned")
    print(type(policy).__name__, assignment.car_id, engine.timestamps(1))
```

N and F select car 1. Morning T selects car 2, whose sector includes floor 5. Each journey has timestamps `(0, 3.0, 17.0)`. Select `Period.EVENING` or `Period.LUNCH` for the other periods. The reference sector formula uses floors 1–19.

`step()` advances one timestamp and `run(until=t)` pauses after all events through time `t`. Calling `run()` drains the event calendar, including scheduled standby actions. Passenger completion times come from `timestamps()`. The event trace is available in `engine.events`.
