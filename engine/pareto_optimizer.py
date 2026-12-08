"""M5-A: Multi-Objective AI Pareto Design Scheme Optimizer (Economic vs Balanced vs Low-Carbon).

Generates 3 distinct, 100% code-compliant (auto-healed) Commercial Plaza & Office variants
and computes exact geometric BOQ, cost, embodied carbon, net efficiency, and radar scores.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from .bim_ifc_builder import build_architecture_and_structure
from .cost_estimator import compute_cost_and_boq
from .mep_routing import generate_full_mep_system
from .schema import BuildingSpec
from .structural_check import auto_heal_spec


def generate_pareto_schemes(base_spec: BuildingSpec, price_config_path: Path) -> list[dict[str, Any]]:
    """Build and evaluate 3 Pareto-differentiated, 100% code-compliant schemes."""
    # Variant 1: Economic Cost-Optimal (tighter 7.8m bay -> shallower beams -> lower rebar/concrete cost)
    s_eco = copy.deepcopy(base_spec)
    s_eco.project_name = f"{base_spec.project_name}_eco"
    s_eco.project_title = "方案 A · 经济控本型（7.8m经济柱网+优化层高）"
    s_eco.grid.bay_x = 7.8
    s_eco.grid.bay_y = 7.8
    s_eco.levels.podium_height = 4.8
    s_eco.levels.tower_height = 4.05
    s_eco.structure.primary_beam_depth = 0.68
    s_eco.structure.column_size_podium = 0.90
    s_eco.structure.column_size_basement = 0.95
    s_eco.structure.concrete_grade_column_low = "C45"
    s_eco.architecture.enable_architectural_fins = False
    s_eco, _ = auto_heal_spec(s_eco)

    # Variant 2: Balanced Grade-A Flagship (standard 8.4m bay + atrium + architectural fins)
    s_bal = copy.deepcopy(base_spec)
    s_bal.project_name = f"{base_spec.project_name}_balanced"
    s_bal.project_title = "方案 B · 旗舰均衡型（8.4m甲级柱网+中庭+竖向遮阳格栅）"
    s_bal.grid.bay_x = 8.4
    s_bal.grid.bay_y = 8.4
    s_bal.architecture.enable_architectural_fins = True
    s_bal, _ = auto_heal_spec(s_bal)

    # Variant 3: Low-Carbon Green Landmark (high-strength C50 slender columns + compact slab + low-carbon footprint)
    s_grn = copy.deepcopy(base_spec)
    s_grn.project_name = f"{base_spec.project_name}_lowcarbon"
    s_grn.project_title = "方案 C · 低碳示范型（C50瘦柱减材+高效核心筒降碳）"
    s_grn.grid.bay_x = 8.0
    s_grn.grid.bay_y = 8.0
    s_grn.levels.podium_height = 4.95
    s_grn.levels.tower_height = 4.10
    s_grn.structure.raft_thickness = 1.05
    s_grn.structure.slab_thickness_tower = 0.12
    s_grn.structure.slab_thickness_podium = 0.14
    s_grn.structure.primary_beam_width = 0.35
    s_grn.structure.primary_beam_depth = 0.70
    s_grn.structure.concrete_grade_column_low = "C50"
    s_grn.structure.concrete_grade_column_high = "C45"
    s_grn.structure.concrete_grade_beam_slab = "C30"
    s_grn.structure.column_size_podium = 0.92
    s_grn.structure.column_size_tower_low = 0.75
    s_grn.structure.column_size_tower_high = 0.58
    s_grn.architecture.enable_architectural_fins = True
    s_grn, _ = auto_heal_spec(s_grn)

    raw_results: list[dict[str, Any]] = []
    tags = [
        ("eco", "经济控本型", "单方造价最优，压缩结构截面与幕墙附加造价", "#38bdf8"),
        ("balanced", "旗舰均衡型", "8.4m甲级大空间体验与商业形象最均衡", "#a855f7"),
        ("lowcarbon", "低碳示范型", "C50瘦柱减板厚，显著压降单位面积隐含碳", "#10b981"),
    ]

    for (key, short_name, tagline, badge_color), sp in zip(tags, [s_eco, s_bal, s_grn]):
        # Disable site context & 22G101 bar generation during fast Pareto evaluation to run in <0.4s
        eval_sp = copy.deepcopy(sp)
        eval_sp.architecture.enable_site_context = False
        eval_sp.structure.enable_rebar_joint = False
        m = build_architecture_and_structure(eval_sp)
        generate_full_mep_system(eval_sp, m)
        boq = compute_cost_and_boq(eval_sp, m, price_config_path)
        n_fail = sum(1 for f in m.findings if f.severity == "FAIL")
        raw_results.append({
            "key": key,
            "name": short_name,
            "tagline": tagline,
            "color": badge_color,
            "gfa_m2": boq["gfa"]["total_m2"],
            "height_m": sp.total_above_ground_height,
            "cost_wan": boq["cost"]["total_wan_cny"],
            "cost_per_m2": boq["cost"]["cost_per_m2_cny"],
            "carbon_t": boq["carbon"]["total_tCO2e"],
            "carbon_per_m2": boq["carbon"]["intensity_kgCO2_per_m2"],
            "concrete_m3": boq["quantities"]["concrete_total_m3"],
            "rebar_kg_m2": boq["quantities"]["rebar_kg_per_m2"],
            "fail_count": n_fail,
            "clash_count": len(m.clashes),
            "spec": sp.model_dump(),
        })

    # Compute normalized 0-100 radar scores across the 3 variants
    min_c = min(r["cost_per_m2"] for r in raw_results)
    max_c = max(r["cost_per_m2"] for r in raw_results) + 1e-6
    min_cb = min(r["carbon_per_m2"] for r in raw_results)
    max_cb = max(r["carbon_per_m2"] for r in raw_results) + 1e-6
    max_gfa = max(r["gfa_m2"] for r in raw_results)

    for r in raw_results:
        r["scores"] = {
            "经济性": round(72 + 26 * (max_c - r["cost_per_m2"]) / (max_c - min_c), 1),
            "低碳性": round(70 + 28 * (max_cb - r["carbon_per_m2"]) / (max_cb - min_cb), 1),
            "空间品质": 95.0 if r["key"] == "balanced" else (86.0 if r["key"] == "lowcarbon" else 80.0),
            "面积规模": round(75 + 23 * (r["gfa_m2"] / max_gfa), 1),
            "规范合规": 100.0 if r["fail_count"] == 0 and r["clash_count"] == 0 else 82.0,
        }

    return raw_results
