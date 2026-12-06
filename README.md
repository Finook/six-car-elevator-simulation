# Six-Car Elevator Simulation

This project will simulate six elevator cars serving 19 floors and compare three dispatch policies under morning, evening and lunchtime traffic. The comparison will measure passenger waiting time, journey time and car movement using the same synthetic passenger inputs for all three policies.

Stage 1 is complete. The accepted specification covers the passenger and car states, the information available to all three controllers, and the rules for forecasting load, recovering long waits and admitting passengers at a stop. The planned benchmark uses 180 passenger files and 540 runs.

## Project materials

- [Original proposal (Word)](docs/proposal/202307090109_Project_Proposal_Six_Elevator_Zotero_Gantt_Revised.docx)
- [Proposal with equations, figures and references (Markdown)](docs/proposal/proposal.md)
- [Initial risk review (Chinese)](docs/proposal/review.md)
- [Requirements and system model](docs/requirements/system-model.md), [controller contract](docs/requirements/controller-contract.md) and [methodology chapter](docs/report/03-methodology.md)
- [Project progress](docs/progress/PROGRESS.md) and [decision log](docs/progress/DECISIONS.md)
- [Contributor handover and project layout](AGENTS.md)

## Development environment

The proposal uses Python 3.13 on Windows with Tkinter, NumPy, Matplotlib and pytest. From the repository root in PowerShell, create an environment and install the recorded package versions.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Once the first simulator tests are added, run them with `.\.venv\Scripts\python.exe -m pytest`. The [Stage 1 acceptance record](docs/progress/stage-1-requirements.md) lists the specification checks for this release.
