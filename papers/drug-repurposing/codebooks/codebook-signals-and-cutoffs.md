# Codebook: Drug Repurposing Signal Extraction & Ground-Truth Benchmark

## 1. Analytic Unit and Deduplication
- **Unit of analysis:** One patient review record (`review_id`) in `data/drug/reviews-*.csv.gz` (501,411 raw rows from Drugs.com, WebMD, and Erowid).
- **Exact/near-duplicate filter:** Reviews sharing identical `(canonical_drug, lower(condition), date, text[:140])` are deduplicated, keeping the first occurrence.
- **Scraper boilerplate filter:** Reviews containing Drugs.com page-chrome leakage (e.g., `User Reviews & Ratings (Page N)` or `Taken for ...`) are flagged and excluded from primary text-signal estimators (and audited in the population ledger).
- **Pre-launch date anomaly filter:** Reviews dated earlier than a modern drug's initial commercial U.S. launch year (e.g., a 2015 row attributed to tirzepatide, launched May 2022) are excluded and reported in the data-quality ledger.
- **Condition normalization:** Truncated scraper labels (e.g., `mance Anxiety` → `Performance Anxiety`) are normalized before counting condition-tag prevalence.

## 2. Strictly Prospective Cutoffs
- For every historical FDA supplemental approval pair `(drug, original_indication, target_endpoint)`:
  - **Primary cutoff (`fda_date`):** Only reviews with `start_date <= date < fda_date` enter pre-approval estimators.
  - **Pre-Phase-3 sensitivity cutoff (`phase3_date`):** Reviews strictly before the pivotal Phase 3 top-line readout/announcement separate organic patient discovery from clinical-trial media spillover.
  - **Matched comparator baseline:** Same-original-indication drugs (e.g., non-GLP-1 Type 2 diabetes drugs for semaglutide/liraglutide/tirzepatide; non-weight-loss antidepressants for bupropion) restricted to the identical `[start_date, fda_date)` window.

## 3. Signal Channels
1. **Naive keyword channel:** Broad domain regex in on-label reviews (deliberately retained to measure polarity confounding from adverse side effects like weight gain).
2. **Polarity-aware incidental benefit channel:** Explicit positive therapeutic benefit pattern **and** absence of opposing adverse-event / worsening pattern (`benefit_re and not adverse_re`). Quantified via Haldane-Anscombe smoothed log odds ratio, PRR, z-score, and two-sided Fisher exact test relative to matched class comparators.
3. **Rating-lift channel:** Difference in mean 0–10 patient rating between on-label reviews reporting the incidental benefit versus on-label reviews without it (two-sided Mann-Whitney U test).
4. **Off-label condition-tag channel:** Fraction of pre-approval reviews for the drug already tagged with the target condition.
5. **Sequential quarterly detection rule:** Cumulative on-label reviews $\ge 15$, cumulative benefit mentions $\ge 5$, empirical Bayes $z \ge 2.58$ ($p < 0.01$), and $\text{PRR} \ge 2.0$.
