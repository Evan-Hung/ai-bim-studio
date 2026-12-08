"""Deterministic electrical system layout and 3D beam-tray clash detection engine.

Generates:
  - Basement HV/LV Main Substation switchgear cabinets
  - Continuous vertical strong-power busway & weak-power cable shaft risers inside core
  - Per-floor strong-power & weak-power corridor ring main cable trays + branch trays
  - Per-floor strong & weak distribution boxes adjacent to electrical vertical shaft
  - Ceiling lighting fixture grid (automatically avoiding atrium voids and core interior)
  - 3D AABB geometric clash detection between cable trays and structural beams
"""

from __future__ import annotations

from .geometry_model import AuditFinding, BIMElement, BIMModelData, ClashRecord, StoreyInfo
from .schema import BuildingSpec


def _boxes_overlap_3d(a: BIMElement, b: BIMElement, tol: float = 0.005) -> tuple[bool, float, tuple[float, float, float]]:
    """Return (overlaps, min_penetration_mm, center_xyz)."""
    ox = min(a.x1, b.x1) - max(a.x0, b.x0)
    oy = min(a.y1, b.y1) - max(a.y0, b.y0)
    oz = min(a.z1, b.z1) - max(a.z0, b.z0)
    if ox > tol and oy > tol and oz > tol:
        cx = 0.5 * (max(a.x0, b.x0) + min(a.x1, b.x1))
        cy = 0.5 * (max(a.y0, b.y0) + min(a.y1, b.y1))
        cz = 0.5 * (max(a.z0, b.z0) + min(a.z1, b.z1))
        return True, round(min(ox, oy, oz) * 1000.0, 1), (round(cx, 3), round(cy, 3), round(cz, 3))
    return False, 0.0, (0.0, 0.0, 0.0)


