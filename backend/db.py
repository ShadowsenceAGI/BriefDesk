"""SQLite timeline & mechanical-memory storage layer for AI Report v2."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("BRIEFDESK_DATA_DIR") or (ROOT_DIR / "data")).expanduser().resolve()
DB_PATH = Path(os.environ.get("BRIEFDESK_DB_PATH") or (DATA_DIR / "report_v2.db")).expanduser().resolve()


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def compute_hash(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update((p or "").strip().encode("utf-8"))
        h.update(b"|")
    return h.hexdigest()[:24]


def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS entities (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    aliases_json TEXT NOT NULL DEFAULT '[]',
    category TEXT NOT NULL DEFAULT 'project',
    status TEXT NOT NULL DEFAULT '推进中',
    pinned_rank INTEGER NOT NULL DEFAULT 0,
    excluded INTEGER NOT NULL DEFAULT 0,
    manual_summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS work_events (
    id TEXT PRIMARY KEY,
    dedup_hash TEXT NOT NULL UNIQUE,
    entity_id TEXT NOT NULL,
    actor TEXT NOT NULL DEFAULT '我',
    role TEXT NOT NULL DEFAULT 'owner',
    event_type TEXT NOT NULL,
    source TEXT NOT NULL,
    source_ref TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    content TEXT NOT NULL,
    raw_excerpt TEXT NOT NULL DEFAULT '',
    evidence_layer TEXT NOT NULL DEFAULT 'raw',
    occurred_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (entity_id) REFERENCES entities(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_events_occurred ON work_events(occurred_at);
CREATE INDEX IF NOT EXISTS idx_events_entity ON work_events(entity_id, occurred_at);
CREATE INDEX IF NOT EXISTS idx_events_source ON work_events(source);

CREATE TABLE IF NOT EXISTS connector_configs (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    config_json TEXT NOT NULL DEFAULT '{}',
    last_sync_at TEXT NOT NULL DEFAULT '',
    last_status TEXT NOT NULL DEFAULT 'idle',
    last_message TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS file_sync_state (
    file_path TEXT PRIMARY KEY,
    connector_id TEXT NOT NULL,
    mtime REAL NOT NULL,
    size INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    last_synced_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS report_state (
    id TEXT PRIMARY KEY,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    report_type TEXT NOT NULL DEFAULT 'weekly',
    brief_text TEXT NOT NULL DEFAULT '',
    manual_strategy TEXT NOT NULL DEFAULT '',
    card_overrides_json TEXT NOT NULL DEFAULT '{}',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_input TEXT NOT NULL,
    mode TEXT NOT NULL,
    clarity TEXT NOT NULL,
    slot_domain TEXT NOT NULL DEFAULT '',
    slot_name TEXT NOT NULL DEFAULT '',
    target_entity TEXT NOT NULL DEFAULT '',
    action_taken TEXT NOT NULL DEFAULT '',
    diff_json TEXT NOT NULL DEFAULT '{}',
    undo_payload_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS run_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    connector_id TEXT NOT NULL,
    status TEXT NOT NULL,
    added_count INTEGER NOT NULL DEFAULT 0,
    skipped_count INTEGER NOT NULL DEFAULT 0,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS raw_records (
    id TEXT PRIMARY KEY,
    connector_id TEXT NOT NULL,
    record_kind TEXT NOT NULL,
    external_id TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    actor_name TEXT NOT NULL DEFAULT '',
    actor_external_id TEXT NOT NULL DEFAULT '',
    actor_role TEXT NOT NULL DEFAULT 'owner',
    container_name TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    structured_json TEXT NOT NULL DEFAULT '{}',
    raw_payload_json TEXT NOT NULL DEFAULT '{}',
    processed_version INTEGER NOT NULL DEFAULT 0,
    ingested_at TEXT NOT NULL,
    UNIQUE(connector_id, record_kind, external_id)
);

CREATE INDEX IF NOT EXISTS idx_raw_occurred ON raw_records(occurred_at);
CREATE INDEX IF NOT EXISTS idx_raw_connector ON raw_records(connector_id, processed_version);

CREATE TABLE IF NOT EXISTS sync_cursors (
    connector_id TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    cursor_value TEXT NOT NULL DEFAULT '',
    last_synced_at TEXT NOT NULL,
    PRIMARY KEY (connector_id, scope_key)
);

CREATE TABLE IF NOT EXISTS entity_identity_bindings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id TEXT NOT NULL,
    connector_id TEXT NOT NULL,
    external_id TEXT NOT NULL,
    display_name TEXT NOT NULL DEFAULT '',
    confidence REAL NOT NULL DEFAULT 1.0,
    UNIQUE(connector_id, external_id),
    FOREIGN KEY (entity_id) REFERENCES entities(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS entity_relations (
    id TEXT PRIMARY KEY,
    src_entity_id TEXT NOT NULL,
    rel_type TEXT NOT NULL,
    dst_entity_id TEXT NOT NULL,
    weight REAL NOT NULL DEFAULT 1.0,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    evidence_event_id TEXT NOT NULL DEFAULT '',
    meta_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(src_entity_id, rel_type, dst_entity_id),
    FOREIGN KEY (src_entity_id) REFERENCES entities(id) ON DELETE CASCADE,
    FOREIGN KEY (dst_entity_id) REFERENCES entities(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_rel_src ON entity_relations(src_entity_id, rel_type);
CREATE INDEX IF NOT EXISTS idx_rel_dst ON entity_relations(dst_entity_id, rel_type);

CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    connector_id TEXT NOT NULL,
    external_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',
    priority TEXT NOT NULL DEFAULT 'medium',
    assignee_entity_id TEXT NOT NULL DEFAULT '',
    creator_entity_id TEXT NOT NULL DEFAULT '',
    due_at TEXT NOT NULL DEFAULT '',
    completed_at TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL DEFAULT '',
    raw_record_id TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(connector_id, external_id),
    FOREIGN KEY (entity_id) REFERENCES entities(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_tasks_entity ON tasks(entity_id, status);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status, due_at);

CREATE TABLE IF NOT EXISTS task_transitions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id TEXT NOT NULL,
    from_status TEXT NOT NULL,
    to_status TEXT NOT NULL,
    changed_at TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS period_rollups (
    id TEXT PRIMARY KEY,
    granularity TEXT NOT NULL,
    period_key TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    entity_id TEXT NOT NULL DEFAULT '__ALL__',
    metrics_json TEXT NOT NULL DEFAULT '{}',
    highlights_json TEXT NOT NULL DEFAULT '[]',
    milestones_json TEXT NOT NULL DEFAULT '[]',
    open_risks_json TEXT NOT NULL DEFAULT '[]',
    task_stats_json TEXT NOT NULL DEFAULT '{}',
    narrative_summary TEXT NOT NULL DEFAULT '',
    source_event_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    UNIQUE(granularity, period_key, entity_id)
);

CREATE TABLE IF NOT EXISTS report_requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'custom',
    content TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'manual',
    report_type TEXT NOT NULL DEFAULT 'all',
    active INTEGER NOT NULL DEFAULT 1,
    usage_count INTEGER NOT NULL DEFAULT 0,
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_req_category ON report_requirements(category, active);

CREATE TABLE IF NOT EXISTS report_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    report_type TEXT NOT NULL DEFAULT 'weekly',
    brief_text TEXT NOT NULL DEFAULT '',
    manual_strategy TEXT NOT NULL DEFAULT '',
    requirement_ids_json TEXT NOT NULL DEFAULT '[]',
    rules_json TEXT NOT NULL DEFAULT '[]',
    usage_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    actor TEXT NOT NULL DEFAULT 'user',
    target_type TEXT NOT NULL DEFAULT '',
    target_id TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL,
    detail_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_logs(action);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def get_setting(conn: sqlite3.Connection, key: str, default: Any = None) -> Any:
    row = conn.execute("SELECT value_json FROM app_settings WHERE key=?", (key,)).fetchone()
    if not row:
        return default
    try:
        return json.loads(row["value_json"])
    except Exception:
        return default


def set_setting(conn: sqlite3.Connection, key: str, value: Any) -> None:
    conn.execute(
        """
        INSERT INTO app_settings(key, value_json, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at
        """,
        (key, json.dumps(value, ensure_ascii=False), now_iso()),
    )


def current_week_range() -> tuple[str, str]:
    today = datetime.now()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    return monday.strftime("%Y-%m-%d"), sunday.strftime("%Y-%m-%d")


def init_db(db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        # Ensure default report state exists (always current calendar week)
        row = conn.execute("SELECT id FROM report_state WHERE id='default'").fetchone()
        if not row:
            wk_s, wk_e = current_week_range()
            conn.execute(
                """
                INSERT INTO report_state(id, start_date, end_date, report_type, brief_text, manual_strategy, card_overrides_json, updated_at)
                VALUES ('default', ?, ?, 'weekly', '', '', '{}', ?)
                """,
                (wk_s, wk_e, now_iso()),
            )
        # Ensure default connector registry rows exist
        default_connectors = [
            (
                "popo_cli",
                "cli_mcp",
                "POPO CLI",
                1,
                {"binary": "popo-cli", "mode": "group_enum"},
                "pending_check",
                "点击同步实时检测 popo-cli 登录态并拉取数据",
            ),
            (
                "local_kb",
                "local_kb",
                "本地知识库与文件夹",
                1,
                {"directories": []},
                "ready",
                "添加你的工作文件夹路径，按文件更新时间增量扫描",
            ),
            (
                "wechat_export",
                "wechat_local",
                "微信合规通道",
                1,
                {"directories": []},
                "boundary",
                "支持导入授权导出目录，或直接在对话框粘贴群聊",
            ),
            (
                "browser_history",
                "browser",
                "Chrome / Edge 浏览记录",
                1,
                {"browsers": ["chrome", "edge"], "default_topics": ["定价", "MCP", "CLI", "SDD"]},
                "ready",
                "按主题关键词定向检索，不做全量后台采集",
            ),
            (
                "ext_cli_mcp",
                "cli_mcp",
                "办公 CLI / MCP 适配器",
                1,
                {"targets": ["dws", "lark-cli", "wecom-cli"]},
                "ready",
                "自动探测本机钉钉 dws / 飞书 / 企微 CLI 工具",
            ),
            (
                "window_context",
                "window_context",
                "端侧前台窗口感知",
                0,
                {
                    "blacklist": ["微信私聊", "1Password", "Keychain", "网银"],
                    "capture_screenshots": False,
                },
                "disabled",
                "默认关闭；开启后仅记录前台应用与窗口标题，不留存敏感截图",
            ),
        ]
        for cid, kind, name, enabled, cfg, status, msg in default_connectors:
            exists = conn.execute("SELECT id FROM connector_configs WHERE id=?", (cid,)).fetchone()
            if not exists:
                conn.execute(
                    """
                    INSERT INTO connector_configs(id, kind, name, enabled, config_json, last_sync_at, last_status, last_message)
                    VALUES (?, ?, ?, ?, ?, '', ?, ?)
                    """,
                    (cid, kind, name, enabled, json.dumps(cfg, ensure_ascii=False), status, msg),
                )
            else:
                conn.execute("UPDATE connector_configs SET name=? WHERE id=?", (name, cid))
        conn.commit()


def slugify_entity_id(name: str) -> str:
    return "ent_" + compute_hash(name.lower())[:12]


def get_or_create_entity(
    conn: sqlite3.Connection,
    name: str,
    category: str = "project",
    status: str = "推进中",
    aliases: Optional[List[str]] = None,
) -> Dict[str, Any]:
    clean = name.strip()
    if not clean:
        clean = "未分类事项"

    # Match exact name or alias
    rows = conn.execute("SELECT * FROM entities").fetchall()
    lower = clean.lower()
    for r in rows:
        if r["name"].lower() == lower:
            return dict(r)
        al = json.loads(r["aliases_json"] or "[]")
        if any(a.lower() == lower or lower in a.lower() or a.lower() in lower for a in al if len(a) >= 2):
            return dict(r)

    eid = slugify_entity_id(clean)
    now = now_iso()
    conn.execute(
        """
        INSERT OR IGNORE INTO entities(id, name, aliases_json, category, status, pinned_rank, excluded, manual_summary, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, 0, 0, '', ?, ?)
        """,
        (eid, clean, json.dumps(aliases or [], ensure_ascii=False), category, status, now, now),
    )
    row = conn.execute("SELECT * FROM entities WHERE id=?", (eid,)).fetchone()
    if not row:
        row = conn.execute("SELECT * FROM entities WHERE name=?", (clean,)).fetchone()
    return dict(row)


def insert_work_event(
    conn: sqlite3.Connection,
    entity_name: str,
    event_type: str,
    source: str,
    content: str,
    occurred_at: str,
    *,
    actor: str = "我",
    role: str = "owner",
    source_ref: str = "",
    title: str = "",
    raw_excerpt: str = "",
    evidence_layer: str = "raw",
    status: str = "open",
    entity_status: Optional[str] = None,
    entity_category: str = "project",
    entity_aliases: Optional[List[str]] = None,
    meta: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    ent = get_or_create_entity(
        conn,
        entity_name,
        category=entity_category,
        status=entity_status or "推进中",
        aliases=entity_aliases,
    )
    dedup = compute_hash(ent["id"], event_type, source, content, occurred_at[:16])
    existing = conn.execute("SELECT id FROM work_events WHERE dedup_hash=?", (dedup,)).fetchone()
    if existing:
        return None

    ev_id = "ev_" + compute_hash(dedup, now_iso(), content)[:14]
    conn.execute(
        """
        INSERT INTO work_events(
            id, dedup_hash, entity_id, actor, role, event_type, source, source_ref,
            title, content, raw_excerpt, evidence_layer, occurred_at, status, meta_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ev_id,
            dedup,
            ent["id"],
            actor,
            role,
            event_type,
            source,
            source_ref,
            title,
            content.strip(),
            (raw_excerpt or content).strip(),
            evidence_layer,
            occurred_at,
            status,
            json.dumps(meta or {}, ensure_ascii=False),
            now_iso(),
        ),
    )
    if entity_status:
        conn.execute(
            "UPDATE entities SET status=?, updated_at=? WHERE id=?",
            (entity_status, now_iso(), ent["id"]),
        )
    else:
        conn.execute("UPDATE entities SET updated_at=? WHERE id=?", (now_iso(), ent["id"]))
    return ev_id


