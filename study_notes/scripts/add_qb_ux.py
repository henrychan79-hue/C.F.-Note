#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent desktop keyboard shortcut enhancer for the 7 chapter *_交互版.html files.
- Markers: /* cf-qb-ux */ (CSS) and data-cf-ux="kbd" (HTML/JS).
- Preserves original line endings (CRLF / LF).
- Strictly NEVER modifies existing <script> blocks, embedded JSON, Base64 images,
  SVGs, formulas, <meta name="author">, data-cf-sig="beria", or data-cf-back="index".
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # study_notes/
CHAPTER_FILES = sorted(ROOT.glob("*_交互版.html"))

UX_CSS = """
/* cf-qb-ux */
#qbList .qb-card {
  padding-left: 14px;
  padding-right: 12px;
  margin-left: -14px;
  margin-right: -12px;
  border-left: 2px solid transparent;
  transition: background 0.14s ease, border-color 0.14s ease;
}
#qbList .qb-card.cf-kbd-focus {
  border-left-color: var(--primary, #cc785c);
  background: rgba(204, 120, 92, 0.035);
}
.cf-kbd-hint {
  margin-top: 22px;
  text-align: center;
  font-size: 11.5px;
  color: var(--muted-soft, #8e8b82);
  letter-spacing: 0.02em;
}
.cf-kbd-pop {
  position: fixed;
  right: 20px;
  bottom: 20px;
  z-index: 95;
  display: none;
  width: min(300px, calc(100vw - 40px));
  background: rgba(250, 249, 245, 0.96);
  backdrop-filter: blur(6px);
  border: 1px solid var(--hairline, #e6dfd8);
  border-radius: 10px;
  padding: 14px 16px;
  box-shadow: 0 12px 32px rgba(20, 20, 19, 0.12);
  font-size: 12.5px;
  color: var(--body, #3d3d3a);
}
.cf-kbd-pop.open { display: block; }
.cf-kbd-pop-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  color: var(--ink, #141413);
  margin-bottom: 8px;
}
.cf-kbd-pop-close {
  border: 1px solid var(--hairline, #e6dfd8);
  background: none;
  color: var(--muted, #6c6a64);
  font-size: 11px;
  border-radius: 4px;
  padding: 1px 6px;
  cursor: pointer;
}
.cf-kbd-row {
  display: flex;
  justify-content: space-between;
  padding: 3px 0;
  border-bottom: 1px solid var(--hairline-soft, #ebe6df);
}
.cf-kbd-row:last-child { border-bottom: none; }
.cf-kbd-pop kbd {
  font-family: var(--font-mono, Consolas, monospace);
  font-size: 11px;
  background: var(--surface-soft, #f5f0e8);
  border: 1px solid var(--hairline, #e6dfd8);
  border-radius: 3px;
  padding: 0 5px;
  color: var(--ink, #141413);
}
@media (max-width: 720px) {
  .cf-kbd-hint, .cf-kbd-pop { display: none !important; }
}
@media print {
  .cf-kbd-hint, .cf-kbd-pop { display: none !important; }
  #qbList .qb-card.cf-kbd-focus { background: none !important; border-left-color: transparent !important; }
}
"""

UX_HINT_HTML = (
    '<div class="cf-kbd-hint" data-cf-ux="kbd-hint">'
    '快捷键：A–D / 1–4 作答 · Space 解析 · Enter 提交/下一题 · J/K 或 ↑↓ 切题 · ? 帮助'
    '</div>'
)

UX_POP_HTML = """<div class="cf-kbd-pop" id="cfKbdPop" data-cf-ux="kbd-help">
  <div class="cf-kbd-pop-title"><span>题库快捷键</span><button type="button" class="cf-kbd-pop-close" id="cfKbdClose">ESC</button></div>
  <div class="cf-kbd-row"><span>选择选项（判断 1/A=对，2/B=错）</span><span><kbd>A</kbd>–<kbd>D</kbd> / <kbd>1</kbd>–<kbd>4</kbd></span></div>
  <div class="cf-kbd-row"><span>展开 / 收起当前题解析</span><span><kbd>Space</kbd></span></div>
  <div class="cf-kbd-row"><span>提交多选 / 跳至下一题</span><span><kbd>Enter</kbd></span></div>
  <div class="cf-kbd-row"><span>上一题 / 下一题</span><span><kbd>K</kbd>/<kbd>J</kbd> · <kbd>↑</kbd>/<kbd>↓</kbd></span></div>
  <div class="cf-kbd-row"><span>开关此帮助</span><span><kbd>?</kbd></span></div>
</div>"""

