#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Reusable Question Bank Engine Injector for C.F. Note (Chapters 1–7).
Transforms any chapter interactive HTML into a dual-tab offline app:
  [精讲笔记] | [全量题库 (N 题)]
Zero external dependencies, warm-paper Claude aesthetic, localStorage per chapter.
Idempotent: safe to re-run on an already-injected HTML file.

Usage:
  python study_notes/scripts/inject_qb.py \
    --chapter 2 \
    --json study_notes/parsed_qb/ch2.json \
    --html study_notes/第2章_货币时间价值_交互版.html
"""

import argparse
import json
import os
import re
import sys

STYLE_START = "/* === QB-INJECT-STYLE-START === */"
STYLE_END = "/* === QB-INJECT-STYLE-END === */"
PANEL_START = "<!-- === QB-INJECT-PANEL-START === -->"
PANEL_END = "<!-- === QB-INJECT-PANEL-END === -->"
SCRIPT_START = "<!-- === QB-INJECT-SCRIPT-START === -->"
SCRIPT_END = "<!-- === QB-INJECT-SCRIPT-END === -->"
TABS_START = "<!-- === QB-INJECT-TABS-START === -->"
TABS_END = "<!-- === QB-INJECT-TABS-END === -->"

QB_CSS = f'''{STYLE_START}
/* Dual-Tab Switcher in Sticky Topbar */
.qb-topbar-tabs {{
  display: inline-flex;
  align-items: center;
  gap: 2px;
  background: var(--surface-soft, #f5f0e8);
  border: 1px solid var(--hairline, #e6dfd8);
  border-radius: 8px;
  padding: 2px;
  flex-shrink: 0;
}}
.qb-tab-btn {{
  border: none;
  background: transparent;
  color: var(--muted, #6c6a64);
  font-family: var(--font-body, "Microsoft YaHei", sans-serif);
  font-size: 13px;
  font-weight: 500;
  padding: 5px 12px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.14s, color 0.14s;
}}
.qb-tab-btn:hover {{
  color: var(--ink, #141413);
}}
.qb-tab-btn.active {{
  background: var(--canvas, #faf9f5);
  color: var(--ink, #141413);
  font-weight: 600;
  box-shadow: 0 1px 2px rgba(20, 20, 19, 0.06);
}}
.qb-tab-count {{
  font-family: var(--font-mono, monospace);
  font-size: 11.5px;
  color: var(--primary-active, #a9583e);
  margin-left: 3px;
}}
body.mode-qb .topbar .nav-links {{
  display: none;
}}
body.mode-qb #tabPanelNotes {{
  display: none;
}}
#tabPanelQB {{
  display: none;
}}
body.mode-qb #tabPanelQB {{
  display: block;
}}

/* QB Main Container (aligned to 820px reading column) */
.qb-container {{
  max-width: var(--reading-width, 820px);
  margin: 0 auto;
  padding: 36px 24px 80px;
}}
.qb-header {{
  padding-bottom: 20px;
  margin-bottom: 20px;
  border-bottom: 1px solid var(--hairline, #e6dfd8);
}}
.qb-header h2 {{
  margin: 0 0 6px;
  font-family: var(--font-display, "Microsoft YaHei", sans-serif);
  font-size: 24px;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--ink, #141413);
}}
.qb-subtitle {{
  font-size: 13.5px;
  color: var(--muted, #6c6a64);
}}

/* Filter & Control Bar */
.qb-controls {{
  background: var(--surface-soft, #f5f0e8);
  border: 1px solid var(--hairline, #e6dfd8);
  border-radius: 12px;
  padding: 14px 16px;
  margin-bottom: 20px;
}}
.qb-row {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}}
.qb-row + .qb-row {{
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--hairline, #e6dfd8);
}}
.qb-filter-group {{
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}}
.qb-chip {{
  border: 1px solid var(--hairline, #e6dfd8);
  background: var(--canvas, #faf9f5);
  color: var(--body, #3d3d3a);
  font-family: var(--font-body, "Microsoft YaHei", sans-serif);
  font-size: 12.5px;
  font-weight: 500;
  padding: 4px 10px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.14s;
}}
.qb-chip:hover {{
  border-color: var(--primary, #cc785c);
  color: var(--primary-active, #a9583e);
}}
.qb-chip.active {{
  background: var(--ink, #141413);
  border-color: var(--ink, #141413);
  color: var(--canvas, #faf9f5);
}}
.qb-chip.chip-accent.active {{
  background: var(--primary, #cc785c);
  border-color: var(--primary, #cc785c);
  color: #ffffff;
}}
.qb-chip.chip-rev.active {{
  background: var(--accent-success, #467353);
  border-color: var(--accent-success, #467353);
  color: #ffffff;
}}
.qb-mode-toggle {{
  display: inline-flex;
  border: 1px solid var(--hairline, #e6dfd8);
  border-radius: 8px;
  background: var(--canvas, #faf9f5);
  padding: 2px;
  flex-shrink: 0;
}}
.qb-mode-btn {{
  border: none;
  background: transparent;
  color: var(--muted, #6c6a64);
  font-family: var(--font-body, "Microsoft YaHei", sans-serif);
  font-size: 12.5px;
  font-weight: 500;
  padding: 4px 11px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
}}
.qb-mode-btn.active {{
  background: var(--primary, #cc785c);
  color: #ffffff;
}}
.qb-stats-line {{
  font-size: 13px;
  color: var(--body, #3d3d3a);
  font-variant-numeric: tabular-nums;
}}
.qb-stats-line strong {{
  color: var(--ink, #141413);
  font-weight: 600;
}}
.qb-reset-btn {{
  border: 1px solid var(--hairline, #e6dfd8);
  background: transparent;
  color: var(--muted, #6c6a64);
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
}}
.qb-reset-btn:hover {{
  border-color: var(--accent-error, #9c4242);
  color: var(--accent-error, #9c4242);
}}

/* Question Cards */
.qb-card {{
  border-bottom: 1px solid var(--hairline, #e6dfd8);
  padding: 22px 0 24px;
}}
.qb-card:last-child {{
  border-bottom: none;
}}
.qb-card-head {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}}
.qb-card-meta {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
}}
.qb-qid {{
  font-family: var(--font-mono, monospace);
  font-size: 13px;
  font-weight: 600;
  color: var(--ink, #141413);
}}
.qb-review-btn {{
  border: 1px solid var(--hairline, #e6dfd8);
  background: transparent;
  color: var(--muted, #6c6a64);
  font-size: 11.5px;
  font-weight: 500;
  padding: 2px 9px;
  border-radius: 4px;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.14s;
}}
.qb-review-btn:hover {{
  border-color: var(--primary, #cc785c);
  color: var(--primary-active, #a9583e);
}}
.qb-review-btn.flagged {{
  background: rgba(204, 120, 92, 0.12);
  border-color: var(--primary, #cc785c);
  color: var(--primary-active, #a9583e);
  font-weight: 600;
}}
.qb-stem {{
  font-size: 15px;
  line-height: 1.82;
  color: var(--body-strong, #252523);
  margin-bottom: 12px;
  white-space: normal;
}}

/* Dynamic Options List */
.qb-options {{
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-bottom: 12px;
}}
.qb-opt {{
  display: flex;
  align-items: flex-start;
  gap: 10px;
  width: 100%;
  text-align: left;
  border: 1px solid var(--hairline, #e6dfd8);
  background: #ffffff;
  color: var(--body, #3d3d3a);
  font-family: var(--font-body, "Microsoft YaHei", sans-serif);
  font-size: 14.2px;
  line-height: 1.6;
  padding: 9px 13px;
  border-radius: 8px;
  cursor: pointer;
  transition: border-color 0.12s, background 0.12s;
}}
.qb-opt:hover:not(:disabled) {{
  border-color: var(--primary, #cc785c);
  background: var(--primary-tint, rgba(204, 120, 92, 0.06));
}}
.qb-opt-key {{
  font-family: var(--font-mono, monospace);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--muted, #6c6a64);
  min-width: 18px;
  flex-shrink: 0;
  padding-top: 1px;
}}
.qb-opt.selected {{
  border-color: var(--primary, #cc785c);
  background: var(--primary-tint, rgba(204, 120, 92, 0.08));
  color: var(--ink, #141413);
}}
.qb-opt.selected .qb-opt-key {{
  color: var(--primary-active, #a9583e);
}}
.qb-opt.correct {{
  border-color: #467353;
  background: #f2f7f3;
  color: #1f3d28;
}}
.qb-opt.correct .qb-opt-key {{
  color: #467353;
}}
.qb-opt.wrong {{
  border-color: #9c4242;
  background: #fbf3f3;
  color: #5e2222;
}}
.qb-opt.wrong .qb-opt-key {{
  color: #9c4242;
}}
.qb-opt:disabled {{
  cursor: default;
}}

/* Multi & Subjective Actions */
.qb-actions {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}}
.qb-btn-primary {{
  border: 1px solid var(--primary, #cc785c);
  background: var(--primary, #cc785c);
  color: #ffffff;
  font-family: var(--font-body, "Microsoft YaHei", sans-serif);
  font-size: 13px;
  font-weight: 500;
  padding: 6px 14px;
  border-radius: 7px;
  cursor: pointer;
}}
.qb-btn-primary:hover {{
  background: var(--primary-active, #a9583e);
  border-color: var(--primary-active, #a9583e);
}}
.qb-btn-sub {{
  border: 1px solid var(--hairline, #e6dfd8);
  background: var(--canvas, #faf9f5);
  color: var(--body-strong, #252523);
  font-family: var(--font-body, "Microsoft YaHei", sans-serif);
  font-size: 12.8px;
  font-weight: 500;
  padding: 5px 12px;
  border-radius: 7px;
  cursor: pointer;
}}
.qb-btn-sub:hover {{
  border-color: var(--primary, #cc785c);
  color: var(--primary-active, #a9583e);
}}
.qb-btn-sub.active-ok {{
  background: #f2f7f3;
  border-color: #467353;
  color: #2c5238;
}}
.qb-btn-sub.active-bad {{
  background: rgba(204, 120, 92, 0.12);
  border-color: var(--primary, #cc785c);
  color: var(--primary-active, #a9583e);
}}

/* Feedback & Analysis Panel */
.qb-feedback {{
  display: none;
  margin-top: 10px;
  border: 1px solid var(--hairline, #e6dfd8);
  border-left: 3px solid var(--muted, #6c6a64);
  background: var(--surface-soft, #f5f0e8);
  border-radius: 0 8px 8px 0;
  padding: 12px 15px;
  font-size: 13.8px;
  line-height: 1.78;
  color: var(--body, #3d3d3a);
}}
.qb-feedback.show {{
  display: block;
}}
.qb-feedback.ok {{
  border-left-color: #467353;
}}
.qb-feedback.bad {{
  border-left-color: #9c4242;
}}
.qb-ans-line {{
  font-weight: 600;
  color: var(--ink, #141413);
  margin-bottom: 5px;
}}
.qb-verdict-ok {{ color: #467353; margin-right: 8px; }}
.qb-verdict-bad {{ color: #9c4242; margin-right: 8px; }}
.qb-empty {{
  text-align: center;
  padding: 44px 16px;
  color: var(--muted, #6c6a64);
  font-size: 14px;
  border: 1px dashed var(--hairline, #e6dfd8);
  border-radius: 10px;
  background: var(--surface-soft, #f5f0e8);
}}

@media (max-width: 720px) {{
  .qb-container {{ padding: 24px 16px 64px; }}
  .qb-tab-btn {{ padding: 4px 8px; font-size: 12px; }}
}}
{STYLE_END}'''


def safe_json_for_script(obj):
    s = json.dumps(obj, ensure_ascii=False)
    s = s.replace("</", "<\\/")
    s = s.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return s


def strip_block(text, start_marker, end_marker):
    pattern = re.compile(re.escape(start_marker) + r".*?" + re.escape(end_marker), re.S)
    return pattern.sub("", text)


def build_qb_js(ch_num, data, rev_tag_total):
    payload = safe_json_for_script(data)
    return f'''{SCRIPT_START}
<script>
(function () {{
  const QB_CHAPTER = {ch_num};
  const QB_STORAGE_KEY = "cfnote_qb_ch{ch_num}";
  const QB_REV_TAGS = {rev_tag_total};
  const QB_DATA = {payload};

  const TYPE_ORDER = ["单选", "多选", "判断", "简答", "计算"];
  const tabNotesBtn = document.getElementById("qbTabNotesBtn");
  const tabBankBtn = document.getElementById("qbTabBankBtn");
  const typeBar = document.getElementById("qbTypeBar");
  const specialBar = document.getElementById("qbSpecialBar");
  const modeQuizBtn = document.getElementById("qbModeQuizBtn");
  const modeMemoBtn = document.getElementById("qbModeMemoBtn");
  const statsLine = document.getElementById("qbStatsLine");
  const resetBtn = document.getElementById("qbResetBtn");
  const listEl = document.getElementById("qbList");

  let state = {{
    answers: {{}},     // qid -> {{ chosen: "A" | "AD" | "self", correct: true|false }}
    flagged: {{}},     // qid -> true
  }};

  function loadState() {{
    try {{
      const raw = localStorage.getItem(QB_STORAGE_KEY);
      if (raw) {{
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object") {{
          state.answers = parsed.answers && typeof parsed.answers === "object" ? parsed.answers : {{}};
          state.flagged = parsed.flagged && typeof parsed.flagged === "object" ? parsed.flagged : {{}};
        }}
      }}
    }} catch (err) {{
      // Ignore offline file:// localStorage restrictions gracefully
    }}
  }}

  function saveState() {{
    try {{
      localStorage.setItem(QB_STORAGE_KEY, JSON.stringify(state));
    }} catch (err) {{
      // Ignore storage errors
    }}
  }}

  let filterType = "全部";
  let onlyRevised = false;
  let onlyFlagged = false;
  let studyMode = "quiz"; // "quiz" | "memo"
  const multiDraft = {{}};  // qid -> Set of chosen option keys
  const subjOpen = {{}};    // qid -> true

  function escHtml(str) {{
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }}

  function fmtText(str) {{
    return escHtml(str).replace(/\\r?\\n/g, "<br>");
  }}

  function getJudgeLetter(q) {{
    const ans = String(q.answer || "").trim();
    const entries = Object.entries(q.options || {{}});
    if (entries.length === 2) {{
      for (const [k, v] of entries) {{
        if (ans === "正确" && (v.includes("对") || v.includes("正确"))) return k;
        if (ans === "错误" && (v.includes("错") || v.includes("错误"))) return k;
      }}
    }}
    if (ans === "正确") return "A";
    if (ans === "错误") return "B";
    return ans;
  }}

  function judgeCorrect(q, chosen) {{
    if (q.type === "判断") {{
      return chosen === getJudgeLetter(q);
    }}
    if (q.type === "多选") {{
      const norm = String(chosen || "").split("").sort().join("");
      const exp = String(q.answer || "").replace(/[^A-K]/gi, "").toUpperCase().split("").sort().join("");
      return norm === exp;
    }}
    return String(chosen || "").toUpperCase() === String(q.answer || "").trim().toUpperCase();
  }}

  function getFiltered() {{
    return QB_DATA.filter(q => {{
      if (filterType !== "全部" && q.type !== filterType) return false;
      if (onlyRevised && !q.is_revised) return false;
      if (onlyFlagged && !state.flagged[q.id]) return false;
      return true;
    }});
  }}

  function updateStats() {{
    const total = QB_DATA.length;
    const ansKeys = Object.keys(state.answers);
    const done = ansKeys.length;
    let objDone = 0, objOk = 0;
    ansKeys.forEach(k => {{
      const rec = state.answers[k];
      if (rec && typeof rec.correct === "boolean") {{
        objDone++;
        if (rec.correct) objOk++;
      }}
    }});
    const acc = objDone > 0 ? Math.round((objOk / objDone) * 100) + "%" : "—";
    const flagCnt = Object.keys(state.flagged).filter(k => state.flagged[k]).length;
    statsLine.innerHTML =
      `已做 <strong>${{done}} / ${{total}}</strong> · 正确率 <strong>${{acc}}</strong> · 待二刷 <strong>${{flagCnt}}</strong>`;
  }}

  function renderFilters() {{
    const counts = {{}};
    let revQCount = 0;
    QB_DATA.forEach(q => {{
      counts[q.type] = (counts[q.type] || 0) + 1;
      if (q.is_revised) revQCount++;
    }});
    const flagCnt = Object.keys(state.flagged).filter(k => state.flagged[k]).length;

    let typeHtml = `<button type="button" class="qb-chip${{filterType === "全部" ? " active" : ""}}" data-type="全部">全部 (${{QB_DATA.length}})</button>`;
    TYPE_ORDER.forEach(t => {{
      const c = counts[t] || 0;
      if (c > 0) {{
        typeHtml += `<button type="button" class="qb-chip${{filterType === t ? " active" : ""}}" data-type="${{t}}">${{t}} (${{c}})</button>`;
      }}
    }});
    typeBar.innerHTML = typeHtml;

    const revLabel = QB_REV_TAGS > revQCount
      ? `仅看【修订】 (${{revQCount}} 题 / ${{QB_REV_TAGS}} 处)`
      : `仅看【修订】 (${{revQCount}})`;

    specialBar.innerHTML =
      `<button type="button" class="qb-chip chip-rev${{onlyRevised ? " active" : ""}}" id="qbRevBtn">${{revLabel}}</button>` +
      `<button type="button" class="qb-chip chip-accent${{onlyFlagged ? " active" : ""}}" id="qbFlagBtn">错题 · 待二刷 (${{flagCnt}})</button>`;

    typeBar.querySelectorAll(".qb-chip").forEach(btn => {{
      btn.addEventListener("click", () => {{
        filterType = btn.dataset.type;
        renderAll();
      }});
    }});
    document.getElementById("qbRevBtn").addEventListener("click", () => {{
      onlyRevised = !onlyRevised;
      renderAll();
    }});
    document.getElementById("qbFlagBtn").addEventListener("click", () => {{
      onlyFlagged = !onlyFlagged;
      renderAll();
    }});

    modeQuizBtn.classList.toggle("active", studyMode === "quiz");
    modeMemoBtn.classList.toggle("active", studyMode === "memo");
  }}

  function renderCard(q) {{
    const rec = state.answers[q.id];
    const flagged = Boolean(state.flagged[q.id]);
    const isMemo = studyMode === "memo";
    const entries = Object.entries(q.options || {{}});
    const isObjective = q.type === "单选" || q.type === "多选" || q.type === "判断";
    const isGraded = Boolean(rec);
    const showAns = isMemo || (isObjective ? isGraded : Boolean(subjOpen[q.id]));

    let badges = `<span class="qb-qid">Q${{q.id}}</span><span class="badge badge-scene">${{escHtml(q.type)}}</span>`;
    if (q.is_revised) {{
      badges += `<span class="badge badge-rev">【修订】</span>`;
    }}

    let bodyHtml = "";
    if (isObjective) {{
      const correctLetters = q.type === "判断"
        ? new Set([getJudgeLetter(q)])
        : new Set(String(q.answer || "").replace(/[^A-K]/gi, "").toUpperCase().split(""));
      const draftSet = multiDraft[q.id] || new Set();
      const chosenSet = isGraded
        ? new Set(String(rec.chosen || "").toUpperCase().split(""))
        : draftSet;

      bodyHtml += `<div class="qb-options">`;
      entries.forEach(([k, v]) => {{
        let cls = "qb-opt";
        if (isMemo) {{
          if (correctLetters.has(k)) cls += " correct";
        }} else if (isGraded) {{
          if (correctLetters.has(k)) cls += " correct";
          else if (chosenSet.has(k)) cls += " wrong";
        }} else if (q.type === "多选" && draftSet.has(k)) {{
          cls += " selected";
        }}
        const dis = isMemo || isGraded ? " disabled" : "";
        bodyHtml += `<button type="button" class="${{cls}}" data-qid="${{q.id}}" data-opt="${{escHtml(k)}}"${{dis}}>` +
          `<span class="qb-opt-key">${{escHtml(k)}}.</span><span>${{fmtText(v)}}</span></button>`;
      }});
      bodyHtml += `</div>`;

      if (!isMemo && q.type === "多选" && !isGraded) {{
        bodyHtml += `<div class="qb-actions">` +
          `<button type="button" class="qb-btn-primary" data-submit-multi="${{q.id}}">提交核对</button>` +
          `<span style="font-size:12px;color:var(--muted,#6c6a64);">多选题需全选准确才算正确</span>` +
          `</div>`;
      }}
      if (!isMemo && isGraded) {{
        bodyHtml += `<div class="qb-actions">` +
          `<button type="button" class="qb-btn-sub" data-redo="${{q.id}}">重做本题</button>` +
          `</div>`;
      }}
    }} else {{
      // Subjective: 简答 / 计算
      const ratedOk = rec && rec.correct === true;
      const ratedBad = rec && rec.correct === false;
      bodyHtml += `<div class="qb-actions">`;
      if (!isMemo) {{
        bodyHtml += `<button type="button" class="qb-btn-sub" data-toggle-subj="${{q.id}}">${{subjOpen[q.id] ? "收起参考答案与解析" : "显示参考答案与解析"}}</button>`;
      }}
      bodyHtml +=
        `<button type="button" class="qb-btn-sub${{ratedOk ? " active-ok" : ""}}" data-rate="${{q.id}}" data-val="ok">已掌握</button>` +
        `<button type="button" class="qb-btn-sub${{ratedBad ? " active-bad" : ""}}" data-rate="${{q.id}}" data-val="bad">待二刷</button>` +
        `</div>`;
    }}

    // Feedback / Analysis
    let fbCls = "qb-feedback";
    if (showAns) fbCls += " show";
    let verdict = "";
    if (!isMemo && isObjective && isGraded) {{
      fbCls += rec.correct ? " ok" : " bad";
      verdict = rec.correct
        ? `<span class="qb-verdict-ok">回答正确</span>`
        : `<span class="qb-verdict-bad">回答有误（你选：${{escHtml(rec.chosen || "空")}}）</span>`;
    }}
    const ansLabel = q.type === "判断"
      ? escHtml(q.answer)
      : (q.type === "多选" ? escHtml(q.answer.split("").join("、")) : fmtText(q.answer));

    const fbHtml = `<div class="${{fbCls}}">` +
      `<div class="qb-ans-line">${{verdict}}参考答案：${{ansLabel}}</div>` +
      `<div>${{fmtText(q.analysis || "暂无解析")}}</div>` +
      `</div>`;

    return `<article class="qb-card" id="qb-card-${{q.id}}">` +
      `<div class="qb-card-head">` +
      `<div class="qb-card-meta">${{badges}}</div>` +
      `<button type="button" class="qb-review-btn${{flagged ? " flagged" : ""}}" data-flag="${{q.id}}">${{flagged ? "已标待二刷" : "标记待二刷"}}</button>` +
      `</div>` +
      `<div class="qb-stem">${{fmtText(q.stem)}}</div>` +
      bodyHtml + fbHtml + `</article>`;
  }}

  function renderList() {{
    const items = getFiltered();
    if (!items.length) {{
      listEl.innerHTML = `<div class="qb-empty">当前筛选条件下暂无题目。</div>`;
      return;
    }}
    listEl.innerHTML = items.map(renderCard).join("");

    // Bind option clicks
    listEl.querySelectorAll(".qb-opt:not(:disabled)").forEach(btn => {{
      btn.addEventListener("click", () => {{
        const qid = Number(btn.dataset.qid);
        const key = btn.dataset.opt;
        const q = QB_DATA.find(x => x.id === qid);
        if (!q) return;
        if (q.type === "多选") {{
          if (!multiDraft[qid]) multiDraft[qid] = new Set();
          if (multiDraft[qid].has(key)) multiDraft[qid].delete(key);
          else multiDraft[qid].add(key);
          btn.classList.toggle("selected");
        }} else {{
          const ok = judgeCorrect(q, key);
          state.answers[qid] = {{ chosen: key, correct: ok }};
          if (!ok) state.flagged[qid] = true;
          saveState();
          renderAll();
        }}
      }});
    }});

    // Bind multi submit
    listEl.querySelectorAll("[data-submit-multi]").forEach(btn => {{
      btn.addEventListener("click", () => {{
        const qid = Number(btn.dataset.submitMulti);
        const q = QB_DATA.find(x => x.id === qid);
        const set = multiDraft[qid];
        if (!set || set.size === 0) {{
          alert("请先至少勾选一个选项再提交核对。");
          return;
        }}
        const chosen = Array.from(set).sort().join("");
        const ok = judgeCorrect(q, chosen);
        state.answers[qid] = {{ chosen, correct: ok }};
        if (!ok) state.flagged[qid] = true;
        saveState();
        renderAll();
      }});
    }});

    // Bind redo
    listEl.querySelectorAll("[data-redo]").forEach(btn => {{
      btn.addEventListener("click", () => {{
        const qid = Number(btn.dataset.redo);
        delete state.answers[qid];
        delete multiDraft[qid];
        saveState();
        renderAll();
      }});
    }});

    // Bind subjective toggle
    listEl.querySelectorAll("[data-toggle-subj]").forEach(btn => {{
      btn.addEventListener("click", () => {{
        const qid = Number(btn.dataset.toggleSubj);
        subjOpen[qid] = !subjOpen[qid];
        renderAll();
      }});
    }});

    // Bind self-rating (已掌握 / 待二刷)
    listEl.querySelectorAll("[data-rate]").forEach(btn => {{
      btn.addEventListener("click", () => {{
        const qid = Number(btn.dataset.rate);
        const ok = btn.dataset.val === "ok";
        state.answers[qid] = {{ chosen: "self", correct: ok }};
        if (ok) delete state.flagged[qid];
        else state.flagged[qid] = true;
        saveState();
        renderAll();
      }});
    }});

    // Bind manual flag button
    listEl.querySelectorAll("[data-flag]").forEach(btn => {{
      btn.addEventListener("click", () => {{
        const qid = Number(btn.dataset.flag);
        if (state.flagged[qid]) delete state.flagged[qid];
        else state.flagged[qid] = true;
        saveState();
        renderAll();
      }});
    }});
  }}

  function renderAll() {{
    updateStats();
    renderFilters();
    renderList();
  }}

  // Mode toggle
  modeQuizBtn.addEventListener("click", () => {{ studyMode = "quiz"; renderAll(); }});
  modeMemoBtn.addEventListener("click", () => {{ studyMode = "memo"; renderAll(); }});

  // Reset progress with confirmation
  resetBtn.addEventListener("click", () => {{
    if (confirm(`确定要清空第 ${{QB_CHAPTER}} 章的全部做题记录与待二刷标记吗？`)) {{
      state = {{ answers: {{}}, flagged: {{}} }};
      Object.keys(multiDraft).forEach(k => delete multiDraft[k]);
      Object.keys(subjOpen).forEach(k => delete subjOpen[k]);
      saveState();
      renderAll();
    }}
  }});

  // Dual tab switch
  function setActiveTab(tab) {{
    const isQB = tab === "qb";
    document.body.classList.toggle("mode-qb", isQB);
    tabNotesBtn.classList.toggle("active", !isQB);
    tabBankBtn.classList.toggle("active", isQB);
    tabNotesBtn.setAttribute("aria-selected", String(!isQB));
    tabBankBtn.setAttribute("aria-selected", String(isQB));
    window.scrollTo({{ top: 0, behavior: "auto" }});
    if (isQB) renderAll();
  }}
  tabNotesBtn.addEventListener("click", () => setActiveTab("notes"));
  tabBankBtn.addEventListener("click", () => setActiveTab("qb"));

  // Init
  loadState();
  updateStats();
  renderFilters();
}})();
</script>
{SCRIPT_END}'''


def inject_chapter(ch_num, json_path, html_path):
    data = json.load(open(json_path, encoding="utf-8"))
    html = open(html_path, encoding="utf-8").read()
    total_q = len(data)
    rev_tag_total = sum(
        (str(x.get("stem", "")) + str(x.get("answer", "")) + str(x.get("analysis", ""))).count("【修订】")
        for x in data
    )

    # 1. Remove any previous injection cleanly (idempotent!)
    html = strip_block(html, STYLE_START, STYLE_END)
    html = strip_block(html, PANEL_START, PANEL_END)
    html = strip_block(html, SCRIPT_START, SCRIPT_END)
    html = strip_block(html, TABS_START, TABS_END)
    html = html.replace('<div id="tabPanelNotes">', "").replace("<!-- END tabPanelNotes -->", "")

    # 2. Inject QB CSS just before </style>
    idx_style_end = html.find("</style>")
    if idx_style_end == -1:
        raise RuntimeError("Could not find </style> in target HTML")
    html = html[:idx_style_end] + "\n" + QB_CSS + "\n" + html[idx_style_end:]

    # 3. Inject dual-tab switcher right after <div class="brand">...</div>
    tabs_html = (
        f'{TABS_START}\n'
        f'    <div class="qb-topbar-tabs" role="tablist" aria-label="视图切换">\n'
        f'      <button type="button" class="qb-tab-btn active" id="qbTabNotesBtn" role="tab" aria-selected="true">精讲笔记</button>\n'
        f'      <button type="button" class="qb-tab-btn" id="qbTabBankBtn" role="tab" aria-selected="false">全量题库<span class="qb-tab-count">({total_q})</span></button>\n'
        f'    </div>\n'
        f'    {TABS_END}'
    )
    brand_re = re.compile(r'(<div class="brand">.*?</div>)', re.S)
    html, n_brand = brand_re.subn(r"\1\n    " + tabs_html, html, count=1)
    if n_brand != 1:
        raise RuntimeError("Could not find <div class=\"brand\"> in topbar")

    # 4. Wrap existing <main class="container">...</main> inside #tabPanelNotes
    #    and place #tabPanelQB immediately after it
    m_main_open = re.search(r'<main class="container">', html)
    m_main_close = re.search(r"</main>", html)
    if not m_main_open or not m_main_close:
        raise RuntimeError("Could not find <main class=\"container\">...</main>")

    qb_panel_html = f'''{PANEL_START}
<section id="tabPanelQB" role="tabpanel" aria-label="全量题库">
  <div class="qb-container">
    <div class="qb-header">
      <h2>第 {ch_num} 章 · 全量题库（共 {total_q} 题）</h2>
      <div class="qb-subtitle">离线刷题引擎 · 进度自动保存至本地浏览器（按章独立存储）</div>
    </div>

    <div class="qb-controls">
      <div class="qb-row">
        <div class="qb-filter-group" id="qbTypeBar"></div>
        <div class="qb-mode-toggle" role="group" aria-label="做题模式">
          <button type="button" class="qb-mode-btn active" id="qbModeQuizBtn">刷题模式</button>
          <button type="button" class="qb-mode-btn" id="qbModeMemoBtn">背题模式</button>
        </div>
      </div>
      <div class="qb-row">
        <div class="qb-filter-group" id="qbSpecialBar"></div>
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
          <span class="qb-stats-line" id="qbStatsLine">已做 <strong>0 / {total_q}</strong></span>
          <button type="button" class="qb-reset-btn" id="qbResetBtn">重置本章进度</button>
        </div>
      </div>
    </div>

    <div id="qbList"></div>
  </div>
</section>
{PANEL_END}'''

    html = (
        html[:m_main_open.start()]
        + '<div id="tabPanelNotes">\n'
        + html[m_main_open.start():m_main_close.end()]
        + "\n</div><!-- END tabPanelNotes -->\n\n"
        + qb_panel_html
        + html[m_main_close.end():]
    )

    # 5. Inject QB JS just before </body>
    idx_body_end = html.rfind("</body>")
    if idx_body_end == -1:
        raise RuntimeError("Could not find </body>")
    qb_js = build_qb_js(ch_num, data, rev_tag_total)
    html = html[:idx_body_end] + qb_js + "\n" + html[idx_body_end:]

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Injected Ch{ch_num} ({total_q} Qs, {rev_tag_total} 【修订】 tags) -> {html_path} ({len(html.encode('utf-8')):,} bytes)")


def main():
    ap = argparse.ArgumentParser(description="Inject offline full question bank tab into chapter interactive HTML.")
    ap.add_argument("--chapter", type=int, required=True, help="Chapter number (1-7)")
    ap.add_argument("--json", required=True, help="Path to parsed_qb/chX.json")
    ap.add_argument("--html", required=True, help="Target interactive HTML path")
    args = ap.parse_args()
    inject_chapter(args.chapter, args.json, args.html)


if __name__ == "__main__":
    main()
