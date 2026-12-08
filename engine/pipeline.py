"""End-to-end AI-BIM Commercial Plaza & Office V2 Flagship Generation Pipeline."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .bim_ifc_builder import build_architecture_and_structure, export_to_ifc4
from .construction_site import generate_construction_site_and_video_twin, write_technical_bid_brief
from .cost_estimator import compute_cost_and_boq, export_cost_excel
from .format_converter import export_all_formats
from .geometry_model import BIMElement, BIMModelData
from .iot_sensors import generate_iot_sensor_network
from .mep_routing import generate_full_mep_system
from .rebar_detailing import generate_22g101_rebar_joint
from .schedule_4d import assign_4d_schedule_and_5d_curves
from .schema import BuildingSpec

STUDIO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PRICE_CONFIG = STUDIO_ROOT / "configs" / "unit_prices_cn.json"
DEFAULT_THREE_JS = STUDIO_ROOT / "assets" / "three.min.js"


def _decompose_slab_with_voids(e: BIMElement) -> list[tuple[float, float, float, float, float, float]]:
    if not e.voids:
        return [(e.x0, e.y0, e.z0, e.dx, e.dy, e.dz)]
    v = e.voids[0]
    vx0, vy0 = max(e.x0, v.x0), max(e.y0, v.y0)
    vx1, vy1 = min(e.x1, v.x1), min(e.y1, v.y1)
    if vx1 <= vx0 or vy1 <= vy0:
        return [(e.x0, e.y0, e.z0, e.dx, e.dy, e.dz)]
    strips = []
    if vy0 > e.y0 + 1e-3:
        strips.append((e.x0, e.y0, e.z0, e.dx, vy0 - e.y0, e.dz))
    if e.y1 > vy1 + 1e-3:
        strips.append((e.x0, vy1, e.z0, e.dx, e.y1 - vy1, e.dz))
    if vx0 > e.x0 + 1e-3:
        strips.append((e.x0, vy0, e.z0, vx0 - e.x0, vy1 - vy0, e.dz))
    if e.x1 > vx1 + 1e-3:
        strips.append((vx1, vy0, e.z0, e.x1 - vx1, vy1 - vy0, e.dz))
    return strips


def build_scene_payload(
    model: BIMModelData,
    cost_summary: dict[str, Any],
    pareto_schemes: list[dict[str, Any]] | None = None,
    healing_log: list[dict[str, Any]] | None = None,
    artifacts: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Serialize unified 3D scene, 4D/5D schedule, 22G101 rebar joint, clashes, audits & Pareto data for WebGL."""
    boxes: list[dict[str, Any]] = []
    for e in model.elements:
        for bx0, by0, bz0, dx, dy, dz in _decompose_slab_with_voids(e):
            boxes.append(
                {
                    "id": e.elem_id,
                    "n": e.name,
                    "c": e.ifc_class,
                    "d": e.discipline,
                    "cat": e.category,
                    "sh": e.shape,
                    "s": e.storey_code,
                    "m": e.material,
                    "v": round(e.volume, 4),
                    "col": e.color_hex,
                    "op": e.opacity,
                    "sw": e.start_week,
                    "ew": e.end_week,
                    "p": [round(bx0 + dx / 2.0, 3), round(bz0 + dz / 2.0, 3), round(-(by0 + dy / 2.0), 3)],
                    "sz": [round(dx, 3), round(dz, 3), round(dy, 3)],
                    "ztop": round(bz0 + dz, 3),
                    "props": e.properties,
                }
            )

    clashes_data = [
        {"id": c.clash_id, "s": c.storey_code, "a": c.elem_a_name, "b": c.elem_b_name, "mm": c.overlap_mm, "p": [c.x, c.z, -c.y], "desc": c.description}
        for c in model.clashes
    ]
    findings_data = [
        {"code": f.code, "disc": f.discipline, "sev": f.severity, "title": f.title, "metric": f.metric, "ref": f.standard_ref, "rec": f.recommendation}
        for f in model.findings
    ]
    storeys_data = [
        {"code": s.code, "name": s.name, "zone": s.zone, "z": s.elevation, "h": s.height, "gfa": s.net_gfa}
        for s in model.storeys
    ]

    spec_dict = model.metadata.get("spec", {})
    grid_d = spec_dict.get("grid", {"bay_x": 8.4, "bay_y": 8.4, "podium_bays_x": 7, "podium_bays_y": 6})
    podium_w = grid_d.get("podium_bays_x", 7) * grid_d.get("bay_x", 8.4)
    podium_d = grid_d.get("podium_bays_y", 6) * grid_d.get("bay_y", 8.4)
    max_z = max((s.elevation + s.height for s in model.storeys), default=40.0)
    min_z = min((s.elevation for s in model.storeys), default=0.0) - 2.0

    rj = model.metadata.get("rebar_joint")
    if rj:
        fx, fy, fz = rj["focus_xyz"]
        rj_payload = {**rj, "focus_three": [fx, fz, -fy]}
    else:
        rj_payload = None

    sched = model.metadata.get("schedule_4d")
    if sched and "crane" in sched:
        cr = sched["crane"]
        sched_payload = {**sched, "crane_three": {**cr, "tx": cr["x"], "tz": -cr["y"]}}
    else:
        sched_payload = sched

    return {
        "title": model.project_title,
        "projectName": model.project_name,
        "spec": spec_dict,
        "bounds": {"w": podium_w, "d": podium_d, "minZ": min_z, "maxZ": max_z, "atrium": model.metadata.get("atrium_bounds")},
        "storeys": storeys_data,
        "boxes": boxes,
        "clashes": clashes_data,
        "findings": findings_data,
        "rebarJoint": rj_payload,
        "schedule4D": sched_payload,
        "iotSensors": model.metadata.get("iot_sensors", []),
        "constructionSite": model.metadata.get("construction_site"),
        "pareto": pareto_schemes or [],
        "healingLog": healing_log or [],
        "artifacts": artifacts or {},
        "kpi": {
            "gfa": cost_summary["gfa"]["total_m2"],
            "costWan": cost_summary["cost"]["total_wan_cny"],
            "costPerM2": cost_summary["cost"]["cost_per_m2_cny"],
            "carbonT": cost_summary["carbon"]["total_tCO2e"],
            "carbonPerM2": cost_summary["carbon"]["intensity_kgCO2_per_m2"],
            "concreteM3": cost_summary["quantities"]["concrete_total_m3"],
            "rebarTon": cost_summary["quantities"]["rebar_total_ton"],
            "trayM": round(cost_summary["quantities"]["strong_tray_m"] + cost_summary["quantities"]["weak_tray_m"], 1),
            "hvacM": cost_summary["quantities"].get("hvac_duct_m", 0.0),
            "fireM": cost_summary["quantities"].get("fire_pipe_m", 0.0),
            "rerouteCount": cost_summary["quantities"].get("mep_reroute_count", 0),
            "elemCount": sum(1 for e in model.elements if e.discipline != "SiteContext"),
            "clashCount": len(model.clashes),
            "passCount": sum(1 for f in model.findings if f.severity == "PASS"),
            "failCount": sum(1 for f in model.findings if f.severity == "FAIL"),
        },
    }


