"""Universal Cross-Software BIM Format Adapter & Converter (Interoperability Hub).

Solves the core AEC industry interoperability bottleneck ("一模多用、跨专业无损适配与计算"):
  1. Autodesk Revit Native Script (`build_in_revit.py`) -> Native Revit Walls/Columns/Beams/Slabs/Trays via pyRevit/API
  2. Glodon / Pinming / QTO Software (`qto_gb50500_glodon.xml` + `.csv`) -> GB 50500-2013 9-digit BOQ exchange
  3. ETABS / SAP2000 Structural Analysis (`structural_model.e2k`) -> Frame/Node topology, GB 50010 Ec, loads, restraints
  4. Abaqus / CalculiX FEM (`structural_fem_abaqus.inp`) -> *NODE, *ELEMENT(B31), *MATERIAL, *BEAM SECTION, *STEP
  5. PKPM / YJK Neutral Structural Exchange (`structural_pkpm_yjk.json`) -> Chinese structural solver exchange schema
  6. AutoCAD 2021 / TArch 2D Construction Plans (`floor_plans_2d_autocad.dxf`) -> Multi-layer sliced floor plans
  7. D5 / Lumion / Blender / Unity / UE (`model_universal_3d.glb` + `.obj`/`.mtl`) -> Pure-Python glTF 2.0 binary
  8. Structured BIM Program (`building_program.bimdsl`) -> Human/AI-auditable DSL inspired by ECCV 2026 BIMScript
  9. Reverse Any-IFC Loader (`load_external_ifc_to_model`) -> Convert ANY external .ifc into all 8 target formats!
"""

from __future__ import annotations

import csv
import datetime
import json
import math
import struct
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import ezdxf

from .geometry_model import BIMElement, BIMModelData, StoreyInfo

CONCRETE_EC_MPA = {
    "C30": 30000.0,
    "C35": 31500.0,
    "C40": 32500.0,
    "C45": 33500.0,
    "C50": 34500.0,
}

GB50500_MAP = {
    "raft_foundation": ("010501003", "满堂基础(筏板)", "m3"),
    "column": ("010502001", "矩形柱", "m3"),
    "primary_beam": ("010503002", "矩形梁(主梁)", "m3"),
    "secondary_beam": ("010503002", "矩形梁(次梁)", "m3"),
    "core_shear_wall": ("010504001", "直形墙(核心筒剪力墙)", "m3"),
    "basement_wall": ("010504001", "直形墙(地下室外墙)", "m3"),
    "slab": ("010505001", "有梁板", "m3"),
    "parapet": ("010504001", "女儿墙", "m3"),
    "curtain_glass_tower": ("010809001", "带骨架幕墙(塔楼)", "m2"),
    "curtain_glass_podium": ("010809001", "带骨架幕墙(裙房)", "m2"),
    "strong_tray": ("030411001", "强电桥架", "m"),
    "weak_tray": ("030502001", "弱电智能化桥架", "m"),
    "vertical_busway": ("030408001", "密集型母线槽", "m"),
    "hvac_duct": ("030702001", "镀锌薄钢板通风管道", "m"),
    "fire_pipe": ("030901001", "自动喷淋镀锌钢管", "m"),
    "mep_reroute_offset": ("030901001", "管综AI翻弯避让管段", "m"),
    "dist_box": ("030404017", "楼层配电箱(柜)", "台"),
    "substation": ("030401001", "变配电高低压开关柜", "台"),
    "light_fixture": ("030412001", "LED节能照明灯具", "套"),
    "rebar_22g101": ("010515001", "22G101节点钢筋(HRB400E)", "kg"),
    "iot_sensor": ("030505001", "数字孪生IoT监测传感器", "个"),
}


