<#
start-webui.ps1

Clone and start Temporal Web UI locally (connect to localhost:7233).

Usage:
    .\scripts\start-webui.ps1

Notes:
- Requires Node.js (16+) and npm in PATH.
- Clones github.com/temporalio/web into .\.temporal-web if missing.
- Sets TEMPORAL_GRPC_ENDPOINT environment variable to "localhost:7233" for the started process.
- Runs `npm install` (first-run) and then `npm run start`.

Be patient: first-time `npm install` can take a while.
#>

param(
    [string]$WebDir = ".\.temporal-web",
    [string]$TemporalEndpoint = "localhost:7233"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Log($msg) { Write-Host "$(Get-Date -Format u) $msg" }

# Check node
try {
    $nodeVersion = node -v
    Write-Log "Detected Node: $nodeVersion"
} catch {
    Write-Error "Node.js not found. Install Node.js 16+ and ensure 'node' and 'npm' are in PATH."
    exit 1
}

# Clone web repo if missing
if (-not (Test-Path $WebDir)) {
    Write-Log "Cloning Temporal Web UI repository into $WebDir..."
    try {
        git clone https://github.com/temporalio/web $WebDir
    } catch {
        Write-Error "Failed to clone repo: $_"
        exit 2
    }
} else {
    Write-Log "Temporal Web UI repo already present at $WebDir (pulling latest)"
    try {
        Push-Location $WebDir
        git pull
        Pop-Location
    } catch {
        Write-Warning "Failed to pull latest changes; continuing with existing copy."
        Pop-Location -ErrorAction SilentlyContinue
    }
}

# Install dependencies if node_modules is missing
if (-not (Test-Path (Join-Path $WebDir "node_modules"))) {
    Write-Log "Installing npm dependencies (this may take several minutes)..."
    Push-Location $WebDir
    try {
        npm install
    } catch {
        Write-Error "npm install failed: $_"
        Pop-Location
        exit 3
    }
    Pop-Location
} else {
    Write-Log "node_modules already present; skipping npm install."
}

# Start Web UI with TEMPORAL_GRPC_ENDPOINT env var set
Write-Log "Starting Temporal Web UI (connecting to $TemporalEndpoint)."
Push-Location $WebDir
# Use Start-Process so Web UI runs in a separate window
$envHash = @{"TEMPORAL_GRPC_ENDPOINT" = $TemporalEndpoint}
$npmScript = "start"

try {
    Start-Process -FilePath "cmd.exe" -ArgumentList "/c npm run $npmScript" -WorkingDirectory (Get-Location) -Environment $envHash
    Write-Log "Temporal Web UI started. Open http://localhost:8088 in your browser once built."
} catch {
    Write-Error "Failed to start Temporal Web UI: $_"
    Pop-Location
    exit 4
}
Pop-Location