def write_audit_report(
    spec: BuildingSpec,
    model: BIMModelData,
    cost_summary: dict[str, Any],
    output_md_path: Path,
    ifc_path: Path,
    healing_log: list[dict[str, Any]] | None = None,
) -> Path:
    """Write comprehensive Markdown audit report covering Structure, MEP Auto-Reroute, 22G101 Rebar, 4D & Cost."""
    lines = [
        f"# {spec.project_title} — AI 全专业 BIM 审计、管综翻弯、22G101配筋与造价报告",
        "",
        "## 一、核心经济技术指标",
        "",
        "| 指标项 | 数值 | 说明 |",
        "| :--- | ---: | :--- |",
        f"| 柱网模数 (X × Y) | `{spec.grid.bay_x}m × {spec.grid.bay_y}m` | 裙房 {spec.grid.podium_bays_x}×{spec.grid.podium_bays_y} 跨，塔楼 {spec.grid.tower_bays_x}×{spec.grid.tower_bays_y} 跨 |",
        f"| 竖向层数与总高 | `地下{spec.levels.basement_floors}F + 裙房{spec.levels.podium_floors}F + 办公{spec.levels.tower_floors}F` | 地上建筑总高 **{spec.total_above_ground_height:.1f} m** |",
        f"| 总建筑面积 (GFA) | **{cost_summary['gfa']['total_m2']:,.2f} m²** | 地下 {cost_summary['gfa']['basement_m2']:,.1f} / 商业 {cost_summary['gfa']['podium_m2']:,.1f} / 办公 {cost_summary['gfa']['tower_m2']:,.1f} m² |",
        f"| 真 IFC4 工程构件总数 | **{sum(1 for e in model.elements if e.discipline != 'SiteContext'):,} 个** | 含建筑/结构/强弱电/暖通/消防/22G101钢筋 (`{ifc_path.name}`) |",
        f"| 混凝土 / 钢筋总量 | **{cost_summary['quantities']['concrete_total_m3']:,.1f} m³ / {cost_summary['quantities']['rebar_total_ton']:,.1f} t** | 单方含钢量 **{cost_summary['quantities']['rebar_kg_per_m2']} kg/m²** |",
        f"| 三专业管综实测长度 | 桥架 **{cost_summary['quantities']['strong_tray_m'] + cost_summary['quantities']['weak_tray_m']:,.1f}m** / 风管 **{cost_summary['quantities']['hvac_duct_m']:,.1f}m** / 消防 **{cost_summary['quantities']['fire_pipe_m']:,.1f}m** | AI 自动翻弯 **{cost_summary['quantities']['mep_reroute_count']} 处**，硬碰撞 **{len(model.clashes)} 处** |",
        f"| 估算建安总造价 | **{cost_summary['cost']['total_wan_cny']:,.2f} 万元** | 单方造价 **{cost_summary['cost']['cost_per_m2_cny']:,.2f} 元/m²** |",
        f"| 隐含碳排放估算 | **{cost_summary['carbon']['total_tCO2e']:,.2f} tCO₂e** | 碳排放强度 **{cost_summary['carbon']['intensity_kgCO2_per_m2']} kgCO₂/m²** |",
        "",
        "## 二、规范预验算与三专业管综碰撞体检",
        "",
        "| 编号 | 专业 | 结果 | 审查项 | 实测指标 | 依据与建议 |",
        "| :--- | :---: | :---: | :--- | :--- | :--- |",
    ]
    for f in model.findings:
        lines.append(f"| `{f.code}` | {f.discipline} | **{f.severity}** | {f.title} | {f.metric} | {f.standard_ref}；{f.recommendation} |")

    if healing_log:
        lines.extend(["", "## 三、AI 规范自愈闭环优化记录", ""])
        for item in healing_log:
            lines.append(f"- **`{item['rule']}`**：{item['action']}（原因：{item['reason']}）")

    rj = model.metadata.get("rebar_joint")
    if rj:
        lines.extend([
            "",
            "## 四、22G101-1 梁柱核心节点三维钢筋平法标注与精准算量",
            "",
            f"- **柱平法标注**：`{rj['kz_callout']}`",
            f"- **梁平法标注**：`{rj['kl_callout']}`",
            f"- **节点三维实体钢筋总计**：`{rj['total_bars_3d']}` 根，精准下料总重 **{rj['total_joint_steel_kg']} kg**。",
        ])

    iot = model.metadata.get("iot_sensors", [])
    if iot:
        lines.extend([
            "",
            "## 五、全生命周期数字孪生 IoT 传感器监测网络（已写入 IFC4 `IfcSensor`）",
            "",
            "| 测点编号 | 分组 | 楼层 | 传感器名称 | 监测指标 | 基准值 | 报警阈值 |",
            "| :--- | :---: | :---: | :--- | :--- | ---: | :--- |",
        ])
        for s in iot:
            lines.append(f"| `{s['id']}` | {s['group']} | {s['storey']} | {s['name']} | {s['metric_name']} | {s['normal_val']} {s['unit']} | {s['limit_desc']} |")

    output_md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_md_path


