"""建筑多模态感知数字孪生系统 - 全链路联调演示入口

整合以下模块的推理流程：
1. 1D-CNN MoE 时序专家 (Vibration Modality)
2. DHF-SYOLO & CrackMoE 视觉专家 (Vision Modality)
3. DBN 动态贝叶斯融合中枢 (Twin Core)
4. SpecRAG 规范大模型报告生成 (Decision Layer)
"""

import sys
from pathlib import Path
import torch

# 添加 src 到路径以便直接导入模块
SRC_DIR = Path(__file__).parent.resolve()
sys.path.append(str(SRC_DIR))

from ai_layer.moe_router import StructuralMoE
from vision_layer.crack_yolo import CrackDetectorYOLO
from vision_layer.crack_moe import CrackMoE
from twin_core.dbn_fusion import MultimodalDBN
from decision_layer.specrag_reporter import SpecRAGReporter

def run_mock_twin_system():
    print("\n" + "="*60)
    print("启动建筑多模态感知数字孪生系统 (Mock 推理演示)")
    print("="*60 + "\n")

    # 1. 模拟现场采集的实时数据
    print("[1] 正在接收现场多模态数据...")
    mock_acceleration = torch.randn(1, 5, 1000) # 5层楼的振动波形
    mock_image = torch.randn(1, 3, 224, 224)    # 无人机拍摄的外墙照片
    
    # 2. 振动时序感知分支 (预测刚度折减)
    print("[2] 1D-CNN MoE 时序专家正在评估内部结构刚度...")
    vib_model = StructuralMoE(num_sensors=5, sequence_length=1000, num_experts=3)
    pred_gamma_tensor, _ = vib_model(mock_acceleration)
    pred_gamma = pred_gamma_tensor.item()
    print(f"   -> 评估完成: 预估建筑刚度折减率 (gamma) 为 {pred_gamma*100:.2f}%")
    
    # 根据回归值映射一个离散观测状态 (0:健康, 1:轻度, 2:严重)
    if pred_gamma < 0.1: vib_state = 0
    elif pred_gamma < 0.25: vib_state = 1
    else: vib_state = 2

    # 3. 视觉图像感知分支 (发现表面缺陷)
    print("[3] DHF-SYOLO 视觉专家正在扫描墙体表面缺陷...")
    yolo_model = CrackDetectorYOLO(num_classes=2)
    crack_moe = CrackMoE()
    
    yolo_probs = yolo_model(mock_image) # 假装检测到了裂缝
    dummy_roi = torch.randn(1, 128)
    geom_features = crack_moe(dummy_roi)
    crack_width = geom_features[0, 0].item() * 5.0 # 缩放模拟毫米
    print(f"   -> 发现异常: 检出墙体裂缝, 预估最大裂缝宽度 {crack_width:.1f} mm")
    
    vis_state = 2 if crack_width > 2.0 else 1 # 简单的状态映射

    # 4. DBN 动态贝叶斯中枢融合
    print("[4] DBN 中枢正在进行跨模态概率融合...")
    dbn = MultimodalDBN()
    final_state, probs = dbn.fuse_and_infer(vib_obs=vib_state, vis_obs=vis_state)

    # 5. 生成合规鉴定报告
    print("[5] SpecRAG 正在查阅《民用建筑可靠性鉴定标准》生成官方报告...\n")
    reporter = SpecRAGReporter("广工大某教学楼")
    report = reporter.generate_report(
        state_str=final_state, 
        vib_gamma=pred_gamma, 
        vis_defect=f"墙体受力裂缝 (最大宽度 {crack_width:.1f}mm)"
    )
    
    print(report)

if __name__ == "__main__":
    run_mock_twin_system()
