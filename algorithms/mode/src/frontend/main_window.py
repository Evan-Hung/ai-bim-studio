"""PyQt5 BHM-DT 桥梁健康监测数字孪生系统主控台。

集成 AI 专家协同侧边栏、三维大梁损伤热力图看板与传感器监测时序。
UI 采用极简高端的深色玻璃态主题 (Slate-Dark Palette)，圆角卡片化布局，
实现大模型智能体与系统物理指标的深度交互展示。
"""

import sys
import json
import numpy as np
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextBrowser, QLineEdit, QPushButton, QLabel, QFrame, QSplitter,
    QStatusBar, QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSlot
from PyQt5.QtGui import QFont, QColor

# 绘图底层支持 (Matplotlib 集成到 PyQt5 中做为三维物理场与曲线画布)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

# 将 src 目录加入模块查找路径
sys.path.append(str(Path(__file__).parent.parent))

# 导入配置、大脑、信号与异步工作线程
from config_loader import load_yaml_config
from report_layer.agent_brain import AgenticTwinBrain
from frontend.gui_signals import gui_signals
from frontend.agent_worker import AgentWorker

# 强制 Matplotlib 支持中文显示
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# ---------------------------------------------------------
# QSS 高端深色主题样式表
# ---------------------------------------------------------
QSS_STYLE = """
QMainWindow {
    background-color: #0F172A; /* 深 slate 蓝背景 */
}

QFrame#Card {
    background-color: #1E293B; /* 卡片背景 */
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 8px;
}

QLabel#Title {
    color: #F8FAFC;
    font-size: 16px;
    font-weight: bold;
}

QLabel#SubTitle {
    color: #94A3B8;
    font-size: 12px;
}

QTextBrowser {
    background-color: #0F172A;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 8px;
    font-family: "Consolas", "Microsoft YaHei";
    font-size: 13px;
    padding: 6px;
}

QLineEdit {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 2px solid #334155;
    border-radius: 8px;
    padding: 8px;
    font-size: 13px;
}

QLineEdit:focus {
    border: 2px solid #3B82F6; /* 聚焦蓝色高亮 */
}

QPushButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: bold;
    font-size: 13px;
}

QPushButton:hover {
    background-color: #3B82F6;
}

QPushButton:pressed {
    background-color: #1D4ED8;
}

QStatusBar {
    background-color: #0F172A;
    color: #64748B;
    border-top: 1px solid #1E293B;
}
"""

# ---------------------------------------------------------
# Matplotlib 桥梁三维物理场 & 传感器曲线集成画布
# ---------------------------------------------------------
class PhysicalFieldCanvas(FigureCanvas):
    """三维大梁物理损伤场看板画布。"""
    
    def __init__(self, parent=None):
        fig = Figure(figsize=(6, 4), facecolor='#1E293B')
        super().__init__(fig)
        self.setParent(parent)
        self.axes = fig.add_subplot(111, projection='3d')
        fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.99)
        self.draw_empty_beam()

    def draw_empty_beam(self):
        """初始化绘制一条健康状态的灰色大梁模型。"""
        self.axes.clear()
        self.axes.set_facecolor('#1E293B')
        
        # 构造三维大梁箱型结构网格
        x = np.linspace(0, 10, 20)
        y = np.linspace(-1, 1, 5)
        z = np.linspace(-0.5, 0.5, 5)
        
        # 象征性绘制边界大梁棱线
        for yi in y:
            for zi in z:
                self.axes.plot(x, [yi]*len(x), [zi]*len(x), color='#475569', alpha=0.3, linewidth=1)
                
        self.axes.set_title("三维数字孪生大梁状态 (等待 AI 诊断指令...)", color='#F8FAFC', y=0.95, fontsize=12)
        self.axes.axis('off')
        self.draw()

    def update_degradation_heatmap(self, damage_matrix: np.ndarray):
        """将 AI 助手计算出的损伤矩阵渲染到大梁表面，展现边缘劣退化热力。"""
        self.axes.clear()
        self.axes.set_facecolor('#1E293B')
        
        # 将 2D 损伤面映射为三维箱型梁的面着色
        nx, ny = damage_matrix.shape
        x = np.linspace(0, 10, nx)
        y = np.linspace(-1, 1, ny)
        xx, yy = np.meshgrid(x, y, indexing='ij')
        
        # z轴代表大梁下底翼面
        zz = np.full_like(xx, -0.5)
        
        # 绘制彩色表面 (Colormap 使用 Jet 突出显示局部受损区)
        surf = self.axes.plot_surface(
            xx, yy, zz, facecolors=plt.cm.jet(damage_matrix),
            rstride=1, cstride=1, antialiased=True, shade=True
        )
        
        self.axes.set_title("数字孪生大梁刚度损伤场 (D = 1 - E/E0)", color='#F8FAFC', y=0.95, fontsize=12)
        self.axes.axis('off')
        # 调整视角使对比明显
        self.axes.view_init(elev=25, azim=-60)
        self.draw()


