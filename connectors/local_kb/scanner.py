"""Local knowledge-base & folder incremental scanner (mtime + SHA-256 aware)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

from backend.db import insert_work_event, log_run, now_iso

TEXT_EXTS = {".md", ".txt", ".json", ".csv", ".html", ".htm"}
META_ONLY_EXTS = {".pdf", ".pptx", ".xlsx"}
DOCX_EXTS = {".docx"}
SUPPORTED_EXTS = TEXT_EXTS | META_ONLY_EXTS | DOCX_EXTS
IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", ".DS_Store"}


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:32]


def extract_docx_text(path: Path, max_chars: int = 800) -> str:
    try:
        with zipfile.ZipFile(path, "r") as zf:
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        texts = [el.text for el in root.iter() if el.tag.endswith("}t") and el.text]
        return " ".join(texts)[:max_chars]
    except Exception:
        return ""


def extract_snippet(path: Path) -> Tuple[str, str]:
    """Return (heading_or_title, concise_summary)."""
    ext = path.suffix.lower()
    stem = path.stem
    if ext in META_ONLY_EXTS:
        size_kb = max(1, path.stat().st_size // 1024)
        return stem, f"本地文档更新：《{path.name}》（{size_kb}KB）"

    raw = ""
    if ext in DOCX_EXTS:
        raw = extract_docx_text(path)
    else:
        try:
            raw = path.read_text(encoding="utf-8", errors="ignore")[:2500]
        except Exception:
            raw = ""

    if ext in (".html", ".htm"):
        title_m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
        heading = title_m.group(1).strip() if title_m else stem
        plain = re.sub(r"<[^>]+>", " ", raw)
        plain = re.sub(r"\s+", " ", plain).strip()[:180]
        return heading or stem, f"更新文档《{path.name}》：{plain}" if plain else f"更新文档《{path.name}》"

    heading = stem
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    body_lines: List[str] = []
    for ln in lines:
        if ln.startswith("#") and heading == stem:
            heading = ln.lstrip("#").strip()[:48]
            continue
        if ln.startswith("```") or ln.startswith("---"):
            continue
        body_lines.append(ln.lstrip("-*•> ").strip())
        if len(body_lines) >= 3:
            break

    snippet = "；".join(body_lines)[:180]
    summary = f"文档《{path.name}》更新：{snippet}" if snippet else f"文档《{path.name}》已更新"
    return heading, summary


def infer_entity_for_file(conn: sqlite3.Connection, path: Path, heading: str) -> str:
    probe = f"{path.parent.name} {path.stem} {heading}".lower()
    rows = conn.execute("SELECT name, aliases_json FROM entities").fetchall()
    for r in rows:
        cands = [r["name"]] + json.loads(r["aliases_json"] or "[]")
        for c in cands:
            if len(c.strip()) >= 2 and c.strip().lower() in probe:
                return r["name"]
    if path.stem.upper() in ("ARCHITECTURE", "README", "QUICKSTART"):
        return "AI 汇报系统 v2 迭代"
    return f"本地知识库 · {path.parent.name}"


def scan_directories(
    conn: sqlite3.Connection,
    directories: List[str],
    connector_id: str = "local_kb",
    source_name: str = "local_kb",
) -> Dict[str, Any]:
    """Incrementally scan configured directories based on file mtime & sha256."""
    added = 0
    skipped = 0
    errors: List[str] = []
    changed_files: List[Dict[str, Any]] = []

    for raw_dir in directories:
        d = Path(raw_dir).expanduser()
        if not d.exists() or not d.is_dir():
            errors.append(f"目录不存在或不可访问：{raw_dir}")
            continue

        try:
            for root, dirs, files in os.walk(d):
                dirs[:] = [x for x in dirs if x not in IGNORE_DIRS and not x.startswith(".")]
                for fname in files:
                    if fname.startswith("."):
                        continue
                    fp = Path(root) / fname
                    if fp.suffix.lower() not in SUPPORTED_EXTS:
                        continue
                    try:
                        st = fp.stat()
                    except OSError as exc:
                        errors.append(f"无权读取 {fp}: {exc}")
                        continue

                    prev = conn.execute(
                        "SELECT mtime, size, sha256 FROM file_sync_state WHERE file_path=?",
                        (str(fp),),
                    ).fetchone()
                    if prev and abs(prev["mtime"] - st.st_mtime) < 0.01 and prev["size"] == st.st_size:
                        skipped += 1
                        continue

                    sha = file_sha256(fp)
                    if prev and prev["sha256"] == sha:
                        conn.execute(
                            "UPDATE file_sync_state SET mtime=?, size=?, last_synced_at=? WHERE file_path=?",
                            (st.st_mtime, st.st_size, now_iso(), str(fp)),
                        )
                        skipped += 1
                        continue

                    heading, summary = extract_snippet(fp)
                    entity_name = infer_entity_for_file(conn, fp, heading)
                    occurred_at = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    ev_id = insert_work_event(
                        conn,
                        entity_name=entity_name,
                        event_type="deliverable",
                        source=source_name,
                        content=summary,
                        occurred_at=occurred_at,
                        source_ref=f"本地文件：{fp}",
                        title=heading,
                        raw_excerpt=f"路径：{fp}\n更新时间：{occurred_at}\n摘要：{summary}",
                        evidence_layer="data",
                        status="done",
                    )
                    conn.execute(
                        """
                        INSERT INTO file_sync_state(file_path, connector_id, mtime, size, sha256, last_synced_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(file_path) DO UPDATE SET
                            mtime=excluded.mtime, size=excluded.size,
                            sha256=excluded.sha256, last_synced_at=excluded.last_synced_at
                        """,
                        (str(fp), connector_id, st.st_mtime, st.st_size, sha, now_iso()),
                    )
                    if ev_id:
                        added += 1
                        changed_files.append(
                            {"path": str(fp), "entity": entity_name, "mtime": occurred_at}
                        )
                    else:
                        skipped += 1
        except PermissionError as exc:
            errors.append(f"目录权限受限 {raw_dir}: {exc}")

    status = "error" if (errors and added == 0) else ("partial" if errors else "ok")
    detail = (
        f"增量扫描完成：新增/变更 {added} 份文档，无增量跳过 {skipped} 份"
        + (f"；告警：{'; '.join(errors[:2])}" if errors else "")
    )
    log_run(conn, connector_id, status, added_count=added, skipped_count=skipped, detail=detail)
    conn.commit()
    return {
        "ok": status != "error",
        "status": status,
        "added_count": added,
        "skipped_count": skipped,
        "changed_files": changed_files,
        "errors": errors,
        "detail": detail,
    }
