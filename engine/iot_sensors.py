"""M6: Full-Lifecycle Digital Twin IoT Sensor Network & Engineering Telemetry Generator.

Places 12 domain-grounded sensors at exact structural, MEP, and architectural coordinates:
  - Structural Health Monitoring (SHM): column strain gauge, roof wind-vibration accelerometer,
    raft settlement hydrostatic level, basement retaining wall crack/piezometer.
  - MEP & Electrical Safety (MEP-IoT): substation busbar IR thermal sensor, vertical busway
    current/harmonic monitor, roof fire-sprinkler end-point pressure gauge, HVAC main duct airflow.
  - Green Building & Environment (ENV-IoT): atrium CO2 & thermal comfort sensor, office sub-metering
    smart power meter, podium sky-garden weather station, basement garage CO/smoke detector.

All sensors are exported as real IFC4 `IfcSensor` entities with `Pset_AI_BIM_Engineering` metadata
and drive the interactive Digital Twin Telemetry dashboard + Fault Injection & AI Auto-Response demo.
"""

from __future__ import annotations

import math
from typing import Any

from .geometry_model import AuditFinding, BIMElement, BIMModelData
from .schema import BuildingSpec


def _make_24h_curve(base: float, amp: float, phase: float = 0.0) -> list[float]:
    return [round(base + amp * math.sin((h / 24.0) * 2.0 * math.pi + phase), 2) for h in range(24)]


SENSOR_TYPE_CATALOG: dict[str, dict[str, Any]] = {
    "strain": {
        "label": "振弦式结构应变计",
        "group": "结构健康监测",
        "metric_name": "混凝土压应变",
        "unit": "με",
        "normal_val": 165.0,
        "jitter": 4.2,
        "alarm_limit": 350.0,
        "fault_val": 392.0,
        "limit_desc": "≤ 350 με (GB 50010)",
        "ai_diagnosis": "结构构件实测压应变超限，建议复核局部荷载并启动加密观测。",
    },
    "wind_vib": {
        "label": "风振加速度与倾角仪",
        "group": "结构健康监测",
        "metric_name": "顶点风振加速度",
        "unit": "m/s²",
        "normal_val": 0.085,
        "jitter": 0.008,
        "alarm_limit": 0.25,
        "fault_val": 0.29,
        "limit_desc": "≤ 0.25 m/s² (JGJ 3)",
        "ai_diagnosis": "高层风振加速度超舒适度限值，建议联动屋顶百叶降风阻。",
    },
    "settlement": {
        "label": "静力水准沉降仪",
        "group": "结构健康监测",
        "metric_name": "累计沉降",
        "unit": "mm",
        "normal_val": 6.2,
        "jitter": 0.12,
        "alarm_limit": 15.0,
        "fault_val": 17.2,
        "limit_desc": "≤ 15.0 mm (差异沉降红线)",
        "ai_diagnosis": "基础差异沉降速率加快，建议联动周边水位井排查扰动。",
    },
    "crack": {
        "label": "裂缝渗压监测仪",
        "group": "结构健康监测",
        "metric_name": "微裂缝宽度",
        "unit": "mm",
        "normal_val": 0.06,
        "jitter": 0.005,
        "alarm_limit": 0.20,
        "fault_val": 0.25,
        "limit_desc": "≤ 0.20 mm (P8 抗渗限值)",
        "ai_diagnosis": "外墙微裂缝扩展超抗渗控制线，建议触发注浆预警工单。",
    },
    "thermal": {
        "label": "电气母排无线测温节点",
        "group": "机电安全孪生",
        "metric_name": "母排接头温度",
        "unit": "°C",
        "normal_val": 47.5,
        "jitter": 1.2,
        "alarm_limit": 85.0,
        "fault_val": 93.2,
        "limit_desc": "≤ 85.0 °C (GB 51348)",
        "ai_diagnosis": "配电母排接头过热超红线，建议启动备自投切荷并派发抢修工单。",
    },
    "fire_pressure": {
        "label": "消防喷淋末端水压表",
        "group": "机电安全孪生",
        "metric_name": "末端静水压",
        "unit": "MPa",
        "normal_val": 0.165,
        "jitter": 0.004,
        "alarm_limit": 0.10,
        "fault_val": 0.068,
        "low_is_bad": True,
        "limit_desc": "≥ 0.10 MPa (GB 50084)",
        "ai_diagnosis": "消防喷淋静水压低于规范强条 0.10 MPa，已联动稳压泵启泵补压。",
    },
    "co2_env": {
        "label": "CO₂与温湿度环境传感器",
        "group": "绿色低碳运维",
        "metric_name": "空间 CO₂ 浓度",
        "unit": "ppm",
        "normal_val": 620.0,
        "jitter": 16.0,
        "alarm_limit": 1000.0,
        "fault_val": 1260.0,
        "limit_desc": "≤ 1000 ppm (绿建标准)",
        "ai_diagnosis": "区域 CO₂ 浓度偏高，建议联动新风机组提升换气频率。",
    },
    "energy_meter": {
        "label": "分项能耗智能电表",
        "group": "绿色低碳运维",
        "metric_name": "实时功率密度",
        "unit": "W/m²",
        "normal_val": 24.0,
        "jitter": 1.1,
        "alarm_limit": 42.0,
        "fault_val": 48.5,
        "limit_desc": "≤ 42.0 W/m² (绿建三星)",
        "ai_diagnosis": "楼层功率密度超限，建议自动削减非核心区域照明空调负荷。",
    },
}


