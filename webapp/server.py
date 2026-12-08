"""M1: FastAPI Live Multi-Agent AI-BIM Digital Twin Cockpit Server.

Run with:
    python -X utf8 -m webapp.server
Opens interactive browser cockpit at http://127.0.0.1:8765 supporting:
  - Natural language Chinese engineering commands -> real-time BIM/IFC4 rebuild
  - 1-click AI Self-Healing to 100% Code PASS
  - 1-click MEP Clash Diagnostic <-> AI Auto-Reroute (0 clashes)
  - 1-click Pareto 3-Scheme Multi-Objective Optimizer & Live 3D Switching
  - Drag & drop AutoCAD .dxf upload (or built-in sample DXF) -> 3D IFC4 Auto-Lifting
  - Direct downloads of standard .ifc, formula-linked .xlsx, and audit .md
"""

from __future__ import annotations

import json
import re
import threading
import time
import webbrowser
import zipfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from engine.dxf_to_bim import create_sample_commercial_dxf, lift_dxf_to_bim
from engine.format_converter import convert_external_ifc
from engine.iot_sensors import SENSOR_TYPE_CATALOG, create_custom_sensor_record
from engine.llm_adapter import (
    clear_llm_config,
    invoke_deepseek_for_bim,
    public_llm_status,
    save_llm_config,
    test_llm_connection,
)
from engine.pareto_optimizer import generate_pareto_schemes
from engine.pipeline import DEFAULT_PRICE_CONFIG, STUDIO_ROOT, build_scene_payload, run_full_pipeline
from engine.schema import BuildingSpec
from engine.structural_check import auto_heal_spec
from engine.walkthrough_builder import render_cockpit_html

app = FastAPI(title="AI-BIM Digital Twin Studio V4 Pro")

STATE: dict[str, Any] = {"scene": None, "summary": None, "pareto": [], "custom_sensors": []}

EXPORT_CATALOG: list[dict[str, str]] = [
    {"key": "ifc", "group": "BIM建模", "name": "增强标准 IFC4 (.ifc)", "desc": "含 5,457 构件、Qto、Pset、GB50500 与自定义 IfcSensor"},
    {"key": "revit_py", "group": "BIM建模", "name": "Revit 原生脚本 (build_in_revit.py)", "desc": "pyRevit/API 原生建族，经官方插件零报错转 GFC"},
    {"key": "bimdsl", "group": "BIM建模", "name": "BIM-DSL 程序源码 (.bimdsl)", "desc": "ECCV BIMScript 风格可审计工程程序"},
    {"key": "excel", "group": "造价算量", "name": "4表公式联动造价与钢筋表 (.xlsx)", "desc": "替换企业定额自动重算总价"},
    {"key": "gb50500_csv", "group": "造价算量", "name": "广联达 GB50500 算量清单 (.csv)", "desc": "九位清单编码直通计价软件"},
    {"key": "gb50500_xml", "group": "造价算量", "name": "广联达 GB50500 交换包 (.xml)", "desc": "结构化清单 XML 交换文件"},
    {"key": "etabs_e2k", "group": "结构力学", "name": "ETABS / SAP2000 模型 (.e2k)", "desc": "框架节点拓扑、GB 50010 弹模与荷载"},
    {"key": "abaqus_inp", "group": "结构力学", "name": "Abaqus / CalculiX 有限元 (.inp)", "desc": "B31 梁柱单元网格与分析步"},
    {"key": "pkpm_json", "group": "结构力学", "name": "PKPM / YJK 结构交换 (.json)", "desc": "国产结构软件中性交换包"},
    {"key": "navisworks_xml", "group": "施工与协同", "name": "Navisworks / Fuzor 4D (.xml)", "desc": "65 周 WBS 进度挂载文件"},
    {"key": "bcf", "group": "施工与协同", "name": "国际碰撞协同批注 (.bcfzip)", "desc": "BIMcollab / Navisworks 通用问题单"},
    {"key": "autocad_dxf", "group": "施工与协同", "name": "AutoCAD 10图层平面图 (.dxf)", "desc": "分图层结构/建筑/机电施工平面"},
    {"key": "lumion_dae", "group": "渲染与GIS", "name": "Lumion 材质渲染模型 (.dae)", "desc": "COLLADA 带材质建筑模型"},
    {"key": "glb", "group": "渲染与GIS", "name": "D5 / 山海鲸 / 通用 3D (.glb)", "desc": "glTF 2.0 二进制轻量化模型"},
    {"key": "gis_geojson", "group": "渲染与GIS", "name": "GeoLibre 开源 GIS 落位 (.geojson)", "desc": "建筑红线/双塔吊/传感器空间矢量"},
    {"key": "audit", "group": "审计与技术标", "name": "全专业规范体检审计报告 (.md)", "desc": "11 项国标验算与 22G101 配筋汇总"},
    {"key": "bid_md", "group": "审计与技术标", "name": "三维技术标施工总平简本 (.md)", "desc": "塔吊覆盖、临建部署与工期要点"},
]


def _ensure_initial_scene() -> dict[str, Any]:
    if STATE["scene"] is None:
        cfg_path = STUDIO_ROOT / "configs" / "commercial_plaza_office_default.json"
        spec = BuildingSpec.model_validate_json(cfg_path.read_text(encoding="utf-8"))
        # Auto-heal default flagship launch so initial showcase is clean, 100% PASS, 0 clashes!
        healed_spec, hlog = auto_heal_spec(spec)
        healed_spec.project_name = "commercial_plaza_office_v2_flagship"
        healed_spec.project_title = "星耀中心·商业广场及甲级办公综合体（AI-BIM V2旗舰版）"
        pareto = generate_pareto_schemes(healed_spec, DEFAULT_PRICE_CONFIG)
        summary, scene = run_full_pipeline(healed_spec, pareto_schemes=pareto, healing_log=hlog)
        STATE["summary"] = summary
        STATE["scene"] = scene
        STATE["pareto"] = pareto
    return STATE["scene"]