class SensorChartCanvas(FigureCanvas):
    """实时传感器监测曲线画布。"""
    
    def __init__(self, parent=None):
        fig = Figure(figsize=(6, 2.5), facecolor='#1E293B')
        super().__init__(fig)
        self.setParent(parent)
        self.ax = fig.add_subplot(111)
        self.ax.set_facecolor('#0F172A')
        fig.subplots_adjust(left=0.1, right=0.95, bottom=0.2, top=0.85)
        self.draw_initial_chart()

    def draw_initial_chart(self):
        """绘制初始基准传感器数据。"""
        self.ax.clear()
        self.ax.grid(True, color='#1E293B', linestyle='--')
        self.ax.spines['bottom'].set_color('#334155')
        self.ax.spines['left'].set_color('#334155')
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.tick_params(colors='#94A3B8', labelsize=9)
        
        # 模拟基准应变线 (微小波动)
        time_steps = np.arange(1, 9)
        strains = np.array([20.0, 20.2, 19.8, 20.1, 20.3, 19.7, 20.0, 20.1])
        
        self.ax.plot(time_steps, strains, color='#10B981', marker='o', linewidth=2, label="应变监测线-03B")
        self.ax.set_ylabel("应力/应变 (με)", color='#94A3B8', fontsize=9)
        self.ax.set_xlabel("时间监测点 (s)", color='#94A3B8', fontsize=9)
        self.ax.set_ylim(10, 60)
        self.ax.legend(facecolor='#1E293B', edgecolor='none', labelcolor='#F8FAFC', fontsize=8)
        self.draw()

    def update_sensor_data(self, new_data: list):
        """更新受损开裂后的应力重分配时序曲线。"""
        self.ax.clear()
        self.ax.grid(True, color='#1E293B', linestyle='--')
        self.ax.spines['bottom'].set_color('#334155')
        self.ax.spines['left'].set_color('#334155')
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.tick_params(colors='#94A3B8', labelsize=9)
        
        time_steps = np.arange(1, len(new_data) + 1)
        # 突变线用橙红色高亮
        self.ax.plot(time_steps, new_data, color='#EF4444', marker='s', linewidth=2.5, label="局部开裂突变应变-03B")
        self.ax.set_ylabel("应力/应变 (με)", color='#94A3B8', fontsize=9)
        self.ax.set_xlabel("时间监测点 (s)", color='#94A3B8', fontsize=9)
        self.ax.set_ylim(10, 60)
        self.ax.legend(facecolor='#1E293B', edgecolor='none', labelcolor='#F8FAFC', fontsize=8)
        self.draw()


