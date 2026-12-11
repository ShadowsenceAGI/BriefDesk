(function () {
  "use strict";

  const ICONS = {
    sidebar: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><line x1="9" y1="3" x2="9" y2="21"/></svg>',
    plus: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>',
    search: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    dashboard: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/></svg>',
    kb: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
    qa: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
    layers: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
    send: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>',
    chevronDown: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><polyline points="6 9 12 15 18 9"/></svg>',
    chevronRight: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><polyline points="9 18 15 12 9 6"/></svg>',
    arrowRight: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
    panelRight: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><line x1="15" y1="3" x2="15" y2="21"/></svg>',
    expand: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>',
    reset: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/></svg>',
    check: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    bolt: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
    at: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-3.92 7.94"/></svg>',
    mic: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/></svg>',
    download: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>',
    copy: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    paperclip: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>',
    edit: '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
    comment: '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
    diff: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v14"/><path d="M5 10h14"/><path d="M5 21h14"/></svg>',
    undo: '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 14 4 9 9 4"/><path d="M20 20v-7a4 4 0 0 0-4-4H4"/></svg>',
    fileText: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>',
    inbox: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/></svg>',
    folder: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>',
    alert: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    checkSq: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>',
    grip: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="9" cy="6" r="1"/><circle cx="15" cy="6" r="1"/><circle cx="9" cy="12" r="1"/><circle cx="15" cy="12" r="1"/><circle cx="9" cy="18" r="1"/><circle cx="15" cy="18" r="1"/></svg>',
    settings: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.604.852.997 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
    compass: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>',
    globe: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
    cpu: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg>',
    table: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="3" y1="15" x2="21" y2="15"/><line x1="9" y1="3" x2="9" y2="21"/></svg>',
    close: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
  };

  function fmtYmd(d) {
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function buildDynamicPeriods() {
    const now = new Date();
    const y = now.getFullYear();
    const m = now.getMonth(); // 0..11
    const dow = (now.getDay() + 6) % 7; // Monday = 0
    const mon = new Date(now);
    mon.setDate(now.getDate() - dow);
    const sun = new Date(mon);
    sun.setDate(mon.getDate() + 6);

    const monthStart = new Date(y, m, 1);
    const monthEnd = new Date(y, m + 1, 0);

    const q = Math.floor(m / 3);
    const qStart = new Date(y, q * 3, 1);
    const qEnd = new Date(y, q * 3 + 3, 0);

    const yStart = `${y}-01-01`;
    const yEnd = `${y}-12-31`;

    const wkS = fmtYmd(mon);
    const wkE = fmtYmd(sun);
    const mS = fmtYmd(monthStart);
    const mE = fmtYmd(monthEnd);
    const qS = fmtYmd(qStart);
    const qE = fmtYmd(qEnd);

    return [
      { key: "week", code: "周报", title: "本周工作周报", range: `${wkS.slice(5)}–${wkE.slice(5)}`, start_date: wkS, end_date: wkE, report_type: "weekly", dot: "teal", pill: "周报" },
      { key: "month", code: "月报", title: `${y} 年 ${m + 1} 月月报`, range: `${mS.slice(5)}–${mE.slice(5)}`, start_date: mS, end_date: mE, report_type: "monthly", dot: "blue", pill: "月报" },
      { key: "quarter", code: "季报", title: `${y} Q${q + 1} 季度总结`, range: `${qS.slice(5)}–${qE.slice(5)}`, start_date: qS, end_date: qE, report_type: "quarterly", dot: "amber", pill: "季报" },
      { key: "year", code: "年报", title: `${y} 年度复盘`, range: `01-01–12-31`, start_date: yStart, end_date: yEnd, report_type: "annual", dot: "purple", pill: "年报" },
    ];
  }

  const PERIODS = buildDynamicPeriods();

  const STAGES = [
    { id: 1, title: "实时抓取各数据源", short: "抓取数据" },
    { id: 2, title: "补充速记或群聊", short: "补充内容" },
    { id: 3, title: "调整侧重与排序", short: "调整排序" },
    { id: 4, title: "核验并导出报告", short: "导出交付" },
  ];

  const SKILLS = [
    { id: "fact-only", name: "只陈述事实", ver: "", desc: "正文去掉主观形容词和日期流水", active: true },
    { id: "memory-align", name: "核对上期计划", ver: "", desc: "对照上期承诺与本期实际落地", active: true },
    { id: "jp-layout", name: "结构化分栏排版", ver: "", desc: "保持清晰卡片边界与可查出处", active: true },
  ];

  const SLASH_COMMANDS = [
    { cmd: "/sync", label: "实时抓取本期工作", desc: "同步 POPO 与本地目录", run: () => runLiveChatAction("总结本周工作内容", "sync_and_summarize") },
    { cmd: "/kb", label: "扫描本地文档", desc: "增量读取配置目录", run: () => quickSyncKb() },
    { cmd: "/copy", label: "复制本周周报", desc: "纯文本格式直贴群聊", run: () => copyReportText() },
    { cmd: "/sources", label: "管理数据源", desc: "前往数据源配置页", run: async () => { STATE.view = "connectors"; await loadConnectorsData(); render(); } },
  ];

  function loadSavedRatio() {
    try {
      const v = Number(localStorage.getItem("report_split_pct"));
      if (v >= 34 && v <= 74) return v;
    } catch (_) {}
    return 52;
  }

  function loadSavedSkills() {
    try {
      const raw = localStorage.getItem("report_skills_v2");
      if (raw) {
        const map = JSON.parse(raw);
        return SKILLS.map((s) => ({ ...s, active: map[s.id] !== undefined ? Boolean(map[s.id]) : s.active }));
      }
    } catch (_) {}
    return SKILLS.map((s) => ({ ...s }));
  }

  function loadCustomPeriods() {
    try {
      const raw = localStorage.getItem("report_custom_periods_v2");
      if (raw) {
        const arr = JSON.parse(raw);
        if (Array.isArray(arr)) return arr;
      }
    } catch (_) {}
    return [];
  }

  function saveCustomPeriods(list) {
    try {
      localStorage.setItem("report_custom_periods_v2", JSON.stringify(list));
    } catch (_) {}
  }

  function getAllPeriods() {
    return [...PERIODS, ...STATE.customPeriods];
  }

  const ONBOARDING_SOURCES = [
    { id: "popo_cli", name: "POPO CLI", desc: "群消息、任务、文档与日历", icon: "qa" },
    { id: "feishu_cli", name: "飞书 CLI", desc: "飞书消息、云文档与多维表格", icon: "qa" },
    { id: "dingtalk_cli", name: "钉钉 CLI", desc: "钉钉待办、文档与工作群", icon: "qa" },
    { id: "wecom_cli", name: "企业微信 CLI", desc: "企微日程、文档与项目群", icon: "qa" },
    { id: "local_kb", name: "本地工作文件夹", desc: "读取授权目录内的方案与文档", icon: "folder" },
    { id: "wechat_export", name: "微信导出与附件目录", desc: "读取已导出的聊天记录与文件", icon: "paperclip" },
    { id: "browser_history", name: "浏览器历史记录", desc: "按主题定向提取调研网页", icon: "globe" },
  ];

  const OUTPUT_FORMATS = [
    { id: "html", label: "可视化 HTML", desc: "带交互证据与样式" },
    { id: "word", label: "Word 文档", desc: "标准可编辑 .doc" },
    { id: "excel", label: "Excel 表格", desc: "结构化明细 .csv" },
    { id: "markdown", label: "Markdown", desc: "轻量通用 .md" },
  ];

  const REPORT_FREQS = [
    { id: "daily", label: "每日日报" },
    { id: "weekly", label: "每周周报" },
    { id: "biweekly", label: "双周报" },
    { id: "monthly", label: "月度复盘" },
    { id: "milestone", label: "按项目节点" },
  ];

  const LLM_PROVIDERS = [
    { id: "openai", label: "OpenAI", base_url: "https://api.openai.com/v1", model: "gpt-4o-mini" },
    { id: "deepseek", label: "DeepSeek", base_url: "https://api.deepseek.com/v1", model: "deepseek-chat" },
    { id: "qwen", label: "通义千问", base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1", model: "qwen-plus" },
    { id: "doubao", label: "豆包方舟", base_url: "https://ark.cn-beijing.volces.com/api/v3", model: "doubao-pro-32k" },
    { id: "ollama", label: "本地 Ollama", base_url: "http://127.0.0.1:11434/v1", model: "qwen2.5:14b" },
    { id: "custom", label: "自定义接口", base_url: "", model: "" },
  ];

  const TOUR_STEPS = [
    {
      selector: '[data-tour="sidebar"]',
      title: "汇报周期与动态收件箱",
      body: "左侧切换本周、跨月或自定义周期，收件箱会实时提示本地新文档与待闭环事项。",
      placement: "right",
    },
    {
      selector: '[data-tour="composer"]',
      title: "速记、粘贴群聊与快捷指令",
      body: "直接输入进展、粘贴微信群聊或语音口述，输入 / 调快捷指令、@ 引用具体项目。",
      placement: "top",
    },
    {
      selector: '[data-tour="report-canvas"]',
      title: "实时报告画布与原地精修",
      body: "顶部可切标准、一页纸或复盘视图；卡片支持双击编辑、划词精修、拖拽排序与证据溯源。",
      placement: "left",
    },
    {
      selector: '[data-tour="export-bar"]',
      title: "多格式一键交付",
      body: "支持一键复制富文本直贴群聊，或按配置导出可视化 HTML、Word、Excel 与 PDF。",
      placement: "bottom",
    },
    {
      selector: '[data-tour="settings-trigger"]',
      title: "随时调整数据源与模型",
      body: "在这里可重新打开工作台配置修改数据源、API Key 与报告模板，或再次查看功能导览。",
      placement: "right",
    },
  ];

  const STATE = {
    view: "welcome", // 'welcome' | 'task' | 'inbox' | 'dashboard' | 'connectors' | 'memory'
    periodKey: "week",
    customPeriods: loadCustomPeriods(),
    customPeriodModal: false,
    onboardingOpen: false,
    onboardingStep: 1, // 1: sources & perms, 2: report prefs, 3: LLM config
    onboardingDraft: {
      selectedSources: ["popo_cli", "local_kb"],
      localScopes: ["desktop", "documents"],
      localTopics: "",
      localKbDirs: [],
      wechatDirs: [],
      permissionGranted: false,
      outputFormats: ["html", "word"],
      primaryFormat: "html",
      frequency: "weekly",
      audienceMode: "standard",
      customTemplateNote: "",
      provider: "openai",
      baseUrl: "https://api.openai.com/v1",
      model: "gpt-4o-mini",
      apiKey: "",
      hasApiKey: false,
      apiKeyMasked: "",
    },
    llmTesting: false,
    llmTestResult: null,
    tourActive: false,
    tourIndex: 0,
    settings: null,
    sessionMessages: {}, // periodKey -> messages[]
    inboxItems: [],
    audienceMode: "standard", // 'standard' | 'executive' | 'review'
    dragEntityId: null,
    step: 1,
    sidebarCollapsed: false,
    artifactOpen: true,
    artifactFull: false,
    artifactWidthPct: loadSavedRatio(),
    artifactTab: "report", // 'report' | 'diff' | 'sources' | 'checker'
    evidenceEntityId: null, // Slide-out 3-layer evidence drawer target
    editingEntityId: null,
    editingDraft: "",
    commentEntityId: null,
    commentDraft: "",
    selToolbar: null, // { x, y, text, entityId, entityName }
    cmdkOpen: false,
    cmdkQuery: "",
    cmdkIdx: 0,
    slashMenu: null, // { type: 'slash' | 'mention', query: '', idx: 0 }
    attachments: [], // { id, label, content, mode }
    diffs: [], // { id, entity, field, before, after, feedbackId, time }
    sourceFilter: "全部",
    popover: null, // null | 'steps' | 'skills' | 'mentions' | 'copy' | 'export'
    composerText: "",
    isThinking: false,
    highlightEntityId: null,
    report: null,
    entities: [],
    connectorsData: null,
    cliProbeResult: null,
    dashQuery: "",
    recording: false,
    recognition: null,
    skills: loadSavedSkills(),
    messages: [],
    memoryMessages: [
      {
        role: "ai",
        text: "输入项目名、时间或关键词，检索历史进展与未闭环事项。",
        cites: [],
      },
    ],
    memoryInput: "",
  };

  const MEMORY_PRESETS = [
    "本周有哪些未闭环事项？",
    "最近更新了哪些本地文档和交付物？",
    "下周计划推进哪些任务？",
  ];

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatMd(text) {
    return esc(text)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, '<code style="font-family:var(--font-mono);font-size:11.5px;background:var(--bg-subtle);padding:1px 5px;border-radius:4px;color:var(--brand-deep);">$1</code>')
      .replace(/\n/g, "<br>");
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
      ...opts,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  let toastTimer = null;
  function showToast(msg) {
    let t = document.getElementById("v2-toast");
    if (!t) {
      t = document.createElement("div");
      t.id = "v2-toast";
      t.className = "toast";
      document.body.appendChild(t);
    }
    t.innerHTML = `${ICONS.check} <span>${esc(msg)}</span>`;
    t.style.display = "flex";
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      if (t) t.style.display = "none";
    }, 2600);
  }

  function scrollChatBottom() {
    requestAnimationFrame(() => {
      const el = document.getElementById("chat-scroll");
      if (el) el.scrollTop = el.scrollHeight;
    });
  }

  function seedInitialMessages(rep) {
    const hasData = rep.cards.length > 0;
    STATE.messages = [
      {
        id: "m-init",
        role: "ai",
        time: "刚刚",
        trace: {
          open: false,
          running: false,
          duration: "0.2s",
          label: hasData
            ? `已加载 ${rep.start_date.slice(5)}–${rep.end_date.slice(5)} 共 ${rep.cards.length} 项记录`
            : `当前周期（${rep.start_date.slice(5)}–${rep.end_date.slice(5)}）暂无记录`,
          steps: [
            { tool: "读取记录", text: `${rep.start_date} ～ ${rep.end_date} · ${rep.metrics.total_events} 条记录` },
          ],
        },
        text: hasData
          ? "右侧已加载当前周期报告。可抓取最新增量，或直接输入补充进展。"
          : "点击下方按钮抓取本期记录，或直接输入进展、粘贴群聊内容。",
        cardType: "step1",
      },
    ];
  }

  function saveSkillsPref() {
    try {
      const m = {};
      STATE.skills.forEach((s) => { m[s.id] = s.active; });
      localStorage.setItem("report_skills_v2", JSON.stringify(m));
    } catch (_) {}
  }

  function buildReportCopyText(format = "plain") {
    const rep = STATE.report;
    if (!rep) return "";
    const m = rep.metrics;
    const isExec = STATE.audienceMode === "executive";
    if (format === "markdown") {
      const lines = [
        `# ${rep.title}（${rep.start_date} ～ ${rep.end_date}）`,
        "",
        `> 本期 ${m.active_entities} 项工作 · ${m.deliverables} 项交付 · ${m.meetings} 场会议演示 · ${m.open_risks} 项待闭环`,
        "",
      ];
      rep.cards.forEach((c) => {
        lines.push(`## ${c.index}. ${c.entity_name}（${c.status_line || c.entity_status}）`);
        lines.push(`- **整体进展**：${c.summary || c.facts}`);
        if (!isExec && c.sub_progress && c.sub_progress.length) {
          c.sub_progress.forEach((sp) => lines.push(`  - **[${sp.tag}]** ${sp.text}`));
        }
        const nextTxt = c.next_steps && c.next_steps.length ? c.next_steps.join("；") : c.next_step;
        if (nextTxt) lines.push(`- **下一步**：${nextTxt}`);
        if (c.open_items && c.open_items.length) lines.push(`- **未闭环**：${c.open_items.join("；")}`);
        lines.push("");
      });
      return lines.join("\n").trim();
    }
    const lines = [
      `${rep.title}（${rep.start_date} ～ ${rep.end_date}）`,
      `概览：${m.active_entities} 项工作 · ${m.deliverables} 项交付 · ${m.meetings} 场会议演示 · ${m.open_risks} 项待闭环`,
      "",
    ];
    rep.cards.forEach((c) => {
      lines.push(`${c.index}. ${c.entity_name}【${c.status_line || c.entity_status}】`);
      lines.push(`   整体进展：${c.summary || c.facts}`);
      if (!isExec && c.sub_progress && c.sub_progress.length) {
        c.sub_progress.forEach((sp) => lines.push(`   - [${sp.tag}] ${sp.text}`));
      }
      if (c.next_steps && c.next_steps.length) {
        lines.push(`   下一步：${c.next_steps.join("；")}`);
      } else if (c.next_step) {
        lines.push(`   下一步：${c.next_step}`);
      }
      if (c.open_items && c.open_items.length) {
        lines.push(`   未闭环：${c.open_items.join("；")}`);
      }
      lines.push("");
    });
    if (!isExec && rep.next_plans && rep.next_plans.length) {
      lines.push("下期安排：");
      rep.next_plans.forEach((p, i) => lines.push(`${i + 1}. ${p.entity_name}：${p.plan}`));
    }
    return lines.join("\n").trim();
  }

  function buildReportCopyHtml() {
    const rep = STATE.report;
    if (!rep) return "";
    const m = rep.metrics;
    const isExec = STATE.audienceMode === "executive";
    const cardsHtml = rep.cards.map((c) => {
      const subs = !isExec && c.sub_progress && c.sub_progress.length
        ? `<ul>${c.sub_progress.map((sp) => `<li><b>[${esc(sp.tag)}]</b> ${esc(sp.text)}</li>`).join("")}</ul>`
        : "";
      const nextTxt = c.next_steps && c.next_steps.length ? c.next_steps.join("；") : c.next_step;
      const risk = c.open_items && c.open_items.length ? `<p style="color:#c81e4a;"><b>未闭环：</b>${esc(c.open_items.join("；"))}</p>` : "";
      return `<h3>${c.index}. ${esc(c.entity_name)}（${esc(c.status_line || c.entity_status)}）</h3><p><b>整体进展：</b>${esc(c.summary || c.facts)}</p>${subs}${nextTxt ? `<p><b>下一步：</b>${esc(nextTxt)}</p>` : ""}${risk}`;
    }).join("");
    return `<h2>${esc(rep.title)}（${esc(rep.start_date)} ～ ${esc(rep.end_date)}）</h2><p><b>概览：</b>${m.active_entities} 项工作 · ${m.deliverables} 项交付 · ${m.meetings} 场会议演示 · ${m.open_risks} 项待闭环</p>${cardsHtml}`;
  }

  async function copyReportText(format = "rich") {
    const txt = buildReportCopyText(format === "markdown" ? "markdown" : "plain");
    if (!txt) {
      showToast("当前暂无可复制内容");
      return;
    }
    try {
      if (format === "rich" && window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) {
        const htmlBlob = new Blob([buildReportCopyHtml()], { type: "text/html" });
        const textBlob = new Blob([txt], { type: "text/plain" });
        await navigator.clipboard.write([new ClipboardItem({ "text/html": htmlBlob, "text/plain": textBlob })]);
        showToast("已复制富文本（可直接粘贴到 POPO / 飞书 / 企微）");
        return;
      }
      await navigator.clipboard.writeText(txt);
      showToast(format === "markdown" ? "已复制 Markdown" : "已复制纯文本");
    } catch (_) {
      const ta = document.createElement("textarea");
      ta.value = txt;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
      showToast("已复制周报内容");
    }
  }

  async function loadSettings() {
    try {
      const s = await api("/api/settings");
      STATE.settings = s;
      const d = STATE.onboardingDraft;
      d.selectedSources = Array.isArray(s.sources?.selected) && s.sources.selected.length ? [...s.sources.selected] : ["popo_cli", "local_kb"];
      d.localScopes = Array.isArray(s.sources?.local_scopes) && s.sources.local_scopes.length ? [...s.sources.local_scopes] : ["desktop", "documents"];
      d.localTopics = s.sources?.local_topics || "";
      d.localKbDirs = Array.isArray(s.sources?.local_kb_dirs) ? [...s.sources.local_kb_dirs] : [];
      d.wechatDirs = Array.isArray(s.sources?.wechat_dirs) ? [...s.sources.wechat_dirs] : [];
      d.permissionGranted = Boolean(s.sources?.permission_granted);
      d.outputFormats = Array.isArray(s.report_prefs?.output_formats) && s.report_prefs.output_formats.length ? [...s.report_prefs.output_formats] : ["html", "word"];
      d.primaryFormat = s.report_prefs?.primary_format || d.outputFormats[0] || "html";
      d.frequency = s.report_prefs?.frequency || "weekly";
      d.audienceMode = s.report_prefs?.audience_mode || "standard";
      d.customTemplateNote = s.report_prefs?.custom_template_note || "";
      d.provider = s.llm?.provider || "openai";
      d.baseUrl = s.llm?.base_url || "https://api.openai.com/v1";
      d.model = s.llm?.model || "gpt-4o-mini";
      d.hasApiKey = Boolean(s.llm?.has_api_key);
      d.apiKeyMasked = s.llm?.api_key_masked || "";
      d.apiKey = "";
      if (d.audienceMode) STATE.audienceMode = d.audienceMode;
    } catch (_) {}
  }

  async function saveOnboardingSettings(completeFlag, startTourAfter = false) {
    const d = STATE.onboardingDraft;
    const payload = {
      onboarding_completed: completeFlag ? true : Boolean(STATE.settings?.onboarding_completed),
      sources: {
        selected: d.selectedSources,
        permission_granted: d.permissionGranted,
        local_scopes: d.localScopes,
        local_topics: d.localTopics,
        local_kb_dirs: d.localKbDirs,
        wechat_dirs: d.wechatDirs,
      },
      report_prefs: {
        output_formats: d.outputFormats,
        primary_format: d.primaryFormat,
        frequency: d.frequency,
        audience_mode: d.audienceMode,
        custom_template_note: d.customTemplateNote,
      },
      llm: {
        provider: d.provider,
        base_url: d.baseUrl,
        model: d.model,
        ...(d.apiKey ? { api_key: d.apiKey } : {}),
      },
    };
    await api("/api/settings", { method: "POST", body: JSON.stringify(payload) });
    STATE.audienceMode = d.audienceMode || "standard";
    STATE.onboardingOpen = false;
    await Promise.all([loadSettings(), loadInbox()]);
    if (startTourAfter) {
      startWorkbenchTour();
    } else {
      render();
      showToast("工作台配置已保存");
    }
  }

  function startWorkbenchTour() {
    STATE.view = "task";
    STATE.sidebarCollapsed = false;
    STATE.artifactOpen = true;
    STATE.artifactFull = false;
    STATE.artifactTab = "report";
    STATE.popover = null;
    STATE.tourActive = true;
    STATE.tourIndex = 0;
    render();
    requestAnimationFrame(positionTourSpotlight);
  }

  async function finishWorkbenchTour() {
    STATE.tourActive = false;
    STATE.tourIndex = 0;
    try {
      await api("/api/settings", { method: "POST", body: JSON.stringify({ tour_completed: true }) });
    } catch (_) {}
    render();
  }

  function positionTourSpotlight() {
    if (!STATE.tourActive) return;
    const step = TOUR_STEPS[STATE.tourIndex];
    const spot = document.getElementById("tour-spotlight");
    const pop = document.getElementById("tour-popover");
    if (!step || !spot || !pop) return;
    const target = document.querySelector(step.selector);
    if (!target) {
      spot.style.display = "none";
      pop.style.left = `${Math.max(16, Math.round(window.innerWidth / 2 - 160))}px`;
      pop.style.top = `${Math.max(80, Math.round(window.innerHeight / 2 - 90))}px`;
      return;
    }
    const r = target.getBoundingClientRect();
    const pad = 6;
    const sx = Math.max(4, Math.round(r.left - pad));
    const sy = Math.max(4, Math.round(r.top - pad));
    const sw = Math.min(window.innerWidth - sx - 4, Math.round(r.width + pad * 2));
    const sh = Math.min(window.innerHeight - sy - 4, Math.round(r.height + pad * 2));
    spot.style.display = "block";
    spot.style.left = `${sx}px`;
    spot.style.top = `${sy}px`;
    spot.style.width = `${sw}px`;
    spot.style.height = `${sh}px`;

    const pw = 320;
    const ph = pop.offsetHeight || 165;
    let px = sx + sw + 16;
    let py = sy + 12;
    if (step.placement === "left") {
      px = sx - pw - 16;
      py = sy + 20;
    } else if (step.placement === "top") {
      px = sx + Math.round((sw - pw) / 2);
      py = sy - ph - 16;
    } else if (step.placement === "bottom") {
      px = sx + sw - pw;
      py = sy + sh + 16;
    }
    px = Math.max(14, Math.min(window.innerWidth - pw - 14, px));
    py = Math.max(14, Math.min(window.innerHeight - ph - 14, py));
    pop.style.left = `${px}px`;
    pop.style.top = `${py}px`;
  }

  async function loadInbox() {
    try {
      const data = await api("/api/inbox");
      STATE.inboxItems = data.items || [];
    } catch (_) {}
  }

  async function quickSyncKb() {
    const res = await api("/api/connectors/local_kb/scan", { method: "POST", body: "{}" });
    STATE.report = res.report;
    if (STATE.view === "task") {
      STATE.messages.push({
        id: "kb-" + Date.now(),
        role: "ai",
        time: "刚刚",
        trace: {
          open: false,
          running: false,
          duration: "0.4s",
          label: "本地文档增量扫描完成",
          steps: [{ tool: "扫描本地文档", text: esc(res.result.detail) }],
        },
        text: res.result.detail,
      });
    }
    render();
    scrollChatBottom();
    showToast(res.result.detail);
  }

  // ===================== LIVE STREAMING ACTION ENGINE =====================
  async function runLiveChatAction(text, mode = "auto", targetEntityId = null) {
    if (!text.trim() || STATE.isThinking) return;
    STATE.isThinking = true;

    if (STATE.view !== "task") {
      STATE.view = "task";
      STATE.artifactOpen = true;
      STATE.artifactFull = false;
      if (!STATE.messages.length && STATE.report) seedInitialMessages(STATE.report);
    }

    const uMsg = { id: "u-" + Date.now(), role: "user", time: "刚刚", text: text.trim() };
    STATE.messages.push(uMsg);

    const aiId = "ai-" + Date.now();
    const isSyncCmd = mode === "sync_and_summarize" || (text.trim().length <= 45 && /总结|汇总|生成周报|生成月报|生成报告|写周报|抓取|拉取|同步|刷新|工作内容/.test(text));
    const isWechat = mode === "wechat_paste" || text.includes("微信群");
    const isShortFeedback = !isSyncCmd && (mode === "feedback" || (text.trim().length <= 40 && /置顶|最前面|啰嗦|精简|排除|隐藏|重点|闭环/.test(text)));
    const traceSteps = isSyncCmd
      ? [
          { tool: "检测 POPO", text: "实时调用 popo-cli 校验登录态并拉取任务/文档/日历/群消息" },
          { tool: "扫描本地", text: "按文件更新时间增量扫描已配置的本地文件夹" },
          { tool: "汇总报告", text: "按当前时间窗口汇总真实记录并刷新右侧报告" },
        ]
      : isShortFeedback
        ? [
            { tool: "识别意图", text: "定位需要调整的目标项目与字段" },
            { tool: "局部更新", text: "仅修改对应卡片，其余内容不变" },
            { tool: "核验数据", text: "复核数字与表述规范" },
          ]
        : [
            { tool: isWechat ? "解析群聊" : "解析速记", text: "提取项目、进展、未闭环与下步计划" },
            { tool: "登记归档", text: "去重并写入本地历史记录" },
            { tool: "更新报告", text: "重算汇总数字并回填右侧" },
          ];

    const aiMsg = {
      id: aiId,
      role: "ai",
      time: "处理中…",
      trace: {
        open: true,
        running: true,
        duration: "0.2s",
        label: "正在更新右侧报告…",
        steps: [],
      },
      text: "",
    };
    STATE.messages.push(aiMsg);
    render();
    scrollChatBottom();

    // Flash live streaming banner in right artifact pane
    const artBody = document.getElementById("art-body");
    if (artBody && STATE.artifactOpen && STATE.artifactTab === "report") {
      const liveBar = document.createElement("div");
      liveBar.id = "art-live-bar";
      liveBar.className = "art-live-banner";
      liveBar.innerHTML = `<span style="display:inline-flex;align-items:center;gap:8px;"><span class="live-pulse-dot"></span><span>正在写入并刷新报告…</span></span><span class="tag green mono">更新中</span>`;
      artBody.prepend(liveBar);
    }

    // Merge any pasted attachments into payload
    let finalPayloadText = text.trim();
    let finalMode = mode;
    if (STATE.attachments.length) {
      const attTexts = STATE.attachments.map((a) => a.content).join("\n\n");
      if (STATE.attachments.some((a) => a.mode === "wechat_paste") && finalMode === "auto") {
        finalMode = "wechat_paste";
      }
      finalPayloadText = finalPayloadText ? `${finalPayloadText}\n\n${attTexts}` : attTexts;
      STATE.attachments = [];
    }
    if (!finalPayloadText) {
      STATE.isThinking = false;
      return;
    }

    const activeSkills = STATE.skills.filter((s) => s.active).map((s) => s.id);
    // Fire real backend request concurrently with crisp visual trace steps
    const apiPromise = api("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        text: finalPayloadText,
        mode: finalMode,
        target_entity_id: targetEntityId,
        skills: activeSkills,
      }),
    });

    for (let i = 0; i < traceSteps.length; i++) {
      await new Promise((r) => setTimeout(r, 260));
      aiMsg.trace.steps.push(traceSteps[i]);
      aiMsg.trace.duration = ((i + 1) * 0.3).toFixed(1) + "s";
      const tb = document.getElementById("trace-body-" + aiId);
      const td = document.getElementById("trace-dur-" + aiId);
      if (tb) {
        const prevSpin = tb.querySelector(".trace-step-status.spin");
        if (prevSpin) {
          prevSpin.className = "trace-step-status";
          prevSpin.textContent = "✓";
        }
        const row = document.createElement("div");
        row.className = "trace-step";
        row.innerHTML = `<span class="trace-step-status spin"></span><span class="trace-tool">${traceSteps[i].tool}</span><span class="trace-detail">${traceSteps[i].text}</span>`;
        tb.appendChild(row);
      }
      if (td) td.textContent = `${aiMsg.trace.duration} · ${aiMsg.trace.steps.length} 步`;
      scrollChatBottom();
    }

    try {
      const data = await apiPromise;
      const res = data.result || {};
      STATE.report = data.report;
      STATE.highlightEntityId = res.highlight_entity_id || null;

      if (res.kind === "backfill") STATE.step = Math.max(STATE.step, 2);
      else if (res.kind === "mutation") STATE.step = Math.max(STATE.step, 3);

      aiMsg.trace.running = false;
      aiMsg.trace.open = false;
      aiMsg.trace.label =
        res.kind === "sync"
          ? `实时抓取完成 · 本次新增 ${res.added_count} 条，周期共 ${res.window_events} 条`
          : res.kind === "backfill"
            ? `已自动回填「${res.entity_name}」· 新增 ${res.added_count} 条`
            : res.kind === "mutation"
              ? "右侧报告已局部更新"
              : res.kind === "clarification"
                ? "需点选目标卡片以完成局部调整"
                : "处理完成";
      aiMsg.time = "刚刚";
      aiMsg.text = res.message || res.question || "已完成更新。";
      aiMsg.diff = res.diff || null;
      if (res.diff) {
        STATE.diffs.unshift({
          id: "d-" + Date.now(),
          entity: res.diff.entity,
          field: res.diff.field,
          before: res.diff.before,
          after: res.diff.after,
          feedbackId: res.feedback_id || null,
          canUndo: Boolean(res.can_undo),
          time: "刚刚",
        });
      }
      aiMsg.options = res.options || null;
      aiMsg.highlightEntityId = res.highlight_entity_id || null;
      aiMsg.canUndo = Boolean(res.can_undo);
      aiMsg.feedbackId = res.feedback_id || null;
      aiMsg.needPopoLogin = Boolean(
        res.kind === "sync" && (res.sources || []).some((s) => s.id === "popo_cli" && s.status === "auth_required")
      );

      STATE.isThinking = false;
      STATE.artifactOpen = true;
      STATE.artifactTab = "report";
      await refreshSidebarCounts();
      render();
      scrollChatBottom();
      if (STATE.highlightEntityId) {
        requestAnimationFrame(() => scrollToCard(STATE.highlightEntityId));
      }
    } catch (err) {
      aiMsg.trace.running = false;
      aiMsg.trace.open = false;
      aiMsg.trace.label = "执行失败";
      aiMsg.time = "刚刚";
      aiMsg.text = `执行出错：${err.message}`;
      STATE.isThinking = false;
      render();
    }
  }

  async function refreshSidebarCounts() {
    try {
      const ent = await api("/api/entities");
      STATE.entities = ent.entities || [];
    } catch (_) {}
  }

  async function loadConnectorsData() {
    const data = await api("/api/connectors");
    STATE.connectorsData = data;
  }

  async function switchPeriod(periodKey, openTaskView = true) {
    const p = getAllPeriods().find((x) => x.key === periodKey);
    if (!p) return;
    if (STATE.periodKey && STATE.messages.length) {
      STATE.sessionMessages[STATE.periodKey] = STATE.messages;
    }
    STATE.periodKey = periodKey;
    const data = await api("/api/report/state", {
      method: "POST",
      body: JSON.stringify({
        start_date: p.start_date,
        end_date: p.end_date,
        report_type: p.report_type || "weekly",
      }),
    });
    STATE.report = data.report;
    STATE.highlightEntityId = null;
    STATE.evidenceEntityId = null;
    if (openTaskView) {
      STATE.view = "task";
      STATE.artifactOpen = true;
      STATE.artifactFull = false;
      STATE.artifactTab = "report";
    }
    if (STATE.sessionMessages[periodKey] && STATE.sessionMessages[periodKey].length) {
      STATE.messages = STATE.sessionMessages[periodKey];
    } else {
      seedInitialMessages(STATE.report);
      STATE.sessionMessages[periodKey] = STATE.messages;
    }
    await Promise.all([refreshSidebarCounts(), loadInbox()]);
    render();
    scrollChatBottom();
    showToast(`已切换至「${p.title}」`);
  }

  function scrollToCard(entityId) {
    const el = document.getElementById(`card-${entityId}`);
    if (!el) return;
    el.scrollIntoView({ behavior: "smooth", block: "center" });
    el.classList.add("just-updated");
    setTimeout(() => el.classList.remove("just-updated"), 2400);
  }

  // ===================== RENDER: SIDEBAR =====================
  function renderSidebar() {
    const totalEnt = STATE.entities.length || (STATE.report ? STATE.report.cards.length : 0);
    return `
      <aside class="sidebar ${STATE.sidebarCollapsed ? "collapsed" : ""}" data-tour="sidebar">
        <div class="sb-head">
          <div class="sb-brand" data-action="go-welcome" title="返回首页">
            <div class="sb-logo-row">
              <span class="sb-logo-mark"><img src="/static/logo.png" alt="工作汇报台" /></span>
              <span class="sb-logo-text">工作汇报台</span>
            </div>
            <div class="sb-sub">
              <span class="sb-sub-dot"></span>
              <span>本地运行</span>
            </div>
          </div>
          <button class="icon-btn" data-action="toggle-sidebar" title="收起侧边栏">${ICONS.sidebar}</button>
        </div>

        <div class="sb-new-wrap">
          <button class="sb-new-btn" data-action="go-welcome">
            ${ICONS.plus}
            <span>新建汇报</span>
          </button>
        </div>

        <div class="sb-search-wrap">
          <button class="sb-search-btn" data-action="open-cmdk">
            <span class="sb-search-left">${ICONS.search}<span>快速跳转</span></span>
            <span class="kbd-chip">⌘K</span>
          </button>
        </div>

        <div class="sb-section-head"><span>功能</span></div>
        <nav class="sb-nav">
          <button class="sb-nav-item ${STATE.view === "inbox" ? "active" : ""}" data-action="go-view" data-view="inbox">
            ${ICONS.inbox}
            <span>动态收件箱</span>
            ${STATE.inboxItems.length ? `<span class="sb-nav-badge tabular">${STATE.inboxItems.length}</span>` : ""}
          </button>
          <button class="sb-nav-item ${STATE.view === "dashboard" ? "active" : ""}" data-action="go-view" data-view="dashboard">
            ${ICONS.dashboard}
            <span>项目总览</span>
            <span class="sb-nav-badge tabular">${totalEnt}</span>
          </button>
          <button class="sb-nav-item ${STATE.view === "connectors" ? "active" : ""}" data-action="go-view" data-view="connectors">
            ${ICONS.kb}
            <span>数据源</span>
          </button>
          <button class="sb-nav-item ${STATE.view === "memory" ? "active" : ""}" data-action="go-view" data-view="memory">
            ${ICONS.qa}
            <span>历史检索</span>
          </button>
        </nav>

        <div class="sb-divider"></div>
        <div class="sb-section-head">
          <span>汇报周期</span>
          <button class="sb-add-mini" data-action="open-custom-period">+ 自定义</button>
        </div>

        <div class="sb-tasks">
          ${getAllPeriods().map((p) => `
            <div class="sb-task ${STATE.view === "task" && STATE.periodKey === p.key ? "active" : ""}" data-action="select-period" data-period="${esc(p.key)}" style="cursor:pointer;">
              <div class="sb-task-top">
                <span class="status-dot ${p.dot || "teal"}"></span>
                <span class="sb-task-title">${esc(p.title)}</span>
                <span class="sb-task-pill ${p.dot === "teal" || !p.dot ? "" : p.dot}">${esc(p.pill)}</span>
                ${p.custom ? `<button class="sb-task-del" data-action="delete-custom-period" data-period="${esc(p.key)}" title="删除">${ICONS.close}</button>` : ""}
              </div>
              <div class="sb-task-meta">
                <span>${esc(p.code)}</span>
                <span>${esc(p.range)}</span>
              </div>
            </div>
          `).join("")}
        </div>

        <div class="sb-footer" data-tour="settings-trigger">
          <button class="user-trigger" data-action="open-onboarding" title="工作台设置">
            <span class="avatar">我</span>
            <span class="user-meta">
              <b>工作台设置</b>
              <small>${STATE.settings?.llm?.has_api_key ? esc(STATE.settings.llm.model || "模型已配置") : "点击配置数据源与模型"}</small>
            </span>
          </button>
          <button class="icon-btn" data-action="start-tour" title="功能导览">${ICONS.compass}</button>
          <button class="icon-btn" data-action="open-onboarding" title="系统配置">${ICONS.settings}</button>
          <button class="icon-btn" data-action="reset-demo" title="重置数据">${ICONS.reset}</button>
        </div>
      </aside>
    `;
  }

  // ===================== RENDER: TOP WORKSPACE BAR =====================
  function renderTopbar() {
    const p = getAllPeriods().find((x) => x.key === STATE.periodKey) || PERIODS[0];
    let code = "首页";
    let title = "工作汇报台";
    if (STATE.view === "task" && STATE.report) {
      code = p.code;
      title = p.custom ? p.title : STATE.report.title;
    } else if (STATE.view === "inbox") {
      code = "动态";
      title = "动态收件箱";
    } else if (STATE.view === "dashboard") {
      code = "总览";
      title = "项目总览";
    } else if (STATE.view === "connectors") {
      code = "采集";
      title = "数据源与同步";
    } else if (STATE.view === "memory") {
      code = "检索";
      title = "历史记录检索";
    }

    const isTask = STATE.view === "task";
    const curStage = STAGES[Math.min(STATE.step, 4) - 1];

    return `
      <header class="topbar">
        <div class="tb-left">
          ${STATE.sidebarCollapsed ? `<button class="icon-btn" data-action="toggle-sidebar" title="展开侧边栏">${ICONS.sidebar}</button>` : ""}
          <div class="tb-title-wrap">
            <span class="tb-code">${esc(code)}</span>
            <span class="tb-title">${esc(title)}</span>
          </div>
        </div>

        ${isTask ? `
          <div class="tb-center">
            <button class="steps-pill ${STATE.popover === "steps" ? "open" : ""}" data-action="toggle-popover" data-pop="steps">
              <span class="steps-pill-ring ${STATE.isThinking ? "spin" : STATE.step >= 4 ? "done" : ""}"></span>
              <span>进度 ${STATE.step}/4 · ${curStage.short}</span>
              ${ICONS.chevronDown}
            </button>
            ${STATE.popover === "steps" ? `
              <div class="popover">
                <div class="pop-head"><b>当前步骤</b></div>
                ${STAGES.map((st) => {
                  const done = st.id < STATE.step || (st.id === 4 && STATE.step === 4);
                  const cur = st.id === STATE.step && !done;
                  return `
                    <button class="pop-item ${cur ? "active" : ""}" data-action="jump-stage" data-stage="${st.id}">
                      <span style="width:20px;height:20px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;${done ? "background:var(--brand);color:#fff;" : cur ? "border:2px solid var(--brand);color:var(--brand);" : "border:1.5px solid var(--border-strong);color:var(--text-muted);"}">${done ? "✓" : st.id}</span>
                      <span style="flex:1;">${st.title}</span>
                    </button>
                  `;
                }).join("")}
              </div>
            ` : ""}
          </div>
        ` : ""}

        <div class="tb-right" data-tour="export-bar">
          ${isTask ? `
            <div class="copy-menu-wrap">
              <button class="tb-btn" data-action="toggle-popover" data-pop="copy">${ICONS.copy} <span>复制周报</span> ${ICONS.chevronDown}</button>
              ${STATE.popover === "copy" ? `
                <div class="popover" style="min-width:190px;">
                  <button class="pop-item" data-action="copy-report" data-fmt="rich">${ICONS.copy} <span>复制富文本</span></button>
                  <button class="pop-item" data-action="copy-report" data-fmt="markdown">${ICONS.fileText} <span>复制 Markdown</span></button>
                  <button class="pop-item" data-action="copy-report" data-fmt="plain">${ICONS.qa} <span>复制纯文本</span></button>
                </div>
              ` : ""}
            </div>
            <div class="copy-menu-wrap">
              <button class="tb-btn" data-action="toggle-popover" data-pop="export">${ICONS.download} <span>导出</span> ${ICONS.chevronDown}</button>
              ${STATE.popover === "export" ? `
                <div class="popover" style="min-width:195px;">
                  <a class="pop-item" href="/api/report/export?format=html">${ICONS.globe} <span>可视化 HTML</span></a>
                  <a class="pop-item" href="/api/report/export?format=word">${ICONS.fileText} <span>Word 文档 (.doc)</span></a>
                  <a class="pop-item" href="/api/report/export?format=excel">${ICONS.table} <span>Excel 表格 (.csv)</span></a>
                  <a class="pop-item" href="/api/report/export?format=markdown">${ICONS.kb} <span>Markdown (.md)</span></a>
                  <button class="pop-item" data-action="print-report">${ICONS.download} <span>打印 / PDF</span></button>
                </div>
              ` : ""}
            </div>
            <button class="tb-btn ${STATE.artifactOpen ? "active" : ""}" data-action="toggle-artifact">
              ${ICONS.panelRight}
              <span>报告</span>
            </button>
            ${STATE.artifactOpen ? `<button class="icon-btn" data-action="toggle-artifact-full" title="${STATE.artifactFull ? "恢复双栏" : "全屏预览"}">${ICONS.expand}</button>` : ""}
          ` : `
            <button class="tb-btn primary" data-action="select-period" data-period="week">
              <span>进入本周周报</span>
            </button>
          `}
        </div>
      </header>
    `;
  }

  // ===================== RENDER: WELCOME SCREEN =====================
  function renderWelcome() {
    const cnt = STATE.report ? STATE.report.cards.length : 0;
    const sub = cnt > 0
      ? `本周已有 ${cnt} 条工作记录，可直接打开汇总，或触发实时抓取更新。`
      : "当前尚未抓取本地数据。可先配置数据源，或点击本周周报触发实时抓取。";
    return `
      <div class="welcome-wrap">
        <div class="welcome-box">
          <h1 class="welcome-title">准备整理哪份汇报？</h1>
          <p class="welcome-sub">${sub}</p>

          <div class="welcome-cards">
            <button class="w-card featured" data-action="select-period" data-period="week">
              <div class="w-card-top">
                <span class="w-card-icon">${ICONS.dashboard}</span>
                <span class="w-card-tag">实时抓取</span>
              </div>
              <h3>本周周报</h3>
              <p>实时拉取 POPO、本地文件夹增量与手动速记，自动汇总生成可导出周报。</p>
              <span class="w-card-cta">打开并抓取 ${ICONS.arrowRight}</span>
            </button>

            <button class="w-card" data-action="select-period" data-period="two_months">
              <div class="w-card-top">
                <span class="w-card-icon blue">${ICONS.layers}</span>
                <span class="tag blue">跨月</span>
              </div>
              <h3>跨 2 个月复盘</h3>
              <p>按起止日期拉取近 60 天沉淀的全部项目记录、交付物与原始出处。</p>
              <span class="w-card-cta" style="color:var(--jp-blue);">查看复盘 ${ICONS.arrowRight}</span>
            </button>

            <button class="w-card" data-action="go-view" data-view="connectors">
              <div class="w-card-top">
                <span class="w-card-icon purple">${ICONS.kb}</span>
                <span class="tag" style="background:var(--purple-soft);color:var(--purple);border-color:var(--purple-border);">配置</span>
              </div>
              <h3>数据源与本地同步</h3>
              <p>配置 POPO CLI、本地工作文件夹增量扫描、微信导出目录与浏览器历史。</p>
              <span class="w-card-cta" style="color:var(--purple);">管理数据源 ${ICONS.arrowRight}</span>
            </button>
          </div>

          <div style="width:100%;max-width:760px;">
            ${renderComposerBox(true)}
          </div>
        </div>
      </div>
    `;
  }

  // ===================== RENDER: COMPOSER & QUICK PILLS =====================
  function renderQuickPills() {
    const pills = [
      { label: "总结本周工作内容", action: "quick-text", text: "总结本周工作内容" },
      { label: "实时抓取 POPO", action: "run-popo-sync-chat" },
      { label: "扫描本地文件夹", action: "quick-sync-kb" },
      { label: "管理数据源", action: "go-view", view: "connectors" },
    ];
    return `
      <div class="quick-pills">
        ${pills.map((p) => `<button class="q-pill" data-action="${p.action}" ${p.text ? `data-text="${esc(p.text)}"` : ""} ${p.view ? `data-view="${esc(p.view)}"` : ""} ${STATE.isThinking ? "disabled" : ""}>${esc(p.label)}</button>`).join("")}
      </div>
    `;
  }

  function getSlashMenuItems() {
    if (!STATE.slashMenu) return [];
    const q = (STATE.slashMenu.query || "").toLowerCase();
    if (STATE.slashMenu.type === "slash") {
      return SLASH_COMMANDS.filter((c) => !q || c.cmd.includes(q) || c.label.toLowerCase().includes(q));
    }
    const entList = STATE.entities.length ? STATE.entities : (STATE.report?.cards || []).map((c) => ({ name: c.entity_name }));
    return entList
      .filter((e) => !q || e.name.toLowerCase().includes(q))
      .slice(0, 8)
      .map((e) => ({ cmd: `@${e.name}`, label: e.name, desc: "引用项目", insert: `【${e.name}】` }));
  }

  function renderComposerBox(isWelcome) {
    const activeSkills = STATE.skills.filter((s) => s.active).length;
    const entList = STATE.entities.length ? STATE.entities : (STATE.report?.cards || []).map((c) => ({ name: c.entity_name }));
    const menuItems = getSlashMenuItems();
    return `
      <div class="composer-box" data-tour="composer">
        ${STATE.slashMenu && menuItems.length ? `
          <div class="cmd-menu" id="slash-menu">
            ${menuItems.map((it, i) => `
              <button class="cmd-item ${i === STATE.slashMenu.idx ? "selected" : ""}" data-action="pick-slash" data-idx="${i}">
                <span class="cmd-item-l"><span>${esc(it.label)}</span></span>
                <span class="cmd-item-desc">${esc(it.desc || it.cmd)}</span>
              </button>
            `).join("")}
          </div>
        ` : ""}
        ${STATE.attachments.length ? `
          <div class="composer-chips">
            ${STATE.attachments.map((a) => `
              <span class="attach-chip">
                ${ICONS.qa}
                <span>${esc(a.label)}</span>
                <button class="attach-chip-x" data-action="remove-attachment" data-aid="${esc(a.id)}" title="移除">${ICONS.close}</button>
              </span>
            `).join("")}
          </div>
        ` : ""}
        <textarea id="composer-input" class="composer-input" rows="${isWelcome ? 2 : 1}" placeholder="输入进展、粘贴微信群聊，或输入 / 调出快捷指令…">${esc(STATE.composerText)}</textarea>
        <div class="composer-bar">
          <div class="composer-tools">
            <button class="c-tool ${STATE.recording ? "recording" : ""}" data-action="toggle-voice">
              ${STATE.recording ? '<span class="voice-wave"><i></i><i></i><i></i></span> 停止录音' : `${ICONS.mic} 语音输入`}
            </button>
            <button class="c-tool" data-action="quick-sync-kb">${ICONS.kb} 同步本地文档</button>
            <button class="c-tool ${STATE.popover === "skills" ? "active" : ""}" data-action="toggle-popover" data-pop="skills">${ICONS.bolt} 写作规则 ${activeSkills}</button>
            <button class="c-tool ${STATE.popover === "mentions" ? "active" : ""}" data-action="toggle-popover" data-pop="mentions">${ICONS.at} 引用项目</button>

            ${STATE.popover === "skills" ? `
              <div class="popover up-align" style="min-width:270px;">
                <div class="pop-head"><b>写作与排版规则</b></div>
                ${STATE.skills.map((sk) => `
                  <button class="pop-item ${sk.active ? "active" : ""}" data-action="toggle-skill" data-sid="${sk.id}">
                    <div style="flex:1;">
                      <div style="font-weight:600;">${sk.name}</div>
                      <div style="font-size:11px;color:var(--text-muted);">${sk.desc}</div>
                    </div>
                    <span class="tag ${sk.active ? "green" : ""}">${sk.active ? "开启" : "关闭"}</span>
                  </button>
                `).join("")}
              </div>
            ` : ""}

            ${STATE.popover === "mentions" ? `
              <div class="popover up-align" style="min-width:240px;left:120px;">
                <div class="pop-head"><b>引用项目</b></div>
                ${entList.slice(0, 8).map((e) => `
                  <button class="pop-item" data-action="insert-mention" data-val="【${esc(e.name)}】">
                    <span style="font-weight:600;color:var(--brand-deep);">【${esc(e.name)}】</span>
                  </button>
                `).join("")}
              </div>
            ` : ""}
          </div>
          <button class="send-btn" data-action="send-chat" title="发送" ${STATE.isThinking ? "disabled" : ""}>${ICONS.send}</button>
        </div>
      </div>
    `;
  }

  // ===================== RENDER: CENTER CHAT PANE =====================
  function renderStep1Card() {
    const rep = STATE.report;
    if (!rep) return "";
    const isActive = STATE.step === 1;
    return `
      <div class="step-card ${isActive ? "active-focus" : ""}">
        <div class="sc-head">
          <div class="sc-head-title">
            <h4>实时抓取与本期侧重</h4>
            <p>${esc(rep.start_date)} ～ ${esc(rep.end_date)}</p>
          </div>
          <span class="sc-step-badge ${rep.cards.length > 0 ? "done" : ""}">${rep.cards.length > 0 ? `${rep.cards.length} 项记录` : "待抓取"}</span>
        </div>
        <div class="sc-body">
          <div class="kv-list">
            <div class="kv-row">
              <span class="kv-label">已收录项目</span>
              <div class="kv-val">
                ${rep.cards.length ? rep.cards.map((c) => `<span class="tag green">${esc(c.entity_name)}</span>`).join("") : '<span style="color:var(--text-muted);font-size:12px;">暂无真实记录，请先触发实时抓取或直接输入进展</span>'}
              </div>
            </div>
            <div class="kv-row">
              <span class="kv-label">汇报对象</span>
              <div class="kv-val">
                <div class="aud-pills">
                  <button class="aud-pill ${STATE.audienceMode === "standard" ? "active" : ""}" data-action="set-audience" data-aud="standard">直属上级</button>
                  <button class="aud-pill ${STATE.audienceMode === "executive" ? "active" : ""}" data-action="set-audience" data-aud="executive">部门总监</button>
                  <button class="aud-pill ${STATE.audienceMode === "review" ? "active" : ""}" data-action="set-audience" data-aud="review">阶段复盘</button>
                </div>
              </div>
            </div>
            <div class="kv-row">
              <span class="kv-label">汇报侧重</span>
              <div class="kv-val">
                <input id="inline-brief-input" value="${esc(rep.brief_text || "")}" placeholder="输入领导关注重点，如具体项目名或关键词" style="flex:1;min-width:160px;height:28px;border:1px solid var(--border-strong);border-radius:6px;padding:0 8px;font-size:12px;outline:none;" />
                <button class="btn secondary sm" data-action="apply-brief">重排</button>
              </div>
            </div>
          </div>
        </div>
        <div class="sc-foot">
          <button class="btn secondary sm" data-action="go-view" data-view="connectors">${ICONS.kb} 配置数据源</button>
          <button class="btn primary sm" data-action="quick-text" data-text="总结本周工作内容" ${STATE.isThinking ? "disabled" : ""}>
            实时抓取并汇总本期工作 →
          </button>
        </div>
      </div>
    `;
  }

  function renderChatPane() {
    return `
      <section class="chat-pane ${STATE.artifactFull ? "hidden-for-full" : ""}">
        <div class="chat-scroll" id="chat-scroll">
          <div class="chat-inner" id="chat-inner">
            ${STATE.messages.map((m, idx) => {
              if (m.role === "user") {
                return `
                  <div class="msg user">
                    <span class="msg-avatar user">我</span>
                    <div class="msg-col">
                      <div class="msg-meta"><span>${m.time}</span><b>我</b></div>
                      <div class="msg-bubble">${esc(m.text)}</div>
                    </div>
                  </div>
                `;
              }
              return `
                <div class="msg ai">
                  <span class="msg-avatar ai">报</span>
                  <div class="msg-col">
                    <div class="msg-meta">
                      <b>汇报助手</b>
                      <span>${m.time}</span>
                    </div>
                    ${m.trace ? `
                      <div class="trace-box">
                        ${m.trace.running ? '<div class="trace-progress-bar"><div class="trace-progress-fill"></div></div>' : ""}
                        <button class="trace-head" data-action="toggle-trace" data-mid="${m.id}">
                          <span class="trace-head-left">
                            ${m.trace.running ? '<span class="trace-spinner"></span>' : '<span class="trace-check">✓</span>'}
                            <span>${esc(m.trace.label)}</span>
                          </span>
                          <span style="display:inline-flex;align-items:center;gap:6px;">
                            <span class="trace-time" id="trace-dur-${m.id}">${m.trace.duration} · ${m.trace.steps.length} 步</span>
                            ${m.trace.open ? ICONS.chevronDown : ICONS.chevronRight}
                          </span>
                        </button>
                        ${m.trace.open ? `
                          <div class="trace-body" id="trace-body-${m.id}">
                            ${m.trace.steps.map((st) => `
                              <div class="trace-step">
                                <span class="trace-step-status">${m.trace.running ? "" : "✓"}</span>
                                <span class="trace-tool">${st.tool}</span>
                                <span class="trace-detail">${st.text}</span>
                              </div>
                            `).join("")}
                          </div>
                        ` : ""}
                      </div>
                    ` : ""}
                    ${m.text ? `<div class="msg-bubble"><p>${formatMd(m.text)}</p></div>` : ""}
                    ${m.diff ? `
                      <div class="diff-strip">
                        <strong>${esc(m.diff.entity)}</strong> · ${esc(m.diff.field)}：
                        <span class="diff-before">${esc(m.diff.before)}</span> →
                        <span class="diff-after">${esc(m.diff.after)}</span>
                      </div>
                    ` : ""}
                    ${m.options && m.options.length ? `
                      <div class="opt-row">
                        ${m.options.map((o, oIdx) => `<button class="opt-pill" data-action="pick-opt" data-midx="${idx}" data-oidx="${oIdx}">${esc(o.label)}</button>`).join("")}
                      </div>
                    ` : ""}
                    ${(m.highlightEntityId || (m.canUndo && m.feedbackId) || m.needPopoLogin) ? `
                      <div class="opt-row">
                        ${m.needPopoLogin ? `<button class="btn primary sm" data-action="run-popo-login">一键登录 POPO</button><button class="btn secondary sm" data-action="go-view" data-view="connectors">配置本地文件夹</button>` : ""}
                        ${m.highlightEntityId ? `<button class="btn secondary sm" data-action="locate-card" data-eid="${esc(m.highlightEntityId)}">定位到右侧卡片 →</button>` : ""}
                        ${m.canUndo && m.feedbackId ? `<button class="btn ghost sm" data-action="undo-feedback" data-fid="${m.feedbackId}">撤销这次修改</button>` : ""}
                      </div>
                    ` : ""}
                    ${m.cardType === "step1" ? renderStep1Card() : ""}
                  </div>
                </div>
              `;
            }).join("")}
          </div>
        </div>
        <div class="composer-area">
          <div class="composer-inner">
            ${renderQuickPills()}
            ${renderComposerBox(false)}
          </div>
        </div>
      </section>
    `;
  }

  // ===================== RENDER: RIGHT ARTIFACT CANVAS =====================
  function renderJapaneseReportTab() {
    const rep = STATE.report;
    if (!rep) return '<div class="jp-sheet">加载中…</div>';
    const m = rep.metrics;
    const ck = rep.checker;

    const stripsHtml = rep.cards
      .map((c) => `
        <div class="jp-strip ${STATE.highlightEntityId === c.entity_id ? "just-updated" : ""}" data-action="locate-card" data-eid="${esc(c.entity_id)}">
          <div class="jp-strip-left">
            <span class="jp-strip-num">${String(c.index).padStart(2, "0")}</span>
            <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(c.entity_name)}</span>
          </div>
          <div class="jp-strip-right">
            <span class="jp-strip-tag">${esc(c.entity_status)}</span>
            <span class="jp-strip-text">${esc(c.summary || c.facts.split("；")[0])}</span>
          </div>
        </div>
      `)
      .join("");

    const doneChips = [];
    (rep.carryover || []).forEach((co) => {
      if (co.state === "已兑现") doneChips.push(`${co.entity_name} · 已兑现`);
    });
    rep.cards.forEach((c) => {
      if (!c.open_items.length && doneChips.length < 5) doneChips.push(c.entity_name);
    });
    const openChips = [];
    rep.cards.forEach((c) => {
      c.open_items.forEach((rk) => openChips.push(`${c.entity_name}：${rk.slice(0, 22)}${rk.length > 22 ? "…" : ""}`));
    });

    const cardsHtml = rep.cards.length
      ? rep.cards
          .map((c) => {
            const isHi = STATE.highlightEntityId === c.entity_id;
            const isEditing = STATE.editingEntityId === c.entity_id;
            const isCommenting = STATE.commentEntityId === c.entity_id;
            const caution = c.open_items.length
              ? `<div class="jp-caution"><b>未闭环</b>${c.open_items.map(esc).join(" · ")}</div>`
              : "";
            const subList = (c.sub_progress || []).length
              ? `<ul class="jp-sub-list">${c.sub_progress
                  .map(
                    (sp) =>
                      `<li><span class="jp-sub-tag ${sp.tag === "交付" ? "deliv" : sp.tag === "会议" ? "meet" : "prog"}">${esc(sp.tag)}</span><span>${esc(sp.text)}</span></li>`
                  )
                  .join("")}</ul>`
              : `<div class="jp-muted-line">${esc(c.facts)}</div>`;
            const nextListHtml = (c.next_steps || []).length
              ? `<ol class="jp-next-list">${c.next_steps.map((ns) => `<li>${esc(ns)}</li>`).join("")}</ol>`
              : `<span class="jp-muted-line">${esc(c.next_step)}</span>`;
            const summaryHtml = isEditing
              ? `
                <div class="jp-inline-edit-wrap">
                  <textarea id="inline-card-editor" class="jp-inline-textarea">${esc(STATE.editingDraft)}</textarea>
                  <div class="jp-inline-actions">
                    <button class="btn primary sm" data-action="save-card-edit" data-eid="${esc(c.entity_id)}" data-name="${esc(c.entity_name)}">保存</button>
                    <button class="btn secondary sm" data-action="cancel-card-edit">取消</button>
                  </div>
                </div>
              `
              : `<span class="jp-summary-text jp-summary-editable" data-action="start-card-edit" data-eid="${esc(c.entity_id)}">${esc(c.summary || c.facts)}</span>`;

            const isExec = STATE.audienceMode === "executive";
            return `
              <article class="jp-card ${c.brief_matched ? "brief-hit" : ""} ${isHi ? "just-updated" : ""} ${isEditing ? "editing" : ""}" id="card-${esc(c.entity_id)}" data-entity-id="${esc(c.entity_id)}" data-entity-name="${esc(c.entity_name)}" draggable="${isEditing ? "false" : "true"}">
                <div class="jp-card-head">
                  <div class="jp-card-title">
                    <span class="drag-grip" title="拖拽排序">${ICONS.grip}</span>
                    <span class="jp-num">${c.index}</span>
                    <h4>${esc(c.entity_name)}</h4>
                    <span class="jp-status-pill">${esc(c.status_line)}</span>
                    ${c.brief_matched ? '<span class="tag pink" style="padding:0 6px;font-size:10px;">重点</span>' : ""}
                  </div>
                  <div class="jp-card-tools">
                    <button class="jp-tool-btn" data-action="start-card-edit" data-eid="${esc(c.entity_id)}">${ICONS.edit} 编辑</button>
                    <button class="jp-tool-btn" data-action="toggle-card-comment" data-eid="${esc(c.entity_id)}">${ICONS.comment} 批注</button>
                    <button class="jp-tool-btn" data-action="card-pin" data-eid="${esc(c.entity_id)}" data-name="${esc(c.entity_name)}">置顶</button>
                    <button class="jp-tool-btn" data-action="card-condense" data-eid="${esc(c.entity_id)}" data-name="${esc(c.entity_name)}">精简</button>
                    <button class="jp-tool-btn" data-action="card-hide" data-eid="${esc(c.entity_id)}" data-name="${esc(c.entity_name)}">隐藏</button>
                    ${c.open_items.length ? `<button class="jp-tool-btn" data-action="card-close" data-eid="${esc(c.entity_id)}" data-name="${esc(c.entity_name)}">闭环</button>` : ""}
                  </div>
                </div>
                <div class="jp-kv"><span class="jp-k blue">整体进展</span><div class="jp-kv-body">${summaryHtml}</div></div>
                ${isExec ? "" : `<div class="jp-kv"><span class="jp-k">子进展</span><div class="jp-kv-body">${subList}</div></div>`}
                <div class="jp-kv"><span class="jp-k next">下一步</span><div class="jp-kv-body">${nextListHtml}</div></div>
                ${caution}
                ${isCommenting ? `
                  <div class="jp-comment-bar">
                    <input id="card-comment-input" class="jp-comment-input" value="${esc(STATE.commentDraft)}" placeholder="输入修改要求，例如：压缩成两句话、突出交付成果…" />
                    <button class="btn primary sm" data-action="submit-card-comment" data-eid="${esc(c.entity_id)}" data-name="${esc(c.entity_name)}">提交</button>
                    <button class="btn secondary sm" data-action="toggle-card-comment" data-eid="${esc(c.entity_id)}">取消</button>
                  </div>
                ` : ""}
                <div class="jp-ev-trigger">
                  <button class="jp-ev-btn" data-action="open-evidence" data-eid="${esc(c.entity_id)}">
                    ${ICONS.paperclip}
                    <span>${c.evidence_total} 条证据</span>
                  </button>
                </div>
              </article>
            `;
          })
          .join("")
      : `<div class="empty-guide">
           <span class="empty-guide-icon">${ICONS.fileText}</span>
           <h4>当前周期暂无记录</h4>
           ${!(rep.llm && rep.llm.configured) ? `<p style="font-size:12.5px;color:#b45309;font-weight:600;margin:4px 0 8px;">提示：建议先接入大模型 API 作为智能分析引擎，否则汇总仅为纯规则处理。</p>` : ""}
           <div class="empty-guide-actions">
             <button class="btn primary sm" data-action="quick-text" data-text="总结本周工作内容">实时抓取本期工作</button>
             <button class="btn secondary sm" data-action="go-view" data-view="connectors">配置大模型与数据源</button>
           </div>
         </div>`;

    const stepsHtml = rep.next_plans.length
      ? rep.next_plans
          .map((p, i) => `<div class="jp-step"><span class="jp-step-n">${i + 1}</span><div><strong>${esc(p.entity_name)}</strong>：${esc(p.plan)}</div></div>`)
          .join("")
      : `<div style="font-size:12.5px;color:var(--text-muted);">暂无待推进下步计划</div>`;

    return `
      <div class="jp-sheet">
        <header class="jp-top-row">
          <div>
            <div class="jp-ribbon-wrap">
              <span class="jp-ribbon"><span>${esc(rep.start_date)} ～ ${esc(rep.end_date)}</span></span>
              <span class="jp-sub-pill tabular">${rep.span_days} 天 · ${m.total_events} 条记录</span>
            </div>
            <h2 class="jp-title">${esc(rep.title)}</h2>
          </div>
          <div class="jp-stamp" data-action="focus-artifact" data-tab="checker" title="数据核验">
            <small>数据核验</small>
            <span>${ck.passed_all ? "OK" : "待查"}</span>
          </div>
        </header>

        ${!(rep.llm && rep.llm.configured) ? `
          <div style="margin-bottom:10px;padding:10px 12px;border-radius:8px;background:#fffbeb;border:1px solid #f59e0b;color:#92400e;font-size:12px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
            <span><strong>未接入大模型：</strong>当前抓取与汇总仅为纯 Python 脚本规则处理，无 AI 智能分析效果。请先完成大模型初始化配置。</span>
            <button class="btn primary sm" data-action="go-view" data-view="connectors">去配置大模型</button>
          </div>
        ` : ""}

        <div class="jp-yellow-bar tabular">
          <span>本期 ${m.active_entities} 项工作 · ${m.deliverables} 项交付 · ${m.meetings} 场会议演示 · <span class="hl-pink">${m.open_risks} 项待闭环</span></span>
          ${rep.brief_text ? `<span class="tag pink">侧重：${esc(rep.brief_text)}</span>` : ""}
        </div>

        ${stripsHtml ? `<div class="jp-strips">${stripsHtml}</div>` : ""}

        <div class="jp-compare">
          <div class="jp-cmp-blue">
            <div class="jp-cmp-head">已推进 / 计划兑现</div>
            <div class="jp-chips">${(doneChips.length ? doneChips : ["各项按节奏推进"]).map((t) => `<span class="jp-chip">${esc(t)}</span>`).join("")}</div>
          </div>
          <div class="jp-cmp-pink">
            <div class="jp-cmp-head">未闭环 · ${m.open_risks}</div>
            <div class="jp-chips">${(openChips.length ? openChips : ["暂无未闭环项"]).map((t) => `<span class="jp-chip">${esc(t)}</span>`).join("")}</div>
          </div>
        </div>

        ${STATE.audienceMode === "review" && (rep.carryover || []).length ? `
          <div class="jp-sec"><span class="jp-cap">计划核对</span><h3>上期计划兑现</h3></div>
          <div class="jp-carryover-box">
            ${rep.carryover.map((co) => `
              <div class="jp-carryover-row">
                <div><strong>${esc(co.entity_name)}</strong>：${esc(co.plan)}</div>
                <span class="tag ${co.state === "已兑现" ? "green" : "amber"}">${esc(co.state)}</span>
              </div>
            `).join("")}
          </div>
        ` : ""}

        <div class="jp-sec"><span class="jp-cap">分项明细</span><h3>进展与出处</h3></div>
        <div class="jp-cards">${cardsHtml}</div>

        <div class="jp-sec"><span class="jp-cap">下期安排</span><h3>待推进计划</h3></div>
        <div class="jp-steps">${stepsHtml}</div>
      </div>
    `;
  }

  function renderSourcesTab() {
    const rep = STATE.report;
    if (!rep) return "";
    const allEvents = [];
    rep.cards.forEach((c) => {
      c.evidence.timeline.forEach((t) => {
        allEvents.push({ entity: c.entity_name, ...t });
      });
    });
    allEvents.sort((a, b) => b.date.localeCompare(a.date));
    const sources = ["全部", ...Array.from(new Set(allEvents.map((e) => e.source)))];
    const filtered = allEvents.filter((e) => STATE.sourceFilter === "全部" || e.source === STATE.sourceFilter);

    return `
      <div class="topo-box">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;gap:8px;flex-wrap:wrap;">
          <b style="font-size:13.5px;">采集来源</b>
          <button class="btn secondary sm" data-action="go-view" data-view="connectors">管理数据源 →</button>
        </div>
        <div class="topo-grid">
          <div class="topo-root">时间链路库<small>${allEvents.length} 条记录</small></div>
          <div style="text-align:center;color:var(--brand);font-weight:800;">←</div>
          <div class="topo-branches">
            <div class="topo-node ${STATE.sourceFilter.includes("POPO") ? "active" : ""}" data-action="filter-source" data-src="POPO 群消息">
              <b>IM 通道</b><small>POPO · 钉钉 · 飞书 · 企微</small>
            </div>
            <div class="topo-node ${STATE.sourceFilter === "本地知识库" ? "active" : ""}" data-action="filter-source" data-src="本地知识库">
              <b>本地文档</b><small>增量扫描</small>
            </div>
            <div class="topo-node ${STATE.sourceFilter === "微信通道" ? "active" : ""}" data-action="filter-source" data-src="微信通道">
              <b>微信通道</b><small>导出目录与群聊粘贴</small>
            </div>
            <div class="topo-node ${STATE.sourceFilter === "速记回填" ? "active" : ""}" data-action="filter-source" data-src="速记回填">
              <b>速记回填</b><small>文字与语音录入</small>
            </div>
          </div>
        </div>
      </div>

      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
        ${sources.map((s) => `<button class="opt-pill" style="${STATE.sourceFilter === s ? "background:var(--brand);color:#fff;" : ""}" data-action="filter-source" data-src="${esc(s)}">${esc(s)}</button>`).join("")}
      </div>

      <div class="card-panel" style="padding:12px 14px;">
        <table class="data-table">
          <thead><tr><th>时间</th><th>工作线</th><th>来源</th><th>事实摘录</th></tr></thead>
          <tbody>
            ${filtered.map((ev) => `
              <tr>
                <td style="font-family:var(--font-mono);white-space:nowrap;">${esc(ev.date)}</td>
                <td><b>${esc(ev.entity)}</b></td>
                <td><span class="tag green">${esc(ev.source)}</span></td>
                <td>${esc(ev.text)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;
  }

  function renderCheckerTab() {
    const ck = STATE.report?.checker || { passed_count: 4, total_count: 4, checks: [] };
    return `
      <div class="card-panel">
        <div class="card-panel-head">
          <div>
            <h3>数据核验 · ${ck.passed_count}/${ck.total_count}</h3>
          </div>
          <span class="tag green">${ck.passed_all ? "全部通过" : "有待处理项"}</span>
        </div>
        <div style="display:flex;flex-direction:column;gap:9px;">
          ${ck.checks.map((c) => `
            <div style="padding:10px 12px;border-radius:9px;border:1px solid ${c.passed ? "var(--brand-border)" : "var(--jp-pink-border)"};background:${c.passed ? "var(--brand-tint)" : "var(--jp-pink-soft)"};">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:3px;">
                <b style="font-size:13px;">${esc(c.label)}</b>
                <span class="tag ${c.passed ? "green" : "pink"}">${c.passed ? "通过" : "待处理"}</span>
              </div>
              <div style="font-size:12px;color:var(--text-sub);">${esc(c.detail)}</div>
            </div>
          `).join("")}
        </div>
      </div>
    `;
  }

  function renderDiffTab() {
    if (!STATE.diffs.length) {
      return `
        <div class="empty-guide">
          <span class="empty-guide-icon">${ICONS.diff}</span>
          <h4>暂无变更记录</h4>
        </div>
      `;
    }
    return `
      <div class="diff-list">
        ${STATE.diffs.map((d) => `
          <div class="diff-card">
            <div class="diff-card-head">
              <div>
                <b style="font-size:13px;">${esc(d.entity)}</b>
                <span class="tag" style="margin-left:6px;">${esc(d.field)}</span>
              </div>
              <div style="display:flex;align-items:center;gap:6px;">
                <span style="font-size:11px;color:var(--text-muted);">${esc(d.time)}</span>
                ${d.canUndo && d.feedbackId ? `<button class="btn secondary sm" data-action="undo-feedback" data-fid="${d.feedbackId}">${ICONS.undo} 撤销</button>` : ""}
              </div>
            </div>
            ${d.before ? `<div class="diff-del">${esc(d.before)}</div>` : ""}
            ${d.after ? `<div class="diff-add">${esc(d.after)}</div>` : ""}
          </div>
        `).join("")}
      </div>
    `;
  }

  function renderEvidenceDrawer() {
    if (!STATE.evidenceEntityId || !STATE.report) return "";
    const card = STATE.report.cards.find((c) => c.entity_id === STATE.evidenceEntityId);
    if (!card) return "";
    const tl = card.evidence.timeline || [];
    const raw = card.evidence.raw_records || [];
    const dat = card.evidence.data_records || [];
    return `
      <div class="ev-backdrop" data-action="close-evidence" data-backdrop="1">
        <div class="ev-drawer">
          <div class="ev-drawer-head">
            <h4>${esc(card.entity_name)} · 证据溯源</h4>
            <button class="icon-btn" data-action="close-evidence" title="关闭">${ICONS.close}</button>
          </div>
          <div class="ev-drawer-body" id="ev-drawer-body">
            <div class="ev-section">
              <div class="ev-section-head"><span>过程时间线</span><span class="tag green tabular">${tl.length}</span></div>
              ${tl.length ? `<ul class="ev-list">${tl.map((t) => `<li><code>${esc(t.date)}</code><span class="tag" style="margin-right:5px;">${esc(t.type)}</span>${esc(t.text)}</li>`).join("")}</ul>` : '<div style="font-size:12px;color:var(--text-muted);">暂无记录</div>'}
            </div>
            <div class="ev-section">
              <div class="ev-section-head"><span>原始记录</span><span class="tag blue tabular">${raw.length}</span></div>
              ${raw.length ? `<ul class="ev-list">${raw.map((r) => `<li><code>${esc(r.date)}</code><strong>${esc(r.actor)}</strong> · ${esc(r.source_ref)}：${esc(r.excerpt)}</li>`).join("")}</ul>` : '<div style="font-size:12px;color:var(--text-muted);">暂无记录</div>'}
            </div>
            <div class="ev-section">
              <div class="ev-section-head"><span>文件与数据记录</span><span class="tag tabular">${dat.length}</span></div>
              ${dat.length ? `<ul class="ev-list">${dat.map((d) => `<li><code>${esc(d.date)}</code>${esc(d.source_ref)}：${esc(d.excerpt)}</li>`).join("")}</ul>` : '<div style="font-size:12px;color:var(--text-muted);">暂无记录</div>'}
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function renderArtifactPane() {
    if (!STATE.artifactOpen) return "";
    const ckOk = STATE.report?.checker?.passed_all;
    const widthStyle = STATE.artifactFull ? "" : `style="width:${STATE.artifactWidthPct}%;"`;
    return `
      ${STATE.artifactFull ? "" : '<div class="split-resizer" id="split-resizer" title="拖拽调整宽度，双击恢复默认"></div>'}
      <section class="artifact-pane ${STATE.artifactFull ? "fullscreen" : ""}" ${widthStyle} data-tour="report-canvas">
        <div class="art-head">
          <div class="art-tabs">
            <button class="art-tab ${STATE.artifactTab === "report" ? "active" : ""}" data-action="focus-artifact" data-tab="report">
              <span class="art-dot"></span><span>实时报告</span>
            </button>
            <button class="art-tab ${STATE.artifactTab === "diff" ? "active" : ""}" data-action="focus-artifact" data-tab="diff">
              <span>变更</span>${STATE.diffs.length ? `<span class="art-tab-badge">${STATE.diffs.length}</span>` : ""}
            </button>
            <button class="art-tab ${STATE.artifactTab === "sources" ? "active" : ""}" data-action="focus-artifact" data-tab="sources">
              <span>原始素材</span>
            </button>
            <button class="art-tab ${STATE.artifactTab === "checker" ? "active" : ""}" data-action="focus-artifact" data-tab="checker">
              <span class="art-dot ${ckOk ? "" : "pink"}"></span><span>数据核验</span>
            </button>
          </div>
          <div class="art-head-right">
            ${STATE.artifactTab === "report" ? `
              <div class="aud-seg">
                <button class="aud-btn ${STATE.audienceMode === "standard" ? "active" : ""}" data-action="set-audience" data-aud="standard">标准</button>
                <button class="aud-btn ${STATE.audienceMode === "executive" ? "active" : ""}" data-action="set-audience" data-aud="executive">一页纸</button>
                <button class="aud-btn ${STATE.audienceMode === "review" ? "active" : ""}" data-action="set-audience" data-aud="review">复盘</button>
              </div>
            ` : ""}
            <button class="icon-btn" data-action="toggle-artifact" title="收起右侧报告">${ICONS.close}</button>
          </div>
        </div>
        <div class="art-body" id="art-body">
          ${STATE.artifactTab === "report"
            ? renderJapaneseReportTab()
            : STATE.artifactTab === "diff"
              ? renderDiffTab()
              : STATE.artifactTab === "sources"
                ? renderSourcesTab()
                : renderCheckerTab()}
        </div>
        ${STATE.artifactTab === "report" ? renderEvidenceDrawer() : ""}
      </section>
    `;
  }

  function renderInboxPage() {
    const items = STATE.inboxItems || [];
    const iconFor = (kind) =>
      kind === "warning" ? ICONS.alert : kind === "risk" ? ICONS.alert : kind === "plan" ? ICONS.checkSq : ICONS.folder;
    return `
      <div class="page-scroll">
        <div class="page-inner">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
            <h2 style="margin:0;font-size:19px;font-weight:800;">动态收件箱</h2>
            <button class="btn secondary sm" data-action="refresh-inbox">${ICONS.reset} 刷新动态</button>
          </div>
          ${items.length ? `
            <div class="inbox-list">
              ${items.map((it) => `
                <div class="inbox-card">
                  <div class="inbox-left">
                    <span class="inbox-icon ${esc(it.kind)}">${iconFor(it.kind)}</span>
                    <div>
                      <div class="inbox-title">${esc(it.title)}</div>
                      <div class="inbox-detail">${esc(it.detail)}</div>
                    </div>
                  </div>
                  <button class="btn ${it.kind === "info" || it.kind === "warning" ? "primary" : "secondary"} sm" data-action="${esc(it.action)}" ${it.entity_id ? `data-eid="${esc(it.entity_id)}"` : ""}>
                    ${esc(it.action_label)}
                  </button>
                </div>
              `).join("")}
            </div>
          ` : `
            <div class="empty-guide">
              <span class="empty-guide-icon">${ICONS.check}</span>
              <h4>当前暂无待处理动态</h4>
              <div class="empty-guide-actions">
                <button class="btn primary sm" data-action="select-period" data-period="week">进入本周周报</button>
              </div>
            </div>
          `}
        </div>
      </div>
    `;
  }

  function renderDashboardRows(list) {
    return list.map((e) => `
      <tr>
        <td><b>${esc(e.name)}</b></td>
        <td><span class="tag ${e.excluded ? "amber" : "green"}">${e.excluded ? "已隐藏" : esc(e.status)}</span></td>
        <td style="font-family:var(--font-mono);font-size:11.8px;">${esc((e.first_at || "-").slice(0, 10))} ～ ${esc((e.last_at || "-").slice(0, 10))}</td>
        <td class="tabular">${e.total_events} 条</td>
        <td>${e.open_risks > 0 ? `<span class="tag pink">${e.open_risks} 项</span>` : '<span class="tag green">0</span>'}</td>
        <td>
          ${e.excluded
            ? `<button class="btn secondary sm" data-action="restore-entity" data-eid="${esc(e.id)}">恢复展示</button>`
            : `<button class="btn secondary sm" data-action="jump-entity-report" data-eid="${esc(e.id)}">查看报告 →</button>`}
        </td>
      </tr>
    `).join("");
  }

  // ===================== RENDER: GLOBAL VIEWS =====================
  function renderDashboard() {
    const q = STATE.dashQuery.trim().toLowerCase();
    const list = STATE.entities.filter(
      (e) => !q || `${e.name} ${e.status} ${(e.aliases || []).join(" ")}`.toLowerCase().includes(q)
    );
    const totalEvents = STATE.entities.reduce((s, e) => s + (e.total_events || 0), 0);
    const totalRisks = STATE.entities.reduce((s, e) => s + (e.open_risks || 0), 0);

    return `
      <div class="page-scroll">
        <div class="page-inner">
          <div class="hero-banner">
            <div>
              <h2>项目总览</h2>
              <p>汇总各通道记录的历史进展，按任意时间段随时拉出复盘。</p>
            </div>
            <button class="btn" style="background:#fff;color:var(--brand-deep);" data-action="select-period" data-period="two_months">
              查看跨 2 个月复盘
            </button>
          </div>

          <div class="kpi-grid">
            <div class="kpi-card"><span>项目总数</span><strong class="tabular">${STATE.entities.length}</strong><small>跨月留存</small></div>
            <div class="kpi-card"><span>累计记录</span><strong class="tabular">${totalEvents}</strong><small>均可查出处</small></div>
            <div class="kpi-card"><span>当前未闭环</span><strong class="tabular" style="color:var(--jp-pink)">${totalRisks}</strong><small>待跟进</small></div>
            <div class="kpi-card"><span>已配置数据源</span><strong class="tabular">6</strong><small>本地增量 + 同步</small></div>
          </div>

          <div class="card-panel">
            <div class="card-panel-head">
              <div><h3>全部项目</h3></div>
              <input id="dash-search" value="${esc(STATE.dashQuery)}" placeholder="搜索项目名或状态…" style="height:33px;width:240px;border:1px solid var(--border-strong);border-radius:8px;padding:0 11px;font-size:12.5px;outline:none;" />
            </div>
            <table class="data-table">
              <thead><tr><th>项目 / 工作线</th><th>状态</th><th>时间链路跨度</th><th>事件数</th><th>未闭环</th><th>操作</th></tr></thead>
              <tbody id="dash-tbody">
                ${renderDashboardRows(list)}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  function renderConnectorsPage() {
    const cd = STATE.connectorsData;
    if (!cd) return '<div class="page-scroll"><div class="page-inner">正在加载数据源状态…</div></div>';
    const kbConn = cd.connectors.find((c) => c.id === "local_kb");
    const winConn = cd.connectors.find((c) => c.id === "window_context");

    return `
      <div class="page-scroll">
        <div class="page-inner">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
            <div>
              <h2 style="margin:0;font-size:19px;font-weight:800;">数据源与同步</h2>
              <p style="margin:3px 0 0;font-size:12.4px;color:var(--text-sub);">本地文件夹按更新时间增量扫描，无更新自动跳过</p>
            </div>
            <button class="btn secondary sm" data-action="reset-demo">${ICONS.reset} 重置数据</button>
          </div>

          <div class="card-panel" style="padding:16px 18px;border:1.5px solid ${(STATE.report && STATE.report.llm && STATE.report.llm.configured) ? "var(--border-strong)" : "#f59e0b"};">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
              <div>
                <h3 style="margin:0;font-size:14.5px;font-weight:800;">大模型智能分析引擎（初始化必配）</h3>
                <p style="margin:3px 0 0;font-size:12px;color:var(--text-sub);">必须接入大模型 API（如 DeepSeek）作为智能分析；未接入时，系统仅以纯 Python 脚本规则处理，没有任何 AI 分析效果。</p>
              </div>
              <span class="tag ${(STATE.report && STATE.report.llm && STATE.report.llm.configured) ? "green" : "amber"}">
                ${(STATE.report && STATE.report.llm && STATE.report.llm.configured) ? `已接入 · ${esc(STATE.report.llm.model)}` : "未配置 · 纯 Python 规则模式"}
              </span>
            </div>
            <div style="display:grid;grid-template-columns:1.2fr 0.9fr 1.3fr;gap:8px;margin-bottom:10px;">
              <input id="llm-base-url" value="${esc((STATE.report && STATE.report.llm && STATE.report.llm.base_url) || "https://api.deepseek.com")}" placeholder="API Base URL（默认 https://api.deepseek.com）" style="height:32px;border:1px solid var(--border-strong);border-radius:7px;padding:0 9px;font-size:12px;" />
              <input id="llm-model" value="${esc((STATE.report && STATE.report.llm && STATE.report.llm.model) || "deepseek-chat")}" placeholder="模型名（如 deepseek-chat）" style="height:32px;border:1px solid var(--border-strong);border-radius:7px;padding:0 9px;font-size:12px;" />
              <input id="llm-api-key" type="password" placeholder="${(STATE.report && STATE.report.llm && STATE.report.llm.api_key_masked) ? `已保存 ${esc(STATE.report.llm.api_key_masked)}（留空保持不变）` : "输入大模型 API Key（如 sk-...）"}" style="height:32px;border:1px solid var(--border-strong);border-radius:7px;padding:0 9px;font-size:12px;" />
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
              <button class="btn primary sm" data-action="save-llm-config">保存大模型配置</button>
              <button class="btn secondary sm" data-action="test-llm-config">测试连通性</button>
              <span style="font-size:11.5px;color:var(--text-muted);">密钥仅保存在本地 <code>.env</code>（已加入 .gitignore，不上传）</span>
            </div>
          </div>

          <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:13px;">
            ${cd.connectors.map((c) => `
              <div class="card-panel" style="padding:15px 17px;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;">
                  <b style="font-size:13.8px;">${esc(c.name)}</b>
                  <span class="tag ${["ok", "ready", "seeded"].includes(c.last_status) ? "green" : "amber"}">${esc(c.last_status)}</span>
                </div>
                <p style="margin:0 0 10px;font-size:12px;color:var(--text-sub);">${esc(c.last_message || "待同步")}</p>

                ${c.id === "popo_cli" ? `
                  <div style="display:flex;gap:6px;flex-wrap:wrap;">
                    <button class="btn secondary sm" data-action="run-popo-login">一键登录 POPO</button>
                    <button class="btn primary sm" data-action="run-popo-sync">立即抓取 POPO 数据</button>
                  </div>
                ` : ""}

                ${c.id === "local_kb" ? `
                  <div style="font-size:11.5px;color:var(--text-muted);margin-bottom:8px;">监听目录：<code>${esc((kbConn.config.directories || []).join(", ") || "尚未添加")}</code></div>
                  <div style="display:flex;gap:6px;">
                    <input id="kb-dir-in" placeholder="选择或输入本地工作文件夹路径" style="flex:1;height:31px;border:1px solid var(--border-strong);border-radius:7px;padding:0 9px;font-size:12px;" />
                    <button class="btn secondary sm" data-action="pick-folder" data-target="kb-dir-in">${ICONS.folder} 选择</button>
                    <button class="btn primary sm" data-action="run-kb-scan">添加并扫描</button>
                  </div>
                ` : ""}

                ${c.id === "wechat_export" ? `
                  <div style="display:flex;gap:6px;">
                    <input id="wx-dir-in" placeholder="选择或输入已授权导出的微信目录" style="flex:1;height:31px;border:1px solid var(--border-strong);border-radius:7px;padding:0 9px;font-size:12px;" />
                    <button class="btn secondary sm" data-action="pick-folder" data-target="wx-dir-in">${ICONS.folder} 选择</button>
                    <button class="btn secondary sm" data-action="run-wx-scan">同步目录</button>
                  </div>
                ` : ""}

                ${c.id === "browser_history" ? `
                  <div style="display:flex;gap:6px;">
                    <input id="br-topic-in" value="定价" placeholder="主题词，如：定价 / MCP" style="flex:1;height:31px;border:1px solid var(--border-strong);border-radius:7px;padding:0 9px;font-size:12px;" />
                    <button class="btn secondary sm" data-action="run-browser-extract">定向提取</button>
                  </div>
                ` : ""}

                ${c.id === "ext_cli_mcp" ? `
                  <button class="btn secondary sm" data-action="run-cli-probe">探测本机 CLI / MCP 工具</button>
                  ${STATE.cliProbeResult ? `
                    <div style="margin-top:9px;display:flex;flex-wrap:wrap;gap:6px;">
                      ${STATE.cliProbeResult.clis.map((x) => `<span class="tag ${x.installed ? "green" : ""}">${esc(x.id)} · ${x.installed ? "已安装" : "未安装"}</span>`).join("")}
                    </div>
                  ` : ""}
                ` : ""}

                ${c.id === "window_context" ? `
                  <div style="display:flex;gap:7px;">
                    <button class="btn secondary sm" data-action="toggle-win-ctx">${winConn.enabled ? "关闭端侧感知" : "开启端侧感知"}</button>
                    <button class="btn secondary sm" data-action="capture-win-ctx">采集一次当前窗口</button>
                  </div>
                ` : ""}
              </div>
            `).join("")}
          </div>

          <div class="card-panel">
            <div class="card-panel-head"><h3>最近同步与采集日志</h3></div>
            <table class="data-table">
              <thead><tr><th>时间</th><th>连接器</th><th>状态</th><th>详情</th></tr></thead>
              <tbody>
                ${(cd.run_logs || []).slice(0, 10).map((l) => `
                  <tr>
                    <td style="font-family:var(--font-mono);white-space:nowrap;">${esc(l.created_at.slice(5, 16))}</td>
                    <td><b>${esc(l.connector_id)}</b></td>
                    <td><span class="tag ${l.status === "ok" || l.status === "seeded" ? "green" : "amber"}">${esc(l.status)}</span></td>
                    <td>${esc(l.detail)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  function renderMemoryQA() {
    return `
      <section class="chat-pane">
        <div class="chat-scroll" id="mem-scroll">
          <div class="chat-inner">
            <div style="display:flex;flex-wrap:wrap;gap:7px;">
              ${MEMORY_PRESETS.map((q) => `<button class="q-pill" data-action="mem-preset" data-q="${esc(q)}">${ICONS.kb} ${esc(q)}</button>`).join("")}
            </div>
            ${STATE.memoryMessages.map((m) => `
              <div class="msg ${m.role}">
                <span class="msg-avatar ${m.role}">${m.role === "ai" ? "报" : "我"}</span>
                <div class="msg-col">
                  <div class="msg-meta"><b>${m.role === "ai" ? "历史检索" : "我"}</b></div>
                  <div class="msg-bubble">${m.role === "user" ? esc(m.text) : `<p>${formatMd(m.text)}</p>${m.cites && m.cites.length ? `<div class="opt-row">${m.cites.map((c) => `<span class="tag green mono">${esc(c)}</span>`).join("")}</div>` : ""}`}</div>
                </div>
              </div>
            `).join("")}
          </div>
        </div>
        <div class="composer-area">
          <div class="composer-inner">
            <div class="composer-box" data-tour="composer">
              <textarea id="mem-input" class="composer-input" rows="1" placeholder="输入项目名或关键词检索历史记录…">${esc(STATE.memoryInput)}</textarea>
              <div class="composer-bar">
                <span></span>
                <button class="send-btn" data-action="mem-send">${ICONS.send}</button>
              </div>
            </div>
          </div>
        </div>
      </section>
    `;
  }

  function getCmdkItems() {
    const q = STATE.cmdkQuery.trim().toLowerCase();
    const items = [
      ...PERIODS.map((p) => ({ group: "汇报周期", label: p.title, hint: p.range, icon: ICONS.layers, run: () => switchPeriod(p.key, true) })),
      { group: "快捷操作", label: "实时抓取本期工作", hint: "/sync", icon: ICONS.bolt, run: () => runLiveChatAction("总结本周工作内容", "sync_and_summarize") },
      { group: "快捷操作", label: "复制本周周报", hint: "/copy", icon: ICONS.copy, run: () => copyReportText() },
      { group: "快捷操作", label: "扫描本地文档", hint: "/kb", icon: ICONS.kb, run: () => quickSyncKb() },
      { group: "页面导航", label: "项目总览", hint: "", icon: ICONS.dashboard, run: async () => { STATE.view = "dashboard"; await refreshSidebarCounts(); render(); } },
      { group: "页面导航", label: "数据源", hint: "", icon: ICONS.kb, run: async () => { STATE.view = "connectors"; await loadConnectorsData(); render(); } },
      { group: "页面导航", label: "历史检索", hint: "", icon: ICONS.qa, run: () => { STATE.view = "memory"; render(); } },
    ];
    (STATE.report?.cards || []).forEach((c) => {
      items.push({
        group: "定位项目",
        label: c.entity_name,
        hint: c.status_line || c.entity_status,
        icon: ICONS.search,
        run: () => {
          STATE.view = "task";
          STATE.artifactOpen = true;
          STATE.artifactTab = "report";
          render();
          requestAnimationFrame(() => scrollToCard(c.entity_id));
        },
      });
    });
    return items.filter((it) => !q || it.label.toLowerCase().includes(q) || (it.hint || "").toLowerCase().includes(q));
  }

  function renderCmdkModal() {
    if (!STATE.cmdkOpen) return "";
    const items = getCmdkItems();
    const safeIdx = Math.min(STATE.cmdkIdx, Math.max(0, items.length - 1));
    let lastGroup = "";
    return `
      <div class="cmdk-backdrop" data-action="close-cmdk" data-backdrop="1">
        <div class="cmdk-modal">
          <div class="cmdk-input-row">
            ${ICONS.search}
            <input id="cmdk-input" class="cmdk-input" value="${esc(STATE.cmdkQuery)}" placeholder="搜索汇报周期、项目或快捷操作…" />
            <span class="kbd-chip">ESC</span>
          </div>
          <div class="cmdk-list">
            ${items.length ? items.map((it, i) => {
              const gHtml = it.group !== lastGroup ? `<div class="cmdk-group">${esc(it.group)}</div>` : "";
              lastGroup = it.group;
              return `${gHtml}<button class="cmdk-item ${i === safeIdx ? "selected" : ""}" data-action="run-cmdk" data-idx="${i}"><span class="cmdk-item-l">${it.icon}<span>${esc(it.label)}</span></span><span class="cmd-item-desc">${esc(it.hint)}</span></button>`;
            }).join("") : '<div style="padding:18px;text-align:center;color:var(--text-muted);font-size:12.5px;">无匹配项</div>'}
          </div>
        </div>
      </div>
    `;
  }

  function renderSelectionToolbar() {
    const st = STATE.selToolbar;
    if (!st) return "";
    return `
      <div class="sel-toolbar" style="left:${st.x}px;top:${st.y}px;">
        <button class="sel-tb-btn" data-action="sel-condense">精简</button>
        <button class="sel-tb-btn" data-action="sel-rewrite">改写</button>
        <button class="sel-tb-btn" data-action="sel-comment">批注</button>
        <button class="sel-tb-btn" data-action="sel-evidence">查出处</button>
      </div>
    `;
  }

  function renderOnboardingModal() {
    if (!STATE.onboardingOpen) return "";
    const step = STATE.onboardingStep;
    const d = STATE.onboardingDraft;
    const isFirstTime = !STATE.settings?.onboarding_completed;
    const hasLocal = d.selectedSources.includes("local_kb");
    const hasWechat = d.selectedSources.includes("wechat_export");
    const hasBrowser = d.selectedSources.includes("browser_history");
    const LOCAL_SCOPES = [
      { id: "desktop", label: "桌面 (Desktop)" },
      { id: "documents", label: "文稿 (Documents)" },
      { id: "downloads", label: "下载 (Downloads)" },
      { id: "projects", label: "项目与代码目录" },
    ];

    const step1Html = `
      <div>
        <div class="ob-section-title"><span>选择需要采集的数据源</span><span class="tag blue">可多选</span></div>
        <div class="ob-grid-2">
          ${ONBOARDING_SOURCES.map((s) => {
            const sel = d.selectedSources.includes(s.id);
            return `
              <button class="ob-card ${sel ? "selected" : ""}" data-action="ob-toggle-source" data-sid="${s.id}">
                <span class="ob-card-ic">${ICONS[s.icon] || ICONS.kb}</span>
                <span class="ob-card-meta"><b>${esc(s.name)}</b><small>${esc(s.desc)}</small></span>
                <span class="ob-check">${sel ? ICONS.check : ""}</span>
              </button>
            `;
          }).join("")}
        </div>
      </div>

      ${(hasLocal || hasWechat || hasBrowser) ? `
        <div class="ob-path-box">
          ${hasLocal ? `
            <div>
              <div class="ob-section-title" style="margin-bottom:6px;">
                <span>本地文件大致范围</span>
                <span class="tag">免选具体路径</span>
              </div>
              <div class="ob-grid-2">
                ${LOCAL_SCOPES.map((sc) => `
                  <button class="ob-choice-pill ${(d.localScopes || []).includes(sc.id) ? "selected" : ""}" data-action="ob-toggle-scope" data-scope="${sc.id}">${esc(sc.label)}</button>
                `).join("")}
              </div>
            </div>
          ` : ""}
          <div class="form-field" style="margin-top:${hasLocal ? "6px" : "0"};">
            <label>关注的工作主题 / 关键词（选填）</label>
            <input id="ob-local-topics" class="form-input" style="height:34px;font-size:12.4px;" value="${esc(d.localTopics || "")}" placeholder="例如：售前方案、客户 POC、周报复盘（不填则自动按近期工作文档与记录汇总）" />
          </div>
        </div>
      ` : ""}

      <label class="ob-perm-box">
        <input type="checkbox" id="ob-perm-chk" ${d.permissionGranted ? "checked" : ""} data-action="ob-toggle-perm" />
        <div>
          <b>授予本机采集与本地文件夹访问权限</b>
          <small>允许工作台在所选范围内自动读取工作相关文档与已选数据源，无需逐个指定路径，所有数据仅保存在本机。</small>
        </div>
      </label>
    `;

    const step2Html = `
      <div>
        <div class="ob-section-title"><span>报告产出形式</span><span class="tag blue">可多选</span></div>
        <div class="ob-grid-2">
          ${OUTPUT_FORMATS.map((f) => {
            const sel = d.outputFormats.includes(f.id);
            return `
              <button class="ob-card ${sel ? "selected" : ""}" data-action="ob-toggle-fmt" data-fid="${f.id}">
                <span class="ob-card-ic">${f.id === "excel" ? ICONS.table : f.id === "html" ? ICONS.globe : ICONS.fileText}</span>
                <span class="ob-card-meta"><b>${esc(f.label)}</b><small>${esc(f.desc)}</small></span>
                <span class="ob-check">${sel ? ICONS.check : ""}</span>
              </button>
            `;
          }).join("")}
        </div>
      </div>

      <div>
        <div class="ob-section-title"><span>报告产出频率</span></div>
        <div class="ob-grid-3">
          ${REPORT_FREQS.map((fr) => `
            <button class="ob-choice-pill ${d.frequency === fr.id ? "selected" : ""}" data-action="ob-set-freq" data-freq="${fr.id}">${esc(fr.label)}</button>
          `).join("")}
        </div>
      </div>

      <div>
        <div class="ob-section-title"><span>默认展示视角</span></div>
        <div class="ob-grid-3">
          <button class="ob-choice-pill ${d.audienceMode === "standard" ? "selected" : ""}" data-action="ob-set-aud" data-aud="standard">标准周报</button>
          <button class="ob-choice-pill ${d.audienceMode === "executive" ? "selected" : ""}" data-action="ob-set-aud" data-aud="executive">高管一页纸</button>
          <button class="ob-choice-pill ${d.audienceMode === "review" ? "selected" : ""}" data-action="ob-set-aud" data-aud="review">阶段复盘</button>
        </div>
      </div>

      <div class="form-field">
        <label>自定义模板与内容要求（可选）</label>
        <textarea id="ob-tpl-note" class="form-input" style="height:68px;padding:8px 11px;resize:vertical;" placeholder="例如：重点突出客户 POC 进度、合同金额与待协调阻塞项，配置大模型后将自动按此定制模板">${esc(d.customTemplateNote)}</textarea>
      </div>
    `;

    const step3Html = `
      <div>
        <div class="ob-section-title"><span>选择大模型服务商</span><span class="tag">离线本机保存</span></div>
        <div class="ob-grid-3">
          ${LLM_PROVIDERS.map((p) => `
            <button class="ob-choice-pill ${d.provider === p.id ? "selected" : ""}" data-action="ob-set-provider" data-pid="${p.id}">${esc(p.label)}</button>
          `).join("")}
        </div>
      </div>

      <div class="form-row-2">
        <div class="form-field">
          <label>API Base URL</label>
          <input id="ob-llm-url" class="form-input" value="${esc(d.baseUrl)}" placeholder="https://api.openai.com/v1" />
        </div>
        <div class="form-field">
          <label>模型名称</label>
          <input id="ob-llm-model" class="form-input" value="${esc(d.model)}" placeholder="gpt-4o-mini / deepseek-chat" />
        </div>
      </div>

      <div class="form-field">
        <label>API Key ${d.hasApiKey ? `<span class="tag green" style="margin-left:6px;">已保存 ${esc(d.apiKeyMasked)}</span>` : ""}</label>
        <div class="ob-path-row">
          <input id="ob-llm-key" type="password" class="form-input" style="flex:1;" value="${esc(d.apiKey)}" placeholder="${d.provider === "ollama" ? "本地 Ollama 通常无需填写 Key" : d.hasApiKey ? "留空保持已保存的 Key，或输入新 Key 覆盖" : "输入你的 API Key（sk-...）"}" />
          <button class="btn secondary sm" data-action="ob-test-llm" ${STATE.llmTesting ? "disabled" : ""}>${STATE.llmTesting ? "测试中…" : "测试连接"}</button>
        </div>
      </div>

      ${STATE.llmTestResult ? `
        <div class="ob-test-res ${STATE.llmTestResult.ok ? "ok" : "err"}">
          ${STATE.llmTestResult.ok ? ICONS.check : ICONS.alert}
          <span>${esc(STATE.llmTestResult.detail)}</span>
        </div>
      ` : ""}
    `;

    return `
      <div class="ob-backdrop">
        <div class="ob-modal">
          <div class="ob-head">
            <div class="ob-head-top">
              <div class="ob-brand-row">
                <span class="sb-logo-mark"><img src="/static/logo.png" alt="工作汇报台" /></span>
                <h3>${isFirstTime ? "欢迎使用工作汇报台 · 初始化配置" : "工作台配置"}</h3>
              </div>
              <button class="icon-btn" data-action="close-onboarding" title="关闭">${ICONS.close}</button>
            </div>
            <div class="ob-stepper">
              <button class="ob-step-item ${step === 1 ? "active" : step > 1 ? "done" : ""}" data-action="ob-go-step" data-step="1">
                <span class="ob-step-num">${step > 1 ? "✓" : "1"}</span>
                <span>数据源与权限</span>
              </button>
              <button class="ob-step-item ${step === 2 ? "active" : step > 2 ? "done" : ""}" data-action="ob-go-step" data-step="2">
                <span class="ob-step-num">${step > 2 ? "✓" : "2"}</span>
                <span>报告需求与格式</span>
              </button>
              <button class="ob-step-item ${step === 3 ? "active" : ""}" data-action="ob-go-step" data-step="3">
                <span class="ob-step-num">3</span>
                <span>大模型 API</span>
              </button>
            </div>
          </div>

          <div class="ob-body" id="ob-body">
            ${step === 1 ? step1Html : step === 2 ? step2Html : step3Html}
          </div>

          <div class="ob-foot">
            <button class="btn ghost sm" data-action="close-onboarding">${isFirstTime ? "稍后配置" : "取消"}</button>
            <div class="ob-foot-right">
              ${step > 1 ? `<button class="btn secondary sm" data-action="ob-go-step" data-step="${step - 1}">上一步</button>` : ""}
              ${step < 3
                ? `<button class="btn primary sm" data-action="ob-next-step">下一步 →</button>`
                : `
                  <button class="btn secondary sm" data-action="ob-finish-only">保存配置</button>
                  <button class="btn primary sm" data-action="ob-finish-tour">完成并开始功能导览 →</button>
                `}
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function renderTourOverlay() {
    if (!STATE.tourActive) return "";
    const step = TOUR_STEPS[STATE.tourIndex];
    if (!step) return "";
    const isLast = STATE.tourIndex === TOUR_STEPS.length - 1;
    return `
      <div class="tour-layer">
        <div class="tour-spotlight" id="tour-spotlight"></div>
        <div class="tour-popover" id="tour-popover">
          <div class="tour-pop-head">
            <span class="tour-step-tag">${STATE.tourIndex + 1} / ${TOUR_STEPS.length}</span>
            <button class="icon-btn" data-action="tour-skip" title="跳过导览">${ICONS.close}</button>
          </div>
          <h4>${esc(step.title)}</h4>
          <p>${esc(step.body)}</p>
          <div class="tour-pop-foot">
            <div class="tour-dots">
              ${TOUR_STEPS.map((_, i) => `<span class="tour-dot ${i === STATE.tourIndex ? "active" : ""}"></span>`).join("")}
            </div>
            <div style="display:flex;gap:6px;">
              ${STATE.tourIndex > 0 ? `<button class="btn secondary sm" data-action="tour-prev">上一步</button>` : `<button class="btn ghost sm" data-action="tour-skip">跳过</button>`}
              <button class="btn primary sm" data-action="${isLast ? "tour-finish" : "tour-next"}">${isLast ? "开始使用" : "下一步"}</button>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function renderCustomPeriodModal() {
    if (!STATE.customPeriodModal) return "";
    const today = fmtYmd(new Date());
    const d14 = new Date();
    d14.setDate(d14.getDate() - 13);
    return `
      <div class="cmdk-backdrop" data-action="close-custom-period" data-backdrop="1">
        <div class="modal-card">
          <div class="modal-head">
            <h3>新建自定义汇报周期</h3>
            <button class="icon-btn" data-action="close-custom-period">${ICONS.close}</button>
          </div>
          <div class="modal-body">
            <div class="form-field">
              <label>汇报标题</label>
              <input id="cp-title" class="form-input" placeholder="如：Q4 售前复盘 / 某客户专项" />
            </div>
            <div class="form-row-2">
              <div class="form-field">
                <label>开始日期</label>
                <input id="cp-start" type="date" class="form-input" value="${fmtYmd(d14)}" />
              </div>
              <div class="form-field">
                <label>结束日期</label>
                <input id="cp-end" type="date" class="form-input" value="${today}" />
              </div>
            </div>
          </div>
          <div class="modal-foot">
            <button class="btn secondary sm" data-action="close-custom-period">取消</button>
            <button class="btn primary sm" data-action="save-custom-period">创建并打开</button>
          </div>
        </div>
      </div>
    `;
  }

  // ===================== MASTER RENDER =====================
  function render() {
    const root = document.getElementById("app");
    const saved = {};
    ["chat-scroll", "art-body", "mem-scroll", "ob-body", "ev-drawer-body"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) saved[id] = el.scrollTop;
    });

    let bodyHtml = "";
    if (STATE.view === "welcome") bodyHtml = renderWelcome();
    else if (STATE.view === "inbox") bodyHtml = renderInboxPage();
    else if (STATE.view === "dashboard") bodyHtml = renderDashboard();
    else if (STATE.view === "connectors") bodyHtml = renderConnectorsPage();
    else if (STATE.view === "memory") bodyHtml = renderMemoryQA();
    else bodyHtml = `<div class="workspace-body">${renderChatPane()}${renderArtifactPane()}</div>`;

    root.innerHTML = `
      <div class="shell">
        ${renderSidebar()}
        <main class="main-area">
          ${renderTopbar()}
          ${bodyHtml}
        </main>
        ${renderCmdkModal()}
        ${renderCustomPeriodModal()}
        ${renderOnboardingModal()}
        ${renderTourOverlay()}
        ${renderSelectionToolbar()}
      </div>
    `;

    Object.keys(saved).forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.scrollTop = saved[id];
    });

    const comp = document.getElementById("composer-input");
    if (comp) {
      comp.addEventListener("input", (e) => {
        STATE.composerText = e.target.value;
        const val = e.target.value;
        const mSlash = val.match(/(?:^|\s)\/([^\s]*)$/);
        const mAt = val.match(/(?:^|\s)@([^\s]*)$/);
        const prevOpen = Boolean(STATE.slashMenu);
        if (mSlash) {
          STATE.slashMenu = { type: "slash", query: mSlash[1], idx: 0 };
          render();
          const c2 = document.getElementById("composer-input");
          if (c2) { c2.focus(); c2.setSelectionRange(c2.value.length, c2.value.length); }
        } else if (mAt) {
          STATE.slashMenu = { type: "mention", query: mAt[1], idx: 0 };
          render();
          const c2 = document.getElementById("composer-input");
          if (c2) { c2.focus(); c2.setSelectionRange(c2.value.length, c2.value.length); }
        } else if (prevOpen) {
          STATE.slashMenu = null;
          render();
          const c2 = document.getElementById("composer-input");
          if (c2) { c2.focus(); c2.setSelectionRange(c2.value.length, c2.value.length); }
        }
      });
      comp.addEventListener("paste", (e) => {
        const pasted = (e.clipboardData || window.clipboardData)?.getData("text") || "";
        const lines = pasted.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
        const looksWechat =
          lines.length >= 3 &&
          (/微信群|微信电脑版/.test(pasted) ||
            lines.filter((ln) => /^[\u4e00-\u9fa5A-Za-z0-9_\-]{1,10}[：:]\s*.+/.test(ln)).length >= 2);
        if (looksWechat) {
          e.preventDefault();
          STATE.attachments.push({
            id: "att-" + Date.now(),
            label: `微信群聊 · ${lines.length} 条`,
            content: pasted.trim(),
            mode: "wechat_paste",
          });
          render();
          document.getElementById("composer-input")?.focus();
          showToast(`已收纳 ${lines.length} 条群聊记录`);
        }
      });
      comp.addEventListener("keydown", (e) => {
        if (STATE.slashMenu) {
          const items = getSlashMenuItems();
          if (e.key === "ArrowDown") {
            e.preventDefault();
            STATE.slashMenu.idx = (STATE.slashMenu.idx + 1) % Math.max(1, items.length);
            render();
            document.getElementById("composer-input")?.focus();
            return;
          }
          if (e.key === "ArrowUp") {
            e.preventDefault();
            STATE.slashMenu.idx = (STATE.slashMenu.idx - 1 + Math.max(1, items.length)) % Math.max(1, items.length);
            render();
            document.getElementById("composer-input")?.focus();
            return;
          }
          if (e.key === "Enter" && items.length) {
            e.preventDefault();
            applySlashMenuItem(items[STATE.slashMenu.idx]);
            return;
          }
          if (e.key === "Escape") {
            e.preventDefault();
            STATE.slashMenu = null;
            render();
            document.getElementById("composer-input")?.focus();
            return;
          }
        }
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          const v = STATE.composerText;
          STATE.composerText = "";
          runLiveChatAction(v);
        }
      });
    }

    const resizer = document.getElementById("split-resizer");
    if (resizer) {
      resizer.addEventListener("mousedown", (e) => {
        e.preventDefault();
        const bodyEl = resizer.parentElement;
        if (!bodyEl) return;
        const rect = bodyEl.getBoundingClientRect();
        document.body.classList.add("resizing-split");
        resizer.classList.add("dragging");
        const onMove = (ev) => {
          const rightPx = rect.right - ev.clientX;
          const pct = Math.max(34, Math.min(74, Math.round((rightPx / rect.width) * 100)));
          STATE.artifactWidthPct = pct;
          const pane = bodyEl.querySelector(".artifact-pane");
          if (pane) pane.style.width = `${pct}%`;
        };
        const onUp = () => {
          document.body.classList.remove("resizing-split");
          resizer.classList.remove("dragging");
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
          try { localStorage.setItem("report_split_pct", String(STATE.artifactWidthPct)); } catch (_) {}
        };
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      });
      resizer.addEventListener("dblclick", () => {
        STATE.artifactWidthPct = 52;
        try { localStorage.setItem("report_split_pct", "52"); } catch (_) {}
        render();
      });
    }

    const cmdkIn = document.getElementById("cmdk-input");
    if (cmdkIn) {
      cmdkIn.focus();
      cmdkIn.setSelectionRange(cmdkIn.value.length, cmdkIn.value.length);
      cmdkIn.addEventListener("input", (e) => {
        STATE.cmdkQuery = e.target.value;
        STATE.cmdkIdx = 0;
        render();
      });
      cmdkIn.addEventListener("keydown", (e) => {
        const items = getCmdkItems();
        if (e.key === "ArrowDown") {
          e.preventDefault();
          STATE.cmdkIdx = (STATE.cmdkIdx + 1) % Math.max(1, items.length);
          render();
        } else if (e.key === "ArrowUp") {
          e.preventDefault();
          STATE.cmdkIdx = (STATE.cmdkIdx - 1 + Math.max(1, items.length)) % Math.max(1, items.length);
          render();
        } else if (e.key === "Enter" && items.length) {
          e.preventDefault();
          const chosen = items[Math.min(STATE.cmdkIdx, items.length - 1)];
          STATE.cmdkOpen = false;
          STATE.cmdkQuery = "";
          render();
          if (chosen && chosen.run) chosen.run();
        } else if (e.key === "Escape") {
          STATE.cmdkOpen = false;
          render();
        }
      });
    }

    const inlineEd = document.getElementById("inline-card-editor");
    if (inlineEd) {
      inlineEd.focus();
      inlineEd.addEventListener("input", (e) => { STATE.editingDraft = e.target.value; });
    }

    const obLocalTopics = document.getElementById("ob-local-topics");
    if (obLocalTopics) obLocalTopics.addEventListener("input", (e) => { STATE.onboardingDraft.localTopics = e.target.value; });
    const obTpl = document.getElementById("ob-tpl-note");
    if (obTpl) obTpl.addEventListener("input", (e) => { STATE.onboardingDraft.customTemplateNote = e.target.value; });
    const obUrl = document.getElementById("ob-llm-url");
    if (obUrl) obUrl.addEventListener("input", (e) => { STATE.onboardingDraft.baseUrl = e.target.value; });
    const obModel = document.getElementById("ob-llm-model");
    if (obModel) obModel.addEventListener("input", (e) => { STATE.onboardingDraft.model = e.target.value; });
    const obKey = document.getElementById("ob-llm-key");
    if (obKey) obKey.addEventListener("input", (e) => { STATE.onboardingDraft.apiKey = e.target.value; });

    if (STATE.tourActive) {
      requestAnimationFrame(positionTourSpotlight);
    }

    const commentIn = document.getElementById("card-comment-input");
    if (commentIn) {
      commentIn.focus();
      commentIn.addEventListener("input", (e) => { STATE.commentDraft = e.target.value; });
      commentIn.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          const card = STATE.report?.cards?.find((c) => c.entity_id === STATE.commentEntityId);
          if (card && STATE.commentDraft.trim()) {
            const cmd = `${card.entity_name}：${STATE.commentDraft.trim()}`;
            STATE.commentEntityId = null;
            STATE.commentDraft = "";
            runLiveChatAction(cmd, "feedback", card.entity_id);
          }
        }
      });
    }

    const dash = document.getElementById("dash-search");
    if (dash) {
      dash.addEventListener("input", (e) => {
        STATE.dashQuery = e.target.value;
        const tbody = document.getElementById("dash-tbody");
        if (tbody) {
          const q = STATE.dashQuery.trim().toLowerCase();
          const list = STATE.entities.filter(
            (ent) => !q || `${ent.name} ${ent.status} ${(ent.aliases || []).join(" ")}`.toLowerCase().includes(q)
          );
          tbody.innerHTML = renderDashboardRows(list);
        }
      });
    }

    // Drag-and-drop card reordering
    document.querySelectorAll(".jp-card[draggable='true']").forEach((cardEl) => {
      cardEl.addEventListener("dragstart", (e) => {
        STATE.dragEntityId = cardEl.dataset.entityId;
        cardEl.classList.add("dragging");
        e.dataTransfer.effectAllowed = "move";
      });
      cardEl.addEventListener("dragend", () => {
        cardEl.classList.remove("dragging");
        document.querySelectorAll(".jp-card.drag-over").forEach((el) => el.classList.remove("drag-over"));
      });
      cardEl.addEventListener("dragover", (e) => {
        e.preventDefault();
        if (STATE.dragEntityId && STATE.dragEntityId !== cardEl.dataset.entityId) {
          cardEl.classList.add("drag-over");
        }
      });
      cardEl.addEventListener("dragleave", () => {
        cardEl.classList.remove("drag-over");
      });
      cardEl.addEventListener("drop", async (e) => {
        e.preventDefault();
        cardEl.classList.remove("drag-over");
        const fromId = STATE.dragEntityId;
        const toId = cardEl.dataset.entityId;
        STATE.dragEntityId = null;
        if (!fromId || !toId || fromId === toId || !STATE.report) return;
        const ids = STATE.report.cards.map((c) => c.entity_id);
        const fromIdx = ids.indexOf(fromId);
        const toIdx = ids.indexOf(toId);
        if (fromIdx < 0 || toIdx < 0) return;
        ids.splice(fromIdx, 1);
        ids.splice(toIdx, 0, fromId);
        try {
          const res = await api("/api/entities/reorder", {
            method: "POST",
            body: JSON.stringify({ entity_ids: ids }),
          });
          STATE.report = res.report;
          render();
          showToast("已调整项目排序");
        } catch (err) {
          showToast(`排序失败：${err.message}`);
        }
      });
    });

    const memIn = document.getElementById("mem-input");
    if (memIn) {
      memIn.addEventListener("input", (e) => {
        STATE.memoryInput = e.target.value;
      });
      memIn.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          askMemory();
        }
      });
    }
  }

  async function askMemory(presetQ) {
    const q = (presetQ !== undefined ? presetQ : STATE.memoryInput).trim();
    if (!q) return;
    if (presetQ === undefined) STATE.memoryInput = "";
    STATE.memoryMessages.push({ role: "user", text: q });
    render();
    try {
      const res = await api("/api/memory/ask", {
        method: "POST",
        body: JSON.stringify({ question: q }),
      });
      STATE.memoryMessages.push({ role: "ai", text: res.answer, cites: res.cites || [] });
      render();
      requestAnimationFrame(() => {
        const el = document.getElementById("mem-scroll");
        if (el) el.scrollTop = el.scrollHeight;
      });
    } catch (err) {
      STATE.memoryMessages.push({ role: "ai", text: `检索失败：${err.message}`, cites: [] });
      render();
    }
  }

  function toggleVoice() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      showToast("当前浏览器不支持原生语音转写，建议使用 Chrome / Edge 或系统听写");
      return;
    }
    if (STATE.recording && STATE.recognition) {
      STATE.recognition.stop();
      return;
    }
    const rec = new SR();
    rec.lang = "zh-CN";
    rec.continuous = true;
    rec.interimResults = true;
    const base = STATE.composerText ? STATE.composerText + "\n" : "";
    let finals = "";
    rec.onstart = () => {
      STATE.recording = true;
      render();
    };
    rec.onresult = (ev) => {
      let interim = "";
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const t = ev.results[i][0].transcript;
        if (ev.results[i].isFinal) finals += t + "\n";
        else interim += t;
      }
      STATE.composerText = base + finals + interim;
      const comp = document.getElementById("composer-input");
      if (comp) comp.value = STATE.composerText;
    };
    rec.onend = () => {
      STATE.recording = false;
      render();
    };
    STATE.recognition = rec;
    rec.start();
  }

  function applySlashMenuItem(item) {
    if (!item) return;
    if (STATE.slashMenu?.type === "slash") {
      STATE.composerText = STATE.composerText.replace(/(?:^|\s)\/[^\s]*$/, "").trim();
      STATE.slashMenu = null;
      render();
      if (item.run) item.run();
    } else if (STATE.slashMenu?.type === "mention") {
      STATE.composerText = STATE.composerText.replace(/(?:^|\s)@[^\s]*$/, (m) => (m.startsWith(" ") ? " " : "") + item.insert + " ");
      STATE.slashMenu = null;
      render();
      document.getElementById("composer-input")?.focus();
    }
  }

  // Global keyboard shortcuts (⌘K / ⌘B / ⌘\ / Esc)
  document.addEventListener("keydown", (e) => {
    const mod = e.metaKey || e.ctrlKey;
    if (mod && e.key.toLowerCase() === "k") {
      e.preventDefault();
      STATE.cmdkOpen = !STATE.cmdkOpen;
      STATE.cmdkQuery = "";
      STATE.cmdkIdx = 0;
      render();
      return;
    }
    if (mod && e.key.toLowerCase() === "b") {
      e.preventDefault();
      STATE.sidebarCollapsed = !STATE.sidebarCollapsed;
      render();
      return;
    }
    if (mod && e.key === "\\") {
      e.preventDefault();
      if (STATE.view === "task") {
        STATE.artifactOpen = !STATE.artifactOpen;
        if (!STATE.artifactOpen) STATE.artifactFull = false;
        render();
      }
      return;
    }
    if (e.key === "Escape") {
      let changed = false;
      if (STATE.tourActive) { finishWorkbenchTour(); return; }
      else if (STATE.onboardingOpen) { STATE.onboardingOpen = false; changed = true; }
      else if (STATE.cmdkOpen) { STATE.cmdkOpen = false; changed = true; }
      else if (STATE.evidenceEntityId) { STATE.evidenceEntityId = null; changed = true; }
      else if (STATE.selToolbar) { STATE.selToolbar = null; changed = true; }
      else if (STATE.editingEntityId) { STATE.editingEntityId = null; changed = true; }
      else if (STATE.commentEntityId) { STATE.commentEntityId = null; changed = true; }
      else if (STATE.popover) { STATE.popover = null; changed = true; }
      if (changed) render();
    }
  });

  // Selection floating toolbar inside report cards
  document.addEventListener("mouseup", (e) => {
    if (e.target.closest(".sel-toolbar")) return;
    const sel = window.getSelection();
    const txt = (sel ? sel.toString() : "").trim();
    const cardEl = e.target.closest(".jp-card");
    if (txt.length >= 2 && cardEl && !STATE.editingEntityId) {
      const range = sel.getRangeAt(0);
      const rect = range.getBoundingClientRect();
      STATE.selToolbar = {
        x: Math.max(12, Math.min(window.innerWidth - 220, Math.round(rect.left + rect.width / 2 - 96))),
        y: Math.max(58, Math.round(rect.top - 42)),
        text: txt.slice(0, 80),
        entityId: cardEl.dataset.entityId,
        entityName: cardEl.dataset.entityName,
      };
      render();
    } else if (STATE.selToolbar) {
      STATE.selToolbar = null;
      render();
    }
  });

  // ===================== GLOBAL EVENT DELEGATION =====================
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-action]");
    if (btn && btn.dataset.backdrop === "1" && e.target !== btn) {
      return;
    }
    if (!btn) {
      let needRender = false;
      if (STATE.popover && !e.target.closest(".popover")) {
        STATE.popover = null;
        needRender = true;
      }
      if (STATE.slashMenu && !e.target.closest(".cmd-menu")) {
        STATE.slashMenu = null;
        needRender = true;
      }
      if (needRender) render();
      return;
    }

    const act = btn.dataset.action;

    if (act === "toggle-sidebar") {
      STATE.sidebarCollapsed = !STATE.sidebarCollapsed;
      render();
    } else if (act === "open-cmdk") {
      STATE.cmdkOpen = true;
      STATE.cmdkQuery = "";
      STATE.cmdkIdx = 0;
      render();
    } else if (act === "close-cmdk") {
      STATE.cmdkOpen = false;
      render();
    } else if (act === "run-cmdk") {
      const items = getCmdkItems();
      const chosen = items[Number(btn.dataset.idx)];
      STATE.cmdkOpen = false;
      STATE.cmdkQuery = "";
      render();
      if (chosen && chosen.run) chosen.run();
    } else if (act === "pick-slash") {
      const items = getSlashMenuItems();
      applySlashMenuItem(items[Number(btn.dataset.idx)]);
    } else if (act === "remove-attachment") {
      STATE.attachments = STATE.attachments.filter((a) => a.id !== btn.dataset.aid);
      render();
    } else if (act === "copy-report") {
      STATE.popover = null;
      await copyReportText(btn.dataset.fmt || "rich");
      render();
    } else if (act === "set-audience") {
      STATE.audienceMode = btn.dataset.aud || "standard";
      render();
    } else if (act === "open-custom-period") {
      STATE.customPeriodModal = true;
      render();
    } else if (act === "close-custom-period") {
      STATE.customPeriodModal = false;
      render();
    } else if (act === "save-custom-period") {
      const title = (document.getElementById("cp-title")?.value || "").trim() || "自定义汇报";
      const s = document.getElementById("cp-start")?.value || fmtYmd(new Date());
      const ed = document.getElementById("cp-end")?.value || fmtYmd(new Date());
      const key = "custom-" + Date.now();
      const item = {
        key,
        code: "自定义",
        title,
        range: `${s.slice(5)}–${ed.slice(5)}`,
        start_date: s,
        end_date: ed,
        report_type: "monthly",
        dot: "blue",
        pill: "专项",
        custom: true,
      };
      STATE.customPeriods = [item, ...STATE.customPeriods];
      saveCustomPeriods(STATE.customPeriods);
      STATE.customPeriodModal = false;
      await switchPeriod(key, true);
    } else if (act === "delete-custom-period") {
      e.stopPropagation();
      const pk = btn.dataset.period;
      STATE.customPeriods = STATE.customPeriods.filter((p) => p.key !== pk);
      saveCustomPeriods(STATE.customPeriods);
      if (STATE.periodKey === pk) await switchPeriod("week", STATE.view === "task");
      else render();
      showToast("已删除自定义周期");
    } else if (act === "pick-folder") {
      const targetId = btn.dataset.target;
      const res = await api("/api/system/pick-directory", { method: "POST", body: "{}" });
      if (res.ok && res.path) {
        const inp = document.getElementById(targetId);
        if (inp) inp.value = res.path;
        showToast("已选择文件夹");
      }
    } else if (act === "refresh-inbox") {
      await loadInbox();
      render();
      showToast("已刷新动态");
    } else if (act === "open-onboarding") {
      await loadSettings();
      STATE.onboardingStep = 1;
      STATE.llmTestResult = null;
      STATE.onboardingOpen = true;
      STATE.popover = null;
      render();
    } else if (act === "close-onboarding") {
      STATE.onboardingOpen = false;
      if (!STATE.settings?.onboarding_completed) {
        await api("/api/settings", { method: "POST", body: JSON.stringify({ onboarding_completed: true }) });
        await loadSettings();
      }
      render();
    } else if (act === "ob-go-step") {
      STATE.onboardingStep = Number(btn.dataset.step) || 1;
      render();
    } else if (act === "ob-next-step") {
      if (STATE.onboardingStep === 1 && !STATE.onboardingDraft.permissionGranted) {
        STATE.onboardingDraft.permissionGranted = true;
      }
      STATE.onboardingStep = Math.min(3, STATE.onboardingStep + 1);
      render();
    } else if (act === "ob-toggle-source") {
      const sid = btn.dataset.sid;
      const list = STATE.onboardingDraft.selectedSources;
      const idx = list.indexOf(sid);
      if (idx >= 0) list.splice(idx, 1);
      else list.push(sid);
      render();
    } else if (act === "ob-toggle-scope") {
      const sc = btn.dataset.scope;
      const list = STATE.onboardingDraft.localScopes || (STATE.onboardingDraft.localScopes = []);
      const idx = list.indexOf(sc);
      if (idx >= 0) list.splice(idx, 1);
      else list.push(sc);
      render();
    } else if (act === "ob-toggle-perm") {
      STATE.onboardingDraft.permissionGranted = !STATE.onboardingDraft.permissionGranted;
      render();
    } else if (act === "ob-pick-dir") {
      const kind = btn.dataset.kind;
      const res = await api("/api/system/pick-directory", { method: "POST", body: "{}" });
      if (res.ok && res.path) {
        const arr = kind === "wechat_export" ? STATE.onboardingDraft.wechatDirs : STATE.onboardingDraft.localKbDirs;
        if (!arr.includes(res.path)) arr.push(res.path);
        render();
        showToast("已添加目录");
      }
    } else if (act === "ob-add-dir") {
      const kind = btn.dataset.kind;
      const inp = document.getElementById(kind === "wechat_export" ? "ob-wx-dir" : "ob-kb-dir");
      const val = (inp?.value || "").trim();
      if (val) {
        const arr = kind === "wechat_export" ? STATE.onboardingDraft.wechatDirs : STATE.onboardingDraft.localKbDirs;
        if (!arr.includes(val)) arr.push(val);
        render();
      }
    } else if (act === "ob-del-dir") {
      const kind = btn.dataset.kind;
      const idx = Number(btn.dataset.idx);
      const arr = kind === "wechat_export" ? STATE.onboardingDraft.wechatDirs : STATE.onboardingDraft.localKbDirs;
      arr.splice(idx, 1);
      render();
    } else if (act === "ob-toggle-fmt") {
      const fid = btn.dataset.fid;
      const arr = STATE.onboardingDraft.outputFormats;
      const idx = arr.indexOf(fid);
      if (idx >= 0 && arr.length > 1) arr.splice(idx, 1);
      else if (idx < 0) arr.push(fid);
      STATE.onboardingDraft.primaryFormat = arr[0] || "html";
      render();
    } else if (act === "ob-set-freq") {
      STATE.onboardingDraft.frequency = btn.dataset.freq;
      render();
    } else if (act === "ob-set-aud") {
      STATE.onboardingDraft.audienceMode = btn.dataset.aud;
      render();
    } else if (act === "ob-set-provider") {
      const p = LLM_PROVIDERS.find((x) => x.id === btn.dataset.pid);
      if (p) {
        STATE.onboardingDraft.provider = p.id;
        if (p.base_url) STATE.onboardingDraft.baseUrl = p.base_url;
        if (p.model) STATE.onboardingDraft.model = p.model;
        STATE.llmTestResult = null;
        render();
      }
    } else if (act === "ob-test-llm") {
      STATE.llmTesting = true;
      STATE.llmTestResult = null;
      render();
      try {
        const res = await api("/api/llm/test", {
          method: "POST",
          body: JSON.stringify({
            provider: STATE.onboardingDraft.provider,
            base_url: STATE.onboardingDraft.baseUrl,
            model: STATE.onboardingDraft.model,
            api_key: STATE.onboardingDraft.apiKey,
          }),
        });
        STATE.llmTestResult = { ok: Boolean(res.ok), detail: res.detail || "测试完成" };
      } catch (err) {
        STATE.llmTestResult = { ok: false, detail: err.message };
      }
      STATE.llmTesting = false;
      render();
    } else if (act === "ob-finish-only") {
      await saveOnboardingSettings(true, false);
    } else if (act === "ob-finish-tour") {
      await saveOnboardingSettings(true, true);
    } else if (act === "start-tour") {
      startWorkbenchTour();
    } else if (act === "tour-next") {
      STATE.tourIndex = Math.min(TOUR_STEPS.length - 1, STATE.tourIndex + 1);
      render();
    } else if (act === "tour-prev") {
      STATE.tourIndex = Math.max(0, STATE.tourIndex - 1);
      render();
    } else if (act === "tour-skip" || act === "tour-finish") {
      await finishWorkbenchTour();
    } else if (act === "open-evidence") {
      STATE.artifactOpen = true;
      STATE.artifactTab = "report";
      STATE.evidenceEntityId = btn.dataset.eid;
      STATE.selToolbar = null;
      render();
    } else if (act === "close-evidence") {
      STATE.evidenceEntityId = null;
      render();
    } else if (act === "start-card-edit") {
      const card = STATE.report?.cards?.find((c) => c.entity_id === btn.dataset.eid);
      if (card) {
        STATE.editingEntityId = card.entity_id;
        STATE.editingDraft = card.summary || card.facts || "";
        STATE.selToolbar = null;
        render();
      }
    } else if (act === "cancel-card-edit") {
      STATE.editingEntityId = null;
      STATE.editingDraft = "";
      render();
    } else if (act === "save-card-edit") {
      const eid = btn.dataset.eid;
      const ename = btn.dataset.name;
      const card = STATE.report?.cards?.find((c) => c.entity_id === eid);
      const before = card ? (card.summary || card.facts || "") : "";
      const after = STATE.editingDraft.trim();
      if (!after) {
        STATE.editingEntityId = null;
        render();
        return;
      }
      const res = await api("/api/report/state", {
        method: "POST",
        body: JSON.stringify({ card_override: { entity_id: eid, facts: after } }),
      });
      STATE.report = res.report;
      STATE.editingEntityId = null;
      STATE.editingDraft = "";
      if (before !== after) {
        STATE.diffs.unshift({
          id: "d-" + Date.now(),
          entity: ename,
          field: "整体进展（手动编辑）",
          before,
          after,
          feedbackId: null,
          canUndo: false,
          time: "刚刚",
        });
      }
      render();
      showToast(`已更新「${ename}」`);
    } else if (act === "toggle-card-comment") {
      const eid = btn.dataset.eid;
      STATE.commentEntityId = STATE.commentEntityId === eid ? null : eid;
      STATE.commentDraft = "";
      STATE.selToolbar = null;
      render();
    } else if (act === "submit-card-comment") {
      const eid = btn.dataset.eid;
      const ename = btn.dataset.name;
      const txt = STATE.commentDraft.trim();
      STATE.commentEntityId = null;
      STATE.commentDraft = "";
      if (txt) runLiveChatAction(`${ename}：${txt}`, "feedback", eid);
      else render();
    } else if (act === "sel-condense") {
      const st = STATE.selToolbar;
      STATE.selToolbar = null;
      if (st) runLiveChatAction(`精简${st.entityName}`, "feedback", st.entityId);
    } else if (act === "sel-rewrite") {
      const st = STATE.selToolbar;
      STATE.selToolbar = null;
      if (st) {
        STATE.composerText = `【${st.entityName}】把“${st.text}”改写得更精炼：`;
        render();
        document.getElementById("composer-input")?.focus();
      }
    } else if (act === "sel-comment") {
      const st = STATE.selToolbar;
      STATE.selToolbar = null;
      if (st) {
        STATE.commentEntityId = st.entityId;
        STATE.commentDraft = "";
        render();
      }
    } else if (act === "sel-evidence") {
      const st = STATE.selToolbar;
      STATE.selToolbar = null;
      if (st) {
        STATE.evidenceEntityId = st.entityId;
        render();
      }
    } else if (act === "go-welcome") {
      STATE.view = "welcome";
      STATE.popover = null;
      render();
    } else if (act === "go-view") {
      STATE.view = btn.dataset.view;
      STATE.popover = null;
      if (STATE.view === "connectors") await loadConnectorsData();
      if (STATE.view === "dashboard") await refreshSidebarCounts();
      if (STATE.view === "inbox") await loadInbox();
      render();
    } else if (act === "select-period") {
      await switchPeriod(btn.dataset.period, true);
    } else if (act === "toggle-popover") {
      STATE.popover = STATE.popover === btn.dataset.pop ? null : btn.dataset.pop;
      render();
    } else if (act === "toggle-artifact") {
      STATE.artifactOpen = !STATE.artifactOpen;
      if (!STATE.artifactOpen) STATE.artifactFull = false;
      render();
    } else if (act === "toggle-artifact-full") {
      STATE.artifactFull = !STATE.artifactFull;
      render();
    } else if (act === "focus-artifact") {
      STATE.artifactOpen = true;
      STATE.artifactTab = btn.dataset.tab;
      if (STATE.artifactTab !== "report") STATE.evidenceEntityId = null;
      render();
    } else if (act === "print-report") {
      STATE.artifactOpen = true;
      STATE.artifactTab = "report";
      render();
      setTimeout(() => window.print(), 100);
    } else if (act === "toggle-trace") {
      const m = STATE.messages.find((x) => x.id === btn.dataset.mid);
      if (m && m.trace) {
        m.trace.open = !m.trace.open;
        render();
      }
    } else if (act === "run-popo-login") {
      showToast("正在连接 POPO 认证服务…");
      const res = await api("/api/connectors/popo/login", { method: "POST", body: "{}" });
      if (STATE.view === "task") {
        STATE.messages.push({
          id: "login-" + Date.now(),
          role: "ai",
          time: "刚刚",
          text: res.detail || "已尝试拉起 POPO 登录",
        });
        render();
        scrollChatBottom();
      }
      showToast(res.detail || "已尝试拉起 POPO 登录");
    } else if (act === "run-popo-sync") {
      const res = await api("/api/connectors/popo/sync", { method: "POST", body: "{}" });
      STATE.report = res.report;
      await loadConnectorsData();
      await refreshSidebarCounts();
      render();
      showToast(res.result.detail);
    } else if (act === "run-popo-sync-chat") {
      runLiveChatAction("实时抓取 POPO 本周工作内容", "sync_and_summarize");
    } else if (act === "quick-text") {
      runLiveChatAction(btn.dataset.text, "auto");
    } else if (act === "send-chat") {
      const v = STATE.composerText;
      STATE.composerText = "";
      runLiveChatAction(v, "auto");
    } else if (act === "toggle-voice") {
      toggleVoice();
    } else if (act === "toggle-skill") {
      const sk = STATE.skills.find((x) => x.id === btn.dataset.sid);
      if (sk) {
        sk.active = !sk.active;
        saveSkillsPref();
        render();
      }
    } else if (act === "insert-mention") {
      STATE.composerText = (STATE.composerText ? STATE.composerText + " " : "") + btn.dataset.val + "\n";
      STATE.popover = null;
      render();
      document.getElementById("composer-input")?.focus();
    } else if (act === "pick-opt") {
      const m = STATE.messages[Number(btn.dataset.midx)];
      const opt = m?.options?.[Number(btn.dataset.oidx)];
      if (opt) runLiveChatAction(opt.command, opt.force_mode || "feedback", opt.entity_id || null);
    } else if (act === "locate-card") {
      STATE.view = "task";
      STATE.artifactOpen = true;
      STATE.artifactTab = "report";
      render();
      requestAnimationFrame(() => scrollToCard(btn.dataset.eid));
    } else if (act === "undo-feedback") {
      const res = await api("/api/feedback/undo", {
        method: "POST",
        body: JSON.stringify({ feedback_id: Number(btn.dataset.fid) }),
      });
      STATE.report = res.report;
      STATE.messages.push({
        id: "undo-" + Date.now(),
        role: "ai",
        time: "刚刚",
        text: "已撤销上一条局部修改，右侧报告已恢复原状。",
      });
      render();
      scrollChatBottom();
      showToast("已撤销修改");
    } else if (act === "card-pin") {
      runLiveChatAction(`把${btn.dataset.name}放到最前面`, "feedback", btn.dataset.eid);
    } else if (act === "card-condense") {
      runLiveChatAction(`精简${btn.dataset.name}`, "feedback", btn.dataset.eid);
    } else if (act === "card-hide") {
      runLiveChatAction(`隐藏${btn.dataset.name}`, "feedback", btn.dataset.eid);
    } else if (act === "card-close") {
      runLiveChatAction(`把${btn.dataset.name}标为已闭环`, "feedback", btn.dataset.eid);
    } else if (act === "apply-brief") {
      const val = (document.getElementById("inline-brief-input")?.value || "").trim();
      const res = await api("/api/report/state", {
        method: "POST",
        body: JSON.stringify({ brief_text: val }),
      });
      STATE.report = res.report;
      STATE.step = Math.max(STATE.step, 3);
      render();
      showToast(val ? `已按「${val}」重排右侧报告优先级` : "已清空汇报侧重");
    } else if (act === "quick-sync-kb") {
      await quickSyncKb();
    } else if (act === "filter-source") {
      STATE.sourceFilter = btn.dataset.src;
      render();
    } else if (act === "jump-stage") {
      STATE.step = Number(btn.dataset.stage);
      STATE.popover = null;
      if (STATE.step === 4) STATE.artifactTab = "checker";
      else STATE.artifactTab = "report";
      render();
    } else if (act === "jump-entity-report") {
      STATE.highlightEntityId = btn.dataset.eid;
      await switchPeriod("two_months", true);
      requestAnimationFrame(() => scrollToCard(btn.dataset.eid));
    } else if (act === "restore-entity") {
      const res = await api(`/api/entities/${encodeURIComponent(btn.dataset.eid)}/restore`, {
        method: "POST",
        body: "{}",
      });
      STATE.report = res.report;
      await refreshSidebarCounts();
      render();
      showToast("已恢复该实体在报表中的展示");
    } else if (act === "save-llm-config") {
      const base_url = (document.getElementById("llm-base-url")?.value || "").trim();
      const model = (document.getElementById("llm-model")?.value || "").trim();
      const api_key = (document.getElementById("llm-api-key")?.value || "").trim();
      const res = await api("/api/llm/config", {
        method: "POST",
        body: JSON.stringify({ provider: "deepseek", base_url, model, api_key }),
      });
      if (STATE.report) STATE.report.llm = res.llm;
      render();
      showToast(res.llm && res.llm.configured ? `已保存大模型配置（${res.llm.model}）` : "配置已更新（尚未填写 API Key）");
    } else if (act === "test-llm-config") {
      showToast("正在测试大模型连通性…");
      const res = await api("/api/llm/test", { method: "POST", body: "{}" });
      showToast(res.detail || (res.ok ? "大模型连通性测试通过" : "连接失败"));
    } else if (act === "run-kb-scan") {
      const dir = (document.getElementById("kb-dir-in")?.value || "").trim();
      const res = await api("/api/connectors/local_kb/scan", {
        method: "POST",
        body: JSON.stringify({ add_directory: dir }),
      });
      STATE.report = res.report;
      await loadConnectorsData();
      render();
      showToast(res.result.detail);
    } else if (act === "run-wx-scan") {
      const dir = (document.getElementById("wx-dir-in")?.value || "").trim();
      const res = await api("/api/connectors/wechat_export/scan", {
        method: "POST",
        body: JSON.stringify({ add_directory: dir }),
      });
      STATE.report = res.report;
      await loadConnectorsData();
      render();
      showToast(res.result.detail);
    } else if (act === "run-browser-extract") {
      const topic = (document.getElementById("br-topic-in")?.value || "").trim();
      const res = await api("/api/connectors/browser/extract", {
        method: "POST",
        body: JSON.stringify({ topic }),
      });
      STATE.report = res.report;
      await loadConnectorsData();
      render();
      showToast(res.result.detail);
    } else if (act === "run-cli-probe") {
      STATE.cliProbeResult = await api("/api/connectors/cli/probe", { method: "POST", body: "{}" });
      await loadConnectorsData();
      render();
      showToast(STATE.cliProbeResult.detail);
    } else if (act === "toggle-win-ctx") {
      const cur = STATE.connectorsData?.connectors?.find((c) => c.id === "window_context");
      await api("/api/connectors/window_context/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: !(cur && cur.enabled) }),
      });
      await loadConnectorsData();
      render();
    } else if (act === "capture-win-ctx") {
      const res = await api("/api/connectors/window_context/capture", { method: "POST", body: "{}" });
      STATE.report = res.report;
      await loadConnectorsData();
      render();
      showToast(res.result.detail);
    } else if (act === "mem-preset") {
      askMemory(btn.dataset.q);
    } else if (act === "mem-send") {
      askMemory();
    } else if (act === "reset-demo") {
      const res = await api("/api/data/clear", { method: "POST", body: "{}" });
      STATE.report = res.report;
      STATE.periodKey = "week";
      STATE.step = 1;
      STATE.highlightEntityId = null;
      await refreshSidebarCounts();
      if (STATE.view === "connectors") await loadConnectorsData();
      seedInitialMessages(STATE.report);
      render();
      showToast("已清空本地数据");
    }
  });

  window.addEventListener("resize", () => {
    if (STATE.tourActive) positionTourSpotlight();
  });

  // ===================== BOOT =====================
  async function boot() {
    try {
      const [rep, ent] = await Promise.all([api("/api/report"), api("/api/entities"), loadInbox(), loadSettings()]);
      STATE.report = rep;
      STATE.entities = ent.entities || [];
      seedInitialMessages(rep);
      STATE.sessionMessages[STATE.periodKey] = STATE.messages;
      if (STATE.settings && !STATE.settings.onboarding_completed) {
        STATE.onboardingOpen = true;
        STATE.onboardingStep = 1;
      }
      render();
    } catch (err) {
      document.getElementById("app").innerHTML = `<div style="padding:40px;color:#d92b5a;">初始化失败：${esc(err.message)}</div>`;
    }
  }

  boot();
})();
