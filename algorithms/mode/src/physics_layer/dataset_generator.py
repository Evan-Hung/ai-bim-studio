"""数字孪生离线数据集生成脚本 (Phase 1)

此脚本基于有限元模型和退化场算法，自动生成带有标签的大量材料参数卡片 (.inp)，
以此驱动 Abaqus 进行批量动态分析，最终形成 1D-CNN 训练所需的振动传感器数据集。
"""

import os
import json
import logging
from pathlib import Path
import numpy as np

# 导入同目录下的物理退化模块
from spatial_degradation import generate_box_field_n_eq, apply_degradation_to_field
from cdp_generator import generate_compression_table, generate_tension_table
from abaqus_connector import write_inp_material_card

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 基准混凝土材料属性 (Healthy State)
BASE_PROPS = {
    "E0": 30000.0,       # 弹性模量 MPa
    "fc0": 30.0,         # 抗压强度 MPa
    "ft0": 3.0,          # 抗拉强度 MPa
    "Gf0": 0.1,          # 断裂能 N/mm
    "eps_c0": 0.002,     # 峰值压应变
    "alpha_t0": 2.0      # 受拉形状参数
}

# 退化模型参数 (根据实验标定的指数 a, b)
DEG_CONFIG = {
    "a_E": 0.015, "b_E": 0.8,
    "a_c": 0.01,  "b_c": 0.9,
    "a_t": 0.02,  "b_t": 0.75,
    "a_g": 0.005, "b_g": 0.85,
    "a_eps": 0.03,"b_eps": 0.6,
    "a_alpha": 0.0,"b_alpha": 0.0
}

def generate_dataset(num_samples: int, output_dir: str):
    """
    批量生成退化参数，并写入对应的 Abaqus .inp 材料卡片。
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    metadata = []
    
    logger.info(f"开始生成 {num_samples} 个合成损伤样本...")
    
    for i in range(num_samples):
        # 1. 随机采样损伤参数 (纯净刚度折减模型)
        # γ (gamma) 范围 0.0 ~ 0.8，代表刚度折减 0% ~ 80%
        gamma = np.random.uniform(0.0, 0.8)
        
        # 2. 生成单点等效参数 (基于损伤标量 γ)
        E_deg = BASE_PROPS["E0"] * (1.0 - gamma)
        # 假设强度的下降比刚度略缓 (工程常见设定，可通过实验数据微调)
        fc_deg = BASE_PROPS["fc0"] * (1.0 - gamma * 0.8)
        ft_deg = BASE_PROPS["ft0"] * (1.0 - gamma * 0.8)
        Gf_deg = BASE_PROPS["Gf0"] * (1.0 - gamma * 0.5)
        eps_c0_deg = BASE_PROPS["eps_c0"] * (1.0 + gamma * 1.5) # 受损后峰值应变增大
        
        # 3. 计算本构表格
        comp_table = generate_compression_table(fc_deg, eps_c0_deg, E_deg)
        tens_table = generate_tension_table(ft_deg, Gf_deg, E_deg, h_cb=50.0)
        
        # 4. 生成 Abaqus INP 卡片
        sample_id = f"sample_{i:04d}"
        inp_filepath = out_path / f"{sample_id}_material.inp"
        
        write_inp_material_card(
            filepath=inp_filepath,
            material_name="Concrete",
            density=2.4e-9,
            E=E_deg,
            nu=0.2,
            comp_table=comp_table,
            tens_table=tens_table
        )
        
        metadata.append({
            "sample_id": sample_id,
            "gamma_label": float(gamma), # 最核心的折减标签
            "E_deg": float(E_deg),
            "fc_deg": float(fc_deg)
        })
        
    # 保存标签数据
    with open(out_path / "dataset_labels.json", 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=4)
        
    logger.info(f"生成完毕。结果保存在 {out_path}。")

if __name__ == "__main__":
    # 测试生成 10 个样本的材料卡片和标签
    output_directory = r"C:\JunzanLi_project\数字孪生\data\raw\abaqus_inp"
    generate_dataset(num_samples=10, output_dir=output_directory)
