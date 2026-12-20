@echo off
title Sentinel-VRU Launcher
cd /d "%~dp0"

echo ========================================================
echo   SENTINEL-VRU ^| Vulnerable Road User Shield (IITM 2027)
echo ========================================================

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] Creating Python 3.11 virtual environment...
  where uv >nul 2>nul
  if %errorlevel%==0 (
    uv venv .venv --python 3.11
    uv pip install --python .venv\Scripts\python.exe -r backend\requirements.txt
  ) else (
    python -m venv .venv
    .venv\Scripts\pip.exe install -r backend\requirements.txt
  )
)

if not exist "frontend\node_modules" (
  echo [2/4] Installing frontend dependencies...
  pushd frontend
  call npm install
  popd
)

echo [3/4] Starting FastAPI Edge-Vision Backend on http://localhost:8000 ...
start "Sentinel-VRU Backend" cmd /k "cd /d %~dp0 && set PYTHONPATH=%~dp0backend && .venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

timeout /t 2 /nobreak >nul

echo [4/4] Starting React HUD Frontend on http://localhost:5173 ...
start "Sentinel-VRU Frontend" cmd /k "cd /d %~dp0\frontend && npm run dev"

echo.
echo Both services are launching!
echo   - Safety HUD : http://localhost:5173
echo   - API Docs   : http://localhost:8000/docs
echo.
pause
