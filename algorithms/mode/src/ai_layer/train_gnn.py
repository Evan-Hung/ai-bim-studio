"""图神经网络 (GNN) 健康诊断模型训练脚本

读取 Abaqus 物理加速度仿真数据，使用滑动窗口在线切分进行数据增强，
基于 Vanilla PyTorch 自主实现的 1D-CNN + GCN 进行回归训练，预测结构刚度折减值 gamma。
"""

import os
import json
import random
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader, random_split

# 导入咱们的 GNN 模型
from gnn_expert import VibrationGNNExpert

# 设置随机种子以保证实验可复现
def set_seed(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

class GNNVibrationDataset(Dataset):
    """用于图神经网络的加速度时程数据集类。

    利用滑动窗口技术将有限的物理仿真序列切分为多组子序列，实现数据增强。
    """
    def __init__(self, data_dir: str, label_file: str, window_size: int = 100, step: int = 10, add_noise: bool = True):
        self.data_dir = Path(data_dir)
        self.window_size = window_size
        self.step = step
        self.add_noise = add_noise
        
        if not label_file or not Path(label_file).exists():
            raise FileNotFoundError(f"找不到标签文件: {label_file}")
            
        with open(label_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
            
        self.samples = []
        
        # 遍历每一个物理仿真样本并使用滑动窗口进行切片
        for item in metadata:
            sample_id = item["sample_id"]
            gamma = item["gamma_label"]
            csv_path = self.data_dir / f"{sample_id}_accel.csv"
            
            if not csv_path.exists():
                print(f"Warning: 找不到样本数据 {csv_path}，已跳过。")
                continue
                
            # 读取加速度 CSV 数据 (表头包含 Sensor_Node PART-1-1.7 到 24)
            df = pd.read_csv(csv_path)
            sensor_cols = [col for col in df.columns if "Sensor_Node" in col]
            
            # 保证特征维度正好是 18 (18 个传感器节点)
            assert len(sensor_cols) == 18, f"传感节点数量不匹配，期望 18 但得到 {len(sensor_cols)}"
            
            # shape: (time_steps, 18)
            signals = df[sensor_cols].values
            
            # 滑动窗口切分
            num_steps = signals.shape[0]
            for start_idx in range(0, num_steps - window_size + 1, step):
                end_idx = start_idx + window_size
                window_data = signals[start_idx:end_idx, :]  # shape: (window_size, 18)
                
                # Z-score 归一化 (对时程信号进行均值方差归一)
                mean = np.mean(window_data, axis=0)
                std = np.std(window_data, axis=0) + 1e-8
                norm_data = (window_data - mean) / std
                
                # 转置为 (18, window_size)，符合一维卷积要求
                norm_data = norm_data.T
                
                self.samples.append((norm_data, gamma))
                
        print(f"Dataset 准备完毕！滑动窗口数据增强后获得 {len(self.samples)} 个样本 (原始物理样本数: {len(metadata)})。")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        x, y = self.samples[idx]
        
        # 在训练读取时加入微小的高斯白噪声 (Data Augmentation)
        if self.add_noise:
            noise = np.random.normal(0, 0.02, x.shape)
            x = x + noise
            
        return torch.tensor(x, dtype=torch.float32), torch.tensor([y], dtype=torch.float32)

def train():
    set_seed(42)
    
    # 路径定义
    data_dir = r"C:\JunzanLi_project\数字孪生\data\processed\sensor_data"
    label_file = r"C:\JunzanLi_project\数字孪生\data\raw\abaqus_inp\dataset_labels.json"
    
    save_dir = Path(__file__).parent / "weights"
    save_dir.mkdir(exist_ok=True)
    best_model_path = save_dir / "gnn_best_model.pth"
    
    print("--------------------------------------------------")
    print("开始配置图神经网络 (VibrationGNNExpert) 训练流水线...")
    
    # 1. 加载数据集 (窗口大小 100，滑动步长 10)
    dataset = GNNVibrationDataset(
        data_dir=data_dir,
        label_file=label_file,
        window_size=100,
        step=10,
        add_noise=True
    )
    
    # 2. 划分训练集 (80%) 与验证集 (20%)
    train_size = int(0.8 * len(dataset))
    val_size = len(dataset) - train_size
    train_dataset, val_dataset = random_split(dataset, [train_size, val_size])
    
    train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=16, shuffle=False)
    
    print(f"训练集大小: {train_size} | 验证集大小: {val_size}")
    
    # 3. 初始化 GNN 模型及运行设备
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = VibrationGNNExpert(num_nodes=18, sequence_length=100)
    model.to(device)
    
    print(f"训练计算设备: {device}")
    
    # 4. 优化器、损失函数与学习率衰减策略
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-5)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', patience=4, factor=0.5)
    
    # 5. 训练与验证主循环
    epochs = 500
    best_val_loss = float('inf')
    train_losses = []
    val_losses = []
    
    print("开始训练...")
    for epoch in range(epochs):
        # 训练阶段
        model.train()
        train_loss = 0.0
        for inputs, targets in train_loader:
            inputs, targets = inputs.to(device), targets.to(device)
            
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, targets)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item() * inputs.size(0)
        train_loss /= train_size
        
        # 验证阶段
        model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for inputs, targets in val_loader:
                inputs, targets = inputs.to(device), targets.to(device)
                outputs = model(inputs)
                loss = criterion(outputs, targets)
                val_loss += loss.item() * inputs.size(0)
        val_loss /= val_size
        
        # 记录 Loss 历史
        train_losses.append(train_loss)
        val_losses.append(val_loss)
        
        # 学习率调度
        scheduler.step(val_loss)
        
        # 打印日志
        if (epoch + 1) % 50 == 0 or epoch == 0 or epoch == epochs - 1:
            current_lr = optimizer.param_groups[0]['lr']
            print(f"Epoch [{epoch+1:3d}/{epochs:3d}] | Train Loss (MSE): {train_loss:.6f} | Val Loss (MSE): {val_loss:.6f} | LR: {current_lr:.6f}")
            
        # 保存最佳模型
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(model.state_dict(), best_model_path)
            
    # 6. 保存历史数据为 JSON
    history = {
        "train_loss": train_losses,
        "val_loss": val_losses
    }
    history_path = Path(data_dir) / "loss_history.json"
    with open(history_path, 'w', encoding='utf-8') as f:
        json.dump(history, f, indent=4)
        
    # 7. 绘制并保存收敛曲线 (使用对数坐标展示后期极其微小的变化)
    try:
        import matplotlib.pyplot as plt
        plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial']
        plt.rcParams['axes.unicode_minus'] = False

        fig, ax = plt.subplots(figsize=(10, 6))
        epochs_range = range(1, epochs + 1)
        
        ax.plot(epochs_range, train_losses, color='#1F77B4', label='训练集损失 (Train Loss)', linewidth=2)
        ax.plot(epochs_range, val_losses, color='#FF7F0E', linestyle='--', label='验证集损失 (Val Loss)', linewidth=2)
        
        # 标注最佳验证集损失点
        best_epoch = np.argmin(val_losses) + 1
        min_val_loss = val_losses[best_epoch - 1]
        ax.scatter(best_epoch, min_val_loss, color='red', s=80, zorder=5, 
                   label=f'最佳验证损失: {min_val_loss:.6f} (Epoch {best_epoch})')
        
        ax.set_title("GNN 动力健康诊断模型收敛曲线 (500 Epochs)", fontsize=14, fontweight='bold', pad=15)
        ax.set_xlabel("迭代轮数 (Epochs)", fontsize=11, fontweight='bold')
        ax.set_yscale('log') # 使用对数坐标
        ax.set_ylabel("均方误差损失 (MSE Loss, 对数坐标)", fontsize=11, fontweight='bold')
        
        ax.grid(True, which="both", linestyle=":", alpha=0.6)
        ax.legend(loc='upper right', framealpha=0.9, fontsize=10.5)
        
        plt.tight_layout()
        
        artifact_dir = Path(r"C:\Users\12830\.gemini\antigravity-ide\brain\4b4eda16-2b25-4b49-87fb-5949964c9e1f")
        artifact_dir.mkdir(parents=True, exist_ok=True)
        out_img_artifact = artifact_dir / "loss_convergence_curve.png"
        out_img_local = Path(data_dir) / "loss_convergence_curve.png"
        
        plt.savefig(out_img_artifact, dpi=300)
        plt.savefig(out_img_local, dpi=300)
        plt.close()
        
        print("收敛曲线绘制成功：")
        print(f"1. 成果展示路径: {out_img_artifact}")
        print(f"2. 本地备份路径: {out_img_local}")
    except Exception as e:
        print(f"Warning: 绘制曲线失败: {e}")
        
    print("--------------------------------------------------")
    print(f"训练完成！验证集最佳 MSE 损失: {best_val_loss:.6f}")
    print(f"最佳模型权重已保存至: {best_model_path}")
    print("--------------------------------------------------")

if __name__ == "__main__":
    train()
