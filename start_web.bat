@echo off
rem One-click launcher for the LAN demo (double-click me).
rem Pass PowerShell switches through, e.g.: start_web.bat -Port 8001 -Restart -NoBrowser
setlocal
chcp 65001 >nul
title Roco Pokedex LAN

set "PS1=%~dp0tools\serve_lan.ps1"
if not exist "%PS1%" (
    echo [ERROR] tools\serve_lan.ps1 not found. Run this file from the repo root.
    pause
    exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
    echo.
    echo [ERROR] startup failed, exit code %RC%. See messages above.
    pause
)
endlocal
