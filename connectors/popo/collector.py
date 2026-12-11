"""Real POPO CLI user-centric live collector.

Design principles:
- Only collect work the logged-in user actually participated in (sent messages, active groups,
  assigned tasks, own docs, own calendar) — never dump unrelated company/public group chatter.
- Merge related group chats & 1-on-1 DMs into canonical Project / Workstream entities.
- Extract structured signals (deliverables, sub-progress facts, risks/blockers, next steps)
  while preserving full raw excerpts for 3-layer evidence traceability.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from backend.db import insert_work_event, log_run
from engine.llm_client import is_travel_or_logistics_noise, llm_triage_batch

EXTRA_BIN_DIRS = [
    str(Path("~/.npm-global/bin").expanduser()),
    "/opt/homebrew/bin",
    "/usr/local/bin",
]

NOISE_GROUP_KEYWORDS = tuple(
    [
        "租房", "射箭", "网球", "公寓", "内推", "禁言", "俱乐部", "兴趣制造局",
        "全员群", "互助交流群", "认证交流群",
        "开放平台业务沟通群", "外卖", "拼车", "羽毛球", "篮球", "二手", "闲置",
    ]
    + [
        kw.strip()
        for kw in os.environ.get("BRIEFDESK_NOISE_GROUP_KEYWORDS", "").split(",")
        if kw.strip()
    ]
)

CASUAL_CHAT_EXACT = {
    "好", "好的", "嗯", "嗯嗯", "收到", "明白", "ok", "OK", "谢谢", "感谢",
    "是的", "没问题", "可以", "行", "哈哈", "哈哈哈", "对", "对的", "知道了",
    "电梯？", "电梯?", "去闲鱼", "吃饭", "午饭", "晚饭", "下班", "在吗",
}

CASUAL_CHAT_PREFIXES = (
    "抱歉", "不好意思", "拼错了", "等我一刻钟", "我还以为", "去闲鱼", "吃饭", "电梯",
)

WORK_SIGNAL_RE = re.compile(
    r"(?:项目|方案|调研|原型|demo|Demo|DEMO|需求|交付|进度|汇报|客户|评审|接口|系统|产品|文档|材料|闭环|开发|测试|上线|部署|排期|流程|模块|页面|能力|架构|合同|报价|POC|PRD|UR|FS|Agent|ISV|周报)",
    re.IGNORECASE,
)

DELIVERABLE_RE = re.compile(
    r"(?:\.(?:html|docx|doc|pdf|pptx|ppt|xlsx|xls|zip|md|fig|sketch)\b|《[^》]{3,40}》|已输出|交付了|初步搞了一版|原型[_\- ]?V\d|方案[_\- ]?V\d|初稿)",
    re.IGNORECASE,
)

RISK_SIGNAL_RE = re.compile(
    r"(?:卡点|阻塞|风险|缺少|缺失|不该有|不要展示|无法解决|延期|未闭环|待解决|问题在于|难点|瓶颈|较差|成本.*高)",
)

NEXT_STEP_RE = re.compile(
    r"(?:下一步|下周|后续还要补充|待补充|需要优化|入口要优化|计划|预约了下周|接下来|待推进|下期|准备下周)",
)

SALES_REPORT_NOISE_RE = re.compile(r"(?:销售冲刺日报|今日新增有效拜访数|今日回款金额)")


def find_popo_cli() -> str:
    env_path = os.environ.get("PATH", "")
    search_path = os.pathsep.join(EXTRA_BIN_DIRS + [env_path])
    return shutil.which("popo-cli", path=search_path) or ""


def parse_json_output(raw: str) -> Any:
    """Extract first valid JSON object/array from CLI stdout (ignoring trailing notices)."""
    txt = (raw or "").strip()
    if not txt:
        return {}
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        for line in txt.splitlines():
            s = line.strip()
            if s.startswith("{") or s.startswith("["):
                try:
                    return json.loads(s)
                except json.JSONDecodeError:
                    continue
        m = re.search(r"(\{[\s\S]*\})", txt)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
    return {"ok": False, "raw": txt[:300]}


def unwrap_fabric(obj: Any) -> Any:
    """Peel nested Fabric/POPO response envelopes down to the inner business payload."""
    cur = obj
    for _ in range(8):
        if not isinstance(cur, dict):
            return cur
        if "data" in cur and (
            cur.get("code") == "FABRIC_OK"
            or "downstream_http_status" in cur
            or (cur.get("status") == 1 and "message" in cur)
        ):
            cur = cur["data"]
            continue
        break
    return cur


def run_popo_cmd(popo_bin: str, args: List[str], timeout: int = 15) -> Any:
    proc = subprocess.run(
        [popo_bin] + args,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
    parsed = parse_json_output(proc.stdout or proc.stderr)
    if isinstance(parsed, dict):
        code = str(parsed.get("code", ""))
        if parsed.get("ok") is False or (code.startswith("FABRIC_") and code != "FABRIC_OK"):
            raise RuntimeError(parsed.get("message") or code or "POPO CLI 返回错误")
        inner = unwrap_fabric(parsed)
        if isinstance(inner, dict) and inner.get("status") == 0:
            raise RuntimeError(inner.get("message") or "POPO 接口业务失败")
        return inner
    if proc.returncode != 0:
        raise RuntimeError(combined.strip()[:200] or f"exit code {proc.returncode}")
    return parsed


def normalize_ts(val: Any) -> Optional[str]:
    """Normalize ms epoch / sec epoch / ISO / YYYY-MM-DD HH:MM:SS into YYYY-MM-DD HH:MM:SS."""
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        v = float(val)
        if v > 1e12:
            v = v / 1000.0
        if v > 1e9:
            return datetime.fromtimestamp(v).strftime("%Y-%m-%d %H:%M:%S")
        return None
    s = str(val).strip()
    if not s:
        return None
    if s.isdigit():
        return normalize_ts(int(s))
    s_clean = s.replace("T", " ").replace("Z", "").split(".")[0]
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(s_clean[:19], fmt)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return None


def deep_get(obj: Any, *keys: str) -> Any:
    cur = obj
    for k in keys:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return None
    return cur


def clean_chat_text(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", "", raw or "").strip()
    txt = re.sub(r"\[消息卡片\]\s*", "", txt)
    txt = re.sub(r"@[A-Za-z0-9_.\-@]+\s*", "", txt)
    txt = re.sub(r"@[\u4e00-\u9fa5A-Za-z0-9_()（）]{1,18}\s*", "", txt)
    txt = re.sub(r"[ \t]+", " ", txt).strip()
    return txt


def is_casual_noise(text: str, is_file: bool = False) -> bool:
    if is_file:
        return False
    t = text.strip()
    if not t:
        return True
    if t in CASUAL_CHAT_EXACT:
        return True
    if any(t.startswith(p) for p in CASUAL_CHAT_PREFIXES) and len(t) < 28:
        return True
    if re.match(r"^https?://\S+$", t):
        return True
    if SALES_REPORT_NOISE_RE.search(t):
        return True
    if len(t) < 12 and not DELIVERABLE_RE.search(t):
        return True
    return False


def strip_group_suffix(name: str) -> str:
    n = (name or "").strip()
    if not n:
        return ""
    # Unnamed multi-person group like "张三,李四,王五等8人"
    if re.search(r"等\d+人$", n) and ("," in n or "、" in n):
        return ""
    cleaned = re.sub(
        r"(?:项目小群|项目沟通群|技术沟通群|业务沟通群|专项沟通群|沟通群|讨论群|推进群|需求群|对接群|工作群|小群|大群)$",
        "",
        n,
    ).strip(" -_·")
    return cleaned or n


def build_project_registry(raw_group_names: List[str]) -> Dict[str, str]:
    """Map raw group names to canonical project names (merging e.g. 项目A小群 + 项目A技术沟通群 -> 项目A)."""
    stripped = [strip_group_suffix(g) for g in raw_group_names]
    unique_roots = sorted({s for s in stripped if len(s) >= 2}, key=len, reverse=True)
    canonical_map: Dict[str, str] = {}
    for g in raw_group_names:
        base = strip_group_suffix(g)
        if not base:
            continue
        # Prefer the longer canonical project name if base is a prefix (e.g. 星云 -> 星云制造)
        chosen = base
        for cand in unique_roots:
            if len(cand) > len(base) and cand.startswith(base) and len(base) >= 2:
                chosen = cand
                break
        canonical_map[g] = chosen
    return canonical_map


def resolve_project_for_text(
    session_name: str,
    session_type: int,
    text: str,
    group_map: Dict[str, str],
) -> Optional[str]:
    """Resolve a message to a canonical project name, or None if unrelated DM chatter."""
    # Group chat
    if session_type == 3:
        if any(nk in session_name for nk in NOISE_GROUP_KEYWORDS):
            return None
        if session_name in group_map:
            return group_map[session_name]
        base = strip_group_suffix(session_name)
        if base:
            return base
        # Unnamed group ("张三,李四...") -> try matching text against known projects
        for proj in sorted(set(group_map.values()), key=len, reverse=True):
            if proj[:2] in text:
                return proj
        return None

    # 1-on-1 DM: match text against known projects first
    known_projects = sorted(set(group_map.values()), key=len, reverse=True)
    for proj in known_projects:
        key = proj[:2]
        if key in text or proj in text:
            return proj
    # Check optional user-configured project alias keywords via BRIEFDESK_PROJECT_ALIASES_JSON
    # Example: {"ProjectAlpha": ["alpha", "subproject"]}
    raw_aliases = os.environ.get("BRIEFDESK_PROJECT_ALIASES_JSON", "").strip()
    if raw_aliases:
        try:
            alias_map = json.loads(raw_aliases)
            if isinstance(alias_map, dict):
                for canonical, keywords in alias_map.items():
                    if isinstance(keywords, list) and any(str(k) in text for k in keywords if k):
                        for proj in known_projects:
                            if str(canonical) in proj:
                                return proj
                        return str(canonical)
        except Exception:
            pass

    # Skip standalone 1-on-1 DMs that don't clearly belong to a project
    return None


def extract_structured_events(text: str, is_file: bool = False) -> List[Tuple[str, str, str]]:
    """Split a substantive message into typed events: [(event_type, status, cleaned_content), ...]."""
    cleaned = clean_chat_text(text)
    if is_file:
        return [("deliverable", "done", f"交付文件：{cleaned[:110]}")]

    results: List[Tuple[str, str, str]] = []

    # 1. Explicit "下一步" section splitting (very common in structured progress updates)
    next_split = re.split(r"(?:下一步(?:总体)?思路[：:]?|后续还要补充(?:的点)?[：:]?)", cleaned, maxsplit=1)
    main_part = next_split[0].strip()
    next_part = next_split[1].strip() if len(next_split) > 1 else ""

    if next_part:
        # Split numbered sub-plans like （1）... （2）... or 1. ... 2. ...
        sub_plans = re.split(r"(?:(?<=。)|^|\n)\s*(?:[（(]\d+[）)]|\d+[、.)）])\s*", next_part)
        added_next = 0
        for sp in sub_plans:
            sp = sp.strip(" ；;，,。\n")
            if len(sp) >= 8:
                results.append(("next_step", "open", sp[:140]))
                added_next += 1
                if added_next >= 3:
                    break
        if added_next == 0 and len(next_part) >= 8:
            results.append(("next_step", "open", next_part[:140]))

    # 2. Extract deliverables mentioned in main_part (e.g., 《...》 or .zip/.html)
    doc_titles = re.findall(r"《([^》]{3,45})》", main_part)
    if doc_titles:
        joined_docs = "、".join(f"《{d}》" for d in dict.fromkeys(doc_titles[:3]))
        results.append(("deliverable", "done", f"输出文档 {joined_docs}"))
    elif DELIVERABLE_RE.search(main_part) and len(main_part) <= 90:
        results.append(("deliverable", "done", main_part[:130]))

    # 3. Extract explicit blockers/risks/review gaps
    # Check numbered review feedback items (e.g. "1. 需求梳理之后 缺少了 澄清环节 2. 方案评审 缺少了 ...")
    numbered_items = re.findall(r"(?:^|\n|\s)\d+[.、)）]\s*([^\n]+)", main_part)
    if len(numbered_items) >= 2 and RISK_SIGNAL_RE.search(main_part):
        for ni in numbered_items[:4]:
            ni = ni.strip(" ；;，,。")
            if len(ni) >= 6:
                etype = "risk" if RISK_SIGNAL_RE.search(ni) else "fact"
                results.append((etype, "open" if etype == "risk" else "done", ni[:120]))
        return results

    # Check explicit "卡点" clause
    blocker_m = re.search(r"(?:初步判断[：:]?|卡点是[：:]?)(.{10,90}?)(?:。|\n|ISV|$)", main_part)
    if blocker_m and "卡点" in main_part:
        clause = blocker_m.group(0).strip(" 。\n")
        results.append(("risk", "open", clause[:120]))

    # 4. Extract main progress fact(s)
    if main_part and not (doc_titles and len(main_part) <= len("".join(doc_titles)) + 16):
        # Strip greeting like "张总，我近期："
        fact_txt = re.sub(r"^[\u4e00-\u9fa5]{1,4}[哥姐总老师]*[，,\s]*(?:我近期|最近|目前)[：:]?\s*", "", main_part)
        # Split into 1-2 crisp progress statements if very long
        if len(fact_txt) > 150:
            sentences = [s.strip(" ；;，,。") for s in re.split(r"[。\n]+", fact_txt) if len(s.strip()) >= 12]
            for s in sentences[:2]:
                if "卡点" in s and any(r[0] == "risk" for r in results):
                    continue
                if NEXT_STEP_RE.search(s) and not next_part:
                    results.append(("next_step", "open", s[:130]))
                else:
                    results.append(("fact", "done", s[:140]))
        elif len(fact_txt) >= 12:
            if NEXT_STEP_RE.search(fact_txt) and not next_part and not any(k in fact_txt for k in ("已完成", "已交付", "已预约", "收集并分析")):
                results.append(("next_step", "open", fact_txt[:140]))
            else:
                results.append(("fact", "done", fact_txt[:140]))

    return results


def collect_popo_live(
    conn: sqlite3.Connection,
    start_date: str,
    end_date: str,
) -> Dict[str, Any]:
    """Run user-centric live POPO CLI collection for [start_date, end_date]."""
    popo_bin = find_popo_cli()
    if not popo_bin:
        detail = "未检测到 popo-cli，请先安装并登录（https://cli.popo.netease.com/#install）"
        log_run(conn, "popo_cli", "not_installed", 0, 0, detail)
        conn.commit()
        return {"ok": False, "status": "not_installed", "added_count": 0, "detail": detail}

    # 1. Explicit Auth Pre-check -> identify current user
    try:
        user_info = run_popo_cmd(popo_bin, ["popo", "task_user_info"], timeout=10)
    except Exception as exc:
        msg = str(exc)
        if "登录" in msg or "AUTH" in msg.upper() or "403" in msg:
            detail = f"POPO CLI 未登录或认证失效，请先完成登录（{msg[:90]}）"
            status = "auth_required"
        else:
            detail = f"POPO CLI 连接失败：{msg[:120]}"
            status = "error"
        log_run(conn, "popo_cli", status, 0, 0, detail)
        conn.commit()
        return {"ok": False, "status": status, "added_count": 0, "detail": detail}

    my_uid = (user_info.get("uid") if isinstance(user_info, dict) else "") or ""
    my_name = (user_info.get("name") if isinstance(user_info, dict) else "") or ""

    start_ts = f"{start_date} 00:00:00"
    end_ts = f"{end_date} 23:59:59"
    start_ms = int(datetime.strptime(start_ts, "%Y-%m-%d %H:%M:%S").timestamp() * 1000)
    end_ms = int(datetime.strptime(end_ts, "%Y-%m-%d %H:%M:%S").timestamp() * 1000)
    now_dt = datetime.now()
    now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
    overdue_cutoff = (now_dt - timedelta(days=45)).strftime("%Y-%m-%d %H:%M:%S")

    added = 0
    skipped = 0
    counts = {"tasks": 0, "docs": 0, "calendar": 0, "messages": 0}
    warnings: List[str] = []

    # 2. Fetch MY OWN sent messages in window (100% user-relevant + discovers active work groups!)
    my_msgs: List[Dict[str, Any]] = []
    active_groups: Dict[str, str] = {}  # tid -> raw group name
    if my_uid:
        try:
            sid = ""
            for page in range(2):
                args = [
                    "popo", "message_search",
                    "type=1", f"page={page}", "pageSize=40", "msgType=0",
                    f'contactList=["{my_uid}"]',
                    f"timeStart={start_ms}", f"timeEnd={end_ms}",
                ]
                if sid:
                    args.append(f"sid={sid}")
                mres = run_popo_cmd(popo_bin, args, timeout=12)
                if not isinstance(mres, dict):
                    break
                sid = str(mres.get("sid") or sid)
                batch = mres.get("result_list") or []
                if not isinstance(batch, list) or not batch:
                    break
                for m in batch:
                    if not isinstance(m, dict):
                        continue
                    my_msgs.append(m)
                    if m.get("sessionType") == 3:
                        gid = str(m.get("session_id") or "")
                        gname = (m.get("sessionName") or "").strip()
                        if gid and gname and not any(nk in gname for nk in NOISE_GROUP_KEYWORDS):
                            active_groups[gid] = gname
                if not mres.get("has_more"):
                    break
        except Exception as exc:
            warnings.append(f"个人消息抓取异常：{str(exc)[:80]}")

    group_map = build_project_registry(list(active_groups.values()))
    seen_msg_ids: Set[str] = set()

    # Ingest my own substantive messages (group + work DMs)
    for m in my_msgs:
        mid = str(m.get("msg_id") or "")
        if mid and mid in seen_msg_ids:
            continue
        if mid:
            seen_msg_ids.add(mid)
        is_file = str(m.get("msg_type") or "") == "171" or m.get("msgToken") == "[文件]"
        raw_body = (m.get("content") or m.get("body") or "").strip()
        cleaned = clean_chat_text(raw_body)
        if is_casual_noise(cleaned, is_file=is_file):
            continue
        occ = normalize_ts(m.get("t_msg")) or now_str
        if not (start_ts <= occ <= end_ts):
            continue
        sname = (m.get("sessionName") or "").strip()
        stype = int(m.get("sessionType") or 1)
        proj = resolve_project_for_text(sname, stype, cleaned, group_map)
        if not proj:
            continue
        src_ref = f"POPO 群：{sname}" if stype == 3 else f"POPO 沟通：{sname}"
        for ev_type, ev_status, ev_text in extract_structured_events(raw_body, is_file=is_file):
            ev_id = insert_work_event(
                conn,
                entity_name=proj[:22],
                event_type=ev_type,
                source="popo_im",
                content=ev_text,
                occurred_at=occ,
                actor=my_name or "我",
                role="owner",
                source_ref=src_ref,
                raw_excerpt=f"{my_name or '我'}（{sname}）：{cleaned[:260]}",
                evidence_layer="raw",
                status=ev_status,
            )
            if ev_id:
                added += 1
                counts["messages"] += 1
            else:
                skipped += 1

    # 3. Query teammates' substantive feedback ONLY in groups where I actually participated this week!
    for gid, gname in list(active_groups.items())[:8]:
        proj = group_map.get(gname) or strip_group_suffix(gname)
        if not proj:
            continue
        try:
            mres = run_popo_cmd(
                popo_bin,
                [
                    "popo", "message_search",
                    "type=1", "page=0", "pageSize=20", "msgType=0",
                    f'sessionList=["{gid}"]',
                    f"timeStart={start_ms}", f"timeEnd={end_ms}",
                ],
                timeout=10,
            )
            msgs = mres.get("result_list") if isinstance(mres, dict) else []
            if not isinstance(msgs, list):
                continue
            for msg in msgs:
                if not isinstance(msg, dict):
                    continue
                mid = str(msg.get("msg_id") or "")
                if mid and mid in seen_msg_ids:
                    continue
                nfrom = str(msg.get("nfrom") or "")
                if my_uid and nfrom == my_uid:
                    continue  # already handled in Step 2
                raw_body = (msg.get("content") or msg.get("body") or "").strip()
                cleaned = clean_chat_text(raw_body)
                if is_casual_noise(cleaned, is_file=False):
                    continue
                # Require direct relevance: mentions me OR substantive review/feedback/decision signal
                mentions_me = bool(my_name and (my_name in raw_body))
                has_review_signal = bool(
                    len(cleaned) >= 18
                    and (RISK_SIGNAL_RE.search(cleaned) or NEXT_STEP_RE.search(cleaned) or WORK_SIGNAL_RE.search(cleaned))
                )
                if not (mentions_me or has_review_signal):
                    continue
                occ = normalize_ts(msg.get("t_msg")) or now_str
                if not (start_ts <= occ <= end_ts):
                    continue
                sender = (msg.get("memberName") or msg.get("fromName") or "群成员").strip()
                if mid:
                    seen_msg_ids.add(mid)
                for ev_type, ev_status, ev_text in extract_structured_events(raw_body, is_file=False):
                    # Prefix teammate review context cleanly
                    labeled = f"{sender}反馈：{ev_text}" if ev_type == "fact" and not ev_text.startswith(sender) else ev_text
                    ev_id = insert_work_event(
                        conn,
                        entity_name=proj[:22],
                        event_type=ev_type,
                        source="popo_im",
                        content=labeled[:150],
                        occurred_at=occ,
                        actor=sender,
                        role="contributor",
                        source_ref=f"POPO 群：{gname}",
                        raw_excerpt=f"{sender}：{cleaned[:260]}",
                        evidence_layer="raw",
                        status=ev_status,
                    )
                    if ev_id:
                        added += 1
                        counts["messages"] += 1
                    else:
                        skipped += 1
        except Exception:
            continue

    # 4. Tasks (created or completed in window, or recently overdue within 45 days)
    try:
        res = run_popo_cmd(popo_bin, ["popo", "task_list", "navigatorId=assignee"], timeout=15)
        items = res.get("list") if isinstance(res, dict) else (res if isinstance(res, list) else [])
        if isinstance(items, list):
            for tk in items:
                title = (tk.get("title") or tk.get("name") or "").strip()
                if not title:
                    continue
                created_at = normalize_ts(tk.get("createTime") or tk.get("createdAt"))
                deadline = normalize_ts(tk.get("deadline") or tk.get("dueDate"))
                done_at = normalize_ts(tk.get("completeTime") or tk.get("finishTime") or tk.get("completedAt"))
                if not done_at and isinstance(tk.get("assignees"), list):
                    for a in tk["assignees"]:
                        if isinstance(a, dict) and a.get("completeTime"):
                            done_at = normalize_ts(a.get("completeTime"))
                            break
                is_done = bool(tk.get("completed") in (1, True, "1"))
                is_recent_overdue = (not is_done) and bool(deadline) and overdue_cutoff <= deadline < now_str

                include = False
                occ = created_at or deadline or now_str
                if is_done and done_at and start_ts <= done_at <= end_ts:
                    include = True
                    occ = done_at
                elif (not is_done) and created_at and start_ts <= created_at <= end_ts:
                    include = True
                    occ = created_at
                elif is_recent_overdue:
                    include = True
                    occ = deadline or now_str
                if not include:
                    continue

                ev_type = "deliverable" if is_done else ("risk" if is_recent_overdue else "next_step")
                ev_status = "done" if is_done else "open"
                ent_name = (tk.get("projectName") or tk.get("groupName") or title[:18]).strip()
                if ent_name in ("其他", "默认"):
                    ent_name = title[:18]
                ev_id = insert_work_event(
                    conn,
                    entity_name=ent_name,
                    event_type=ev_type,
                    source="popo_task",
                    content=f"任务「{title}」" + ("（已逾期）" if is_recent_overdue else ("（已完成）" if is_done else "")),
                    occurred_at=occ,
                    source_ref=f"POPO 任务 #{tk.get('taskId') or tk.get('id') or ''}",
                    raw_excerpt=f"标题：{title} | 截止：{deadline or '无'} | 状态：{'已完成' if is_done else '进行中'}",
                    evidence_layer="data",
                    status=ev_status,
                )
                if ev_id:
                    added += 1
                    counts["tasks"] += 1
                else:
                    skipped += 1
    except Exception as exc:
        warnings.append(f"任务抓取异常：{str(exc)[:80]}")

    # 5. Calendar (day by day, capped at 7 days) — with travel/logistics denoising + optional LLM triage
    known_projects = sorted(set(group_map.values()), key=len, reverse=True)
    raw_calendar_items: List[Dict[str, Any]] = []
    try:
        dt_s = datetime.strptime(start_date[:10], "%Y-%m-%d")
        dt_e = datetime.strptime(end_date[:10], "%Y-%m-%d")
        total_days = min(7, max(1, (dt_e - dt_s).days + 1))
        cur_dt = dt_e - timedelta(days=total_days - 1)
        while cur_dt <= dt_e:
            day_str = cur_dt.strftime("%Y-%m-%d")
            try:
                res = run_popo_cmd(popo_bin, ["popo", "calendar_schedule_list", f"date={day_str}"], timeout=8)
                scheds = res if isinstance(res, list) else (res.get("list") if isinstance(res, dict) else [])
                if isinstance(scheds, list):
                    for sc in scheds:
                        if not isinstance(sc, dict):
                            continue
                        subject = (sc.get("subject") or sc.get("title") or sc.get("summary") or "").strip()
                        if not subject:
                            continue
                        occ = normalize_ts(sc.get("startTime") or sc.get("start")) or f"{day_str} 10:00:00"
                        raw_calendar_items.append({"kind": "calendar", "title": subject, "body": subject, "occurred_at": occ})
            except Exception:
                pass
            cur_dt += timedelta(days=1)

        triage_map: Dict[int, Dict[str, Any]] = {}
        triage_res = llm_triage_batch(raw_calendar_items, known_projects) if raw_calendar_items else None
        if triage_res:
            for item in triage_res:
                if isinstance(item, dict) and isinstance(item.get("idx"), int):
                    triage_map[item["idx"]] = item

        for idx, cal in enumerate(raw_calendar_items):
            subject = cal["title"]
            occ = cal["occurred_at"]
            decision = triage_map.get(idx)

            if decision:
                action = decision.get("action", "keep")
                if action == "drop":
                    skipped += 1
                    continue
                target_proj = (decision.get("target_project") or "").strip()
                if is_travel_or_logistics_noise(subject) and (not target_proj or target_proj not in known_projects):
                    skipped += 1
                    continue
                ent_name = target_proj or subject[:20]
                ev_type = decision.get("event_type") or ("fact" if action == "merge_as_context" else "meeting")
                content = (decision.get("summary") or (f"参会：{subject}" if ev_type == "meeting" else subject)).strip()
            else:
                # Deterministic fallback: never turn train tickets / flights / hotels into standalone work cards
                if is_travel_or_logistics_noise(subject):
                    skipped += 1
                    continue
                ent_name = subject[:20]
                for kp in known_projects:
                    if kp[:2] in subject:
                        ent_name = kp
                        break
                ev_type = "meeting"
                content = f"参会：{subject}"

            ev_id = insert_work_event(
                conn,
                entity_name=ent_name[:22],
                event_type=ev_type,
                source="popo_calendar",
                content=content[:150],
                occurred_at=occ,
                source_ref="POPO 日历",
                raw_excerpt=f"日程：{subject} | 时间：{occ}",
                evidence_layer="data",
                status="done",
            )
            if ev_id:
                added += 1
                counts["calendar"] += 1
            else:
                skipped += 1
    except Exception as exc:
        warnings.append(f"日历抓取异常：{str(exc)[:80]}")

    # 6. Documents (deduplicated by docId)
    try:
        res = run_popo_cmd(popo_bin, ["popo", "doc_get_folder_children", "folderId=0"], timeout=12)
        docs = res.get("list") if isinstance(res, dict) else (res if isinstance(res, list) else [])
        seen_docs = set()
        if isinstance(docs, list):
            for doc in docs:
                if not isinstance(doc, dict) or doc.get("type") == 0:
                    continue
                did = str(doc.get("docId") or doc.get("id") or "")
                if not did or did in seen_docs:
                    continue
                seen_docs.add(did)
                dtitle = (doc.get("name") or doc.get("title") or "").strip()
                if not dtitle or dtitle == "未命名文档":
                    continue
                occ = normalize_ts(doc.get("updateTime") or doc.get("createdAt") or doc.get("createTime"))
                if not occ or not (start_ts <= occ <= end_ts):
                    continue
                ent_name = dtitle[:20]
                for kp in known_projects:
                    if kp[:2] in dtitle:
                        ent_name = kp
                        break
                ev_id = insert_work_event(
                    conn,
                    entity_name=ent_name,
                    event_type="deliverable",
                    source="popo_doc",
                    content=f"更新文档《{dtitle}》",
                    occurred_at=occ,
                    source_ref=f"POPO 文档 #{did}",
                    raw_excerpt=f"文档标题：《{dtitle}》 | 时间：{occ}",
                    evidence_layer="data",
                    status="done",
                )
                if ev_id:
                    added += 1
                    counts["docs"] += 1
                else:
                    skipped += 1
    except Exception as exc:
        warnings.append(f"文档抓取异常：{str(exc)[:80]}")

    who = f"（{my_name}）" if my_name else ""
    detail = (
        f"POPO{who} 实时抓取完成：已聚焦本人参与的 {len(active_groups)} 个工作群，新增 {added} 条有效记录"
        f"（任务 {counts['tasks']} / 文档 {counts['docs']} / 日历 {counts['calendar']} / 沟通进展 {counts['messages']}），跳过重复 {skipped} 条"
        + (f"；提示：{'；'.join(warnings[:2])}" if warnings else "")
    )
    status = "partial" if warnings else "ok"
    log_run(conn, "popo_cli", status, added, skipped, detail)
    conn.commit()
    return {
        "ok": True,
        "status": status,
        "added_count": added,
        "skipped_count": skipped,
        "counts": counts,
        "warnings": warnings,
        "detail": detail,
    }
