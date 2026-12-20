@echo off
setlocal
cd /d "%~dp0"

echo Starting dev server with LAN access...
echo.
echo Look for the line "Network:" below, then open that URL on your phone.
echo Phone and PC must be on the same Wi-Fi.
echo.

call npm run dev -- --host
pause
