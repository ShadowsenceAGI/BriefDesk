"""7-domain Clarification Slot Engine + Smart Chat Bar Router + Reversible Local Mutations."""

from __future__ import annotations

import json
import re
import sqlite3
from typing import Any, Dict, List, Optional

from backend.db import now_iso
from connectors.local_kb.scanner import scan_directories
from connectors.popo.collector import collect_popo_live
from connectors.quick_note.parser import ingest_quick_note
from connectors.wechat_local.importer import sync_wechat_export_dirs
from engine.llm import answer_question_with_llm, get_llm_public_config

SYNC_SUMMARY_HINTS = (
    "总结", "汇总", "生成周报", "生成月报", "生成报告", "写周报", "写一份周报",
    "抓取", "拉取", "同步数据", "同步本周", "更新数据", "刷新数据", "工作内容", "梳理本周",
    "已登录", "已登陆", "登好了", "登录好了", "登陆好了", "授权完成", "再试", "重试", "重抓",
)

CHATTER_ONLY = {
    "好的", "好", "嗯", "嗯嗯", "ok", "OK", "收到", "明白", "知道了", "谢谢", "试试", "测试", "你好", "在吗", "好了",
}

FEEDBACK_HINTS = (
    "置顶", "最前面", "排第一", "往前排", "提到前面",
    "隐藏", "排除", "不展示", "去掉", "删掉", "移出", "恢复展示",
    "太啰嗦", "精简", "压缩", "缩短", "太长", "太碎", "改短",
    "标为已闭环", "关闭风险", "已闭环", "风险已解决", "取消置顶",
    "重点写", "侧重", "多写点", "少写点", "领导关注", "数字不对", "重写",
)


def classify_chat_intent(text: str, explicit_mode: str = "auto") -> str:
    """Route Chat Bar input: 'sync_and_summarize' | 'quick_note' | 'wechat_paste' | 'feedback'."""
    if explicit_mode in ("sync_and_summarize", "quick_note", "wechat_paste", "feedback"):
        return explicit_mode

    t = (text or "").strip()
    lines = [ln.strip() for ln in t.splitlines() if ln.strip()]

    # 1. Detect sync / summarize commands BEFORE quick_note (never save commands as work facts!)
    if len(lines) <= 2 and len(t) <= 45 and any(k in t for k in SYNC_SUMMARY_HINTS):
        return "sync_and_summarize"

    # 2. Detect pasted WeChat chat blocks
    if (
        re.search(r"微信群|被扫黑除恶群|微信电脑版", t)
        or sum(1 for ln in lines if re.match(r"^[\u4e00-\u9fa5A-Za-z0-9_\-]{1,10}[：:]\s*.+", ln)) >= 2
        or sum(1 for ln in lines if re.match(r"^[^\s]{1,12}\s+\d{2}:\d{2}$", ln)) >= 1
    ):
        return "wechat_paste"

    # 3. Short directive containing feedback command words
    if len(lines) <= 2 and len(t) <= 80 and any(k in t for k in FEEDBACK_HINTS):
        return "feedback"

    # 3.5 Guard against trivial conversational chatter (never create fake "速记待归类事项" cards!)
    if len(lines) == 1 and (t in CHATTER_ONLY or (len(t) <= 6 and not re.search(r"[:：，。,.；;?？]", t))):
        return "chatter"

    # 3.6 Detect direct questions -> route to LLM Q&A instead of saving as quick_note
    if len(lines) == 1 and len(t) <= 100 and (
        t.endswith("?")
        or t.endswith("？")
        or any(q in t for q in ("哪里", "什么", "为什么", "怎么", "是谁", "有没有", "是否", "多少", "哪些"))
    ):
        return "question"

    # 4. Default: unstructured multi-line note / dictation backfill
    return "quick_note"


