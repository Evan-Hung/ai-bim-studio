# 🏗️ 建筑多模态感知数字孪生框架设计

## 1. 总体架构理念

本框架旨在融合**基于振动传感器的物理机理诊断**（参考Torzoni et al. 2024）与**基于视觉图像的表面缺陷诊断**（参考谢其济 2026），构建一个多模态感知的数字孪生系统。两者优势互补：
- **振动数据**：反映结构的整体刚度变化和内部隐蔽损伤。
- **视觉数据**：直观反映表面的局部缺陷（如裂纹、锈蚀、混凝土剥落）。
最终，这两种异构数据流将统一输入到**动态贝叶斯网络（DBN）**中，实现对结构整体健康状态的综合评估。

## 2. 架构拓扑图

```mermaid
graph TD
    subgraph 物理世界 (Physical Asset)
        Building[实体建筑结构]
        Sensors[加速度/应变传感器组] -->|时序数据| Building
        UAV[无人机/巡检相机] -->|图像视频| Building
    end

    subgraph 离线准备层 (Offline Preparation)
        FEM[有限元基准模型] --> ROM[降阶模型加速]
        ROM --> SynthData[生成合成振动数据集]
        SynthData --> TrainCNN[训练1D-CNN]
        
        ImgData[图像标注数据集] --> TrainYOLO[训练DHF-SYOLO]
        ImgData --> TrainMoE[训练WeldMoE]
    end

    subgraph 在线感知层 (Online Sensing)
        TS_Data[振动加速度时序] --> 1D_CNN[1D-CNN 诊断模型]
        1D_CNN -->|推断: 损伤位置 λ & 程度 γ| NodeA[刚度折减状态估计]
        
        Img_Data[巡检图像数据] --> YOLO[DHF-SYOLO 缺陷检测]
        YOLO --> MoE[WeldMoE 几何语义推理]
        MoE -->|推断: 裂缝宽度/长度/剥落面积| NodeB[表面缺陷状态估计]
    end

    subgraph 数字孪生核心层 (Digital Twin Core - DBN)
        NodeA --> DBN_Fusion[动态贝叶斯网络 DBN]
        NodeB --> DBN_Fusion
        DBN_Fusion -->|时序状态转移| DBN_Fusion
        DBN_Fusion --> StateDist[综合健康状态后验分布]
        StateDist --> FuturePred[未来退化轨迹预测]
    end

    subgraph 决策与报告层 (Decision & Reporting)
        StateDist --> RL_Policy[强化学习维护决策]
        RL_Policy -->|输出: 维持/限载/大修| Action[维护建议]
        Action --> PhysicalAsset
        
        StateDist --> SpecRAG[SpecRAG-LLM 规范引擎]
        SpecRAG -->|检索相关规范条款| Report[生成标准化鉴定报告]
    end

    Sensors -.-> TS_Data
    UAV -.-> Img_Data
    TrainCNN -.-> 1D_CNN
    TrainYOLO -.-> YOLO
    TrainMoE -.-> MoE
```

## 3. 核心模块详解与子项目映射

### 3.1 物理仿真与离线数据集生成模块
- **原理**：由于实际工程中带有健康标签的振动数据极度匮乏，利用有限元模型（FEM）模拟各种损伤工况（不同位置、不同程度的刚度折减），通过模型降阶（ROM）加速计算，生成大规模合成数据集。
- **子项目映射**：
  - 利用现有的 **孔隙反演** 项目中的FEM框架作为基准模型。
  - 结合 **scikit-fem + SVD** 实现POD模型降阶。

### 3.2 振动信号智能诊断模块 (Physical-to-Digital Flow 1)
- **原理**：使用1D-CNN处理多通道加速度传感器信号。网络分为分类任务（定位损伤区域）和回归任务（量化刚度折减程度）。
- **子项目映射**：
  - 借鉴 **岩土时序** 项目中的深度学习模型架构处理时序数据。

### 3.3 视觉缺陷智能诊断模块 (Physical-to-Digital Flow 2)
- **原理**：基于无人机图像，使用轻量级目标检测模型（如DHF-SYOLO）识别密集微小缺陷，再通过混合专家网络（MoE）将像素尺寸映射为物理尺寸，并进行语义分类。
- **子项目映射**：
  - 新增视觉处理流水线，可结合现有的计算机视觉工具。

### 3.4 动态贝叶斯网络融合引擎 (Digital Twin Core)
- **原理**：DBN是连接物理世界和数字世界的桥梁。它将1D-CNN（代表内部刚度）和MoE（代表表面缺陷）的输出作为观测节点，结合结构的先验退化模型（如马尔可夫链），进行贝叶斯更新，输出当前真实健康状态的概率分布，并滚动预测未来演化。
- **技术栈**：Python `pgmpy` 库。

### 3.5 智能维护决策与规范报告模块
- **原理**：
  - **决策**：基于DBN输出的概率分布，利用强化学习（值迭代）计算长期运维成本最低的维护策略（如：不处理、限制运营、修补、更换）。
  - **报告**：将决策结果和诊断数据输入SpecRAG-LLM，结合行业规范（如《民用建筑可靠性鉴定标准》），自动生成合规的鉴定报告。
- **子项目映射**：
  - 引入大语言模型（如Qwen）和RAG技术栈。

## 4. 数据流转规范

1. **传感器频率**：假设加速度传感器采样率为200Hz，每次取1秒数据（200个时间步）作为一个Batch进行1D-CNN推理。
2. **图像采样频率**：无人机定期巡检（如每周/每月一次），图像数据输入MoE流水线。
3. **DBN时间步**：DBN的更新周期应与巡检周期或决策周期对齐。在没有新观测数据时，DBN依靠状态转移矩阵进行自发演化预测；有新数据时（无论是振动还是图像），触发贝叶斯后验更新。

---
*此文档勾勒了多模态数字孪生系统的蓝图，下一步应细化实施计划 (`implementation_plan.md`)。*
