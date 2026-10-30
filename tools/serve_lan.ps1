# 局域网演示一键启动（Windows / PowerShell）
# 用法：右键“使用 PowerShell 运行”，或在 PowerShell 里执行 .\tools\serve_lan.ps1
# 手机与电脑连同一个 Wi-Fi，扫 docs/lan-qr.png 或访问 http://<电脑内网IP>:8000

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

if (-not (Test-Path 'frontend/dist/index.html')) {
    Write-Host '首次运行：构建前端…' -ForegroundColor Cyan
    Push-Location frontend
    npm ci
    npm run build
    Pop-Location
}

$ips = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
    Select-Object -ExpandProperty IPAddress

Write-Host ''
Write-Host '本机：   http://127.0.0.1:8000' -ForegroundColor Green
foreach ($ip in $ips) { Write-Host "局域网： http://${ip}:8000" -ForegroundColor Green }
Write-Host ''
Write-Host '若手机打不开：管理员 PowerShell 执行' -ForegroundColor Yellow
Write-Host '  New-NetFirewallRule -DisplayName "Roco 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private'
Write-Host ''

py -3.12 -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
