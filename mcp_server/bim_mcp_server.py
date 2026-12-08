"""Standard Model Context Protocol (MCP) Server for AI-BIM V2 Flagship (8 Engineering Tools)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from engine.dxf_to_bim import create_sample_commercial_dxf, lift_dxf_to_bim
from engine.format_converter import convert_external_ifc
from engine.pareto_optimizer import generate_pareto_schemes
from engine.pipeline import DEFAULT_PRICE_CONFIG, STUDIO_ROOT, compare_two_runs, run_full_pipeline
from engine.schema import BuildingSpec
from engine.structural_check import auto_heal_spec, run_structural_and_code_checks

mcp = FastMCP("ai-bim-commercial-office-v2")


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in patch.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


@mcp.tool()
def get_default_commercial_office_spec() -> str:
    """Return the default Commercial Plaza & Grade-A Office BuildingSpec JSON template."""
    return (STUDIO_ROOT / "configs" / "commercial_plaza_office_default.json").read_text(encoding="utf-8")


@mcp.tool()
def validate_and_design_spec(spec_json: str) -> str:
    """Validate a BuildingSpec JSON and run deterministic structural/architectural/MEP code pre-checks."""
    spec = BuildingSpec.model_validate_json(spec_json)
    findings = run_structural_and_code_checks(spec)
    return json.dumps(
        {
            "valid": True,
            "project_name": spec.project_name,
            "above_ground_height_m": spec.total_above_ground_height,
            "findings": [f.__dict__ for f in findings],
        },
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
def auto_heal_bim_spec(spec_json: str) -> str:
    """Run AI Self-Healing Closed-Loop Optimizer to fix structural/clearance/MEP code violations to 100% PASS."""
    spec = BuildingSpec.model_validate_json(spec_json)
    healed, logs = auto_heal_spec(spec)
    return json.dumps(
        {"healed_spec": healed.model_dump(), "healing_log": logs},
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
def generate_bim_project(spec_json: str) -> str:
    """Generate V2 Flagship IFC4 model (Arch+Struct+HVAC+Fire+Elec+22G101 Rebar), 4D/5D cockpit HTML, BOQ Excel & audit report."""
    spec = BuildingSpec.model_validate_json(spec_json)
    summary, _ = run_full_pipeline(spec)
    return json.dumps(summary, ensure_ascii=False, indent=2)


@mcp.tool()
def modify_bim_spec_and_rebuild(base_project_name: str, patch_json: str, new_project_name: str) -> str:
    """Incrementally patch an existing project spec, rebuild full V2 deliverables, and return before-vs-after delta."""
    base_dir = STUDIO_ROOT / "outputs" / base_project_name
    base_dict = json.loads((base_dir / "building_spec.json").read_text(encoding="utf-8"))
    merged = _deep_merge(base_dict, json.loads(patch_json))
    merged["project_name"] = new_project_name
    new_spec = BuildingSpec.model_validate(merged)
    new_summary, _ = run_full_pipeline(new_spec)
    base_sum_p = base_dir / "run_summary.json"
    delta = compare_two_runs(json.loads(base_sum_p.read_text(encoding="utf-8")), new_summary) if base_sum_p.exists() else {}
    return json.dumps({"new_summary": new_summary, "comparison_delta": delta}, ensure_ascii=False, indent=2)


@mcp.tool()
def generate_pareto_design_schemes(spec_json: str) -> str:
    """Generate and evaluate 3 Pareto-optimal 100% code-compliant variants (Economic, Balanced, Low-Carbon)."""
    spec = BuildingSpec.model_validate_json(spec_json)
    schemes = generate_pareto_schemes(spec, DEFAULT_PRICE_CONFIG)
    return json.dumps({"schemes": [{k: v for k, v in s.items() if k != "spec"} for s in schemes]}, ensure_ascii=False, indent=2)


@mcp.tool()
def lift_dxf_floorplan_to_bim(dxf_path: str = "", floors: int = 6) -> str:
    """Parse a 2D AutoCAD .dxf floor plan (or built-in sample if omitted) and auto-lift it into a 3D IFC4 BIM model."""
    p = Path(dxf_path) if dxf_path else (STUDIO_ROOT / "configs" / "sample_commercial_floor.dxf")
    if not p.exists():
        create_sample_commercial_dxf(p)
    _, summary = lift_dxf_to_bim(p, STUDIO_ROOT / "outputs" / f"dxf_lifted_{p.stem}", floors=floors)
    return json.dumps(summary, ensure_ascii=False, indent=2)


@mcp.tool()
def convert_any_ifc_to_all_formats(ifc_path: str) -> str:
    """Convert ANY external .ifc file into 8 cross-software formats (Revit pyRevit, GB50500 QTO XML/CSV, ETABS .e2k, Abaqus .inp, PKPM JSON, AutoCAD 2D .dxf, .glb/.obj, .bimdsl)."""
    p = Path(ifc_path)
    manifest = convert_external_ifc(p, STUDIO_ROOT / "outputs" / f"converted_{p.stem}")
    return json.dumps(manifest, ensure_ascii=False, indent=2)


@mcp.tool()
def inspect_ifc_model(ifc_path: str) -> str:
    """Inspect any IFC file and summarize spatial hierarchy and element counts by IFC class."""
    import ifcopenshell

    f = ifcopenshell.open(ifc_path)
    storeys = [{"name": s.Name, "elevation_m": s.Elevation} for s in f.by_type("IfcBuildingStorey")]
    class_counts: dict[str, int] = {}
    for prod in f.by_type("IfcElement"):
        class_counts[prod.is_a()] = class_counts.get(prod.is_a(), 0) + 1
    return json.dumps(
        {
            "ifc_schema": f.schema,
            "storey_count": len(storeys),
            "total_elements": sum(class_counts.values()),
            "elements_by_ifc_class": dict(sorted(class_counts.items(), key=lambda kv: -kv[1])),
        },
        ensure_ascii=False,
        indent=2,
    )


if __name__ == "__main__":
    mcp.run()
