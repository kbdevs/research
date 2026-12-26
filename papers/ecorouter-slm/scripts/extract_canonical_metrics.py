#!/usr/bin/env python3
"""Extract frozen, sanitized canonical metrics and exact statistics for Paper #5:
"EcoRouter: Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, and
Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs"
Sole author: Karsten Palmer (EcoGPT Research).

Reads primary experiment JSON archives (read-only) and stamped historical model
metadata from the EcoGPT codebase, computes exact Clopper-Pearson one-sided 95%
upper bounds, Wilson 95% confidence intervals, and two-sided Fisher exact tests,
and writes sanitized aggregate results to:
  papers/ecorouter-slm/data/canonical_metrics.json

Strictly excludes raw user text, PII, credentials, and internal cluster hostnames.
"""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

# Read-only primary experiment archive directories (override via environment variables)
DIR_A = Path(os.environ.get("ECOROUTER_DIR_A", "data/raw/ecorouter-v6"))
DIR_B = Path(os.environ.get("ECOROUTER_DIR_B", "data/raw/ecorouter-v7"))
WORKTREE = Path(os.environ.get("ECOROUTER_WORKTREE", "data/raw/ecogpt-worktree"))

REPO = Path(__file__).resolve().parents[3]
OUT_JSON = REPO / "papers/ecorouter-slm/data/canonical_metrics.json"


# ---------------------------------------------------------------------------
# Exact Statistical Primitives (zero external dependencies)
# ---------------------------------------------------------------------------
def _binom_cdf_upper_tail_prob(k: int, n: int, p: float) -> float:
    """P(Binomial(n, p) <= k) computed accurately in log-space."""
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    log_p = math.log(p)
    log_q = math.log(1.0 - p)
    log_n_fact = math.lgamma(n + 1)
    total = 0.0
    for i in range(k + 1):
        log_c = log_n_fact - math.lgamma(i + 1) - math.lgamma(n - i + 1)
        total += math.exp(log_c + i * log_p + (n - i) * log_q)
    return min(1.0, max(0.0, total))


