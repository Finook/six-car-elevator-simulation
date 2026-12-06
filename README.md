# Six-Car Elevator Simulation

This project will simulate six elevator cars serving 19 floors and compare three dispatch policies under morning, evening and lunchtime traffic. The comparison will measure passenger waiting time, journey time and car movement using the same synthetic passenger inputs for all three policies.

**Current status:** Stage 0, repository setup and proposal review. The simulator, controllers and experiment runner are planned for later stages. The benchmark design calls for 180 passenger files and 540 runs.

## Project materials

- [Original proposal (Word)](docs/proposal/202307090109_Project_Proposal_Six_Elevator_Zotero_Gantt_Revised.docx)
- [Proposal with equations, figures and references (Markdown)](docs/proposal/proposal.md)
- [Initial risk review (Chinese)](docs/proposal/review.md)
- [Project progress](docs/progress/PROGRESS.md) and [decision log](docs/progress/DECISIONS.md)
- [Contributor handover and project layout](AGENTS.md)

## Development environment

The proposal uses Python 3.13 on Windows with Tkinter, NumPy, Matplotlib and pytest. From the repository root in PowerShell, create an environment and install the recorded package versions.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Once the first simulator tests are added, run them with `.\.venv\Scripts\python.exe -m pytest`. The [Stage 0 record](docs/progress/stage-0-setup.md) lists the checks for this documentation release.
