```markdown
# Referral Intake Temporal Demo (No-Docker, Windows using Temporalite)

This demo shows a Hospice Referral Intake workflow implemented with the Temporal Python SDK.
It supports parallel processing via a Parent workflow that starts child workflows.

No Docker is required — we use Temporalite (a single-binary Temporal emulator) and Temporal Web UI.
PowerShell helper scripts are included to automate common steps on Windows.

Prerequisites (Windows)
- Git for Windows (git available in PATH)
- PowerShell 7+ recommended (Windows PowerShell works but PS7 is preferred)
- Python 3.10+ (python available in PATH)
- Node.js 16+ and npm (for the Temporal Web UI)
- Internet access (scripts download Temporalite and clone the web UI repo)

Repository structure
- worker.py
- workflow.py
- parent_workflow.py
- activities.py
- run_workflow.py
- run_parallel.py
- requirements.txt
- data/
- scripts/
  - start-temporalite.ps1
  - start-webui.ps1
  - setup-python-env.ps1
  - run-demo.ps1   <-- Orchestrator (new)

Orchestrator (all-in-one) — scripts/run-demo.ps1
------------------------------------------------
This script runs the full demo end-to-end (interactive and idempotent). It will:
1. Offer to start Temporalite (temporal emulator) in a new window.
2. Offer to start Temporal Web UI (may clone & build) in a new window.
3. Offer to create / update the Python virtual environment and install dependencies.
4. Offer to start the worker (worker.py) in a new window.
5. Offer to start the parent workflow (run_parallel.py) in a new window to spawn child workflows.

Usage:
1) Open PowerShell and change to the repository root:
   cd path\to\referral-intake-temporal

2) If your ExecutionPolicy prevents script execution, enable for current user:
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

3) Run the orchestrator:
   .\scripts\run-demo.ps1

Notes:
- Each major service (temporalite, web UI, worker, demo run) will be launched in a new PowerShell window so you can observe logs.
- The orchestrator prompts before each step and attempts to be idempotent (i.e., won’t re-download or recreate items if present unless you choose to).
- If you prefer to run steps manually, use the individual scripts in scripts/:
  - .\scripts\start-temporalite.ps1
  - .\scripts\start-webui.ps1
  - .\scripts\setup-python-env.ps1
  - then activate venv and run: python worker.py, python run_parallel.py

Quick manual steps (if preferred)
1) Start Temporalite:
   .\scripts\start-temporalite.ps1

2) Start Temporal Web UI:
   .\scripts\start-webui.ps1

3) Setup Python env:
   .\scripts\setup-python-env.ps1
   Activate in session: .\.venv\Scripts\Activate.ps1

4) Start worker:
   python worker.py

5) Start demo parent workflow:
   python run_parallel.py

Observability
- Temporal Web UI: http://localhost:8088
- Activities write JSON files into the `data/` directory for visibility.

Security & cleanup
- The scripts download binaries from GitHub releases. Inspect them before running if desired.
- To stop temporalite: close the window where it runs or kill temporalite.exe.
- To clean files created by scripts: delete `.temporalite` and `.temporal-web` directories and `.venv` if desired.

If you want:
- I can add CLI flags to the orchestrator (e.g., run-demo.ps1 --no-webui --skip-venv).
- I can provide a version that runs everything in the foreground in a single window (non-interactive).
```
```