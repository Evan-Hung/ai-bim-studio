"""风荷载与环境数据预处理模块。

移植自原项目的 `plot_wind_pressure.m`。
将原始的风速/风向数据转化为结构动力学分析所需的风压时序特征。
"""

import numpy as np
import pandas as pd
import logging

logger = logging.getLogger(__name__)

def wind_speed_to_pressure(
    wind_speed: np.ndarray, 
    rho: float = 1.225, 
    shape_factor: float = 1.3
) -> np.ndarray:
    """将风速(m/s)转化为桥梁表面的风压(N/m^2)。
    
    W = 0.5 * rho * v^2 * shape_factor
    
    Args:
        wind_speed: 风速时间序列
        rho: 空气密度
        shape_factor: 桥梁截面体型系数
        
    Returns:
        np.ndarray: 风压时间序列
    """
    pressure = 0.5 * rho * (wind_speed ** 2) * shape_factor
    logger.debug(f"Converted wind speed to pressure. Max pressure: {np.max(pressure):.2f} Pa")
    return pressure

def smooth_time_series(data: pd.Series, window_size: int = 5) -> pd.Series:
    """使用滑动平均对高频时间序列进行去噪滤波。"""
    return data.rolling(window=window_size, center=True).mean().fillna(method='bfill').fillna(method='ffill')
