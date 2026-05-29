# CUrban Agent - start backend + frontend (run from repo root: .\scripts\start.ps1)
$ProjectRoot = Split-Path $PSScriptRoot -Parent
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Create venv first: python -m venv .venv; .\.venv\Scripts\pip install -r backend\requirements.txt"
    exit 1
}
$envFile = Join-Path $ProjectRoot ".env"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$' -and $_ -notmatch '^\s*#') {
            $k = $matches[1].Trim(); $v = $matches[2].Trim().Trim('"').Trim("'")
            Set-Item -Path "env:$k" -Value $v
        }
    }
}
Set-Location $ProjectRoot
Write-Host "Backend :8000 ..."
Start-Process -FilePath $VenvPython -ArgumentList "-m","uvicorn","app.main:app","--reload","--port","8000","--host","127.0.0.1","--app-dir","backend" -WorkingDirectory $ProjectRoot -WindowStyle Normal
Start-Sleep -Seconds 2
Set-Location (Join-Path $ProjectRoot "frontend")
if (-not (Test-Path "node_modules")) { npm install }
Write-Host "Frontend :3000 ..."
npm run dev
