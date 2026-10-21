"""Abaqus 加速度时程数据可视化脚本

读取生成的数据集标签和加速度 CSV 文件，对比健康状态与严重损伤状态下
1层、2层、3层典型测点（Node 8, 14, 20）的加速度时程波形。
"""

import os
import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# 解决中文字体显示问题
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial']
plt.rcParams['axes.unicode_minus'] = False

def main():
    # 路径定义
    label_path = Path(r"C:\JunzanLi_project\数字孪生\data\raw\abaqus_inp\dataset_labels.json")
    data_dir = Path(r"C:\JunzanLi_project\数字孪生\data\processed\sensor_data")
    
    # 确保保存图像的目录存在
    artifact_dir = Path(r"C:\Users\12830\.gemini\antigravity-ide\brain\4b4eda16-2b25-4b49-87fb-5949964c9e1f")
    artifact_dir.mkdir(parents=True, exist_ok=True)
    out_img_artifact = artifact_dir / "accel_waveforms.png"
    out_img_local = data_dir / "accel_waveforms.png"
    
    if not label_path.exists():
        print(f"Error: 找不到标签文件 {label_path}")
        return
        
    with open(label_path, 'r', encoding='utf-8') as f:
        labels = json.load(f)
        
    # 寻找损伤程度最低和最高的样本
    # 刚度折减gamma范围 0.0 ~ 0.8
    sorted_labels = sorted(labels, key=lambda x: x['gamma_label'])
    healthy_sample = sorted_labels[0]     # 最低折减率样本 (健康/极轻损伤)
    damaged_sample = sorted_labels[-1]    # 最高折减率样本 (严重损伤)
    
    print(f"最健康样本: {healthy_sample['sample_id']}, 折减率 (gamma): {healthy_sample['gamma_label']:.4f}, E: {healthy_sample['E_deg']:.1f} MPa")
    print(f"最严重损伤样本: {damaged_sample['sample_id']}, 折减率 (gamma): {damaged_sample['gamma_label']:.4f}, E: {damaged_sample['E_deg']:.1f} MPa")
    
    # 文件路径
    healthy_csv = data_dir / f"{healthy_sample['sample_id']}_accel.csv"
    damaged_csv = data_dir / f"{damaged_sample['sample_id']}_accel.csv"
    
    if not healthy_csv.exists() or not damaged_csv.exists():
        print(f"Error: 找不到对应的 CSV 数据文件，请检查 {data_dir} 是否有 {healthy_sample['sample_id']}_accel.csv 等文件")
        return
        
    # 加载 CSV 数据
    df_healthy = pd.read_csv(healthy_csv)
    df_damaged = pd.read_csv(damaged_csv)
    
    # 选取测点 (Node 8 = Floor 1, Node 14 = Floor 2, Node 20 = Floor 3)
    # 对应表头列
    col_f1 = 'Sensor_Node PART-1-1.8'
    col_f2 = 'Sensor_Node PART-1-1.14'
    col_f3 = 'Sensor_Node PART-1-1.20'
    
    # 检查列是否存在
    for col in [col_f1, col_f2, col_f3]:
        if col not in df_healthy.columns or col not in df_damaged.columns:
            print(f"Error: 找不到测点列 {col}，当前 CSV 列名有 {list(df_healthy.columns)}")
            return
            
    # 开始绘图 (3行1列的子图对比)
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    
    floors = [
        ("一层测点 (Node 8)", col_f1),
        ("二层测点 (Node 14)", col_f2),
        ("三层顶层测点 (Node 20, 施加动力荷载)", col_f3)
    ]
    
    # 颜色及风格设计 (WOW 级别的深色配色和线型)
    color_healthy = '#007ACC' # 经典科技蓝
    color_damaged = '#E05A47' # 警示橙红
    
    for idx, (title, col_name) in enumerate(floors):
        ax = axes[idx]
        
        # 绘制健康样本时程波形
        ax.plot(df_healthy['time'], df_healthy[col_name], 
                color=color_healthy, label=f"轻微损伤 (折减 {healthy_sample['gamma_label']*100:.1f}%)", 
                linewidth=1.5, alpha=0.9)
                
        # 绘制损伤样本时程波形
        ax.plot(df_damaged['time'], df_damaged[col_name], 
                color=color_damaged, label=f"严重损伤 (折减 {damaged_sample['gamma_label']*100:.1f}%)", 
                linewidth=1.5, linestyle='--', alpha=0.9)
                
        ax.set_title(title, fontsize=12, fontweight='bold', pad=10)
        ax.set_ylabel("加速度 (mm/s²)", fontsize=10)
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.legend(loc='upper right', framealpha=0.9)
        
    axes[-1].set_xlabel("时间 (s)", fontsize=11, fontweight='bold')
    
    plt.suptitle("3层框架结构建筑动力响应对比：轻微损伤 vs 严重损伤", fontsize=16, fontweight='bold', y=0.98)
    plt.tight_layout()
    
    # 保存图像
    plt.savefig(out_img_artifact, dpi=300)
    plt.savefig(out_img_local, dpi=300)
    
    print(f"图像保存成功：")
    print(f"1. 构件库备份: {out_img_local}")
    print(f"2. 成果显示路径: {out_img_artifact}")

if __name__ == "__main__":
    main()