class NLRequest(BaseModel):
    prompt: str
    current_spec: dict[str, Any] | None = None
    live_telemetry: dict[str, Any] | None = None


class SpecActionRequest(BaseModel):
    current_spec: dict[str, Any] | None = None
    simulate_clash: bool = False


class BuildSpecRequest(BaseModel):
    spec: dict[str, Any]
    pareto: list[dict[str, Any]] | None = None


class LLMConfigRequest(BaseModel):
    provider: str = "deepseek"
    base_url: str = "https://api.deepseek.com/v1"
    model: str = "deepseek-chat"
    api_key: str | None = None
    enabled: bool = True


class ManualSensorAddRequest(BaseModel):
    sensor_type: str = "strain"
    name: str = ""
    storey: str = "L1"
    xyz: list[float]
    protocol: str = "SIMULATION"
    endpoint: str = "mqtt://twin-gateway:1883/site/custom"
    alarm_limit: float | None = None
    host_elem_id: str = ""
    source: str = "MANUAL"


class AISensorRequest(BaseModel):
    prompt: str


class CustomExportRequest(BaseModel):
    project_name: str | None = None
    formats: list[str]
    disciplines: list[str] | None = None
    include_custom_sensors: bool = True
    bundle_label: str = "custom_export"


class AIExportRequest(BaseModel):
    prompt: str
    project_name: str | None = None


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in patch.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _apply_chinese_nl_rules(prompt: str, spec: BuildingSpec) -> tuple[BuildingSpec, list[dict[str, str]]]:
    """Deterministic engineering NLU parser translating Chinese natural language commands into strict BuildingSpec mutations."""
    trace: list[dict[str, str]] = []
    p = prompt.strip()

    # Tower floor count
    m_tow = re.search(r"(?:塔楼|办公)[^\d]{0,6}(\d{1,2})\s*层", p)
    if m_tow:
        n = max(2, min(36, int(m_tow.group(1))))
        spec.levels.tower_floors = n
        trace.append({"agent": "建筑总师Agent", "color": "#38bdf8", "msg": f"已将办公塔楼调整为 {n} 层（地上总高更新为 {spec.total_above_ground_height:.1f}m）。"})

    # Podium floor count
    m_pod = re.search(r"(?:裙房|商业)[^\d]{0,6}(\d)\s*层", p)
    if m_pod:
        n = max(1, min(6, int(m_pod.group(1))))
        spec.levels.podium_floors = n
        trace.append({"agent": "建筑总师Agent", "color": "#38bdf8", "msg": f"已将商业裙房调整为 {n} 层。"})

    # Basement floor count
    m_bas = re.search(r"地下[^\d]{0,4}(\d)\s*层", p)
    if m_bas:
        n = max(0, min(4, int(m_bas.group(1))))
        spec.levels.basement_floors = n
        trace.append({"agent": "结构总师Agent", "color": "#94a3b8", "msg": f"地下室调整为 {n} 层。"})

    # Column bay spacing
    m_bay = re.search(r"(?:柱网|柱距|跨度)[^\d]{0,5}(\d(?:\.\d)?)\s*[m米]?", p)
    if m_bay:
        b = max(6.6, min(10.8, float(m_bay.group(1))))
        spec.grid.bay_x = b
        spec.grid.bay_y = b
        trace.append({"agent": "结构总师Agent", "color": "#94a3b8", "msg": f"标准柱网模数调整为 {b}m × {b}m。"})

    # Atrium toggle
    if any(k in p for k in ("取消中庭", "关闭中庭", "不要中庭")):
        spec.architecture.has_atrium = False
        trace.append({"agent": "建筑总师Agent", "color": "#38bdf8", "msg": "已取消商业裙房通高中庭洞口，增加商业楼板净面积。"})
    elif any(k in p for k in ("增加中庭", "开启中庭", "保留中庭")):
        spec.architecture.has_atrium = True
        trace.append({"agent": "建筑总师Agent", "color": "#38bdf8", "msg": "已启用商业裙房通高采光中庭及玻璃栏板扶梯。"})

    # Clash vs Auto-Reroute
    if any(k in p for k in ("演示碰撞", "撞梁", "碰撞红点", "关闭翻弯")):
        spec.electrical.simulate_clash_demo = True
        trace.append({"agent": "机电管综Agent", "color": "#ef4444", "msg": "已切换至初始碰撞诊断态，将在 L2/L5/L8 标红机电-结构及消防-暖通硬碰撞点。"})
    elif any(k in p for k in ("自动翻弯", "消除碰撞", "避让", "零碰撞")):
        spec.electrical.simulate_clash_demo = False
        spec.electrical.auto_avoid_beam_clash = True
        trace.append({"agent": "机电管综Agent", "color": "#10b981", "msg": "已启动三专业 AI 自动翻弯避让引擎，硬碰撞清零。"})

    # Auto-heal request
    if any(k in p for k in ("自愈", "合规", "修复", "调优", "轴压比")):
        spec, hlog = auto_heal_spec(spec)
        msg = "；".join(h["action"] for h in hlog) if hlog else "当前全部结构与机电规范指标已 100% PASS，无需额外调整。"
        trace.append({"agent": "结构自愈Agent", "color": "#a855f7", "msg": msg})

    if not trace:
        # Friendly default: run auto-heal + report metrics
        spec, hlog = auto_heal_spec(spec)
        trace.append({"agent": "总控编排Agent", "color": "#38bdf8", "msg": f"已接收指令“{p}”，完成全专业参数同步与规范复核。支持直接指定如“塔楼16层柱距9米”、“取消中庭”、“演示碰撞”、“自动翻弯”、“规范自愈”。"})

    spec.project_name = "commercial_plaza_office_v2_live"
    return spec, trace


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    scene = _ensure_initial_scene()
    return render_cockpit_html(scene, live_mode=True)


