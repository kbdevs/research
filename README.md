# Research Papers — Public Companion Repository (2026)

Public replication package containing final preprint PDFs, 1-page research abstracts, LaTeX sources, codebooks, aggregate JSON tables, reproducible analysis scripts, and D3 v7 vector figure pipelines for five 2026 studies in web security measurement, pharmacoepidemiology, adversarial NLP / AI text detection, and sub-30ms pre-turn SLM routing & serving.

- **Papers #1–#2:** Karsten Palmer (`me@karstenpalmer.com`) and Nickita Khylkouski (`nickitakhy@gmail.com`) — *Peak Security*.
- **Paper #3:** Karsten Palmer (`me@karstenpalmer.com`) and Nickita Khylkouski (`nickitakhy@gmail.com`) — *Sequoia High School*.
- **Papers #4–#5:** Karsten Palmer (`me@karstenpalmer.com`) — *EcoGPT Research*.

Raw third-party review shards and restricted assessment snapshots are excluded from this public release; see [DATA_ACCESS.md](DATA_ACCESS.md) for authorized data-access instructions and [LICENSE](LICENSE) for manuscript, code, and model-weight licensing terms.

## Flagship Papers

| # | Study | Edition / Scope | Zenodo DOI | Preprint PDF | 1-Page Abstract | Aggregate Data & Figures |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Does a Public Trust-Center SOC 2 Type II Claim Predict Fewer Web Vulnerabilities or Stronger Disclosure Intake?** *(Karsten Palmer, Nickita Khylkouski)* | V3 (17 pp., 6 vector figs, 29 refs) | [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25583081.svg)](https://doi.org/10.5281/zenodo.25583081) | [PDF](papers/soc2-type2-outcomes/Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security.pdf) · [TeX](papers/soc2-type2-outcomes/Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security.tex) | [1-Page PDF](papers/soc2-type2-outcomes/Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security-1Page-Abstract.pdf) | [v2_canonical_results.json](papers/soc2-type2-outcomes/v2_flagship/v2_canonical_results.json) · [figures_soc2.mjs](viz/figures_soc2.mjs) |
| **2** | **Comparing Industries in Automated Web Security Assessments: Measurement, Standardization, and Blinded Archive Audit** *(Nickita Khylkouski, Karsten Palmer)* | V4 (14 pp., 4 vector figs, 24 refs) | [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25583092.svg)](https://doi.org/10.5281/zenodo.25583092) | [PDF](papers/industry-web-vulnerabilities/Khylkouski-Palmer-2026-Industry-Web-Security-Assessments.pdf) · [TeX](papers/industry-web-vulnerabilities/Khylkouski-Palmer-2026-Industry-Web-Security-Assessments.tex) | [1-Page PDF](papers/industry-web-vulnerabilities/Khylkouski-Palmer-2026-Industry-Web-Security-Assessments-1Page-Abstract.pdf) | [v4_canonical_results.json](papers/industry-web-vulnerabilities/v4_definitive/v4_canonical_results.json) · [figures_industry.mjs](viz/figures_industry.mjs) |
| **3** | **Can Patient Reviews Predict New Uses for Existing Drugs?** *(Karsten Palmer, Nickita Khylkouski)* | V2 (19 pp., 6 vector figs, 32 refs) | [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25583094.svg)](https://doi.org/10.5281/zenodo.25583094) | [PDF](papers/drug-repurposing/Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.pdf) · [TeX](papers/drug-repurposing/Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing.tex) | [1-Page PDF](papers/drug-repurposing/Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing-1Page-Abstract.pdf) | [v2_canonical_results.json](papers/drug-repurposing/v2_flagship/v2_canonical_results.json) · [figures_drug.mjs](viz/figures_drug.mjs) |
| **4** | **Co-Evolution of Fidelity-Preserving Adversarial Style Transfer and Multi-Head AI Text Detection** *(Karsten Palmer)* | V3 (38 pp., 9 D3 v7 vector figs, 12 tables, 43 refs) | [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25583100.svg)](https://doi.org/10.5281/zenodo.25583100) | [PDF](papers/humanizer-detection-coevolution/Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection.pdf) · [TeX](papers/humanizer-detection-coevolution/Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection.tex) | [1-Page PDF](papers/humanizer-detection-coevolution/Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection-1Page-Abstract.pdf) | [canonical_metrics.json](papers/humanizer-detection-coevolution/data/canonical_metrics.json) · [humanizereval_2026_12_19.json](papers/humanizer-detection-coevolution/data/humanizereval_2026_12_19.json) · [figures_humanizer.mjs](viz/figures_humanizer.mjs) |
| **5** | **EcoRouter: Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, and Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs** *(Karsten Palmer)* | V1 (32 pp., 7 D3 v7 vector figs, 10 tables, 42 refs) | [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25643475.svg)](https://doi.org/10.5281/zenodo.25643475) | [PDF](papers/ecorouter-slm/Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.pdf) · [TeX](papers/ecorouter-slm/Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.tex) | [1-Page PDF](papers/ecorouter-slm/Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving-1Page-Abstract.pdf) | [canonical_metrics.json](papers/ecorouter-slm/data/canonical_metrics.json) · [figures_ecorouter.mjs](viz/figures_ecorouter.mjs) |

### Study Highlights

- **Paper #1 — SOC 2 Type II Outcomes ([README](papers/soc2-type2-outcomes/README.md)):** Wildcard-DNS-sanitized (`324` union / `209` pooled false positives reclassified; `35` OneTrust cookie-banner matches excluded) evaluation across **4,435** unique domains (`25,485` reports, `5,673` external disclosure family rows, disjoint Oct 2026 holdout). Wave-adjusted Gelbach controls attenuate the findings gap to `−0.63 pp` (`p = 0.90`), while IPW disclosure engagement rises `+17.2 pp` (`25.9% → 43.1%`, `p = 0.0001`). Accessible `security.txt` is the sole posture cue linked to both lower findings (`−15.9 pp`) and higher engagement (`+22.6 pp`).
- **Paper #2 — Industry Web Security Assessments ([README](papers/industry-web-vulnerabilities/README.md)):** Retrospective audit of **5,660** November 2026 AI-assisted web assessments (`4,488` two-hour lead, `1,172` 3.5-hour enterprise) separating outcome-blind standardization (`+18.2 pp`) from post-outcome `assessed_surface` collider conditioning (`+12.5 pp`), post-stratifying `240` blinded multi-LLM packets (`44.0% → 35.5% [32.2%, 38.8%]`), and mapping `n_eff >= 60` semantic micro-niches.
- **Paper #3 — Patient Reviews & Drug Repurposing ([README](papers/drug-repurposing/README.md)):** Unified two-stage header-stripped deduplication across **501,411** raw reviews (`401,272` unique bodies → `397,223` clean), DuMouchel Gamma-Poisson EB-PRR walk-forward audit & Schuemie empirical null across **30** historical FDA expansions (`245` pre-approval pairs, `76` unique moieties), cross-platform replication (`ρ = 0.660`, `r = 0.750`), and active-moiety-isolated ML (`M1` AUC `0.796`, `+18.3%` Brier skill; chrono `M4` `0.796`).
- **Paper #4 — Adversarial Style Transfer & AI Text Detection ([README](papers/humanizer-detection-coevolution/README.md)):** 195-iteration empirical and systems monograph grounded in **106,100** cached live GPTZero/Pangram API calls (`104,749` valid GZ5; `1,344` valid PG41), **257** strictly held-out live Morph Prism comparisons, **59,822** quote-verified `gpt-4.1` audits, **373** live serving requests, and StealthGPT Labs' Dec 19 SHA-256-verified `HumanizerEval` external audit (`24` tools, `7` detectors, `1,200` rewrites) where quantized `EcoHuman-1` ranks **#4/24 overall (`77.80`)**, **#1/24 readability (`75.6`)**, **#3/24 quality (`75.00`)** (#1 among tools >20% bypass), and **tied #1/24 factual consistency (`98.0%`)** on the 4-point Pareto frontier. Open defensive detector `EcoSlop-9B` (`DualDet-v3-9B`) reaches `0.9470` GZ5 AUC (`n = 33,127`) and beats paid Morph Prism on unseen humanized text (`0.9506` vs `0.8046` AUC, `p = 5.73e-4`; `87.7%` vs `56.1%` recall@5% FPR) at `18.8x` lower batched latency (`16.4 ms` vs `307.5 ms`), co-locating with NVFP4-PTQ `EcoHuman-1` on one Blackwell B300 GPU.
- **Paper #5 — EcoRouter Pre-Turn SLM Routing & Serving ([README](papers/ecorouter-slm/README.md)):** Seven-generation (`v4.8.1–v7`) empirical and systems monograph on partitioned Blackwell B300 GPUs (`2x mig:2g.67gb`), plus a six-industry architectural blueprint extending pre-turn speculative routing to autonomous coding/tool AI agents (pre-searching repository files and MCP/API tool schemas ahead of frontier prefill), enterprise RAG, support, finance/legal, clinical EHR, and voice. Across **26** `v6.1` neural architectures (+1 TF-IDF) and `4B–30B-A3B` scaling, matched unified `v6.1 S2-8B` doubles `mmBERT-base` OOD search recall (`70.0%` vs `34.0%`, `p = 6.00e-10`) while 4B cascades incur `14–32` local-maps FPs vs `0` (`p = 2.94e-5`; `v7` hits `94.7%`, `p = 4.57e-16`), and dense `Qwen3-8B` beats `14B` on local-maps errors (`0/795` vs `8/801`, `p = 7.68e-3`) and `30B-A3B` by `1.88x` at C=8 in `9.5–9.6 GiB`. Across **27** B300 serving sweeps, static ModelOpt `FP8-QAT-v2` + `vLLM` linear Exact-TTT EAGLE-3 speeds active decode `2.91x` (`75.64 -> 25.97 ms`, `192.2 RPS`) over `SGLang` trees (`35.80 ms`, `134.5 RPS`) while exposing 4-bit collapse in `MXFP4` (`0/1,000`) and `NVFP4-PTQ` (`658/1,000`, `p = 1.04e-71`). Documents the live MIG cache/acceptance gap (`94.5% -> 29.2%`, `4.69 -> 2.30`), `v7` zero-LLM generative instant replies (`38.9 ms` greet, `77.3 ms` fact, `0/65` safety FP, `128/130` EN vs `42/45` non-EN blind Opus 5.5 pass), a `41,402`-turn zero-failure bake (`p95 115 -> 83 ms`), and a `56.0%` (`241/430`) downstream resolver drop audit.

## Public Open-Weights Releases (Paper #4)

| Model | Hugging Face Repository | Format / Footprint | License |
| :--- | :--- | :--- | :--- |
| **`EcoHuman-1`** (`Humanizer-v195b-NVFP4`) | [ecogpt/humanizer-v195b-nvfp4](https://huggingface.co/ecogpt/humanizer-v195b-nvfp4) | 122.6B dense NVFP4+FP8 hybrid (`79.64 GiB` / `85.51 GB`, `486.0 tok/s`, ships `chat_template.jinja`) | **Mistral Research License (MRL-0.1)** (non-commercial research unless separately licensed) |
| **`EcoSlop-9B`** (`DualDet-v3-9B`) | [ecogpt/dualdet-v3-9b](https://huggingface.co/ecogpt/dualdet-v3-9b) | `587 MB` rank-32 LoRA + `MultiScalePool` + 3 heads + OOF Platt `meta.json` + standalone FP8 `detector.py` (`9.41 GB` weights, `13.28 GB` peak VRAM) | **EcoGPT Attribution License v1.0** (commercial & non-commercial use with attribution; adapts Apache-2.0 `Qwen/Qwen3.5-9B-Base`) |

## Reproducing Figures and PDFs

All D3 v7 lossless vector figures bind directly to the frozen canonical JSON aggregates included in this repository:

```bash
# Install JS figure dependencies once
cd viz && bun install --frozen-lockfile && cd ..

# Regenerate all 7 Paper #5 (EcoRouter) figures from canonical_metrics.json
bun viz/figures_ecorouter.mjs
uv run --with playwright python3 viz/export.py viz/.tmp/ecorouter/manifest.json

# Regenerate all 9 Paper #4 figures from canonical_metrics.json + humanizereval_2026_12_19.json
bun viz/figures_humanizer.mjs
uv run --with playwright python3 viz/export.py viz/.tmp/humanizer/manifest.json

# Verify SHA-256 integrity of StealthGPT Labs' public HumanizerEval (2026-12-19) release
python3 papers/humanizer-detection-coevolution/scripts/extract_humanizereval_metrics.py

# Regenerate Papers #1-#3 vector figures from their frozen canonical JSON aggregates
bun viz/figures_soc2.mjs && uv run --with playwright python3 viz/export.py viz/.tmp/soc2/manifest.json
bun viz/figures_industry.mjs && uv run --with playwright python3 viz/export.py viz/.tmp/industry/manifest.json
bun viz/figures_drug.mjs && uv run --with playwright python3 viz/export.py viz/.tmp/drug/manifest.json
```

Compile any LaTeX manuscript to PDF with `tectonic`:

```bash
tectonic -X compile papers/ecorouter-slm/Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.tex   --outdir papers/ecorouter-slm
```

## Citation

Machine-readable citation metadata is provided in [CITATION.cff](CITATION.cff) and ready-to-paste BibTeX entries for all five papers are provided in [references.bib](references.bib).

## Licensing

- **Manuscripts, abstracts, figures, and documentation:** [CC BY 4.0](LICENSE)
- **Analysis, figure-generation, and build scripts:** [MIT License](LICENSE)
- **Open-weights models on Hugging Face:** `EcoHuman-1` under **Mistral Research License (MRL-0.1)**; `EcoSlop-9B` under **EcoGPT Attribution License v1.0** (see [LICENSE](LICENSE))
