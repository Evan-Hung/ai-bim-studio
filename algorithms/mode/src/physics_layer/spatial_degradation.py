"""空间盒形退化场生成与材料参数降级模块。

移植自 Freeze_Thaw/degradation.py，用于在截面上根据等效冻融循环次数场计算空间差异化的退化物理性质。
"""

import numpy as np
import logging
import math

logger = logging.getLogger(__name__)

def generate_box_field_n_eq(
    nx: int, 
    ny: int, 
    n_eq_edge: float, 
    n_eq_core: float, 
    power_exponent: float = 2.0
) -> np.ndarray:
    """生成二维矩形截面的等效冻融循环次数场。"""
    if nx <= 1 or ny <= 1:
        raise ValueError("nx and ny must be greater than 1")

    x = np.linspace(-1, 1, nx)
    y = np.linspace(-1, 1, ny)
    xx, yy = np.meshgrid(x, y, indexing='ij')

    # 计算归一化距离 (Chebyshev 盒形特征)
    eta = np.maximum(np.abs(xx), np.abs(yy))

    # 退化场指数规律
    n_eq_field = n_eq_core + (n_eq_edge - n_eq_core) * (eta ** power_exponent)
    return n_eq_field

def power_law_degrade(base_val: float, n_eq: np.ndarray, a: float, b: float, increase: bool = False) -> np.ndarray:
    """应用幂次退化定律。"""
    factor = a * (n_eq ** b)
    if increase:
        degraded = base_val * (1.0 + factor)
    else:
        degraded = base_val * (1.0 - factor)
    
    # 限制最小值为初始值的 1%
    min_val = base_val * 0.01
    return np.maximum(min_val, degraded)

def apply_degradation_to_field(n_eq_field: np.ndarray, base_props: dict, deg_config: dict) -> dict:
    """批量计算截面各个离散点的退化后参数。

    Args:
        n_eq_field: 空间每个网格点的等效冻融循环次数阵列
        base_props: 基准材料性能字典 (E0, fc0, ft0, Gf0, eps_c0, alpha_t0)
        deg_config: 退化指数系数 (a_E, b_E, a_c, b_c, a_t, b_t, a_g, b_g, a_eps, b_eps, a_alpha, b_alpha)
    """
    E = power_law_degrade(base_props["E0"], n_eq_field, deg_config["a_E"], deg_config["b_E"], False)
    fc = power_law_degrade(base_props["fc0"], n_eq_field, deg_config["a_c"], deg_config["b_c"], False)
    ft = power_law_degrade(base_props["ft0"], n_eq_field, deg_config["a_t"], deg_config["b_t"], False)
    Gf = power_law_degrade(base_props["Gf0"], n_eq_field, deg_config["a_g"], deg_config["b_g"], False)
    eps_c0 = power_law_degrade(base_props["eps_c0"], n_eq_field, deg_config["a_eps"], deg_config["b_eps"], True)

    # 计算损伤场 D = 1 - E / E0
    D = 1.0 - E / base_props["E0"]
    D = np.clip(D, 0.0, 1.0)

    # 受拉形状参数增长 alpha_t
    alpha_t = base_props["alpha_t0"] * np.exp(deg_config["a_alpha"] * (n_eq_field ** deg_config["b_alpha"]))
    alpha_t = np.minimum(alpha_t, 100.0) # 上限限制

    return {
        "E": E,
        "fc": fc,
        "ft": ft,
        "Gf": Gf,
        "eps_c0": eps_c0,
        "D": D,
        "alpha_t": alpha_t
    }
