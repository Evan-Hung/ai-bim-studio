# 🕹️ DT-Node V1.0 在线硬件仿真沙盒运行指引

不用买任何硬件、不用插线，30 秒在浏览器里跑起虚拟单片机与加速度传感器！

---

## ⚡ 极速 3 步跑通仿真

1. 打开浏览器访问 **[https://wokwi.com/projects/new/esp32](https://wokwi.com/projects/new/esp32)**；
2. **复制电路配置**：
   - 在 Wokwi 页面上方点击 **`diagram.json`** 标签；
   - 将本目录下的 [`diagram.json`](./diagram.json) 内容全选复制并粘贴替换进去；
   - （此时页面中央会立刻自动生成一块 ESP32 开发板、MPU6050 传感器以及一颗状态指示 LED）；
3. **复制固件代码**：
   - 点击 **`sketch.ino`** 标签，将本目录下的 [`sketch.ino`](./sketch.ino) 内容粘贴替换进去；
   - 点击页面左侧的 **Library Manager (库管理器)**，搜索并添加：`Adafruit MPU6050` 和 `Adafruit Unified Sensor`；
4. **点击播放运行 (▶️ Play)**：
   - 观察右下方 Serial Monitor (串口监视器)，会看到系统连接虚拟 Wi-Fi 并以 50Hz 开始连续打印 JSON 报文！
   - **交互测试**：在仿真运行时，用鼠标点击左侧画布上的 **`MPU6050 传感器`**，屏幕上会弹出演示滑块，用鼠标拖动加速度或旋转传感器，右侧打印出的加速度和倾角数值会即时变化！
