"""PyQt5 交互信号定义模块。

定义大模型智能体与 GUI 主界面之间进行异步数据传递和界面更新所需的 Qt 信号。
"""

from PyQt5.QtCore import QObject, pyqtSignal

class AgentGuiSignals(QObject):
    """大模型智能体与 PyQt5 主界面的信号桥梁。"""
    
    # 智能体 ReAct 推理步骤更新信号：携带当前步骤的 dict 数据
    # 包含 thought, action, action_input, observation, final_answer
    sig_agent_step = pyqtSignal(dict)
    
    # 三维物理场矩阵更新信号：携带退化场或应力场的矩阵数据
    # 参数为 np.ndarray 或包含矩阵的字典
    sig_update_3d_field = pyqtSignal(object)
    
    # 传感器曲线更新信号：携带更新后的传感器时序曲线数据
    sig_update_sensor_chart = pyqtSignal(object)
    
    # 清空对话区信号
    sig_clear_chat = pyqtSignal()
    
    # 界面状态栏提示更新信号
    sig_status_message = pyqtSignal(str)

# 全局单例信号，方便多处调用
gui_signals = AgentGuiSignals()
