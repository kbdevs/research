# Can Patient Reviews Predict New Uses for Existing Drugs?

**Authors:** Karsten Palmer (`me@karstenpalmer.com`), Nickita Khylkouski (`nickitakhy@gmail.com`) · **Sequoia High School** · December 2026

## Publication Files

- **[Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.pdf](Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.pdf)** — Authentic LaTeX Research Report PDF compiled via `tectonic` (`XCharter` serif, `booktabs` tables, lossless vector PDF figures; 8 sections, 2 technical appendices including complete 30-case regulatory ledger, 6 tables, 6 multi-panel vector diagrams)
- **[Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.tex](Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.tex)** · **[manuscript.md](manuscript.md)** · **[paper.json](paper.json)**

## Key Empirical Results (Remediated December 2026 Edition — `v2_flagship/v2_canonical_results.json`)

- **Unified Two-Stage Deduplication (`501,411` raw → `401,272` unique bodies → `397,223` clean reviews):** Reconciled exactly with companion study `v3_01_canonical_corpus_and_scoring.py` (Stage 1 same-drug header-stripped `prefix120`: `−98,803`; Stage 2 global cross-drug `>=120`-char body: `−1,336`; earliest-date preservation so future mirrors never displace historical records), plus targeted removal of `4,048` Drugs.com HTML pagination/glued-review artifacts (zero genuine `'taken for'` reviews lost) and `1` impossible 2015 pre-launch tirzepatide anomaly (Drugs.com `308,220` [2007–2026], WebMD `68,715` [2007–2024], Erowid `20,288` [2000–2014]).
- **30-Expansion Perceptibility Boundary & Full-Control Walk-Forward Audit (`245` pre-FDA pairs across `76` unique active moieties):** Evaluated strictly on non-target-condition pre-approval reviews using **DuMouchel (1999) Gamma-Poisson EB-PRR** with persistence checks across BOTH positives and all `215` controls:
  - **Channel A Organic Non-Target Persistent (`z >= 2.5` and identical at strict sequential `z >= 3.5`):** `4/21` perceptible expansions (`3/4` pre-Phase-3: Topamax, Victoza, Ozempic; plus Mounjaro) vs. `7/131` perceptible controls (FAR `5.3%`, PPV `36.4%`, Fisher `p = 0.0470`).
  - **Combined Channel A-or-B Persistent (`z >= 2.5`):** `8/21` perceptible (`5/8` pre-Phase-3) vs. `13/131` controls (FAR `9.9%`, PPV `38.1%`, Fisher `p = 0.0023`) versus **`0/9` organ/CV/renal endpoints** (`0/84` organ controls; zero-training AUC `0.509`).
  - **Schuemie et al. (2014) Empirical Null Calibration:** Control empirical null `μ = −0.164, σ = 0.663` identifies `6/21` perceptible positives at calibrated one-sided `p < 0.05` vs. `0/9` organ endpoints.
- **Balanced Event-Study Discontinuity (`t = −12Q` to `+8Q`, separate `0Q` anchors):** Non-target benefit narratives are already `+9.2 pp` above matched controls prior to Phase-3 readouts (balanced `n = 13`, paired DiD `−1.93 pp`), whereas structured target-indication condition tags surge nearly sevenfold only after FDA approval (`+2.7 pp → +18.6 pp`, balanced `n = 14`, paired DiD `+10.78 pp, p = 0.010`).
- **Polarity Trap & Non-Target Cross-Platform Replication:** Polarity lexicons reject weight-gain traps cleanly (olanzapine `43.1%` naive vs. `0.9%` benefit / `31.2%` adverse; pioglitazone `37.9%` vs. `2.4%`; mirtazapine `36.8%` vs. `2.4%`). Strictly non-target DuMouchel EB-PRRs replicate independently across Drugs.com and WebMD (`n = 23` pairs: **Spearman ρ = 0.660, p = 0.0006; Pearson r = 0.750, p < 0.0001**; perceptible-only `n = 15`: **ρ = 0.754, p = 0.0012; r = 0.724**).
- **Active-Moiety-Isolated ML Benchmark (Zero Post-Cutoff Features; Unified Unweighted Model):** Five-fold CV grouped strictly by active moiety reaches `M1` ROC-AUC **`0.796` (`[0.66, 0.91]`, Brier Skill `+18.3%`, DeLong vs. `M0` `Δ = +0.049, p = 0.079`)**, LOCO **`0.794`**, and strict chronological 2016–2023 transfer `0.730` (`M1`) → **`0.775` (`M3` + strictly pre-cutoff TF-IDF+SVD)** → **`0.796` (`M4` ensemble)**, while silent organ endpoints yield negative Brier Skill (`−9%` to `−20%`).
- **Targeted Audit of All 14 Pre-Specified Off-Label Hypotheses:** Strictly primary-indication screening highlights oral minoxidil (`HTN` only `n=31`, `51.6%`, `8.90×`), zonisamide (`5.62×`, `0%` tags), venlafaxine VMS (`4.66×`), propranolol CV/migraine→anxiety (`2.94×`; `9.64/10` performance anxiety), gabapentin VMS (`2.73×`), and dulaglutide (`2.59×`, `0%` tags), while honestly showing all 8 null/tag-only boundaries (including spironolactone primary-only `k = 0` once `518` acne and `72` hirsutism reviews are removed).

## Reproduction

```bash
uv run --with numpy --with pandas --with scipy --with scikit-learn python3 papers/drug-repurposing/v2_flagship/run_v2_flagship_analysis.py
uv run python3 papers/drug-repurposing/scripts/build_paper.py
```
