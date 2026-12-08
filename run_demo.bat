@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0"

set "PYEXE="
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PYEXE (
    where python >nul 2>nul && set "PYEXE=python"
)

echo ========================================================================
echo   AI-BIM V2 Flagship Batch Generator (IFC4 + 3D Walkthrough + Excel BOQ)
echo ========================================================================

if defined PYEXE (
    "%PYEXE%" -X utf8 -m engine.pipeline configs\commercial_plaza_office_default.json
) else (
    py -3 -X utf8 -m engine.pipeline configs\commercial_plaza_office_default.json
)
if %errorlevel% neq 0 (
    echo [ERROR] Run failed. Please install dependencies: pip install -r requirements.txt
    pause
    exit /b 1
)
echo [DONE] Check outputs\ folder for .ifc, walkthrough_3d.html, cost_boq_report.xlsx
pause
