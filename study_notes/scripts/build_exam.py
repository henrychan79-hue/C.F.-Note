#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent builder for study_notes/exam.html — Mock Exam & Variant Calculation Drill.
Embeds all 680 Qs / 14 revised Qs / 15 【修订】 tags from study_notes/parsed_qb/ch1.json..ch7.json
for 100% offline file:// execution (ZERO fetch(), ZERO external dependencies).

Tab 1: 限时模拟卷 (cfnote_exam_draft_v1, cfnote_exam_history_v1, syncs original mistakes to cfnote_qb_ch*)
Tab 2: 变式计算 (23 verified course generators across Ch2–Ch7, NO DuPont / stock valuation, cfnote_drill_stats_v1)
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # study_notes/
PQB_DIR = ROOT / "parsed_qb"
OUT_HTML = ROOT / "exam.html"

CHAPTER_META = [
    (1, "01", "财务管理概论", "./第1章_财务管理概论_交互版.html"),
    (2, "02", "货币时间价值", "./第2章_货币时间价值_交互版.html"),
    (3, "03", "长期筹资方式", "./第3章_长期筹资方式_交互版.html"),
    (4, "04", "资本结构决策", "./第4章_资本结构决策_交互版.html"),
    (5, "05", "投资决策（原理+实务）", "./第5章_投资决策（原理+实务）_交互版.html"),
    (6, "06", "营运资本管理", "./第6章_营运资本管理_交互版.html"),
    (7, "07", "利润分配", "./第7章_利润分配_交互版.html"),
]


def safe_json_for_script(obj) -> str:
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    s = s.replace("</", "<\\/")
    s = s.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return s


def load_bank():
    chapters = []
    questions = []
    rq_tot = 0
    rt_tot = 0
    for ch, num, title, href in CHAPTER_META:
        items = json.loads((PQB_DIR / f"ch{ch}.json").read_text(encoding="utf-8"))
        rq = sum(1 for q in items if q.get("is_revised"))
        rt = sum(
            (str(q.get("stem", "")) + str(q.get("answer", "")) + str(q.get("analysis", ""))).count("【修订】")
            for q in items
        )
        rq_tot += rq
        rt_tot += rt
        chapters.append({"ch": ch, "num": num, "title": title, "href": href, "key": f"cfnote_qb_ch{ch}", "total": len(items), "revQ": rq, "revTags": rt})
        for q in items:
            questions.append({
                "ch": ch,
                "id": q["id"],
                "type": q["type"],
                "stem": q["stem"],
                "options": q.get("options", {}),
                "answer": q.get("answer", ""),
                "analysis": q.get("analysis", ""),
                "is_revised": bool(q.get("is_revised")),
            })
    assert len(questions) == 680 and rq_tot == 14 and rt_tot == 15
    return chapters, questions


def build_html(chapters, questions) -> str:
    payload = safe_json_for_script({"chapters": chapters, "questions": questions})
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="author" content="Beria">
<title>C.F. Note · 模拟考与变式计算</title>
<style>
:root {{
  --canvas: #faf9f5;
  --surface-soft: #f5f0e8;
  --surface-card: #efe9de;
  --hairline: #e6dfd8;
  --hairline-soft: #ebe6df;
  --ink: #141413;
  --body-strong: #252523;
  --body: #3d3d3a;
  --muted: #6c6a64;
  --muted-soft: #8e8b82;
  --primary: #cc785c;
  --primary-active: #a9583e;
  --primary-tint: rgba(204, 120, 92, 0.08);
  --success: #467353;
  --error: #9c4242;
  --font-sans: "Microsoft YaHei", "PingFang SC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-serif: Georgia, "Times New Roman", serif;
  --font-mono: "JetBrains Mono", "Cascadia Code", Consolas, ui-monospace, monospace;
  --reading-width: 880px;
  --wide-width: 1020px;
}}

*, *::before, *::after {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{
  margin: 0;
  background: var(--canvas);
  color: var(--body);
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.78;
  -webkit-font-smoothing: antialiased;
}}
.serif-num {{ font-family: var(--font-serif); font-variant-numeric: lining-nums tabular-nums; }}

/* Sticky Topbar */
.topbar {{
  position: sticky;
  top: 0;
  z-index: 50;
  background: rgba(250, 249, 245, 0.94);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--hairline);
}}
.topbar-inner {{
  max-width: var(--wide-width);
  margin: 0 auto;
  padding: 11px 24px;
  display: flex;
  align-items: center;
  gap: 12px;
  overflow-x: auto;
}}
.back-index-link {{
  font-size: 13px;
  font-weight: 500;
  color: var(--muted);
  text-decoration: none;
  white-space: nowrap;
  flex-shrink: 0;
  padding: 4px 12px 4px 0;
  border-right: 1px solid var(--hairline);
}}
.back-index-link:hover {{ color: var(--primary); }}
.brand {{ font-size: 14.5px; font-weight: 600; color: var(--ink); white-space: nowrap; margin-right: auto; flex-shrink: 0; }}
.brand span {{ font-weight: 400; color: var(--muted); font-size: 13px; }}
.tab-switch {{
  display: inline-flex;
  background: var(--surface-soft);
  border: 1px solid var(--hairline);
  border-radius: 8px;
  padding: 2px;
  gap: 2px;
  flex-shrink: 0;
}}
.tab-btn {{
  border: none;
  background: transparent;
  color: var(--muted);
  font-family: var(--font-sans);
  font-size: 13px;
  font-weight: 500;
  padding: 5px 12px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
}}
.tab-btn.active {{ background: var(--canvas); color: var(--ink); font-weight: 600; box-shadow: 0 1px 2px rgba(20, 20, 19, 0.06); }}
.nav-err-link {{ font-size: 12.8px; color: var(--muted); text-decoration: none; white-space: nowrap; flex-shrink: 0; }}
.nav-err-link:hover {{ color: var(--primary); }}

/* Main Container */
.container {{ max-width: var(--reading-width); margin: 0 auto; padding: 34px 24px 80px; }}
.hero {{ padding-bottom: 18px; border-bottom: 1px solid var(--hairline); margin-bottom: 22px; }}
.hero h1 {{ margin: 0 0 4px; font-size: 27px; font-weight: 600; letter-spacing: -0.02em; color: var(--ink); }}
.hero-en {{ font-family: var(--font-serif); font-style: italic; font-size: 14px; color: var(--muted-soft); margin-bottom: 8px; }}
.hero-sub {{ margin: 0; font-size: 13.5px; color: var(--muted); }}
.panel {{ display: none; }}
.panel.active {{ display: block; }}

