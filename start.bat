@echo off
:: Switch to the drive where the script is located
%~d0
:: Switch to the directory where the script is located
cd "%~dp0"

echo ======================================================
echo           GIWA Sepolia Automation - START
echo ======================================================
echo Current Directory: %cd%
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found! Please install Python and add to PATH.
    pause
    exit
)

:: Run the orchestrator
echo [INFO] Starting multi_run.py...
python multi_run.py

echo.
echo ======================================================
echo           Tasks finished. Press any key to exit.
echo ======================================================
pause
