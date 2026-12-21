#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generic Question Bank Parser for C.F. Note (Chapters 1–7).
Scans questionbank/cleaned_docs/*.md (read-only) and outputs
study_notes/parsed_qb/ch1.json .. ch7.json with strict QA verification.
"""

import json
import os
import re
from collections import Counter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
QB_DIR = os.path.join(PROJECT_ROOT, "questionbank", "cleaned_docs")
OUT_DIR = os.path.join(PROJECT_ROOT, "study_notes", "parsed_qb")

CH_MAP = [
    (1, "财务管理第一章题库（修订版）.md", 85, 0),
    (2, "财务管理第二章题库（修订版）.md", 115, 3),
    (3, "财务管理第三章题库（修订版）.md", 92, 2),
    (4, "财务管理第四章题库（修订版）.md", 87, 1),
    (5, "财务管理第五章题库（修订版）.md", 91, 2),
    (6, "财务管理第六章题库（修订版）.md", 139, 3),
    (7, "财务管理第七章题库（修订版）.md", 71, 4),
]

TYPE_NORM = {
    "单选题": "单选",
    "单选": "单选",
    "多选题": "多选",
    "多选": "多选",
    "判断题": "判断",
    "判断": "判断",
    "简答题": "简答",
    "简答": "简答",
    "计算题": "计算",
    "计算": "计算",
}

HEADER_RE = re.compile(r"^(?:#+\s*)?[一二三四五六七八九十]+[\.．、]\s*(单选题|多选题|判断题|简答题|计算题|单选|多选|判断|简答|计算)")
Q_START_RE = re.compile(r"^(\d+)\s*[\.．、]\s*(.*)$")
INLINE_TYPE_RE = re.compile(r"^[（(]\s*(单选题|多选题|判断题|简答题|计算题|单选|多选|判断|简答|计算)\s*[）)]\s*(.*)$")
OPT_LINE_RE = re.compile(r"^([A-K])\s*[\.．、]\s*(.*)$")
INLINE_OPT_SPLIT_RE = re.compile(r"(?:^|\s+)([A-K])\s*[\.．、]\s*")


def normalize_answer(qtype, raw_ans):
    s = raw_ans.strip()
    if not s:
        return ""
    if qtype == "判断":
        if "对" in s or "正确" in s or re.fullmatch(r"A", s, re.I):
            return "正确"
        if "错" in s or "错误" in s or re.fullmatch(r"B", s, re.I):
            return "错误"
        return s
    if qtype == "多选":
        letters = sorted(set(re.findall(r"[A-K]", s.upper())))
        # Guard against prose accidentally containing letters
        if letters and re.fullmatch(r"[A-Ka-k、,，\s]+", s):
            return "".join(letters)
        return s
    if qtype == "单选":
        m = re.match(r"^\s*([A-K])\s*$", s, re.I)
        return m.group(1).upper() if m else s
    return s


def infer_type(explicit_type, section_type, options, raw_ans):
    if explicit_type:
        return TYPE_NORM.get(explicit_type, explicit_type)
    if not options:
        if section_type in ("计算", "简答"):
            return section_type
        return "简答"
    if len(options) == 2:
        vals = "".join(options.values())
        if "对" in vals and "错" in vals:
            return "判断"
    # Check if answer has multiple option letters
    if raw_ans and re.fullmatch(r"[A-Ka-k、,，\s]+", raw_ans.strip()):
        letters = re.findall(r"[A-K]", raw_ans.upper())
        if len(letters) > 1:
            return "多选"
    if section_type:
        return section_type
    return "单选"


def parse_chapter(path, ch_num):
    text = open(path, encoding="utf-8").read()
    lines = text.splitlines()
    warnings = []

    raw_items = []
    cur = None
    section_type = None

    for lineno, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        if not line:
            continue

        # Section header (e.g. "一. 单选题（共23题）")
        hm = HEADER_RE.match(line)
        if hm:
            section_type = TYPE_NORM.get(hm.group(1), hm.group(1))
            continue

        # New question start?
        qm = Q_START_RE.match(line)
        if qm:
            if cur is not None:
                raw_items.append(cur)
            cur = {
                "id": int(qm.group(1)),
                "section_type": section_type,
                "start_line": lineno,
                "first_rest": qm.group(2).strip(),
                "body_lines": [],
            }
            continue

        if cur is None:
            warnings.append(f"Ch{ch_num} L{lineno}: unrecognized leading line before Q1: {line[:60]}")
            continue

        cur["body_lines"].append((lineno, line))

    if cur is not None:
        raw_items.append(cur)

    parsed = []
    for item in raw_items:
        qid = item["id"]
        first = item["first_rest"]
        explicit_type = None
        tm = INLINE_TYPE_RE.match(first)
        if tm:
            explicit_type = tm.group(1)
            first = tm.group(2).strip()

        stem_lines = [first] if first else []
        options = {}
        ans_lines = []
        ana_lines = []
        mode = "stem"  # stem -> options -> answer -> analysis
        raw_block_text = item["first_rest"] + "\n" + "\n".join(l for _, l in item["body_lines"])

        for lineno, line in item["body_lines"]:
            if line.startswith("【答案】"):
                mode = "answer"
                rest = line[len("【答案】"):].strip()
                if rest:
                    ans_lines.append(rest)
                continue
            if line.startswith("【解析】"):
                mode = "analysis"
                rest = line[len("【解析】"):].strip()
                if rest:
                    ana_lines.append(rest)
                continue

            if mode == "answer":
                # Sometimes 【解析】 is embedded later on the same block
                ans_lines.append(line)
                continue
            if mode == "analysis":
                ana_lines.append(line)
                continue

            # Still in stem or options: check option line
            om = OPT_LINE_RE.match(line)
            if om:
                key, val = om.group(1), om.group(2).strip()
                # Check if multiple options sit on the same line (e.g. "A. xxx  B. yyy")
                if re.search(r"\s+[B-K]\s*[\.．、]", val):
                    parts = INLINE_OPT_SPLIT_RE.split(line)
                    # parts = ['', 'A', 'valA', 'B', 'valB', ...]
                    if len(parts) >= 5 and len(parts) % 2 == 1:
                        for idx in range(1, len(parts), 2):
                            options[parts[idx]] = parts[idx + 1].strip()
                    else:
                        options[key] = val
                else:
                    options[key] = val
                mode = "options"
                continue

            if mode == "options":
                # Could be a wrapped continuation of the last option or unexpected line
                if options:
                    last_key = list(options.keys())[-1]
                    options[last_key] = (options[last_key] + " " + line).strip()
                    warnings.append(f"Ch{ch_num} L{lineno} (Q{qid}): continued option {last_key}: {line[:50]}")
                else:
                    stem_lines.append(line)
            else:
                stem_lines.append(line)

        raw_ans = "\n".join(ans_lines).strip()
        raw_ana = "\n".join(ana_lines).strip()
        qtype = infer_type(explicit_type, item["section_type"], options, raw_ans)
        norm_ans = normalize_answer(qtype, raw_ans)
        is_rev = "【修订】" in raw_block_text

        parsed.append({
            "id": qid,
            "type": qtype,
            "stem": "\n".join(stem_lines).strip(),
            "options": options,
            "answer": norm_ans,
            "analysis": raw_ana,
            "is_revised": is_rev,
        })

    return parsed, warnings


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    all_warnings = []
    total_q = 0
    total_rev = 0
    qa_anomalies = []

    print(f"{'章':<4} {'文件':<30} {'题数':>6} {'预期':>6} {'修订':>5} {'预期':>5} {'题型分布'}")
    print("-" * 102)

    for ch, fname, exp_q, exp_rev in CH_MAP:
        path = os.path.join(QB_DIR, fname)
        items, warns = parse_chapter(path, ch)
        all_warnings.extend(warns)

        out_path = os.path.join(OUT_DIR, f"ch{ch}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)

        q_cnt = len(items)
        rev_cnt = sum(1 for x in items if x["is_revised"])
        rev_tag_cnt = sum(
            (x["stem"] + x["answer"] + x["analysis"]).count("【修订】")
            for x in items
        )
        total_q += q_cnt
        total_rev += rev_tag_cnt

        t_cnt = Counter(x["type"] for x in items)
        t_str = " / ".join(f"{k}:{t_cnt[k]}" for k in ("单选", "多选", "判断", "简答", "计算") if t_cnt.get(k))

        status_q = "OK" if q_cnt == exp_q else "MISMATCH!"
        status_r = "OK" if rev_tag_cnt == exp_rev else "MISMATCH!"
        print(f"第{ch}章 {fname:<28} {q_cnt:>4}({status_q[:2]}) {exp_q:>4}  {rev_tag_cnt:>2}处/{rev_cnt}题({status_r[:2]}) {exp_rev:>2}   {t_str}")

        # Per-question anomaly checks
        missing_ans = [x["id"] for x in items if not x["answer"]]
        missing_ana = [x["id"] for x in items if not x["analysis"]]
        bad_opts = [(x["id"], x["type"], len(x["options"])) for x in items if x["type"] in ("单选", "多选") and len(x["options"]) != 4]
        if missing_ans or missing_ana or bad_opts:
            qa_anomalies.append((ch, missing_ans, missing_ana, bad_opts))

    print("-" * 102)
    print(f"合计: {total_q} 题 (预期 680) | 【修订】标记: {total_rev} 处 (预期 15)")

    print("\n=== 边界行警告 ===")
    if all_warnings:
        for w in all_warnings:
            print("  ", w)
    else:
        print("  无任何边界行警告。")

    print("\n=== 缺答案 / 缺解析 / 选项数异常（单选或多选 ≠ 4 项） ===")
    if qa_anomalies:
        for ch, m_ans, m_ana, b_opt in qa_anomalies:
            print(f"第 {ch} 章:")
            if m_ans:
                print(f"  缺答案: {m_ans}")
            if m_ana:
                print(f"  缺解析: {m_ana}")
            if b_opt:
                by_len = {}
                for qid, qt, n in b_opt:
                    by_len.setdefault((qt, n), []).append(qid)
                for (qt, n), qids in sorted(by_len.items()):
                    print(f"  {qt} 选项数={n} ({len(qids)} 题): {qids}")
    else:
        print("  全部题目答案、解析、选项数正常。")


if __name__ == "__main__":
    main()
