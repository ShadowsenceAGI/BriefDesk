"""WeCom official CLI (wecom-cli, github.com/WecomTeam/wecom-cli) adapter."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, RawRecord, TimeWindow
from connectors.drivers.subprocess_cli import classify_cli_error, find_binary, normalize_timestamp, run_cli_json


class WeComCLIConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="wecom_cli",
        name="企业微信 CLI (wecom-cli)",
        platform="企业微信 WeCom",
        category="im_suite",
        driver="cli",
        tier=0,
        binary="wecom-cli",
        capabilities=["message", "doc", "task", "calendar", "meeting"],
        repo_url="https://github.com/WecomTeam/wecom-cli",
        install_hint="npm install -g @wecom/cli",
        auth_hint="wecom-cli auth init",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        bin_path = find_binary("wecom-cli")
        if not bin_path:
            return ProbeResult(
                installed=False,
                status="not_installed",
                detail="未检测到 wecom-cli；可执行 npm install -g @wecom/cli",
            )
        return ProbeResult(installed=True, status="installed", binary_path=bin_path, detail=f"已检测到 {bin_path}")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        bin_path = find_binary("wecom-cli")
        if not bin_path:
            return PullResult(ok=False, status="not_installed", detail="未检测到 wecom-cli")

        records: List[RawRecord] = []
        warnings: List[str] = []
        counts = {"todos": 0, "meetings": 0}

        # 1. Todo list
        ok_t, data_t, err_t = run_cli_json(bin_path, ["todo", "list", "{}"], timeout=15)
        if not ok_t:
            st = classify_cli_error(err_t)
            if st == "auth_required":
                return PullResult(ok=False, status="auth_required", detail=f"企微未授权：{err_t[:120]}")
            warnings.append(f"待办：{err_t[:80]}")
        else:
            items = data_t.get("list", data_t.get("items", [])) if isinstance(data_t, dict) else (data_t if isinstance(data_t, list) else [])
            for tk in items:
                if not isinstance(tk, dict):
                    continue
                title = (tk.get("title") or tk.get("content") or "").strip()
                if not title:
                    continue
                tid = str(tk.get("id") or tk.get("todo_id") or title[:24])
                done = bool(tk.get("status") in ("done", "completed", 1, True))
                occ = normalize_timestamp(tk.get("update_time") or tk.get("create_time"))
                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind="task",
                        external_id=f"todo:{tid}",
                        occurred_at=occ,
                        container_name="企业微信待办",
                        title=title,
                        body=title,
                        structured_fields={"status": "done" if done else "open"},
                        raw_payload=tk,
                    )
                )
                counts["todos"] += 1

        # 2. Meetings
        ok_m, data_m, err_m = run_cli_json(
            bin_path,
            ["meeting", "list", json.dumps({"start_time": window.start_ms // 1000, "end_time": window.end_ms // 1000})],
            timeout=15,
        )
        if ok_m:
            meets = data_m.get("meeting_list", data_m.get("items", [])) if isinstance(data_m, dict) else (data_m if isinstance(data_m, list) else [])
            for mt in meets:
                if not isinstance(mt, dict):
                    continue
                title = (mt.get("title") or mt.get("subject") or "").strip()
                if not title:
                    continue
                mid = str(mt.get("meetingid") or mt.get("id") or title[:24])
                occ = normalize_timestamp(mt.get("meeting_start") or mt.get("start_time"))
                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind="meeting",
                        external_id=f"meeting:{mid}",
                        occurred_at=occ,
                        container_name="企业微信会议",
                        title=title,
                        body=(mt.get("summary") or title)[:400],
                        raw_payload=mt,
                    )
                )
                counts["meetings"] += 1
        else:
            warnings.append(f"会议：{err_m[:80]}")

        status = "partial" if warnings else "ok"
        detail = f"企业微信 wecom-cli 采集完成：待办 {counts['todos']} / 会议 {counts['meetings']}" + (
            f"；提示：{'；'.join(warnings[:2])}" if warnings else ""
        )
        return PullResult(
            ok=True,
            status=status,
            records=records,
            new_cursors={"wecom:sync": window.end_ts},
            warnings=warnings,
            detail=detail,
            counts=counts,
        )
