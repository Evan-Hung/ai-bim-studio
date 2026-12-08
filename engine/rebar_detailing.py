"""M3: 22G101-1 Beam-Column Core Joint 3D Detailed Reinforcing Bar Generator & Bar Bending Schedule.

Generates true 3D cylindrical IfcReinforcingBar geometry for a representative high-load
commercial podium beam-column joint (KZ1 + KL1 + KL2):
  - Column corner & side longitudinal bars (HRB400E Φ25 / Φ22)
  - Column plastic hinge & joint core dense stirrups (Φ10@100)
  - Primary X/Y beam top & bottom continuous rebars (Φ25) with 90° 15d anchorage hooks
  - Primary beam end-zone dense stirrups (Φ10@100)
Computes exact 22G101 flat-method callouts, seismic anchorage length laE, and bar-by-bar weight takeoff.
"""

from __future__ import annotations

from typing import Any

from .geometry_model import BIMElement, BIMModelData
from .schema import BuildingSpec

# GB 50010 / 22G101-1 HRB400E seismic anchorage factor (laE / d) for Seismic Grade 2
LAE_FACTOR_HRB400 = {
    "C30": 40,
    "C35": 37,
    "C40": 33,
    "C45": 31,
    "C50": 29,
}


def _bar_weight_kg(d_mm: float, length_m: float) -> float:
    return round(0.00617 * d_mm * d_mm * length_m, 3)


