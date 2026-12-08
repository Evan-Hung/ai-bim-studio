"""M4: 4D Construction Schedule Simulation & 5D Cumulative Cost / Embodied Carbon S-Curve Engine."""

from __future__ import annotations

from typing import Any

from .geometry_model import BIMModelData
from .schema import BuildingSpec


def assign_4d_schedule_and_5d_curves(
    spec: BuildingSpec,
    model: BIMModelData,
    cost_summary: dict[str, Any],
) -> dict[str, Any]:
    """Assign deterministic start_week / end_week to every BIM element and build weekly 5D S-curves."""
    storey_order = {s.code: idx for idx, s in enumerate(model.storeys)}
    n_base = spec.levels.basement_floors
    n_pod = spec.levels.podium_floors
    n_tow = spec.levels.tower_floors

    # Structural timeline milestones (weeks)
    w_raft_end = 6
    w_base_start = 7
    w_pod_start = w_base_start + max(1, n_base) * 4
    w_tow_start = w_pod_start + n_pod * 3
    w_tow_end = w_tow_start + n_tow * 2
    w_roof_end = w_tow_end + 3
    total_weeks = w_roof_end + 14  # Curtain wall, MEP & Commissioning tail

    def storey_struct_week(scode: str) -> tuple[int, int]:
        idx = storey_order.get(scode, 0)
        if idx < n_base:
            ws = w_base_start + idx * 4
            return ws, ws + 3
        if idx < n_base + n_pod:
            p_i = idx - n_base
            ws = w_pod_start + p_i * 3
            return ws, ws + 2
        if idx < n_base + n_pod + n_tow:
            t_i = idx - n_base - n_pod
            ws = w_tow_start + t_i * 2
            return ws, ws + 1
        return w_tow_end + 1, w_roof_end

    # Assign 4D start/end weeks per element discipline & storey
    for e in model.elements:
        if e.discipline == "SiteContext":
            e.start_week, e.end_week = 1, 1  # Site & surrounding city visible from week 1
            continue
        if e.category == "raft_foundation":
            e.start_week, e.end_week = 1, w_raft_end
            continue

        ws, we = storey_struct_week(e.storey_code)
        if e.discipline in ("Structure", "Rebar"):
            e.start_week, e.end_week = ws, we
        elif e.discipline == "Architecture":
            if e.category in ("parapet", "canopy"):
                e.start_week, e.end_week = we + 3, min(total_weeks, we + 5)
            elif e.category in ("escalator_stair", "railing", "sky_garden"):
                e.start_week, e.end_week = total_weeks - 6, total_weeks - 1
            else:  # Curtain wall, mullions, fins, crown lighting
                e.start_week, e.end_week = we + 5, min(total_weeks - 2, we + 7)
        elif e.discipline in ("Electrical", "HVAC", "FireProtection"):
            if e.category == "light_fixture":
                e.start_week, e.end_week = min(total_weeks - 2, we + 10), total_weeks
            else:
                e.start_week, e.end_week = min(total_weeks - 3, we + 7), min(total_weeks - 1, we + 10)
        elif e.discipline == "IoTSensor":
            e.start_week, e.end_week = max(1, total_weeks - 4), total_weeks
        else:
            e.start_week, e.end_week = ws, we

    # Build weekly 5D cumulative cost (万元) & embodied carbon (tCO2e) curves weighted by active elements
    total_cost_wan = cost_summary["cost"]["total_wan_cny"]
    total_carbon_t = cost_summary["carbon"]["total_tCO2e"]

    weight_map = {
        "Structure": 1.4,
        "Rebar": 0.4,
        "Architecture": 1.6,
        "Electrical": 0.65,
        "HVAC": 0.85,
        "FireProtection": 0.55,
    }
    weekly_cost_w = [0.0] * (total_weeks + 1)
    weekly_carb_w = [0.0] * (total_weeks + 1)
    for e in model.elements:
        if e.discipline == "SiteContext":
            continue
        w = weight_map.get(e.discipline, 0.5) * max(0.3, min(30.0, e.volume + 0.5))
        span = max(1, e.end_week - e.start_week + 1)
        for wk in range(max(1, e.start_week), min(total_weeks, e.end_week) + 1):
            weekly_cost_w[wk] += w / span
            if e.discipline in ("Structure", "Architecture"):
                weekly_carb_w[wk] += w / span

    sum_cw = sum(weekly_cost_w) or 1.0
    sum_cb = sum(weekly_carb_w) or 1.0

    phases = [
        {"week": 1, "label": "基坑开挖与主体筏板基础"},
        {"week": w_base_start, "label": "地下室车库及变配电所主体"},
        {"week": w_pod_start, "label": "商业广场裙房及通高中庭主体"},
        {"week": w_tow_start, "label": "办公塔楼核心筒与框架爬升"},
        {"week": w_tow_start + 6, "label": "单元式幕墙挂装与机电三专业穿插"},
        {"week": w_roof_end, "label": "塔楼封顶与屋顶冠部亮化"},
        {"week": total_weeks - 5, "label": "中庭精装、联调调试与竣工验收"},
    ]

    def phase_for_week(wk: int) -> str:
        lbl = phases[0]["label"]
        for p in phases:
            if wk >= p["week"]:
                lbl = p["label"]
        return lbl

    cum_cost = 0.0
    cum_carb = 0.0
    weekly_series: list[dict[str, Any]] = []
    for wk in range(1, total_weeks + 1):
        cum_cost += total_cost_wan * (weekly_cost_w[wk] / sum_cw)
        cum_carb += total_carbon_t * (weekly_carb_w[wk] / sum_cb)
        weekly_series.append({
            "week": wk,
            "phase": phase_for_week(wk),
            "cum_cost_wan": round(cum_cost, 1),
            "cum_carbon_t": round(cum_carb, 1),
            "progress_pct": round(wk / total_weeks * 100.0, 1),
        })

    # Tower crane climbing schedule (placed cleanly next to tower east edge)
    g = spec.grid
    tx1 = (g.tower_offset_x + g.tower_bays_x) * g.bay_x
    ty_mid = (g.tower_offset_y + g.tower_bays_y / 2.0) * g.bay_y
    crane_info = {
        "x": round(tx1 + 4.8, 2),
        "y": round(ty_mid, 2),
        "max_height": round(spec.total_above_ground_height + 14.0, 2),
        "jib_length": round(max(36.0, spec.tower_width_x * 0.85), 2),
        "active_start_week": w_base_start,
        "active_end_week": w_roof_end + 3,
    }

    schedule_data = {
        "total_weeks": total_weeks,
        "phases": phases,
        "weekly": weekly_series,
        "crane": crane_info,
    }
    model.metadata["schedule_4d"] = schedule_data
    return schedule_data
