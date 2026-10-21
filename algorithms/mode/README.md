# 🏗️ BHM-DT：桥梁健康监测数字孪生系统

> 基于多模态感知 · 物理-数据协同 · 可信 AI 决策 · 规范驱动报告的闭环数字孪生平台

---

## 项目概览

本系统面向桥梁结构全生命周期运维，将传感器时序诊断与无人机视觉检测深度融合，建立
"**感知 → 诊断 → 预测 → 决策**"的完整闭环。

### 核心技术理论支撑
| 文献 | 贡献 |
|---|---|
| Torzoni et al., 2024 | DBN 预测性数字孪生框架，ROM 降阶模型 |
| 谢其济, 2026 | DHF-SYOLO 视觉检测 + WeldMoE-GEO 几何定级 + SpecRAG 报告 |

---

## 目录结构

```
mode/
├── src/
│   ├── data_layer/        # 数据感知与预处理层
│   ├── physics_layer/     # 物理仿真与降阶代理层
│   ├── ai_layer/          # AI 诊断层（时序 + 可信分类）
│   ├── vision_layer/      # 视觉检测层（DHF-SYOLO + WeldMoE-GEO）
│   ├── twin_layer/        # 孪生决策层（DBN + 保形预测 + OOD）
│   ├── decision_layer/    # 决策优化层（反事实 + 加固建议）
│   ├── report_layer/      # SpecRAG-LLM 报告生成层
│   └── frontend/          # PyQt5 可视化界面层
├── configs/               # 全局配置文件
├── data/                  # 数据存储（原始/处理后）
│   ├── raw/
│   ├── processed/
│   └── models/            # 训练好的模型权重
├── docs/                  # 文档与规范资料
│   └── standards/         # JTG/T H21-2011 等规范
├── notebooks/             # 实验性 Jupyter 分析
├── tests/                 # 单元测试
└── scripts/               # 一次性工具脚本
```

---

## 快速启动

```bash
# 1. 创建并激活虚拟环境
conda create -n bhm-dt python=3.10 -y
conda activate bhm-dt

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行数据预处理 (Phase 1)
python src/data_layer/wind_load_pre.py --input data/raw/wind_sample.csv

# 4. 生成 CDP 材料卡 (Phase 2)
python src/physics_layer/cdp_generator.py --cycles 100 --grade C40

# 5. 启动可视化面板 (Phase 5, 待完成)
# python src/frontend/main_window.py
```

---

## 开发阶段规划

| 阶段 | 时间 | 主要任务 | 状态 |
|------|------|----------|------|
| Phase 1 | Week 1 | 数据感知与预处理层 | 🚧 进行中 |
| Phase 2 | Week 2~3 | 物理建模与代理降阶层 | ⬜ 待启动 |
| Phase 3 | Week 4~5 | 视觉检测与几何定级 | ⬜ 待启动 |
| Phase 4 | Week 6~7 | 贝叶斯推演与可信 AI 决策 | ⬜ 待启动 |
| Phase 5 | Week 8 | SpecRAG 报告 + PyQt5 界面 | ⬜ 待启动 |

---

## 依赖子项目映射

| 源项目 | 移植模块 |
|---|---|
| `Freeze_Thaw` | `src/physics_layer/cdp_generator.py`, `abaqus_connector.py` |
| `岩土时序` | `src/twin_layer/conformal.py`, `src/decision_layer/counterfactual.py` |
| `constitutive_relation` | `src/ai_layer/lstm_constitutive.py` |
| `风荷载` | `src/data_layer/wind_load_pre.py` |
