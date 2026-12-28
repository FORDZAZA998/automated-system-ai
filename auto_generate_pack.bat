@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Auto-Run Cutout Pack Builder (20 Scenes + 10 Characters)
echo ============================================================
set PYTHONIOENCODING=utf-8
".\.venv\Scripts\python.exe" "scripts\auto_build_cutout_pack.py"
echo.
echo Completed! Previews saved to assets\cutout_library\previews\
pause
