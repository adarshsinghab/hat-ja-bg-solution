@echo off
setlocal
cd /d "%~dp0"

set QT_OPENGL=software
set QT_QUICK_BACKEND=software
set QSG_RHI_BACKEND=software
set ORT_DISABLE_GPU=1
set PYTHONPATH=%cd%\src

rmdir /s /q dist 2>nul
rmdir /s /q build 2>nul

.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean ^
  --name "Hat-Ja BG Solution" ^
  --windowed ^
  --paths "%cd%\src" ^
  --icon "src\hatja\assets\app.ico" ^
  --add-data "src\hatja\assets;hatja\assets" ^
  --add-data "src\hatja\ui;hatja\ui" ^
  src\hatja\app.py

pause
endlocal
