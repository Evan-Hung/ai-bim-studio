# AI-BIM Studio V4 Pro · 智能建造全生命周期数字孪生工作台

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-38bdf8.svg)](https://www.python.org/)
[![OpenBIM IFC4](https://img.shields.io/badge/OpenBIM-IFC4%20%2B%2017%20Formats-10b981.svg)](#核心能力一览)
[![Live 3D Demo](https://img.shields.io/badge/Online%203D%20Demo-GitHub%20Pages-a78bfa.svg)](https://evan-hung.github.io/ai-bim-studio/)

> **在线零安装 3D 体验地址（开启 GitHub Pages 后直接访问）**：https://evan-hung.github.io/ai-bim-studio/  
> **硬件传感生态联动**：支持对接团队自研开源硬件节点 [digital-twin-platform (DT-Node V1.0 · ESP32 + MPU6050 + HX711)](https://gitee.com/LiJunZan/digital-twin-platform) 的 100Hz 实时串口/WebSocket/MQTT 数据流，构建“实体传感硬件 + AI-BIM 三维孪生”软硬一体闭环。

面向设计—算量—施工—运维全链路的 **AI + BIM 多智能体智造平台**。采用 **「大语言模型语义编排（DeepSeek / OpenAI 兼容）+ 本地确定性工程计算引擎」** 双核架构，实现**意图驱动建模、11 项国标规范自愈、三专业管综自动翻弯消碰、22G101 节点三维配筋、跨软件 17 项格式无损适配**，以及**人工精细操作 + AI 智能助手双工作流并行**。

---

## 核心能力一览

| 模块 | 核心功能 | 工程价值 |
| :--- | :--- | :--- |
| **1. 双核 AI 协同引擎** | 支持接入 DeepSeek (`deepseek-chat` / `deepseek-reasoner`) 及任意 OpenAI 兼容接口；内置**断网自动无缝降级离线规则引擎** | 听懂任意中文工程需求与实时状态问答，同时杜绝大模型算量/坐标幻觉 |
| **2. 传感器双工作流** | **手动工作流**：3D 模型表面直接点选落点 `(X,Y,Z)`、配类型/阈值/协议（`MQTT`/`HTTP`/`Modbus`/`仿真流`）及删除<br>**AI 工作流**：按自然语言或 `GB 50982` 自动规划并批量布设 | 双通道均同步写入标准 IFC4 `IfcSensor` 并接入实时遥测波形与告警处置 |
| **3. 跨软件导出双工作流** | **手动工作流**：按 6 大专业自由勾选 17 种格式并同步自定义传感器打包 ZIP<br>**AI 工作流**：按业务角色意图（如“给造价部算量+给施工队4D交底”）自动匹配打包 | 一次建模直出 Revit、广联达 GB50500、ETABS、Abaqus、PKPM、AutoCAD、Navisworks/Fuzor、BCF、Lumion、GLB、GIS |
| **4. 规范体检与管综消碰** | 11 项国标自动验算 + AI 闭环自愈（`100% ALL PASS`）；强弱电/暖通/消防三专业碰撞扫描与三维自动翻弯（`542 → 0` 碰撞） | 将结构超限与管综打架消灭在开工前 |
| **5. 施工总平与精细交底** | 双塔吊覆盖与群塔防碰校核（100% 覆盖、5.5m 高差）、22G101 梁柱核心节点 300 根三维钢筋透视下料、65 周 4D/5D 推演与 Pareto 三方案降本比选 | 30 分钟极速支撑三维技术标、钢筋交底与设计优化降本账单 |
| **6. 2D CAD 升维 & MCP** | 上传 AutoCAD `.dxf` 平面图一键升维 3D IFC4；内置 9 工具标准 `FastMCP` 服务与 `SKILL.md` | 兼容现有 CAD 图纸资产，并可作为工具被其他 AI Agent 直接调用 |

---

## 3 分钟本地快速启动（Windows）

### 环境要求
- Python `3.10` – `3.12`（推荐 `3.11`）
- 现代浏览器（Chrome / Edge）

### 启动步骤
```bash
# 1. 克隆仓库
git clone https://github.com/Evan-Hung/ai-bim-studio.git
cd ai-bim-studio

# 2. 安装依赖（国内推荐使用清华源）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 3. 启动 V4 Pro 实时工作台（自动打开 http://127.0.0.1:8765）
python launch_cockpit.py
```
Windows 用户也可以直接双击目录内的 **`start_cockpit.bat`** 一键启动。

### 接入 DeepSeek API（可选）
启动后点击顶部栏 **`🤖 DeepSeek API`** 按钮，填入你自己的 `sk-...` Key 并测试连通性即可。
- 密钥仅保存在本地 `.llm_config.local.json`（已被 `.gitignore` 严格忽略，**不会上传到 GitHub**）；
- 未配置 Key 或无外网环境下，系统自动使用本地离线工程引擎稳定运行。

---

## 仓库目录结构

```text
ai-bim-studio/
├── engine/                  # 核心确定性工程引擎
│   ├── schema.py            # BuildingSpec 参数化建筑规范模型
│   ├── geometry_model.py    # 统一 BIM 构件与楼层几何内核
│   ├── bim_ifc_builder.py   # 标准 IFC4 生成器（Qto/Pset/GB50500）
│   ├── structural_check.py  # 11 项国标验算与闭环自愈引擎
│   ├── mep_routing.py       # 强弱电/暖通/消防建模、碰撞检测与三维翻弯
│   ├── rebar_detailing.py   # 22G101-1 梁柱核心节点三维钢筋引擎
│   ├── iot_sensors.py       # 数字孪生 IoT 测点网络与自定义接入模型
│   ├── construction_site.py # 施工总平面、双塔吊覆盖与视频孪生视锥
│   ├── schedule_4d.py       # 4D 施工进度与 5D 造价/碳排曲线
│   ├── pareto_optimizer.py  # 多目标降本降碳三方案寻优
│   ├── dxf_to_bim.py        # 2D AutoCAD .dxf 识图升维 3D IFC4
│   ├── format_converter.py  # 17 项跨软件格式适配与外部 IFC 逆向转换器
│   ├── llm_adapter.py       # DeepSeek / OpenAI 兼容适配器与容灾降级
│   ├── pipeline.py          # 全链路自动化编排入口
│   └── walkthrough_builder.py # V4 Pro Three.js 建筑表现渲染与双工作台 UI
├── webapp/server.py         # FastAPI 实时服务（双工作流传感/导出/改模 API）
├── mcp_server/              # 标准 9 工具 FastMCP 服务端
├── skills/                  # AI Agent 标准化 Skill 定义
├── configs/                 # 默认建筑参数、综合单价与示例 DXF 图纸
├── assets/three.min.js      # 离线 Three.js 运行库（零外网依赖）
├── launch_cockpit.py        # 跨平台一键启动脚本
└── start_cockpit.bat        # Windows 双击启动入口
```

---

## 协作共建指南

欢迎团队成员共同参与开发、跨软件实机适配测试与行业模板扩展，详见 [CONTRIBUTING.md](./CONTRIBUTING.md)。
