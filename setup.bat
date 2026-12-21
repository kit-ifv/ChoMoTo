@echo off
setlocal enabledelayedexpansion

echo ################################################
echo #        Chomoto Application Installer         #
echo ################################################
echo.

:: 1. Check for Python
echo [1/4] Checking for Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.14 or later from https://www.python.org/
    pause
    exit /b 1
)
echo [OK] Python found.
echo.

:: 2. Check for Poetry
echo [2/4] Checking for Poetry...
python -m poetry --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Poetry not found. Installing Poetry...
    pip install poetry
    if !errorlevel! neq 0 (
        echo [ERROR] Failed to install Poetry via pip.
        pause
        exit /b 1
    )
)
echo [OK] Poetry found.
echo.

:: 3. Install Python Dependencies
echo [3/4] Installing Python dependencies via Poetry...
python -m poetry install
if %errorlevel% neq 0 (
    echo [ERROR] poetry install failed.
    pause
    exit /b 1
)
echo [OK] Python dependencies installed.
echo.

:: 4. Check for R
echo [4/4] Checking for R ...
R --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] R not found. Calculations might not work.
    echo Please install R from https://cran.r-project.org/
) else (
    echo [INFO] R found.
)
echo.

echo ###################################
echo #        Setup completed!         #
echo ###################################
echo.
echo To start the application, you can use:
echo python -m poetry run python src/main.py
echo.
echo Press any key to exit...
pause >nul