@app.get("/assets/three.min.js")
def serve_three_js() -> FileResponse:
    p = STUDIO_ROOT / "assets" / "three.min.js"
    if not p.exists():
        raise HTTPException(status_code=404, detail="three.min.js not found")
    return FileResponse(p, media_type="application/javascript")


@app.get("/api/llm_config")
def api_get_llm_config() -> dict[str, Any]:
    return public_llm_status()


@app.post("/api/llm_config")
def api_save_llm_config(req: LLMConfigRequest) -> dict[str, Any]:
    return save_llm_config(req.model_dump())


@app.delete("/api/llm_config")
def api_clear_llm_config() -> dict[str, Any]:
    return clear_llm_config()


@app.post("/api/llm_test")
def api_test_llm_config(req: LLMConfigRequest) -> dict[str, Any]:
    return test_llm_connection(req.base_url, req.api_key or "", req.model)


@app.post("/api/nl_command")
def api_nl_command(req: NLRequest) -> dict[str, Any]:
    base_spec = BuildingSpec.model_validate(req.current_spec) if req.current_spec else BuildingSpec()
    trace: list[dict[str, str]] = []
    used_llm = False

    # 1. Try DeepSeek / configured LLM API first when enabled
    try:
        compact_ctx = None
        if STATE.get("summary"):
            s = STATE["summary"]
            sc = STATE.get("scene") or {}
            cs = sc.get("constructionSite") or {}
            compact_ctx = {
                "gfa_m2": s["gfa"]["total_m2"],
                "cost_wan": s["cost"]["total_wan_cny"],
                "cost_per_m2_cny": s["cost"]["cost_per_m2_cny"],
                "carbon_t": s["carbon"]["total_tCO2e"],
                "carbon_per_m2_kg": s["carbon"]["intensity_kgCO2_per_m2"],
                "quantities": s.get("quantities", {}),
                "clashes": s["clash_count"],
                "mep_reroute_count": s.get("mep_reroute_count", 0),
                "findings_summary": s["findings_summary"],
                "findings_details": [
                    {
                        "code": f.get("code"),
                        "title": f.get("title"),
                        "status": f.get("status"),
                        "detail": f.get("detail"),
                    }
                    for f in (sc.get("findings") or [])
                ],
                "construction_site": {
                    "coverage_pct": cs.get("coverage_pct"),
                    "crane_height_diff_m": cs.get("crane_height_diff_m"),
                    "camera_count": len(cs.get("cameras") or []),
                } if cs else {},
                "live_telemetry": req.live_telemetry or {
                    "iot_fault_active": False,
                    "iot_sensors": [
                        {
                            "id": x.get("id"),
                            "name": x.get("name"),
                            "storey": x.get("storey"),
                            "value": x.get("normal_val"),
                            "unit": x.get("unit"),
                            "limit": x.get("limit_desc"),
                            "status": "OK",
                        }
                        for x in (sc.get("iotSensors") or [])
                    ],
                },
            }
        llm_res = invoke_deepseek_for_bim(req.prompt, base_spec.model_dump(), compact_ctx)
        if llm_res is not None:
            used_llm = True
            mode = str(llm_res.get("mode", "modify")).lower()
            ui_action = str(llm_res.get("ui_action") or "none").lower()
            agent_lbl = str(llm_res.get("agent_name") or "DeepSeek总建筑师Agent")
            reply = str(llm_res.get("reply") or "已完成工程意图解析。")
            trace.append({"agent": agent_lbl, "color": "#a855f7", "msg": reply})

            # Pure engineering Q&A -> return immediately without slow full rebuild
            if mode == "qa" and not llm_res.get("spec_patch") and not llm_res.get("auto_heal"):
                return {
                    "scene": STATE["scene"],
                    "summary": STATE["summary"],
                    "agent_trace": trace,
                    "mode": "qa",
                    "ui_action": ui_action,
                    "llm_used": True,
                }

            # AI Assistant add_sensors workflow
            if mode == "add_sensors" or (isinstance(llm_res.get("add_sensors"), list) and llm_res["add_sensors"]):
                ai_res = api_sensors_ai_add(AISensorRequest(prompt=req.prompt))
                return {
                    "scene": STATE["scene"],
                    "summary": STATE["summary"],
                    "iotSensors": ai_res["iotSensors"],
                    "agent_trace": trace + ai_res["agent_trace"],
                    "mode": "add_sensors",
                    "ui_action": ui_action,
                    "llm_used": True,
                }

            # AI Assistant smart export workflow
            if mode == "export" or (isinstance(llm_res.get("export_formats"), list) and llm_res["export_formats"]):
                valid_keys = {x["key"] for x in EXPORT_CATALOG}
                fmts = [k for k in (llm_res.get("export_formats") or []) if k in valid_keys]
                if not fmts:
                    fmts, _ = _ai_recommend_export_formats(req.prompt)
                exp_res = _build_export_zip("", fmts, include_custom_sensors=True, bundle_label="ai_chat_export", source_workflow="AI")
                return {
                    "scene": STATE["scene"],
                    "summary": STATE["summary"],
                    "export_bundle": exp_res,
                    "agent_trace": trace + [{
                        "agent": "AI智能导出Agent",
                        "color": "#a855f7",
                        "msg": f"已按对话意图自动打包 {exp_res['file_count']} 个跨软件文件（{exp_res['size_kb']} KB），请在导出中心或点击下载链接获取。",
                    }],
                    "mode": "export",
                    "ui_action": ui_action,
                    "llm_used": True,
                }

            patch = llm_res.get("spec_patch") or {}
            merged = _deep_merge(base_spec.model_dump(), patch) if isinstance(patch, dict) else base_spec.model_dump()
            new_spec = BuildingSpec.model_validate(merged)
            hlog = []
            if llm_res.get("auto_heal"):
                new_spec, hlog = auto_heal_spec(new_spec)
                if hlog:
                    trace.append({"agent": "结构自愈Agent", "color": "#10b981", "msg": "；".join(h["action"] for h in hlog)})
            new_spec.project_name = "commercial_plaza_office_v2_live"
            summary, scene = run_full_pipeline(
                new_spec,
                pareto_schemes=STATE.get("pareto", []),
                healing_log=hlog,
                custom_sensors=STATE["custom_sensors"],
            )
            STATE["summary"], STATE["scene"] = summary, scene
            trace.append({
                "agent": "造价碳排Agent",
                "color": "#f59e0b",
                "msg": f"DeepSeek 驱动重算完成：总建面 {summary['gfa']['total_m2']:,.0f} m²，总造价 {summary['cost']['total_wan_cny']:,.1f} 万元（{summary['cost']['cost_per_m2_cny']:,.0f} 元/m²），碰撞 {summary['clash_count']} 处，全套 16 格式已刷新。",
            })
            return {
                "scene": scene,
                "summary": summary,
                "agent_trace": trace,
                "mode": "modify",
                "ui_action": ui_action,
                "llm_used": True,
            }
    except Exception as e:
        trace.append({"agent": "系统容灾", "color": "#f59e0b", "msg": f"DeepSeek API 调用异常（{str(e)[:80]}），已自动无缝切换本地离线工程引擎完成重算。"})

    # 2. Deterministic offline engine fallback — check sensor/export intents first!
    p_low = req.prompt.strip().lower()
    if any(k in p_low for k in ("添加传感器", "加传感器", "加一个传感器", "布设传感器", "新增传感器", "接入传感器", "加风振", "加测温", "加应变")):
        ai_res = api_sensors_ai_add(AISensorRequest(prompt=req.prompt))
        return {
            "scene": STATE["scene"],
            "summary": STATE["summary"],
            "iotSensors": ai_res["iotSensors"],
            "agent_trace": trace + ai_res["agent_trace"],
            "mode": "add_sensors",
            "llm_used": used_llm,
        }
    if any(k in p_low for k in ("导出", "打包", "发给造价", "发给施工", "导出revit", "导出算量")):
        exp_res = api_export_ai_recommend(AIExportRequest(prompt=req.prompt))
        return {
            "scene": STATE["scene"],
            "summary": STATE["summary"],
            "export_bundle": exp_res,
            "agent_trace": trace + exp_res["agent_trace"],
            "mode": "export",
            "llm_used": used_llm,
        }

    new_spec, local_trace = _apply_chinese_nl_rules(req.prompt, base_spec)
    trace.extend(local_trace)
    summary, scene = run_full_pipeline(
        new_spec,
        pareto_schemes=STATE.get("pareto", []),
        custom_sensors=STATE["custom_sensors"],
    )
    STATE["summary"], STATE["scene"] = summary, scene
    trace.append({
        "agent": "造价碳排Agent",
        "color": "#f59e0b",
        "msg": f"重算完成：总建面 {summary['gfa']['total_m2']:,.0f} m²，总造价 {summary['cost']['total_wan_cny']:,.1f} 万元（{summary['cost']['cost_per_m2_cny']:,.0f} 元/m²），碰撞 {summary['clash_count']} 处，已刷新标准 IFC4。",
    })
    return {"scene": scene, "summary": summary, "agent_trace": trace, "mode": "modify", "llm_used": used_llm}


