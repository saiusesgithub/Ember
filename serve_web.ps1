$ErrorActionPreference = "Stop"
$python = "../../../.venv/Scripts/python.exe"

if (-not (Test-Path "web_src/build/web/index.html")) {
    Write-Error "web_src/build/web/index.html not found. Run ./build_web.ps1 first."
}

Push-Location "web_src/build/web"
try {
    Write-Host "Serving http://localhost:8000" -ForegroundColor Cyan
    Write-Host "Press Ctrl+C to stop." -ForegroundColor Cyan
    & $python -m http.server 8000
}
finally {
    Pop-Location
}
