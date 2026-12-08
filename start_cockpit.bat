@echo off
setlocal
cd /d "%~dp0"

set "PYEXE="
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
if not defined PYEXE (
    where python >nul 2>nul && set "PYEXE=python"
)

echo ========================================================================
echo   AI-BIM Digital Twin Cockpit V2 Flagship
echo   Opening browser: http://127.0.0.1:8765
echo ========================================================================

if defined PYEXE (
    "%PYEXE%" -X utf8 "%~dp0launch_cockpit.py" %*
) else (
    where py >nul 2>nul
    if %errorlevel% equ 0 (
        py -3 -X utf8 "%~dp0launch_cockpit.py" %*
    ) else (
        echo [ERROR] Python 3.10-3.12 not found. Please install Python and run:
        echo         pip install -r requirements.txt
        pause
        exit /b 1
    )
)
if %errorlevel% neq 0 pause
