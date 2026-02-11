@echo off
setlocal
cd /d "%~dp0"

rmdir /s /q .venv 2>nul

python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\pip.exe install -r requirements.txt

echo ✅ venv ready (direct ONNX)
pause
endlocal
