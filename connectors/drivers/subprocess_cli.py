"""Reusable CLI subprocess driver with JSON/NDJSON parsing & explicit error classification."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

EXTRA_BIN_DIRS = [
    str(Path("~/.npm-global/bin").expanduser()),
    str(Path("~/.local/bin").expanduser()),
    str(Path("~/go/bin").expanduser()),
    str(Path("~/.cargo/bin").expanduser()),
    "/opt/homebrew/bin",
    "/usr/local/bin",
    "/usr/bin",
]


def find_binary(name: str) -> str:
    if not name:
        return ""
    env_path = os.environ.get("PATH", "")
    search_path = os.pathsep.join(EXTRA_BIN_DIRS + [env_path])
    return shutil.which(name, path=search_path) or ""


def parse_json_stdout(raw: str) -> Any:
    """Parse JSON or NDJSON cleanly from CLI stdout, ignoring leading/trailing banner lines."""
    txt = (raw or "").strip()
    if not txt:
        return {}
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        pass

    # Try NDJSON (line-delimited JSON objects)
    ndjson_items = []
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("{") and s.endswith("}"):
            try:
                ndjson_items.append(json.loads(s))
            except json.JSONDecodeError:
                continue
    if ndjson_items:
        return ndjson_items if len(ndjson_items) > 1 else ndjson_items[0]

    # Try extracting first JSON array or object
    for pattern in (r"(\[[\s\S]*\])", r"(\{[\s\S]*\})"):
        m = re.search(pattern, txt)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                continue
    return {"_raw": txt[:400]}


def classify_cli_error(msg: str) -> str:
    low = (msg or "").lower()
    if any(k in low for k in ("not logged in", "unauthorized", "401", "auth", "login", "token", "登录", "认证")):
        return "auth_required"
    if any(k in low for k in ("permission", "forbidden", "403", "denied", "权限")):
        return "permission_denied"
    if any(k in low for k in ("ip address is not allowed", "timeout", "connection refused", "network", "dns", "vpn")):
        return "network_blocked"
    if any(k in low for k in ("rate limit", "429", "too many requests")):
        return "rate_limited"
    return "error"


def normalize_timestamp(val: Any) -> str:
    """Normalize ms/sec epoch or ISO/date string into YYYY-MM-DD HH:MM:SS."""
    if val is None or val == "":
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(val, (int, float)):
        v = float(val)
        if v > 1e12:
            v = v / 1000.0
        if v > 1e9:
            return datetime.fromtimestamp(v).strftime("%Y-%m-%d %H:%M:%S")
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    s = str(val).strip()
    if s.isdigit():
        return normalize_timestamp(int(s))
    s_clean = s.replace("T", " ").replace("Z", "").split("+")[0].split(".")[0].strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d"):
        try:
            return datetime.strptime(s_clean[:19], fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def run_cli_json(
    binary_path: str,
    args: List[str],
    *,
    timeout: int = 15,
    cwd: Optional[str] = None,
    env: Optional[Dict[str, str]] = None,
) -> Tuple[bool, Any, str]:
    """Execute a CLI command and return (ok, parsed_json_or_raw, error_message)."""
    try:
        proc = subprocess.run(
            [binary_path] + args,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return False, None, f"命令执行超时（>{timeout}s）：{' '.join(args[:4])}"
    except Exception as exc:
        return False, None, str(exc)

    stdout = (proc.stdout or "").strip()
    stderr = (proc.stderr or "").strip()
    if proc.returncode != 0:
        err = (stderr or stdout or f"exit code {proc.returncode}")[:240]
        return False, parse_json_stdout(stdout) if stdout else None, err

    return True, parse_json_stdout(stdout), ""


def extract_json_path(obj: Any, path: str) -> Any:
    """Lightweight dot-path extractor (e.g. 'data.items', 'author.login')."""
    if not path:
        return obj
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
    return cur