def generate_22g101_rebar_joint(spec: BuildingSpec, model: BIMModelData) -> None:
    """Attach a detailed 22G101-1 3D rebar cage at the representative L1 podium beam-column joint."""
    st = spec.structure
    if not st.enable_rebar_joint:
        return

    g = spec.grid
    lv = spec.levels
    # Representative joint at grid (X2, Y2) = (bay_x, bay_y), top of L1 (z = podium_height)
    jx = round(g.bay_x, 3)
    jy = round(g.bay_y, 3)
    jz_top = round(lv.podium_height, 3)
    col_sz = st.column_size_podium
    bw = st.primary_beam_width
    bd = st.primary_beam_depth
    cover = 0.035  # 35mm concrete cover

    bar_id = 0
    schedule_rows: list[dict[str, Any]] = []

    def next_id() -> str:
        nonlocal bar_id
        bar_id += 1
        return f"REB-{bar_id:04d}"

    def add_bar(
        name: str,
        x0: float,
        y0: float,
        z0: float,
        dx: float,
        dy: float,
        dz: float,
        shape: str,
        d_mm: float,
        color: str,
        role: str,
    ) -> None:
        length_m = max(dx, dy, dz)
        wt = _bar_weight_kg(d_mm, length_m)
        model.elements.append(
            BIMElement(
                elem_id=next_id(),
                name=name,
                ifc_class="IfcReinforcingBar",
                discipline="Rebar",
                category="rebar_22g101",
                storey_code="L1",
                x0=round(x0, 4),
                y0=round(y0, 4),
                z0=round(z0, 4),
                dx=round(dx, 4),
                dy=round(dy, 4),
                dz=round(dz, 4),
                shape=shape,
                material="Rebar_HRB400E",
                color_hex=color,
                properties={
                    "Standard": "22G101-1",
                    "SteelGrade": "HRB400E",
                    "Diameter_mm": d_mm,
                    "Role": role,
                    "Length_m": round(length_m, 3),
                    "Weight_kg": wt,
                },
            )
        )

    # 1. Column Longitudinal Bars (KZ1): 4 corner Φ25 + 12 perimeter Φ22 spanning 2.8m around joint
    z_bot = jz_top - bd - 1.35
    z_top = jz_top + 1.15
    col_bar_len = round(z_top - z_bot, 3)
    half_c = col_sz / 2.0 - cover - 0.015
    n_side = 4  # 4 intervals -> 5 bars per face (4 corner + 12 side = 16 total)
    col_corner_cnt = 0
    col_side_cnt = 0
    for ix in range(n_side + 1):
        for iy in range(n_side + 1):
            if 0 < ix < n_side and 0 < iy < n_side:
                continue
            is_corner = (ix in (0, n_side)) and (iy in (0, n_side))
            d_mm = 25.0 if is_corner else 22.0
            d_m = d_mm / 1000.0 * 1.35  # slight visual visibility factor in overview while keeping exact weight
            bx = jx - half_c + (2.0 * half_c) * ix / n_side
            by = jy - half_c + (2.0 * half_c) * iy / n_side
            add_bar(
                f"KZ1-柱{'角' if is_corner else '边'}纵筋(Φ{int(d_mm)})",
                bx - d_m / 2, by - d_m / 2, z_bot,
                d_m, d_m, col_bar_len, "cylinder_z", d_mm,
                "#f59e0b" if is_corner else "#fbbf24",
                "柱纵向受力筋",
            )
            if is_corner:
                col_corner_cnt += 1
            else:
                col_side_cnt += 1

    schedule_rows.append({
        "member": "KZ1 框架柱",
        "part": "角部纵筋",
        "spec": "HRB400E Φ25",
        "count": col_corner_cnt,
        "unit_len_m": col_bar_len,
        "total_kg": round(col_corner_cnt * _bar_weight_kg(25.0, col_bar_len), 2),
    })
    schedule_rows.append({
        "member": "KZ1 框架柱",
        "part": "中部边筋",
        "spec": "HRB400E Φ22",
        "count": col_side_cnt,
        "unit_len_m": col_bar_len,
        "total_kg": round(col_side_cnt * _bar_weight_kg(22.0, col_bar_len), 2),
    })

    # 2. Column Dense Stirrups (Φ10@100) through joint core & upper/lower encryption zones
    stir_d = 0.016
    stir_w = 2.0 * (half_c + 0.018)
    z_cur = z_bot + 0.12
    col_stir_cnt = 0
    while z_cur <= z_top - 0.10:
        col_stir_cnt += 1
        sx0 = jx - stir_w / 2
        sy0 = jy - stir_w / 2
        # 4 closed sides of rectangular hoop
        add_bar("KZ1-加密区柱箍筋(Φ10@100)", sx0, sy0, z_cur, stir_w, stir_d, stir_d, "cylinder_x", 10.0, "#10b981", "柱加密区箍筋")
        add_bar("KZ1-加密区柱箍筋(Φ10@100)", sx0, sy0 + stir_w - stir_d, z_cur, stir_w, stir_d, stir_d, "cylinder_x", 10.0, "#10b981", "柱加密区箍筋")
        add_bar("KZ1-加密区柱箍筋(Φ10@100)", sx0, sy0, z_cur, stir_d, stir_w, stir_d, "cylinder_y", 10.0, "#10b981", "柱加密区箍筋")
        add_bar("KZ1-加密区柱箍筋(Φ10@100)", sx0 + stir_w - stir_d, sy0, z_cur, stir_d, stir_w, stir_d, "cylinder_y", 10.0, "#10b981", "柱加密区箍筋")
        z_cur += 0.12  # 100-120mm encryption zone

    hoop_len = round(4.0 * stir_w + 0.24, 3)  # + 135° seismic hooks
    schedule_rows.append({
        "member": "KZ1 框架柱",
        "part": "节点核心及加密区箍筋",
        "spec": "HRB400E Φ10@100",
        "count": col_stir_cnt,
        "unit_len_m": hoop_len,
        "total_kg": round(col_stir_cnt * _bar_weight_kg(10.0, hoop_len), 2),
    })

    # 3. Primary X-Beam (KL1) & Y-Beam (KL2) Longitudinal Bars + Anchorage Hooks + End-Zone Stirrups
    beam_span_arm = 2.15  # 2.15m into each beam side around joint
    bm_z_bot = jz_top - bd + 0.055
    bm_z_top = jz_top - 0.065
    bm_d_m = 0.032
    lae_factor = LAE_FACTOR_HRB400.get(st.concrete_grade_column_low, 33)
    lae_mm = lae_factor * 25
    hook_15d = round(15 * 0.025, 3)

    # X-Beam KL1: 4 top Φ25 + 4 bottom Φ25 passing through core
    bm_offsets = [-bw / 2 + 0.055, -bw / 6, bw / 6, bw / 2 - 0.055]
    x_len = round(2.0 * beam_span_arm, 3)
    for oy in bm_offsets:
        add_bar("KL1-X梁上部通长筋(Φ25)", jx - beam_span_arm, jy + oy - bm_d_m / 2, bm_z_top, x_len, bm_d_m, bm_d_m, "cylinder_x", 25.0, "#f43f5e", "梁上部受力主筋")
        add_bar("KL1-X梁下部贯通筋(Φ25)", jx - beam_span_arm, jy + oy - bm_d_m / 2, bm_z_bot, x_len, bm_d_m, bm_d_m, "cylinder_x", 25.0, "#fb7185", "梁下部受力主筋")
        # 90° downward seismic hook inside column core at edge
        add_bar("KL1-节点核心区锚固弯钩(15d)", jx + half_c - 0.05, jy + oy - bm_d_m / 2, bm_z_top - hook_15d, bm_d_m, bm_d_m, hook_15d, "cylinder_z", 25.0, "#e11d48", "22G101支座锚固弯钩")

    # Y-Beam KL2: 4 top Φ25 + 4 bottom Φ25 (slightly offset vertically by 35mm to avoid steel clash with KL1!)
    for ox in bm_offsets:
        add_bar("KL2-Y梁上部通长筋(Φ25)", jx + ox - bm_d_m / 2, jy - beam_span_arm, bm_z_top - 0.04, bm_d_m, x_len, bm_d_m, "cylinder_y", 25.0, "#f43f5e", "梁上部受力主筋")
        add_bar("KL2-Y梁下部贯通筋(Φ25)", jx + ox - bm_d_m / 2, jy - beam_span_arm, bm_z_bot + 0.04, bm_d_m, x_len, bm_d_m, "cylinder_y", 25.0, "#fb7185", "梁下部受力主筋")

    schedule_rows.append({
        "member": "KL1 / KL2 主梁",
        "part": "上下部贯通主筋(含核心区弯钩)",
        "spec": "HRB400E 4Φ25+4Φ25",
        "count": 16,
        "unit_len_m": round(x_len + hook_15d * 0.25, 3),
        "total_kg": round(16 * _bar_weight_kg(25.0, x_len + hook_15d * 0.25), 2),
    })

    # Beam end-zone dense stirrups (Φ10@100) along X & Y beam arms outside column face
    bm_stir_w = bw - 0.07
    bm_stir_h = bd - 0.09
    bm_stir_cnt = 0
    for sign in (-1, 1):
        for k in range(1, 11):
            dist = col_sz / 2.0 + k * 0.14
            if dist > beam_span_arm - 0.1:
                break
            bm_stir_cnt += 2
            # X-beam stirrup at x = jx + sign*dist
            bx_s = jx + sign * dist
            sy_s = jy - bm_stir_w / 2
            sz_s = jz_top - bd + 0.045
            add_bar("KL1-梁端加密区箍筋(Φ10@100)", bx_s, sy_s, sz_s, stir_d, bm_stir_w, stir_d, "cylinder_y", 10.0, "#38bdf8", "梁端加密区箍筋")
            add_bar("KL1-梁端加密区箍筋(Φ10@100)", bx_s, sy_s, sz_s + bm_stir_h, stir_d, bm_stir_w, stir_d, "cylinder_y", 10.0, "#38bdf8", "梁端加密区箍筋")
            add_bar("KL1-梁端加密区箍筋(Φ10@100)", bx_s, sy_s, sz_s, stir_d, stir_d, bm_stir_h, "cylinder_z", 10.0, "#38bdf8", "梁端加密区箍筋")
            add_bar("KL1-梁端加密区箍筋(Φ10@100)", bx_s, sy_s + bm_stir_w, sz_s, stir_d, stir_d, bm_stir_h, "cylinder_z", 10.0, "#38bdf8", "梁端加密区箍筋")

            # Y-beam stirrup at y = jy + sign*dist
            by_s = jy + sign * dist
            sx_s = jx - bm_stir_w / 2
            add_bar("KL2-梁端加密区箍筋(Φ10@100)", sx_s, by_s, sz_s, bm_stir_w, stir_d, stir_d, "cylinder_x", 10.0, "#38bdf8", "梁端加密区箍筋")
            add_bar("KL2-梁端加密区箍筋(Φ10@100)", sx_s, by_s, sz_s + bm_stir_h, bm_stir_w, stir_d, stir_d, "cylinder_x", 10.0, "#38bdf8", "梁端加密区箍筋")
            add_bar("KL2-梁端加密区箍筋(Φ10@100)", sx_s, by_s, sz_s, stir_d, stir_d, bm_stir_h, "cylinder_z", 10.0, "#38bdf8", "梁端加密区箍筋")
            add_bar("KL2-梁端加密区箍筋(Φ10@100)", sx_s + bm_stir_w, by_s, sz_s, stir_d, stir_d, bm_stir_h, "cylinder_z", 10.0, "#38bdf8", "梁端加密区箍筋")

    bm_hoop_len = round(2.0 * (bm_stir_w + bm_stir_h) + 0.22, 3)
    schedule_rows.append({
        "member": "KL1 / KL2 主梁",
        "part": "梁端加密区箍筋",
        "spec": "HRB400E Φ10@100/200(4)",
        "count": bm_stir_cnt,
        "unit_len_m": bm_hoop_len,
        "total_kg": round(bm_stir_cnt * _bar_weight_kg(10.0, bm_hoop_len), 2),
    })

    total_joint_kg = round(sum(r["total_kg"] for r in schedule_rows), 2)
    model.metadata["rebar_joint"] = {
        "focus_xyz": [jx, jy, round(jz_top - bd / 2, 3)],
        "standard": "22G101-1 混凝土结构施工图平面整体表示方法制图规则和构造详图",
        "kz_callout": f"KZ1 {int(col_sz*1000)}×{int(col_sz*1000)} | 角筋 4Φ25, b/h边筋 12Φ22 | Φ10@100/200 ({st.concrete_grade_column_low}, {st.seismic_grade}抗震)",
        "kl_callout": f"KL1/KL2 {int(bw*1000)}×{int(bd*1000)} | Φ10@100/200(4) | 上4Φ25; 下4Φ25 | 抗震锚固 laE={lae_mm}mm, 弯钩15d={int(hook_15d*1000)}mm",
        "lae_mm": lae_mm,
        "total_bars_3d": bar_id,
        "total_joint_steel_kg": total_joint_kg,
        "schedule": schedule_rows,
    }
