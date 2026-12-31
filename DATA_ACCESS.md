# Data Access & Public Release Boundaries

This public companion repository contains **only** final manuscripts, 1-page research abstracts, LaTeX sources, codebooks, aggregate JSON result tables, reproducible analysis scripts, and D3 v7 vector figure pipelines.

It **strictly excludes**:
- Raw Peak Security assessment reports, transcripts, and customer records
- Raw third-party patient medication review text shards (`*.csv.gz`)
- Database credentials, API keys, bearer tokens, session cookies, and private personal data
- Internal working logs and correspondence

## Local Data Directory Convention

When running raw-to-aggregate pipelines locally, keep source snapshots separate from versioned aggregate artifacts:

```text
data/raw/        local source snapshots (never committed or redistributed)
data/processed/  local cleaned intermediate tables (never committed)
```

## Papers #1 & #2: Peak Security Cloud Assessments

Papers #1 (`soc2-type2-outcomes`) and #2 (`industry-web-vulnerabilities`) include all frozen canonical aggregate JSON files and synthetic schema examples (`papers/industry-web-vulnerabilities/data/synthetic_schema_sample.csv`) needed to regenerate every paper figure and table.

Re-running raw-to-aggregate extraction scripts (`run_v2_flagship_analysis.py`, `run_v4_corrective_audit.py`, `paired_sector_audit.py`, `reviewer_sensitivity.py`) requires authorized operator access to the Peak Cloud `pc` CLI:

1. Obtain an authorized checkout of Peak Cloud and sign in via `bun apps/cli/src/main.ts login` (session stored locally in `~/.config/peakcloud/session` with mode `0600`).
2. Export read-only views (`artifacts.reports`, `artifacts.report`, `fleet.statistics`, `fleet.run`, `fleet.transcript`, `identity.company_by_domain`, `review.queue`, `review.detail`) into local ignored `data/raw/`.
3. Never commit `DATABASE_URL`, database certificates, cloud credentials, bucket paths, or session tokens.

## Paper #3: Multi-Platform Medication Review Archive

Paper #3 (`drug-repurposing`) ships the complete canonical aggregate results (`papers/drug-repurposing/v2_flagship/v2_canonical_results.json`), codebook (`codebook-signals-and-cutoffs.md`), and analysis scripts. Because the third-party review handoff does not carry a republication license for raw review text, raw review shards (`*.csv.gz`) are excluded from this public release.

To recreate the local review corpus (`501,411` raw reviews across `Drugs.com`, `WebMD`, and `Erowid`) for end-to-end re-execution:

```bash
python3 scripts/download_drug_data.py --list
python3 scripts/download_drug_data.py --self-test
```

The stdlib-only helper downloads the public `drug-data.zip` archive (~233 MB) atomically into local `data/raw/drug-data.zip` without sending credentials.

## Paper #4: Adversarial Style Transfer & Multi-Head AI Text Detection

Paper #4 (`humanizer-detection-coevolution`) ships:
- Frozen canonical internal aggregates (`papers/humanizer-detection-coevolution/data/canonical_metrics.json`)
- Cryptographically SHA-256-verified external benchmark aggregates (`papers/humanizer-detection-coevolution/data/humanizereval_2026_12_19.json`), reproducible directly from StealthGPT Labs' public December 19, 2026 `HumanizerEval` release (`release-manifest.json`, report `2026-12-19-ecogpt-comparison`) via:

```bash
python3 papers/humanizer-detection-coevolution/scripts/extract_humanizereval_metrics.py
```

- Open-weights model artifacts hosted on Hugging Face:
  - `EcoHuman-1` (`Humanizer-v195b-NVFP4`): https://huggingface.co/ecogpt/humanizer-v195b-nvfp4 (Mistral Research License, MRL-0.1)
  - `EcoSlop-9B` (`DualDet-v3-9B`): https://huggingface.co/ecogpt/dualdet-v3-9b (EcoGPT Attribution License v1.0)

Re-running `extract_canonical_metrics.py` from raw evaluation directories requires access to the local 195-iteration experiment cache (`$HUMANIZER_WORKTREE` and `$HUMANIZER_SCRATCH`); all 9 publication figures regenerate directly from the included frozen JSON files.

## Paper #5: EcoRouter Pre-Turn SLM Routing & Serving

Paper #5 (`ecorouter-slm`) ships the complete frozen canonical aggregate benchmark ledger (`papers/ecorouter-slm/data/canonical_metrics.json`), D3 v7 vector figure script (`viz/figures_ecorouter.mjs`), all 7 lossless PDF + 3x PNG figures, and reproducible packaging/extraction scripts. Raw encrypted production turn logs operate under a zero-retention privacy pipeline and are never committed or redistributed; all 7 publication figures and LaTeX builds regenerate directly from the included frozen JSON aggregates.

## Paper #6: Preemptive Prompting (Pre-Send Speculative LLM Serving)

Paper #6 (`preemptive-prompter`) ships the complete frozen canonical metrics & 32-tensor checkpoint inventory (`papers/preemptive-prompter/data/canonical_metrics.json`), D3 v7 vector figure script (`viz/figures_preemptive.mjs`), all 5 lossless PDF + 3x PNG figures, LaTeX source, and deterministic packager (`package_paper6.py`). Public character LM and prior-reply pretraining used **WildChat-1M** and **WildChat-4.8M** (ODC-BY). Raw user keystroke and cursor traces remain strictly private under a 29-day ephemeral retention policy and are never committed or redistributed; all 5 publication figures and LaTeX builds regenerate directly from the included frozen JSON aggregates.
