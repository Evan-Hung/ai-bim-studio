# 🎯 DT-Node V1.0 智能数字孪生传感节点 · 完整开发全案

> **项目名称**：DT-Node V1.0（微型无线结构微振与倾角数字孪生传感终端）  
> **所属系统**：小型结构健康监测 (SHM) 数字孪生运维平台  
> **设计目标**：实现“**电路从0设计 ➔ 网页虚拟硬件仿真 ➔ 3D外壳建模 ➔ 厂家打板打样 ➔ 数字孪生闭环联调**”完整产品化落地。

---

## 一、 为什么要做这个一体化产品案例？

在结构健康监测与数字孪生工程中，传统的商业采集仪（如动辄数万元的数据采集箱）体积庞大、依赖市电布线、通信协议封闭，无法灵活吸附部署到建筑梁柱节点上。

本案例打造的 **`DT-Node V1.0`** 具备以下颠覆性优势：
1. **极致小巧便携**：外形仅 $52.5\text{ mm} \times 36.5\text{ mm} \times 16\text{ mm}$，重量不足 45 克，底部自带强力磁吸，1 秒快速吸附于钢结构与桥梁支座；
2. **高频双模态遥测**：硬件支持 50Hz/100Hz 微震加速度时程采集与 $\pm 0.02^\circ$ 倾角计算；
3. **无线物联直传**：ESP32 内置 Wi-Fi/BLE，无需布线，毫秒级将标准 JSON 数据包广播至局域网；
4. **全套工业级文件齐备**：仿真文件、电气原理、立创 SMT 物料表、3D 外壳切片 STL 全套落盘，随时可投产！

---

## 二、 交付文件体系导航

```text
case_DT_Node_V1/
├── README_CASE_OVERVIEW.md                  # 本全案总览与操作手册
├── generate_enclosure_stl.js                # Node.js 自动化生成 3D 外壳 STL 的工具
│
├── wokwi_simulation/                        # 🕹️ 虚拟硬件仿真沙盒 (网页一键秒开)
│   ├── diagram.json                         # Wokwi 硬件电路连线描述文件
│   ├── sketch.ino                           # ESP32 固件源码 (含Wi-Fi与MPU6050采集)
│   └── README_WOKWI.md                      # 30秒免硬件在线仿真运行指南
│
├── schematic_and_pcb/                       # ⚡ 电路原理图与生产物料规范
│   ├── SCHEMATIC_DESIGN_GUIDE.md            # 电气设计规范 (电源/LDO/滤波/ESP32最小系统)
│   └── BOM_DT_Node_V1_LCSC.csv              # 立创 SMT 贴片加工专属物料清单 (含LCSC编号)
│
└── enclosure_3d/                            # 📦 3D 外壳建模与制造工程
    ├── DT_Node_Bottom_Case.stl              # 底壳 3D 打印模型 (含热熔柱/磁吸槽/Type-C孔)
    ├── DT_Node_Top_Lid.stl                  # 上盖 3D 打印模型 (含配合止口/LED导光孔)
    ├── dt_node_enclosure.scad               # OpenSCAD 参数化建模源码 (可微调长宽高公差)
    └── README_ENCLOSURE.md                  # 外壳装配、热熔铜螺母压入与打样指南
```

---

## 三、 贯穿全案的闭环实操指引

### 步骤 1：在浏览器中 30 秒验证仿真（0 元成本验证）
1. 访问 [https://wokwi.com/projects/new/esp32](https://wokwi.com/projects/new/esp32)；
2. 将 `wokwi_simulation/diagram.json` 和 `sketch.ino` 分别复制进 Wokwi 对应窗口；
3. 添加库 `Adafruit MPU6050` 并点击运行 ▶️，即可看到虚拟传感器在虚拟 Wi-Fi 下以 50Hz 持续吐出实时振动 JSON 数据！

### 步骤 2：立创EDA 导入原理图与嘉立创一键打样（PCBA 制作）
1. 打开 [立创EDA 专业版](https://lceda.cn/)，新建工程；
2. 参照 `schematic_and_pcb/SCHEMATIC_DESIGN_GUIDE.md` 连线，导入 `BOM_DT_Node_V1_LCSC.csv`；
3. 导出 Gerber 文件后，在嘉立创下单选择 **“双层板 + 经济型 SMT 贴片”**，工厂自动化贴片焊好寄回成品板（单次打样约百元左右）。

### 步骤 3：外壳 3D 打印与热熔螺母组装（外壳制作）
1. 将 `enclosure_3d/` 目录下的两个 `.stl` 文件上传至 [嘉立创三维猴](https://www.sanweihou.com/)；
2. 材质选择：**高韧性光敏树脂（白色或哑黑）**，一套仅需 10~15 元；
3. 收到后，用电烙铁将 4 颗 M3 热熔铜螺母压入底壳柱子，底部贴入 12mm 强力磁铁，放入 PCB 板拧紧螺丝扣合上盖！

### 步骤 4：连通数字孪生平台大屏（虚实闭环）
1. 终端运行中继脚本：
   ```bash
   python hardware/serial_bridge.py
   ```
2. 浏览器打开平台的 [`web/dashboard.html`](file:///C:/JunzanLi_project/digital-twin-platform/web/dashboard.html)；
3. 晃动或敲击实体传感器节点，大屏上的 **3D 建筑视口脉冲光环即刻同步呼吸变色，左侧 100Hz ECharts 画出清晰的微震加速度时程与 OMA 自功率谱密度基频识别峰值**！
