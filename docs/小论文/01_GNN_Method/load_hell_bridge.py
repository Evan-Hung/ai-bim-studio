#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第一篇方法小论文：挪威 Hell Bridge Test Arena (HBTA) 真实钢桥物理实验数据加载器
1. 从 data_100Hz.h5 文件中读取 50 种试验工况（10组UDS健康工况，40组DS1-DS8损伤工况）
2. 提取 58 个加速度传感器（AG01-AG18, AL01-AL40）的 z 轴竖向加速度
3. 进行滑动窗口切片与 Z-score 归一化，分配回归标签 γ
"""

import os
import re
import h5py
import numpy as np
from pathlib import Path

class HellBridgeLoader:
    def __init__(self, sequence_length=100, step=200):
        self.sequence_length = sequence_length
        self.step = step
        self.num_nodes = 58
        
        # 筛选在所有工况下均包含 z 分量的 58 个传感器
        self.sensors = [f"AG{i:02d}" for i in range(1, 19)] + [f"AL{i:02d}" for i in range(1, 41)]
        
        # 定义损伤级别对应的刚度折减回归标签 (0% 到 50%)
        self.damage_map = {
            "UDS": 0.0,
            "DS1": 0.05,
            "DS2": 0.10,
            "DS3": 0.15,
            "DS4": 0.20,
            "DS5": 0.25,
            "DS6": 0.30,
            "DS7": 0.40,
            "DS8": 0.50
        }

    def load_h5_data(self, filepath: str):
        p = Path(filepath)
        if not p.exists():
            raise FileNotFoundError(f"[ERR] 找不到 Hell Bridge 数据集文件: {filepath}")
            
        print(f"[HBTA LOADER] 正在载入真实物理实桥 H5 数据集: {p.name}")
        
        samples = []
        labels = []
        case_info = [] # 记录样本所属工况名字，便于划分 LGO 留出验证
        
        with h5py.File(str(p), 'r') as f:
            cases = sorted(list(f.keys()))
            
            for case_idx, case in enumerate(cases):
                # 识别损伤级别
                label_val = None
                if "_UDS_" in case:
                    label_val = self.damage_map["UDS"]
                else:
                    match = re.search(r'_DS(\d+)_', case)
                    if match:
                        ds_num = int(match.group(1))
                        label_val = self.damage_map[f"DS{ds_num}"]
                        
                if label_val is None:
                    # 未识别的工况跳过
                    continue
                    
                acc_g = f[case]['acceleration']
                
                # 读取 58 个传感器的 z 分量
                case_signals = []
                for s in self.sensors:
                    # 提取单轴 z 加速度时程
                    sig = acc_g[s]['z'][:]
                    case_signals.append(sig)
                    
                # 转换为 (Nodes=58, Timesteps)
                case_signals = np.array(case_signals, dtype=np.float32)
                num_steps = case_signals.shape[1]
                
                # 滑动窗口切片
                case_samples_count = 0
                for start_idx in range(0, num_steps - self.sequence_length + 1, self.step):
                    end_idx = start_idx + self.sequence_length
                    window_data = case_signals[:, start_idx:end_idx] # (58, 100)
                    
                    # 独立对每个测点的局部切片执行 Z-score 归一化
                    mean = np.mean(window_data, axis=1, keepdims=True)
                    std = np.std(window_data, axis=1, keepdims=True) + 1e-8
                    norm_data = (window_data - mean) / std
                    
                    # 添加通道维度，变为 (1, 58, 100)
                    samples.append(np.expand_dims(norm_data, axis=0))
                    labels.append(label_val)
                    case_info.append(case)
                    case_samples_count += 1
                    
                print(f" -> 工况 {case_idx+1:02d}/{len(cases)}: {case} | 标签: {label_val:.2f} | 样本数: {case_samples_count}")
                
        samples = np.array(samples, dtype=np.float32)
        labels = np.array(labels, dtype=np.float32)
        case_info = np.array(case_info)
        
        print(f"[HBTA LOADER OK] 数据集切片成功！总样本数: {len(samples)} | 单样本特征尺寸: {samples.shape[1:]}")
        return samples, labels, case_info

if __name__ == "__main__":
    # 测试读取
    loader = HellBridgeLoader(sequence_length=100, step=400) # 用大步长快速测试
    h5_path = r"C:\JunzanLi_project\数字孪生\data\data_100Hz.h5"
    x, y, info = loader.load_h5_data(h5_path)
    print("测试 X 形状:", x.shape)
    print("测试 Y 形状:", y.shape)
    print("测试所属工况数量:", len(info))
