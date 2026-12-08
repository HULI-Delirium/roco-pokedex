@echo off
rem 双击运行：调用 PowerShell 脚本，绕过本机执行策略。
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\publish_github.ps1" %*
