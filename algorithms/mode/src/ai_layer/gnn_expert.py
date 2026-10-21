"""建筑动力健康诊断图神经网络 (GNN) 专家模型

利用 Vanilla PyTorch 构建图卷积网络 (GCN)，结合共享的 1D-CNN 时序特征编码器，
通过建筑物的物理拓扑结构进行空间动力学特征传播与融合，实现对建筑刚度折减的精准诊断。
"""

import numpy as np
import torch
import torch.nn as nn

def get_adjacency_matrix() -> np.ndarray:
    """构建 3层 2x1 跨空间矩形框架的拓扑邻接矩阵 A (18x18)。

    传感器编号为 7 到 24，映射到邻接矩阵的索引 0 到 17：
    7-12 (0-5): 一层节点
    13-18 (6-11): 二层节点
    19-24 (12-17): 三层节点
    """
    adj = np.zeros((18, 18), dtype=np.float32)
    to_idx = lambda nid: nid - 7
    edges = []

    # 1. 柱（纵向相连，连接相邻楼层的同位置节点）
    for floor in range(2):  # Floor 1 -> Floor 2, Floor 2 -> Floor 3
        for i in range(6):
            n1 = 7 + floor * 6 + i
            n2 = n1 + 6
            edges.append((n1, n2))

    # 2. 梁（横向水平相连）
    for floor in range(3):
        base = 7 + floor * 6
        # X 方向梁：每层有 2 跨，分别由 3 个节点相连
        edges.append((base + 0, base + 1))
        edges.append((base + 1, base + 2))
        edges.append((base + 3, base + 4))
        edges.append((base + 4, base + 5))
        # Z 方向梁：每层有 1 跨，分别由 2 对节点相连
        edges.append((base + 0, base + 3))
        edges.append((base + 1, base + 4))
        edges.append((base + 2, base + 5))

    # 填充对称邻接矩阵
    for n1, n2 in edges:
        idx1 = to_idx(n1)
        idx2 = to_idx(n2)
        adj[idx1, idx2] = 1.0
        adj[idx2, idx1] = 1.0

    return adj

def compute_normalized_laplacian(adj: np.ndarray) -> np.ndarray:
    """计算对称归一化拉普拉斯/邻接矩阵 D^{-1/2} * (A + I) * D^{-1/2}。"""
    num_nodes = adj.shape[0]
    adj_tilde = adj + np.eye(num_nodes, dtype=np.float32)
    degrees = np.sum(adj_tilde, axis=1)
    
    deg_inv_sqrt = np.power(degrees, -0.5, where=degrees > 0)
    deg_inv_sqrt[degrees == 0] = 0.0
    D_inv_sqrt = np.diag(deg_inv_sqrt)
    
    laplacian = D_inv_sqrt.dot(adj_tilde).dot(D_inv_sqrt)
    return laplacian.astype(np.float32)

class GCNLayer(nn.Module):
    """Vanilla 图卷积层 (GCN Layer)。"""
    def __init__(self, in_features: int, out_features: int):
        super().__init__()
        self.linear = nn.Linear(in_features, out_features, bias=False)
        self.activation = nn.ReLU()
        
    def forward(self, x: torch.Tensor, hat_A: torch.Tensor) -> torch.Tensor:
        """
        x shape: (batch_size, num_nodes, in_features)
        hat_A shape: (num_nodes, num_nodes)
        """
        # H^(l) * W
        out = self.linear(x)  # shape: (batch_size, num_nodes, out_features)
        # \hat{A} * H^(l) * W
        out = torch.matmul(hat_A, out)
        return self.activation(out)

class VibrationGNNExpert(nn.Module):
    """建筑损伤诊断的 1D-CNN + GCN 专家网络。"""
    def __init__(
        self,
        num_nodes: int = 18,
        sequence_length: int = 100,
        cnn_out_channels: int = 32,
        gcn_hidden_dim: int = 64,
        gcn_out_dim: int = 32,
        dropout: float = 0.2
    ):
        super().__init__()
        
        # 1. 空间连接矩阵
        adj = get_adjacency_matrix()
        hat_A_np = compute_normalized_laplacian(adj)
        # 注册为 buffer，使它随 model 自动转移至 GPU/CPU
        self.register_buffer("hat_A", torch.tensor(hat_A_np, dtype=torch.float32))
        
        # 2. 共享 1D-CNN 特征提取器 (处理每个传感器通道的局部时序数据)
        # 输入通道为 1 (单轴加速度时程)，输出通道为 cnn_out_channels
        self.cnn_extractor = nn.Sequential(
            nn.Conv1d(1, 16, kernel_size=7, padding=3),
            nn.BatchNorm1d(16),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2),
            
            nn.Conv1d(16, cnn_out_channels, kernel_size=5, padding=2),
            nn.BatchNorm1d(cnn_out_channels),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1) # 将时域缩减为 1，提取稳态特征
        )
        
        # 3. GCN 空间层
        self.gcn1 = GCNLayer(cnn_out_channels, gcn_hidden_dim)
        self.gcn2 = GCNLayer(gcn_hidden_dim, gcn_out_dim)
        
        # 4. 全局预测回归器
        self.regressor = nn.Sequential(
            nn.Linear(gcn_out_dim, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1),
            # 刚度折减系数限制在 0 到 1 之间
            nn.Sigmoid()
        )
        
        self.num_nodes = num_nodes

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        x shape: (batch_size, num_nodes, sequence_length)
        """
        batch_size = x.size(0)
        seq_len = x.size(2)
        
        # 1. 变换维度，利用 1D-CNN 权重共享处理所有节点
        # shape: (batch_size * num_nodes, 1, sequence_length)
        x_flat = x.view(batch_size * self.num_nodes, 1, seq_len)
        
        # 提取节点时序局部特征
        # shape: (batch_size * num_nodes, cnn_out_channels, 1)
        node_feats = self.cnn_extractor(x_flat)
        
        # 还原回图节点形状: (batch_size, num_nodes, cnn_out_channels)
        node_feats = node_feats.view(batch_size, self.num_nodes, -1)
        
        # 2. 空间图卷积传播与融合
        # shape: (batch_size, num_nodes, gcn_hidden_dim)
        gcn_out = self.gcn1(node_feats, self.hat_A)
        # shape: (batch_size, num_nodes, gcn_out_dim)
        gcn_out = self.gcn2(gcn_out, self.hat_A)
        
        # 3. 全局图池化 (将 18 个节点融合成一个图向量)
        # shape: (batch_size, gcn_out_dim)
        graph_feat = torch.mean(gcn_out, dim=1)
        
        # 4. 回归预测
        # shape: (batch_size, 1)
        gamma_pred = self.regressor(graph_feat)
        return gamma_pred

if __name__ == "__main__":
    # 测试前向传播维度
    mock_x = torch.randn(8, 18, 100) # Batch=8, Nodes=18, Seq=100
    model = VibrationGNNExpert(num_nodes=18, sequence_length=100)
    out = model(mock_x)
    print("输入尺寸:", mock_x.shape)
    print("模型预测输出尺寸:", out.shape) # 应为 (8, 1)
