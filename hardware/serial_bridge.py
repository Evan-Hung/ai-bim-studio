"""
串口数据转 WebSocket 中继服务 (Serial to WebSocket Bridge)
小型结构健康监测 (SHM) 数字孪生平台配套工具

功能：
1. 自动或手动监听 ESP32 传入的串口 JSON 数据包；
2. 建立本地 WebSocket 服务器 (默认端口 8765)；
3. 将实时振动、倾角、应变遥测流毫秒级广播给前端 dashboard.html。

依赖库安装：
pip install pyserial websockets
"""

import sys
import json
import asyncio
import argparse
import serial
import serial.tools.list_ports

try:
    import websockets
except ImportError:
    print("❌ 缺少 websockets 库，请先执行: pip install websockets pyserial")
    sys.exit(1)

connected_clients = set()

def auto_detect_serial_port():
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        return None
    for p in ports:
        desc = p.description.lower()
        if "ch340" in desc or "cp210" in desc or "usb" in desc or "uart" in desc:
            return p.device
    return ports[0].device

async def serial_reader(port, baudrate):
    print(f"🔌 正在尝试打开串口: {port} (波特率: {baudrate})...")
    try:
        ser = serial.Serial(port, baudrate, timeout=0.05)
        print(f"✅ 串口 {port} 已成功连接！正在监听传感器数据流...")
    except Exception as e:
        print(f"⚠️ 无法打开串口 {port}: {e}")
        print("💡 提示：若未连接物理单片机，将自动启动模拟数据生成器 (Mock Mode)...")
        await run_mock_generator()
        return

    while True:
        try:
            if ser.in_waiting:
                raw_line = ser.readline().decode('utf-8', errors='ignore').strip()
                if raw_line.startswith('{') and raw_line.endswith('}'):
                    # 广播给已连接的 Web 大屏
                    if connected_clients:
                        await asyncio.gather(*[client.send(raw_line) for client in connected_clients], return_exceptions=True)
            await asyncio.sleep(0.005)
        except Exception as e:
            print(f"串口读取异常: {e}")
            await asyncio.sleep(1)

async def run_mock_generator():
    """未接物理硬件时的模拟发包器，保障页面随时可演示"""
    import math
    import time
    t = 0.0
    print("🚀 模拟生成器已启动：每 20ms 发送 50Hz 仿真加速度信号...")
    while True:
        t += 0.02
        # 合成含高频微振动和随机噪声的加速度信号
        ax = 0.8 * math.sin(2 * math.pi * 2.45 * t) + 0.3 * math.sin(2 * math.pi * 8.2 * t)
        ay = 0.5 * math.cos(2 * math.pi * 2.45 * t)
        az = 9.8 + 0.2 * math.sin(2 * math.pi * 1.2 * t)
        # 模拟电量与太阳能充电状态
        sim_bat_v = round(4.08 + 0.08 * math.sin(t * 0.1), 2)
        sim_bat_pct = min(100, max(15, int((sim_bat_v - 3.4) / 0.8 * 100)))
        payload = json.dumps({
            "type": "TELEMETRY",
            "ts": int(time.time() * 1000),
            "node_id": "DT-NODE-01",
            "ax": round(ax, 3),
            "ay": round(ay, 3),
            "az": round(az, 3),
            "temp": round(24.5 + 0.2 * math.sin(t * 0.05), 1),
            "bat_v": sim_bat_v,
            "bat_pct": sim_bat_pct,
            "solar_charging": True,
            "low_power": sim_bat_pct < 20,
            "gps_lock": True,
            "lat": 23.09124,
            "lon": 113.34218,
            "alt": 38.5,
            "bridge_span": "K12+450跨中"
        })
        if connected_clients:
            await asyncio.gather(*[client.send(payload) for client in connected_clients], return_exceptions=True)
        await asyncio.sleep(0.02)

async def ws_handler(websocket):
    connected_clients.add(websocket)
    client_ip = websocket.remote_address
    print(f"🌐 前端 Web 客户端已连接: {client_ip} (当前在线: {len(connected_clients)})")
    try:
        await websocket.wait_closed()
    finally:
        connected_clients.remove(websocket)
        print(f"🔌 前端 Web 客户端断开: {client_ip}")

async def main():
    parser = argparse.ArgumentParser(description="SHM Digital Twin Serial to WebSocket Bridge")
    parser.add_argument("--port", type=str, default="", help="串口号 (如 COM3), 留空则自动检测")
    parser.add_argument("--baud", type=int, default=115200, help="波特率 (默认 115200)")
    parser.add_argument("--ws-port", type=int, default=8765, help="WebSocket 监听端口 (默认 8765)")
    args = parser.parse_args()

    target_port = args.port or auto_detect_serial_port()

    async with websockets.serve(ws_handler, "127.0.0.1", args.ws_port):
        print("="*60)
        print(f"🚀 结构健康监测数字孪生数据中继服务已启动")
        print(f"📡 WebSocket 服务地址: ws://127.0.0.1:{args.ws_port}")
        print("="*60)
        if target_port:
            await serial_reader(target_port, args.baud)
        else:
            print("⚠️ 未检测到可用物理串口设备，自动切换至模拟信号生成模式！")
            await run_mock_generator()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n中继服务已退出。")
