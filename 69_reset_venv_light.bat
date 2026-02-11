@echo off
setlocal
cd /d "%~dp0"

rmdir /s /q .venv 2>nul

python -m venv .venv
if errorlevel 1 (
  echo [ERROR] venv creation failed
  pause
  exit /b 1
)

.venv\Scripts\python.exe -m pip install --upgrade pip

REM Install deps (rembg + ort) - but DO NOT allow scipy/pymatting to remain
.venv\Scripts\pip.exe install ^
  PySide6==6.7.3 ^
  Pillow==10.4.0 ^
  numpy==2.0.2 ^
  onnxruntime==1.19.2 ^
  rembg==2.0.61 ^
  pyinstaller==6.10.0

REM Force remove these two if pip pulled them
.venv\Scripts\pip.exe uninstall -y scipy pymatting

REM Show what is installed (sanity)
.venv\Scripts\python.exe -c "import pkgutil; print('scipy' in [m.name for m in pkgutil.iter_modules()])"
.venv\Scripts\python.exe -c "import pkgutil; print('pymatting' in [m.name for m in pkgutil.iter_modules()])"

echo ✅ Done. scipy/pymatting must both print False above.
pause
endlocal
