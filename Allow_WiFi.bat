@echo off
cd /d "%~dp0"
title GradeLink - Private network firewall setup
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Allow_WiFi.ps1"
pause
