# 洛克王国：世界 · 精灵数据平台 —— 局域网一键启动
# 双击仓库根目录的 start_web.bat 即可；也可以在本文件所在目录执行：
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\serve_lan.ps1
#
# 可选参数：
#   -Port 8001      换端口（默认 8000）
#   -Restart        端口被旧进程占用时强制重启
#   -NoBrowser      不自动打开浏览器
#   -SkipBuild      跳过“源码比 dist 新”的自动构建
#
# 脚本只做五件事：检查 Python 依赖 → 检查数据库 → 按需构建前端 → 检查端口 → 前台启动 uvicorn。
# 关闭窗口 / Ctrl+C 即停止服务；电脑关机后不会自己回来。

[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$Restart,
    [switch]$NoBrowser,
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$Host.UI.RawUI.WindowTitle = "Roco Pokedex :$Port"

function Write-Step([string]$text) { Write-Host "`n== $text ==" -ForegroundColor Cyan }
function Write-Ok([string]$text)   { Write-Host "   OK  $text" -ForegroundColor Green }
function Write-Warn([string]$text) { Write-Host "   !   $text" -ForegroundColor Yellow }
function Write-Bad([string]$text)  { Write-Host "   X   $text" -ForegroundColor Red }

Write-Host ''
Write-Host '洛克王国：世界 · 精灵数据平台' -ForegroundColor White
Write-Host "仓库：$root"
Write-Host "时间：$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"

# ---------- 1. Python 与依赖 ----------
Write-Step '1/5 检查 Python 3.12 与后端依赖'

& py -3.12 --version 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Bad '找不到 py -3.12。请安装 Python 3.12，或把 python.exe 加进 PATH。'
    exit 1
}
$pyver = (& py -3.12 -c "import sys; print(sys.version.split()[0])") 2>$null
Write-Ok "Python $pyver"

& py -3.12 -c "import fastapi, uvicorn, sqlalchemy, pymysql" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Warn '依赖不全，安装 backend/requirements.txt …'
    & py -3.12 -m pip install -r backend/requirements.txt
    if ($LASTEXITCODE -ne 0) { Write-Bad '依赖安装失败。'; exit 1 }
}
Write-Ok 'fastapi / uvicorn / sqlalchemy / pymysql 就绪'

# ---------- 2. 数据库 ----------
Write-Step '2/5 检查数据库连接与数据'

$dbProbe = "import sys; sys.path.insert(0, 'backend'); from sqlalchemy import text; from app.db import SessionLocal; " +
           "s = SessionLocal(); " +
           "print('sprite=' + str(s.execute(text('SELECT COUNT(*) FROM sprite')).scalar())); " +
           "print('visible=' + str(s.execute(text('SELECT COUNT(*) FROM sprite WHERE implemented=1')).scalar())); " +
           "s.close()"

$dbOut = & py -3.12 -X utf8 -c $dbProbe 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Warn '数据库连不上或表还没建，网页会打开但接口报错。'
    Write-Warn '排查：MySQL 服务是否启动；.env 的 ROCO_DB_URL 是否正确；是否跑过 db/schema.sql。'
    Write-Host ($dbOut | Select-Object -Last 3) -ForegroundColor DarkYellow
} else {
    Write-Ok ($dbOut -join '  ')
}

# ---------- 3. 前端构建 ----------
Write-Step '3/5 检查前端构建产物'

$distIndex = Join-Path $root 'frontend\dist\index.html'
$needBuild = $false
if (-not (Test-Path $distIndex)) {
    $needBuild = $true
    Write-Warn 'frontend/dist 不存在，需要构建。'
} elseif (-not $SkipBuild) {
    $distTime = (Get-Item $distIndex).LastWriteTime
    $newer = Get-ChildItem (Join-Path $root 'frontend\src') -Recurse -File |
        Where-Object { $_.LastWriteTime -gt $distTime } |
        Select-Object -First 1
    if ($newer) {
        $needBuild = $true
        Write-Warn "源码比 dist 新（$($newer.Name)），自动重新构建。"
    }
}

