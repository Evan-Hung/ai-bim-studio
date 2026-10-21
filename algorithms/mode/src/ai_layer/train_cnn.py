"""真实的 1D-CNN MoE 专家网络训练脚本

用于加载 Abaqus 生成的大规模真实加速度数据集，
执行完整的反向传播、验证集评估，并保存训练好的模型权重 (.pth)。
"""

import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, random_split
from pathlib import Path

# 导入咱们写好的数据集和模型
from dataset import VibrationDataset
from moe_router import StructuralMoE

def train_model(data_dir: str, epochs: int = 50, batch_size: int = 32, lr: float = 1e-3):
    print("开始配置 1D-CNN MoE 专家网络真实训练流水线...")
    
    # 1. 准备数据
    dataset = VibrationDataset(data_dir, sequence_length=1000, add_noise=True)
    
    if len(dataset) == 0:
        raise FileNotFoundError(
            f"❌ 致命错误：在指定的目录 {data_dir} 下未找到任何真实数据或 dataset_labels.json。\n"
            f"系统拒绝使用随机数进行伪造训练！\n"
            f"请必须先执行 Phase 1 的 Abaqus 数据生成流 (run_abaqus_pipeline.py)，"
            f"确保获得具备严谨物理意义的加速度数据后，再启动本训练脚本。"
        )
        
    # 划分 80% 训练集, 20% 验证集
    train_size = int(0.8 * len(dataset))
    val_size = len(dataset) - train_size
    train_dataset, val_dataset = random_split(dataset, [train_size, val_size])
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    
    # 2. 初始化模型、损失函数和优化器
    # 假设建筑有 5 个关键楼层布置了传感器 (num_sensors=5)
    model = StructuralMoE(num_sensors=5, sequence_length=1000, num_experts=3)
    
    # 启用 GPU 训练 (如果可用)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    
    criterion = nn.MSELoss() # 回归任务使用均方误差
    optimizer = optim.Adam(model.parameters(), lr=lr)
    
    # 学习率衰减策略
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, 'min', patience=5, factor=0.5)

    print(f"训练集大小: {train_size} | 验证集大小: {val_size}")
    print(f"训练设备: {device}")
    
    # 3. 训练循环
    best_val_loss = float('inf')
    save_dir = Path(__file__).parent / "weights"
    save_dir.mkdir(exist_ok=True)
    
    for epoch in range(epochs):
        model.train()
        train_loss = 0.0
        
        for inputs, targets in train_loader:
            inputs, targets = inputs.to(device), targets.to(device)
            
            optimizer.zero_grad()
            # MoE 输出包含预测值和门控权重，我们只拿预测值算 loss
            pred_gamma, gating_weights = model(inputs)
            
            loss = criterion(pred_gamma, targets)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item() * inputs.size(0)
            
        train_loss /= train_size
        
        # 4. 验证循环
        model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for inputs, targets in val_loader:
                inputs, targets = inputs.to(device), targets.to(device)
                pred_gamma, _ = model(inputs)
                loss = criterion(pred_gamma, targets)
                val_loss += loss.item() * inputs.size(0)
                
        val_loss /= val_size
        scheduler.step(val_loss)
        
        if (epoch+1) % 5 == 0 or epoch == 0:
            print(f"Epoch [{epoch+1}/{epochs}] | Train Loss (MSE): {train_loss:.6f} | Val Loss: {val_loss:.6f}")
            
        # 保存最佳模型
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(model.state_dict(), save_dir / "moe_best_model.pth")
            
    print(f"训练完成！最佳验证集 MSE Loss: {best_val_loss:.6f}")
    print(f"模型已保存至: {save_dir / 'moe_best_model.pth'}")

if __name__ == "__main__":
    # 指定 Phase 1 数据所在的目录 (根据实际情况修改)
    target_data_dir = "../../data/synthetic_vibration/"
    
    # 启动训练 (演示参数：跑 20 个 Epoch)
    train_model(data_dir=target_data_dir, epochs=20, batch_size=16)
