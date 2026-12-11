"""Topic-targeted Chrome / Edge browser history extractor (no full background scraping)."""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from backend.db import insert_work_event, log_run

BROWSER_HISTORY_PATHS = {
    "chrome": Path("~/Library/Application Support/Google/Chrome/Default/History").expanduser(),
    "edge": Path("~/Library/Application Support/Microsoft Edge/Default/History").expanduser(),
}

CHROME_EPOCH = datetime(1601, 1, 1)


def webkit_to_iso(ts_us: int) -> str:
    if not ts_us:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        dt = CHROME_EPOCH + timedelta(microseconds=int(ts_us)) + timedelta(hours=8)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def search_browser_by_topic(
    topic: str,
    days: int = 30,
    limit: int = 30,
) -> Dict[str, Any]:
    """Read-only topic-targeted search over Chrome/Edge History copies."""
    kw = (topic or "").strip().lower()
    if not kw:
        return {"ok": False, "error": "请输入检索主题词", "items": []}

    cutoff_dt = datetime.now() - timedelta(days=days)
    cutoff_webkit = int(((cutoff_dt - timedelta(hours=8)) - CHROME_EPOCH).total_seconds() * 1_000_000)

    items: List[Dict[str, Any]] = []
    errors: List[str] = []
    checked: List[str] = []

    for bname, hpath in BROWSER_HISTORY_PATHS.items():
        if not hpath.exists():
            continue
        checked.append(bname)
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(prefix=f"hist_{bname}_", suffix=".db", delete=False) as tf:
                tmp_path = Path(tf.name)
            shutil.copy2(hpath, tmp_path)
            bconn = sqlite3.connect(str(tmp_path))
            bconn.row_factory = sqlite3.Row
            rows = bconn.execute(
                """
                SELECT url, title, visit_count, last_visit_time
                FROM urls
                WHERE last_visit_time >= ?
                  AND (LOWER(title) LIKE ? OR LOWER(url) LIKE ?)
                ORDER BY last_visit_time DESC
                LIMIT ?
                """,
                (cutoff_webkit, f"%{kw}%", f"%{kw}%", limit),
            ).fetchall()
            bconn.close()
            for r in rows:
                domain = urlparse(r["url"]).netloc
                items.append(
                    {
                        "browser": bname,
                        "domain": domain,
                        "title": (r["title"] or domain).strip()[:120],
                        "url": r["url"],
                        "visit_count": r["visit_count"],
                        "visited_at": webkit_to_iso(r["last_visit_time"]),
                    }
                )
        except PermissionError:
            errors.append(f"{bname} 历史库权限受限（macOS 沙箱/隐私保护）")
        except Exception as exc:
            errors.append(f"读取 {bname} 失败：{exc}")
        finally:
            if tmp_path and tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass

    return {
        "ok": True,
        "topic": topic,
        "checked_browsers": checked,
        "items": items[:limit],
        "errors": errors,
    }


def import_browser_topic(
    conn: sqlite3.Connection,
    topic: str,
    entity_name: Optional[str] = None,
    days: int = 30,
) -> Dict[str, Any]:
    res = search_browser_by_topic(topic=topic, days=days)
    items = res.get("items", [])
    errors = res.get("errors", [])
    target_entity = (entity_name or "").strip() or f"{topic} 专项调研"

    added = 0
    if items:
        domains = sorted({it["domain"] for it in items if it["domain"]})
        titles = [it["title"] for it in items[:6]]
        summary = f"围绕「{topic}」定向提取 {len(items)} 条浏览器调研记录（覆盖 {len(domains)} 个来源域名）"
        excerpt = "\n".join(
            f"[{it['visited_at'][:16]}] ({it['browser']}) {it['title']} - {it['domain']}"
            for it in items[:10]
        )
        ev_id = insert_work_event(
            conn,
            entity_name=target_entity,
            event_type="fact",
            source="browser",
            content=summary,
            occurred_at=items[0]["visited_at"],
            source_ref=f"Chrome/Edge 主题提取：{topic}",
            title=f"浏览器调研：{topic}",
            raw_excerpt=excerpt + (f"\n代表页面：{'；'.join(titles[:3])}" if titles else ""),
            evidence_layer="data",
            status="done",
        )
        if ev_id:
            added = 1

    status = "error" if (errors and not items) else ("ok" if items else "empty")
    detail = (
        f"主题「{topic}」命中 {len(items)} 条，已入库 {added} 条聚合证据"
        + (f"；提示：{'; '.join(errors)}" if errors else "")
    )
    log_run(conn, "browser_history", status, added_count=added, skipped_count=0, detail=detail)
    conn.commit()
    return {
        "ok": status != "error",
        "status": status,
        "added_count": added,
        "matched_count": len(items),
        "items": items[:15],
        "errors": errors,
        "detail": detail,
    }
