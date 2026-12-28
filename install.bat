@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Automated System AI - 2D Cutout Video Studio Installer
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.10+ not found in PATH.
    echo Please install Python from https://www.python.org/downloads/
    echo and make sure to check "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/5] Creating Python virtual environment (.venv)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv
        pause
        exit /b 1
    )
) else (
    echo [1/5] Virtual environment (.venv) already exists.
)

echo [2/5] Installing Python dependencies (including Playwright & Auto-FFmpeg)...
".\.venv\Scripts\python.exe" -m pip install --upgrade pip
".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] pip install failed.
    pause
    exit /b 1
)

echo [3/5] Checking browser engine for 2D Cutout renderer...
if not exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    if not exist "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" (
        echo Chrome/Edge not detected in default paths - installing Playwright Chromium...
        ".\.venv\Scripts\python.exe" -m playwright install chromium
    ) else (
        echo Found Microsoft Edge - ready to render.
    )
) else (
    echo Found Google Chrome - ready to render.
)

echo [4/5] Preparing .env configuration file...
if not exist ".env" (
    copy /Y ".env.example" ".env" >nul
    echo Created .env from .env.example (enter your GEMINI_API_KEY in Dashboard Settings).
) else (
    echo Existing .env preserved.
)

echo [5/5] Initializing 10 starter characters and 8 starter 2D vector scenes...
".\.venv\Scripts\python.exe" scripts\auto_build_cutout_pack.py

echo.
echo ============================================================
echo   Installation Complete!
echo   Double-click "start.bat" to launch the Studio Dashboard
echo   at http://127.0.0.1:8000
echo ============================================================
pause
