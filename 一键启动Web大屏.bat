@echo off
chcp 65001 >nul
echo ========================================================
echo   🏗️ 正在启动 小型结构健康监测 (SHM) 数字孪生Web控制台...
echo ========================================================
echo.
echo 本地服务端口: 8766
echo 访问地址: http://127.0.0.1:8766/dashboard.html
echo.

start "" "http://127.0.0.1:8766/dashboard.html"
python -m http.server 8766
pause
