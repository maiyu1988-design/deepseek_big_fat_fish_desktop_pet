@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo 首次啟動：正在建立獨立 Python 環境，請稍候...
    python -m venv .venv
    if errorlevel 1 (
        echo [錯誤] 找不到 Python，請先安裝 Python 3.10 或 3.11 並勾選 Add to PATH。
        pause
        exit /b 1
    )
)

if not exist ".venv\.deps_ok" (
    echo 正在安裝必要套件，請稍候...
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\pip.exe install -r requirements.txt
    if errorlevel 1 (
        echo [錯誤] 套件安裝失敗！請確認網路正常，並使用 Python 3.10 或 3.11。
        pause
        exit /b 1
    )
    echo ok > ".venv\.deps_ok"
)

start "" ".venv\Scripts\pythonw.exe" pet.py