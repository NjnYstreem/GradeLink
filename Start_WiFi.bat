@echo off
cd /d "%~dp0"
title GradeLink - Wireless mode
echo No cable or USB debugging is required.
echo Connect your phone and PC to the same trusted local network.
echo Choose the Wi-Fi or Ethernet IPv4 address in the next dialog.
echo If the phone cannot connect, run Allow_WiFi.bat as administrator once.
echo.
py -3 gradelink.py --wifi
pause