/* Cards & Controls */
.card {{
  background: var(--surface-soft);
  border: 1px solid var(--hairline);
  border-radius: 10px;
  padding: 18px 20px;
  margin-bottom: 18px;
}}
.card-white {{
  background: #fff;
  border: 1px solid var(--hairline);
  border-radius: 10px;
  padding: 18px 20px;
  margin-bottom: 16px;
}}
.sec-label {{ font-size: 12.5px; font-weight: 600; color: var(--ink); margin-bottom: 8px; }}
.chip-group {{ display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }}
.chip {{
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--body);
  font-family: var(--font-sans);
  font-size: 12.5px;
  font-weight: 500;
  padding: 5px 11px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
}}
.chip:hover {{ border-color: var(--primary); color: var(--primary-active); }}
.chip.active {{ background: var(--ink); border-color: var(--ink); color: var(--canvas); }}
.chip.accent.active {{ background: var(--primary); border-color: var(--primary); color: #fff; }}
.setup-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 14px; }}
.field-row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px; font-size: 13px; color: var(--body); }}
.num-input, .sel-input {{
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 13px;
  padding: 5px 9px;
  border-radius: 6px;
}}
.num-input {{ width: 82px; font-family: var(--font-mono); }}
.btn-primary {{
  border: 1px solid var(--primary);
  background: var(--primary);
  color: #fff;
  font-family: var(--font-sans);
  font-size: 13.5px;
  font-weight: 500;
  padding: 8px 18px;
  border-radius: 7px;
  cursor: pointer;
  white-space: nowrap;
}}
.btn-primary:hover {{ background: var(--primary-active); border-color: var(--primary-active); }}
.btn-sub {{
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--body-strong);
  font-family: var(--font-sans);
  font-size: 12.8px;
  font-weight: 500;
  padding: 5px 12px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
}}
.btn-sub:hover {{ border-color: var(--primary); color: var(--primary-active); }}
.btn-sub.active-ok {{ background: #f2f7f3; border-color: var(--success); color: var(--success); }}
.btn-sub.active-bad {{ background: rgba(156, 66, 66, 0.08); border-color: var(--error); color: var(--error); }}
.btn-danger:hover {{ border-color: var(--error); color: var(--error); }}

/* Draft restore banner */
.draft-banner {{
  display: none;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  background: var(--primary-tint);
  border: 1px solid rgba(204, 120, 92, 0.35);
  border-radius: 8px;
  padding: 11px 15px;
  margin-bottom: 16px;
  font-size: 13.5px;
}}
.draft-banner.show {{ display: flex; }}

/* Active Exam Header & Navigator */
.exam-status-bar {{
  position: sticky;
  top: 56px;
  z-index: 30;
  background: rgba(245, 240, 232, 0.96);
  backdrop-filter: blur(6px);
  border: 1px solid var(--hairline);
  border-radius: 9px;
  padding: 10px 14px;
  margin-bottom: 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}}
.timer-display {{
  font-family: var(--font-serif);
  font-variant-numeric: lining-nums tabular-nums;
  font-size: 20px;
  color: var(--ink);
}}
.timer-display.urgent {{ color: var(--primary-active); font-weight: 700; }}
.q-grid {{
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 16px;
}}
.q-nav-btn {{
  width: 32px;
  height: 30px;
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 12px;
  border-radius: 5px;
  cursor: pointer;
  position: relative;
}}
.q-nav-btn.answered {{ background: #efe9de; color: var(--ink); border-color: #d6ccc0; }}
.q-nav-btn.current {{ border-color: var(--primary); color: var(--primary-active); font-weight: 700; box-shadow: 0 0 0 1px var(--primary); }}
.q-nav-btn.starred::after {{
  content: "";
  position: absolute;
  top: 2px;
  right: 2px;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--primary);
}}
.q-nav-btn.res-ok {{ background: #eef6ef; border-color: var(--success); color: var(--success); }}
.q-nav-btn.res-bad {{ background: #fbf1f1; border-color: var(--error); color: var(--error); }}

/* Question Card */
.badge {{
  display: inline-block;
  font-size: 11px;
  font-weight: 500;
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid var(--hairline);
  background: var(--surface-soft);
  color: var(--muted);
  white-space: nowrap;
  line-height: 1.45;
}}
.badge-rev {{ background: transparent; color: var(--success); border-color: rgba(70, 115, 83, 0.35); }}
.badge-var {{ background: transparent; color: var(--primary-active); border-color: rgba(204, 120, 92, 0.45); }}
.badge-ok {{ background: #f2f7f3; color: var(--success); border-color: rgba(70, 115, 83, 0.35); }}
.badge-bad {{ background: #fbf3f3; color: var(--error); border-color: rgba(156, 66, 66, 0.35); }}
.q-head {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }}
.q-meta {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
.q-stem {{ font-size: 15.2px; line-height: 1.82; color: var(--body-strong); margin-bottom: 14px; }}
.opt-list {{ display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px; }}
.opt-btn {{
  display: flex;
  align-items: flex-start;
  gap: 10px;
  width: 100%;
  text-align: left;
  border: 1px solid var(--hairline);
  background: #fff;
  color: var(--body);
  font-family: var(--font-sans);
  font-size: 14.2px;
  line-height: 1.6;
  padding: 10px 13px;
  border-radius: 7px;
  cursor: pointer;
}}
.opt-btn:hover:not(:disabled) {{ border-color: var(--primary); background: var(--primary-tint); }}
.opt-btn.selected {{ border-color: var(--primary); background: var(--primary-tint); color: var(--ink); }}
.opt-btn.correct {{ border-color: var(--success); background: #f2f7f3; color: #1f3d28; }}
.opt-btn.wrong {{ border-color: var(--error); background: #fbf3f3; color: #5e2222; }}
.opt-key {{ font-family: var(--font-mono); font-size: 12.5px; font-weight: 600; min-width: 18px; color: var(--muted); }}
.draft-area {{
  width: 100%;
  min-height: 92px;
  border: 1px solid var(--hairline);
  border-radius: 7px;
  padding: 10px 12px;
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.65;
  color: var(--ink);
  background: var(--canvas);
  resize: vertical;
}}
.ans-box {{
  margin-top: 12px;
  border: 1px solid var(--hairline);
  border-left: 3px solid var(--muted);
  background: var(--surface-soft);
  border-radius: 0 7px 7px 0;
  padding: 12px 15px;
  font-size: 13.8px;
  line-height: 1.78;
}}
.ans-box.ok {{ border-left-color: var(--success); }}
.ans-box.bad {{ border-left-color: var(--error); }}

/* Result Summary */
.result-metrics {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 16px; }}
.metric-box {{ background: var(--surface-soft); border: 1px solid var(--hairline); border-radius: 8px; padding: 12px 14px; }}
.metric-label {{ font-size: 12px; color: var(--muted); }}
.metric-val {{ font-family: var(--font-serif); font-variant-numeric: lining-nums tabular-nums; font-size: 26px; color: var(--ink); line-height: 1.25; }}
.metric-box.accent .metric-val {{ color: var(--primary-active); }}
.weak-row {{ display: flex; align-items: center; gap: 10px; padding: 6px 0; border-bottom: 1px solid var(--hairline-soft); font-size: 13px; }}
.weak-row:last-child {{ border-bottom: none; }}
.weak-bar-bg {{ flex: 1; height: 6px; background: var(--hairline); border-radius: 3px; overflow: hidden; }}
.weak-bar-fill {{ height: 100%; background: var(--primary); }}
.weak-link {{ color: var(--primary-active); text-decoration: none; font-size: 12.2px; white-space: nowrap; }}
.weak-link:hover {{ text-decoration: underline; }}

/* History table */
.hist-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
.hist-table th {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--ink); color: var(--ink); font-weight: 600; font-size: 12px; }}
.hist-table td {{ padding: 9px 10px; border-bottom: 1px solid var(--hairline-soft); color: var(--body); }}

/* Drill Specific */
.drill-stats-row {{ display: flex; flex-wrap: wrap; gap: 16px; font-size: 13px; color: var(--muted); margin-bottom: 12px; }}
.drill-stats-row strong {{ color: var(--ink); font-family: var(--font-serif); font-variant-numeric: lining-nums tabular-nums; font-size: 15px; }}
.drill-answer-row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin: 14px 0 10px; }}
.drill-input {{
  width: 180px;
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 15px;
  padding: 7px 11px;
  border-radius: 7px;
}}
.drill-input:focus {{ outline: none; border-color: var(--primary); }}
.hint-box {{
  display: none;
  margin-top: 10px;
  padding: 10px 14px;
  background: var(--surface-soft);
  border-left: 2px solid var(--primary);
  border-radius: 0 6px 6px 0;
  font-size: 13.5px;
}}
.hint-box.show {{ display: block; }}
.factor-details {{
  margin-top: 16px;
  border: 1px solid var(--hairline);
  border-radius: 8px;
  background: var(--canvas);
  padding: 10px 14px;
}}
.factor-details summary {{ cursor: pointer; font-size: 13.2px; font-weight: 600; color: var(--ink); }}
.factor-out {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 10px; }}
.f-cell {{ background: var(--surface-soft); border: 1px solid var(--hairline); border-radius: 6px; padding: 8px 10px; text-align: center; }}
.f-cell-lbl {{ font-size: 11.5px; color: var(--muted); }}
.f-cell-val {{ font-family: var(--font-mono); font-size: 14.5px; font-weight: 600; color: var(--ink); margin-top: 2px; }}

/* Shortcut bar & help popover */
.kbd-hint {{ margin-top: 20px; text-align: center; font-size: 11.5px; color: var(--muted-soft); }}
.kbd-pop {{
  position: fixed;
  right: 20px;
  bottom: 20px;
  z-index: 95;
  display: none;
  width: min(300px, calc(100vw - 40px));
  background: rgba(250, 249, 245, 0.96);
  backdrop-filter: blur(6px);
  border: 1px solid var(--hairline);
  border-radius: 10px;
  padding: 14px 16px;
  box-shadow: 0 12px 32px rgba(20, 20, 19, 0.12);
  font-size: 12.5px;
}}
.kbd-pop.open {{ display: block; }}
.kbd-row {{ display: flex; justify-content: space-between; padding: 3px 0; border-bottom: 1px solid var(--hairline-soft); }}
.kbd-row:last-child {{ border-bottom: none; }}
kbd {{ font-family: var(--font-mono); font-size: 11px; background: var(--surface-soft); border: 1px solid var(--hairline); border-radius: 3px; padding: 0 5px; }}

/* Footer Colophon */
footer.cf-sig-footer {{
  margin-top: 44px;
  padding-top: 20px;
  border-top: 1px solid var(--hairline);
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 20px;
  flex-wrap: wrap;
  font-size: 12.5px;
  color: var(--muted);
}}
.cf-footer-copy {{ flex: 1 1 360px; min-width: 0; }}
.cf-sig {{
  font-family: var(--font-serif);
  font-style: italic;
  font-weight: 400;
  letter-spacing: 0.04em;
  color: var(--muted-soft);
  pointer-events: none;
  user-select: none;
  white-space: nowrap;
  font-size: 13.5px;
  opacity: 0.85;
  margin-left: auto;
}}
.toast {{
  position: fixed;
  left: 50%;
  bottom: 24px;
  transform: translateX(-50%) translateY(10px);
  z-index: 120;
  background: #2e2925;
  color: #faf9f5;
  font-size: 13px;
  padding: 8px 16px;
  border-radius: 7px;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s, transform 0.2s;
}}
.toast.show {{ opacity: 0.94; transform: translateX(-50%) translateY(0); }}

/* Print Modes */
#printSheet {{ display: none; }}
@media (max-width: 720px) {{
  .container {{ padding: 22px 16px 64px; }}
  .topbar-inner {{ padding: 10px 14px; gap: 8px; }}
  .brand {{ font-size: 13px; }}
  .setup-grid, .result-metrics, .factor-out {{ grid-template-columns: 1fr; }}
  .result-metrics {{ grid-template-columns: repeat(2, 1fr); }}
  .factor-out {{ grid-template-columns: repeat(2, 1fr); }}
  .exam-status-bar {{ top: 50px; }}
  .kbd-hint, .kbd-pop {{ display: none !important; }}
}}
@media print {{
  .topbar, .panel, .kbd-hint, .kbd-pop, .toast {{ display: none !important; }}
  body {{ background: #fff !important; color: #000 !important; }}
  .container {{ max-width: 100% !important; padding: 0 !important; }}
  #printSheet {{ display: block !important; }}
  .p-q {{ break-inside: avoid; border-bottom: 1px solid #ddd; padding: 10px 0; font-size: 12.5px; line-height: 1.65; }}
  .p-ans {{ margin-top: 6px; padding: 6px 10px; background: #f8f8f8; border-left: 2px solid #888; font-size: 12px; }}
  body.print-blank .p-ans {{ display: none !important; }}
  body.print-blank .p-space {{ display: block; height: 42px; border-bottom: 1px dashed #ccc; margin-top: 6px; }}
  body.print-full .p-space {{ display: none !important; }}
  .cf-sig {{ opacity: 1 !important; color: #666 !important; }}
}}
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <a class="back-index-link" data-cf-back="index" href="./index.html" title="返回总目录">← 目录</a>
    <div class="brand">C.F. Note · <span>模拟考</span></div>
    <div class="tab-switch" role="tablist">
      <button type="button" class="tab-btn active" id="tabBtnExam" role="tab" aria-selected="true">限时模拟卷</button>
      <button type="button" class="tab-btn" id="tabBtnDrill" role="tab" aria-selected="false">变式计算</button>
    </div>
    <a class="nav-err-link" href="./mistakes.html">错题本</a>
  </div>
</header>

<main class="container">
  <section class="hero">
    <h1>模拟考与变式计算</h1>
    <div class="hero-en">Mock Exam &amp; Drill</div>
    <p class="hero-sub">内嵌全书 <span class="serif-num">680</span> 题（<span class="serif-num">14</span> 道【修订】题 / <span class="serif-num">15</span> 处标记）与 <span class="serif-num">23</span> 组课程实证计算变式生成器，完全离线运行。</p>
  </section>

  <!-- TAB 1: TIMED MOCK EXAM -->
  <section class="panel active" id="panelExam">
    <div class="draft-banner" id="draftBanner">
      <span id="draftBannerText">检测到未完成的模拟卷草稿。</span>
      <div class="chip-group">
        <button type="button" class="btn-primary" id="btnRestoreDraft" style="padding:5px 12px;font-size:12.5px;">继续答题</button>
        <button type="button" class="btn-sub btn-danger" id="btnDiscardDraft">放弃草稿</button>
      </div>
    </div>

    <!-- Setup View -->
    <div id="examSetupView">
      <div class="card">
        <div class="sec-label">组卷范围</div>
        <div class="chip-group" id="scopeChapters"></div>
        <div class="setup-grid">
          <div>
            <div class="sec-label">题量与时长预设</div>
            <div class="chip-group" id="presetBar">
              <button type="button" class="chip active" data-n="20" data-m="25">20 题 / 25 分钟</button>
              <button type="button" class="chip" data-n="40" data-m="60">40 题 / 60 分钟</button>
              <button type="button" class="chip" data-n="60" data-m="90">60 题 / 90 分钟</button>
              <button type="button" class="chip" data-n="0" data-m="0">自定义</button>
            </div>
            <div class="field-row" id="customFields" style="margin-top:10px;display:none;">
              <label>题数 <input type="number" class="num-input" id="customCount" min="5" max="100" value="25"></label>
              <label>分钟 <input type="number" class="num-input" id="customMins" min="0" max="180" value="30"> <span style="font-size:11.5px;color:var(--muted);">（0=不限时）</span></label>
            </div>
          </div>
          <div>
            <div class="sec-label">组卷策略</div>
            <div class="field-row" style="margin-bottom:8px;">
              <label>混入变式计算题 <input type="number" class="num-input" id="mixVarCount" min="0" max="6" value="2" style="width:60px;"> 题（0–6）</label>
            </div>
            <div class="field-row" style="flex-direction:column;align-items:flex-start;gap:5px;">
              <label><input type="checkbox" id="optPrioritize" checked> 优先抽未刷 / 错题</label>
              <label><input type="checkbox" id="optIncludeRev" checked> 优先包含【修订】题</label>
              <label><input type="checkbox" id="optUnlimited"> 不限时练习</label>
            </div>
          </div>
        </div>
        <div style="margin-top:16px;display:flex;align-items:center;gap:12px;flex-wrap:wrap;">
          <button type="button" class="btn-primary" id="btnStartExam">开始组卷</button>
          <span style="font-size:12.5px;color:var(--muted);">交卷后仅将原题错题同步至错题本（变式题不污染原题记录）。</span>
        </div>
      </div>

      <div class="card-white">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <div class="sec-label" style="margin:0;">历史模拟考记录</div>
          <button type="button" class="btn-sub btn-danger" id="btnClearHistory" style="font-size:12px;">清空历史</button>
        </div>
        <div id="historyWrap"></div>
      </div>
    </div>

    <!-- Active Exam View -->
    <div id="examRunView" style="display:none;">
      <div class="exam-status-bar">
        <div style="display:flex;align-items:center;gap:14px;">
          <span class="timer-display" id="examTimer">25:00</span>
          <span style="font-size:12.5px;color:var(--muted);" id="examProgressTxt">已答 0 / 20</span>
        </div>
        <div class="chip-group">
          <button type="button" class="btn-sub" id="btnPrintBlankRun">打印空白卷</button>
          <button type="button" class="btn-sub btn-danger" id="btnQuitExam">退出存草稿</button>
          <button type="button" class="btn-primary" id="btnSubmitExam" style="padding:6px 14px;font-size:13px;">交卷判分</button>
        </div>
      </div>
      <div class="q-grid" id="examQGrid"></div>
      <div class="card-white" id="examActiveCard"></div>
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <button type="button" class="btn-sub" id="btnPrevQ">← 上一题 (K)</button>
        <button type="button" class="btn-sub" id="btnStarQ">标星复查</button>
        <button type="button" class="btn-sub" id="btnNextQ">下一题 (J) →</button>
      </div>
    </div>

    <!-- Result View -->
    <div id="examResultView" style="display:none;">
      <div class="card">
        <div class="result-metrics">
          <div class="metric-box accent"><div class="metric-label">折算总分</div><div class="metric-val" id="resScore">0</div></div>
          <div class="metric-box"><div class="metric-label">客观正确率</div><div class="metric-val" id="resAcc">0%</div></div>
          <div class="metric-box"><div class="metric-label">答题用时</div><div class="metric-val" id="resTime">00:00</div></div>
          <div class="metric-box"><div class="metric-label">原题错题已同步</div><div class="metric-val" id="resSynced">0</div></div>
        </div>
        <div class="sec-label">各章薄弱度（点击直达错题本）</div>
        <div id="resWeakBars"></div>
        <div style="margin-top:14px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
          <div class="chip-group" id="resFilterBar">
            <button type="button" class="chip active" data-rf="all">全部</button>
            <button type="button" class="chip" data-rf="wrong">错题</button>
            <button type="button" class="chip" data-rf="var">变式题</button>
          </div>
          <div class="chip-group">
            <button type="button" class="btn-sub" id="btnPrintBlankRes">打印空白卷</button>
            <button type="button" class="btn-sub" id="btnPrintFullRes">打印含解析卷</button>
            <button type="button" class="btn-primary" id="btnNewExam" style="padding:6px 14px;font-size:13px;">再组一卷</button>
          </div>
        </div>
      </div>
      <div id="resReviewList"></div>
    </div>

    <div class="kbd-hint">快捷键：A–D / 1–4 作答 · J/K 切题 · Enter 提交多选/下一题 · ? 帮助</div>
  </section>

  <!-- TAB 2: VARIANT CALCULATION DRILL -->
  <section class="panel" id="panelDrill">
    <div class="card">
      <div class="drill-stats-row">
        <span>累计练习：<strong id="drTotal">0</strong> 题</span>
        <span>答对：<strong id="drOk">0</strong> 题</span>
        <span>正确率：<strong id="drAcc">—</strong></span>
        <span style="margin-left:auto;"><button type="button" class="btn-sub btn-danger" id="btnResetDrill" style="font-size:12px;padding:3px 9px;">重置统计</button></span>
      </div>
      <div class="sec-label">按章节筛选（仅含本课程已核实公式）</div>
      <div class="chip-group" id="drillChBar" style="margin-bottom:10px;"></div>
      <div class="field-row">
        <label for="drillGenSel" style="font-size:12.5px;font-weight:600;color:var(--ink);">公式题型：</label>
        <select id="drillGenSel" class="sel-input" style="max-width:100%;"></select>
        <span id="drillCurStat" style="font-size:12px;color:var(--muted);"></span>
      </div>
    </div>

    <div class="card-white" id="drillCard">
      <div class="q-head">
        <div class="q-meta">
          <span class="badge badge-var" id="drChBadge">Ch.02</span>
          <span class="badge" id="drNameBadge">复利终值</span>
        </div>
        <button type="button" class="btn-sub" id="btnNewDrill">换一组数字</button>
      </div>
      <div class="q-stem" id="drStem"></div>
      <div class="drill-answer-row">
        <input type="text" inputmode="decimal" class="drill-input" id="drInput" placeholder="输入数值（回车核对）">
        <span id="drUnit" style="font-size:13.5px;color:var(--muted);"></span>
        <button type="button" class="btn-primary" id="btnCheckDrill">核对答案</button>
      </div>
      <div id="drFeedback"></div>
      <div class="chip-group" style="margin-top:12px;">
        <button type="button" class="btn-sub" id="btnToggleFormula">显示公式提示</button>
        <button type="button" class="btn-sub" id="btnToggleDeriv">显示推导过程</button>
      </div>
      <div class="hint-box" id="drFormulaBox"></div>
      <div class="hint-box" id="drDerivBox"></div>
    </div>

    <details class="factor-details">
      <summary>折叠系数速查条（FVIF / PVIF / FVIFA / PVIFA）</summary>
      <div class="field-row" style="margin-top:10px;">
        <label>折现率 <em>i</em> <select id="facRate" class="sel-input"></select></label>
        <label>期数 <em>n</em> <select id="facN" class="sel-input"></select></label>
      </div>
      <div class="factor-out" id="factorOut"></div>
    </details>
  </section>

  <div id="printSheet"></div>

  <footer class="cf-sig-footer">
    <div class="cf-footer-copy">说明：模拟考草稿存 <code>cfnote_exam_draft_v1</code>，历史记录存 <code>cfnote_exam_history_v1</code>，变式统计存 <code>cfnote_drill_stats_v1</code>；仅原题错题同步至各章记录供错题本聚合。</div>
    <span class="cf-sig" data-cf-sig="beria">— Beria</span>
  </footer>
</main>

<div class="kbd-pop" id="kbdPop">
  <div style="display:flex;justify-content:space-between;align-items:center;font-weight:600;color:var(--ink);margin-bottom:8px;">
    <span>模拟考快捷键</span><button type="button" class="btn-sub" id="kbdPopClose" style="padding:1px 6px;font-size:11px;">ESC</button>
  </div>
  <div class="kbd-row"><span>选择选项（判断 1/A=对，2/B=错）</span><span><kbd>A</kbd>–<kbd>D</kbd> / <kbd>1</kbd>–<kbd>4</kbd></span></div>
  <div class="kbd-row"><span>上一题 / 下一题</span><span><kbd>K</kbd> / <kbd>J</kbd></span></div>
  <div class="kbd-row"><span>变式核对 / 下一题</span><span><kbd>Enter</kbd></span></div>
  <div class="kbd-row"><span>开关此帮助</span><span><kbd>?</kbd></span></div>
</div>
<div class="toast" id="toast"></div>

<script>
(function () {{
  const BANK = {payload};
  const CHAPTERS = BANK.chapters;
  const QUESTIONS = BANK.questions;
  const CH_MAP = new Map();
  CHAPTERS.forEach(c => CH_MAP.set(c.ch, c));

  const DRAFT_KEY = "cfnote_exam_draft_v1";
  const HIST_KEY = "cfnote_exam_history_v1";
  const DRILL_KEY = "cfnote_drill_stats_v1";

  function lsGet(k) {{ try {{ return localStorage.getItem(k); }} catch (e) {{ return null; }} }}
  function lsSet(k, v) {{ try {{ localStorage.setItem(k, v); }} catch (e) {{}} }}
  function lsDel(k) {{ try {{ localStorage.removeItem(k); }} catch (e) {{}} }}

  function escHtml(s) {{
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }}
  function fmtText(s) {{ return escHtml(s).replace(/\\r?\\n/g, "<br>"); }}
  function r2(x) {{ return Math.round((x + Number.EPSILON) * 100) / 100; }}
  function r4(x) {{ return Math.round((x + Number.EPSILON) * 10000) / 10000; }}
  function pick(arr) {{ return arr[Math.floor(Math.random() * arr.length)]; }}
  function randInt(lo, hi) {{ return lo + Math.floor(Math.random() * (hi - lo + 1)); }}
  function pvifa(i, n) {{ return i === 0 ? n : (1 - Math.pow(1 + i, -n)) / i; }}
  function fvifa(i, n) {{ return i === 0 ? n : (Math.pow(1 + i, n) - 1) / i; }}

  let toastT = null;
  function showToast(msg) {{
    const el = document.getElementById("toast");
    el.textContent = msg; el.classList.add("show");
    clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove("show"), 2200);
  }}

  // =========================================================================
  // VERIFIED VARIANT CALCULATION GENERATORS (23 course formulas ONLY!)
  // No DuPont analysis, no stock valuation. Every generator guarantees finite
  // positive textbook outputs, explicit unit/decimal hints, and exact steps.
  // =========================================================================
  const GENERATORS = [
    // Ch 2: 货币时间价值
    {{
      id: "ch2_compound_fv", ch: 2, name: "复利终值 FV", unit: "元", absTol: 0.05, relTol: 0.002,
      formula: "FV = PV × (1 + i)^n",
      gen() {{
        const pv = pick([5000, 8000, 10000, 12000, 20000, 50000]);
        const iPct = pick([4, 5, 6, 8, 10, 12]);
        const n = randInt(2, 6);
        const i = iPct / 100;
        const fv = pv * Math.pow(1 + i, n);
        return {{
          stem: `将 ${{pv.toLocaleString()}} 元存入银行，年利率 ${{iPct}}%（按年复利计息），存期 ${{n}} 年。求到期本利和（元，保留 2 位小数）。`,
          answer: r2(fv),
          steps: `FV = ${{pv}} × (1 + ${{i}})^${{n}} = ${{pv}} × ${{r4(Math.pow(1 + i, n))}} = ${{r2(fv).toFixed(2)}} 元`,
        }};
      }}
    }},
    {{
      id: "ch2_annuity_pv", ch: 2, name: "普通年金现值 PVA", unit: "元", absTol: 0.5, relTol: 0.002,
      formula: "PVA = A × [1 − (1 + i)^(−n)] / i",
      gen() {{
        const a = pick([2000, 3000, 5000, 8000, 10000]);
        const iPct = pick([5, 6, 8, 10, 12]);
        const n = randInt(3, 6);
        const i = iPct / 100;
        const f = pvifa(i, n);
        const ans = a * f;
        return {{
          stem: `未来 ${{n}} 年每年年末收款 ${{a.toLocaleString()}} 元，折现率为 ${{iPct}}%。求该普通年金的现值（元，保留 2 位小数）。`,
          answer: r2(ans),
          steps: `PVIFA(${{iPct}}%, ${{n}}) = [1 − (1 + ${{i}})^(-${{n}})] / ${{i}} = ${{r4(f)}}；PVA = ${{a}} × ${{r4(f)}} = ${{r2(ans).toFixed(2)}} 元`,
        }};
      }}
    }},
    {{
      id: "ch2_ear", ch: 2, name: "有效年利率 EAR", unit: "%", absTol: 0.02, relTol: 0.003,
      formula: "EAR = (1 + r / m)^m − 1",
      gen() {{
        const rPct = pick([6, 8, 10, 12, 16]);
        const m = pick([2, 4, 12]);
        const mLabel = m === 2 ? "半年" : (m === 4 ? "季度" : "月");
        const ear = (Math.pow(1 + rPct / 100 / m, m) - 1) * 100;
        return {{
          stem: `某借款名义年利率为 ${{rPct}}%，按${{mLabel}}复利计息（m = ${{m}}）。求有效年利率 EAR（%，保留 2 位小数，只需填数字）。`,
          answer: r2(ear),
          steps: `EAR = (1 + ${{rPct}}% / ${{m}})^${{m}} − 1 = ${{r2(ear).toFixed(2)}}%`,
        }};
      }}
    }},
    {{
      id: "ch2_capm", ch: 2, name: "CAPM 必要报酬率", unit: "%", absTol: 0.02, relTol: 0.002,
      formula: "Ks = Rf + β × (Rm − Rf)",
      gen() {{
        const rf = pick([2, 2.5, 3, 3.5, 4]);
        const rm = rf + pick([6, 7, 8, 9, 10]);
        const beta = pick([0.8, 1.0, 1.2, 1.25, 1.4, 1.5, 1.6]);
        const ks = rf + beta * (rm - rf);
        return {{
          stem: `无风险报酬率 Rf = ${{rf}}%，市场平均报酬率 Rm = ${{rm}}%，某股票 β = ${{beta}}。按 CAPM 模型计算必要报酬率（%，保留 2 位小数）。`,
          answer: r2(ks),
          steps: `Ks = ${{rf}}% + ${{beta}} × (${{rm}}% − ${{rf}}%) = ${{rf}}% + ${{r2(beta * (rm - rf))}}% = ${{r2(ks).toFixed(2)}}%`,
        }};
      }}
    }},

    // Ch 3: 长期筹资方式
    {{
      id: "ch3_bond_price", ch: 3, name: "债券发行价格", unit: "元", absTol: 0.5, relTol: 0.002,
      formula: "P = (M × r_c) × PVIFA(r_m, n) + M × PVIF(r_m, n)",
      gen() {{
        const m = 1000;
        const rcPct = pick([5, 6, 8, 10]);
        const rmPct = pick([4, 6, 8, 10, 12]);
        const n = randInt(3, 6);
        const c = m * rcPct / 100;
        const rm = rmPct / 100;
        const pvC = c * pvifa(rm, n);
        const pvM = m * Math.pow(1 + rm, -n);
        const p = pvC + pvM;
        const tag = rcPct > rmPct ? "溢价" : (rcPct < rmPct ? "折价" : "平价");
        return {{
          stem: `某公司发行面值 1,000 元、票面年利率 ${{rcPct}}%、期限 ${{n}} 年的债券（每年付息一次，到期还本），发行时市场折现率为 ${{rmPct}}%。求发行价格（元，保留 2 位小数）。`,
          answer: r2(p),
          steps: `年利息 C = ${{c}} 元；利息现值 = ${{c}} × ${{r4(pvifa(rm, n))}} = ${{r2(pvC).toFixed(2)}}；本金现值 = 1000 × ${{r4(Math.pow(1 + rm, -n))}} = ${{r2(pvM).toFixed(2)}}；发行价 = ${{r2(p).toFixed(2)}} 元（${{tag}}发行）`,
        }};
      }}
    }},
    {{
      id: "ch3_lease_rent", ch: 3, name: "融资租赁等额年租金", unit: "元", absTol: 0.5, relTol: 0.002,
      formula: "A = PV / PVIFA(i, n)",
      gen() {{
        const pv = pick([100000, 150000, 200000, 300000]);
        const iPct = pick([6, 8, 10, 12]);
        const n = randInt(3, 5);
        const f = pvifa(iPct / 100, n);
        const ans = pv / f;
        return {{
          stem: `设备租赁本金现值 ${{pv.toLocaleString()}} 元，租期 ${{n}} 年，年折现率 ${{iPct}}%，每年年末等额支付租金。求年租金 A（元，保留 2 位小数）。`,
          answer: r2(ans),
          steps: `PVIFA(${{iPct}}%, ${{n}}) = ${{r4(f)}}；年租金 A = ${{pv}} / ${{r4(f)}} = ${{r2(ans).toFixed(2)}} 元`,
        }};
      }}
    }},

    // Ch 4: 资本结构决策
    {{
      id: "ch4_kd", ch: 4, name: "债务税后资本成本 Kd", unit: "%", absTol: 0.02, relTol: 0.002,
      formula: "Kd = r × (1 − T) / (1 − f)",
      gen() {{
        const rPct = pick([5, 6, 7, 8, 9, 10]);
        const tPct = pick([20, 25]);
        const fPct = pick([0, 1, 2, 3, 4]);
        const kd = rPct * (1 - tPct / 100) / (1 - fPct / 100);
        return {{
          stem: `某长期债务票面利率 ${{rPct}}%，所得税率 ${{tPct}}%，筹资费用率 ${{fPct}}%。求税后资本成本 Kd（%，保留 2 位小数）。`,
          answer: r2(kd),
          steps: `Kd = ${{rPct}}% × (1 − ${{tPct}}%) / (1 − ${{fPct}}%) = ${{r2(kd).toFixed(2)}}%`,
        }};
      }}
    }},
    {{
      id: "ch4_wacc", ch: 4, name: "加权平均资本成本 WACC", unit: "%", absTol: 0.02, relTol: 0.002,
      formula: "WACC = Wd × Kd + We × Ke",
      gen() {{
        const wd = pick([30, 40, 50, 60]);
        const we = 100 - wd;
        const kd = pick([4, 5, 6, 7]);
        const ke = pick([10, 11, 12, 14, 15]);
        const wacc = (wd / 100) * kd + (we / 100) * ke;
        return {{
          stem: `某企业债务占比 ${{wd}}%（税后成本 ${{kd}}%），权益占比 ${{we}}%（资本成本 ${{ke}}%）。求加权平均资本成本 WACC（%，保留 2 位小数）。`,
          answer: r2(wacc),
          steps: `WACC = ${{wd}}% × ${{kd}}% + ${{we}}% × ${{ke}}% = ${{r2((wd / 100) * kd)}}% + ${{r2((we / 100) * ke)}}% = ${{r2(wacc).toFixed(2)}}%`,
        }};
      }}
    }},
    {{
      id: "ch4_dol", ch: 4, name: "营业杠杆系数 DOL", unit: "倍", absTol: 0.02, relTol: 0.003,
      formula: "DOL = MC / (MC − F)",
      gen() {{
        const mc = pick([200, 240, 300, 400, 500]);
        const f = pick([60, 80, 100, 120, 150]).valueOf();
        const fixed = f >= mc - 30 ? Math.floor(mc * 0.4) : f;
        const ebit = mc - fixed;
        const dol = mc / ebit;
        return {{
          stem: `某企业基期边际贡献 MC = ${{mc}} 万元，固定成本 F = ${{fixed}} 万元。求营业杠杆系数 DOL（保留 2 位小数）。`,
          answer: r2(dol),
          steps: `EBIT = ${{mc}} − ${{fixed}} = ${{ebit}} 万元；DOL = ${{mc}} / ${{ebit}} = ${{r2(dol).toFixed(2)}}`,
        }};
      }}
    }},
    {{
      id: "ch4_dfl", ch: 4, name: "财务杠杆系数 DFL", unit: "倍", absTol: 0.02, relTol: 0.003,
      formula: "DFL = EBIT / (EBIT − I)",
      gen() {{
        const ebit = pick([150, 200, 240, 300, 400]);
        const inter = pick([30, 40, 50, 60, 80]);
        const dfl = ebit / (ebit - inter);
        return {{
          stem: `某企业息税前利润 EBIT = ${{ebit}} 万元，年度债务利息 I = ${{inter}} 万元（无优先股）。求财务杠杆系数 DFL（保留 2 位小数）。`,
          answer: r2(dfl),
          steps: `DFL = ${{ebit}} / (${{ebit}} − ${{inter}}) = ${{ebit}} / ${{ebit - inter}} = ${{r2(dfl).toFixed(2)}}`,
        }};
      }}
    }},
    {{
      id: "ch4_dtl", ch: 4, name: "联合杠杆系数 DTL", unit: "倍", absTol: 0.02, relTol: 0.003,
      formula: "DTL = DOL × DFL = MC / (EBIT − I)",
      gen() {{
        const mc = pick([300, 360, 400, 480]);
        const f = pick([100, 120, 140]);
        const inter = pick([40, 50, 60]);
        const ebit = mc - f;
        const dtl = mc / (ebit - inter);
        return {{
          stem: `某企业边际贡献 MC = ${{mc}} 万元，固定成本 F = ${{f}} 万元，利息 I = ${{inter}} 万元。求联合杠杆系数 DTL（保留 2 位小数）。`,
          answer: r2(dtl),
          steps: `EBIT = ${{mc}} − ${{f}} = ${{ebit}}；DTL = ${{mc}} / (${{ebit}} − ${{inter}}) = ${{r2(dtl).toFixed(2)}}`,
        }};
      }}
    }},
    {{
      id: "ch4_eps_ip", ch: 4, name: "EBIT-EPS 无差别点", unit: "万元", absTol: 0.1, relTol: 0.002,
      formula: "EBIT* = (N2 × I1 − N1 × I2) / (N2 − N1)",
      gen() {{
        const n1 = pick([100, 200, 300]);
        const n2 = n1 + pick([50, 100, 150]);
        const i2 = pick([20, 30, 40]);
        const i1 = i2 + pick([40, 60, 80, 100]);
        const ebitStar = (n2 * i1 - n1 * i2) / (n2 - n1);
        return {{
          stem: `方案一（债权）：总利息 ${{i1}} 万元，普通股 ${{n1}} 万股；方案二（股权）：总利息 ${{i2}} 万元，普通股 ${{n2}} 万股。求 EBIT-EPS 无差别点（万元，保留 2 位小数）。`,
          answer: r2(ebitStar),
          steps: `(EBIT − ${{i1}}) / ${{n1}} = (EBIT − ${{i2}}) / ${{n2}} ⇒ EBIT* = (${{n2}}×${{i1}} − ${{n1}}×${{i2}}) / (${{n2}} − ${{n1}}) = ${{r2(ebitStar).toFixed(2)}} 万元`,
        }};
      }}
    }},

    // Ch 5: 投资决策
    {{
      id: "ch5_npv", ch: 5, name: "项目净现值 NPV", unit: "万元", absTol: 0.1, relTol: 0.002,
      formula: "NPV = CF × PVIFA(i, n) − I0",
      gen() {{
        const i0 = pick([100, 150, 200, 240, 300]);
        const cf = pick([40, 50, 60, 80, 100]);
        const iPct = pick([8, 10, 12]);
        const n = randInt(3, 5);
        const pv = cf * pvifa(iPct / 100, n);
        const npv = pv - i0;
        return {{
          stem: `某项目初始投资 ${{i0}} 万元，未来 ${{n}} 年每年年末营业现金净流量 ${{cf}} 万元（无残值），折现率 ${{iPct}}%。求净现值 NPV（万元，保留 2 位小数，负值带负号）。`,
          answer: r2(npv),
          steps: `流入现值 = ${{cf}} × PVIFA(${{iPct}}%, ${{n}}) = ${{cf}} × ${{r4(pvifa(iPct / 100, n))}} = ${{r2(pv).toFixed(2)}}；NPV = ${{r2(pv).toFixed(2)}} − ${{i0}} = ${{r2(npv).toFixed(2)}} 万元`,
        }};
      }}
    }},
    {{
      id: "ch5_pi", ch: 5, name: "获利指数 PI", unit: "倍", absTol: 0.02, relTol: 0.003,
      formula: "PI = [CF × PVIFA(i, n)] / I0",
      gen() {{
        const i0 = pick([100, 120, 160, 200]);
        const cf = pick([45, 50, 60, 75]);
        const iPct = pick([8, 10, 12]);
        const n = randInt(3, 5);
        const pv = cf * pvifa(iPct / 100, n);
        const pi = pv / i0;
        return {{
          stem: `某项目初始投资 ${{i0}} 万元，未来 ${{n}} 年每年年末净现金流入 ${{cf}} 万元，折现率 ${{iPct}}%。求获利指数 PI（保留 2 位小数）。`,
          answer: r2(pi),
          steps: `流入现值 = ${{cf}} × ${{r4(pvifa(iPct / 100, n))}} = ${{r2(pv).toFixed(2)}}；PI = ${{r2(pv).toFixed(2)}} / ${{i0}} = ${{r2(pi).toFixed(2)}}`,
        }};
      }}
    }},
    {{
      id: "ch5_irr", ch: 5, name: "内含报酬率 IRR（线性内插）", unit: "%", absTol: 0.05, relTol: 0.003,
      formula: "IRR = i1 + [NPV1 / (NPV1 − NPV2)] × (i2 − i1)",
      gen() {{
        const i1 = pick([10, 12, 14]);
        const i2 = i1 + 2;
        const npv1 = pick([8, 12, 15, 20, 24]);
        const npv2 = -pick([6, 8, 10, 12, 16]);
        const irr = i1 + (npv1 / (npv1 - npv2)) * (i2 - i1);
        return {{
          stem: `测算某项目时，折现率 ${{i1}}% 对应 NPV = +${{npv1}} 万元，折现率 ${{i2}}% 对应 NPV = ${{npv2}} 万元。用线性内插法估算 IRR（%，保留 2 位小数）。`,
          answer: r2(irr),
          steps: `IRR = ${{i1}}% + [${{npv1}} / (${{npv1}} − (${{npv2}}))] × (${{i2}}% − ${{i1}}%) = ${{i1}}% + ${{r4((npv1 / (npv1 - npv2)) * (i2 - i1))}}% = ${{r2(irr).toFixed(2)}}%`,
        }};
      }}
    }},
    {{
      id: "ch5_pp", ch: 5, name: "静态投资回收期 PP", unit: "年", absTol: 0.02, relTol: 0.002,
      formula: "PP = I0 / CF（各年净现金流量相等时）",
      gen() {{
        const i0 = pick([120, 180, 240, 300, 360]);
        const cf = pick([40, 48, 50, 60, 75, 80]);
        const pp = i0 / cf;
        return {{
          stem: `某项目建设期为 0，初始投资 ${{i0}} 万元，投产后每年营业现金净流量均为 ${{cf}} 万元。求静态投资回收期 PP（年，保留 2 位小数）。`,
          answer: r2(pp),
          steps: `PP = ${{i0}} / ${{cf}} = ${{r2(pp).toFixed(2)}} 年`,
        }};
      }}
    }},

    // Ch 6: 营运资本管理
    {{
      id: "ch6_baumol", ch: 6, name: "鲍曼最佳现金持有量 C*", unit: "元", absTol: 5, relTol: 0.003,
      formula: "C* = √(2 × T × F / K)",
      gen() {{
        const t = pick([100000, 200000, 250000, 360000, 400000]);
        const f = pick([100, 150, 200, 250, 400]);
        const kPct = pick([4, 5, 8, 10]);
        const cStar = Math.sqrt(2 * t * f / (kPct / 100));
        return {{
          stem: `某企业年现金需求总额 T = ${{t.toLocaleString()}} 元，每次交易转换成本 F = ${{f}} 元，有价证券年机会成本率 K = ${{kPct}}%。用鲍曼模型求最佳现金持有量 C*（元，保留 2 位小数）。`,
          answer: r2(cStar),
          steps: `C* = √(2 × ${{t}} × ${{f}} / ${{kPct / 100}}) = √(${{2 * t * f / (kPct / 100)}}) = ${{r2(cStar).toFixed(2)}} 元`,
        }};
      }}
    }},
    {{
      id: "ch6_miller_orr", ch: 6, name: "米勒-奥尔回归点 R", unit: "元", absTol: 5, relTol: 0.003,
      formula: "R = L + ³√(3 × b × σ² / (4 × i))",
      gen() {{
        const l = pick([5000, 10000, 20000]);
        const b = pick([100, 150, 200, 300]);
        const sigma = pick([1000, 2000, 3000]);
        const iDayPct = pick([0.02, 0.03, 0.04, 0.05]);
        const iDay = iDayPct / 100;
        const z = Math.cbrt((3 * b * sigma * sigma) / (4 * iDay));
        const rVal = l + z;
        return {{
          stem: `设定最低现金余额 L = ${{l.toLocaleString()}} 元，每次交易成本 b = ${{b}} 元，日现金流量标准差 σ = ${{sigma.toLocaleString()}} 元，日利率 i = ${{iDayPct}}%。用米勒-奥尔模型求目标回归点 R（元，保留 2 位小数）。`,
          answer: r2(rVal),
          steps: `Z = ³√(3 × ${{b}} × ${{sigma}}² / (4 × ${{iDay}})) = ${{r2(z).toFixed(2)}}；R = ${{l}} + ${{r2(z).toFixed(2)}} = ${{r2(rVal).toFixed(2)}} 元`,
        }};
      }}
    }},
    {{
      id: "ch6_ccc", ch: 6, name: "现金周转期 CCC", unit: "天", absTol: 0.1, relTol: 0.001,
      formula: "CCC = 存货周转期 + 应收账款周转期 − 应付账款周转期",
      gen() {{
        const inv = randInt(35, 75);
        const rec = randInt(25, 55);
        const pay = randInt(20, 45);
        const ccc = inv + rec - pay;
        return {{
          stem: `某企业存货周转期为 ${{inv}} 天，应收账款周转期为 ${{rec}} 天，应付账款周转期为 ${{pay}} 天。求现金周转期 CCC（天）。`,
          answer: ccc,
          steps: `CCC = ${{inv}} + ${{rec}} − ${{pay}} = ${{ccc}} 天`,
        }};
      }}
    }},
    {{
      id: "ch6_eoq", ch: 6, name: "经济订货批量 EOQ*", unit: "件", absTol: 1, relTol: 0.003,
      formula: "EOQ* = √(2 × D × K / Kc)",
      gen() {{
        const d = pick([3600, 4800, 6000, 7200, 9000, 12000]);
        const k = pick([100, 150, 200, 300, 400]);
        const kc = pick([4, 5, 6, 8, 10]);
        const eoq = Math.sqrt((2 * d * k) / kc);
        return {{
          stem: `某材料年需求量 D = ${{d.toLocaleString()}} 件，单次订货成本 K = ${{k}} 元，单位年持有成本 Kc = ${{kc}} 元/件。求经济订货批量 EOQ*（件，保留 2 位小数）。`,
          answer: r2(eoq),
          steps: `EOQ* = √(2 × ${{d}} × ${{k}} / ${{kc}}) = √(${{(2 * d * k) / kc}}) = ${{r2(eoq).toFixed(2)}} 件`,
        }};
      }}
    }},
    {{
      id: "ch6_disc_cost", ch: 6, name: "放弃现金折扣成本率", unit: "%", absTol: 0.05, relTol: 0.003,
      formula: "成本率 = [d / (1 − d)] × [360 / (N − Nd)]",
      gen() {{
        const dPct = pick([1, 2, 3]);
        const nd = pick([10, 15]);
        const n = pick([30, 45, 60]);
        const d = dPct / 100;
        const cost = (d / (1 - d)) * (360 / (n - nd)) * 100;
        return {{
          stem: `供应商信用条件为 “${{dPct}}/${{nd}}, n/${{n}}”。若放弃现金折扣，按一年 360 天计算年化机会成本率（%，保留 2 位小数）。`,
          answer: r2(cost),
          steps: `[${{dPct}}% / (1 − ${{dPct}}%)] × [360 / (${{n}} − ${{nd}})] = ${{r2(cost).toFixed(2)}}%`,
        }};
      }}
    }},

    // Ch 7: 利润分配
    {{
      id: "ch7_residual_div", ch: 7, name: "剩余股利可发总额", unit: "万元", absTol: 0.1, relTol: 0.002,
      formula: "可发股利 = 净利润 − 新增投资 × 目标权益比重",
      gen() {{
        const np = pick([400, 500, 600, 800, 1000]);
        const inv = pick([300, 400, 500, 600]);
        const eqPct = pick([40, 50, 60]);
        const needEq = inv * eqPct / 100;
        const div = np - needEq;
        return {{
          stem: `某公司当年净利润 ${{np}} 万元，次年预计新增投资 ${{inv}} 万元，目标权益资本比重 ${{eqPct}}%。按剩余股利政策计算当年可发放现金股利总额（万元，保留 2 位小数）。`,
          answer: r2(div),
          steps: `需留存权益资金 = ${{inv}} × ${{eqPct}}% = ${{needEq}} 万元；可发股利 = ${{np}} − ${{needEq}} = ${{r2(div).toFixed(2)}} 万元`,
        }};
      }}
    }},
    {{
      id: "ch7_stock_split", ch: 7, name: "股票分割后理论参考价", unit: "元/股", absTol: 0.02, relTol: 0.002,
      formula: "分割后理论股价 = 原每股市价 / 拆股倍数",
      gen() {{
        const p0 = pick([20, 30, 36, 40, 48, 60, 80]);
        const ratio = pick([2, 3, 4]);
        const p1 = p0 / ratio;
        return {{
          stem: `某公司股票当前市价 ${{p0}} 元/股，实施 “1 拆 ${{ratio}}” 股票分割后，理论除权参考价为多少（元/股，保留 2 位小数）？`,
          answer: r2(p1),
          steps: `理论价 = ${{p0}} / ${{ratio}} = ${{r2(p1).toFixed(2)}} 元/股（所有者权益总额不变）`,
        }};
      }}
    }},
  ];
  const GEN_MAP = new Map();
  GENERATORS.forEach(g => GEN_MAP.set(g.id, g));

  // Export generators strictly for optional offline self-test harness (Node)
  if (typeof window !== "undefined") window.__CF_GENERATORS__ = GENERATORS;

  // =========================================================================
  // TAB SWITCH
  // =========================================================================
  const tabBtnExam = document.getElementById("tabBtnExam");
  const tabBtnDrill = document.getElementById("tabBtnDrill");
  const panelExam = document.getElementById("panelExam");
  const panelDrill = document.getElementById("panelDrill");
  let activeTab = "exam";

  function switchTab(t) {{
    activeTab = t;
    const isE = t === "exam";
    tabBtnExam.classList.toggle("active", isE);
    tabBtnDrill.classList.toggle("active", !isE);
    tabBtnExam.setAttribute("aria-selected", String(isE));
    tabBtnDrill.setAttribute("aria-selected", String(!isE));
    panelExam.classList.toggle("active", isE);
    panelDrill.classList.toggle("active", !isE);
  }}
  tabBtnExam.addEventListener("click", () => switchTab("exam"));
  tabBtnDrill.addEventListener("click", () => switchTab("drill"));

  // =========================================================================
  // SHARED JUDGING HELPERS
  // =========================================================================
  function getJudgeLetter(q) {{
    const ans = String(q.answer || "").trim();
    const entries = Object.entries(q.options || {{}});
    if (entries.length === 2) {{
      for (const [k, v] of entries) {{
        if (ans === "正确" && (v.includes("对") || v.includes("正确"))) return k;
        if (ans === "错误" && (v.includes("错") || v.includes("错误"))) return k;
      }}
    }}
    return ans === "正确" ? "A" : (ans === "错误" ? "B" : ans);
  }}
  function checkTol(val, target, absTol, relTol) {{
    if (!Number.isFinite(val)) return false;
    return Math.abs(val - target) <= Math.max(absTol || 0.05, (relTol || 0.002) * Math.abs(target));
  }}
  function fmtSec(sec) {{
    const s = Math.max(0, Math.floor(sec));
    const mm = String(Math.floor(s / 60)).padStart(2, "0");
    const ss = String(s % 60).padStart(2, "0");
    return mm + ":" + ss;
  }}

  // =========================================================================
  // TAB 1: TIMED MOCK EXAM
  // =========================================================================
  let selectedChs = new Set([1, 2, 3, 4, 5, 6, 7]);
  let presetN = 20, presetM = 25;
  let examSession = null; // {{ items, answers, stars, curIdx, limitSec, elapsedSec, startedAt, submitted, result }}
  let timerId = null;

  function renderScopeChapters() {{
    const wrap = document.getElementById("scopeChapters");
    let h = `<button type="button" class="chip${{selectedChs.size === 7 ? " active" : ""}}" data-sc="all">全书 1–7 章</button>`;
    CHAPTERS.forEach(c => {{
      h += `<button type="button" class="chip${{selectedChs.has(c.ch) ? " active" : ""}}" data-sc="${{c.ch}}">Ch.${{c.num}}</button>`;
    }});
    wrap.innerHTML = h;
    wrap.querySelectorAll(".chip").forEach(btn => btn.addEventListener("click", () => {{
      const v = btn.dataset.sc;
      if (v === "all") selectedChs = new Set([1, 2, 3, 4, 5, 6, 7]);
      else {{
        const ch = Number(v);
        if (selectedChs.has(ch) && selectedChs.size > 1) selectedChs.delete(ch);
        else selectedChs.add(ch);
      }}
      renderScopeChapters();
    }}));
  }}

  document.querySelectorAll("#presetBar .chip").forEach(btn => btn.addEventListener("click", () => {{
    document.querySelectorAll("#presetBar .chip").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    presetN = Number(btn.dataset.n);
    presetM = Number(btn.dataset.m);
    document.getElementById("customFields").style.display = presetN === 0 ? "flex" : "none";
  }}));

  function readChapterState(ch) {{
    try {{
      const raw = lsGet("cfnote_qb_ch" + ch);
      if (!raw) return {{ answers: {{}}, flagged: {{}} }};
      const s = JSON.parse(raw);
      return {{ answers: s.answers || {{}}, flagged: s.flagged || {{}} }};
    }} catch (e) {{ return {{ answers: {{}}, flagged: {{}} }}; }}
  }}

  function shuffle(arr) {{
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {{
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = a[i]; a[i] = a[j]; a[j] = tmp;
    }}
    return a;
  }}

  function composeExam() {{
    const totalN = presetN === 0 ? Math.max(5, Math.min(100, Number(document.getElementById("customCount").value) || 25)) : presetN;
    const unlimited = document.getElementById("optUnlimited").checked;
    const rawMins = presetN === 0 ? (Number(document.getElementById("customMins").value) || 0) : presetM;
    const limitSec = (unlimited || rawMins <= 0) ? 0 : rawMins * 60;
    const mixVar = Math.max(0, Math.min(6, Math.min(totalN - 1, Number(document.getElementById("mixVarCount").value) || 0)));
    const prio = document.getElementById("optPrioritize").checked;
    const incRev = document.getElementById("optIncludeRev").checked;

    const chStates = {{}};
    CHAPTERS.forEach(c => chStates[c.ch] = readChapterState(c.ch));

    // Pool original questions
    const pool = QUESTIONS.filter(q => selectedChs.has(q.ch));
    const needOrig = Math.max(1, totalN - mixVar);

    let revPool = [], weakPool = [], freshPool = [], restPool = [];
    shuffle(pool).forEach(q => {{
      const st = chStates[q.ch];
      const rec = st.answers[q.id];
      const flg = Boolean(st.flagged[q.id]);
      if (incRev && q.is_revised) revPool.push(q);
      else if (prio && ((rec && rec.correct === false) || flg)) weakPool.push(q);
      else if (prio && !rec) freshPool.push(q);
      else restPool.push(q);
    }});

    const ordered = [].concat(
      incRev ? shuffle(revPool) : [],
      shuffle(weakPool),
      shuffle(freshPool),
      shuffle(restPool)
    );
    const chosenOrig = ordered.slice(0, Math.min(needOrig, ordered.length)).map(q => ({{
      kind: "orig",
      ch: q.ch,
      id: q.id,
      type: q.type,
      stem: q.stem,
      options: q.options,
      answer: q.answer,
      analysis: q.analysis,
      is_revised: q.is_revised,
    }}));

    // Variant calc questions (only from selected chapters if available, else all Ch2–Ch7)
    let varGens = GENERATORS.filter(g => selectedChs.has(g.ch));
    if (!varGens.length) varGens = GENERATORS.slice();
    const chosenVars = [];
    for (let i = 0; i < mixVar; i++) {{
      const g = varGens[Math.floor(Math.random() * varGens.length)];
      const inst = g.gen();
      chosenVars.push({{
        kind: "var",
        genId: g.id,
        ch: g.ch,
        id: "V" + (i + 1),
        type: "变式计算",
        name: g.name,
        unit: g.unit,
        absTol: g.absTol,
        relTol: g.relTol,
        formula: g.formula,
        stem: inst.stem,
        answer: inst.answer,
        analysis: inst.steps,
        is_revised: false,
      }});
    }}

    return {{
      items: chosenOrig.concat(chosenVars),
      answers: {{}}, // idx -> string / array / {{ draft, self }}
      stars: {{}},   // idx -> true
      curIdx: 0,
      limitSec,
      elapsedSec: 0,
      startedAt: Date.now(),
      submitted: false,
      result: null,
    }};
  }}

  function saveDraft() {{
    if (examSession && !examSession.submitted) lsSet(DRAFT_KEY, JSON.stringify(examSession));
  }}
  function clearDraft() {{ lsDel(DRAFT_KEY); }}

  function checkDraftBanner() {{
    const raw = lsGet(DRAFT_KEY);
    const banner = document.getElementById("draftBanner");
    if (!raw) {{ banner.classList.remove("show"); return; }}
    try {{
      const d = JSON.parse(raw);
      if (d && Array.isArray(d.items) && d.items.length) {{
        const ansCnt = Object.keys(d.answers || {{}}).length;
        document.getElementById("draftBannerText").textContent = `检测到未完成模拟卷草稿（已答 ${{ansCnt}} / ${{d.items.length}} 题，已用 ${{fmtSec(d.elapsedSec || 0)}}）。`;
        banner.classList.add("show");
      }} else banner.classList.remove("show");
    }} catch (e) {{ banner.classList.remove("show"); }}
  }}

  document.getElementById("btnRestoreDraft").addEventListener("click", () => {{
    try {{
      examSession = JSON.parse(lsGet(DRAFT_KEY));
      if (!examSession || !Array.isArray(examSession.items)) return;
      document.getElementById("draftBanner").classList.remove("show");
      startExamUI();
    }} catch (e) {{}}
  }});
  document.getElementById("btnDiscardDraft").addEventListener("click", () => {{
    clearDraft();
    document.getElementById("draftBanner").classList.remove("show");
  }});

  function stopTimer() {{ if (timerId) {{ clearInterval(timerId); timerId = null; }} }}

  function updateTimerUI() {{
    if (!examSession) return;
    const el = document.getElementById("examTimer");
    if (examSession.limitSec > 0) {{
      const rem = Math.max(0, examSession.limitSec - examSession.elapsedSec);
      el.textContent = "剩余 " + fmtSec(rem);
      el.classList.toggle("urgent", rem < 300);
      if (rem === 0 && !examSession.submitted) {{
        showToast("时间到，已自动交卷");
        submitExam();
      }}
    }} else {{
      el.textContent = "用时 " + fmtSec(examSession.elapsedSec);
      el.classList.remove("urgent");
    }}
  }}

  function startExamUI() {{
    document.getElementById("examSetupView").style.display = "none";
    document.getElementById("examResultView").style.display = "none";
    document.getElementById("examRunView").style.display = "block";
    renderExamRun();
    stopTimer();
    updateTimerUI();
    timerId = setInterval(() => {{
      if (!examSession || examSession.submitted) return;
      examSession.elapsedSec = (examSession.elapsedSec || 0) + 1;
      updateTimerUI();
      if (examSession.elapsedSec % 5 === 0) saveDraft();
    }}, 1000);
  }}

  function isItemAnswered(idx) {{
    const v = examSession.answers[idx];
    if (v == null) return false;
    if (typeof v === "string") return v.trim().length > 0;
    if (Array.isArray(v)) return v.length > 0;
    if (typeof v === "object") return Boolean((v.draft && v.draft.trim()) || v.self != null);
    return false;
  }}

  function renderExamRun() {{
    const items = examSession.items;
    const doneCnt = items.filter((_, i) => isItemAnswered(i)).length;
    document.getElementById("examProgressTxt").textContent = `已答 ${{doneCnt}} / ${{items.length}}`;

    const grid = document.getElementById("examQGrid");
    grid.innerHTML = items.map((_, i) => {{
      let cls = "q-nav-btn";
      if (isItemAnswered(i)) cls += " answered";
      if (i === examSession.curIdx) cls += " current";
      if (examSession.stars[i]) cls += " starred";
      return `<button type="button" class="${{cls}}" data-qi="${{i}}">${{i + 1}}</button>`;
    }}).join("");
    grid.querySelectorAll(".q-nav-btn").forEach(b => b.addEventListener("click", () => {{
      examSession.curIdx = Number(b.dataset.qi);
      saveDraft(); renderExamRun();
    }}));

    const idx = examSession.curIdx;
    const it = items[idx];
    const ans = examSession.answers[idx];
    const starBtn = document.getElementById("btnStarQ");
    starBtn.textContent = examSession.stars[idx] ? "取消标星" : "标星复查";
    document.getElementById("btnPrevQ").disabled = idx === 0;
    document.getElementById("btnNextQ").disabled = idx === items.length - 1;

    let badges = `<span class="badge">第 ${{idx + 1}} / ${{items.length}} 题</span><span class="badge">Ch.0${{it.ch}}</span>`;
    if (it.kind === "var") badges += `<span class="badge badge-var">变式 · ${{escHtml(it.name)}}</span>`;
    else badges += `<span class="badge">${{escHtml(it.type)}}</span>`;
    if (it.is_revised) badges += `<span class="badge badge-rev">【修订】</span>`;

    let body = "";
    if (it.kind === "var") {{
      const val = typeof ans === "string" ? ans : "";
      body = `<div class="drill-answer-row"><input type="text" inputmode="decimal" class="drill-input" id="exVarInput" value="${{escHtml(val)}}" placeholder="输入计算结果"><span style="font-size:13px;color:var(--muted);">${{escHtml(it.unit)}}</span></div>`;
    }} else if (it.type === "单选" || it.type === "判断" || it.type === "多选") {{
      const entries = Object.entries(it.options || {{}});
      const selSet = new Set(Array.isArray(ans) ? ans : (ans ? [ans] : []));
      body = `<div class="opt-list">` + entries.map(([k, v]) =>
        `<button type="button" class="opt-btn${{selSet.has(k) ? " selected" : ""}}" data-opt="${{escHtml(k)}}"><span class="opt-key">${{escHtml(k)}}.</span><span>${{fmtText(v)}}</span></button>`
      ).join("") + `</div>`;
      if (it.type === "多选") body += `<div style="font-size:12px;color:var(--muted);">多选题可勾选多个选项，再次点击可取消。</div>`;
    }} else {{
      const draftTxt = (ans && typeof ans === "object") ? (ans.draft || "") : "";
      body = `<textarea class="draft-area" id="exSubjDraft" placeholder="可在此记录解题思路/要点（交卷后对照参考答案自评）…">${{escHtml(draftTxt)}}</textarea>`;
    }}

    const card = document.getElementById("examActiveCard");
    card.innerHTML = `<div class="q-head"><div class="q-meta">${{badges}}</div></div><div class="q-stem">${{fmtText(it.stem)}}</div>${{body}}`;

    card.querySelectorAll(".opt-btn").forEach(btn => btn.addEventListener("click", () => {{
      const k = btn.dataset.opt;
      if (it.type === "多选") {{
        const cur = new Set(Array.isArray(examSession.answers[idx]) ? examSession.answers[idx] : []);
        if (cur.has(k)) cur.delete(k); else cur.add(k);
        examSession.answers[idx] = Array.from(cur).sort();
      }} else {{
        examSession.answers[idx] = k;
      }}
      saveDraft(); renderExamRun();
    }}));
    const vi = document.getElementById("exVarInput");
    if (vi) vi.addEventListener("input", () => {{ examSession.answers[idx] = vi.value; saveDraft(); }});
    const sd = document.getElementById("exSubjDraft");
    if (sd) sd.addEventListener("input", () => {{
      const prev = examSession.answers[idx] && typeof examSession.answers[idx] === "object" ? examSession.answers[idx] : {{}};
      examSession.answers[idx] = Object.assign({{}}, prev, {{ draft: sd.value }});
      saveDraft();
    }});
  }}

  document.getElementById("btnStartExam").addEventListener("click", () => {{
    examSession = composeExam();
    saveDraft();
    startExamUI();
  }});
  document.getElementById("btnPrevQ").addEventListener("click", () => {{ if (examSession && examSession.curIdx > 0) {{ examSession.curIdx--; saveDraft(); renderExamRun(); }} }});
  document.getElementById("btnNextQ").addEventListener("click", () => {{ if (examSession && examSession.curIdx < examSession.items.length - 1) {{ examSession.curIdx++; saveDraft(); renderExamRun(); }} }});
  document.getElementById("btnStarQ").addEventListener("click", () => {{
    if (!examSession) return;
    if (examSession.stars[examSession.curIdx]) delete examSession.stars[examSession.curIdx];
    else examSession.stars[examSession.curIdx] = true;
    saveDraft(); renderExamRun();
  }});
  document.getElementById("btnQuitExam").addEventListener("click", () => {{
    stopTimer(); saveDraft();
    document.getElementById("examRunView").style.display = "none";
    document.getElementById("examSetupView").style.display = "block";
    checkDraftBanner();
    showToast("草稿已保存至本机浏览器");
  }});

  function gradeItem(it, ans) {{
    if (it.kind === "var") {{
      const num = parseFloat(String(ans == null ? "" : ans).replace(/,/g, "").trim());
      return {{ isGradable: true, correct: checkTol(num, it.answer, it.absTol, it.relTol), userLabel: ans ? String(ans) : "未填" }};
    }}
    if (it.type === "单选") {{
      const u = typeof ans === "string" ? ans.toUpperCase() : "";
      return {{ isGradable: true, correct: u === String(it.answer).trim().toUpperCase(), userLabel: u || "未答" }};
    }}
    if (it.type === "判断") {{
      const u = typeof ans === "string" ? ans : "";
      return {{ isGradable: true, correct: u === getJudgeLetter(it), userLabel: u ? (u === getJudgeLetter(it) ? it.answer : (it.answer === "正确" ? "错误" : "正确")) : "未答" }};
    }}
    if (it.type === "多选") {{
      const arr = Array.isArray(ans) ? ans.slice().sort().join("") : "";
      const exp = String(it.answer).replace(/[^A-K]/gi, "").toUpperCase().split("").sort().join("");
      return {{ isGradable: true, correct: arr === exp && arr.length > 0, userLabel: arr || "未答" }};
    }}
    const self = ans && typeof ans === "object" ? ans.self : null;
    return {{ isGradable: false, correct: self === true ? true : (self === false ? false : null), userLabel: ans && ans.draft ? "已写草稿" : "未写" }};
  }}

  function submitExam() {{
    if (!examSession) return;
    stopTimer();
    examSession.submitted = true;
    clearDraft();

    let gradable = 0, okCnt = 0, syncedCnt = 0;
    const chAgg = {{}};
    const details = examSession.items.map((it, idx) => {{
      const g = gradeItem(it, examSession.answers[idx]);
      if (g.isGradable) {{ gradable++; if (g.correct) okCnt++; }}
      if (!chAgg[it.ch]) chAgg[it.ch] = {{ total: 0, wrong: 0 }};
      chAgg[it.ch].total++;
      if (g.correct === false) chAgg[it.ch].wrong++;

      // Sync ONLY original wrong questions into chapter localStorage (never variants!)
      if (it.kind === "orig" && g.isGradable && !g.correct) {{
        const key = "cfnote_qb_ch" + it.ch;
        const st = readChapterState(it.ch);
        st.answers[it.id] = {{ chosen: g.userLabel === "未答" ? "" : g.userLabel, correct: false }};
        st.flagged[it.id] = true;
        lsSet(key, JSON.stringify(st));
        syncedCnt++;
      }}
      return Object.assign({{ idx }}, g);
    }});

    const score = gradable > 0 ? Math.round((okCnt / gradable) * 100) : 0;
    const acc = gradable > 0 ? Math.round((okCnt / gradable) * 100) : 0;
    examSession.result = {{ score, acc, gradable, okCnt, syncedCnt, chAgg, details }};

    // Save history
    let hist = [];
    try {{ hist = JSON.parse(lsGet(HIST_KEY) || "[]"); if (!Array.isArray(hist)) hist = []; }} catch (e) {{ hist = []; }}
    hist.unshift({{
      id: Date.now(),
      date: new Date().toLocaleString("zh-CN", {{ hour12: false }}),
      score,
      acc,
      total: examSession.items.length,
      gradable,
      elapsedSec: examSession.elapsedSec,
      synced: syncedCnt,
    }});
    if (hist.length > 30) hist = hist.slice(0, 30);
    lsSet(HIST_KEY, JSON.stringify(hist));

    renderExamResult("all");
    renderHistory();
    document.getElementById("examRunView").style.display = "none";
    document.getElementById("examResultView").style.display = "block";
    showToast(`已交卷，得分 ${{score}} 分（同步 ${{syncedCnt}} 道原题错题）`);
  }}

  document.getElementById("btnSubmitExam").addEventListener("click", () => {{
    if (!examSession) return;
    const unans = examSession.items.filter((_, i) => !isItemAnswered(i)).length;
    if (unans > 0 && !confirm(`还有 ${{unans}} 题未作答，确定现在交卷吗？`)) return;
    submitExam();
  }});

  function renderExamResult(filter) {{
    const r = examSession.result;
    document.getElementById("resScore").textContent = r.score;
    document.getElementById("resAcc").textContent = r.acc + "%";
    document.getElementById("resTime").textContent = fmtSec(examSession.elapsedSec);
    document.getElementById("resSynced").textContent = r.syncedCnt;

    const bars = Object.keys(r.chAgg).map(Number).sort((a, b) => a - b).map(ch => {{
      const d = r.chAgg[ch];
      const pct = d.total ? Math.round((d.wrong / d.total) * 100) : 0;
      const meta = CH_MAP.get(ch);
      return `<div class="weak-row"><span style="width:120px;">Ch.${{meta.num}} ${{escHtml(meta.title.slice(0, 5))}}</span>` +
        `<div class="weak-bar-bg"><div class="weak-bar-fill" style="width:${{pct}}%"></div></div>` +
        `<span class="serif-num" style="width:52px;text-align:right;">错 ${{d.wrong}}/${{d.total}}</span>` +
        `<a class="weak-link" href="./mistakes.html?ch=${{ch}}">去消灭 →</a></div>`;
    }}).join("");
    document.getElementById("resWeakBars").innerHTML = bars;

    document.querySelectorAll("#resFilterBar .chip").forEach(b => b.classList.toggle("active", b.dataset.rf === filter));

    const list = examSession.items.map((it, i) => ({{ it, det: r.details[i], ans: examSession.answers[i] }})).filter(row => {{
      if (filter === "wrong") return row.det.correct === false;
      if (filter === "var") return row.it.kind === "var";
      return true;
    }});
    document.getElementById("resReviewList").innerHTML = list.map(({{ it, det, ans }}) => {{
      const cls = det.correct === true ? "ok" : (det.correct === false ? "bad" : "");
      const statusBadge = det.correct === true ? `<span class="badge badge-ok">正确</span>`
        : (det.correct === false ? `<span class="badge badge-bad">有误</span>` : `<span class="badge">主观题待自评</span>`);
      const ansTxt = it.kind === "var" ? `${{it.answer}} ${{it.unit}}` : (it.type === "多选" ? it.answer.split("").join("、") : it.answer);
      let subjRate = "";
      if (it.kind === "orig" && !det.isGradable) {{
        subjRate = `<div class="chip-group" style="margin-top:8px;">` +
          `<button type="button" class="btn-sub${{det.correct === true ? " active-ok" : ""}}" data-srate="${{det.idx}}" data-v="ok">标为已掌握</button>` +
          `<button type="button" class="btn-sub${{det.correct === false ? " active-bad" : ""}}" data-srate="${{det.idx}}" data-v="bad">加入错题本</button></div>`;
      }}
      const userDraft = (ans && typeof ans === "object" && ans.draft) ? `<div style="font-size:12.5px;color:var(--muted);margin-bottom:6px;">我的草稿：${{fmtText(ans.draft)}}</div>` : "";
      return `<div class="card-white"><div class="q-head"><div class="q-meta"><span class="badge">第 ${{det.idx + 1}} 题</span><span class="badge">Ch.0${{it.ch}}</span>${{it.kind === "var" ? `<span class="badge badge-var">变式</span>` : `<span class="badge">${{escHtml(it.type)}}</span>`}}${{statusBadge}}</div></div>` +
        `<div class="q-stem">${{fmtText(it.stem)}}</div>` + userDraft +
        `<div class="ans-box ${{cls}}"><div><strong>你的作答：</strong>${{escHtml(det.userLabel)}} · <strong>参考答案：</strong>${{fmtText(ansTxt)}}</div><div style="margin-top:4px;">${{fmtText(it.analysis || "暂无解析")}}</div>${{subjRate}}</div></div>`;
    }}).join("") || `<div class="card-white" style="text-align:center;color:var(--muted);">当前筛选无题目。</div>`;

    document.querySelectorAll("[data-srate]").forEach(btn => btn.addEventListener("click", () => {{
      const i = Number(btn.dataset.srate);
      const ok = btn.dataset.v === "ok";
      const it = examSession.items[i];
      const prev = examSession.answers[i] && typeof examSession.answers[i] === "object" ? examSession.answers[i] : {{}};
      examSession.answers[i] = Object.assign({{}}, prev, {{ self: ok }});
      examSession.result.details[i].correct = ok;
      // Sync manual bad rating for original subjective questions
      if (it.kind === "orig") {{
        const st = readChapterState(it.ch);
        st.answers[it.id] = {{ chosen: "self", correct: ok }};
        if (ok) delete st.flagged[it.id]; else st.flagged[it.id] = true;
        lsSet("cfnote_qb_ch" + it.ch, JSON.stringify(st));
      }}
      renderExamResult(filter);
    }}));
  }}

  document.querySelectorAll("#resFilterBar .chip").forEach(b => b.addEventListener("click", () => renderExamResult(b.dataset.rf)));
  document.getElementById("btnNewExam").addEventListener("click", () => {{
    document.getElementById("examResultView").style.display = "none";
    document.getElementById("examSetupView").style.display = "block";
    checkDraftBanner();
  }});

  function renderHistory() {{
    let hist = [];
    try {{ hist = JSON.parse(lsGet(HIST_KEY) || "[]"); if (!Array.isArray(hist)) hist = []; }} catch (e) {{ hist = []; }}
    const wrap = document.getElementById("historyWrap");
    if (!hist.length) {{ wrap.innerHTML = `<div style="font-size:13px;color:var(--muted);">暂无历史记录，完成一次模拟考后将自动保存在此。</div>`; return; }}
    wrap.innerHTML = `<table class="hist-table"><thead><tr><th>时间</th><th>得分</th><th>题数</th><th>用时</th><th>同步错题</th><th></th></tr></thead><tbody>` +
      hist.map((h, i) => `<tr><td>${{escHtml(h.date)}}</td><td class="serif-num"><strong>${{h.score}}</strong> 分</td><td>${{h.total}}</td><td class="serif-num">${{fmtSec(h.elapsedSec || 0)}}</td><td>${{h.synced || 0}}</td><td><button type="button" class="btn-sub btn-danger" data-del-h="${{i}}" style="padding:2px 7px;font-size:11.5px;">删除</button></td></tr>`).join("") +
      `</tbody></table>`;
    wrap.querySelectorAll("[data-del-h]").forEach(b => b.addEventListener("click", () => {{
      hist.splice(Number(b.dataset.delH), 1);
      lsSet(HIST_KEY, JSON.stringify(hist));
      renderHistory();
    }}));
  }}
  document.getElementById("btnClearHistory").addEventListener("click", () => {{
    if (confirm("确定清空全部模拟考历史记录吗？")) {{ lsDel(HIST_KEY); renderHistory(); }}
  }});

  // Print Blank / Full Sheet
  function triggerPrint(mode) {{
    if (!examSession) return;
    const sheet = document.getElementById("printSheet");
    sheet.innerHTML = `<h2 style="margin:0 0 8px;">C.F. Note 模拟试卷（${{mode === "blank" ? "空白卷" : "含答案解析"}}）</h2>` +
      examSession.items.map((it, i) => {{
        const opts = it.options && Object.keys(it.options).length
          ? `<div style="margin-top:4px;">` + Object.entries(it.options).map(([k, v]) => `<div>${{k}}. ${{escHtml(v)}}</div>`).join("") + `</div>` : "";
        const ansTxt = it.kind === "var" ? `${{it.answer}} ${{it.unit}}` : it.answer;
        return `<div class="p-q"><div><strong>${{i + 1}}. [Ch.0${{it.ch}} · ${{it.kind === "var" ? "变式" : it.type}}]</strong> ${{fmtText(it.stem)}}</div>${{opts}}<div class="p-space"></div><div class="p-ans"><strong>答案：</strong>${{fmtText(ansTxt)}}<br><strong>解析：</strong>${{fmtText(it.analysis || "")}}</div></div>`;
      }}).join("");
    document.body.classList.remove("print-blank", "print-full");
    document.body.classList.add(mode === "blank" ? "print-blank" : "print-full");
    window.print();
  }}
  document.getElementById("btnPrintBlankRun").addEventListener("click", () => triggerPrint("blank"));
  document.getElementById("btnPrintBlankRes").addEventListener("click", () => triggerPrint("blank"));
  document.getElementById("btnPrintFullRes").addEventListener("click", () => triggerPrint("full"));

  // =========================================================================
  // TAB 2: VARIANT CALCULATION DRILL
  // =========================================================================
  let drillChFilter = 0; // 0 = all
  let curGenId = GENERATORS[0].id;
  let curDrill = null;

  function loadDrillStats() {{
    try {{
      const o = JSON.parse(lsGet(DRILL_KEY) || "null");
      if (o && typeof o === "object" && o.byGen) return o;
    }} catch (e) {{}}
    return {{ total: 0, correct: 0, byGen: {{}} }};
  }}
  function saveDrillStats(s) {{ lsSet(DRILL_KEY, JSON.stringify(s)); }}

  function updateDrillStatsUI() {{
    const s = loadDrillStats();
    document.getElementById("drTotal").textContent = s.total || 0;
    document.getElementById("drOk").textContent = s.correct || 0;
    document.getElementById("drAcc").textContent = s.total > 0 ? Math.round((s.correct / s.total) * 100) + "%" : "—";
    const g = s.byGen[curGenId] || {{ total: 0, correct: 0, streak: 0 }};
    document.getElementById("drillCurStat").textContent = g.total > 0 ? `本题型已练 ${{g.total}} 次（对 ${{g.correct}} · 连对 ${{g.streak}}）` : "本题型尚未练习";
  }}

  function renderDrillControls() {{
    const chs = [0, 2, 3, 4, 5, 6, 7];
    const bar = document.getElementById("drillChBar");
    bar.innerHTML = chs.map(c => `<button type="button" class="chip${{drillChFilter === c ? " active" : ""}}" data-dc="${{c}}">${{c === 0 ? "全部公式 (23)" : "Ch.0" + c}}</button>`).join("");
    bar.querySelectorAll(".chip").forEach(b => b.addEventListener("click", () => {{
      drillChFilter = Number(b.dataset.dc);
      renderDrillControls();
      rollDrill();
    }}));

    const avail = drillChFilter === 0 ? GENERATORS : GENERATORS.filter(g => g.ch === drillChFilter);
    if (!avail.some(g => g.id === curGenId)) curGenId = avail[0].id;
    const sel = document.getElementById("drillGenSel");
    sel.innerHTML = avail.map(g => `<option value="${{g.id}}"${{g.id === curGenId ? " selected" : ""}}>[Ch.0${{g.ch}}] ${{g.name}}</option>`).join("");
  }}

  document.getElementById("drillGenSel").addEventListener("change", (e) => {{ curGenId = e.target.value; rollDrill(); }});

  function rollDrill() {{
    const gen = GEN_MAP.get(curGenId) || GENERATORS[0];
    curDrill = {{ gen, inst: gen.gen(), checked: false }};
    document.getElementById("drChBadge").textContent = "Ch.0" + gen.ch;
    document.getElementById("drNameBadge").textContent = gen.name;
    document.getElementById("drStem").textContent = curDrill.inst.stem;
    document.getElementById("drUnit").textContent = gen.unit;
    document.getElementById("drInput").value = "";
    document.getElementById("drFeedback").innerHTML = "";
    document.getElementById("drFormulaBox").classList.remove("show");
    document.getElementById("drFormulaBox").innerHTML = `<strong>公式：</strong><code>${{escHtml(gen.formula)}}</code>`;
    document.getElementById("drDerivBox").classList.remove("show");
    document.getElementById("drDerivBox").innerHTML = `<strong>本次参数推导：</strong>${{escHtml(curDrill.inst.steps)}}`;
    updateDrillStatsUI();
  }}

  function checkDrill() {{
    if (!curDrill) return;
    const raw = document.getElementById("drInput").value.replace(/,/g, "").trim();
    const num = parseFloat(raw);
    if (!Number.isFinite(num)) {{ showToast("请输入有效的数字"); return; }}
    const ok = checkTol(num, curDrill.inst.answer, curDrill.gen.absTol, curDrill.gen.relTol);
    const fb = document.getElementById("drFeedback");
    fb.innerHTML = `<div class="ans-box ${{ok ? "ok" : "bad"}}"><strong>${{ok ? "回答正确" : "再检查一下"}}</strong> · 标准答案：<strong>${{curDrill.inst.answer}} ${{curDrill.gen.unit}}</strong></div>`;
    if (!curDrill.checked) {{
      curDrill.checked = true;
      const s = loadDrillStats();
      s.total = (s.total || 0) + 1;
      if (ok) s.correct = (s.correct || 0) + 1;
      const g = s.byGen[curDrill.gen.id] || {{ total: 0, correct: 0, streak: 0 }};
      g.total++;
      if (ok) {{ g.correct++; g.streak++; }} else g.streak = 0;
      s.byGen[curDrill.gen.id] = g;
      saveDrillStats(s);
      updateDrillStatsUI();
    }}
  }}

  document.getElementById("btnCheckDrill").addEventListener("click", checkDrill);
  document.getElementById("drInput").addEventListener("keydown", (e) => {{ if (e.key === "Enter") {{ e.preventDefault(); checkDrill(); }} }});
  document.getElementById("btnNewDrill").addEventListener("click", rollDrill);
  document.getElementById("btnToggleFormula").addEventListener("click", () => document.getElementById("drFormulaBox").classList.toggle("show"));
  document.getElementById("btnToggleDeriv").addEventListener("click", () => document.getElementById("drDerivBox").classList.toggle("show"));
  document.getElementById("btnResetDrill").addEventListener("click", () => {{
    if (confirm("确定重置变式计算练习统计吗？")) {{ lsDel(DRILL_KEY); updateDrillStatsUI(); }}
  }});

  // Factor quick lookup strip
  const facRate = document.getElementById("facRate");
  const facN = document.getElementById("facN");
  [4, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16].forEach(r => facRate.innerHTML += `<option value="${{r}}"${{r === 10 ? " selected" : ""}}>${{r}}%</option>`);
  for (let n = 1; n <= 10; n++) facN.innerHTML += `<option value="${{n}}"${{n === 5 ? " selected" : ""}}>${{n}} 期</option>`;
  function updateFactorStrip() {{
    const i = Number(facRate.value) / 100;
    const n = Number(facN.value);
    const fvif = Math.pow(1 + i, n);
    const pvif = Math.pow(1 + i, -n);
    const fvifaV = fvifa(i, n);
    const pvifaV = pvifa(i, n);
    document.getElementById("factorOut").innerHTML =
      `<div class="f-cell"><div class="f-cell-lbl">FVIF</div><div class="f-cell-val">${{fvif.toFixed(4)}}</div></div>` +
      `<div class="f-cell"><div class="f-cell-lbl">PVIF</div><div class="f-cell-val">${{pvif.toFixed(4)}}</div></div>` +
      `<div class="f-cell"><div class="f-cell-lbl">FVIFA</div><div class="f-cell-val">${{fvifaV.toFixed(4)}}</div></div>` +
      `<div class="f-cell"><div class="f-cell-lbl">PVIFA</div><div class="f-cell-val">${{pvifaV.toFixed(4)}}</div></div>`;
  }}
  facRate.addEventListener("change", updateFactorStrip);
  facN.addEventListener("change", updateFactorStrip);
  updateFactorStrip();

  // Global keyboard shortcuts (Tab 1 running exam)
  const kbdPop = document.getElementById("kbdPop");
  document.getElementById("kbdPopClose").addEventListener("click", () => kbdPop.classList.remove("open"));
  window.addEventListener("keydown", (e) => {{
    const act = document.activeElement;
    const tag = act && act.tagName ? act.tagName.toUpperCase() : "";
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (act && act.isContentEditable)) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === "Escape") {{ kbdPop.classList.remove("open"); return; }}
    if (e.key === "?") {{ e.preventDefault(); kbdPop.classList.toggle("open"); return; }}
    if (activeTab !== "exam" || !examSession || examSession.submitted) return;
    if (document.getElementById("examRunView").style.display !== "block") return;
    const k = e.key.toLowerCase();
    if (k === "j") {{ e.preventDefault(); if (examSession.curIdx < examSession.items.length - 1) {{ examSession.curIdx++; saveDraft(); renderExamRun(); }} return; }}
    if (k === "k") {{ e.preventDefault(); if (examSession.curIdx > 0) {{ examSession.curIdx--; saveDraft(); renderExamRun(); }} return; }}
    if (e.key === "Enter") {{ e.preventDefault(); if (examSession.curIdx < examSession.items.length - 1) {{ examSession.curIdx++; saveDraft(); renderExamRun(); }} return; }}
    const numMap = {{ "1": "A", "2": "B", "3": "C", "4": "D" }};
    const letter = numMap[k] || (["a", "b", "c", "d"].includes(k) ? k.toUpperCase() : null);
    if (letter) {{
      const opts = Array.from(document.querySelectorAll("#examActiveCard .opt-btn"));
      if (!opts.length) return;
      let target = opts.length === 2
        ? (letter === "A" ? opts.find(b => /对|正确/.test(b.textContent)) || opts[0] : (letter === "B" ? opts.find(b => /错|错误/.test(b.textContent)) || opts[1] : null))
        : opts.find(b => b.dataset.opt === letter);
      if (target) {{ e.preventDefault(); target.click(); }}
    }}
  }});

  // Init
  renderScopeChapters();
  checkDraftBanner();
  renderHistory();
  renderDrillControls();
  rollDrill();
}})();
</script>
</body>
</html>
"""


def main() -> None:
    chapters, questions = load_bank()
    html = build_html(chapters, questions)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Built {OUT_HTML} ({len(html.encode('utf-8')):,} bytes) | {len(questions)} Qs | 14 revised Qs | 15 tags | 23 generators")


if __name__ == "__main__":
    main()