# ---------------------------------------------------------
# 主窗口实现
# ---------------------------------------------------------
class MainWindow(QMainWindow):
    """BHM-DT 数字孪生主控台窗口类。"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("BHM-DT 桥梁健康监测数字孪生系统 - 智能体主控台")
        self.resize(1200, 750)
        self.setStyleSheet(QSS_STYLE)
        
        # 初始化后端大脑
        self.config = load_yaml_config()
        self.brain = AgenticTwinBrain(self.config)
        self.worker = None

        # 构建布局
        self.init_ui()
        
        # 绑定 Qt 信号槽
        self.bind_signals()

    def init_ui(self):
        # 根中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        # 左右区域分割器
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)

        # -----------------------------------------------------
        # 左侧物理看板数据区
        # -----------------------------------------------------
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)

        # 3D 物理场卡片
        self.card_3d = QFrame()
        self.card_3d.setObjectName("Card")
        layout_3d = QVBoxLayout(self.card_3d)
        title_3d = QLabel("🌐 桥梁三维物理状态看板 (PyVista-QVTK / Matplotlib)")
        title_3d.setObjectName("Title")
        subtitle_3d = QLabel("实时反映大模型仿真计算出来的内部钢筋损伤、刚度与冻融材料退化云图")
        subtitle_3d.setObjectName("SubTitle")
        
        self.canvas_3d = PhysicalFieldCanvas()
        layout_3d.addWidget(title_3d)
        layout_3d.addWidget(subtitle_3d)
        layout_3d.addWidget(self.canvas_3d)
        left_layout.addWidget(self.card_3d, 6) # 占比 60%

        # 传感器图表卡片
        self.card_sensor = QFrame()
        self.card_sensor.setObjectName("Card")
        layout_sensor = QVBoxLayout(self.card_sensor)
        title_sensor = QLabel("📈 局部应力/应变时序监测")
        title_sensor.setObjectName("Title")
        subtitle_sensor = QLabel("反映传感器通道滤波降噪后的动力学监测应力数据变化趋势")
        subtitle_sensor.setObjectName("SubTitle")
        
        self.canvas_sensor = SensorChartCanvas()
        layout_sensor.addWidget(title_sensor)
        layout_sensor.addWidget(subtitle_sensor)
        layout_sensor.addWidget(self.canvas_sensor)
        left_layout.addWidget(self.card_sensor, 4) # 占比 40%

        splitter.addWidget(left_widget)

        # -----------------------------------------------------
        # 右侧 AI 运维专家协同区 (Copilot Sidebar)
        # -----------------------------------------------------
        self.card_ai = QFrame()
        self.card_ai.setObjectName("Card")
        ai_layout = QVBoxLayout(self.card_ai)
        
        title_ai = QLabel("🤖 AI 桥梁健康监测专家助手")
        title_ai.setObjectName("Title")
        subtitle_ai = QLabel("与桥梁数字孪生大脑深度绑定，通过 ReAct 智能体循环联动物理计算与规范检索")
        subtitle_ai.setObjectName("SubTitle")
        
        # 聊天记录与 Agent 推理思考气泡展示区
        self.chat_display = QTextBrowser()
        self.chat_display.append("<b style='color:#3B82F6;'>[AI 助手已就绪]</b> 您可以输入自然语言指令控制系统进行诊断：")
        self.chat_display.append("<i>例如: '分析三号梁受损情况并出具定期检查报告'</i>\n" + "-" * 50)
        
        # 用户输入输入区
        input_layout = QHBoxLayout()
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("在这里向 AI 助手发送指令...")
        self.input_edit.returnPressed.connect(self.send_agent_command)
        
        self.send_btn = QPushButton("发送指令")
        self.send_btn.clicked.connect(self.send_agent_command)
        
        input_layout.addWidget(self.input_edit, 8)
        input_layout.addWidget(self.send_btn, 2)

        ai_layout.addWidget(title_ai)
        ai_layout.addWidget(subtitle_ai)
        ai_layout.addWidget(self.chat_display)
        ai_layout.addLayout(input_layout)

        splitter.addWidget(self.card_ai)

        # 设置分割比例 (左 65%, 右 35%)
        splitter.setSizes([750, 450])

        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("系统就绪。")

    def bind_signals(self):
        """绑定全局交互信号。"""
        gui_signals.sig_agent_step.connect(self.handle_agent_step)
        gui_signals.sig_update_3d_field.connect(self.handle_3d_update)
        gui_signals.sig_update_sensor_chart.connect(self.handle_sensor_update)
        gui_signals.sig_status_message.connect(self.handle_status_message)
        gui_signals.sig_clear_chat.connect(self.chat_display.clear)

    # ---------------------------------------------------------
    # 槽函数实现 (Slot callbacks)
    # ---------------------------------------------------------
    @pyqtSlot()
    def send_agent_command(self):
        query = self.input_edit.text().strip()
        if not query:
            return
            
        self.chat_display.append(f"\n👤 <b style='color:#F8FAFC;'>用户</b>: {query}")
        self.input_edit.clear()
        
        # 禁用输入，防止重复提交
        self.input_edit.setEnabled(False)
        self.send_btn.setEnabled(False)

        # 启动异步智能体执行线程
        self.worker = AgentWorker(self.brain, query)
        self.worker.finished.connect(self.enable_inputs)
        self.worker.start()

    @pyqtSlot()
    def enable_inputs(self):
        self.input_edit.setEnabled(True)
        self.send_btn.setEnabled(True)
        self.input_edit.setFocus()

    @pyqtSlot(dict)
    def handle_agent_step(self, step: dict):
        """接收 Agent 推理中间状态，并将其渲染在对话历史区域。"""
        step_idx = step["step"]
        thought = step.get("thought", "")
        action = step.get("action", None)
        action_input = step.get("action_input", {})
        final_answer = step.get("final_answer", None)
        
        # 气泡展示 Thought
        if thought:
            self.chat_display.append(f"<span style='color:#94A3B8;'>[AI 思考-{step_idx}] {thought}</span>")
            
        # 气泡展示 Action 工具调用
        if action:
            self.chat_display.append(f"⚙️ <b style='color:#EF4444;'>Action (执行算法工具)</b>: <code>{action}</code>")
            self.chat_display.append(f"<span style='color:#64748B;'>  参数: {json.dumps(action_input, ensure_ascii=False)}</span>")
            
        # 气泡展示 Final Answer
        if final_answer:
            self.chat_display.append("\n" + "=" * 30 + "\n")
            self.chat_display.append(f"🎯 <b>AI 最终专家诊断报告</b>:\n<span style='color:#60A5FA;'>{final_answer}</span>")
            self.chat_display.append("\n" + "=" * 30 + "\n")
            
        # 自动滚动至最底端
        self.chat_display.ensureCursorVisible()

    @pyqtSlot(object)
    def handle_3d_update(self, damage_matrix: np.ndarray):
        """触发三维 Canvas 的物理场重绘。"""
        self.canvas_3d.update_degradation_heatmap(damage_matrix)

    @pyqtSlot(object)
    def handle_sensor_update(self, new_chart_data: list):
        """触发传感器折线图的重绘。"""
        self.canvas_sensor.update_sensor_data(new_chart_data)

    @pyqtSlot(str)
    def handle_status_message(self, message: str):
        self.status_bar.showMessage(message)

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
