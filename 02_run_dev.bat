@echo off
setlocal

REM Go to the folder where this BAT exists (always)
cd /d "%~dp0" || (
  echo [ERROR] Cannot access script folder: %~dp0
  pause
  exit /b 1
)

REM Force CPU/software rendering
set QT_OPENGL=software
set QT_QUICK_BACKEND=software
set QSG_RHI_BACKEND=software
set ORT_DISABLE_GPU=1

REM Add src to Python path
set PYTHONPATH=%cd%\src

REM Verify python exists
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Missing .venv\Scripts\python.exe
  echo Run 01_setup_venv.bat first.
  pause
  exit /b 1
)

REM Run
".venv\Scripts\python.exe" -m hatja

pause
endlocal
