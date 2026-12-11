"""End-to-end verification tests for AI Report v2."""

from __future__ import annotations

import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.db import get_conn
from backend.seed import seed_if_empty
from connectors.cli_mcp.registry import probe_cli_ecosystem
from connectors.local_kb.scanner import scan_directories
from engine.aggregator import assemble_live_report
from engine.exporter import render_standalone_html
from engine.feedback import process_chat_input, undo_feedback


def run_all() -> None:
    with tempfile.TemporaryDirectory() as td:
        dbp = pathlib.Path(td) / "test.db"
        seeded = seed_if_empty(dbp, force=True)
        assert seeded >= 14, f"expected >=14 seeded events, got {seeded}"

        with get_conn(dbp) as conn:
            # Pin report window to seeded week (2026-12-07..2026-12-13) for deterministic E2E runs
            conn.execute("UPDATE report_state SET start_date='2026-12-07', end_date='2026-12-13' WHERE id='default'")
            conn.commit()
            # 1. Default weekly report & Checker 4/4
            rep_w = assemble_live_report(conn)
            assert rep_w["checker"]["passed_all"], rep_w["checker"]
            assert len(rep_w["cards"]) == 4, len(rep_w["cards"])
            assert len(rep_w["carryover"]) >= 1, rep_w["carryover"]

            # 2. Slide to 2-month mechanical memory window
            rep_2m = assemble_live_report(conn, "2026-10-05", "2026-12-13")
            assert len(rep_2m["cards"]) == 4, len(rep_2m["cards"])
            assert rep_2m["metrics"]["total_events"] >= rep_w["metrics"]["total_events"]

            # 3. Quick-note backfill + SHA-256 dedup
            dp_note = (
                "【星云制造】\n"
                "完成客户一阶段需求访谈\n"
                "输出《星云制造 POC 方案 V1.0》\n"
                "接口白名单审批延后 2 天（风险）\n"
                "下周三前启动知识库灌数"
            )
            r1 = process_chat_input(conn, dp_note, mode="auto", occurred_date="2026-12-11")
            assert r1["ok"] and r1["kind"] == "backfill" and r1["entity_name"] == "星云制造" and r1["added_count"] == 4, r1
            r2 = process_chat_input(conn, dp_note, mode="auto", occurred_date="2026-12-11")
            assert r2["added_count"] == 0 and r2["skipped_count"] == 4, r2

            # 4. WeChat group paste ingestion
            wx_text = (
                "微信群：产品周报协同群（3）\n"
                "林同学：竞品日报助手看看是否可以学习\n"
                "林同学：现在很多应用都放出来 CLI 和 MCP 了"
            )
            w_res = process_chat_input(conn, wx_text, mode="auto", occurred_date="2026-12-11")
            assert w_res["ok"] and w_res["routed_mode"] == "wechat_paste" and w_res["added_count"] == 2, w_res

            # 5. Summary command routes to live sync (never saved as a fake quick_note!)
            s_res = process_chat_input(conn, "总结本周工作内容", mode="auto")
            assert s_res["kind"] == "sync", s_res
            assert conn.execute("SELECT COUNT(*) FROM entities WHERE name='速记待归类事项'").fetchone()[0] == 0

            # 6. Feedback slot clarification + direct pin + undo
            c_res = process_chat_input(conn, "这段太啰嗦了", mode="auto")
            assert c_res["kind"] == "clarification" and c_res["clarity"] == "clarifiable" and len(c_res["options"]) >= 3, c_res
            p_res = process_chat_input(conn, "把知识库放到最前面", mode="auto")
            assert p_res["kind"] == "mutation" and p_res["clarity"] == "direct" and p_res["can_undo"], p_res
            rep_pin = assemble_live_report(conn)
            assert rep_pin["cards"][0]["entity_name"] == "内部知识库文档整理", rep_pin["cards"][0]["entity_name"]
            u_res = undo_feedback(conn, p_res["feedback_id"])
            assert u_res["ok"], u_res

            # 6. Local KB mtime incremental scan (1st adds, 2nd skips)
            kb1 = scan_directories(conn, [str(ROOT / "docs")])
            assert kb1["ok"] and kb1["added_count"] >= 1, kb1
            kb2 = scan_directories(conn, [str(ROOT / "docs")])
            assert kb2["ok"] and kb2["added_count"] == 0 and kb2["skipped_count"] >= 1, kb2

            # 7. CLI probe (v3 unified registry: Tier 0 + declarative recipes + MCP bridge)
            cli_res = probe_cli_ecosystem(conn)
            assert cli_res["ok"] and len(cli_res["clis"]) >= 14, cli_res

            # 8. v3 RawRecord -> Entity-Relation Graph + Cross-Source Task Ledger + Multi-Horizon Rollup
            from backend.db import upsert_raw_record
            from connectors.orchestrator import sync_connector
            from engine.graph_query import query_entity_graph, query_task_ledger

            upsert_raw_record(
                conn,
                connector_id="lark_cli",
                record_kind="task",
                external_id="lark-task-1001",
                occurred_at="2026-12-04 15:00:00",
                actor_name="林清",
                actor_external_id="ou_demo_user",
                actor_role="owner",
                container_name="星云制造智能标书",
                title="完成星云制造集团 POC 报价评审",
                body="完成星云制造集团 POC 报价评审并同步销售团队",
                structured={"status": "done", "due_at": "2026-12-05"},
            )
            upsert_raw_record(
                conn,
                connector_id="github_cli",
                record_kind="code_change",
                external_id="pr:ai-report#42",
                occurred_at="2026-12-05 11:30:00",
                actor_name="林清",
                actor_external_id="demo-dev",
                actor_role="owner",
                container_name="ai-report-v3",
                title="PR #42: feat: unified open CLI connector architecture",
                body="Add BaseConnector, declarative recipes, entity graph and multi-horizon rollup",
                structured={"state": "merged", "is_pr": True},
            )
            from pipeline.extractor import process_pending_raw_records
            pipe_res = process_pending_raw_records(conn)
            assert pipe_res["processed"] == 2 and pipe_res["tasks_upserted"] == 2 and pipe_res["relations_upserted"] >= 3, pipe_res

            graph = query_entity_graph(conn)
            assert graph["edge_count"] >= 3 and graph["node_count"] >= 3, graph
            ledger = query_task_ledger(conn)
            assert ledger["summary"]["total"] >= 2 and ledger["summary"]["done"] >= 2, ledger

            # Local Git connector live sync against current repo
            conn.execute(
                "INSERT OR REPLACE INTO connector_configs(id, kind, name, enabled, config_json, last_sync_at, last_status, last_message) VALUES ('local_git', 'local', '本地 Git', 1, ?, '', 'ready', '')",
                (f'{{"repos": ["{ROOT}"]}}',),
            )
            git_res = sync_connector(conn, "local_git", "2025-01-01", "2026-12-31")
            assert git_res["ok"] and git_res["status"] == "ok", git_res

            # Multi-horizon reports: quarterly & annual rollup
            rep_q = assemble_live_report(conn, "2026-10-01", "2026-12-31", report_type="quarterly")
            assert rep_q["title"] == "季度工作总结" and rep_q["rollup"]["period_key"] == "2026-Q4", rep_q["rollup"]
            assert len(rep_q["rollup"]["trend"]) == 3, rep_q["rollup"]["trend"]
            rep_y = assemble_live_report(conn, "2026-01-01", "2026-12-31", report_type="annual")
            assert rep_y["title"] == "年度工作复盘" and len(rep_y["rollup"]["trend"]) == 4, rep_y["rollup"]

            # 9. Standalone HTML export check (zero external links)
            rep_final = assemble_live_report(conn)
            assert rep_final["checker"]["passed_all"], rep_final["checker"]
            html_out = render_standalone_html(rep_final)
            assert html_out.startswith("<!DOCTYPE html>") and "</html>" in html_out
            assert "<script src" not in html_out and "<link " not in html_out
            assert "星云制造" in html_out

    print("ALL_E2E_ASSERTIONS_PASSED")


if __name__ == "__main__":
    run_all()