def create_custom_sensor_record(
    sensor_id: str,
    sensor_type: str,
    name: str,
    storey: str,
    xyz: tuple[float, float, float],
    protocol: str = "SIMULATION",
    endpoint: str = "sim://local-twin-bus",
    alarm_limit: float | None = None,
    source: str = "MANUAL",
    host_elem_id: str = "",
) -> dict[str, Any]:
    tpl = SENSOR_TYPE_CATALOG.get(sensor_type, SENSOR_TYPE_CATALOG["strain"])
    sx, sy, sz = (round(float(xyz[0]), 2), round(float(xyz[1]), 2), round(float(xyz[2]), 2))
    lim = float(alarm_limit) if alarm_limit is not None else float(tpl["alarm_limit"])
    low_bad = bool(tpl.get("low_is_bad", False))
    lim_desc = f"{'≥' if low_bad else '≤'} {lim} {tpl['unit']} ({'自定义' if alarm_limit is not None else '国标默认'})"
    return {
        "id": sensor_id,
        "name": name or f"{storey}{tpl['label']}",
        "sensor_type": sensor_type,
        "group": tpl["group"],
        "storey": storey or "L1",
        "xyz": [sx, sy, sz],
        "three_xyz": [sx, sz, -sy],
        "metric_name": tpl["metric_name"],
        "unit": tpl["unit"],
        "normal_val": tpl["normal_val"],
        "jitter": tpl["jitter"],
        "warn_limit": round(lim * (1.1 if low_bad else 0.85), 3),
        "alarm_limit": lim,
        "fault_val": tpl["fault_val"],
        "low_is_bad": low_bad,
        "limit_desc": lim_desc,
        "curve24h": _make_24h_curve(tpl["normal_val"], max(tpl["jitter"] * 2.5, 0.01), 0.6),
        "ai_diagnosis": tpl["ai_diagnosis"],
        "protocol": protocol,
        "endpoint": endpoint or "sim://local-twin-bus",
        "source": source,
        "host_elem_id": host_elem_id,
        "status": "NORMAL",
    }


