@echo off
cd /d "%~dp0"
echo Private LAN or VPN only. Share your private IP and room code.
py -3 server.py --host 0.0.0.0
pause
