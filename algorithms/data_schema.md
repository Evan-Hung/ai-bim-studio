# 💾 数据结构与接口规范 (Data Schema)

在多模态数字孪生框架中，不同子系统之间必须遵循统一的数据交换标准。以下是关键数据的JSON/对象结构定义。

## 1. 振动传感器数据 (Vibration Sensor Payload)
从传感器或仿真引擎输入到1D-CNN的数据格式。
```json
{
  "timestamp": "2026-05-31T10:00:00Z",
  "sensor_id": "accel_node_1",
  "sampling_rate": 200,
  "duration_sec": 1.0,
  "data": [
    0.012, -0.015, 0.022, ... // 长度 = 200 的浮点数组
  ]
}
```

## 2. 视觉检测结果 (Vision Inference Output)
从DHF-SYOLO & WeldMoE输出的图像诊断结果。
```json
{
  "timestamp": "2026-05-31T10:15:00Z",
  "image_id": "uav_cam_001_12345",
  "defect_type": "crack", // 缺陷类型：裂缝、剥落、锈蚀
  "location": {
    "region_id": 5, // 对应结构体的区域编号
    "pixel_bbox": [100, 150, 200, 250]
  },
  "physical_metrics": {
    "width_mm": 1.2,
    "length_mm": 45.0
  },
  "confidence": 0.95
}
```

## 3. DBN 状态估计 (DBN State Estimation)
动态贝叶斯网络结合上述观测数据后，输出的当前综合健康状态（后验概率）。
```json
{
  "timestamp": "2026-05-31T10:16:00Z",
  "region_id": 5,
  "current_state_prob": {
    "healthy (γ=0%)": 0.05,
    "minor_damage (γ=30%)": 0.15,
    "moderate_damage (γ=50%)": 0.65, // 最可能状态
    "severe_damage (γ>70%)": 0.15
  },
  "best_estimate_gamma": 0.52 
}
```

## 4. 维护决策指令 (Maintenance Action)
强化学习引擎根据DBN状态分布计算出的最优决策。
```json
{
  "timestamp": "2026-05-31T10:16:05Z",
  "recommended_action": "RE", // 动作: DN(维持), MI(小修), MA(大修), PM(完全更换), RE(限载)
  "expected_cost": 1500.0,
  "urgency_level": "high",
  "reasoning": "Region 5 has 80% probability of moderate to severe damage."
}
```

## 5. 生成报告规范 (SpecRAG Report Schema)
SpecRAG-LLM根据决策和数据生成的结构化报告。
```json
{
  "report_id": "REP-2026-05-31-001",
  "generated_at": "2026-05-31T10:17:00Z",
  "structure_id": "Building_A1",
  "compliance_standards": ["GB 50292-2015", "ISO 5817:2023"],
  "summary": "结构区域5存在中度损伤，裂缝宽度超限，建议立即采取限载措施。",
  "details": {
    "vibration_analysis": "刚度折减预估在52%左右。",
    "vision_analysis": "发现1.2mm宽裂缝，超过规范容许限值。"
  },
  "action_items": [
    "限制重型车辆通行",
    "安排现场人工复核检修"
  ]
}
```

---
所有模块间通信建议采用轻量级的HTTP REST API或消息队列（如MQTT/Kafka），确保数据流向DBN的实时性。