def run_full_pipeline(
    spec: BuildingSpec,
    output_dir: str | Path | None = None,
    price_config_path: str | Path = DEFAULT_PRICE_CONFIG,
    pareto_schemes: list[dict[str, Any]] | None = None,
    healing_log: list[dict[str, Any]] | None = None,
    export_html: bool = True,
    custom_sensors: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run full V2 Flagship pipeline and return (compact_summary, scene_payload)."""
    from .walkthrough_builder import build_walkthrough_html

    out_root = Path(output_dir) if output_dir else (STUDIO_ROOT / "outputs" / spec.project_name)
    out_root.mkdir(parents=True, exist_ok=True)

    # 1. Architecture + Structure + Urban Context + Code Pre-Checks
    model = build_architecture_and_structure(spec)

    # 2. Full MEP (Electrical + HVAC + Fire) + AI 3D Auto-Reroute + Clash Audit
    generate_full_mep_system(spec, model)

    # 3. M3: 22G101 3D Beam-Column Rebar Cage
    generate_22g101_rebar_joint(spec, model)

    # 3.5 M6: Digital Twin IoT Sensor Network (12 default + manual/AI custom IfcSensor telemetry nodes)
    generate_iot_sensor_network(spec, model, custom_sensors=custom_sensors)

    # 3.6 V3: Construction Site Layout, Dual Tower Crane Coverage & 3D Video-Twin Cameras
    generate_construction_site_and_video_twin(spec, model)

    # 4. Quantity Takeoff, Cost & Embodied Carbon
    cost_summary = compute_cost_and_boq(spec, model, price_config_path)

    # 5. M4: 4D Construction Schedule & 5D S-Curves
    assign_4d_schedule_and_5d_curves(spec, model, cost_summary)

    # 6. Export Standard IFC4 (with Qto_*BaseQuantities, Pset_*Common, GB 50500 classifications)
    ifc_path = export_to_ifc4(model, out_root / f"{spec.project_name}.ifc")

    # 6.5 Universal Multi-Software Format Suite (Revit pyRevit, GB50500 XML/CSV, ETABS e2k, Abaqus inp, PKPM JSON, AutoCAD 2D DXF, GLB/OBJ, BIMScript DSL)
    fmt_manifest = export_all_formats(model, out_root)

    # 7. Export Formula-Linked Excel BOQ (with Sheet 4 22G101 Rebar Schedule)
    xlsx_path = export_cost_excel(spec, model, cost_summary, out_root / "cost_boq_report.xlsx")

    # 8. Audit Report, Technical Bid Brief & Normalized Spec JSON
    md_path = write_audit_report(spec, model, cost_summary, out_root / "design_audit_report.md", ifc_path, healing_log)
    bid_path = write_technical_bid_brief(spec, model, cost_summary, out_root / "technical_bid_brief.md")
    spec_path = out_root / "building_spec.json"
    spec_path.write_text(spec.model_dump_json(indent=2), encoding="utf-8")

    artifacts = {
        "ifc": str(ifc_path),
        "walkthrough_html": str(out_root / "walkthrough_3d.html"),
        "cost_excel": str(xlsx_path),
        "audit_md": str(md_path),
        "bid_md": str(bid_path),
        "spec_json": str(spec_path),
        "converted_formats": fmt_manifest["formats"],
    }

    scene_payload = build_scene_payload(
        model, cost_summary, pareto_schemes=pareto_schemes, healing_log=healing_log, artifacts=artifacts
    )
    scene_payload["formatHub"] = fmt_manifest["summary"]

    if export_html:
        build_walkthrough_html(
            scene_payload,
            out_root / "walkthrough_3d.html",
            local_three_js_path=DEFAULT_THREE_JS if DEFAULT_THREE_JS.exists() else None,
        )

    compact_summary = {
        "project_name": spec.project_name,
        "project_title": spec.project_title,
        "above_ground_height_m": spec.total_above_ground_height,
        "element_count": scene_payload["kpi"]["elemCount"],
        "clash_count": len(model.clashes),
        "mep_reroute_count": model.metadata.get("mep_reroute_count", 0),
        "rebar_joint": model.metadata.get("rebar_joint"),
        "total_schedule_weeks": model.metadata["schedule_4d"]["total_weeks"],
        "findings_summary": {
            "PASS": sum(1 for f in model.findings if f.severity == "PASS"),
            "WARNING": sum(1 for f in model.findings if f.severity == "WARNING"),
            "FAIL": sum(1 for f in model.findings if f.severity == "FAIL"),
        },
        "gfa": cost_summary["gfa"],
        "quantities": cost_summary["quantities"],
        "cost": cost_summary["cost"],
        "carbon": cost_summary["carbon"],
        "healing_log": healing_log or [],
        "artifacts": artifacts,
    }
    (out_root / "run_summary.json").write_text(json.dumps(compact_summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return compact_summary, scene_payload


def compare_two_runs(base_summary: dict[str, Any], new_summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "base_project": base_summary["project_name"],
        "new_project": new_summary["project_name"],
        "delta_height_m": round(new_summary["above_ground_height_m"] - base_summary["above_ground_height_m"], 2),
        "delta_gfa_m2": round(new_summary["gfa"]["total_m2"] - base_summary["gfa"]["total_m2"], 2),
        "delta_concrete_m3": round(new_summary["quantities"]["concrete_total_m3"] - base_summary["quantities"]["concrete_total_m3"], 2),
        "delta_rebar_ton": round(new_summary["quantities"]["rebar_total_ton"] - base_summary["quantities"]["rebar_total_ton"], 2),
        "delta_cost_wan_cny": round(new_summary["cost"]["total_wan_cny"] - base_summary["cost"]["total_wan_cny"], 2),
        "delta_cost_per_m2_cny": round(new_summary["cost"]["cost_per_m2_cny"] - base_summary["cost"]["cost_per_m2_cny"], 2),
        "delta_carbon_tCO2e": round(new_summary["carbon"]["total_tCO2e"] - base_summary["carbon"]["total_tCO2e"], 2),
        "delta_clashes": new_summary["clash_count"] - base_summary["clash_count"],
    }


def main() -> None:
    cfg_arg = sys.argv[1] if len(sys.argv) > 1 else str(STUDIO_ROOT / "configs" / "commercial_plaza_office_default.json")
    raw = json.loads(Path(cfg_arg).read_text(encoding="utf-8"))
    spec = BuildingSpec.model_validate(raw)
    summary, _ = run_full_pipeline(spec)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
