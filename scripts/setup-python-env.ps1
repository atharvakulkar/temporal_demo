<#
setup-python-env.ps1

Creates a Python virtual environment (.venv) and installs requirements.txt.

Usage:
    .\scripts\setup-python-env.ps1

Notes:
- If .venv already exists, it will skip creation.
- Does not activate the venv for new shells; see usage notes below.
#>

param(
    [string]$VenvDir = ".\.venv",
    [string]$ReqFile = ".\requirements.txt"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Log($msg) { Write-Host "$(Get-Date -Format u) $msg" }

# Ensure python exists
try {
    $py = Get-Command python -ErrorAction Stop
    Write-Log "Using Python: $($py.Path)"
} catch {
    Write-Error "Python executable not found in PATH. Install Python 3.10+ and try again."
    exit 1
}

# Create venv if missing
if (-not (Test-Path $VenvDir)) {
    Write-Log "Creating virtual environment in $VenvDir ..."
    python -m venv $VenvDir
} else {
    Write-Log "Virtual environment already exists at $VenvDir"
}

# Install requirements
$activateScript = Join-Path $VenvDir "Scripts\Activate.ps1"
if (-not (Test-Path $activateScript)) {
    Write-Warning "Activation script not found at $activateScript. Venv may be incomplete."
}

# Use pip inside venv to install
$pipPath = Join-Path $VenvDir "Scripts\pip.exe"
if (-not (Test-Path $pipPath)) {
    Write-Log "pip inside venv not found. Attempting to use python -m pip ..."
    & python -m pip install --upgrade pip
    & python -m pip install -r $ReqFile
} else {
    Write-Log "Installing Python dependencies from $ReqFile ..."
    & $pipPath install --upgrade pip
    & $pipPath install -r $ReqFile
}

Write-Log "Setup complete. To activate the venv in this PowerShell session, run:"
Write-Host "  .\$VenvDir\Scripts\Activate.ps1"
Write-Host "In a new PowerShell window, run the same Activate.ps1 to enable the venv there as well."