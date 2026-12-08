"""Deterministic Architecture & Structure BIM Builder + Standard IFC4 Exporter (V2 Flagship).

Upgrades over V1:
  - Landmark architectural facade styling: vertical metallic shading fins, illuminated roof crown,
    podium roof sky garden planters, atrium skylight glass roof, and urban CBD plaza/road/city context.
  - True 3D cylindrical solid export in IFC4 (IfcCircleProfileDef) for circular Fire Pipes & 22G101 Rebars.
  - Full compatibility with Revit / BIMBase / Navisworks / Bonsai BIM (METRE units + Pset + RGB styles).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .geometry_model import BIMElement, BIMModelData, RectVoid, StoreyInfo
from .schema import BuildingSpec
from .structural_check import compute_core_bounds, run_structural_and_code_checks


def _hex_to_rgb01(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def build_architecture_and_structure(spec: BuildingSpec) -> BIMModelData:
    """Generate deterministic architectural, structural & landmark urban context BIMModelData."""
    g = spec.grid
    lv = spec.levels
    ar = spec.architecture
    st = spec.structure

    model = BIMModelData(
        project_name=spec.project_name,
        project_title=spec.project_title,
    )

    cx0, cy0, cx1, cy1 = compute_core_bounds(spec)
    elec_shaft = (
        round(cx0 + ar.core_wall_thickness + 0.1, 3),
        round(cy0 + ar.core_wall_thickness + 0.1, 3),
        round(cx0 + ar.core_wall_thickness + 2.3, 3),
        round(cy0 + ar.core_wall_thickness + 1.6, 3),
    )
    model.metadata["core_bounds"] = (cx0, cy0, cx1, cy1)
    model.metadata["elec_shaft_bounds"] = elec_shaft
    model.metadata["spec"] = spec.model_dump()

    atrium_x0 = round(ar.atrium_start_bay_x * g.bay_x, 3)
    atrium_x1 = round((ar.atrium_start_bay_x + ar.atrium_bays_x) * g.bay_x, 3)
    atrium_y0 = round(ar.atrium_start_bay_y * g.bay_y, 3)
    atrium_y1 = round((ar.atrium_start_bay_y + ar.atrium_bays_y) * g.bay_y, 3)
    model.metadata["atrium_bounds"] = (atrium_x0, atrium_y0, atrium_x1, atrium_y1) if ar.has_atrium else None

    # 1. Storey Stack
    storeys: list[StoreyInfo] = []
    for b in range(lv.basement_floors, 0, -1):
        storeys.append(
            StoreyInfo(
                code=f"B{b}",
                name=f"地下{b}层(车库及设备层)",
                zone="Basement",
                elevation=round(-b * lv.basement_height, 3),
                height=lv.basement_height,
                x0=0.0, y0=0.0,
                width_x=spec.podium_width_x,
                depth_y=spec.podium_depth_y,
            )
        )

    cur_z = 0.0
    for p in range(1, lv.podium_floors + 1):
        storeys.append(
            StoreyInfo(
                code=f"L{p}",
                name=f"地上{p}层(商业广场裙房)",
                zone="Podium",
                elevation=round(cur_z, 3),
                height=lv.podium_height,
                x0=0.0, y0=0.0,
                width_x=spec.podium_width_x,
                depth_y=spec.podium_depth_y,
            )
        )
        cur_z += lv.podium_height

    tx0 = round(g.tower_offset_x * g.bay_x, 3)
    ty0 = round(g.tower_offset_y * g.bay_y, 3)
    for t in range(1, lv.tower_floors + 1):
        fl_num = lv.podium_floors + t
        storeys.append(
            StoreyInfo(
                code=f"L{fl_num}",
                name=f"地上{fl_num}层(甲级办公塔楼)",
                zone="Tower",
                elevation=round(cur_z, 3),
                height=lv.tower_height,
                x0=tx0, y0=ty0,
                width_x=spec.tower_width_x,
                depth_y=spec.tower_depth_y,
            )
        )
        cur_z += lv.tower_height

    storeys.append(
        StoreyInfo(
            code="RF",
            name="塔楼屋顶层(设备机房及发光塔冠)",
            zone="Roof",
            elevation=round(cur_z, 3),
            height=lv.roof_penthouse_height,
            x0=tx0, y0=ty0,
            width_x=spec.tower_width_x,
            depth_y=spec.tower_depth_y,
        )
    )
    model.storeys = storeys

    counter = 0

    def next_id(prefix: str) -> str:
        nonlocal counter
        counter += 1
        return f"{prefix}-{counter:04d}"

    def add_elem(**kwargs: Any) -> BIMElement:
        e = BIMElement(**kwargs)
        model.elements.append(e)
        return e

    # 2. Urban CBD Plaza & Surrounding City Context (visual realism for 3D cockpit)
    if ar.enable_site_context:
        pw, pd = spec.podium_width_x, spec.podium_depth_y
        # Granite commercial plaza apron
        add_elem(
            elem_id=next_id("SITE-PLZ"), name="商业广场花岗岩铺装地坪", ifc_class="IfcSlab",
            discipline="SiteContext", category="site_plaza", storey_code="L1",
            x0=-18.0, y0=-22.0, z0=-0.28, dx=round(pw + 36.0, 2), dy=round(pd + 40.0, 2), dz=0.25,
            material="Granite_Paving", color_hex="#334155",
        )
        # Main boulevard road on south & east
        add_elem(
            elem_id=next_id("SITE-RD"), name="城市主干道(南侧)", ifc_class="IfcSlab",
            discipline="SiteContext", category="site_road", storey_code="L1",
            x0=-55.0, y0=-38.0, z0=-0.32, dx=round(pw + 110.0, 2), dy=16.0, dz=0.22,
            material="Asphalt_Road", color_hex="#1e293b",
        )
        add_elem(
            elem_id=next_id("SITE-RD"), name="城市次干道(东侧)", ifc_class="IfcSlab",
            discipline="SiteContext", category="site_road", storey_code="L1",
            x0=round(pw + 18.0, 2), y0=-38.0, z0=-0.32, dx=14.0, dy=round(pd + 88.0, 2), dz=0.22,
            material="Asphalt_Road", color_hex="#1e293b",
        )
        # Stylized boulevard trees along south & west plaza edge
        tree_coords = [
            (-12.0, -14.0), (2.0, -14.0), (14.0, -14.0), (pw - 14.0, -14.0), (pw - 2.0, -14.0), (pw + 12.0, -14.0),
            (-12.0, 6.0), (-12.0, 22.0), (-12.0, 38.0), (pw + 12.0, 12.0), (pw + 12.0, 32.0),
        ]
        for tx, ty in tree_coords:
            add_elem(
                elem_id=next_id("SITE-TRK"), name="广场景观乔木树干", ifc_class="IfcBuildingElementProxy",
                discipline="SiteContext", category="site_tree", storey_code="L1",
                x0=round(tx - 0.18, 2), y0=round(ty - 0.18, 2), z0=0.0, dx=0.36, dy=0.36, dz=2.4,
                shape="cylinder_z", material="Tree_Bark", color_hex="#78350f",
            )
            add_elem(
                elem_id=next_id("SITE-CNP"), name="广场景观乔木树冠", ifc_class="IfcBuildingElementProxy",
                discipline="SiteContext", category="site_tree", storey_code="L1",
                x0=round(tx - 1.8, 2), y0=round(ty - 1.8, 2), z0=2.2, dx=3.6, dy=3.6, dz=3.2,
                shape="cylinder_z", material="Foliage_Green", color_hex="#15803d", opacity=0.92,
            )
        # Subtle low-contrast urban context massing buildings (framing the CBD skyline)
        neighbors = [
            (-62.0, -12.0, 32.0, 26.0, 38.0),
            (-60.0, 24.0, 30.0, 34.0, 52.0),
            (pw + 38.0, -8.0, 30.0, 28.0, 44.0),
            (pw + 38.0, 30.0, 28.0, 32.0, 34.0),
            (-10.0, pd + 26.0, 38.0, 24.0, 46.0),
            (36.0, pd + 28.0, 34.0, 24.0, 30.0),
        ]
        for idx_n, (nx, ny, ndx, ndy, nh) in enumerate(neighbors, 1):
            add_elem(
                elem_id=next_id("SITE-CTX"), name=f"周边城市语境配楼-{idx_n}", ifc_class="IfcBuildingElementProxy",
                discipline="SiteContext", category="city_context", storey_code="L1",
                x0=round(nx, 2), y0=round(ny, 2), z0=-0.2, dx=ndx, dy=ndy, dz=nh,
                material="Context_Massing", color_hex="#1e293b", opacity=0.42,
            )

    # 3. Raft Foundation under lowest storey
    lowest = storeys[0]
    add_elem(
        elem_id=next_id("STR-RAFT"),
        name="主体筏板基础",
        ifc_class="IfcFooting",
        discipline="Structure",
        category="raft_foundation",
        storey_code=lowest.code,
        x0=-1.5, y0=-1.5, z0=round(lowest.elevation - st.raft_thickness, 3),
        dx=round(spec.podium_width_x + 3.0, 3),
        dy=round(spec.podium_depth_y + 3.0, 3),
        dz=st.raft_thickness,
        material=f"Concrete_{st.concrete_grade_basement}",
        color_hex="#64748b",
        properties={"ConcreteGrade": st.concrete_grade_basement, "FootingType": "RAFT"},
    )

    tower_mid_idx = lv.podium_floors + lv.tower_floors // 2

    # 4. Iterate Storeys
    for s in storeys:
        if s.zone == "Roof":
            add_elem(
                elem_id=next_id("STR-SLAB"), name="塔楼屋面结构板", ifc_class="IfcSlab",
                discipline="Structure", category="slab", storey_code=s.code,
                x0=s.x0, y0=s.y0, z0=round(s.elevation - st.slab_thickness_tower, 3),
                dx=s.width_x, dy=s.depth_y, dz=st.slab_thickness_tower,
                material=f"Concrete_{st.concrete_grade_beam_slab}", color_hex="#cbd5e1",
                properties={"ConcreteGrade": st.concrete_grade_beam_slab, "SlabType": "ROOF"},
            )
            # Architectural Landmark Roof Crown & Parapet
            pt = 0.28
            ph = ar.parapet_height + (2.0 if ar.enable_architectural_fins else 0.0)
            for side, px, py, pdx, pdy in [
                ("南", s.x0, s.y0, s.width_x, pt),
                ("北", s.x0, s.y0 + s.depth_y - pt, s.width_x, pt),
                ("西", s.x0, s.y0 + pt, pt, s.depth_y - 2 * pt),
                ("东", s.x0 + s.width_x - pt, s.y0 + pt, pt, s.depth_y - 2 * pt),
            ]:
                add_elem(
                    elem_id=next_id("ARC-PAR"), name=f"塔楼屋面造型女儿墙-{side}", ifc_class="IfcWall",
                    discipline="Architecture", category="parapet", storey_code=s.code,
                    x0=round(px, 3), y0=round(py, 3), z0=s.elevation,
                    dx=round(pdx, 3), dy=round(pdy, 3), dz=ph,
                    material="AnodizedAluminum", color_hex="#334155",
                )
            if ar.enable_architectural_fins:
                # Glowing architectural roof crown ribbon (illuminated in Dusk/Night mode!)
                cz_glow = round(s.elevation + ph + 0.05, 3)
                for side, px, py, pdx, pdy in [
                    ("南", s.x0 - 0.12, s.y0 - 0.12, s.width_x + 0.24, 0.22),
                    ("北", s.x0 - 0.12, s.y0 + s.depth_y - 0.10, s.width_x + 0.24, 0.22),
                    ("西", s.x0 - 0.12, s.y0, 0.22, s.depth_y),
                    ("东", s.x0 + s.width_x - 0.10, s.y0, 0.22, s.depth_y),
                ]:
                    add_elem(
                        elem_id=next_id("ARC-CRN"), name=f"地标屋顶发光塔冠灯带-{side}", ifc_class="IfcLightFixture",
                        discipline="Architecture", category="crown_light", storey_code=s.code,
                        x0=round(px, 3), y0=round(py, 3), z0=cz_glow,
                        dx=round(pdx, 3), dy=round(pdy, 3), dz=0.48,
                        material="LED_Crown", color_hex="#38bdf8",
                    )

            wt = ar.core_wall_thickness
            for side, px, py, pdx, pdy in [
                ("南", cx0, cy0, cx1 - cx0, wt),
                ("北", cx0, cy1 - wt, cx1 - cx0, wt),
                ("西", cx0, cy0 + wt, wt, cy1 - cy0 - 2 * wt),
                ("东", cx1 - wt, cy0 + wt, wt, cy1 - cy0 - 2 * wt),
            ]:
                add_elem(
                    elem_id=next_id("ARC-PENT"), name=f"屋顶设备机房墙-{side}", ifc_class="IfcWall",
                    discipline="Architecture", category="core_shear_wall", storey_code=s.code,
                    x0=round(px, 3), y0=round(py, 3), z0=s.elevation,
                    dx=round(pdx, 3), dy=round(pdy, 3), dz=lv.roof_penthouse_height,
                    material="Concrete_C35", color_hex="#475569",
                )
            add_elem(
                elem_id=next_id("STR-SLAB"), name="屋顶机房顶板", ifc_class="IfcSlab",
                discipline="Structure", category="slab", storey_code=s.code,
                x0=cx0, y0=cy0, z0=round(s.elevation + lv.roof_penthouse_height, 3),
                dx=round(cx1 - cx0, 3), dy=round(cy1 - cy0, 3), dz=0.18,
                material="Concrete_C35", color_hex="#cbd5e1",
            )
            continue

        if s.zone == "Basement":
            col_sz = st.column_size_basement
            slab_t = st.slab_thickness_basement
            col_grade = st.concrete_grade_column_low
            ix_range = range(0, g.podium_bays_x + 1)
            iy_range = range(0, g.podium_bays_y + 1)
            bay_x_range = range(0, g.podium_bays_x)
            bay_y_range = range(0, g.podium_bays_y)
        elif s.zone == "Podium":
            col_sz = st.column_size_podium
            slab_t = st.slab_thickness_podium
            col_grade = st.concrete_grade_column_low
            ix_range = range(0, g.podium_bays_x + 1)
            iy_range = range(0, g.podium_bays_y + 1)
            bay_x_range = range(0, g.podium_bays_x)
            bay_y_range = range(0, g.podium_bays_y)
        else:
            fl_num = int(s.code[1:])
            col_sz = st.column_size_tower_low if fl_num <= tower_mid_idx else st.column_size_tower_high
            slab_t = st.slab_thickness_tower
            col_grade = st.concrete_grade_column_low if fl_num <= tower_mid_idx else st.concrete_grade_column_high
            ix_range = range(g.tower_offset_x, g.tower_offset_x + g.tower_bays_x + 1)
            iy_range = range(g.tower_offset_y, g.tower_offset_y + g.tower_bays_y + 1)
            bay_x_range = range(g.tower_offset_x, g.tower_offset_x + g.tower_bays_x)
            bay_y_range = range(g.tower_offset_y, g.tower_offset_y + g.tower_bays_y)

        # Floor Slab
        voids: list[RectVoid] = []
        if s.zone == "Podium" and ar.has_atrium and s.code != "L1":
            voids.append(RectVoid(name=f"{s.code}-商业中庭挑空洞口", x0=atrium_x0, y0=atrium_y0, x1=atrium_x1, y1=atrium_y1))
        if s.zone == "Tower":
            voids.append(
                RectVoid(
                    name=f"{s.code}-核心筒电梯及管井洞口",
                    x0=round(cx0 + ar.core_wall_thickness, 3),
                    y0=round(cy0 + ar.core_wall_thickness, 3),
                    x1=round(cx1 - ar.core_wall_thickness, 3),
                    y1=round(cy1 - ar.core_wall_thickness, 3),
                )
            )

        slab_elem = add_elem(
            elem_id=next_id("STR-SLAB"), name=f"{s.code}-现浇钢筋混凝土楼板", ifc_class="IfcSlab",
            discipline="Structure", category="slab", storey_code=s.code,
            x0=s.x0, y0=s.y0, z0=round(s.elevation - slab_t, 3) if s.code != lowest.code else round(s.elevation, 3),
            dx=s.width_x, dy=s.depth_y, dz=slab_t,
            material=f"Concrete_{st.concrete_grade_beam_slab}", color_hex="#cbd5e1", voids=voids,
            properties={"ConcreteGrade": st.concrete_grade_beam_slab, "Thickness_mm": int(slab_t * 1000)},
        )
        s.net_gfa = round(slab_elem.net_plan_area, 2)

        # Podium Roof Terrace + Sky Garden Planters
        if s.zone == "Podium" and s.code == f"L{lv.podium_floors}":
            podium_roof_z = round(s.elevation + s.height - st.slab_thickness_podium, 3)
            roof_voids = [RectVoid(name="塔楼穿透洞口", x0=tx0, y0=ty0, x1=round(tx0 + spec.tower_width_x, 3), y1=round(ty0 + spec.tower_depth_y, 3))]
            add_elem(
                elem_id=next_id("STR-SLAB"), name="商业裙房屋面露台板", ifc_class="IfcSlab",
                discipline="Structure", category="slab", storey_code=s.code,
                x0=0.0, y0=0.0, z0=podium_roof_z, dx=spec.podium_width_x, dy=spec.podium_depth_y, dz=st.slab_thickness_podium,
                material=f"Concrete_{st.concrete_grade_beam_slab}", color_hex="#94a3b8", voids=roof_voids,
            )
            pt = 0.25
            for side, px, py, pdx, pdy in [
                ("南", 0.0, 0.0, spec.podium_width_x, pt),
                ("北", 0.0, spec.podium_depth_y - pt, spec.podium_width_x, pt),
                ("西", 0.0, pt, pt, spec.podium_depth_y - 2 * pt),
                ("东", spec.podium_width_x - pt, pt, pt, spec.podium_depth_y - 2 * pt),
            ]:
                add_elem(
                    elem_id=next_id("ARC-PAR"), name=f"裙房屋面女儿墙-{side}", ifc_class="IfcWall",
                    discipline="Architecture", category="parapet", storey_code=s.code,
                    x0=round(px, 3), y0=round(py, 3), z0=round(s.elevation + s.height, 3),
                    dx=round(pdx, 3), dy=round(pdy, 3), dz=ar.parapet_height,
                    material="Concrete_C30", color_hex="#64748b",
                )
            if ar.enable_architectural_fins:
                # Lush podium rooftop sky-garden greenery strips around tower base
                rz_top = round(s.elevation + s.height, 3)
                for g_side, gx, gy, gdx, gdy in [
                    ("南露台空中花园", 1.8, 1.4, spec.podium_width_x - 3.6, max(1.5, ty0 - 2.6)),
                    ("北露台空中花园", 1.8, ty0 + spec.tower_depth_y + 1.2, spec.podium_width_x - 3.6, max(1.5, spec.podium_depth_y - (ty0 + spec.tower_depth_y) - 2.6)),
                    ("西露台空中花园", 1.4, ty0, max(1.5, tx0 - 2.6), spec.tower_depth_y),
                    ("东露台空中花园", tx0 + spec.tower_width_x + 1.2, ty0, max(1.5, spec.podium_width_x - (tx0 + spec.tower_width_x) - 2.6), spec.tower_depth_y),
                ]:
                    if gdx > 1.2 and gdy > 1.2:
                        add_elem(
                            elem_id=next_id("ARC-GRD"), name=f"裙房{g_side}绿化带", ifc_class="IfcSlab",
                            discipline="Architecture", category="sky_garden", storey_code=s.code,
                            x0=round(gx, 2), y0=round(gy, 2), z0=rz_top, dx=round(gdx, 2), dy=round(gdy, 2), dz=0.35,
                            material="Roof_Greenery", color_hex="#16a34a",
                        )

        # Atrium Guardrails & Escalators
        if s.zone == "Podium" and ar.has_atrium and s.code != "L1":
            rg_t, rg_h = 0.12, 1.15
            for side, rx, ry, rdx, rdy in [
                ("南", atrium_x0, atrium_y0 - rg_t, atrium_x1 - atrium_x0, rg_t),
                ("北", atrium_x0, atrium_y1, atrium_x1 - atrium_x0, rg_t),
                ("西", atrium_x0 - rg_t, atrium_y0, rg_t, atrium_y1 - atrium_y0),
                ("东", atrium_x1, atrium_y0, rg_t, atrium_y1 - atrium_y0),
            ]:
                add_elem(
                    elem_id=next_id("ARC-RAIL"), name=f"{s.code}-中庭玻璃栏板-{side}", ifc_class="IfcRailing",
                    discipline="Architecture", category="railing", storey_code=s.code,
                    x0=round(rx, 3), y0=round(ry, 3), z0=s.elevation,
                    dx=round(rdx, 3), dy=round(rdy, 3), dz=rg_h,
                    material="TemperedGlass_15mm", color_hex="#38bdf8", opacity=0.48,
                )
        if s.zone == "Podium" and ar.has_atrium and s.code != f"L{lv.podium_floors}":
            esc_steps = 6
            esc_len = min(8.0, (atrium_x1 - atrium_x0) * 0.45)
            esc_x0, esc_y0 = round(atrium_x0 + 1.5, 3), round(atrium_y0 + 1.2, 3)
            for k in range(esc_steps):
                add_elem(
                    elem_id=next_id("ARC-ESC"), name=f"{s.code}-商业中庭自动扶梯段-{k+1}", ifc_class="IfcStair",
                    discipline="Architecture", category="escalator_stair", storey_code=s.code,
                    x0=round(esc_x0 + k * (esc_len / esc_steps), 3), y0=esc_y0,
                    z0=round(s.elevation + k * (s.height / esc_steps), 3),
                    dx=round(esc_len / esc_steps + 0.15, 3), dy=1.2, dz=round(s.height / esc_steps, 3),
                    material="BrushedSteel", color_hex="#94a3b8",
                )

        # Columns
        for ix in ix_range:
            for iy in iy_range:
                px, py = ix * g.bay_x, iy * g.bay_y
                if cx0 + 0.2 < px < cx1 - 0.2 and cy0 + 0.2 < py < cy1 - 0.2:
                    continue
                if s.zone == "Podium" and ar.has_atrium and atrium_x0 + 0.2 < px < atrium_x1 - 0.2 and atrium_y0 + 0.2 < py < atrium_y1 - 0.2:
                    continue
                add_elem(
                    elem_id=next_id("STR-COL"), name=f"{s.code}-框架柱-X{ix+1}Y{iy+1}", ifc_class="IfcColumn",
                    discipline="Structure", category="column", storey_code=s.code,
                    x0=round(px - col_sz / 2, 3), y0=round(py - col_sz / 2, 3), z0=s.elevation,
                    dx=col_sz, dy=col_sz, dz=s.height,
                    material=f"Concrete_{col_grade}", color_hex="#64748b",
                    properties={"ConcreteGrade": col_grade, "Section_mm": f"{int(col_sz*1000)}x{int(col_sz*1000)}", "GridAxis": f"X{ix+1}-Y{iy+1}"},
                )

        # Core Tube Shear Walls
        wt = ar.core_wall_thickness
        lobby_w = min(3.6, (cx1 - cx0) * 0.28)
        lobby_x0 = round(0.5 * (cx0 + cx1) - lobby_w / 2, 3)
        lobby_x1 = round(0.5 * (cx0 + cx1) + lobby_w / 2, 3)
        for side, wx, wy, wdx, wdy in [
            ("南左", cx0, cy0, max(0.5, lobby_x0 - cx0), wt),
            ("南右", lobby_x1, cy0, max(0.5, cx1 - lobby_x1), wt),
            ("北", cx0, cy1 - wt, cx1 - cx0, wt),
            ("西", cx0, cy0 + wt, wt, cy1 - cy0 - 2 * wt),
            ("东", cx1 - wt, cy0 + wt, wt, cy1 - cy0 - 2 * wt),
        ]:
            add_elem(
                elem_id=next_id("STR-CORE"), name=f"{s.code}-核心筒剪力墙-{side}", ifc_class="IfcWall",
                discipline="Structure", category="core_shear_wall", storey_code=s.code,
                x0=round(wx, 3), y0=round(wy, 3), z0=s.elevation, dx=round(wdx, 3), dy=round(wdy, 3), dz=s.height,
                material=f"Concrete_{col_grade}", color_hex="#475569",
                properties={"ConcreteGrade": col_grade, "Thickness_mm": int(wt * 1000)},
            )

        # Primary & Secondary Structural Beams
        pb_z0 = round(s.elevation + s.height - st.primary_beam_depth, 3)
        pb_h = round(st.primary_beam_depth - slab_t, 3)
        sb_z0 = round(s.elevation + s.height - st.secondary_beam_depth, 3)
        sb_h = round(st.secondary_beam_depth - slab_t, 3)

        for iy in iy_range:
            by = iy * g.bay_y
            for ix in bay_x_range:
                mid_x = (ix + 0.5) * g.bay_x
                if cx0 + 0.2 < mid_x < cx1 - 0.2 and cy0 + 0.2 < by < cy1 - 0.2:
                    continue
                if s.zone == "Podium" and ar.has_atrium and s.code != f"L{lv.podium_floors}" and atrium_x0 + 0.2 < mid_x < atrium_x1 - 0.2 and atrium_y0 + 0.2 < by < atrium_y1 - 0.2:
                    continue
                add_elem(
                    elem_id=next_id("STR-BMX"), name=f"{s.code}-X向框架主梁-Y{iy+1}", ifc_class="IfcBeam",
                    discipline="Structure", category="primary_beam", storey_code=s.code,
                    x0=round(ix * g.bay_x + col_sz / 2, 3), y0=round(by - st.primary_beam_width / 2, 3), z0=pb_z0,
                    dx=round(g.bay_x - col_sz, 3), dy=st.primary_beam_width, dz=pb_h,
                    material=f"Concrete_{st.concrete_grade_beam_slab}", color_hex="#7c8a99",
                    properties={"ConcreteGrade": st.concrete_grade_beam_slab, "Section_mm": f"{int(st.primary_beam_width*1000)}x{int(st.primary_beam_depth*1000)}", "SoffitElevation_m": pb_z0},
                )

        for ix in ix_range:
            bx = ix * g.bay_x
            for iy in bay_y_range:
                mid_y = (iy + 0.5) * g.bay_y
                if cx0 + 0.2 < bx < cx1 - 0.2 and cy0 + 0.2 < mid_y < cy1 - 0.2:
                    continue
                if s.zone == "Podium" and ar.has_atrium and s.code != f"L{lv.podium_floors}" and atrium_x0 + 0.2 < bx < atrium_x1 - 0.2 and atrium_y0 + 0.2 < mid_y < atrium_y1 - 0.2:
                    continue
                add_elem(
                    elem_id=next_id("STR-BMY"), name=f"{s.code}-Y向框架主梁-X{ix+1}", ifc_class="IfcBeam",
                    discipline="Structure", category="primary_beam", storey_code=s.code,
                    x0=round(bx - st.primary_beam_width / 2, 3), y0=round(iy * g.bay_y + col_sz / 2, 3), z0=pb_z0,
                    dx=st.primary_beam_width, dy=round(g.bay_y - col_sz, 3), dz=pb_h,
                    material=f"Concrete_{st.concrete_grade_beam_slab}", color_hex="#7c8a99",
                    properties={"ConcreteGrade": st.concrete_grade_beam_slab, "Section_mm": f"{int(st.primary_beam_width*1000)}x{int(st.primary_beam_depth*1000)}", "SoffitElevation_m": pb_z0},
                )

        for ix in bay_x_range:
            for iy in bay_y_range:
                mid_x, mid_y = (ix + 0.5) * g.bay_x, (iy + 0.5) * g.bay_y
                if cx0 - 0.1 <= mid_x <= cx1 + 0.1 and cy0 - 0.1 <= mid_y <= cy1 + 0.1:
                    continue
                if s.zone == "Podium" and ar.has_atrium and s.code != f"L{lv.podium_floors}" and atrium_x0 <= mid_x <= atrium_x1 and atrium_y0 <= mid_y <= atrium_y1:
                    continue
                add_elem(
                    elem_id=next_id("STR-SBM"), name=f"{s.code}-次梁", ifc_class="IfcBeam",
                    discipline="Structure", category="secondary_beam", storey_code=s.code,
                    x0=round(ix * g.bay_x + st.primary_beam_width / 2, 3), y0=round(mid_y - st.secondary_beam_width / 2, 3), z0=sb_z0,
                    dx=round(g.bay_x - st.primary_beam_width, 3), dy=st.secondary_beam_width, dz=sb_h,
                    material=f"Concrete_{st.concrete_grade_beam_slab}", color_hex="#94a3b8",
                )

        # Exterior Envelope
        if s.zone == "Basement":
            bwt = ar.basement_wall_thickness
            for side, wx, wy, wdx, wdy in [
                ("南", 0.0, -bwt / 2, spec.podium_width_x, bwt),
                ("北", 0.0, spec.podium_depth_y - bwt / 2, spec.podium_width_x, bwt),
                ("西", -bwt / 2, 0.0, bwt, spec.podium_depth_y),
                ("东", spec.podium_width_x - bwt / 2, 0.0, bwt, spec.podium_depth_y),
            ]:
                add_elem(
                    elem_id=next_id("STR-BWALL"), name=f"{s.code}-地下室挡土外墙-{side}", ifc_class="IfcWall",
                    discipline="Structure", category="basement_wall", storey_code=s.code,
                    x0=round(wx, 3), y0=round(wy, 3), z0=s.elevation, dx=round(wdx, 3), dy=round(wdy, 3), dz=s.height,
                    material=f"Concrete_{st.concrete_grade_basement}", color_hex="#475569",
                )
        else:
            gt = 0.06
            spandrel_h = 0.85 if s.zone == "Tower" else 0.72
            glass_h = round(s.height - spandrel_h, 3)
            glass_color = "#0ea5e9" if s.zone == "Tower" else "#38bdf8"
            glass_cat = "curtain_glass_tower" if s.zone == "Tower" else "curtain_glass_podium"
            spandrel_color = "#1e293b" if s.zone == "Tower" else "#334155"

            for fname, fx, fy, fdx, fdy, is_x_run, out_sign in [
                ("南立面", s.x0, s.y0 - gt, s.width_x, gt, True, -1),
                ("北立面", s.x0, s.y0 + s.depth_y, s.width_x, gt, True, 1),
                ("西立面", s.x0 - gt, s.y0, gt, s.depth_y, False, -1),
                ("东立面", s.x0 + s.width_x, s.y0, gt, s.depth_y, False, 1),
            ]:
                add_elem(
                    elem_id=next_id("ARC-CW"), name=f"{s.code}-Low-E玻璃幕墙-{fname}", ifc_class="IfcPlate",
                    discipline="Architecture", category=glass_cat, storey_code=s.code,
                    x0=round(fx, 3), y0=round(fy, 3), z0=s.elevation, dx=round(fdx, 3), dy=round(fdy, 3), dz=glass_h,
                    material="LowE_DoubleGlazing", color_hex=glass_color, opacity=0.38,
                    properties={"System": "单元式双银Low-E玻璃幕墙", "UValue_W_m2K": 1.65},
                )
                add_elem(
                    elem_id=next_id("ARC-SPN"), name=f"{s.code}-幕墙层间金属铝板带-{fname}", ifc_class="IfcMember",
                    discipline="Architecture", category="curtain_mullion", storey_code=s.code,
                    x0=round(fx, 3), y0=round(fy, 3), z0=round(s.elevation + glass_h, 3),
                    dx=round(fdx, 3), dy=round(fdy, 3), dz=spandrel_h,
                    material="AnodizedAluminum", color_hex=spandrel_color,
                )
                span_len = fdx if is_x_run else fdy
                step = max(ar.curtain_wall_mullion_spacing, g.bay_x / 3.0)
                n_mull = max(2, int(round(span_len / step)))
                for m_i in range(n_mull + 1):
                    pos = m_i * (span_len / n_mull)
                    # Prominent outward shading metallic fins on Tower when enabled!
                    is_fin = ar.enable_architectural_fins and s.zone == "Tower" and (m_i % 2 == 0)
                    fin_depth = 0.42 if is_fin else 0.14
                    fin_col = "#94a3b8" if is_fin else "#334155"
                    if is_x_run:
                        mx = fx + pos - 0.04
                        my = fy - fin_depth + 0.06 if out_sign < 0 else fy
                        mdx, mdy = 0.08, fin_depth
                    else:
                        mx = fx - fin_depth + 0.06 if out_sign < 0 else fx
                        my = fy + pos - 0.04
                        mdx, mdy = fin_depth, 0.08
                    add_elem(
                        elem_id=next_id("ARC-FIN" if is_fin else "ARC-MUL"),
                        name=f"{s.code}-{'建筑遮阳金属鳍片' if is_fin else '幕墙竖挺'}-{fname}",
                        ifc_class="IfcMember",
                        discipline="Architecture",
                        category="arch_fin" if is_fin else "curtain_mullion",
                        storey_code=s.code,
                        x0=round(mx, 3), y0=round(my, 3), z0=s.elevation,
                        dx=mdx, dy=mdy, dz=s.height,
                        material="ChampagneAluminum" if is_fin else "AnodizedAluminum",
                        color_hex=fin_col,
                    )

        if s.code == "L1":
            can_w = min(2.6 * g.bay_x, spec.podium_width_x * 0.44)
            can_x0 = round(0.5 * spec.podium_width_x - can_w / 2, 3)
            add_elem(
                elem_id=next_id("ARC-CAN"), name="主入口悬挑钢结构玻璃雨棚", ifc_class="IfcSlab",
                discipline="Architecture", category="canopy", storey_code="L1",
                x0=can_x0, y0=round(-ar.entrance_canopy_depth, 3), z0=round(lv.podium_height - 0.55, 3),
                dx=round(can_w, 3), dy=ar.entrance_canopy_depth, dz=0.38,
                material="SteelGlass_Canopy", color_hex="#0284c7", opacity=0.72,
            )

    model.findings.extend(run_structural_and_code_checks(spec))
    return model


def export_to_ifc4(model: BIMModelData, output_ifc_path: str | Path) -> Path:
    """Export BIMModelData (excluding visual-only SiteContext) to a Revit/BIMBase-compatible IFC4 file."""
    import ifcopenshell
    import ifcopenshell.api
    import ifcopenshell.guid

    out_path = Path(output_ifc_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    f = ifcopenshell.api.run("project.create_file", version="IFC4")
    project = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcProject", name=model.project_title)
    ifcopenshell.api.run("unit.assign_unit", f, length={"is_metric": True, "raw": "METERS"})

    ctx_model = ifcopenshell.api.run("context.add_context", f, context_type="Model")
    ctx_body = ifcopenshell.api.run(
        "context.add_context", f, context_type="Model", context_identifier="Body",
        target_view="MODEL_VIEW", parent=ctx_model,
    )

    site = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcSite", name="商业综合体建设用地")
    building = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuilding", name=model.project_title)
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=project, products=[site])
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=site, products=[building])

    storey_map: dict[str, Any] = {}
    for s in model.storeys:
        st_ent = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name=f"{s.code}_{s.name}")
        st_ent.Elevation = float(s.elevation)
        ifcopenshell.api.run("aggregate.assign_object", f, relating_object=building, products=[st_ent])
        storey_map[s.code] = st_ent

    style_cache: dict[tuple[str, float], Any] = {}
    material_cache: dict[str, Any] = {}
    dir_z = f.createIfcDirection((0.0, 0.0, 1.0))
    dir_x = f.createIfcDirection((1.0, 0.0, 0.0))
    dir_y = f.createIfcDirection((0.0, 1.0, 0.0))

    def get_surface_style(hex_color: str, opacity: float) -> Any:
        key = (hex_color, round(opacity, 2))
        if key not in style_cache:
            r, g, b = _hex_to_rgb01(hex_color)
            rgb = f.createIfcColourRgb(None, r, g, b)
            rendering = f.createIfcSurfaceStyleRendering(
                SurfaceColour=rgb,
                Transparency=max(0.0, min(0.95, 1.0 - opacity)),
                ReflectanceMethod="NOTDEFINED",
            )
            style_cache[key] = f.createIfcSurfaceStyle(f"Style_{hex_color.lstrip('#')}", "BOTH", [rendering])
        return style_cache[key]

    def get_material(mat_name: str) -> Any:
        if mat_name not in material_cache:
            material_cache[mat_name] = f.createIfcMaterial(mat_name)
        return material_cache[mat_name]

    def make_solid_representation(elem: BIMElement) -> Any:
        style = get_surface_style(elem.color_hex, elem.opacity)
        if elem.shape == "cylinder_z":
            rad = max(0.004, 0.25 * (elem.dx + elem.dy))
            prof = f.createIfcCircleProfileDef("AREA", None, f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((elem.dx / 2.0, elem.dy / 2.0)), None), float(rad))
            pos = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)), dir_z, dir_x)
            solid = f.createIfcExtrudedAreaSolid(prof, pos, dir_z, float(elem.dz))
        elif elem.shape == "cylinder_x":
            rad = max(0.004, 0.25 * (elem.dy + elem.dz))
            prof = f.createIfcCircleProfileDef("AREA", None, f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None), float(rad))
            pos = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, elem.dy / 2.0, elem.dz / 2.0)), dir_x, dir_y)
            solid = f.createIfcExtrudedAreaSolid(prof, pos, dir_z, float(elem.dx))
        elif elem.shape == "cylinder_y":
            rad = max(0.004, 0.25 * (elem.dx + elem.dz))
            prof = f.createIfcCircleProfileDef("AREA", None, f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None), float(rad))
            pos = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((elem.dx / 2.0, 0.0, elem.dz / 2.0)), dir_y, dir_z)
            solid = f.createIfcExtrudedAreaSolid(prof, pos, dir_z, float(elem.dy))
        else:
            prof = f.createIfcRectangleProfileDef("AREA", None, f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((elem.dx / 2.0, elem.dy / 2.0)), None), float(elem.dx), float(elem.dy))
            pos = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)), dir_z, dir_x)
            solid = f.createIfcExtrudedAreaSolid(prof, pos, dir_z, float(elem.dz))
        f.createIfcStyledItem(solid, [style], None)
        return f.createIfcShapeRepresentation(ctx_body, "Body", "SweptSolid", [solid])

    storey_products: dict[str, list[Any]] = {s.code: [] for s in model.storeys}
    material_products: dict[str, list[Any]] = {}
    class_products: dict[str, list[Any]] = {}

    # GB 50500-2013 Chinese BOQ Classification System for Glodon/Pinming/Cost Software interoperability
    gb_system = f.createIfcClassification(
        Source="中华人民共和国住房和城乡建设部",
        Edition="GB 50500-2013",
        Name="建设工程工程量清单计价规范",
    )
    GB_CODE_MAP = {
        "raft_foundation": ("010501003", "满堂基础(筏板)"),
        "column": ("010502001", "矩形柱"),
        "primary_beam": ("010503002", "矩形梁(主梁)"),
        "secondary_beam": ("010503002", "矩形梁(次梁)"),
        "core_shear_wall": ("010504001", "直形墙(核心筒剪力墙)"),
        "basement_wall": ("010504001", "直形墙(地下室挡土墙)"),
        "slab": ("010505001", "有梁板"),
        "parapet": ("010504001", "女儿墙"),
        "curtain_glass_tower": ("010809001", "带骨架幕墙(塔楼)"),
        "curtain_glass_podium": ("010809001", "带骨架幕墙(裙房)"),
        "strong_tray": ("030411001", "强电桥架"),
        "weak_tray": ("030502001", "弱电智能化桥架"),
        "vertical_busway": ("030408001", "密集型母线槽"),
        "hvac_duct": ("030702001", "镀锌薄钢板通风管道"),
        "fire_pipe": ("030901001", "自动喷淋镀锌钢管"),
        "mep_reroute_offset": ("030901001", "管综智能翻弯管段"),
        "dist_box": ("030404017", "配电箱(柜)"),
        "substation": ("030401001", "变配电高低压开关柜"),
        "light_fixture": ("030412001", "LED普通灯具"),
        "rebar_22g101": ("010515001", "现浇构件钢筋(HRB400E)"),
        "iot_sensor": ("030505001", "数字孪生IoT监测传感器"),
    }
    QTO_NAME_MAP = {
        "IfcColumn": "Qto_ColumnBaseQuantities",
        "IfcBeam": "Qto_BeamBaseQuantities",
        "IfcSlab": "Qto_SlabBaseQuantities",
        "IfcWall": "Qto_WallBaseQuantities",
        "IfcFooting": "Qto_FootingBaseQuantities",
        "IfcPlate": "Qto_PlateBaseQuantities",
        "IfcCableCarrierSegment": "Qto_CableCarrierSegmentBaseQuantities",
        "IfcDuctSegment": "Qto_DuctSegmentBaseQuantities",
        "IfcPipeSegment": "Qto_PipeSegmentBaseQuantities",
    }
    COMMON_PSET_MAP = {
        "IfcColumn": "Pset_ColumnCommon",
        "IfcBeam": "Pset_BeamCommon",
        "IfcSlab": "Pset_SlabCommon",
        "IfcWall": "Pset_WallCommon",
    }

    for elem in model.elements:
        if elem.discipline in ("SiteContext", "ConstructionSite"):
            continue
        if elem.dx <= 1e-4 or elem.dy <= 1e-4 or elem.dz <= 1e-4:
            continue
        ent = f.create_entity(
            elem.ifc_class,
            GlobalId=ifcopenshell.guid.new(),
            Name=elem.name,
            Description=f"{elem.discipline}|{elem.category}",
            ObjectType=elem.category,
            Tag=elem.elem_id,
        )
        loc_axis = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((float(elem.x0), float(elem.y0), float(elem.z0))), dir_z, dir_x)
        ent.ObjectPlacement = f.createIfcLocalPlacement(None, loc_axis)
        ent.Representation = f.createIfcProductDefinitionShape(None, None, [make_solid_representation(elem)])

        for v in elem.voids:
            vdx, vdy = v.x1 - v.x0, v.y1 - v.y0
            if vdx <= 0.1 or vdy <= 0.1:
                continue
            opening = f.create_entity("IfcOpeningElement", GlobalId=ifcopenshell.guid.new(), Name=v.name, ObjectType="OPENING")
            opening.ObjectPlacement = f.createIfcLocalPlacement(
                None,
                f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((float(v.x0), float(v.y0), float(elem.z0 - 0.05))), dir_z, dir_x),
            )
            op_box = BIMElement(
                elem_id="OP", name=v.name, ifc_class="IfcOpeningElement", discipline="Structure",
                category="opening", storey_code=elem.storey_code, x0=0, y0=0, z0=0, dx=vdx, dy=vdy, dz=elem.dz + 0.1,
                color_hex="#ffffff", opacity=0.1,
            )
            opening.Representation = f.createIfcProductDefinitionShape(None, None, [make_solid_representation(op_box)])
            f.createIfcRelVoidsElement(ifcopenshell.guid.new(), None, None, None, ent, opening)

        props = [
            f.createIfcPropertySingleValue("ElementID", None, f.createIfcLabel(elem.elem_id), None),
            f.createIfcPropertySingleValue("Discipline", None, f.createIfcLabel(elem.discipline), None),
            f.createIfcPropertySingleValue("Category", None, f.createIfcLabel(elem.category), None),
            f.createIfcPropertySingleValue("StoreyCode", None, f.createIfcLabel(elem.storey_code), None),
            f.createIfcPropertySingleValue("Material", None, f.createIfcLabel(elem.material), None),
            f.createIfcPropertySingleValue("NetVolume_m3", None, f.createIfcReal(round(elem.volume, 4)), None),
            f.createIfcPropertySingleValue("Schedule_4D_Week", None, f.createIfcLabel(f"W{elem.start_week:02d}-W{elem.end_week:02d}"), None),
        ]
        for pk, pv in elem.properties.items():
            if isinstance(pv, bool):
                val = f.createIfcBoolean(pv)
            elif isinstance(pv, (int, float)):
                val = f.createIfcReal(float(pv))
            else:
                val = f.createIfcLabel(str(pv))
            props.append(f.createIfcPropertySingleValue(str(pk), None, val, None))
        pset = f.createIfcPropertySet(ifcopenshell.guid.new(), None, "Pset_AI_BIM_Engineering", None, props)
        f.createIfcRelDefinesByProperties(ifcopenshell.guid.new(), None, None, None, [ent], pset)

        # Standard buildingSMART Pset_*Common for Revit / PKPM / BIMBase native category mapping
        common_name = COMMON_PSET_MAP.get(elem.ifc_class)
        if common_name:
            is_ext = elem.category in ("basement_wall", "parapet", "curtain_glass_tower", "curtain_glass_podium")
            is_lb = elem.discipline == "Structure"
            cprops = [
                f.createIfcPropertySingleValue("Reference", None, f.createIfcIdentifier(elem.category), None),
                f.createIfcPropertySingleValue("LoadBearing", None, f.createIfcBoolean(is_lb), None),
                f.createIfcPropertySingleValue("IsExternal", None, f.createIfcBoolean(is_ext), None),
            ]
            cpset = f.createIfcPropertySet(ifcopenshell.guid.new(), None, common_name, None, cprops)
            f.createIfcRelDefinesByProperties(ifcopenshell.guid.new(), None, None, None, [ent], cpset)

        # Standard buildingSMART IfcElementQuantity (Qto_*BaseQuantities) for Glodon / Pinming / QTO software
        qto_name = QTO_NAME_MAP.get(elem.ifc_class, "Qto_ElementBaseQuantities")
        q_list = [
            f.createIfcQuantityLength("Length", None, None, round(elem.length, 4), None),
            f.createIfcQuantityLength("Width", None, None, round(min(elem.dx, elem.dy), 4), None),
            f.createIfcQuantityLength("Height", None, None, round(elem.dz, 4), None),
            f.createIfcQuantityArea(
                "NetArea",
                None,
                None,
                round(elem.facade_area if "curtain" in elem.category else elem.net_plan_area, 4),
                None,
            ),
            f.createIfcQuantityVolume("NetVolume", None, None, round(elem.volume, 4), None),
        ]
        qto = f.createIfcElementQuantity(ifcopenshell.guid.new(), None, qto_name, None, None, q_list)
        f.createIfcRelDefinesByProperties(ifcopenshell.guid.new(), None, None, None, [ent], qto)

        if elem.category in GB_CODE_MAP:
            class_products.setdefault(elem.category, []).append(ent)

        storey_products.setdefault(elem.storey_code, []).append(ent)
        material_products.setdefault(elem.material, []).append(ent)

    for scode, prods in storey_products.items():
        if prods and scode in storey_map:
            f.createIfcRelContainedInSpatialStructure(ifcopenshell.guid.new(), None, None, None, prods, storey_map[scode])
    for mat_name, prods in material_products.items():
        if prods:
            f.createIfcRelAssociatesMaterial(ifcopenshell.guid.new(), None, None, None, prods, get_material(mat_name))
    for cat_key, prods in class_products.items():
        gb_code, gb_name = GB_CODE_MAP[cat_key]
        cref = f.createIfcClassificationReference(None, gb_code, gb_name, gb_system, None, None)
        f.createIfcRelAssociatesClassification(ifcopenshell.guid.new(), None, None, None, prods, cref)

    f.write(str(out_path))
    return out_path