def generate_electrical_system(spec: BuildingSpec, model: BIMModelData) -> None:
    """Populate electrical elements and run 3D MEP-Structure clash verification."""
    el = spec.electrical
    if not el.enable_electrical:
        return

    g = spec.grid
    st = spec.structure
    cx0, cy0, cx1, cy1 = model.get_core_bounds()
    sx0, sy0, sx1, sy1 = model.get_elec_shaft_bounds()

    counter = 0

    def next_id(prefix: str) -> str:
        nonlocal counter
        counter += 1
        return f"{prefix}-{counter:04d}"

    # 1. Basement Substation (HV/LV Switchgear Cabinets in B1 or lowest floor)
    basement_storeys = [s for s in model.storeys if s.zone == "Basement"]
    substation_storey = basement_storeys[-1] if basement_storeys else model.storeys[0]
    sub_x = max(substation_storey.x0 + 2.0, cx0 - 6.0)
    sub_y = max(substation_storey.y0 + 2.0, cy0 - 3.5)
    for idx in range(4):
        model.elements.append(
            BIMElement(
                elem_id=next_id("ELC-SUB"),
                name=f"变配电室高低压柜-{idx+1:02d}",
                ifc_class="IfcElectricDistributionBoard",
                discipline="Electrical",
                category="substation",
                storey_code=substation_storey.code,
                x0=round(sub_x + idx * 1.15, 3),
                y0=round(sub_y, 3),
                z0=round(substation_storey.elevation, 3),
                dx=0.95,
                dy=1.1,
                dz=2.2,
                material="Steel_Switchgear",
                color_hex="#f59e0b",
                properties={
                    "System": "10kV/0.4kV 变配电系统",
                    "RatedPower_kVA": 1250 if idx < 2 else 1000,
                    "IPRating": "IP40",
                },
            )
        )

    # 2. Vertical Risers (Strong Power Busway + Weak Power Cable Tray) across all storeys except Roof
    active_storeys = [s for s in model.storeys if s.zone != "Roof"]
    for s in active_storeys:
        # Strong power vertical busway
        model.elements.append(
            BIMElement(
                elem_id=next_id("ELC-VBUS"),
                name=f"{s.code}-强电竖向母线槽",
                ifc_class="IfcCableCarrierSegment",
                discipline="Electrical",
                category="vertical_busway",
                storey_code=s.code,
                x0=round(sx0 + 0.35, 3),
                y0=round(sy0 + 0.35, 3),
                z0=round(s.elevation, 3),
                dx=0.35,
                dy=0.25,
                dz=round(s.height, 3),
                material="Copper_Busway",
                color_hex="#ea580c",
                properties={"System": "强电垂直主干", "Current_A": 1600, "FireResistant": True},
            )
        )
        # Weak power vertical tray
        model.elements.append(
            BIMElement(
                elem_id=next_id("ELC-VWK"),
                name=f"{s.code}-弱电智能化竖向桥架",
                ifc_class="IfcCableCarrierSegment",
                discipline="Electrical",
                category="weak_tray",
                storey_code=s.code,
                x0=round(sx0 + 1.15, 3),
                y0=round(sy0 + 0.35, 3),
                z0=round(s.elevation, 3),
                dx=0.30,
                dy=0.18,
                dz=round(s.height, 3),
                material="GalvanizedSteel_Tray",
                color_hex="#06b6d4",
                properties={"System": "弱电/消防/智能化主干", "Shielded": True},
            )
        )

        # Floor strong & weak distribution boxes mounted outside electrical shaft wall
        model.elements.append(
            BIMElement(
                elem_id=next_id("ELC-DB"),
                name=f"{s.code}-层强电配电箱(AL/AP)",
                ifc_class="IfcElectricDistributionBoard",
                discipline="Electrical",
                category="dist_box",
                storey_code=s.code,
                x0=round(sx0 + 0.25, 3),
                y0=round(cy0 - 0.55, 3),
                z0=round(s.elevation + 1.35, 3),
                dx=0.75,
                dy=0.35,
                dz=1.10,
                material="Steel_PanelBox",
                color_hex="#f97316",
                properties={"System": "楼层照明动力配电", "Voltage_V": "380/220"},
            )
        )
        model.elements.append(
            BIMElement(
                elem_id=next_id("ELC-WKDB"),
                name=f"{s.code}-层弱电机柜(IDF)",
                ifc_class="IfcElectricDistributionBoard",
                discipline="Electrical",
                category="dist_box",
                storey_code=s.code,
                x0=round(sx0 + 1.25, 3),
                y0=round(cy0 - 0.55, 3),
                z0=round(s.elevation + 1.35, 3),
                dx=0.65,
                dy=0.35,
                dz=1.00,
                material="Steel_PanelBox",
                color_hex="#0891b2",
                properties={"System": "楼层网络/安防/消防弱电"},
            )
        )

        # 3. Horizontal Strong & Weak Corridor Ring Cable Trays
        beam_soffit_z = s.elevation + s.height - st.primary_beam_depth
        if el.auto_avoid_beam_clash and not (el.simulate_clash_demo and s.code in ("L2", "L5")):
            strong_z0 = round(beam_soffit_z - el.tray_clearance_below_beam - el.strong_tray_height, 3)
            weak_z0 = round(beam_soffit_z - el.tray_clearance_below_beam - el.weak_tray_height, 3)
        else:
            # Intentional clash height overlapping primary beam soffit for demo mode
            strong_z0 = round(beam_soffit_z - 0.05, 3)
            weak_z0 = round(beam_soffit_z - 0.05, 3)

        # Ring perimeter around core (expanded outward for podium/basement to reach commercial zone)
        if s.zone in ("Basement", "Podium"):
            rx0 = round(s.x0 + g.bay_x * 0.55, 3)
            ry0 = round(s.y0 + g.bay_y * 0.55, 3)
            rx1 = round(s.x0 + s.width_x - g.bay_x * 0.55, 3)
            ry1 = round(s.y0 + s.depth_y - g.bay_y * 0.55, 3)
        else:
            rx0 = round(max(s.x0 + 2.2, cx0 - 2.6), 3)
            ry0 = round(max(s.y0 + 2.2, cy0 - 2.6), 3)
            rx1 = round(min(s.x0 + s.width_x - 2.2, cx1 + 2.6), 3)
            ry1 = round(min(s.y0 + s.depth_y - 2.2, cy1 + 2.6), 3)

        # Build 4 ring segments for strong tray + offset ring for weak tray
        sw_offset = round(el.strong_tray_width / 2 + el.weak_tray_width / 2 + el.strong_weak_spacing, 3)

        def add_tray_ring(
            prefix: str,
            label: str,
            category: str,
            color: str,
            tw: float,
            th: float,
            z0: float,
            ox0: float,
            oy0: float,
            ox1: float,
            oy1: float,
            system_name: str,
        ) -> None:
            segs = [
                ("南侧干线", ox0, oy0, ox1 - ox0, tw),
                ("北侧干线", ox0, oy1 - tw, ox1 - ox0, tw),
                ("西侧干线", ox0, oy0 + tw, tw, max(0.2, oy1 - oy0 - 2 * tw)),
                ("东侧干线", ox1 - tw, oy0 + tw, tw, max(0.2, oy1 - oy0 - 2 * tw)),
            ]
            for seg_name, x, y, dx, dy in segs:
                model.elements.append(
                    BIMElement(
                        elem_id=next_id(prefix),
                        name=f"{s.code}-{label}-{seg_name}",
                        ifc_class="IfcCableCarrierSegment",
                        discipline="Electrical",
                        category=category,
                        storey_code=s.code,
                        x0=round(x, 3),
                        y0=round(y, 3),
                        z0=z0,
                        dx=round(dx, 3),
                        dy=round(dy, 3),
                        dz=th,
                        material="GalvanizedSteel_Tray",
                        color_hex=color,
                        properties={
                            "System": system_name,
                            "TraySection_mm": f"{int(tw*1000)}x{int(th*1000)}",
                            "BottomElevation_m": z0,
                        },
                    )
                )

        add_tray_ring(
            "ELC-STR",
            "强电桥架",
            "strong_tray",
            "#ea580c",
            el.strong_tray_width,
            el.strong_tray_height,
            strong_z0,
            rx0,
            ry0,
            rx1,
            ry1,
            "强电动力照明主干桥架",
        )
        add_tray_ring(
            "ELC-WK",
            "弱电桥架",
            "weak_tray",
            "#06b6d4",
            el.weak_tray_width,
            el.weak_tray_height,
            weak_z0,
            rx0 - sw_offset,
            ry0 - sw_offset,
            rx1 + sw_offset,
            ry1 + sw_offset,
            "弱电智能化消防桥架",
        )

        # Connector branch from shaft to south ring
        conn_len = max(0.5, (cy0 - 0.2) - ry0)
        if conn_len > 0.3:
            model.elements.append(
                BIMElement(
                    elem_id=next_id("ELC-STR"),
                    name=f"{s.code}-强电竖井引出支线",
                    ifc_class="IfcCableCarrierSegment",
                    discipline="Electrical",
                    category="strong_tray",
                    storey_code=s.code,
                    x0=round(sx0 + 0.35, 3),
                    y0=round(ry0, 3),
                    z0=strong_z0,
                    dx=el.strong_tray_width,
                    dy=round(conn_len, 3),
                    dz=el.strong_tray_height,
                    material="GalvanizedSteel_Tray",
                    color_hex="#ea580c",
                    properties={"System": "强电竖井引出桥架"},
                )
            )

        # 4. Ceiling Lighting Fixture Grid (skip atrium void on podium L2+ and skip core interior)
        slab_t = (
            st.slab_thickness_basement
            if s.zone == "Basement"
            else (st.slab_thickness_podium if s.zone == "Podium" else st.slab_thickness_tower)
        )
        light_z0 = round(strong_z0 - 0.18, 3)
        bays_x = g.podium_bays_x if s.zone in ("Basement", "Podium") else g.tower_bays_x
        bays_y = g.podium_bays_y if s.zone in ("Basement", "Podium") else g.tower_bays_y
        off_x = 0 if s.zone in ("Basement", "Podium") else g.tower_offset_x
        off_y = 0 if s.zone in ("Basement", "Podium") else g.tower_offset_y

        atrium_x0 = spec.architecture.atrium_start_bay_x * g.bay_x
        atrium_x1 = (spec.architecture.atrium_start_bay_x + spec.architecture.atrium_bays_x) * g.bay_x
        atrium_y0 = spec.architecture.atrium_start_bay_y * g.bay_y
        atrium_y1 = (spec.architecture.atrium_start_bay_y + spec.architecture.atrium_bays_y) * g.bay_y

        n_per_bay = el.lighting_grid_per_bay
        for ix in range(bays_x):
            for iy in range(bays_y):
                bx0 = (off_x + ix) * g.bay_x
                by0 = (off_y + iy) * g.bay_y
                for gx in range(n_per_bay):
                    for gy in range(n_per_bay):
                        lx = bx0 + (gx + 0.5) * g.bay_x / n_per_bay
                        ly = by0 + (gy + 0.5) * g.bay_y / n_per_bay
                        # Skip inside core tube
                        if cx0 - 0.3 <= lx <= cx1 + 0.3 and cy0 - 0.3 <= ly <= cy1 + 0.3:
                            continue
                        # Skip podium atrium opening on L1-L3 (keep only roof skylight level)
                        if (
                            spec.architecture.has_atrium
                            and s.zone == "Podium"
                            and atrium_x0 <= lx <= atrium_x1
                            and atrium_y0 <= ly <= atrium_y1
                        ):
                            continue
                        model.elements.append(
                            BIMElement(
                                elem_id=next_id("ELC-LGT"),
                                name=f"{s.code}-LED节能灯盘",
                                ifc_class="IfcLightFixture",
                                discipline="Electrical",
                                category="light_fixture",
                                storey_code=s.code,
                                x0=round(lx - 0.3, 3),
                                y0=round(ly - 0.3, 3),
                                z0=light_z0,
                                dx=0.6,
                                dy=0.6,
                                dz=0.08,
                                material="LED_Luminaire",
                                color_hex="#fde047",
                                properties={
                                    "System": "一般照明系统",
                                    "Power_W": 36 if s.zone != "Basement" else 24,
                                    "ColorTemp_K": 4000,
                                },
                            )
                        )

    # 5. Deterministic 3D AABB Clash Detection: Horizontal Cable Trays vs Structural Beams
    beams_by_storey: dict[str, list[BIMElement]] = {}
    trays_by_storey: dict[str, list[BIMElement]] = {}
    for elem in model.elements:
        if elem.category in ("primary_beam", "secondary_beam"):
            beams_by_storey.setdefault(elem.storey_code, []).append(elem)
        elif elem.category in ("strong_tray", "weak_tray") and elem.dz < 0.5:
            trays_by_storey.setdefault(elem.storey_code, []).append(elem)

    clash_idx = 0
    for scode, trays in trays_by_storey.items():
        beams = beams_by_storey.get(scode, [])
        for tray in trays:
            for beam in beams:
                hit, pen_mm, (cx, cy, cz) = _boxes_overlap_3d(tray, beam)
                if hit:
                    clash_idx += 1
                    model.clashes.append(
                        ClashRecord(
                            clash_id=f"CLASH-{clash_idx:04d}",
                            storey_code=scode,
                            elem_a_id=tray.elem_id,
                            elem_a_name=tray.name,
                            elem_b_id=beam.elem_id,
                            elem_b_name=beam.name,
                            overlap_mm=pen_mm,
                            x=cx,
                            y=cy,
                            z=cz,
                            severity="FAIL",
                            description=f"{scode} 层 {tray.name} 与结构 {beam.name} 发生空间硬碰撞，穿透 {pen_mm:.1f}mm。",
                        )
                    )

    if not model.clashes:
        model.findings.append(
            AuditFinding(
                code="MEP-CLASH-01",
                discipline="Electrical",
                severity="PASS",
                title="电气桥架与结构梁三维硬碰撞检查",
                metric="0 处碰撞 (全楼扫描通过)",
                standard_ref="BIM 管线综合零碰撞控制标准",
                detail=f"自动将强弱电水平桥架布置于主梁底下方 {el.tray_clearance_below_beam*1000:.0f}mm 安全区，经全楼 3D AABB 核验无硬碰撞。",
                recommendation="建议导入 Revit/Navisworks 后叠加工艺风管与消防喷淋管做多专业深化复核。",
            )
        )
    else:
        model.findings.append(
            AuditFinding(
                code="MEP-CLASH-01",
                discipline="Electrical",
                severity="FAIL",
                title="电气桥架与结构梁三维硬碰撞检查",
                metric=f"检出 {len(model.clashes)} 处硬碰撞（已在 3D 漫游中标红）",
                standard_ref="BIM 管线综合零碰撞控制标准",
                detail=f"涉及楼层：{sorted({c.storey_code for c in model.clashes})}，最大穿透 {max(c.overlap_mm for c in model.clashes):.1f}mm。",
                recommendation="启用 auto_avoid_beam_clash=True 或将冲突桥架标高下调至梁底以下 120mm 即可一键消除。",
            )
        )
