# 推送到 GitHub（仓库需先存在或 gh 已登录）
# 用法：在 curban-agent 根目录执行 .\scripts\push_to_github.ps1

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path $PSScriptRoot -Parent
Set-Location $ProjectRoot

$owner = "ZXCZXC12138"
$repo = "curban-agent"
$remote = "git@github.com:${owner}/${repo}.git"

if (-not (git rev-parse --git-dir 2>$null)) {
    Write-Host "Not a git repo. Run from curban-agent root." -ForegroundColor Red
    exit 1
}

if (-not (git remote get-url origin 2>$null)) {
    git remote add origin $remote
}

# 若 gh 已登录，可自动建库并推送
$ghOk = $false
try {
    gh auth status 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $ghOk = $true }
} catch {}

if ($ghOk) {
    Write-Host "Creating repo and pushing via gh..." -ForegroundColor Cyan
    gh repo create $repo --public --description "CUrban Agent: LangGraph + FastAPI + Next.js + Neo4j" --source=. --remote=origin --push
    exit $LASTEXITCODE
}

Write-Host "gh not logged in. Pushing to $remote (create empty repo on GitHub first)." -ForegroundColor Yellow
Write-Host "  https://github.com/new?name=$repo" -ForegroundColor Cyan
git branch -M main 2>$null
git push -u origin main
