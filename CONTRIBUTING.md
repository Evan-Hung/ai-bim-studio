# 团队协作与共建指南 (CONTRIBUTING)

欢迎加入 **`ai-bim-studio`** 共建！为了避免代码冲突并保护密钥安全，请大家遵循以下轻量协作规范：

---

## 1. 首次拉取与开发分支规范

```bash
# 拉取最新主分支
git clone https://github.com/Evan-Hung/ai-bim-studio.git
cd ai-bim-studio

# 按功能新建个人分支（不要直接往 main 强推）
git checkout -b feat/your-name-feature
```

建议分支命名示例：
- `feat/revit-adapter`：Revit / 广联达跨软件实机适配优化
- `feat/sensor-mqtt`：真实 MQTT/HTTP 传感器硬件网关对接
- `feat/ui-studio`：3D 渲染效果与前端交互优化
- `feat/template-station`：新增站房/管廊/临建等工程参数模板

---

## 2. 提交与合并流程

```bash
git status
git add .
git commit -m "feat: 描述你改了什么（如：优化 Revit 梁柱族映射与楼层标高对齐）"
git push -u origin feat/your-name-feature
```

推送后在 GitHub 页面点击 **`Compare & pull request`** 发起 PR，简单写明改动点与实测截图，复核后合并进 `main`。

---

## 3. 安全与合规铁律（必看）

1. **严禁提交任何 API Key / 密码**：本地填入的 DeepSeek Key 存在 `.llm_config.local.json`，已被 `.gitignore` 忽略，请勿手动强制 `git add -f`；
2. **严禁提交涉密或未脱敏的真实工程图纸**：用于测试的 `.dxf` / `.ifc` 必须提前清除项目真实涉密坐标、业主敏感信息；
3. **不要提交大体积导出缓存**：`outputs/` 与 `*.zip` 均已被忽略，运行 `python launch_cockpit.py` 即可在本地自动重新生成；
4. **模拟数据如实标注**：涉及仿真 IoT 遥测或模拟视频识别框时，保持清晰标注，确保对外演示与答辩口径一致。

---

## 4. 急需共建的 4 个高价值方向

- [ ] **BIM 商业软件实机导入实测**：在 Revit / 广联达 GTJ & GBQ / Navisworks / Fuzor / ETABS / AutoCAD 中实测导出的 17 个文件，反馈字段映射优化点；
- [ ] **真实 IoT 硬件协议联调**：将 `engine/iot_sensors.py` 中的 MQTT / HTTP 接入配置对接真实测试网关或模拟 Broker；
- [ ] **新工程模板扩展**：扩展高铁站房、标准化项目部临建、地下综合管廊等参数化模板；
- [ ] **前端渲染与交互精细化**：持续打磨材质贴图、构件级右键菜单、剖面框交互与移动端适配。