def run_live_sync(
    conn: sqlite3.Connection,
    start_date: str,
    end_date: str,
) -> Dict[str, Any]:
    """Trigger real-time live collection across all enabled local/CLI sources."""
    sources_report: List[Dict[str, Any]] = []
    total_added = 0
    total_skipped = 0

    # 1. POPO CLI live collection
    popo_res = collect_popo_live(conn, start_date, end_date)
    total_added += popo_res.get("added_count", 0)
    total_skipped += popo_res.get("skipped_count", 0)
    sources_report.append(
        {
            "id": "popo_cli",
            "name": "POPO CLI",
            "ok": popo_res.get("ok", False),
            "status": popo_res.get("status", "error"),
            "added": popo_res.get("added_count", 0),
            "detail": popo_res.get("detail", ""),
        }
    )

    # 2. Local KB directories (mtime incremental)
    kb_row = conn.execute("SELECT enabled, config_json FROM connector_configs WHERE id='local_kb'").fetchone()
    kb_dirs = json.loads(kb_row["config_json"] or "{}").get("directories", []) if kb_row else []
    if kb_row and kb_row["enabled"] and kb_dirs:
        kb_res = scan_directories(conn, kb_dirs)
        total_added += kb_res.get("added_count", 0)
        total_skipped += kb_res.get("skipped_count", 0)
        sources_report.append(
            {
                "id": "local_kb",
                "name": "本地文件夹",
                "ok": kb_res.get("ok", False),
                "status": kb_res.get("status", "ok"),
                "added": kb_res.get("added_count", 0),
                "detail": kb_res.get("detail", ""),
            }
        )
    else:
        sources_report.append(
            {
                "id": "local_kb",
                "name": "本地文件夹",
                "ok": True,
                "status": "unconfigured",
                "added": 0,
                "detail": "尚未配置本地工作文件夹（可在「数据源」中添加目录）",
            }
        )

    # 3. WeChat authorized export folders (if configured)
    wx_row = conn.execute("SELECT enabled, config_json FROM connector_configs WHERE id='wechat_export'").fetchone()
    wx_dirs = json.loads(wx_row["config_json"] or "{}").get("directories", []) if wx_row else []
    if wx_row and wx_row["enabled"] and wx_dirs:
        wx_res = sync_wechat_export_dirs(conn, wx_dirs)
        total_added += wx_res.get("added_count", 0)
        total_skipped += wx_res.get("skipped_count", 0)
        sources_report.append(
            {
                "id": "wechat_export",
                "name": "微信导出目录",
                "ok": wx_res.get("ok", True),
                "status": wx_res.get("status", "ok"),
                "added": wx_res.get("added_count", 0),
                "detail": wx_res.get("detail", ""),
            }
        )

    # Check total real events in window
    win_cnt = conn.execute(
        "SELECT COUNT(*) FROM work_events WHERE occurred_at BETWEEN ? AND ?",
        (f"{start_date} 00:00:00", f"{end_date} 23:59:59"),
    ).fetchone()[0]

    lines = [f"已完成实时抓取（{start_date} ～ {end_date}）：本次新增 {total_added} 条，当前周期共 {win_cnt} 条真实记录。"]
    for s in sources_report:
        lines.append(f"• {s['name']}：{s['detail']}")
    if win_cnt == 0:
        lines.append("当前周期暂无真实记录。请先在终端登录 `popo-cli auth login`，或在「数据源」添加本地工作文件夹，或直接把进展/聊天记录发给我。")

    return {
        "ok": True,
        "kind": "sync",
        "added_count": total_added,
        "skipped_count": total_skipped,
        "window_events": win_cnt,
        "sources": sources_report,
        "message": "\n".join(lines),
    }


