"""Zero-dependency OpenAI-compatible LLM client & config manager for Brief Desk."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"

DEFAULT_PROVIDER = "deepseek"
DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-chat"


def _parse_env_file(path: Path = ENV_PATH) -> Dict[str, str]:
    data: Dict[str, str] = {}
    if not path.exists():
        return data
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k:
                data[k] = v
    except Exception:
        pass
    return data


def _mask_key(key: str) -> str:
    k = (key or "").strip()
    if not k:
        return ""
    if len(k) <= 10:
        return k[:2] + "****"
    return f"{k[:6]}...{k[-4:]}"


def get_llm_runtime() -> Dict[str, Any]:
    """Return full runtime config (internal use only; contains raw api_key)."""
    file_env = _parse_env_file()

    def _pick(*names: str, default: str = "") -> str:
        for n in names:
            if file_env.get(n):
                return file_env[n].strip()
            if os.environ.get(n):
                return os.environ[n].strip()
        return default

    api_key = _pick("BRIEF_DESK_LLM_API_KEY", "LLM_API_KEY", "AI_REPORT_LLM_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY")
    provider = _pick("BRIEF_DESK_LLM_PROVIDER", "LLM_PROVIDER", default=DEFAULT_PROVIDER)
    base_url = _pick("BRIEF_DESK_LLM_BASE_URL", "LLM_BASE_URL", "AI_REPORT_LLM_BASE_URL", "DEEPSEEK_BASE_URL", "OPENAI_BASE_URL", default=DEFAULT_BASE_URL).rstrip("/")
    model = _pick("BRIEF_DESK_LLM_MODEL", "LLM_MODEL", "AI_REPORT_LLM_MODEL", "DEEPSEEK_MODEL", "OPENAI_MODEL", default=DEFAULT_MODEL)

    return {
        "configured": bool(api_key),
        "provider": provider or DEFAULT_PROVIDER,
        "api_key": api_key,
        "api_key_masked": _mask_key(api_key),
        "base_url": base_url or DEFAULT_BASE_URL,
        "model": model or DEFAULT_MODEL,
        "source": ".env" if file_env.get("BRIEF_DESK_LLM_API_KEY") or file_env.get("LLM_API_KEY") else ("env" if api_key else "unconfigured"),
    }


def get_llm_public_config() -> Dict[str, Any]:
    """Return safe config for Web UI (never exposes raw API key)."""
    rt = get_llm_runtime()
    return {
        "configured": rt["configured"],
        "provider": rt["provider"],
        "base_url": rt["base_url"],
        "model": rt["model"],
        "api_key_masked": rt["api_key_masked"],
        "source": rt["source"],
    }


def save_llm_config(
    *,
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist LLM configuration to local .env (git-ignored)."""
    cur = get_llm_runtime()
    new_provider = (provider or cur["provider"] or DEFAULT_PROVIDER).strip()
    new_base = (base_url or cur["base_url"] or DEFAULT_BASE_URL).strip().rstrip("/")
    new_model = (model or cur["model"] or DEFAULT_MODEL).strip()

    raw_key = (api_key or "").strip()
    # Keep existing key if user didn't change it or submitted masked value
    if not raw_key or "..." in raw_key or "****" in raw_key:
        new_key = cur["api_key"]
    else:
        new_key = raw_key

    # Preserve unrelated keys in .env
    existing_lines: List[str] = []
    managed_keys = {
        "BRIEF_DESK_LLM_PROVIDER",
        "BRIEF_DESK_LLM_API_KEY",
        "BRIEF_DESK_LLM_BASE_URL",
        "BRIEF_DESK_LLM_MODEL",
    }
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                k = stripped.split("=", 1)[0].strip()
                if k in managed_keys:
                    continue
            if stripped != "# Brief Desk LLM Configuration (local only, ignored by git)":
                existing_lines.append(line)

    out_lines = [
        "# Brief Desk LLM Configuration (local only, ignored by git)",
        f"BRIEF_DESK_LLM_PROVIDER={new_provider}",
        f"BRIEF_DESK_LLM_API_KEY={new_key}",
        f"BRIEF_DESK_LLM_BASE_URL={new_base}",
        f"BRIEF_DESK_LLM_MODEL={new_model}",
    ]
    if existing_lines:
        out_lines.append("")
        out_lines.extend(existing_lines)

    ENV_PATH.write_text("\n".join(out_lines).strip() + "\n", encoding="utf-8")
    return get_llm_public_config()


def chat_completion(
    messages: List[Dict[str, str]],
    *,
    temperature: float = 0.2,
    max_tokens: int = 800,
    timeout: int = 20,
) -> Dict[str, Any]:
    """Call OpenAI-compatible /chat/completions endpoint."""
    rt = get_llm_runtime()
    if not rt["configured"]:
        return {"ok": False, "error": "尚未配置大模型 API Key，当前仅使用纯 Python 规则处理。"}

    url = rt["base_url"].rstrip("/") + "/chat/completions"
    payload = {
        "model": rt["model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {rt['api_key']}",
        },
        method="POST",
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        latency_ms = int((time.time() - t0) * 1000)
        content = (
            body.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        return {
            "ok": True,
            "content": content,
            "model": body.get("model", rt["model"]),
            "latency_ms": latency_ms,
            "usage": body.get("usage", {}),
        }
    except urllib.error.HTTPError as exc:
        err_body = ""
        try:
            err_body = exc.read().decode("utf-8", errors="ignore")[:240]
        except Exception:
            pass
        return {"ok": False, "error": f"HTTP {exc.code}: {err_body or exc.reason}"}
    except Exception as exc:
        return {"ok": False, "error": f"调用大模型失败：{exc}"}


def test_llm_connection() -> Dict[str, Any]:
    """Test LLM connectivity with a minimal prompt."""
    rt = get_llm_runtime()
    if not rt["configured"]:
        return {
            "ok": False,
            "configured": False,
            "detail": "未配置 API Key，请先在初始化配置中填入大模型密钥（如 DeepSeek）。",
        }
    res = chat_completion(
        [{"role": "user", "content": "请只回复 OK"}],
        temperature=0.0,
        max_tokens=8,
        timeout=15,
    )
    if res["ok"]:
        return {
            "ok": True,
            "configured": True,
            "model": res["model"],
            "latency_ms": res["latency_ms"],
            "detail": f"连接成功（{res['model']}，耗时 {res['latency_ms']}ms）",
        }
    return {
        "ok": False,
        "configured": True,
        "detail": res.get("error", "连接失败"),
    }


def answer_question_with_llm(question: str, context_lines: List[str]) -> Dict[str, Any]:
    """Use LLM to answer user questions in Chat Bar grounded in local work events."""
    ctx = "\n".join(context_lines[:15]) if context_lines else "（当前周期暂无相关工作记录）"
    system_prompt = (
        "你是 Brief Desk（AI 工作汇报助手）的本地智能分析引擎。"
        "请基于提供的工作记录直接、简洁、客观地回答用户问题；"
        "不要编造记录里没有的事实，禁止空话和夸张修辞。"
    )
    user_prompt = f"【本地工作记录参考】\n{ctx}\n\n【用户问题】\n{question}"
    return chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        max_tokens=500,
        timeout=20,
    )
