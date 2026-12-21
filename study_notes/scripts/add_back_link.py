#!/usr/bin/env python3
"""
Idempotent topbar '← 目录' link injector for the 7 chapter *_交互版.html files.
- Uses markers /* cf-back-index */ (CSS) and data-cf-back="index" (HTML).
- Preserves original line endings (CRLF / LF).
- Strictly NEVER modifies <script>, embedded JSON, Base64 images, SVGs, formulas,
  <meta name="author">, or existing data-cf-sig="beria" colophon nodes.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # study_notes/
CHAPTER_FILES = sorted(ROOT.glob("*_交互版.html"))

BACK_LINK_HTML = (
    '<a class="back-index-link" data-cf-back="index" href="./index.html" '
    'title="返回总目录（需与 index.html 放在同一文件夹）">← 目录</a>'
)

BACK_LINK_CSS = """
/* cf-back-index */
.topbar-inner {
  gap: 12px;
}
.topbar-inner .brand {
  margin-right: auto;
  flex-shrink: 0;
  white-space: nowrap;
}
.back-index-link {
  display: inline-flex;
  align-items: center;
  font-size: 13px;
  font-weight: 500;
  color: var(--muted);
  text-decoration: none;
  white-space: nowrap;
  flex-shrink: 0;
  padding: 4px 12px 4px 0;
  margin-right: 0;
  border-right: 1px solid var(--hairline);
  background: none;
  border-radius: 0;
  transition: color 0.16s ease;
}
.back-index-link:hover {
  color: var(--primary);
}
.topbar .nav-links {
  gap: 1px;
}
.topbar .nav-links a {
  padding: 5px 6px;
}
@media (max-width: 720px) {
  .topbar-inner {
    gap: 8px;
    padding: 10px 12px;
  }
  .topbar-inner .brand {
    font-size: 12.5px;
  }
  .back-index-link {
    font-size: 12px;
    padding: 3px 8px 3px 0;
  }
}
@media print {
  .back-index-link {
    display: none !important;
  }
}
"""


def patch_chapter(text: str) -> tuple[str, list[str]]:
    changes: list[str] = []

    if "/* cf-back-index */" not in text:
        idx = text.find("</style>")
        if idx == -1:
            raise ValueError("Missing </style>")
        text = text[:idx] + BACK_LINK_CSS + text[idx:]
        changes.append("css")

    if 'data-cf-back="index"' not in text:
        m = re.search(r'(<div class="topbar-inner">\s*\n)(\s*)', text)
        if not m:
            raise ValueError('Missing <div class="topbar-inner">')
        indent = m.group(2)
        text = text[: m.end()] + f"{BACK_LINK_HTML}\n{indent}" + text[m.end() :]
        changes.append("back-link")

    return text, changes


def main() -> None:
    assert len(CHAPTER_FILES) == 7, f"Expected 7 chapter HTMLs, found {len(CHAPTER_FILES)}"
    for p in CHAPTER_FILES:
        raw = p.read_bytes()
        eol = "\r\n" if b"\r\n" in raw else "\n"
        orig = raw.decode("utf-8").replace("\r\n", "\n")
        updated, changes = patch_chapter(orig)
        if changes:
            out_bytes = updated.replace("\n", eol).encode("utf-8")
            p.write_bytes(out_bytes)
            print(f"[patched] {p.name}: {', '.join(changes)} ({len(raw)} -> {len(out_bytes)} bytes)")
        else:
            print(f"[noop]    {p.name}: already has back link")


if __name__ == "__main__":
    main()
