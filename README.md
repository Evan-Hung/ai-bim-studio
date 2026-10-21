# 🏗️ 小型结构健康监测 (SHM) 数字孪生平台
### Civil Structural Health Monitoring Digital Twin Platform

[![Platform](https://img.shields.io/badge/Platform-Web%20%7C%20Three.js%20%7C%20ECharts-00f2fe.svg)](https://gitee.com/LiJunZan/digital-twin-platform)
[![Hardware](https://img.shields.io/badge/Hardware-ESP32%20%7C%20MPU6050%20%7C%20HX711-10b981.svg)](https://gitee.com/LiJunZan/digital-twin-platform)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## 🌟 项目简介

本平台是一套面向土木与建筑结构工程的**软硬件一体化、端到端小型结构健康监测 (SHM) 数字孪生系统**。平台打破了传统数字孪生“仅停留在动画展示与虚构图表”的局限，实现了从底层物理传感器采集、边缘微控制器通信，到上层 Web 三维空间镜像、动力学模态分析、动态贝叶斯网络 (DBN) 综合评估与国家规范鉴定报告生成的真实闭环。

> 📖 **针对师弟/接力开发者的详细实操手册**：请参阅本仓库根目录下的 [**《小型结构健康监测数字孪生平台_交接开发手册.md》**](./小型结构健康监测数字孪生平台_交接开发手册.md)。

---

## ⚡ 核心功能与亮点

1. **三维孪生空间沉浸式交互 (Three.js)**：
   - 支持 3 层真实框架构件渲染与分层剖切隔离（1F / 2F / 屋顶 / 全楼）；
   - 支持【实体着色】/【半透 X-Ray】/【骨架线框】模式一键切换；
   - **空间传感器发光脉冲信标 (Sensor Beacon)**：物理测点空间定位与动态光晕闪烁；
   - **构件射线探针 (Raycasting HUD)**：鼠标悬停任意梁柱即可读取构件类别、GUID 与局部受损风险。
2. **100Hz 双模态动力遥测 (ECharts)**：
   - 支持【时域微振动加速度波形】与【频域功率谱密度 (PSD) / OMA 工作模态辨识】无缝切换；
   - 毫秒级动态捕捉结构自振基频 $f_1, f_2$ 漂移，实时评估刚度留存率。
3. **多模态视觉巡检与贝叶斯推断**：
   - 无人机巡检视口：4K 原始外观 vs SAM 语义分割掩码双路对比与裂缝测距；
   - 动态贝叶斯网络 (DBN)：综合振动时序与表面缺陷，输出健康、轻度、中度、严重的后验概率分布柱状图（$\sum P = 1.0$）。
4. **国家标准智能鉴定终端 (SpecRAG)**：
   - 内置《民用建筑可靠性鉴定标准》(GB 50292-2015)，一键生成鉴定报告；
   - 按 `Ctrl+P` 可直接唤起浏览器无损打印与保存为 PDF。
5. **桌面软件级专业控制台**：
   - **双态纯中文 ↔ 纯英文系统级切换**（告别中英混杂）；
   - **多轴面板自由拖拽平滑缩放**（原生 Pointer Capture 隔离，支持双击回弹与 LocalStorage 记忆）。

---

## 🚀 极速上手 (Quick Start)

### 方式一：双击一键运行（推荐 Windows 用户）
1. 双击运行根目录下的 **`一键启动Web大屏.bat`**：
   - 自动启动本地 HTTP 服务并打开浏览器访问 `http://127.0.0.1:8766/dashboard.html`；
2. 双击运行根目录下的 **`一键启动硬件中继.bat`**：
   - 启动 Python 串口/WebSocket 中继服务（若未插单片机，将自动启动 50Hz 仿真数据流进行演示）。

### 方式二：命令行手动启动
```bash
# 1. 启动 Web 前端服务
python -m http.server 8766

# 2. 浏览器访问
http://127.0.0.1:8766/dashboard.html

# 3. 启动硬件数据中继 (可选)
python hardware/serial_bridge.py --port COM3
```

---

## 🔌 硬件接线与数据流链路

```
┌──────────────────┐        USB 串口 / Wi-Fi       ┌──────────────────────┐
│  物理结构与传感器  │ ───────────────────────────> │  ESP32-S3 采集节点   │
│ (MPU6050/HX711)  │                               │ (C++ 固件 100Hz 采样)│
└──────────────────┘                               └──────────┬───────────┘
                                                              │ JSON 数据流
                                                              ▼
┌──────────────────┐           WebSocket           ┌──────────────────────┐
│ Web 3D 孪生大屏   │ <─────────────────────────── │ Python 串口转发中继  │
│ (dashboard.html) │       ws://127.0.0.1:8765     │ (serial_bridge.py)   │
└──────────────────┘                               └──────────────────────┘
```

### 核心硬件接线定义
* **ESP32 3V3** ➔ 传感器 VCC (3.3V)
* **ESP32 GND** ➔ 传感器 GND (公共地)
* **ESP32 GPIO 21** ➔ MPU6050 SDA (I2C 数据线)
* **ESP32 GPIO 22** ➔ MPU6050 SCL (I2C 时钟线)
* **ESP32 GPIO 18/19** ➔ HX711 微应变 DT / SCK 数据时钟线

---

## 📂 项目目录结构导航

```text
digital-twin-platform/
├── README.md                                # 项目总览与使用说明
├── 小型结构健康监测数字孪生平台_交接开发手册.md   # 核心交接手册（含选型、引脚图、科研进阶路线）
├── dashboard.html                           # 根目录便捷入口
├── 一键启动Web大屏.bat                          # 一键启动 Web 服务并打开页面
├── 一键启动硬件中继.bat                         # 一键启动串口中继脚本
├── .gitignore                               # Git 忽略配置
│
├── web/                                     # Web 前端
│   └── dashboard.html                       # 数字孪生核心看板源码
│
├── hardware/                                # 硬件采集与通信
│   ├── esp32_firmware/                      # ESP32 固件源码 (.ino)
│   │   └── esp32_mpu6050_collector.ino
│   ├── serial_bridge.py                     # Python 串口转 WebSocket 中继
│   └── README_HARDWARE.md                   # 硬件使用说明
│
├── algorithms/                              # 算法与机理层
│   ├── mode/                                # 核心算法包源码
│   │   └── src/
│   │       ├── ai_layer/                    # 1D-CNN, GNN 结构损伤定位与回归
│   │       ├── physics_layer/               # 有限元更新与动力学参数反演
│   │       ├── twin_core/                   # 动态贝叶斯网络 (DBN) 综合评估
│   │       ├── decision_layer/              # SpecRAG 规程报告生成
│   │       └── vision_layer/                # 巡检裂缝检测
│   ├── framework_design.md                  # 系统架构设计
│   ├── data_schema.md                       # 数据接口定义
│   └── implementation_plan.md               # 阶段实施规划
│
├── docs/                                    # 文档与成果支撑
│   ├── patent/                              # 专利布局与交底书提纲
│   ├── system_architecture.pdf              # 系统架构图
│   ├── 小论文/                              # GNN 与动力学校准学术论文资料
│   └── 专利交底与软著/                       # 课题组已授权/申请的软著与专利参考
│
└── data/                                    # 示例数据
    ├── sample_sensor_payload.json           # 传感器输入 JSON 样例
    └── README_DATA.md                       # 数据集说明
```

---

## 🎓 科研成果与进阶指南

本平台可作为硕士学位论文、大创竞赛、横向课题及发明专利的完整孵化底座：
1. **产品化提升**：利用立创EDA将 ESP32 与传感器集成至自研 PCB，使用 Fusion 360 设计外壳并 3D 打印封装；
2. **机理深化**：接入 `algorithms/mode/src/physics_layer` 下的 Newmark-beta 与 Abaqus 动力学求解器，实现物理一致性参数校准；
3. **论文投稿**：可冲击 *Automation in Construction* (AIC) 或土木健康监测领域 SCI 顶刊。
