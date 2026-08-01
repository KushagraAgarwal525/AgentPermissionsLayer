# Thin wrapper - prefer the Python walkthrough (more reliable on Windows).
param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [string]$AgentId = "52194b09-cfec-4785-936f-ebea160ebe8b",
    [switch]$Approve,
    [switch]$SkipPause
)

$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

$argsList = @(
    (Join-Path $PSScriptRoot "demo_walkthrough.py"),
    "--backend-url", $BackendUrl,
    "--agent-id", $AgentId
)
if ($Approve) { $argsList += "--approve" }
if ($SkipPause) { $argsList += "--skip-pause" }

& $py @argsList
exit $LASTEXITCODE
