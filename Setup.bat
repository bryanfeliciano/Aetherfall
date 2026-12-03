@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 goto missing
py -3 -c "import sys; assert sys.version_info >= (3,11)"
if errorlevel 1 goto missing
echo Setup complete. No additional packages required.
pause
exit /b 0
:missing
echo Install Python 3.11 or newer with the Windows Python launcher.
echo https://www.python.org/downloads/
pause
exit /b 1
