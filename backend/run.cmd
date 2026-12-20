@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] .venv not found. Run: py -3.12 -m venv .venv
  echo         then: .venv\Scripts\python.exe -m pip install -r requirements-dev.txt
  pause
  exit /b 1
)

echo API docs: http://127.0.0.1:8000/docs
echo Close this window to stop the backend.
echo.
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pause
