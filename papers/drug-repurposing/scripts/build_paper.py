#!/usr/bin/env python3
"""
Build the single publication-grade LaTeX Research Report PDF
(`Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.pdf`) plus modern
D3 v7 vector figures and reproducible sources (`.tex`, `manuscript.md`,
`paper.json`) for Paper #3 (`drug-repurposing`).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path.insert(0, str(ROOT / "v2_flagship"))
sys.path.insert(0, str(REPO / "scripts"))

from manuscript import manuscript  # noqa: E402
from render_research_report import compile_paper_pdf, render_clean_markdown  # noqa: E402


def main() -> None:
    if os.environ.get("SKIP_FIGURES", "0") != "1":
        subprocess.run(["bun", str(REPO / "viz/figures_drug.mjs")], cwd=str(REPO), check=True)
        subprocess.run(
            ["uv", "run", "--with", "playwright", "python", str(REPO / "viz/export.py"), str(REPO / "viz/.tmp/drug/manifest.json")],
            cwd=str(REPO),
            check=True,
        )
    p = manuscript()
    (ROOT / "paper.json").write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "manuscript.md").write_text(render_clean_markdown(p), encoding="utf-8")
    pdf = compile_paper_pdf(ROOT, report_series="Applied Pharmacoepidemiology · Research Preprint")
    print(f"Built authentic LaTeX research report PDF -> {pdf}")


if __name__ == "__main__":
    main()
