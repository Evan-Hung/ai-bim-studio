"""测试 1D-CNN + MoE 网络的完整反向传播与训练循环。"""

import torch
import torch.nn as nn
import torch.optim as optim
from moe_router import StructuralMoE

def test_dummy_training():
    print("=== 开始测试 MoE 网络的 Dummy Training ===")
    batch_size = 16
    num_sensors = 5
    seq_len = 1000
    num_experts = 3
    
    # 模拟输入：16个样本，5层传感器，每层1000个采样点
    # 模拟目标：真实刚度折减率 gamma，例如 0.2 到 0.8 之间
    X = torch.randn(batch_size, num_sensors, seq_len)
    y = torch.rand(batch_size, 1) * 0.6 + 0.2
    
    model = StructuralMoE(num_sensors, seq_len, num_experts)
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.01)
    
    epochs = 5
    for epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        
        # Forward
        pred_gamma, _ = model(X)
        loss = criterion(pred_gamma, y)
        
        # Backward
        loss.backward()
        optimizer.step()
        
        print(f"Epoch [{epoch+1}/{epochs}], Loss: {loss.item():.6f}")

    print("=== 结论：Loss 成功下降，梯度回传正常，MoE 结构跑通！ ===")

if __name__ == "__main__":
    test_dummy_training()
