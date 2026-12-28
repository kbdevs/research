[← All Papers](../../README.md)

# Paper #5: EcoRouter: Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, and Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs

**Karsten Palmer** (`me@karstenpalmer.com`) · **EcoGPT Research** · December 2026 · Under review at JMLR

[Full PDF (32 pp.)](Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.pdf) · [1-Page Abstract](Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving-1Page-Abstract.pdf) · [LaTeX Source](Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.tex) · [Canonical JSON](data/canonical_metrics.json) · [Zenodo DOI `10.5281/zenodo.25643475`](https://doi.org/10.5281/zenodo.25643475)

![EcoRouter Figure 1: Parallel Edge-to-GPU Pre-Turn Routing and Critical-Path Timing](figures/fig1_architecture_overlap.png)

---

## Headline Empirical Findings

| Dimension | Verified Result |
| :--- | :--- |
| **Architecture & Scaling** (`26` `v6.1` neural + `1` TF-IDF; `4B-30B-A3B`) | Matched `v6.1 S2-8B` doubles `mmBERT-base` OOD search recall (`70.0%` vs `34.0%`, Fisher `p = 6.00e-10`); 4B cascades cap at `55.3-58.0%` with `14-32` local-maps FP vs `0` (`p = 2.94e-5`; `v7` reaches `94.7%`, `p = 4.57e-16`). Dense `Qwen3-8B` halves active p50 vs `4B BF16` (`51.96 -> 25.58 ms`), beats `14B` on local-maps errors (`0/795` vs `8/801`, `p = 7.68e-3`), and beats `30B-A3B` by `1.88x` at `C=8` (`238.6` vs `126.7 RPS`) in `9.5-9.6 GiB`. |
| **Blackwell B300 Serving** (`27` sweeps) | Static ModelOpt `FP8-QAT-v2` (KL + `0.15` CE + `0.5` hidden MSE + `3x` Token-0, BF16 layers 0/35) + `vLLM` linear Exact-TTT EAGLE-3 speeds active decode `2.91x` vs BF16 no-spec (`75.64 -> 25.97 ms`, `192.2 RPS`), beating `SGLang` EAGLE-3 trees (`35.80 ms`, `134.5 RPS`, `2.55` vs `4.69` accept len) while exposing 4-bit collapse in online `MXFP4` (`0/1,000` IG) and `NVFP4-PTQ` (`658/1,000` IG, `p = 1.04e-71`; `18/550` LM wrong, `p = 1.60e-7`). |
| **Offline-to-MIG Reality Gap** | Live `2x mig:2g.67gb` Prometheus telemetry shows prefix-cache locality drops `94.5% -> 29.2%` and mean acceptance drops `4.69 -> 2.30` (positions `3-5`: `10.5% / 5.7% / 5.3%`), motivating `k=3` in `v7` (`13.01 ms` `none`, `25.58 ms` active p50, `2/751` LM `u95 = 0.84% < 1.0%`, `0/279` wrong `card_only`). |
| **Zero-LLM Generative Replies (`v7`)** | SLM-drafted `ans` (`38.9 ms` GPU greet, `77.3 ms` GPU fact p50; `0/65` safety-floor FP, `0/271` neg FP `@0.95`). Blind Claude Opus 5.5 audit (`n = 318`): `128/130` (`98.5%`, `1/130` wrong `u95 = 3.60%`) EN vs `42/45` (`93.3%`, `2/45` wrong `u95 = 13.34%`, Fisher `p = 0.163` wrong / `p = 0.108` non-pass) non-EN, motivating an English-only fact gate. |
| **Production Systems & Audits** | Parallel edge overlap cuts prefill start `176 -> 115 ms` (`-39` to `-61 ms`); `O(1)` 60-min `Uint32Array` budget cut `is_late` drops `42.8% -> <5%`; live `v6.5` served `41,402` turns (`0` failed, p95 `115 -> 83 ms`, chat TTFT `555 -> 493 ms`). Postmortems cover `16 MB` isolate OOM churn (`TTFT 0.7 -> 1.3 s`) and a `56.0%` (`241/430`) 10-vertical downstream resolver drop audit (+`100` `MAX_TOKENS=96` truncations). |
| **Cross-Industry Control Plane** (`Section 9`, `Table 10`) | Generalizes the three-tier calibrated contract (`p >= 0.50` speculative pre-fetch, `p >= 0.85` effort routing, `p >= 0.90-0.98` fail-closed zero-LLM shortcuts) to 6 industries: autonomous coding/tool AI agents, enterprise knowledge/IT copilots, customer support/e-commerce, finance/legal research, clinical EHR triage, and real-time voice/edge systems. |

---

## Figures

<details>
<summary>Show remaining 6 vector figures</summary>

**Figure 2: Architecture Exploration and Scaling**
![Figure 2: Architecture Exploration](figures/fig2_architecture_exploration.png)

**Figure 3: Seven-Generation Evolution (v4.8.1 to v7)**
![Figure 3: Generation Evolution](figures/fig3_generation_evolution.png)

**Figure 4: Training Flywheel and Calibration Pipeline**
![Figure 4: Training Flywheel Pipeline](figures/fig4_training_flywheel_pipeline.png)

**Figure 5: Quantization, Speculative Decoding, and Live MIG Telemetry**
![Figure 5: Quantization and Serving Co-Design](figures/fig5_quantization_serving_codesign.png)

**Figure 6: v7 Zero-LLM Generative Instant Reply Audit**
![Figure 6: v7 Generative Reply Audit](figures/fig6_v7_generative_reply_audit.png)

**Figure 7: Production Systems Bake and Postmortems**
![Figure 7: Production Systems Postmortems](figures/fig7_production_systems_postmortems.png)

</details>

---

## Files & Reproduction

```text
papers/ecorouter-slm/
├── Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.{tex,pdf}
├── Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving-1Page-Abstract.pdf
├── data/canonical_metrics.json            # Frozen aggregate benchmark & statistical ledger
├── figures/                               # 7 lossless D3 v7 vector PDF + 3x PNG pairs
└── scripts/
    ├── extract_canonical_metrics.py       # Rebuilds canonical_metrics.json (env-parameterized)
    └── package_paper5.py                  # Builds & audits submission bundles
```

```bash
# 1. Regenerate all 7 lossless D3 v7 vector figures
bun viz/figures_ecorouter.mjs && uv run --with playwright python3 viz/export.py viz/.tmp/ecorouter/manifest.json

# 2. Compile full monograph PDF
tectonic -X compile papers/ecorouter-slm/Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.tex \
  --outdir papers/ecorouter-slm

# 3. Package & verify submission bundles
uv run --with pymupdf python3 papers/ecorouter-slm/scripts/package_paper5.py
```

## Citation

```bibtex
@misc{palmer2026ecorouter,
  title        = {EcoRouter: Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, and Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs},
  author       = {Palmer, Karsten},
  year         = {2026},
  month        = dec,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25643475},
  url          = {https://doi.org/10.5281/zenodo.25643475}
}
```
