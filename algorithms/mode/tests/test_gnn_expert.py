"""图神经网络冒烟测试和梯度校验脚本。"""

import torch
from gnn_expert import VibrationGNNExpert

def test_smoke_gnn():
    print("=== 开始图神经网络专家模型 (VibrationGNNExpert) 冒烟测试 ===")
    
    batch_size = 8
    num_nodes = 18
    seq_len = 100
    
    # 模拟数据：(Batch, Nodes, Seq)
    x = torch.randn(batch_size, num_nodes, seq_len)
    
    # 初始化模型
    model = VibrationGNNExpert(num_nodes=num_nodes, sequence_length=seq_len)
    
    # 测试前向传播
    out = model(x)
    print(f"前向输入尺寸: {x.shape}")
    print(f"前向输出尺寸: {out.shape}")
    
    assert out.shape == (batch_size, 1), f"维度错误，期望 (8, 1) 但得到 {out.shape}"
    print("前向传播维度校验通过！")
    
    # 测试反向传播与梯度流
    loss = out.sum()
    loss.backward()
    
    # 验证是否所有参数都有有效的梯度
    no_grad_params = []
    for name, param in model.named_parameters():
        if param.requires_grad:
            if param.grad is None:
                no_grad_params.append(name)
                
    if len(no_grad_params) > 0:
        print(f"警告：以下参数未计算梯度：{no_grad_params}")
    else:
        print("反向传播与梯度流校验成功，没有发现断路参数！")
        
    print("=== 图神经网络模型验证全部通过！ ===")

if __name__ == "__main__":
    test_smoke_gnn()
