"""Zero-dependency HTTP API & static file server for BriefDesk."""

from __future__ import annotations

import json
import mimetypes
import os
import re
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, quote, unquote, urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.db import (
    DB_PATH,
    compute_hash,
    ensure_connector_config,
    get_conn,
    get_setting,
    init_db,
    log_audit,
    now_iso,
    record_requirement,
    set_setting,
)
from connectors.browser.extractor import import_browser_topic
from connectors.cli_mcp.registry import probe_cli_ecosystem
from connectors.local_kb.scanner import scan_directories
from connectors.orchestrator import sync_all_enabled_connectors, sync_connector
from connectors.popo.collector import collect_popo_live
from connectors.registry import probe_all_connectors
from connectors.wechat_local.importer import sync_wechat_export_dirs
from connectors.window_context.observer import capture_window_snapshot
from engine.aggregator import SOURCE_LABELS, assemble_live_report
from engine.exporter import render_standalone_html
from engine.feedback import process_chat_input, run_live_sync, undo_feedback
from engine.graph_query import query_entity_graph, query_task_ledger
from engine.llm import get_llm_public_config, save_llm_config, test_llm_connection
from engine.llm_client import get_llm_status, is_travel_or_logistics_noise

WEB_DIR = ROOT_DIR / "web"


