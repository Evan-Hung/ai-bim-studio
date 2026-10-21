#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数字孪生项目全链路验证脚本 (BHM-DT Pipeline Runner)
"""

import sys
import os
import numpy as np
from pathlib import Path

# 添加 src 到 Python 搜索路径
sys.path.append(str(Path(__file__).parent / "src"))

from config_loader import load_yaml_config
from physics_layer.spatial_degradation import generate_box_field_n_eq, apply_degradation_to_field
from physics_layer.cdp_generator import generate_compression_table, generate_tension_table
from physics_layer.abaqus_connector import write_inp_material_card
from data_layer.wind_load_pre import wind_speed_to_pressure, smooth_time_series
from vision_layer.weld_moe_geo import calculate_physical_geometry, assign_jtg_h21_grade
from twin_layer.conformal import ConformalPredictor
from decision_layer.counterfactual import compute_minimal_stabilization
from report_layer.spec_rag import SpecRAGGenerator

def main():
    print("=" * 60)
    print("🚀 BHM-DT 桥梁健康监测数字孪生系统 全链路验证")
    print("=" * 60)

    # 1. 加载配置
    print("\n[Phase 1] 加载全局配置文件...")
    config = load_yaml_config()
    if not config:
        print("❌ 配置文件加载失败！")
        return
    print("✅ 配置文件加载成功。")
    print(f"   项目名称: {config['project']['name']} (v{config['project']['version']})")
    print(f"   目标混凝土等级: {config['physics']['concrete_grade']}")

    # 2. 空间受拉/受压退化场计算 (Phase 2)
    print("\n[Phase 2] 计算大梁截面空间退化场与劣化属性...")
    sf = config["spatial_field"]
    n_eq_field = generate_box_field_n_eq(
        nx=sf["nx"],
        ny=sf["ny"],
        n_eq_edge=sf["n_eq_edge"],
        n_eq_core=sf["n_eq_core"],
        power_exponent=sf["power_exponent"]
    )
    print(f"   等效循环次数场尺寸: {n_eq_field.shape}")
    print(f"   边缘最大冻融次数: {n_eq_field.max():.1f} | 核心区最小冻融次数: {n_eq_field.min():.1f}")
    
    # 应用退化映射
    phys = config["physics"]
    base_props = {
        "E0": phys["E0"],
        "fc0": phys["fc0"],
        "ft0": phys["ft0"],
        "Gf0": phys["Gf0"],
        "eps_c0": phys["eps_c0"],
        "alpha_t0": phys["alpha_t0"]
    }
    deg_cfg = config["degradation"]
    degraded_field = apply_degradation_to_field(n_eq_field, base_props, deg_cfg)
    
    # 抽取边缘极值点进行 CDP 材料卡生成
    edge_idx = (0, 0)
    core_idx = (sf["nx"] // 2, sf["ny"] // 2)
    print(f"   [边缘点退化对比] 弹性模量 E: {degraded_field['E'][edge_idx]:.1f} MPa (初始: {phys['E0']} MPa)")
    print(f"   [核心点退化对比] 弹性模量 E: {degraded_field['E'][core_idx]:.1f} MPa (初始: {phys['E0']} MPa)")

    # 3. 生成 Abaqus CDP 参数表格并写卡 (Phase 2)
    print("\n[Phase 2] 生成 Abaqus CDP 混凝土塑性损伤本构表格...")
    # 获取退化后的边缘物理参数
    E_edge = degraded_field["E"][edge_idx]
    fc_edge = degraded_field["fc"][edge_idx]
    ft_edge = degraded_field["ft"][edge_idx]
    Gf_edge = degraded_field["Gf"][edge_idx]
    eps_c0_edge = degraded_field["eps_c0"][edge_idx]
    h_cb = phys["h_cb"]

    comp_table = generate_compression_table(fc_edge, eps_c0_edge, E_edge)
    tens_table = generate_tension_table(ft_edge, Gf_edge, E_edge, h_cb)

    print(f"   受压硬化表行数: {len(comp_table)} | 受拉软化表行数: {len(tens_table)}")
    
    # 输出 INP 卡片
    inp_path = Path("data/processed/cdp_tables/concrete_degraded_edge.inp")
    write_inp_material_card(
        filepath=inp_path,
        material_name="Concrete_Degraded_Edge",
        density=2.4e-9,  # ton/mm^3
        E=E_edge,
        nu=0.2,
        comp_table=comp_table,
        tens_table=tens_table
    )
    print(f"✅ 已成功将受损边缘的 CDP 材料卡写入至: {inp_path}")

    # 4. 无人机视觉缺陷检测与 WeldMoE-GEO 物理标定 (Phase 3)
    print("\n[Phase 3] 模拟无人机视觉缺陷解析与几何标定...")
    # 模拟 YOLO 与 SAM 提取的像素几何特征
    pixel_area = 450.0   # 像素面积
    pixel_length = 120.0 # 像素长度
    pixel_width = 2.5    # 像素宽度
    mm_per_pixel = config["vision"]["mm_per_pixel"]

    geo_mm = calculate_physical_geometry(pixel_area, pixel_length, pixel_width, mm_per_pixel)
    print(f"   图像标定比例: {mm_per_pixel} mm/pixel")
    print(f"   实际物理尺寸 -> 长度: {geo_mm['length_mm']:.2f} mm | 宽度: {geo_mm['width_mm']:.2f} mm")

    # 根据 JTG/T H21 给出初评级
    grade = assign_jtg_h21_grade("crack", geo_mm)
    print(f"   对标 JTG/T H21-2011 初评等级: {grade}")

    # 5. 时序数据流与可信 AI 决策 (Phase 4)
    print("\n[Phase 4] 进行保形预测与反事实建议推演...")
    # 模拟小样本分类器的预测
    class DummyClassifier:
        def predict_proba(self, X):
            return np.array([[0.1, 0.75, 0.15]]) # 类别: 0=安全, 1=轻微开裂, 2=严重受损
    
    base_clf = DummyClassifier()
    conformal_predictor = ConformalPredictor(base_clf, alpha=config["ai"]["alpha_conformal"])
    
    # 模拟校准与预测
    X_cal = np.random.rand(10, 5)
    y_cal = np.random.randint(0, 3, 10)
    conformal_predictor.calibrate(X_cal, y_cal)
    
    test_features = np.array([[22000.0, 1.8, 0.38]]) # 对应 [模量, 强度, 裂缝宽度]
    pred_set = conformal_predictor.predict_set(test_features)
    print(f"   保形预测置信集合 (信度={1-config['ai']['alpha_conformal']:.2%}): {pred_set[0]}")

    # 反事实寻找最小加固策略
    feature_costs = np.array([10.0, 100.0, 5.0]) # 模量、强度调整成本高，缝宽灌浆调整成本低
    rec = compute_minimal_stabilization(test_features[0], None, target_class=0, feature_costs=feature_costs)
    print("   💡 [加固决策建议]")
    print(f"      初始特征: E={test_features[0][0]:.0f} MPa, 裂缝宽={test_features[0][2]:.2f} mm")
    print(f"      微调向量 (delta): E_delta={rec['delta'][0]:.0f} MPa, 缝宽_delta={rec['delta'][2]:.2f} mm")
    print(f"      建议方案: 预计总调整相对代价为 {rec['estimated_cost']:.2f}。主要手段：对缝宽进行灌缝至 {test_features[0][2]+rec['delta'][2]:.2f} mm。")

    # 6. SpecRAG-LLM 规范对标定期检查报告生成 (Phase 5)
    print("\n[Phase 5] 运行 SpecRAG 双通道规范检索并生成对标报告...")
    rag = SpecRAGGenerator(
        llm_model=config["report"]["llm_model"],
        vector_db_path=config["report"]["vector_db"]
    )
    
    inspection_data = {
        "defect": "梁侧剪切斜裂缝",
        "width_mm": geo_mm['width_mm']
    }
    report_draft = rag.generate_report_draft(inspection_data)
    print("   📝 [定期检查报告生成草稿]")
    print("-" * 50)
    print(report_draft)
    print("-" * 50)

    print("\n🎉 全链路验证完成！所有阶段的基础物理、算法及报告模块逻辑通路均已成功对接。")
    print("=" * 60)

if __name__ == "__main__":
    main()
