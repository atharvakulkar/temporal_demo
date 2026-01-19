<#
run-demo.ps1

Orchestrator script to run the full demo end-to-end on Windows (no Docker).
This script is interactive and idempotent. It will:
 - Start Temporalite (in a new window) via scripts/start-temporalite.ps1
 - Start Temporal Web UI (in a new window) via scripts/start-webui.ps1
 - Setup Python virtual environment and install requirements via scripts/setup-python-env.ps1
 - Start the worker in a new window (uses .venv python if present)
 - Start the parent workflow (run_parallel.py) in a new window (uses .venv python if present)

Usage:
    From repository root (where this script lives), in PowerShell:
      .\scripts\run-demo.ps1

Notes:
 - Ensure ExecutionPolicy permits running local scripts. If blocked:
     Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
 - Requires Git, Node.js, Python 3.10+ available on PATH for relevant steps.
 - The script launches processes in new PowerShell windows so you can observe logs.
 - Inspect each helper script in scripts\ before running if you want to review downloaded artifacts.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Log($msg) { Write-Host "$(Get-Date -Format u) $msg" }

function Prompt-Yes($prompt, $defaultYes = $true) {
    $default = if ($defaultYes) { "Y" } else { "N" }
    $ans = Read-Host "$prompt [Y/N] (default $default)"
    if ([string]::IsNullOrWhiteSpace($ans)) { $ans = $default }
    return $ans.Trim().ToUpper().StartsWith("Y")
}

# Ensure script run from repo root
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Push-Location $scriptDir\..   # repo root
$repoRoot = Get-Location

Write-Log "Repository root: $repoRoot"
Write-Log "Orchestrator starting. You will be prompted for each step."

# Helper to start a script in a new PowerShell window and keep it open
function Start-ScriptInNewWindow($scriptPath, $workingDir = $repoRoot) {
    if (-not (Test-Path $scriptPath)) {
        Write-Error "Script not found: $scriptPath"
        return $false
    }
    $fullScript = (Resolve-Path $scriptPath).Path
    # Use cmd.exe to start powershell so the new window stays open (-NoExit)
    $arg = "-NoExit -Command & '$fullScript'"
    Start-Process -FilePath "powershell.exe" -ArgumentList $arg -WorkingDirectory $workingDir
    return $true
}

# 1) Temporalite
$temporaliteProcess = Get-Process -Name "temporalite" -ErrorAction SilentlyContinue
if ($temporaliteProcess) {
    Write-Log "Detected running temporalite process (Id=$($temporaliteProcess.Id))."
    $useExisting = Prompt-Yes "Use the existing temporalite process?" $true
    if (-not $useExisting) {
        Write-Log "Please stop temporalite manually and re-run this script to start a fresh instance."
    } else {
        Write-Log "Re-using existing temporalite."
    }
} else {
    if (Prompt-Yes "Start temporalite (local Temporal emulator) now?" $true) {
        Write-Log "Starting temporalite in a new window..."
        Start-ScriptInNewWindow ".\scripts\start-temporalite.ps1" | Out-Null
        Start-Sleep -Seconds 2
        Write-Log "temporalite start request issued. Give it a few seconds to initialize before starting worker."
    } else {
        Write-Log "Skipping temporalite startup. Ensure a Temporal gRPC endpoint is available at localhost:7233."
    }
}

# 2) Temporal Web UI
# Check if port 8088 is in use (rough heuristic)
$portInUse = $false
try {
    $listener = Get-NetTCPConnection -LocalPort 8088 -ErrorAction SilentlyContinue
    if ($listener) { $portInUse = $true }
} catch { $portInUse = $false }

if ($portInUse) {
    Write-Log "Detected process listening on port 8088 (Temporal Web UI may be running)."
    $useExistingWeb = Prompt-Yes "Use existing Web UI instance?" $true
    if (-not $useExistingWeb) {
        Write-Log "You can stop the existing process that uses port 8088 and re-run this step later."
    } else {
        Write-Log "Re-using existing Web UI."
    }
} else {
    if (Prompt-Yes "Start Temporal Web UI (may clone/build on first run) now?" $true) {
        Write-Log "Starting Temporal Web UI in a new window..."
        Start-ScriptInNewWindow ".\scripts\start-webui.ps1" | Out-Null
        Write-Log "Temporal Web UI start requested. Wait for the build to finish; open http://localhost:8088"
    } else {
        Write-Log "Skipping Web UI startup."
    }
}

