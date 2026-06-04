@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo =========================================
echo Coupon OCR QR Enhanced - Installer
echo =========================================
echo Project folder: %CD%
echo.

if not exist "requirements.txt" (
    echo ERROR: requirements.txt not found.
    echo Please run this file from the project root folder.
    pause
    exit /b 1
)

set PYTHON_CMD=

echo Detecting Python...
py -3.11 --version >nul 2>nul
if not errorlevel 1 (
    set PYTHON_CMD=py -3.11
    goto python_found
)

py -3 --version >nul 2>nul
if not errorlevel 1 (
    set PYTHON_CMD=py -3
    goto python_found
)

python --version >nul 2>nul
if not errorlevel 1 (
    set PYTHON_CMD=python
    goto python_found
)

python3 --version >nul 2>nul
if not errorlevel 1 (
    set PYTHON_CMD=python3
    goto python_found
)

echo Python was not found.
echo Trying to install Python 3.11 with winget...
winget --version >nul 2>nul
if errorlevel 1 (
    echo ERROR: winget is not available.
    echo Please install Python 3.11 manually from https://www.python.org/downloads/
    echo During installation, select: Add python.exe to PATH
    pause
    exit /b 1
)

winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements

echo.
echo Re-detecting Python...
py -3.11 --version >nul 2>nul
if not errorlevel 1 (
    set PYTHON_CMD=py -3.11
    goto python_found
)

python --version >nul 2>nul
if not errorlevel 1 (
    set PYTHON_CMD=python
    goto python_found
)

echo ERROR: Python installation was not detected.
echo Please restart this installer, or install Python manually.
pause
exit /b 1

:python_found
echo Python found:
%PYTHON_CMD% --version

echo.
echo Creating virtual environment...
if not exist ".venv\Scripts\python.exe" (
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo Existing .venv found. Skipping creation.
)

echo.
echo Upgrading pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo ERROR: Failed to upgrade pip.
    pause
    exit /b 1
)

echo.
echo Installing dependencies. This may take a few minutes...
".venv\Scripts\python.exe" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo Verifying packages...
".venv\Scripts\python.exe" -c "import cv2, numpy, PIL, openpyxl, zxingcpp; import winrt.windows.media.ocr; print('Packages OK')"
if errorlevel 1 (
    echo ERROR: Package verification failed.
    pause
    exit /b 1
)

echo.
echo =========================================
echo Installation completed.
echo Next step: run run_windows.bat
echo =========================================
pause
