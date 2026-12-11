"""Quick-note / voice-dictation & pasted WeChat chat parser -> WorkEvent ingestion."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from backend.db import insert_work_event, log_run, now_iso

# Words stripped only from synthesized factual summary (raw_excerpt stays 100% verbatim)
SOFT_FILLERS = [
    "非常", "特别", "极其", "超级", "真的", "其实", "基本上", "大概就是",
    "我觉得", "我认为", "嗯，", "呃，", "啊，", "然后呢，", "就是说",
]

RISK_HINTS = (
    "风险", "卡点", "未闭环", "阻塞", "延期", "未确认", "未返回", "缺失",
    "问题", "报错", "失败", "超时", "待解决", "未定", "未锁定", "暂停", "担忧", "阻力",
)
NEXT_HINTS = (
    "下步", "下一步", "下周", "明天", "计划", "待办", "安排", "预计",
    "需要跟进", "准备", "打算", "todo", "待完成", "前完成", "周前", "号前",
)
DELIVERABLE_HINTS = (
    "输出", "交付", "定稿", "上线", "发布", "提交", "文档", "prd", "方案",
    "报价", "录屏", "原型", "报告", "纪要", "表格", "代码", "打包", "完成",
)
MEETING_HINTS = (
    "会议", "沟通会", "演示", "拜访", "评审", "对齐", "复盘会", "启动会",
    "电话", "访谈", "交流", "宣讲", "分享会",
)


def strip_fillers(text: str) -> str:
    out = text.strip()
    out = re.sub(r"^[\-\*•·\d]+[\.、\)\）\s]+", "", out).strip()
    for w in SOFT_FILLERS:
        out = out.replace(w, "")
    out = re.sub(r"\s+", " ", out).strip(" ；;，,")
    return out


def classify_line(line: str) -> Tuple[str, str]:
    """Return (event_type, status)."""
    low = line.lower()
    if any(k in low for k in RISK_HINTS):
        return "risk", "open"
    if any(k in low for k in NEXT_HINTS):
        return "next_step", "open"
    if any(k in low for k in MEETING_HINTS):
        return "meeting", "done"
    if any(k in low for k in DELIVERABLE_HINTS):
        return "deliverable", "done"
    return "fact", "done"


def detect_entity_name(
    conn: sqlite3.Connection,
    raw_text: str,
    lines: List[str],
    explicit_entity: Optional[str] = None,
) -> Tuple[str, List[str]]:
    """Detect or infer entity name from explicit marker, existing aliases, or first line."""
    if explicit_entity and explicit_entity.strip():
        return explicit_entity.strip(), lines

    # 1. Explicit bracket/prefix on first line: 【星云制造】 / 星云制造： / 群：xxx
    first = lines[0].strip() if lines else ""
    m_bracket = re.match(r"^[【\[]([^】\]]{2,28})[】\]][：:\s]*(.*)$", first)
    if m_bracket:
        name = m_bracket.group(1).strip()
        rest = m_bracket.group(2).strip()
        rem = ([rest] if rest else []) + lines[1:]
        return name, rem

    m_colon = re.match(r"^(?:项目|客户|群|主题|事项)?[：:\s]*([\u4e00-\u9fa5A-Za-z0-9\-\s]{2,22})[：:]\s*(.*)$", first)
    if m_colon:
        cand = m_colon.group(1).strip()
        # Avoid mistaking "1. 本周" or "现状" as an entity name
        if cand not in ("本周", "现状", "事实", "下步", "风险", "未闭环", "计划", "总结", "我"):
            rest = m_colon.group(2).strip()
            rem = ([rest] if rest else []) + lines[1:]
            return cand, rem

    # 2. If first line is short standalone title (<= 16 chars, no verb punctuation) and >= 2 lines
    if len(lines) >= 2 and 2 <= len(first) <= 18 and not re.search(r"[，。！？；,.!?;]", first):
        if not re.match(r"^[\d\-\*]", first):
            return first, lines[1:]

    # 3. Match existing entities & aliases inside full text
    rows = conn.execute("SELECT name, aliases_json FROM entities").fetchall()
    best_name = None
    best_len = 0
    for r in rows:
        candidates = [r["name"]] + json.loads(r["aliases_json"] or "[]")
        for c in candidates:
            c = c.strip()
            if len(c) >= 2 and c.lower() in raw_text.lower() and len(c) > best_len:
                best_name = r["name"]
                best_len = len(c)
    if best_name:
        return best_name, lines

    # 4. Heuristic extraction for Chinese company/project phrase like "星云科技"
    m_ent = re.search(r"([\u4e00-\u9fa5]{2,8}(?:陶瓷|科技|集团|银行|汽车|医疗|电子|钢铁|项目|系统|助手|群))", raw_text)
    if m_ent:
        return m_ent.group(1), lines

    return "速记待归类事项", lines


def parse_wechat_blocks(raw_text: str) -> Tuple[Optional[str], List[Dict[str, str]]]:
    """Parse pasted WeChat chat text into sender + message items."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    group_name: Optional[str] = None
    items: List[Dict[str, str]] = []

    if lines:
        m_grp = re.match(r"^(?:微信群|群名|群聊|来源)?[：:\s]*[【\[「“]?([^】\]」”\n]{2,30}群[^】\]」”\n]{0,10})[】\]」”]?$", lines[0])
        if m_grp:
            group_name = m_grp.group(1).strip()
            lines = lines[1:]

    current_sender = "微信成员"
    current_time = ""
    for ln in lines:
        # Format A: "张三 2026-12-05 20:15" or "张三 14:23"
        m_head = re.match(r"^([^\s：:]{1,16})\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?|\d{2}:\d{2})$", ln)
        if m_head:
            current_sender = m_head.group(1)
            current_time = m_head.group(2)
            continue
        # Format B: "张三：内容..." or "张三: 内容..."
        m_inline = re.match(r"^([\u4e00-\u9fa5A-Za-z0-9_\-]{1,12})[：:]\s*(.+)$", ln)
        if m_inline and m_inline.group(1) not in ("http", "https", "现状", "事实", "下步", "风险", "未闭环"):
            current_sender = m_inline.group(1)
            msg = m_inline.group(2).strip()
            if msg:
                items.append({"sender": current_sender, "time": current_time, "text": msg})
            continue
        # Otherwise treat as message body
        if len(ln) >= 2:
            items.append({"sender": current_sender, "time": current_time, "text": ln})

    return group_name, items


