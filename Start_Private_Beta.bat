@echo off
cd /d "%~dp0"
py -3 tools\start_private_beta.py %*
pause
