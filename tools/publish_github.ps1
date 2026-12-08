param(
    [string]$Repo = ""
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }

function Fail($msg) {
    Write-Host "[ERROR] $msg" -ForegroundColor Red
    Read-Host "按回车退出"
    exit 1
}

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "=== roco-pokedex : 发布到 GitHub ===" -ForegroundColor Cyan
Write-Host ""

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Fail "找不到 git，请先安装 Git for Windows。"
}
git rev-parse --is-inside-work-tree *> $null
if ($LASTEXITCODE -ne 0) { Fail "$root 不是 git 仓库。" }

if (-not (git config user.name)) {
    $name = Read-Host "git user.name 未设置，请输入你的名字"
    git config --global user.name $name
}
if (-not (git config user.email)) {
    $mail = Read-Host "git user.email 未设置，请输入邮箱"
    git config --global user.email $mail
}

if (-not $Repo) {
    Write-Host "先在 GitHub 建一个空仓库（不要勾 README / .gitignore / license），然后粘贴地址。" -ForegroundColor Yellow
    $Repo = Read-Host "仓库地址（https://github.com/USER/REPO.git）"
}
if (-not $Repo) { Fail "仓库地址为空。" }

Write-Host ""
Write-Host "[1/5] 当前改动：" -ForegroundColor Cyan
git status --short
Write-Host ""

Write-Host "[2/5] 暂存并提交 ..." -ForegroundColor Cyan
git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -m "chore: team handoff snapshot (art assets + docs)"
    if ($LASTEXITCODE -ne 0) { Fail "提交失败，请按上面的报错处理后重跑。" }
} else {
    Write-Host "[i] 没有需要提交的改动。"
}

Write-Host "[3/5] 分支改为 main ..." -ForegroundColor Cyan
git branch -M main

Write-Host "[4/5] 配置 origin ..." -ForegroundColor Cyan
git remote remove origin 2>$null
git remote add origin $Repo

Write-Host "[5/5] 推送（弹出的登录窗口里授权）..." -ForegroundColor Cyan
git push -u origin main
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "[ERROR] 推送失败，常见原因：" -ForegroundColor Red
    Write-Host "  - 仓库地址写错 / 仓库不存在"
    Write-Host "  - 未登录：让 Git Credential Manager 的浏览器窗口完成授权"
    Write-Host "  - 访问 github.com 被网络阻断：见 docs/14-github-publish.md 第 3 节"
    Read-Host "按回车退出"
    exit 1
}

Write-Host ""
Write-Host "[OK] 已推送到 $Repo" -ForegroundColor Green
Write-Host "组员克隆：git clone $Repo"
Read-Host "按回车退出"
