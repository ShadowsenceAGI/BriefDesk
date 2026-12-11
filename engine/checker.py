"""Automated Report Quality Gate (Checker) inspired by Xiaohei Daily + v1 Turn 30."""

from __future__ import annotations

import re
import sqlite3
from typing import Any, Dict, List

BANNED_RHETORIC = [
    "非常", "极其", "特别", "超级", "完美", "卓越", "强烈", "显著", "重大突破",
    "高质量", "高效率", "赋能", "抓手", "闭环思维", "深度剖析", "全面提升",
    "成功打造", "圆满完成", "本质上", "真正做到", "毫无疑问", "众所周知",
]

DATE_SPAM_RE = re.compile(r"(?:\b20\d{2}[-/\.](?:0?[1-9]|1[0-2])[-/\.](?:0?[1-9]|[12]\d|3[01])\b|\b(?:0?[1-9]|1[0-2])-(?:0?[1-9]|[12]\d|3[01])\b)")


def sanitize_body_text(text: str) -> str:
    """Remove leading date prefixes and banned subjective rhetoric for report body fields."""
    out = (text or "").strip()
    # Strip leading MM-DD or YYYY-MM-DD prefixes (dates belong in Evidence Layer 1)
    out = re.sub(r"^(?:20\d{2}[-/\.])?\d{1,2}[-/\.]\d{1,2}(?:\s+\d{1,2}:\d{2})?[\s:：\-–—]*", "", out)
    out = re.sub(r"^(?:周[一二三四五六日天]|今日|昨日|本周)[：:\s,，]*", "", out)
    out = DATE_SPAM_RE.sub("", out)
    for word in BANNED_RHETORIC:
        out = out.replace(word, "")
    out = re.sub(r"\s+", " ", out).strip(" ；;，,")
    return out


def run_quality_checks(
    conn: sqlite3.Connection,
    report: Dict[str, Any],
) -> Dict[str, Any]:
    """Run 4 deterministic quality checks over the assembled live report."""
    checks: List[Dict[str, Any]] = []
    start_ts = f"{report['start_date']} 00:00:00"
    end_ts = f"{report['end_date']} 23:59:59"

    # 1. SQL Recompute Check
    row = conn.execute(
        """
        SELECT
            COUNT(DISTINCT e.id) AS active_entities,
            SUM(CASE WHEN w.event_type='deliverable' THEN 1 ELSE 0 END) AS deliverables,
            SUM(CASE WHEN w.event_type='meeting' THEN 1 ELSE 0 END) AS meetings,
            SUM(CASE WHEN w.event_type='risk' AND w.status='open' THEN 1 ELSE 0 END) AS open_risks
        FROM work_events w
        JOIN entities e ON e.id = w.entity_id
        WHERE w.occurred_at BETWEEN ? AND ?
          AND e.excluded = 0
        """,
        (start_ts, end_ts),
    ).fetchone()
    sql_counts = {
        "active_entities": row["active_entities"] or 0,
        "deliverables": row["deliverables"] or 0,
        "meetings": row["meetings"] or 0,
        "open_risks": row["open_risks"] or 0,
    }
    rep_metrics = report["metrics"]
    mismatches = [
        k for k, v in sql_counts.items() if rep_metrics.get(k) != v
    ]
    checks.append(
        {
            "id": "sql_recompute",
            "label": "数据统计一致",
            "passed": len(mismatches) == 0,
            "detail": (
                "各项汇总数字与原始记录完全一致"
                if not mismatches
                else f"存在偏差：{', '.join(mismatches)}"
            ),
        }
    )

    # 2. Anti-Rhetoric Blacklist Scan
    rhetoric_hits: List[str] = []
    for card in report["cards"]:
        body_blob = " ".join(
            [card.get("status_line", ""), card.get("facts", ""), card.get("next_step", "")]
            + card.get("open_items", [])
        )
        for w in BANNED_RHETORIC:
            if w in body_blob:
                rhetoric_hits.append(f"{card['entity_name']}:「{w}」")
    checks.append(
        {
            "id": "no_rhetoric",
            "label": "客观表述检查",
            "passed": len(rhetoric_hits) == 0,
            "detail": (
                "正文无夸张或主观评价词汇"
                if not rhetoric_hits
                else f"发现 {len(rhetoric_hits)} 处：{'; '.join(rhetoric_hits[:4])}"
            ),
        }
    )

    # 3. No Date-Log Spam in Body
    date_hits: List[str] = []
    for card in report["cards"]:
        for field_name in ("status_line", "facts", "next_step"):
            val = card.get(field_name, "")
            if DATE_SPAM_RE.search(val):
                date_hits.append(f"{card['entity_name']}.{field_name}")
    checks.append(
        {
            "id": "no_date_spam",
            "label": "正文精炼检查",
            "passed": len(date_hits) == 0,
            "detail": (
                "正文无日期流水，时间明细已归入出处"
                if not date_hits
                else f"正文含日期片段：{', '.join(date_hits[:4])}"
            ),
        }
    )

    # 4. 100% Evidence Traceability
    missing_ev = [
        c["entity_name"]
        for c in report["cards"]
        if c.get("evidence_total", 0) == 0
    ]
    checks.append(
        {
            "id": "evidence_coverage",
            "label": "出处可查",
            "passed": len(missing_ev) == 0,
            "detail": (
                f"全部 {len(report['cards'])} 项工作均附原始出处"
                if not missing_ev
                else f"缺少出处：{', '.join(missing_ev)}"
            ),
        }
    )

    passed_count = sum(1 for c in checks if c["passed"])
    return {
        "passed_all": passed_count == len(checks),
        "passed_count": passed_count,
        "total_count": len(checks),
        "checks": checks,
    }
