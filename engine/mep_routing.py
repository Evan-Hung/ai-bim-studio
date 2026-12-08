"""M2: Full-Discipline MEP Routing (Electrical + HVAC Ducts + Fire Sprinkler Pipes) + AI Auto-Reroute Engine.

Features:
  - Electrical: Basement 10kV/0.4kV Substation, vertical strong busway & weak shaft, per-floor strong/weak trays,
    floor distribution boxes, and ceiling LED grid.
  - HVAC: Vertical air shaft inside core + horizontal galvanized supply main ducts (IfcDuctSegment).
  - Fire Protection: Vertical fire riser + horizontal DN100 red circular sprinkler main & branch pipes (IfcPipeSegment,
    rendered as true 3D cylinders in both WebGL and IFC4!).
  - Clash Detection & Real 3D Vertical Auto-Reroute (翻弯避让):
      * In Clash Diagnostic mode (`simulate_clash_demo=True`), fire branch pipes & trays cross HVAC main ducts /
        primary beams at colliding elevation -> detector logs exact 3D clashes & highlights pulsing red spheres.
      * In AI Auto-Reroute mode (`auto_avoid_beam_clash=True` and `simulate_clash_demo=False`), crossing branch
        pipes are deterministically split into [approach + vertical drop/jump risers + under-duct pass + return riser],
        generating real 3D offset segments (`category="mep_reroute_offset"`) that eliminate 100% of hard clashes!
"""

from __future__ import annotations

from .geometry_model import AuditFinding, BIMElement, BIMModelData, ClashRecord
from .schema import BuildingSpec


def _boxes_overlap_3d(a: BIMElement, b: BIMElement, tol: float = 0.008) -> tuple[bool, float, tuple[float, float, float]]:
    ox = min(a.x1, b.x1) - max(a.x0, b.x0)
    oy = min(a.y1, b.y1) - max(a.y0, b.y0)
    oz = min(a.z1, b.z1) - max(a.z0, b.z0)
    if ox > tol and oy > tol and oz > tol:
        cx = 0.5 * (max(a.x0, b.x0) + min(a.x1, b.x1))
        cy = 0.5 * (max(a.y0, b.y0) + min(a.y1, b.y1))
        cz = 0.5 * (max(a.z0, b.z0) + min(a.z1, b.z1))
        return True, round(min(ox, oy, oz) * 1000.0, 1), (round(cx, 3), round(cy, 3), round(cz, 3))
    return False, 0.0, (0.0, 0.0, 0.0)


