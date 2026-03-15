$ErrorActionPreference = "Stop"

$python = "./.venv/Scripts/python.exe"

if (-not (Test-Path $python)) {
    Write-Error "Virtual environment not found at .venv. Create it first and install requirements.txt"
}

if (Test-Path "web_src") {
    Remove-Item "web_src" -Recurse -Force
}

New-Item -ItemType Directory -Path "web_src" | Out-Null
Copy-Item "main.py" "web_src/main.py"

& $python -m pygbag --build web_src

Write-Host ""
Write-Host "Web build ready: web_src/build/web" -ForegroundColor Green
Write-Host "Upload all files from web_src/build/web to itch.io (HTML game)." -ForegroundColor Green
