@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo 初回起動：Python仮想環境を作成しています...
    python -m venv .venv
    if errorlevel 1 (
        echo [エラー] Pythonが見つかりません。Python 3.10 または 3.11 をインストールし、Add Python to PATH にチェックを入れてください。
        pause
        exit /b 1
    )
)

if not exist ".venv\.deps_ok" (
    echo 必要なパッケージをインストールしています...
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\pip.exe install -r requirements.txt
    if errorlevel 1 (
        echo [エラー] パッケージの導入に失敗しました。通信環境と Python 3.10 または 3.11 を確認してください。
        pause
        exit /b 1
    )
    echo ok > ".venv\.deps_ok"
)

start "" ".venv\Scripts\pythonw.exe" lang_launcher.py ja