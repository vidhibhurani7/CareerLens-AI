@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo          CareerLens AI - Launcher
echo ==========================================
echo.
python --version >nul 2>&1
if errorlevel 1 (
  echo Python was not found.
  echo Install Python 3.11 or newer and select "Add Python to PATH".
  echo Then close and reopen this window and run this file again.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating the project virtual environment...
  python -m venv .venv
  if errorlevel 1 goto error
)
call ".venv\Scripts\activate.bat"
echo Installing or checking required packages...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 goto error
echo.
echo Starting CareerLens AI...
echo Keep this window open while using the website.
echo Open http://127.0.0.1:8000 in your browser.
echo Press Ctrl+C here to stop the server.
echo.
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
pause
exit /b 0
:error
echo.
echo Something went wrong while setting up CareerLens AI.
echo Read the error above, then ask for help with a screenshot.
pause
exit /b 1
