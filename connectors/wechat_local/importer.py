"""Compliant WeChat local importer (authorized export folders + pasted chat blocks)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

from backend.db import log_run
from connectors.local_kb.scanner import scan_directories
from connectors.quick_note.parser import ingest_quick_note


def sync_wechat_export_dirs(conn: sqlite3.Connection, directories: List[str]) -> Dict[str, Any]:
    """Scan user-authorized WeChat exported chat/file directories incrementally."""
    if not directories:
        detail = (
            "未配置微信导出目录。说明：本机微信原生 message_0.db 为 SQLCipher 加密且受 macOS TCC 保护，"
            "合规路径为①配置已导出的聊天/附件文件夹，或②直接在底部 Chat Bar 粘贴群聊片段。"
        )
        log_run(conn, "wechat_export", "boundary", 0, 0, detail)
        conn.commit()
        return {
            "ok": True,
            "status": "boundary",
            "added_count": 0,
            "skipped_count": 0,
            "detail": detail,
        }

    # Check if directories contain .txt/.md chat exports vs attachment files
    total_added = 0
    total_skipped = 0
    errors: List[str] = []
    for raw_dir in directories:
        d = Path(raw_dir).expanduser()
        if not d.exists():
            errors.append(f"目录不存在：{raw_dir}")
            continue
        for fp in d.rglob("*.txt"):
            try:
                content = fp.read_text(encoding="utf-8", errors="ignore")
                if content.strip():
                    res = ingest_quick_note(
                        conn,
                        content,
                        mode="wechat_paste",
                        explicit_entity=fp.stem,
                    )
                    total_added += res.get("added_count", 0)
                    total_skipped += res.get("skipped_count", 0)
            except Exception as exc:
                errors.append(f"解析 {fp.name} 失败：{exc}")

    # Also incrementally scan non-txt attachment files (docx/pdf/html/md)
    kb_res = scan_directories(conn, directories, connector_id="wechat_export", source_name="wechat_local")
    total_added += kb_res.get("added_count", 0)
    total_skipped += kb_res.get("skipped_count", 0)
    errors.extend(kb_res.get("errors", []))

    detail = f"微信导出目录同步完成：新增 {total_added} 条，跳过 {total_skipped} 条" + (
        f"；异常：{'; '.join(errors[:2])}" if errors else ""
    )
    status = "partial" if errors else "ok"
    log_run(conn, "wechat_export", status, total_added, total_skipped, detail)
    conn.commit()
    return {
        "ok": True,
        "status": status,
        "added_count": total_added,
        "skipped_count": total_skipped,
        "errors": errors,
        "detail": detail,
    }
