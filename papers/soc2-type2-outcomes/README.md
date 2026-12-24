# Paper #1: Public Trust-Center SOC 2 Type II Claims, Web Vulnerabilities, and Disclosure Intake

**Canonical Manuscript:** [Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security.pdf](Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security.pdf) (compiled via `tectonic` from [Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security.tex](Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security.tex), [paper.json](paper.json), and [manuscript.md](manuscript.md))  
**Canonical Data Aggregate:** [v2_flagship/v2_canonical_results.json](v2_flagship/v2_canonical_results.json) (V3 Adversarial-Audited Schema; `data/soc2_study_results.json` is an archived V1 historical snapshot)  
**Authors:** Karsten Palmer (`me@karstenpalmer.com`) & Nickita Khylkouski (`nickitakhy@gmail.com`), Peak Security

## Headline Findings (V3 Sanitized & Adversarial-Audited)

- **Population & Sanitization:** Links `25,485` Peak assessment reports (`24,201` automated runs across Jun–Dec 2026; `10,977` in Oct–Nov 2026) and `5,673` external disclosure family rows (`3,237` unique contacted apex domains, `551` within-thread email latency records, `157` bounty awards across `138` firms) to a December 3, 2026 outcome-blind passive audit of `4,435` unique apex domains. Explicitly sanitizes `522` wildcard-DNS domains (reclassifying `324` union / `209` pooled false-positive trust portals back to `No public SOC 2`) and excludes `35` OneTrust GDPR cookie-banner matches.
- **Findings Axis:** Trust-center SOC 2 Type II shows a modest November contrast (`36.5%` vs `46.2%`, `−9.7 pp`, nominal Fisher `p = 0.029`, BH `q = 0.087`) that does not replicate in October (`+4.8 pp`, `n = 33`, `p = 0.59`) and attenuates to `−5.5 pp` pooled (`N = 2,698`, `p = 0.16`) and `−0.63 pp` (`p = 0.90`) in wave-adjusted Gelbach / LPM M4 once non-trust surface sprawl (`+2.02 pp` suppressor), HTTP/DNS hygiene (`−2.35 pp`), disclosure readiness (`−1.82 pp`), and named platform/cert stack (`−3.90 pp`) are controlled.
- **Disclosure Intake Axis:** Superpopulation Taylor-linearized IPW engagement rises from `25.9%` (`No SOC 2`) to `43.1%` (`Trust-center Type II`, `+17.2 pp`, `p = 0.0001`, BH `q = 0.0002`), persisting at `+16.4 pp` (`p = 0.0003`) after controlling for contact-month right-censoring, anonymous operator fixed effects, and vulnerability severity (`E2`), before attenuating to `+7.0 pp` (`p = 0.18`) under correlated maturity controls (`E3`). Case closure more than doubles (`4.8%` to `10.9%`, `p = 0.013`). Support-restricted `[0.5h, 720h]` Manski bounds across `373` non-email engaged firms preclude speed claims.
- **Strongest Consistent Signal:** An accessible `security.txt` file is the sole posture indicator strongly associated with favorable outcomes on both axes (`−15.9 pp` findings, `p = 0.0002`, BH `q = 0.0009`; `+22.6 pp` IPW engagement, `p < 0.0001`).

## Reproduction

```bash
# 1. Recompute canonical V3 aggregates (requires restricted chmod 0600 snapshots in data/raw/soc2_study/)
uv run --with numpy --with scipy --with scikit-learn python3 papers/soc2-type2-outcomes/v2_flagship/run_v2_flagship_analysis.py

# 2. Regenerate modern D3 v7 vector figures (PDF + 3x PNG) and compile real-LaTeX PDF
bun viz/figures_soc2.mjs
uv run --with playwright python viz/export.py viz/.tmp/soc2/manifest.json
python3 papers/soc2-type2-outcomes/scripts/build_paper.py
```