def ingest_quick_note(
    conn: sqlite3.Connection,
    raw_text: str,
    *,
    mode: str = "quick_note",
    explicit_entity: Optional[str] = None,
    occurred_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Ingest unstructured multi-line notes or pasted WeChat messages into SQLite."""
    text = (raw_text or "").strip()
    if not text:
        return {"ok": False, "error": "输入内容为空"}

    base_ts = (
        f"{occurred_date} {datetime.now().strftime('%H:%M:%S')}"
        if occurred_date
        else now_iso()
    )

    source = "wechat_local" if mode == "wechat_paste" else "quick_note"
    source_ref = "底部 Chat Bar 微信片段投喂" if mode == "wechat_paste" else "底部 Chat Bar 速记回填"

    raw_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    # Support single-paragraph dictation split by Chinese periods/semicolons
    if len(raw_lines) == 1 and len(raw_lines[0]) > 35:
        split_parts = [p.strip() for p in re.split(r"[。；;]+", raw_lines[0]) if p.strip()]
        if len(split_parts) >= 2:
            raw_lines = split_parts

    wechat_items: List[Dict[str, str]] = []
    if mode == "wechat_paste":
        grp, wechat_items = parse_wechat_blocks(text)
        if grp:
            source_ref = f"微信群：{grp}"
            if not explicit_entity:
                explicit_entity = grp

    entity_name, content_lines = detect_entity_name(conn, text, raw_lines, explicit_entity)
    existed_before = (
        conn.execute("SELECT id FROM entities WHERE name=?", (entity_name,)).fetchone() is not None
    )

    entries: List[Tuple[str, str, str, str]] = []  # (actor, clean_content, raw_excerpt, ts)
    if mode == "wechat_paste" and wechat_items:
        for item in wechat_items:
            clean = strip_fillers(item["text"])
            if len(clean) < 3:
                continue
            ts = base_ts
            if item["time"] and len(item["time"]) >= 16:
                ts = item["time"] if len(item["time"]) == 19 else item["time"] + ":00"
            entries.append((item["sender"], clean, f"{item['sender']}：{item['text']}", ts))
    else:
        for ln in content_lines:
            clean = strip_fillers(ln)
            if len(clean) < 2:
                continue
            entries.append(("我", clean, ln, base_ts))

    added = 0
    skipped = 0
    breakdown: Dict[str, int] = {"fact": 0, "deliverable": 0, "meeting": 0, "risk": 0, "next_step": 0}
    created_ids: List[str] = []

    for actor, clean, raw_ex, ts in entries:
        ev_type, ev_status = classify_line(clean)
        ev_id = insert_work_event(
            conn,
            entity_name=entity_name,
            event_type=ev_type,
            source=source,
            content=clean,
            occurred_at=ts,
            actor=actor,
            role="owner" if actor == "我" else "contributor",
            source_ref=source_ref,
            raw_excerpt=raw_ex,
            evidence_layer="raw",
            status=ev_status,
            entity_status="口述回填" if mode != "wechat_paste" else "微信同步",
        )
        if ev_id:
            added += 1
            breakdown[ev_type] = breakdown.get(ev_type, 0) + 1
            created_ids.append(ev_id)
        else:
            skipped += 1

    log_run(
        conn,
        "wechat_export" if mode == "wechat_paste" else "local_kb",
        "ok",
        added_count=added,
        skipped_count=skipped,
        detail=f"实体「{entity_name}」新增 {added} 条事件（去重跳过 {skipped} 条）",
    )
    conn.commit()

    return {
        "ok": True,
        "entity_name": entity_name,
        "created_entity": not existed_before,
        "added_count": added,
        "skipped_count": skipped,
        "breakdown": breakdown,
        "event_ids": created_ids,
        "source": source,
    }
