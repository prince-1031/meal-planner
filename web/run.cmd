@echo off
setlocal
cd /d "%~dp0"

if not exist "node_modules" (
  echo Installing frontend dependencies, please wait...
  call npm install --no-audit --no-fund
)

echo Frontend: http://localhost:5173
echo Close this window to stop the frontend.
echo.
call npm run dev
pause
