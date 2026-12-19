@echo off
setlocal
pushd "%~dp0" || exit /b 1
echo GradeLink 1.0.1 - Windows x64
echo.
echo 1. Build portable app
echo 2. Build portable app and installer ^(requires Inno Setup 6^)
echo 3. Cancel
choice /c 123 /n /m "Choose 1, 2 or 3: "
if errorlevel 3 goto done
if errorlevel 2 (set "option=") else (set "option=-PortableOnly")
set "python_exe="
for /f "delims=" %%P in ('py -3.12 -c "import sys; print(sys.executable)" 2^>nul') do set "python_exe=%%P"
if not defined python_exe for /f "delims=" %%P in ('python -c "import sys; print(sys.executable)" 2^>nul') do set "python_exe=%%P"
if not defined python_exe (
 echo Install 64-bit Python 3.12 with the Python launcher and Tkinter, then retry.
 goto finish
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build_Windows.ps1" -Python "%python_exe%" %option%
if errorlevel 1 (
 echo Build failed. See the error above.
 goto finish
)
echo Build finished. Keep GradeLink.exe together with its supporting files.
start "" "%~dp0build\release"
:finish
pause
:done
popd
endlocal