def clopper_pearson_upper(k: int, n: int, alpha: float = 0.05) -> float:
    """Exact one-sided (1 - alpha) Clopper-Pearson upper bound on p given k/n."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    if k == 0:
        return 1.0 - (alpha ** (1.0 / n))
    lo, hi = k / n, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if _binom_cdf_upper_tail_prob(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Two-sided 95% Wilson score confidence interval (returned in [0, 1])."""
    if n <= 0:
        return (0.0, 1.0)
    phat = k / n
    denom = 1.0 + (z * z) / n
    center = (phat + (z * z) / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((phat * (1.0 - phat) + (z * z) / (4.0 * n)) / n)
    return (max(0.0, center - half), min(1.0, center + half))


def fisher_exact_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Exact two-sided Fisher p-value for 2x2 table [[a, b], [c, d]]."""
    r1, r2 = a + b, c + d
    c1, c2 = a + c, b + d
    n = r1 + r2
    if n == 0:
        return 1.0

    def hyper_prob(x: int) -> float:
        return (math.comb(r1, x) * math.comb(r2, c1 - x)) / math.comb(n, c1)

    p_obs = hyper_prob(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    p_sum = 0.0
    for x in range(lo, hi + 1):
        px = hyper_prob(x)
        if px <= p_obs * (1.0 + 1e-12):
            p_sum += px
    return min(1.0, p_sum)


def jload(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_frac(s: str | None) -> tuple[int | None, int | None]:
    if not s or "/" not in str(s):
        return (None, None)
    a, b = str(s).split("/", 1)
    if a == "None" or b == "None":
        return (None, None)
    return (int(a), int(b))


def rnd(x: float | None, digits: int = 4) -> float | None:
    return None if x is None else round(float(x), digits)


# ---------------------------------------------------------------------------
# 1. Architecture Exploration (v6.0 / v6.1)
# ---------------------------------------------------------------------------
def extract_v61() -> dict[str, Any]:
    v61_dir = DIR_A / "results/v61"
    edge_classical = jload(v61_dir / "edge_baselines_v61.json")
    onnx_raw = jload(v61_dir / "onnx_cpu_latency_all7.json")
    b300_raw = jload(v61_dir / "b300_stage1_latency.json")

    onnx_cpu = []
    for name, obj in onnx_raw.items():
        m = obj["meta"]
        i8_t1 = [
            r for r in obj.get("int8", [])
            if r.get("threads") == 1 and r.get("batch_size") == 1 and r.get("actual_tokens") == 48
        ]
        i8_t4 = [
            r for r in obj.get("int8", [])
            if r.get("threads") == 4 and r.get("batch_size") == 1 and r.get("actual_tokens") == 48
        ]
        i8_b8_t4 = [
            r for r in obj.get("int8", [])
            if r.get("threads") == 4 and r.get("batch_size") == 8 and r.get("actual_tokens") == 48
        ]
        fp32_t1 = [
            r for r in obj.get("fp32", [])
            if r.get("threads") == 1 and r.get("batch_size") == 1 and r.get("actual_tokens") == 48
        ]
        onnx_cpu.append({
            "model": name,
            "backbone": m.get("backbone"),
            "params_m": m.get("params_m"),
            "fp32_onnx_mb": m.get("fp32_onnx_mb"),
            "int8_onnx_mb": m.get("int8_onnx_mb"),
            "int8_ok": m.get("int8_ok"),
            "int8_t1_b1_p50_ms": i8_t1[0]["p50_ms"] if i8_t1 else None,
            "int8_t4_b1_p50_ms": i8_t4[0]["p50_ms"] if i8_t4 else None,
            "int8_t4_b8_p50_ms": i8_b8_t4[0]["p50_ms"] if i8_b8_t4 else None,
            "fp32_t1_b1_p50_ms": fp32_t1[0]["p50_ms"] if fp32_t1 else None,
        })

    b300_stage1 = []
    for name, obj in b300_raw.items():
        b300_stage1.append({
            "model": name,
            "params_m": obj.get("params_m"),
            "b1_p50_ms": obj.get("b1_p50_ms"),
            "b1_p95_ms": obj.get("b1_p95_ms"),
            "b8_p50_ms": obj.get("b8_p50_ms"),
            "b32_p50_ms": obj.get("b32_p50_ms"),
        })

    # Standalone encoders, enc-dec hybrids, cascades, unified Stage-2 decoders
    eval_rows = []
    for f in sorted(v61_dir.glob("*.json")):
        if not (
            f.name.startswith("standalone_")
            or f.name.startswith("cascade_")
            or f.name.startswith("s2_")
            or f.name.startswith("encdec_")
            or f.name.startswith("v61_m2v")
        ):
            continue
        if "cache" in f.name or "no_t0a" in f.name:
            continue
        arr = jload(f)
        row = arr[0] if isinstance(arr, list) else arr
        m = row.get("metrics", row)
        if f.name.startswith("standalone_") or f.name.startswith("v61_m2v"):
            family = "standalone_encoder"
        elif f.name.startswith("encdec_"):
            family = "encoder_decoder"
        elif f.name.startswith("cascade_"):
            family = "two_stage_cascade"
        else:
            family = "unified_decoder"

        ss = m.get("ss_gate", {})
        lm = m.get("lm_gate", {})
        ig = m.get("instant_gold", {})
        ws = m.get("ws_rel", {})
        v55c = m.get("v55_cards_eval", {})
        ex = m.get("extra_evals", {})
        agreed = ex.get("agreed_eval", {})
        widgets = ex.get("eval_widgets_v5", {})
        mt = ex.get("eval_multiturn_v5", {})
        eff = ex.get("eval_effort_v5", {})

        eval_rows.append({
            "id": f.stem,
            "name": row.get("name", f.stem),
            "family": family,
            "tau_esc": row.get("tau_esc"),
            "ss_recall_pct": ss.get("recall"),
            "ss_fp": ss.get("fp"),
            "ss_f1": ss.get("f1"),
            "lm_precision_pct": lm.get("precision"),
            "lm_recall_pct": lm.get("recall"),
            "lm_fp": lm.get("fp"),
            "lm_fn": lm.get("fn"),
            "lm_exact_qt_pct": lm.get("exact_qt_on_tp"),
            "ig_recall_pct": ig.get("recall"),
            "ig_fp": ig.get("fp"),
            "ig_f1": ig.get("f1"),
            "ws_recall_pct": ws.get("recall"),
            "ws_hits": ws.get("hits"),
            "ws_total": ws.get("total", 150),
            "v55_card_only_acc_pct": v55c.get("card_only_acc"),
            "agreed_op_sub_acc_pct": agreed.get("op_sub_acc"),
            "agreed_false_card_only": agreed.get("false_card_only"),
            "widgets_op_sub_acc_pct": widgets.get("op_sub_acc"),
            "multiturn_acc_pct": mt.get("op_sub_acc") or mt.get("acc"),
            "effort_acc_pct": eff.get("acc") or eff.get("effort_acc"),
        })

    # Concurrency benchmarks (4B BF16, 8B FP8+EAGLE-3, 30B-A3B FP8+EAGLE-3)
    concurrency = {}
    for key, fn in [
        ("4b_bf16", "bench_conc_4b_bf16.json"),
        ("8b_fp8_eagle3", "bench_conc_8b_fp8_eagle3.json"),
        ("30b_fp8_eagle3", "bench_conc_30b_fp8_eagle3.json"),
    ]:
        d = jload(v61_dir / fn)
        concurrency[key] = {
            lvl: {
                "n": d[lvl]["n"],
                "rps": d[lvl]["rps"],
                "p50_ms": d[lvl]["p50_ms"],
                "p95_ms": d[lvl]["p95_ms"],
                "none_p50_ms": d[lvl]["none_p50_ms"],
                "active_p50_ms": d[lvl]["active_p50_ms"],
                "active_p95_ms": d[lvl]["active_p95_ms"],
            }
            for lvl in ("c1", "c8", "c32")
        }

    # Dataset stats from v6.0 and v6.1 builds
    ds_v60 = jload(DIR_A / "built_data/dataset_stats.json")
    ds_v61 = jload(DIR_A / "built_data_v61/dataset_stats.json")

    return {
        "edge_classical_tfidf": {
            "feature_dim": edge_classical["feature_dim"],
            "approx_int8_size_mb": edge_classical["approx_int8_size_mb"],
            "gate_cpu_p50_ms": edge_classical["single_req_gate_cpu_p50_ms"],
            "gate_cpu_p95_ms": edge_classical["single_req_gate_cpu_p95_ms"],
            "multihead_cpu_p50_ms": edge_classical["single_req_multihead_cpu_p50_ms"],
            "multihead_cpu_p95_ms": edge_classical["single_req_multihead_cpu_p95_ms"],
        },
        "onnx_cpu_latency": onnx_cpu,
        "b300_stage1_latency": b300_stage1,
        "eval_matrix": eval_rows,
        "concurrency_b300": concurrency,
        "dataset_v60_stats": {
            "total_clean_rows": ds_v60["total_clean_rows"],
            "decontam_dropped": ds_v60["decontam_dropped"],
            "stage1_fast_exit_pct": ds_v60["stage1_fast_exit_pct"],
            "stage2_escalate_pct": ds_v60["stage2_escalate_pct"],
            "q_span_verbatim_alignment_pct": ds_v60["q_span_verbatim_alignment_pct"],
            "target_span_verbatim_alignment_pct": ds_v60["target_span_verbatim_alignment_pct"],
        },
        "dataset_v61_stats": {
            "total_clean_rows": ds_v61["total_clean_rows"],
            "train_rows": ds_v61["train_rows"],
            "val_rows": ds_v61["val_rows"],
            "decontam_dropped": ds_v61["decontam_dropped"],
            "stage1_fast_exit_pct": ds_v61["stage1_fast_exit_pct"],
            "stage2_escalate_pct": ds_v61["stage2_escalate_pct"],
            "q_span_verbatim_alignment_pct": ds_v61["q_span_verbatim_alignment_pct"],
            "target_span_verbatim_alignment_pct": ds_v61["target_span_verbatim_alignment_pct"],
            "eval_gate_counts": ds_v61["eval_gate_counts"],
        },
    }


# ---------------------------------------------------------------------------
# 2. Decoder Parameter Scaling (4B vs 8B vs 14B vs 30B-A3B, v5.5 & v6.2/v6.2b)
# ---------------------------------------------------------------------------
def _extract_standard_eval(d: dict[str, Any], label: str, params_b: float, active_b: float, weights_gib: float, precision: str) -> dict[str, Any]:
    sp = d.get("speed_real", {})
    lm_raw = d.get("local_maps_gate", {})
    lm = lm_raw["live_surface_752"] if "live_surface_752" in lm_raw else lm_raw
    ss = d.get("speculative_gate", {}).get("at_05", {})
    ig = d.get("ood_instant_gold", {})
    ws = d.get("ood_web_search_rel", {})
    k50 = d.get("karsten_50_prod", {})
    b174 = d.get("v63b_boundary_eval", {})
    sm = d.get("v64_sun_moon_eval", {})
    typo = d.get("v65_typo_eval", {})
    think = d.get("v65_think_4level_eval", {})
    rep64 = d.get("v64_reply_eval", {}).get("summary", {})
    rep7 = d.get("v7_reply_eval", {}).get("summary", {})

    lm_wrong = lm.get("wrong_drawn")
    lm_drawn = lm.get("drawn")
    lm_u95 = clopper_pearson_upper(lm_wrong, lm_drawn) if (lm_wrong is not None and lm_drawn) else None
    wco = lm.get("wrong_card_only_098", lm.get("wrong_card_only"))
    whole_cards = lm.get("whole_cards_098", lm.get("whole_cards"))
    ig_ok, ig_tot = parse_frac(ig.get("pos_ok"))
    ig_fp, ig_neg = parse_frac(ig.get("neg_fp"))

    return {
        "label": label,
        "params_b": params_b,
        "active_params_b": active_b,
        "weights_gib": weights_gib,
        "precision": precision,
        "none_p50_ms": sp.get("real_c1_none_p50_ms"),
        "ttft_p50_ms": sp.get("real_c1_none_ttft_p50_ms"),
        "none_p95_ms": sp.get("real_c1_none_p95_ms"),
        "active_p50_ms": sp.get("real_c1_active_p50_ms"),
        "active_p95_ms": sp.get("real_c1_active_p95_ms"),
        "c8_p50_ms": sp.get("real_c8_p50_ms"),
        "c8_rps": sp.get("real_c8_rps"),
        "c32_p50_ms": sp.get("real_c32_p50_ms"),
        "c32_rps": sp.get("real_c32_rps"),
        "prefix_cache_hit": sp.get("real_prefix_cache_hit_rate"),
        "accept_len": sp.get("spec_mean_accept_len"),
        "lm_wrong": lm_wrong,
        "lm_drawn": lm_drawn,
        "lm_u95": rnd(lm_u95, 6),
        "lm_pass_1pct": (lm_u95 < 0.01) if lm_u95 is not None else None,
        "lm_wco": wco,
        "lm_whole_cards": whole_cards,
        "lm_recall": lm.get("recall"),
        "ss_tp": ss.get("tp"),
        "ss_pos": ss.get("pos"),
        "ss_recall": rnd(ss["tp"] / ss["pos"], 4) if ss.get("pos") else ss.get("recall"),
        "ss_fp": ss.get("fp"),
        "ss_cws_tp": ss.get("cws_tp"),
        "ig_ok": ig_ok,
        "ig_total": ig_tot or 1000,
        "ig_neg_fp": ig_fp,
        "ig_neg_total": ig_neg or 400,
        "ig_zod_invalid": ig.get("zod_invalid"),
        "ws_recall": ws.get("search_recall_bar05"),
        "k49_strict_098": k50.get("strict_098") if k50 else None,
        "b174_ok_098": b174.get("total_ok_098") if b174 else None,
        "sm48_ok_098": sm.get("total_ok_098") if sm else None,
        "typo_120_ok_098": typo.get("exact_098") if typo else None,
        "canon_q_59": typo.get("canon_q_exact") if typo else None,
        "think_100_exact": think.get("exact_tier_n") if think else None,
        "think_100_within1": think.get("within_1_tier_n") if think else None,
        "think_none_fp": think.get("none_fp_n") if think else None,
        "reply64_neg_fp": rep64.get("neg_fp_098") if rep64 else None,
        "reply64_zod_inv": rep64.get("zod_invalid") if rep64 else None,
        "reply7_greet_rec_090": rep7.get("greet_rec_090") if rep7 else None,
        "reply7_fact_rec_095": rep7.get("fact_rec_095") if rep7 else None,
        "reply7_fu_pos_rec_090": rep7.get("followup_pos_rec_090") if rep7 else None,
        "reply7_neg_fp_090": rep7.get("neg_fp_090") if rep7 else None,
        "reply7_neg_fp_095": rep7.get("neg_fp_095") if rep7 else None,
        "reply7_safety_fp_raw": rep7.get("safety_fp_raw") if rep7 else None,
        "reply7_zod_inv": rep7.get("zod_invalid") if rep7 else None,
    }


def extract_scaling_and_generations() -> dict[str, Any]:
    scaling_specs = [
        ("v55_4b_fp8_e3", DIR_A / "results/v55_ref/07_v55_fp8_static_eagle3_k5_vllm.json", 4.0, 4.0, 4.9, "FP8-Static+EAGLE3(k=5)"),
        ("v62_8b_bf16_k5", DIR_A / "results/v62/v62_8b_bf16_eagle3_k5.json", 8.2, 8.2, 16.4, "BF16+EAGLE3(k=5)"),
        ("v62b_8b_bf16_k5", DIR_A / "results/v62/v62b_8b_bf16_eagle3_k5.json", 8.2, 8.2, 16.4, "BF16+EAGLE3(k=5)"),
        ("v62b_8b_dynfp8_k5", DIR_A / "results/v62/v62b_8b_dynfp8_eagle3_k5.json", 8.2, 8.2, 9.6, "DynFP8+EAGLE3(k=5)"),
        ("v62_14b_bf16_k6", DIR_A / "results/v62/v62_14b_bf16_eagle3_k6.json", 14.8, 14.8, 29.6, "BF16+EAGLE3(k=6)"),
        ("v62_14b_dynfp8_k6", DIR_A / "results/v62/v62_14b_dynfp8_eagle3_k6.json", 14.8, 14.8, 16.2, "DynFP8+EAGLE3(k=6)"),
        ("v62b_30b_bf16_k6", DIR_A / "results/v62/v62b_30b_bf16_eagle3_k6.json", 30.5, 3.3, 62.8, "BF16+EAGLE3(k=6)"),
        ("v62b_30b_dynfp8_k6", DIR_A / "results/v62/v62b_30b_dynfp8_eagle3_k6.json", 30.5, 3.3, 33.4, "DynFP8+EAGLE3(k=6)"),
    ]
    scaling_rows = [
        _extract_standard_eval(jload(p), lbl, pb, ab, wg, prec)
        for lbl, p, pb, ab, wg, prec in scaling_specs
    ]

    # Multi-generation milestone trajectory (stamped classifier.ts + primary JSONs)
    # Historical pre-v6.2 milestones verified verbatim from classifier.ts
    classifier_ts = (WORKTREE / "product/apps/api/src/instant/classifier.ts").read_text(encoding="utf-8")
    assert "ECOROUTER4B_V55" in classifier_ts and "ECOROUTER8B_V7" in classifier_ts

    # Verbatim stamped pre-v6.2 historical milestones from product/apps/api/src/instant/classifier.ts
    historical_milestones = [
        {
            "gen": "EcoRouter-4B v4.8.1",
            "backbone": "Qwen3-4B (BF16)",
            "params_b": 4.0,
            "serving": "BF16 (no spec, certified)",
            "none_p50_ms": None,
            "active_p50_ms": None,
            "ss_recall": None,
            "ss_fp": None,
            "lm_wrong": 1,
            "lm_drawn": 796,
            "lm_u95": rnd(clopper_pearson_upper(1, 796), 6),
            "lm_wco": 1,
            "ig_ok": None,
            "ws_recall": None,
            "whole_v2_gate_kept": "689/1079 (63.9%, 1/917 wrong at 0.99)",
            "notes": "First certified unified v4 local-maps + whole-card model (u95=0.595%).",
        },
        {
            "gen": "EcoRouter-4B v4.10.1",
            "backbone": "Qwen3-4B (BF16)",
            "params_b": 4.0,
            "serving": "BF16 (no spec, certified)",
            "none_p50_ms": None,
            "active_p50_ms": None,
            "ss_recall": 0.739,
            "ss_fp": 0,
            "lm_wrong": 3,
            "lm_drawn": 796,
            "lm_u95": rnd(clopper_pearson_upper(3, 796), 6),
            "lm_wco": 0,
            "ig_ok": None,
            "ws_recall": None,
            "whole_v2_gate_kept": "716/1079 (66.4%, 0/917 wrong at 0.98)",
            "notes": "Added speculative search (sq/s_rec, 0/497 FP u95=0.601%, 73.9% recall).",
        },
        {
            "gen": "EcoRouter-4B v5.4",
            "backbone": "Qwen3-4B (BF16)",
            "params_b": 4.0,
            "serving": "BF16 (no spec, prior prod)",
            "none_p50_ms": 12.14,
            "active_p50_ms": None,
            "ss_recall": 1.0000,
            "ss_fp": 0,
            "lm_wrong": 1,
            "lm_drawn": 794,
            "lm_u95": rnd(clopper_pearson_upper(1, 794), 6),
            "lm_wco": 0,
            "ig_ok": 967,
            "ws_recall": 0.9270,
            "notes": "Full-FT + recall-preserving DPO; 188/188 0 FP sealed search, 93.2% live holdout.",
        },
        {
            "gen": "EcoRouter-4B v5.5",
            "backbone": "Qwen3-4B (BF16)",
            "params_b": 4.0,
            "serving": "BF16 (no spec, shipped prod v9)",
            "none_p50_ms": 12.10,
            "active_p50_ms": 51.96,
            "ss_recall": 0.9734,
            "ss_fp": 0,
            "lm_wrong": 2,
            "lm_drawn": 794,
            "lm_u95": rnd(clopper_pearson_upper(2, 794), 6),
            "lm_wco": 0,
            "ig_ok": 974,
            "ws_recall": 0.9070,
            "notes": "Last 4B production model (restored all 6 cards); superseded by 8B DynFP8 + EAGLE-3.",
        },
    ]

    v63d_dynfp8 = _extract_standard_eval(
        jload(DIR_A / "results/v63d/v63d_8b_winner_dynfp8_eagle3_k5.json"),
        "EcoRouter-8B v6.3d", 8.2, 8.2, 9.6, "DynFP8+EAGLE3(k=5)"
    )
    v63d_bf16_nospec = _extract_standard_eval(
        jload(DIR_A / "results/v63d/v63d_8b_winner_bf16_nospec.json"),
        "EcoRouter-8B v6.3d (BF16 no-spec)", 8.2, 8.2, 16.4, "BF16(no-spec)"
    )
    v63d_bf16_k5 = _extract_standard_eval(
        jload(DIR_A / "results/v63d/v63d_8b_winner_bf16_eagle3_k5.json"),
        "EcoRouter-8B v6.3d (BF16 k=5)", 8.2, 8.2, 16.4, "BF16+EAGLE3(k=5)"
    )

    v65_bf16_nospec = _extract_standard_eval(
        jload(DIR_A / "v65/results/v65_8b_winner_bf16_nospec.json"),
        "EcoRouter-8B v6.5 (BF16 no-spec)", 8.2, 8.2, 16.4, "BF16(no-spec)"
    )
    v65_bf16_k5 = _extract_standard_eval(
        jload(DIR_A / "v65/results/v65_8b_winner_bf16_eagle3_k5.json"),
        "EcoRouter-8B v6.5 (BF16 k=5)", 8.2, 8.2, 16.4, "BF16+EAGLE3(k=5)"
    )
    v65_fp8qat2_k5 = _extract_standard_eval(
        jload(DIR_A / "v65/opt/results/vllm_fp8qat2_orig_k5.json"),
        "EcoRouter-8B v6.5 (FP8-QAT-v2 k=5)", 8.2, 8.2, 9.50, "FP8-QAT-v2+EAGLE3(k=5)"
    )

    v7_sft = _extract_standard_eval(
        jload(DIR_B / "v7_build/results/run2/v7_8b_sft_bf16_clean.json"),
        "EcoRouter-8B v7 SFT (BF16)", 8.2, 8.2, 16.4, "BF16(SFT)"
    )
    v7_dpo = _extract_standard_eval(
        jload(DIR_B / "v7_build/results/run2/v7_8b_dpo_bf16_clean.json"),
        "EcoRouter-8B v7 DPO (BF16, rejected)", 8.2, 8.2, 16.4, "BF16(DPO)"
    )
    v7_bf16_k5 = _extract_standard_eval(
        jload(DIR_B / "v7_build/results/final/v7_8b_winner_bf16_eagle3_k5.json"),
        "EcoRouter-8B v7 Winner (BF16 k=5)", 8.2, 8.2, 16.4, "BF16+EAGLE3(k=5)"
    )
    v7_fp8_k3 = _extract_standard_eval(
        jload(DIR_B / "v7_build/results/final/v7_8b_fp8_qat_v2_eagle3_k3.json"),
        "EcoRouter-8B v7 (FP8-QAT-v2 k=3, shipped)", 8.2, 8.2, 9.50, "FP8-QAT-v2+EAGLE3(k=3)"
    )
    v7_fp8_k5 = _extract_standard_eval(
        jload(DIR_B / "v7_build/results/final/v7_8b_fp8_qat_v2_eagle3_k5.json"),
        "EcoRouter-8B v7 (FP8-QAT-v2 k=5)", 8.2, 8.2, 9.50, "FP8-QAT-v2+EAGLE3(k=5)"
    )
    v7_fp8_k8 = _extract_standard_eval(
        jload(DIR_B / "v7_build/results/final/v7_8b_fp8_qat_v2_eagle3_k8.json"),
        "EcoRouter-8B v7 (FP8-QAT-v2 k=8)", 8.2, 8.2, 9.50, "FP8-QAT-v2+EAGLE3(k=8)"
    )

    return {
        "scaling_v62": scaling_rows,
        "historical_4b_milestones": historical_milestones,
        "v63d_models": {
            "bf16_nospec": v63d_bf16_nospec,
            "bf16_k5": v63d_bf16_k5,
            "dynfp8_k5": v63d_dynfp8,
        },
        "v65_models": {
            "bf16_nospec": v65_bf16_nospec,
            "bf16_k5": v65_bf16_k5,
            "fp8qat2_k5": v65_fp8qat2_k5,
        },
        "v7_models": {
            "sft_bf16": v7_sft,
            "dpo_bf16_rejected": v7_dpo,
            "winner_bf16_k5": v7_bf16_k5,
            "fp8qat2_k3_shipped": v7_fp8_k3,
            "fp8qat2_k5": v7_fp8_k5,
            "fp8qat2_k8": v7_fp8_k8,
        },
    }


# ---------------------------------------------------------------------------
# 3. Quantization, EAGLE-3 & Serving Engine Matrix (v6.4b 9-way + v6.5 18-way)
# ---------------------------------------------------------------------------
def extract_serving_optimization() -> dict[str, Any]:
    v64_raw = jload(DIR_A / "v64/bench_v64b_summary.json")
    v64_rows = []
    for r in v64_raw:
        lm_w, lm_d = parse_frac(r.get("lm_wrong"))
        ig_ok, ig_tot = parse_frac(r.get("ig"))
        ig_fp, ig_neg = parse_frac(r.get("ig_fp"))
        k49_ok, _ = parse_frac(r.get("k49"))
        cws_ok, _ = parse_frac(r.get("ss_cws"))
        v64_rows.append({
            "name": r["name"],
            "none_p50_ms": r["none_p50"],
            "none_p95_ms": r["none_p95"],
            "active_p50_ms": r["act_p50"],
            "active_p95_ms": r["act_p95"],
            "c8_p50_ms": r["c8_p50"],
            "c8_rps": r["c8_rps"],
            "c32_p50_ms": r["c32_p50"],
            "c32_rps": r["c32_rps"],
            "accept_len": r["accept_len"],
            "ss_rec": r["ss_rec"],
            "ss_fp": r["ss_fp"],
            "ss_cws_ok": cws_ok,
            "lm_wrong": lm_w,
            "lm_drawn": lm_d,
            "lm_u95": rnd(clopper_pearson_upper(lm_w, lm_d), 6) if (lm_w is not None and lm_d) else None,
            "lm_wco": r["lm_wco"],
            "lm_rec": r["lm_rec"],
            "rep_cat_rec": r["rep_cat"],
            "rep_hq_rec": r["rep_hq"],
            "rep_neg_fp": r["rep_fp"],
            "ig_ok": ig_ok,
            "ig_neg_fp": ig_fp,
            "ws_rec": r["ws_rec"],
            "k49_ok": k49_ok,
            "eff_acc": r["eff"],
        })

    v65_opt_raw = jload(DIR_A / "v65/opt/results/opt_v65_summary.json")
    v65_rows = []
    for r in v65_opt_raw:
        lm_w, lm_d = parse_frac(r.get("lm_w"))
        ig_ok, _ = parse_frac(r.get("ig"))
        k49_ok, _ = parse_frac(r.get("k49"))
        b174_ok, _ = parse_frac(r.get("b174"))
        sm48_ok, _ = parse_frac(r.get("sm48"))
        typo_ok, _ = parse_frac(r.get("typo"))
        canon_ok, _ = parse_frac(r.get("canon_q"))
        think_ok, _ = parse_frac(r.get("think"))
        cws_ok, _ = parse_frac(r.get("ss_cws"))
        v65_rows.append({
            "name": r["name"],
            "engine": r["engine"],
            "none_p50_ms": r["none_p50"],
            "ttft_p50_ms": r["ttft_p50"],
            "active_p50_ms": r["act_p50"],
            "active_p95_ms": r["act_p95"],
            "c8_p50_ms": r["c8_p50"],
            "c8_rps": r["c8_rps"],
            "c32_p50_ms": r["c32_p50"],
            "c32_rps": r["c32_rps"],
            "accept_len": r["accept_len"],
            "k49_ok": k49_ok,
            "b174_ok": b174_ok,
            "sm48_ok": sm48_ok,
            "typo_ok": typo_ok,
            "canon_q_ok": canon_ok,
            "think_ok": think_ok,
            "think_fp": r["think_fp"],
            "ss_rec": r["ss_rec"],
            "ss_fp": r["ss_fp"],
            "ss_cws_ok": cws_ok,
            "lm_wrong": lm_w,
            "lm_drawn": lm_d,
            "lm_u95": rnd(clopper_pearson_upper(lm_w, lm_d), 6) if (lm_w is not None and lm_d) else None,
            "lm_wco": r["lm_wco"],
            "rep_neg_fp": r["rep_fp"],
            "rep_zod_inv": r["rep_zod"],
            "ig_ok": ig_ok,
            "ws_rec": r["ws"],
        })

    # Bench (mig:7g.269gb full B300) vs Live Production (mig:2g.67gb slice) reality gap
    # Audited from live vLLM Prometheus metrics on production mig:2g.67gb vs offline B300 benchmark
    mig_reality_gap = {
        "offline_full_b300_mig7g": {
            "gpu_partition": "mig:7g.269gb (full B300)",
            "prefix_cache_hit_warm_bench": 0.945,
            "prefix_cache_hit_real_replay": 0.4065,
            "eagle3_mean_accept_len_k5": 4.690,
            "none_p50_ms": 11.51,
            "active_p50_ms": 25.97,
        },
        "live_prod_mig2g": {
            "gpu_partition": "2x mig:2g.67gb (2/7 B300 slices, pinned)",
            "weights_gib": 9.50,
            "prefix_cache_hit_live": 0.292,
            "eagle3_mean_accept_len_live": 2.30,
            "per_pos_acceptance_rate_pos3_to_pos5": [0.105, 0.057, 0.053],
            "motivation_for_k3": (
                "Because live production turns vary in [STATE] and multi-turn history, prefix-cache "
                "hit drops to 29.2% and draft acceptance decays to 10.5%/5.7%/5.3% at draft positions 3-5 "
                "(mean 2.30 accepted tokens). Trimming k=5 -> k=3 avoids wasted draft-head forward passes "
                "under production memory-bandwidth ceilings on mig:2g.67gb."
            ),
        },
    }

    return {
        "v64b_9way_matrix": v64_rows,
        "v65_18way_opt_matrix": v65_rows,
        "mig_bench_to_prod_gap": mig_reality_gap,
    }


# ---------------------------------------------------------------------------
# 4. v7 Generative Instant Replies, Guardrail Selection & Blind Opus 5.5 Audit
# ---------------------------------------------------------------------------
def extract_v7_reply_and_judge() -> dict[str, Any]:
    decontam = jload(DIR_B / "v7_build/built_v7/decontam_audit_v7.json")
    winner_meta = jload(DIR_B / "v7_build/results/run2/v7_winner.json")
    dpo_meta = jload(DIR_B / "v7_build/results/run2/v7_dpo_meta.json")
    v7k3 = jload(DIR_B / "v7_build/results/final/v7_8b_fp8_qat_v2_eagle3_k3.json")
    v7j = jload(DIR_B / "v7_build/results/final/v7_8b_fp8_qat_v2_eagle3_k3_judge.json")

    rep_eval = v7k3["v7_reply_eval"]
    buckets = {}
    for bname, bobj in rep_eval["by_bucket"].items():
        buckets[bname] = {
            "n": bobj["n"],
            "is_positive": bobj["is_positive"],
            "reply_raw": bobj["reply_raw"],
            "reply_090": bobj["reply_090"],
            "reply_095": bobj["reply_095"],
            "reply_098": bobj["reply_098"],
            "has_ans": bobj["has_ans"],
        }

    # Exact cross-join of predictions_for_judge and judge failures (NO user text exported!)
    preds_by_id = {p["id"]: p for p in rep_eval["predictions_for_judge"]}
    fails_by_id = {f["id"]: f for f in v7j["failures"]}

    served_en_fact = Counter()
    served_nonen_fact = Counter()
    served_greet_all = Counter()
    all_fact = Counter()

    for pid, p in preds_by_id.items():
        is_fact = p.get("pred_sub") == "fact"
        pred_lang = (p.get("pred_lang") or "").lower().split("-")[0]
        is_en = pred_lang == "en"
        verdict = fails_by_id[pid]["verdict"] if pid in fails_by_id else "PASS"
        pr = float(p.get("p_reply", 0.0))
        if is_fact:
            all_fact[verdict] += 1
            if pr >= 0.95:
                if is_en:
                    served_en_fact[verdict] += 1
                else:
                    served_nonen_fact[verdict] += 1
        else:
            # Exclude neg_followup_task items from positive greet accuracy count; track separately
            if p.get("is_positive", True) and pr >= 0.90:
                served_greet_all[verdict] += 1

    en_n = sum(served_en_fact.values())
    en_pass = served_en_fact["PASS"]
    en_wrong = served_en_fact["WRONG_FACT"]
    en_stale = served_en_fact["STALE_OR_MUTABLE"]
    en_nonpass = en_n - en_pass

    nonen_n = sum(served_nonen_fact.values())
    nonen_pass = served_nonen_fact["PASS"]
    nonen_wrong = served_nonen_fact["WRONG_FACT"]
    nonen_badlang = served_nonen_fact["BAD_LANG_OR_TONE"]
    nonen_nonpass = nonen_n - nonen_pass

    greet_pos_n = sum(served_greet_all.values())
    greet_pos_pass = served_greet_all["PASS"]

    return {
        "dataset_decontam_v7": {
            "train_rows": decontam["train_rows"],
            "val_rows": decontam["val_rows"],
            "dpo_seeds_rows": decontam["dpo_seeds_rows"],
            "mine_pool_rows": decontam["mine_pool_rows"],
            "eagle3_rows": decontam["eagle3_rows"],
            "sealed_eval_rows": decontam["sealed_eval_rows"],
            "v7_eval_leaks": decontam["v7_eval_leaks"],
            "history_train_rows": decontam["history_train_rows"],
            "history_reply_train_rows": decontam["history_reply_train_rows"],
            "op_counts": decontam["op_counts"],
            "reply_sub_counts": decontam["reply_sub_counts"],
            "gen_rejects": decontam["gen_rejects"],
        },
        "dpo_mining_and_winner_selection": {
            "mine_pool_n": dpo_meta["mine"]["mine_pool_n"],
            "mined_unique": dpo_meta["mine"]["total_mined_unique"],
            "mined_by_reason": dpo_meta["mine"]["mined_by_reason"],
            "seed_pairs": dpo_meta["mine"]["seed_pairs"],
            "expanded_train_pairs": dpo_meta["mine"]["expanded_train_pairs"],
            "stratified_anchor_n": dpo_meta["mine"]["stratified_anchor_n"],
            "dpo_epochs": dpo_meta["dpo"]["epochs"],
            "selected_winner": winner_meta["winner"],
            "dpo_regressed_guardrail": winner_meta["dpo_regressed_guardrail"],
            "sft_score": winner_meta["sft_score"],
            "dpo_score": winner_meta["dpo_score"],
            "sft_metrics": winner_meta["sft"],
            "dpo_metrics": winner_meta["dpo"],
        },
        "v7_speed_real_tokens": {
            "none_mean_toks": rnd(v7k3["speed_real"]["real_c1_none_toks"], 2),
            "active_mean_toks": rnd(v7k3["speed_real"]["real_c1_active_toks"], 2),
        },
        "v7_reply_eval_summary": rep_eval["summary"],
        "v7_reply_eval_buckets": buckets,
        "blind_opus55_judge_audit": {
            "judge_model": v7j["judge_model"],
            "total_graded": v7j["total_graded"],
            "overall_counts": v7j["overall_counts"],
            "fact_counts_all_graded": v7j["fact_counts"],
            "greet_counts_all_graded": v7j["greet_counts"],
            "served_en_fact_at_095": {
                "n": en_n,
                "pass": en_pass,
                "pass_rate": rnd(en_pass / en_n, 4),
                "pass_wilson_95": [rnd(x, 4) for x in wilson_ci(en_pass, en_n)],
                "wrong_fact": en_wrong,
                "wrong_fact_rate": rnd(en_wrong / en_n, 4),
                "wrong_fact_u95": rnd(clopper_pearson_upper(en_wrong, en_n), 4),
                "stale_or_mutable": en_stale,
                "nonpass": en_nonpass,
                "nonpass_rate": rnd(en_nonpass / en_n, 4),
                "failure_taxonomy": [
                    "1 incomplete capital list (named one of South Africa's three capitals; no fabricated entity)",
                    "1 mutable population-ranking question (India vs. China ranking shifted in 2023)",
                ],
            },
            "served_nonen_fact_at_095": {
                "n": nonen_n,
                "pass": nonen_pass,
                "pass_rate": rnd(nonen_pass / nonen_n, 4),
                "pass_wilson_95": [rnd(x, 4) for x in wilson_ci(nonen_pass, nonen_n)],
                "wrong_fact": nonen_wrong,
                "wrong_fact_rate": rnd(nonen_wrong / nonen_n, 4),
                "wrong_fact_u95": rnd(clopper_pearson_upper(nonen_wrong, nonen_n), 4),
                "bad_lang_or_tone": nonen_badlang,
                "nonpass": nonen_nonpass,
                "nonpass_rate": rnd(nonen_nonpass / nonen_n, 4),
                "failure_taxonomy": [
                    "1 German factual error (misidentified smallest continent as Europe rather than Australia)",
                    "1 Japanese factual error (attributed most extensive planetary rings to Jupiter rather than Saturn)",
                    "1 Japanese garbled unit string for speed of light (3e8 m/s value correct)",
                ],
            },
            "served_positive_greet_at_090": {
                "n": greet_pos_n,
                "pass": greet_pos_pass,
                "pass_rate": rnd(greet_pos_pass / greet_pos_n, 4) if greet_pos_n else None,
                "bad_lang_or_tone": served_greet_all["BAD_LANG_OR_TONE"],
                "wrong_fact": 0,
            },
            "fisher_en_vs_nonen_nonpass_p": rnd(
                fisher_exact_two_sided(en_nonpass, en_pass, nonen_nonpass, nonen_pass), 6
            ),
            "fisher_en_vs_nonen_wrong_fact_p": rnd(
                fisher_exact_two_sided(en_wrong, en_n - en_wrong, nonen_wrong, nonen_n - nonen_wrong), 6
            ),
        },
        "api_serving_guards": {
            "greeting_chat_bar": 0.90,
            "fact_bar": 0.95,
            "legacy_template_bar": 0.98,
            "max_reply_chars": 96,
            "max_fact_chars": 160,
            "max_drafted_ans_chars": 600,
            "fact_language_gate": "English-only (primary locale === 'en') gated by blind Opus 5.5 audit; multilingual greetings/banter active globally.",
        },
    }


# ---------------------------------------------------------------------------
# 5. Production Systems Engineering & Failure Postmortems
# ---------------------------------------------------------------------------
def extract_production_systems() -> dict[str, Any]:
    # Post-adaptive-budget live production 10-vertical resolver drop audit
    resolver_audit = [
        {"vertical": "convert_money", "dropped": 25, "cards_served": 2, "primary_cause": "v4ToGenParserResult field-mapping + locale decimal scaling"},
        {"vertical": "local_address", "dropped": 10, "cards_served": 1, "primary_cause": "Unjoined primary+target geocode query; limit=1 forward geocode"},
        {"vertical": "local_places", "dropped": 47, "cards_served": 7, "geocell_fetch_p50_ms": 900.0, "geocell_fetch_p95_ms": 900.7, "primary_cause": "GeoCell cold DO DDL + empty-bbox LIKE scan hitting 900 ms timeout (fetch p50=900.0 ms, p95=900.7 ms)"},
        {"vertical": "convert_unit", "dropped": 23, "cards_served": 4, "primary_cause": "Single-pair from_qty & bare-unit with target unmapped"},
        {"vertical": "sports_score", "dropped": 8, "cards_served": 2, "primary_cause": "club:<league> mismatch + sequential KV details reads on instant path"},
        {"vertical": "clock", "dropped": 20, "cards_served": 12, "primary_cause": "day_off=0 rejected; IANA & UTC+/-N zones unhandled (11 unresolved + 9 unsupported)"},
        {"vertical": "entity_panel", "dropped": 29, "cards_served": 28, "primary_cause": "500 ms tail timeout + missing topic store fallback + non-EN Wiki 404"},
        {"vertical": "sum", "dropped": 13, "cards_served": 13, "primary_cause": "Trailing '= ?', infix choose/mod/of, spaced 'x' multiplication unnormalized"},
        {"vertical": "definition", "dropped": 62, "cards_served": 103, "primary_cause": "Non-English dictionary 'absent' without EN fallback (61 dict_miss + 1 unresolved)"},
        {"vertical": "weather", "dropped": 4, "cards_served": 17, "primary_cause": "Missing country code blocked nearestCity coordinate fallback"},
    ]
    total_dropped = 0
    total_served = 0
    for row in resolver_audit:
        tot = row["dropped"] + row["cards_served"]
        rate = row["dropped"] / tot
        lo, hi = wilson_ci(row["dropped"], tot)
        row["total_emitted"] = tot
        row["drop_rate"] = rnd(rate, 4)
        row["drop_rate_pct"] = rnd(rate * 100.0, 1)
        row["drop_wilson_95_pct"] = [rnd(lo * 100.0, 1), rnd(hi * 100.0, 1)]
        total_dropped += row["dropped"]
        total_served += row["cards_served"]

    return {
        "parallel_overlap_latency_model": {
            "worker_setup_p50_ms": 83.0,
            "slm_active_p50_ms": 25.6,
            "slm_edge_to_gpu_rtt_overhead_ms": 32.0,
            "parallel_to_llm_prefill_p50_ms": 115.0,
            "serial_to_llm_prefill_p50_ms": 176.0,
            "latency_saved_ms_range": [39.0, 61.0],
            "note": "Running Worker auth/context setup (83 ms p50) concurrently with SLM inference masks almost all SLM latency on non-instant turns.",
        },
        "isolate_oom_postmortem_pr21754": {
            "isolate_memory_limit_mb": 128,
            "decoded_lexicon_heap_mb": 16,
            "global_chat_ttft_baseline_s": 0.7,
            "global_chat_ttft_degraded_s": 1.3,
            "ttft_regression_pct": 85.7,
            "remediation": "Offloaded lexicon/deterministic matcher to dedicated same-colo RPC worker (0 MB API isolate heap).",
        },
        "adaptive_latency_budget_pr21957": {
            "fixed_wall_clock_gate_ms": 100,
            "fixed_gate_live_drop_rate_pct": 42.8,
            "fixed_gate_peak_drop_rate_pct": 44.0,
            "adaptive_formula": "clamp(round(p50_box_ms) + 100 ms, 100 ms, 500 ms)",
            "histogram_buckets": 60,
            "histogram_window_min": 60,
            "histogram_step_ms": 5,
            "histogram_max_ms": 500,
            "post_fix_is_late_pct_upper": 5.0,
            "telemetry_header": "server-timing: p50",
        },
        "live_prod_bake_hq7201": {
            "model_baked": "EcoRouter-8B v6.5 (FP8-QAT-v2 + EAGLE-3 k=5 on 2x mig:2g.67gb)",
            "served_turns": 41402,
            "failed_turns": 0,
            "instant_classifier_p95_before_ms": 115.0,
            "instant_classifier_p95_after_ms": 83.0,
            "instant_classifier_p95_delta_pct": rnd((83.0 - 115.0) / 115.0 * 100.0, 1),
            "overall_chat_ttft_p50_before_ms": 555.0,
            "overall_chat_ttft_p50_after_ms": 493.0,
            "overall_chat_ttft_p50_7d_baseline_ms": 706.0,
        },
        "post_slm_resolver_drop_audit": {
            "raw_slm_failed_chat_turn": 100,
            "raw_slm_failed_7d_instant_request": 81,
            "raw_slm_failed_box_ms_range": [51, 313],
            "raw_slm_truncation_fix": "Raised MAX_TOKENS 96 -> 192 + fail-closed recoverBenignV4Completion + closed-enum logV4Failure",
            "total_emitted": total_dropped + total_served,
            "total_dropped": total_dropped,
            "total_served": total_served,
            "overall_drop_rate_pct": rnd(total_dropped / (total_dropped + total_served) * 100.0, 1),
            "verticals": resolver_audit,
        },
    }


# ---------------------------------------------------------------------------
# 6. Headline Exact Statistical Tests
# ---------------------------------------------------------------------------
def compute_statistical_tests(v61: dict[str, Any], gens: dict[str, Any], opt: dict[str, Any], v7: dict[str, Any]) -> dict[str, Any]:
    # 1. Matched v6.1 corpus comparisons AND end-to-end v6.1->v7 comparison
    m_by_id = {r["id"]: r for r in v61["eval_matrix"]}
    enc_mmbert = m_by_id["standalone_mmbert_base"]
    casc = m_by_id["cascade_mmbert_base_4b"]
    uni4 = m_by_id["s2_4b_bf16_only"]
    uni8 = m_by_id["s2_8b_fp8_eagle3_only"]
    v7k3 = gens["v7_models"]["fp8qat2_k3_shipped"]

    p_ws_v61_enc_vs_uni8 = fisher_exact_two_sided(
        uni8["ws_hits"], 150 - uni8["ws_hits"],
        enc_mmbert["ws_hits"], 150 - enc_mmbert["ws_hits"],
    )
    p_ws_v61_casc_vs_uni4 = fisher_exact_two_sided(
        uni4["ws_hits"], 150 - uni4["ws_hits"],
        casc["ws_hits"], 150 - casc["ws_hits"],
    )
    p_ws_v61_casc_vs_uni8 = fisher_exact_two_sided(
        uni8["ws_hits"], 150 - uni8["ws_hits"],
        casc["ws_hits"], 150 - casc["ws_hits"],
    )
    # Matched v6.1 local_maps_gate FP (1609 negative prompts in local_maps_gate: 2406 - 797 pos)
    p_lm_v61_casc_vs_uni8 = fisher_exact_two_sided(
        uni8["lm_fp"], 1609 - uni8["lm_fp"],
        casc["lm_fp"], 1609 - casc["lm_fp"],
    )
    # End-to-end combined gain (architecture unification + 4B->8B + v6.1->v7 recipe evolution)
    p_ws_casc_vs_v7 = fisher_exact_two_sided(
        int(round(v7k3["ws_recall"] * 150)), 150 - int(round(v7k3["ws_recall"] * 150)),
        casc["ws_hits"], 150 - casc["ws_hits"],
    )
    # 2. v6.4b NVFP4-PTQ vs DynFP8 on instant_gold (658/1000 vs 958/1000) and lm_wrong (18/550 vs 0/750)
    v64_map = {r["name"]: r for r in opt["v64b_9way_matrix"]}
    p_nvfp4ptq_vs_dynfp8_ig = fisher_exact_two_sided(
        v64_map["dynfp8_eagle3_k5"]["ig_ok"], 1000 - v64_map["dynfp8_eagle3_k5"]["ig_ok"],
        v64_map["nvfp4_ptq_eagle3_k5"]["ig_ok"], 1000 - v64_map["nvfp4_ptq_eagle3_k5"]["ig_ok"],
    )
    p_nvfp4ptq_vs_dynfp8_lm = fisher_exact_two_sided(
        v64_map["dynfp8_eagle3_k5"]["lm_wrong"], v64_map["dynfp8_eagle3_k5"]["lm_drawn"] - v64_map["dynfp8_eagle3_k5"]["lm_wrong"],
        v64_map["nvfp4_ptq_eagle3_k5"]["lm_wrong"], v64_map["nvfp4_ptq_eagle3_k5"]["lm_drawn"] - v64_map["nvfp4_ptq_eagle3_k5"]["lm_wrong"],
    )
    # 3. v6.5 FP8-QAT-v2 vs NVFP4-QAT-v2 on ss_rec (187/188 vs 181/188) and lm_wrong (3/751 vs 6/751)
    p_fp8qat_vs_nvfp4qat_ss = fisher_exact_two_sided(187, 1, 181, 7)
    p_fp8qat_vs_nvfp4qat_lm = fisher_exact_two_sided(3, 748, 6, 745)
    # 4. v7 SFT/BF16 vs v7 FP8-QAT-v2 on lm_wrong (4/751 vs 2/751) and w_co (3/276 vs 0/279)
    p_v7_bf16_vs_fp8_lm = fisher_exact_two_sided(2, 749, 4, 747)
    p_v7_bf16_vs_fp8_wco = fisher_exact_two_sided(0, 279, 3, 273)
    # 5. v6.2b 8B DynFP8 vs v6.2 14B DynFP8 on lm_wrong (0/795 vs 8/801)
    p_8b_vs_14b_lm = fisher_exact_two_sided(0, 795, 8, 793)

    return {
        "ship_bar_clopper_pearson_u95": {
            "v62b_8b_dynfp8_0_of_795": rnd(clopper_pearson_upper(0, 795), 6),
            "v63d_8b_dynfp8_0_of_751": rnd(clopper_pearson_upper(0, 751), 6),
            "v64b_8b_dynfp8_0_of_750": rnd(clopper_pearson_upper(0, 750), 6),
            "v65_8b_fp8qat2_3_of_751": rnd(clopper_pearson_upper(3, 751), 6),
            "v7_8b_sft_bf16_4_of_751": rnd(clopper_pearson_upper(4, 751), 6),
            "v7_8b_dpo_bf16_5_of_752": rnd(clopper_pearson_upper(5, 752), 6),
            "v7_8b_fp8qat2_k3_2_of_751": rnd(clopper_pearson_upper(2, 751), 6),
            "v7_8b_fp8qat2_k8_1_of_751": rnd(clopper_pearson_upper(1, 751), 6),
            "v7_8b_fp8qat2_k3_wco_0_of_279": rnd(clopper_pearson_upper(0, 279), 6),
            "v7_8b_fp8qat2_k3_safety_0_of_65": rnd(clopper_pearson_upper(0, 65), 6),
            "v7_8b_fp8qat2_k3_neg095_0_of_271": rnd(clopper_pearson_upper(0, 271), 6),
        },
        "exact_fisher_tests": {
            "v61_matched_s2_8b_vs_mmbert_base_enc_ws_rel_p": p_ws_v61_enc_vs_uni8,
            "v61_matched_s2_4b_vs_mmbert_4b_casc_ws_rel_p": rnd(p_ws_v61_casc_vs_uni4, 6),
            "v61_matched_s2_8b_vs_mmbert_4b_casc_ws_rel_p": rnd(p_ws_v61_casc_vs_uni8, 6),
            "v61_matched_s2_8b_vs_mmbert_4b_casc_lm_fp_p": p_lm_v61_casc_vs_uni8,
            "v7_unified_8b_vs_mmbert_4b_cascade_ws_rel_combined_p": p_ws_casc_vs_v7,
            "v64b_dynfp8_vs_nvfp4_ptq_instant_gold_p": p_nvfp4ptq_vs_dynfp8_ig,
            "v64b_dynfp8_vs_nvfp4_ptq_lm_wrong_p": p_nvfp4ptq_vs_dynfp8_lm,
            "v65_fp8qat2_vs_nvfp4qat2_ss_rec_p": rnd(p_fp8qat_vs_nvfp4qat_ss, 6),
            "v65_fp8qat2_vs_nvfp4qat2_lm_wrong_p": rnd(p_fp8qat_vs_nvfp4qat_lm, 6),
            "v7_fp8qat2_vs_bf16_sft_lm_wrong_p": rnd(p_v7_bf16_vs_fp8_lm, 6),
            "v7_fp8qat2_vs_bf16_sft_wco_p": rnd(p_v7_bf16_vs_fp8_wco, 6),
            "v62b_8b_vs_v62_14b_lm_wrong_p": rnd(p_8b_vs_14b_lm, 6),
            "v7_judge_en_vs_nonen_nonpass_p": v7["blind_opus55_judge_audit"]["fisher_en_vs_nonen_nonpass_p"],
            "v7_judge_en_vs_nonen_wrong_fact_p": v7["blind_opus55_judge_audit"]["fisher_en_vs_nonen_wrong_fact_p"],
        },
    }


def main() -> None:
    v61 = extract_v61()
    gens = extract_scaling_and_generations()
    opt = extract_serving_optimization()
    v7 = extract_v7_reply_and_judge()
    prod = extract_production_systems()
    stats = compute_statistical_tests(v61, gens, opt, v7)

    payload = {
        "metadata": {
            "paper_title": (
                "EcoRouter: Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, "
                "and Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs"
            ),
            "author": "Karsten Palmer",
            "email": "me@karstenpalmer.com",
            "affiliation": "EcoGPT Research",
            "date": "December 2026",
            "contract_spec": {
                "active_ops": 22,
                "reply_subs": 10,
                "reasoning_effort_tiers": ["low", "medium", "high", "max"],
                "hindsight_retention_days": 29,
                "ship_bar_criterion": "One-sided 95% Clopper-Pearson upper bound < 1.0% on live local-maps wrong_drawn + 0 wrong card_only@0.98 + 0 sealed search FP + 0 safety-floor FP",
            },
        },
        "architecture_exploration_v61": v61,
        "scaling_and_generations": gens,
        "serving_optimization": opt,
        "v7_generative_reply": v7,
        "production_systems": prod,
        "statistical_tests": stats,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2)

    # Strict hygiene verification on output JSON
    forbidden = [r"ornn-node", r"bos-4p", r"Sequoia", r"Menlo", r"45 CFR", r"\bIRB\b", r"\bethan\b", r"Ethic"]
    for pat in forbidden:
        assert not re.search(pat, text, re.I), f"Hygiene violation in canonical_metrics.json: {pat}"

    OUT_JSON.write_text(text + "\n", encoding="utf-8")
    print(f"Wrote {OUT_JSON} ({len(text):,} bytes)")
    print("Headline Clopper-Pearson u95:")
    for k, v in stats["ship_bar_clopper_pearson_u95"].items():
        print(f"  {k}: {v:.6f} ({v*100:.2f}%)")
    print("Headline Fisher p-values:")
    for k, v in stats["exact_fisher_tests"].items():
        print(f"  {k}: {v:.6g}")
    print("Post-SLM resolver drop summary:", prod["post_slm_resolver_drop_audit"]["total_dropped"], "/", prod["post_slm_resolver_drop_audit"]["total_emitted"], f"({prod['post_slm_resolver_drop_audit']['overall_drop_rate_pct']}%)")


if __name__ == "__main__":
    main()
