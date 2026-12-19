@echo off
cd /d "%~dp0"
title GradeLink - Optional preview support
echo Installs Pillow and MSS from PyPI for workspace detection and preview.
choice /C YN /M "Install optional preview packages"
if errorlevel 2 exit /b 0
py -3 -m pip install "Pillow>=11,<13" "mss>=9,<11"
if errorlevel 1 echo Installation failed. Check Python and internet access.
pause
