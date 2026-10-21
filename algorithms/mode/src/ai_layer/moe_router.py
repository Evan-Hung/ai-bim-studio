"""基于振动时序特征的建筑结构混合专家网络 (MoE) 架构。

该模块结合了多个专攻特定退化机制 (如框架剪切破坏、楼板刚度退化等) 的 1D-CNN 专家，
利用一个门控网络 (Gating Network) 动态计算未知信号属于某种退化的概率，
并加权各专家的输出，得到最精准的整体状态评估。
"""

import torch
import torch.nn as nn
from cnn_expert import VibrationCNNExpert

class GatingNetwork(nn.Module):
    """
    门控网络：输入振动时序数据，输出 N 个专家的权重概率。
    """
    def __init__(self, num_sensors: int, num_experts: int, sequence_length: int):
        super().__init__()
        # 为了不增加过多算力，Gating 网络可以设计得稍微轻量一些
        self.features = nn.Sequential(
            nn.Conv1d(num_sensors, 16, kernel_size=7, stride=2, padding=3),
            nn.BatchNorm1d(16),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1),
            nn.Flatten()
        )
        self.router = nn.Sequential(
            nn.Linear(16, 32),
            nn.ReLU(),
            nn.Linear(32, num_experts),
            nn.Softmax(dim=1) # 保证所有专家的权重和为 1
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        returns: (batch_size, num_experts) - 每个专家的权重
        """
        feat = self.features(x)
        weights = self.router(feat)
        return weights

class StructuralMoE(nn.Module):
    def __init__(
        self, 
        num_sensors: int, 
        sequence_length: int, 
        num_experts: int = 3
    ):
        super().__init__()
        self.num_experts = num_experts
        
        # 实例化 N 个独立专家
        self.experts = nn.ModuleList([
            VibrationCNNExpert(num_sensors, sequence_length) for _ in range(num_experts)
        ])
        
        # 门控网络
        self.gating = GatingNetwork(num_sensors, num_experts, sequence_length)

    def forward(self, x: torch.Tensor):
        """
        x shape: (batch_size, num_sensors, sequence_length)
        """
        # 1. 门控网络评估权重
        weights = self.gating(x)  # shape: (batch_size, num_experts)
        
        # 2. 各个专家进行推断
        expert_outputs = []
        for expert in self.experts:
            expert_outputs.append(expert(x)) # 每个元素 shape: (batch_size, 1)
            
        # 沿着 expert 维度堆叠，shape: (batch_size, num_experts)
        expert_outputs = torch.cat(expert_outputs, dim=1) 
        
        # 3. 专家输出按权重求和融合 (MoE)
        # element-wise multiply then sum along expert dimension
        final_output = torch.sum(weights * expert_outputs, dim=1, keepdim=True)
        
        # 返回最终预测值和具体的门控权重 (用于可解释性分析)
        return final_output, weights

if __name__ == "__main__":
    # 模拟测试
    batch_size = 4
    num_sensors = 5  # 例如 5 层楼各 1 个传感器
    seq_len = 1000
    num_experts = 3  # 例如：冻融专家、疲劳专家、锈蚀专家
    
    mock_data = torch.randn(batch_size, num_sensors, seq_len)
    
    moe_model = StructuralMoE(num_sensors, seq_len, num_experts)
    pred_gamma, gating_weights = moe_model(mock_data)
    
    print(f"输入形状: {mock_data.shape}")
    print(f"MoE 预测输出刚度折减率: \n{pred_gamma.detach().numpy()}")
    print(f"Gating 门控网络分配的专家权重: \n{gating_weights.detach().numpy()}")
