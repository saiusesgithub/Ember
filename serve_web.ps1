$ErrorActionPreference = "Stop"
$python = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"

if (-not (Test-Path $python)) {
    Write-Error "Virtual environment not found at .venv. Create it first and install requirements.txt"
}

if (-not (Test-Path "web_src/build/web/index.html")) {
    Write-Host "Preparing web build..." -ForegroundColor Yellow
    & ".\build_web.ps1"
}

Push-Location "web_src/build/web"
try {
Write-Host "Starting local web preview at http://127.0.0.1:8010" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop." -ForegroundColor Cyan
& $python -m http.server 8010 --bind 127.0.0.1
}
finally {
    Pop-Location
}
