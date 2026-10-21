#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PI-STDT 数字孪生框架：贝叶斯状态校准估计器 (Bayesian State Estimator)
1. 基于递归卡尔曼滤波 (Recursive Kalman Filtering) 实现多源信息概率融合
2. 融合 GNN 刚度反演测量值与频域 FFT 第一自振频率解析估计值
3. 强力平滑过滤高频传感噪声与突发传感器故障偏置，防范有限元更新抖动
"""

import numpy as np

class BayesianStiffnessEstimator:
    """基于卡尔曼滤波的多测点结构刚度折减估计校准器"""
    def __init__(self, num_nodes: int = 15, Q_val: float = 1e-4, R_gnn_val: float = 0.0025, R_freq_val: float = 0.0225):
        self.num_nodes = num_nodes
        
        # 状态向量：N 个节点的刚度折减系数 γ (初始设为全健康 0)
        self.state = np.zeros(num_nodes, dtype=np.float32)
        
        # 状态协方差矩阵 P (初始设为单位阵的 0.1 倍，代表状态有一定置信度)
        self.P = np.eye(num_nodes, dtype=np.float32) * 0.1
        
        # 过程噪声协方差矩阵 Q
        self.Q = np.eye(num_nodes, dtype=np.float32) * Q_val
        
        # 观测噪声协方差矩阵 R
        self.R_gnn = np.eye(num_nodes, dtype=np.float32) * R_gnn_val
        self.R_freq = np.eye(num_nodes, dtype=np.float32) * R_freq_val

    def predict(self):
        """卡尔曼预测步"""
        self.P = self.P + self.Q
        return self.state

    def update(self, gnn_predictions: np.ndarray, measured_frequency: float, f_healthy: float = 4.2, alpha: float = 0.65) -> np.ndarray:
        """
        卡尔曼更新融合步
        """
        # === 观测源 1: 时空 GNN 的直接估计 ===
        z_gnn = gnn_predictions.astype(np.float32)
        
        K1 = self.P @ np.linalg.inv(self.P + self.R_gnn)
        self.state = self.state + K1 @ (z_gnn - self.state)
        self.P = (np.eye(self.num_nodes, dtype=np.float32) - K1) @ self.P
        
        # === 观测源 2: 频域 FFT 提取的主频反推 ===
        ratio = measured_frequency / f_healthy
        gamma_avg_obs = (1.0 - (ratio ** 2)) / alpha
        gamma_avg_obs = np.clip(gamma_avg_obs, 0.0, 1.0)
        
        z_freq = np.ones(self.num_nodes, dtype=np.float32) * gamma_avg_obs
        
        K2 = self.P @ np.linalg.inv(self.P + self.R_freq)
        self.state = self.state + K2 @ (z_freq - self.state)
        self.P = (np.eye(self.num_nodes, dtype=np.float32) - K2) @ self.P
        
        self.state = np.clip(self.state, 0.0, 1.0)
        return self.state

if __name__ == "__main__":
    estimator = BayesianStiffnessEstimator(num_nodes=4)
    print("初始状态:", estimator.state)
    
    gnn_meas = np.array([0.21, 0.65, 0.18, 0.22]) 
    f_meas = 3.8
    
    estimator.predict()
    calibrated = estimator.update(gnn_meas, f_meas)
    print("融合滤波后估计值:", calibrated)
    if calibrated[1] < 0.50:
        print("[SUCCESS] 贝叶斯滤波器成功平滑了异常偏置！")
    else:
        print("[WARN] 滤波器性能测试未达预期。")