class ReportV2Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stdout.write(f"[{now_iso()}] {self.address_string()} - {fmt % args}\n")
        sys.stdout.flush()

    def _send_json(self, data: Any, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, data: bytes, content_type: str, status: int = 200, extra_headers: Dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            fp = WEB_DIR / "index.html"
            if not fp.exists():
                self._send_json({"error": "index.html missing"}, 404)
                return
            self._send_bytes(fp.read_bytes(), "text/html; charset=utf-8")
            return

        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            if ".." in rel or rel.startswith("/"):
                self._send_json({"error": "invalid path"}, 400)
                return
            fp = WEB_DIR / rel
            if not fp.exists() or not fp.is_file():
                self._send_json({"error": "not found"}, 404)
                return
            ctype, _ = mimetypes.guess_type(str(fp))
            if rel.endswith(".js"):
                ctype = "application/javascript; charset=utf-8"
            elif rel.endswith(".css"):
                ctype = "text/css; charset=utf-8"
            self._send_bytes(fp.read_bytes(), ctype or "application/octet-stream")
            return

        if path == "/api/health":
            self._send_json({"ok": True, "version": "v3", "db": str(DB_PATH), "llm": get_llm_public_config(), "llm_status": get_llm_status()})
            return

        if path == "/api/llm/config":
            self._send_json({"ok": True, "llm": get_llm_public_config()})
            return

        if path == "/api/llm/status":
            self._send_json({"ok": True, **get_llm_status()})
            return

        if path == "/api/requirements":
            cat = qs.get("category", [None])[0]
            act = qs.get("active", [None])[0]
            sql = "SELECT * FROM report_requirements WHERE 1=1"
            params: list[Any] = []
            if cat:
                sql += " AND category=?"
                params.append(cat)
            if act in ("0", "1"):
                sql += " AND active=?"
                params.append(int(act))
            sql += " ORDER BY active DESC, usage_count DESC, updated_at DESC"
            with get_conn() as conn:
                rows = conn.execute(sql, params).fetchall()
                items = []
                for r in rows:
                    d = dict(r)
                    d["meta"] = json.loads(d.pop("meta_json", "{}") or "{}")
                    items.append(d)
            self._send_json({"ok": True, "requirements": items, "total": len(items)})
            return

        if path == "/api/templates":
            with get_conn() as conn:
                rows = conn.execute(
                    "SELECT * FROM report_templates ORDER BY usage_count DESC, updated_at DESC"
                ).fetchall()
                items = []
                for r in rows:
                    d = dict(r)
                    d["requirement_ids"] = json.loads(d.pop("requirement_ids_json", "[]") or "[]")
                    d["rules"] = json.loads(d.pop("rules_json", "[]") or "[]")
                    items.append(d)
            self._send_json({"ok": True, "templates": items, "total": len(items)})
            return

        if path == "/api/audit-logs":
            act_filter = qs.get("action", [None])[0]
            target_filter = qs.get("target_type", [None])[0]
            limit = min(200, max(1, int(qs.get("limit", ["50"])[0] or 50)))
            sql = "SELECT * FROM audit_logs WHERE 1=1"
            params = []
            if act_filter:
                sql += " AND action=?"
                params.append(act_filter)
            if target_filter:
                sql += " AND target_type=?"
                params.append(target_filter)
            sql += " ORDER BY id DESC LIMIT ?"
            params.append(limit)
            with get_conn() as conn:
                rows = conn.execute(sql, params).fetchall()
                items = []
                for r in rows:
                    d = dict(r)
                    d["detail"] = json.loads(d.pop("detail_json", "{}") or "{}")
                    items.append(d)
            self._send_json({"ok": True, "audit_logs": items, "total": len(items)})
            return

        if path == "/api/report":
            with get_conn() as conn:
                start = qs.get("start", [None])[0]
                end = qs.get("end", [None])[0]
                rtype = qs.get("type", [None])[0]
                brief = qs.get("brief", [None])[0]
                rep = assemble_live_report(conn, start, end, rtype, brief)
            self._send_json(rep)
            return

        if path == "/api/report/export":
            fmt = (qs.get("format", ["html"])[0] or "html").lower()
            with get_conn() as conn:
                rep = assemble_live_report(conn)
            base_name = f"{rep['title']}".replace(" ", "_").replace("/", "-")
            if fmt == "excel" or fmt == "csv":
                import csv as _csv
                import io as _io
                buf = _io.StringIO()
                buf.write("\ufeff")
                w = _csv.writer(buf)
                w.writerow(["序号", "项目名称", "当前状态", "整体进展", "子进展明细", "下一步计划", "未闭环项", "证据数"])
                for c in rep.get("cards", []):
                    subs = "；".join(f"[{sp['tag']}]{sp['text']}" for sp in c.get("sub_progress", []))
                    nxt = "；".join(c.get("next_steps", [])) or c.get("next_step", "")
                    risks = "；".join(c.get("open_items", []))
                    w.writerow([c["index"], c["entity_name"], c.get("status_line", ""), c.get("summary") or c.get("facts", ""), subs, nxt, risks, c.get("evidence_total", 0)])
                fname = f"{base_name}.csv"
                headers = {"Content-Disposition": f'attachment; filename="report-v2.csv"; filename*=UTF-8\'\'{quote(fname)}'}
                self._send_bytes(buf.getvalue().encode("utf-8"), "text/csv; charset=utf-8", 200, headers)
                return
            if fmt == "word" or fmt == "doc":
                html_str = render_standalone_html(rep)
                word_html = html_str.replace(
                    "<html lang=\"zh-CN\">",
                    '<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" lang="zh-CN">',
                )
                fname = f"{base_name}.doc"
                headers = {"Content-Disposition": f'attachment; filename="report-v2.doc"; filename*=UTF-8\'\'{quote(fname)}'}
                self._send_bytes(word_html.encode("utf-8"), "application/msword; charset=utf-8", 200, headers)
                return
            if fmt == "markdown" or fmt == "md":
                m = rep["metrics"]
                lines = [
                    f"# {rep['title']}（{rep['start_date']} ～ {rep['end_date']}）",
                    "",
                    f"> 本期 {m['active_entities']} 项工作 · {m['deliverables']} 项交付 · {m['meetings']} 场会议演示 · {m['open_risks']} 项待闭环",
                    "",
                ]
                for c in rep.get("cards", []):
                    lines.append(f"## {c['index']}. {c['entity_name']}（{c.get('status_line', '')}）")
                    lines.append(f"- **整体进展**：{c.get('summary') or c.get('facts', '')}")
                    for sp in c.get("sub_progress", []):
                        lines.append(f"  - **[{sp['tag']}]** {sp['text']}")
                    nxt = "；".join(c.get("next_steps", [])) or c.get("next_step", "")
                    if nxt:
                        lines.append(f"- **下一步**：{nxt}")
                    if c.get("open_items"):
                        lines.append(f"- **未闭环**：{'；'.join(c['open_items'])}")
                    lines.append("")
                fname = f"{base_name}.md"
                headers = {"Content-Disposition": f'attachment; filename="report-v2.md"; filename*=UTF-8\'\'{quote(fname)}'}
                self._send_bytes("\n".join(lines).encode("utf-8"), "text/markdown; charset=utf-8", 200, headers)
                return
            html_str = render_standalone_html(rep)
            fname = f"{base_name}.html"
            headers = {
                "Content-Disposition": f'attachment; filename="report-v2.html"; filename*=UTF-8\'\'{quote(fname)}'
            }
            self._send_bytes(html_str.encode("utf-8"), "text/html; charset=utf-8", 200, headers)
            return

        if path == "/api/settings":
            with get_conn() as conn:
                llm = get_setting(conn, "llm_config", {
                    "provider": "openai",
                    "base_url": "https://api.openai.com/v1",
                    "model": "gpt-4o-mini",
                    "api_key": "",
                })
                raw_key = str(llm.get("api_key") or "")
                masked_key = (raw_key[:4] + "••••" + raw_key[-4:]) if len(raw_key) >= 10 else ("••••" if raw_key else "")
                llm_safe = {
                    "provider": llm.get("provider", "openai"),
                    "base_url": llm.get("base_url", "https://api.openai.com/v1"),
                    "model": llm.get("model", "gpt-4o-mini"),
                    "has_api_key": bool(raw_key),
                    "api_key_masked": masked_key,
                }
                report_prefs = get_setting(conn, "report_prefs", {
                    "output_formats": ["html", "word"],
                    "primary_format": "html",
                    "frequency": "weekly",
                    "audience_mode": "standard",
                    "custom_template_note": "",
                })
                sources_cfg = get_setting(conn, "sources_selection", {
                    "selected": ["popo_cli", "local_kb"],
                    "permission_granted": False,
                    "local_scopes": ["desktop", "documents"],
                    "local_topics": "",
                })
                kb_row = conn.execute("SELECT config_json FROM connector_configs WHERE id='local_kb'").fetchone()
                wx_row = conn.execute("SELECT config_json FROM connector_configs WHERE id='wechat_export'").fetchone()
                kb_dirs = json.loads(kb_row["config_json"] or "{}").get("directories", []) if kb_row else []
                wx_dirs = json.loads(wx_row["config_json"] or "{}").get("directories", []) if wx_row else []
                onboarding_done = bool(get_setting(conn, "onboarding_completed", False))
                tour_done = bool(get_setting(conn, "tour_completed", False))
            self._send_json({
                "ok": True,
                "onboarding_completed": onboarding_done,
                "tour_completed": tour_done,
                "llm": llm_safe,
                "report_prefs": report_prefs,
                "sources": {
                    **sources_cfg,
                    "local_kb_dirs": kb_dirs,
                    "wechat_dirs": wx_dirs,
                },
            })
            return

        if path == "/api/entities":
            with get_conn() as conn:
                rows = conn.execute(
                    """
                    SELECT e.*,
                           COUNT(w.id) AS total_events,
                           MIN(w.occurred_at) AS first_at,
                           MAX(w.occurred_at) AS last_at,
                           SUM(CASE WHEN w.event_type='risk' AND w.status='open' THEN 1 ELSE 0 END) AS open_risks
                    FROM entities e
                    LEFT JOIN work_events w ON w.entity_id = e.id
                    GROUP BY e.id
                    ORDER BY e.excluded ASC, e.pinned_rank DESC, last_at DESC
                    """
                ).fetchall()
                entities = []
                for r in rows:
                    d = dict(r)
                    d["aliases"] = json.loads(d.pop("aliases_json", "[]") or "[]")
                    entities.append(d)
            self._send_json({"entities": entities})
            return

        if path.startswith("/api/entities/") and path.endswith("/events"):
            eid = unquote(path[len("/api/entities/"):-len("/events")])
            with get_conn() as conn:
                ent = conn.execute("SELECT * FROM entities WHERE id=?", (eid,)).fetchone()
                if not ent:
                    self._send_json({"error": "entity not found"}, 404)
                    return
                evs = conn.execute(
                    "SELECT * FROM work_events WHERE entity_id=? ORDER BY occurred_at DESC",
                    (eid,),
                ).fetchall()
                ev_list = []
                for e in evs:
                    d = dict(e)
                    d["source_label"] = SOURCE_LABELS.get(d["source"], d["source"])
                    ev_list.append(d)
            self._send_json({"entity": dict(ent), "events": ev_list})
            return

        if path == "/api/inbox":
            items = []
            with get_conn() as conn:
                # 1. Check POPO status
                popo_row = conn.execute("SELECT last_status, last_message FROM connector_configs WHERE id='popo_cli'").fetchone()
                if popo_row and popo_row["last_status"] in ("auth_required", "error"):
                    items.append({
                        "id": "inbox-popo-auth",
                        "kind": "warning",
                        "title": "POPO 授权需要更新",
                        "detail": popo_row["last_message"] or "登录后可实时抓取群聊、文档与日历",
                        "action": "run-popo-login",
                        "action_label": "登录 POPO",
                    })

                # 2. Check configured local_kb dirs for modified files not yet synced
                kb_row = conn.execute("SELECT enabled, config_json FROM connector_configs WHERE id='local_kb'").fetchone()
                if kb_row and kb_row["enabled"]:
                    kb_dirs = json.loads(kb_row["config_json"] or "{}").get("directories", [])
                    synced = {
                        r["file_path"]: float(r["mtime"])
                        for r in conn.execute("SELECT file_path, mtime FROM file_sync_state WHERE connector_id='local_kb'").fetchall()
                    }
                    changed_files = []
                    exts = {".md", ".txt", ".docx", ".pdf", ".pptx", ".xlsx", ".csv"}
                    for d in kb_dirs:
                        p = Path(d)
                        if not p.exists() or not p.is_dir():
                            continue
                        for f in p.rglob("*"):
                            if f.is_file() and f.suffix.lower() in exts and not f.name.startswith("."):
                                try:
                                    mt = f.stat().st_mtime
                                except OSError:
                                    continue
                                if str(f) not in synced or mt > synced[str(f)] + 0.5:
                                    changed_files.append(f.name)
                                    if len(changed_files) >= 20:
                                        break
                    if changed_files:
                        sample = "、".join(changed_files[:2]) + (f" 等 {len(changed_files)} 个文件" if len(changed_files) > 2 else "")
                        items.append({
                            "id": "inbox-kb-delta",
                            "kind": "info",
                            "title": f"本地目录发现 {len(changed_files)} 个更新文档",
                            "detail": sample,
                            "action": "quick-sync-kb",
                            "action_label": "一键入库",
                        })

                # 3. Current report open risks & carryover plans
                rep = assemble_live_report(conn)
                for c in rep.get("cards", []):
                    if c.get("open_items"):
                        items.append({
                            "id": f"inbox-risk-{c['entity_id']}",
                            "kind": "risk",
                            "title": f"{c['entity_name']} 有 {len(c['open_items'])} 项未闭环",
                            "detail": c["open_items"][0],
                            "action": "locate-card",
                            "entity_id": c["entity_id"],
                            "action_label": "定位卡片",
                        })
                for co in rep.get("carryover", []):
                    if co.get("state") != "已兑现":
                        items.append({
                            "id": f"inbox-co-{co['entity_id']}",
                            "kind": "plan",
                            "title": f"上期计划待确认：{co['entity_name']}",
                            "detail": co.get("plan", ""),
                            "action": "locate-card",
                            "entity_id": co["entity_id"],
                            "action_label": "去核对",
                        })

            self._send_json({"ok": True, "count": len(items), "items": items})
            return

        if path == "/api/connectors":
            with get_conn() as conn:
                conns = [
                    {**dict(r), "config": json.loads(r["config_json"] or "{}")}
                    for r in conn.execute("SELECT * FROM connector_configs ORDER BY rowid ASC").fetchall()
                ]
                logs = [
                    dict(r)
                    for r in conn.execute("SELECT * FROM run_logs ORDER BY id DESC LIMIT 25").fetchall()
                ]
                fbacks = [
                    dict(r)
                    for r in conn.execute("SELECT * FROM feedback_logs ORDER BY id DESC LIMIT 20").fetchall()
                ]
            self._send_json({"connectors": conns, "run_logs": logs, "feedback_logs": fbacks})
            return

        if path == "/api/connectors/catalog":
            with get_conn() as conn:
                res = probe_all_connectors(conn)
            self._send_json(res)
            return

        if path == "/api/graph":
            eid = qs.get("entity_id", [None])[0]
            with get_conn() as conn:
                res = query_entity_graph(conn, entity_id=eid)
            self._send_json({"ok": True, **res})
            return

        if path == "/api/tasks":
            st_filter = qs.get("status", [None])[0]
            eid = qs.get("entity_id", [None])[0]
            with get_conn() as conn:
                res = query_task_ledger(conn, status=st_filter, entity_id=eid)
            self._send_json({"ok": True, **res})
            return

        self._send_json({"error": f"Unknown route: {path}"}, 404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json({"ok": False, "error": f"JSON 解析失败: {exc}"}, 400)
            return

        if path == "/api/report/state":
            with get_conn() as conn:
                cur = dict(conn.execute("SELECT * FROM report_state WHERE id='default'").fetchone())
                start_date = body.get("start_date", cur["start_date"])
                end_date = body.get("end_date", cur["end_date"])
                report_type = body.get("report_type", cur["report_type"])
                brief_text = body.get("brief_text", cur["brief_text"])
                manual_strategy = body.get("manual_strategy", cur["manual_strategy"])
                overrides = json.loads(cur["card_overrides_json"] or "{}")

                if "card_override" in body and isinstance(body["card_override"], dict):
                    ov = body["card_override"]
                    eid = ov.get("entity_id")
                    if eid:
                        if ov.get("reset"):
                            overrides.pop(eid, None)
                        else:
                            cur_ov = overrides.get(eid, {})
                            for k in ("status_line", "facts", "next_step", "condensed"):
                                if k in ov:
                                    cur_ov[k] = ov[k]
                            overrides[eid] = cur_ov

                conn.execute(
                    """
                    UPDATE report_state
                    SET start_date=?, end_date=?, report_type=?, brief_text=?,
                        manual_strategy=?, card_overrides_json=?, updated_at=?
                    WHERE id='default'
                    """,
                    (
                        start_date,
                        end_date,
                        report_type,
                        brief_text,
                        manual_strategy,
                        json.dumps(overrides, ensure_ascii=False),
                        now_iso(),
                    ),
                )
                if brief_text.strip() and brief_text.strip() != (cur["brief_text"] or "").strip():
                    record_requirement(
                        conn,
                        brief_text.strip(),
                        title=f"汇报侧重：{brief_text.strip()[:18]}",
                        category="focus",
                        source="report_state",
                        report_type=report_type,
                    )
                if manual_strategy.strip() and manual_strategy.strip() != (cur["manual_strategy"] or "").strip():
                    record_requirement(
                        conn,
                        manual_strategy.strip(),
                        title=f"策略要求：{manual_strategy.strip()[:18]}",
                        category="structure",
                        source="report_state",
                        report_type=report_type,
                    )
                log_audit(
                    conn,
                    "report.state_update",
                    f"更新报告配置（{report_type} · {start_date} ~ {end_date}）",
                    target_type="report",
                    target_id="default",
                    detail={"report_type": report_type, "brief_text": brief_text, "has_card_override": "card_override" in body},
                )
                conn.commit()
                rep = assemble_live_report(conn)
            self._send_json({"ok": True, "report": rep})
            return

        if path == "/api/requirements":
            content = (body.get("content") or "").strip()
            if not content:
                self._send_json({"ok": False, "error": "需求内容 content 不能为空"}, 400)
                return
            with get_conn() as conn:
                req = record_requirement(
                    conn,
                    content,
                    title=body.get("title") or "",
                    category=body.get("category") or "custom",
                    source=body.get("source") or "manual",
                    report_type=body.get("report_type") or "all",
                    meta=body.get("meta") if isinstance(body.get("meta"), dict) else {},
                )
                log_audit(
                    conn,
                    "requirement.create",
                    f"记录报告需求：{req['title']}",
                    target_type="requirement",
                    target_id=str(req["id"]),
                    detail={"category": req["category"], "content": req["content"]},
                )
                conn.commit()
            self._send_json({"ok": True, "requirement": req})
            return

        if path.startswith("/api/requirements/") and path.endswith("/toggle"):
            rid = unquote(path[len("/api/requirements/"):-len("/toggle")])
            with get_conn() as conn:
                row = conn.execute("SELECT * FROM report_requirements WHERE id=?", (rid,)).fetchone()
                if not row:
                    self._send_json({"ok": False, "error": "未找到该需求记录"}, 404)
                    return
                new_active = 0 if row["active"] else 1
                conn.execute(
                    "UPDATE report_requirements SET active=?, updated_at=? WHERE id=?",
                    (new_active, now_iso(), rid),
                )
                log_audit(
                    conn,
                    "requirement.toggle",
                    f"{'启用' if new_active else '停用'}报告需求：{row['title']}",
                    target_type="requirement",
                    target_id=str(rid),
                    detail={"active": bool(new_active)},
                )
                conn.commit()
            self._send_json({"ok": True, "id": int(rid), "active": bool(new_active)})
            return

        if path == "/api/templates":
            name = (body.get("name") or "").strip()
            if not name:
                self._send_json({"ok": False, "error": "模板名称 name 不能为空"}, 400)
                return
            with get_conn() as conn:
                cur_state = dict(conn.execute("SELECT * FROM report_state WHERE id='default'").fetchone())
                req_ids = body.get("requirement_ids")
                if isinstance(req_ids, list) and req_ids:
                    placeholders = ",".join("?" for _ in req_ids)
                    req_rows = conn.execute(
                        f"SELECT * FROM report_requirements WHERE id IN ({placeholders})",
                        req_ids,
                    ).fetchall()
                else:
                    req_rows = conn.execute(
                        "SELECT * FROM report_requirements WHERE active=1 ORDER BY usage_count DESC, id ASC"
                    ).fetchall()
                resolved_ids = [r["id"] for r in req_rows]
                rules_snapshot = [
                    {"id": r["id"], "category": r["category"], "title": r["title"], "content": r["content"]}
                    for r in req_rows
                ]
                tpl_id = "tpl_" + compute_hash(name.lower())[:12]
                now = now_iso()
                r_type = (body.get("report_type") or cur_state["report_type"] or "weekly").strip()
                brief_text = body.get("brief_text", cur_state["brief_text"] or "")
                manual_strategy = body.get("manual_strategy", cur_state["manual_strategy"] or "")
                desc = (body.get("description") or "").strip()
                conn.execute(
                    """
                    INSERT INTO report_templates(
                        id, name, description, report_type, brief_text, manual_strategy,
                        requirement_ids_json, rules_json, usage_count, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        description=excluded.description,
                        report_type=excluded.report_type,
                        brief_text=excluded.brief_text,
                        manual_strategy=excluded.manual_strategy,
                        requirement_ids_json=excluded.requirement_ids_json,
                        rules_json=excluded.rules_json,
                        updated_at=excluded.updated_at
                    """,
                    (
                        tpl_id,
                        name,
                        desc,
                        r_type,
                        brief_text,
                        manual_strategy,
                        json.dumps(resolved_ids, ensure_ascii=False),
                        json.dumps(rules_snapshot, ensure_ascii=False),
                        now,
                        now,
                    ),
                )
                saved = dict(conn.execute("SELECT * FROM report_templates WHERE name=?", (name,)).fetchone())
                saved["requirement_ids"] = json.loads(saved.pop("requirement_ids_json", "[]") or "[]")
                saved["rules"] = json.loads(saved.pop("rules_json", "[]") or "[]")
                log_audit(
                    conn,
                    "template.create",
                    f"沉淀报告模板：{name}（包含 {len(rules_snapshot)} 条需求规则）",
                    target_type="template",
                    target_id=saved["id"],
                    detail={"report_type": r_type, "requirement_ids": resolved_ids},
                )
                conn.commit()
            self._send_json({"ok": True, "template": saved})
            return

        if path.startswith("/api/templates/") and path.endswith("/apply"):
            tid = unquote(path[len("/api/templates/"):-len("/apply")])
            with get_conn() as conn:
                tpl = conn.execute("SELECT * FROM report_templates WHERE id=?", (tid,)).fetchone()
                if not tpl:
                    self._send_json({"ok": False, "error": "未找到该模板"}, 404)
                    return
                now = now_iso()
                conn.execute(
                    """
                    UPDATE report_state
                    SET report_type=?, brief_text=?, manual_strategy=?, updated_at=?
                    WHERE id='default'
                    """,
                    (tpl["report_type"], tpl["brief_text"], tpl["manual_strategy"], now),
                )
                conn.execute(
                    "UPDATE report_templates SET usage_count=usage_count+1, updated_at=? WHERE id=?",
                    (now, tid),
                )
                log_audit(
                    conn,
                    "template.apply",
                    f"调用报告模板：{tpl['name']}",
                    target_type="template",
                    target_id=tid,
                    detail={"report_type": tpl["report_type"], "brief_text": tpl["brief_text"]},
                )
                conn.commit()
                rep = assemble_live_report(conn)
            self._send_json({"ok": True, "template_id": tid, "template_name": tpl["name"], "report": rep})
            return

        if path == "/api/chat":
            text = body.get("text", "")
            mode = body.get("mode", "auto")
            target_entity_id = body.get("target_entity_id")
            occurred_date = body.get("occurred_date")
            with get_conn() as conn:
                # Default quick-note date into current report window end_date if today is outside window
                state = conn.execute("SELECT start_date, end_date FROM report_state WHERE id='default'").fetchone()
                today = now_iso()[:10]
                if not occurred_date and state and not (state["start_date"] <= today <= state["end_date"]):
                    occurred_date = state["end_date"]
                result = process_chat_input(
                    conn,
                    text=text,
                    mode=mode,
                    target_entity_id=target_entity_id,
                    occurred_date=occurred_date,
                )
                if result.get("kind") == "edit" and text.strip():
                    record_requirement(
                        conn,
                        text.strip(),
                        category="style",
                        source="chat",
                        meta={"slot": result.get("slot", ""), "entity": result.get("diff", {}).get("entity", "")},
                    )
                log_audit(
                    conn,
                    f"chat.{result.get('kind', 'input')}",
                    f"对话交互：{text.strip()[:40]}",
                    target_type="chat",
                    detail={"kind": result.get("kind", ""), "ok": result.get("ok", True)},
                )
                conn.commit()
                rep = assemble_live_report(conn)
            self._send_json({"ok": result.get("ok", True), "result": result, "report": rep})
            return

        if path == "/api/feedback/undo":
            fid = int(body.get("feedback_id", 0) or 0)
            with get_conn() as conn:
                res = undo_feedback(conn, fid)
                if res.get("ok"):
                    log_audit(conn, "feedback.undo", f"撤销反馈修改 #{fid}", target_type="feedback", target_id=str(fid))
                    conn.commit()
                rep = assemble_live_report(conn)
            self._send_json({"ok": res.get("ok", False), "result": res, "report": rep})
            return

        if path.startswith("/api/entities/") and path.endswith("/restore"):
            eid = unquote(path[len("/api/entities/"):-len("/restore")])
            with get_conn() as conn:
                conn.execute("UPDATE entities SET excluded=0, updated_at=? WHERE id=?", (now_iso(), eid))
                conn.commit()
                rep = assemble_live_report(conn)
            self._send_json({"ok": True, "report": rep})
            return

        if path == "/api/connectors/local_kb/scan":
            with get_conn() as conn:
                row = conn.execute("SELECT config_json FROM connector_configs WHERE id='local_kb'").fetchone()
                cfg = json.loads(row["config_json"] or "{}") if row else {}
                dirs = list(cfg.get("directories", []))
                new_dir = (body.get("add_directory") or "").strip()
                if new_dir and new_dir not in dirs:
                    dirs.append(new_dir)
                    cfg["directories"] = dirs
                    conn.execute(
                        "UPDATE connector_configs SET config_json=? WHERE id='local_kb'",
                        (json.dumps(cfg, ensure_ascii=False),),
                    )
                    conn.commit()
                res = scan_directories(conn, dirs)
                rep = assemble_live_report(conn)
            self._send_json({"ok": res["ok"], "result": res, "report": rep})
            return

        if path == "/api/connectors/wechat_export/scan":
            with get_conn() as conn:
                row = conn.execute("SELECT config_json FROM connector_configs WHERE id='wechat_export'").fetchone()
                cfg = json.loads(row["config_json"] or "{}") if row else {}
                dirs = list(cfg.get("directories", []))
                new_dir = (body.get("add_directory") or "").strip()
                if new_dir and new_dir not in dirs:
                    dirs.append(new_dir)
                    cfg["directories"] = dirs
                    conn.execute(
                        "UPDATE connector_configs SET config_json=? WHERE id='wechat_export'",
                        (json.dumps(cfg, ensure_ascii=False),),
                    )
                    conn.commit()
                res = sync_wechat_export_dirs(conn, dirs)
                rep = assemble_live_report(conn)
            self._send_json({"ok": res["ok"], "result": res, "report": rep})
            return

        if path == "/api/connectors/browser/extract":
            topic = (body.get("topic") or "").strip()
            entity_name = (body.get("entity_name") or "").strip() or None
            days = int(body.get("days", 30) or 30)
            with get_conn() as conn:
                res = import_browser_topic(conn, topic=topic, entity_name=entity_name, days=days)
                rep = assemble_live_report(conn)
            self._send_json({"ok": res["ok"], "result": res, "report": rep})
            return

        if path == "/api/connectors/cli/probe":
            with get_conn() as conn:
                res = probe_cli_ecosystem(conn)
            self._send_json(res)
            return

        if path == "/api/connectors/config":
            cid = (body.get("connector_id") or "").strip()
            if not cid:
                self._send_json({"ok": False, "error": "missing connector_id"}, 400)
                return
            with get_conn() as conn:
                ensure_connector_config(conn, cid, body.get("kind", "cli"), body.get("name", cid))
                row = conn.execute("SELECT enabled, config_json FROM connector_configs WHERE id=?", (cid,)).fetchone()
                cfg = json.loads(row["config_json"] or "{}") if row else {}
                if isinstance(body.get("config"), dict):
                    cfg.update(body["config"])
                enabled = int(bool(body["enabled"])) if "enabled" in body else (row["enabled"] if row else 1)
                conn.execute(
                    "UPDATE connector_configs SET enabled=?, config_json=? WHERE id=?",
                    (enabled, json.dumps(cfg, ensure_ascii=False), cid),
                )
                conn.commit()
            self._send_json({"ok": True, "connector_id": cid, "enabled": bool(enabled), "config": cfg})
            return

        if path == "/api/connectors/sync":
            with get_conn() as conn:
                st = conn.execute("SELECT start_date, end_date FROM report_state WHERE id='default'").fetchone()
                s_date = body.get("start_date") or (st["start_date"] if st else now_iso()[:10])
                e_date = body.get("end_date") or (st["end_date"] if st else now_iso()[:10])
                cid = (body.get("connector_id") or "").strip()
                if cid:
                    res = sync_connector(conn, cid, s_date, e_date)
                else:
                    cids = body.get("connector_ids")
                    res = sync_all_enabled_connectors(conn, s_date, e_date, connector_ids=cids)
                rep = assemble_live_report(conn)
            self._send_json({"ok": res.get("ok", True), "result": res, "report": rep})
            return

        if path == "/api/connectors/window_context/toggle":
            enabled = 1 if body.get("enabled") else 0
            with get_conn() as conn:
                conn.execute(
                    "UPDATE connector_configs SET enabled=?, last_status=?, last_message=? WHERE id='window_context'",
                    (
                        enabled,
                        "ready" if enabled else "disabled",
                        "已开启（仅在触发时记录前台应用与窗口标题，命中黑名单跳过）" if enabled else "已关闭",
                    ),
                )
                conn.commit()
            self._send_json({"ok": True, "enabled": bool(enabled)})
            return

        if path == "/api/connectors/window_context/capture":
            with get_conn() as conn:
                res = capture_window_snapshot(conn)
                rep = assemble_live_report(conn)
            self._send_json({"ok": res.get("ok", False), "result": res, "report": rep})
            return

        if path == "/api/sync/live":
            with get_conn() as conn:
                st = conn.execute("SELECT start_date, end_date FROM report_state WHERE id='default'").fetchone()
                s_date = body.get("start_date") or (st["start_date"] if st else now_iso()[:10])
                e_date = body.get("end_date") or (st["end_date"] if st else now_iso()[:10])
                res = run_live_sync(conn, s_date, e_date)
                rep = assemble_live_report(conn)
            self._send_json({"ok": True, "result": res, "report": rep})
            return

        if path == "/api/connectors/popo/sync":
            with get_conn() as conn:
                st = conn.execute("SELECT start_date, end_date FROM report_state WHERE id='default'").fetchone()
                s_date = body.get("start_date") or (st["start_date"] if st else now_iso()[:10])
                e_date = body.get("end_date") or (st["end_date"] if st else now_iso()[:10])
                res = collect_popo_live(conn, s_date, e_date)
                rep = assemble_live_report(conn)
            self._send_json({"ok": res.get("ok", False), "result": res, "report": rep})
            return

        if path == "/api/connectors/popo/login":
            import subprocess as _sp
            from connectors.popo.collector import find_popo_cli
            popo_bin = find_popo_cli()
            if not popo_bin:
                self._send_json({"ok": False, "detail": "未检测到 popo-cli，请先安装 https://cli.popo.netease.com/#install"})
                return
            try:
                proc = _sp.Popen([popo_bin, "auth", "login"], stdout=_sp.PIPE, stderr=_sp.PIPE, text=True)
                try:
                    out, err = proc.communicate(timeout=3.0)
                    msg = (err or out or "").strip()
                    if proc.returncode != 0:
                        hint = "（当前网络不在公司内网/VPN 白名单，请连接公司 VPN 后重试）" if "IP address is not allowed" in msg else ""
                        self._send_json({"ok": False, "detail": f"POPO 登录失败：{msg[:160]}{hint}"})
                    else:
                        self._send_json({"ok": True, "detail": msg[:160] or "POPO 登录成功，请点击「实时抓取 POPO」。"})
                except _sp.TimeoutExpired:
                    self._send_json({"ok": True, "detail": "已拉起 POPO 登录窗口，请在浏览器完成授权后回来点击「实时抓取 POPO」。"})
            except Exception as exc:
                self._send_json({"ok": False, "detail": f"拉起登录失败：{exc}"})
            return

        if path == "/api/llm/config":
            cfg = save_llm_config(
                provider=body.get("provider"),
                api_key=body.get("api_key"),
                base_url=body.get("base_url"),
                model=body.get("model"),
            )
            with get_conn() as conn:
                log_audit(
                    conn,
                    "llm.config_update",
                    f"更新大模型配置（{cfg['provider']} / {cfg['model']}）",
                    target_type="llm",
                    detail={"provider": cfg["provider"], "model": cfg["model"], "configured": cfg["configured"]},
                )
                conn.commit()
            self._send_json({"ok": True, "llm": cfg})
            return

        if path == "/api/settings":
            with get_conn() as conn:
                if "onboarding_completed" in body:
                    set_setting(conn, "onboarding_completed", bool(body["onboarding_completed"]))
                if "tour_completed" in body:
                    set_setting(conn, "tour_completed", bool(body["tour_completed"]))
                if "report_prefs" in body and isinstance(body["report_prefs"], dict):
                    cur_p = get_setting(conn, "report_prefs", {})
                    cur_p.update(body["report_prefs"])
                    set_setting(conn, "report_prefs", cur_p)
                if "llm" in body and isinstance(body["llm"], dict):
                    cur_l = get_setting(conn, "llm_config", {})
                    incoming = body["llm"]
                    for k in ("provider", "base_url", "model"):
                        if k in incoming:
                            cur_l[k] = str(incoming[k] or "").strip()
                    if "api_key" in incoming and incoming["api_key"] is not None:
                        new_k = str(incoming["api_key"]).strip()
                        if new_k != "":
                            cur_l["api_key"] = new_k
                        elif incoming.get("clear_key"):
                            cur_l["api_key"] = ""
                    set_setting(conn, "llm_config", cur_l)
                    save_llm_config(
                        provider=cur_l.get("provider"),
                        api_key=cur_l.get("api_key"),
                        base_url=cur_l.get("base_url"),
                        model=cur_l.get("model"),
                    )
                if "sources" in body and isinstance(body["sources"], dict):
                    src = body["sources"]
                    selected = list(src.get("selected", []))
                    local_scopes = list(src.get("local_scopes", ["desktop", "documents"]))
                    local_topics = str(src.get("local_topics") or "").strip()
                    set_setting(conn, "sources_selection", {
                        "selected": selected,
                        "permission_granted": bool(src.get("permission_granted", False)),
                        "local_scopes": local_scopes,
                        "local_topics": local_topics,
                    })
                    # Sync connector enabled states & directories
                    conn.execute("UPDATE connector_configs SET enabled=? WHERE id='popo_cli'", (1 if "popo_cli" in selected else 0,))
                    conn.execute("UPDATE connector_configs SET enabled=? WHERE id='local_kb'", (1 if "local_kb" in selected else 0,))
                    conn.execute("UPDATE connector_configs SET enabled=? WHERE id='wechat_export'", (1 if "wechat_export" in selected else 0,))
                    conn.execute("UPDATE connector_configs SET enabled=? WHERE id='browser_history'", (1 if "browser_history" in selected else 0,))
                    ext_any = any(x in selected for x in ("feishu_cli", "dingtalk_cli", "wecom_cli"))
                    conn.execute("UPDATE connector_configs SET enabled=? WHERE id='ext_cli_mcp'", (1 if ext_any else 0,))

                    home = Path.home()
                    scope_map = {
                        "desktop": [home / "Desktop"],
                        "documents": [home / "Documents"],
                        "downloads": [home / "Downloads"],
                        "projects": [home / "Projects", home / "workspace", home / "orca" / "projects"],
                    }
                    auto_dirs = [str(p) for sc in local_scopes for p in scope_map.get(sc, []) if p.exists()]
                    explicit_dirs = [str(d).strip() for d in (src.get("local_kb_dirs") or []) if str(d).strip()]
                    merged_dirs = list(dict.fromkeys(explicit_dirs + auto_dirs))
                    topic_list = [t.strip() for t in re.split(r"[,，、;；\s]+", local_topics) if t.strip()]

                    row = conn.execute("SELECT config_json FROM connector_configs WHERE id='local_kb'").fetchone()
                    cfg = json.loads(row["config_json"] or "{}") if row else {}
                    if merged_dirs:
                        cfg["directories"] = merged_dirs
                    cfg["scopes"] = local_scopes
                    cfg["topics"] = topic_list
                    conn.execute("UPDATE connector_configs SET config_json=? WHERE id='local_kb'", (json.dumps(cfg, ensure_ascii=False),))

                    if topic_list:
                        b_row = conn.execute("SELECT config_json FROM connector_configs WHERE id='browser_history'").fetchone()
                        b_cfg = json.loads(b_row["config_json"] or "{}") if b_row else {}
                        b_cfg["topics"] = topic_list
                        conn.execute("UPDATE connector_configs SET config_json=? WHERE id='browser_history'", (json.dumps(b_cfg, ensure_ascii=False),))

                    if isinstance(src.get("wechat_dirs"), list):
                        row = conn.execute("SELECT config_json FROM connector_configs WHERE id='wechat_export'").fetchone()
                        cfg = json.loads(row["config_json"] or "{}") if row else {}
                        cfg["directories"] = [str(d).strip() for d in src["wechat_dirs"] if str(d).strip()]
                        conn.execute("UPDATE connector_configs SET config_json=? WHERE id='wechat_export'", (json.dumps(cfg, ensure_ascii=False),))
                conn.commit()
            self._send_json({"ok": True})
            return

        if path == "/api/llm/test":
            import time as _time
            import urllib.error as _uerr
            import urllib.request as _ureq
            if not any(body.get(k) for k in ("base_url", "api_key", "model", "provider")):
                with get_conn() as conn:
                    saved_llm = get_setting(conn, "llm_config", {})
                if not saved_llm.get("base_url"):
                    self._send_json(test_llm_connection())
                    return
            else:
                with get_conn() as conn:
                    saved_llm = get_setting(conn, "llm_config", {})
            base_url = str(body.get("base_url") or saved_llm.get("base_url") or "").strip().rstrip("/")
            api_key = str(body.get("api_key") or saved_llm.get("api_key") or "").strip()
            model = str(body.get("model") or saved_llm.get("model") or "").strip()
            provider = str(body.get("provider") or saved_llm.get("provider") or "openai").strip()
            if not base_url:
                self._send_json({"ok": False, "detail": "请先填写 API Base URL"})
                return
            if provider != "ollama" and not api_key:
                self._send_json({"ok": False, "detail": "请先填写 API Key"})
                return
            t0 = _time.time()
            try:
                endpoint = f"{base_url}/chat/completions"
                payload = json.dumps({
                    "model": model or "gpt-4o-mini",
                    "messages": [{"role": "user", "content": "hi"}],
                    "max_tokens": 5,
                }).encode("utf-8")
                headers = {"Content-Type": "application/json"}
                if api_key:
                    headers["Authorization"] = f"Bearer {api_key}"
                req = _ureq.Request(endpoint, data=payload, headers=headers, method="POST")
                with _ureq.urlopen(req, timeout=12) as resp:
                    _ = resp.read()
                    ms = int((_time.time() - t0) * 1000)
                    self._send_json({"ok": True, "latency_ms": ms, "detail": f"连接成功（{ms}ms · {model or 'default'}）"})
            except _uerr.HTTPError as he:
                err_body = ""
                try:
                    err_body = he.read().decode("utf-8", errors="ignore")[:180]
                except Exception:
                    pass
                self._send_json({"ok": False, "detail": f"接口返回 HTTP {he.code}：{err_body or he.reason}"})
            except Exception as exc:
                self._send_json({"ok": False, "detail": f"连接失败：{exc}"})
            return

        if path == "/api/system/pick-directory":
            import subprocess as _sp
            try:
                proc = _sp.run(
                    ["osascript", "-e", 'POSIX path of (choose folder with prompt "选择工作文件夹")'],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    self._send_json({"ok": True, "path": proc.stdout.strip().rstrip("/")})
                else:
                    self._send_json({"ok": False, "cancelled": True, "path": ""})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)})
            return

        if path == "/api/entities/reorder":
            eids = body.get("entity_ids") or []
            if not isinstance(eids, list):
                self._send_json({"ok": False, "error": "entity_ids must be a list"}, 400)
                return
            with get_conn() as conn:
                total = len(eids)
                for idx, eid in enumerate(eids):
                    rank = (total - idx) * 10
                    conn.execute(
                        "UPDATE entities SET pinned_rank=?, updated_at=? WHERE id=?",
                        (rank, now_iso(), str(eid)),
                    )
                conn.commit()
                rep = assemble_live_report(conn)
            self._send_json({"ok": True, "report": rep})
            return

        if path == "/api/entities/cleanup-noise":
            with get_conn() as conn:
                rows = conn.execute("SELECT id, name FROM entities WHERE excluded=0").fetchall()
                cleaned = []
                for r in rows:
                    if is_travel_or_logistics_noise(r["name"]):
                        conn.execute("UPDATE entities SET excluded=1, updated_at=? WHERE id=?", (now_iso(), r["id"]))
                        cleaned.append(r["name"])
                conn.commit()
                rep = assemble_live_report(conn)
            self._send_json({"ok": True, "cleaned": cleaned, "count": len(cleaned), "report": rep})
            return

        if path == "/api/data/clear":
            if DB_PATH.exists():
                DB_PATH.unlink()
            init_db()
            with get_conn() as conn:
                rep = assemble_live_report(conn)
            self._send_json({"ok": True, "report": rep})
            return

        if path == "/api/memory/ask":
            q = (body.get("question") or "").strip()
            with get_conn() as conn:
                rows = conn.execute(
                    """
                    SELECT w.*, e.name AS entity_name, e.status AS entity_status, e.aliases_json
                    FROM work_events w
                    JOIN entities e ON e.id = w.entity_id
                    ORDER BY w.occurred_at DESC
                    """
                ).fetchall()
                q_low = q.lower()
                # Match by entity name, alias, or content tokens
                hits = []
                for r in rows:
                    aliases = " ".join(json.loads(r["aliases_json"] or "[]"))
                    hay = f"{r['entity_name']} {aliases} {r['content']} {r['raw_excerpt']} {r['source_ref']}".lower()
                    tokens = [t for t in q_low.replace("？", " ").replace("?", " ").replace("的", " ").split() if len(t) >= 2]
                    # Also match Chinese bigrams from question
                    score = 0
                    if r["entity_name"].lower() in q_low:
                        score += 5
                    for a in json.loads(r["aliases_json"] or "[]"):
                        if len(a) >= 2 and a.lower() in q_low:
                            score += 4
                    if "未闭环" in q_low or "风险" in q_low or "卡" in q_low:
                        if r["event_type"] == "risk" and r["status"] == "open":
                            score += 4
                    if "下周" in q_low or "计划" in q_low or "下步" in q_low:
                        if r["event_type"] == "next_step":
                            score += 4
                    for tok in tokens:
                        if tok in hay:
                            score += 2
                    if score == 0 and len(q_low) >= 2:
                        for i in range(0, len(q_low) - 1):
                            bg = q_low[i : i + 2]
                            if bg.strip() and bg in hay:
                                score += 1
                    if score > 0:
                        hits.append((score, dict(r)))
                hits.sort(key=lambda x: (x[0], x[1]["occurred_at"]), reverse=True)
                top = [h[1] for h in hits[:6]]
                if top:
                    lines = [f"找到 {len(top)} 条相关记录：\n"]
                    cites = []
                    for idx, ev in enumerate(top, 1):
                        src_lbl = SOURCE_LABELS.get(ev["source"], ev["source"])
                        lines.append(
                            f"{idx}. **{ev['occurred_at'][:10]} · {ev['entity_name']}**：{ev['content']}"
                        )
                        c = f"{ev['entity_name']} · {ev['source_ref'] or src_lbl} · {ev['occurred_at'][:10]}"
                        if c not in cites:
                            cites.append(c)
                    answer = "\n".join(lines)
                else:
                    answer = f"暂未找到与「{q}」相关的记录。"
                    cites = []
            self._send_json({"ok": True, "answer": answer, "cites": cites, "matched_count": len(top)})
            return

        self._send_json({"error": f"Unknown POST route: {path}"}, 404)


def run_server(host: Optional[str] = None, port: Optional[int] = None) -> None:
    bind_host = host or os.environ.get("BRIEFDESK_HOST", "127.0.0.1")
    bind_port = port if port is not None else int(os.environ.get("BRIEFDESK_PORT", "8234"))
    init_db()
    httpd = ThreadingHTTPServer((bind_host, bind_port), ReportV2Handler)
    print(f"✓ BriefDesk 工作汇报台已启动: http://{bind_host}:{bind_port}")
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
        httpd.server_close()


if __name__ == "__main__":
    p = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("BRIEFDESK_PORT", "8234"))
    run_server(port=p)