# 3) Python virtual environment setup
$venvDir = ".\.venv"
if (Test-Path $venvDir) {
    Write-Log ".venv already exists."
    $recreate = Prompt-Yes "Re-run environment setup and reinstall dependencies? (may upgrade pip/install packages)" $false
    if ($recreate) {
        Write-Log "Running setup script to reinstall dependencies..."
        & ".\scripts\setup-python-env.ps1"
    } else {
        Write-Log "Skipping setup; keeping existing .venv"
    }
} else {
    if (Prompt-Yes "Create Python virtual environment and install dependencies now?" $true) {
        Write-Log "Creating virtual environment and installing dependencies (this may take a minute)..."
        & ".\scripts\setup-python-env.ps1"
    } else {
        Write-Log "Skipping Python env setup. Ensure Python 3.10+ and required packages are installed."
    }
}

# Determine python executable to use for launching worker / clients
$pythonExe = $null
$venvPython = Join-Path $venvDir "Scripts\python.exe"
if (Test-Path $venvPython) {
    $pythonExe = $venvPython
    Write-Log "Will use virtualenv python: $pythonExe"
} else {
    $sysPython = Get-Command python -ErrorAction SilentlyContinue
    if ($sysPython) {
        $pythonExe = $sysPython.Path
        Write-Log "Using system python: $pythonExe"
    } else {
        Write-Log "No python found in PATH and .venv missing. Worker and clients will not be started."
    }
}

# 4) Start worker
if ($pythonExe) {
    $workerRunning = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $pythonExe } 
    # This is a best-effort detection; not reliable for every system.
    if (Prompt-Yes "Start the Temporal worker (worker.py) in a new PowerShell window now?" $true) {
        Write-Log "Starting worker in a new window (the window will remain open to show logs)..."
        # Build command: activate venv if present, then run python worker.py
        if (Test-Path $venvPython) {
            $cmd = "& '.\ .\venv\Scripts\Activate.ps1'; python worker.py"
            # Activation path with correct quoting
            $activate = ".\ .\venv\Scripts\Activate.ps1"
            $command = "& '.\venv\Scripts\Activate.ps1'; python worker.py"
        } else {
            $command = "python worker.py"
        }
        $arg = "-NoExit -Command $command"
        Start-Process -FilePath "powershell.exe" -ArgumentList $arg -WorkingDirectory $repoRoot
        Write-Log "Worker start requested."
    } else {
        Write-Log "Skipping worker startup."
    }
} else {
    Write-Log "Python unavailable. Skipping worker start."
}

# 5) Start parent workflow (run_parallel.py)
if ($pythonExe) {
    if (Prompt-Yes "Start the parallel demo workflow (run_parallel.py) in a new window now?" $true) {
        Write-Log "Starting run_parallel.py in a new window..."
        if (Test-Path $venvPython) {
            $command = "& '.\venv\Scripts\Activate.ps1'; python run_parallel.py"
        } else {
            $command = "python run_parallel.py"
        }
        $arg = "-NoExit -Command $command"
        Start-Process -FilePath "powershell.exe" -ArgumentList $arg -WorkingDirectory $repoRoot
        Write-Log "Parent workflow run requested. Check Temporal Web UI at http://localhost:8088 to observe parent + children."
    } else {
        Write-Log "Skipping starting the parent workflow now. You can run run_parallel.py manually later."
    }
}

Write-Log "Orchestrator finished prompting. If you started services, leave the opened windows running to observe logs."
Write-Log "To run client scripts later, activate venv in a new PowerShell:"
Write-Host "  .\.venv\Scripts\Activate.ps1"
Write-Log "Then run (examples): python run_workflow.py  OR  python run_parallel.py"

Pop-Location