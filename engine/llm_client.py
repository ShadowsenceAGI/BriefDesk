"""Unified OpenAI-compatible / DeepSeek LLM client for semantic triage, denoising & factual synthesis.

Configuration priority:
1. Environment variables: DEEPSEEK_API_KEY / AI_REPORT_LLM_API_KEY / OPENAI_API_KEY
2. Local .env file at project root (auto-loaded, zero external dependencies)
3. Runtime config saved in SQLite connector_configs (id='llm_engine')
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent

# Deterministic logistics / travel / personal-life calendar noise detector
TRAVEL_LOGISTICS_RE = re.compile(
    r"(?:火车票|高铁|动车|[GDZTK]\d{1,4}\b|机票|航班|飞往|值机|登机|航旅纵横|12306|携程|飞猪|"
    r"酒店|入住|退房|接送机|打车|滴滴|专车|行程单|出差申请|报销|请假|年假|调休|病假|体检|生日|快递|外卖|午餐|晚餐)",
    re.IGNORECASE,
)

# In-memory cache for LLM synthesis results (keyed by content hash) to avoid redundant API calls
_LLM_CACHE: Dict[str, Any] = {}


def _load_dotenv() -> Dict[str, str]:
    env_map: Dict[str, str] = {}
    env_file = ROOT_DIR / ".env"
    if not env_file.exists():
        return env_map
    try:
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k:
                env_map[k] = v
    except Exception:
        pass
    return env_map


def get_llm_config() -> Dict[str, str]:
    """Resolve active LLM provider config from env + .env (auto-supporting DeepSeek & OpenAI-compatible)."""
    dotenv = _load_dotenv()

    def _get(key: str) -> str:
        return (os.environ.get(key) or dotenv.get(key) or "").strip()

    brief_key = _get("BRIEF_DESK_LLM_API_KEY") or _get("LLM_API_KEY")
    deepseek_key = _get("DEEPSEEK_API_KEY")
    custom_key = _get("AI_REPORT_LLM_API_KEY")
    openai_key = _get("OPENAI_API_KEY")

    if brief_key:
        base_url = _get("BRIEF_DESK_LLM_BASE_URL") or _get("LLM_BASE_URL") or (
            "https://api.deepseek.com/v1" if "deepseek" in (_get("BRIEF_DESK_LLM_MODEL") or _get("LLM_MODEL")).lower() else "https://api.openai.com/v1"
        )
        model = _get("BRIEF_DESK_LLM_MODEL") or _get("LLM_MODEL") or ("deepseek-chat" if "deepseek" in base_url.lower() else "gpt-4o-mini")
        provider = _get("BRIEF_DESK_LLM_PROVIDER") or _get("LLM_PROVIDER") or ("deepseek" if "deepseek" in base_url.lower() or "deepseek" in model.lower() else "openai_compatible")
        return {"api_key": brief_key, "base_url": base_url.rstrip("/"), "model": model, "provider": provider}

    if custom_key:
        base_url = _get("AI_REPORT_LLM_BASE_URL") or (
            "https://api.deepseek.com/v1" if "deepseek" in _get("AI_REPORT_LLM_MODEL").lower() else "https://api.openai.com/v1"
        )
        model = _get("AI_REPORT_LLM_MODEL") or ("deepseek-chat" if "deepseek" in base_url.lower() else "gpt-4o-mini")
        provider = "deepseek" if "deepseek" in base_url.lower() or "deepseek" in model.lower() else "openai_compatible"
        return {"api_key": custom_key, "base_url": base_url.rstrip("/"), "model": model, "provider": provider}

    if deepseek_key:
        base_url = _get("DEEPSEEK_BASE_URL") or "https://api.deepseek.com/v1"
        model = _get("DEEPSEEK_MODEL") or "deepseek-chat"
        return {"api_key": deepseek_key, "base_url": base_url.rstrip("/"), "model": model, "provider": "deepseek"}

    if openai_key:
        base_url = _get("OPENAI_BASE_URL") or "https://api.openai.com/v1"
        model = _get("OPENAI_MODEL") or "gpt-4o-mini"
        return {"api_key": openai_key, "base_url": base_url.rstrip("/"), "model": model, "provider": "openai_compatible"}

    return {"api_key": "", "base_url": "", "model": "", "provider": "none"}


def get_llm_status() -> Dict[str, Any]:
    cfg = get_llm_config()
    enabled = bool(cfg["api_key"])
    return {
        "enabled": enabled,
        "provider": cfg["provider"],
        "model": cfg["model"],
        "base_url": cfg["base_url"],
        "detail": (
            f"大模型已启用（{cfg['provider']} / {cfg['model']}）"
            if enabled
            else "未检测到 DEEPSEEK_API_KEY 或 AI_REPORT_LLM_API_KEY（当前为纯规则模式）"
        ),
    }


def is_travel_or_logistics_noise(text: str) -> bool:
    """Deterministic check for travel tickets / hotel / personal logistics that are NOT standalone work tasks."""
    return bool(TRAVEL_LOGISTICS_RE.search(text or ""))


def call_llm_json(
    system_prompt: str,
    user_prompt: str,
    *,
    timeout: int = 20,
    temperature: float = 0.1,
) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    """Call OpenAI-compatible / DeepSeek chat completions expecting strict JSON output."""
    cfg = get_llm_config()
    if not cfg["api_key"]:
        return False, None, "LLM API Key 未配置"

    cache_key = hashlib.sha256(f"{cfg['model']}|{system_prompt}|{user_prompt}".encode("utf-8")).hexdigest()[:24]
    if cache_key in _LLM_CACHE:
        return True, _LLM_CACHE[cache_key], ""

    payload = json.dumps(
        {
            "model": cfg["model"],
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        },
        ensure_ascii=False,
    ).encode("utf-8")

    req = urllib.request.Request(
        f"{cfg['base_url']}/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
            content = raw["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            if isinstance(parsed, dict):
                _LLM_CACHE[cache_key] = parsed
                return True, parsed, ""
            return False, None, "LLM 返回非 JSON 对象"
    except Exception as exc:
        return False, None, str(exc)[:180]


def llm_triage_batch(
    items: List[Dict[str, Any]],
    known_projects: List[str],
) -> Optional[List[Dict[str, Any]]]:
    """Use DeepSeek/LLM to semantically triage raw records (calendar/chat/docs):
    - Drops or merges logistics/travel items (train tickets, flights, hotels) instead of creating fake project cards!
    - Attributes ambiguous records to the right canonical project.
    - Classifies event_type (deliverable | fact | meeting | risk | next_step) and produces crisp factual text.
    """
    if not items or not get_llm_config()["api_key"]:
        return None

    system_prompt = (
        "你是企业级工作汇报数据清洗与语义归类专家。你必须严格区分「真正的工作项目/任务」与「过程性后勤参数」。\n"
        "核心规则：\n"
        "1. 火车票、高铁、航班、机票、酒店入住、打车、行程单、个人休假/提醒等，绝不是独立的工作项目或会议！\n"
        "   - 如果能明确推断该差旅服务于已知项目列表中的某个项目（例如赴某地出差服务于某个已知项目），设 action='merge_as_context'、target_project=该项目名、event_type='fact'，summary 写为「赴XX出差支持项目推进」而非「参会：火车票...」。\n"
        "   - 如果无法确定对应项目或纯属个人行程/行政噪音，设 action='drop'。\n"
        "2. 真正的工作会议、方案交付、需求评审、开发进展、风险卡点、下步计划，设 action='keep'，归类到最匹配的 target_project，并提炼一句客观、无修辞、无日期前缀的事实摘要（summary，<=80字）。\n"
        "3. 输出严格 JSON：{\"results\": [{\"idx\": int, \"action\": \"keep\"|\"merge_as_context\"|\"drop\", \"target_project\": str, \"event_type\": \"deliverable\"|\"fact\"|\"meeting\"|\"risk\"|\"next_step\", \"summary\": str, \"reason\": str}]}。"
    )
    compact_items = [
        {
            "idx": i,
            "kind": it.get("kind", ""),
            "title": str(it.get("title", ""))[:100],
            "body": str(it.get("body", ""))[:220],
            "occurred_at": str(it.get("occurred_at", ""))[:16],
        }
        for i, it in enumerate(items[:25])
    ]
    user_prompt = json.dumps(
        {"known_projects": known_projects[:20], "items": compact_items},
        ensure_ascii=False,
    )
    ok, data, _ = call_llm_json(system_prompt, user_prompt, timeout=22)
    if not ok or not isinstance(data, dict):
        return None
    res = data.get("results")
    return res if isinstance(res, list) else None


def llm_synthesize_card(
    entity_name: str,
    raw_items: List[str],
    report_type: str = "weekly",
) -> Optional[Dict[str, Any]]:
    """Use DeepSeek/LLM to distill raw events for one entity into crisp, factual executive summary."""
    if not raw_items or not get_llm_config()["api_key"]:
        return None

    system_prompt = (
        "你是资深售前/项目汇报助手。请根据给定的原始工作事实，为指定项目提炼简洁、客观的汇报正文。\n"
        "严格要求：\n"
        "1. 只陈述事实与产出，严禁使用「非常/显著/卓越/高质量/赋能/抓手/圆满完成」等空话修辞。\n"
        "2. 正文不要出现日期流水（如 12-08、周三）。\n"
        "3. 过滤任何差旅票务、寒暄或与交付无关的过程琐事。\n"
        "4. 输出严格 JSON：{\"summary\": \"一句话核心现状(<=65字)\", \"facts\": \"2-3条关键事实与交付(用分号分隔,<=140字)\"}。"
    )
    user_prompt = json.dumps(
        {"report_type": report_type, "entity_name": entity_name, "events": raw_items[:15]},
        ensure_ascii=False,
    )
    ok, data, _ = call_llm_json(system_prompt, user_prompt, timeout=18)
    if not ok or not isinstance(data, dict):
        return None
    if data.get("summary") or data.get("facts"):
        return data
    return None
