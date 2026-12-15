# Start the API and the web demo on this laptop, with no internet needed (voice still needs it).
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File scripts\finals-local.ps1
# First time, or after a code change:  add -Build
param([switch]$Build)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$env:NEXT_PUBLIC_API_BASE = "http://127.0.0.1:8080"

if ($Build -or -not (Test-Path "$repo\web\.next\BUILD_ID")) {
    Push-Location "$repo\web"
    npm run build
    if ($LASTEXITCODE -ne 0) { Pop-Location; throw "web build failed" }
    Pop-Location
}

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$repo\backend'; python -m uvicorn app.main:app --host 127.0.0.1 --port 8080"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$repo\web'; npm run start -- -p 3000"
Write-Host "Local copy: http://localhost:3000   (API http://127.0.0.1:8080/health)"
