"""测试 PyQt5 多线程与信号交互。
"""

import sys
import os
import unittest
import numpy as np
from pathlib import Path
from PyQt5.QtCore import QCoreApplication, QTimer

# 将 src 目录加入模块查找路径
sys.path.append(str(Path(__file__).parent.parent / "src"))

from config_loader import load_yaml_config
from report_layer.agent_brain import AgenticTwinBrain
from frontend.gui_signals import gui_signals
from frontend.agent_worker import AgentWorker

class TestGuiInteraction(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # 确保初始化了 QCoreApplication，以便测试信号槽机制
        cls.app = QCoreApplication.instance()
        if cls.app is None:
            cls.app = QCoreApplication(sys.argv)

    def test_worker_signals(self):
        config = load_yaml_config()
        brain = AgenticTwinBrain(config)
        
        # 用户指令
        query = "分析三号梁受损情况并出具定期检查报告"
        worker = AgentWorker(brain, query)
        
        # 记录信号是否触发
        signals_received = {
            "step_update": False,
            "3d_field_update": False,
            "sensor_update": False,
            "status_update": False
        }
        
        # 槽函数
        def on_step(step_data):
            signals_received["step_update"] = True
            
        def on_3d(matrix):
            signals_received["3d_field_update"] = True
            self.assertIsInstance(matrix, np.ndarray)
            self.assertEqual(matrix.shape, (20, 20))
            
        def on_sensor(chart_data):
            signals_received["sensor_update"] = True
            self.assertIsInstance(chart_data, list)
            self.assertGreater(len(chart_data), 0)
            
        def on_status(msg):
            signals_received["status_update"] = True
            
        # 绑定信号
        gui_signals.sig_agent_step.connect(on_step)
        gui_signals.sig_update_3d_field.connect(on_3d)
        gui_signals.sig_update_sensor_chart.connect(on_sensor)
        gui_signals.sig_status_message.connect(on_status)
        
        # 线程结束时退出 Qt 事件循环
        worker.finished.connect(self.app.quit)
        
        # 启动工作线程
        worker.start()
        
        # 安全机制：防止死锁超时退出
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(self.app.quit)
        timer.start(5000) # 5秒超时
        
        # 开启事件循环
        self.app.exec_()
        
        # 验证信号确实全部触发了
        self.assertTrue(signals_received["step_update"], "未收到步骤更新信号")
        self.assertTrue(signals_received["3d_field_update"], "未收到三维重绘信号")
        self.assertTrue(signals_received["sensor_update"], "未收到传感器图表更新信号")
        self.assertTrue(signals_received["status_update"], "未收到状态栏提示信号")
        print("\n✅ Qt 异步工作线程信号传递测试通过！")

if __name__ == "__main__":
    unittest.main()
