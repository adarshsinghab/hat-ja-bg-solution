@echo off
setlocal
cd /d %~dp0

rmdir /s /q .venv 2>nul

python -m venv .venv
if errorlevel 1 (
  echo [ERROR] venv create failed
  pause
  exit /b 1
)

.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\pip.exe install -r requirements.txt
if errorlevel 1 (
  echo [ERROR] install failed
  pause
  exit /b 1
)

echo ✅ venv ready
pause
endlocal
