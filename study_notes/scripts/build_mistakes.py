#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent builder for study_notes/mistakes.html — Cross-Chapter Mistake Archive.
Reads study_notes/parsed_qb/ch1.json .. ch7.json directly and embeds all 680 Qs
for 100% offline file:// execution (ZERO fetch() calls, ZERO external dependencies).

Features:
- Aggregates mistakes across cfnote_qb_ch1 .. cfnote_qb_ch7 (correct===false or flagged===true)
- Tracks retry streak & mastered status in auxiliary key: cfnote_mistake_meta_v1
- Auto-moves question to mastered after 2 consecutive correct answers
- Supports chapter (?ch=N), type, 【修订】, mastered toggles & keyword search
- Full desktop keyboard shortcuts (A-D / 1-4, Space, Enter, J/K, ?)
- JSON progress Export / Import (merge or overwrite) with strict key whitelist
- Clean @media print A4 layout, ← 目录 back link, Georgia italic — Beria colophon
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # study_notes/
PQB_DIR = ROOT / "parsed_qb"
OUT_HTML = ROOT / "mistakes.html"

CHAPTER_META = [
    (1, "01", "财务管理概论", "Financial Management Overview", "./第1章_财务管理概论_交互版.html"),
    (2, "02", "货币时间价值", "Time Value of Money", "./第2章_货币时间价值_交互版.html"),
    (3, "03", "长期筹资方式", "Long-Term Financing", "./第3章_长期筹资方式_交互版.html"),
    (4, "04", "资本结构决策", "Capital Structure", "./第4章_资本结构决策_交互版.html"),
    (5, "05", "投资决策（原理+实务）", "Investment Decisions", "./第5章_投资决策（原理+实务）_交互版.html"),
    (6, "06", "营运资本管理", "Working Capital Management", "./第6章_营运资本管理_交互版.html"),
    (7, "07", "利润分配", "Profit Distribution", "./第7章_利润分配_交互版.html"),
]


def safe_json_for_script(obj) -> str:
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    s = s.replace("</", "<\\/")
    s = s.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return s


def load_all_questions():
    chapters = []
    questions = []
    total_rev_q = 0
    total_rev_tags = 0

    for ch, num, title, en, href in CHAPTER_META:
        p = PQB_DIR / f"ch{ch}.json"
        items = json.loads(p.read_text(encoding="utf-8"))
        rq = sum(1 for q in items if q.get("is_revised"))
        rt = sum(
            (str(q.get("stem", "")) + str(q.get("answer", "")) + str(q.get("analysis", ""))).count("【修订】")
            for q in items
        )
        total_rev_q += rq
        total_rev_tags += rt
        chapters.append({
            "ch": ch,
            "num": num,
            "title": title,
            "en": en,
            "href": href,
            "key": f"cfnote_qb_ch{ch}",
            "total": len(items),
            "revQ": rq,
            "revTags": rt,
        })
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

    assert len(questions) == 680, f"Expected 680 Qs, got {len(questions)}"
    assert total_rev_q == 14, f"Expected 14 revised Qs, got {total_rev_q}"
    assert total_rev_tags == 15, f"Expected 15 【修订】 tags, got {total_rev_tags}"
    return chapters, questions


def build_html(chapters, questions) -> str:
    payload = safe_json_for_script({"chapters": chapters, "questions": questions})
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="author" content="Beria">
<title>C.F. Note · 跨章总错题本</title>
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
  --reading-width: 860px;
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

.serif-num {{
  font-family: var(--font-serif);
  font-variant-numeric: lining-nums tabular-nums;
}}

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
  padding: 12px 24px;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: nowrap;
  overflow-x: auto;
}}
.back-index-link {{
  display: inline-flex;
  align-items: center;
  font-size: 13px;
  font-weight: 500;
  color: var(--muted);
  text-decoration: none;
  white-space: nowrap;
  flex-shrink: 0;
  padding: 4px 12px 4px 0;
  border-right: 1px solid var(--hairline);
  transition: color 0.16s ease;
}}
.back-index-link:hover {{ color: var(--primary); }}
.brand {{
  font-size: 14.5px;
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
  margin-right: auto;
  flex-shrink: 0;
}}
.brand span {{ font-weight: 400; color: var(--muted); font-size: 13px; }}
.top-actions {{
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}}
.btn-quiet {{
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--body-strong);
  font-family: var(--font-sans);
  font-size: 12.5px;
  font-weight: 500;
  padding: 5px 11px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
  transition: border-color 0.14s, color 0.14s, background 0.14s;
}}
.btn-quiet:hover {{
  border-color: var(--primary);
  color: var(--primary-active);
}}
.btn-quiet.danger:hover {{
  border-color: var(--error);
  color: var(--error);
}}

/* Main Layout */
.container {{
  max-width: var(--reading-width);
  margin: 0 auto;
  padding: 36px 24px 80px;
}}
.hero {{
  padding-bottom: 22px;
  border-bottom: 1px solid var(--hairline);
  margin-bottom: 22px;
}}
.hero h1 {{
  margin: 0 0 4px;
  font-size: 28px;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--ink);
  line-height: 1.3;
}}
.hero-en {{
  font-family: var(--font-serif);
  font-style: italic;
  font-size: 14.5px;
  color: var(--muted-soft);
  margin-bottom: 10px;
}}
.hero-sub {{
  font-size: 13.5px;
  color: var(--muted);
  margin: 0;
}}

/* Summary Metrics Strip */
.stats-strip {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 18px;
}}
.stat-box {{
  background: var(--surface-soft);
  border: 1px solid var(--hairline);
  border-radius: 8px;
  padding: 12px 14px;
}}
.stat-label {{
  font-size: 12px;
  color: var(--muted);
  margin-bottom: 3px;
}}
.stat-val {{
  font-family: var(--font-serif);
  font-variant-numeric: lining-nums tabular-nums;
  font-size: 24px;
  line-height: 1.2;
  color: var(--ink);
}}
.stat-box.accent .stat-val {{ color: var(--primary-active); }}
.stat-box.ok .stat-val {{ color: var(--success); }}