def generate_iot_sensor_network(
    spec: BuildingSpec,
    model: BIMModelData,
    custom_sensors: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Populate 12 default + any manual/AI custom IfcSensor elements and return rich digital twin telemetry metadata."""
    g = spec.grid
    lv = spec.levels
    cx0, cy0, cx1, cy1 = model.get_core_bounds()
    sx0, sy0, sx1, sy1 = model.get_elec_shaft_bounds()
    pw, pd = spec.podium_width_x, spec.podium_depth_y
    top_z = spec.total_above_ground_height

    basement_storeys = [s for s in model.storeys if s.zone == "Basement"]
    sub_storey = basement_storeys[-1] if basement_storeys else model.storeys[0]
    lowest_storey = model.storeys[0]
    mid_tower_idx = min(len(model.storeys) - 2, lv.basement_floors + lv.podium_floors + max(1, lv.tower_floors // 2))
    mid_tower = model.storeys[mid_tower_idx]
    top_tower = [s for s in model.storeys if s.zone == "Tower"][-1]
    podium_top = [s for s in model.storeys if s.zone == "Podium"][-1]

    # Exact engineering sensor definitions
    sensor_defs: list[dict[str, Any]] = [
        # ---- Structural Health Monitoring (SHM) ----
        {
            "id": "IOT-SHM-01",
            "name": "L1核心框柱振弦应变计",
            "group": "结构健康监测",
            "storey": "L1",
            "xyz": (round(g.bay_x + 0.52, 2), round(g.bay_y, 2), round(lv.podium_height * 0.55, 2)),
            "metric_name": "混凝土压应变",
            "unit": "με",
            "normal_val": 168.4,
            "jitter": 4.5,
            "warn_limit": 300.0,
            "alarm_limit": 350.0,
            "fault_val": 388.6,
            "limit_desc": "≤ 350 με (GB 50010)",
            "curve24h": _make_24h_curve(165.0, 12.0, 0.3),
            "ai_diagnosis": "底层受压核心柱局部应变突增超 350 με，疑似商业大促叠加偏载，建议复核周边荷载并启动激光位移加密观测。",
        },
        {
            "id": "IOT-SHM-02",
            "name": "塔顶核心筒风振加速度与倾角仪",
            "group": "结构健康监测",
            "storey": "RF",
            "xyz": (round(0.5 * (cx0 + cx1), 2), round(0.5 * (cy0 + cy1), 2), round(top_z + 1.2, 2)),
            "metric_name": "顶点风振加速度",
            "unit": "m/s²",
            "normal_val": 0.082,
            "jitter": 0.008,
            "warn_limit": 0.20,
            "alarm_limit": 0.25,
            "fault_val": 0.286,
            "limit_desc": "≤ 0.25 m/s² (JGJ 3 舒适度)",
            "curve24h": _make_24h_curve(0.08, 0.025, 1.1),
            "ai_diagnosis": "强风阵风引发塔楼顶点摆动加速度达 0.286 m/s² 超 JGJ 3 办公舒适度限值，已自动联动屋顶幕墙电动百叶降风阻并通知运维中心。",
        },
        {
            "id": "IOT-SHM-03",
            "name": "B2筏板基础静力水准沉降仪",
            "group": "结构健康监测",
            "storey": lowest_storey.code,
            "xyz": (round(g.bay_x, 2), round(g.bay_y, 2), round(lowest_storey.elevation + 0.35, 2)),
            "metric_name": "基础累计沉降",
            "unit": "mm",
            "normal_val": 6.4,
            "jitter": 0.12,
            "warn_limit": 12.0,
            "alarm_limit": 15.0,
            "fault_val": 16.8,
            "limit_desc": "≤ 15.0 mm (差异沉降红线)",
            "curve24h": _make_24h_curve(6.4, 0.15, 0.0),
            "ai_diagnosis": "西南角筏板基础沉降速率加快，建议联动周边降水井水位监测排查基坑回弹或邻近施工扰动。",
        },
        {
            "id": "IOT-SHM-04",
            "name": "地下挡土外墙裂缝渗压监测仪",
            "group": "结构健康监测",
            "storey": sub_storey.code,
            "xyz": (0.45, round(pd * 0.5, 2), round(sub_storey.elevation + 1.8, 2)),
            "metric_name": "微裂缝宽度",
            "unit": "mm",
            "normal_val": 0.06,
            "jitter": 0.005,
            "warn_limit": 0.18,
            "alarm_limit": 0.20,
            "fault_val": 0.24,
            "limit_desc": "≤ 0.20 mm (P8 抗渗限值)",
            "curve24h": _make_24h_curve(0.06, 0.008, 0.5),
            "ai_diagnosis": "西侧地下室外墙微裂缝扩展至 0.24 mm 超过 P8 防水控制线，已自动生成高压注浆修补预警工单。",
        },
        # ---- Electrical & Fire & HVAC MEP-IoT ----
        {
            "id": "IOT-ELC-01",
            "name": "变配电所10kV母排无线测温节点",
            "group": "机电安全孪生",
            "storey": sub_storey.code,
            "xyz": (round(max(2.5, cx0 - 4.8), 2), round(max(2.5, cy0 - 2.9), 2), round(sub_storey.elevation + 2.35, 2)),
            "metric_name": "高压母排接头温度",
            "unit": "°C",
            "normal_val": 48.6,
            "jitter": 1.1,
            "warn_limit": 70.0,
            "alarm_limit": 85.0,
            "fault_val": 92.4,
            "limit_desc": "≤ 85.0 °C (GB 51348)",
            "curve24h": _make_24h_curve(49.0, 5.5, -1.0),
            "ai_diagnosis": "B1 变配电所 2# 高压柜母排接头温度飙升至 92.4°C（超红线 85°C），疑似螺栓松动接触电阻过大！已自动触发备自投负荷切改建议并派发电气抢修工单。",
        },
        {
            "id": "IOT-ELC-02",
            "name": "核心筒1600A强电母线槽电流监测",
            "group": "机电安全孪生",
            "storey": "L1",
            "xyz": (round(sx0 + 0.5, 2), round(sy0 + 0.45, 2), 2.6),
            "metric_name": "主干母线负载率",
            "unit": "%",
            "normal_val": 61.5,
            "jitter": 2.2,
            "warn_limit": 80.0,
            "alarm_limit": 90.0,
            "fault_val": 94.2,
            "limit_desc": "≤ 90.0 % (过载预警)",
            "curve24h": _make_24h_curve(58.0, 18.0, -1.6),
            "ai_diagnosis": "高峰时段主干母线槽负载率达 94.2%，已联动楼宇 BA 系统削减非核心照明与广告大屏负荷 15%。",
        },
        {
            "id": "IOT-FIRE-01",
            "name": "顶层消防喷淋干管末端水压表",
            "group": "机电安全孪生",
            "storey": top_tower.code,
            "xyz": (round(cx1 + 1.8, 2), round(cy1 + 1.8, 2), round(top_tower.elevation + top_tower.height - 1.1, 2)),
            "metric_name": "最不利点喷淋水压",
            "unit": "MPa",
            "normal_val": 0.165,
            "jitter": 0.004,
            "warn_limit": 0.11,
            "alarm_limit": 0.10,
            "fault_val": 0.068,
            "low_is_bad": True,
            "limit_desc": "≥ 0.10 MPa (GB 50084)",
            "curve24h": _make_24h_curve(0.165, 0.006, 0.2),
            "ai_diagnosis": "塔楼最不利点消防喷淋静水压跌至 0.068 MPa（低于规范强条 0.10 MPa）！已联动屋顶稳压泵组启泵补压并排查主立管阀门状态。",
        },
        {
            "id": "IOT-HVAC-01",
            "name": f"{mid_tower.code}办公层暖通主风管风速压差计",
            "group": "机电安全孪生",
            "storey": mid_tower.code,
            "xyz": (round(cx0 - 1.8, 2), round(cy0 - 1.8, 2), round(mid_tower.elevation + mid_tower.height - 1.0, 2)),
            "metric_name": "主风道送风风速",
            "unit": "m/s",
            "normal_val": 6.8,
            "jitter": 0.25,
            "warn_limit": 9.5,
            "alarm_limit": 11.0,
            "fault_val": 11.8,
            "limit_desc": "≤ 11.0 m/s (噪声控制)",
            "curve24h": _make_24h_curve(6.5, 1.4, -1.4),
            "ai_diagnosis": "主风道静压偏高引发风速超 11 m/s 噪声预警，AI 节能模型建议将变频空调箱频率由 48 Hz 下调至 41 Hz，预计日节电 12%。",
        },
        # ---- Green Building, Comfort & Energy (ENV-IoT) ----
        {
            "id": "IOT-ENV-01",
            "name": "商业通高中庭CO₂与热舒适传感器",
            "group": "绿色低碳运维",
            "storey": "L2",
            "xyz": (round(pw * 0.5, 2), round(pd * 0.5, 2), round(lv.podium_height + 2.2, 2)),
            "metric_name": "中庭 CO₂ 浓度",
            "unit": "ppm",
            "normal_val": 642.0,
            "jitter": 18.0,
            "warn_limit": 900.0,
            "alarm_limit": 1000.0,
            "fault_val": 1245.0,
            "limit_desc": "≤ 1000 ppm (室内空气标准)",
            "curve24h": _make_24h_curve(620.0, 160.0, -1.8),
            "ai_diagnosis": "商业中庭客流高峰导致 CO₂ 升至 1245 ppm，已自动联动中庭排烟天窗开启自然通风并加大新风比至 45%。",
        },
        {
            "id": "IOT-ENV-02",
            "name": f"{mid_tower.code}甲级办公分项能耗智能电表",
            "group": "绿色低碳运维",
            "storey": mid_tower.code,
            "xyz": (round(sx0 + 0.8, 2), round(cy0 - 0.7, 2), round(mid_tower.elevation + 2.6, 2)),
            "metric_name": "楼层实时功率密度",
            "unit": "W/m²",
            "normal_val": 24.5,
            "jitter": 1.2,
            "warn_limit": 35.0,
            "alarm_limit": 42.0,
            "fault_val": 46.8,
            "limit_desc": "≤ 42.0 W/m² (绿建三星)",
            "curve24h": _make_24h_curve(22.0, 11.0, -1.7),
            "ai_diagnosis": "标准层单位能耗偏高，AI 能耗分析识别东区会议室无人未关空调照明，已推送自动群控策略。",
        },
        {
            "id": "IOT-ENV-03",
            "name": "裙房空中花园微气象站(风速/光照)",
            "group": "绿色低碳运维",
            "storey": podium_top.code,
            "xyz": (round(pw - 3.5, 2), 3.5, round(podium_top.elevation + podium_top.height + 1.6, 2)),
            "metric_name": "露台瞬时风速",
            "unit": "m/s",
            "normal_val": 4.2,
            "jitter": 0.45,
            "warn_limit": 10.8,
            "alarm_limit": 13.9,
            "fault_val": 16.4,
            "limit_desc": "≤ 13.9 m/s (7级大风闭园)",
            "curve24h": _make_24h_curve(4.5, 1.8, -0.5),
            "ai_diagnosis": "空中花园瞬时阵风 16.4 m/s 达 7 级大风标准，建议关闭室外露台通道并收起遮阳设施。",
        },
        {
            "id": "IOT-ENV-04",
            "name": "地下车库CO浓度与排风联动探头",
            "group": "绿色低碳运维",
            "storey": sub_storey.code,
            "xyz": (round(pw * 0.72, 2), round(pd * 0.28, 2), round(sub_storey.elevation + 2.6, 2)),
            "metric_name": "车库 CO 浓度",
            "unit": "ppm",
            "normal_val": 11.4,
            "jitter": 0.9,
            "warn_limit": 24.0,
            "alarm_limit": 30.0,
            "fault_val": 36.5,
            "limit_desc": "≤ 30.0 ppm (车库通风规范)",
            "curve24h": _make_24h_curve(12.0, 6.5, -1.5),
            "ai_diagnosis": "晚高峰出库车流导致 B1 东区 CO 浓度升至 36.5 ppm，已自动联动诱导风机与排风机高速启停。",
        },
    ]

    sensors_payload: list[dict[str, Any]] = []
    for sd in sensor_defs:
        sx, sy, sz = sd["xyz"]
        # Add real IFC4 IfcSensor element into BIMModelData
        model.elements.append(
            BIMElement(
                elem_id=sd["id"],
                name=sd["name"],
                ifc_class="IfcSensor",
                discipline="IoTSensor",
                category="iot_sensor",
                storey_code=sd["storey"],
                x0=round(sx - 0.35, 3),
                y0=round(sy - 0.35, 3),
                z0=round(sz - 0.35, 3),
                dx=0.70,
                dy=0.70,
                dz=0.70,
                shape="cylinder_z",
                material="IoT_Sensor_Node",
                color_hex="#10b981",
                properties={
                    "SensorGroup": sd["group"],
                    "Metric": sd["metric_name"],
                    "Unit": sd["unit"],
                    "NormalBaseline": sd["normal_val"],
                    "Threshold": sd["limit_desc"],
                },
            )
        )
        sensors_payload.append({
            **sd,
            "three_xyz": [sx, sz, -sy],
            "protocol": sd.get("protocol", "SIMULATION"),
            "endpoint": sd.get("endpoint", f"mqtt://twin-gateway:1883/site/{sd['id']}"),
            "source": sd.get("source", "PRESET"),
            "status": "NORMAL",
        })

    # Merge any user-manual or AI-assistant added custom sensors into both IFC4 and telemetry payload
    if custom_sensors:
        for cs in custom_sensors:
            sx, sy, sz = cs["xyz"]
            model.elements.append(
                BIMElement(
                    elem_id=cs["id"],
                    name=cs["name"],
                    ifc_class="IfcSensor",
                    discipline="IoTSensor",
                    category="iot_sensor",
                    storey_code=cs.get("storey", "L1"),
                    x0=round(sx - 0.35, 3),
                    y0=round(sy - 0.35, 3),
                    z0=round(sz - 0.35, 3),
                    dx=0.70,
                    dy=0.70,
                    dz=0.70,
                    shape="cylinder_z",
                    material="IoT_Sensor_Node",
                    color_hex="#38bdf8" if cs.get("source") == "MANUAL" else "#a855f7",
                    properties={
                        "SensorGroup": cs.get("group", "自定义监测"),
                        "Metric": cs.get("metric_name", ""),
                        "Unit": cs.get("unit", ""),
                        "Protocol": cs.get("protocol", "SIMULATION"),
                        "Endpoint": cs.get("endpoint", ""),
                        "SourceWorkflow": cs.get("source", "MANUAL"),
                        "Threshold": cs.get("limit_desc", ""),
                    },
                )
            )
            sensors_payload.append({**cs, "three_xyz": [sx, sz, -sy], "status": "NORMAL"})

    model.metadata["iot_sensors"] = sensors_payload
    model.findings.append(
        AuditFinding(
            code="IOT-DT-01",
            discipline="IoTSensor",
            severity="PASS",
            title="全生命周期数字孪生 IoT 传感器网络布设",
            metric=f"已自动布设 {len(sensors_payload)} 个跨专业智能测点（结构4 / 机电4 / 绿建运维4）",
            standard_ref="GB 50982 建筑结构监测技术规范 / 智慧建筑数字孪生标准",
            detail="全部测点以标准 IfcSensor 实体写入 IFC4 模型并挂接三维空间坐标与阈值预警规则，支持实时遥测与异常工单闭环。",
            recommendation="可在右侧【IoT孪生】面板实时查看监测波形，或点击【模拟异常告警】演练 AI 根因诊断与一键联动处置。",
        )
    )
    return sensors_payload
