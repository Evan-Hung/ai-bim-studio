"""数字孪生时序数据集读取模块。

用于读取由 Abaqus 生成的加速度传感器数据 (CSV 格式)，
进行归一化处理，并封装为 PyTorch Dataset 以供 1D-CNN 训练。
重点针对建筑上部结构的层间加速度响应。
"""

import os
import json
import torch
import numpy as np
import pandas as pd
from pathlib import Path
from torch.utils.data import Dataset, DataLoader
from sklearn.preprocessing import StandardScaler

class VibrationDataset(Dataset):
    def __init__(self, data_dir: str, sequence_length: int = 1000, add_noise: bool = True):
        """
        Args:
            data_dir: 包含 csv 和 dataset_labels.json 的目录
            sequence_length: 截断或填充的时间序列长度
            add_noise: 是否在读取时加入随机高斯白噪声(Data Augmentation)
        """
        self.data_dir = Path(data_dir)
        self.seq_len = sequence_length
        self.add_noise = add_noise
        
        # 读取标签元数据
        label_file = self.data_dir / "dataset_labels.json"
        if label_file.exists():
            with open(label_file, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
        else:
            self.metadata = []
            
        # 统计所有传感器的均值方差，用于特征标准化
        self.scaler = StandardScaler()
        self._fit_scaler()

    def _fit_scaler(self):
        # 实际项目中，这里应该遍历部分数据去 fit
        # 为简便起见，当前假设数据已在合理范围内或做逐样本归一化
        pass

    def __len__(self):
        return len(self.metadata)

    def __getitem__(self, idx):
        item = self.metadata[idx]
        sample_id = item["sample_id"]
        csv_path = self.data_dir / f"{sample_id}_accel.csv"
        
        # 读取加速度数据
        # 假设 CSV 列: time, Sensor_Node1, Sensor_Node2 ... (全为上部结构传感器)
        df = pd.read_csv(csv_path)
        
        # 剔除时间列，保留纯特征列
        feature_cols = [c for c in df.columns if "Sensor" in c]
        signals = df[feature_cols].values # shape: (time_steps, num_sensors)
        
        # 序列截断与填充
        if len(signals) >= self.seq_len:
            signals = signals[:self.seq_len, :]
        else:
            pad_len = self.seq_len - len(signals)
            signals = np.pad(signals, ((0, pad_len), (0, 0)), 'constant')
            
        # 归一化 (逐样本/逐通道)
        signals = (signals - np.mean(signals, axis=0)) / (np.std(signals, axis=0) + 1e-8)
        
        # 转换为 (Channels, Sequence_Length) 的形状，符合 PyTorch Conv1d 要求
        signals = signals.T 
        
        if self.add_noise:
            noise = np.random.normal(0, 0.05, signals.shape) # SNR 约 20dB
            signals += noise
            
        # 回归目标: 结构刚度折减率 gamma
        gamma_label = np.array([item["gamma_label"]], dtype=np.float32)
        
        return torch.tensor(signals, dtype=torch.float32), torch.tensor(gamma_label, dtype=torch.float32)

def get_dataloader(data_dir: str, batch_size: int = 32, seq_len: int = 1000, shuffle: bool = True):
    dataset = VibrationDataset(data_dir, sequence_length=seq_len)
    if len(dataset) == 0:
        return None
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle)