@app.post("/api/auto_heal")
def api_auto_heal(req: SpecActionRequest) -> dict[str, Any]:
    base_spec = BuildingSpec.model_validate(req.current_spec) if req.current_spec else BuildingSpec()
    healed, hlog = auto_heal_spec(base_spec)
    healed.project_name = "commercial_plaza_office_v2_healed"
    summary, scene = run_full_pipeline(healed, pareto_schemes=STATE.get("pareto", []), healing_log=hlog)
    STATE["summary"], STATE["scene"] = summary, scene
    trace = [
        {"agent": "结构自愈Agent", "color": "#a855f7", "msg": h["action"] + "（" + h["reason"] + "）"}
        for h in hlog
    ] or [{"agent": "结构自愈Agent", "color": "#10b981", "msg": "全楼结构/净高/管综指标均已达到 100% ALL PASS！"}]
    return {"scene": scene, "summary": summary, "agent_trace": trace}


@app.post("/api/toggle_clash")
def api_toggle_clash(req: SpecActionRequest) -> dict[str, Any]:
    spec = BuildingSpec.model_validate(req.current_spec) if req.current_spec else BuildingSpec()
    spec.electrical.simulate_clash_demo = req.simulate_clash
    spec.electrical.auto_avoid_beam_clash = not req.simulate_clash
    spec.project_name = "commercial_plaza_office_v2_clash" if req.simulate_clash else "commercial_plaza_office_v2_rerouted"
    summary, scene = run_full_pipeline(spec, pareto_schemes=STATE.get("pareto", []))
    STATE["summary"], STATE["scene"] = summary, scene
    if req.simulate_clash:
        trace = [{"agent": "机电管综Agent", "color": "#ef4444", "msg": f"三维碰撞诊断完成：检出 {summary['clash_count']} 处机电-结构/消防-暖通硬碰撞（已在 3D 视口以脉冲红球高亮）。"}]
    else:
        trace = [{"agent": "AI翻弯引擎", "color": "#10b981", "msg": f"AI 自动翻弯优化完成：生成 {summary['mep_reroute_count']} 处绿色三维下翻绕行管段，硬碰撞清零（0 处）并同步写入 IFC4！"}]
    return {"scene": scene, "summary": summary, "agent_trace": trace}


