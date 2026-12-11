"""Two-stage RawRecord -> WorkEvent + Entity-Relation Graph + Cross-Source Task Ledger pipeline.

Stage 1 (Default, zero-dependency, deterministic):
  - Maps structured fields from CLI/Local RawRecords into canonical entities, relations, tasks, and work_events.
  - Resolves cross-source actor & project identities via entity_identity_bindings.
  - Extracts OWNS / PARTICIPATES_IN / SERVES_CUSTOMER / COLLABORATES_WITH / DELIVERED / BLOCKS edges.
Stage 2 (Optional LLM enhancement when AI_REPORT_LLM_API_KEY is configured):
  - Enriches unstructured text with implicit entities, relations, and action items while preserving raw_record_id.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import urllib.request
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from backend.db import (
    bind_entity_identity,
    get_or_create_entity,
    insert_work_event,
    resolve_entity_by_identity,
    upsert_entity_relation,
    upsert_task,
)
from engine.llm_client import call_llm_json, is_travel_or_logistics_noise

RISK_RE = re.compile(r"(?:卡点|阻塞|风险|延期|未闭环|报错|超时|失败|待解决|瓶颈)")
NEXT_RE = re.compile(r"(?:下一步|下周|待办|计划|预计|需要跟进|安排|todo|TODO)")
CUSTOMER_RE = re.compile(r"([\u4e00-\u9fa5]{2,8}(?:陶瓷|科技|集团|银行|汽车|医疗|电子|钢铁|电工|保险|公司|证券|通信|能源))")


def _normalize_task_status(raw_status: str, due_at: str = "") -> str:
    s = (raw_status or "").strip().lower()
    if s in ("done", "closed", "completed", "merged", "resolved", "已完成", "1", "true"):
        return "done"
    if s in ("cancelled", "canceled", "wontfix", "已取消"):
        return "cancelled"
    if s in ("blocked", "阻塞", "卡点"):
        return "blocked"
    if s in ("in_progress", "doing", "active", "进行中", "review"):
        return "in_progress"
    if due_at:
        now_s = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if due_at[:10] < now_s[:10]:
            return "overdue"
    return "open"


def _resolve_project_entity(
    conn: sqlite3.Connection,
    connector_id: str,
    container_name: str,
    title: str,
    body: str,
) -> Dict[str, Any]:
    # 1. Exact identity binding by container
    if container_name:
        bound = resolve_entity_by_identity(conn, connector_id, f"container:{container_name}")
        if bound:
            return bound

    # 2. Match against existing entities/aliases in container/title/body
    probe_text = f"{container_name} {title} {body[:200]}".lower()
    rows = conn.execute("SELECT * FROM entities WHERE category IN ('project', 'customer', 'repo', 'product')").fetchall()
    best: Optional[Dict[str, Any]] = None
    best_len = 0
    for r in rows:
        cands = [r["name"]] + json.loads(r["aliases_json"] or "[]")
        for c in cands:
            c = c.strip()
            if len(c) >= 2 and c.lower() in probe_text and len(c) > best_len:
                best = dict(r)
                best_len = len(c)
    if best:
        if container_name:
            bind_entity_identity(conn, best["id"], connector_id, f"container:{container_name}", container_name, 0.9)
        return best

    # 3. Create new project/repo entity from container_name or title
    cat = "repo" if connector_id in ("local_git", "github_cli", "glab_cli") else "project"
    name = (container_name or title[:20] or connector_id).strip()[:28]
    ent = get_or_create_entity(conn, name, category=cat, status="推进中")
    if container_name:
        bind_entity_identity(conn, ent["id"], connector_id, f"container:{container_name}", container_name, 1.0)
    return ent


def _resolve_person_entity(
    conn: sqlite3.Connection,
    connector_id: str,
    actor_name: str,
    actor_external_id: str,
) -> Optional[Dict[str, Any]]:
    name = (actor_name or "").strip()
    if not name or name in ("未知", "系统", "bot"):
        return None
    if actor_external_id:
        bound = resolve_entity_by_identity(conn, connector_id, f"user:{actor_external_id}")
        if bound:
            return bound
    ent = get_or_create_entity(conn, name, category="person", status="协作成员")
    # Exclude person entities from main project report cards by default (they live in the Entity Graph!)
    conn.execute("UPDATE entities SET excluded=1 WHERE id=? AND category='person'", (ent["id"],))
    if actor_external_id:
        bind_entity_identity(conn, ent["id"], connector_id, f"user:{actor_external_id}", name, 1.0)
    return ent


def _optional_llm_extract(title: str, body: str) -> Optional[Dict[str, Any]]:
    """Optional DeepSeek / OpenAI-compatible semantic extractor via unified engine.llm_client."""
    if len(body) < 25:
        return None
    sys_p = (
        "从工作记录中抽取 JSON：{\"is_logistics_noise\": bool, \"customers\": [str], \"risks\": [str], \"action_items\": [str]}。"
        "注意：火车票/机票/酒店/打车等纯差旅后勤信息属于过程参数，设 is_logistics_noise=true，不要将其作为工作任务。"
    )
    ok, data, _ = call_llm_json(sys_p, f"标题：{title}\n正文：{body[:600]}", timeout=12)
    return data if ok and isinstance(data, dict) else None


def process_pending_raw_records(conn: sqlite3.Connection, limit: int = 300) -> Dict[str, Any]:
    """Process unprocessed raw_records into work_events, entity_relations, and tasks."""
    rows = conn.execute(
        "SELECT * FROM raw_records WHERE processed_version = 0 ORDER BY occurred_at ASC LIMIT ?",
        (limit,),
    ).fetchall()

    stats = {"processed": 0, "events_added": 0, "tasks_upserted": 0, "relations_upserted": 0}
    for r in rows:
        cid = r["connector_id"]
        kind = r["record_kind"]
        occ = r["occurred_at"]
        title = (r["title"] or "").strip()
        body = (r["body"] or title).strip()
        structured = json.loads(r["structured_json"] or "{}")

        # Skip pure travel/logistics calendar records (train tickets, flights, hotels are NOT standalone projects/tasks)
        if kind == "meeting" and is_travel_or_logistics_noise(f"{title} {body}"):
            conn.execute("UPDATE raw_records SET processed_version = 1 WHERE id=?", (r["id"],))
            stats["processed"] += 1
            continue

        proj_ent = _resolve_project_entity(conn, cid, r["container_name"], title, body)
        person_ent = _resolve_person_entity(conn, cid, r["actor_name"], r["actor_external_id"])

        # Determine event_type & status
        ev_type = "fact"
        ev_status = "done"
        if kind == "code_change":
            ev_type = "deliverable"
            ev_status = "done"
        elif kind == "doc":
            ev_type = "deliverable"
            ev_status = "done"
        elif kind == "meeting":
            ev_type = "meeting"
            ev_status = "done"
        elif kind == "task":
            t_status = _normalize_task_status(structured.get("status", ""), structured.get("due_at", ""))
            ev_type = "deliverable" if t_status == "done" else ("risk" if t_status in ("overdue", "blocked") else "next_step")
            ev_status = "done" if t_status == "done" else "open"
        elif kind in ("message", "email"):
            if RISK_RE.search(body):
                ev_type, ev_status = "risk", "open"
            elif NEXT_RE.search(body):
                ev_type, ev_status = "next_step", "open"

        content = title if len(title) >= 8 else body[:150]
        if kind == "code_change" and not content.startswith("提交") and not content.startswith("PR"):
            content = f"代码交付：{content}"
        elif kind == "meeting" and not content.startswith("参会"):
            content = f"参会：{content}"
        elif kind == "email" and not content.startswith("邮件"):
            content = f"邮件往来：{content}"

        ev_id = insert_work_event(
            conn,
            entity_name=proj_ent["name"],
            event_type=ev_type,
            source=cid,
            content=content[:180],
            occurred_at=occ,
            actor=r["actor_name"] or "我",
            role=r["actor_role"] or "owner",
            source_ref=r["url"] or f"{cid}:{r['container_name'] or r['external_id']}",
            title=title[:120],
            raw_excerpt=body[:320],
            evidence_layer="data" if kind in ("code_change", "doc", "task", "meeting") else "raw",
            status=ev_status,
            meta={"raw_record_id": r["id"], "record_kind": kind},
        )
        if ev_id:
            stats["events_added"] += 1

        # 1. Entity-Relation Graph extraction (deterministic)
        if person_ent:
            rel_type = "OWNS" if (r["actor_role"] == "owner") else "PARTICIPATES_IN"
            if upsert_entity_relation(conn, person_ent["id"], rel_type, proj_ent["id"], occ, evidence_event_id=ev_id or ""):
                stats["relations_upserted"] += 1

        # Extract customer mentions -> SERVES_CUSTOMER edge
        for cust_name in dict.fromkeys(CUSTOMER_RE.findall(f"{title} {body}")):
            if cust_name != proj_ent["name"]:
                cust_ent = get_or_create_entity(conn, cust_name, category="customer", status="客户关联")
                conn.execute("UPDATE entities SET excluded=1 WHERE id=? AND category='customer'", (cust_ent["id"],))
                if upsert_entity_relation(conn, proj_ent["id"], "SERVES_CUSTOMER", cust_ent["id"], occ, evidence_event_id=ev_id or ""):
                    stats["relations_upserted"] += 1

        # Extract meeting attendees -> COLLABORATES_WITH edges
        attendees = structured.get("attendees")
        if isinstance(attendees, list) and person_ent:
            for att in attendees[:8]:
                att_name = (att.get("displayName") or att.get("name") or att.get("email") or "").strip() if isinstance(att, dict) else str(att).strip()
                if att_name and att_name != person_ent["name"]:
                    att_ent = _resolve_person_entity(conn, cid, att_name, "")
                    if att_ent and upsert_entity_relation(conn, person_ent["id"], "COLLABORATES_WITH", att_ent["id"], occ, evidence_event_id=ev_id or ""):
                        stats["relations_upserted"] += 1

        # 2. Cross-source Task Ledger upsert
        if kind == "task" or (kind == "code_change" and structured.get("is_pr")):
            t_status = _normalize_task_status(structured.get("status", structured.get("state", "")), structured.get("due_at", ""))
            _, changed = upsert_task(
                conn,
                connector_id=cid,
                external_id=r["external_id"],
                entity_id=proj_ent["id"],
                title=title or body[:100],
                description=body[:400],
                status=t_status,
                assignee_entity_id=person_ent["id"] if person_ent else "",
                due_at=structured.get("due_at", ""),
                completed_at=occ if t_status == "done" else "",
                source_url=r["url"],
                raw_record_id=r["id"],
                changed_at=occ,
            )
            if changed:
                stats["tasks_upserted"] += 1

        # 3. Optional LLM semantic enrichment
        llm_res = _optional_llm_extract(title, body)
        if isinstance(llm_res, dict):
            for idx, act in enumerate(llm_res.get("action_items", [])[:3]):
                if isinstance(act, str) and len(act.strip()) >= 4:
                    upsert_task(
                        conn,
                        connector_id=f"{cid}:llm",
                        external_id=f"{r['external_id']}:act:{idx}",
                        entity_id=proj_ent["id"],
                        title=act.strip()[:120],
                        status="open",
                        raw_record_id=r["id"],
                        changed_at=occ,
                    )
                    stats["tasks_upserted"] += 1

        conn.execute("UPDATE raw_records SET processed_version = 1 WHERE id=?", (r["id"],))
        stats["processed"] += 1

    conn.commit()
    return stats
