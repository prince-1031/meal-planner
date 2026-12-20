@echo off
setlocal
echo ==========================================
echo   Meal Week - one click start
echo ==========================================
echo.
echo Opening two windows:
echo   1) API      http://127.0.0.1:8000/docs
echo   2) Web      http://localhost:5173
echo.
echo Keep those windows open. Close them to stop.
echo.

start "MealWeek-API" cmd /k ""%~dp0backend\run.cmd""
start "MealWeek-WEB" cmd /k ""%~dp0web\run.cmd""

echo Waiting for services...
timeout /t 10 /nobreak >nul

start "" http://localhost:5173

echo.
echo If the browser did not open, visit: http://localhost:5173
timeout /t 8 /nobreak >nul