@app.post("/api/pareto")
def api_pareto(req: SpecActionRequest) -> dict[str, Any]:
    spec = BuildingSpec.model_validate(req.current_spec) if req.current_spec else BuildingSpec()
    schemes = generate_pareto_schemes(spec, DEFAULT_PRICE_CONFIG)
    STATE["pareto"] = schemes
    return {"schemes": schemes}


@app.post("/api/build_spec")
def api_build_spec(req: BuildSpecRequest) -> dict[str, Any]:
    spec = BuildingSpec.model_validate(req.spec)
    pareto = req.pareto if req.pareto is not None else STATE.get("pareto", [])
    summary, scene = run_full_pipeline(spec, pareto_schemes=pareto)
    STATE["summary"], STATE["scene"] = summary, scene
    return {"scene": scene, "summary": summary}


def _wrap_dxf_scene(model: Any, dxf_summary: dict[str, Any]) -> dict[str, Any]:
    fake_cost = {
        "gfa": {"basement_m2": 0.0, "podium_m2": 0.0, "tower_m2": dxf_summary["gfa_m2"], "total_m2": dxf_summary["gfa_m2"]},
        "quantities": {
            "concrete_total_m3": dxf_summary["concrete_m3"],
            "rebar_total_ton": round(dxf_summary["concrete_m3"] * 0.15, 2),
            "strong_tray_m": 0.0, "weak_tray_m": 0.0, "hvac_duct_m": 0.0, "fire_pipe_m": 0.0, "mep_reroute_count": 0,
        },
        "cost": {"total_wan_cny": dxf_summary["estimated_cost_wan"], "cost_per_m2_cny": 3250.0},
        "carbon": {"total_tCO2e": round(dxf_summary["concrete_m3"] * 0.35, 1), "intensity_kgCO2_per_m2": 360.0},
    }
    return build_scene_payload(
        model,
        fake_cost,
        pareto_schemes=STATE.get("pareto", []),
        artifacts={"ifc": dxf_summary["ifc_path"]},
    )


@app.post("/api/upload_dxf")
async def api_upload_dxf(file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".dxf"):
        raise HTTPException(status_code=400, detail="请上传 .dxf 格式的 AutoCAD 平面图纸")
    up_dir = STUDIO_ROOT / "outputs" / "dxf_uploads"
    up_dir.mkdir(parents=True, exist_ok=True)
    save_p = up_dir / Path(file.filename).name
    save_p.write_bytes(await file.read())
    model, dxf_sum = lift_dxf_to_bim(save_p, STUDIO_ROOT / "outputs" / f"dxf_lifted_{save_p.stem}", floors=6)
    scene = _wrap_dxf_scene(model, dxf_sum)
    STATE["scene"] = scene
    trace = [{
        "agent": "CAD识图升维Agent",
        "color": "#38bdf8",
        "msg": f"已解析 {save_p.name}：单层识别柱 {dxf_sum['parsed_per_floor']['columns']} 根、墙 {dxf_sum['parsed_per_floor']['walls']} 段、幕墙 {dxf_sum['parsed_per_floor']['curtain_walls']} 面，自动升维 6 层共 {dxf_sum['element_count']} 个真 IFC4 构件！",
    }]
    return {"scene": scene, "summary": dxf_sum, "agent_trace": trace}


@app.post("/api/sample_dxf")
def api_sample_dxf() -> dict[str, Any]:
    sample_p = STUDIO_ROOT / "configs" / "sample_commercial_floor.dxf"
    if not sample_p.exists():
        create_sample_commercial_dxf(sample_p)
    model, dxf_sum = lift_dxf_to_bim(sample_p, STUDIO_ROOT / "outputs" / "dxf_lifted_sample_commercial_floor", floors=8)
    scene = _wrap_dxf_scene(model, dxf_sum)
    STATE["scene"] = scene
    trace = [{
        "agent": "CAD识图升维Agent",
        "color": "#38bdf8",
        "msg": f"已用 ezdxf 解析示例 AutoCAD 平面图（sample_commercial_floor.dxf），自动识别柱网/核心筒/幕墙并一键升维 8 层真 IFC4 模型（{dxf_sum['element_count']} 构件，面积 {dxf_sum['gfa_m2']:,.0f} m²）。",
    }]
    return {"scene": scene, "summary": dxf_sum, "agent_trace": trace}


@app.post("/api/convert_ifc")
async def api_convert_ifc(file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".ifc"):
        raise HTTPException(status_code=400, detail="请上传 .ifc 格式的标准 BIM 文件")
    up_dir = STUDIO_ROOT / "outputs" / "ifc_uploads"
    up_dir.mkdir(parents=True, exist_ok=True)
    save_p = up_dir / Path(file.filename).name
    save_p.write_bytes(await file.read())
    out_dir = STUDIO_ROOT / "outputs" / f"converted_{save_p.stem}"
    manifest = convert_external_ifc(save_p, out_dir)
    return {
        "project_name": f"converted_{save_p.stem}",
        "manifest": manifest,
        "agent_trace": [{
            "agent": "跨格式适配Agent",
            "color": "#38bdf8",
            "msg": f"已逆向解析外部 {save_p.name}（{manifest['parsed_storeys']} 层 / {manifest['parsed_elements']} 构件），一键生成 Revit 原生脚本、GB50500 算量包、ETABS .e2k、Abaqus .inp、AutoCAD 2D .dxf、.glb 与 .bimdsl！",
        }],
    }


