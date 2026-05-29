$ProjectRoot = Split-Path $PSScriptRoot -Parent
$py = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
$envFile = Join-Path $ProjectRoot ".env"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$' -and $_ -notmatch '^\s*#') {
            $k = $matches[1].Trim(); $v = $matches[2].Trim().Trim('"').Trim("'")
            Set-Item -Path "env:$k" -Value $v
        }
    }
}
if ($env:NEO4J_AUTH -and -not $env:NEO4J_USER) {
    $p = $env:NEO4J_AUTH -split '/', 2
    $env:NEO4J_USER = $p[0]; $env:NEO4J_PASSWORD = $p[1]
}
Set-Location $ProjectRoot
& $py knowledge\scripts\build_kb.py
