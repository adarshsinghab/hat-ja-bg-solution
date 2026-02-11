@echo off
setlocal
cd /d "%~dp0"

set PYTHONPATH=%cd%\src

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] venv missing. Run 01_setup_venv.bat first.
  pause
  exit /b 1
)

.venv\Scripts\python.exe scripts\prepare_models_offline.py
pause
endlocal
