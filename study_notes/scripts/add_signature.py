#!/usr/bin/env python3
"""
Idempotent publication-style Beria signature injector for C.F. Note HTML bundle.
- Backs up all 8 HTML files to study_notes/_backup_before_sig/ (once, never overwriting existing backups).
- Strictly touches only <head> (1 meta tag), <style> (appends /* cf-sig-beria */ CSS),
  and footer / gallery corner markup (data-cf-sig="beria").
- NEVER modifies <script>, embedded JSON, Base64 images, SVGs, or formulas.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # study_notes/
BACKUP_DIR = ROOT / "_backup_before_sig"

TARGET_NAMES = ["index.html"] + sorted(p.name for p in ROOT.glob("*_交互版.html"))

META_TAG = '<meta name="author" content="Beria">'

BASE_SIG_CSS = """/* cf-sig-beria */
.cf-sig {
  font-family: Georgia, "Times New Roman", serif;
  font-style: italic;
  font-weight: 400;
  letter-spacing: 0.04em;
  color: var(--muted-soft, #8e8b82);
  pointer-events: none;
  user-select: none;
  white-space: nowrap;
}"""

INDEX_SIG_CSS = (
    "\n"
    + BASE_SIG_CSS
    + """
.cf-sig-gallery {
  position: fixed;
  right: 22px;
  bottom: 20px;
  z-index: 14;
  font-size: 13px;
  opacity: 0.72;
  line-height: 1;
}
html.view-list .cf-sig-gallery { display: none; }
@media (max-width: 819px) {
  .cf-sig-gallery { display: none; }
}
.list-footer.cf-sig-footer {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 20px;
  flex-wrap: wrap;
}
.list-footer.cf-sig-footer .cf-footer-copy {
  flex: 1 1 320px;
  min-width: 0;
}
.cf-sig-list {
  font-size: 13px;
  opacity: 0.85;
  margin-left: auto;
  line-height: 1.8;
}
@media print {
  .cf-sig-gallery { display: none !important; }
  .list-footer.cf-sig-footer {
    display: flex !important;
    justify-content: space-between;
    align-items: flex-end;
    gap: 20px;
  }
  .cf-sig-list { opacity: 1 !important; color: #666666 !important; }
}
"""
)

CHAPTER_SIG_CSS = (
    "\n"
    + BASE_SIG_CSS
    + """
footer.cf-sig-footer {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 20px;
  flex-wrap: wrap;
}
footer.cf-sig-footer .cf-footer-copy {
  flex: 1 1 380px;
  min-width: 0;
}
.cf-sig-colophon {
  font-size: 13.5px;
  opacity: 0.85;
  margin-left: auto;
  line-height: 1.85;
}
@media print {
  footer.cf-sig-footer {
    display: flex !important;
    justify-content: space-between;
    align-items: flex-end;
    gap: 20px;
  }
  .cf-sig-colophon {
    display: inline !important;
    opacity: 1 !important;
    color: #666666 !important;
  }
}
"""
)


def ensure_backup() -> None:
    BACKUP_DIR.mkdir(exist_ok=True)
    for name in TARGET_NAMES:
        src = ROOT / name
        dst = BACKUP_DIR / name
        if not dst.exists():
            shutil.copy2(src, dst)
            print(f"[backup] {name} -> _backup_before_sig/{name}")
        else:
            print(f"[backup] exists, kept untouched: _backup_before_sig/{name}")


def insert_meta(text: str) -> tuple[str, bool]:
    if re.search(r'<meta[^>]*name=["\']author["\'][^>]*>', text, re.I):
        return text, False
    idx = text.find("</head>")
    if idx == -1:
        raise ValueError("Missing </head>")
    return text[:idx] + f"{META_TAG}\n" + text[idx:], True


def insert_css(text: str, css_block: str) -> tuple[str, bool]:
    if "/* cf-sig-beria */" in text:
        return text, False
    idx = text.find("</style>")
    if idx == -1:
        raise ValueError("Missing </style>")
    return text[:idx] + css_block + text[idx:], True


def patch_index(text: str) -> tuple[str, list[str]]:
    changes: list[str] = []

    text, c = insert_meta(text)
    if c:
        changes.append("meta")

    text, c = insert_css(text, INDEX_SIG_CSS)
    if c:
        changes.append("css")

    # Gallery fixed bottom-right signature (inside #galleryView, right before </main>)
    if 'class="cf-sig cf-sig-gallery"' not in text:
        gallery_sig = (
            '  <div class="cf-sig cf-sig-gallery" data-cf-sig="beria" '
            'aria-hidden="true">— Beria</div>\n'
        )
        m_main = re.search(r"</main>", text)
        if not m_main:
            raise ValueError("Missing </main> in index.html")
        text = text[: m_main.start()] + gallery_sig + text[m_main.start() :]
        changes.append("gallery-sig")

    # List footer flex colophon
    if 'class="cf-sig cf-sig-list"' not in text:
        pat = re.compile(r'<footer class="list-footer">(.*?)</footer>', re.S)
        m = pat.search(text)
        if not m:
            raise ValueError('Missing <footer class="list-footer"> in index.html')
        inner = m.group(1)
        replacement = (
            '<footer class="list-footer cf-sig-footer">\n'
            f'    <div class="cf-footer-copy">{inner.strip()}</div>\n'
            '    <span class="cf-sig cf-sig-list" data-cf-sig="beria">— Beria</span>\n'
            "  </footer>"
        )
        text = text[: m.start()] + replacement + text[m.end() :]
        changes.append("list-footer-sig")

    return text, changes


def patch_chapter(text: str) -> tuple[str, list[str]]:
    changes: list[str] = []

    text, c = insert_meta(text)
    if c:
        changes.append("meta")

    text, c = insert_css(text, CHAPTER_SIG_CSS)
    if c:
        changes.append("css")

    # Only add footer colophon (all 7 chapter topbars already carry 10–11 items)
    if 'data-cf-sig="beria"' not in text:
        # Match the last <footer>...</footer> element only (outside <script>)
        script_pos = text.find("<script")
        search_area = text[:script_pos] if script_pos != -1 else text
        matches = list(re.finditer(r"<footer>(.*?)</footer>", search_area, re.S))
        if not matches:
            raise ValueError("Missing <footer> element before <script>")
        m = matches[-1]
        inner = m.group(1).strip()
        replacement = (
            '<footer class="cf-sig-footer">\n'
            f'    <div class="cf-footer-copy">{inner}</div>\n'
            '    <span class="cf-sig cf-sig-colophon" data-cf-sig="beria">— Beria</span>\n'
            "  </footer>"
        )
        text = text[: m.start()] + replacement + text[m.end() :]
        changes.append("footer-sig")

    return text, changes


def main() -> None:
    assert len(TARGET_NAMES) == 8, f"Expected 8 HTML files, found {len(TARGET_NAMES)}: {TARGET_NAMES}"
    ensure_backup()

    for name in TARGET_NAMES:
        p = ROOT / name
        raw = p.read_bytes()
        eol = "\r\n" if b"\r\n" in raw else "\n"
        orig = raw.decode("utf-8").replace("\r\n", "\n")
        if name == "index.html":
            updated, changes = patch_index(orig)
        else:
            updated, changes = patch_chapter(orig)
        if changes:
            out_bytes = updated.replace("\n", eol).encode("utf-8")
            p.write_bytes(out_bytes)
            print(f"[patched] {name}: {', '.join(changes)} ({len(raw)} -> {len(out_bytes)} bytes, eol={repr(eol)})")
        else:
            print(f"[noop]    {name}: already signed")


if __name__ == "__main__":
    main()
