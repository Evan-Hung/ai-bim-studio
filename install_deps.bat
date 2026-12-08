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
echo   AI-BIM Studio V4 Pro - Installing Dependencies (Tsinghua Mirror)
echo ========================================================================
if defined PYEXE (
    "%PYEXE%" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn
) else (
    where py >nul 2>nul
    if %errorlevel% equ 0 (
        py -3 -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn
    ) else (
        echo [ERROR] Python 3.10-3.12 not found. Please install Python 3.11 first.
        pause
        exit /b 1
    )
)
echo.
echo [DONE] Ready! Double-click start_cockpit.bat to launch V4 Pro Studio.
pause
