"""Feishu / Lark official CLI (lark-cli, github.com/larksuite/cli) adapter."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, RawRecord, TimeWindow
from connectors.drivers.subprocess_cli import classify_cli_error, find_binary, normalize_timestamp, run_cli_json


class LarkCLIConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="lark_cli",
        name="飞书 / Lark CLI (lark-cli)",
        platform="飞书 / Lark",
        category="im_suite",
        driver="cli",
        tier=0,
        binary="lark-cli",
        capabilities=["message", "doc", "task", "calendar", "base"],
        repo_url="https://github.com/larksuite/cli",
        install_hint="npm install -g @larksuite/cli@latest && lark-cli config init",
        auth_hint="lark-cli auth login --recommend",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        bin_path = find_binary("lark-cli")
        if not bin_path:
            return ProbeResult(
                installed=False,
                status="not_installed",
                detail="未检测到 lark-cli；可执行 npm install -g @larksuite/cli@latest",
            )
        ok, _, err = run_cli_json(bin_path, ["auth", "status", "--format", "json"], timeout=8)
        if not ok:
            return ProbeResult(
                installed=True,
                status=classify_cli_error(err),
                binary_path=bin_path,
                detail=f"lark-cli 已安装但未登录：{err[:120]}（请执行 lark-cli auth login --recommend）",
            )
        return ProbeResult(installed=True, status="ok", binary_path=bin_path, detail="lark-cli 已登录可用")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        bin_path = find_binary("lark-cli")
        if not bin_path:
            return PullResult(ok=False, status="not_installed", detail="未检测到 lark-cli")

        records: List[RawRecord] = []
        warnings: List[str] = []
        counts = {"tasks": 0, "calendar": 0, "docs": 0}

        # 1. Tasks
        ok_t, data_t, err_t = run_cli_json(bin_path, ["task", "list", "--format", "json"], timeout=15)
        if not ok_t:
            st = classify_cli_error(err_t)
            if st == "auth_required":
                return PullResult(ok=False, status="auth_required", detail=f"飞书未登录：{err_t[:120]}")
            warnings.append(f"任务：{err_t[:80]}")
        else:
            items = data_t.get("items", data_t.get("data", [])) if isinstance(data_t, dict) else (data_t if isinstance(data_t, list) else [])
            for tk in items:
                if not isinstance(tk, dict):
                    continue
                tid = str(tk.get("guid") or tk.get("id") or "")
                title = (tk.get("summary") or tk.get("title") or "").strip()
                if not title:
                    continue
                done = bool(tk.get("completed_at") or tk.get("status") == "done")
                occ = normalize_timestamp(tk.get("completed_at") or tk.get("updated_at") or tk.get("created_at"))
                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind="task",
                        external_id=f"task:{tid or title[:24]}",
                        occurred_at=occ,
                        actor_name="我",
                        container_name=(tk.get("tasklist_name") or "飞书任务").strip(),
                        title=title,
                        body=(tk.get("description") or title)[:400],
                        url=tk.get("url") or "",
                        structured_fields={
                            "status": "done" if done else "open",
                            "due_at": normalize_timestamp(tk.get("due", {}).get("timestamp")) if isinstance(tk.get("due"), dict) and tk["due"].get("timestamp") else "",
                        },
                        raw_payload=tk,
                    )
                )
                counts["tasks"] += 1

        # 2. Calendar events
        ok_c, data_c, err_c = run_cli_json(
            bin_path,
            ["calendar", "event", "list", "--start-time", f"{window.start_date[:10]}T00:00:00Z", "--end-time", f"{window.end_date[:10]}T23:59:59Z", "--format", "json"],
            timeout=15,
        )
        if ok_c:
            evs = data_c.get("items", data_c.get("data", [])) if isinstance(data_c, dict) else (data_c if isinstance(data_c, list) else [])
            for ev in evs:
                if not isinstance(ev, dict):
                    continue
                subj = (ev.get("summary") or ev.get("title") or "").strip()
                if not subj:
                    continue
                eid = str(ev.get("event_id") or ev.get("id") or subj[:24])
                occ = normalize_timestamp((ev.get("start_time") or {}).get("timestamp") if isinstance(ev.get("start_time"), dict) else ev.get("start_time"))
                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind="meeting",
                        external_id=f"cal:{eid}",
                        occurred_at=occ,
                        container_name="飞书日历",
                        title=subj,
                        body=(ev.get("description") or subj)[:400],
                        url=ev.get("app_link") or "",
                        structured_fields={"attendees": ev.get("attendees") or []},
                        raw_payload=ev,
                    )
                )
                counts["calendar"] += 1
        else:
            warnings.append(f"日历：{err_c[:80]}")

        status = "partial" if warnings else "ok"
        detail = f"飞书 lark-cli 采集完成：任务 {counts['tasks']} / 日历 {counts['calendar']} / 文档 {counts['docs']}" + (
            f"；提示：{'；'.join(warnings[:2])}" if warnings else ""
        )
        return PullResult(
            ok=True,
            status=status,
            records=records,
            new_cursors={"lark:sync": window.end_ts},
            warnings=warnings,
            detail=detail,
            counts=counts,
        )
