"""Deterministic SQL aggregation, mechanical-memory carryover, and Live Report assembly."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from engine.checker import run_quality_checks, sanitize_body_text
from engine.llm import get_llm_public_config
from engine.llm_client import get_llm_status, is_travel_or_logistics_noise, llm_synthesize_card
from engine.rollup import compute_multi_horizon_rollup

SOURCE_LABELS = {
    "popo_im": "POPO 群消息",
    "popo_doc": "POPO 文档",
    "popo_task": "POPO 任务",
    "popo_calendar": "POPO 日历",
    "lark_cli": "飞书 CLI",
    "dws_cli": "钉钉 dws",
    "wecom_cli": "企微 CLI",
    "local_git": "本地 Git",
    "github_cli": "GitHub CLI",
    "glab_cli": "GitLab CLI",
    "gws_cli": "Google Workspace",
    "m365_cli": "Microsoft 365",
    "himalaya_cli": "通用邮件",
    "acli": "Jira / Confluence",
    "linear_cli": "Linear CLI",
    "notion_ntn": "Notion CLI",
    "todoist_cli": "Todoist CLI",
    "agent_logs": "AI Agent 轨迹",
    "mcp_bridge": "MCP 桥接",
    "wechat_local": "微信通道",
    "local_kb": "本地知识库",
    "browser": "浏览器调研",
    "quick_note": "速记回填",
    "window_context": "端侧窗口",
}

EVENT_TYPE_LABELS = {
    "fact": "进展事实",
    "deliverable": "交付产出",
    "meeting": "会议沟通",
    "risk": "未闭环项",
    "next_step": "下步计划",
}


def parse_ymd(s: str) -> datetime:
    return datetime.strptime(s[:10], "%Y-%m-%d")


def extract_brief_keywords(brief_text: str) -> List[str]:
    if not brief_text.strip():
        return []
    # Remove common filler phrases and split by punctuation / conjunctions
    cleaned = re.sub(
        r"(?:重点(?:突出|写|讲|关注)?|弱化|优先(?:展示)?|领导(?:最近)?关注|汇报|工作|以及|还有|一下|内容|方向|相关)",
        " ",
        brief_text,
    )
    tokens = re.split(r"[\s,，、；;。与和及/]+", cleaned)
    return [t.strip() for t in tokens if len(t.strip()) >= 2]


def build_carryover_check(
    conn: sqlite3.Connection,
    start_date: str,
    end_date: str,
) -> List[Dict[str, Any]]:
    """Memory Pass: compare prior-window next_steps against current-window outcomes."""
    dt_start = parse_ymd(start_date)
    dt_end = parse_ymd(end_date)
    span_days = max(7, (dt_end - dt_start).days + 1)
    prev_start = (dt_start - timedelta(days=span_days)).strftime("%Y-%m-%d 00:00:00")
    curr_start = f"{start_date} 00:00:00"
    curr_end = f"{end_date} 23:59:59"

    prior_plans = conn.execute(
        """
        SELECT w.id, w.entity_id, e.name AS entity_name, w.content, w.occurred_at
        FROM work_events w
        JOIN entities e ON e.id = w.entity_id
        WHERE w.event_type = 'next_step'
          AND w.occurred_at >= ? AND w.occurred_at < ?
          AND e.excluded = 0
        ORDER BY w.occurred_at DESC
        LIMIT 8
        """,
        (prev_start, curr_start),
    ).fetchall()

    results: List[Dict[str, Any]] = []
    seen_entities = set()
    for p in prior_plans:
        if p["entity_id"] in seen_entities:
            continue
        seen_entities.add(p["entity_id"])
        curr_ev = conn.execute(
            """
            SELECT event_type, content, occurred_at
            FROM work_events
            WHERE entity_id = ? AND occurred_at BETWEEN ? AND ?
              AND event_type IN ('deliverable', 'fact', 'meeting')
            ORDER BY occurred_at DESC
            """,
            (p["entity_id"], curr_start, curr_end),
        ).fetchall()
        has_deliv = any(r["event_type"] == "deliverable" for r in curr_ev)
        if has_deliv:
            state = "已兑现"
            evidence_note = sanitize_body_text(curr_ev[0]["content"])
        elif curr_ev:
            state = "推进中"
            evidence_note = sanitize_body_text(curr_ev[0]["content"])
        else:
            state = "待跟进"
            evidence_note = "本期窗口内尚未记录对应完成事件"
        results.append(
            {
                "entity_id": p["entity_id"],
                "entity_name": p["entity_name"],
                "prior_plan": sanitize_body_text(p["content"]),
                "planned_at": p["occurred_at"][:10],
                "state": state,
                "current_note": evidence_note,
            }
        )
    return results


def query_window_metrics(
    conn: sqlite3.Connection,
    start_ts: str,
    end_ts: str,
) -> Dict[str, int]:
    row = conn.execute(
        """
        SELECT
            COUNT(DISTINCT e.id) AS active_entities,
            SUM(CASE WHEN w.event_type='deliverable' THEN 1 ELSE 0 END) AS deliverables,
            SUM(CASE WHEN w.event_type='meeting' THEN 1 ELSE 0 END) AS meetings,
            SUM(CASE WHEN w.event_type='risk' AND w.status='open' THEN 1 ELSE 0 END) AS open_risks,
            COUNT(w.id) AS total_events
        FROM work_events w
        JOIN entities e ON e.id = w.entity_id
        WHERE w.occurred_at BETWEEN ? AND ?
          AND e.excluded = 0
        """,
        (start_ts, end_ts),
    ).fetchone()
    return {
        "active_entities": row["active_entities"] or 0,
        "deliverables": row["deliverables"] or 0,
        "meetings": row["meetings"] or 0,
        "open_risks": row["open_risks"] or 0,
        "total_events": row["total_events"] or 0,
    }


def condense_sentences(items: List[str], max_items: int = 3, max_chars: int = 160) -> str:
    cleaned = []
    seen = set()
    for it in items:
        s = sanitize_body_text(it)
        if not s or s in seen:
            continue
        seen.add(s)
        cleaned.append(s)
        if len(cleaned) >= max_items:
            break
    joined = "；".join(cleaned)
    if len(joined) > max_chars:
        joined = joined[: max_chars - 1].rstrip("；;，, ") + "。"
    return joined


def assemble_live_report(
    conn: sqlite3.Connection,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    report_type: Optional[str] = None,
    brief_text: Optional[str] = None,
) -> Dict[str, Any]:
    """Assemble the complete live report JSON directly from SQLite timeline events."""
    state = dict(conn.execute("SELECT * FROM report_state WHERE id='default'").fetchone())
    s_date = start_date or state["start_date"]
    e_date = end_date or state["end_date"]
    r_type = report_type or state["report_type"]
    b_text = state["brief_text"] if brief_text is None else brief_text
    manual_strategy = state.get("manual_strategy", "")
    overrides = json.loads(state.get("card_overrides_json") or "{}")

    start_ts = f"{s_date} 00:00:00"
    end_ts = f"{e_date} 23:59:59"

    dt_s = parse_ymd(s_date)
    dt_e = parse_ymd(e_date)
    span_days = max(1, (dt_e - dt_s).days + 1)
    prev_end_dt = dt_s - timedelta(days=1)
    prev_start_dt = prev_end_dt - timedelta(days=span_days - 1)

    metrics = query_window_metrics(conn, start_ts, end_ts)
    prev_metrics = query_window_metrics(
        conn,
        prev_start_dt.strftime("%Y-%m-%d 00:00:00"),
        prev_end_dt.strftime("%Y-%m-%d 23:59:59"),
    )
    deltas = {
        k: metrics[k] - prev_metrics.get(k, 0)
        for k in ("active_entities", "deliverables", "meetings", "open_risks")
    }

    rows = conn.execute(
        """
        SELECT w.*, e.name AS entity_name, e.aliases_json, e.status AS entity_status,
               e.pinned_rank, e.excluded, e.manual_summary
        FROM work_events w
        JOIN entities e ON e.id = w.entity_id
        WHERE w.occurred_at BETWEEN ? AND ?
          AND e.excluded = 0
        ORDER BY w.occurred_at DESC
        """,
        (start_ts, end_ts),
    ).fetchall()

    # Group events by entity
    grouped: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        eid = r["entity_id"]
        if eid not in grouped:
            grouped[eid] = {
                "entity_id": eid,
                "entity_name": r["entity_name"],
                "aliases": json.loads(r["aliases_json"] or "[]"),
                "entity_status": r["entity_status"],
                "pinned_rank": r["pinned_rank"],
                "manual_summary": r["manual_summary"],
                "events": [],
            }
        grouped[eid]["events"].append(dict(r))

    brief_kws = extract_brief_keywords(b_text)
    cards: List[Dict[str, Any]] = []
    all_next_steps: List[Dict[str, str]] = []
    overview_rows: List[Dict[str, Any]] = []

    for eid, grp in grouped.items():
        evs = grp["events"]
        facts_list: List[str] = []
        deliv_list: List[str] = []
        meet_list: List[str] = []
        next_list: List[str] = []
        open_risks: List[str] = []
        sources_set = []

        timeline_ev: List[Dict[str, str]] = []
        raw_ev: List[Dict[str, str]] = []
        data_ev: List[Dict[str, str]] = []

        for ev in sorted(evs, key=lambda x: x["occurred_at"]):
            src_label = SOURCE_LABELS.get(ev["source"], ev["source"])
            if src_label not in sources_set:
                sources_set.append(src_label)

            et = ev["event_type"]
            if et == "deliverable":
                deliv_list.append(ev["content"])
            elif et == "fact":
                facts_list.append(ev["content"])
            elif et == "meeting":
                meet_list.append(ev["content"])
            elif et == "next_step" and ev["status"] != "done":
                next_list.append(ev["content"])
            elif et == "risk" and ev["status"] == "open":
                open_risks.append(sanitize_body_text(ev["content"]))

            # 3-layer evidence placement
            timeline_ev.append(
                {
                    "date": ev["occurred_at"][5:16],
                    "type": EVENT_TYPE_LABELS.get(et, et),
                    "text": ev["content"],
                    "source": src_label,
                }
            )
            if ev["evidence_layer"] == "data" or ev["source"] in ("local_kb", "browser", "popo_doc", "popo_task", "popo_calendar"):
                data_ev.append(
                    {
                        "date": ev["occurred_at"][5:16],
                        "source_ref": ev["source_ref"] or src_label,
                        "excerpt": ev["raw_excerpt"],
                    }
                )
            else:
                raw_ev.append(
                    {
                        "date": ev["occurred_at"][5:16],
                        "actor": ev["actor"],
                        "source_ref": ev["source_ref"] or src_label,
                        "excerpt": ev["raw_excerpt"],
                    }
                )

        # Build structured weekly-report fields: summary + sub_progress + open_items + next_steps
        card_override = overrides.get(eid, {})
        condensed_mode = bool(card_override.get("condensed"))
        max_sub = 2 if condensed_mode else 5

        sub_progress: List[Dict[str, str]] = []
        seen_sub_keys = set()
        # Balanced mix: up to 3 deliverables + 2 progress facts + 1 meeting
        quotas = [("交付", deliv_list, 2 if condensed_mode else 3), ("进展", facts_list, 1 if condensed_mode else 2), ("会议", meet_list, 1)]
        for tag, pool, limit in quotas:
            added_for_tag = 0
            for raw_item in reversed(pool):
                s = sanitize_body_text(raw_item)
                key = re.sub(r"[\s，,。：:；;\"'《》\[\]()（）]+", "", s)[:22]
                if not s or len(key) < 4 or key in seen_sub_keys:
                    continue
                seen_sub_keys.add(key)
                sub_progress.append({"tag": tag, "text": s[:120]})
                added_for_tag += 1
                if added_for_tag >= limit or len(sub_progress) >= max_sub:
                    break
            if len(sub_progress) >= max_sub:
                break

        next_steps_clean: List[str] = []
        seen_next_keys = set()
        for ns in reversed(next_list):
            s = sanitize_body_text(ns)
            key = re.sub(r"[\s，,。：:；;\"'《》\[\]()（）]+", "", s)[:22]
            if not s or len(key) < 4 or key in seen_next_keys:
                continue
            seen_next_keys.add(key)
            next_steps_clean.append(s[:130])
            if len(next_steps_clean) >= 3:
                break

        combined_facts = deliv_list + facts_list + meet_list
        if card_override.get("status_line"):
            status_line = sanitize_body_text(card_override["status_line"])
        else:
            parts = [grp["entity_status"]]
            if deliv_list:
                parts.append(f"{len(deliv_list)} 项交付")
            if len(sub_progress) > len(deliv_list):
                parts.append(f"{len(sub_progress)} 项进展")
            if open_risks:
                parts.append(f"{len(open_risks)} 项待闭环")
            status_line = " · ".join(parts)

        # Crisp 1-sentence executive summary for quick-scan & card top
        llm_synth = None
        if not card_override.get("facts") and len(combined_facts) >= 2:
            llm_synth = llm_synthesize_card(grp["entity_name"], combined_facts[:12], report_type=r_type)

        if card_override.get("facts"):
            summary_text = sanitize_body_text(card_override["facts"])
        elif llm_synth and llm_synth.get("summary"):
            summary_text = sanitize_body_text(llm_synth["summary"])[:96]
        elif sub_progress:
            summary_text = sub_progress[0]["text"]
            if len(sub_progress) > 1 and len(summary_text) < 55:
                summary_text = f"{summary_text}；{sub_progress[1]['text']}"
            if len(summary_text) > 92:
                summary_text = summary_text[:91].rstrip("；;，, ") + "…"
        else:
            summary_text = "本期暂无新增进展记录"

        facts_text = (
            sanitize_body_text(card_override["facts"])
            if card_override.get("facts")
            else (
                sanitize_body_text(llm_synth["facts"])[:210]
                if llm_synth and llm_synth.get("facts")
                else condense_sentences(combined_facts, max_items=1 if condensed_mode else 3, max_chars=120 if condensed_mode else 210)
            )
        )
        if not facts_text:
            facts_text = "本期暂无新增交付产出记录"

        next_text = (
            sanitize_body_text(card_override["next_step"])
            if card_override.get("next_step")
            else condense_sentences(next_steps_clean, max_items=2, max_chars=150)
        )
        if not next_text:
            next_text = "暂未提取到明确下步计划，可在左侧直接补充"

        # Brief matching score
        searchable = f"{grp['entity_name']} {' '.join(grp['aliases'])} {facts_text}".lower()
        brief_hits = [kw for kw in brief_kws if kw.lower() in searchable]
        brief_score = len(brief_hits)

        latest_at = evs[0]["occurred_at"]
        card = {
            "entity_id": eid,
            "entity_name": grp["entity_name"],
            "entity_status": grp["entity_status"],
            "pinned_rank": grp["pinned_rank"],
            "brief_matched": brief_score > 0,
            "brief_hits": brief_hits,
            "condensed": condensed_mode,
            "status_line": status_line,
            "summary": summary_text,
            "sub_progress": sub_progress,
            "facts": facts_text,
            "next_step": next_text,
            "next_steps": next_steps_clean,
            "open_items": open_risks,
            "sources": sources_set,
            "event_count": len(evs),
            "latest_at": latest_at,
            "evidence_total": len(timeline_ev),
            "evidence": {
                "timeline": timeline_ev,
                "raw_records": raw_ev,
                "data_records": data_ev,
            },
            "_sort_key": (
                grp["pinned_rank"],
                1 if brief_score > 0 else 0,
                brief_score,
                len(deliv_list) * 2 + len(sub_progress) + len(next_steps_clean),
                latest_at,
            ),
        }
        cards.append(card)

    # Sort: pinned first -> Brief matched -> most recently updated
    cards.sort(key=lambda c: c["_sort_key"], reverse=True)
    for idx, c in enumerate(cards, start=1):
        c["index"] = idx
        c.pop("_sort_key", None)
        overview_rows.append(
            {
                "index": idx,
                "entity_id": c["entity_id"],
                "entity_name": c["entity_name"],
                "status": c["entity_status"],
                "open_count": len(c["open_items"]),
                "event_count": c["event_count"],
                "sources": " / ".join(c["sources"][:3]),
                "latest_at": c["latest_at"][:16],
                "brief_matched": c["brief_matched"],
            }
        )
        if c["next_steps"]:
            all_next_steps.append(
                {
                    "entity_id": c["entity_id"],
                    "entity_name": c["entity_name"],
                    "plan": "；".join(c["next_steps"][:2]),
                }
            )

    carryover = build_carryover_check(conn, s_date, e_date)

    # Overall highlights (deterministic top 3 deliverables / facts)
    highlights = [
        f"{c['entity_name']}：{c['facts'].split('；')[0]}"
        for c in cards[:4]
        if c.get("facts")
    ]

    type_titles = {
        "weekly": "工作周报",
        "monthly": "月度工作复盘",
        "quarterly": "季度工作总结",
        "annual": "年度工作复盘",
        "project": "项目专项汇报",
    }

    rollup_granularity = r_type if r_type in ("weekly", "monthly", "quarterly", "annual") else "weekly"
    rollup_data = compute_multi_horizon_rollup(conn, rollup_granularity, s_date, e_date)
    active_reqs = [
        {
            "id": r["id"],
            "title": r["title"],
            "category": r["category"],
            "content": r["content"],
            "usage_count": r["usage_count"],
        }
        for r in conn.execute(
            "SELECT id, title, category, content, usage_count FROM report_requirements WHERE active=1 ORDER BY usage_count DESC, updated_at DESC LIMIT 20"
        ).fetchall()
    ]
    tpl_count = conn.execute("SELECT COUNT(*) FROM report_templates").fetchone()[0]

    report: Dict[str, Any] = {
        "title": type_titles.get(r_type, "工作汇报"),
        "report_type": r_type,
        "start_date": s_date,
        "end_date": e_date,
        "span_days": span_days,
        "brief_text": b_text,
        "brief_keywords": brief_kws,
        "manual_strategy": manual_strategy,
        "metrics": metrics,
        "deltas": deltas,
        "highlights": highlights,
        "carryover": carryover,
        "rollup": rollup_data,
        "llm_status": get_llm_status(),
        "overview_rows": overview_rows,
        "cards": cards,
        "next_plans": all_next_steps,
        "active_requirements": active_reqs,
        "templates_count": tpl_count,
        "llm": get_llm_public_config(),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    report["checker"] = run_quality_checks(conn, report)
    return report