def generate_full_mep_system(spec: BuildingSpec, model: BIMModelData) -> None:
    """Populate Electrical + HVAC + Fire Protection systems, execute AI auto-reroute, and run 3D clash audit."""
    el = spec.electrical
    if not el.enable_electrical:
        return

    g = spec.grid
    st = spec.structure
    cx0, cy0, cx1, cy1 = model.get_core_bounds()
    sx0, sy0, sx1, sy1 = model.get_elec_shaft_bounds()

    counter = 0
    reroute_count = 0

    def next_id(prefix: str) -> str:
        nonlocal counter
        counter += 1
        return f"{prefix}-{counter:04d}"

    # 1. Basement Main Substation (10kV/0.4kV Switchgear)
    basement_storeys = [s for s in model.storeys if s.zone == "Basement"]
    substation_storey = basement_storeys[-1] if basement_storeys else model.storeys[0]
    sub_x = max(substation_storey.x0 + 2.0, cx0 - 6.2)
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
                },
            )
        )

    active_storeys = [s for s in model.storeys if s.zone != "Roof"]
    for s in active_storeys:
        # 2. Vertical Risers inside Core Shaft (Strong Busway, Weak Tray, HVAC Air Shaft, Fire Main Riser)
        model.elements.append(
            BIMElement(
                elem_id=next_id("ELC-VBUS"),
                name=f"{s.code}-强电竖向母线槽",
                ifc_class="IfcCableCarrierSegment",
                discipline="Electrical",
                category="vertical_busway",
                storey_code=s.code,
                x0=round(sx0 + 0.30, 3),
                y0=round(sy0 + 0.30, 3),
                z0=round(s.elevation, 3),
                dx=0.35,
                dy=0.25,
                dz=round(s.height, 3),
                material="Copper_Busway",
                color_hex="#ea580c",
                properties={"System": "强电垂直主干", "Current_A": 1600},
            )
        )
        model.elements.append(
            BIMElement(
                elem_id=next_id("ELC-VWK"),
                name=f"{s.code}-弱电智能化竖向桥架",
                ifc_class="IfcCableCarrierSegment",
                discipline="Electrical",
                category="weak_tray",
                storey_code=s.code,
                x0=round(sx0 + 1.05, 3),
                y0=round(sy0 + 0.30, 3),
                z0=round(s.elevation, 3),
                dx=0.30,
                dy=0.18,
                dz=round(s.height, 3),
                material="GalvanizedSteel_Tray",
                color_hex="#06b6d4",
                properties={"System": "弱电/消防智能化竖向主干"},
            )
        )

        if el.enable_hvac_fire:
            # HVAC vertical supply shaft inside north-west side of core
            model.elements.append(
                BIMElement(
                    elem_id=next_id("HVAC-VSH"),
                    name=f"{s.code}-暖通空调主送风竖井",
                    ifc_class="IfcDuctSegment",
                    discipline="HVAC",
                    category="hvac_duct",
                    storey_code=s.code,
                    x0=round(cx0 + 0.65, 3),
                    y0=round(cy1 - 1.55, 3),
                    z0=round(s.elevation, 3),
                    dx=0.80,
                    dy=0.60,
                    dz=round(s.height, 3),
                    material="GalvanizedSteel_Duct",
                    color_hex="#6366f1",
                    properties={"System": "空调新风/送风主竖井", "Section_mm": "800x600"},
                )
            )
            # Fire vertical main riser (true cylinder!)
            model.elements.append(
                BIMElement(
                    elem_id=next_id("FIRE-VR"),
                    name=f"{s.code}-消防喷淋主立管(DN150)",
                    ifc_class="IfcPipeSegment",
                    discipline="FireProtection",
                    category="fire_pipe",
                    storey_code=s.code,
                    x0=round(cx1 - 0.95, 3),
                    y0=round(cy0 + 0.65, 3),
                    z0=round(s.elevation, 3),
                    dx=0.16,
                    dy=0.16,
                    dz=round(s.height, 3),
                    shape="cylinder_z",
                    material="SeamlessSteel_Red",
                    color_hex="#ef4444",
                    properties={"System": "自动喷水灭火系统主立管", "Diameter": "DN150"},
                )
            )

        # Floor Distribution Boxes
        model.elements.append(
            BIMElement(
                elem_id=next_id("ELC-DB"),
                name=f"{s.code}-层强电配电箱(AL/AP)",
                ifc_class="IfcElectricDistributionBoard",
                discipline="Electrical",
                category="dist_box",
                storey_code=s.code,
                x0=round(sx0 + 0.25, 3),
                y0=round(cy0 - 0.52, 3),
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
                x0=round(sx0 + 1.20, 3),
                y0=round(cy0 - 0.52, 3),
                z0=round(s.elevation + 1.35, 3),
                dx=0.65,
                dy=0.35,
                dz=1.00,
                material="Steel_PanelBox",
                color_hex="#0891b2",
                properties={"System": "楼层网络/安防/智能化弱电"},
            )
        )

        # 3. Horizontal MEP Corridor Ring Coordinates & Elevations
        beam_soffit_z = s.elevation + s.height - st.primary_beam_depth
        # Standard MEP vertical layering (电在上、风居中、水/喷淋在下):
        # In Clash Diagnostic mode, L2/L5/L8 intentionally put trays/fire pipes colliding with beams & HVAC ducts!
        in_clash_demo_floor = el.simulate_clash_demo and s.code in ("L2", "L5", "L8")

        if el.auto_avoid_beam_clash and not in_clash_demo_floor:
            strong_z0 = round(beam_soffit_z - el.tray_clearance_below_beam - el.strong_tray_height, 3)
            weak_z0 = round(beam_soffit_z - el.tray_clearance_below_beam - el.weak_tray_height, 3)
            hvac_z0 = round(beam_soffit_z - el.tray_clearance_below_beam - el.hvac_duct_height, 3)
            fire_z0 = round(hvac_z0 + 0.08, 3)  # same elevation band as HVAC so crossing branches need real 3D reroute!
        else:
            # Intentional clash with primary beam soffit & crossing HVAC duct
            strong_z0 = round(beam_soffit_z - 0.04, 3)
            weak_z0 = round(beam_soffit_z - 0.04, 3)
            hvac_z0 = round(beam_soffit_z - el.tray_clearance_below_beam - el.hvac_duct_height, 3)
            fire_z0 = round(hvac_z0 + 0.10, 3)

        if s.zone in ("Basement", "Podium"):
            rx0 = round(s.x0 + g.bay_x * 0.52, 3)
            ry0 = round(s.y0 + g.bay_y * 0.52, 3)
            rx1 = round(s.x0 + s.width_x - g.bay_x * 0.52, 3)
            ry1 = round(s.y0 + s.depth_y - g.bay_y * 0.52, 3)
        else:
            rx0 = round(max(s.x0 + 2.0, cx0 - 2.6), 3)
            ry0 = round(max(s.y0 + 2.0, cy0 - 2.6), 3)
            rx1 = round(min(s.x0 + s.width_x - 2.0, cx1 + 2.6), 3)
            ry1 = round(min(s.y0 + s.depth_y - 2.0, cy1 + 2.6), 3)

        sw_offset = round(el.strong_tray_width / 2 + el.weak_tray_width / 2 + el.strong_weak_spacing, 3)

        def add_rect_ring(
            prefix: str,
            label: str,
            disc: str,
            cat: str,
            ifc_cls: str,
            color: str,
            mat: str,
            tw: float,
            th: float,
            z0: float,
            ox0: float,
            oy0: float,
            ox1: float,
            oy1: float,
            sys_name: str,
        ) -> None:
            segs = [
                ("南干线", ox0, oy0, ox1 - ox0, tw),
                ("北干线", ox0, oy1 - tw, ox1 - ox0, tw),
                ("西干线", ox0, oy0 + tw, tw, max(0.2, oy1 - oy0 - 2 * tw)),
                ("东干线", ox1 - tw, oy0 + tw, tw, max(0.2, oy1 - oy0 - 2 * tw)),
            ]
            for seg_name, x, y, dx, dy in segs:
                model.elements.append(
                    BIMElement(
                        elem_id=next_id(prefix),
                        name=f"{s.code}-{label}-{seg_name}",
                        ifc_class=ifc_cls,
                        discipline=disc,
                        category=cat,
                        storey_code=s.code,
                        x0=round(x, 3),
                        y0=round(y, 3),
                        z0=z0,
                        dx=round(dx, 3),
                        dy=round(dy, 3),
                        dz=th,
                        material=mat,
                        color_hex=color,
                        properties={"System": sys_name, "Section_mm": f"{int(tw*1000)}x{int(th*1000)}"},
                    )
                )

        # Strong & Weak Electrical Rings
        add_rect_ring(
            "ELC-STR", "强电桥架", "Electrical", "strong_tray", "IfcCableCarrierSegment",
            "#ea580c", "GalvanizedSteel_Tray", el.strong_tray_width, el.strong_tray_height, strong_z0,
            rx0, ry0, rx1, ry1, "强电动力照明主干桥架"
        )
        add_rect_ring(
            "ELC-WK", "弱电桥架", "Electrical", "weak_tray", "IfcCableCarrierSegment",
            "#06b6d4", "GalvanizedSteel_Tray", el.weak_tray_width, el.weak_tray_height, weak_z0,
            rx0 - sw_offset, ry0 - sw_offset, rx1 + sw_offset, ry1 + sw_offset, "弱电智能化桥架"
        )

        # 4. HVAC Horizontal Main Ducts & Fire Sprinkler Circular Pipes + Real 3D Auto-Reroute Offset Jumps!
        if el.enable_hvac_fire:
            hvac_off = sw_offset + 0.72
            hx0, hy0, hx1, hy1 = rx0 + 0.65, ry0 + 0.65, rx1 - 0.65, ry1 - 0.65
            if hx1 - hx0 > 4.0 and hy1 - hy0 > 4.0:
                add_rect_ring(
                    "HVAC-DCT", "暖通主送风管", "HVAC", "hvac_duct", "IfcDuctSegment",
                    "#6366f1", "GalvanizedSteel_Duct", el.hvac_duct_width, el.hvac_duct_height, hvac_z0,
                    hx0, hy0, hx1, hy1, "集中空调送风主风管"
                )

                # Fire Sprinkler Circular Main Pipe crossing HVAC South & North ducts along Y axis (realistic MEP crossing!)
                fd = el.fire_pipe_diameter
                branch_xs = [round(hx0 + 2.4, 3), round(hx1 - 2.4, 3)]
                for b_idx, bx in enumerate(branch_xs):
                    y_start = round(ry0 - sw_offset - 0.4, 3)
                    y_end = round(hy0 + 1.8, 3)
                    duct_y0 = hy0
                    duct_y1 = round(hy0 + el.hvac_duct_width, 3)

                    if el.auto_avoid_beam_clash and not in_clash_demo_floor:
                        # REAL 3D AI AUTO-REROUTE (管综自动下翻绕行避让暖通大风管!)
                        reroute_count += 1
                        clr = 0.08
                        drop_z0 = round(hvac_z0 - clr - fd, 3)
                        jump_y0 = round(duct_y0 - 0.35, 3)
                        jump_y1 = round(duct_y1 + 0.35, 3)
                        # Segment 1: straight approach before duct
                        if jump_y0 > y_start + 0.1:
                            model.elements.append(
                                BIMElement(
                                    elem_id=next_id("FIRE-PP"),
                                    name=f"{s.code}-消防喷淋支管-{b_idx+1}前段",
                                    ifc_class="IfcPipeSegment",
                                    discipline="FireProtection",
                                    category="fire_pipe",
                                    storey_code=s.code,
                                    x0=bx, y0=y_start, z0=fire_z0,
                                    dx=fd, dy=round(jump_y0 - y_start, 3), dz=fd,
                                    shape="cylinder_y",
                                    material="SeamlessSteel_Red",
                                    color_hex="#ef4444",
                                    properties={"System": "自动喷淋支管", "Diameter": "DN100"},
                                )
                            )
                        # Segment 2: vertical drop riser (highlighted emerald-green as AI Auto-Reroute!)
                        riser_h = max(0.08, round(fire_z0 - drop_z0 + fd, 3))
                        model.elements.append(
                            BIMElement(
                                elem_id=next_id("MEP-JUMP"),
                                name=f"{s.code}-AI智能翻弯下立管-{b_idx+1}",
                                ifc_class="IfcPipeSegment",
                                discipline="FireProtection",
                                category="mep_reroute_offset",
                                storey_code=s.code,
                                x0=bx, y0=jump_y0, z0=drop_z0,
                                dx=fd, dy=fd, dz=riser_h,
                                shape="cylinder_z",
                                material="SeamlessSteel_Rerouted",
                                color_hex="#10b981",
                                properties={"System": "AI管综自动翻弯段(小管让大管)", "Clearance_mm": int(clr * 1000)},
                            )
                        )
                        # Segment 3: horizontal pass cleanly underneath HVAC main duct
                        model.elements.append(
                            BIMElement(
                                elem_id=next_id("MEP-JUMP"),
                                name=f"{s.code}-AI智能翻弯跨风管平段-{b_idx+1}",
                                ifc_class="IfcPipeSegment",
                                discipline="FireProtection",
                                category="mep_reroute_offset",
                                storey_code=s.code,
                                x0=bx, y0=jump_y0, z0=drop_z0,
                                dx=fd, dy=round(jump_y1 - jump_y0, 3), dz=fd,
                                shape="cylinder_y",
                                material="SeamlessSteel_Rerouted",
                                color_hex="#10b981",
                                properties={"System": "AI管综自动翻弯段(绕过暖通主风管)", "AvoidedElement": "暖通主送风管"},
                            )
                        )
                        # Segment 4: vertical return riser back to normal ceiling elevation
                        model.elements.append(
                            BIMElement(
                                elem_id=next_id("MEP-JUMP"),
                                name=f"{s.code}-AI智能翻弯回位立管-{b_idx+1}",
                                ifc_class="IfcPipeSegment",
                                discipline="FireProtection",
                                category="mep_reroute_offset",
                                storey_code=s.code,
                                x0=bx, y0=round(jump_y1 - fd, 3), z0=drop_z0,
                                dx=fd, dy=fd, dz=riser_h,
                                shape="cylinder_z",
                                material="SeamlessSteel_Rerouted",
                                color_hex="#10b981",
                                properties={"System": "AI管综自动翻弯回位段"},
                            )
                        )
                        # Segment 5: straight continuation past duct
                        if y_end > jump_y1 + 0.1:
                            model.elements.append(
                                BIMElement(
                                    elem_id=next_id("FIRE-PP"),
                                    name=f"{s.code}-消防喷淋支管-{b_idx+1}后段",
                                    ifc_class="IfcPipeSegment",
                                    discipline="FireProtection",
                                    category="fire_pipe",
                                    storey_code=s.code,
                                    x0=bx, y0=jump_y1, z0=fire_z0,
                                    dx=fd, dy=round(y_end - jump_y1, 3), dz=fd,
                                    shape="cylinder_y",
                                    material="SeamlessSteel_Red",
                                    color_hex="#ef4444",
                                    properties={"System": "自动喷淋支管", "Diameter": "DN100"},
                                )
                            )
                    else:
                        # Straight un-routed pipe -> intentionally collides with HVAC main duct in clash demo!
                        model.elements.append(
                            BIMElement(
                                elem_id=next_id("FIRE-PP"),
                                name=f"{s.code}-消防喷淋支管-{b_idx+1}(未翻弯)",
                                ifc_class="IfcPipeSegment",
                                discipline="FireProtection",
                                category="fire_pipe",
                                storey_code=s.code,
                                x0=bx, y0=y_start, z0=fire_z0,
                                dx=fd, dy=round(y_end - y_start, 3), dz=fd,
                                shape="cylinder_y",
                                material="SeamlessSteel_Red",
                                color_hex="#ef4444",
                                properties={"System": "自动喷淋支管(待管综优化)", "Diameter": "DN100"},
                            )
                        )

                # Horizontal East-West circular Fire Sprinkler ring header cleanly below beams
                fire_hdr_z0 = round(hvac_z0 - 0.18, 3) if not in_clash_demo_floor else fire_z0
                model.elements.append(
                    BIMElement(
                        elem_id=next_id("FIRE-HDR"),
                        name=f"{s.code}-消防喷淋环状主干管(DN100)",
                        ifc_class="IfcPipeSegment",
                        discipline="FireProtection",
                        category="fire_pipe",
                        storey_code=s.code,
                        x0=rx0, y0=round(ry1 + 0.25, 3), z0=fire_hdr_z0,
                        dx=round(rx1 - rx0, 3), dy=fd, dz=fd,
                        shape="cylinder_x",
                        material="SeamlessSteel_Red",
                        color_hex="#ef4444",
                        properties={"System": "自动喷淋环状干管", "Diameter": "DN100"},
                    )
                )

        # 5. Ceiling Lighting Fixture Grid
        light_z0 = round(min(strong_z0, hvac_z0) - 0.16, 3)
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
                        if cx0 - 0.3 <= lx <= cx1 + 0.3 and cy0 - 0.3 <= ly <= cy1 + 0.3:
                            continue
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
                                properties={"System": "一般照明系统", "Power_W": 36 if s.zone != "Basement" else 24},
                            )
                        )

    # 6. Full 3D AABB Clash Detection: (Trays + Ducts + Fire Pipes) vs (Structural Beams) + (Fire Pipes vs HVAC Ducts)
    beams_by_s: dict[str, list[BIMElement]] = {}
    ducts_by_s: dict[str, list[BIMElement]] = {}
    mep_by_s: dict[str, list[BIMElement]] = {}
    fire_by_s: dict[str, list[BIMElement]] = {}

    for elem in model.elements:
        if elem.category in ("primary_beam", "secondary_beam"):
            beams_by_s.setdefault(elem.storey_code, []).append(elem)
        elif elem.category == "hvac_duct" and elem.dz < 1.0:
            ducts_by_s.setdefault(elem.storey_code, []).append(elem)
            mep_by_s.setdefault(elem.storey_code, []).append(elem)
        elif elem.category in ("strong_tray", "weak_tray") and elem.dz < 0.5:
            mep_by_s.setdefault(elem.storey_code, []).append(elem)
        elif elem.category in ("fire_pipe", "mep_reroute_offset") and elem.shape != "cylinder_z":
            fire_by_s.setdefault(elem.storey_code, []).append(elem)
            mep_by_s.setdefault(elem.storey_code, []).append(elem)

    clash_idx = 0
    for scode, meps in mep_by_s.items():
        for m in meps:
            for b in beams_by_s.get(scode, []):
                hit, pen_mm, (cx, cy, cz) = _boxes_overlap_3d(m, b)
                if hit:
                    clash_idx += 1
                    model.clashes.append(
                        ClashRecord(
                            clash_id=f"CLASH-{clash_idx:04d}",
                            storey_code=scode,
                            elem_a_id=m.elem_id,
                            elem_a_name=m.name,
                            elem_b_id=b.elem_id,
                            elem_b_name=b.name,
                            overlap_mm=pen_mm,
                            x=cx, y=cy, z=cz,
                            severity="FAIL",
                            description=f"{scode} 层 {m.name} 与结构 {b.name} 发生机电-结构硬碰撞，穿透 {pen_mm:.1f}mm。",
                        )
                    )
        for fp in fire_by_s.get(scode, []):
            for dc in ducts_by_s.get(scode, []):
                hit, pen_mm, (cx, cy, cz) = _boxes_overlap_3d(fp, dc)
                if hit:
                    clash_idx += 1
                    model.clashes.append(
                        ClashRecord(
                            clash_id=f"CLASH-{clash_idx:04d}",
                            storey_code=scode,
                            elem_a_id=fp.elem_id,
                            elem_a_name=fp.name,
                            elem_b_id=dc.elem_id,
                            elem_b_name=dc.name,
                            overlap_mm=pen_mm,
                            x=cx, y=cy, z=cz,
                            severity="FAIL",
                            description=f"{scode} 层 {fp.name} 与暖通 {dc.name} 发生管综交叉硬碰撞，穿透 {pen_mm:.1f}mm。",
                        )
                    )

    model.metadata["mep_reroute_count"] = reroute_count

    if not model.clashes:
        model.findings.append(
            AuditFinding(
                code="MEP-CLASH-01",
                discipline="Electrical",
                severity="PASS",
                title="三专业管综三维碰撞扫描与 AI 智能翻弯",
                metric=f"0 处碰撞（已完成 {reroute_count} 处消防-暖通自动翻弯避让）",
                standard_ref="BIM 管线综合零碰撞标准（小管让大管、有压让无压）",
                detail=f"全楼强弱电桥架、暖通主风管与消防喷淋管均避让结构主梁；并在 {reroute_count} 处交叉点自动生成真实 3D 下翻管段。",
                recommendation="所有翻弯段已同步写入 IFC4 标准模型，可直接导进 Revit / Navisworks 复核。",
            )
        )
    else:
        model.findings.append(
            AuditFinding(
                code="MEP-CLASH-01",
                discipline="Electrical",
                severity="FAIL",
                title="三专业管综三维碰撞扫描与 AI 智能翻弯",
                metric=f"检出 {len(model.clashes)} 处硬碰撞（3D 视口脉冲红球标出）",
                standard_ref="BIM 管线综合零碰撞标准",
                detail=f"涉及楼层：{sorted({c.storey_code for c in model.clashes})}，最大穿透 {max(c.overlap_mm for c in model.clashes):.1f}mm。",
                recommendation="点击【AI 一键自动翻弯消碰】即可按管综避让原则生成真实三维翻弯段，实现 0 碰撞。",
            )
        )
