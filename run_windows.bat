@echo off
cd /d "%~dp0"

echo =========================================
echo Coupon OCR QR Enhanced - Launcher
echo =========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found.
    echo Please run install_windows.bat first.
    pause
    exit /b 1
)

if not exist "app.py" (
    echo ERROR: app.py not found.
    pause
    exit /b 1
)

echo Starting app...
".venv\Scripts\python.exe" app.py

if errorlevel 1 (
    echo.
    echo ERROR: The app crashed or failed to start.
    pause
    exit /b 1
)

pause
