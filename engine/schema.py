"""Strict Pydantic schema for AI-driven Commercial Plaza & Office BIM V2 Flagship."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, model_validator


class GridSpec(BaseModel):
    bay_x: float = Field(8.4, ge=6.0, le=12.0, description="X向标准柱距 (m)")
    bay_y: float = Field(8.4, ge=6.0, le=12.0, description="Y向标准柱距 (m)")
    podium_bays_x: int = Field(7, ge=4, le=14, description="裙房及地下室X向跨数")
    podium_bays_y: int = Field(6, ge=4, le=12, description="裙房及地下室Y向跨数")
    tower_bays_x: int = Field(5, ge=3, le=10, description="办公塔楼X向跨数")
    tower_bays_y: int = Field(4, ge=3, le=8, description="办公塔楼Y向跨数")
    tower_offset_x: int = Field(1, ge=0, description="塔楼相对裙房X向起始轴网偏移跨数")
    tower_offset_y: int = Field(1, ge=0, description="塔楼相对裙房Y向起始轴网偏移跨数")

    @model_validator(mode="after")
    def validate_tower_inside_podium(self) -> "GridSpec":
        if self.tower_offset_x + self.tower_bays_x > self.podium_bays_x:
            raise ValueError("塔楼X向超出裙房范围，请减小 tower_bays_x 或 tower_offset_x")
        if self.tower_offset_y + self.tower_bays_y > self.podium_bays_y:
            raise ValueError("塔楼Y向超出裙房范围，请减小 tower_bays_y 或 tower_offset_y")
        return self


class LevelSpec(BaseModel):
    basement_floors: int = Field(2, ge=0, le=5, description="地下车库及设备层数")
    basement_height: float = Field(3.9, ge=3.2, le=5.5, description="地下室层高 (m)")
    podium_floors: int = Field(3, ge=1, le=6, description="商业裙房层数")
    podium_height: float = Field(5.1, ge=4.2, le=6.6, description="商业裙房层高 (m)")
    tower_floors: int = Field(12, ge=2, le=40, description="办公塔楼标准层数")
    tower_height: float = Field(4.2, ge=3.4, le=5.2, description="办公塔楼标准层高 (m)")
    roof_penthouse_height: float = Field(4.5, ge=3.0, le=7.5, description="屋顶电梯机房/冠部造型高度 (m)")


class ArchitectureSpec(BaseModel):
    has_atrium: bool = Field(True, description="商业裙房是否设置通高采光中庭")
    atrium_start_bay_x: int = Field(2, ge=1, description="中庭X向起始跨号")
    atrium_bays_x: int = Field(3, ge=1, le=6, description="中庭X向跨数")
    atrium_start_bay_y: int = Field(2, ge=1, description="中庭Y向起始跨号")
    atrium_bays_y: int = Field(2, ge=1, le=5, description="中庭Y向跨数")
    core_wall_thickness: float = Field(0.4, ge=0.25, le=0.8, description="核心筒剪力墙厚 (m)")
    basement_wall_thickness: float = Field(0.45, ge=0.3, le=0.8, description="地下室外墙厚 (m)")
    curtain_wall_mullion_spacing: float = Field(2.1, ge=1.2, le=3.5, description="玻璃幕墙立柱模数 (m)")
    parapet_height: float = Field(1.2, ge=0.9, le=2.0, description="屋面女儿墙高度 (m)")
    entrance_canopy_depth: float = Field(4.8, ge=2.0, le=8.0, description="主入口雨棚挑出深度 (m)")
    enable_architectural_fins: bool = Field(True, description="是否生成塔楼竖向遮阳金属鳍片、屋顶发光塔冠与空中花园")
    enable_site_context: bool = Field(True, description="是否生成商业广场铺装、道路、绿化与周边城市灰模语境")


class StructureSpec(BaseModel):
    raft_thickness: float = Field(1.2, ge=0.6, le=2.5, description="筏板基础厚度 (m)")
    slab_thickness_basement: float = Field(0.22, ge=0.16, le=0.35, description="地下室顶板/楼板厚 (m)")
    slab_thickness_podium: float = Field(0.16, ge=0.12, le=0.25, description="商业裙房楼板厚 (m)")
    slab_thickness_tower: float = Field(0.14, ge=0.11, le=0.22, description="办公塔楼楼板厚 (m)")
    column_size_basement: float = Field(1.05, ge=0.5, le=1.6, description="地下室方柱截面边长 (m)")
    column_size_podium: float = Field(1.0, ge=0.5, le=1.5, description="裙房方柱截面边长 (m)")
    column_size_tower_low: float = Field(0.85, ge=0.45, le=1.4, description="塔楼低区方柱边长 (m)")
    column_size_tower_high: float = Field(0.65, ge=0.4, le=1.2, description="塔楼高区方柱边长 (m)")
    primary_beam_width: float = Field(0.4, ge=0.25, le=0.7, description="结构主梁宽 (m)")
    primary_beam_depth: float = Field(0.75, ge=0.45, le=1.2, description="结构主梁高 (m)")
    secondary_beam_width: float = Field(0.25, ge=0.2, le=0.45, description="结构次梁宽 (m)")
    secondary_beam_depth: float = Field(0.5, ge=0.35, le=0.85, description="结构次梁高 (m)")
    concrete_grade_basement: Literal["C30", "C35", "C40", "C45", "C50"] = "C35"
    concrete_grade_column_low: Literal["C35", "C40", "C45", "C50"] = "C45"
    concrete_grade_column_high: Literal["C35", "C40", "C45", "C50"] = "C40"
    concrete_grade_beam_slab: Literal["C30", "C35", "C40"] = "C35"
    seismic_grade: Literal["一级", "二级", "三级"] = "二级"
    enable_rebar_joint: bool = Field(True, description="是否生成 22G101 关键梁柱节点三维精细钢筋骨架")


class ElectricalSpec(BaseModel):
    enable_electrical: bool = Field(True, description="是否自动布置电气强弱电系统")
    enable_hvac_fire: bool = Field(True, description="是否同步布置暖通大风管与消防喷淋圆管（三专业管综）")
    strong_tray_width: float = Field(0.4, ge=0.2, le=0.8, description="强电主干桥架宽 (m)")
    strong_tray_height: float = Field(0.15, ge=0.1, le=0.3, description="强电主干桥架高 (m)")
    weak_tray_width: float = Field(0.3, ge=0.15, le=0.6, description="弱电智能化桥架宽 (m)")
    weak_tray_height: float = Field(0.12, ge=0.08, le=0.25, description="弱电桥架高 (m)")
    hvac_duct_width: float = Field(0.6, ge=0.3, le=1.2, description="暖通主风管宽 (m)")
    hvac_duct_height: float = Field(0.32, ge=0.2, le=0.6, description="暖通主风管高 (m)")
    fire_pipe_diameter: float = Field(0.11, ge=0.06, le=0.2, description="消防喷淋主干管径 (m)")
    tray_clearance_below_beam: float = Field(0.12, ge=0.05, le=0.4, description="管综顶距主梁底安全净距 (m)")
    strong_weak_spacing: float = Field(0.45, ge=0.15, le=1.2, description="强弱电并行水平净距 (m)")
    auto_avoid_beam_clash: bool = Field(True, description="自动执行管综防碰撞避让与 AI 翻弯优化")
    simulate_clash_demo: bool = Field(
        False,
        description="碰撞诊断演示模式：True 时保留初始碰撞红点，一键关闭后展示 AI 翻弯清零",
    )
    lighting_grid_per_bay: int = Field(2, ge=1, le=3, description="单柱网每方向照明灯具布置数")
    min_net_height_commercial: float = Field(3.2, ge=2.6, le=4.5, description="商业层吊顶净高要求 (m)")
    min_net_height_office: float = Field(2.7, ge=2.4, le=3.5, description="办公层吊顶净高要求 (m)")
    min_net_height_basement: float = Field(2.4, ge=2.2, le=3.2, description="地下车库净高要求 (m)")


class BuildingSpec(BaseModel):
    project_name: str = Field("commercial_plaza_office_v2_flagship", description="输出目录与文件英文标识")
    project_title: str = Field("星耀中心·商业广场及甲级办公综合体（AI-BIM V2 旗舰版）", description="中文工程名称")
    location: str = Field("中国·示范工程", description="项目地点")
    grid: GridSpec = Field(default_factory=GridSpec)
    levels: LevelSpec = Field(default_factory=LevelSpec)
    architecture: ArchitectureSpec = Field(default_factory=ArchitectureSpec)
    structure: StructureSpec = Field(default_factory=StructureSpec)
    electrical: ElectricalSpec = Field(default_factory=ElectricalSpec)

    @property
    def podium_width_x(self) -> float:
        return round(self.grid.podium_bays_x * self.grid.bay_x, 3)

    @property
    def podium_depth_y(self) -> float:
        return round(self.grid.podium_bays_y * self.grid.bay_y, 3)

    @property
    def tower_width_x(self) -> float:
        return round(self.grid.tower_bays_x * self.grid.bay_x, 3)

    @property
    def tower_depth_y(self) -> float:
        return round(self.grid.tower_bays_y * self.grid.bay_y, 3)

    @property
    def total_above_ground_height(self) -> float:
        return round(
            self.levels.podium_floors * self.levels.podium_height
            + self.levels.tower_floors * self.levels.tower_height,
            3,
        )

    @model_validator(mode="after")
    def validate_atrium(self) -> "BuildingSpec":
        if self.architecture.has_atrium:
            max_x = self.architecture.atrium_start_bay_x + self.architecture.atrium_bays_x
            max_y = self.architecture.atrium_start_bay_y + self.architecture.atrium_bays_y
            if max_x >= self.grid.podium_bays_x or max_y >= self.grid.podium_bays_y:
                raise ValueError("商业中庭洞口必须位于裙房内部，四周至少保留 1 跨商业边界")
        return self
