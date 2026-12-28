@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo First run: creating Python virtual environment, please wait...
    python -m venv .venv
    if errorlevel 1 (
        echo [Error] Python not found. Please install Python 3.10 or 3.11 and check "Add Python to PATH".
        pause
        exit /b 1
    )
)

if not exist ".venv\.deps_ok" (
    echo Installing required packages, please wait...
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\pip.exe install -r requirements.txt
    if errorlevel 1 (
        echo [Error] Package installation failed. Check internet connection and use Python 3.10 or 3.11.
        pause
        exit /b 1
    )
    echo ok > ".venv\.deps_ok"
)

start "" ".venv\Scripts\pythonw.exe" lang_launcher.py en