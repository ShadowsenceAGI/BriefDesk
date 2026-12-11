"""Unified Multi-Source Sync Orchestrator: Pull -> RawRecord Staging -> Cursor Update -> Pipeline."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional

from backend.db import ensure_connector_config, get_sync_cursor, log_run, set_sync_cursor, upsert_raw_record
from connectors.base import TimeWindow
from connectors.browser.extractor import import_browser_topic
from connectors.local_kb.scanner import scan_directories
from connectors.popo.collector import collect_popo_live
from connectors.registry import get_all_connectors, get_connector_by_id
from connectors.wechat_local.importer import sync_wechat_export_dirs
from connectors.window_context.observer import capture_window_snapshot
from pipeline.extractor import process_pending_raw_records


def sync_connector(
    conn: sqlite3.Connection,
    connector_id: str,
    start_date: str,
    end_date: str,
) -> Dict[str, Any]:
    """Run a single connector sync end-to-end (RawRecord staging -> Entity Graph / Task Ledger / WorkEvent)."""
    if connector_id == "popo_cli":
        return collect_popo_live(conn, start_date, end_date)
    if connector_id == "wechat_export":
        row = conn.execute("SELECT config_json FROM connector_configs WHERE id='wechat_export'").fetchone()
        dirs = json.loads(row["config_json"] or "{}").get("directories", []) if row else []
        return sync_wechat_export_dirs(conn, dirs)
    if connector_id == "browser_history":
        row = conn.execute("SELECT config_json FROM connector_configs WHERE id='browser_history'").fetchone()
        topics = json.loads(row["config_json"] or "{}").get("default_topics", []) if row else []
        if not topics:
            return {"ok": True, "status": "ready", "added_count": 0, "detail": "请在浏览器通道输入主题词定向提取"}
        return import_browser_topic(conn, topic=topics[0])
    if connector_id == "window_context":
        return capture_window_snapshot(conn)

    connector = get_connector_by_id(connector_id)
    if not connector:
        return {"ok": False, "status": "error", "detail": f"未知连接器：{connector_id}"}

    m = connector.manifest
    ensure_connector_config(conn, m.id, m.driver, m.name, 1 if m.default_enabled else 0)
    row = conn.execute("SELECT config_json FROM connector_configs WHERE id=?", (m.id,)).fetchone()
    cfg = json.loads(row["config_json"] or "{}") if row else {}

    cursor_rows = conn.execute(
        "SELECT scope_key, cursor_value FROM sync_cursors WHERE connector_id=?",
        (m.id,),
    ).fetchall()
    cursors = {r["scope_key"]: r["cursor_value"] for r in cursor_rows}

    window = TimeWindow(start_date=start_date, end_date=end_date)
    pull_res = connector.pull(window, cursors, cfg)

    raw_new = 0
    raw_skipped = 0
    for rec in pull_res.records:
        _, is_new = upsert_raw_record(
            conn,
            connector_id=rec.source,
            record_kind=rec.record_kind,
            external_id=rec.external_id,
            occurred_at=rec.occurred_at,
            actor_name=rec.actor_name,
            actor_external_id=rec.actor_external_id,
            actor_role=rec.actor_role,
            container_name=rec.container_name,
            title=rec.title,
            body=rec.body,
            url=rec.url,
            structured=rec.structured_fields,
            raw_payload=rec.raw_payload,
        )
        if is_new:
            raw_new += 1
        else:
            raw_skipped += 1

    for scope_key, cval in pull_res.new_cursors.items():
        set_sync_cursor(conn, m.id, scope_key, cval)

    pipe_stats = process_pending_raw_records(conn) if raw_new > 0 else {"processed": 0, "events_added": 0, "tasks_upserted": 0, "relations_upserted": 0}
    log_run(conn, m.id, pull_res.status, added_count=pipe_stats["events_added"], skipped_count=raw_skipped, detail=pull_res.detail)
    conn.commit()
    return {
        "ok": pull_res.ok,
        "connector_id": m.id,
        "name": m.name,
        "status": pull_res.status,
        "raw_new": raw_new,
        "raw_skipped": raw_skipped,
        "added_count": pipe_stats["events_added"],
        "tasks_upserted": pipe_stats["tasks_upserted"],
        "relations_upserted": pipe_stats["relations_upserted"],
        "detail": pull_res.detail,
    }


def sync_all_enabled_connectors(
    conn: sqlite3.Connection,
    start_date: str,
    end_date: str,
    connector_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Sync all enabled & installed connectors in the v3 registry."""
    results: List[Dict[str, Any]] = []
    total_events = 0
    total_tasks = 0
    total_relations = 0

    targets = [get_connector_by_id(cid) for cid in connector_ids] if connector_ids else get_all_connectors()
    for c in targets:
        if not c:
            continue
        m = c.manifest
        row = conn.execute("SELECT enabled, config_json FROM connector_configs WHERE id=?", (m.id,)).fetchone()
        if row and not row["enabled"] and not connector_ids:
            continue
        cfg = json.loads(row["config_json"] or "{}") if row else {}
        pr = c.probe(cfg)
        if not pr.installed and not connector_ids:
            continue
        res = sync_connector(conn, m.id, start_date, end_date)
        results.append(res)
        total_events += res.get("added_count", 0)
        total_tasks += res.get("tasks_upserted", 0)
        total_relations += res.get("relations_upserted", 0)

    return {
        "ok": True,
        "synced_count": len(results),
        "total_events": total_events,
        "total_tasks": total_tasks,
        "total_relations": total_relations,
        "results": results,
    }
