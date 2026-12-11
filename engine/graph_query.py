"""Entity-Relation Graph & Cross-Source Task Ledger query services."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional


def query_entity_graph(
    conn: sqlite3.Connection,
    *,
    entity_id: Optional[str] = None,
    limit: int = 80,
) -> Dict[str, Any]:
    """Return nodes (entities) and edges (entity_relations) for graph visualization & drilldown."""
    if entity_id:
        rel_rows = conn.execute(
            """
            SELECT * FROM entity_relations
            WHERE src_entity_id=? OR dst_entity_id=?
            ORDER BY weight DESC, last_seen_at DESC
            LIMIT ?
            """,
            (entity_id, entity_id, limit),
        ).fetchall()
    else:
        rel_rows = conn.execute(
            "SELECT * FROM entity_relations ORDER BY weight DESC, last_seen_at DESC LIMIT ?",
            (limit,),
        ).fetchall()

    edges: List[Dict[str, Any]] = []
    node_ids = set()
    if entity_id:
        node_ids.add(entity_id)
    for r in rel_rows:
        node_ids.add(r["src_entity_id"])
        node_ids.add(r["dst_entity_id"])
        edges.append(
            {
                "id": r["id"],
                "source": r["src_entity_id"],
                "target": r["dst_entity_id"],
                "rel_type": r["rel_type"],
                "weight": r["weight"],
                "first_seen_at": r["first_seen_at"],
                "last_seen_at": r["last_seen_at"],
                "evidence_event_id": r["evidence_event_id"],
            }
        )

    nodes: List[Dict[str, Any]] = []
    if node_ids:
        placeholders = ",".join("?" for _ in node_ids)
        ent_rows = conn.execute(
            f"SELECT id, name, category, status, aliases_json FROM entities WHERE id IN ({placeholders})",
            list(node_ids),
        ).fetchall()
        for e in ent_rows:
            nodes.append(
                {
                    "id": e["id"],
                    "name": e["name"],
                    "category": e["category"],
                    "status": e["status"],
                    "aliases": json.loads(e["aliases_json"] or "[]"),
                }
            )

    return {
        "nodes": nodes,
        "edges": edges,
        "node_count": len(nodes),
        "edge_count": len(edges),
    }


def query_task_ledger(
    conn: sqlite3.Connection,
    *,
    status: Optional[str] = None,
    entity_id: Optional[str] = None,
    limit: int = 100,
) -> Dict[str, Any]:
    """Return unified cross-source tasks grouped with summary statistics."""
    clauses = []
    params: List[Any] = []
    if status:
        clauses.append("t.status = ?")
        params.append(status)
    if entity_id:
        clauses.append("t.entity_id = ?")
        params.append(entity_id)

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    params.append(limit)
    rows = conn.execute(
        f"""
        SELECT t.*, e.name AS entity_name
        FROM tasks t
        JOIN entities e ON e.id = t.entity_id
        {where_sql}
        ORDER BY
            CASE t.status WHEN 'overdue' THEN 0 WHEN 'blocked' THEN 1 WHEN 'in_progress' THEN 2 WHEN 'open' THEN 3 ELSE 4 END,
            t.updated_at DESC
        LIMIT ?
        """,
        params,
    ).fetchall()

    tasks = [dict(r) for r in rows]
    summary = {
        "total": len(tasks),
        "open": sum(1 for t in tasks if t["status"] in ("open", "in_progress")),
        "overdue_or_blocked": sum(1 for t in tasks if t["status"] in ("overdue", "blocked")),
        "done": sum(1 for t in tasks if t["status"] == "done"),
    }
    return {"tasks": tasks, "summary": summary}
