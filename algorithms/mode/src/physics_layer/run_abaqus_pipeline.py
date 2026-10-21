"""Abaqus 数据生成管道自动编排脚本

负责将之前生成的批次 .inp 材料卡片插入主模型，调用 Abaqus 求解器运行，
并自动调用 extract_accel.py 将 ODB 转为 CSV，最终收集为用于 1D-CNN 训练的干净数据集。
"""

import os
import subprocess
import logging
from pathlib import Path
import shutil

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 您的主建筑模型模板文件 (只包含 Node, Element, Step, 但留空 Material)
# 实际操作时，您需要准备这样一个基础 INP 文件
BASE_MODEL_INP = r"C:\JunzanLi_project\数字孪生\data\raw\abaqus_inp\base_building_model.inp"

def build_job_inp(sample_material_inp: Path, output_inp: Path):
    """
    将基础模型与特定的损伤材料卡片合并，生成可运行的 INP。
    这里假设 BASE_MODEL_INP 中使用 *INCLUDE, INPUT=material.inp 的形式。
    为简单起见，我们直接将两个文件合并。
    """
    # 如果基础模型不存在，创建个假的占位符，避免测试报错
    if not os.path.exists(BASE_MODEL_INP):
        logger.warning(f"基础模型 {BASE_MODEL_INP} 不存在，只做流程演示。")
        with open(output_inp, 'w', encoding='utf-8') as f:
            f.write("*Heading\n** Generated Test INP\n")
            with open(sample_material_inp, 'r', encoding='utf-8') as mf:
                f.write(mf.read())
        return

    with open(output_inp, 'w', encoding='utf-8') as f_out:
        with open(BASE_MODEL_INP, 'r', encoding='utf-8') as f_base:
            base_content = f_base.read()
            
        with open(sample_material_inp, 'r', encoding='utf-8') as f_mat:
            mat_content = f_mat.read()
            
        # 必须把 Material 定义插在 *Step 之前
        if "*Step" in base_content:
            parts = base_content.split("*Step", 1)
            f_out.write(parts[0])
            f_out.write("\n** --- Material Definition Below ---\n")
            f_out.write(mat_content.rstrip())
            f_out.write("\n*Step" + parts[1])
        else:
            f_out.write(base_content)
            f_out.write("\n** --- Material Definition Below ---\n")
            f_out.write(mat_content)

def run_pipeline(material_dir: str, output_dir: str):
    mat_path = Path(material_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    # 提取脚本路径
    extract_script = Path(__file__).parent / "extract_accel.py"

    material_inps = list(mat_path.glob("sample_*_material.inp"))
    logger.info(f"找到 {len(material_inps)} 个材料卡片，准备开始 Abaqus 批处理...")

    for mat_inp in material_inps:
        sample_id = mat_inp.name.replace("_material.inp", "")
        job_name = f"job_{sample_id}"
        job_inp = out_path / f"{job_name}.inp"
        
        # 1. 生成包含此损伤状态的作业 INP
        build_job_inp(mat_inp, job_inp)
        
        # 2. 运行 Abaqus 求解器 (注意：实际运行非常耗时，此处做安全封装)
        logger.info(f"提交 Abaqus 任务: {job_name}")
        run_cmd = f"abaqus job={job_name} input={job_inp.name} cpus=4 interactive"
        
        try:
            # 真正运行Abaqus (需要环境变量配好)
            subprocess.run(run_cmd, shell=True, cwd=out_path, check=True)
            logger.info(f"[{job_name}] 计算完成.")
        except subprocess.CalledProcessError as e:
            logger.error(f"[{job_name}] 计算失败: {e}")
            continue

        # 3. 提取加速度 ODB 数据
        odb_file = out_path / f"{job_name}.odb"
        csv_file = out_path / f"{sample_id}_accel.csv"
        
        extract_cmd = f'abaqus python "{extract_script}" --odb "{odb_file.name}" --out "{csv_file.name}" --var A1'
        logger.info(f"提取 ODB 结果: {extract_cmd}")
        
        try:
            # 真正提取
            subprocess.run(extract_cmd, shell=True, cwd=out_path, check=True)
            logger.info(f"[{job_name}] 数据提取成功 -> {csv_file.name}")
        except subprocess.CalledProcessError as e:
            logger.error(f"[{job_name}] 提取失败: {e}")

if __name__ == "__main__":
    mat_dir = r"C:\JunzanLi_project\数字孪生\data\raw\abaqus_inp"
    result_dir = r"C:\JunzanLi_project\数字孪生\data\processed\sensor_data"
    run_pipeline(mat_dir, result_dir)
