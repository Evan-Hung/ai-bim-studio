"""V4 Pro Studio Workbench: Cinema-Grade 3D Digital Twin & Dual-Workflow Cockpit HTML Generator.

Powers BOTH:
  1. Standalone offline single-file HTML (`live_mode=False`, bundled three.min.js)
  2. Live interactive FastAPI Multi-Agent Studio (`live_mode=True`)

V4 Highlights:
  - Architectural Studio 3D Rendering: Procedural sky dome shader, PMREM studio reflections on glass
    curtain walls, PCFSoftShadowMap shadows, ACESFilmic tone mapping, warm interior glow strips,
    and sleek smoked-glass + hairline wireframe urban context.
  - Industrial Workbench UI: Slim 48px topbar, 52px vertical icon rail + collapsible single-focus
    drawer, >=75% unobstructed 3D hero viewport, clean monochrome slate + cyan accent aesthetic.
  - Dual-Workflow IoT Sensor Hub:
      (A) Manual 3D Pick-and-Place on any building surface + Protocol (SIM/MQTT/HTTP/Modbus) + Delete
      (B) AI Assistant Auto-Planning & Placement (DeepSeek or offline deterministic fallback)
  - Dual-Workflow Multi-Format Export Center:
      (A) Manual checkbox selection across 17 deliverables + custom sensor IFC4 sync -> Custom ZIP
      (B) AI Role/Intent Smart Recommendation & Packaging -> Instant ZIP download
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AI-BIM Studio V4 Pro · 智能建造数字孪生工作台</title>
__THREE_TAG__
<style>
  :root {
    --bg-canvas: #070b14;
    --bg-panel: rgba(11, 16, 28, 0.86);
    --bg-elev: rgba(20, 28, 46, 0.78);
    --bg-hover: rgba(30, 41, 66, 0.92);
    --border: rgba(148, 163, 184, 0.16);
    --border-strong: rgba(56, 189, 248, 0.36);
    --accent: #38bdf8;
    --accent-dim: rgba(56, 189, 248, 0.14);
    --ai: #a78bfa;
    --ai-dim: rgba(167, 139, 250, 0.14);
    --ok: #34d399;
    --warn: #fbbf24;
    --bad: #f87171;
    --txt: #f1f5f9;
    --txt-sub: #94a3b8;
    --txt-dim: #64748b;
    --radius: 10px;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: "Inter", "Microsoft YaHei", "PingFang SC", -apple-system, sans-serif; }
  body { overflow: hidden; background: var(--bg-canvas); color: var(--txt); font-size: 12px; -webkit-font-smoothing: antialiased; }
  #canvas-wrap { position: fixed; inset: 0; }
  #canvas-wrap.pick-cursor { cursor: crosshair !important; }

  /* Glass surface */
  .glass {
    background: var(--bg-panel);
    backdrop-filter: blur(16px) saturate(140%);
    -webkit-backdrop-filter: blur(16px) saturate(140%);
    border: 1px solid var(--border);
  }

  /* Slim 48px Studio Topbar */
  #topbar {
    position: fixed; top: 0; left: 0; right: 0; height: 48px; z-index: 30;
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 14px; border-top: none; border-left: none; border-right: none;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.35);
  }
  .brand-wrap { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .brand-logo {
    width: 26px; height: 26px; border-radius: 7px; flex-shrink: 0;
    background: linear-gradient(135deg, #0ea5e9, #6366f1);
    display: flex; align-items: center; justify-content: center;
    font-weight: 800; font-size: 12px; color: #fff; letter-spacing: -0.5px;
    box-shadow: 0 2px 10px rgba(14, 165, 233, 0.35);
  }
  .brand-title { font-size: 13px; font-weight: 700; color: #f8fafc; white-space: nowrap; }
  .brand-sub { font-size: 11px; color: var(--txt-sub); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 240px; }
  .status-dot {
    display: inline-flex; align-items: center; gap: 5px; font-size: 10.5px;
    padding: 3px 9px; border-radius: 999px; background: rgba(15, 23, 42, 0.75);
    border: 1px solid var(--border); color: var(--ok); white-space: nowrap;
  }

  .top-center { display: flex; align-items: center; gap: 8px; }
  .seg-group {
    display: inline-flex; background: rgba(15, 23, 42, 0.8);
    border: 1px solid var(--border); border-radius: 8px; padding: 2px; gap: 2px;
  }
  .seg-btn {
    border: none; background: transparent; color: var(--txt-sub);
    padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 500;
    cursor: pointer; transition: all 0.15s; white-space: nowrap;
  }
  .seg-btn:hover { color: var(--txt); }
  .seg-btn.active { background: rgba(56, 189, 248, 0.18); color: #e0f2fe; font-weight: 600; }

  .top-right { display: flex; align-items: center; gap: 8px; }
  .btn {
    border: 1px solid var(--border); background: var(--bg-elev); color: var(--txt);
    padding: 5px 10px; border-radius: 7px; font-size: 11.5px; font-weight: 500;
    cursor: pointer; transition: all 0.15s; display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    white-space: nowrap;
  }
  .btn:hover { background: var(--bg-hover); border-color: rgba(148, 163, 184, 0.35); }
  .btn.primary { background: linear-gradient(135deg, #0284c7, #2563eb); border-color: rgba(56,189,248,0.5); color: #fff; font-weight: 600; }
  .btn.primary:hover { filter: brightness(1.1); }
  .btn.ai-btn { background: rgba(139, 92, 246, 0.2); border-color: rgba(167, 139, 250, 0.45); color: #ede9fe; font-weight: 600; }
  .btn.ai-btn:hover { background: rgba(139, 92, 246, 0.34); }
  .btn.ok { background: rgba(16, 185, 129, 0.18); border-color: rgba(52, 211, 153, 0.4); color: #a7f3d0; }
  .btn.danger { background: rgba(239, 68, 68, 0.18); border-color: rgba(248, 113, 113, 0.45); color: #fecaca; }
  .btn.ghost { background: transparent; border-color: transparent; color: var(--txt-sub); }
  .btn.ghost:hover { background: rgba(255,255,255,0.06); color: var(--txt); }
  .btn.sm { padding: 4px 8px; font-size: 11px; border-radius: 6px; }
  .btn.full { width: 100%; }

  /* Left 52px Vertical Icon Rail */
  #left-rail {
    position: fixed; top: 58px; left: 10px; z-index: 25;
    width: 52px; border-radius: 12px; padding: 6px 5px;
    display: flex; flex-direction: column; gap: 4px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
  }
  .rail-item {
    width: 40px; height: 42px; border-radius: 8px; border: 1px solid transparent;
    background: transparent; color: var(--txt-sub); cursor: pointer;
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
    transition: all 0.15s; font-size: 15px; position: relative;
  }
  .rail-item span { font-size: 9px; font-weight: 500; letter-spacing: 0.2px; }
  .rail-item:hover { background: rgba(255,255,255,0.06); color: var(--txt); }
  .rail-item.active {
    background: var(--accent-dim); border-color: var(--border-strong); color: #38bdf8;
  }
  .rail-badge {
    position: absolute; top: 3px; right: 3px; width: 6px; height: 6px; border-radius: 50%;
    background: var(--ok);
  }

  /* Left Focused Workbench Drawer */
  #left-drawer {
    position: fixed; top: 58px; left: 70px; bottom: 72px; width: 318px; z-index: 22;
    border-radius: 12px; display: flex; flex-direction: column; overflow: hidden;
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.48); transition: transform 0.2s ease, opacity 0.2s ease;
  }
  #left-drawer.collapsed { transform: translateX(-340px); opacity: 0; pointer-events: none; }
  .drawer-head {
    padding: 11px 13px; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; flex-shrink: 0;
  }
  .drawer-title { font-size: 12.5px; font-weight: 700; color: #f8fafc; display: flex; align-items: center; gap: 6px; }
  .drawer-body { flex: 1; overflow-y: auto; padding: 12px; }
  .drawer-body::-webkit-scrollbar, #right-drawer::-webkit-scrollbar, .scroll-area::-webkit-scrollbar { width: 4px; }
  .drawer-body::-webkit-scrollbar-thumb, .scroll-area::-webkit-scrollbar-thumb { background: rgba(148,163,184,0.28); border-radius: 4px; }

  .pane { display: none; }
  .pane.active { display: block; }

  /* Dual Workflow Tabs inside Sensor & Export panels */
  .wf-tabs {
    display: grid; grid-template-columns: 1fr 1fr; gap: 4px; padding: 3px;
    background: rgba(15, 23, 42, 0.85); border: 1px solid var(--border); border-radius: 9px;
    margin-bottom: 11px;
  }
  .wf-tab {
    border: none; background: transparent; color: var(--txt-sub);
    padding: 6px 8px; border-radius: 7px; font-size: 11.5px; font-weight: 600;
    cursor: pointer; transition: all 0.15s;
  }
  .wf-tab.active-manual { background: rgba(56, 189, 248, 0.2); color: #e0f2fe; }
  .wf-tab.active-ai { background: rgba(139, 92, 246, 0.24); color: #ede9fe; }

  /* Cards & Form Controls */
  .card {
    background: var(--bg-elev); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 10px 11px; margin-bottom: 10px;
  }
  .card-hd { font-size: 11px; font-weight: 700; color: var(--txt-sub); text-transform: uppercase; letter-spacing: 0.4px; margin-bottom: 7px; display: flex; justify-content: space-between; align-items: center; }
  .field { margin-bottom: 8px; }
  .field label { display: block; font-size: 10.5px; color: var(--txt-sub); margin-bottom: 3px; }
  .inp, .sel, .txtarea {
    width: 100%; background: rgba(7, 11, 20, 0.85); border: 1px solid var(--border);
    color: var(--txt); border-radius: 7px; padding: 6px 9px; font-size: 11.5px; outline: none;
    transition: border-color 0.15s;
  }
  .inp:focus, .sel:focus, .txtarea:focus { border-color: var(--accent); }
  .txtarea { resize: vertical; min-height: 54px; line-height: 1.45; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
  .grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px; }
  .chip-row { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 6px; }
  .chip {
    font-size: 10.5px; padding: 3px 8px; border-radius: 999px; cursor: pointer;
    background: rgba(30, 41, 59, 0.75); border: 1px solid var(--border); color: #cbd5e1;
    transition: all 0.14s;
  }
  .chip:hover { border-color: var(--accent); color: #e0f2fe; background: rgba(56,189,248,0.12); }

  /* Agent Log Stream */
  .log-box {
    max-height: 290px; overflow-y: auto; display: flex; flex-direction: column; gap: 6px;
  }
  .log-item {
    background: rgba(15, 23, 42, 0.72); border: 1px solid var(--border);
    border-left: 2.5px solid var(--accent); border-radius: 7px; padding: 7px 9px; line-height: 1.45;
  }
  .log-tag { font-size: 10.5px; font-weight: 700; margin-bottom: 2px; display: flex; justify-content: space-between; }

  /* Layer toggles */
  .layer-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 5px; }
  .layer-row {
    display: flex; align-items: center; gap: 6px; padding: 5px 8px; border-radius: 7px;
    background: rgba(15, 23, 42, 0.6); border: 1px solid var(--border); cursor: pointer; font-size: 11px;
  }
  .layer-row:hover { border-color: rgba(148,163,184,0.35); }
  .dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }

  /* Right Collapsible Inspector */
  #right-drawer {
    position: fixed; top: 58px; right: 10px; bottom: 72px; width: 296px; z-index: 22;
    border-radius: 12px; display: flex; flex-direction: column; overflow: hidden;
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.45); transition: transform 0.2s ease, opacity 0.2s ease;
  }
  #right-drawer.collapsed { transform: translateX(320px); opacity: 0; pointer-events: none; }
  .kpi-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; padding: 10px 10px 8px; border-bottom: 1px solid var(--border); }
  .kpi-card { background: rgba(15, 23, 42, 0.72); border: 1px solid var(--border); border-radius: 8px; padding: 7px 9px; }
  .kpi-lbl { font-size: 10px; color: var(--txt-sub); }
  .kpi-val { font-size: 14px; font-weight: 700; margin-top: 2px; font-variant-numeric: tabular-nums; }
  .rtab-bar { display: flex; gap: 3px; padding: 6px 10px; border-bottom: 1px solid var(--border); }
  .rtab-btn {
    flex: 1; padding: 5px 4px; border-radius: 6px; border: 1px solid transparent;
    background: transparent; color: var(--txt-sub); font-size: 11px; font-weight: 500; cursor: pointer;
  }
  .rtab-btn.active { background: var(--accent-dim); border-color: var(--border-strong); color: #e0f2fe; font-weight: 600; }
  .rtab-body { flex: 1; overflow-y: auto; padding: 10px; }
  .rtab-pane { display: none; }
  .rtab-pane.active { display: block; }

  /* Audit & Sensor items */
  .item-card {
    background: rgba(15, 23, 42, 0.7); border: 1px solid var(--border);
    border-left: 3px solid var(--ok); border-radius: 8px; padding: 7px 9px; margin-bottom: 7px;
  }
  .item-card.FAIL { border-left-color: var(--bad); }
  .item-card.WARNING { border-left-color: var(--warn); }
  .badge {
    display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 9.5px; font-weight: 700;
    letter-spacing: 0.2px;
  }
  .badge.PASS { background: rgba(16,185,129,0.18); color: #6ee7b7; }
  .badge.FAIL { background: rgba(239,68,68,0.2); color: #fca5a5; }
  .badge.MANUAL { background: rgba(56,189,248,0.2); color: #7dd3fc; }
  .badge.AI { background: rgba(167,139,250,0.22); color: #ddd6fe; }
  .badge.PRESET { background: rgba(148,163,184,0.16); color: #cbd5e1; }

  /* Floating Bottom Viewport Dock */
  #bottom-dock {
    position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%); z-index: 25;
    border-radius: 12px; padding: 6px 10px;
    display: flex; align-items: center; gap: 6px; max-width: calc(100vw - 24px);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.52);
  }
  .dock-sep { width: 1px; height: 20px; background: var(--border); margin: 0 2px; }

  /* Pick-and-Place Live Banner */
  #pick-banner {
    position: fixed; top: 58px; left: 50%; transform: translateX(-50%); z-index: 40;
    display: none; align-items: center; gap: 10px; padding: 8px 16px; border-radius: 999px;
    background: rgba(14, 116, 144, 0.94); border: 1px solid #38bdf8; color: #f0f9ff;
    box-shadow: 0 10px 30px rgba(14, 165, 233, 0.35); font-size: 12px; font-weight: 600;
  }

  /* Export format checkbox list */
  .exp-group-hd { font-size: 10.5px; font-weight: 700; color: var(--accent); margin: 8px 0 4px; }
  .exp-item {
    display: flex; align-items: flex-start; gap: 7px; padding: 5px 7px; border-radius: 6px;
    background: rgba(15, 23, 42, 0.55); border: 1px solid var(--border); margin-bottom: 4px; cursor: pointer;
  }
  .exp-item:hover { border-color: rgba(56,189,248,0.4); }
  .exp-item input { margin-top: 2px; accent-color: #38bdf8; }
  .exp-name { font-size: 11px; font-weight: 600; color: #f1f5f9; }
  .exp-desc { font-size: 9.8px; color: var(--txt-sub); margin-top: 1px; }

  /* Modals & HUDs */
  #llm-modal {
    position: fixed; inset: 0; background: rgba(3, 7, 18, 0.72); backdrop-filter: blur(8px);
    z-index: 120; display: none; align-items: center; justify-content: center;
  }
  .modal-card {
    width: 450px; max-width: 92vw; border-radius: 14px; padding: 18px;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.7);
  }
  #video-twin-pop {
    position: fixed; bottom: 72px; right: 316px; width: 296px; z-index: 30;
    border-radius: 12px; padding: 10px; display: none;
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.6);
  }
  #loading-mask {
    position: fixed; inset: 0; background: rgba(3, 7, 18, 0.6); backdrop-filter: blur(4px);
    z-index: 110; display: none; align-items: center; justify-content: center;
  }
  .loader-box {
    padding: 18px 24px; border-radius: 12px; text-align: center;
    border: 1px solid var(--border-strong);
  }
  .spinner {
    width: 28px; height: 28px; border: 2.5px solid rgba(56,189,248,0.22); border-top-color: #38bdf8;
    border-radius: 50%; animation: spin 0.75s linear infinite; margin: 0 auto 10px;
  }
  @keyframes spin { to { transform: rotate(360deg); } }

  #fps-hint {
    position: fixed; top: 58px; left: 50%; transform: translateX(-50%); z-index: 35;
    display: none; padding: 6px 14px; border-radius: 999px; font-size: 11px; color: #e0f2fe;
  }
</style>
</head>
<body>
<div id="canvas-wrap"></div>

<!-- Top 48px Studio Bar -->
<header id="topbar" class="glass">
  <div class="brand-wrap">
    <div class="brand-logo">AI</div>
    <div style="min-width:0">
      <div class="brand-title">AI-BIM Studio <span style="color:#38bdf8;font-weight:600">V4 Pro</span></div>
      <div class="brand-sub" id="hdr-title">加载建筑数字孪生模型...</div>
    </div>
    <span class="status-dot" id="mode-pill">● 离线双工作流就绪</span>
  </div>

  <div class="top-center">
    <div class="seg-group" title="建筑表现光影预设">
      <button class="seg-btn active" id="env-dusk" onclick="setLighting('dusk')">蓝调表现</button>
      <button class="seg-btn" id="env-day" onclick="setLighting('day')">日间实景</button>
      <button class="seg-btn" id="env-night" onclick="setLighting('night')">暗夜孪生</button>
    </div>
    <button class="btn sm" id="btn-site-top" onclick="toggleConstructionSite()">🏗 施工总平</button>
  </div>

  <div class="top-right">
    <button class="btn sm ai-btn" id="btn-llm-cfg" onclick="openLLMModal()">🤖 DeepSeek API</button>
    <button class="btn sm primary" onclick="openDrawerTab('export')">📤 导出中心</button>
    <button class="btn sm ghost" id="btn-toggle-right" onclick="toggleRightDrawer()" title="折叠/展开右侧面板">◨</button>
  </div>
</header>

<!-- 3D Manual Pick-and-Place Banner -->
<div id="pick-banner">
  <span>🎯 手动落点模式：点击 3D 大楼任意柱/梁/板/屋顶放置传感器</span>
  <span id="pick-hover-xyz" style="font-family:monospace;font-size:11px;background:rgba(0,0,0,0.3);padding:2px 8px;border-radius:6px">悬停拾取坐标...</span>
  <button class="btn sm" style="background:rgba(0,0,0,0.35);border-color:rgba(255,255,255,0.3)" onclick="setPickMode(false)">取消 (ESC)</button>
</div>
<div id="fps-hint" class="glass">第一人称漫游：WASD 移动 · Q/E 升降 · 拖拽转向 · 再点底部「漫游」退出</div>

<!-- Left 52px Vertical Icon Rail -->
<nav id="left-rail" class="glass">
  <button class="rail-item active" id="rail-ai" onclick="openDrawerTab('ai', true)" title="AI 多智能体协同">🤖<span>AI助手</span></button>
  <button class="rail-item" id="rail-sensor" onclick="openDrawerTab('sensor', true)" title="传感器手动+AI双工作流">📡<span>传感器</span><i class="rail-badge"></i></button>
  <button class="rail-item" id="rail-model" onclick="openDrawerTab('model', true)" title="专业图层 / 剖切 / DXF图纸">🧱<span>图层图</span></button>
  <button class="rail-item" id="rail-eng" onclick="openDrawerTab('eng', true)" title="规范自愈 / 管综翻弯 / 钢筋 / Pareto">🏗<span>施工审</span></button>
  <button class="rail-item" id="rail-export" onclick="openDrawerTab('export', true)" title="跨软件格式手动+AI双导出中心">📤<span>导出</span></button>
</nav>

<!-- Left Focused Collapsible Workbench Drawer -->
<aside id="left-drawer" class="glass">
  <div class="drawer-head">
    <div class="drawer-title" id="drawer-title">🤖 AI 多智能体总控</div>
    <button class="btn sm ghost" onclick="collapseLeftDrawer()" title="收起工作台获得更大 3D 视口">✕</button>
  </div>
  <div class="drawer-body">

    <!-- PANE 1: AI Assistant -->
    <div id="pane-ai" class="pane active">
      <div class="card">
        <div class="card-hd"><span>自然语言全能指令</span><span style="color:var(--ai)">改模 · 加传感 · 智能导出 · 问答</span></div>
        <textarea id="nl-input" class="txtarea" placeholder="试试输入：&#10;• 塔楼改16层，柱距9米，保证规范全合规&#10;• 在L5和屋顶加风振与母排测温传感器&#10;• 导出给造价部算量和施工队4D交底的文件"></textarea>
        <div style="display:flex;gap:6px;margin-top:7px">
          <button class="btn primary full" onclick="sendNLCommand()">⚡ 发送给 AI 智能体执行</button>
        </div>
        <div class="chip-row">
          <span class="chip" onclick="quickPrompt('塔楼改为16层，柱距9米，自动规范自愈')">塔楼16层自愈</span>
          <span class="chip" onclick="quickPrompt('在L5办公层和屋顶各加一个风振和测温传感器，走MQTT协议')">AI加传感器</span>
          <span class="chip" onclick="quickPrompt('帮我导出给造价部算量和施工队4D交底的文件')">AI智能导出</span>
          <span class="chip" onclick="quickPrompt('汇报当前大楼造价、规范校核与传感器实时状态')">实时状态问答</span>
        </div>
      </div>

      <div class="card">
        <div class="card-hd"><span>多智能体执行轨迹</span><button class="btn sm ghost" onclick="clearAgentLog()">清空</button></div>
        <div class="log-box" id="agent-log"></div>
      </div>
    </div>

    <!-- PANE 2: Dual-Workflow Sensor Hub (Manual + AI) -->
    <div id="pane-sensor" class="pane">
      <div class="wf-tabs">
        <button class="wf-tab active-manual" id="swf-tab-manual" onclick="switchSensorWF('manual')">✋ 手动布设接入</button>
        <button class="wf-tab" id="swf-tab-ai" onclick="switchSensorWF('ai')">✨ AI 助手添加</button>
      </div>

      <!-- Manual Sensor Workflow -->
      <div id="swf-manual">
        <div class="card">
          <div class="card-hd"><span>步骤 1：确定空间落点</span><span class="badge MANUAL">手动工作流</span></div>
          <button class="btn primary full" id="btn-pick-sensor" onclick="togglePickMode()">🎯 在 3D 模型上点击拾取落点</button>
          <div class="grid-3" style="margin-top:8px">
            <div class="field" style="margin:0"><label>X (m)</label><input id="ms-x" class="inp" type="number" step="0.1" value="25.2" /></div>
            <div class="field" style="margin:0"><label>Y (m)</label><input id="ms-y" class="inp" type="number" step="0.1" value="21.0" /></div>
            <div class="field" style="margin:0"><label>Z 标高(m)</label><input id="ms-z" class="inp" type="number" step="0.1" value="18.5" /></div>
          </div>
          <div id="ms-host-info" style="font-size:10px;color:var(--txt-sub);margin-top:5px">未拾取构件：可直接点击上方按钮后在 3D 大楼表面点选，或手填坐标。</div>
        </div>

        <div class="card">
          <div class="card-hd"><span>步骤 2：传感器参数与协议接入</span></div>
          <div class="grid-2">
            <div class="field">
              <label>传感器类型</label>
              <select id="ms-type" class="sel" onchange="syncManualSensorDefaults()">
                <option value="strain">振弦式结构应变计</option>
                <option value="wind_vib">风振加速度与倾角仪</option>
                <option value="settlement">静力水准沉降仪</option>
                <option value="crack">裂缝渗压监测仪</option>
                <option value="thermal">电气母排无线测温</option>
                <option value="fire_pressure">消防喷淋末端水压表</option>
                <option value="co2_env">CO₂与温湿度传感器</option>
                <option value="energy_meter">分项能耗智能电表</option>
              </select>
            </div>
            <div class="field">
              <label>所属楼层</label>
              <input id="ms-storey" class="inp" value="L5" />
            </div>
          </div>
          <div class="grid-2">
            <div class="field"><label>自定义名称</label><input id="ms-name" class="inp" placeholder="如：L5角柱应变监测" /></div>
            <div class="field"><label>报警阈值</label><input id="ms-limit" class="inp" type="number" step="0.01" value="350" /></div>
          </div>
          <div class="grid-2">
            <div class="field">
              <label>数据接入协议</label>
              <select id="ms-proto" class="sel">
                <option value="MQTT">MQTT Broker 实时流</option>
                <option value="HTTP_REST">HTTP REST API</option>
                <option value="MODBUS_TCP">Modbus TCP 网关</option>
                <option value="SIMULATION">本地仿真遥测流</option>
              </select>
            </div>
            <div class="field"><label>网关地址 / Topic</label><input id="ms-endpoint" class="inp" value="mqtt://10.0.8.20:1883/bim/sensor" /></div>
          </div>
          <button class="btn ok full" onclick="submitManualSensor()">➕ 确认添加至 3D 模型与 IFC4</button>
        </div>
      </div>

      <!-- AI Sensor Workflow -->
      <div id="swf-ai" style="display:none">
        <div class="card">
          <div class="card-hd"><span>AI 自动规划传感器布设</span><span class="badge AI">AI 工作流</span></div>
          <textarea id="ai-sensor-prompt" class="txtarea" placeholder="描述监测需求，例如：在屋顶和 L8 办公层加风振加速度计与电气测温传感器，走 MQTT 接入"></textarea>
          <div class="chip-row" style="margin-bottom:8px">
            <span class="chip" onclick="document.getElementById('ai-sensor-prompt').value='按 GB 50982 在塔顶和 L10 核心柱补全风振与应变监测点，走 MQTT 协议'">GB50982 结构补全</span>
            <span class="chip" onclick="document.getElementById('ai-sensor-prompt').value='在地下室 B1 变配电和 L2 中庭新增母排测温与 CO2 传感器'">机电+绿建补全</span>
          </div>
          <button class="btn ai-btn full" onclick="submitAISensors()">✨ 让 AI 助手自动计算坐标并布设</button>
        </div>
      </div>

      <!-- Unified Sensor Inventory -->
      <div class="card">
        <div class="card-hd">
          <span>已接入测点列表 (<b id="sensor-cnt-badge">0</b>)</span>
          <button class="btn sm danger" id="btn-iot-fault" onclick="toggleIoTFault()">🚨 模拟告警</button>
        </div>
        <div id="sensor-manage-list" class="scroll-area" style="max-height:220px;overflow-y:auto"></div>
      </div>
    </div>

    <!-- PANE 3: Layers, Slice, Search, DXF -->
    <div id="pane-model" class="pane">
      <div class="card">
        <div class="card-hd"><span>资产与构件秒搜定位</span></div>
        <input id="asset-search" class="inp" placeholder="搜索：变配电 / 翻弯 / 塔吊 / 钢筋 / 柱..." oninput="runAssetSearch(this.value)" />
        <div id="search-results" class="scroll-area" style="max-height:110px;overflow-y:auto;margin-top:6px"></div>
      </div>

      <div class="card">
        <div class="card-hd"><span>专业图层控制</span><label style="font-size:10.5px;color:#38bdf8;cursor:pointer"><input type="checkbox" id="chk-xray" /> 幕墙透视</label></div>
        <div class="layer-grid">
          <label class="layer-row"><input type="checkbox" id="chk-arch" checked /><span class="dot" style="background:#38bdf8"></span>建筑幕墙</label>
          <label class="layer-row"><input type="checkbox" id="chk-str" checked /><span class="dot" style="background:#94a3b8"></span>结构梁柱</label>
          <label class="layer-row"><input type="checkbox" id="chk-elc" checked /><span class="dot" style="background:#fbbf24"></span>强弱电桥架</label>
          <label class="layer-row"><input type="checkbox" id="chk-hvac" checked /><span class="dot" style="background:#2dd4bf"></span>暖通风管</label>
          <label class="layer-row"><input type="checkbox" id="chk-fire" checked /><span class="dot" style="background:#f87171"></span>消防喷淋</label>
          <label class="layer-row"><input type="checkbox" id="chk-reb" checked /><span class="dot" style="background:#fb923c"></span>22G101钢筋</label>
          <label class="layer-row"><input type="checkbox" id="chk-iot" checked /><span class="dot" style="background:#34d399"></span>IoT测点</label>
          <label class="layer-row"><input type="checkbox" id="chk-csite" /><span class="dot" style="background:#facc15"></span>施工总平</label>
          <label class="layer-row"><input type="checkbox" id="chk-site" checked /><span class="dot" style="background:#64748b"></span>周边语境</label>
        </div>
        <div style="margin-top:10px">
          <div style="display:flex;justify-content:space-between;font-size:10.5px;color:var(--txt-sub);margin-bottom:4px">
            <span>楼层标高水平剖切</span><b id="slice-label" style="color:#38bdf8">全楼显示</b>
          </div>
          <input type="range" id="slice-slider" min="0" max="100" value="100" style="width:100%;accent-color:#38bdf8" />
        </div>
      </div>

      <div class="card">
        <div class="card-hd"><span>2D AutoCAD 图纸一键升维 3D</span></div>
        <div class="grid-2">
          <button class="btn sm" onclick="document.getElementById('dxf-file').click()">📂 上传 .dxf 图纸</button>
          <button class="btn sm" onclick="triggerSampleDxf()">📐 跑示例平面升维</button>
        </div>
        <input id="dxf-file" type="file" accept=".dxf" style="display:none" onchange="uploadDxfFile(this)" />
      </div>
    </div>

    <!-- PANE 4: Engineering & Construction Controls -->
    <div id="pane-eng" class="pane">
      <div class="card">
        <div class="card-hd"><span>结构与国标规范闭环</span></div>
        <button class="btn ok full" onclick="triggerAutoHeal()">🩺 AI 一键规范自愈至 100% PASS</button>
      </div>

      <div class="card">
        <div class="card-hd"><span>三专业机电管综消碰引擎</span></div>
        <div class="grid-2">
          <button class="btn danger sm" onclick="triggerClashMode(true)">🔴 碰撞诊断(542处)</button>
          <button class="btn ok sm" onclick="triggerClashMode(false)">🟢 AI自动翻弯(0碰)</button>
        </div>
      </div>

      <div class="card">
        <div class="card-hd"><span>施工现场精细交底工具</span></div>
        <div style="display:flex;flex-direction:column;gap:6px">
          <button class="btn sm full" onclick="focusRebarJoint()">🔩 飞入 22G101 梁柱三维钢筋节点 (300根)</button>
          <button class="btn sm full" onclick="toggleConstructionSite()">🏗 切换施工总平面与双塔吊覆盖校核</button>
          <button class="btn sm full" onclick="openVideoTwin(0)">📹 联动工地 3D 视频孪生 AI 摄像头</button>
        </div>
      </div>

      <div class="card">
        <div class="card-hd"><span>多目标降本降碳寻优</span></div>
        <button class="btn ai-btn full" onclick="triggerPareto()">⚖️ 生成 Pareto 三方案降本账单</button>
      </div>
    </div>

    <!-- PANE 5: Dual-Workflow Export Center (Manual + AI) -->
    <div id="pane-export" class="pane">
      <div class="wf-tabs">
        <button class="wf-tab active-manual" id="ewf-tab-manual" onclick="switchExportWF('manual')">✋ 手动勾选导出</button>
        <button class="wf-tab" id="ewf-tab-ai" onclick="switchExportWF('ai')">✨ AI 助手智能导出</button>
      </div>

      <!-- Manual Export Workflow -->
      <div id="ewf-manual">
        <div class="card">
          <div class="card-hd">
            <span>选择目标软件格式</span>
            <div style="display:flex;gap:4px">
              <button class="btn sm ghost" onclick="toggleAllExportChecks(true)">全选</button>
              <button class="btn sm ghost" onclick="toggleAllExportChecks(false)">清空</button>
            </div>
          </div>
          <label style="display:flex;align-items:center;gap:6px;font-size:10.5px;color:#7dd3fc;margin-bottom:6px;cursor:pointer">
            <input type="checkbox" id="exp-sync-sensors" checked style="accent-color:#38bdf8" />
            将手动/AI新增传感器同步写入标准 IFC4
          </label>
          <div id="export-checklist" class="scroll-area" style="max-height:300px;overflow-y:auto"></div>
          <button class="btn primary full" style="margin-top:9px" onclick="runManualExport()">📦 手动打包导出所选格式 ZIP</button>
        </div>
      </div>

      <!-- AI Export Workflow -->
      <div id="ewf-ai" style="display:none">
        <div class="card">
          <div class="card-hd"><span>按业务岗位/用途自动打包</span><span class="badge AI">AI 工作流</span></div>
          <textarea id="ai-export-prompt" class="txtarea" placeholder="告诉我文件要发给谁干什么，例如：&#10;发给造价部做广联达算量，并给施工队做 Navisworks 4D 交底和 Revit 深化"></textarea>
          <div class="chip-row" style="margin-bottom:8px">
            <span class="chip" onclick="runPresetAIExport('我要给造价部做广联达算量和清单计价')">💰 造价算量包</span>
            <span class="chip" onclick="runPresetAIExport('我要给建模组在Revit深化并给施工队做Navisworks 4D交底和碰撞协同')">🏗 Revit+施工4D包</span>
            <span class="chip" onclick="runPresetAIExport('我要给结构总工做ETABS、Abaqus和PKPM力学验算')">📐 结构力学包</span>
            <span class="chip" onclick="runPresetAIExport('我要做汇报渲染、Lumion/D5漫游和GIS落位大屏')">🎬 渲染+GIS包</span>
            <span class="chip" onclick="runPresetAIExport('导出全部17个全生态归档文件')">📁 全专业归档</span>
          </div>
          <button class="btn ai-btn full" onclick="runAIExport()">✨ 让 AI 助手匹配格式并一键打包</button>
        </div>
      </div>

      <!-- Export Result Card -->
      <div id="export-result-box" class="card" style="display:none;border-color:rgba(52,211,153,0.45)"></div>
    </div>

  </div>
</aside>

<!-- Right Collapsible Studio Inspector -->
<aside id="right-drawer" class="glass">
  <div class="kpi-grid">
    <div class="kpi-card"><div class="kpi-lbl">总建筑面积</div><div class="kpi-val" id="kpi-gfa" style="color:#38bdf8">--</div></div>
    <div class="kpi-card"><div class="kpi-lbl">估算建安造价</div><div class="kpi-val" id="kpi-cost" style="color:#fbbf24">--</div></div>
    <div class="kpi-card"><div class="kpi-lbl">隐含碳排 / 强度</div><div class="kpi-val" id="kpi-carb" style="color:#34d399;font-size:12.5px">--</div></div>
    <div class="kpi-card"><div class="kpi-lbl">规范体检 / 碰撞</div><div class="kpi-val" id="kpi-audit" style="font-size:12.5px">--</div></div>
  </div>
  <div class="rtab-bar">
    <button class="rtab-btn active" onclick="switchRightTab('audit', this)">规范审计</button>
    <button class="rtab-btn" onclick="switchRightTab('iot', this)">IoT遥测</button>
    <button class="rtab-btn" onclick="switchRightTab('curve5d', this)">5D曲线</button>
    <button class="rtab-btn" onclick="switchRightTab('detail', this)">钢筋/比选</button>
  </div>
  <div class="rtab-body scroll-area">
    <div id="rtab-audit" class="rtab-pane active"></div>
    <div id="rtab-iot" class="rtab-pane"></div>
    <div id="rtab-curve5d" class="rtab-pane">
      <div id="curve-summary" style="font-size:11px;color:var(--txt-sub);margin-bottom:6px"></div>
      <svg id="svg-5d" viewBox="0 0 270 155" style="width:100%;height:155px;background:rgba(7,11,20,0.7);border-radius:8px;border:1px solid var(--border)"></svg>
      <div id="phase-label" style="margin-top:6px;font-size:11px;color:#38bdf8;font-weight:600"></div>
    </div>
    <div id="rtab-detail" class="rtab-pane">
      <div id="inspector" class="card" style="margin-bottom:8px;font-size:11px;color:var(--txt-sub)">点击 3D 模型任意构件查看 IFC4 属性与工程量。</div>
      <div id="rebar-box"></div>
      <div id="pareto-box" style="margin-top:8px"></div>
    </div>
  </div>
</aside>

<!-- Floating Bottom Viewport Dock -->
<div id="bottom-dock" class="glass">
  <button class="btn sm primary" onclick="setCameraPreset('overview', this)">地标全景</button>
  <button class="btn sm" onclick="setCameraPreset('atrium', this)">商业中庭</button>
  <button class="btn sm" onclick="setCameraPreset('mep', this)">管综翻弯</button>
  <button class="btn sm" onclick="focusRebarJoint(this)">22G101钢筋</button>
  <button class="btn sm" onclick="setCameraPreset('basement', this)">变配电所</button>
  <div class="dock-sep"></div>
  <button class="btn sm" id="btn-4d" onclick="toggle4DPlay()">▶ 4D 施工</button>
  <input type="range" id="week-slider" min="1" max="65" value="65" style="width:88px;accent-color:#38bdf8" oninput="onWeekSlide(this.value)" />
  <span id="week-badge" style="font-size:10.5px;color:#38bdf8;min-width:56px;font-variant-numeric:tabular-nums">竣工 W65</span>
  <div class="dock-sep"></div>
  <button class="btn sm" id="btn-tour" onclick="toggleAutoTour()">环绕</button>
  <button class="btn sm" id="btn-fps" onclick="toggleFpsMode()">漫游</button>
</div>

<!-- Video Twin Camera HUD -->
<div id="video-twin-pop" class="glass">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
    <b style="color:#38bdf8;font-size:11.5px" id="vt-title">📹 视频孪生</b>
    <button class="btn sm ghost" onclick="document.getElementById('video-twin-pop').style.display='none'">✕</button>
  </div>
  <svg id="vt-svg" viewBox="0 0 280 140" style="width:100%;height:132px;background:#020617;border:1px solid rgba(56,189,248,0.3);border-radius:8px"></svg>
  <div id="vt-meta" style="margin-top:6px;font-size:10.5px;color:#cbd5e1;line-height:1.45"></div>
  <div id="vt-btns" style="display:flex;gap:4px;margin-top:6px"></div>
</div>

<!-- DeepSeek / OpenAI-Compatible API Modal -->
<div id="llm-modal">
  <div class="modal-card glass" style="border-color:rgba(167,139,250,0.4)">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
      <b style="font-size:14px;color:#ede9fe">🤖 接入 DeepSeek / 兼容大模型 API</b>
      <button class="btn sm ghost" onclick="closeLLMModal()">✕</button>
    </div>
    <div style="font-size:11px;color:var(--txt-sub);line-height:1.5;margin-bottom:12px">
      接入后可解锁自由中文改模、AI 自动布设传感器、AI 意图打包导出及实时遥测问答；密钥仅存本机，断网自动无缝降级离线引擎。
    </div>
    <div class="field"><label>API 接口地址 (Base URL)</label><input id="llm-url" class="inp" value="https://api.deepseek.com/v1" /></div>
    <div class="field">
      <label>模型名称</label>
      <select id="llm-model" class="sel">
        <option value="deepseek-chat">deepseek-chat (DeepSeek-V3 · 推荐极速)</option>
        <option value="deepseek-reasoner">deepseek-reasoner (DeepSeek-R1 · 深度推理)</option>
      </select>
    </div>
    <div class="field">
      <label>API Key（仅存本地 .llm_config.local.json，不随 ZIP 外传）</label>
      <div style="display:flex;gap:6px">
        <input id="llm-key" class="inp" type="password" placeholder="粘贴 sk-..." style="flex:1" />
        <button class="btn sm" onclick="const i=document.getElementById('llm-key');i.type=i.type==='password'?'text':'password'">显/隐</button>
      </div>
    </div>
    <div id="llm-test-msg" style="min-height:20px;font-size:11px;margin:8px 0;color:var(--txt-sub)"></div>
    <div style="display:flex;gap:8px;margin-top:10px">
      <button class="btn sm" style="flex:1" onclick="testLLMConfig()">🔌 测试连通性</button>
      <button class="btn primary sm" style="flex:1" onclick="saveLLMConfig()">💾 保存并启用</button>
      <button class="btn danger sm" onclick="clearLLMConfig()">清除</button>
    </div>
  </div>
</div>

<!-- Loading Overlay -->
<div id="loading-mask">
  <div class="loader-box glass">
    <div class="spinner"></div>
    <div id="loading-text" style="font-size:12px;color:#e0f2fe;font-weight:600">AI 工程引擎计算中...</div>
  </div>
</div>

<script>
const LIVE_MODE = __LIVE_FLAG__;
let DATA = __PAYLOAD_JSON__;

const SENSOR_DEFAULTS = {
  strain: { label: '振弦式结构应变计', group: '结构健康监测', metric: '混凝土压应变', unit: 'με', normal: 165, jitter: 4.2, limit: 350, fault: 392, desc: '≤ 350 με (GB 50010)' },
  wind_vib: { label: '风振加速度与倾角仪', group: '结构健康监测', metric: '顶点风振加速度', unit: 'm/s²', normal: 0.085, jitter: 0.008, limit: 0.25, fault: 0.29, desc: '≤ 0.25 m/s² (JGJ 3)' },
  settlement: { label: '静力水准沉降仪', group: '结构健康监测', metric: '累计沉降', unit: 'mm', normal: 6.2, jitter: 0.12, limit: 15, fault: 17.2, desc: '≤ 15.0 mm' },
  crack: { label: '裂缝渗压监测仪', group: '结构健康监测', metric: '微裂缝宽度', unit: 'mm', normal: 0.06, jitter: 0.005, limit: 0.20, fault: 0.25, desc: '≤ 0.20 mm (P8)' },
  thermal: { label: '电气母排无线测温', group: '机电安全孪生', metric: '母排接头温度', unit: '°C', normal: 47.5, jitter: 1.2, limit: 85, fault: 93.2, desc: '≤ 85.0 °C (GB 51348)' },
  fire_pressure: { label: '消防喷淋末端水压表', group: '机电安全孪生', metric: '末端静水压', unit: 'MPa', normal: 0.165, jitter: 0.004, limit: 0.10, fault: 0.068, desc: '≥ 0.10 MPa (GB 50084)', lowBad: true },
  co2_env: { label: 'CO₂与温湿度传感器', group: '绿色低碳运维', metric: '空间 CO₂ 浓度', unit: 'ppm', normal: 620, jitter: 16, limit: 1000, fault: 1260, desc: '≤ 1000 ppm' },
  energy_meter: { label: '分项能耗智能电表', group: '绿色低碳运维', metric: '实时功率密度', unit: 'W/m²', normal: 24, jitter: 1.1, limit: 42, fault: 48.5, desc: '≤ 42.0 W/m²' }
};

const EXPORT_ITEMS = [
  { key: 'ifc', group: 'BIM 建模', name: '增强标准 IFC4 (.ifc)', desc: '含 Qto/Pset/GB50500 与全部自定义 IfcSensor', checked: true },
  { key: 'revit_py', group: 'BIM 建模', name: 'Revit 原生建模脚本 (build_in_revit.py)', desc: 'pyRevit 生成原生族，经官方插件零报错进广联达 GTJ', checked: true },
  { key: 'bimdsl', group: 'BIM 建模', name: 'BIM-DSL 结构化程序 (.bimdsl)', desc: '对标 ECCV BIMScript 的可审计工程源码', checked: false },
  { key: 'excel', group: '造价与算量', name: '4表公式联动造价与钢筋表 (.xlsx)', desc: '含 22G101 下料表，替换单价实时重算', checked: true },
  { key: 'gb50500_csv', group: '造价与算量', name: '广联达 GB50500 清单 (.csv)', desc: '九位清单编码直接对接计价', checked: true },
  { key: 'gb50500_xml', group: '造价与算量', name: '广联达 GB50500 交换包 (.xml)', desc: '结构化算量 XML 交换文件', checked: false },
  { key: 'etabs_e2k', group: '结构力学', name: 'ETABS / SAP2000 (.e2k)', desc: '框架节点拓扑与 GB 50010 弹模', checked: false },
  { key: 'abaqus_inp', group: '结构力学', name: 'Abaqus 有限元 (.inp)', desc: 'B31 梁柱单元与分析步', checked: false },
  { key: 'pkpm_json', group: '结构力学', name: 'PKPM / YJK 结构交换 (.json)', desc: '国产结构求解器中性交换包', checked: false },
  { key: 'navisworks_xml', group: '施工与协同', name: 'Navisworks / Fuzor 4D (.xml)', desc: '65 周 WBS 施工进度挂载', checked: true },
  { key: 'bcf', group: '施工与协同', name: '国际碰撞协同单 (.bcfzip)', desc: 'BIMcollab / Navisworks 通用审图单', checked: true },
  { key: 'autocad_dxf', group: '施工与协同', name: 'AutoCAD 10图层平面图 (.dxf)', desc: '可直接本机 CAD 打开的施工平面图', checked: true },
  { key: 'lumion_dae', group: '渲染与 GIS', name: 'Lumion 渲染模型 (.dae)', desc: 'COLLADA 带材质模型', checked: false },
  { key: 'glb', group: '渲染与 GIS', name: 'D5 / 山海鲸 / 3D 轻量化 (.glb)', desc: 'glTF 2.0 二进制通用模型', checked: true },
  { key: 'gis_geojson', group: '渲染与 GIS', name: 'GeoLibre 开源 GIS (.geojson)', desc: '红线 / 双塔吊 / 传感器地理落位', checked: false },
  { key: 'audit', group: '审计与技术标', name: '全专业国标体检审计报告 (.md)', desc: '11 项验算实测值与自愈记录', checked: false },
  { key: 'bid_md', group: '审计与技术标', name: '三维技术标施工总平简本 (.md)', desc: '双塔吊覆盖与临建部署要点', checked: false }
];

// =========================================================================
// 1. Cinema-Grade Three.js Studio Renderer (100% Offline, Zero CDN)
// =========================================================================
const wrap = document.getElementById('canvas-wrap');
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.3, 1800);
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.outputEncoding = THREE.sRGBEncoding;
wrap.appendChild(renderer.domElement);

// Procedural Studio EnvMap for realistic glass & metallic reflections
let studioEnvMap = null;
try {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x0f1d3a);
  const skyPanel = new THREE.Mesh(
    new THREE.PlaneGeometry(40, 40),
    new THREE.MeshBasicMaterial({ color: 0x7dd3fc, side: THREE.DoubleSide })
  );
  skyPanel.position.set(0, 14, 0); skyPanel.rotation.x = Math.PI / 2;
  envScene.add(skyPanel);
  const horizonGlow = new THREE.Mesh(
    new THREE.PlaneGeometry(50, 14),
    new THREE.MeshBasicMaterial({ color: 0xfdba74, side: THREE.DoubleSide })
  );
  horizonGlow.position.set(-18, 4, 12); horizonGlow.lookAt(0, 0, 0);
  envScene.add(horizonGlow);
  const coolRim = new THREE.Mesh(
    new THREE.PlaneGeometry(50, 14),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide })
  );
  coolRim.position.set(18, 6, -12); coolRim.lookAt(0, 0, 0);
  envScene.add(coolRim);
  studioEnvMap = pmrem.fromScene(envScene, 0.04).texture;
  scene.environment = studioEnvMap;
  pmrem.dispose();
} catch (e) {}

// Procedural Atmospheric Sky Dome Shader
const skyUniforms = {
  topColor: { value: new THREE.Color(0x0b1530) },
  midColor: { value: new THREE.Color(0x1e355e) },
  bottomColor: { value: new THREE.Color(0x475569) },
};
const skyDome = new THREE.Mesh(
  new THREE.SphereGeometry(900, 32, 20),
  new THREE.ShaderMaterial({
    uniforms: skyUniforms,
    side: THREE.BackSide,
    depthWrite: false,
    vertexShader: `
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 topColor;
      uniform vec3 midColor;
      uniform vec3 bottomColor;
      varying vec3 vWorldPos;
      void main() {
        float h = normalize(vWorldPos).y;
        vec3 col = h >= 0.0
          ? mix(midColor, topColor, pow(max(h, 0.0), 0.62))
          : mix(midColor, bottomColor, pow(min(-h * 2.5, 1.0), 0.7));
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  })
);
scene.add(skyDome);

// Studio 3-Point Architectural Lighting + Real Soft Shadows
const hemiLight = new THREE.HemisphereLight(0x93c5fd, 0x1e293b, 0.72);
scene.add(hemiLight);

const sunLight = new THREE.DirectionalLight(0xffedd5, 1.35);
sunLight.position.set(-110, 125, 85);
sunLight.castShadow = true;
sunLight.shadow.mapSize.width = 2048;
sunLight.shadow.mapSize.height = 2048;
sunLight.shadow.camera.near = 20;
sunLight.shadow.camera.far = 420;
const scRange = 135;
sunLight.shadow.camera.left = -scRange;
sunLight.shadow.camera.right = scRange;
sunLight.shadow.camera.top = scRange;
sunLight.shadow.camera.bottom = -scRange;
sunLight.shadow.bias = -0.0005;
scene.add(sunLight);

const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.62);
rimLight.position.set(110, 80, -95);
scene.add(rimLight);

const atriumGlow = new THREE.PointLight(0xfde68a, 1.15, 48);
scene.add(atriumGlow);

// Architectural Ground Plane + Sleek Engineering Grid
const groundMat = new THREE.MeshStandardMaterial({ color: 0x0c1322, roughness: 0.72, metalness: 0.18 });
const ground = new THREE.Mesh(new THREE.PlaneGeometry(1100, 1100), groundMat);
ground.rotation.x = -Math.PI / 2;
ground.position.y = -0.14;
ground.receiveShadow = true;
scene.add(ground);

const gridHelper = new THREE.GridHelper(320, 64, 0x1e3a5f, 0x111c33);
gridHelper.position.y = -0.11;
gridHelper.material.transparent = true;
gridHelper.material.opacity = 0.55;
scene.add(gridHelper);

// Scene Discipline Groups
const rootGroup = new THREE.Group();
scene.add(rootGroup);
const groups = {};
['Architecture','Structure','Electrical','HVAC','FireProtection','Rebar','IoTSensor','ConstructionSite','SiteContext','Clashes'].forEach(k => {
  groups[k] = new THREE.Group();
  rootGroup.add(groups[k]);
});
const craneGroup = new THREE.Group();
rootGroup.add(craneGroup);
const interiorGlowGroup = new THREE.Group();
rootGroup.add(interiorGlowGroup);

// Shared geometries
const unitBox = new THREE.BoxGeometry(1, 1, 1);
const unitCylY = new THREE.CylinderGeometry(0.5, 0.5, 1, 14);
const unitCylX = new THREE.CylinderGeometry(0.5, 0.5, 1, 12); unitCylX.rotateZ(Math.PI / 2);
const unitCylZ = new THREE.CylinderGeometry(0.5, 0.5, 1, 12); unitCylZ.rotateX(Math.PI / 2);
const clashGeo = new THREE.SphereGeometry(0.32, 12, 12);
const clashMat = new THREE.MeshStandardMaterial({ color: 0xef4444, emissive: 0xdc2626, emissiveIntensity: 1.15, roughness: 0.25 });
const highlightMat = new THREE.MeshStandardMaterial({ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.85, roughness: 0.2 });

let allMeshes = [];
let pickableMeshes = [];
let clashMeshes = [];
let crownMeshes = [];
let lightMeshes = [];
let iotBeacons = [];
let craneJibMesh = null;
let selectedMesh = null, prevMat = null;
let currentWeek = 65;
let playing4D = false, last4DTick = 0;
let autoTour = false, fpsMode = false;
let currentLighting = 'dusk';
let iotFaultActive = false;
let pickModeActive = false;
let pickMarkerMesh = null;

// Orbit & FPS camera state
let target = new THREE.Vector3(28, 22, -25);
let sph = { r: 108, theta: 0.72, phi: 1.08 };
let dragging = false, panning = false, lastX = 0, lastY = 0;
let dragMoved = false;
let yaw = 0, pitch = 0;
const keys = {};

function updateOrbitCamera() {
  camera.position.set(
    target.x + sph.r * Math.sin(sph.phi) * Math.sin(sph.theta),
    target.y + sph.r * Math.cos(sph.phi),
    target.z + sph.r * Math.sin(sph.phi) * Math.cos(sph.theta)
  );
  camera.lookAt(target);
}

// =========================================================================
// 2. Material Factory (ArchViz Glass, Brushed Metal, Smoked Context)
// =========================================================================
const matCache = new Map();
function getMaterial(b) {
  const key = `${b.cat}|${b.col}|${b.op}|${b.d}`;
  if (matCache.has(key)) return matCache.get(key);

  let mat;
  if (b.d === 'SiteContext') {
    if (b.cat === 'context_building') {
      mat = new THREE.MeshStandardMaterial({
        color: 0x162033, roughness: 0.35, metalness: 0.45,
        transparent: true, opacity: 0.58, envMapIntensity: 0.7
      });
    } else if (b.cat === 'road') {
      mat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.85, metalness: 0.1 });
    } else if (b.cat === 'plaza_paving') {
      mat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.65, metalness: 0.2 });
    } else {
      mat = new THREE.MeshStandardMaterial({ color: b.col, roughness: 0.75, metalness: 0.1 });
    }
  } else if (b.cat === 'curtain_glass_tower' || b.cat === 'curtain_glass_podium') {
    mat = new THREE.MeshPhysicalMaterial({
      color: b.cat === 'curtain_glass_tower' ? 0x1e4e79 : 0x25638a,
      roughness: 0.08,
      metalness: 0.28,
      reflectivity: 0.95,
      clearcoat: 1.0,
      clearcoatRoughness: 0.06,
      transparent: true,
      opacity: b.cat === 'curtain_glass_tower' ? 0.56 : 0.46,
      depthWrite: false,
      envMapIntensity: 1.5,
    });
  } else if (b.cat === 'tower_crown') {
    mat = new THREE.MeshStandardMaterial({
      color: 0x7dd3fc, emissive: 0x0ea5e9, emissiveIntensity: 1.3,
      roughness: 0.15, metalness: 0.85, envMapIntensity: 1.4
    });
  } else if (b.cat === 'light_fixture') {
    mat = new THREE.MeshStandardMaterial({
      color: 0xfef3c7, emissive: 0xf59e0b, emissiveIntensity: 0.9, roughness: 0.2
    });
  } else if (b.cat === 'arch_fin' || b.cat === 'curtain_mullion') {
    mat = new THREE.MeshStandardMaterial({
      color: b.cat === 'arch_fin' ? 0x64748b : 0x334155,
      roughness: 0.28, metalness: 0.82, envMapIntensity: 1.25
    });
  } else if (b.d === 'Rebar') {
    mat = new THREE.MeshStandardMaterial({ color: b.col, roughness: 0.3, metalness: 0.85 });
  } else if (b.d === 'ConstructionSite') {
    const isZone = (b.op < 0.95);
    mat = new THREE.MeshStandardMaterial({
      color: b.col, roughness: 0.45, metalness: isZone ? 0.1 : 0.5,
      transparent: isZone, opacity: b.op, depthWrite: !isZone,
      emissive: b.cat === 'ai_camera_cone' ? new THREE.Color(0x06b6d4) : new THREE.Color(0x000000),
      emissiveIntensity: b.cat === 'ai_camera_cone' ? 0.35 : 0
    });
  } else if (b.cat === 'slab' || b.cat === 'column' || b.cat === 'primary_beam' || b.cat === 'secondary_beam' || b.cat === 'core_shear_wall') {
    mat = new THREE.MeshStandardMaterial({
      color: b.cat === 'core_shear_wall' ? 0x475569 : 0x94a3b8,
      roughness: 0.62, metalness: 0.12
    });
  } else {
    mat = new THREE.MeshStandardMaterial({
      color: b.col, roughness: 0.42, metalness: 0.28,
      transparent: b.op < 0.99, opacity: b.op, depthWrite: b.op >= 0.95
    });
  }
  matCache.set(key, mat);
  return mat;
}

// =========================================================================
// 3. Build / Rebuild 3D Scene
// =========================================================================
function clearGroup(g) { while (g.children.length) g.remove(g.children[0]); }

function rebuildIoTBeacons() {
  clearGroup(groups.IoTSensor);
  iotBeacons = [];
  const sensors = DATA.iotSensors || [];
  const beaconGeo = new THREE.OctahedronGeometry(0.62, 0);
  const ringGeo = new THREE.RingGeometry(0.82, 1.05, 24);
  ringGeo.rotateX(-Math.PI / 2);

  for (const s of sensors) {
    const colHex = s.source === 'MANUAL' ? 0x38bdf8 : (s.source === 'AI' ? 0xa855f7 : 0x10b981);
    const mat = new THREE.MeshStandardMaterial({ color: colHex, emissive: colHex, emissiveIntensity: 1.35, roughness: 0.2, metalness: 0.4 });
    const m = new THREE.Mesh(beaconGeo, mat);
    m.position.set(s.three_xyz[0], s.three_xyz[1], s.three_xyz[2]);
    const rMat = new THREE.MeshBasicMaterial({ color: colHex, side: THREE.DoubleSide, transparent: true, opacity: 0.72 });
    const ring = new THREE.Mesh(ringGeo, rMat);
    ring.position.set(s.three_xyz[0], s.three_xyz[1] - 0.1, s.three_xyz[2]);
    m.userData = { id: s.id, n: s.name, c: 'IfcSensor', d: 'IoTSensor', cat: 'iot_sensor', s: s.storey, m: `${s.protocol || 'SIM'} · ${s.metric_name}`, v: 0, sw: 1, ztop: s.three_xyz[1] + 0.5, sensor: s };
    groups.IoTSensor.add(m);
    groups.IoTSensor.add(ring);
    iotBeacons.push({ sensor: s, mesh: m, ring: ring, baseColor: colHex, curVal: s.normal_val, alarm: false, history: [...(s.curve24h || [s.normal_val])] });
  }
  renderIoTTab();
  renderSensorManageList();
}

function buildInteriorGlowBands() {
  clearGroup(interiorGlowGroup);
  const storeys = (DATA.storeys || []).filter(s => s.zone === 'Tower' || s.zone === 'Podium');
  const b = DATA.bounds;
  const cx = b.w / 2, cz = -b.d / 2;
  const glowMatTower = new THREE.MeshBasicMaterial({ color: 0xfef08a, transparent: true, opacity: 0.13, depthWrite: false });
  const glowMatPodium = new THREE.MeshBasicMaterial({ color: 0xfde68a, transparent: true, opacity: 0.20, depthWrite: false });

  for (const st of storeys) {
    const isPod = st.zone === 'Podium';
    const w = isPod ? b.w * 0.88 : b.w * 0.62;
    const d = isPod ? b.d * 0.86 : b.d * 0.58;
    const m = new THREE.Mesh(unitBox, isPod ? glowMatPodium : glowMatTower);
    m.position.set(cx, st.z + st.h * 0.52, cz);
    m.scale.set(w, st.h * 0.42, d);
    interiorGlowGroup.add(m);
  }
}

function buildClimbingCrane() {
  clearGroup(craneGroup);
  craneJibMesh = null;
  const sc = DATA.schedule4D;
  if (!sc || !sc.crane_three) return;
  const cr = sc.crane_three;
  const yellow = new THREE.MeshStandardMaterial({ color: 0xf59e0b, roughness: 0.35, metalness: 0.6 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.5, metalness: 0.5 });

  const mast = new THREE.Mesh(unitBox, yellow);
  mast.position.set(cr.tx, cr.mast_height / 2, cr.tz);
  mast.scale.set(1.7, cr.mast_height, 1.7);
  mast.castShadow = true;
  craneGroup.add(mast);

  const jibPivot = new THREE.Group();
  jibPivot.position.set(cr.tx, cr.mast_height + 0.8, cr.tz);
  const jib = new THREE.Mesh(unitBox, yellow);
  jib.position.set(cr.jib_length * 0.35, 0, 0);
  jib.scale.set(cr.jib_length, 1.2, 1.2);
  jibPivot.add(jib);
  const counter = new THREE.Mesh(unitBox, dark);
  counter.position.set(-10.5, 0.2, 0);
  counter.scale.set(4.5, 2.2, 2.0);
  jibPivot.add(counter);
  craneGroup.add(jibPivot);
  craneJibMesh = jibPivot;
}

function rebuildScene(newData, keepCamera = false) {
  DATA = newData;
  Object.values(groups).forEach(clearGroup);
  allMeshes = []; pickableMeshes = []; clashMeshes = []; crownMeshes = []; lightMeshes = [];
  selectedMesh = null; prevMat = null;

  const ctxEdgeMat = new THREE.LineBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.22 });
  const bldgEdgeMat = new THREE.LineBasicMaterial({ color: 0x7dd3fc, transparent: true, opacity: 0.14 });

  for (const b of DATA.boxes) {
    if (b.d === 'IoTSensor') continue;
    let geo = unitBox;
    if (b.sh === 'cylinder_x') geo = unitCylX;
    else if (b.sh === 'cylinder_y') geo = unitCylZ;
    else if (b.sh === 'cylinder_z') geo = unitCylY;

    const m = new THREE.Mesh(geo, getMaterial(b));
    m.position.set(b.p[0], b.p[1], b.p[2]);
    m.scale.set(Math.max(0.012, b.sz[0]), Math.max(0.012, b.sz[1]), Math.max(0.012, b.sz[2]));
    m.userData = b;

    if (b.d === 'Structure' || b.cat === 'tower_crown' || b.cat === 'arch_fin') {
      m.castShadow = true; m.receiveShadow = true;
    } else if (b.cat === 'plaza_paving' || b.cat === 'road') {
      m.receiveShadow = true;
    }

    // Crisp architectural contour edges on surrounding context buildings (Forma / Unreal style)
    if (b.d === 'SiteContext' && b.cat === 'context_building') {
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(unitBox), ctxEdgeMat);
      m.add(edges);
    } else if (b.cat === 'curtain_glass_tower' || b.cat === 'curtain_glass_podium') {
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(unitBox), bldgEdgeMat);
      m.add(edges);
    }

    const grp = groups[b.d] || groups.Architecture;
    grp.add(m);
    allMeshes.push(m);
    if (b.d !== 'SiteContext' && b.d !== 'ConstructionSite' && b.d !== 'Clashes') pickableMeshes.push(m);
    if (b.cat === 'tower_crown') crownMeshes.push(m);
    if (b.cat === 'light_fixture') lightMeshes.push(m);
  }

  // Clash pulsing spheres
  for (const c of (DATA.clashes || [])) {
    const cm = new THREE.Mesh(clashGeo, clashMat);
    cm.position.set(c.p[0], c.p[1], c.p[2]);
    cm.userData = { id: c.id, n: `碰撞: ${c.a} ↔ ${c.b}`, c: 'ClashPoint', d: 'Clashes', s: c.s, m: `重叠 ${c.mm}mm`, v: 0, sw: 1, ztop: c.p[1] };
    groups.Clashes.add(cm);
    clashMeshes.push(cm);
  }

  buildInteriorGlowBands();
  rebuildIoTBeacons();
  buildClimbingCrane();

  // Position ground grid & atrium glow
  const cx = DATA.bounds.w / 2, cz = -DATA.bounds.d / 2;
  gridHelper.position.set(cx, -0.11, cz);
  atriumGlow.position.set(cx, 7.5, cz);

  // Update 4D slider
  const maxW = (DATA.schedule4D && DATA.schedule4D.total_weeks) ? DATA.schedule4D.total_weeks : 65;
  const ws = document.getElementById('week-slider');
  ws.max = maxW; ws.value = maxW; currentWeek = maxW;
  document.getElementById('week-badge').textContent = `竣工 W${maxW}`;

  if (!keepCamera) {
    target.set(cx, DATA.bounds.maxZ * 0.36, cz);
    sph = { r: Math.max(DATA.bounds.w, DATA.bounds.maxZ) * 1.48, theta: 0.72, phi: 1.08 };
    updateOrbitCamera();
  }

  document.getElementById('hdr-title').textContent = DATA.title || 'AI-BIM 数字孪生项目';
  renderKPIs();
  renderAuditTab();
  render5DCurve(currentWeek);
  renderRebarAndPareto();
  setLighting(currentLighting);
  applyFilters();
}

// =========================================================================
// 4. Studio Lighting Modes (Default: Architectural Twilight Dusk)
// =========================================================================
window.setLighting = function(mode) {
  currentLighting = mode;
  ['dusk', 'day', 'night'].forEach(m => {
    const el = document.getElementById('env-' + m);
    if (el) el.classList.toggle('active', m === mode);
  });

  if (mode === 'day') {
    skyUniforms.topColor.value.setHex(0x3b82f6);
    skyUniforms.midColor.value.setHex(0xbae6fd);
    skyUniforms.bottomColor.value.setHex(0xe2e8f0);
    scene.fog = new THREE.FogExp2(0xcbe4f9, 0.0011);
    groundMat.color.setHex(0x334155);
    hemiLight.color.setHex(0xffffff); hemiLight.groundColor.setHex(0x475569); hemiLight.intensity = 0.95;
    sunLight.color.setHex(0xfffbeb); sunLight.intensity = 1.45; sunLight.position.set(110, 155, 90);
    rimLight.intensity = 0.35; atriumGlow.intensity = 0.25;
    interiorGlowGroup.visible = false;
    renderer.toneMappingExposure = 1.08;
  } else if (mode === 'dusk') {
    skyUniforms.topColor.value.setHex(0x0b1530);
    skyUniforms.midColor.value.setHex(0x1e3a5f);
    skyUniforms.bottomColor.value.setHex(0x334155);
    scene.fog = new THREE.FogExp2(0x16243d, 0.0014);
    groundMat.color.setHex(0x0c1322);
    hemiLight.color.setHex(0x93c5fd); hemiLight.groundColor.setHex(0x1e293b); hemiLight.intensity = 0.72;
    sunLight.color.setHex(0xfdba74); sunLight.intensity = 1.38; sunLight.position.set(-115, 72, 85);
    rimLight.color.setHex(0x38bdf8); rimLight.intensity = 0.72; atriumGlow.intensity = 1.1;
    interiorGlowGroup.visible = true;
    renderer.toneMappingExposure = 1.16;
  } else {
    skyUniforms.topColor.value.setHex(0x030712);
    skyUniforms.midColor.value.setHex(0x0b132b);
    skyUniforms.bottomColor.value.setHex(0x0f172a);
    scene.fog = new THREE.FogExp2(0x060b18, 0.0016);
    groundMat.color.setHex(0x070b14);
    hemiLight.color.setHex(0x60a5fa); hemiLight.groundColor.setHex(0x0f172a); hemiLight.intensity = 0.48;
    sunLight.color.setHex(0x38bdf8); sunLight.intensity = 0.78; sunLight.position.set(85, 120, 65);
    rimLight.color.setHex(0x818cf8); rimLight.intensity = 0.65; atriumGlow.intensity = 1.5;
    interiorGlowGroup.visible = true;
    renderer.toneMappingExposure = 1.2;
  }
  const glowInt = mode === 'night' ? 1.55 : (mode === 'dusk' ? 1.25 : 0.22);
  crownMeshes.forEach(m => { if (m.material.emissiveIntensity !== undefined) m.material.emissiveIntensity = glowInt; });
  lightMeshes.forEach(m => { if (m.material.emissiveIntensity !== undefined) m.material.emissiveIntensity = glowInt * 0.75; });
};

// =========================================================================
// 5. Workbench Navigation & Panels
// =========================================================================
const DRAWER_TITLES = {
  ai: '🤖 AI 多智能体协同总控',
  sensor: '📡 传感器接入 · 手动/AI 双工作流',
  model: '🧱 专业图层 / 剖切 / CAD 升维',
  eng: '🏗 施工部署 / 管综消碰 / 规范自愈',
  export: '📤 跨软件导出 · 手动/AI 双工作流'
};
let activeLeftTab = 'ai';

window.openDrawerTab = function(tab, toggleIfSame = false) {
  const drawer = document.getElementById('left-drawer');
  if (toggleIfSame && activeLeftTab === tab && !drawer.classList.contains('collapsed')) {
    drawer.classList.add('collapsed');
    document.querySelectorAll('.rail-item').forEach(el => el.classList.remove('active'));
    return;
  }
  activeLeftTab = tab;
  drawer.classList.remove('collapsed');
  document.getElementById('drawer-title').textContent = DRAWER_TITLES[tab] || tab;
  document.querySelectorAll('.rail-item').forEach(el => el.classList.remove('active'));
  const rEl = document.getElementById('rail-' + tab);
  if (rEl) rEl.classList.add('active');
  document.querySelectorAll('.pane').forEach(p => p.classList.remove('active'));
  const pEl = document.getElementById('pane-' + tab);
  if (pEl) pEl.classList.add('active');
};

window.collapseLeftDrawer = function() {
  document.getElementById('left-drawer').classList.add('collapsed');
  document.querySelectorAll('.rail-item').forEach(el => el.classList.remove('active'));
};

window.toggleRightDrawer = function() {
  document.getElementById('right-drawer').classList.toggle('collapsed');
};

window.switchRightTab = function(tab, btn) {
  document.querySelectorAll('.rtab-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  document.querySelectorAll('.rtab-pane').forEach(p => p.classList.remove('active'));
  const el = document.getElementById('rtab-' + tab);
  if (el) el.classList.add('active');
};

// =========================================================================
// 6. Dual-Workflow Sensor Hub (Manual 3D Pick-and-Place + AI Assistant)
// =========================================================================
window.switchSensorWF = function(mode) {
  document.getElementById('swf-manual').style.display = mode === 'manual' ? 'block' : 'none';
  document.getElementById('swf-ai').style.display = mode === 'ai' ? 'block' : 'none';
  document.getElementById('swf-tab-manual').className = 'wf-tab ' + (mode === 'manual' ? 'active-manual' : '');
  document.getElementById('swf-tab-ai').className = 'wf-tab ' + (mode === 'ai' ? 'active-ai' : '');
  if (mode !== 'manual') setPickMode(false);
};

window.syncManualSensorDefaults = function() {
  const t = document.getElementById('ms-type').value;
  const d = SENSOR_DEFAULTS[t] || SENSOR_DEFAULTS.strain;
  document.getElementById('ms-limit').value = d.limit;
};

window.togglePickMode = function() { setPickMode(!pickModeActive); };
window.setPickMode = function(enable) {
  pickModeActive = enable;
  wrap.classList.toggle('pick-cursor', enable);
  document.getElementById('pick-banner').style.display = enable ? 'flex' : 'none';
  const btn = document.getElementById('btn-pick-sensor');
  if (btn) {
    btn.textContent = enable ? '🟢 请直接在 3D 大楼表面点击落点...' : '🎯 在 3D 模型上点击拾取落点';
    btn.className = enable ? 'btn ok full' : 'btn primary full';
  }
  if (!enable && pickMarkerMesh) {
    scene.remove(pickMarkerMesh);
    pickMarkerMesh = null;
  }
};

function placePickPreviewMarker(threePos) {
  if (!pickMarkerMesh) {
    pickMarkerMesh = new THREE.Mesh(
      new THREE.SphereGeometry(0.65, 16, 16),
      new THREE.MeshBasicMaterial({ color: 0x38bdf8, wireframe: true })
    );
    scene.add(pickMarkerMesh);
  }
  pickMarkerMesh.position.copy(threePos);
}

window.submitManualSensor = async function() {
  const stype = document.getElementById('ms-type').value;
  const d = SENSOR_DEFAULTS[stype] || SENSOR_DEFAULTS.strain;
  const x = parseFloat(document.getElementById('ms-x').value) || 25.0;
  const y = parseFloat(document.getElementById('ms-y').value) || 20.0;
  const z = parseFloat(document.getElementById('ms-z').value) || 12.0;
  const storey = document.getElementById('ms-storey').value.trim() || 'L1';
  const name = document.getElementById('ms-name').value.trim() || `手动·${storey}${d.label}`;
  const limit = parseFloat(document.getElementById('ms-limit').value);
  const proto = document.getElementById('ms-proto').value;
  const endpoint = document.getElementById('ms-endpoint').value.trim() || 'sim://local-twin-bus';

  setPickMode(false);
  if (LIVE_MODE) {
    const res = await postApi('/api/sensors/add', {
      sensor_type: stype, name, storey, xyz: [x, y, z], protocol: proto,
      endpoint, alarm_limit: isNaN(limit) ? null : limit, source: 'MANUAL'
    }, '正在写入自定义 IfcSensor 至三维孪生体...');
    if (!res) return;
    DATA.iotSensors = res.iotSensors;
    (res.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
  } else {
    const sid = `IOT-MAN-${(DATA.iotSensors || []).length + 1}`;
    const rec = {
      id: sid, name, sensor_type: stype, group: d.group, storey,
      xyz: [x, y, z], three_xyz: [x, z, -y], metric_name: d.metric, unit: d.unit,
      normal_val: d.normal, jitter: d.jitter, alarm_limit: isNaN(limit) ? d.limit : limit,
      fault_val: d.fault, low_is_bad: !!d.lowBad,
      limit_desc: `${d.lowBad ? '≥' : '≤'} ${isNaN(limit) ? d.limit : limit} ${d.unit} (手动)`,
      curve24h: Array.from({length: 24}, (_, i) => Number((d.normal + Math.sin(i/4)*d.jitter*2).toFixed(2))),
      ai_diagnosis: `手动测点 ${name} 超出设定阈值，建议立即复核现场状态。`,
      protocol: proto, endpoint, source: 'MANUAL', status: 'NORMAL'
    };
    DATA.iotSensors = [...(DATA.iotSensors || []), rec];
    addAgentLog('手动传感工作流', '#38bdf8', `已手动布设【${name}】至 ${storey} (${x}, ${y}, ${z})，协议 ${proto}（${endpoint}）。`);
  }
  document.getElementById('chk-iot').checked = true;
  rebuildIoTBeacons();
  applyFilters();
  const last = DATA.iotSensors[DATA.iotSensors.length - 1];
  if (last) focusIoTSensor(last.id);
};

window.submitAISensors = async function() {
  const prompt = document.getElementById('ai-sensor-prompt').value.trim() || '按 GB 50982 在屋顶和 L5 办公层补全风振与母排测温传感器';
  if (LIVE_MODE) {
    const res = await postApi('/api/sensors/ai_add', { prompt }, 'AI 传感规划 Agent 正在计算最优测点坐标...');
    if (!res) return;
    DATA.iotSensors = res.iotSensors;
    (res.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
  } else {
    const b = DATA.bounds;
    const baseLen = (DATA.iotSensors || []).length;
    const aiBatch = [
      { type: 'wind_vib', storey: 'RF', xyz: [Number((b.w*0.52).toFixed(1)), Number((b.d*0.48).toFixed(1)), Number((b.maxZ+1.1).toFixed(1))] },
      { type: 'thermal', storey: 'L5', xyz: [Number((b.w*0.38).toFixed(1)), Number((b.d*0.42).toFixed(1)), 22.8] }
    ];
    aiBatch.forEach((it, idx) => {
      const d = SENSOR_DEFAULTS[it.type];
      const sid = `IOT-AI-${baseLen + idx + 1}`;
      DATA.iotSensors.push({
        id: sid, name: `AI部署·${it.storey}${d.label}`, sensor_type: it.type, group: d.group, storey: it.storey,
        xyz: it.xyz, three_xyz: [it.xyz[0], it.xyz[2], -it.xyz[1]], metric_name: d.metric, unit: d.unit,
        normal_val: d.normal, jitter: d.jitter, alarm_limit: d.limit, fault_val: d.fault,
        limit_desc: d.desc, curve24h: Array.from({length: 24}, (_, i) => Number((d.normal + Math.cos(i/4)*d.jitter*2).toFixed(2))),
        ai_diagnosis: `AI 自动规划测点触发预警，已生成处置工单。`,
        protocol: 'MQTT', endpoint: `mqtt://twin-gateway:1883/ai/${sid}`, source: 'AI', status: 'NORMAL'
      });
    });
    addAgentLog('AI传感规划Agent', '#a78bfa', `AI 助手已自动规划并新增 2 个测点（屋顶风振 + L5母排测温），协议 MQTT，已接入实时遥测流。`);
  }
  document.getElementById('chk-iot').checked = true;
  rebuildIoTBeacons();
  applyFilters();
  const last = DATA.iotSensors[DATA.iotSensors.length - 1];
  if (last) focusIoTSensor(last.id);
};

window.deleteSensorById = async function(sid, ev) {
  if (ev) ev.stopPropagation();
  if (LIVE_MODE) {
    const res = await fetch('/api/sensors/' + encodeURIComponent(sid), { method: 'DELETE' });
    if (res.ok) {
      const d = await res.json();
      DATA.iotSensors = d.iotSensors;
    }
  } else {
    DATA.iotSensors = (DATA.iotSensors || []).filter(s => s.id !== sid);
  }
  addAgentLog('传感器管理', '#94a3b8', `已移除测点 ${sid}。`);
  rebuildIoTBeacons();
};

function renderSensorManageList() {
  const el = document.getElementById('sensor-manage-list');
  const badge = document.getElementById('sensor-cnt-badge');
  if (!el) return;
  badge.textContent = iotBeacons.length;
  el.innerHTML = iotBeacons.map(b => {
    const s = b.sensor;
    const src = s.source || 'PRESET';
    const srcLbl = src === 'MANUAL' ? '手动' : (src === 'AI' ? 'AI' : '内置');
    return `
      <div class="item-card ${b.alarm ? 'FAIL' : ''}" style="cursor:pointer;padding:6px 8px" onclick="focusIoTSensor('${s.id}')">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:4px">
          <div style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">
            <span class="badge ${src}">${srcLbl}</span>
            <b style="margin-left:3px">${s.name}</b>
          </div>
          <div style="display:flex;align-items:center;gap:5px;flex-shrink:0">
            <span style="color:${b.alarm ? '#f87171' : '#34d399'};font-weight:700;font-size:11px">${b.curVal}${s.unit}</span>
            ${src !== 'PRESET' ? `<button class="btn sm ghost" style="padding:1px 4px;color:#f87171" onclick="deleteSensorById('${s.id}', event)" title="删除测点">✕</button>` : ''}
          </div>
        </div>
        <div style="font-size:9.8px;color:var(--txt-dim);margin-top:2px">${s.storey} · ${s.protocol || 'SIM'} · ${s.endpoint || 'sim://local'}</div>
      </div>
    `;
  }).join('');
}

// =========================================================================
// 7. Dual-Workflow Export Center (Manual Checkboxes + AI Smart Packager)
// =========================================================================
function renderExportChecklist() {
  const el = document.getElementById('export-checklist');
  if (!el) return;
  const grouped = {};
  for (const item of EXPORT_ITEMS) {
    (grouped[item.group] = grouped[item.group] || []).push(item);
  }
  el.innerHTML = Object.entries(grouped).map(([grp, list]) => `
    <div class="exp-group-hd">${grp}</div>
    ${list.map(it => `
      <label class="exp-item">
        <input type="checkbox" class="exp-chk" value="${it.key}" ${it.checked ? 'checked' : ''} />
        <div>
          <div class="exp-name">${it.name}</div>
          <div class="exp-desc">${it.desc}</div>
        </div>
      </label>
    `).join('')}
  `).join('');
}

window.switchExportWF = function(mode) {
  document.getElementById('ewf-manual').style.display = mode === 'manual' ? 'block' : 'none';
  document.getElementById('ewf-ai').style.display = mode === 'ai' ? 'block' : 'none';
  document.getElementById('ewf-tab-manual').className = 'wf-tab ' + (mode === 'manual' ? 'active-manual' : '');
  document.getElementById('ewf-tab-ai').className = 'wf-tab ' + (mode === 'ai' ? 'active-ai' : '');
};

window.toggleAllExportChecks = function(checked) {
  document.querySelectorAll('.exp-chk').forEach(c => c.checked = checked);
};

function showExportResult(res) {
  const box = document.getElementById('export-result-box');
  box.style.display = 'block';
  const filesHtml = (res.included_files || []).map(f => `<div style="font-size:10px;color:#cbd5e1">• ${f.file} (${f.size_kb || '--'} KB)</div>`).join('');
  box.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px">
      <b style="color:#34d399">✅ 定制导出包已就绪</b>
      <span class="badge ${res.workflow === 'AI' ? 'AI' : 'MANUAL'}">${res.workflow === 'AI' ? 'AI 智能打包' : '手动定制'}</span>
    </div>
    ${res.reason ? `<div style="font-size:10.5px;color:#e2e8f0;margin-bottom:6px">${res.reason}</div>` : ''}
    <div style="max-height:95px;overflow-y:auto;margin-bottom:8px">${filesHtml}</div>
    ${res.download_url
      ? `<a class="btn primary full" style="text-decoration:none" href="${res.download_url}">⬇ 立即下载 ${res.bundle_name} (${res.size_kb} KB)</a>`
      : `<button class="btn ok full" onclick="downloadOfflineManifest()">⬇ 下载当前定制导出清单 JSON（实文件见包内第 6 文件夹）</button>`}
  `;
}

let lastOfflineManifest = null;
window.downloadOfflineManifest = function() {
  if (!lastOfflineManifest) return;
  const blob = new Blob([JSON.stringify(lastOfflineManifest, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'AI_BIM_定制导出清单_含自定义传感器.json';
  a.click();
};

window.runManualExport = async function() {
  const formats = Array.from(document.querySelectorAll('.exp-chk:checked')).map(c => c.value);
  if (!formats.length) { alert('请至少勾选 1 种需要导出的格式'); return; }
  const syncSensors = document.getElementById('exp-sync-sensors').checked;
  if (LIVE_MODE) {
    const res = await postApi('/api/export/custom', {
      project_name: DATA.projectName, formats, include_custom_sensors: syncSensors, bundle_label: 'manual_custom'
    }, '正在按手动清单打包跨专业格式并同步自定义 IfcSensor...');
    if (!res) return;
    (res.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
    showExportResult(res);
  } else {
    const picked = EXPORT_ITEMS.filter(i => formats.includes(i.key));
    lastOfflineManifest = {
      workflow: 'MANUAL', project: DATA.projectName, exported_at: new Date().toISOString(),
      include_custom_sensors: syncSensors,
      custom_sensors: (DATA.iotSensors || []).filter(s => s.source && s.source !== 'PRESET'),
      selected_formats: picked.map(p => ({ key: p.key, name: p.name }))
    };
    showExportResult({
      workflow: 'MANUAL',
      reason: '离线单文件模式已生成定制导出清单；双击「02_实时交互AI指挥舱/start_cockpit.bat」可直接一键打包下载真实 ZIP。',
      included_files: picked.map(p => ({ file: p.name, size_kb: '本地就绪' }))
    });
  }
};

window.runPresetAIExport = function(txt) {
  document.getElementById('ai-export-prompt').value = txt;
  runAIExport();
};

window.runAIExport = async function() {
  const prompt = document.getElementById('ai-export-prompt').value.trim() || '导出给造价部算量和施工队4D交底的文件';
  if (LIVE_MODE) {
    const res = await postApi('/api/export/ai_recommend', { prompt, project_name: DATA.projectName }, 'AI 智能导出 Agent 正在匹配下游软件格式并打包...');
    if (!res) return;
    if (res.recommended_formats) {
      document.querySelectorAll('.exp-chk').forEach(c => c.checked = res.recommended_formats.includes(c.value));
    }
    (res.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
    showExportResult(res);
  } else {
    const p = prompt.toLowerCase();
    let keys = [];
    if (/造价|算量|广联达|清单/.test(p)) keys.push('ifc', 'excel', 'gb50500_csv', 'gb50500_xml');
    if (/revit|建模|深化/.test(p)) keys.push('ifc', 'revit_py', 'bimdsl');
    if (/施工|4d|交底|navisworks|fuzor|总平/.test(p)) keys.push('navisworks_xml', 'bcf', 'autocad_dxf', 'bid_md');
    if (/结构|力学|etabs|abaqus|pkpm/.test(p)) keys.push('etabs_e2k', 'abaqus_inp', 'pkpm_json', 'audit');
    if (/渲染|lumion|d5|gis|漫游/.test(p)) keys.push('lumion_dae', 'glb', 'gis_geojson');
    if (!keys.length || /全部|归档/.test(p)) keys = EXPORT_ITEMS.map(x => x.key);
    keys = [...new Set(keys)];
    document.querySelectorAll('.exp-chk').forEach(c => c.checked = keys.includes(c.value));
    const picked = EXPORT_ITEMS.filter(i => keys.includes(i.key));
    lastOfflineManifest = { workflow: 'AI', prompt, selected_formats: picked.map(x => x.name), custom_sensors: (DATA.iotSensors || []).filter(s => s.source !== 'PRESET') };
    showExportResult({
      workflow: 'AI',
      reason: `AI 已根据「${prompt}」自动匹配 ${picked.length} 项最适配软件格式并同步勾选。`,
      included_files: picked.map(p => ({ file: p.name, size_kb: '本地就绪' }))
    });
    addAgentLog('AI智能导出Agent', '#a78bfa', `已智能匹配 ${picked.length} 项下游文件（${picked.map(x=>x.key).join(', ')}）。`);
  }
};

// =========================================================================
// 8. Right Inspector Renderers (KPI / Audit / IoT / 5D / Rebar & Pareto)
// =========================================================================
function renderKPIs() {
  const k = DATA.kpi;
  document.getElementById('kpi-gfa').textContent = `${k.gfa.toLocaleString()} m²`;
  document.getElementById('kpi-cost').textContent = `${k.costWan.toLocaleString()} 万`;
  document.getElementById('kpi-carb').textContent = `${k.carbonT.toLocaleString()}t (${k.carbonPerM2}kg)`;
  const aEl = document.getElementById('kpi-audit');
  aEl.innerHTML = k.failCount === 0 && k.clashCount === 0
    ? `<span style="color:#34d399">${k.passCount} PASS · 0 碰撞</span>`
    : `<span style="color:#f87171">${k.failCount} 超限 · ${k.clashCount} 碰撞</span>`;
}

function renderAuditTab() {
  const el = document.getElementById('rtab-audit');
  el.innerHTML = (DATA.findings || []).map(f => `
    <div class="item-card ${f.sev}">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <b>${f.title}</b>
        <span class="badge ${f.sev}">${f.sev}</span>
      </div>
      <div style="color:#7dd3fc;font-size:11px;margin-top:3px">${f.metric}</div>
      <div style="color:var(--txt-sub);font-size:10px;margin-top:2px">${f.ref}</div>
    </div>
  `).join('');
}

function renderIoTTab() {
  const el = document.getElementById('rtab-iot');
  if (!el) return;
  const alarmCnt = iotBeacons.filter(b => b.alarm).length;
  const okCnt = iotBeacons.length - alarmCnt;
  const cards = iotBeacons.map(b => {
    const s = b.sensor;
    const cls = b.alarm ? 'FAIL' : 'PASS';
    const valColor = b.alarm ? '#f87171' : '#34d399';
    const arr = b.history.slice(-24);
    const mn = Math.min(...arr) * 0.92, mx = Math.max(...arr) * 1.08 + 0.001;
    const pts = arr.map((v, i) => `${(4 + i * 3.6).toFixed(1)},${(22 - ((v - mn) / (mx - mn)) * 18).toFixed(1)}`).join(' ');
    const src = s.source || 'PRESET';
    return `
      <div class="item-card ${cls}" style="cursor:pointer" onclick="focusIoTSensor('${s.id}')">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <span><span class="badge ${cls}">${b.alarm ? '告警' : '在线'}</span> <span class="badge ${src}">${src === 'MANUAL' ? '手动' : (src === 'AI' ? 'AI' : '内置')}</span> <b>${s.name}</b></span>
          <span style="color:${valColor};font-weight:700;font-size:11.5px" id="iot-val-${s.id}">${b.curVal} ${s.unit}</span>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-top:4px">
          <div style="font-size:10px;color:var(--txt-sub)">${s.storey} | ${s.protocol || 'SIM'}<br/>阈值: ${s.limit_desc}</div>
          <svg viewBox="0 0 92 26" style="width:86px;height:22px;background:rgba(7,11,20,0.7);border-radius:4px">
            <polyline fill="none" stroke="${valColor}" stroke-width="1.6" points="${pts}" />
          </svg>
        </div>
        ${b.alarm ? `<div style="margin-top:4px;padding:4px 6px;background:rgba(127,29,29,0.45);border-radius:5px;color:#fecaca;font-size:10px">🤖 ${s.ai_diagnosis}</div>` : ''}
      </div>
    `;
  }).join('');
  el.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;padding:6px 8px;background:rgba(15,23,42,0.7);border:1px solid var(--border);border-radius:8px">
      <span>📡 <b>${iotBeacons.length}</b> 测点 · <b style="color:#34d399">${okCnt}</b> 正常 / <b style="color:${alarmCnt ? '#f87171' : '#94a3b8'}">${alarmCnt}</b> 告警</span>
      <button class="btn sm ${alarmCnt ? 'ok' : 'danger'}" onclick="toggleIoTFault(${!alarmCnt})">${alarmCnt ? '✅ 一键恢复' : '🚨 模拟告警'}</button>
    </div>
    ${cards}
  `;
}

function render5DCurve(week) {
  const sc = DATA.schedule4D;
  const svg = document.getElementById('svg-5d');
  if (!sc || !sc.weekly || !sc.weekly.length) return;
  const arr = sc.weekly, maxW = sc.total_weeks;
  const cur = arr[Math.min(arr.length - 1, Math.max(0, week - 1))];
  const maxCost = arr[arr.length - 1].cum_cost_wan || 1;
  const maxCarb = arr[arr.length - 1].cum_carbon_t || 1;
  document.getElementById('curve-summary').innerHTML =
    `第 <b style="color:#38bdf8">${cur.week}</b>/${maxW} 周 (${cur.progress_pct}%) · 产值 <b style="color:#fbbf24">${cur.cum_cost_wan.toLocaleString()}万</b> · 碳排 <b style="color:#34d399">${cur.cum_carbon_t.toLocaleString()}t</b>`;
  document.getElementById('phase-label').textContent = `当前阶段：${cur.phase}`;

  const x0 = 22, x1 = 256, y0 = 134, y1 = 18;
  const ptsCost = arr.map(d => `${(x0 + (d.week/maxW)*(x1-x0)).toFixed(1)},${(y0 - (d.cum_cost_wan/maxCost)*(y0-y1)).toFixed(1)}`).join(' ');
  const ptsCarb = arr.map(d => `${(x0 + (d.week/maxW)*(x1-x0)).toFixed(1)},${(y0 - (d.cum_carbon_t/maxCarb)*(y0-y1)).toFixed(1)}`).join(' ');
  const cx = (x0 + (cur.week/maxW)*(x1-x0)).toFixed(1);
  const cy = (y0 - (cur.cum_cost_wan/maxCost)*(y0-y1)).toFixed(1);
  svg.innerHTML = `
    <line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y0}" stroke="#334155" stroke-width="1"/>
    <line x1="${x0}" y1="${y1}" x2="${x0}" y2="${y0}" stroke="#334155" stroke-width="1"/>
    <polyline fill="none" stroke="#fbbf24" stroke-width="2" points="${ptsCost}"/>
    <polyline fill="none" stroke="#34d399" stroke-width="1.6" stroke-dasharray="4 2" points="${ptsCarb}"/>
    <line x1="${cx}" y1="${y1}" x2="${cx}" y2="${y0}" stroke="#38bdf8" stroke-width="1.2" stroke-dasharray="3 2"/>
    <circle cx="${cx}" cy="${cy}" r="4" fill="#fbbf24" stroke="#fff" stroke-width="1.5"/>
    <text x="24" y="13" fill="#fbbf24" font-size="9">— 累计造价(万)</text>
    <text x="128" y="13" fill="#34d399" font-size="9">-- 累计碳排(t)</text>
    <text x="${x0}" y="148" fill="#64748b" font-size="9">W1</text>
    <text x="${x1-20}" y="148" fill="#64748b" font-size="9">W${maxW}</text>
  `;
}

function renderRebarAndPareto() {
  const rb = document.getElementById('rebar-box');
  const rj = DATA.rebarJoint;
  rb.innerHTML = rj ? `
    <div class="item-card" style="border-left-color:#fbbf24">
      <div style="font-weight:700;color:#fde68a">22G101 梁柱节点三维配筋</div>
      <div style="font-size:10.5px;margin-top:3px">${rj.kz_callout}</div>
      <div style="font-size:10.5px;margin-top:2px">${rj.kl_callout}</div>
      <div style="font-size:10.5px;color:#34d399;margin-top:3px">三维钢筋 ${rj.total_bars_3d} 根 · 总重 ${rj.total_joint_steel_kg} kg</div>
    </div>
  ` : '';

  const pb = document.getElementById('pareto-box');
  const list = DATA.pareto || [];
  if (!list.length) { pb.innerHTML = ''; return; }
  const maxC = Math.max(...list.map(x => x.cost_wan)), minC = Math.min(...list.map(x => x.cost_wan));
  pb.innerHTML = `
    <div style="font-size:11px;font-weight:700;color:#6ee7b7;margin-bottom:5px">💰 Pareto 多方案比选（最高省 ${(maxC-minC).toFixed(1)} 万）</div>
    ${list.map((p, idx) => `
      <div class="item-card" style="border-left-color:${p.color};cursor:pointer" onclick="applyParetoScheme(${idx})">
        <div style="display:flex;justify-content:space-between">
          <b style="color:${p.color}">${p.name}</b>
          <span class="badge PASS">${p.fail_count === 0 ? '全合规' : p.fail_count+'超限'}</span>
        </div>
        <div style="font-size:10.5px;color:#cbd5e1;margin-top:3px">造价 <b>${p.cost_wan}万</b> · 单方 ${p.cost_per_m2.toFixed(0)}元 · 碳排 ${p.carbon_per_m2}kg</div>
      </div>
    `).join('')}
  `;
}

// =========================================================================
// 9. Filters, Camera Presets, IoT Focus, Video Twin & Search
// =========================================================================
function applyFilters() {
  groups.Architecture.visible = document.getElementById('chk-arch').checked;
  groups.Structure.visible = document.getElementById('chk-str').checked;
  groups.Electrical.visible = document.getElementById('chk-elc').checked;
  groups.HVAC.visible = document.getElementById('chk-hvac').checked;
  groups.FireProtection.visible = document.getElementById('chk-fire').checked;
  groups.Rebar.visible = document.getElementById('chk-reb').checked;
  groups.IoTSensor.visible = document.getElementById('chk-iot').checked;
  groups.ConstructionSite.visible = document.getElementById('chk-csite').checked;
  groups.SiteContext.visible = document.getElementById('chk-site').checked;

  const xray = document.getElementById('chk-xray').checked;
  const pct = Number(document.getElementById('slice-slider').value) / 100.0;
  const cutZ = DATA.bounds.minZ + pct * (DATA.bounds.maxZ - DATA.bounds.minZ + 3.0);
  document.getElementById('slice-label').textContent = pct >= 0.99 ? '全楼显示' : `剖切 ${cutZ.toFixed(1)} m`;

  for (const m of allMeshes) {
    const u = m.userData;
    if (u.d === 'Clashes') continue;
    let vis = (u.ztop <= cutZ + 0.5) && (u.sw <= currentWeek);
    if (xray && (u.cat === 'curtain_glass_tower' || u.cat === 'curtain_glass_podium' || u.cat === 'curtain_mullion' || u.cat === 'arch_fin')) vis = false;
    m.visible = vis;
  }
  const sc = DATA.schedule4D;
  if (sc && sc.crane_three) {
    const cr = sc.crane_three;
    craneGroup.visible = playing4D || (currentWeek >= cr.active_start_week && currentWeek <= cr.active_end_week);
  }
}
['chk-arch','chk-str','chk-elc','chk-hvac','chk-fire','chk-reb','chk-iot','chk-csite','chk-site','chk-xray','slice-slider'].forEach(id =>
  document.getElementById(id).addEventListener('input', applyFilters)
);

window.onWeekSlide = function(val) {
  currentWeek = Number(val);
  const maxW = (DATA.schedule4D && DATA.schedule4D.total_weeks) ? DATA.schedule4D.total_weeks : 65;
  document.getElementById('week-badge').textContent = currentWeek >= maxW ? `竣工 W${maxW}` : `施工 W${currentWeek}`;
  applyFilters();
  render5DCurve(currentWeek);
};

window.toggle4DPlay = function() {
  playing4D = !playing4D;
  const btn = document.getElementById('btn-4d');
  btn.classList.toggle('primary', playing4D);
  btn.textContent = playing4D ? '⏸ 暂停 4D' : '▶ 4D 施工';
  if (playing4D) {
    const maxW = (DATA.schedule4D && DATA.schedule4D.total_weeks) ? DATA.schedule4D.total_weeks : 65;
    if (currentWeek >= maxW) currentWeek = 1;
    switchRightTab('curve5d', document.querySelectorAll('.rtab-btn')[2]);
  }
  applyFilters();
};

window.setCameraPreset = function(name, btn) {
  document.querySelectorAll('#bottom-dock .btn').forEach(b => b.classList.remove('primary'));
  if (btn) btn.classList.add('primary');
  fpsMode = false;
  document.getElementById('fps-hint').style.display = 'none';
  const cx = DATA.bounds.w / 2, cz = -DATA.bounds.d / 2;
  if (name === 'overview') {
    target.set(cx, DATA.bounds.maxZ * 0.36, cz);
    sph = { r: Math.max(DATA.bounds.w, DATA.bounds.maxZ) * 1.48, theta: 0.72, phi: 1.08 };
    document.getElementById('chk-arch').checked = true; document.getElementById('chk-xray').checked = false; document.getElementById('slice-slider').value = 100;
  } else if (name === 'atrium') {
    target.set(cx, 7.0, cz); sph = { r: 24, theta: 1.15, phi: 1.35 };
    document.getElementById('chk-xray').checked = true; document.getElementById('slice-slider').value = 34;
  } else if (name === 'mep') {
    target.set(cx, 11.5, cz); sph = { r: 36, theta: 0.92, phi: 1.16 };
    document.getElementById('chk-arch').checked = false; document.getElementById('chk-str').checked = true;
    document.getElementById('chk-elc').checked = true; document.getElementById('chk-hvac').checked = true; document.getElementById('chk-fire').checked = true;
    document.getElementById('slice-slider').value = 46;
  } else if (name === 'basement') {
    target.set(cx - 5, -2.5, cz + 4); sph = { r: 34, theta: 0.88, phi: 1.06 };
    document.getElementById('slice-slider').value = 12;
  }
  applyFilters(); updateOrbitCamera();
};

window.focusRebarJoint = function(btn) {
  if (!DATA.rebarJoint) return;
  const [fx, fy, fz] = DATA.rebarJoint.focus_three;
  fpsMode = false;
  document.getElementById('chk-arch').checked = false;
  document.getElementById('chk-str').checked = false;
  document.getElementById('chk-reb').checked = true;
  document.getElementById('slice-slider').value = 100;
  applyFilters();
  target.set(fx, fy, fz); sph = { r: 5.2, theta: 0.72, phi: 1.18 };
  updateOrbitCamera();
  switchRightTab('detail', document.querySelectorAll('.rtab-btn')[3]);
  addAgentLog('结构平法Agent', '#fbbf24', `已切入 L1 核心节点透视（${DATA.rebarJoint.total_bars_3d} 根 HRB400E 钢筋，节点钢重 ${DATA.rebarJoint.total_joint_steel_kg} kg）。`);
};

window.toggleConstructionSite = function() {
  const chk = document.getElementById('chk-csite');
  chk.checked = !chk.checked;
  document.getElementById('btn-site-top').classList.toggle('primary', chk.checked);
  applyFilters();
  const cs = DATA.constructionSite;
  if (chk.checked && cs) {
    target.set(DATA.bounds.w / 2, 12, -DATA.bounds.d / 2);
    sph = { r: Math.max(DATA.bounds.w, DATA.bounds.d) * 2.25, theta: 0.78, phi: 0.65 };
    updateOrbitCamera();
    addAgentLog('施工总平Agent', '#facc15', `双塔吊主体覆盖率 ${cs.coverage_pct}%，高差 ${cs.crane_height_diff_m}m 满足 JGJ 196 群塔防碰规范。`);
  }
};

window.focusIoTSensor = function(sid) {
  const item = iotBeacons.find(b => b.sensor.id === sid);
  if (!item) return;
  const p = item.sensor.three_xyz;
  fpsMode = false;
  document.getElementById('chk-iot').checked = true;
  document.getElementById('chk-xray').checked = true;
  applyFilters();
  target.set(p[0], p[1], p[2]); sph = { r: 15, theta: 0.78, phi: 1.15 };
  updateOrbitCamera();
  switchRightTab('detail', document.querySelectorAll('.rtab-btn')[3]);
  document.getElementById('inspector').innerHTML = `
    <div style="color:${item.alarm ? '#f87171' : '#34d399'};font-weight:700">📡 ${item.sensor.name} (${item.sensor.id})</div>
    <div style="margin-top:3px">实时读数: <b>${item.curVal} ${item.sensor.unit}</b> | 阈值: <b>${item.sensor.limit_desc}</b></div>
    <div>协议: <b>${item.sensor.protocol || 'SIM'}</b> | 接入: <code>${item.sensor.endpoint || 'sim://local'}</code></div>
  `;
};

window.toggleIoTFault = function(forceState) {
  iotFaultActive = typeof forceState === 'boolean' ? forceState : !iotFaultActive;
  const faultIds = new Set(['IOT-ELC-01', 'IOT-FIRE-01', 'IOT-SHM-02']);
  for (const b of iotBeacons) {
    b.alarm = iotFaultActive && (faultIds.has(b.sensor.id) || b.sensor.source === 'MANUAL');
    b.curVal = b.alarm ? b.sensor.fault_val : b.sensor.normal_val;
    const colHex = b.alarm ? 0xef4444 : b.baseColor;
    b.mesh.material.color.setHex(colHex);
    b.mesh.material.emissive.setHex(colHex);
    b.mesh.material.emissiveIntensity = b.alarm ? 2.2 : 1.35;
    b.ring.material.color.setHex(b.alarm ? 0xf87171 : b.baseColor);
  }
  const btn = document.getElementById('btn-iot-fault');
  if (btn) {
    btn.textContent = iotFaultActive ? '✅ 一键恢复' : '🚨 模拟告警';
    btn.className = iotFaultActive ? 'btn sm ok' : 'btn sm danger';
  }
  renderIoTTab();
  renderSensorManageList();
  switchRightTab('iot', document.querySelectorAll('.rtab-btn')[1]);
  if (iotFaultActive) {
    addAgentLog('孪生告警Agent', '#f87171', '🚨 监测到红线告警（母排过热 92.4°C / 消防失压 0.068 MPa / 风振超限），已联动生成应急处置工单！');
    focusIoTSensor('IOT-ELC-01');
  } else {
    addAgentLog('孪生运维Agent', '#34d399', '✅ AI 应急联动执行完毕，全楼数字孪生测点恢复正常稳态。');
  }
};

window.openVideoTwin = function(idx) {
  const cs = DATA.constructionSite;
  if (!cs || !cs.cameras || !cs.cameras.length) return;
  const cam = cs.cameras[idx % cs.cameras.length];
  document.getElementById('video-twin-pop').style.display = 'block';
  document.getElementById('vt-title').textContent = `📹 ${cam.id} · ${cam.zone}`;
  document.getElementById('vt-meta').innerHTML = `<div><b>${cam.name}</b></div><div>AI任务：${cam.ai_task}</div><div style="color:#34d399">${cam.status}</div>`;
  document.getElementById('vt-svg').innerHTML = `
    <line x1="0" y1="70" x2="280" y2="70" stroke="#1e293b" stroke-width="1"/>
    <line x1="140" y1="0" x2="140" y2="140" stroke="#1e293b" stroke-width="1"/>
    <text x="8" y="14" fill="#ef4444" font-size="9" font-weight="700">● REC LIVE · VIDEO-TWIN AI</text>
    ${cam.detections.map(d => `<rect x="${d.box[0]}" y="${d.box[1]}" width="${d.box[2]}" height="${d.box[3]}" fill="${d.color}22" stroke="${d.color}" stroke-width="1.6" stroke-dasharray="4 2"/><text x="${d.box[0]}" y="${d.box[1]-4}" fill="${d.color}" font-size="9" font-weight="700">${d.label}</text>`).join('')}
  `;
  document.getElementById('vt-btns').innerHTML = cs.cameras.map((c, i) =>
    `<button class="btn sm ${i === idx ? 'primary' : ''}" style="flex:1" onclick="openVideoTwin(${i})">${c.id}</button>`
  ).join('');
  const p = cam.three_xyz;
  target.set(p[0], p[1], p[2]); sph = { r: 22, theta: 0.78, phi: 1.05 }; updateOrbitCamera();
};

window.runAssetSearch = function(q) {
  const box = document.getElementById('search-results');
  const kw = (q || '').trim().toLowerCase();
  if (!kw) { box.innerHTML = ''; return; }
  const hits = allMeshes.filter(m => {
    const u = m.userData;
    return ((u.n||'') + ' ' + (u.s||'') + ' ' + (u.c||'')).toLowerCase().includes(kw);
  }).slice(0, 8);
  box.innerHTML = hits.length ? hits.map((m, i) => {
    const u = m.userData;
    return `<div style="padding:4px 6px;border-bottom:1px solid var(--border);cursor:pointer;font-size:10.5px" onclick="flyToMeshId('${u.id}')">🎯 <b>${u.n}</b> <span style="color:var(--txt-sub)">[${u.s}]</span></div>`;
  }).join('') : '<div style="font-size:10.5px;color:var(--txt-dim)">无匹配构件</div>';
};

window.flyToMeshId = function(id) {
  const m = allMeshes.find(x => x.userData.id === id);
  if (!m) return;
  if (selectedMesh && prevMat) selectedMesh.material = prevMat;
  selectedMesh = m; prevMat = m.material; m.material = highlightMat;
  target.copy(m.position); sph = { r: 16, theta: 0.78, phi: 1.12 }; updateOrbitCamera();
  switchRightTab('detail', document.querySelectorAll('.rtab-btn')[3]);
  const u = m.userData;
  document.getElementById('inspector').innerHTML = `<div style="color:#38bdf8;font-weight:700">🎯 ${u.n} (${u.id})</div><div>IFC: <b>${u.c}</b> | 楼层: <b>${u.s}</b> | 材质: <b>${u.m}</b> | 体积: <b>${u.v} m³</b></div>`;
};

window.toggleAutoTour = function() { autoTour = !autoTour; document.getElementById('btn-tour').classList.toggle('primary', autoTour); };
window.toggleFpsMode = function() {
  fpsMode = !fpsMode; autoTour = false;
  document.getElementById('btn-fps').classList.toggle('primary', fpsMode);
  document.getElementById('fps-hint').style.display = fpsMode ? 'block' : 'none';
  if (fpsMode) { camera.position.set(DATA.bounds.w/2, 2.2, 12.0); yaw = Math.PI; pitch = 0.04; }
};

// =========================================================================
// 10. Live Multi-Agent API, DeepSeek Config & Chat Commands
// =========================================================================
function showLoading(msg) { document.getElementById('loading-text').textContent = msg; document.getElementById('loading-mask').style.display = 'flex'; }
function hideLoading() { document.getElementById('loading-mask').style.display = 'none'; }

function addAgentLog(agent, color, msg) {
  const box = document.getElementById('agent-log');
  if (!box) return;
  const div = document.createElement('div');
  div.className = 'log-item';
  div.style.borderLeftColor = color || '#38bdf8';
  div.innerHTML = `<div class="log-tag" style="color:${color || '#38bdf8'}"><span>${agent}</span><span style="color:var(--txt-dim);font-weight:400">${new Date().toTimeString().slice(0,8)}</span></div><div style="color:#e2e8f0;font-size:11px">${msg}</div>`;
  box.prepend(div);
}
window.clearAgentLog = function() { document.getElementById('agent-log').innerHTML = ''; };

async function postApi(url, bodyObj, msg) {
  if (!LIVE_MODE) {
    alert('当前为免安装离线单文件 HTML。传感器手动/AI布设与导出清单已在浏览器内就绪；如需实时改模重建 IFC4 与打包下载真实 ZIP，请双击「02_实时交互AI指挥舱/start_cockpit.bat」启动本地服务。');
    return null;
  }
  showLoading(msg);
  try {
    const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(bodyObj) });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '执行失败');
    return data;
  } catch (e) {
    alert('操作失败: ' + e.message);
    return null;
  } finally { hideLoading(); }
}

window.quickPrompt = function(txt) {
  document.getElementById('nl-input').value = txt;
  sendNLCommand();
};

window.sendNLCommand = async function() {
  const inp = document.getElementById('nl-input');
  const txt = inp.value.trim();
  if (!txt) return;
  addAgentLog('用户指令', '#38bdf8', txt);
  if (!LIVE_MODE) {
    inp.value = '';
    if (/传感器|风振|测温/.test(txt)) { document.getElementById('ai-sensor-prompt').value = txt; submitAISensors(); return; }
    if (/导出|打包/.test(txt)) { openDrawerTab('export'); switchExportWF('ai'); document.getElementById('ai-export-prompt').value = txt; runAIExport(); return; }
    addAgentLog('离线演示提示', '#fbbf24', '当前为单文件离线 HTML：已支持传感器双工作流与导出双工作流；如需 10 秒自然语言改模重算 IFC4 或接 DeepSeek，请双击 start_cockpit.bat 启动实时服务。');
    return;
  }
  const liveTelemetry = {
    current_week: currentWeek,
    iot_fault_active: iotFaultActive,
    iot_sensors: iotBeacons.map(b => ({ id: b.sensor.id, name: b.sensor.name, storey: b.sensor.storey, value: b.curVal, unit: b.sensor.unit, limit: b.sensor.limit_desc, status: b.alarm ? 'ALARM' : 'OK' }))
  };
  const res = await postApi('/api/nl_command', { prompt: txt, current_spec: DATA.spec, live_telemetry: liveTelemetry }, 'AI 多智能体解析指令并执行...');
  if (!res) return;
  inp.value = '';
  (res.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
  if (res.ui_action === 'clear_iot_fault') toggleIoTFault(false);
  else if (res.ui_action === 'simulate_iot_fault') toggleIoTFault(true);
  if (res.mode === 'add_sensors' && res.iotSensors) { DATA.iotSensors = res.iotSensors; rebuildIoTBeacons(); applyFilters(); return; }
  if (res.mode === 'export' && res.export_bundle) { openDrawerTab('export'); showExportResult(res.export_bundle); return; }
  if (res.mode !== 'qa' && res.scene) rebuildScene(res.scene, false);
};

// DeepSeek Config Modal
function updateLLMPill(st) {
  const pill = document.getElementById('mode-pill');
  const btn = document.getElementById('btn-llm-cfg');
  if (!LIVE_MODE) { pill.textContent = '● 离线双工作流就绪'; return; }
  if (st && st.enabled && st.has_key) {
    pill.textContent = `● ${st.model} 已接入`; pill.style.color = '#c4b5fd';
    btn.textContent = '🤖 DeepSeek在线'; btn.className = 'btn sm ok';
  } else {
    pill.textContent = '● 本地引擎在线(可接DeepSeek)'; pill.style.color = '#34d399';
    btn.textContent = '🤖 DeepSeek API'; btn.className = 'btn sm ai-btn';
  }
}
window.openLLMModal = async function() {
  if (!LIVE_MODE) { alert('当前是离线单文件 HTML。双击 start_cockpit.bat 启动本地服务后，即可填入 DeepSeek API Key 开启自由对话！'); return; }
  document.getElementById('llm-modal').style.display = 'flex';
  try {
    const st = await (await fetch('/api/llm_config')).json();
    document.getElementById('llm-url').value = st.base_url || 'https://api.deepseek.com/v1';
    document.getElementById('llm-model').value = st.model || 'deepseek-chat';
    document.getElementById('llm-key').value = st.api_key_masked || '';
    document.getElementById('llm-test-msg').textContent = st.enabled ? `✅ 当前已启用 ${st.model} (${st.api_key_masked})` : '未配置 Key，当前使用本地离线解析引擎。';
    updateLLMPill(st);
  } catch (e) {}
};
window.closeLLMModal = function() { document.getElementById('llm-modal').style.display = 'none'; };
window.testLLMConfig = async function() {
  const box = document.getElementById('llm-test-msg'); box.style.color = '#38bdf8'; box.textContent = '⏳ 测试 DeepSeek 接口连通性...';
  try {
    const d = await (await fetch('/api/llm_test', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ base_url: document.getElementById('llm-url').value.trim(), model: document.getElementById('llm-model').value.trim(), api_key: document.getElementById('llm-key').value.trim() }) })).json();
    box.style.color = d.ok ? '#34d399' : '#f87171'; box.textContent = (d.ok ? '✅ ' : '❌ ') + d.message;
  } catch (e) { box.style.color = '#f87171'; box.textContent = '❌ ' + e.message; }
};
window.saveLLMConfig = async function() {
  const st = await (await fetch('/api/llm_config', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider: 'deepseek', base_url: document.getElementById('llm-url').value.trim(), model: document.getElementById('llm-model').value.trim(), api_key: document.getElementById('llm-key').value.trim(), enabled: true }) })).json();
  updateLLMPill(st);
  const box = document.getElementById('llm-test-msg');
  box.style.color = st.enabled ? '#34d399' : '#fbbf24';
  box.textContent = st.enabled ? `✅ 已保存并启用 ${st.model}！` : '⚠️ 未检测到有效 Key，保持离线模式。';
};
window.clearLLMConfig = async function() {
  const st = await (await fetch('/api/llm_config', { method: 'DELETE' })).json();
  document.getElementById('llm-key').value = ''; updateLLMPill(st);
  document.getElementById('llm-test-msg').textContent = '已清除本地 Key，切回离线工程解析模式。';
};
if (LIVE_MODE) fetch('/api/llm_config').then(r => r.json()).then(updateLLMPill).catch(() => {});

window.triggerAutoHeal = async function() {
  const res = await postApi('/api/auto_heal', { current_spec: DATA.spec }, '结构自愈 Agent 正在调优截面与混凝土标号...');
  if (!res) return;
  (res.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
  rebuildScene(res.scene, true);
};
window.triggerClashMode = async function(enableClash) {
  const res = await postApi('/api/toggle_clash', { current_spec: DATA.spec, simulate_clash: enableClash }, enableClash ? '注入跨专业碰撞冲突...' : 'AI 自动三维翻弯避让...');
  if (!res) return;
  (res.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
  rebuildScene(res.scene, true); setCameraPreset('mep');
};
window.triggerPareto = async function() {
  const res = await postApi('/api/pareto', { current_spec: DATA.spec }, '多目标寻优 Agent 正在生成经济/均衡/低碳三套方案...');
  if (!res) return;
  DATA.pareto = res.schemes; renderRebarAndPareto();
  switchRightTab('detail', document.querySelectorAll('.rtab-btn')[3]);
};
window.applyParetoScheme = async function(idx) {
  if (!LIVE_MODE || !DATA.pareto[idx]) return;
  const chosen = DATA.pareto[idx];
  const res = await postApi('/api/build_spec', { spec: chosen.spec, pareto: DATA.pareto }, `切换至【${chosen.name}】...`);
  if (!res) return;
  rebuildScene(res.scene, false);
};
window.uploadDxfFile = async function(input) {
  if (!LIVE_MODE || !input.files[0]) return;
  showLoading(`解析 ${input.files[0].name} 并升维 3D IFC4...`);
  try {
    const fd = new FormData(); fd.append('file', input.files[0]);
    const res = await fetch('/api/upload_dxf', { method: 'POST', body: fd });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || '失败');
    (d.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
    rebuildScene(d.scene, false);
  } catch (e) { alert('DXF 升维失败: ' + e.message); } finally { hideLoading(); input.value = ''; }
};
window.triggerSampleDxf = async function() {
  const res = await postApi('/api/sample_dxf', {}, '解析示例 AutoCAD 平面图并一键升维 3D IFC4...');
  if (!res) return;
  (res.agent_trace || []).forEach(t => addAgentLog(t.agent, t.color, t.msg));
  rebuildScene(res.scene, false);
};

// =========================================================================
// 11. Mouse Orbit, Raycast Inspection & Manual 3D Pick-and-Place
// =========================================================================
const raycaster = new THREE.Raycaster();
const mouseNDC = new THREE.Vector2();
const dom = renderer.domElement;

dom.addEventListener('contextmenu', e => e.preventDefault());
dom.addEventListener('mousedown', e => {
  lastX = e.clientX; lastY = e.clientY; dragMoved = false;
  if (e.button === 0) dragging = true;
  if (e.button === 2) panning = true;
});
window.addEventListener('mouseup', () => { dragging = false; panning = false; });

window.addEventListener('mousemove', e => {
  const dx = e.clientX - lastX, dy = e.clientY - lastY;
  if (Math.abs(dx) + Math.abs(dy) > 3) dragMoved = true;
  lastX = e.clientX; lastY = e.clientY;

  if (pickModeActive && !dragging && !panning) {
    mouseNDC.x = (e.clientX / window.innerWidth) * 2 - 1;
    mouseNDC.y = -(e.clientY / window.innerHeight) * 2 + 1;
    raycaster.setFromCamera(mouseNDC, camera);
    const hits = raycaster.intersectObjects(pickableMeshes.filter(m => m.visible), false);
    if (hits.length) {
      const pt = hits[0].point;
      const u = hits[0].object.userData;
      placePickPreviewMarker(pt);
      document.getElementById('pick-hover-xyz').textContent = `${u.s || 'L1'} · (${pt.x.toFixed(1)}, ${(-pt.z).toFixed(1)}, ${pt.y.toFixed(1)}m)`;
    }
  }

  if (fpsMode && dragging) { yaw -= dx * 0.004; pitch = Math.max(-1.2, Math.min(1.2, pitch - dy * 0.004)); return; }
  if (dragging) {
    sph.theta -= dx * 0.006;
    sph.phi = Math.max(0.18, Math.min(Math.PI / 2 - 0.04, sph.phi - dy * 0.006));
    updateOrbitCamera();
  } else if (panning) {
    const panScale = sph.r * 0.0014;
    const right = new THREE.Vector3().setFromMatrixColumn(camera.matrix, 0);
    const up = new THREE.Vector3().setFromMatrixColumn(camera.matrix, 1);
    target.addScaledVector(right, -dx * panScale);
    target.addScaledVector(up, dy * panScale);
    updateOrbitCamera();
  }
});

dom.addEventListener('wheel', e => {
  sph.r = Math.max(4, Math.min(340, sph.r * (1 + Math.sign(e.deltaY) * 0.09)));
  updateOrbitCamera();
}, { passive: true });

dom.addEventListener('click', e => {
  if (dragMoved) return;
  mouseNDC.x = (e.clientX / window.innerWidth) * 2 - 1;
  mouseNDC.y = -(e.clientY / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(mouseNDC, camera);

  // Manual Sensor Pick-and-Place mode
  if (pickModeActive) {
    const hits = raycaster.intersectObjects(pickableMeshes.filter(m => m.visible), false);
    if (hits.length) {
      const pt = hits[0].point;
      const u = hits[0].object.userData;
      const bx = Number(pt.x.toFixed(2)), by = Number((-pt.z).toFixed(2)), bz = Number(pt.y.toFixed(2));
      document.getElementById('ms-x').value = bx;
      document.getElementById('ms-y').value = by;
      document.getElementById('ms-z').value = bz;
      document.getElementById('ms-storey').value = u.s || 'L1';
      const stype = document.getElementById('ms-type').value;
      const d = SENSOR_DEFAULTS[stype] || SENSOR_DEFAULTS.strain;
      document.getElementById('ms-name').value = `手动·${u.s || 'L1'}${d.label}`;
      document.getElementById('ms-host-info').innerHTML = `<span style="color:#34d399">✅ 已拾取宿主构件：<b>${u.n}</b> (${u.s}) @ (${bx}, ${by}, ${bz}m)</span>`;
      placePickPreviewMarker(pt);
      setPickMode(false);
      openDrawerTab('sensor');
      switchSensorWF('manual');
    }
    return;
  }

  // Normal Element Inspector Click
  const hits = raycaster.intersectObjects(allMeshes.filter(m => m.visible && m.userData.d !== 'SiteContext'), false);
  if (hits.length) {
    const m = hits[0].object;
    if (selectedMesh && prevMat) selectedMesh.material = prevMat;
    selectedMesh = m; prevMat = m.material; m.material = highlightMat;
    const u = m.userData;
    switchRightTab('detail', document.querySelectorAll('.rtab-btn')[3]);
    document.getElementById('inspector').innerHTML = `
      <div style="color:#38bdf8;font-weight:700">${u.n} (${u.id})</div>
      <div style="margin-top:3px">IFC类别: <b>${u.c}</b> | 专业: <b>${u.d}</b> | 楼层: <b>${u.s}</b></div>
      <div>材质: <b>${u.m}</b> | 体积: <b>${u.v} m³</b> | 进度: <b>W${u.sw}~W${u.ew}</b></div>
    `;
  }
});

window.addEventListener('keydown', e => {
  keys[e.code] = true;
  if (e.code === 'Escape' && pickModeActive) setPickMode(false);
});
window.addEventListener('keyup', e => { keys[e.code] = false; });
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// =========================================================================
// 12. Real-Time Telemetry Ticker & Main Animation Loop
// =========================================================================
setInterval(() => {
  for (const b of iotBeacons) {
    const base = b.alarm ? b.sensor.fault_val : b.sensor.normal_val;
    const j = (b.sensor.jitter || 0.5) * (Math.random() - 0.5) * 2.0;
    const v = Number((base + j).toFixed(b.sensor.unit === 'MPa' || b.sensor.unit === 'm/s²' ? 3 : 1));
    b.curVal = v;
    b.history.push(v);
    if (b.history.length > 24) b.history.shift();
    const el = document.getElementById('iot-val-' + b.sensor.id);
    if (el) el.textContent = `${v} ${b.sensor.unit}`;
  }
}, 2400);

// Initial Boot
renderExportChecklist();
rebuildScene(DATA, false);
addAgentLog('系统就绪', '#38bdf8', 'AI-BIM Studio V4 Pro 已启动：支持「手动 3D 点选布设 + AI 自动规划」传感器双工作流，以及「手动勾选 + AI 智能匹配」跨格式导出双工作流。');

function animate(ts) {
  requestAnimationFrame(animate);
  const pulse = 1.0 + 0.25 * Math.sin(ts * 0.006);
  for (const cm of clashMeshes) cm.scale.setScalar(pulse);
  for (const b of iotBeacons) {
    b.mesh.rotation.y = ts * 0.0018;
    const sp = b.alarm ? (1.0 + 0.4 * Math.abs(Math.sin(ts * 0.008))) : (1.0 + 0.14 * Math.sin(ts * 0.003));
    b.ring.scale.setScalar(sp);
  }
  if (craneJibMesh && craneGroup.visible) craneJibMesh.rotation.y = Math.sin(ts * 0.00045) * 1.1;
  if (autoTour && !fpsMode && !dragging) { sph.theta += 0.0032; updateOrbitCamera(); }

  if (playing4D && ts - last4DTick > 165) {
    last4DTick = ts;
    const maxW = (DATA.schedule4D && DATA.schedule4D.total_weeks) ? DATA.schedule4D.total_weeks : 65;
    currentWeek += 1;
    if (currentWeek > maxW) {
      currentWeek = maxW; playing4D = false;
      document.getElementById('btn-4d').classList.remove('primary');
      document.getElementById('btn-4d').textContent = '▶ 4D 施工';
    }
    document.getElementById('week-slider').value = currentWeek;
    onWeekSlide(currentWeek);
  }

  if (fpsMode) {
    const speed = 0.42;
    const fwd = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
    const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    if (keys['KeyW']) camera.position.addScaledVector(fwd, speed);
    if (keys['KeyS']) camera.position.addScaledVector(fwd, -speed);
    if (keys['KeyA']) camera.position.addScaledVector(right, speed);
    if (keys['KeyD']) camera.position.addScaledVector(right, -speed);
    if (keys['KeyE']) camera.position.y += speed * 0.6;
    if (keys['KeyQ']) camera.position.y -= speed * 0.6;
    camera.lookAt(camera.position.x + Math.sin(yaw)*Math.cos(pitch), camera.position.y + Math.sin(pitch), camera.position.z + Math.cos(yaw)*Math.cos(pitch));
  }
  renderer.render(scene, camera);
}
requestAnimationFrame(animate);
</script>
</body>
</html>
"""