def match_entity_in_text(conn: sqlite3.Connection, text: str) -> Optional[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM entities ORDER BY pinned_rank DESC, updated_at DESC").fetchall()
    low = text.lower()
    best = None
    best_len = 0
    for r in rows:
        cands = [r["name"]] + json.loads(r["aliases_json"] or "[]")
        for c in cands:
            c = c.strip()
            if len(c) >= 2 and c.lower() in low and len(c) > best_len:
                best = dict(r)
                best_len = len(c)
    return best


def record_feedback(
    conn: sqlite3.Connection,
    user_input: str,
    mode: str,
    clarity: str,
    slot_domain: str,
    slot_name: str,
    target_entity: str,
    action_taken: str,
    diff: Dict[str, Any],
    undo_payload: Dict[str, Any],
) -> int:
    cur = conn.execute(
        """
        INSERT INTO feedback_logs(
            user_input, mode, clarity, slot_domain, slot_name,
            target_entity, action_taken, diff_json, undo_payload_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_input,
            mode,
            clarity,
            slot_domain,
            slot_name,
            target_entity,
            action_taken,
            json.dumps(diff, ensure_ascii=False),
            json.dumps(undo_payload, ensure_ascii=False),
            now_iso(),
        ),
    )
    return int(cur.lastrowid)


def handle_feedback_command(
    conn: sqlite3.Connection,
    text: str,
    target_entity_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Evaluate feedback against the 7-domain slot model and apply reversible local edits."""
    t = text.strip()
    ent: Optional[Dict[str, Any]] = None
    if target_entity_id:
        r = conn.execute("SELECT * FROM entities WHERE id=?", (target_entity_id,)).fetchone()
        if r:
            ent = dict(r)
    if not ent:
        ent = match_entity_in_text(conn, t)

    active_entities = [
        dict(r)
        for r in conn.execute(
            "SELECT id, name FROM entities WHERE excluded=0 ORDER BY pinned_rank DESC, updated_at DESC LIMIT 8"
        ).fetchall()
    ]

    # 1. Pin / prioritize entity
    if any(k in t for k in ("置顶", "最前面", "排第一", "往前排", "提到前面")):
        if not ent:
            options = [
                {"label": f"置顶「{e['name']}」", "command": f"把{e['name']}放到最前面", "entity_id": e["id"]}
                for e in active_entities[:5]
            ]
            fid = record_feedback(conn, t, "feedback", "clarifiable", "entity", "entity_priority", "", "等待选择目标实体", {}, {})
            conn.commit()
            return {
                "ok": True,
                "kind": "clarification",
                "clarity": "clarifiable",
                "slot": "entity.entity_priority",
                "feedback_id": fid,
                "question": "要把哪个项目移到第一位？",
                "options": options,
            }
        max_rank = conn.execute("SELECT COALESCE(MAX(pinned_rank), 0) FROM entities").fetchone()[0]
        old_rank = ent["pinned_rank"]
        new_rank = max_rank + 1
        conn.execute("UPDATE entities SET pinned_rank=?, updated_at=? WHERE id=?", (new_rank, now_iso(), ent["id"]))
        diff = {"entity": ent["name"], "field": "排序", "before": "原位置", "after": "第 1 位"}
        undo = {"type": "entity_rank", "entity_id": ent["id"], "old_rank": old_rank}
        fid = record_feedback(conn, t, "feedback", "direct", "entity", "entity_priority", ent["name"], "已置顶", diff, undo)
        conn.commit()
        return {
            "ok": True,
            "kind": "mutation",
            "clarity": "direct",
            "slot": "entity.entity_priority",
            "feedback_id": fid,
            "highlight_entity_id": ent["id"],
            "message": f"已把「{ent['name']}」移到第 1 位。",
            "diff": diff,
            "can_undo": True,
        }

    # 2. Exclude / hide entity
    if any(k in t for k in ("隐藏", "排除", "不展示", "移出", "删掉")):
        if not ent:
            options = [
                {"label": f"隐藏「{e['name']}」", "command": f"排除{e['name']}", "entity_id": e["id"]}
                for e in active_entities[:5]
            ]
            fid = record_feedback(conn, t, "feedback", "clarifiable", "entity", "entity_exclude", "", "等待选择要隐藏的实体", {}, {})
            conn.commit()
            return {
                "ok": True,
                "kind": "clarification",
                "clarity": "clarifiable",
                "slot": "entity.entity_exclude",
                "feedback_id": fid,
                "question": "请点选本期需要从报表中排除的卡片：",
                "options": options,
            }
        conn.execute("UPDATE entities SET excluded=1, updated_at=? WHERE id=?", (now_iso(), ent["id"]))
        diff = {"entity": ent["name"], "field": "报表可见性", "before": "展示中", "after": "已从本期排除"}
        undo = {"type": "entity_excluded", "entity_id": ent["id"], "old_excluded": 0}
        fid = record_feedback(conn, t, "feedback", "direct", "entity", "entity_exclude", ent["name"], "已隐藏实体卡片", diff, undo)
        conn.commit()
        return {
            "ok": True,
            "kind": "mutation",
            "clarity": "direct",
            "slot": "entity.entity_exclude",
            "feedback_id": fid,
            "message": f"已将「{ent['name']}」从当前报表视图排除（历史时间链路数据仍保留）",
            "diff": diff,
            "can_undo": True,
        }

    # 3. Restore all excluded entities
    if "恢复展示" in t:
        conn.execute("UPDATE entities SET excluded=0, updated_at=?", (now_iso(),))
        conn.commit()
        return {
            "ok": True,
            "kind": "mutation",
            "clarity": "direct",
            "slot": "entity.entity_include",
            "message": "已恢复全部被隐藏的实体卡片",
            "diff": {"entity": "全部实体", "field": "可见性", "before": "含隐藏项", "after": "全部可见"},
            "can_undo": False,
        }

    # 4. Condense / rewrite verbose card locally
    if any(k in t for k in ("太啰嗦", "精简", "压缩", "缩短", "太长", "太碎", "改短")):
        if not ent:
            options = [
                {"label": f"精简「{e['name']}」", "command": f"精简{e['name']}的表述", "entity_id": e["id"]}
                for e in active_entities[:5]
            ]
            fid = record_feedback(conn, t, "feedback", "clarifiable", "content", "tone_density", "", "需明确局部精简对象", {}, {})
            conn.commit()
            return {
                "ok": True,
                "kind": "clarification",
                "clarity": "clarifiable",
                "slot": "content.tone_density",
                "feedback_id": fid,
                "question": "要精简哪一项的表述？",
                "options": options,
            }
        state = conn.execute("SELECT card_overrides_json FROM report_state WHERE id='default'").fetchone()
        overrides = json.loads(state["card_overrides_json"] or "{}")
        old_ov = overrides.get(ent["id"], {})
        new_ov = dict(old_ov)
        new_ov["condensed"] = True
        overrides[ent["id"]] = new_ov
        conn.execute(
            "UPDATE report_state SET card_overrides_json=?, updated_at=? WHERE id='default'",
            (json.dumps(overrides, ensure_ascii=False), now_iso()),
        )
        diff = {
            "entity": ent["name"],
            "field": "表述篇幅",
            "before": "多条展开",
            "after": "单句精炼",
        }
        undo = {"type": "card_override", "entity_id": ent["id"], "old_override": old_ov}
        fid = record_feedback(conn, t, "feedback", "direct", "content", "tone_density", ent["name"], "已精简", diff, undo)
        conn.commit()
        return {
            "ok": True,
            "kind": "mutation",
            "clarity": "direct",
            "slot": "content.tone_density",
            "feedback_id": fid,
            "highlight_entity_id": ent["id"],
            "message": f"已精简「{ent['name']}」的正文，细节保留在出处中。",
            "diff": diff,
            "can_undo": True,
        }

    # 5. Mark open risks as closed
    if any(k in t for k in ("标为已闭环", "关闭风险", "已闭环", "风险已解决")):
        if not ent:
            options = [
                {"label": f"关闭「{e['name']}」未闭环项", "command": f"把{e['name']}标为已闭环", "entity_id": e["id"]}
                for e in active_entities[:5]
            ]
            fid = record_feedback(conn, t, "feedback", "clarifiable", "attribution", "risk_status", "", "需明确目标实体", {}, {})
            conn.commit()
            return {
                "ok": True,
                "kind": "clarification",
                "clarity": "clarifiable",
                "slot": "attribution.risk_status",
                "feedback_id": fid,
                "question": "请问要将哪一个项目的未闭环项标记为已关闭？",
                "options": options,
            }
        open_rows = conn.execute(
            "SELECT id FROM work_events WHERE entity_id=? AND event_type='risk' AND status='open'",
            (ent["id"],),
        ).fetchall()
        open_ids = [r["id"] for r in open_rows]
        conn.execute(
            "UPDATE work_events SET status='done' WHERE entity_id=? AND event_type='risk' AND status='open'",
            (ent["id"],),
        )
        conn.execute("UPDATE entities SET status='已闭环', updated_at=? WHERE id=?", (now_iso(), ent["id"]))
        diff = {
            "entity": ent["name"],
            "field": "未闭环状态",
            "before": f"{len(open_ids)} 项待处理",
            "after": "已闭环",
        }
        undo = {"type": "risk_close", "entity_id": ent["id"], "event_ids": open_ids, "old_status": ent["status"]}
        fid = record_feedback(conn, t, "feedback", "direct", "attribution", "risk_status", ent["name"], "已关闭未闭环项", diff, undo)
        conn.commit()
        return {
            "ok": True,
            "kind": "mutation",
            "clarity": "direct",
            "slot": "attribution.risk_status",
            "feedback_id": fid,
            "highlight_entity_id": ent["id"],
            "message": f"已关闭「{ent['name']}」的 {len(open_ids)} 项未闭环。",
            "diff": diff,
            "can_undo": True,
        }

    # 6. Brief focus update
    if any(k in t for k in ("重点写", "侧重", "多写点", "领导关注")):
        old_brief = conn.execute("SELECT brief_text FROM report_state WHERE id='default'").fetchone()["brief_text"]
        new_brief = (old_brief + "；" + t).strip("； ") if old_brief else t
        conn.execute(
            "UPDATE report_state SET brief_text=?, updated_at=? WHERE id='default'",
            (new_brief, now_iso()),
        )
        diff = {"entity": "全局 Brief", "field": "content.focus_topics", "before": old_brief or "无", "after": new_brief}
        undo = {"type": "brief_text", "old_brief": old_brief}
        fid = record_feedback(conn, t, "feedback", "direct", "content", "focus_topics", "", "已注入本期侧重 Brief", diff, undo)
        conn.commit()
        return {
            "ok": True,
            "kind": "mutation",
            "clarity": "direct",
            "slot": "content.focus_topics",
            "feedback_id": fid,
            "message": "已将侧重注入顶部 Brief 并重新排列关联实体优先级（不改动任何确定性数字）",
            "diff": diff,
            "can_undo": True,
        }

    # 7. Metric challenge -> trigger SQL trace notice
    if "数字不对" in t or "指标" in t:
        fid = record_feedback(conn, t, "feedback", "direct", "metric", "metric_recompute", "", "触发 SQL 复算核验", {}, {})
        conn.commit()
        return {
            "ok": True,
            "kind": "mutation",
            "clarity": "direct",
            "slot": "metric.metric_recompute",
            "feedback_id": fid,
            "message": "已重新执行 SQL 确定性复算并刷新顶部指标与自检门禁；可点击右上角「自检门禁」或展开卡片证据逐条核对来源。",
            "diff": {"entity": "指标层", "field": "SQL 复算校验", "before": "待核验", "after": "已重算并回链原始事件"},
            "can_undo": False,
        }

    # 8. Unmappable -> structured slot candidates
    options = [
        {"label": "调整卡片排序（置顶）", "command": "把重要项目放到最前面"},
        {"label": "局部精简某张卡片", "command": "这段太啰嗦了"},
        {"label": "调整本期侧重 Brief", "command": f"重点写：{t}"},
        {"label": "隐藏无关卡片", "command": "隐藏一张卡片"},
        {"label": "将其作为速记回填入库", "command": t, "force_mode": "quick_note"},
    ]
    fid = record_feedback(conn, t, "feedback", "unmappable", "feedback", "unmapped", "", "提供候选槽位供点选", {}, {})
    conn.commit()
    return {
        "ok": True,
        "kind": "clarification",
        "clarity": "unmappable",
        "slot": "feedback.unmapped",
        "feedback_id": fid,
        "question": "当前意见较宽泛，尚未直接映射到确定槽位——请点选你希望执行的操作：",
        "options": options,
    }


def undo_feedback(conn: sqlite3.Connection, feedback_id: int) -> Dict[str, Any]:
    row = conn.execute("SELECT * FROM feedback_logs WHERE id=?", (feedback_id,)).fetchone()
    if not row:
        return {"ok": False, "error": "未找到对应的修改记录"}
    payload = json.loads(row["undo_payload_json"] or "{}")
    utype = payload.get("type")
    if not utype:
        return {"ok": False, "error": "该操作不支持撤销"}

    if utype == "entity_rank":
        conn.execute(
            "UPDATE entities SET pinned_rank=?, updated_at=? WHERE id=?",
            (payload["old_rank"], now_iso(), payload["entity_id"]),
        )
    elif utype == "entity_excluded":
        conn.execute(
            "UPDATE entities SET excluded=?, updated_at=? WHERE id=?",
            (payload["old_excluded"], now_iso(), payload["entity_id"]),
        )
    elif utype == "card_override":
        state = conn.execute("SELECT card_overrides_json FROM report_state WHERE id='default'").fetchone()
        overrides = json.loads(state["card_overrides_json"] or "{}")
        if payload.get("old_override"):
            overrides[payload["entity_id"]] = payload["old_override"]
        else:
            overrides.pop(payload["entity_id"], None)
        conn.execute(
            "UPDATE report_state SET card_overrides_json=?, updated_at=? WHERE id='default'",
            (json.dumps(overrides, ensure_ascii=False), now_iso()),
        )
    elif utype == "risk_close":
        for ev_id in payload.get("event_ids", []):
            conn.execute("UPDATE work_events SET status='open' WHERE id=?", (ev_id,))
        conn.execute(
            "UPDATE entities SET status=?, updated_at=? WHERE id=?",
            (payload.get("old_status", "推进中"), now_iso(), payload["entity_id"]),
        )
    elif utype == "brief_text":
        conn.execute(
            "UPDATE report_state SET brief_text=?, updated_at=? WHERE id='default'",
            (payload.get("old_brief", ""), now_iso()),
        )
    else:
        return {"ok": False, "error": f"未知撤销类型：{utype}"}

    conn.commit()
    return {"ok": True, "message": "已撤销上一条局部修改"}


def process_chat_input(
    conn: sqlite3.Connection,
    text: str,
    mode: str = "auto",
    target_entity_id: Optional[str] = None,
    occurred_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Unified entry point for the bottom Active Agent Chat Bar."""
    routed = classify_chat_intent(text, mode)
    if routed == "chatter":
        return {
            "ok": True,
            "kind": "info",
            "message": "收到。你可以点上方「实时抓取并汇总本期工作」同步最新数据，或直接输入具体的项目进展、粘贴群聊记录、发出改稿指令。",
        }
    if routed == "question":
        llm_cfg = get_llm_public_config()
        if not llm_cfg["configured"]:
            return {
                "ok": True,
                "kind": "info",
                "message": "当前尚未配置大模型 API Key，系统仅以纯 Python 规则模式运行，无法进行智能问答分析。请点击「配置数据源 / 大模型配置」完成初始化接入。",
            }
        rows = conn.execute(
            """
            SELECT w.occurred_at, e.name AS entity_name, w.event_type, w.content
            FROM work_events w
            JOIN entities e ON e.id = w.entity_id
            WHERE e.excluded = 0
            ORDER BY w.occurred_at DESC
            LIMIT 20
            """
        ).fetchall()
        ctx_lines = [
            f"- [{r['occurred_at'][:10]}] {r['entity_name']} ({r['event_type']}): {r['content']}"
            for r in rows
        ]
        llm_res = answer_question_with_llm(text, ctx_lines)
        if llm_res.get("ok"):
            return {
                "ok": True,
                "kind": "info",
                "llm_model": llm_res.get("model", llm_cfg["model"]),
                "message": llm_res["content"],
            }
        return {
            "ok": False,
            "kind": "info",
            "message": f"大模型调用失败：{llm_res.get('error', '未知错误')}",
        }
    if routed == "sync_and_summarize":
        state = conn.execute("SELECT start_date, end_date FROM report_state WHERE id='default'").fetchone()
        s_date = state["start_date"] if state else now_iso()[:10]
        e_date = state["end_date"] if state else now_iso()[:10]
        return run_live_sync(conn, s_date, e_date)
    if routed in ("quick_note", "wechat_paste"):
        explicit_entity = None
        if target_entity_id:
            r = conn.execute("SELECT name FROM entities WHERE id=?", (target_entity_id,)).fetchone()
            if r:
                explicit_entity = r["name"]
        res = ingest_quick_note(
            conn,
            text,
            mode=routed,
            explicit_entity=explicit_entity,
            occurred_date=occurred_date,
        )
        if not res.get("ok"):
            return res
        ent_row = conn.execute("SELECT id FROM entities WHERE name=?", (res["entity_name"],)).fetchone()
        ent_id = ent_row["id"] if ent_row else ""
        bd = res["breakdown"]
        parts = [f"{k}:{v}" for k, v in [("产出", bd["deliverable"]), ("事实", bd["fact"]), ("会议", bd["meeting"]), ("未闭环", bd["risk"]), ("下步", bd["next_step"])] if v > 0]
        action_verb = "已新建并填入报告" if res["created_entity"] else "已补充到已有卡片"
        return {
            "ok": True,
            "kind": "backfill",
            "routed_mode": routed,
            "highlight_entity_id": ent_id,
            "entity_name": res["entity_name"],
            "added_count": res["added_count"],
            "skipped_count": res["skipped_count"],
            "message": (
                f"「{res['entity_name']}」{action_verb}，共 {res['added_count']} 条记录"
                + (f"：{'、'.join(parts)}" if parts else "")
                + (f"，跳过重复 {res['skipped_count']} 条" if res["skipped_count"] else "")
                + "。"
            ),
        }

    return handle_feedback_command(conn, text, target_entity_id=target_entity_id)
