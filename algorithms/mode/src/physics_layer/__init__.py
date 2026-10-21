"""物理层包：物理仿真与降阶代理模型。

子模块：
    cdp_generator      - 从冻融退化参数生成 Abaqus CDP 材料卡
    spatial_degradation- 二维/三维空间盒形退化场生成
    abaqus_connector   - Abaqus Python API 交互接口
    rom_surrogate      - 降阶代理模型（Kriging / PhysicsMLP）
    skfem_slope        - 轻量化 scikit-fem 仿真校核
"""
