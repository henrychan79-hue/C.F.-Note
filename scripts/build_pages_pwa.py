#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent GitHub Pages PWA builder for C.F. Note.
Reads the 10 formal HTML files from study_notes/ (STRICTLY READ-ONLY)
and generates a clean, self-contained docs/ directory (+ syncs C.F. Note_shareable_version/).

Outputs in docs/:
  - .nojekyll
  - manifest.json  (name/short_name: "C.F. Note", scope: "./")
  - sw.js          (cache: "cfnote-v1", quote()-encoded Chinese filenames, ignoreSearch: true)
  - icons/         (icon-192.png, icon-512.png, apple-touch-icon-180.png)
  - 10 HTML copies with relative PWA <head> tags & protocol-guarded sw.js registration
"""
from __future__ import annotations

import json
import shutil
import urllib.parse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]  # C.F. Note/
SN = ROOT / "study_notes"
DOCS = ROOT / "docs"
SHARE_DIR = ROOT / "C.F. Note_shareable_version"

CORE_HTML = ["index.html", "mistakes.html", "exam.html"]

HEAD_PWA = (
    '<meta name="theme-color" content="#F5F0E8">\n'
    '<link rel="manifest" href="./manifest.json">\n'
    '<link rel="apple-touch-icon" href="./icons/apple-touch-icon-180.png">\n'
)

SW_REGISTER_JS = (
    '<script data-cf-pwa="sw">\n'
    'if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {\n'
    '  window.addEventListener("load", function () { navigator.serviceWorker.register("./sw.js").catch(function () {}); });\n'
    '}\n'
    '</script>\n'
)


def find_serif_font(px: int):
    candidates = [
        Path(r"C:\Windows\Fonts\georgia.ttf"),
        Path(r"C:\Windows\Fonts\times.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
    ]
    for c in candidates:
        if c.exists():
            try:
                return ImageFont.truetype(str(c), px)
            except Exception:
                pass
    return ImageFont.load_default()


def generate_icon(out_path: Path, size: int, rounded: bool = True) -> None:
    S = size * 4  # 4x supersampling
    img = Image.new("RGBA", (S, S), (250, 249, 245, 255))  # #FAF9F5
    d = ImageDraw.Draw(img)

    pad = int(S * 0.12)
    rad = int(S * 0.08) if rounded else 0
    d.rounded_rectangle(
        [pad, pad, S - pad, S - pad],
        radius=rad,
        fill=(245, 240, 232, 255),     # #F5F0E8
        outline=(214, 204, 192, 255),  # #D6CCC0
        width=max(4, S // 96),
    )

    # Terracotta bookmark ribbon at top-right
    bx0, bx1 = int(S * 0.62), int(S * 0.77)
    by0, by1 = int(S * 0.12), int(S * 0.44)
    notch = int(S * 0.055)
    d.polygon(
        [(bx0, by0), (bx1, by0), (bx1, by1), ((bx0 + bx1) // 2, by1 - notch), (bx0, by1)],
        fill=(204, 120, 92, 255),  # #CC785C
    )

    # Crisp dark warm-ink "CF" serif monogram
    font = find_serif_font(int(S * 0.30))
    label = "CF"
    bbox = d.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (S - tw) // 2 - bbox[0] - int(S * 0.02)
    ty = int(S * 0.56) - th // 2 - bbox[1]
    d.text((tx, ty), label, font=font, fill=(46, 41, 37, 255))  # #2E2925

    out = img.resize((size, size), Image.Resampling.LANCZOS).convert("RGB")
    out.save(out_path, format="PNG", optimize=True)


def write_manifest(out_dir: Path) -> None:
    manifest = {
        "name": "C.F. Note",
        "short_name": "C.F. Note",
        "description": "Offline-first warm-paper study notes, mistake archive, and mock exam.",
        "start_url": "./index.html",
        "scope": "./",
        "display": "standalone",
        "background_color": "#FAF9F5",
        "theme_color": "#F5F0E8",
        "icons": [
            {"src": "./icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
            {"src": "./icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
            {"src": "./icons/apple-touch-icon-180.png", "sizes": "180x180", "type": "image/png"},
        ],
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def write_sw(out_dir: Path, html_names: list[str]) -> list[str]:
    assets = ["./"]
    for name in html_names:
        assets.append("./" + urllib.parse.quote(name, safe=""))
    assets.extend([
        "./manifest.json",
        "./icons/icon-192.png",
        "./icons/icon-512.png",
        "./icons/apple-touch-icon-180.png",
    ])
    assets_json = json.dumps(assets, ensure_ascii=False, indent=2)
    sw_code = f"""/* C.F. Note Service Worker — GitHub Pages offline cache */
