"""Unified single-source-of-truth BIM geometry and element model (V2 Flagship).

Supports:
  - Axis-aligned rectangular prisms ("box") with optional floor-slab openings
  - True 3D cylindrical pipes & 22G101 reinforcing bars ("cylinder_x" | "cylinder_y" | "cylinder_z")
  - 4D construction schedule metadata (start_week / end_week) on every element
  - 100% geometric consistency across IFC4 export, WebGL PBR cockpit, clash check, and BOQ
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RectVoid:
    """Rectangular plan opening inside a horizontal slab (e.g., atrium or core shaft)."""

    name: str
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def area(self) -> float:
        return max(0.0, self.x1 - self.x0) * max(0.0, self.y1 - self.y0)


@dataclass
class BIMElement:
    """A single BIM element with deterministic 3D geometry, 4D timing, and engineering metadata."""

    elem_id: str
    name: str
    ifc_class: str
    discipline: str  # Architecture | Structure | Electrical | HVAC | FireProtection | Rebar | SiteContext
    category: str
    storey_code: str
    x0: float
    y0: float
    z0: float
    dx: float
    dy: float
    dz: float
    material: str = "Concrete_C35"
    color_hex: str = "#9aa5b1"
    opacity: float = 1.0
    shape: str = "box"  # box | cylinder_x | cylinder_y | cylinder_z
    start_week: int = 1
    end_week: int = 1
    voids: list[RectVoid] = field(default_factory=list)
    properties: dict[str, Any] = field(default_factory=dict)

    @property
    def x1(self) -> float:
        return self.x0 + self.dx

    @property
    def y1(self) -> float:
        return self.y0 + self.dy

    @property
    def z1(self) -> float:
        return self.z0 + self.dz

    @property
    def net_plan_area(self) -> float:
        gross = self.dx * self.dy
        void_area = sum(v.area for v in self.voids)
        return max(0.0, gross - void_area)

    @property
    def volume(self) -> float:
        if self.shape == "cylinder_x":
            r = 0.25 * (self.dy + self.dz)
            return math.pi * r * r * self.dx
        if self.shape == "cylinder_y":
            r = 0.25 * (self.dx + self.dz)
            return math.pi * r * r * self.dy
        if self.shape == "cylinder_z":
            r = 0.25 * (self.dx + self.dy)
            return math.pi * r * r * self.dz
        return self.net_plan_area * self.dz

    @property
    def facade_area(self) -> float:
        return max(self.dx, self.dy) * self.dz

    @property
    def length(self) -> float:
        return max(self.dx, self.dy, self.dz)


@dataclass
class StoreyInfo:
    code: str
    name: str
    zone: str  # Basement | Podium | Tower | Roof
    elevation: float
    height: float
    x0: float
    y0: float
    width_x: float
    depth_y: float
    net_gfa: float = 0.0


@dataclass
class AuditFinding:
    code: str
    discipline: str
    severity: str  # PASS | WARNING | FAIL
    title: str
    metric: str
    standard_ref: str
    detail: str
    recommendation: str = ""


@dataclass
class ClashRecord:
    clash_id: str
    storey_code: str
    elem_a_id: str
    elem_a_name: str
    elem_b_id: str
    elem_b_name: str
    overlap_mm: float
    x: float
    y: float
    z: float
    severity: str
    description: str


@dataclass
class BIMModelData:
    project_name: str
    project_title: str
    storeys: list[StoreyInfo] = field(default_factory=list)
    elements: list[BIMElement] = field(default_factory=list)
    findings: list[AuditFinding] = field(default_factory=list)
    clashes: list[ClashRecord] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def get_core_bounds(self) -> tuple[float, float, float, float]:
        return self.metadata["core_bounds"]

    def get_elec_shaft_bounds(self) -> tuple[float, float, float, float]:
        return self.metadata["elec_shaft_bounds"]