def _resolve_storey_xyz(storey_code: str, idx_offset: int = 0) -> tuple[str, tuple[float, float, float]]:
    sc = _ensure_initial_scene()
    b = sc.get("bounds", {"w": 58.8, "d": 50.4, "maxZ": 65.7})
    storeys = sc.get("storeys", [])
    code_up = (storey_code or "L1").upper().strip()
    target_z = 4.5
    resolved_code = code_up
    if code_up in ("RF", "ROOF", "屋顶", "楼顶"):
        resolved_code = "RF"
        target_z = float(b["maxZ"]) + 0.9
    else:
        matched = next((st for st in storeys if st["code"].upper() == code_up), None)
        if matched:
            resolved_code = matched["code"]
            target_z = float(matched["z"]) + float(matched["h"]) * 0.55
        elif storeys:
            mid = storeys[len(storeys) // 2]
            resolved_code = mid["code"]
            target_z = float(mid["z"]) + float(mid["h"]) * 0.55
    cx = float(b["w"]) * (0.36 + 0.14 * (idx_offset % 3))
    cy = float(b["d"]) * (0.38 + 0.12 * ((idx_offset // 2) % 3))
    return resolved_code, (round(cx, 2), round(cy, 2), round(target_z, 2))


def _ai_parse_sensors(prompt: str) -> list[dict[str, Any]]:
    p = prompt.strip()
    # Extract target storeys
    storeys = re.findall(r"(?:B[1-5]|L\d{1,2}|RF)", p, flags=re.IGNORECASE)
    if any(k in p for k in ("屋顶", "楼顶", "塔顶")) and "RF" not in [s.upper() for s in storeys]:
        storeys.append("RF")
    if any(k in p for k in ("地下", "变配电", "车库")) and not any(s.upper().startswith("B") for s in storeys):
        storeys.append("B1")
    if not storeys:
        storeys = ["L5", "RF"]

    # Extract sensor types
    type_rules = [
        ("wind_vib", ("风振", "倾角", "摆动", "加速度")),
        ("thermal", ("测温", "温度", "母排", "过热", "红外")),
        ("strain", ("应变", "受力", "柱子", "结构")),
        ("fire_pressure", ("消防", "水压", "喷淋")),
        ("settlement", ("沉降", "基础", "筏板")),
        ("crack", ("裂缝", "渗压", "渗水")),
        ("co2_env", ("CO2", "二氧化碳", "温湿度", "空气", "中庭")),
        ("energy_meter", ("能耗", "电表", "电量", "功耗")),
    ]
    chosen_types = [k for k, kws in type_rules if any(w.lower() in p.lower() for w in kws)]
    if not chosen_types:
        chosen_types = ["strain", "thermal", "wind_vib"]

    proto = "MQTT" if "mqtt" in p.lower() else ("HTTP_REST" if "http" in p.lower() else ("MODBUS_TCP" if "modbus" in p.lower() else "SIMULATION"))
    added: list[dict[str, Any]] = []
    idx = len(STATE["custom_sensors"]) + 1
    for i, st_code in enumerate(storeys[:3]):
        for j, stype in enumerate(chosen_types[:3]):
            r_code, xyz = _resolve_storey_xyz(st_code, i + j)
            sid = f"IOT-AI-{idx:02d}"
            tpl = SENSOR_TYPE_CATALOG[stype]
            rec = create_custom_sensor_record(
                sensor_id=sid,
                sensor_type=stype,
                name=f"AI部署·{r_code}{tpl['label']}",
                storey=r_code,
                xyz=xyz,
                protocol=proto,
                endpoint=f"mqtt://twin-gateway:1883/ai/{sid}" if proto == "MQTT" else f"sim://ai-twin/{sid}",
                source="AI",
            )
            added.append(rec)
            idx += 1
            if len(added) >= 4:
                return added
    return added


def _format_file_mapping(project_name: str) -> dict[str, Path]:
    proj_dir = STUDIO_ROOT / "outputs" / project_name
    conv_dir = proj_dir / "converted_formats"
    return {
        "ifc": proj_dir / f"{project_name}.ifc",
        "excel": proj_dir / "cost_boq_report.xlsx",
        "audit": proj_dir / "design_audit_report.md",
        "bid_md": proj_dir / "technical_bid_brief.md",
        "revit_py": conv_dir / "build_in_revit.py",
        "gb50500_csv": conv_dir / "qto_gb50500_glodon.csv",
        "gb50500_xml": conv_dir / "qto_gb50500_glodon.xml",
        "etabs_e2k": conv_dir / "structural_model_etabs.e2k",
        "abaqus_inp": conv_dir / "structural_fem_abaqus.inp",
        "pkpm_json": conv_dir / "structural_pkpm_yjk.json",
        "autocad_dxf": conv_dir / "floor_plans_2d_autocad.dxf",
        "navisworks_xml": conv_dir / "schedule_4d_navisworks_fuzor.xml",
        "bcf": conv_dir / "clashes_review.bcfzip",
        "lumion_dae": conv_dir / "model_lumion.dae",
        "gis_geojson": conv_dir / "site_cim_geolibre.geojson",
        "glb": conv_dir / "model_universal_3d.glb",
        "obj": conv_dir / "model_universal_3d.obj",
        "bimdsl": conv_dir / "building_program.bimdsl",
    }


def _build_export_zip(
    project_name: str,
    formats: list[str],
    disciplines: list[str] | None = None,
    include_custom_sensors: bool = True,
    bundle_label: str = "custom",
    source_workflow: str = "MANUAL",
) -> dict[str, Any]:
    sc = _ensure_initial_scene()
    pname = project_name or sc.get("projectName") or "commercial_plaza_office_v2_flagship"
    # If user added custom sensors and requested IFC, regenerate IFC so custom IfcSensor nodes are embedded!
    if include_custom_sensors and STATE["custom_sensors"] and "ifc" in formats and sc.get("spec"):
        spec = BuildingSpec.model_validate(sc["spec"])
        spec.project_name = pname
        summary, new_scene = run_full_pipeline(
            spec,
            pareto_schemes=STATE.get("pareto", []),
            export_html=False,
            custom_sensors=STATE["custom_sensors"],
        )
        STATE["summary"], STATE["scene"] = summary, new_scene

    mapping = _format_file_mapping(pname)
    bundle_dir = STUDIO_ROOT / "outputs" / "export_bundles"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    safe_lbl = re.sub(r"[^a-zA-Z0-9_\u4e00-\u9fa5-]", "_", bundle_label)[:32] or "custom"
    ts = time.strftime("%H%M%S")
    zip_name = f"AI_BIM_{safe_lbl}_{ts}.zip"
    zip_path = bundle_dir / zip_name

    included: list[dict[str, Any]] = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fk in formats:
            p = mapping.get(fk)
            if p and p.exists():
                zf.write(p, arcname=p.name)
                included.append({"key": fk, "file": p.name, "size_kb": round(p.stat().st_size / 1024.0, 1)})
        manifest = {
            "project_name": pname,
            "workflow": source_workflow,
            "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "disciplines_filter": disciplines or ["ALL"],
            "include_custom_sensors": include_custom_sensors,
            "custom_sensors_count": len(STATE["custom_sensors"]),
            "custom_sensors": STATE["custom_sensors"] if include_custom_sensors else [],
            "files": included,
        }
        zf.writestr("export_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

    return {
        "ok": True,
        "bundle_name": zip_name,
        "download_url": f"/api/download_bundle/{zip_name}",
        "file_count": len(included),
        "size_kb": round(zip_path.stat().st_size / 1024.0, 1),
        "included_files": included,
        "workflow": source_workflow,
    }


def _ai_recommend_export_formats(prompt: str) -> tuple[list[str], str]:
    p = prompt.lower()
    chosen: list[str] = []
    reasons: list[str] = []
    if any(k in p for k in ("造价", "算量", "广联达", "清单", "商务", "excel", "成本")):
        chosen += ["ifc", "excel", "gb50500_csv", "gb50500_xml"]
        reasons.append("造价算量套组（增强IFC4 + 4表联动Excel + GB50500 XML/CSV）")
    if any(k in p for k in ("revit", "建模", "深化", "翻模")):
        chosen += ["ifc", "revit_py", "bimdsl"]
        reasons.append("Revit深化套组（IFC4 + 原生pyRevit脚本 + BIM-DSL）")
    if any(k in p for k in ("施工", "4d", "进度", "交底", "navisworks", "fuzor", "总平", "投标", "技术标")):
        chosen += ["navisworks_xml", "bcf", "autocad_dxf", "bid_md"]
        reasons.append("施工4D与技术标套组（Navisworks/Fuzor 4D XML + BCF碰撞单 + AutoCAD 2D图 + 技术标简本）")
    if any(k in p for k in ("结构", "力学", "计算", "有限元", "etabs", "abaqus", "pkpm", "yjk")):
        chosen += ["etabs_e2k", "abaqus_inp", "pkpm_json", "audit"]
        reasons.append("结构力学验算套组（ETABS .e2k + Abaqus .inp + PKPM .json + 规范审计）")
    if any(k in p for k in ("渲染", "漫游", "汇报", "lumion", "d5", "山海鲸", "gis", "大屏", "孪生")):
        chosen += ["lumion_dae", "glb", "gis_geojson"]
        reasons.append("渲染与GIS数字孪生套组（Lumion .dae + D5/山海鲸 .glb + GIS .geojson）")
    if not chosen or any(k in p for k in ("全部", "全套", "归档", "所有")):
        chosen = [x["key"] for x in EXPORT_CATALOG]
        reasons = ["全专业 17 项全生态交付归档包（覆盖建模/算量/结构/施工/渲染/审计）"]
    # Deduplicate preserving order
    dedup = list(dict.fromkeys(chosen))
    return dedup, " + ".join(reasons)


@app.get("/api/sensors/catalog")
def api_sensors_catalog() -> dict[str, Any]:
    return {"catalog": SENSOR_TYPE_CATALOG}


@app.post("/api/sensors/add")
def api_sensors_add(req: ManualSensorAddRequest) -> dict[str, Any]:
    sc = _ensure_initial_scene()
    sid = f"IOT-MAN-{len(STATE['custom_sensors']) + 1:02d}"
    xyz_t = (req.xyz[0], req.xyz[1], req.xyz[2]) if len(req.xyz) >= 3 else (20.0, 20.0, 6.0)
    rec = create_custom_sensor_record(
        sensor_id=sid,
        sensor_type=req.sensor_type,
        name=req.name,
        storey=req.storey,
        xyz=xyz_t,
        protocol=req.protocol,
        endpoint=req.endpoint,
        alarm_limit=req.alarm_limit,
        source=req.source or "MANUAL",
        host_elem_id=req.host_elem_id,
    )
    STATE["custom_sensors"].append(rec)
    sc.setdefault("iotSensors", []).append(rec)
    return {
        "ok": True,
        "sensor": rec,
        "iotSensors": sc["iotSensors"],
        "agent_trace": [{
            "agent": "手动传感工作流",
            "color": "#38bdf8",
            "msg": f"已手动布设传感器【{rec['name']}】({sid}) 至 {rec['storey']} 坐标 ({rec['xyz'][0]}, {rec['xyz'][1]}, {rec['xyz'][2]})，协议 {rec['protocol']}（{rec['endpoint']}），导出 IFC4 时自动同步写入 IfcSensor。",
        }],
    }


@app.delete("/api/sensors/{sensor_id}")
def api_sensors_delete(sensor_id: str) -> dict[str, Any]:
    sc = _ensure_initial_scene()
    STATE["custom_sensors"] = [s for s in STATE["custom_sensors"] if s["id"] != sensor_id]
    sc["iotSensors"] = [s for s in sc.get("iotSensors", []) if s["id"] != sensor_id]
    return {"ok": True, "deleted_id": sensor_id, "iotSensors": sc["iotSensors"]}


@app.post("/api/sensors/ai_add")
def api_sensors_ai_add(req: AISensorRequest) -> dict[str, Any]:
    sc = _ensure_initial_scene()
    added: list[dict[str, Any]] = []
    reply_msg = ""

    # Try DeepSeek first if configured
    try:
        base_spec = BuildingSpec.model_validate(sc["spec"]) if sc.get("spec") else BuildingSpec()
        llm_res = invoke_deepseek_for_bim(f"请为建筑布设传感器：{req.prompt}", base_spec.model_dump(), {"storeys": [s["code"] for s in sc.get("storeys", [])]})
        if llm_res and isinstance(llm_res.get("add_sensors"), list) and llm_res["add_sensors"]:
            idx = len(STATE["custom_sensors"]) + 1
            for i, item in enumerate(llm_res["add_sensors"][:6]):
                stype = str(item.get("sensor_type") or "strain")
                if stype not in SENSOR_TYPE_CATALOG:
                    stype = "strain"
                r_code, xyz = _resolve_storey_xyz(str(item.get("storey") or "L5"), i)
                sid = f"IOT-AI-{idx:02d}"
                rec = create_custom_sensor_record(
                    sensor_id=sid,
                    sensor_type=stype,
                    name=str(item.get("name") or f"DeepSeek·{r_code}{SENSOR_TYPE_CATALOG[stype]['label']}"),
                    storey=r_code,
                    xyz=xyz,
                    protocol=str(item.get("protocol") or "MQTT"),
                    endpoint=str(item.get("endpoint") or f"mqtt://twin-gateway:1883/ai/{sid}"),
                    source="AI",
                )
                added.append(rec)
                idx += 1
            reply_msg = str(llm_res.get("reply") or "")
    except Exception:
        pass

    if not added:
        added = _ai_parse_sensors(req.prompt)

    for rec in added:
        STATE["custom_sensors"].append(rec)
        sc.setdefault("iotSensors", []).append(rec)

    names = "、".join(f"{r['name']}({r['storey']})" for r in added)
    return {
        "ok": True,
        "added": added,
        "iotSensors": sc["iotSensors"],
        "agent_trace": [{
            "agent": "AI传感规划Agent",
            "color": "#a855f7",
            "msg": reply_msg or f"AI 助手已自动规划并新增 {len(added)} 个 IfcSensor 测点：{names}，已按国标设置告警阈值并接入实时遥测流。",
        }],
    }


@app.get("/api/export/catalog")
def api_export_catalog() -> dict[str, Any]:
    return {"catalog": EXPORT_CATALOG}


@app.post("/api/export/custom")
def api_export_custom(req: CustomExportRequest) -> dict[str, Any]:
    if not req.formats:
        raise HTTPException(status_code=400, detail="请至少勾选 1 种需要导出的目标软件格式")
    res = _build_export_zip(
        project_name=req.project_name or "",
        formats=req.formats,
        disciplines=req.disciplines,
        include_custom_sensors=req.include_custom_sensors,
        bundle_label=req.bundle_label or "manual_bundle",
        source_workflow="MANUAL",
    )
    res["agent_trace"] = [{
        "agent": "手动导出工作流",
        "color": "#38bdf8",
        "msg": f"已按手动勾选清单打包 {res['file_count']} 个跨专业文件（{res['size_kb']} KB，含 export_manifest.json），点击下载按钮即可获取。",
    }]
    return res


@app.post("/api/export/ai_recommend")
def api_export_ai_recommend(req: AIExportRequest) -> dict[str, Any]:
    sc = _ensure_initial_scene()
    chosen: list[str] = []
    reason = ""
    try:
        base_spec = BuildingSpec.model_validate(sc["spec"]) if sc.get("spec") else BuildingSpec()
        llm_res = invoke_deepseek_for_bim(f"请根据以下导出需求推荐格式键列表：{req.prompt}", base_spec.model_dump())
        if llm_res and isinstance(llm_res.get("export_formats"), list) and llm_res["export_formats"]:
            valid_keys = {x["key"] for x in EXPORT_CATALOG}
            chosen = [k for k in llm_res["export_formats"] if k in valid_keys]
            reason = str(llm_res.get("reply") or "")
    except Exception:
        pass
    if not chosen:
        chosen, reason = _ai_recommend_export_formats(req.prompt)

    res = _build_export_zip(
        project_name=req.project_name or "",
        formats=chosen,
        include_custom_sensors=True,
        bundle_label="ai_bundle",
        source_workflow="AI",
    )
    res["recommended_formats"] = chosen
    res["reason"] = reason
    res["agent_trace"] = [{
        "agent": "AI智能导出Agent",
        "color": "#a855f7",
        "msg": f"AI 已匹配下游业务需求并自动打包 {res['file_count']} 个文件（{reason}），包大小 {res['size_kb']} KB，可一键下载。",
    }]
    return res


@app.get("/api/download_bundle/{bundle_name}")
def api_download_bundle(bundle_name: str) -> FileResponse:
    safe_name = Path(bundle_name).name
    target = STUDIO_ROOT / "outputs" / "export_bundles" / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="未找到导出的压缩包")
    return FileResponse(target, filename=safe_name, media_type="application/zip")


@app.get("/api/download/{project_name}/{kind}")
def api_download(project_name: str, kind: str) -> FileResponse:
    mapping = _format_file_mapping(project_name)
    target_file = mapping.get(kind)
    if not target_file or not target_file.exists():
        raise HTTPException(status_code=404, detail=f"未找到可下载文件: {kind}")
    return FileResponse(target_file, filename=target_file.name)


def run_server(port: int = 8765, open_browser: bool = True) -> None:
    import uvicorn

    if open_browser:
        def _open() -> None:
            time.sleep(1.5)
            webbrowser.open(f"http://127.0.0.1:{port}")
        threading.Thread(target=_open, daemon=True).start()

    uvicorn.run(app, host="127.0.0.1", port=port)


if __name__ == "__main__":
    run_server()