const CACHE_NAME = "cfnote-v1";
const PRECACHE_ASSETS = {assets_json};

self.addEventListener("install", (event) => {{
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_ASSETS))
  );
  self.skipWaiting();
}});

self.addEventListener("activate", (event) => {{
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
}});

self.addEventListener("fetch", (event) => {{
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  event.respondWith(
    caches.match(req, {{ ignoreSearch: true }}).then((cached) => {{
      if (cached) return cached;
      return fetch(req).then((resp) => {{
        if (resp && resp.status === 200 && resp.type === "basic") {{
          const copy = resp.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
        }}
        return resp;
      }});
    }})
  );
}});
"""
    (out_dir / "sw.js").write_text(sw_code, encoding="utf-8")
    return assets


def inject_pwa_html(raw_bytes: bytes) -> bytes:
    eol = "\r\n" if b"\r\n" in raw_bytes else "\n"
    t = raw_bytes.decode("utf-8").replace("\r\n", "\n")

    if 'href="./manifest.json"' not in t:
        idx = t.find("</head>")
        if idx == -1:
            raise RuntimeError("Missing </head>")
        t = t[:idx] + HEAD_PWA + t[idx:]

    if 'data-cf-pwa="sw"' not in t:
        idx = t.rfind("</body>")
        if idx == -1:
            raise RuntimeError("Missing </body>")
        t = t[:idx] + SW_REGISTER_JS + t[idx:]

    return t.replace("\n", eol).encode("utf-8")


def sync_share_dir(html_names: list[str]) -> None:
    SHARE_DIR.mkdir(parents=True, exist_ok=True)
    # Copy all PWA assets & 10 HTMLs from docs/ into share dir
    for item in (".nojekyll", "manifest.json", "sw.js", *html_names):
        shutil.copy2(DOCS / item, SHARE_DIR / item)
    dst_icons = SHARE_DIR / "icons"
    dst_icons.mkdir(exist_ok=True)
    for png in (DOCS / "icons").glob("*.png"):
        shutil.copy2(png, dst_icons / png.name)


def main() -> None:
    chapter_names = sorted(p.name for p in SN.glob("*_交互版.html"))
    html_names = CORE_HTML + chapter_names
    assert len(html_names) == 10, f"Expected 10 formal HTML files, found {len(html_names)}: {html_names}"

    # Rebuild docs/ cleanly (remove stale files inside docs/ only)
    if DOCS.exists():
        shutil.rmtree(DOCS)
    (DOCS / "icons").mkdir(parents=True, exist_ok=True)

    # 1. Empty .nojekyll
    (DOCS / ".nojekyll").write_bytes(b"")

    # 2. Icons
    generate_icon(DOCS / "icons" / "icon-192.png", 192, rounded=True)
    generate_icon(DOCS / "icons" / "icon-512.png", 512, rounded=True)
    generate_icon(DOCS / "icons" / "apple-touch-icon-180.png", 180, rounded=False)

    # 3. Manifest & Service Worker
    write_manifest(DOCS)
    precache = write_sw(DOCS, html_names)

    # 4. Copy 10 HTMLs from study_notes/ (read-only!) & inject PWA hooks into docs/ copies ONLY
    for name in html_names:
        src = SN / name
        out_bytes = inject_pwa_html(src.read_bytes())
        (DOCS / name).write_bytes(out_bytes)

    # 5. Sync same PWA bundle to C.F. Note_shareable_version/
    sync_share_dir(html_names)

    print(f"Built docs/ successfully: {len(html_names)} HTMLs + .nojekyll + manifest.json + sw.js ({len(precache)} precached) + 3 PNG icons")
    print(f"Synced identical PWA bundle to {SHARE_DIR.name}/")


if __name__ == "__main__":
    main()