def render_cockpit_html(
    initial_payload: dict[str, Any],
    local_three_js_path: Path | None = None,
    live_mode: bool = False,
) -> str:
    """Render the complete V4 Pro Studio Workbench Digital Twin HTML string."""
    if live_mode:
        three_tag = '<script src="/assets/three.min.js"></script>'
    elif local_three_js_path and local_three_js_path.exists():
        three_tag = f"<script>\n{local_three_js_path.read_text(encoding='utf-8')}\n</script>"
    else:
        three_tag = '<script src="https://cdn.jsdelivr.net/npm/three@0.158.0/build/three.min.js"></script>'

    live_flag = "true" if live_mode else "false"
    payload_json = json.dumps(initial_payload, ensure_ascii=False)

    return (
        HTML_TEMPLATE.replace("__THREE_TAG__", three_tag)
        .replace("__LIVE_FLAG__", live_flag)
        .replace("__PAYLOAD_JSON__", payload_json)
    )


def build_walkthrough_html(
    scene_payload: dict[str, Any],
    output_html_path: str | Path,
    local_three_js_path: Path | None = None,
) -> Path:
    """Export standalone offline-capable V4 Pro Studio 3D walkthrough HTML."""
    out = Path(output_html_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    html = render_cockpit_html(scene_payload, local_three_js_path=local_three_js_path, live_mode=False)
    out.write_text(html, encoding="utf-8")
    return out
