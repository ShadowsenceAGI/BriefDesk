"""DingTalk Workspace CLI (dws, github.com/DingTalk-Real-AI/dingtalk-workspace-cli) adapter."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, RawRecord, TimeWindow
from connectors.drivers.subprocess_cli import classify_cli_error, find_binary, normalize_timestamp, run_cli_json


class DingTalkDWSConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="dws_cli",
        name="钉钉 Workspace CLI (dws)",
        platform="钉钉 DingTalk",
        category="im_suite",
        driver="cli",
        tier=0,
        binary="dws",
        capabilities=["message", "doc", "task", "calendar", "report"],
        repo_url="https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli",
        install_hint="curl -fsSL https://raw.githubusercontent.com/DingTalk-Real-AI/dingtalk-workspace-cli/main/scripts/install.sh | sh",
        auth_hint="dws auth login",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        bin_path = find_binary("dws")
        if not bin_path:
            return ProbeResult(
                installed=False,
                status="not_installed",
                detail="未检测到 dws；参考 https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli",
            )
        ok, _, err = run_cli_json(bin_path, ["auth", "status", "-f", "json"], timeout=8)
        if not ok:
            return ProbeResult(
                installed=True,
                status=classify_cli_error(err),
                binary_path=bin_path,
                detail=f"dws 已安装但未登录：{err[:120]}（请执行 dws auth login）",
            )
        return ProbeResult(installed=True, status="ok", binary_path=bin_path, detail="dws 已登录可用")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        bin_path = find_binary("dws")
        if not bin_path:
            return PullResult(ok=False, status="not_installed", detail="未检测到 dws")

        records: List[RawRecord] = []
        warnings: List[str] = []
        counts = {"todos": 0, "calendar": 0, "reports": 0}

        # 1. DingTalk Todo Tasks
        ok_t, data_t, err_t = run_cli_json(bin_path, ["todo", "task", "list", "-f", "json"], timeout=15)
        if not ok_t:
            st = classify_cli_error(err_t)
            if st == "auth_required":
                return PullResult(ok=False, status="auth_required", detail=f"钉钉未登录：{err_t[:120]}")
            warnings.append(f"待办：{err_t[:80]}")
        else:
            items = data_t.get("items", data_t.get("todoCards", [])) if isinstance(data_t, dict) else (data_t if isinstance(data_t, list) else [])
            for tk in items:
                if not isinstance(tk, dict):
                    continue
                title = (tk.get("subject") or tk.get("title") or "").strip()
                if not title:
                    continue
                tid = str(tk.get("taskId") or tk.get("id") or title[:24])
                done = bool(tk.get("isDone") or tk.get("done"))
                occ = normalize_timestamp(tk.get("modifiedTime") or tk.get("createdTime"))
                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind="task",
                        external_id=f"todo:{tid}",
                        occurred_at=occ,
                        container_name="钉钉待办",
                        title=title,
                        body=(tk.get("description") or title)[:400],
                        structured_fields={
                            "status": "done" if done else "open",
                            "due_at": normalize_timestamp(tk.get("dueTime")) if tk.get("dueTime") else "",
                        },
                        raw_payload=tk,
                    )
                )
                counts["todos"] += 1

        # 2. DingTalk Calendar Events
        ok_c, data_c, err_c = run_cli_json(
            bin_path,
            ["calendar", "event", "list", "--start", f"{window.start_date[:10]}T00:00:00Z", "--end", f"{window.end_date[:10]}T23:59:59Z", "-f", "json"],
            timeout=15,
        )
        if ok_c:
            evs = data_c.get("events", data_c.get("items", [])) if isinstance(data_c, dict) else (data_c if isinstance(data_c, list) else [])
            for ev in evs:
                if not isinstance(ev, dict):
                    continue
                subj = (ev.get("summary") or ev.get("title") or "").strip()
                if not subj:
                    continue
                eid = str(ev.get("id") or subj[:24])
                start_obj = ev.get("start") or {}
                occ = normalize_timestamp(start_obj.get("dateTime") if isinstance(start_obj, dict) else start_obj)
                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind="meeting",
                        external_id=f"cal:{eid}",
                        occurred_at=occ,
                        container_name="钉钉日历",
                        title=subj,
                        body=(ev.get("description") or subj)[:400],
                        structured_fields={"attendees": ev.get("attendees") or []},
                        raw_payload=ev,
                    )
                )
                counts["calendar"] += 1
        else:
            warnings.append(f"日历：{err_c[:80]}")

        status = "partial" if warnings else "ok"
        detail = f"钉钉 dws 采集完成：待办 {counts['todos']} / 日历 {counts['calendar']} / 日志 {counts['reports']}" + (
            f"；提示：{'；'.join(warnings[:2])}" if warnings else ""
        )
        return PullResult(
            ok=True,
            status=status,
            records=records,
            new_cursors={"dws:sync": window.end_ts},
            warnings=warnings,
            detail=detail,
            counts=counts,
        )
