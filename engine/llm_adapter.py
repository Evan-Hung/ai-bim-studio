"""DeepSeek / OpenAI-Compatible LLM Adapter for AI-BIM Digital Twin Cockpit.

Features:
  - Zero extra dependencies (uses standard library urllib.request)
  - Defaults to DeepSeek API (https://api.deepseek.com/v1, model: deepseek-chat / deepseek-reasoner)
  - Also compatible with Qwen, SiliconFlow, Volcano Engine, Ollama, or Enterprise Internal LLMs
  - Stores user API key strictly in local-only `.llm_config.local.json` (excluded from external ZIP packages)
  - Translates arbitrary Chinese engineering natural language into validated BuildingSpec patches + expert advice
  - Graceful fallback to offline parser on network failure or missing key
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

STUDIO_ROOT = Path(__file__).resolve().parent.parent
LOCAL_CONFIG_PATH = STUDIO_ROOT / ".llm_config.local.json"

DEFAULT_LLM_CONFIG = {
    "provider": "deepseek",
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
    "api_key": "",
    "enabled": False,
}

SYSTEM_PROMPT = """你是「AI-BIM 智造数字孪生平台」的总建筑师与结构/机电总控智能体。
你会收到：
1. 当前建筑的 BuildingSpec JSON（商业广场及甲级办公楼参数）；
2. 用户的中文自然语言指令（可能是修改建筑/结构/机电参数，也可能是工程咨询问答）。

你必须严格输出一个合法的 JSON 对象（不要输出 Markdown 代码块包裹以外的任何多余文字），格式如下：
{
  "mode": "modify" 或 "qa" 或 "add_sensors" 或 "export",
  "spec_patch": { ...只包含需要修改的嵌套字段，若不改模型则为 {} ... },
  "auto_heal": true 或 false,
  "ui_action": "none" 或 "clear_iot_fault" 或 "simulate_iot_fault",
  "add_sensors": [
    {"sensor_type": "strain|wind_vib|settlement|crack|thermal|fire_pressure|co2_env|energy_meter", "name": "测点名称", "storey": "如L5/RF/B1/L1", "protocol": "MQTT|HTTP_REST|MODBUS_TCP|SIMULATION", "endpoint": "接入地址"}
  ],
  "export_formats": ["ifc", "revit_py", "gb50500_csv", "gb50500_xml", "excel", "etabs_e2k", "abaqus_inp", "pkpm_json", "autocad_dxf", "navisworks_xml", "bcf", "lumion_dae", "gis_geojson", "glb", "audit", "bid_md"],
  "agent_name": "DeepSeek总建筑师Agent",
  "reply": "用简洁专业的中国工程规范口吻说明你的修改决策、传感器布设方案、导出清单或实时监测诊断结果（80~220字，必须严格引用提供的实测数值，禁止编造数据）"
}

可修改的 BuildingSpec 字段白名单与范围：
- grid.bay_x (6.0~12.0), grid.bay_y (6.0~12.0), grid.podium_bays_x (4~14), grid.podium_bays_y (4~12), grid.tower_bays_x (3~10), grid.tower_bays_y (3~8)
- levels.basement_floors (0~5), levels.basement_height (3.2~5.5), levels.podium_floors (1~6), levels.podium_height (4.2~6.6), levels.tower_floors (2~36), levels.tower_height (3.4~5.0)
- architecture.has_atrium (bool), architecture.enable_architectural_fins (bool), architecture.enable_site_context (bool)
- structure.column_size_basement (0.5~1.6), structure.column_size_podium (0.5~1.5), structure.column_size_tower_low (0.45~1.4), structure.primary_beam_depth (0.45~1.2), structure.concrete_grade_column_low ("C35"|"C40"|"C45"|"C50")
- electrical.enable_hvac_fire (bool), electrical.auto_avoid_beam_clash (bool), electrical.simulate_clash_demo (bool), electrical.strong_weak_spacing (0.15~1.2)

