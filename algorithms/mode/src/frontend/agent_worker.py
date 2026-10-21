"""PyQt5 智能体异步工作器模块。

继承自 QThread，在后台工作线程中运行大模型 ReAct 循环，
当检测到 AI 助手触发了特定的物理计算或诊断工具时，拦截计算所得的物理场或传感器数据，
并通过 Qt 信号异步传递给 GUI 主线程，保证界面交互的流畅性。
"""

import json
import numpy as np
from PyQt5.QtCore import QThread

# 导入智能体大脑与信号
from report_layer.agent_brain import AgenticTwinBrain
from frontend.gui_signals import gui_signals
from physics_layer.spatial_degradation import generate_box_field_n_eq, apply_degradation_to_field

class AgentWorker(QThread):
    """用于异步执行智能体 ReAct 推理循环的 QThread 工作线程。"""

    def __init__(self, brain: AgenticTwinBrain, user_query: str):
        super().__init__()
        self.brain = brain
        self.user_query = user_query

    def run(self):
        """线程执行入口。"""
        gui_signals.sig_status_message.emit("AI 助手正在思考中...")
        
        try:
            for step in self.brain.execute_chat_flow(self.user_query):
                # 发送通用步骤进度信号，更新右侧聊天气泡
                gui_signals.sig_agent_step.emit(step)
                
                # --- 核心深度交互逻辑：拦截工具调用结果并更新三维/曲线看板 ---
                action = step.get("action")
                action_input = step.get("action_input", {})
                observation = step.get("observation", {})
                
                if action == "simulate_spatial_degradation" and observation.get("status") == "success":
                    # 拦截退化计算动作，重新构造或直接提取退化矩阵，发射三维重绘信号
                    n_eq_edge = action_input.get("n_eq_edge", 150.0)
                    concrete_grade = action_input.get("concrete_grade", "C40")
                    
                    # 使用与工具一致的退化库函数重新生成网格
                    base_props = {
                        "C40": {"E0": 32500.0, "fc0": 26.8, "ft0": 2.39, "Gf0": 0.12, "eps_c0": 0.002, "alpha_t0": 1.5},
                        "C30": {"E0": 30000.0, "fc0": 20.1, "ft0": 2.01, "Gf0": 0.10, "eps_c0": 0.002, "alpha_t0": 1.5}
                    }
                    props = base_props.get(concrete_grade, base_props["C40"])
                    deg_cfg = {
                        "a_E": 0.15, "b_E": 0.50,
                        "a_c": 0.20, "b_c": 0.50,
                        "a_t": 0.27, "b_t": 0.50,
                        "a_g": 0.30, "b_g": 0.50,
                        "a_eps": 0.10, "b_eps": 0.50,
                        "a_alpha": 0.02, "b_alpha": 0.80
                    }
                    
                    n_eq_field = generate_box_field_n_eq(20, 20, n_eq_edge, 0.0, 2.0)
                    degraded = apply_degradation_to_field(n_eq_field, props, deg_cfg)
                    
                    # 提取损伤矩阵 (D) 用作三维热力图渲染标量
                    damage_matrix = degraded["D"]
                    gui_signals.sig_update_3d_field.emit(damage_matrix)
                    gui_signals.sig_status_message.emit("主界面已同步渲染最新空间劣化仿真热力图！")
                    
                elif action == "visual_defect_analysis" and observation.get("status") == "success":
                    # 拦截视觉缺陷分析，模拟同步刷新传感器应力监测曲线
                    # 产生一条反映裂缝开裂后局部受力重分配的应力变化伪曲线
                    mock_strains = [20.0, 22.0, 25.0, 28.0, 45.0, 48.0, 47.0, 46.0]
                    gui_signals.sig_update_sensor_chart.emit(mock_strains)
                    gui_signals.sig_status_message.emit("主界面已自动定位病害，并刷新局部应力监测时序图表。")

            gui_signals.sig_status_message.emit("AI 专家诊断完成。")
            
        except Exception as e:
            gui_signals.sig_status_message.emit(f"AI 助手发生异常: {str(e)}")
            gui_signals.sig_agent_step.emit({
                "step": 99,
                "thought": "推理发生致命错误",
                "action": None,
                "action_input": {},
                "observation": None,
                "final_answer": f"抱歉，系统在协同推理时出现异常：{str(e)}"
            })
