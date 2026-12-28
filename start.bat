@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Starting Modular AI Video Automation Pipeline...
echo   Dashboard: http://127.0.0.1:8000
echo ============================================================
start "" http://127.0.0.1:8000
".\.venv\Scripts\python.exe" run.py
pause
