[← All Papers](../../README.md)

# Paper #4: Co-Evolution of Fidelity-Preserving Adversarial Style Transfer and Multi-Head AI Text Detection

**Karsten Palmer** (`me@karstenpalmer.com`) · **EcoGPT Research** · December 2026 · Under review at JMLR

[Full PDF (38 pp.)](Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection.pdf) · [1-Page Abstract](Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection-1Page-Abstract.pdf) · [LaTeX Source](Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection.tex) · [EcoHuman-1 (HF)](https://huggingface.co/ecogpt/humanizer-v195b-nvfp4) · [EcoSlop-9B (HF)](https://huggingface.co/ecogpt/dualdet-v3-9b) · [Zenodo DOI `10.5281/zenodo.25583100`](https://doi.org/10.5281/zenodo.25583100)

![Paper 4 Figure 9: Independent 24-Tool, 7-Detector HumanizerEval External Benchmark](figures/fig_9_humanizereval_external.png)

---

## Headline Empirical Findings (V3, Externally Validated)

| Dimension | Verified Result |
| :--- | :--- |
| **Single-Pass (`K=1`) Fidelity-Stealth Breakthrough** (`195` iterations, `106,100` live API calls, `59,822` audits) | Dense `122.6B` `Mistral-Large-Instruct-2411` (`v160a mp030`) matches live Pangram 4.1 (`96.3%`, 0 humanizer flags) and edges live GPTZero 5.0b (`81.5%` vs `77.8%`) against commercial `emulate.so` on Matched-27 business drafts while lifting quote-verified facts by **+51.9 pp** (`96.3%` vs `44.4%`, `p = 1.22e-4`), cutting hallucinations **11.0x** (`40.7% -> 3.7%`), lifting mechanics **+48.2 pp** (`85.2%` vs `37.0%`), and lifting All-4 Joint quality **3.4x** (`63.0%` vs `18.5%`, `p = 4.88e-4`; exploratory `mp025` reaches `74.1%`, `4.0x`). |
| **External Validation (`HumanizerEval`, 24 tools, 7 detectors)** | On StealthGPT Labs' SHA-256-verified 50-text benchmark (`1,200` rewrites, `8,400` detector verdicts), quantized `EcoHuman-1` (`v195b-nvfp4-ptq`) is the sole open-weights model, ranking **#4/24 overall (`77.80`)**, **#1/24 readability (`75.6`)**, **#3/24 quality (`75.00`; #1 above 20% bypass)**, and **tied #1/24 factual consistency (`98.0%`)**. Beats `Emulate` by **+15.42 quality** (`48/50` wins, `p = 2.27e-12`), **+42.0 pp grammar**, and **+20.0 pp GPTZero**, with `100%` Copyleaks and `98%` Winston zero-shot transfer (honest OOD gap: `44.0%` Originality.ai 5.0). |
| **Capacity Law & Short-Passage Trap** (`2B-122.6B`) | Sparse `3B`-active (`Qwen4-35B-A3B`) and `12B`-active (`GLM-4.5-Air-Base`, `110.5B` total) MoEs plateau at `57.3-60.4%` `All-112` `EvFact`, while all-active `122.6B` dense reaches `87.5%` (`+27.1 pp`). `9B` `cadence-9b` passes `86.7-90.0%` on 144.5-word prose yet drops **-87.0 pp** to `3.0%` (`1/33`) on 303-word multi-provider `frontier_cgg_30`. |
| **Four Alignment Pathologies & Cures** | Isolates and cures local-proxy Goodharting, gradient cancellation (`+24.3 pp` CGG), DPO likelihood displacement spilling `[sic]` into `57/112` outputs (cured to **`0/112`**, `p = 1.39e-17`), frozen-70B entropy sharpness (`+39.4 pp` swing), and stacked-DPO Depth-10 collapse (pure-SFT Depth-0 reset + Constrained-Gold GRPO). |
| **Commercial Detector Forensics** (`105,959` valid calls) | `88.96%` of GPTZero 5.0b calls and `94.27%` of Pangram 4.1 calls saturate in `[0, 0.05) U (0.95, 1]`. Controlled `N=1` probes isolate post-2021 calendar-year (`94.4% -> 0.0%`) and 5-line `MEMO` header (`93.0% -> 0.0%`) shortcuts inside GPTZero 5.0b (`11`-genre Fisher `p = 5.63e-6`), while Pangram 4.1 stays `100.0%` invariant. |
| **Open Defensive Detector (`EcoSlop-9B`) vs Morph Prism** (`n = 257`) | Open-weights `DualDet-v3-9B` reaches `0.9470` held-out GZ5 AUC (`n = 33,127`) and `99.4%` Classroom AI recall at 1% FPR. On strictly held-out `n = 257` texts, it outperforms paid Morph Prism overall (`0.9819` vs `0.9284`, `p = 1.04e-3`) and on unseen humanized text (**+0.1461 AUC**: `0.9506` vs `0.8046`, `p = 5.73e-4`; recall at 5% FPR `87.7%` vs `56.1%`) at **18.8x lower batched latency** (`16.4 ms` vs `307.5 ms`). |
| **Blackwell B300 Co-Location** (`n = 373` live turns) | Selective `NVFP4-PTQ` compresses 122.6B `v195b` `2.87x` (`228.38 -> 79.64 GiB`, `486.0 tok/s`) and selective `FP8 W8A16` compresses `DualDet-v3-9B` `1.60x` (`15.03 -> 9.41 GB`, `0.0001` AUC delta), co-locating both on one B300 GPU (`98.7%` single-pass, `1.02x` median length ratio, `7.5 s` p50 latency). |

---

## Figures

<details>
<summary>Show remaining 8 vector figures</summary>

**Figure 1: 195-Iteration Fidelity-Stealth Frontier and Matched Commercial Comparison**
![Figure 1: Pareto Trajectory](figures/fig_1_pareto_trajectory.png)

**Figure 7: Open-Weights DualDet-v3-9B vs Paid Morph Prism (n = 257)**
![Figure 7: Morph Prism Head-to-Head](figures/fig_7_prism_head_to_head.png)

**Figure 2: Active-Parameter Capacity Law (2B to 122.6B)**
![Figure 2: Capacity Scaling](figures/fig_2_capacity_scaling.png)

**Figure 3: Alignment Pathologies and Surgical Fixes**
![Figure 3: Alignment Pathologies](figures/fig_3_alignment_pathologies.png)

**Figure 4: Quote-Verified Error Anatomy (59,822 Audits)**
![Figure 4: Error Anatomy](figures/fig_4_error_anatomy.png)

**Figure 5: Commercial Detector Bimodality and Minimal-Pair Shortcuts**
![Figure 5: Detector Shortcuts](figures/fig_5_detector_shortcuts.png)

**Figure 6: DualDet-v3-9B Scaling and Calibration (n = 33,127)**
![Figure 6: DualDet-v3 Scaling](figures/fig_6_dualdet_v3_scaling.png)

**Figure 8: Blackwell B300 Co-Location and Live Serving Telemetry**
![Figure 8: Blackwell Quantization](figures/fig_8_blackwell_quantization.png)

</details>

---

## Data & Reproduction

- [data/canonical_metrics.json](data/canonical_metrics.json) (rebuilt via [scripts/extract_canonical_metrics.py](scripts/extract_canonical_metrics.py))
- [data/humanizereval_2026_12_19.json](data/humanizereval_2026_12_19.json) (SHA-256-verified via [scripts/extract_humanizereval_metrics.py](scripts/extract_humanizereval_metrics.py))

```bash
# 1. Verify SHA-256 integrity of StealthGPT Labs' HumanizerEval (2026-12-19) release
python3 papers/humanizer-detection-coevolution/scripts/extract_humanizereval_metrics.py \
  --src "$HUMANIZEREVAL_RELEASE_DIR"

# 2. Regenerate all 9 D3 v7 vector figures (PDF + 3x PNG) from frozen JSON aggregates
bun viz/figures_humanizer.mjs
uv run --with playwright python3 viz/export.py viz/.tmp/humanizer/manifest.json

# 3. Compile LaTeX PDF & rebuild submission packages
tectonic -X compile papers/humanizer-detection-coevolution/Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection.tex \
  --outdir papers/humanizer-detection-coevolution
uv run --with pymupdf python3 papers/humanizer-detection-coevolution/scripts/package_paper4.py
```

## Citation

```bibtex
@misc{palmer2026coevolution,
  title        = {Co-Evolution of Fidelity-Preserving Adversarial Style Transfer and Multi-Head AI Text Detection: Scaling Laws, Alignment Pathologies, Commercial Forensics, and Mixed-Precision Deployment},
  author       = {Palmer, Karsten},
  year         = {2026},
  month        = dec,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25583100},
  url          = {https://doi.org/10.5281/zenodo.25583100}
}
```
