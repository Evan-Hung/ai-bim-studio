@echo off
chcp 65001 >nul
echo ========================================================
echo   正在启动 KiCad 10.0 并载入 DT-Node V1.0 硬件工程...
echo ========================================================

set "KICAD_EXE=C:\Program Files\KiCad\10.0\bin\kicad.exe"
set "PROJ_PATH=%~dp0kicad_project\DT_Node_V1.kicad_pro"

if exist "%KICAD_EXE%" (
    start "" "%KICAD_EXE%" "%PROJ_PATH%"
    echo 已成功打开 KiCad！
) else (
    echo [提示] 未在默认路径找到 KiCad 10.0，请直接在 KiCad 中点击“打开工程”，选中:
    echo %PROJ_PATH%
    pause
)
