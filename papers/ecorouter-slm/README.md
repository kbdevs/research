# Paper #5: EcoRouter — Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, and Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs

**Zenodo Concept DOI (All Versions):** [10.5281/zenodo.25643475](https://doi.org/10.5281/zenodo.25643475) · **Version 1.0 DOI:** [10.5281/zenodo.25643476](https://doi.org/10.5281/zenodo.25643476) · **Zenodo Record:** [zenodo.org/records/25643476](https://zenodo.org/records/25643476)  
**Canonical Manuscript (V1 Flagship Monograph):** [Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.pdf](Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.pdf) (32 pp., 7 lossless D3 v7 vector figures, 10 tables, 42 verified references; compiled via `tectonic` from [Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.tex](Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.tex))  
**Canonical Data Aggregates:** [data/canonical_metrics.json](data/canonical_metrics.json) (reproducible schema via [scripts/extract_canonical_metrics.py](scripts/extract_canonical_metrics.py) and packager [scripts/package_paper5.py](scripts/package_paper5.py))  
**Author:** Karsten Palmer (`me@karstenpalmer.com`), **EcoGPT Research**

---

## Headline Empirical Findings

| Dimension | Key Verified Result |
|---|---|
| **Architecture & Scaling** (`26` `v6.1` neural + `1` TF-IDF; `4B–30B-A3B`) | Matched `v6.1 S2-8B` doubles `mmBERT-base` OOD search recall (`70.0%` vs `34.0%`, Fisher $p=6.00\times 10^{-10}$); 4B cascades cap at `55.3–58.0%` with `14–32` local-maps FP vs `0` ($p=2.94\times 10^{-5}$; `v7` reaches `94.7%`, $p=4.57\times 10^{-16}$). Dense `Qwen3-8B` halves active p50 vs `4B BF16` (`51.96 -> 25.58 ms`), beats `14B` on local-maps errors (`0/795` vs `8/801`, $p=7.68\times 10^{-3}$), and beats `30B-A3B` by `1.88x` at C=8 (`238.6` vs `126.7 RPS`) in `9.5–9.6 GiB`. |
| **Blackwell B300 Serving** (`27` sweeps) | Static ModelOpt `FP8-QAT-v2` (KL + 0.15 CE + 0.5 hidden MSE + `3x` Token-0, BF16 layers 0/35) + `vLLM` linear Exact-TTT EAGLE-3 speeds active decode `2.91x` vs BF16 no-spec (`75.64 -> 25.97 ms`, `192.2 RPS`), beating `SGLang` EAGLE-3 trees (`35.80 ms`, `134.5 RPS`, `2.55` vs `4.69` accept len) while exposing 4-bit cliffs in online `MXFP4` (`0/1,000` IG) and `NVFP4-PTQ` (`658/1,000` IG, $p=1.04\times 10^{-71}$; `18/550` LM wrong, $p=1.60\times 10^{-7}$). |
| **Offline-to-MIG Reality Gap** | Live `2x mig:2g.67gb` Prometheus telemetry shows prefix-cache locality drops `94.5% -> 29.2%` and mean acceptance drops `4.69 -> 2.30` (pos `3–5`: `10.5% / 5.7% / 5.3%`), motivating `k=3` in `v7` (`13.01 ms` `none`, `25.58 ms` active p50, `2/751` LM $u_{95}=0.84\% < 1.0\%$, `0/279` wrong `card_only`). |
| **Zero-LLM Generative Replies (`v7`)** | SLM-drafted `ans` (`38.9 ms` GPU greet, `77.3 ms` GPU fact p50; `0/65` safety-floor FP, `0/271` neg FP `@0.95`). Blind Claude Opus 5.5 audit (`n=318`): `128/130` (`98.5%`, `1/130` wrong $u_{95}=3.60\%$) EN vs `42/45` (`93.3%`, `2/45` wrong $u_{95}=13.34\%$, Fisher $p=0.163$ wrong / $p=0.108$ non-pass) non-EN, motivating an English-only fact gate. |
| **Production Systems & Audits** | Parallel edge overlap cuts prefill start `176 -> 115 ms` (`-39` to `-61 ms`); `O(1)` 60-min `Uint32Array` budget cut `is_late` drops `42.8% -> <5%`; live `v6.5` served `41,402` turns (`0` failed, p95 `115 -> 83 ms`, chat TTFT `555 -> 493 ms`). Postmortems cover `16 MB` isolate OOM churn (`TTFT 0.7 -> 1.3 s`) and a `56.0%` (`241/430`) 10-vertical downstream resolver drop audit (+`100` `MAX_TOKENS=96` truncations). |
| **Cross-Industry Control Plane** (`Section 9`, `Table 10`) | Generalizes the three-tier calibrated contract (`p >= 0.50` speculative pre-fetch, `p >= 0.85` effort routing, `p >= 0.90–0.98` fail-closed zero-LLM shortcuts) beyond consumer chat to 6 industries: autonomous coding/tool AI agents (pre-searching repo files, git diffs, and MCP/OpenAPI tool schemas ahead of frontier prefill), enterprise knowledge/IT copilots, customer support/e-commerce, finance/legal research, clinical EHR triage, and real-time voice/edge systems, explicitly separating transferable serving primitives from domain-specific ACL, calibration, and safety boundaries. |

---

## Reproducibility & File Layout

```text
papers/ecorouter-slm/
├── Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.{tex,pdf}
├── data/
│   └── canonical_metrics.json             # Frozen aggregate benchmark & statistical ledger
├── figures/
│   ├── fig1_architecture_overlap.{pdf,png}
│   ├── fig2_architecture_exploration.{pdf,png}
│   ├── fig3_generation_evolution.{pdf,png}
│   ├── fig4_training_flywheel_pipeline.{pdf,png}
│   ├── fig5_quantization_serving_codesign.{pdf,png}
│   ├── fig6_v7_generative_reply_audit.{pdf,png}
│   └── fig7_production_systems_postmortems.{pdf,png}
└── scripts/
    ├── extract_canonical_metrics.py       # Rebuilds canonical_metrics.json (env-parameterized)
    └── package_paper5.py                  # Builds & audits all 4 submission bundles
```

### Rebuild From Frozen Metrics

```bash
# 1. Regenerate all 7 lossless D3 v7 vector figures
bun viz/figures_ecorouter.mjs && uv run --with playwright python3 viz/export.py viz/.tmp/ecorouter/manifest.json

# 2. Compile full monograph PDF
tectonic -X compile papers/ecorouter-slm/Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.tex \
  --outdir papers/ecorouter-slm

# 3. Package & verify all 4 submission bundles (Full PDF, arXiv .tar.gz, 1-Page Abstract, Double-Blind)
uv run --with pymupdf python3 papers/ecorouter-slm/scripts/package_paper5.py
```
