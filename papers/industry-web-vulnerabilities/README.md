[← All Papers](../../README.md)

# Paper #2: Comparing Industries in Automated Web Security Assessments

**Nickita Khylkouski** (`nickitakhy@gmail.com`), **Karsten Palmer** (`me@karstenpalmer.com`) · **Peak Security** · December 2026 · Under review at Computers & Security

[Full PDF (14 pp.)](Khylkouski-Palmer-2026-Industry-Web-Security-Assessments.pdf) · [1-Page Abstract](Khylkouski-Palmer-2026-Industry-Web-Security-Assessments-1Page-Abstract.pdf) · [LaTeX Source](Khylkouski-Palmer-2026-Industry-Web-Security-Assessments.tex) · [Results JSON](v4_definitive/v4_canonical_results.json) · [Codebooks](codebooks/) · [Zenodo DOI `10.5281/zenodo.25583092`](https://doi.org/10.5281/zenodo.25583092)

![Paper 2 Figure 1: Reported High or Critical Yield Across Ten Industries](figures/industry-by-cohort.png)

---

## Headline Empirical Findings (V4, Remediated Edition)

| Dimension | Verified Result |
| :--- | :--- |
| **Cross-Sector Yield & Vulnerability Classes** (`5,660` completions) | Across `4,488` two-hour Lead runs, High/Critical yield was **`+21.5 pp`** higher in Real Estate & Hospitality (`57.7%`) than Finance & Insurance (`36.2%`); across `1,172` 3.5-hour Enterprise runs, the contrast was **`+14.7 pp`** (`42.4%` vs `27.7%`), with weak 10-vertical rank correlation (`rho = 0.35`, `p = 0.33`). Across `3,374` positive runs, vulnerability classes varied minimally (`Cramer's V = 0.060`), led by Broken Access Control/IDOR (`36.5%`) and Secret/Data Exposure (`27.2%`). |
| **Outcome-Blind Standardization vs Post-Outcome Collider** | Direct standardization on outcome-blind `web_archetype x achieved_access` retained **`+18.2 pp`** (`95% CI [9.4, 24.8]`; `n >= 5` cells: `+16.9 pp`). Conditioning on report-derived `assessed_surface x achieved_access` (`+12.5 pp`, `n = 840`) is documented as a post-outcome collider contrast (`63.2 pp` granularity gap, `60%` transcript concordance across `24/40` audited packets). |
| **Model-Adjudicated Archive Audit** (`240` stratified packets) | Post-stratifying blinded multi-LLM review onto `N = 4,488` lead runs reduced High/Critical yield from `44.0%` to **`35.5%`** (exact stratum-FPC Taylor-linearized `95% CI [32.2%, 38.8%]`), with independent LLM reviewers differing by `7.1 pp` (`42.2%` vs `35.1%`, `95% CI [4.0, 10.1]`; claim-verdict `kappa = 0.210`). Independent human security-engineer validation is not yet performed (a sealed `40`-packet calibration kit is prepared). |
| **Intra-Sector Micro-Niches** (`384`-d embeddings) | `BAAI/bge-small-en-v1.5` embeddings isolate `3` HTML/JS/CSS crawl-artifact clusters (`n = 457`, `8.1%`) from `27` clean semantic niches (`n = 5,203`, `V = 0.190`), revealing `35.6 pp` spreads inside Real Estate (Public REITs `29.5%` vs PropTech SaaS `65.1%`) and `37.9 pp` inside Finance (Venture Capital `15.0%` vs Insurance/Claims `48.7%`). |

---

## Figures

<details>
<summary>Show remaining 3 vector figures</summary>

**Figure 4: 384-D Business Embedding Landscape and 27 Semantic Micro-Niches**
![Figure 4: Business Description Map](figures/business-description-map.png)

**Figure 2: Outcome-Blind Standardization vs Post-Outcome Collider Gap**
![Figure 2: Paired Sector Gap](figures/paired-sector-gap.png)

**Figure 3: Blinded Multi-LLM Archive Audit and Reviewer Sensitivity**
![Figure 3: Reviewer Comparison](figures/reviewer-comparison.png)

</details>

---

## Sources & Reproduction

- [v4_canonical_results.json](v4_definitive/v4_canonical_results.json) · [paired_sector_results.json](v4_definitive/paired_sector_results.json) · [reviewer_sensitivity.json](v4_definitive/reviewer_sensitivity.json) · [embedding_landscape_results.json](v2_extensions/embedding_landscape_results.json) · [peak_calibration_results.json](v3_extensions/peak_calibration_results.json)
- [study_results_final.json](data/study_results_final.json) · [synthetic_schema_sample.csv](data/synthetic_schema_sample.csv) · [codebooks/](codebooks/)
- [run_v4_corrective_audit.py](v4_definitive/run_v4_corrective_audit.py) · [paired_sector_audit.py](v4_definitive/paired_sector_audit.py) · [reviewer_sensitivity.py](v4_definitive/reviewer_sensitivity.py) · [figures_industry.mjs](../../viz/figures_industry.mjs)

```bash
# Regenerate all 4 D3 v7 vector figures from frozen canonical JSON
bun viz/figures_industry.mjs
uv run --with playwright python3 viz/export.py viz/.tmp/industry/manifest.json

# Compile LaTeX manuscript
uv run python3 papers/industry-web-vulnerabilities/scripts/build_paper.py
```

Re-running packet-level survey scripts (`paired_sector_audit.py`, `reviewer_sensitivity.py`, `run_v4_corrective_audit.py`) requires authorized access to the restricted assessment archive.

## Citation

```bibtex
@misc{khylkouski2026industry,
  title        = {Comparing Industries in Automated Web Security Assessments: Measurement, Standardization, and Blinded Archive Audit},
  author       = {Khylkouski, Nickita and Palmer, Karsten},
  year         = {2026},
  month        = dec,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25583092},
  url          = {https://doi.org/10.5281/zenodo.25583092}
}
```
