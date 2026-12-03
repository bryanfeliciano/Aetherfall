@echo off
cd /d "%~dp0"
echo Aetherfall local server. Open http://localhost:8080
echo Press Ctrl+C to stop.
py -3 server.py
pause
