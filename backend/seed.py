"""Seed generic, non-sensitive ordinary-staff timeline data for AI Report v2."""

from __future__ import annotations

from pathlib import Path
from backend.db import DB_PATH, get_conn, init_db, insert_work_event, log_run


SEED_EVENTS = [
    # ========== 1. Q4 客户管理系统升级 ==========
    {
        "entity": "Q4 客户管理系统升级",
        "aliases": ["客户管理系统", "CRM升级", "表单导出"],
        "status": "推进中",
        "events": [
            (
                "next_step",
                "popo_task",
                "完成客户列表批量导出优化并在测试环境完成回归验证",
                "2026-12-04 17:30:00",
                "data",
                "上期周报计划",
                "open",
                "上期计划：12 月第二周完成客户列表导出性能优化与测试验收",
            ),
            (
                "deliverable",
                "local_kb",
                "输出《客户管理系统 V2.4 优化清单.md》，梳理导出性能与筛选条件 12 项改进",
                "2026-12-08 15:20:00",
                "data",
                "本地工作文件夹/项目文档",
                "done",
                "完成客户管理系统 V2.4 优化清单初稿并同步研发与测试同学评审",
            ),
            (
                "fact",
                "popo_im",
                "联合研发完成万级数据导出分页改造，导出耗时由 18 秒降至 3 秒以内",
                "2026-12-09 16:40:00",
                "raw",
                "项目协同群",
                "done",
                "测试环境实测 1.2 万条客户记录导出耗时 2.6 秒，无超时报错",
            ),
            (
                "meeting",
                "popo_calendar",
                "组织跨组验收评审会，确认一期 12 项功能全部达标，定于下周二灰度发布",
                "2026-12-10 14:00:00",
                "raw",
                "项目周例会",
                "done",
                "产品、研发、测试三方确认验收通过，安排下周二上午灰度上线",
            ),
            (
                "next_step",
                "popo_task",
                "下周二跟进灰度发布并收集一线业务同事首周使用反馈",
                "2026-12-11 10:00:00",
                "data",
                "任务清单 #104",
                "open",
                "跟进灰度上线情况，记录业务侧反馈用于 V2.5 迭代",
            ),
        ],
    },
    # ========== 2. 内部知识库文档整理 ==========
    {
        "entity": "内部知识库文档整理",
        "aliases": ["知识库", "SOP手册", "操作指南"],
        "status": "推进中",
        "events": [
            (
                "deliverable",
                "popo_doc",
                "完成《日常业务操作 SOP 手册》V1.2 更新，补齐 8 个高频工单处理流程",
                "2026-12-07 17:10:00",
                "data",
                "团队文档库",
                "done",
                "汇总近两月高频问题，更新 SOP 手册第 3 章至第 5 章内容",
            ),
            (
                "fact",
                "local_kb",
                "归档 15 份历史会议纪要与模板文件，统一目录命名与标签规范",
                "2026-12-09 11:15:00",
                "data",
                "本地工作文件夹/知识库",
                "done",
                "按季度和模块重新整理团队共享目录，减少重复查找成本",
            ),
            (
                "next_step",
                "popo_task",
                "下周完成剩余 2 个业务模块的 FAQ 补充并通知全组查阅",
                "2026-12-11 11:30:00",
                "data",
                "任务清单 #108",
                "open",
                "补齐结算与权限申请两块 FAQ，完成后在群内同步文档入口",
            ),
        ],
    },
    # ========== 3. 季度运营数据看板 ==========
    {
        "entity": "季度运营数据看板",
        "aliases": ["运营看板", "数据看板", "季度报表"],
        "status": "待确认",
        "events": [
            (
                "meeting",
                "popo_calendar",
                "与运营同学对齐 Q4 核心指标口径，明确活跃度与留存率统计规则",
                "2026-12-08 10:30:00",
                "raw",
                "指标口径对齐会",
                "done",
                "确认按自然周聚合展示，区分新客与存量客户两个维度",
            ),
            (
                "deliverable",
                "local_kb",
                "输出《Q4 运营看板原型与字段映射表.xlsx》，覆盖 6 个核心指标卡片",
                "2026-12-10 17:00:00",
                "data",
                "本地工作文件夹/数据分析",
                "done",
                "完成字段映射表与看板布局草案，已发业务负责人预审",
            ),
            (
                "risk",
                "popo_im",
                "跨部门渠道归因字段口径尚未最终签字确认，影响看板上线排期",
                "2026-12-11 14:20:00",
                "raw",
                "数据分析群",
                "open",
                "渠道归因规则仍在等待市场侧确认，预计下周一给明确结论",
            ),
            (
                "next_step",
                "popo_task",
                "下周一跟进渠道归因口径确认，随后启动正式看板联调",
                "2026-12-11 15:00:00",
                "data",
                "任务清单 #112",
                "open",
                "锁定归因字段后安排数据开发联调与验收",
            ),
        ],
    },
    # ========== 4. 新员工入职培训支持 ==========
    {
        "entity": "新员工入职培训支持",
        "aliases": ["入职培训", "新人答疑"],
        "status": "已完成",
        "events": [
            (
                "deliverable",
                "popo_doc",
                "更新《团队工具与工作流入门指南.pptx》，覆盖账号申请与日常协作规范",
                "2026-12-08 14:00:00",
                "data",
                "团队文档库",
                "done",
                "精简入门指南至 18 页，补充常用系统入口链接",
            ),
            (
                "meeting",
                "popo_calendar",
                "完成 12 月新入职同事集中培训与现场答疑，共 6 人参与",
                "2026-12-09 15:00:00",
                "raw",
                "新人培训会",
                "done",
                "演示日常协作流程并解答环境配置常见问题，培训资料已归档",
            ),
        ],
    },
]


def seed_if_empty(db_path: Path = DB_PATH, force: bool = False) -> int:
    init_db(db_path)
    with get_conn(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM work_events").fetchone()[0]
        if count > 0 and not force:
            return 0
        added = 0
        for item in SEED_EVENTS:
            for (
                ev_type,
                source,
                content,
                occurred_at,
                ev_layer,
                source_ref,
                ev_status,
                raw_excerpt,
            ) in item["events"]:
                ev_id = insert_work_event(
                    conn,
                    entity_name=item["entity"],
                    event_type=ev_type,
                    source=source,
                    content=content,
                    occurred_at=occurred_at,
                    source_ref=source_ref,
                    raw_excerpt=raw_excerpt,
                    evidence_layer=ev_layer,
                    status=ev_status,
                    entity_status=item["status"],
                    entity_aliases=item["aliases"],
                )
                if ev_id:
                    added += 1
        log_run(
            conn,
            "popo_cli",
            "seeded",
            added_count=added,
            skipped_count=0,
            detail=f"已载入脱敏通用演示数据（{added} 条事件，{len(SEED_EVENTS)} 项工作）；如需同步真实数据请配置对应数据源",
        )
        conn.commit()
        return added


if __name__ == "__main__":
    n = seed_if_empty(force=True)
    print(f"Seeded {n} events into {DB_PATH}")
