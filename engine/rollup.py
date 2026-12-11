"""Multi-Horizon Hierarchical Rollup Engine: Weekly -> Monthly -> Quarterly -> Annual."""

from __future__ import annotations

import calendar
import sqlite3
from datetime import datetime, timedelta
from typing import Any, Dict, List, Tuple

from backend.db import upsert_period_rollup


def resolve_period_window(granularity: str, anchor_date: str) -> Tuple[str, str, str]:
    """Return (period_key, start_date, end_date) for weekly|monthly|quarterly|annual."""
    dt = datetime.strptime(anchor_date[:10], "%Y-%m-%d")
    if granularity == "monthly":
        last_day = calendar.monthrange(dt.year, dt.month)[1]
        return f"{dt.year}-{dt.month:02d}", f"{dt.year}-{dt.month:02d}-01", f"{dt.year}-{dt.month:02d}-{last_day:02d}"
    if granularity == "quarterly":
        q = (dt.month - 1) // 3 + 1
        start_m = (q - 1) * 3 + 1
        end_m = start_m + 2
        last_day = calendar.monthrange(dt.year, end_m)[1]
        return f"{dt.year}-Q{q}", f"{dt.year}-{start_m:02d}-01", f"{dt.year}-{end_m:02d}-{last_day:02d}"
    if granularity == "annual":
        return f"{dt.year}", f"{dt.year}-01-01", f"{dt.year}-12-31"
    # Default: weekly (ISO week Mon..Sun)
    monday = dt - timedelta(days=dt.weekday())
    sunday = monday + timedelta(days=6)
    iso_y, iso_w, _ = monday.isocalendar()
    return f"{iso_y}-W{iso_w:02d}", monday.strftime("%Y-%m-%d"), sunday.strftime("%Y-%m-%d")


def _sub_buckets(granularity: str, start_date: str, end_date: str) -> List[Tuple[str, str, str]]:
    """Split a period into sub-buckets for trend/pyramid breakdown."""
    dt_s = datetime.strptime(start_date[:10], "%Y-%m-%d")
    dt_e = datetime.strptime(end_date[:10], "%Y-%m-%d")
    buckets: List[Tuple[str, str, str]] = []

    if granularity == "annual":
        for q in range(1, 5):
            sm = (q - 1) * 3 + 1
            em = sm + 2
            ld = calendar.monthrange(dt_s.year, em)[1]
            buckets.append((f"{dt_s.year}-Q{q}", f"{dt_s.year}-{sm:02d}-01", f"{dt_s.year}-{em:02d}-{ld:02d}"))
    elif granularity == "quarterly":
        cur_m = dt_s.month
        for _ in range(3):
            y = dt_s.year + (cur_m - 1) // 12
            m = (cur_m - 1) % 12 + 1
            ld = calendar.monthrange(y, m)[1]
            buckets.append((f"{y}-{m:02d}", f"{y}-{m:02d}-01", f"{y}-{m:02d}-{ld:02d}"))
            cur_m += 1
    elif granularity == "monthly":
        cur = dt_s
        wk = 1
        while cur <= dt_e:
            wend = min(dt_e, cur + timedelta(days=6))
            buckets.append((f"第{wk}周", cur.strftime("%Y-%m-%d"), wend.strftime("%Y-%m-%d")))
            cur = wend + timedelta(days=1)
            wk += 1
    return buckets


def compute_multi_horizon_rollup(
    conn: sqlite3.Connection,
    granularity: str,
    start_date: str,
    end_date: str,
) -> Dict[str, Any]:
    """Compute deterministic SQL metrics, sub-period trend, task ledger stats, and persist period_rollup."""
    start_ts = f"{start_date[:10]} 00:00:00"
    end_ts = f"{end_date[:10]} 23:59:59"
    period_key, _, _ = resolve_period_window(granularity, end_date)

    # 1. Task Ledger stats within window
    t_row = conn.execute(
        """
        SELECT
            COUNT(id) AS total,
            SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) AS done,
            SUM(CASE WHEN status IN ('open', 'in_progress') THEN 1 ELSE 0 END) AS active,
            SUM(CASE WHEN status IN ('overdue', 'blocked') THEN 1 ELSE 0 END) AS overdue_or_blocked
        FROM tasks
        WHERE updated_at BETWEEN ? AND ? OR created_at BETWEEN ? AND ?
        """,
        (start_ts, end_ts, start_ts, end_ts),
    ).fetchone()
    t_total = (t_row["total"] or 0) if t_row else 0
    t_done = (t_row["done"] or 0) if t_row else 0
    task_stats = {
        "total": t_total,
        "done": t_done,
        "active": (t_row["active"] or 0) if t_row else 0,
        "overdue_or_blocked": (t_row["overdue_or_blocked"] or 0) if t_row else 0,
        "completion_rate": round(t_done * 100.0 / t_total, 1) if t_total > 0 else 0.0,
    }

    # 2. Sub-period trend breakdown (weeks inside month, months inside quarter, quarters inside year)
    trend: List[Dict[str, Any]] = []
    for label, bs, be in _sub_buckets(granularity, start_date, end_date):
        r = conn.execute(
            """
            SELECT
                COUNT(DISTINCT e.id) AS entities,
                SUM(CASE WHEN w.event_type='deliverable' THEN 1 ELSE 0 END) AS deliverables,
                SUM(CASE WHEN w.event_type='meeting' THEN 1 ELSE 0 END) AS meetings,
                SUM(CASE WHEN w.event_type='risk' AND w.status='open' THEN 1 ELSE 0 END) AS open_risks,
                COUNT(w.id) AS events
            FROM work_events w
            JOIN entities e ON e.id = w.entity_id
            WHERE w.occurred_at BETWEEN ? AND ? AND e.excluded = 0
            """,
            (f"{bs} 00:00:00", f"{be} 23:59:59"),
        ).fetchone()
        trend.append(
            {
                "label": label,
                "start_date": bs,
                "end_date": be,
                "entities": r["entities"] or 0,
                "deliverables": r["deliverables"] or 0,
                "meetings": r["meetings"] or 0,
                "open_risks": r["open_risks"] or 0,
                "events": r["events"] or 0,
            }
        )

    # 3. Source distribution (which CLIs / channels contributed to this report)
    src_rows = conn.execute(
        """
        SELECT w.source, COUNT(w.id) AS cnt
        FROM work_events w
        JOIN entities e ON e.id = w.entity_id
        WHERE w.occurred_at BETWEEN ? AND ? AND e.excluded = 0
        GROUP BY w.source
        ORDER BY cnt DESC
        """,
        (start_ts, end_ts),
    ).fetchall()
    source_breakdown = [{"source": r["source"], "count": r["cnt"]} for r in src_rows]

    # 4. Persist rollup snapshot into period_rollups
    total_ev = sum(x["count"] for x in source_breakdown)
    upsert_period_rollup(
        conn,
        granularity=granularity,
        period_key=period_key,
        start_date=start_date[:10],
        end_date=end_date[:10],
        entity_id="__ALL__",
        metrics={"source_breakdown": source_breakdown, "trend": trend},
        task_stats=task_stats,
        source_event_count=total_ev,
    )
    conn.commit()

    return {
        "granularity": granularity,
        "period_key": period_key,
        "start_date": start_date[:10],
        "end_date": end_date[:10],
        "task_stats": task_stats,
        "trend": trend,
        "source_breakdown": source_breakdown,
    }
