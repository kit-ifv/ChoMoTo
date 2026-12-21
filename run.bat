@echo off
echo Starting Chomoto Application...
python -m poetry run python src/main.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Application failed to start.
    echo Did you run setup.bat first?
    pause
)
