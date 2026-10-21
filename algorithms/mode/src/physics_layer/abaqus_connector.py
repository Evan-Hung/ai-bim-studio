"""Abaqus CDP 接口连接器。

负责将生成的 CDP 材料参数表转换为 Abaqus 可以识别的 .inp 格式片段，
或者通过 Abaqus Python API 直接修改模型数据库 (.cae)。
"""

import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

def write_inp_material_card(
    filepath: str | Path,
    material_name: str,
    density: float,
    E: float,
    nu: float,
    comp_table: list[dict],
    tens_table: list[dict]
) -> None:
    """将材料数据写入为 Abaqus INP 格式的材料卡片。

    Args:
        filepath: 输出 INP 文件路径
        material_name: 材料名称
        density: 密度 (例如 2.4e-9 ton/mm^3)
        E: 弹性模量
        nu: 泊松比
        comp_table: 压缩表格 [{"stress": x, "inelastic_strain": y, "damage": z}, ...]
        tens_table: 拉伸表格 [{"stress": x, "crack_strain": y, "damage": z}, ...]
    """
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    lines.append(f"*Material, name={material_name}")
    lines.append("*Density")
    lines.append(f" {density},")
    lines.append("*Elastic")
    lines.append(f" {E:.2f}, {nu:.3f}")
    
    # 默认的 CDP 塑性参数
    lines.append("*Concrete Damaged Plasticity")
    # Dilation Angle, Eccentricity, fb0/fc0, K, Viscosity Parameter
    lines.append(" 30., 0.1, 1.16, 0.667, 0.0")

    # 压缩行为
    lines.append("*Concrete Compression Hardening")
    for row in comp_table:
        lines.append(f" {row['stress']:.4f}, {row['inelastic_strain']:.6f}")

    # 拉伸行为
    lines.append("*Concrete Tension Stiffening, type=STRAIN")
    for row in tens_table:
        lines.append(f" {row['stress']:.4f}, {row['crack_strain']:.6f}")

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("\n".join(lines) + "\n")
        
    logger.info(f"Successfully wrote Abaqus material card to {filepath}")

def run_abaqus_job(job_name: str, inp_file: str, cpus: int = 4) -> bool:
    """调用系统命令提交 Abaqus 计算任务。"""
    # 这是一个占位函数，实际需要调用 subprocess 执行 Abaqus
    cmd = f"abaqus job={job_name} input={inp_file} cpus={cpus} interactive"
    logger.info(f"Would run: {cmd}")
    return True
