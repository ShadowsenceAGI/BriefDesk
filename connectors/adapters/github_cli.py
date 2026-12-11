"""GitHub CLI (gh) adapter for PRs, Issues, and Reviews."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, RawRecord, TimeWindow
from connectors.drivers.subprocess_cli import classify_cli_error, find_binary, normalize_timestamp, run_cli_json


class GitHubCLIConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="github_cli",
        name="GitHub CLI (gh)",
        platform="GitHub",
        category="code_pm",
        driver="cli",
        tier=0,
        binary="gh",
        capabilities=["code_change", "task", "review"],
        repo_url="https://github.com/cli/cli",
        install_hint="brew install gh",
        auth_hint="gh auth login",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        gh_bin = find_binary("gh")
        if not gh_bin:
            return ProbeResult(installed=False, status="not_installed", detail="未检测到 gh；可执行 brew install gh")
        ok, _, err = run_cli_json(gh_bin, ["auth", "status"], timeout=8)
        if not ok:
            return ProbeResult(
                installed=True,
                status=classify_cli_error(err),
                binary_path=gh_bin,
                detail=f"gh 已安装但未登录：{err[:120]}（请执行 gh auth login）",
            )
        return ProbeResult(installed=True, status="ok", binary_path=gh_bin, detail="gh 已登录可用")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        gh_bin = find_binary("gh")
        if not gh_bin:
            return PullResult(ok=False, status="not_installed", detail="未检测到 gh CLI")

        ok_auth, _, err_auth = run_cli_json(gh_bin, ["auth", "status"], timeout=8)
        if not ok_auth:
            return PullResult(
                ok=False,
                status=classify_cli_error(err_auth),
                detail=f"GitHub CLI 未登录：{err_auth[:120]}",
            )

        records: List[RawRecord] = []
        warnings: List[str] = []
        counts = {"prs": 0, "issues": 0}

        # 1. My PRs updated in window
        ok_pr, prs, err_pr = run_cli_json(
            gh_bin,
            [
                "search", "prs",
                "--author=@me",
                f"--updated={window.start_date[:10]}..{window.end_date[:10]}",
                "--limit=40",
                "--json", "number,title,state,url,updatedAt,createdAt,repository,body",
            ],
            timeout=15,
        )
        if ok_pr and isinstance(prs, list):
            for pr in prs:
                if not isinstance(pr, dict):
                    continue
                repo_obj = pr.get("repository") or {}
                repo_name = (repo_obj.get("nameWithOwner") or repo_obj.get("name") or "GitHub").strip()
                num = pr.get("number", "")
                state = str(pr.get("state") or "open").lower()
                occ = normalize_timestamp(pr.get("updatedAt") or pr.get("createdAt"))
                title = (pr.get("title") or "").strip()
                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind="code_change",
                        external_id=f"pr:{repo_name}#{num}",
                        occurred_at=occ,
                        actor_name="我",
                        actor_role="owner",
                        container_name=repo_name.split("/")[-1],
                        title=f"PR #{num}: {title}",
                        body=(pr.get("body") or title)[:400],
                        url=pr.get("url") or "",
                        structured_fields={"state": state, "repo": repo_name, "number": num, "is_pr": True},
                        raw_payload=pr,
                    )
                )
                counts["prs"] += 1
        elif not ok_pr:
            warnings.append(f"PR 检索异常：{err_pr[:80]}")

        # 2. Issues assigned to me
        ok_iss, issues, err_iss = run_cli_json(
            gh_bin,
            [
                "search", "issues",
                "--assignee=@me",
                f"--updated={window.start_date[:10]}..{window.end_date[:10]}",
                "--limit=40",
                "--json", "number,title,state,url,updatedAt,createdAt,repository,body",
            ],
            timeout=15,
        )
        if ok_iss and isinstance(issues, list):
            for iss in issues:
                if not isinstance(iss, dict):
                    continue
                repo_obj = iss.get("repository") or {}
                repo_name = (repo_obj.get("nameWithOwner") or repo_obj.get("name") or "GitHub").strip()
                num = iss.get("number", "")
                state = str(iss.get("state") or "open").lower()
                occ = normalize_timestamp(iss.get("updatedAt") or iss.get("createdAt"))
                title = (iss.get("title") or "").strip()
                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind="task",
                        external_id=f"issue:{repo_name}#{num}",
                        occurred_at=occ,
                        actor_name="我",
                        actor_role="owner",
                        container_name=repo_name.split("/")[-1],
                        title=f"Issue #{num}: {title}",
                        body=(iss.get("body") or title)[:400],
                        url=iss.get("url") or "",
                        structured_fields={"status": "done" if state == "closed" else "open", "repo": repo_name},
                        raw_payload=iss,
                    )
                )
                counts["issues"] += 1
        elif not ok_iss:
            warnings.append(f"Issue 检索异常：{err_iss[:80]}")

        status = "partial" if warnings else "ok"
        detail = f"GitHub CLI 采集完成：PR {counts['prs']} 条 / Issue {counts['issues']} 条" + (
            f"；提示：{'；'.join(warnings[:2])}" if warnings else ""
        )
        return PullResult(
            ok=True,
            status=status,
            records=records,
            new_cursors={"gh:search": window.end_ts},
            warnings=warnings,
            detail=detail,
            counts=counts,
        )
