"""Geometric Quantity Takeoff (BOQ), Cost Estimation, Carbon Footprint & Formula-Linked Excel Exporter (V2)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .geometry_model import BIMModelData
from .schema import BuildingSpec


@dataclass
class BOQLine:
    code: str
    discipline: str
    item_name: str
    unit: str
    quantity: float
    unit_price: float
    remark: str

    @property
    def subtotal(self) -> float:
        return round(self.quantity * self.unit_price, 2)


def compute_cost_and_boq(
    spec: BuildingSpec,
    model: BIMModelData,
    price_config_path: str | Path,
) -> dict[str, Any]:
    """Extract deterministic quantities from BIMModelData (including C50, HVAC ducts, fire pipes & reroutes)."""
    cfg = json.loads(Path(price_config_path).read_text(encoding="utf-8"))
    prices = cfg["unit_prices"]
    rebar_rates = cfg["rebar_kg_per_m3"]
    carbon_fac = cfg["carbon_factors"]

    conc_vol = {"C30": 0.0, "C35": 0.0, "C40": 0.0, "C45": 0.0, "C50": 0.0}
    rebar_kg = 0.0
    cw_tower_m2 = 0.0
    cw_podium_m2 = 0.0
    fins_m2 = 0.0
    strong_tray_m = 0.0
    weak_tray_m = 0.0
    vbus_m = 0.0
    hvac_duct_m = 0.0
    fire_pipe_m = 0.0
    dist_box_ea = 0
    light_ea = 0
    substation_sets = 1 if spec.electrical.enable_electrical else 0
    reroute_fittings = int(model.metadata.get("mep_reroute_count", 0))

    storey_counts: dict[str, dict[str, int]] = {
        s.code: {"Structure": 0, "Architecture": 0, "MEP": 0, "Total": 0} for s in model.storeys
    }

    for e in model.elements:
        if e.discipline in ("SiteContext", "ConstructionSite"):
            continue
        if e.storey_code in storey_counts:
            if e.discipline in ("Structure", "Rebar"):
                storey_counts[e.storey_code]["Structure"] += 1
            elif e.discipline == "Architecture":
                storey_counts[e.storey_code]["Architecture"] += 1
            else:
                storey_counts[e.storey_code]["MEP"] += 1
            storey_counts[e.storey_code]["Total"] += 1

        if e.material.startswith("Concrete_"):
            grade = e.material.split("_", 1)[1]
            if grade in conc_vol:
                conc_vol[grade] += e.volume
            rate = rebar_rates.get(e.category, 0.0)
            if e.category in ("primary_beam", "secondary_beam"):
                rate = rebar_rates["beam"]
            rebar_kg += e.volume * rate

        if e.category == "curtain_glass_tower":
            cw_tower_m2 += e.facade_area
        elif e.category == "curtain_glass_podium":
            cw_podium_m2 += e.facade_area
        elif e.category == "arch_fin":
            fins_m2 += e.facade_area
        elif e.category == "strong_tray":
            strong_tray_m += e.length
        elif e.category == "weak_tray":
            weak_tray_m += e.length
        elif e.category == "vertical_busway":
            vbus_m += e.length
        elif e.category == "hvac_duct":
            hvac_duct_m += e.length
        elif e.category in ("fire_pipe", "mep_reroute_offset"):
            fire_pipe_m += e.length
        elif e.category == "dist_box":
            dist_box_ea += 1
        elif e.category == "light_fixture":
            light_ea += 1

    gfa_basement = sum(s.net_gfa for s in model.storeys if s.zone == "Basement")
    gfa_podium = sum(s.net_gfa for s in model.storeys if s.zone == "Podium")
    gfa_tower = sum(s.net_gfa for s in model.storeys if s.zone == "Tower")
    gfa_total = gfa_basement + gfa_podium + gfa_tower
    rebar_ton = rebar_kg / 1000.0
    total_floors_served = spec.levels.basement_floors + spec.levels.podium_floors + spec.levels.tower_floors

    lines: list[BOQLine] = [
        BOQLine("STR-01", "结构工程", "现浇混凝土 C30（女儿墙及低碳梁板）", "m³", round(conc_vol["C30"], 2), prices["concrete_C30_m3"], "BIM 实测体积汇总"),
        BOQLine("STR-02", "结构工程", "现浇混凝土 C35（梁、楼板、地下室基础/外墙）", "m³", round(conc_vol["C35"], 2), prices["concrete_C35_m3"], "BIM 实测体积汇总"),
        BOQLine("STR-03", "结构工程", "现浇混凝土 C40（塔楼高区柱及核心筒）", "m³", round(conc_vol["C40"], 2), prices["concrete_C40_m3"], "BIM 实测体积汇总"),
        BOQLine("STR-04", "结构工程", "现浇混凝土 C45（低区柱及核心筒）", "m³", round(conc_vol["C45"], 2), prices["concrete_C45_m3"], "BIM 实测体积汇总"),
        BOQLine("STR-05", "结构工程", "高强现浇混凝土 C50（自愈调优底层高轴力框柱）", "m³", round(conc_vol["C50"], 2), prices.get("concrete_C50_m3", 765.0), "BIM 实测体积汇总"),
        BOQLine("STR-06", "结构工程", "钢筋制作安装（HRB400E，结合22G101配筋校核）", "t", round(rebar_ton, 2), prices["rebar_ton"], "按构件类别含钢率与22G101节点校核"),
        BOQLine("STR-07", "结构工程", "模板支撑与施工措施费", "m²", round(gfa_total, 2), prices["formwork_scaffold_m2_gfa"], "按总建筑面积计列"),
        BOQLine("ARC-01", "建筑幕墙与装饰", "办公塔楼单元式双银 Low-E 玻璃幕墙", "m²", round(cw_tower_m2, 2), prices["curtain_wall_tower_m2"], "BIM 立面实测面积"),
        BOQLine("ARC-02", "建筑幕墙与装饰", "商业裙房大面玻璃幕墙与悬挑雨棚", "m²", round(cw_podium_m2, 2), prices["curtain_wall_podium_m2"], "BIM 裙房立面实测"),
        BOQLine("ARC-03", "建筑幕墙与装饰", "塔楼立面竖向金属遮阳鳍片与屋顶亮化塔冠", "m²", round(fins_m2, 2), prices.get("arch_fins_m2", 680.0), "BIM 造型鳍片实测展开面积"),
        BOQLine("ARC-04", "建筑幕墙与装饰", "商业广场公区精装修及空中花园露台", "m²", round(gfa_podium, 2), prices["interior_fitout_commercial_m2"], "按裙房净面积计列"),
        BOQLine("ARC-05", "建筑幕墙与装饰", "甲级办公楼公区及标准层装修", "m²", round(gfa_tower, 2), prices["interior_fitout_office_m2"], "按塔楼净面积计列"),
        BOQLine("ARC-06", "建筑幕墙与装饰", "地下车库地坪及设备间初装", "m²", round(gfa_basement, 2), prices["basement_fitout_m2"], "按地下室净面积计列"),
        BOQLine("ELC-01", "电气安装工程", "10kV/0.4kV 地下室变配电所成套设备", "套", float(substation_sets), prices["elec_substation_set"], "含高低压柜及变压器"),
        BOQLine("ELC-02", "电气安装工程", "强电竖向密集型母线槽（1600A）", "m", round(vbus_m, 2), prices["elec_vertical_busway_m"], "BIM 竖井实测长度"),
        BOQLine("ELC-03", "电气安装工程", "强电水平镀锌电缆桥架", "m", round(strong_tray_m, 2), prices["elec_tray_strong_m"], "BIM 实测长度"),
        BOQLine("ELC-04", "电气安装工程", "弱电智能化屏蔽桥架（含竖向）", "m", round(weak_tray_m, 2), prices["elec_tray_weak_m"], "BIM 实测长度"),
        BOQLine("ELC-05", "电气安装工程", "楼层强弱电配电箱及弱电机柜", "台", float(dist_box_ea), prices["elec_floor_dist_box_ea"], "BIM 实测计数"),
        BOQLine("ELC-06", "电气安装工程", "LED 节能照明灯盘安装", "套", float(light_ea), prices["elec_light_fixture_ea"], "BIM 实测计数"),
        BOQLine("ELC-07", "电气安装工程", "高低压电缆及末端管线穿线", "m²", round(gfa_total, 2), prices["elec_cable_wiring_m2_gfa"], "按总建筑面积计列"),
        BOQLine("MEP-01", "暖通与消防管综", "暖通空调镀锌主风管及竖井风道", "m", round(hvac_duct_m, 2), prices.get("hvac_duct_m", 420.0), "BIM 风管实测长度"),
        BOQLine("MEP-02", "暖通与消防管综", "消防自动喷淋主立管及水平干支管（DN100/150）", "m", round(fire_pipe_m, 2), prices.get("fire_pipe_m", 245.0), "BIM 圆管实测长度"),
        BOQLine("MEP-03", "暖通与消防管综", "AI 管综智能翻弯异形弯头及支吊架增量", "处", float(reroute_fittings), prices.get("mep_reroute_fitting_ea", 1250.0), "BIM AI 自动翻弯实测处数"),
        BOQLine("MEP-04", "暖通与消防管综", "垂直电梯与中庭自动扶梯系统", "层", float(total_floors_served), prices["elevator_escalator_lump_per_floor"], "按服务总层数计列"),
        BOQLine("MEP-05", "暖通与消防管综", "冷热源主机、末端风机盘管及给排水配套", "m²", round(gfa_total, 2), prices.get("hvac_chiller_terminal_allowance_m2_gfa", 360.0), "设备机房及末端暂估"),
    ]

    discipline_totals: dict[str, float] = {}
    for ln in lines:
        discipline_totals[ln.discipline] = round(discipline_totals.get(ln.discipline, 0.0) + ln.subtotal, 2)

    total_cost = round(sum(ln.subtotal for ln in lines), 2)
    cost_per_m2 = round(total_cost / gfa_total, 2) if gfa_total > 0 else 0.0

    carbon_conc_t = sum(
        conc_vol[gr] * carbon_fac.get(f"concrete_{gr}_kgCO2_per_m3", 350.0) for gr in conc_vol
    ) / 1000.0
    carbon_rebar_t = rebar_ton * carbon_fac["rebar_kgCO2_per_ton"] / 1000.0
    carbon_cw_t = (cw_tower_m2 + cw_podium_m2) * carbon_fac["curtain_wall_kgCO2_per_m2"] / 1000.0
    total_carbon_t = round(carbon_conc_t + carbon_rebar_t + carbon_cw_t, 2)
    carbon_per_m2_kg = round(total_carbon_t * 1000.0 / gfa_total, 1) if gfa_total > 0 else 0.0

    return {
        "gfa": {
            "basement_m2": round(gfa_basement, 2),
            "podium_m2": round(gfa_podium, 2),
            "tower_m2": round(gfa_tower, 2),
            "total_m2": round(gfa_total, 2),
        },
        "quantities": {
            "concrete_total_m3": round(sum(conc_vol.values()), 2),
            "concrete_by_grade_m3": {k: round(v, 2) for k, v in conc_vol.items()},
            "rebar_total_ton": round(rebar_ton, 2),
            "rebar_kg_per_m2": round(rebar_kg / gfa_total, 1) if gfa_total > 0 else 0.0,
            "curtain_wall_total_m2": round(cw_tower_m2 + cw_podium_m2, 2),
            "strong_tray_m": round(strong_tray_m, 2),
            "weak_tray_m": round(weak_tray_m, 2),
            "vertical_busway_m": round(vbus_m, 2),
            "hvac_duct_m": round(hvac_duct_m, 2),
            "fire_pipe_m": round(fire_pipe_m, 2),
            "mep_reroute_count": reroute_fittings,
            "dist_box_ea": dist_box_ea,
            "light_fixture_ea": light_ea,
        },
        "cost": {
            "total_cny": total_cost,
            "total_wan_cny": round(total_cost / 10000.0, 2),
            "cost_per_m2_cny": cost_per_m2,
            "by_discipline_cny": discipline_totals,
        },
        "carbon": {
            "concrete_tCO2e": round(carbon_conc_t, 2),
            "rebar_tCO2e": round(carbon_rebar_t, 2),
            "curtain_wall_tCO2e": round(carbon_cw_t, 2),
            "total_tCO2e": total_carbon_t,
            "intensity_kgCO2_per_m2": carbon_per_m2_kg,
        },
        "lines": lines,
        "storey_counts": storey_counts,
    }


def export_cost_excel(
    spec: BuildingSpec,
    model: BIMModelData,
    summary: dict[str, Any],
    output_xlsx_path: str | Path,
) -> Path:
    """Write a formula-linked corporate BOQ & Cost Excel workbook (including 22G101 rebar joint schedule)."""
    out = Path(output_xlsx_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws_sum = wb.active
    ws_sum.title = "1_总造价与经济指标"
    ws_boq = wb.create_sheet("2_分部分项工程量清单")
    ws_flr = wb.create_sheet("3_分楼层BIM构件统计")
    ws_reb = wb.create_sheet("4_22G101节点钢筋下料表")

    navy_fill = PatternFill("solid", fgColor="0F172A")
    sub_fill = PatternFill("solid", fgColor="E2E8F0")
    total_fill = PatternFill("solid", fgColor="FEF3C7")
    white_bold = Font(name="Microsoft YaHei", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Microsoft YaHei", size=14, bold=True, color="0F172A")
    bold_font = Font(name="Microsoft YaHei", size=10, bold=True, color="0F172A")
    reg_font = Font(name="Microsoft YaHei", size=10, color="1E293B")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Sheet 2: BOQ
    ws_boq["A1"] = f"{spec.project_title} — 全专业 BIM 实测工程量与成本核算清单"
    ws_boq["A1"].font = title_font
    ws_boq.merge_cells("A1:H1")
    headers = ["编码", "专业分类", "分部分项名称", "单位", "BIM实测工程量", "综合单价(元)", "合价(元)", "数据溯源说明"]
    for c_idx, h in enumerate(headers, 1):
        cell = ws_boq.cell(row=3, column=c_idx, value=h)
        cell.fill, cell.font, cell.alignment, cell.border = navy_fill, white_bold, Alignment(horizontal="center", vertical="center"), border

    lines: list[BOQLine] = summary["lines"]
    start_row = 4
    for i, ln in enumerate(lines):
        r = start_row + i
        for c_idx, v in enumerate([ln.code, ln.discipline, ln.item_name, ln.unit, ln.quantity, ln.unit_price, f"=ROUND(E{r}*F{r},2)", ln.remark], 1):
            cell = ws_boq.cell(row=r, column=c_idx, value=v)
            cell.font, cell.border = reg_font, border
            if c_idx in (1, 4):
                cell.alignment = Alignment(horizontal="center")
            elif c_idx in (5, 6, 7):
                cell.alignment = Alignment(horizontal="right")
                cell.number_format = "#,##0.00"

    end_row = start_row + len(lines) - 1
    tot_row = end_row + 1
    ws_boq.cell(row=tot_row, column=1, value="TOTAL").font = bold_font
    ws_boq.cell(row=tot_row, column=3, value="工程建安造价合计（含税估算）").font = bold_font
    tot_cell = ws_boq.cell(row=tot_row, column=7, value=f"=SUM(G{start_row}:G{end_row})")
    tot_cell.font, tot_cell.number_format = bold_font, "#,##0.00"
    for c_idx in range(1, 9):
        ws_boq.cell(row=tot_row, column=c_idx).fill = total_fill
        ws_boq.cell(row=tot_row, column=c_idx).border = border
    for i, w in enumerate([10, 18, 42, 8, 16, 15, 18, 36], 1):
        ws_boq.column_dimensions[get_column_letter(i)].width = w

    # Sheet 1: Summary
    ws_sum["A1"] = f"{spec.project_title} — 经济技术指标与造价总览"
    ws_sum["A1"].font = title_font
    ws_sum.merge_cells("A1:D1")
    kpi_rows = [
        ("工程项目名称", spec.project_title, "地上建筑总高度 (m)", spec.total_above_ground_height),
        ("地下室建筑面积 (m²)", summary["gfa"]["basement_m2"], "商业裙房净面积 (m²)", summary["gfa"]["podium_m2"]),
        ("办公塔楼净面积 (m²)", summary["gfa"]["tower_m2"], "总建筑面积 GFA (m²)", summary["gfa"]["total_m2"]),
        ("混凝土总用量 (m³)", summary["quantities"]["concrete_total_m3"], "估算钢筋总用量 (t)", summary["quantities"]["rebar_total_ton"]),
        ("单方含钢量 (kg/m²)", summary["quantities"]["rebar_kg_per_m2"], "幕墙总面积 (m²)", summary["quantities"]["curtain_wall_total_m2"]),
        ("强弱电桥架总长 (m)", round(summary["quantities"]["strong_tray_m"] + summary["quantities"]["weak_tray_m"], 2), "暖通风管 / 消防管 (m)", f"{summary['quantities']['hvac_duct_m']} / {summary['quantities']['fire_pipe_m']}"),
        ("AI 管综自动翻弯处数", summary["quantities"]["mep_reroute_count"], "单位面积隐含碳 (kgCO₂/m²)", summary["carbon"]["intensity_kgCO2_per_m2"]),
    ]
    for idx, (k1, v1, k2, v2) in enumerate(kpi_rows, 3):
        for col, val, is_key in [(1, k1, True), (2, v1, False), (3, k2, True), (4, v2, False)]:
            c = ws_sum.cell(row=idx, column=col, value=val)
            c.border = border
            c.font = bold_font if is_key else reg_font
            if is_key:
                c.fill = sub_fill
            elif isinstance(val, (int, float)):
                c.number_format = "#,##0.00"

    r0 = 12
    for col, title in enumerate(["专业成本构成", "造价合计 (元)", "造价 (万元)", "占总造价比例"], 1):
        c = ws_sum.cell(row=r0, column=col, value=title)
        c.fill, c.font, c.alignment, c.border = navy_fill, white_bold, Alignment(horizontal="center"), border

    disc_order = ["结构工程", "建筑幕墙与装饰", "电气安装工程", "暖通与消防管综"]
    d_start = r0 + 1
    d_tot = d_start + len(disc_order)
    for i, disc in enumerate(disc_order):
        r = d_start + i
        ws_sum.cell(row=r, column=1, value=disc).font = reg_font
        ws_sum.cell(row=r, column=2, value=f"=SUMIF('2_分部分项工程量清单'!$B${start_row}:$B${end_row},A{r},'2_分部分项工程量清单'!$G${start_row}:$G${end_row})").number_format = "#,##0.00"
        ws_sum.cell(row=r, column=3, value=f"=ROUND(B{r}/10000,2)").number_format = "#,##0.00"
        ws_sum.cell(row=r, column=4, value=f"=B{r}/$B${d_tot}").number_format = "0.0%"
        for col in range(1, 5):
            ws_sum.cell(row=r, column=col).border = border

    ws_sum.cell(row=d_tot, column=1, value="项目估算总造价").font = bold_font
    ws_sum.cell(row=d_tot, column=2, value=f"=SUM(B{d_start}:B{d_tot-1})").number_format = "#,##0.00"
    ws_sum.cell(row=d_tot, column=3, value=f"=ROUND(B{d_tot}/10000,2)").number_format = "#,##0.00"
    ws_sum.cell(row=d_tot, column=4, value=1.0).number_format = "0.0%"
    for col in range(1, 5):
        ws_sum.cell(row=d_tot, column=col).fill = total_fill
        ws_sum.cell(row=d_tot, column=col).font = bold_font
        ws_sum.cell(row=d_tot, column=col).border = border

    u_row = d_tot + 1
    ws_sum.cell(row=u_row, column=1, value="单方造价指标 (元/m²)").font = bold_font
    ws_sum.cell(row=u_row, column=2, value=f"=ROUND(B{d_tot}/D5,2)").number_format = "#,##0.00"
    for col in range(1, 5):
        ws_sum.cell(row=u_row, column=col).border = border
    for col, w in [(1, 26), (2, 24), (3, 26), (4, 24)]:
        ws_sum.column_dimensions[get_column_letter(col)].width = w

    # Sheet 3: Storeys
    ws_flr["A1"] = "分楼层全专业 BIM 构件统计与净面积明细"
    ws_flr["A1"].font = title_font
    ws_flr.merge_cells("A1:H1")
    for c_idx, h in enumerate(["楼层编码", "楼层名称", "分区", "底标高(m)", "层高(m)", "净面积(m²)", "结构/钢筋构件数", "建筑+机电管综构件数"], 1):
        c = ws_flr.cell(row=3, column=c_idx, value=h)
        c.fill, c.font, c.alignment, c.border = navy_fill, white_bold, Alignment(horizontal="center"), border
    for idx, s in enumerate(model.storeys, 4):
        sc = summary["storey_counts"].get(s.code, {})
        for c_idx, v in enumerate([s.code, s.name, s.zone, s.elevation, s.height, s.net_gfa, sc.get("Structure", 0), sc.get("Architecture", 0) + sc.get("MEP", 0)], 1):
            c = ws_flr.cell(row=idx, column=c_idx, value=v)
            c.font, c.border = reg_font, border
            if c_idx in (4, 5, 6):
                c.number_format = "#,##0.00"
    for i, w in enumerate([10, 28, 12, 12, 10, 14, 16, 20], 1):
        ws_flr.column_dimensions[get_column_letter(i)].width = w

    # Sheet 4: 22G101 Rebar Joint Schedule
    ws_reb["A1"] = "22G101-1 关键梁柱核心节点三维钢筋下料算量表"
    ws_reb["A1"].font = title_font
    ws_reb.merge_cells("A1:F1")
    rj = model.metadata.get("rebar_joint")
    if rj:
        ws_reb["A2"] = f"平法标注：{rj['kz_callout']}  ||  {rj['kl_callout']}"
        ws_reb["A2"].font = bold_font
        ws_reb.merge_cells("A2:F2")
        for c_idx, h in enumerate(["构件编号", "钢筋部位", "规格型号", "根数/套数", "单根下料长(m)", "总重(kg)"], 1):
            c = ws_reb.cell(row=4, column=c_idx, value=h)
            c.fill, c.font, c.alignment, c.border = navy_fill, white_bold, Alignment(horizontal="center"), border
        for idx, row in enumerate(rj["schedule"], 5):
            for c_idx, v in enumerate([row["member"], row["part"], row["spec"], row["count"], row["unit_len_m"], row["total_kg"]], 1):
                c = ws_reb.cell(row=idx, column=c_idx, value=v)
                c.font, c.border = reg_font, border
        tot_r = 5 + len(rj["schedule"])
        ws_reb.cell(row=tot_r, column=1, value="节点钢筋总计").font = bold_font
        ws_reb.cell(row=tot_r, column=6, value=f"=SUM(F5:F{tot_r-1})").font = bold_font
        for c_idx in range(1, 7):
            ws_reb.cell(row=tot_r, column=c_idx).fill = total_fill
            ws_reb.cell(row=tot_r, column=c_idx).border = border
    for i, w in enumerate([18, 28, 26, 12, 16, 14], 1):
        ws_reb.column_dimensions[get_column_letter(i)].width = w

    wb.save(out)
    return out