重要规则：
- 若用户要求添加/布设/接入传感器（如“在屋顶和L5加风振和温度传感器”），设 "mode": "add_sensors"，并在 "add_sensors" 数组中列出要添加的测点，默认不改楼体（spec_patch={}）。
- 若用户要求导出/打包特定软件或部门所需文件（如“导出给造价部算量和施工队4D交底”），设 "mode": "export"，并在 "export_formats" 数组中选择对应格式键。
- 若用户询问当前大楼状态、规范是否合规、造价/碳排、碰撞情况、塔吊覆盖率、或当前传感器实时读数/告警情况，请设 "mode": "qa"，并严格基于传入的「当前建筑实测摘要」中的真实数值作答，禁止编造未出现的数值。
- 若用户要求“处置告警/恢复传感器正常”，可设 "mode": "qa", "ui_action": "clear_iot_fault"；若要求“模拟传感器故障/报警”，可设 "ui_action": "simulate_iot_fault"。
- 若用户要求“合规/自愈/修超限/省心调整”，请设置 "auto_heal": true。
- 若用户要求“演示碰撞/看撞梁”，设置 electrical.simulate_clash_demo=true, electrical.auto_avoid_beam_clash=false。
- 若用户要求“自动翻弯/消碰”，设置 electrical.simulate_clash_demo=false, electrical.auto_avoid_beam_clash=true。
- 严禁编造不在上述字段中的未知键。
"""


def load_llm_config() -> dict[str, Any]:
    cfg = dict(DEFAULT_LLM_CONFIG)
    if LOCAL_CONFIG_PATH.exists():
        try:
            saved = json.loads(LOCAL_CONFIG_PATH.read_text(encoding="utf-8"))
            cfg.update(saved)
        except Exception:
            pass
    # Also support DEEPSEEK_API_KEY env var if user set it in Windows
    if not cfg.get("api_key") and os.environ.get("DEEPSEEK_API_KEY"):
        cfg["api_key"] = os.environ["DEEPSEEK_API_KEY"].strip()
        cfg["enabled"] = True
    return cfg


def save_llm_config(data: dict[str, Any]) -> dict[str, Any]:
    cur = load_llm_config()
    for k in ("provider", "base_url", "model", "enabled"):
        if k in data and data[k] is not None:
            cur[k] = data[k]
    if "api_key" in data and data["api_key"] is not None:
        raw_key = str(data["api_key"]).strip()
        # Keep old key if frontend sent masked placeholder "***"
        if raw_key and not raw_key.startswith("sk-****"):
            cur["api_key"] = raw_key
        elif raw_key == "":
            cur["api_key"] = ""
            cur["enabled"] = False
    if cur["api_key"] and "enabled" not in data:
        cur["enabled"] = True
    LOCAL_CONFIG_PATH.write_text(json.dumps(cur, ensure_ascii=False, indent=2), encoding="utf-8")
    return public_llm_status(cur)


def clear_llm_config() -> dict[str, Any]:
    if LOCAL_CONFIG_PATH.exists():
        LOCAL_CONFIG_PATH.unlink()
    return public_llm_status(dict(DEFAULT_LLM_CONFIG))


def public_llm_status(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    c = cfg if cfg is not None else load_llm_config()
    key = c.get("api_key", "")
    masked = (f"sk-****{key[-4:]}" if len(key) >= 8 else ("****" if key else ""))
    return {
        "provider": c.get("provider", "deepseek"),
        "base_url": c.get("base_url", "https://api.deepseek.com/v1"),
        "model": c.get("model", "deepseek-chat"),
        "has_key": bool(key),
        "api_key_masked": masked,
        "enabled": bool(c.get("enabled") and key),
    }


def _call_chat_completions(
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict[str, str]],
    timeout: int = 30,
    json_mode: bool = False,
) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
    }
    if json_mode and "reasoner" not in model.lower():
        body["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "AI-BIM-Studio/3.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        res_json = json.loads(resp.read().decode("utf-8"))
    return res_json["choices"][0]["message"]["content"]


def test_llm_connection(base_url: str, api_key: str, model: str) -> dict[str, Any]:
    if not api_key or api_key.startswith("sk-****"):
        saved = load_llm_config()
        api_key = saved.get("api_key", "")
    if not api_key:
        return {"ok": False, "message": "请先填写有效的 DeepSeek API Key。"}
    try:
        txt = _call_chat_completions(
            base_url=base_url,
            api_key=api_key,
            model=model,
            messages=[{"role": "user", "content": "请只回复两个字：连通"}],
            timeout=15,
            json_mode=False,
        )
        return {"ok": True, "message": f"连接成功！模型 {model} 返回：{txt.strip()[:40]}"}
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="ignore")[:180]
        except Exception:
            pass
        return {"ok": False, "message": f"HTTP {e.code} 错误（请检查 Key 或余额）：{detail}"}
    except Exception as e:
        return {"ok": False, "message": f"网络或接口连接失败：{e}"}


def parse_json_from_llm(text: str) -> dict[str, Any]:
    s = text.strip()
    if "```" in s:
        parts = s.split("```")
        for part in parts:
            cand = part.strip()
            if cand.startswith("json"):
                cand = cand[4:].strip()
            if cand.startswith("{") and cand.endswith("}"):
                return json.loads(cand)
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(s[start : end + 1])
    raise ValueError("LLM 未返回合法 JSON 结构")


def invoke_deepseek_for_bim(
    prompt: str,
    current_spec_dict: dict[str, Any],
    summary_context: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Invoke configured DeepSeek/OpenAI-compatible LLM. Returns parsed action dict or None if disabled/unavailable."""
    cfg = load_llm_config()
    if not (cfg.get("enabled") and cfg.get("api_key")):
        return None

    user_msg = (
        f"当前 BuildingSpec JSON：\n{json.dumps(current_spec_dict, ensure_ascii=False)}\n\n"
        + (f"当前建筑实测摘要：{json.dumps(summary_context, ensure_ascii=False)}\n\n" if summary_context else "")
        + f"用户指令：{prompt}"
    )
    raw = _call_chat_completions(
        base_url=cfg["base_url"],
        api_key=cfg["api_key"],
        model=cfg["model"],
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        timeout=35,
        json_mode=True,
    )
    return parse_json_from_llm(raw)
