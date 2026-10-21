@echo off
chcp 65001 >nul
echo ========================================================
echo   🔌 正在启动 结构健康监测 串口/WebSocket 数据中继服务...
echo ========================================================
echo.
python hardware/serial_bridge.py
pause
