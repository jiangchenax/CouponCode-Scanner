@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found. Run install_windows.bat first.
    pause
    exit /b 1
)

if not exist "input" mkdir input
if not exist "outputs" mkdir outputs

".venv\Scripts\python.exe" cli.py --input input --output outputs\qr_result.xlsx --mode qr
pause
