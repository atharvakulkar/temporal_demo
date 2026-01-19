<#
start-temporalite.ps1

Downloads the latest temporalite Windows release (if available), extracts, and runs it.

Usage:
    .\scripts\start-temporalite.ps1

Notes:
- Requires internet access and PowerShell 5+ (PowerShell 7 recommended).
- The script attempts to find a release asset with "windows" and "amd64" in its name.
- Extracted files are placed in .\.temporalite\.
- temporalite will listen on localhost:7233 by default.

Be cautious: this script downloads binaries from GitHub releases. Inspect before running in sensitive environments.
#>

param(
    [string]$InstallDir = ".\.temporalite",
    [int]$Port = 7233
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Log($msg) { Write-Host "$(Get-Date -Format u) $msg" }

# Create install dir
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null

# Query GitHub releases for latest temporalite release
$apiUrl = "https://api.github.com/repos/temporalio/temporalite/releases/latest"
Write-Log "Querying latest temporalite release from GitHub..."
try {
    $release = Invoke-RestMethod -Uri $apiUrl -UseBasicParsing
} catch {
    Write-Error "Failed to query GitHub releases: $_"
    exit 1
}

# Find a Windows amd64 asset
$asset = $null
foreach ($a in $release.assets) {
    $name = $a.name.ToLower()
    if ($name -match "windows" -and ($name -match "amd64" -or $name -match "x86_64")) {
        $asset = $a
        break
    }
}
if (-not $asset) {
    Write-Error "No suitable Windows asset found in latest release. Please download temporalite manually and place binary in $InstallDir"
    exit 2
}

$zipUrl = $asset.browser_download_url
$zipName = Join-Path $InstallDir $asset.name
Write-Log "Found asset: $($asset.name). Downloading to $zipName ..."

# Download the asset
try {
    Invoke-WebRequest -Uri $zipUrl -OutFile $zipName -UseBasicParsing
} catch {
    Write-Error "Download failed: $_"
    exit 3
}

# Extract
Write-Log "Extracting $zipName ..."
try {
    Expand-Archive -Path $zipName -DestinationPath $InstallDir -Force
} catch {
    Write-Error "Failed to extract archive: $_"
    exit 4
}

# Find temporalite executable
$exe = Get-ChildItem -Path $InstallDir -Recurse -Filter "temporalite*.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $exe) {
    # maybe the binary name is temporalite.exe
    $exe = Get-ChildItem -Path $InstallDir -Recurse -Filter "temporalite.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
}
if (-not $exe) {
    Write-Error "Could not find temporalite executable under $InstallDir. Inspect extracted files."
    exit 5
}

$exePath = $exe.FullName
Write-Log "Launching temporalite from: $exePath"

# Launch temporalite in a new window so it keeps running
$startInfo = @{
    FilePath = $exePath
    ArgumentList = @("--frontend-addr=127.0.0.1:$Port")
    WorkingDirectory = (Split-Path $exePath)
}

# Start-Process to keep script free; output will go to a new window
try {
    Start-Process -FilePath $startInfo.FilePath -ArgumentList $startInfo.ArgumentList -WorkingDirectory $startInfo.WorkingDirectory
    Write-Log "temporalite started (should listen on localhost:$Port)."
    Write-Log "Tip: Keep this window open for logs. To stop temporalite, kill temporalite.exe or close the process window."
} catch {
    Write-Error "Failed to start temporalite: $_"
    exit 6
}