"""Optional privacy-controlled frontmost window context observer (inspired by Xiaohei Daily)."""

from __future__ import annotations

import json
import sqlite3
import subprocess
from typing import Any, Dict, List

from backend.db import insert_work_event, log_run, now_iso

APPLESCRIPT_FRONTMOST = """
tell application "System Events"
    set frontApp to name of first application process whose frontmost is true
    set winTitle to ""
    try
        tell process frontApp
            if exists window 1 then
                set winTitle to name of window 1
            end if
        end tell
    end try
    return frontApp & "|||" & winTitle
end tell
"""


def capture_window_snapshot(conn: sqlite3.Connection) -> Dict[str, Any]:
    """Capture a single frontmost App + Window Title snapshot if explicitly enabled by user."""
    row = conn.execute(
        "SELECT enabled, config_json FROM connector_configs WHERE id='window_context'"
    ).fetchone()
    if not row or not row["enabled"]:
        return {
            "ok": False,
            "status": "disabled",
            "detail": "端侧窗口感知当前处于关闭状态（默认保护隐私，需手动开启后才采集）。",
        }

    cfg = json.loads(row["config_json"] or "{}")
    blacklist: List[str] = cfg.get("blacklist", [])

    try:
        proc = subprocess.run(
            ["osascript", "-e", APPLESCRIPT_FRONTMOST],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode != 0:
            err = (proc.stderr or "无辅助功能权限").strip()[:160]
            log_run(conn, "window_context", "permission_denied", 0, 0, f"采集受限：{err}")
            conn.commit()
            return {"ok": False, "status": "permission_denied", "detail": f"窗口读取受 macOS 权限限制：{err}"}

        parts = proc.stdout.strip().split("|||")
        app_name = parts[0].strip() if parts else "Unknown"
        win_title = parts[1].strip() if len(parts) > 1 else ""
    except Exception as exc:
        log_run(conn, "window_context", "error", 0, 0, f"采集异常：{exc}")
        conn.commit()
        return {"ok": False, "status": "error", "detail": f"采集异常：{exc}"}

    combined = f"{app_name} {win_title}".lower()
    for blocked in blacklist:
        if blocked.strip() and blocked.strip().lower() in combined:
            detail = f"命中隐私黑名单「{blocked}」，已跳过记录（零落盘）"
            log_run(conn, "window_context", "skipped_privacy", 0, 1, detail)
            conn.commit()
            return {"ok": True, "status": "skipped_privacy", "app": app_name, "detail": detail}

    summary = f"前台工作上下文：{app_name}" + (f"（窗口：{win_title[:60]}）" if win_title else "")
    ev_id = insert_work_event(
        conn,
        entity_name="端侧工作轨迹",
        event_type="fact",
        source="window_context",
        content=summary,
        occurred_at=now_iso(),
        source_ref=f"前台窗口快照：{app_name}",
        raw_excerpt=f"App={app_name} | Title={win_title} | Screenshot=未留存",
        evidence_layer="data",
        status="done",
    )
    detail = f"已记录 1 条前台工作上下文：{app_name}"
    log_run(conn, "window_context", "ok", 1 if ev_id else 0, 0 if ev_id else 1, detail)
    conn.commit()
    return {"ok": True, "status": "ok", "app": app_name, "title": win_title, "detail": detail}
