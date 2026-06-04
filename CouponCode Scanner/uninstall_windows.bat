@echo off
cd /d "%~dp0"

echo =========================================
echo Coupon OCR QR Enhanced - Uninstaller
echo =========================================
echo This will remove the local .venv and cache folders in this project.
echo It will NOT uninstall system Python.
echo.
set /p CONFIRM=Type Y and press Enter to continue: 
if /I not "%CONFIRM%"=="Y" (
    echo Cancelled.
    pause
    exit /b 0
)

if exist ".venv" rmdir /s /q ".venv"
if exist "__pycache__" rmdir /s /q "__pycache__"
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

echo Done. You may now delete this project folder manually.
pause
