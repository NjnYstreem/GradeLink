@echo off
cd /d "%~dp0"
title GradeLink - Remove optional firewall rule
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Allow_WiFi.ps1" -Remove
pause