/* Chapter Mini Distribution */
.ch-dist {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 12px;
  color: var(--muted);
  margin-bottom: 18px;
}}
.ch-dist-item {{
  background: transparent;
  border-bottom: 1px solid var(--hairline);
  padding: 2px 6px;
  font-variant-numeric: tabular-nums;
}}
.ch-dist-item.has-err {{
  color: var(--primary-active);
  border-bottom-color: rgba(204, 120, 92, 0.45);
}}

/* Filter Bar */
.controls {{
  background: var(--surface-soft);
  border: 1px solid var(--hairline);
  border-radius: 10px;
  padding: 14px 16px;
  margin-bottom: 22px;
}}
.ctrl-row {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}}
.ctrl-row + .ctrl-row {{
  margin-top: 11px;
  padding-top: 11px;
  border-top: 1px solid var(--hairline);
}}
.chip-group {{
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}}
.chip {{
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--body);
  font-family: var(--font-sans);
  font-size: 12.2px;
  font-weight: 500;
  padding: 4px 10px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.14s;
}}
.chip:hover {{ border-color: var(--primary); color: var(--primary-active); }}
.chip.active {{ background: var(--ink); border-color: var(--ink); color: var(--canvas); }}
.chip.chip-rev.active {{ background: var(--success); border-color: var(--success); color: #fff; }}
.chip.chip-mastered.active {{ background: var(--primary); border-color: var(--primary); color: #fff; }}
.search-input {{
  flex: 1 1 220px;
  min-width: 180px;
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 13px;
  padding: 6px 11px;
  border-radius: 6px;
  outline: none;
}}
.search-input:focus {{ border-color: var(--primary); }}

/* Mistake Cards */
.m-card {{
  border-bottom: 1px solid var(--hairline);
  padding: 20px 14px 22px 16px;
  margin: 0 -14px;
  border-left: 2px solid transparent;
  transition: background 0.14s, border-color 0.14s;
}}
.m-card.is-focused {{
  border-left-color: var(--primary);
  background: rgba(204, 120, 92, 0.04);
}}
.m-card.is-mastered {{
  opacity: 0.78;
}}
.m-head {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}}
.m-meta {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}}
.m-qid {{
  font-family: var(--font-mono);
  font-size: 12.8px;
  font-weight: 600;
  color: var(--ink);
}}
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
.badge-err {{ background: transparent; color: var(--error); border-color: rgba(156, 66, 66, 0.35); }}
.badge-flag {{ background: transparent; color: var(--primary-active); border-color: rgba(169, 88, 62, 0.35); }}
.badge-ok {{ background: #f2f7f3; color: var(--success); border-color: rgba(70, 115, 83, 0.35); }}
.m-ch-link {{
  font-size: 12px;
  color: var(--muted);
  text-decoration: none;
  border-bottom: 1px solid transparent;
}}
.m-ch-link:hover {{ color: var(--primary-active); border-bottom-color: var(--primary); }}
.streak-pill {{
  font-size: 11.5px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}}
.streak-pill strong {{ color: var(--primary-active); }}
.m-stem {{
  font-size: 15px;
  line-height: 1.82;
  color: var(--body-strong);
  margin-bottom: 12px;
}}
.m-opts {{
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-bottom: 12px;
}}
.m-opt {{
  display: flex;
  align-items: flex-start;
  gap: 10px;
  width: 100%;
  text-align: left;
  border: 1px solid var(--hairline);
  background: #ffffff;
  color: var(--body);
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.6;
  padding: 9px 13px;
  border-radius: 7px;
  cursor: pointer;
  transition: border-color 0.12s, background 0.12s;
}}
.m-opt:hover:not(:disabled) {{ border-color: var(--primary); background: var(--primary-tint); }}
.m-opt-key {{
  font-family: var(--font-mono);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--muted);
  min-width: 18px;
  flex-shrink: 0;
  padding-top: 1px;
}}
.m-opt.selected {{ border-color: var(--primary); background: var(--primary-tint); color: var(--ink); }}
.m-opt.correct {{ border-color: var(--success); background: #f2f7f3; color: #1f3d28; }}
.m-opt.correct .m-opt-key {{ color: var(--success); }}
.m-opt.wrong {{ border-color: var(--error); background: #fbf3f3; color: #5e2222; }}
.m-opt.wrong .m-opt-key {{ color: var(--error); }}
.m-opt:disabled {{ cursor: default; }}

.m-actions {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}}
.btn-primary {{
  border: 1px solid var(--primary);
  background: var(--primary);
  color: #fff;
  font-family: var(--font-sans);
  font-size: 12.8px;
  font-weight: 500;
  padding: 5px 13px;
  border-radius: 6px;
  cursor: pointer;
}}
.btn-primary:hover {{ background: var(--primary-active); border-color: var(--primary-active); }}
.btn-sub {{
  border: 1px solid var(--hairline);
  background: var(--canvas);
  color: var(--body-strong);
  font-family: var(--font-sans);
  font-size: 12.5px;
  font-weight: 500;
  padding: 4px 11px;
  border-radius: 6px;
  cursor: pointer;
}}
.btn-sub:hover {{ border-color: var(--primary); color: var(--primary-active); }}
.btn-sub.active-ok {{ background: #f2f7f3; border-color: var(--success); color: var(--success); }}
.btn-sub.active-bad {{ background: rgba(156, 66, 66, 0.08); border-color: var(--error); color: var(--error); }}

.m-feedback {{
  display: none;
  margin-top: 10px;
  border: 1px solid var(--hairline);
  border-left: 3px solid var(--muted);
  background: var(--surface-soft);
  border-radius: 0 7px 7px 0;
  padding: 12px 15px;
  font-size: 13.8px;
  line-height: 1.78;
}}
.m-feedback.show {{ display: block; }}
.m-feedback.ok {{ border-left-color: var(--success); }}
.m-feedback.bad {{ border-left-color: var(--error); }}
.m-ans-line {{ font-weight: 600; color: var(--ink); margin-bottom: 4px; }}
.v-ok {{ color: var(--success); margin-right: 8px; }}
.v-bad {{ color: var(--error); margin-right: 8px; }}

/* Empty State */
.empty-state {{
  text-align: center;
  padding: 56px 20px;
  background: var(--surface-soft);
  border: 1px dashed var(--hairline);
  border-radius: 10px;
  color: var(--muted);
  font-size: 14.5px;
}}
.empty-state a {{
  display: inline-block;
  margin-top: 14px;
  color: var(--primary-active);
  text-decoration: none;
  border-bottom: 1px solid var(--primary);
  font-size: 13.5px;
}}

/* Subtle Keyboard Hint & Help Popover */
.kbd-hint-bar {{
  margin-top: 26px;
  text-align: center;
  font-size: 11.5px;
  color: var(--muted-soft);
  letter-spacing: 0.02em;
}}
.kbd-help-pop {{
  position: fixed;
  right: 20px;
  bottom: 20px;
  z-index: 90;
  display: none;
  width: min(300px, calc(100vw - 40px));
  background: rgba(250, 249, 245, 0.96);
  backdrop-filter: blur(6px);
  border: 1px solid var(--hairline);
  border-radius: 10px;
  padding: 14px 16px;
  box-shadow: 0 12px 32px rgba(20, 20, 19, 0.12);
  font-size: 12.5px;
  color: var(--body);
}}
.kbd-help-pop.open {{ display: block; }}
.kbd-help-title {{ font-weight: 600; color: var(--ink); margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; }}
.kbd-row {{ display: flex; justify-content: space-between; padding: 3px 0; border-bottom: 1px solid var(--hairline-soft); }}
.kbd-row:last-child {{ border-bottom: none; }}
kbd {{
  font-family: var(--font-mono);
  font-size: 11px;
  background: var(--surface-soft);
  border: 1px solid var(--hairline);
  border-radius: 3px;
  padding: 0 5px;
  color: var(--ink);
}}

/* Backup Modal */
.modal-overlay {{
  position: fixed;
  inset: 0;
  z-index: 100;
  display: none;
  align-items: center;
  justify-content: center;
  background: rgba(20, 20, 19, 0.36);
  padding: 18px;
}}
.modal-overlay.open {{ display: flex; }}
.modal-card {{
  width: min(460px, 100%);
  background: var(--canvas);
  border: 1px solid var(--hairline);
  border-radius: 12px;
  padding: 20px 22px;
  box-shadow: 0 18px 48px rgba(20, 20, 19, 0.16);
}}
.modal-head {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}}
.modal-head h3 {{ margin: 0; font-size: 16px; color: var(--ink); }}
.modal-close {{
  border: 1px solid var(--hairline);
  background: none;
  color: var(--muted);
  width: 28px;
  height: 28px;
  border-radius: 50%;
  font-size: 16px;
  cursor: pointer;
}}
.backup-section {{
  padding: 12px 0;
  border-top: 1px solid var(--hairline-soft);
}}
.backup-section p {{ margin: 4px 0 10px; font-size: 13px; color: var(--muted); }}
.backup-preview {{
  display: none;
  margin-top: 10px;
  padding: 10px 12px;
  background: var(--surface-soft);
  border: 1px solid var(--hairline);
  border-radius: 7px;
  font-size: 12.8px;
}}
.backup-preview.show {{ display: block; }}
.backup-radios {{ display: flex; flex-direction: column; gap: 6px; margin: 8px 0 10px; font-size: 12.8px; }}
.backup-msg {{ font-size: 12.5px; margin-top: 8px; color: var(--error); }}

/* Toast */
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

@media (max-width: 720px) {{
  .container {{ padding: 24px 16px 64px; }}
  .stats-strip {{ grid-template-columns: repeat(2, 1fr); }}
  .topbar-inner {{ padding: 10px 14px; gap: 8px; }}
  .brand {{ font-size: 13px; }}
  .kbd-hint-bar, .kbd-help-pop {{ display: none !important; }}
}}

@media print {{
  .topbar, .controls, .m-actions, .kbd-hint-bar, .kbd-help-pop, .modal-overlay, .toast {{ display: none !important; }}
  body {{ background: #fff !important; color: #000 !important; }}
  .container {{ max-width: 100% !important; padding: 0 !important; }}
  .m-card {{ break-inside: avoid; margin: 0 !important; padding: 12px 0 !important; border-left: none !important; }}
  .m-feedback {{ display: block !important; background: #fff !important; }}
  .cf-sig {{ opacity: 1 !important; color: #666 !important; }}
}}
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <a class="back-index-link" data-cf-back="index" href="./index.html" title="返回总目录">← 目录</a>
    <div class="brand">C.F. Note · <span>跨章总错题本</span></div>
    <div class="top-actions">
      <button type="button" class="btn-quiet" id="btnOpenBackup">导出 / 导入进度</button>
      <button type="button" class="btn-quiet danger" id="btnResetMeta">重置连对状态</button>
    </div>
  </div>
</header>

<main class="container">
  <section class="hero">
    <h1>跨章总错题本</h1>
    <div class="hero-en">Mistake Archive</div>
    <p class="hero-sub">实时聚合第 1–7 章的答错与待二刷题目（共内嵌 <span class="serif-num">680</span> 题 / <span class="serif-num">14</span> 道【修订】题 / <span class="serif-num">15</span> 处标记，离线可用）。重做<strong>连续答对 2 次</strong>自动移出待复习队列。</p>
  </section>

  <div class="stats-strip">
    <div class="stat-box accent"><div class="stat-label">待消灭错题</div><div class="stat-val" id="stActive">0</div></div>
    <div class="stat-box ok"><div class="stat-label">已攻克移出</div><div class="stat-val" id="stMastered">0</div></div>
    <div class="stat-box"><div class="stat-label">累计记录错题</div><div class="stat-val" id="stTotal">0</div></div>
    <div class="stat-box"><div class="stat-label">已刷题进度</div><div class="stat-val" id="stDone">0 / 680</div></div>
  </div>

  <div class="ch-dist" id="chDist"></div>

  <section class="controls" aria-label="筛选与检索">
    <div class="ctrl-row">
      <div class="chip-group" id="chFilterBar"></div>
    </div>
    <div class="ctrl-row">
      <div class="chip-group" id="typeFilterBar"></div>
      <div class="chip-group">
        <button type="button" class="chip chip-rev" id="btnOnlyRev">仅看【修订】题</button>
        <button type="button" class="chip chip-mastered" id="btnShowMastered">显示已掌握（已移出）</button>
      </div>
    </div>
    <div class="ctrl-row">
      <input type="search" class="search-input" id="searchInput" placeholder="检索题干、选项、解析或题号（如 Q70、EOQ、年金）…" aria-label="检索错题">
      <button type="button" class="btn-quiet" id="btnClearSearch">清空</button>
    </div>
  </section>

  <div id="mistakeList"></div>

  <div class="kbd-hint-bar" data-cf-ux="kbd-hint">快捷键：A–D / 1–4 作答 · Space 展开解析 · Enter 提交/下一题 · J/K 或 ↑↓ 切题 · ? 帮助</div>

  <footer class="cf-sig-footer">
    <div class="cf-footer-copy">说明：本页只读读取各章刷题记录（<code>cfnote_qb_ch1</code>–<code>ch7</code>），连对次数与移出状态独立保存在 <code>cfnote_mistake_meta_v1</code>，不会篡改原章记录。</div>
    <span class="cf-sig" data-cf-sig="beria">— Beria</span>
  </footer>
</main>

<!-- Shortcut Help Popover -->
<div class="kbd-help-pop" id="kbdHelpPop" data-cf-ux="kbd-help">
  <div class="kbd-help-title"><span>键盘快捷键</span><button type="button" class="btn-quiet" id="kbdHelpClose" style="padding:1px 7px;font-size:11px;">ESC</button></div>
  <div class="kbd-row"><span>选择选项（判断 1/A=对，2/B=错）</span><span><kbd>A</kbd>–<kbd>D</kbd> / <kbd>1</kbd>–<kbd>4</kbd></span></div>
  <div class="kbd-row"><span>展开 / 收起当前题解析</span><span><kbd>Space</kbd></span></div>
  <div class="kbd-row"><span>提交多选 / 跳至下一题</span><span><kbd>Enter</kbd></span></div>
  <div class="kbd-row"><span>切换上一题 / 下一题</span><span><kbd>K</kbd>/<kbd>J</kbd> · <kbd>↑</kbd>/<kbd>↓</kbd></span></div>
  <div class="kbd-row"><span>开关此帮助</span><span><kbd>?</kbd></span></div>
</div>

<!-- Progress Export / Import Modal -->
<div class="modal-overlay" id="backupModal" role="dialog" aria-modal="true" aria-label="导出或导入进度">
  <div class="modal-card">
    <div class="modal-head">
      <h3>导出 / 导入学习进度</h3>
      <button type="button" class="modal-close" id="backupClose" aria-label="关闭">&times;</button>
    </div>
    <div class="backup-section">
      <strong style="font-size:13.5px;color:var(--ink);">导出为 JSON 备份</strong>
      <p>打包全部 <code>cfnote_*</code> 本地进度（含 7 章作答、待二刷、错题连对状态、模拟考历史、变式练习统计及考试日期）。</p>
      <button type="button" class="btn-primary" id="btnExportJson">下载进度 JSON</button>
    </div>
    <div class="backup-section">
      <strong style="font-size:13.5px;color:var(--ink);">从 JSON 文件导入</strong>
      <p>仅接受 <code>cfnote_*</code> 白名单键，导入前会先校验格式并显示摘要。</p>
      <input type="file" id="importFileInput" accept=".json,application/json">
      <div class="backup-msg" id="importErrMsg"></div>
      <div class="backup-preview" id="importPreview">
        <div id="importSummary"></div>
        <div class="backup-radios">
          <label><input type="radio" name="importMode" value="merge" checked> 合并保留更高 / 较新进度（推荐）</label>
          <label><input type="radio" name="importMode" value="overwrite"> 完全覆盖本地记录</label>
        </div>
        <button type="button" class="btn-primary" id="btnConfirmImport">确认导入</button>
      </div>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
(function () {{
  const BANK = {payload};
  const CHAPTERS = BANK.chapters;
  const QUESTIONS = BANK.questions;
  const Q_MAP = new Map();
  QUESTIONS.forEach(q => Q_MAP.set(q.ch + ":" + q.id, q));
  const CH_MAP = new Map();
  CHAPTERS.forEach(c => CH_MAP.set(c.ch, c));

  const META_KEY = "cfnote_mistake_meta_v1";
  const ALLOWED_KEYS = new Set([
    "cfnote_index_view", "cfnote_index_chapter", "cfnote_exam_date",
    "cfnote_mistake_meta_v1", "cfnote_exam_history_v1", "cfnote_drill_stats_v1",
    "cfnote_qb_ch1", "cfnote_qb_ch2", "cfnote_qb_ch3", "cfnote_qb_ch4",
    "cfnote_qb_ch5", "cfnote_qb_ch6", "cfnote_qb_ch7",
  ]);
  const TYPE_ORDER = ["单选", "多选", "判断", "简答", "计算"];

  function lsGet(k) {{ try {{ return localStorage.getItem(k); }} catch (e) {{ return null; }} }}
  function lsSet(k, v) {{ try {{ localStorage.setItem(k, v); }} catch (e) {{}} }}
  function lsDel(k) {{ try {{ localStorage.removeItem(k); }} catch (e) {{}} }}

  function loadMeta() {{
    try {{
      const raw = lsGet(META_KEY);
      if (raw) {{
        const obj = JSON.parse(raw);
        if (obj && typeof obj === "object" && obj.items && typeof obj.items === "object") return obj;
      }}
    }} catch (e) {{}}
    return {{ version: 1, items: {{}} }};
  }}
  function saveMeta(m) {{ lsSet(META_KEY, JSON.stringify(m)); }}

  function readChapterState(ch) {{
    try {{
      const raw = lsGet("cfnote_qb_ch" + ch);
      if (!raw) return {{ answers: {{}}, flagged: {{}} }};
      const s = JSON.parse(raw);
      return {{
        answers: s && s.answers && typeof s.answers === "object" ? s.answers : {{}},
        flagged: s && s.flagged && typeof s.flagged === "object" ? s.flagged : {{}},
      }};
    }} catch (e) {{
      return {{ answers: {{}}, flagged: {{}} }};
    }}
  }}

  function escHtml(str) {{
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }}
  function fmtText(str) {{ return escHtml(str).replace(/\\r?\\n/g, "<br>"); }}

  let toastTimer = null;
  function showToast(msg) {{
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2200);
  }}

  // Collect all mistake candidates from chapter records (read-only!)
  function collectMistakes() {{
    const meta = loadMeta();
    const list = [];
    let totalDone = 0;

    CHAPTERS.forEach(c => {{
      const s = readChapterState(c.ch);
      totalDone += Object.keys(s.answers).length;
      const ids = new Set();
      Object.keys(s.answers).forEach(k => {{
        const rec = s.answers[k];
        if (rec && rec.correct === false) ids.add(String(k));
      }});
      Object.keys(s.flagged).forEach(k => {{
        if (s.flagged[k]) ids.add(String(k));
      }});
      Array.from(ids).map(Number).sort((a, b) => a - b).forEach(qid => {{
        const key = c.ch + ":" + qid;
        const q = Q_MAP.get(key);
        if (!q) return;
        const rec = s.answers[qid];
        const m = meta.items[key] || {{ streak: 0, mastered: false, lastTs: 0, lastOk: null }};
        list.push({{
          key,
          q,
          chMeta: c,
          isWrong: Boolean(rec && rec.correct === false),
          isFlagged: Boolean(s.flagged[qid]),
          streak: Number(m.streak || 0),
          mastered: Boolean(m.mastered),
          lastTs: Number(m.lastTs || 0),
        }});
      }});
    }});
    return {{ list, totalDone, meta }};
  }}

  // Filters
  const urlCh = Number(new URLSearchParams(location.search).get("ch"));
  let filterCh = (Number.isInteger(urlCh) && urlCh >= 1 && urlCh <= 7) ? urlCh : 0; // 0 = all
  let filterType = "全部";
  let onlyRev = false;
  let showMastered = false;
  let searchQ = "";
  let focusedIdx = 0;

  // Ephemeral retry state inside this session (never alters chapter records)
  const retryDraft = {{}};   // key -> Set
  const retryResult = {{}};  // key -> {{ chosen, ok }}
  const ansOpen = {{}};      // key -> bool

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

  function judgeCorrect(q, chosen) {{
    if (q.type === "判断") return chosen === getJudgeLetter(q);
    if (q.type === "多选") {{
      const norm = String(chosen || "").split("").sort().join("");
      const exp = String(q.answer || "").replace(/[^A-K]/gi, "").toUpperCase().split("").sort().join("");
      return norm === exp;
    }}
    return String(chosen || "").toUpperCase() === String(q.answer || "").trim().toUpperCase();
  }}

  function recordRetry(key, ok) {{
    const meta = loadMeta();
    const prev = meta.items[key] || {{ streak: 0, mastered: false, lastTs: 0 }};
    let streak = ok ? Number(prev.streak || 0) + 1 : 0;
    let mastered = Boolean(prev.mastered);
    if (ok && streak >= 2) {{
      mastered = true;
      showToast("连对 2 次，已移出待复习队列");
    }} else if (!ok) {{
      mastered = false;
    }}
    meta.items[key] = {{ streak, mastered, lastTs: Date.now(), lastOk: ok }};
    saveMeta(meta);
  }}

  function setManualMastered(key, mastered) {{
    const meta = loadMeta();
    meta.items[key] = {{
      streak: mastered ? 2 : 0,
      mastered,
      lastTs: Date.now(),
      lastOk: mastered,
    }};
    saveMeta(meta);
    showToast(mastered ? "已标记掌握并移出队列" : "已放回待复习队列");
  }}

  function getVisibleItems(all) {{
    const q = searchQ.trim().toLowerCase();
    return all.filter(it => {{
      if (!showMastered && it.mastered) return false;
      if (filterCh !== 0 && it.q.ch !== filterCh) return false;
      if (filterType !== "全部" && it.q.type !== filterType) return false;
      if (onlyRev && !it.q.is_revised) return false;
      if (q) {{
        const optsTxt = Object.values(it.q.options || {{}}).join(" ");
        const hay = (`Q${{it.q.id}} 第${{it.q.ch}}章 ${{it.q.stem}} ${{optsTxt}} ${{it.q.analysis}}`).toLowerCase();
        if (!hay.includes(q)) return false;
      }}
      return true;
    }});
  }}

  function render() {{
    const {{ list: all, totalDone }} = collectMistakes();
    const activeAll = all.filter(x => !x.mastered);
    const masteredCnt = all.length - activeAll.length;

    document.getElementById("stActive").textContent = activeAll.length;
    document.getElementById("stMastered").textContent = masteredCnt;
    document.getElementById("stTotal").textContent = all.length;
    document.getElementById("stDone").textContent = `${{totalDone}} / 680`;

    // Chapter distribution & chips
    const poolForCount = showMastered ? all : activeAll;
    const chCounts = {{}};
    CHAPTERS.forEach(c => chCounts[c.ch] = 0);
    poolForCount.forEach(x => chCounts[x.q.ch] = (chCounts[x.q.ch] || 0) + 1);

    document.getElementById("chDist").innerHTML = CHAPTERS.map(c =>
      `<span class="ch-dist-item${{chCounts[c.ch] > 0 ? " has-err" : ""}}">Ch.${{c.num}}：${{chCounts[c.ch]}}</span>`
    ).join("");

    let chHtml = `<button type="button" class="chip${{filterCh === 0 ? " active" : ""}}" data-ch="0">全部 (${{poolForCount.length}})</button>`;
    CHAPTERS.forEach(c => {{
      chHtml += `<button type="button" class="chip${{filterCh === c.ch ? " active" : ""}}" data-ch="${{c.ch}}">Ch.${{c.num}} (${{chCounts[c.ch]}})</button>`;
    }});
    const chBar = document.getElementById("chFilterBar");
    chBar.innerHTML = chHtml;
    chBar.querySelectorAll(".chip").forEach(btn => btn.addEventListener("click", () => {{
      filterCh = Number(btn.dataset.ch);
      focusedIdx = 0;
      render();
    }}));

    // Type chips (dynamic!)
    const typeCounts = {{}};
    poolForCount.forEach(x => typeCounts[x.q.type] = (typeCounts[x.q.type] || 0) + 1);
    let tHtml = `<button type="button" class="chip${{filterType === "全部" ? " active" : ""}}" data-type="全部">全部题型</button>`;
    TYPE_ORDER.forEach(t => {{
      if (typeCounts[t]) tHtml += `<button type="button" class="chip${{filterType === t ? " active" : ""}}" data-type="${{t}}">${{t}} (${{typeCounts[t]}})</button>`;
    }});
    const typeBar = document.getElementById("typeFilterBar");
    typeBar.innerHTML = tHtml;
    typeBar.querySelectorAll(".chip").forEach(btn => btn.addEventListener("click", () => {{
      filterType = btn.dataset.type;
      focusedIdx = 0;
      render();
    }}));

    document.getElementById("btnOnlyRev").classList.toggle("active", onlyRev);
    document.getElementById("btnShowMastered").classList.toggle("active", showMastered);

    const items = getVisibleItems(all);
    const listEl = document.getElementById("mistakeList");
    if (!items.length) {{
      listEl.innerHTML = `<div class="empty-state"><div>当前没有待复习错题，去章节页刷一轮试试。</div><a href="./index.html">← 返回总目录</a></div>`;
      return;
    }}
    if (focusedIdx >= items.length) focusedIdx = items.length - 1;
    if (focusedIdx < 0) focusedIdx = 0;

    listEl.innerHTML = items.map((it, idx) => {{
      const q = it.q;
      const isObj = q.type === "单选" || q.type === "多选" || q.type === "判断";
      const res = retryResult[it.key];
      const showAns = Boolean(ansOpen[it.key] || res);
      const draftSet = retryDraft[it.key] || new Set();
      const entries = Object.entries(q.options || {{}});

      let badges = `<span class="m-qid">Ch.${{it.chMeta.num}} · Q${{q.id}}</span>`;
      badges += `<span class="badge">${{escHtml(q.type)}}</span>`;
      if (q.is_revised) badges += `<span class="badge badge-rev">【修订】</span>`;
      if (it.mastered) badges += `<span class="badge badge-ok">已掌握</span>`;
      else if (it.isWrong) badges += `<span class="badge badge-err">答错</span>`;
      else if (it.isFlagged) badges += `<span class="badge badge-flag">待二刷</span>`;

      let bodyHtml = "";
      if (isObj) {{
        const correctSet = q.type === "判断"
          ? new Set([getJudgeLetter(q)])
          : new Set(String(q.answer || "").replace(/[^A-K]/gi, "").toUpperCase().split(""));
        const chosenSet = res ? new Set(String(res.chosen || "").toUpperCase().split("")) : draftSet;
        bodyHtml += `<div class="m-opts">`;
        entries.forEach(([k, v]) => {{
          let cls = "m-opt";
          if (res) {{
            if (correctSet.has(k)) cls += " correct";
            else if (chosenSet.has(k)) cls += " wrong";
          }} else if (q.type === "多选" && draftSet.has(k)) {{
            cls += " selected";
          }}
          bodyHtml += `<button type="button" class="${{cls}}" data-key="${{it.key}}" data-opt="${{escHtml(k)}}"${{res ? " disabled" : ""}}>` +
            `<span class="m-opt-key">${{escHtml(k)}}.</span><span>${{fmtText(v)}}</span></button>`;
        }});
        bodyHtml += `</div>`;
        bodyHtml += `<div class="m-actions">`;
        if (!res && q.type === "多选") bodyHtml += `<button type="button" class="btn-primary" data-submit-multi="${{it.key}}">提交核对</button>`;
        if (res) bodyHtml += `<button type="button" class="btn-sub" data-retry="${{it.key}}">再做一次</button>`;
        bodyHtml += `<button type="button" class="btn-sub" data-toggle-ans="${{it.key}}">${{showAns ? "收起解析" : "展开解析"}}</button>`;
        if (it.mastered) bodyHtml += `<button type="button" class="btn-sub" data-restore="${{it.key}}">放回错题本</button>`;
        else bodyHtml += `<button type="button" class="btn-sub" data-mark-ok="${{it.key}}">直接标为已掌握</button>`;
        bodyHtml += `</div>`;
      }} else {{
        bodyHtml += `<div class="m-actions">` +
          `<button type="button" class="btn-sub" data-toggle-ans="${{it.key}}">${{showAns ? "收起参考答案" : "显示参考答案"}}</button>` +
          `<button type="button" class="btn-sub${{it.mastered ? " active-ok" : ""}}" data-mark-ok="${{it.key}}">已掌握</button>` +
          `<button type="button" class="btn-sub${{!it.mastered ? " active-bad" : ""}}" data-restore="${{it.key}}">未掌握</button>` +
          `</div>`;
      }}

      let fbCls = "m-feedback" + (showAns ? " show" : "");
      let verdict = "";
      if (res) {{
        fbCls += res.ok ? " ok" : " bad";
        verdict = res.ok ? `<span class="v-ok">本次答对</span>` : `<span class="v-bad">本次答错（你选：${{escHtml(res.chosen)}}）</span>`;
      }}
      const ansLabel = q.type === "多选" ? escHtml(q.answer.split("").join("、")) : fmtText(q.answer);

      return `<article class="m-card${{idx === focusedIdx ? " is-focused" : ""}}${{it.mastered ? " is-mastered" : ""}}" data-card-idx="${{idx}}" data-key="${{it.key}}">` +
        `<div class="m-head"><div class="m-meta">${{badges}}<a class="m-ch-link" href="${{it.chMeta.href}}">回原章 →</a></div>` +
        `<span class="streak-pill">连对 <strong>${{Math.min(2, it.streak)}} / 2</strong></span></div>` +
        `<div class="m-stem">${{fmtText(q.stem)}}</div>` +
        bodyHtml +
        `<div class="${{fbCls}}"><div class="m-ans-line">${{verdict}}参考答案：${{ansLabel}}</div><div>${{fmtText(q.analysis || "暂无解析")}}</div></div>` +
        `</article>`;
    }}).join("");

    // Bind card interactions
    listEl.querySelectorAll(".m-card").forEach(card => {{
      card.addEventListener("pointerdown", () => {{
        focusedIdx = Number(card.dataset.cardIdx);
        listEl.querySelectorAll(".m-card").forEach(c => c.classList.toggle("is-focused", c === card));
      }});
    }});
    listEl.querySelectorAll(".m-opt:not(:disabled)").forEach(btn => {{
      btn.addEventListener("click", () => {{
        const key = btn.dataset.key;
        const opt = btn.dataset.opt;
        const q = Q_MAP.get(key);
        if (!q) return;
        if (q.type === "多选") {{
          if (!retryDraft[key]) retryDraft[key] = new Set();
          if (retryDraft[key].has(opt)) retryDraft[key].delete(opt);
          else retryDraft[key].add(opt);
          btn.classList.toggle("selected");
        }} else {{
          const ok = judgeCorrect(q, opt);
          retryResult[key] = {{ chosen: opt, ok }};
          ansOpen[key] = true;
          recordRetry(key, ok);
          render();
        }}
      }});
    }});
    listEl.querySelectorAll("[data-submit-multi]").forEach(btn => btn.addEventListener("click", () => {{
      const key = btn.dataset.submitMulti;
      const q = Q_MAP.get(key);
      const set = retryDraft[key];
      if (!set || !set.size) {{ showToast("请先至少勾选一个选项"); return; }}
      const chosen = Array.from(set).sort().join("");
      const ok = judgeCorrect(q, chosen);
      retryResult[key] = {{ chosen, ok }};
      ansOpen[key] = true;
      recordRetry(key, ok);
      render();
    }}));
    listEl.querySelectorAll("[data-retry]").forEach(btn => btn.addEventListener("click", () => {{
      const key = btn.dataset.retry;
      delete retryResult[key];
      delete retryDraft[key];
      delete ansOpen[key];
      render();
    }}));
    listEl.querySelectorAll("[data-toggle-ans]").forEach(btn => btn.addEventListener("click", () => {{
      const key = btn.dataset.toggleAns;
      ansOpen[key] = !ansOpen[key];
      render();
    }}));
    listEl.querySelectorAll("[data-mark-ok]").forEach(btn => btn.addEventListener("click", () => {{
      setManualMastered(btn.dataset.markOk, true);
      render();
    }}));
    listEl.querySelectorAll("[data-restore]").forEach(btn => btn.addEventListener("click", () => {{
      setManualMastered(btn.dataset.restore, false);
      render();
    }}));
  }}

  // Top filter events
  document.getElementById("btnOnlyRev").addEventListener("click", () => {{ onlyRev = !onlyRev; focusedIdx = 0; render(); }});
  document.getElementById("btnShowMastered").addEventListener("click", () => {{ showMastered = !showMastered; focusedIdx = 0; render(); }});
  const searchInput = document.getElementById("searchInput");
  searchInput.addEventListener("input", () => {{ searchQ = searchInput.value; focusedIdx = 0; render(); }});
  document.getElementById("btnClearSearch").addEventListener("click", () => {{ searchInput.value = ""; searchQ = ""; focusedIdx = 0; render(); searchInput.focus(); }});
  document.getElementById("btnResetMeta").addEventListener("click", () => {{
    if (confirm("确定要重置本错题本的连对次数与移出状态吗？（不会清空各章原本的刷题记录）")) {{
      lsDel(META_KEY);
      Object.keys(retryResult).forEach(k => delete retryResult[k]);
      Object.keys(retryDraft).forEach(k => delete retryDraft[k]);
      showToast("已重置错题本连对状态");
      render();
    }}
  }});

  // Keyboard shortcuts
  const kbdPop = document.getElementById("kbdHelpPop");
  document.getElementById("kbdHelpClose").addEventListener("click", () => kbdPop.classList.remove("open"));
  function focusCard(idx) {{
    const cards = document.querySelectorAll("#mistakeList .m-card");
    if (!cards.length) return;
    focusedIdx = Math.max(0, Math.min(cards.length - 1, idx));
    cards.forEach((c, i) => c.classList.toggle("is-focused", i === focusedIdx));
    cards[focusedIdx].scrollIntoView({{ behavior: "smooth", block: "center" }});
  }}

  window.addEventListener("keydown", (e) => {{
    const tag = (document.activeElement && document.activeElement.tagName || "").toUpperCase();
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (document.activeElement && document.activeElement.isContentEditable)) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === "Escape") {{
      kbdPop.classList.remove("open");
      document.getElementById("backupModal").classList.remove("open");
      return;
    }}
    if (e.key === "?") {{
      e.preventDefault();
      kbdPop.classList.toggle("open");
      return;
    }}
    if (document.getElementById("backupModal").classList.contains("open")) return;
    const cards = document.querySelectorAll("#mistakeList .m-card");
    if (!cards.length) return;
    const card = cards[focusedIdx] || cards[0];
    const k = e.key.toLowerCase();

    if (k === "j" || e.key === "ArrowDown") {{
      e.preventDefault();
      focusCard(focusedIdx + 1);
      return;
    }}
    if (k === "k" || e.key === "ArrowUp") {{
      e.preventDefault();
      focusCard(focusedIdx - 1);
      return;
    }}
    if (e.key === " ") {{
      e.preventDefault();
      const btn = card.querySelector("[data-toggle-ans]");
      if (btn) btn.click();
      return;
    }}
    if (e.key === "Enter") {{
      e.preventDefault();
      const subBtn = card.querySelector("[data-submit-multi]");
      if (subBtn && card.querySelector(".m-opt.selected")) {{ subBtn.click(); return; }}
      focusCard(focusedIdx + 1);
      return;
    }}
    const mapNum = {{ "1": "A", "2": "B", "3": "C", "4": "D" }};
    const optLetter = mapNum[k] || (["a", "b", "c", "d"].includes(k) ? k.toUpperCase() : null);
    if (optLetter) {{
      const optBtns = Array.from(card.querySelectorAll(".m-opt:not(:disabled)"));
      if (!optBtns.length) return;
      let target = optBtns.find(b => b.dataset.opt === optLetter);
      if (!target && optBtns.length === 2) {{
        // Align A/1 => 对/正确, B/2 => 错/错误
        if (optLetter === "A") target = optBtns.find(b => /对|正确/.test(b.textContent)) || optBtns[0];
        if (optLetter === "B") target = optBtns.find(b => /错|错误/.test(b.textContent)) || optBtns[1];
      }}
      if (target) {{ e.preventDefault(); target.click(); }}
    }}
  }});

  // Progress Export / Import
  const backupModal = document.getElementById("backupModal");
  const importFileInput = document.getElementById("importFileInput");
  const importPreview = document.getElementById("importPreview");
  const importErrMsg = document.getElementById("importErrMsg");
  const importSummary = document.getElementById("importSummary");
  let pendingImport = null;

  document.getElementById("btnOpenBackup").addEventListener("click", () => {{
    importErrMsg.textContent = "";
    importPreview.classList.remove("show");
    importFileInput.value = "";
    pendingImport = null;
    backupModal.classList.add("open");
  }});
  document.getElementById("backupClose").addEventListener("click", () => backupModal.classList.remove("open"));
  backupModal.addEventListener("click", (e) => {{ if (e.target === backupModal) backupModal.classList.remove("open"); }});

  document.getElementById("btnExportJson").addEventListener("click", () => {{
    const data = {{}};
    ALLOWED_KEYS.forEach(k => {{
      const v = lsGet(k);
      if (v !== null) data[k] = v;
    }});
    const payload = {{
      schemaVersion: 1,
      app: "cf-note",
      exportedAt: new Date().toISOString(),
      data,
    }};
    const blob = new Blob([JSON.stringify(payload, null, 2)], {{ type: "application/json" }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const dt = new Date().toISOString().slice(0, 10);
    a.href = url;
    a.download = `cf-note-progress-${{dt}}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast("已下载进度备份 JSON");
  }});

  importFileInput.addEventListener("change", () => {{
    importErrMsg.textContent = "";
    importPreview.classList.remove("show");
    pendingImport = null;
    const file = importFileInput.files && importFileInput.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {{
      try {{
        const obj = JSON.parse(String(reader.result || ""));
        if (!obj || typeof obj !== "object" || !obj.data || typeof obj.data !== "object") {{
          throw new Error("备份文件缺少有效的 data 对象。");
        }}
        if (obj.app && obj.app !== "cf-note") {{
          throw new Error("非本复习站导出的备份文件。");
        }}
        const clean = {{}};
        let chCnt = 0, ansCnt = 0, flagCnt = 0;
        Object.keys(obj.data).forEach(k => {{
          if (!ALLOWED_KEYS.has(k)) return;
          clean[k] = typeof obj.data[k] === "string" ? obj.data[k] : JSON.stringify(obj.data[k]);
          if (k.startsWith("cfnote_qb_ch")) {{
            chCnt++;
            try {{
              const s = JSON.parse(clean[k]);
              ansCnt += s && s.answers ? Object.keys(s.answers).length : 0;
              flagCnt += s && s.flagged ? Object.keys(s.flagged).filter(x => s.flagged[x]).length : 0;
            }} catch (e) {{}}
          }}
        }});
        if (!Object.keys(clean).length) throw new Error("未检测到可导入的 cfnote_* 进度键。");
        pendingImport = clean;
        importSummary.innerHTML = `检测到 <strong>${{chCnt}}</strong> 章记录 · 共 <strong>${{ansCnt}}</strong> 条作答 · <strong>${{flagCnt}}</strong> 条待二刷标记`;
        importPreview.classList.add("show");
      }} catch (err) {{
        importErrMsg.textContent = "导入校验失败：" + (err && err.message ? err.message : "JSON 格式错误");
      }}
    }};
    reader.readAsText(file, "utf-8");
  }});

  document.getElementById("btnConfirmImport").addEventListener("click", () => {{
    if (!pendingImport) return;
    const mode = document.querySelector('input[name="importMode"]:checked').value;
    if (mode === "overwrite") {{
      ALLOWED_KEYS.forEach(k => lsDel(k));
      Object.entries(pendingImport).forEach(([k, v]) => lsSet(k, v));
    }} else {{
      Object.entries(pendingImport).forEach(([k, v]) => {{
        if (k.startsWith("cfnote_qb_ch")) {{
          const cur = readChapterState(k.replace("cfnote_qb_ch", ""));
          try {{
            const inc = JSON.parse(v);
            const mergedAns = Object.assign({{}}, cur.answers, inc.answers || {{}});
            const mergedFlag = Object.assign({{}}, cur.flagged, inc.flagged || {{}});
            lsSet(k, JSON.stringify({{ answers: mergedAns, flagged: mergedFlag }}));
          }} catch (e) {{}}
        }} else if (k === META_KEY) {{
          const cur = loadMeta();
          try {{
            const inc = JSON.parse(v);
            const items = Object.assign({{}}, cur.items);
            Object.entries(inc.items || {{}}).forEach(([mk, mv]) => {{
              if (!items[mk] || Number(mv.lastTs || 0) >= Number(items[mk].lastTs || 0)) items[mk] = mv;
            }});
            saveMeta({{ version: 1, items }});
          }} catch (e) {{}}
        }} else {{
          lsSet(k, v);
        }}
      }});
    }}
    backupModal.classList.remove("open");
    showToast(mode === "overwrite" ? "已覆盖导入本地进度" : "已合并导入本地进度");
    render();
  }});

  render();
}})();
</script>
</body>
</html>
"""


def main() -> None:
    chapters, questions = load_all_questions()
    html = build_html(chapters, questions)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Built {OUT_HTML} ({len(html.encode('utf-8')):,} bytes) | {len(questions)} Qs | 14 revised Qs | 15 tags")


if __name__ == "__main__":
    main()