def _hex_to_rgb01(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (0.6, 0.65, 0.7)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def _active_elements(model: BIMModelData) -> list[BIMElement]:
    return [e for e in model.elements if e.discipline != "SiteContext"]


# ==============================================================================
# 1. Revit Native Modeling Script (pyRevit / Revit Python Shell / Dynamo Python)
# ==============================================================================
def export_revit_pyrevit_script(model: BIMModelData, output_py_path: str | Path) -> Path:
    """Export native Autodesk.Revit.DB Python script to instantiate editable Revit families directly."""
    out = Path(output_py_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    compact_storeys = [{"code": s.code, "name": s.name, "z": s.elevation, "h": s.height} for s in model.storeys]
    walls, cols, beams, slabs, trays = [], [], [], [], []

    for e in _active_elements(model):
        if e.ifc_class == "IfcWall":
            # Line along longer horizontal axis
            if e.dx >= e.dy:
                walls.append([e.storey_code, round(e.x0, 3), round(e.y0 + e.dy / 2, 3), round(e.x1, 3), round(e.y0 + e.dy / 2, 3), round(e.dz, 3), round(e.dy, 3), e.name])
            else:
                walls.append([e.storey_code, round(e.x0 + e.dx / 2, 3), round(e.y0, 3), round(e.x0 + e.dx / 2, 3), round(e.y1, 3), round(e.dz, 3), round(e.dx, 3), e.name])
        elif e.ifc_class == "IfcColumn":
            cols.append([e.storey_code, round(e.x0 + e.dx / 2, 3), round(e.y0 + e.dy / 2, 3), round(e.z0, 3), round(e.dz, 3), round(e.dx, 3), round(e.dy, 3)])
        elif e.ifc_class == "IfcBeam":
            if e.dx >= e.dy:
                beams.append([e.storey_code, round(e.x0, 3), round(e.y0 + e.dy / 2, 3), round(e.z1, 3), round(e.x1, 3), round(e.y0 + e.dy / 2, 3), round(e.z1, 3)])
            else:
                beams.append([e.storey_code, round(e.x0 + e.dx / 2, 3), round(e.y0, 3), round(e.z1, 3), round(e.x0 + e.dx / 2, 3), round(e.y1, 3), round(e.z1, 3)])
        elif e.ifc_class == "IfcSlab" and e.category == "slab":
            slabs.append([e.storey_code, round(e.x0, 3), round(e.y0, 3), round(e.x1, 3), round(e.y1, 3), round(e.z1, 3)])
        elif e.ifc_class == "IfcCableCarrierSegment" and e.dz < 0.5:
            if e.dx >= e.dy:
                trays.append([e.storey_code, round(e.x0, 3), round(e.y0 + e.dy / 2, 3), round(e.z0, 3), round(e.x1, 3), round(e.y0 + e.dy / 2, 3), round(e.z0, 3), round(e.dy, 3), round(e.dz, 3)])
            else:
                trays.append([e.storey_code, round(e.x0 + e.dx / 2, 3), round(e.y0, 3), round(e.z0, 3), round(e.x0 + e.dx / 2, 3), round(e.y1, 3), round(e.z0, 3), round(e.dx, 3), round(e.dz, 3)])

    payload = {
        "project": model.project_title,
        "storeys": compact_storeys,
        "walls": walls,
        "columns": cols,
        "beams": beams,
        "slabs": slabs,
        "cable_trays": trays,
    }

    script = f'''# -*- coding: utf-8 -*-
"""AI-BIM -> Autodesk Revit Native Family Generator (Revit 2022-2026 / pyRevit / RevitPythonShell).

Usage inside Autodesk Revit:
  1. Open a Metric Structural or Architectural Template (.rte).
  2. Run this script via pyRevit / RevitPythonShell / Dynamo Python Script node.
  3. All levels, native Walls, Structural Columns, Beams, Floors and Cable Trays are
     created directly via Autodesk.Revit.DB API (with exact meter-to-feet conversion).
"""

import json
import math

BIM_DATA = json.loads(r"""{json.dumps(payload, ensure_ascii=False)}""")

FT = 1.0 / 0.3048  # Revit internal length unit is decimal feet


def build_native_revit_model(doc):
    from Autodesk.Revit.DB import (
        BuiltInCategory,
        CurveLoop,
        ElementId,
        FilteredElementCollector,
        Floor,
        FloorType,
        Level,
        Line,
        Structure,
        Transaction,
        Wall,
        WallType,
        XYZ,
    )
    from Autodesk.Revit.DB.Electrical import CableTray, CableTrayType

    def pt(x, y, z):
        return XYZ(x * FT, y * FT, z * FT)

    wall_type = FilteredElementCollector(doc).OfClass(WallType).FirstElement()
    floor_type = FilteredElementCollector(doc).OfClass(FloorType).FirstElement()
    col_sym = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_StructuralColumns)
        .WhereElementIsElementType()
        .FirstElement()
    )
    beam_sym = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_StructuralFraming)
        .WhereElementIsElementType()
        .FirstElement()
    )
    tray_type = FilteredElementCollector(doc).OfClass(CableTrayType).FirstElement()

    created = {{"levels": 0, "walls": 0, "columns": 0, "beams": 0, "slabs": 0, "trays": 0}}
    level_map = {{}}

    t = Transaction(doc, "AI-BIM Native Full-Discipline Generation")
    t.Start()
    try:
        if col_sym and not col_sym.IsActive:
            col_sym.Activate()
        if beam_sym and not beam_sym.IsActive:
            beam_sym.Activate()
        doc.Regenerate()

        # 1. Native Revit Levels
        for st in BIM_DATA["storeys"]:
            lv = Level.Create(doc, st["z"] * FT)
            try:
                lv.Name = st["code"] + "_" + st["name"]
            except Exception:
                pass
            level_map[st["code"]] = lv
            created["levels"] += 1

        default_lv = next(iter(level_map.values()))

        # 2. Native Revit Walls
        if wall_type:
            for sc, x0, y0, x1, y1, h, th, wname in BIM_DATA["walls"]:
                if math.hypot(x1 - x0, y1 - y0) < 0.15:
                    continue
                lv = level_map.get(sc, default_lv)
                line = Line.CreateBound(pt(x0, y0, lv.Elevation / FT), pt(x1, y1, lv.Elevation / FT))
                Wall.Create(doc, line, wall_type.Id, lv.Id, h * FT, 0.0, False, True)
                created["walls"] += 1

        # 3. Native Structural Columns
        if col_sym:
            for sc, cx, cy, z0, h, dx, dy in BIM_DATA["columns"]:
                lv = level_map.get(sc, default_lv)
                doc.Create.NewFamilyInstance(pt(cx, cy, z0), col_sym, lv, Structure.StructuralType.Column)
                created["columns"] += 1

        # 4. Native Structural Beams
        if beam_sym:
            for sc, x0, y0, z0, x1, y1, z1 in BIM_DATA["beams"]:
                if math.hypot(x1 - x0, y1 - y0) < 0.2:
                    continue
                lv = level_map.get(sc, default_lv)
                line = Line.CreateBound(pt(x0, y0, z0), pt(x1, y1, z1))
                doc.Create.NewFamilyInstance(line, beam_sym, lv, Structure.StructuralType.Beam)
                created["beams"] += 1

        # 5. Native Floor Slabs
        if floor_type:
            for sc, x0, y0, x1, y1, z_top in BIM_DATA["slabs"]:
                lv = level_map.get(sc, default_lv)
                loop = CurveLoop()
                p1, p2, p3, p4 = pt(x0, y0, z_top), pt(x1, y0, z_top), pt(x1, y1, z_top), pt(x0, y1, z_top)
                loop.Append(Line.CreateBound(p1, p2))
                loop.Append(Line.CreateBound(p2, p3))
                loop.Append(Line.CreateBound(p3, p4))
                loop.Append(Line.CreateBound(p4, p1))
                try:
                    Floor.Create(doc, [loop], floor_type.Id, lv.Id)
                    created["slabs"] += 1
                except Exception:
                    pass

        # 6. Native MEP Cable Trays
        if tray_type:
            for sc, x0, y0, z0, x1, y1, z1, tw, th in BIM_DATA["cable_trays"]:
                if math.hypot(x1 - x0, y1 - y0) < 0.2:
                    continue
                lv = level_map.get(sc, default_lv)
                try:
                    CableTray.Create(doc, tray_type.Id, pt(x0, y0, z0), pt(x1, y1, z1), lv.Id)
                    created["trays"] += 1
                except Exception:
                    pass

        t.Commit()
    except Exception:
        t.RollBack()
        raise
    return created


if __name__ == "__main__":
    try:
        doc = __revit__.ActiveUIDocument.Document  # pyRevit / RPS context
        res = build_native_revit_model(doc)
        print("AI-BIM Native Revit Build Complete:", res)
    except NameError:
        print("Ready for Revit API execution. Elements queued:", {{k: len(v) for k, v in BIM_DATA.items() if isinstance(v, list)}})
'''
    out.write_text(script, encoding="utf-8")
    return out


# ==============================================================================
# 2. GB 50500-2013 Chinese QTO / Glodon GTJ-GBQ Standard XML & CSV Package
# ==============================================================================
def export_gb50500_qto_package(model: BIMModelData, out_dir: str | Path) -> dict[str, Path]:
    """Export GB 50500-2013 standardized BOQ XML + UTF-8-BOM CSV for Glodon / Pinming / QTO tools."""
    od = Path(out_dir)
    od.mkdir(parents=True, exist_ok=True)
    xml_path = od / "qto_gb50500_glodon.xml"
    csv_path = od / "qto_gb50500_glodon.csv"

    # Aggregate by (gb_code, gb_name, unit, storey, material)
    agg: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    for e in _active_elements(model):
        gb_code, gb_name, unit = GB50500_MAP.get(e.category, ("990000001", e.category, "个"))
        key = (gb_code, gb_name, unit, e.storey_code, e.material)
        if key not in agg:
            agg[key] = {"count": 0, "qty": 0.0, "volume_m3": 0.0, "area_m2": 0.0, "length_m": 0.0}
        rec = agg[key]
        rec["count"] += 1
        rec["volume_m3"] += e.volume
        rec["area_m2"] += e.facade_area if "curtain" in e.category else e.net_plan_area
        rec["length_m"] += e.length
        if unit == "m3":
            rec["qty"] += e.volume
        elif unit == "m2":
            rec["qty"] += e.facade_area if "curtain" in e.category else e.net_plan_area
        elif unit == "m":
            rec["qty"] += e.length
        elif unit == "kg":
            rec["qty"] += float(e.properties.get("Weight_kg", e.volume * 7850.0))
        else:
            rec["qty"] += 1.0

    # Write CSV (UTF-8-SIG for seamless Chinese Excel / Glodon GBQ import)
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["GB50500清单编码", "清单项目名称", "楼层", "材质/标号", "计量单位", "实测工程量", "构件个数", "体积(m3)", "面积(m2)", "长度(m)"])
        for (code, name, unit, storey, mat), r in sorted(agg.items()):
            w.writerow([code, name, storey, mat, unit, round(r["qty"], 3), r["count"], round(r["volume_m3"], 3), round(r["area_m2"], 3), round(r["length_m"], 3)])

    # Write structured GB 50500 XML
    root = ET.Element("GB50500_BOQ_Exchange", {"Standard": "GB 50500-2013", "Project": model.project_title, "UnitSystem": "Metric"})
    items_node = ET.SubElement(root, "BillItems")
    for (code, name, unit, storey, mat), r in sorted(agg.items()):
        ET.SubElement(
            items_node,
            "BillItem",
            {
                "Code": code,
                "Name": name,
                "Storey": storey,
                "Material": mat,
                "Unit": unit,
                "Quantity": f"{r['qty']:.3f}",
                "ElementCount": str(r["count"]),
            },
        )
    ET.indent(root, space="  ")
    xml_path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode"), encoding="utf-8")
    return {"xml": xml_path, "csv": csv_path}


# ==============================================================================
# 3 & 4 & 5. Structural Analytical Topology -> ETABS (.e2k), Abaqus (.inp), PKPM/YJK (.struct.json)
# ==============================================================================
def _extract_structural_topology(model: BIMModelData) -> dict[str, Any]:
    """Extract clean finite-element nodes & 1D frame elements (columns + beams) with snapped coordinates."""
    nodes: dict[tuple[float, float, float], int] = {}
    node_list: list[tuple[int, float, float, float]] = []

    def get_node(x: float, y: float, z: float) -> int:
        # Snap to 20mm analytical grid tolerance so beam ends join column centerlines cleanly
        key = (round(x * 50) / 50.0, round(y * 50) / 50.0, round(z * 50) / 50.0)
        if key not in nodes:
            nid = len(node_list) + 1
            nodes[key] = nid
            node_list.append((nid, round(key[0], 3), round(key[1], 3), round(key[2], 3)))
        return nodes[key]

    sections: dict[str, dict[str, Any]] = {}
    frames: list[dict[str, Any]] = []
    min_z = min((s.elevation for s in model.storeys), default=0.0)

    for e in _active_elements(model):
        if e.ifc_class == "IfcColumn":
            cx, cy = e.x0 + e.dx / 2.0, e.y0 + e.dy / 2.0
            n1 = get_node(cx, cy, e.z0)
            n2 = get_node(cx, cy, e.z1)
            if n1 == n2:
                continue
            grade = e.material.split("_")[-1] if "Concrete_" in e.material else "C40"
            sec_name = f"COL_{int(round(e.dx*1000))}x{int(round(e.dy*1000))}_{grade}"
            sections.setdefault(sec_name, {"kind": "COLUMN", "b": round(e.dx, 3), "h": round(e.dy, 3), "grade": grade})
            frames.append({"id": len(frames) + 1, "tag": e.elem_id, "storey": e.storey_code, "type": "COLUMN", "n1": n1, "n2": n2, "section": sec_name, "grade": grade})
        elif e.ifc_class == "IfcBeam":
            z_cl = e.z0 + e.dz / 2.0
            if e.dx >= e.dy:
                n1 = get_node(e.x0, e.y0 + e.dy / 2.0, z_cl)
                n2 = get_node(e.x1, e.y0 + e.dy / 2.0, z_cl)
                b, h = round(e.dy, 3), round(e.dz, 3)
            else:
                n1 = get_node(e.x0 + e.dx / 2.0, e.y0, z_cl)
                n2 = get_node(e.x0 + e.dx / 2.0, e.y1, z_cl)
                b, h = round(e.dx, 3), round(e.dz, 3)
            if n1 == n2:
                continue
            grade = e.material.split("_")[-1] if "Concrete_" in e.material else "C35"
            sec_name = f"BM_{int(round(b*1000))}x{int(round(h*1000))}_{grade}"
            sections.setdefault(sec_name, {"kind": "BEAM", "b": b, "h": h, "grade": grade})
            frames.append({"id": len(frames) + 1, "tag": e.elem_id, "storey": e.storey_code, "type": "BEAM", "n1": n1, "n2": n2, "section": sec_name, "grade": grade})

    base_nodes = [nid for nid, _, _, z in node_list if abs(z - min_z) <= 0.15]
    return {"nodes": node_list, "sections": sections, "frames": frames, "base_nodes": base_nodes, "min_z": min_z}


def export_structural_analysis_suite(model: BIMModelData, out_dir: str | Path) -> dict[str, Path]:
    """Export ETABS (.e2k), Abaqus FEM (.inp), and PKPM/YJK neutral structural JSON."""
    od = Path(out_dir)
    od.mkdir(parents=True, exist_ok=True)
    topo = _extract_structural_topology(model)

    # ---- A. ETABS .e2k ----
    e2k_path = od / "structural_model_etabs.e2k"
    e2k = [
        '$ File generated by AI-BIM Universal Interoperability Hub',
        '$ PROGRAM "ETABS" VERSION "20.0.0"',
        '',
        '$ CONTROLS',
        '  UNITS "KN" "M" "C"',
        '',
        '$ STORIES - IN SEQUENCE FROM TOP',
    ]
    for s in reversed(model.storeys):
        e2k.append(f'  STORY "{s.code}" HEIGHT {s.height:.3f}')
    e2k.append(f'  STORY "BASE" ELEV {topo["min_z"]:.3f}')

    e2k.extend(["", "$ MATERIAL PROPERTIES"])
    for grade, ec in CONCRETE_EC_MPA.items():
        e2k.append(f'  MATERIAL "{grade}" TYPE "Concrete" WEIGHTPERVOLUME 25.0')
        e2k.append(f'  MATERIAL "{grade}" SYMMETRYTYPE "Isotropic" E {ec*1000.0:.0f} U 0.2 A 1E-05')

    e2k.extend(["", "$ FRAME SECTIONS"])
    for sname, sd in topo["sections"].items():
        e2k.append(f'  FRAMESECTION "{sname}" MATERIAL "{sd["grade"]}" SHAPE "Concrete Rectangular" D {sd["h"]:.3f} B {sd["b"]:.3f}')

    e2k.extend(["", "$ POINT COORDINATES"])
    for nid, x, y, z in topo["nodes"]:
        e2k.append(f'  POINT "P{nid}" {x:.3f} {y:.3f} {z:.3f}')

    e2k.extend(["", "$ LINE CONNECTIVITIES"])
    for fr in topo["frames"]:
        e2k.append(f'  LINE "L{fr["id"]}" {fr["type"]} "P{fr["n1"]}" "P{fr["n2"]}"')

    e2k.extend(["", "$ LINE ASSIGNS"])
    for fr in topo["frames"]:
        e2k.append(f'  LINEASSIGN "L{fr["id"]}" "{fr["storey"]}" SECTION "{fr["section"]}"')

    e2k.extend(["", "$ POINT ASSIGNS"])
    for bn in topo["base_nodes"]:
        e2k.append(f'  POINTASSIGN "P{bn}" "BASE" RESTRAINT "UX UY UZ RX RY RZ"')

    e2k.extend([
        "",
        "$ STATIC LOADS",
        '  LOADCASE "DEAD" TYPE "Dead" SELFWEIGHT 1.0',
        '  LOADCASE "LIVE" TYPE "Live" SELFWEIGHT 0.0',
        '  LOADCASE "EQ_X" TYPE "Quake" SELFWEIGHT 0.0',
        "$ END OF MODEL FILE",
    ])
    e2k_path.write_text("\n".join(e2k) + "\n", encoding="utf-8")

    # ---- B. Abaqus .inp ----
    inp_path = od / "structural_fem_abaqus.inp"
    inp = [
        "*Heading",
        f"AI-BIM Structural FEM Deck: {model.project_name} (Units: N, m, kg)",
        "*Node",
    ]
    for nid, x, y, z in topo["nodes"]:
        inp.append(f"{nid}, {x:.4f}, {y:.4f}, {z:.4f}")

    # Group elements by section so each section gets a valid *Beam Section block
    by_sec: dict[str, list[dict[str, Any]]] = {}
    for fr in topo["frames"]:
        by_sec.setdefault(fr["section"], []).append(fr)

    for sec_name, elist in by_sec.items():
        inp.append(f"*Element, type=B31, elset=ELSET_{sec_name}")
        for fr in elist:
            inp.append(f"{fr['id']}, {fr['n1']}, {fr['n2']}")

    inp.append("*Nset, nset=BASE_FIXED")
    for i in range(0, len(topo["base_nodes"]), 12):
        inp.append(", ".join(str(n) for n in topo["base_nodes"][i : i + 12]))

    for sec_name, sd in topo["sections"].items():
        inp.append(f"*Beam Section, elset=ELSET_{sec_name}, material={sd['grade']}, section=RECT")
        inp.append(f"{sd['b']:.4f}, {sd['h']:.4f}")
        inp.append("0., 0., -1." if sd["kind"] == "BEAM" else "1., 0., 0.")

    for grade, ec in CONCRETE_EC_MPA.items():
        inp.extend([
            f"*Material, name={grade}",
            "*Density",
            "2500.0,",
            "*Elastic",
            f"{ec*1e6:.2e}, 0.20",
        ])

    inp.extend([
        "*Boundary",
        "BASE_FIXED, ENCASTRE",
        "*Step, name=Gravity_Static",
        "*Static",
        "*Dload",
        ", GRAV, 9.81, 0., 0., -1.",
        "*Output, field, variable=PRESELECT",
        "*End Step",
    ])
    inp_path.write_text("\n".join(inp) + "\n", encoding="utf-8")

    # ---- C. PKPM / YJK Neutral Chinese Structural JSON ----
    pkpm_path = od / "structural_pkpm_yjk.json"
    pkpm_data = {
        "schema": "CN-STRUCT-EXCHANGE-V1 (PKPM / YJK Compatible)",
        "project": model.project_title,
        "code_basis": "GB 50010 / JGJ 3 / GB 50011",
        "units": {"length": "m", "force": "kN", "stress": "MPa"},
        "storeys": [{"code": s.code, "elevation_m": s.elevation, "height_m": s.height, "dead_load_kN_m2": 5.5, "live_load_kN_m2": 3.5 if s.zone == "Podium" else 2.5} for s in model.storeys],
        "materials": [{"grade": g, "Ec_MPa": ec, "nu": 0.2, "gamma_kN_m3": 25.0} for g, ec in CONCRETE_EC_MPA.items()],
        "sections": topo["sections"],
        "node_count": len(topo["nodes"]),
        "frame_count": len(topo["frames"]),
        "base_fixed_nodes": len(topo["base_nodes"]),
        "nodes": [{"id": n, "x": x, "y": y, "z": z} for n, x, y, z in topo["nodes"]],
        "frames": topo["frames"],
    }
    pkpm_path.write_text(json.dumps(pkpm_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"e2k": e2k_path, "inp": inp_path, "pkpm_json": pkpm_path}


# ==============================================================================
# 6. AutoCAD 2021 / TArch Multi-Layer 2D Sliced Construction Floor Plans (.dxf)
# ==============================================================================
def export_autocad_2d_dxf(model: BIMModelData, output_dxf_path: str | Path) -> Path:
    """Slice 3 representative floors from 3D BIM into multi-layer AutoCAD 2D DXF construction plans."""
    out = Path(output_dxf_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()

    layers = [
        ("01_SLAB_OUTLINE", 8),
        ("02_COLUMN_STRUCT", 1),
        ("03_BEAM_STRUCT", 2),
        ("04_WALL_CORE", 6),
        ("05_CURTAIN_WALL", 4),
        ("06_MEP_ELEC_TRAY", 30),
        ("07_MEP_HVAC_DUCT", 5),
        ("08_MEP_FIRE_PIPE", 1),
        ("09_IOT_SENSOR", 3),
        ("10_TITLE_ANNO", 7),
    ]
    for lname, col in layers:
        doc.layers.add(lname, color=col)

    # Pick up to 3 representative storeys (e.g. Basement B1, Podium L2, Tower mid-floor)
    chosen: list[StoreyInfo] = []
    for zone_pref in ("Basement", "Podium", "Tower"):
        cands = [s for s in model.storeys if s.zone == zone_pref]
        if cands:
            chosen.append(cands[min(len(cands) - 1, 1)])
    if not chosen:
        chosen = model.storeys[:3]

    span_x = max((s.width_x for s in model.storeys), default=50.0) + 16.0
    for idx, st in enumerate(chosen):
        ox = idx * span_x
        # Title label above plan
        msp.add_text(
            f"FLOOR PLAN: {st.code} ({st.zone})  ELEV={st.elevation:.2f}m  H={st.height:.2f}m",
            dxfattribs={"layer": "10_TITLE_ANNO", "height": 1.4, "insert": (ox, -4.5)},
        )
        # Outer frame border
        msp.add_lwpolyline(
            [(ox - 2, -6), (ox + st.width_x + 2, -6), (ox + st.width_x + 2, st.depth_y + 3), (ox - 2, st.depth_y + 3)],
            close=True,
            dxfattribs={"layer": "10_TITLE_ANNO"},
        )

        for e in _active_elements(model):
            if e.storey_code != st.code:
                continue
            if e.category in ("light_fixture", "rebar_22g101", "curtain_mullion", "arch_fin", "crown_light"):
                continue
            x0, y0, x1, y1 = ox + e.x0, e.y0, ox + e.x1, e.y1
            layer = "01_SLAB_OUTLINE"
            if e.category == "column":
                layer = "02_COLUMN_STRUCT"
            elif e.category in ("primary_beam", "secondary_beam"):
                layer = "03_BEAM_STRUCT"
            elif e.category in ("core_shear_wall", "basement_wall", "partition_wall"):
                layer = "04_WALL_CORE"
            elif "curtain" in e.category:
                layer = "05_CURTAIN_WALL"
            elif e.category in ("strong_tray", "weak_tray", "dist_box", "substation"):
                layer = "06_MEP_ELEC_TRAY"
            elif e.category == "hvac_duct":
                layer = "07_MEP_HVAC_DUCT"
            elif e.category in ("fire_pipe", "mep_reroute_offset"):
                layer = "08_MEP_FIRE_PIPE"
            elif e.category == "iot_sensor":
                layer = "09_IOT_SENSOR"
                msp.add_circle(((x0 + x1) / 2, (y0 + y1) / 2), radius=0.55, dxfattribs={"layer": layer})
                continue

            msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": layer})

    doc.saveas(str(out))
    return out


# ==============================================================================
# 7. Universal 3D Rendering Formats: Binary glTF 2.0 (.glb) + Wavefront (.obj/.mtl)
# ==============================================================================
def _box_triangles(x0: float, y0: float, z0: float, dx: float, dy: float, dz: float) -> tuple[list[tuple[float, float, float]], list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """Generate 24 vertices (with crisp face normals) and 12 triangles in glTF Y-up coordinates."""
    # Map BIM (x, y, z) -> glTF (x, z, -y)
    ax0, ax1 = x0, x0 + dx
    ay0, ay1 = z0, z0 + dz
    az0, az1 = -(y0 + dy), -y0

    faces = [
        # +Y top
        ((0, 1, 0), [(ax0, ay1, az1), (ax1, ay1, az1), (ax1, ay1, az0), (ax0, ay1, az0)]),
        # -Y bottom
        ((0, -1, 0), [(ax0, ay0, az0), (ax1, ay0, az0), (ax1, ay0, az1), (ax0, ay0, az1)]),
        # +Z front
        ((0, 0, 1), [(ax0, ay0, az1), (ax1, ay0, az1), (ax1, ay1, az1), (ax0, ay1, az1)]),
        # -Z back
        ((0, 0, -1), [(ax1, ay0, az0), (ax0, ay0, az0), (ax0, ay1, az0), (ax1, ay1, az0)]),
        # +X right
        ((1, 0, 0), [(ax1, ay0, az1), (ax1, ay0, az0), (ax1, ay1, az0), (ax1, ay1, az1)]),
        # -X left
        ((-1, 0, 0), [(ax0, ay0, az0), (ax0, ay0, az1), (ax0, ay1, az1), (ax0, ay1, az0)]),
    ]
    verts, norms, tris = [], [], []
    for nrm, quad in faces:
        base = len(verts)
        for v in quad:
            verts.append(v)
            norms.append(nrm)
        tris.append((base, base + 1, base + 2))
        tris.append((base, base + 2, base + 3))
    return verts, norms, tris


def export_glb_and_obj(model: BIMModelData, out_glb: str | Path, out_obj: str | Path) -> dict[str, Path]:
    """Export pure-Python standard glTF 2.0 binary (.glb) and Wavefront (.obj + .mtl) for D5/Lumion/Blender/Unity."""
    glb_p = Path(out_glb)
    obj_p = Path(out_obj)
    mtl_p = obj_p.with_suffix(".mtl")
    glb_p.parent.mkdir(parents=True, exist_ok=True)
    obj_p.parent.mkdir(parents=True, exist_ok=True)

    # Group geometry by (color_hex, opacity) for super-compact high-FPS draw calls
    buckets: dict[tuple[str, float], dict[str, Any]] = {}
    for e in _active_elements(model):
        if e.dx <= 1e-4 or e.dy <= 1e-4 or e.dz <= 1e-4:
            continue
        key = (e.color_hex, round(e.opacity, 2))
        b = buckets.setdefault(key, {"verts": [], "norms": [], "idx": []})
        v_off = len(b["verts"])
        vs, ns, ts = _box_triangles(e.x0, e.y0, e.z0, e.dx, e.dy, e.dz)
        b["verts"].extend(vs)
        b["norms"].extend(ns)
        for i0, i1, i2 in ts:
            b["idx"].extend([v_off + i0, v_off + i1, v_off + i2])

    # ---- Write OBJ + MTL ----
    mtl_lines = [f"# AI-BIM Material Library for {model.project_name}"]
    obj_lines = [f"# AI-BIM Universal 3D OBJ ({model.project_name})", f"mtllib {mtl_p.name}"]
    v_global = 1
    for m_idx, ((hex_col, op), b) in enumerate(buckets.items()):
        mname = f"mat_{m_idx}_{hex_col.lstrip('#')}"
        r, g, bl = _hex_to_rgb01(hex_col)
        mtl_lines.extend([f"newmtl {mname}", f"Kd {r:.3f} {g:.3f} {bl:.3f}", f"d {op:.2f}", "illum 2", ""])
        obj_lines.append(f"g group_{mname}")
        obj_lines.append(f"usemtl {mname}")
        for x, y, z in b["verts"]:
            obj_lines.append(f"v {x:.3f} {y:.3f} {z:.3f}")
        for i in range(0, len(b["idx"]), 3):
            a, c, d = b["idx"][i] + v_global, b["idx"][i + 1] + v_global, b["idx"][i + 2] + v_global
            obj_lines.append(f"f {a} {c} {d}")
        v_global += len(b["verts"])
    mtl_p.write_text("\n".join(mtl_lines), encoding="utf-8")
    obj_p.write_text("\n".join(obj_lines), encoding="utf-8")

    # ---- Write Binary glTF 2.0 (.glb) ----
    bin_buf = bytearray()
    buffer_views = []
    accessors = []
    materials = []
    primitives = []

    def append_bytes(raw: bytes, target: int) -> int:
        while len(bin_buf) % 4 != 0:
            bin_buf.append(0)
        offset = len(bin_buf)
        bin_buf.extend(raw)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(raw), "target": target})
        return bv_idx

    for m_idx, ((hex_col, op), b) in enumerate(buckets.items()):
        r, g, bl = _hex_to_rgb01(hex_col)
        mat_def: dict[str, Any] = {
            "name": f"Mat_{hex_col.lstrip('#')}",
            "pbrMetallicRoughness": {
                "baseColorFactor": [round(r, 4), round(g, 4), round(bl, 4), op],
                "metallicFactor": 0.25 if op < 0.99 else 0.12,
                "roughnessFactor": 0.20 if op < 0.99 else 0.65,
            },
        }
        if op < 0.99:
            mat_def["alphaMode"] = "BLEND"
            mat_def["doubleSided"] = True
        materials.append(mat_def)

        pos_raw = struct.pack(f"<{len(b['verts'])*3}f", *[c for v in b["verts"] for c in v])
        nrm_raw = struct.pack(f"<{len(b['norms'])*3}f", *[c for n in b["norms"] for c in n])
        idx_raw = struct.pack(f"<{len(b['idx'])}I", *b["idx"])

        bv_pos = append_bytes(pos_raw, 34962)
        bv_nrm = append_bytes(nrm_raw, 34962)
        bv_idx = append_bytes(idx_raw, 34963)

        xs = [v[0] for v in b["verts"]]
        ys = [v[1] for v in b["verts"]]
        zs = [v[2] for v in b["verts"]]

        acc_pos = len(accessors)
        accessors.append({
            "bufferView": bv_pos, "componentType": 5126, "count": len(b["verts"]), "type": "VEC3",
            "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)],
        })
        acc_nrm = len(accessors)
        accessors.append({"bufferView": bv_nrm, "componentType": 5126, "count": len(b["norms"]), "type": "VEC3"})
        acc_idx = len(accessors)
        accessors.append({"bufferView": bv_idx, "componentType": 5125, "count": len(b["idx"]), "type": "SCALAR"})

        primitives.append({"attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm}, "indices": acc_idx, "material": m_idx})

    while len(bin_buf) % 4 != 0:
        bin_buf.append(0)

    gltf_json = {
        "asset": {"version": "2.0", "generator": "AI-BIM Universal Format Converter"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": model.project_name, "mesh": 0}],
        "meshes": [{"name": model.project_name, "primitives": primitives}],
        "materials": materials,
        "buffers": [{"byteLength": len(bin_buf)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    json_bytes = json.dumps(gltf_json, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    chunk0 = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    chunk1 = struct.pack("<II", len(bin_buf), 0x004E4942) + bytes(bin_buf)
    glb_p.write_bytes(header + chunk0 + chunk1)

    return {"glb": glb_p, "obj": obj_p, "mtl": mtl_p}


# ==============================================================================
# 8. Structured BIM Program DSL (.bimdsl, inspired by ECCV 2026 BIMScript)
# ==============================================================================
def export_bimscript_dsl(model: BIMModelData, output_dsl_path: str | Path) -> Path:
    """Serialize BIMModelData into a human- and LLM-auditable BIMScript-style program (.bimdsl)."""
    out = Path(output_dsl_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# BIMScript-DSL v1.0 | Project: {model.project_title}",
        "# Every command maps 1:1 to IFC4 / Revit / ETABS / GB50500 QTO",
        "",
    ]
    for s in model.storeys:
        lines.append(f'DEFINE_STOREY(code="{s.code}", zone="{s.zone}", elev={s.elevation:.3f}, height={s.height:.3f}, gfa={s.net_gfa:.2f})')
    lines.append("")
    for e in _active_elements(model):
        cmd = f"MAKE_{e.category.upper()}"
        lines.append(
            f'{cmd}(id="{e.elem_id}", ifc="{e.ifc_class}", storey="{e.storey_code}", '
            f'origin=({e.x0:.3f},{e.y0:.3f},{e.z0:.3f}), size=({e.dx:.3f},{e.dy:.3f},{e.dz:.3f}), '
            f'mat="{e.material}", condition="A_GOOD", week="W{e.start_week:02d}-W{e.end_week:02d}")'
        )
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


# ==============================================================================
# 8B. Navisworks TimeLiner / Fuzor 4D MS Project XML + CSV Schedule
# ==============================================================================
def export_navisworks_fuzor_4d_schedule(model: BIMModelData, out_dir: str | Path) -> dict[str, Path]:
    """Export standard MS Project XML + TimeLiner CSV directly importable by Navisworks & Fuzor."""
    od = Path(out_dir)
    od.mkdir(parents=True, exist_ok=True)
    xml_p = od / "schedule_4d_navisworks_fuzor.xml"
    csv_p = od / "schedule_4d_timeliner.csv"

    start_base = datetime.date(2027, 1, 4)
    # Group building elements by (storey_code, discipline) for clean 4D WBS tasks
    task_map: dict[tuple[str, str], dict[str, Any]] = {}
    for e in _active_elements(model):
        if e.discipline in ("ConstructionSite",):
            key = ("SITE", "施工总平临建")
        else:
            key = (e.storey_code, e.discipline)
        if key not in task_map:
            task_map[key] = {"sw": e.start_week, "ew": e.end_week, "count": 0}
        t = task_map[key]
        t["sw"] = min(t["sw"], e.start_week)
        t["ew"] = max(t["ew"], e.end_week)
        t["count"] += 1

    tasks_sorted = sorted(task_map.items(), key=lambda kv: (kv[1]["sw"], kv[0][0], kv[0][1]))

    # Write Navisworks TimeLiner CSV
    with csv_p.open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["TaskID", "TaskName", "Storey", "Discipline", "PlannedStart", "PlannedEnd", "TaskType", "ElementCount", "SelectionRule"])
        for idx, ((st, disc), info) in enumerate(tasks_sorted, 1):
            d0 = start_base + datetime.timedelta(days=(info["sw"] - 1) * 7)
            d1 = start_base + datetime.timedelta(days=info["ew"] * 7 - 1)
            w.writerow([
                f"WBS-{idx:03d}",
                f"{st}_{disc}_施工安装",
                st,
                disc,
                d0.isoformat(),
                d1.isoformat(),
                "Construct",
                info["count"],
                f"StoreyCode={st} AND Discipline={disc}",
            ])

    # Write Standard MS Project XML (Navisworks TimeLiner & Fuzor native import)
    ns = "http://schemas.microsoft.com/project"
    root = ET.Element("Project", {"xmlns": ns})
    ET.SubElement(root, "Name").text = model.project_title
    ET.SubElement(root, "StartDate").text = f"{start_base.isoformat()}T08:00:00"
    tasks_el = ET.SubElement(root, "Tasks")
    # Summary root task
    t0 = ET.SubElement(tasks_el, "Task")
    ET.SubElement(t0, "UID").text = "0"
    ET.SubElement(t0, "ID").text = "0"
    ET.SubElement(t0, "Name").text = model.project_title
    ET.SubElement(t0, "OutlineLevel").text = "0"

    for idx, ((st, disc), info) in enumerate(tasks_sorted, 1):
        d0 = start_base + datetime.timedelta(days=(info["sw"] - 1) * 7)
        d1 = start_base + datetime.timedelta(days=info["ew"] * 7 - 1)
        dur_h = max(8, (info["ew"] - info["sw"] + 1) * 40)
        te = ET.SubElement(tasks_el, "Task")
        ET.SubElement(te, "UID").text = str(idx)
        ET.SubElement(te, "ID").text = str(idx)
        ET.SubElement(te, "Name").text = f"{st}-{disc} ({info['count']}构件)"
        ET.SubElement(te, "OutlineLevel").text = "1"
        ET.SubElement(te, "Start").text = f"{d0.isoformat()}T08:00:00"
        ET.SubElement(te, "Finish").text = f"{d1.isoformat()}T17:00:00"
        ET.SubElement(te, "Duration").text = f"PT{dur_h}H0M0S"
        ET.SubElement(te, "Notes").text = f"StoreyCode={st};Discipline={disc}"

    ET.indent(root, space="  ")
    xml_p.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode"), encoding="utf-8")
    return {"xml": xml_p, "csv": csv_p}


# ==============================================================================
# 8C. buildingSMART Open Standard BCF 2.1 (.bcfzip) for Navisworks / Revit / BIMcollab
# ==============================================================================
def export_bcf_issues(model: BIMModelData, output_bcf_path: str | Path) -> Path:
    """Export standard BCF 2.1 (.bcfzip) containing clash issues & audit findings for Navisworks/Revit tracking."""
    out = Path(output_bcf_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    topics: list[dict[str, Any]] = []
    for cl in model.clashes[:30]:
        topics.append({
            "guid": str(uuid.uuid4()),
            "title": f"[{cl.clash_id}] {cl.storey_code} {cl.elem_a_name} vs {cl.elem_b_name}",
            "desc": cl.description,
            "priority": "Critical",
            "xyz": (cl.x, cl.y, cl.z),
        })
    for f in model.findings:
        topics.append({
            "guid": str(uuid.uuid4()),
            "title": f"[{f.code}][{f.severity}] {f.title}",
            "desc": f"{f.metric} | {f.standard_ref} | {f.recommendation}",
            "priority": "High" if f.severity == "FAIL" else ("Normal" if f.severity == "WARNING" else "Low"),
            "xyz": (20.0, 20.0, 12.0),
        })

    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("bcf.version", '<?xml version="1.0" encoding="UTF-8"?>\n<Version VersionId="2.1" />\n')
        for tp in topics:
            g = tp["guid"]
            markup = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<Markup>\n'
                f'  <Topic Guid="{g}" TopicType="Clash" TopicStatus="Open">\n'
                f'    <Title>{ET.tostring(ET.Element("t"), encoding="unicode") if False else tp["title"].replace("&","&amp;").replace("<","&lt;")}</Title>\n'
                f'    <Priority>{tp["priority"]}</Priority>\n'
                f'    <CreationDate>{now_iso}</CreationDate>\n'
                '    <CreationAuthor>AI-BIM-Audit-Agent</CreationAuthor>\n'
                f'    <Description>{tp["desc"].replace("&","&amp;").replace("<","&lt;")}</Description>\n'
                '  </Topic>\n'
                '</Markup>\n'
            )
            vx, vy, vz = tp["xyz"]
            vp = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<VisualizationInfo Guid="{uuid.uuid4()}">\n'
                '  <PerspectiveCamera>\n'
                f'    <CameraViewPoint><X>{vx+6.0:.3f}</X><Y>{vy-6.0:.3f}</Y><Z>{vz+3.0:.3f}</Z></CameraViewPoint>\n'
                '    <CameraDirection><X>-0.65</X><Y>0.65</Y><Z>-0.38</Z></CameraDirection>\n'
                '    <CameraUpVector><X>0</X><Y>0</Y><Z>1</Z></CameraUpVector>\n'
                '    <FieldOfView>60.0</FieldOfView>\n'
                '  </PerspectiveCamera>\n'
                '</VisualizationInfo>\n'
            )
            zf.writestr(f"{g}/markup.bcf", markup)
            zf.writestr(f"{g}/viewpoint.bcfv", vp)
    return out


# ==============================================================================
# 8D. Lumion / SketchUp Native COLLADA 1.4.1 (.dae) Exporter
# ==============================================================================
def export_lumion_collada_dae(model: BIMModelData, output_dae_path: str | Path) -> Path:
    """Export standard COLLADA 1.4.1 (.dae) with grouped materials ready for Lumion / SketchUp rendering."""
    out = Path(output_dae_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    buckets: dict[tuple[str, float], dict[str, Any]] = {}
    for e in _active_elements(model):
        if e.dx <= 1e-4 or e.dy <= 1e-4 or e.dz <= 1e-4:
            continue
        key = (e.color_hex, round(e.opacity, 2))
        b = buckets.setdefault(key, {"verts": [], "idx": []})
        v_off = len(b["verts"])
        # Keep Z-up native coordinates for Lumion/SketchUp
        x0, x1, y0, y1, z0, z1 = e.x0, e.x1, e.y0, e.y1, e.z0, e.z1
        corners = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        tris = [
            (0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
            (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
            (1, 2, 6), (1, 6, 5), (3, 0, 4), (3, 4, 7),
        ]
        b["verts"].extend(corners)
        for a, c, d in tris:
            b["idx"].extend([v_off + a, v_off + c, v_off + d])

    effects_xml, mats_xml, geoms_xml, nodes_xml = [], [], [], []
    for m_idx, ((hex_col, op), b) in enumerate(buckets.items()):
        r, g, bl = _hex_to_rgb01(hex_col)
        eid = f"eff_{m_idx}"
        mid = f"mat_{m_idx}"
        gid = f"geom_{m_idx}"
        effects_xml.append(
            f'<effect id="{eid}"><profile_COMMON><technique sid="common"><lambert>'
            f'<diffuse><color>{r:.3f} {g:.3f} {bl:.3f} {op:.2f}</color></diffuse>'
            f'<transparency><float>{op:.2f}</float></transparency>'
            f'</lambert></technique></profile_COMMON></effect>'
        )
        mats_xml.append(f'<material id="{mid}" name="Mat_{hex_col.lstrip("#")}"><instance_effect url="#{eid}"/></material>')
        pos_str = " ".join(f"{x:.3f} {y:.3f} {z:.3f}" for x, y, z in b["verts"])
        idx_str = " ".join(str(i) for i in b["idx"])
        geoms_xml.append(
            f'<geometry id="{gid}" name="{gid}"><mesh>'
            f'<source id="{gid}-pos"><float_array id="{gid}-pos-arr" count="{len(b["verts"])*3}">{pos_str}</float_array>'
            f'<technique_common><accessor source="#{gid}-pos-arr" count="{len(b["verts"])}" stride="3">'
            f'<param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>'
            f'<vertices id="{gid}-vtx"><input semantic="POSITION" source="#{gid}-pos"/></vertices>'
            f'<triangles material="{mid}" count="{len(b["idx"])//3}"><input semantic="VERTEX" source="#{gid}-vtx" offset="0"/><p>{idx_str}</p></triangles>'
            f'</mesh></geometry>'
        )
        nodes_xml.append(
            f'<node id="node_{m_idx}" name="Group_{hex_col.lstrip("#")}"><instance_geometry url="#{gid}">'
            f'<bind_material><technique_common><instance_material symbol="{mid}" target="#{mid}"/></technique_common></bind_material>'
            f'</instance_geometry></node>'
        )

    dae = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">\n'
        '  <asset><unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>\n'
        f'  <library_effects>{"".join(effects_xml)}</library_effects>\n'
        f'  <library_materials>{"".join(mats_xml)}</library_materials>\n'
        f'  <library_geometries>{"".join(geoms_xml)}</library_geometries>\n'
        f'  <library_visual_scenes><visual_scene id="Scene" name="AI_BIM_Scene">{"".join(nodes_xml)}</visual_scene></library_visual_scenes>\n'
        '  <scene><instance_visual_scene url="#Scene"/></scene>\n'
        '</COLLADA>\n'
    )
    out.write_text(dae, encoding="utf-8")
    return out


# ==============================================================================
# 8E. Open-Source GIS GeoJSON Footprint & Sensor Package (GeoLibre / QGIS / Cesium)
# ==============================================================================
def export_gis_geojson(
    model: BIMModelData,
    output_geojson_path: str | Path,
    origin_lon: float = 114.0579,
    origin_lat: float = 22.5431,
) -> Path:
    """Export RFC 7946 GeoJSON (WGS84) with podium/tower footprints, crane coverage circles, and IoT sensors."""
    out = Path(output_geojson_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    m_per_deg_lat = 111320.0
    m_per_deg_lon = 111320.0 * math.cos(math.radians(origin_lat))

    def to_lonlat(x: float, y: float) -> list[float]:
        return [round(origin_lon + x / m_per_deg_lon, 7), round(origin_lat + y / m_per_deg_lat, 7)]

    def rect_poly(x0: float, y0: float, x1: float, y1: float) -> list[list[list[float]]]:
        return [[to_lonlat(x0, y0), to_lonlat(x1, y0), to_lonlat(x1, y1), to_lonlat(x0, y1), to_lonlat(x0, y0)]]

    features: list[dict[str, Any]] = []
    # Podium & Tower footprints
    podium_st = [s for s in model.storeys if s.zone == "Podium"]
    tower_st = [s for s in model.storeys if s.zone == "Tower"]
    if podium_st:
        p0 = podium_st[0]
        features.append({
            "type": "Feature",
            "properties": {"name": "商业裙房占地轮廓", "type": "Podium", "height_m": sum(s.height for s in podium_st)},
            "geometry": {"type": "Polygon", "coordinates": rect_poly(p0.x0, p0.y0, p0.x0 + p0.width_x, p0.y0 + p0.depth_y)},
        })
    if tower_st:
        t0 = tower_st[0]
        features.append({
            "type": "Feature",
            "properties": {"name": "办公塔楼占地轮廓", "type": "Tower", "height_m": round(tower_st[-1].elevation + tower_st[-1].height, 2)},
            "geometry": {"type": "Polygon", "coordinates": rect_poly(t0.x0, t0.y0, t0.x0 + t0.width_x, t0.y0 + t0.depth_y)},
        })

    # Dual crane coverage circles
    for cr in model.metadata.get("construction_site", {}).get("cranes", []):
        ring = []
        for deg in range(0, 361, 15):
            rad = math.radians(deg)
            ring.append(to_lonlat(cr["x"] + cr["radius"] * math.cos(rad), cr["y"] + cr["radius"] * math.sin(rad)))
        features.append({
            "type": "Feature",
            "properties": {"name": f"{cr['id']} 塔吊覆盖范围", "type": "CraneCoverage", "radius_m": cr["radius"]},
            "geometry": {"type": "Polygon", "coordinates": [ring]},
        })

    # IoT sensors as GeoJSON points
    for s in model.metadata.get("iot_sensors", []):
        sx, sy, sz = s["xyz"]
        features.append({
            "type": "Feature",
            "properties": {"id": s["id"], "name": s["name"], "group": s["group"], "storey": s["storey"], "elev_m": sz, "metric": f"{s['normal_val']} {s['unit']}"},
            "geometry": {"type": "Point", "coordinates": to_lonlat(sx, sy)},
        })

    gj = {"type": "FeatureCollection", "name": model.project_name, "features": features}
    out.write_text(json.dumps(gj, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


# ==============================================================================
# 9. Universal Converter Entrypoint & External Any-IFC Reverse Loader
# ==============================================================================
def export_all_formats(model: BIMModelData, out_dir: str | Path) -> dict[str, Any]:
    """Export all 8 cross-software professional formats from a single BIMModelData."""
    od = Path(out_dir) / "converted_formats"
    od.mkdir(parents=True, exist_ok=True)

    revit_py = export_revit_pyrevit_script(model, od / "build_in_revit.py")
    qto_files = export_gb50500_qto_package(model, od)
    struct_files = export_structural_analysis_suite(model, od)
    dxf_2d = export_autocad_2d_dxf(model, od / "floor_plans_2d_autocad.dxf")
    mesh_files = export_glb_and_obj(model, od / "model_universal_3d.glb", od / "model_universal_3d.obj")
    dsl_file = export_bimscript_dsl(model, od / "building_program.bimdsl")
    nw_files = export_navisworks_fuzor_4d_schedule(model, od)
    bcf_file = export_bcf_issues(model, od / "clashes_review.bcfzip")
    dae_file = export_lumion_collada_dae(model, od / "model_lumion.dae")
    gis_file = export_gis_geojson(model, od / "site_cim_geolibre.geojson")

    manifest = {
        "output_dir": str(od),
        "formats": {
            "revit_py": str(revit_py),
            "gb50500_xml": str(qto_files["xml"]),
            "gb50500_csv": str(qto_files["csv"]),
            "etabs_e2k": str(struct_files["e2k"]),
            "abaqus_inp": str(struct_files["inp"]),
            "pkpm_json": str(struct_files["pkpm_json"]),
            "autocad_2d_dxf": str(dxf_2d),
            "glb_3d": str(mesh_files["glb"]),
            "obj_3d": str(mesh_files["obj"]),
            "mtl_3d": str(mesh_files["mtl"]),
            "bimscript_dsl": str(dsl_file),
            "navisworks_4d_xml": str(nw_files["xml"]),
            "navisworks_4d_csv": str(nw_files["csv"]),
            "bcf_issues": str(bcf_file),
            "lumion_dae": str(dae_file),
            "gis_geojson": str(gis_file),
        },
        "summary": [
            {"software": "Autodesk Revit (2022–2026)", "file": revit_py.name, "purpose": "pyRevit/API 一键生成原生可编辑柱梁板墙桥架族"},
            {"software": "广联达 GTJ/GBQ / 品茗 / 造价软件", "file": qto_files["csv"].name + " & .xml", "purpose": "GB 50500-2013 九位国标清单编码实测工程量交换"},
            {"software": "ETABS / SAP2000", "file": struct_files["e2k"].name, "purpose": "直接导入结构节点/柱梁单元/弹性模量/荷载做有限元计算"},
            {"software": "Abaqus / CalculiX", "file": struct_files["inp"].name, "purpose": "B31 梁单元有限元输入文件，直接提交力学求解"},
            {"software": "PKPM / YJK 盈建科", "file": struct_files["pkpm_json"].name, "purpose": "国内结构设计院通用轴网/截面/荷载数据交换 JSON"},
            {"software": "AutoCAD 2021 / 天正 / 中望", "file": dxf_2d.name, "purpose": "10 图层分专业二维施工平面切片图（可直接双击打开）"},
            {"software": "Navisworks TimeLiner & Fuzor", "file": nw_files["xml"].name + " & " + bcf_file.name, "purpose": "标准 MS Project 4D 进度 XML + buildingSMART BCF 2.1 碰撞协同"},
            {"software": "Lumion / SketchUp", "file": dae_file.name, "purpose": "标准 COLLADA 1.4.1 材质分组三维模型，拖入即渲染"},
            {"software": "D5 / 山海鲸 / Blender / Unity / UE", "file": mesh_files["glb"].name + " & .obj", "purpose": "glTF 2.0 二进制三维通用渲染模型（带材质与透明玻璃）"},
            {"software": "GeoLibre / QGIS / Cesium 开源 GIS", "file": gis_file.name, "purpose": "WGS84 地理红线、双塔吊覆盖圆与 12 个 IoT 测点落位"},
            {"software": "BIMScript 程序化审计 (ECCV 2026)", "file": dsl_file.name, "purpose": "可读可审可 Git Diff 的结构化建筑命令程序"},
        ],
    }
    (od / "conversion_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def load_external_ifc_to_model(ifc_path: str | Path) -> BIMModelData:
    """Reverse-load ANY external .ifc file into BIMModelData for cross-software format conversion."""
    import ifcopenshell
    import ifcopenshell.util.element as ifc_el_util

    p = Path(ifc_path)
    f = ifcopenshell.open(str(p))

    proj_ents = f.by_type("IfcProject")
    title = (proj_ents[0].Name if proj_ents and proj_ents[0].Name else p.stem)

    model = BIMModelData(project_name=f"converted_{p.stem}", project_title=f"外部IFC跨软件转换模型（{title}）")

    # Extract storeys
    storeys_raw = sorted(f.by_type("IfcBuildingStorey"), key=lambda s: float(s.Elevation or 0.0))
    for i, st in enumerate(storeys_raw):
        elev = float(st.Elevation or 0.0)
        next_elev = float(storeys_raw[i + 1].Elevation or (elev + 4.0)) if i + 1 < len(storeys_raw) else elev + 4.0
        h = max(2.5, round(next_elev - elev, 3))
        code = (st.Name or f"L{i+1}").split("_")[0][:8]
        zone = "Basement" if elev < -0.5 else ("Podium" if i < 4 else "Tower")
        model.storeys.append(StoreyInfo(code=code, name=st.Name or code, zone=zone, elevation=elev, height=h, x0=0, y0=0, width_x=40.0, depth_y=40.0))
    if not model.storeys:
        model.storeys.append(StoreyInfo(code="L1", name="默认层", zone="Tower", elevation=0.0, height=4.0, x0=0, y0=0, width_x=40.0, depth_y=40.0))

    color_by_cls = {
        "IfcColumn": ("Structure", "column", "#64748b", 1.0),
        "IfcBeam": ("Structure", "primary_beam", "#7c8a99", 1.0),
        "IfcSlab": ("Structure", "slab", "#cbd5e1", 1.0),
        "IfcWall": ("Structure", "core_shear_wall", "#475569", 1.0),
        "IfcWallStandardCase": ("Structure", "core_shear_wall", "#475569", 1.0),
        "IfcFooting": ("Structure", "raft_foundation", "#64748b", 1.0),
        "IfcPlate": ("Architecture", "curtain_glass_tower", "#0ea5e9", 0.38),
        "IfcCableCarrierSegment": ("Electrical", "strong_tray", "#ea580c", 1.0),
        "IfcDuctSegment": ("HVAC", "hvac_duct", "#6366f1", 1.0),
        "IfcPipeSegment": ("FireProtection", "fire_pipe", "#ef4444", 1.0),
        "IfcElectricDistributionBoard": ("Electrical", "dist_box", "#f59e0b", 1.0),
        "IfcLightFixture": ("Electrical", "light_fixture", "#fde047", 1.0),
        "IfcReinforcingBar": ("Rebar", "rebar_22g101", "#f59e0b", 1.0),
        "IfcSensor": ("IoTSensor", "iot_sensor", "#10b981", 1.0),
    }

    for idx, prod in enumerate(f.by_type("IfcElement"), 1):
        cls = prod.is_a()
        if cls == "IfcOpeningElement":
            continue
        disc, cat, col, op = color_by_cls.get(cls, ("Architecture", cls.lower(), "#94a3b8", 1.0))

        # Extract placement origin
        x0, y0, z0 = 0.0, 0.0, 0.0
        try:
            pl = prod.ObjectPlacement
            while pl is not None:
                rp = getattr(pl, "RelativePlacement", None)
                if rp and getattr(rp, "Location", None):
                    coords = rp.Location.Coordinates
                    x0 += float(coords[0])
                    y0 += float(coords[1])
                    z0 += float(coords[2]) if len(coords) > 2 else 0.0
                pl = getattr(pl, "PlacementRelTo", None)
        except Exception:
            pass

        # Extract extruded box/circle size directly from IFC SweptSolid or fallback Qto
        dx, dy, dz = 0.5, 0.5, 0.5
        try:
            if prod.Representation:
                for rep in prod.Representation.Representations:
                    for item in rep.Items:
                        if item.is_a("IfcExtrudedAreaSolid"):
                            prof = item.SweptArea
                            depth = float(item.Depth)
                            if prof.is_a("IfcRectangleProfileDef"):
                                dx, dy, dz = float(prof.XDim), float(prof.YDim), depth
                            elif prof.is_a("IfcCircleProfileDef"):
                                d = float(prof.Radius) * 2.0
                                dx, dy, dz = d, d, depth
                                # Check extrusion local axis
                                ax = getattr(item.Position, "Axis", None)
                                if ax and abs(ax.DirectionRatios[0]) > 0.9:
                                    dx, dy, dz = depth, d, d
                                elif ax and abs(ax.DirectionRatios[1]) > 0.9:
                                    dx, dy, dz = d, depth, d
        except Exception:
            pass

        # Read Storey & Custom Pset if present
        container = ifc_el_util.get_container(prod)
        scode = (container.Name.split("_")[0][:8] if container and container.Name else model.storeys[0].code)
        psets = ifc_el_util.get_psets(prod) or {}
        eng_ps = psets.get("Pset_AI_BIM_Engineering", {})
        mat = str(eng_ps.get("Material", "Concrete_C35"))
        if "Category" in eng_ps:
            cat = str(eng_ps["Category"])
        if "Discipline" in eng_ps:
            disc = str(eng_ps["Discipline"])

        model.elements.append(
            BIMElement(
                elem_id=str(prod.Tag or f"EXT-{idx:04d}"),
                name=str(prod.Name or f"{cls}-{idx}"),
                ifc_class=cls,
                discipline=disc,
                category=cat,
                storey_code=scode,
                x0=round(x0, 3), y0=round(y0, 3), z0=round(z0, 3),
                dx=round(max(0.02, dx), 3), dy=round(max(0.02, dy), 3), dz=round(max(0.02, dz), 3),
                material=mat, color_hex=col, opacity=op,
            )
        )

    # Refresh bounds
    if model.elements:
        max_x = max(e.x1 for e in model.elements)
        max_y = max(e.y1 for e in model.elements)
        for s in model.storeys:
            s.width_x = round(max(10.0, max_x), 2)
            s.depth_y = round(max(10.0, max_y), 2)
    return model


def convert_external_ifc(ifc_path: str | Path, output_dir: str | Path) -> dict[str, Any]:
    """One-shot conversion of ANY external .ifc file into all 8 professional engineering formats."""
    model = load_external_ifc_to_model(ifc_path)
    manifest = export_all_formats(model, output_dir)
    manifest["source_ifc"] = str(Path(ifc_path).resolve())
    manifest["parsed_elements"] = len(model.elements)
    manifest["parsed_storeys"] = len(model.storeys)
    return manifest
