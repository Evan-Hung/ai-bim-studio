"""建筑上部结构损伤专家网络 (基于 1D-CNN)

本模块是对您原来 `岩土时序/CNN.py` 的架构升级。
专门针对物理时间序列（多通道振动加速度），利用 Conv1d 在时间维度上提取频率与模态特征，
从而预测建筑结构的整体退化程度 (如刚度折减率 gamma)。
"""

import torch
import torch.nn as nn

class VibrationCNNExpert(nn.Module):
    def __init__(
        self,
        num_sensors: int,
        sequence_length: int,
        channels_1: int = 16,
        channels_2: int = 32,
        channels_3: int = 64,
        kernel_size: int = 7,
        hidden_dim: int = 128,
        dropout: float = 0.2
    ):
        super().__init__()
        
        # 为了捕获低频结构模态特征，时序卷积通常需要较大的 kernel size 和 MaxPooling
        padding = kernel_size // 2
        
        self.feature_extractor = nn.Sequential(
            # 第一层：捕捉高频噪声与局部突变
            nn.Conv1d(num_sensors, channels_1, kernel_size=kernel_size, padding=padding),
            nn.BatchNorm1d(channels_1),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2),
            
            # 第二层：捕捉中频振动响应
            nn.Conv1d(channels_1, channels_2, kernel_size=kernel_size, padding=padding),
            nn.BatchNorm1d(channels_2),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2),
            
            # 第三层：捕捉低频全局模态特征 (非常适合结构健康监测)
            nn.Conv1d(channels_2, channels_3, kernel_size=kernel_size, padding=padding),
            nn.BatchNorm1d(channels_3),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1) # 将时间维度池化为 1，提取全局统计特征
        )
        
        self.regressor = nn.Sequential(
            nn.Flatten(),
            nn.Linear(channels_3, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            # 输出一个单一的回归值 (刚度折减系数)
            nn.Linear(hidden_dim, 1),
            # 假设 gamma 在 0~1 之间，所以加一个 Sigmoid 将输出规范化
            nn.Sigmoid() 
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        x shape: (batch_size, num_sensors, sequence_length)
        returns: (batch_size, 1) - 预测的刚度折减率 gamma
        """
        features = self.feature_extractor(x)
        gamma_pred = self.regressor(features)
        return gamma_pred

if __name__ == "__main__":
    # 模拟测试：Batch=8, 5个楼层传感器, 时间序列长度1000
    mock_data = torch.randn(8, 5, 1000)
    model = VibrationCNNExpert(num_sensors=5, sequence_length=1000)
    output = model(mock_data)
    print("VibrationCNNExpert output shape:", output.shape) # 应为 (8, 1)
