@echo off
cd /d "%~dp0"
py -3 -m pip install "qrcode>=8,<9"
if errorlevel 1 echo QR install failed. Copy link still works without it.
pause