if ($needBuild) {
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        Write-Bad '找不到 npm，无法构建前端。装 Node.js 18+ 后重试。'
        exit 1
    }
    Push-Location (Join-Path $root 'frontend')
    try {
        if (-not (Test-Path 'node_modules')) { Write-Warn '首次构建，先 npm ci …'; & npm ci }
        & npm run build
        if ($LASTEXITCODE -ne 0) { Write-Bad '前端构建失败。'; exit 1 }
    } finally {
        Pop-Location
    }
    Write-Ok '前端构建完成'
} else {
    Write-Ok 'dist 已是最新（-SkipBuild 可强制跳过检查）'
}

# ---------- 4. 端口 ----------
Write-Step "4/5 检查端口 $Port"

$listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1
$reuse = $false
if ($listener) {
    $proc = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
    $healthOk = $false
    try {
        $null = Invoke-RestMethod "http://127.0.0.1:$Port/health" -TimeoutSec 2
        $healthOk = $true
    } catch { }

    if ($healthOk -and -not $Restart) {
        Write-Ok "已有服务在运行（$($proc.ProcessName) PID $($proc.Id)），直接复用。"
        $reuse = $true
    } elseif ($proc) {
        Write-Warn "端口被 $($proc.ProcessName)（PID $($proc.Id)）占用，正在停止…"
        Stop-Process -Id $proc.Id -Force
        Start-Sleep -Seconds 1
    }
} else {
    Write-Ok "端口 $Port 空闲"
}

# ---------- 局域网地址 ----------
$candidates = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object {
        $_.IPAddress -notlike '127.*' -and
        $_.IPAddress -notlike '169.254.*' -and
        $_.InterfaceAlias -notmatch 'VMware|Loopback|vEthernet|WSL|Bluetooth|VirtualBox'
    } |
    Sort-Object @{ Expression = { if ($_.IPAddress -like '10.*') { 0 } elseif ($_.IPAddress -like '192.168.*') { 1 } else { 2 } } }, InterfaceIndex

$lanIps = @($candidates | Select-Object -ExpandProperty IPAddress -Unique)
$primaryIp = if ($lanIps.Count -gt 0) { $lanIps[0] } else { $null }

Write-Host ''
Write-Host '  +-- 访问地址 -------------------------------------------' -ForegroundColor DarkGray
Write-Host "  | 本机：   http://127.0.0.1:$Port" -ForegroundColor Green
foreach ($ip in $lanIps) {
    Write-Host "  | 局域网： http://${ip}:$Port" -ForegroundColor Green
}
if ($lanIps.Count -eq 0) { Write-Warn '没找到局域网 IPv4 地址，可能没连 Wi-Fi/网线。' }
Write-Host '  +--------------------------------------------------------' -ForegroundColor DarkGray

# 二维码：IP 变了自动重画，手机扫码即可
if ($primaryIp) {
    $qrCmd = "import segno; segno.make('http://${primaryIp}:$Port', error='m').save(r'docs/lan-qr.png', scale=12, border=3, dark='#0e1120', light='#ffffff')"
    & py -3.12 -c $qrCmd 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Ok "二维码已更新：docs\lan-qr.png（${primaryIp}:$Port）"
    } else {
        Write-Warn '二维码没更新（缺 segno 库）：py -3.12 -m pip install segno'
    }
}

Write-Host ''
Write-Host '  手机打不开时，用【管理员 PowerShell】执行一次：' -ForegroundColor Yellow
Write-Host "  New-NetFirewallRule -DisplayName `"Roco $Port`" -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow -Profile Private" -ForegroundColor Yellow
Write-Host ''

# ---------- 5. 启动 ----------
Write-Step "5/5 启动服务（关闭窗口或 Ctrl+C 即停止）"

if (-not $NoBrowser -and -not $reuse) {
    # 等 uvicorn 起来再开浏览器，避免“无法连接”空页面
    Start-Process -WindowStyle Hidden -FilePath 'powershell.exe' -ArgumentList @(
        '-NoProfile', '-Command', "Start-Sleep -Seconds 2; Start-Process 'http://127.0.0.1:$Port'"
    ) | Out-Null
}

if ($reuse) {
    Write-Host ''
    Write-Host '  服务已经在跑，无需重复启动。要强制重启请加 -Restart。' -ForegroundColor Green
    exit 0
}

try {
    & py -3.12 -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $Port
} finally {
    Write-Host ''
    Write-Host '  服务已停止。' -ForegroundColor DarkGray
}
