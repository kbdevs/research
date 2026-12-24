#!/usr/bin/env python3
"""
Headless Google Chrome lossless Vector PDF + 3x Retina PNG exporter for modern
D3 v7 / HTML / SVG research figures.

Usage:
  uv run --with playwright python viz/export.py manifest.json
where manifest.json is a list of {"html": "/abs/in.html", "out_stem": "/abs/out/fig"}
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def export_manifest(items: list[dict]) -> None:
    if not items:
        return
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=os.environ.get("PAPER_BROWSER_CHANNEL", "chrome"))
        context = browser.new_context(
            viewport={"width": 1400, "height": 1400},
            device_scale_factor=3,
        )
        page = context.new_page()
        for item in items:
            html_path = Path(item["html"]).resolve()
            out_stem = Path(item["out_stem"]).resolve()
            out_stem.parent.mkdir(parents=True, exist_ok=True)

            page.goto(html_path.as_uri(), wait_until="load")
            page.evaluate("() => document.fonts.ready")

            box = page.locator("#fig-root").bounding_box()
            if not box:
                raise RuntimeError(f"Missing #fig-root in {html_path}")
            # Tight exact bounding box (+2px safety pad so 1px outer border never clips)
            w_px = int(round(box["width"])) + 2
            h_px = int(round(box["height"])) + 2

            # 1. Crisp 3x Retina PNG
            page.set_viewport_size({"width": max(w_px + 20, 1200), "height": max(h_px + 20, 900)})
            page.locator("#fig-root").screenshot(path=str(out_stem) + ".png")

            # 2. Lossless Infinite-Resolution Vector PDF (exact bounding box, zero white margins)
            page.add_style_tag(
                content=f"""
                @page {{ size: {w_px}px {h_px}px; margin: 0; }}
                html, body {{ width: {w_px}px; height: {h_px}px; overflow: hidden; margin: 0; padding: 1px; background: #fff; }}
                """
            )
            page.pdf(
                path=str(out_stem) + ".pdf",
                width=f"{w_px}px",
                height=f"{h_px}px",
                margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
                print_background=True,
                prefer_css_page_size=True,
            )
            print(f"Exported vector PDF + 3x PNG -> {out_stem.name} ({w_px}x{h_px}px)")
        browser.close()


if __name__ == "__main__":
    manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    export_manifest(manifest)
