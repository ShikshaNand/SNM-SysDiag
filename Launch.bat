@echo off
title SNM SysDiag Launcher
echo ==================================================
echo          SNM SYSDIAG LAUNCHER & INSTALLER
echo ==================================================
echo.

:: Check if Python is installed
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python was not found in your system PATH.
    echo Please download and install Python from https://www.python.org/ and select
    echo the option to "Add Python to PATH".
    echo.
    pause
    exit /b
)

:: Install/Upgrade dependencies from requirements.txt
echo [INFO] Checking and installing required dependencies...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [WARNING] Dependency check encountered warnings/errors.
    echo.
)

:: Start Flask app
echo [INFO] Launching SNM SysDiag telemetry server...
echo [INFO] Opening system browser to http://127.0.0.1:5000...
echo.
python app.py
pause