def log_run(
    conn: sqlite3.Connection,
    connector_id: str,
    status: str,
    added_count: int = 0,
    skipped_count: int = 0,
    detail: str = "",
) -> None:
    now = now_iso()
    conn.execute(
        """
        INSERT INTO run_logs(connector_id, status, added_count, skipped_count, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (connector_id, status, added_count, skipped_count, detail, now),
    )
    conn.execute(
        """
        UPDATE connector_configs
        SET last_sync_at=?, last_status=?, last_message=?
        WHERE id=?
        """,
        (now, status, detail, connector_id),
    )


def ensure_connector_config(
    conn: sqlite3.Connection,
    connector_id: str,
    kind: str,
    name: str,
    enabled: int = 1,
    config: Optional[Dict[str, Any]] = None,
    status: str = "ready",
    message: str = "",
) -> None:
    exists = conn.execute("SELECT id FROM connector_configs WHERE id=?", (connector_id,)).fetchone()
    if not exists:
        conn.execute(
            """
            INSERT INTO connector_configs(id, kind, name, enabled, config_json, last_sync_at, last_status, last_message)
            VALUES (?, ?, ?, ?, ?, '', ?, ?)
            """,
            (connector_id, kind, name, enabled, json.dumps(config or {}, ensure_ascii=False), status, message),
        )


def upsert_raw_record(
    conn: sqlite3.Connection,
    *,
    connector_id: str,
    record_kind: str,
    external_id: str,
    occurred_at: str,
    actor_name: str = "",
    actor_external_id: str = "",
    actor_role: str = "owner",
    container_name: str = "",
    title: str = "",
    body: str = "",
    url: str = "",
    structured: Optional[Dict[str, Any]] = None,
    raw_payload: Optional[Dict[str, Any]] = None,
) -> tuple[str, bool]:
    """Idempotently store a RawRecord. Returns (record_id, is_new_or_changed)."""
    struct_s = json.dumps(structured or {}, ensure_ascii=False, sort_keys=True)
    payload_s = json.dumps(raw_payload or {}, ensure_ascii=False)
    chash = compute_hash(connector_id, record_kind, external_id, title, body, struct_s)
    existing = conn.execute(
        "SELECT id, content_hash FROM raw_records WHERE connector_id=? AND record_kind=? AND external_id=?",
        (connector_id, record_kind, external_id),
    ).fetchone()
    now = now_iso()
    if existing:
        if existing["content_hash"] == chash:
            return existing["id"], False
        conn.execute(
            """
            UPDATE raw_records
            SET content_hash=?, occurred_at=?, actor_name=?, actor_external_id=?, actor_role=?,
                container_name=?, title=?, body=?, url=?, structured_json=?, raw_payload_json=?,
                processed_version=0, ingested_at=?
            WHERE id=?
            """,
            (
                chash, occurred_at, actor_name, actor_external_id, actor_role,
                container_name, title, body, url, struct_s, payload_s, now, existing["id"],
            ),
        )
        return existing["id"], True

    rid = "raw_" + compute_hash(connector_id, record_kind, external_id, now)[:16]
    conn.execute(
        """
        INSERT INTO raw_records(
            id, connector_id, record_kind, external_id, content_hash, occurred_at,
            actor_name, actor_external_id, actor_role, container_name, title, body, url,
            structured_json, raw_payload_json, processed_version, ingested_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
        """,
        (
            rid, connector_id, record_kind, external_id, chash, occurred_at,
            actor_name, actor_external_id, actor_role, container_name, title, body, url,
            struct_s, payload_s, now,
        ),
    )
    return rid, True


def get_sync_cursor(conn: sqlite3.Connection, connector_id: str, scope_key: str) -> str:
    row = conn.execute(
        "SELECT cursor_value FROM sync_cursors WHERE connector_id=? AND scope_key=?",
        (connector_id, scope_key),
    ).fetchone()
    return row["cursor_value"] if row else ""


def set_sync_cursor(conn: sqlite3.Connection, connector_id: str, scope_key: str, cursor_value: str) -> None:
    conn.execute(
        """
        INSERT INTO sync_cursors(connector_id, scope_key, cursor_value, last_synced_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(connector_id, scope_key) DO UPDATE SET
            cursor_value=excluded.cursor_value, last_synced_at=excluded.last_synced_at
        """,
        (connector_id, scope_key, cursor_value, now_iso()),
    )


def bind_entity_identity(
    conn: sqlite3.Connection,
    entity_id: str,
    connector_id: str,
    external_id: str,
    display_name: str = "",
    confidence: float = 1.0,
) -> None:
    if not external_id:
        return
    conn.execute(
        """
        INSERT INTO entity_identity_bindings(entity_id, connector_id, external_id, display_name, confidence)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(connector_id, external_id) DO UPDATE SET
            entity_id=excluded.entity_id, display_name=excluded.display_name, confidence=excluded.confidence
        """,
        (entity_id, connector_id, external_id, display_name, confidence),
    )


def resolve_entity_by_identity(
    conn: sqlite3.Connection,
    connector_id: str,
    external_id: str,
) -> Optional[Dict[str, Any]]:
    if not external_id:
        return None
    row = conn.execute(
        """
        SELECT e.* FROM entities e
        JOIN entity_identity_bindings b ON b.entity_id = e.id
        WHERE b.connector_id=? AND b.external_id=?
        """,
        (connector_id, external_id),
    ).fetchone()
    return dict(row) if row else None


def upsert_entity_relation(
    conn: sqlite3.Connection,
    src_entity_id: str,
    rel_type: str,
    dst_entity_id: str,
    occurred_at: str,
    *,
    evidence_event_id: str = "",
    weight_delta: float = 1.0,
    meta: Optional[Dict[str, Any]] = None,
) -> str:
    if src_entity_id == dst_entity_id:
        return ""
    existing = conn.execute(
        "SELECT id, weight, first_seen_at, last_seen_at FROM entity_relations WHERE src_entity_id=? AND rel_type=? AND dst_entity_id=?",
        (src_entity_id, rel_type, dst_entity_id),
    ).fetchone()
    if existing:
        first_seen = min(existing["first_seen_at"], occurred_at) if existing["first_seen_at"] else occurred_at
        last_seen = max(existing["last_seen_at"], occurred_at) if existing["last_seen_at"] else occurred_at
        conn.execute(
            """
            UPDATE entity_relations
            SET weight=?, first_seen_at=?, last_seen_at=?, evidence_event_id=COALESCE(NULLIF(?, ''), evidence_event_id)
            WHERE id=?
            """,
            (float(existing["weight"]) + weight_delta, first_seen, last_seen, evidence_event_id, existing["id"]),
        )
        return existing["id"]

    rel_id = "rel_" + compute_hash(src_entity_id, rel_type, dst_entity_id)[:14]
    conn.execute(
        """
        INSERT INTO entity_relations(
            id, src_entity_id, rel_type, dst_entity_id, weight,
            first_seen_at, last_seen_at, evidence_event_id, meta_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            rel_id, src_entity_id, rel_type, dst_entity_id, weight_delta,
            occurred_at, occurred_at, evidence_event_id, json.dumps(meta or {}, ensure_ascii=False),
        ),
    )
    return rel_id


def upsert_task(
    conn: sqlite3.Connection,
    *,
    connector_id: str,
    external_id: str,
    entity_id: str,
    title: str,
    description: str = "",
    status: str = "open",
    priority: str = "medium",
    assignee_entity_id: str = "",
    creator_entity_id: str = "",
    due_at: str = "",
    completed_at: str = "",
    source_url: str = "",
    raw_record_id: str = "",
    changed_at: Optional[str] = None,
) -> tuple[str, bool]:
    """Idempotently upsert a cross-source task and log status transitions."""
    now = changed_at or now_iso()
    existing = conn.execute(
        "SELECT id, status FROM tasks WHERE connector_id=? AND external_id=?",
        (connector_id, external_id),
    ).fetchone()
    if existing:
        tid = existing["id"]
        prev_status = existing["status"]
        conn.execute(
            """
            UPDATE tasks
            SET entity_id=?, title=?, description=?, status=?, priority=?,
                assignee_entity_id=COALESCE(NULLIF(?, ''), assignee_entity_id),
                due_at=COALESCE(NULLIF(?, ''), due_at),
                completed_at=COALESCE(NULLIF(?, ''), completed_at),
                source_url=COALESCE(NULLIF(?, ''), source_url),
                raw_record_id=COALESCE(NULLIF(?, ''), raw_record_id),
                updated_at=?
            WHERE id=?
            """,
            (
                entity_id, title, description, status, priority,
                assignee_entity_id, due_at, completed_at, source_url, raw_record_id, now, tid,
            ),
        )
        if prev_status != status:
            conn.execute(
                "INSERT INTO task_transitions(task_id, from_status, to_status, changed_at, note) VALUES (?, ?, ?, ?, ?)",
                (tid, prev_status, status, now, f"synced from {connector_id}"),
            )
            return tid, True
        return tid, False

    tid = "tsk_" + compute_hash(connector_id, external_id)[:14]
    conn.execute(
        """
        INSERT INTO tasks(
            id, connector_id, external_id, entity_id, title, description, status, priority,
            assignee_entity_id, creator_entity_id, due_at, completed_at, source_url, raw_record_id,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            tid, connector_id, external_id, entity_id, title, description, status, priority,
            assignee_entity_id, creator_entity_id, due_at, completed_at, source_url, raw_record_id,
            now, now,
        ),
    )
    conn.execute(
        "INSERT INTO task_transitions(task_id, from_status, to_status, changed_at, note) VALUES (?, ?, ?, ?, ?)",
        (tid, "", status, now, f"created from {connector_id}"),
    )
    return tid, True


def upsert_period_rollup(
    conn: sqlite3.Connection,
    *,
    granularity: str,
    period_key: str,
    start_date: str,
    end_date: str,
    entity_id: str = "__ALL__",
    metrics: Optional[Dict[str, Any]] = None,
    highlights: Optional[List[str]] = None,
    milestones: Optional[List[Dict[str, Any]]] = None,
    open_risks: Optional[List[str]] = None,
    task_stats: Optional[Dict[str, Any]] = None,
    narrative_summary: str = "",
    source_event_count: int = 0,
) -> str:
    rid = f"{granularity}:{period_key}:{entity_id}"
    conn.execute(
        """
        INSERT INTO period_rollups(
            id, granularity, period_key, start_date, end_date, entity_id,
            metrics_json, highlights_json, milestones_json, open_risks_json,
            task_stats_json, narrative_summary, source_event_count, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(granularity, period_key, entity_id) DO UPDATE SET
            start_date=excluded.start_date, end_date=excluded.end_date,
            metrics_json=excluded.metrics_json, highlights_json=excluded.highlights_json,
            milestones_json=excluded.milestones_json, open_risks_json=excluded.open_risks_json,
            task_stats_json=excluded.task_stats_json, narrative_summary=excluded.narrative_summary,
            source_event_count=excluded.source_event_count, updated_at=excluded.updated_at
        """,
        (
            rid, granularity, period_key, start_date, end_date, entity_id,
            json.dumps(metrics or {}, ensure_ascii=False),
            json.dumps(highlights or [], ensure_ascii=False),
            json.dumps(milestones or [], ensure_ascii=False),
            json.dumps(open_risks or [], ensure_ascii=False),
            json.dumps(task_stats or {}, ensure_ascii=False),
            narrative_summary, source_event_count, now_iso(),
        ),
    )
    return rid


def log_audit(
    conn: sqlite3.Connection,
    action: str,
    summary: str,
    *,
    actor: str = "user",
    target_type: str = "",
    target_id: str = "",
    detail: Optional[Dict[str, Any]] = None,
) -> int:
    """Append an immutable audit log entry for user/system actions."""
    cur = conn.execute(
        """
        INSERT INTO audit_logs(action, actor, target_type, target_id, summary, detail_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            action,
            actor,
            target_type,
            str(target_id or ""),
            summary,
            json.dumps(detail or {}, ensure_ascii=False),
            now_iso(),
        ),
    )
    return int(cur.lastrowid)


def record_requirement(
    conn: sqlite3.Connection,
    content: str,
    *,
    title: str = "",
    category: str = "custom",
    source: str = "manual",
    report_type: str = "all",
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Record or bump a user report requirement (deduped by category + content)."""
    clean_content = (content or "").strip()
    if not clean_content:
        raise ValueError("需求内容不能为空")
    clean_title = (title or "").strip() or (clean_content[:24] + ("…" if len(clean_content) > 24 else ""))
    now = now_iso()

    existing = conn.execute(
        "SELECT * FROM report_requirements WHERE category=? AND content=?",
        (category, clean_content),
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE report_requirements SET active=1, usage_count=usage_count+1, updated_at=? WHERE id=?",
            (now, existing["id"]),
        )
        row = conn.execute("SELECT * FROM report_requirements WHERE id=?", (existing["id"],)).fetchone()
        return dict(row)

    cur = conn.execute(
        """
        INSERT INTO report_requirements(
            title, category, content, source, report_type, active, usage_count, meta_json, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, 1, 1, ?, ?, ?)
        """,
        (
            clean_title,
            category,
            clean_content,
            source,
            report_type,
            json.dumps(meta or {}, ensure_ascii=False),
            now,
            now,
        ),
    )
    row = conn.execute("SELECT * FROM report_requirements WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)
