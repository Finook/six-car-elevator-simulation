# Six-Car Elevator Simulation

This project will simulate six elevator cars serving 19 floors and compare three dispatch policies under morning, evening and lunchtime traffic. The comparison will measure passenger waiting time, journey time and car movement using the same synthetic passenger inputs for all three policies.

Stage 2 delivers the shared event engine and physical service model. The tests exercise six-car operation, route reservations, aggregate weighing, rejected boarding and oldest-first recovery. Scripted assignments isolate these behaviours. Stage 3 will implement the three research controllers.

## Project materials

- [Original proposal (Word)](docs/proposal/202307090109_Project_Proposal_Six_Elevator_Zotero_Gantt_Revised.docx)
- [Proposal with equations, figures and references (Markdown)](docs/proposal/proposal.md)
- [Initial risk review (Chinese)](docs/proposal/review.md)
- [Requirements and system model](docs/requirements/system-model.md), [controller contract](docs/requirements/controller-contract.md) and [methodology chapter](docs/report/03-methodology.md)
- [Implementation chapter](docs/report/04-implementation.md), [verification chapter](docs/report/05-testing-and-evaluation.md) and [Stage 2 acceptance record](docs/progress/stage-2-event-engine.md)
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

Run the following Python code from the repository root. The two zero-based insertion positions place the pickup first and the destination second. Times are in simulated seconds.

```python
from src.elevator.engine import Engine
from src.elevator.model import Assignment, Passenger, Settings

class SingleTrip:
    def choose_assignment(self, snapshot, request):
        return Assignment(car_id=1, pickup=0, dropoff=1)

engine = Engine([Passenger(1, 0, 1, 5, 75)], SingleTrip(), Settings(cars=1))
engine.run()
print(engine.timestamps(1))  # Registration, boarding and alighting: (0, 3.0, 17.0)
```

`step()` advances one timestamp and `run(until=t)` pauses after all events through time `t`. The physical event trace is available in `engine.events`. Dispatchers receive immutable snapshots of current service information.
