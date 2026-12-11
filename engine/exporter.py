"""Self-contained Japanese-packaging-inspired structured HTML report exporter."""

from __future__ import annotations

import html
from typing import Any, Dict


def esc(v: Any) -> str:
    return html.escape("" if v is None else str(v))


def render_standalone_html(report: Dict[str, Any]) -> str:
    metrics = report["metrics"]
    checker = report.get("checker", {})
    cards = report.get("cards", [])
    plans = report.get("next_plans", [])

    # Top horizontal feature strips (inspired by ノンスメル left-white / right-teal chevron rows)
    strip_rows = "".join(
        f"""<div class="jp-strip">
          <div class="jp-strip-left">
            <span class="jp-strip-num">{c['index']:02d}</span>
            <span>{esc(c['entity_name'])}</span>
          </div>
          <div class="jp-strip-right">
            <span class="jp-badge-white">{esc(c['entity_status'])}</span>
            <span>{esc(c['facts'].split('；')[0])}</span>
          </div>
        </div>"""
        for c in cards[:4]
    )

    # Highlight yellow capsule (inspired by OxiClean bottom yellow callout)
    hl_text = (
        f"本期侧重：{report['brief_text']} ｜ "
        if report.get("brief_text")
        else ""
    ) + f"共推进 {metrics['active_entities']} 条工作线，产出 {metrics['deliverables']} 项交付，完成 {metrics['meetings']} 场会议/演示，当前 {metrics['open_risks']} 项待闭环。"

    # Structured spec cards (inspired by Japanese manual boxed specs + red notice)
    card_blocks = []
    for c in cards:
        warn_html = ""
        if c.get("open_items"):
            joined_warn = " ● ".join(esc(x) for x in c["open_items"])
            warn_html = f"""
            <div class="jp-caution">
              <span class="jp-caution-tag">未闭环注意</span>
              <span class="jp-caution-text">● {joined_warn}</span>
            </div>"""

        tl_li = "".join(
            f"<li><code>{esc(t['date'])}</code> [{esc(t['type'])}] {esc(t['text'])}</li>"
            for t in c["evidence"]["timeline"]
        )
        raw_li = "".join(
            f"<li><code>{esc(r['date'])}</code> {esc(r['actor'])} · {esc(r['source_ref'])}：{esc(r['excerpt'])}</li>"
            for r in c["evidence"]["raw_records"]
        )
        data_li = "".join(
            f"<li><code>{esc(d['date'])}</code> {esc(d['source_ref'])}：{esc(d['excerpt'])}</li>"
            for d in c["evidence"]["data_records"]
        )

        card_blocks.append(
            f"""<article class="jp-spec-card">
              <div class="jp-spec-head">
                <div class="jp-spec-title">
                  <span class="jp-circle-num">{c['index']}</span>
                  <h3>{esc(c['entity_name'])}</h3>
                </div>
                <div class="jp-spec-meta">
                  {'<span class="jp-pill-pink">重点</span>' if c.get('brief_matched') else ''}
                  <span class="jp-pill-teal">{esc(c['entity_status'])}</span>
                </div>
              </div>
              <div class="jp-spec-grid">
                <div class="jp-row"><span class="jp-key">现状</span><span class="jp-val">{esc(c['status_line'])}</span></div>
                <div class="jp-row"><span class="jp-key jp-key-blue">整体进展</span><span class="jp-val"><strong>{esc(c.get('summary') or c['facts'])}</strong></span></div>
                <div class="jp-row"><span class="jp-key">子进展</span><span class="jp-val">{'；'.join(f"[{esc(sp['tag'])}] {esc(sp['text'])}" for sp in c.get('sub_progress', [])) or esc(c['facts'])}</span></div>
                <div class="jp-row"><span class="jp-key">下一步</span><span class="jp-val">{'；'.join(esc(ns) for ns in c.get('next_steps', [])) or esc(c['next_step'])}</span></div>
              </div>
              {warn_html}
              <details class="jp-ev">
                <summary>※ 查看出处 · {c['evidence_total']} 条</summary>
                <div class="jp-ev-inner">
                  <div><strong>过程时间线</strong><ul>{tl_li}</ul></div>
                  {f'<div><strong>原始记录</strong><ul>{raw_li}</ul></div>' if raw_li else ''}
                  {f'<div><strong>数据记录</strong><ul>{data_li}</ul></div>' if data_li else ''}
                </div>
              </details>
            </article>"""
        )

    plan_steps = "".join(
        f"""<div class="jp-step">
          <span class="jp-step-num">{idx}</span>
          <div><strong>{esc(p['entity_name'])}</strong>：{esc(p['plan'])}</div>
        </div>"""
        for idx, p in enumerate(plans, start=1)
    )

    strategy_html = (
        f'<div class="jp-note-box"><strong>补充说明：</strong>{esc(report["manual_strategy"])}</div>'
        if report.get("manual_strategy")
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{esc(report['title'])}</title>
<style>
  :root {{
    --jp-teal:#129990; --jp-teal-deep:#0c7c75; --jp-blue:#1a67b3;
    --jp-pink:#d92b5a; --jp-yellow:#ffe347; --jp-ink:#182026;
    --jp-muted:#5c6873; --jp-line:#cfd8df; --jp-soft:#f5f9fa;
  }}
  * {{ box-sizing:border-box; }}
  body {{
    margin:0; padding:24px; background:#ffffff; color:var(--jp-ink);
    font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
    font-size:14px; line-height:1.6;
  }}
  .sheet {{ max-width:1080px; margin:0 auto; }}
  .jp-header {{
    display:flex; justify-content:space-between; align-items:center; gap:16px;
    border-bottom:3px solid var(--jp-teal); padding-bottom:14px; margin-bottom:16px;
  }}
  .jp-ribbon {{
    display:inline-block; background:var(--jp-pink); color:#fff; font-size:11px;
    font-weight:800; padding:3px 12px; border-radius:999px; letter-spacing:0.6px; margin-bottom:6px;
  }}
  .jp-header h1 {{ margin:0; font-size:24px; font-weight:900; color:var(--jp-blue); letter-spacing:-0.3px; }}
  .jp-sub {{ font-size:12px; color:var(--jp-muted); margin-top:4px; }}
  .jp-stamp {{
    width:68px; height:68px; border-radius:50%; background:var(--jp-pink); color:#fff;
    display:flex; flex-direction:column; align-items:center; justify-content:center;
    font-weight:900; line-height:1.15; flex-shrink:0; transform:rotate(-8deg);
    box-shadow:0 3px 10px rgba(217,43,90,0.25);
  }}
  .jp-stamp small {{ font-size:10px; font-weight:700; opacity:0.95; }}
  .jp-stamp span {{ font-size:16px; }}
  .jp-yellow-bar {{
    background:var(--jp-yellow); color:var(--jp-ink); border-radius:999px;
    padding:9px 18px; font-weight:800; font-size:13.5px; margin-bottom:16px;
    border:1.5px solid #e5c928;
  }}
  .jp-strips {{ display:flex; flex-direction:column; gap:7px; margin-bottom:20px; }}
  .jp-strip {{
    display:grid; grid-template-columns:220px 1fr; border:1.5px solid var(--jp-teal);
    border-radius:8px; overflow:hidden;
  }}
  .jp-strip-left {{
    background:#fff; color:var(--jp-teal-deep); font-weight:800; padding:8px 12px;
    display:flex; align-items:center; gap:8px; border-right:2px solid var(--jp-teal);
  }}
  .jp-strip-num {{
    background:var(--jp-teal); color:#fff; font-size:11px; padding:1px 6px; border-radius:4px;
  }}
  .jp-strip-right {{
    background:linear-gradient(90deg, var(--jp-teal) 0%, #1ea89e 100%);
    color:#fff; padding:8px 14px; font-weight:600; display:flex; align-items:center; gap:8px;
  }}
  .jp-badge-white {{
    background:rgba(255,255,255,0.2); border:1px solid rgba(255,255,255,0.55);
    padding:1px 7px; border-radius:999px; font-size:11px; white-space:nowrap;
  }}
  .jp-sec-title {{
    display:flex; align-items:center; gap:8px; margin:20px 0 12px;
  }}
  .jp-cap {{
    background:var(--jp-teal); color:#fff; font-size:12px; font-weight:800;
    padding:3px 12px; border-radius:999px;
  }}
  .jp-sec-title h2 {{ margin:0; font-size:16px; font-weight:900; color:var(--jp-blue); }}
  .jp-spec-grid-wrap {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
  .jp-spec-card {{
    border:1.5px solid var(--jp-ink); border-radius:10px; padding:14px 16px;
    background:#fff; break-inside:avoid;
  }}
  .jp-spec-head {{
    display:flex; justify-content:space-between; align-items:center; gap:8px;
    border-bottom:1.5px solid var(--jp-teal); padding-bottom:8px; margin-bottom:10px;
  }}
  .jp-spec-title {{ display:flex; align-items:center; gap:8px; }}
  .jp-circle-num {{
    width:24px; height:24px; border-radius:50%; background:var(--jp-blue); color:#fff;
    font-size:12px; font-weight:800; display:inline-flex; align-items:center; justify-content:center;
  }}
  .jp-spec-head h3 {{ margin:0; font-size:15.5px; font-weight:900; }}
  .jp-pill-teal {{ background:#e0f5f3; color:var(--jp-teal-deep); font-size:11px; font-weight:800; padding:2px 8px; border-radius:999px; }}
  .jp-pill-pink {{ background:#fde7ee; color:var(--jp-pink); font-size:11px; font-weight:800; padding:2px 8px; border-radius:999px; margin-right:4px; }}
  .jp-row {{ display:grid; grid-template-columns:46px 1fr; gap:8px; margin-bottom:7px; align-items:start; }}
  .jp-key {{
    background:var(--jp-teal); color:#fff; font-size:11px; font-weight:800;
    text-align:center; padding:2px 4px; border-radius:4px;
  }}
  .jp-key-blue {{ background:var(--jp-blue); }}
  .jp-caution {{
    margin-top:8px; border:1.5px solid var(--jp-pink); border-radius:6px;
    padding:6px 10px; background:#fff7f9; font-size:12.5px;
  }}
  .jp-caution-tag {{
    display:inline-block; background:var(--jp-pink); color:#fff; font-size:11px;
    font-weight:800; padding:1px 7px; border-radius:3px; margin-right:6px;
  }}
  .jp-caution-text {{ color:#991b3b; font-weight:600; }}
  .jp-ev {{ margin-top:9px; font-size:12px; color:var(--jp-muted); background:var(--jp-soft); border-radius:6px; padding:6px 10px; }}
  .jp-ev summary {{ cursor:pointer; font-weight:700; color:var(--jp-blue); }}
  .jp-ev-inner {{ margin-top:6px; }}
  .jp-ev-inner ul {{ margin:4px 0 6px; padding-left:16px; }}
  .jp-steps {{ border:1.5px solid var(--jp-ink); border-radius:10px; padding:12px 16px; display:flex; flex-direction:column; gap:8px; }}
  .jp-step {{ display:flex; align-items:flex-start; gap:9px; }}
  .jp-step-num {{
    width:20px; height:20px; border-radius:50%; background:var(--jp-teal); color:#fff;
    font-size:11px; font-weight:800; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; margin-top:2px;
  }}
  .jp-note-box {{ margin-top:12px; border:1.5px dashed var(--jp-blue); border-radius:8px; padding:10px 14px; background:var(--jp-soft); }}
  footer {{ margin-top:18px; padding-top:10px; border-top:1px solid var(--jp-line); font-size:11px; color:var(--jp-muted); }}
  @media (max-width:780px) {{ .jp-strip {{ grid-template-columns:1fr; }} .jp-spec-grid-wrap {{ grid-template-columns:1fr; }} }}
  @media print {{ body {{ padding:8px; }} .jp-spec-grid-wrap {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
<div class="sheet">
  <header class="jp-header">
    <div>
      <div class="jp-ribbon">{esc(report['start_date'])} ～ {esc(report['end_date'])} · {report['span_days']} 天</div>
      <h1>{esc(report['title'])}</h1>
      <div class="jp-sub">活跃项目 {metrics['active_entities']} · 交付 {metrics['deliverables']} · 会议 {metrics['meetings']} · 未闭环 {metrics['open_risks']} · 更新于 {esc(report['generated_at'])}</div>
    </div>
    <div class="jp-stamp">
      <small>事实核验</small>
      <span>{'OK' if checker.get('passed_all') else '待查'}</span>
    </div>
  </header>

  <div class="jp-yellow-bar">{esc(hl_text)}</div>

  <div class="jp-strips">{strip_rows}</div>

  <div class="jp-sec-title"><span class="jp-cap">分项明细</span><h2>各项工作进展与出处</h2></div>
  <div class="jp-spec-grid-wrap">{''.join(card_blocks)}</div>

  <div class="jp-sec-title"><span class="jp-cap">下期安排</span><h2>待推进计划</h2></div>
  <div class="jp-steps">{plan_steps or '<div>暂无明确待推进计划</div>'}</div>
  {strategy_html}

  <footer>
    ※ 数据截至 {esc(report['end_date'])}，所有事项均可展开核对原始记录。
  </footer>
</div>
</body>
</html>
"""
