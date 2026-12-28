[← All Papers](../../README.md)

# Paper #3: Can Patient Reviews Predict New Uses for Existing Drugs?

**Karsten Palmer** (`me@karstenpalmer.com`), **Nickita Khylkouski** (`nickitakhy@gmail.com`) · **Sequoia High School** · December 2026 · Under review at JAMIA · Submitted to arXiv (`q-bio.QM`)

[Full PDF (19 pp.)](Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.pdf) · [1-Page Abstract](Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing-1Page-Abstract.pdf) · [LaTeX Source](Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.tex) · [Results JSON](v2_flagship/v2_canonical_results.json) · [Codebook](codebooks/codebook-signals-and-cutoffs.md) · [Zenodo DOI `10.5281/zenodo.25583094`](https://doi.org/10.5281/zenodo.25583094)

![Paper 3 Figure 2: Patient-Perceptible vs Organ Endpoints and Pre-FDA Lead Times](figures/fig_v2_2_perceptibility_and_leadtime.png)

---

## Headline Empirical Findings (V2, `v2_flagship/v2_canonical_results.json`)

| Dimension | Verified Result |
| :--- | :--- |
| **Unified Two-Stage Deduplication** | Audits `501,411` raw reviews across Drugs.com (`308,220`), WebMD (`68,715`), and Erowid (`20,288`) from 2000-2026. Removes `98,803` same-drug `prefix120` duplicates, `1,336` cross-drug body duplicates (preserving earliest dates), `4,048` Drugs.com HTML pagination/glued-review artifacts, and `1` impossible 2015 pre-launch tirzepatide record to build `397,223` clean reviews. |
| **30-Expansion Perceptibility Boundary** (`245` pre-FDA pairs, `76` moieties) | Evaluated strictly on non-target-condition pre-approval reviews via DuMouchel (1999) Gamma-Poisson EB-PRR with persistence checks across positives and all `215` matched controls: Channel A organic narratives alert on **`4/21`** perceptible expansions (`3/4` pre-Phase-3; FAR `5.3%`, PPV `36.4%`, Fisher `p = 0.0470`), and combined Channel A-or-B reaches **`8/21`** (`5/8` pre-Phase-3; FAR `9.9%`, PPV `38.1%`, `p = 0.0023`) vs **`0/9`** silent organ/CV/renal endpoints (`AUC 0.509`). Schuemie (2014) empirical null (`mu = -0.164, sigma = 0.663`) confirms `6/21` vs `0/9`. |
| **Event-Study Discontinuity** (`-12Q` to `+8Q`) | Non-target benefit narratives already sit `+9.2 pp` above controls before Phase-3 readouts (balanced `n = 13`, paired DiD `-1.93 pp`), whereas structured target-indication tags surge nearly sevenfold only after FDA approval (`+2.7 pp -> +18.6 pp`, balanced `n = 14`, paired DiD `+10.78 pp`, `p = 0.010`). |
| **Polarity Traps & Cross-Platform Replication** | Polarity lexicons reject weight-gain traps cleanly (olanzapine `43.1%` naive vs `0.9%` benefit / `31.2%` adverse; pioglitazone `37.9%` vs `2.4%`; mirtazapine `36.8%` vs `2.4%`). Strictly non-target EB-PRRs replicate across Drugs.com and WebMD (`n = 23`: Spearman `rho = 0.660`, `p = 0.0006`; Pearson `r = 0.750`, `p < 0.0001`; perceptible `n = 15`: `rho = 0.754`, `r = 0.724`). |
| **Active-Moiety-Isolated ML** | Five-fold CV grouped strictly by active moiety reaches `M1` ROC-AUC **`0.796`** (`[0.66, 0.91]`, Brier skill `+18.3%`), LOCO `0.794`, and chronological 2016-2023 transfer `0.730` (`M1`) -> `0.775` (`M3`) -> **`0.796`** (`M4` ensemble), while silent organ endpoints yield negative Brier skill (`-9%` to `-20%`). |
| **14 Off-Label Hypotheses** | Strictly primary-indication screening highlights oral minoxidil (`HTN` only `n = 31`, `51.6%`, `8.90x`), zonisamide (`5.62x`), venlafaxine VMS (`4.66x`), propranolol CV/migraine to anxiety (`2.94x`), gabapentin VMS (`2.73x`), and dulaglutide (`2.59x`), while documenting all 8 null/tag-only boundaries (including spironolactone primary-only `k = 0`). |

---

## Figures

<details>
<summary>Show remaining 5 vector figures</summary>

**Figure 1: Unified Deduplication Flow and Platform Timeline**
![Figure 1: Corpus Flow and Timeline](figures/fig_v2_1_corpus_flow_and_timeline.png)

**Figure 3: Balanced Event Study (-12Q to +8Q) and Post-Approval Spillover**
![Figure 3: Event Study and Spillover](figures/fig_v2_3_event_study_and_spillover.png)

**Figure 4: Polarity Trap Filtering and Drugs.com vs WebMD Replication**
![Figure 4: Polarity Trap and Replication](figures/fig_v2_4_polarity_trap_and_replication.png)

**Figure 5: Active-Moiety-Isolated ML Benchmark and Capture**
![Figure 5: Nested Prediction and Capture](figures/fig_v2_5_nested_prediction_and_capture.png)

**Figure 6: 14 Off-Label Hypotheses and Semantic Map**
![Figure 6: Off-Label Frontier and Semantic Map](figures/fig_v2_6_offlabel_frontier_and_semantic_map.png)

</details>

---

## Reproduction

```bash
# Re-run full analysis (requires local review corpus fetched via scripts/download_drug_data.py)
uv run --with numpy --with pandas --with scipy --with scikit-learn \
  python3 papers/drug-repurposing/v2_flagship/run_v2_flagship_analysis.py

# Regenerate all 6 D3 v7 vector figures from frozen canonical JSON
bun viz/figures_drug.mjs && uv run --with playwright python3 viz/export.py viz/.tmp/drug/manifest.json

# Compile LaTeX manuscript
uv run python3 papers/drug-repurposing/scripts/build_paper.py
```

## Citation

```bibtex
@misc{palmer2026drugrepurposing,
  title        = {Can Patient Reviews Predict New Uses for Existing Drugs? A Temporal Benchmark Across 397,223 Deduplicated Multi-Platform Medication Reviews},
  author       = {Palmer, Karsten and Khylkouski, Nickita},
  year         = {2026},
  month        = dec,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25583094},
  url          = {https://doi.org/10.5281/zenodo.25583094}
}
```
