# Comparing Industries in Automated Web Security Assessments

**Authors:** Nickita Khylkouski (`nickitakhy@gmail.com`), Karsten Palmer (`me@karstenpalmer.com`) · **Peak Security** · December 2026

A retrospective measurement study of Peak Security's November 2026 AI-assisted web assessments (`5,660` completions across `4,488` two-hour lead and `1,172` 3.5-hour enterprise runs). We examine ten economic verticals, separate outcome-blind surface standardization from post-outcome collider conditioning, audit `240` stratified lead evidence packets via blinded multi-LLM review, and map intra-sector micro-niches in `384`-dimensional business-description embedding space.

[Research Report (PDF)](Khylkouski-Palmer-2026-Industry-Web-Security-Assessments.pdf) · [LaTeX Source](Khylkouski-Palmer-2026-Industry-Web-Security-Assessments.tex) · [Manuscript (Markdown)](manuscript.md) · [Paper JSON](paper.json)

## Headline Findings (Remediated December 2026 Edition)

- **Raw Cross-Sector Yield & Vulnerability Classes:** In the two-hour Lead cohort, High or Critical report yield was `+21.5 pp` higher in Real Estate & Hospitality (`57.7%`) than in Finance & Insurance (`36.2%`); the separate 3.5-hour Enterprise cohort showed `+14.7 pp` (`42.4%` vs. `27.7%`), though overall ten-vertical rank correlation was weak (`ρ = 0.35, p = 0.33`). Across `3,374` classified positive runs, vulnerability classes varied minimally across sectors (`Cramér's V = 0.060`), led everywhere by Broken Access Control/IDOR (`36.5%`) and Secret/Data Exposure (`27.2%`).
- **Outcome-Blind Standardization vs. Post-Outcome Collider:** Direct standardization on outcome-blind `web_archetype × achieved_access` retained **`+18.2 pp` (`95% CI [9.4, 24.8]`; `n >= 5` cells: `+16.9 pp`)**. Conditioning on report-derived `assessed_surface × achieved_access` (`+12.5 pp`, `n = 840`) is explicitly documented as a post-outcome collider contrast subject to `63.2 pp` report-granularity separation and `60%` transcript concordance (`24/40` packets). Inside the 40 audited overlap packets, ratio (`+19.5 pp [-3.2, +42.3]`) and difference (`+22.1 pp [9.9, 34.3]`) estimators remain wide and conditional.
- **Model-Adjudicated Archive Audit & Reviewer Sensitivity:** Post-stratifying the `240`-packet blinded multi-LLM audit onto `N = 4,488` lead completions reduced High/Critical yield from `44.0%` to **`35.5%` (exact stratum-FPC Taylor-linearized 95% CI `32.2%` to `38.8%`)**, with independent LLM reviewers differing by `7.1 pp` (`42.2%` vs. `35.1%`, `95% CI [4.0, 10.1]`; claim-verdict `κ = 0.210`). All `12` Phase 1 and Phase 3 inter-rater metrics and `282`-claim severity transitions are reported in full. Independent human security-engineer calibration has not yet been performed (a sealed `40`-packet blinded calibration kit is prepared).
- **Intra-Sector Micro-Niches & Crawl Hygiene:** `BAAI/bge-small-en-v1.5` embeddings isolate `3` HTML/JS/CSS crawl-artifact clusters (`n = 457`, `8.1%`) from `27` clean semantic niches (`n = 5,203`, `V = 0.190`), exposing `35.6 pp` spreads inside Real Estate (Public REITs `29.5%` vs. PropTech SaaS `65.1%`) and `37.9 pp` inside Finance (Venture Capital `15.0%` vs. Insurance/Claims `48.7%`). Figure 4 masks all sparse grid cells at `n_eff >= 60`.

## Sources and Reproduction

- [Corrected population counts, survey estimates, prediction benchmarks and Gelbach accounting](v4_definitive/v4_canonical_results.json)
- [Paired sector estimates](v4_definitive/paired_sector_results.json) · [Survey calculation](v4_definitive/paired_sector_audit.py)
- [Reviewer estimates and Taylor-linearized intervals](v4_definitive/reviewer_sensitivity.json) · [Calculation](v4_definitive/reviewer_sensitivity.py) · [Corrective audit pipeline (Rao-Wu-Yue stratum FPC)](v4_definitive/run_v4_corrective_audit.py)
- [Semantic map data and micro-niches](v2_extensions/embedding_landscape_results.json) · [Production rating calibration](v3_extensions/peak_calibration_results.json)
- [Underlying aggregate tables](data/study_results_final.json) · [Annotation codebooks](codebooks/)
- [Editable manuscript assembler](v4_definitive/manuscript.py) · [D3 v7 vector figures](../../viz/figures_industry.mjs) · [Paper compiler](scripts/build_paper.py)

From the repository root, run:

```bash
bun viz/figures_industry.mjs
uv run --with playwright python3 viz/export.py viz/.tmp/industry/manifest.json
uv run python3 papers/industry-web-vulnerabilities/scripts/build_paper.py
```

(Requires `bun`, `uv`, Playwright Chromium, and `tectonic`.) Re-running packet-level survey scripts (`paired_sector_audit.py`, `reviewer_sensitivity.py`, `run_v4_corrective_audit.py`) requires authorized access to the restricted assessment archive.