UX_SCRIPT_HTML = """<script data-cf-ux="kbd">
(function () {
  var listEl = document.getElementById("qbList");
  var popEl = document.getElementById("cfKbdPop");
  var closeBtn = document.getElementById("cfKbdClose");
  if (!listEl) return;

  var focusedId = null;

  function getCards() {
    return Array.prototype.slice.call(listEl.querySelectorAll(".qb-card"));
  }

  function applyFocus(scroll) {
    var cards = getCards();
    if (!cards.length) return null;
    var target = null;
    if (focusedId) {
      target = cards.find(function (c) { return c.id === focusedId; }) || null;
    }
    if (!target) {
      target = cards[0];
      focusedId = target.id;
    }
    cards.forEach(function (c) { c.classList.toggle("cf-kbd-focus", c === target); });
    if (scroll) target.scrollIntoView({ behavior: "smooth", block: "center" });
    return target;
  }

  function stepFocus(delta) {
    var cards = getCards();
    if (!cards.length) return;
    var idx = cards.findIndex(function (c) { return c.id === focusedId; });
    if (idx === -1) idx = 0;
    else idx = Math.max(0, Math.min(cards.length - 1, idx + delta));
    focusedId = cards[idx].id;
    applyFocus(true);
  }

  listEl.addEventListener("pointerdown", function (e) {
    var card = e.target.closest(".qb-card");
    if (!card) return;
    focusedId = card.id;
    applyFocus(false);
  });

  if (typeof MutationObserver === "function") {
    var obs = new MutationObserver(function () {
      if (document.body.classList.contains("mode-qb")) applyFocus(false);
    });
    obs.observe(listEl, { childList: true });
  }

  if (closeBtn && popEl) {
    closeBtn.addEventListener("click", function () { popEl.classList.remove("open"); });
  }

  window.addEventListener("keydown", function (e) {
    if (!document.body.classList.contains("mode-qb")) return;
    var active = document.activeElement;
    var tag = active && active.tagName ? active.tagName.toUpperCase() : "";
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (active && active.isContentEditable)) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;

    if (e.key === "Escape") {
      if (popEl && popEl.classList.contains("open")) {
        popEl.classList.remove("open");
        e.preventDefault();
      }
      return;
    }
    if (e.key === "?") {
      if (popEl) { e.preventDefault(); popEl.classList.toggle("open"); }
      return;
    }

    var cards = getCards();
    if (!cards.length) return;
    var card = applyFocus(false);
    if (!card) return;
    var k = e.key.toLowerCase();

    if (k === "j" || e.key === "ArrowDown") {
      e.preventDefault();
      stepFocus(1);
      return;
    }
    if (k === "k" || e.key === "ArrowUp") {
      e.preventDefault();
      stepFocus(-1);
      return;
    }
    if (e.key === " ") {
      e.preventDefault();
      var subjBtn = card.querySelector("[data-toggle-subj]");
      if (subjBtn) {
        subjBtn.click();
      } else {
        var fb = card.querySelector(".qb-feedback");
        if (fb) fb.classList.toggle("show");
      }
      return;
    }
    if (e.key === "Enter") {
      e.preventDefault();
      var multiBtn = card.querySelector("[data-submit-multi]");
      if (multiBtn && card.querySelector(".qb-opt.selected")) {
        multiBtn.click();
      } else {
        stepFocus(1);
      }
      return;
    }

    var numMap = { "1": "A", "2": "B", "3": "C", "4": "D" };
    var letter = numMap[k] || (["a", "b", "c", "d"].indexOf(k) !== -1 ? k.toUpperCase() : null);
    if (letter) {
      var opts = Array.prototype.slice.call(card.querySelectorAll(".qb-opt:not(:disabled)"));
      if (!opts.length) return;
      var target = null;
      if (opts.length === 2) {
        // True / False alignment by actual option label
        if (letter === "A") target = opts.find(function (b) { return /对|正确/.test(b.textContent); }) || opts[0];
        if (letter === "B") target = opts.find(function (b) { return /错|错误/.test(b.textContent); }) || opts[1];
      } else {
        target = opts.find(function (b) { return b.dataset.opt === letter; }) || null;
      }
      if (target) {
        e.preventDefault();
        target.click();
      }
    }
  });
})();
</script>"""


def patch_file(text: str) -> tuple[str, list[str]]:
    changes: list[str] = []

    if "/* cf-qb-ux */" not in text:
        idx = text.find("</style>")
        if idx == -1:
            raise ValueError("Missing </style>")
        text = text[:idx] + UX_CSS + text[idx:]
        changes.append("css")

    if 'data-cf-ux="kbd-hint"' not in text:
        marker = '<div id="qbList"></div>'
        pos = text.find(marker)
        if pos == -1:
            raise ValueError('Missing <div id="qbList"></div>')
        text = text[: pos + len(marker)] + "\n    " + UX_HINT_HTML + text[pos + len(marker) :]
        changes.append("hint")

    if 'data-cf-ux="kbd"' not in text:
        idx = text.rfind("</body>")
        if idx == -1:
            raise ValueError("Missing </body>")
        text = text[:idx] + UX_POP_HTML + "\n" + UX_SCRIPT_HTML + "\n" + text[idx:]
        changes.append("kbd-js")

    return text, changes


def main() -> None:
    assert len(CHAPTER_FILES) == 7, f"Expected 7 chapter HTMLs, found {len(CHAPTER_FILES)}"
    for p in CHAPTER_FILES:
        raw = p.read_bytes()
        eol = "\r\n" if b"\r\n" in raw else "\n"
        orig = raw.decode("utf-8").replace("\r\n", "\n")
        updated, changes = patch_file(orig)
        if changes:
            out_bytes = updated.replace("\n", eol).encode("utf-8")
            p.write_bytes(out_bytes)
            print(f"[patched] {p.name}: {', '.join(changes)} ({len(raw)} -> {len(out_bytes)} bytes)")
        else:
            print(f"[noop]    {p.name}: already enhanced")


if __name__ == "__main__":
    main()
