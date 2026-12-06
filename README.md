# Six-Car Elevator Simulation

This project will simulate six elevator cars serving 19 floors and compare three dispatch policies under morning, evening and lunchtime traffic. The comparison will measure passenger waiting time, journey time and car movement using the same synthetic passenger inputs for all three policies.

Stage 3 delivers nearest-car (N), fixed service-cost (F) and time-adaptive (T) dispatch on the same event engine. All three use the same route reservations, transfer timing, aggregate weighing and exclusive recovery. The controller tests cover the sector penalty, standby movement and the 1800 s lunch transition.

## Project materials

- [Original proposal (Word)](docs/proposal/202307090109_Project_Proposal_Six_Elevator_Zotero_Gantt_Revised.docx)
- [Proposal with equations, figures and references (Markdown)](docs/proposal/proposal.md)
- [Initial risk review (Chinese)](docs/proposal/review.md)
- [Requirements and system model](docs/requirements/system-model.md), [controller contract](docs/requirements/controller-contract.md) and [methodology chapter](docs/report/03-methodology.md)
- [Implementation chapter](docs/report/04-implementation.md), [verification chapter](docs/report/05-testing-and-evaluation.md) and [Stage 2 acceptance record](docs/progress/stage-2-event-engine.md)
- [Stage 3 hand calculation, dispatch examples and acceptance record](docs/progress/stage-3-controllers.md)
- [Project progress](docs/progress/PROGRESS.md) and [decision log](docs/progress/DECISIONS.md)
- [Contributor handover and project layout](AGENTS.md)

## Development environment

The proposal uses Python 3.13 on Windows with Tkinter, NumPy, Matplotlib and pytest. From the repository root in PowerShell, create an environment and install the recorded package versions.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the test suite with `.\.venv\Scripts\python.exe -m pytest`. To reproduce the hand-calculated 1-to-5 journey, run `.\.venv\Scripts\python.exe -m pytest -v tests/test_motion.py`.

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
