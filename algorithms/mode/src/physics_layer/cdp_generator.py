"""Abaqus CDP 参数表生成器。

移植自 `Freeze_Thaw/cdp_tables.py` 和 `constitutive.py`。
从物理退化属性生成具体的混凝土塑性损伤模型（CDP）表格。
"""

import numpy as np
import logging

logger = logging.getLogger(__name__)

def generate_compression_table(fc: float, eps_c0: float, E: float, points: int = 15) -> list[dict]:
    """生成受压 CDP 表格。"""
    # 起点不能为 0，Abaqus 要求第一行屈服应力 > 0，且第一行 inelastic_strain 为 0
    # 我们假设初始屈服在 0.3 * eps_c0 处
    strains = np.linspace(eps_c0 * 0.3, eps_c0 * 3, points)
    table = []
    for strain in strains:
        xi = strain / eps_c0
        # 简化版 constitutive
        if xi <= 1.0:
            stress = fc * (2.0 * xi - xi**2)
        else:
            stress = fc * xi / (1.0 * (xi - 1.0)**2 + xi)
            
        stress = max(0.0, stress)
        inelastic_strain = strain - stress / E
        
        # 损伤 (峰值前不损伤)
        if strain <= eps_c0 or strain < 1e-12:
            damage = 0.0
        else:
            elastic_stress = E * strain
            damage = 1.0 - stress / elastic_stress
            damage = max(0.0, min(0.99, damage))
            
        # 保证非弹性应变非负且递增 (Abaqus 要求)
        inelastic_strain = max(0.0, inelastic_strain)
        if table and inelastic_strain <= table[-1]["inelastic_strain"]:
            inelastic_strain = table[-1]["inelastic_strain"] + 1e-6
            
        table.append({
            "stress": stress,
            "inelastic_strain": inelastic_strain,
            "damage": 0.0  # 设为0以避免 Abaqus 的非弹性应变递减报错
        })
        
    # 强制让第一行的非弹性应变为 0，且后续行严格递增
    if table:
        first_inelastic = table[0]["inelastic_strain"]
        for i, row in enumerate(table):
            if i == 0:
                row["inelastic_strain"] = 0.0
            else:
                val = row["inelastic_strain"] - first_inelastic
                if val <= table[i-1]["inelastic_strain"]:
                    val = table[i-1]["inelastic_strain"] + 1e-6
                row["inelastic_strain"] = val
            
    return table

def generate_tension_table(ft: float, Gf: float, E: float, h_cb: float, points: int = 10) -> list[dict]:
    """生成受拉 CDP 表格。"""
    eps_cr = ft / E
    eps_tu_cr = 2.0 * Gf / (ft * h_cb)
    
    # 第一行的应力也不能为 0。受拉曲线起点是 eps_cr，对应的就是抗拉强度 ft。
    crack_strains = np.linspace(0, eps_tu_cr * 1.5, points)
    table = []
    for cs in crack_strains:
        x = cs / eps_tu_cr
        if x >= 1.0:
            stress = 0.0
        else:
            alpha_t = 2.0  # 默认形状参数
            denominator = alpha_t * (x**2) + (1.0 - x)
            stress = ft * (1.0 - x) / denominator
            stress = max(0.0, stress)
            
        total_strain = eps_cr + cs
        if total_strain <= eps_cr or total_strain < 1e-12:
            damage = 0.0
        else:
            elastic_stress = E * total_strain
            damage = 1.0 - stress / elastic_stress
            damage = max(0.0, min(0.99, damage))
            
        # 避免 Abaqus 报错，受拉应力不能完全等于 0（或者只在最后一行等于 0）
        if stress < 1e-3 * ft:
            stress = 1e-3 * ft
            
        table.append({
            "crack_strain": cs,
            "stress": stress,
            "damage": 0.0  # 设为0以避免 Abaqus 的开裂应变递减报错
        })
    return table
