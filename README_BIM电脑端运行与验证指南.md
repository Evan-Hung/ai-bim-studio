# AI-BIM 智造数字孪生指挥舱 V2 旗舰版：运行、演示与 BIM 电脑验证手册

本工程 `ai_bim_studio` 为完整独立交付包，集成 **M1–M5 全套冲奖功能**，支持两种即开即用运行模式：

---

## 一、推荐演示模式：一键启动实时多智能体数字孪生指挥舱（M1–M5 全功能）

双击目录中的 **`start_cockpit.bat`**（或在终端运行 `python -X utf8 -m webapp.server`），浏览器自动打开 **`http://127.0.0.1:8765`**。

### 评审现场 6 步高燃演示剧本（约 3 分钟）
1. **地标视觉与昼夜泛光**：点击顶部 **`☀️ 日景` / `🌅 黄昏` / `🌙 夜景泛光`** 切换商业广场办公楼光影效果（含塔楼遮阳鳍片、屋顶发光塔冠、裙房空中花园与周边 CBD 语境），点 **`▶ 自动环绕`** 或 **`🚶 第一人称`** 漫游商业中庭。
2. **自然语言实时改模**：在左侧输入框键入 *“把塔楼加到 16 层，柱距改 9 米”* → 多智能体 10 秒重生成整栋大楼、更新真 IFC4、实时刷新总造价与碳排；若触发规范超限，点 **`🩺 规范自愈至全PASS`**，观察结构自愈 Agent 自动调优柱截面与 C50 混凝土标号闭环至全项 PASS。
3. **三专业管综碰撞 ↔ AI 一键自动翻弯**：先点 **`💥 碰撞诊断红点`**（切入管综视角，脉冲红球高亮机电-结构及消防-暖通硬碰撞点）→ 再点 **`✨ AI一键自动翻弯`**，实时生成绿色 3D 下翻绕行圆管，硬碰撞清零并同步写入 IFC4！
4. **22G101 梁柱节点三维钢筋透视**：点 **`🔩 22G101钢筋节点`**，镜头飞入 L1 核心节点，清晰展示 HRB400E 角筋/边筋/贯通梁主筋 15d 弯钩与加密区箍筋，右侧同步呈现 22G101 平法标注与精准钢筋下料表。
5. **4D 智能建造生长 + 5D 动态 S 曲线**：点击底部 **`▶ 4D 施工模拟`**，观看整栋大楼 78 周从基坑筏板、地下室、裙房、塔楼爬升（配旋转塔吊）到幕墙机电竣工的全周期生长，同步跳动 5D 累计产值与碳排 S 曲线。
6. **Pareto 三方案比选 + AutoCAD `.dxf` 图纸升维**：点 **`⚖️ Pareto三方案比选`** 一键对比切换「经济控本 / 旗舰均衡 / 低碳示范」三套 100% 合规大楼；点 **`📐 上传CAD(.dxf)升维`**（或点示例 `.dxf` 按钮）现场演示二维 CAD 平面图纸自动翻模为标准 3D IFC4！

---

## 二、零安装离线验果 & BIM 电脑端 Revit / BIMBase 导入验证

直接打开 `outputs/commercial_plaza_office_v2_flagship/`：

1. **零软件离线 3D 漫游**：双击 `walkthrough_3d.html`（已内嵌离线 `three.min.js`，无网也可体验昼夜光影、4D/5D 施工模拟、22G101 钢筋节点透视、楼层剖切与构件属性查验）。
2. **Revit / BIMBase / Navisworks / BIMvision / Blender(Bonsai) 验真 BIM 模型**：
   - 导入 `commercial_plaza_office_v2_flagship.ifc`（标准 IFC4、米制 1:1 比例）：
     - 含 `IfcColumn / IfcBeam / IfcSlab(含真实IfcOpeningElement中庭洞口) / IfcWall / IfcPlate / IfcCableCarrierSegment / IfcDuctSegment / IfcPipeSegment(真圆管及翻弯段) / IfcReinforcingBar(22G101三维钢筋)`；
     - 在 Revit 中可启用剖面框查看中庭、管综翻弯与节点钢筋，并导出原生工程量明细表；若联动 Enscape / D5 / Lumion 可一键出写实漫游视频。
3. **公式联动成本核算与 22G101 钢筋下料 Excel**：打开 `cost_boq_report.xlsx`（4 张表，全部合价/汇总/占比由公式实时驱动）。
4. **示例 AutoCAD 图纸**：`configs/sample_commercial_floor.dxf` 可直接用 AutoCAD 打开修改后拖入指挥舱测试自动升维。

---

## 三、接入外部 AI 客户端（标准 8 工具 MCP Server）

在 Antigravity / Claude Desktop / Cursor / Codex 中配置 `mcp_server/bim_mcp_server.py` 并加载 `skills/ai-bim-commercial-office/SKILL.md`，即可在对话中直接调用：
- `get_default_commercial_office_spec` / `validate_and_design_spec` / `auto_heal_bim_spec`
- `generate_bim_project` / `modify_bim_spec_and_rebuild`
- `generate_pareto_design_schemes` / `lift_dxf_floorplan_to_bim` / `inspect_ifc_model`
