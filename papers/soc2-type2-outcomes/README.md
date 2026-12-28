[← All Papers](../../README.md)

# Paper #1: Public Trust-Center SOC 2 Type II Claims, Web Vulnerabilities, and Disclosure Intake

**Karsten Palmer** (`me@karstenpalmer.com`), **Nickita Khylkouski** (`nickitakhy@gmail.com`) · **Peak Security** · December 2026 · Under review at Computers & Security

[Full PDF (17 pp.)](Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security.pdf) · [1-Page Abstract](Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security-1Page-Abstract.pdf) · [LaTeX Source](Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security.tex) · [Results JSON](v2_flagship/v2_canonical_results.json) · [Codebook](codebooks/codebook-soc2-scope-and-handling.md) · [Zenodo DOI `10.5281/zenodo.25583081`](https://doi.org/10.5281/zenodo.25583081)

![Paper 1 Figure 6: Joint Posture Quadrant, Closure Funnel, and Bounty Lorenz Curve](figures/fig_v2_6_joint_quadrant_and_bounty_funnel.png)

---

## Headline Empirical Findings (V3, Sanitized & Audited)

| Dimension | Verified Result |
| :--- | :--- |
| **Population & Sanitization** | Links `25,485` Peak Security assessment reports (`24,201` automated runs, Jun-Dec 2026) and `5,673` external disclosure records (`3,237` unique contacted apex domains, `551` email latency threads, `157` bounty awards across `138` firms) to a Dec 3, 2026 outcome-blind passive audit of `4,435` unique apex domains. Sanitizes `522` wildcard-DNS domains (`324` union / `209` pooled false-positive trust portals reclassified) and excludes `35` OneTrust cookie-banner matches. |
| **Web Vulnerability Findings Axis** | Trust-center SOC 2 Type II shows a modest November contrast (`36.5%` vs `46.2%`, `-9.7 pp`, Fisher `p = 0.029`, BH `q = 0.087`) that fails to replicate in October (`+4.8 pp`, `n = 33`, `p = 0.59`) and attenuates to `-5.5 pp` pooled (`N = 2,698`, `p = 0.16`) and **`-0.63 pp`** (`p = 0.90`) in wave-adjusted Gelbach controls (`non-trust sprawl +2.02 pp`, `platforms -3.90 pp`, `HTTP/DNS hygiene -2.35 pp`, `disclosure readiness -1.82 pp`). SOC 2 tiers alone predict findings near chance (`AUC 0.524` CV, `0.505` OOD). |
| **Disclosure Intake Axis** | Taylor-linearized IPW engagement rises from `25.9%` (`No SOC 2`) to `43.1%` (`Trust-center Type II`, **`+17.2 pp`**, `p = 0.0001`, BH `q = 0.0002`), persisting at `+16.4 pp` (`p = 0.0003`) with contact-month, operator, and severity controls (`E2`) before attenuating to `+7.0 pp` (`p = 0.18`) under full maturity controls (`E3`). Case closure more than doubles (`4.8% -> 10.9%`, `p = 0.013`). Support-restricted `[0.5h, 720h]` Manski bounds across `373` non-email engaged firms preclude speed claims. |
| **Strongest Consistent Signal** | An accessible `security.txt` file is the sole posture indicator consistently associated with stronger outcomes on both axes: **`-15.9 pp`** web findings (`p = 0.0002`, BH `q = 0.0009`) and **`+22.6 pp`** IPW disclosure engagement (`p < 0.0001`). |

---

## Figures

<details>
<summary>Show remaining 5 vector figures</summary>

**Figure 1: Study Population, Waves, and Wildcard-DNS Sanitization**
![Figure 1: Population and Timing](figures/fig_v2_1_population_and_timing.png)

**Figure 2: Public Attestation Tiers and Trust-Center Platforms**
![Figure 2: Attestation and Vendors](figures/fig_v2_2_attestation_and_vendors.png)

**Figure 3: Ascertainment Interaction and Gelbach Decomposition**
![Figure 3: Gelbach Decomposition](figures/fig_v2_3_ascertainment_interaction_gelbach.png)

**Figure 4: Disclosure Engagement Survival and Manski Bounds**
![Figure 4: Handling Survival and Manski](figures/fig_v2_4_handling_survival_and_manski.png)

**Figure 5: Nested Out-of-Distribution Prediction and Calibration**
![Figure 5: Prediction Calibration](figures/fig_v2_5_nested_prediction_calibration.png)

</details>

---

## Reproduction

```bash
# 1. Recompute canonical V3 aggregates (requires restricted snapshots in local data/raw/soc2_study/)
uv run --with numpy --with scipy --with scikit-learn \
  python3 papers/soc2-type2-outcomes/v2_flagship/run_v2_flagship_analysis.py

# 2. Regenerate all 6 D3 v7 vector figures (PDF + 3x PNG) and compile LaTeX PDF
bun viz/figures_soc2.mjs
uv run --with playwright python3 viz/export.py viz/.tmp/soc2/manifest.json
python3 papers/soc2-type2-outcomes/scripts/build_paper.py
```

## Citation

```bibtex
@misc{palmer2026soc2,
  title        = {Does a Public Trust-Center SOC 2 Type II Claim Predict Fewer Web Vulnerabilities or Stronger Disclosure Intake?},
  author       = {Palmer, Karsten and Khylkouski, Nickita},
  year         = {2026},
  month        = dec,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25583081},
  url          = {https://doi.org/10.5281/zenodo.25583081}
}
```
