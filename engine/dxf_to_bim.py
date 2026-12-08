"""M5-B: Real 2D AutoCAD DXF Floor Plan Parser -> 3D IFC4 BIM Auto-Lifting Engine.

Uses ezdxf to parse real 2D CAD floor plans (.dxf):
  - Recognizes standard architectural/structural layers (COLUMN/柱, WALL/墙, SLAB/OUTLINE/板, CORE/核心筒, ATRIUM/中庭)
  - Also falls back to geometric heuristics (small closed rectangles -> Columns, long lines/walls -> Walls)
  - Extrudes multi-storey 3D BIMModelData + standard IFC4 file + BOQ summary
  - Includes a built-in generator for a clean sample AutoCAD DXF drawing (`configs/sample_commercial_floor.dxf`)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import ezdxf

from .bim_ifc_builder import export_to_ifc4
from .geometry_model import AuditFinding, BIMElement, BIMModelData, StoreyInfo


def create_sample_commercial_dxf(output_dxf_path: str | Path) -> Path:
    """Create a realistic sample AutoCAD DXF commercial-office floor plan (in meters) for immediate testing."""
    out = Path(output_dxf_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()

    for layer_name, color in [
        ("GRID", 8),
        ("SLAB_OUTLINE", 3),
        ("COLUMN", 1),
        ("WALL", 5),
        ("CORE_WALL", 6),
        ("CURTAIN_WALL", 4),
    ]:
        doc.layers.add(layer_name, color=color)

    bay = 8.4
    nx, ny = 5, 4
    w, d = nx * bay, ny * bay

    # Grid axes
    for ix in range(nx + 1):
        msp.add_line((ix * bay, -2.0), (ix * bay, d + 2.0), dxfattribs={"layer": "GRID"})
    for iy in range(ny + 1):
        msp.add_line((-2.0, iy * bay), (w + 2.0, iy * bay), dxfattribs={"layer": "GRID"})

    # Slab outline
    msp.add_lwpolyline([(0, 0), (w, 0), (w, d), (0, d)], close=True, dxfattribs={"layer": "SLAB_OUTLINE"})

    # Columns (0.8m x 0.8m) on grid
    c = 0.4
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            x, y = ix * bay, iy * bay
            if 1.5 * bay < x < 3.5 * bay and 1.2 * bay < y < 2.8 * bay:
                continue
            msp.add_lwpolyline(
                [(x - c, y - c), (x + c, y - c), (x + c, y + c), (x - c, y + c)],
                close=True,
                dxfattribs={"layer": "COLUMN"},
            )

    # Central core shear walls
    cx0, cy0, cx1, cy1 = 1.6 * bay, 1.2 * bay, 3.4 * bay, 2.8 * bay
    msp.add_line((cx0, cy0), (cx0 + 4.5, cy0), dxfattribs={"layer": "CORE_WALL"})
    msp.add_line((cx1 - 4.5, cy0), (cx1, cy0), dxfattribs={"layer": "CORE_WALL"})
    msp.add_line((cx0, cy1), (cx1, cy1), dxfattribs={"layer": "CORE_WALL"})
    msp.add_line((cx0, cy0), (cx0, cy1), dxfattribs={"layer": "CORE_WALL"})
    msp.add_line((cx1, cy0), (cx1, cy1), dxfattribs={"layer": "CORE_WALL"})

    # Interior office partition walls
    msp.add_line((bay, 0.0), (bay, 1.2 * bay), dxfattribs={"layer": "WALL"})
    msp.add_line((4 * bay, 0.0), (4 * bay, 1.2 * bay), dxfattribs={"layer": "WALL"})
    msp.add_line((bay, 2.8 * bay), (bay, d), dxfattribs={"layer": "WALL"})
    msp.add_line((4 * bay, 2.8 * bay), (4 * bay, d), dxfattribs={"layer": "WALL"})

    # Exterior curtain wall lines
    for p1, p2 in [((0, 0), (w, 0)), ((0, d), (w, d)), ((0, 0), (0, d)), ((w, 0), (w, d))]:
        msp.add_line(p1, p2, dxfattribs={"layer": "CURTAIN_WALL"})

    doc.saveas(str(out))
    return out


def lift_dxf_to_bim(
    dxf_path: str | Path,
    output_dir: str | Path,
    floors: int = 6,
    storey_height: float = 4.2,
    unit_scale: float | None = None,
) -> tuple[BIMModelData, dict[str, Any]]:
    """Parse a 2D DXF file and lift recognized columns, walls, slabs & curtain walls into a 3D IFC4 BIM model."""
    dxf_p = Path(dxf_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = ezdxf.readfile(str(dxf_p))
    msp = doc.modelspace()

    # Collect 2D primitives
    polys: list[tuple[str, list[tuple[float, float]]]] = []
    lines: list[tuple[str, tuple[float, float], tuple[float, float]]] = []
    all_pts: list[tuple[float, float]] = []

    for ent in msp:
        etype = ent.dxftype()
        layer = (ent.dxf.layer or "0").upper()
        if etype == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
            if len(pts) >= 3:
                polys.append((layer, pts))
                all_pts.extend(pts)
        elif etype == "LINE":
            p1 = (float(ent.dxf.start.x), float(ent.dxf.start.y))
            p2 = (float(ent.dxf.end.x), float(ent.dxf.end.y))
            lines.append((layer, p1, p2))
            all_pts.extend([p1, p2])

    if not all_pts:
        raise ValueError("DXF 文件中未检测到可用的 LINE 或 LWPOLYLINE 几何图元。")

    xs = [p[0] for p in all_pts]
    ys = [p[1] for p in all_pts]
    span_raw = max(max(xs) - min(xs), max(ys) - min(ys))
    # Auto-detect mm vs m (if drawing span > 500, assume millimeters -> scale 0.001)
    scale = unit_scale if unit_scale is not None else (0.001 if span_raw > 500.0 else 1.0)
    ox = min(xs) * scale
    oy = min(ys) * scale
    w_m = round((max(xs) - min(xs)) * scale, 3)
    d_m = round((max(ys) - min(ys)) * scale, 3)

    # Normalize coordinates to origin (0, 0)
    def norm(pt: tuple[float, float]) -> tuple[float, float]:
        return (round(pt[0] * scale - ox, 3), round(pt[1] * scale - oy, 3))

    parsed_cols: list[tuple[float, float, float, float]] = []
    parsed_walls: list[tuple[str, float, float, float, float]] = []
    parsed_cw: list[tuple[float, float, float, float]] = []
    slab_box: tuple[float, float, float, float] | None = None

    for layer, pts in polys:
        npts = [norm(p) for p in pts]
        px0, px1 = min(p[0] for p in npts), max(p[0] for p in npts)
        py0, py1 = min(p[1] for p in npts), max(p[1] for p in npts)
        dx, dy = round(px1 - px0, 3), round(py1 - py0, 3)
        if dx < 0.05 or dy < 0.05:
            continue
        if any(k in layer for k in ("COL", "柱")) or (0.3 <= dx <= 2.0 and 0.3 <= dy <= 2.0):
            parsed_cols.append((px0, py0, dx, dy))
        elif any(k in layer for k in ("SLAB", "OUTLINE", "板", "BOUND")) or (dx * dy > 0.35 * w_m * d_m):
            slab_box = (px0, py0, dx, dy)
        else:
            parsed_walls.append((layer, px0, py0, dx, dy))

    for layer, p1, p2 in lines:
        if any(k in layer for k in ("GRID", "AXIS", "轴", "DIM", "TEXT")):
            continue
        q1, q2 = norm(p1), norm(p2)
        dx_raw, dy_raw = abs(q2[0] - q1[0]), abs(q2[1] - q1[1])
        if max(dx_raw, dy_raw) < 0.3:
            continue
        is_cw = any(k in layer for k in ("CURTAIN", "GLASS", "幕墙", "WIN"))
        is_core = any(k in layer for k in ("CORE", "SHEAR", "剪力墙", "核心筒"))
        th = 0.08 if is_cw else (0.35 if is_core else 0.22)
        if dx_raw >= dy_raw:
            wx0, wy0 = min(q1[0], q2[0]), 0.5 * (q1[1] + q2[1]) - th / 2
            wdx, wdy = max(0.2, dx_raw), th
        else:
            wx0, wy0 = 0.5 * (q1[0] + q2[0]) - th / 2, min(q1[1], q2[1])
            wdx, wdy = th, max(0.2, dy_raw)
        if is_cw:
            parsed_cw.append((wx0, wy0, wdx, wdy))
        else:
            parsed_walls.append(("CORE" if is_core else "WALL", wx0, wy0, wdx, wdy))

    if slab_box is None:
        slab_box = (0.0, 0.0, max(10.0, w_m), max(10.0, d_m))

    model = BIMModelData(
        project_name=f"dxf_lifted_{dxf_p.stem}",
        project_title=f"CAD图纸AI自动升维BIM模型（{dxf_p.name}，{floors}层）",
    )
    model.metadata["spec"] = {
        "grid": {"bay_x": 8.4, "bay_y": 8.4, "podium_bays_x": max(3, int(round(slab_box[2] / 8.4))), "podium_bays_y": max(3, int(round(slab_box[3] / 8.4)))},
        "dxf_source": dxf_p.name,
    }
    model.metadata["core_bounds"] = (slab_box[2] * 0.35, slab_box[3] * 0.35, slab_box[2] * 0.65, slab_box[3] * 0.65)
    model.metadata["elec_shaft_bounds"] = (slab_box[2] * 0.38, slab_box[3] * 0.38, slab_box[2] * 0.45, slab_box[3] * 0.45)

    eid = 0

    def nid(pref: str) -> str:
        nonlocal eid
        eid += 1
        return f"{pref}-{eid:04d}"

    for fl in range(1, floors + 1):
        z0 = round((fl - 1) * storey_height, 3)
        scode = f"L{fl}"
        s = StoreyInfo(
            code=scode, name=f"DXF翻模地上{fl}层", zone="Tower",
            elevation=z0, height=storey_height,
            x0=slab_box[0], y0=slab_box[1], width_x=slab_box[2], depth_y=slab_box[3],
            net_gfa=round(slab_box[2] * slab_box[3], 2),
        )
        model.storeys.append(s)

        # Floor slab
        model.elements.append(
            BIMElement(
                elem_id=nid("DXF-SLAB"), name=f"{scode}-CAD识别楼板", ifc_class="IfcSlab",
                discipline="Structure", category="slab", storey_code=scode,
                x0=slab_box[0], y0=slab_box[1], z0=round(z0 - 0.15, 3),
                dx=slab_box[2], dy=slab_box[3], dz=0.15,
                material="Concrete_C35", color_hex="#cbd5e1", start_week=fl * 2, end_week=fl * 2 + 1,
            )
        )
        for cx0, cy0, cdx, cdy in parsed_cols:
            model.elements.append(
                BIMElement(
                    elem_id=nid("DXF-COL"), name=f"{scode}-CAD识别框架柱", ifc_class="IfcColumn",
                    discipline="Structure", category="column", storey_code=scode,
                    x0=cx0, y0=cy0, z0=z0, dx=cdx, dy=cdy, dz=storey_height,
                    material="Concrete_C40", color_hex="#64748b", start_week=fl * 2, end_week=fl * 2 + 1,
                )
            )
        for tag, wx0, wy0, wdx, wdy in parsed_walls:
            is_core = tag == "CORE"
            model.elements.append(
                BIMElement(
                    elem_id=nid("DXF-WALL"), name=f"{scode}-CAD识别{'核心筒剪力墙' if is_core else '建筑隔墙'}",
                    ifc_class="IfcWall", discipline="Structure" if is_core else "Architecture",
                    category="core_shear_wall" if is_core else "partition_wall", storey_code=scode,
                    x0=wx0, y0=wy0, z0=z0, dx=wdx, dy=wdy, dz=storey_height,
                    material="Concrete_C40" if is_core else "Masonry_Wall",
                    color_hex="#475569" if is_core else "#cbd5e1",
                    start_week=fl * 2 + (0 if is_core else 4), end_week=fl * 2 + (1 if is_core else 5),
                )
            )
        for gx0, gy0, gdx, gdy in parsed_cw:
            model.elements.append(
                BIMElement(
                    elem_id=nid("DXF-CW"), name=f"{scode}-CAD识别玻璃幕墙", ifc_class="IfcPlate",
                    discipline="Architecture", category="curtain_glass_tower", storey_code=scode,
                    x0=gx0, y0=gy0, z0=z0, dx=gdx, dy=gdy, dz=storey_height,
                    material="LowE_DoubleGlazing", color_hex="#0ea5e9", opacity=0.38,
                    start_week=fl * 2 + 5, end_week=fl * 2 + 6,
                )
            )

    model.findings.append(
        AuditFinding(
            code="DXF-LIFT-01", discipline="Architecture", severity="PASS",
            title="2D AutoCAD DXF 矢量识图自动升维",
            metric=f"识别柱 {len(parsed_cols)} 根/层、墙 {len(parsed_walls)} 段/层、幕墙 {len(parsed_cw)} 面/层",
            standard_ref="OpenBIM IFC4 矢量图纸语义翻模",
            detail=f"自动判定原图比例系数 {scale}，单层轮廓 {slab_box[2]:.1f}m × {slab_box[3]:.1f}m，已自动拉升 {floors} 层共 {len(model.elements)} 个 IFC4 构件。",
            recommendation="导出的 .ifc 可直接拖入 Revit / BIMBase 接续深化。",
        )
    )

    ifc_path = export_to_ifc4(model, out_dir / f"{model.project_name}.ifc")
    total_gfa = round(sum(s.net_gfa for s in model.storeys), 2)
    conc_m3 = round(sum(e.volume for e in model.elements if e.material.startswith("Concrete_")), 2)
    cw_m2 = round(sum(e.facade_area for e in model.elements if e.category == "curtain_glass_tower"), 2)
    est_cost_wan = round((total_gfa * 3250.0) / 10000.0, 2)

    summary = {
        "project_name": model.project_name,
        "project_title": model.project_title,
        "source_dxf": dxf_p.name,
        "unit_scale_detected": scale,
        "floors": floors,
        "parsed_per_floor": {"columns": len(parsed_cols), "walls": len(parsed_walls), "curtain_walls": len(parsed_cw)},
        "element_count": len(model.elements),
        "gfa_m2": total_gfa,
        "concrete_m3": conc_m3,
        "curtain_wall_m2": cw_m2,
        "estimated_cost_wan": est_cost_wan,
        "ifc_path": str(ifc_path),
    }
    return model, summary
