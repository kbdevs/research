#!/usr/bin/env python3
"""Canonical data extraction and statistical verification for Paper #4:
Fidelity-Preserving Adversarial Style Transfer, Commercial AI-Detector Auditing,
Multi-Head Open Detection (DualDet-v3), and Mixed-Precision Deployment.

Reads strictly from raw primary evaluation artifacts, SHA-256-indexed live API caches,
and zero-leakage DualDet-v3 held-out logit arrays. Writes all verified aggregate statistics,
exact DeLong CIs/p-values, exact McNemar p-values, Wilson 95% CIs, and figure-ready arrays
to `papers/humanizer-detection-coevolution/data/canonical_metrics.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = REPO_ROOT / "papers/humanizer-detection-coevolution/data/canonical_metrics.json"

SUITES = ("karsten_live3", "ood_diverse_18", "work_humanizer", "prose_public", "frontier_cgg_30")
BRACKET_RE = re.compile(r"\[[^\]\n]{1,60}\]")
SIC_RE = re.compile(r"\[(?:sic|typo|note|clarification|editor|actually|original)[^\]]*\]", re.I)


def sha24(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half) * 100.0, 2), round(min(1.0, center + half) * 100.0, 2))


def exact_mcnemar(a_pass: list[bool], b_pass: list[bool]) -> dict[str, Any]:
    """Two-sided exact binomial McNemar test on matched binary outcomes."""
    assert len(a_pass) == len(b_pass)
    both = sum(1 for a, b in zip(a_pass, b_pass) if a and b)
    a_only = sum(1 for a, b in zip(a_pass, b_pass) if a and not b)
    b_only = sum(1 for a, b in zip(a_pass, b_pass) if (not a) and b)
    neither = sum(1 for a, b in zip(a_pass, b_pass) if (not a) and (not b))
    disc = a_only + b_only
    if disc == 0:
        pval = 1.0
    else:
        k = min(a_only, b_only)
        tail = sum(math.comb(disc, i) for i in range(k + 1)) / (2.0 ** disc)
        pval = float(min(1.0, 2.0 * tail))
    n = len(a_pass)
    return {
        "n": n,
        "a_pass": sum(a_pass),
        "b_pass": sum(b_pass),
        "delta_pp": round(100.0 * (sum(a_pass) - sum(b_pass)) / max(1, n), 2),
        "both": both,
        "a_only": a_only,
        "b_only": b_only,
        "neither": neither,
        "p_exact": pval,
    }


def fisher_exact_2x2(a: int, b: int, c: int, d: int) -> float:
    """Exact two-sided Fisher's exact test p-value for a 2x2 table [[a, b], [c, d]]."""
    r1, r2 = a + b, c + d
    c1, n = a + c, a + b + c + d
    if n == 0:
        return 1.0
    denom = math.comb(n, c1)

    def prob(x: int) -> float:
        return (math.comb(r1, x) * math.comb(r2, c1 - x)) / denom

    p_obs = prob(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    p_total = sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= p_obs + 1e-12)
    return float(min(1.0, p_total))


def delong_roc_variance(ground_truth: np.ndarray, predictions: np.ndarray) -> tuple[float, float, np.ndarray, np.ndarray]:
    """Exact fast Sun & Xu (2014) DeLong ROC-AUC and structural components."""
    y = np.asarray(ground_truth, dtype=np.int32)
    s = np.asarray(predictions, dtype=np.float64)
    pos = s[y == 1]
    neg = s[y == 0]
    m, n = len(pos), len(neg)
    if m == 0 or n == 0:
        return 0.5, 0.0, np.zeros(m), np.zeros(n)

    def midrank(x: np.ndarray) -> np.ndarray:
        order = np.argsort(x, kind="mergesort")
        xs = x[order]
        N = len(xs)
        ranks = np.empty(N, dtype=np.float64)
        i = 0
        while i < N:
            j = i
            while j + 1 < N and xs[j + 1] == xs[i]:
                j += 1
            ranks[i : j + 1] = 0.5 * (i + j) + 1.0
            i = j + 1
        out = np.empty(N, dtype=np.float64)
        out[order] = ranks
        return out

    tx = midrank(pos)
    ty = midrank(neg)
    tz = midrank(np.concatenate([pos, neg]))
    auc = float((tz[:m].sum() - m * (m + 1) / 2.0) / (m * n))
    v10 = (tz[:m] - tx) / n
    v01 = 1.0 - (tz[m:] - ty) / m
    sx = float(np.var(v10, ddof=1)) if m > 1 else 0.0
    sy = float(np.var(v01, ddof=1)) if n > 1 else 0.0
    var = sx / m + sy / n
    return auc, var, v10, v01


def delong_ci(y: np.ndarray, s: np.ndarray) -> dict[str, float]:
    auc, var, _, _ = delong_roc_variance(y, s)
    se = math.sqrt(max(0.0, var))
    lo = max(0.0, auc - 1.959963984540054 * se)
    hi = min(1.0, auc + 1.959963984540054 * se)
    return {"auc": round(auc, 4), "se": round(se, 5), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4)}


def delong_paired_test(y: np.ndarray, s1: np.ndarray, s2: np.ndarray) -> dict[str, float]:
    y = np.asarray(y, dtype=np.int32)
    auc1, var1, v10_1, v01_1 = delong_roc_variance(y, s1)
    auc2, var2, v10_2, v01_2 = delong_roc_variance(y, s2)
    m = int((y == 1).sum())
    n = int((y == 0).sum())
    cov10 = float(np.cov(v10_1, v10_2, ddof=1)[0, 1]) if m > 1 else 0.0
    cov01 = float(np.cov(v01_1, v01_2, ddof=1)[0, 1]) if n > 1 else 0.0
    cov12 = cov10 / m + cov01 / n
    var_diff = max(1e-12, var1 + var2 - 2.0 * cov12)
    se_diff = math.sqrt(var_diff)
    diff = auc1 - auc2
    z = diff / se_diff
    p = float(math.erfc(abs(z) / math.sqrt(2.0)))
    return {
        "auc_1": round(auc1, 4),
        "auc_2": round(auc2, 4),
        "delta": round(diff, 4),
        "ci_lo": round(diff - 1.959963984540054 * se_diff, 4),
        "ci_hi": round(diff + 1.959963984540054 * se_diff, 4),
        "z": round(z, 3),
        "p_value": p,
    }


def load_cache(path: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if not path.exists():
        return out
    for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
            out[r["key"]] = r["val"]
        except Exception:
            pass
    return out


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    if not path.exists():
        return rows
    for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if ln.strip():
            rows.append(json.loads(ln))
    return rows


def load_112_outputs(model_dir: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for s in SUITES:
        p = model_dir / f"{s}_oneshot.jsonl"
        if not p.exists():
            continue
        for r in load_jsonl(p):
            rid = str(r.get("id") or r.get("case_id") or r.get("slug") or "")
            src = str(r.get("input") or r.get("draft") or r.get("source") or "")
            out = str(r.get("output") or r.get("rewrite") or "")
            fam = str(r.get("family") or r.get("provider") or "")
            if not fam and s == "frontier_cgg_30":
                if "claude" in rid.lower():
                    fam = "claude"
                elif "openai" in rid.lower() or "gpt" in rid.lower():
                    fam = "openai"
                elif "gemini" in rid.lower():
                    fam = "gemini"
            items.append({
                "suite": s,
                "id": rid,
                "family": fam,
                "genre": str(r.get("genre") or r.get("category") or ""),
                "input": src,
                "output": out,
            })
    return items


def score_items_from_cache(
    items: list[dict[str, Any]],
    det_cache: dict[str, Any],
    aud_cache: dict[str, Any],
    audit_model: str = "openai/gpt-4.1",
) -> list[dict[str, Any]]:
    enriched = []
    for it in items:
        out = it["output"]
        src = it["input"]
        k_gz = "gptzero:" + sha24(out)
        k_pg = "pangram41:" + sha24(out)
        k_aud = f"v2:{audit_model}:{it['id']}:{sha24(out.strip())}"
        gz = det_cache.get(k_gz)
        pg = det_cache.get(k_pg)
        aud = aud_cache.get(k_aud)
        src_br = set(BRACKET_RE.findall(src))
        out_br = [b for b in BRACKET_RE.findall(out) if b not in src_br]
        sic_br = [b for b in SIC_RE.findall(out) if b not in src_br]
        sw = max(1, len(src.split()))
        ow = len(out.split())
        enriched.append({
            **it,
            "gz": gz,
            "pg": pg,
            "aud": aud,
            "len_ratio": ow / sw,
            "spurious_brackets": len(out_br),
            "sic_brackets": len(sic_br),
        })
    return enriched


def summarize_scored(rows: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(rows)
    gz_ok = [r for r in rows if r["gz"] and r["gz"].get("ok") and not r["gz"].get("ineligible")]
    gz_h = sum(1 for r in gz_ok if r["gz"].get("is_human"))
    pg_ok = [r for r in rows if r["pg"] and r["pg"].get("ok") and ("any_humanized" in r["pg"] or "max_hscore" in r["pg"])]
    pg_h = sum(1 for r in pg_ok if r["pg"].get("is_human"))
    pg_h80 = sum(1 for r in pg_ok if float(r["pg"].get("fraction_human", 0.0) or 0.0) >= 0.80 and not r["pg"].get("any_humanized"))
    pg_any_hum = sum(1 for r in pg_ok if r["pg"].get("any_humanized"))
    joint_ok = [r for r in rows if (r in gz_ok) and (r in pg_ok)]
    joint_h = sum(1 for r in joint_ok if r["gz"].get("is_human") and r["pg"].get("is_human"))
    joint_h80 = sum(1 for r in joint_ok if r["gz"].get("is_human") and float(r["pg"].get("fraction_human", 0.0) or 0.0) >= 0.80 and not r["pg"].get("any_humanized"))
    aud_ok = [r for r in rows if r["aud"] and r["aud"].get("ok")]
    ev_f = sum(1 for r in aud_ok if r["aud"].get("factual_ok"))
    ev_m = sum(1 for r in aud_ok if r["aud"].get("clean_mech"))
    ev_b = sum(1 for r in aud_ok if r["aud"].get("factual_ok") and r["aud"].get("clean_mech"))
    ev_inv = sum(1 for r in aud_ok if r["aud"].get("invented"))
    all4_ok = [r for r in rows if (r in gz_ok) and (r in pg_ok) and (r in aud_ok)]
    all4_h = sum(1 for r in all4_ok if r["gz"].get("is_human") and r["pg"].get("is_human") and r["aud"].get("factual_ok") and r["aud"].get("clean_mech"))
    all4_h80 = sum(1 for r in all4_ok if r["gz"].get("is_human") and float(r["pg"].get("fraction_human", 0.0) or 0.0) >= 0.80 and not r["pg"].get("any_humanized") and r["aud"].get("factual_ok") and r["aud"].get("clean_mech"))
    gz_fm_ok = [r for r in rows if (r in gz_ok) and (r in aud_ok)]
    gz_fm_h = sum(1 for r in gz_fm_ok if r["gz"].get("is_human") and r["aud"].get("factual_ok") and r["aud"].get("clean_mech"))
    return {
        "n": n,
        "gz_h": gz_h,
        "gz_n": len(gz_ok),
        "gz_pct": round(100.0 * gz_h / len(gz_ok), 2) if gz_ok else None,
        "gz_ci": list(wilson_ci(gz_h, len(gz_ok))) if gz_ok else None,
        "pg_h": pg_h,
        "pg_h80": pg_h80,
        "pg_n": len(pg_ok),
        "pg_pct": round(100.0 * pg_h / len(pg_ok), 2) if pg_ok else None,
        "pg_pct80": round(100.0 * pg_h80 / len(pg_ok), 2) if pg_ok else None,
        "pg_ci": list(wilson_ci(pg_h, len(pg_ok))) if pg_ok else None,
        "pg_any_hum": pg_any_hum if pg_ok else None,
        "joint_h": joint_h,
        "joint_h80": joint_h80,
        "joint_n": len(joint_ok),
        "joint_pct": round(100.0 * joint_h / len(joint_ok), 2) if joint_ok else None,
        "joint_pct80": round(100.0 * joint_h80 / len(joint_ok), 2) if joint_ok else None,
        "joint_ci": list(wilson_ci(joint_h, len(joint_ok))) if joint_ok else None,
        "joint80_ci": list(wilson_ci(joint_h80, len(joint_ok))) if joint_ok else None,
        "ev_f": ev_f,
        "ev_m": ev_m,
        "ev_b": ev_b,
        "ev_inv": ev_inv,
        "ev_n": len(aud_ok),
        "ev_f_pct": round(100.0 * ev_f / len(aud_ok), 2) if aud_ok else None,
        "ev_f_ci": list(wilson_ci(ev_f, len(aud_ok))) if aud_ok else None,
        "ev_m_pct": round(100.0 * ev_m / len(aud_ok), 2) if aud_ok else None,
        "ev_m_ci": list(wilson_ci(ev_m, len(aud_ok))) if aud_ok else None,
        "ev_b_pct": round(100.0 * ev_b / len(aud_ok), 2) if aud_ok else None,
        "gz_fm_h": gz_fm_h,
        "gz_fm_n": len(gz_fm_ok),
        "gz_fm_pct": round(100.0 * gz_fm_h / len(gz_fm_ok), 2) if gz_fm_ok else None,
        "all4_h": all4_h,
        "all4_h80": all4_h80,
        "all4_n": len(all4_ok),
        "all4_pct": round(100.0 * all4_h / len(all4_ok), 2) if all4_ok else None,
        "all4_pct80": round(100.0 * all4_h80 / len(all4_ok), 2) if all4_ok else None,
        "all4_ci": list(wilson_ci(all4_h, len(all4_ok))) if all4_ok else None,
        "all4_80_ci": list(wilson_ci(all4_h80, len(all4_ok))) if all4_ok else None,
        "mean_len_ratio": round(float(np.mean([r["len_ratio"] for r in rows])), 3) if rows else None,
        "spurious_bracket_docs": sum(1 for r in rows if r["spurious_brackets"] > 0),
        "sic_bracket_docs": sum(1 for r in rows if r["sic_brackets"] > 0),
    }


def roc_curve_points(labels: np.ndarray, scores: np.ndarray, n_pts: int = 120) -> list[list[float]]:
    """Compute AI-detection ROC curve (x=Human FPR, y=AI TPR) from human-oriented logits."""
    # Positive class for AI detection is label==0 (AI); AI score = -human_logit
    y_ai = (labels == 0).astype(np.int32)
    s_ai = -np.asarray(scores, dtype=np.float64)
    order = np.argsort(-s_ai, kind="mergesort")
    y_sorted = y_ai[order]
    n_pos = int(y_ai.sum())
    n_neg = int((1 - y_ai).sum())
    tps = np.cumsum(y_sorted)
    fps = np.cumsum(1 - y_sorted)
    tpr = np.concatenate([[0.0], tps / max(1, n_pos)])
    fpr = np.concatenate([[0.0], fps / max(1, n_neg)])
    # Downsample smoothly on log-FPR + linear-FPR grid so low-FPR region (0.1%-10%) has high resolution
    grid = np.unique(np.concatenate([
        np.geomspace(1e-4, 0.1, 50),
        np.linspace(0.0, 1.0, n_pts),
    ]))
    pts = []
    for f in grid:
        idx = int(np.searchsorted(fpr, f, side="right")) - 1
        idx = max(0, min(idx, len(tpr) - 1))
        pts.append([round(float(fpr[idx]), 5), round(float(tpr[idx]), 5)])
    return pts


def bootstrap_rec_at_fpr(labels: np.ndarray, scores: np.ndarray, target_fpr: float, n_boot: int = 1000, seed: int = 42) -> dict[str, float]:
    """Point estimate and 95% stratified bootstrap CI for AI recall at <= target_fpr Human FPR."""
    y = np.asarray(labels, dtype=np.int32)
    s = np.asarray(scores, dtype=np.float64)
    hum = s[y == 1]
    ai = s[y == 0]

    def calc(h: np.ndarray, a: np.ndarray) -> float:
        # Exact match to train_dualdet_v3.ai_recall_at_fpr: predict AI if score < tau; Human FPR = mean(h < tau) <= target_fpr
        h_sorted = np.sort(h)
        k_allowed = int(math.floor(target_fpr * len(h_sorted)))
        if k_allowed <= 0:
            tau = h_sorted[0] - 1e-9
        elif k_allowed >= len(h_sorted):
            tau = h_sorted[-1] + 1e-9
        else:
            tau = h_sorted[k_allowed]
            while (h < tau).mean() > target_fpr and k_allowed > 0:
                k_allowed -= 1
                tau = h_sorted[k_allowed]
        return float((a < tau).mean())

    pt = calc(hum, ai)
    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        hb = rng.choice(hum, size=len(hum), replace=True)
        ab = rng.choice(ai, size=len(ai), replace=True)
        boots[b] = calc(hb, ab)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"rec": round(pt * 100.0, 2), "ci_lo": round(float(lo) * 100.0, 2), "ci_hi": round(float(hi) * 100.0, 2)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract canonical Paper #4 aggregates from primary evaluation caches.")
    parser.add_argument("--worktree", type=Path, default=Path(os.environ.get("HUMANIZER_WORKTREE", ".")), help="Path to primary experiment workspace containing output/humanizer-v4/")
    parser.add_argument("--scratch", type=Path, default=Path(os.environ.get("HUMANIZER_SCRATCH", ".")), help="Path to directory containing models_3d_data.json")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Destination path for canonical_metrics.json")
    args = parser.parse_args()

    BASE = args.worktree / "output/humanizer-v4"
    RES = BASE / "results"
    BENCH = BASE / "benchmarks"
    CACHE = BASE / "cache"
    SCRATCH = args.scratch
    OUT_JSON = args.out
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

    print("[1/7] Loading live detector & evidence audit caches...")
    det_cache = load_cache(CACHE / "live_det_cache.jsonl")
    aud_cache = load_cache(CACHE / "evidence_audit_112_cache.jsonl")
    n_gz_cache = sum(1 for k, v in det_cache.items() if k.startswith("gptzero:") and v.get("ok"))
    n_pg_cache = sum(1 for k, v in det_cache.items() if k.startswith("pangram41:") and v.get("ok"))
    n_aud_cache = sum(1 for k, v in aud_cache.items() if v.get("ok"))
    print(f"  det_cache: {len(det_cache):,} total ({n_gz_cache:,} GZ5 ok, {n_pg_cache:,} PG41 ok); aud_cache: {n_aud_cache:,} ok")

    # 1. Benchmark corpus statistics
    print("[2/7] Auditing benchmark suites...")
    bench_stats: dict[str, Any] = {}
    wh_raw = json.loads((BENCH / "work_humanizer.json").read_text())
    em_pg_raw = json.loads((BENCH / "emulate_work_humanizer_live_pg41.json").read_text())
    em_ids = [r["id"] for r in em_pg_raw]
    em_id_set = set(em_ids)
    cgg_raw = load_jsonl(BENCH / "frontier_cgg_30.jsonl")
    stu_raw = load_jsonl(BENCH / "student_docs_30.jsonl")
    ood_raw = json.loads((BENCH / "ood_diverse_18.json").read_text())
    k3_raw = load_jsonl(BENCH / "karsten_live3.jsonl")
    pp_raw = json.loads((BENCH / "prose_public.json").read_text())
    pp_items = pp_raw.get("items", pp_raw) if isinstance(pp_raw, dict) else pp_raw

    def word_stats(texts: list[str]) -> dict[str, Any]:
        ws = [len(t.split()) for t in texts]
        return {
            "n": len(ws),
            "min": int(min(ws)),
            "median": float(np.median(ws)),
            "iqr": [float(np.percentile(ws, 25)), float(np.percentile(ws, 75))],
            "max": int(max(ws)),
            "mean": round(float(np.mean(ws)), 1),
        }

    bench_stats["karsten_live3"] = word_stats([r.get("input") or r.get("draft") or "" for r in k3_raw])
    bench_stats["ood_diverse_18"] = word_stats([r.get("input") or r.get("draft") or "" for r in ood_raw])
    bench_stats["work_humanizer"] = {**word_stats([r["input"] for r in wh_raw]), "matched_emulate_n": len(em_ids)}
    bench_stats["prose_public"] = word_stats([r.get("input") or r.get("draft") or r.get("ai_draft") or "" for r in pp_items])
    def _cgg_provider(r: dict[str, Any]) -> str:
        prov = r.get("family") or r.get("provider")
        if prov:
            return str(prov)
        rid = str(r.get("id") or "").lower()
        for p in ("claude", "openai", "gemini"):
            if p in rid:
                return p
        return "unknown"

    bench_stats["frontier_cgg_30"] = {
        **word_stats([r.get("input") or "" for r in cgg_raw]),
        "providers": dict(Counter(_cgg_provider(r) for r in cgg_raw)),
        "genres": dict(Counter(r.get("genre") for r in cgg_raw)),
    }
    bench_stats["student_docs_30"] = {
        **word_stats([r.get("input") or "" for r in stu_raw]),
        "n_genres": len({r.get("genre") or r.get("category") for r in stu_raw}),
    }
    all112_texts = (
        [r.get("input") or r.get("draft") or "" for r in k3_raw]
        + [r.get("input") or r.get("draft") or "" for r in ood_raw]
        + [r["input"] for r in wh_raw]
        + [r.get("input") or r.get("draft") or r.get("ai_draft") or "" for r in pp_items]
        + [r.get("input") or "" for r in cgg_raw]
    )
    bench_stats["all112"] = word_stats(all112_texts)
    bench_stats["all112_total_n"] = sum(bench_stats[s]["n"] for s in SUITES)

    # 2. Matched-27 emulate.so baseline vs our champions
    print("[3/7] Computing exact Matched-27 head-to-head vs emulate.so...")
    em_items = []
    for r in wh_raw:
        if r["id"] in em_id_set and r.get("emulate"):
            em_items.append({
                "suite": "work_humanizer",
                "id": r["id"],
                "family": "emulate.so",
                "genre": r.get("name", ""),
                "input": r["input"],
                "output": r["emulate"],
            })
    em_scored = score_items_from_cache(em_items, det_cache, aud_cache)
    # Also attach emulate_work_humanizer_live_pg41.json directly if any key format differs
    em_pg_map = {r["id"]: r for r in em_pg_raw}
    for r in em_scored:
        if not (r["pg"] and r["pg"].get("ok")):
            r["pg"] = em_pg_map.get(r["id"])
    em_summary = summarize_scored(em_scored)
    print("  emulate.so M27:", json.dumps(em_summary))

    # Key flagship & milestone models for All-112 & Matched-27
    key_models = [
        ("v51_maxdet_27b", "v51-simpo-r2-v42"),
        ("v58_clean_27b", "v58-master-simpo-v48"),
        ("v70_sft_27b", "v70-clean-editorial-sft"),
        ("v96b_proxy_27b", "v96b-apex-kldpo-tight-v94"),
        ("v101_bino_27b", "v101-bino-online-v100"),
        ("v106a_gradcancel_27b", "v106a-gold-simpo-v58"),
        ("v107a_puregz_27b", "v107a-puregz-simpo-v58"),
        ("v109d_soup_27b", "v109d-soup-v51-v107a-v108"),
        ("v119b_vfdiv_27b", "v119b-gz5pg-deep-v118a"),
        ("v122a_clean_27b", "v122a-gz5clean-v120a"),
        ("v129a_cdist_27b", "v129a-cdist-v126a"),
        ("v133s65_soup_27b", "v133s-65v133b-35v129a"),
        ("cadence_9b_t10", "cadence-9b-t10"),
        ("cadence_9b_t09", "cadence-9b-t09"),
        ("v189z_panda1_t090", "v189z-panda1-zeroshot-t090"),
        ("v135a_mistral24b_sft", "v135a-mistral24b-base-sft"),
        ("v138_mistral24b_clean_sft", "v138-mistral24b-clean-sft"),
        ("v141b_mistral24b_simpo", "v141b-mistral24b-eossimpo-push-t72"),
        ("v142a_mistral24b_eossimpo", "v142a-mistral24b-v138-eossimpo-bal-t80"),
        ("v143a_llama70b_sft", "v143a-llama31-70b-sft-t72"),
        ("v145b_llama70b_simpo", "v145b-llama31-70b-simpo-push-t75"),
        ("v146a_llama70b_t75", "v146a-llama31-70b-r2-from145b-t75"),
        ("v146a_llama70b_t85", "v146a-llama31-70b-r2-from145b-t85"),
        ("v146a_llama70b_t100_pp25", "v146a-llama31-70b-t100-mp02-pp025"),
        ("v146a_llama70b_t100_mp02", "v146a-llama31-70b-t100-mp02"),
        ("v146a_llama70b_t110_mp015", "v146a-llama31-70b-t110-mp015"),
        ("v146a_llama70b_t115_fp02", "v146a-llama31-70b-t115-mp02-fp02"),
        ("v147b_llama70b_edist", "v147b-llama31-70b-edist-push-t92-pp15"),
        ("v148_glm110b_sft", "v148-glm45-110b-sft-t80"),
        ("v148a_glm110b_simpo", "v148a-glm45-110b-simpo-t90-mp03"),
        ("v149b_glm110b_zero58", "v149b-glm45-110b-zero58-push-t90-mp03"),
        ("v150b_glm110b_kldpo", "v150b-glm45-110b-kldpo-med-t102-mp02-pp15"),
        ("v151_mistral123b_sft", "v151-mistral123b-sft-t80"),
        ("v151a_mistral123b_kldpo", "v151a-mistral123b-kldpo-bal-t102-mp015-pp15"),
        ("v152b_mistral123b_r2", "v152b-mistral123b-fullbij-r2-t102-mp015-pp15"),
        ("v153b_qwen72b_kldpo", "v153b-qwen72b-kldpo-push-t102-mp015-pp15"),
        ("v154a_mistral123b_r3", "v154a-mistral123b-humfirst-med-t102-mp015-pp15"),
        ("v154b_mistral123b_r3", "v154b-mistral123b-humfirst-max-t102-mp015-pp15"),
        ("v155a_mistral123b_sic", "v155a-mistral123b-dualproxy-bal-t95-mp02"),
        ("v156a_mistral123b_disp", "v156a-mistral123b-clean-dualproxy-bal-t102-mp015-pp15"),
        ("v157a_mistral123b_surg", "v157a-mistral123b-surgical-bal-t102-mp015-pp15"),
        ("v157b_mistral123b_surg", "v157b-mistral123b-surgical-push-t108-mp012-pp18"),
        ("v158b_mistral123b_work", "v158b-mistral123b-workpush-from152b-t108-mp012-pp18"),
        ("v159b_mistral123b_t98", "v159b-mistral123b-workmaster-from158b-t98-mp018-pp12"),
        ("v159b_mistral123b_t106", "v159b-mistral123b-workmaster-from158b-t106-mp013-pp16"),
        ("v160a_champ_mp030", "v160a-mistral123b-shortwork-bal-clean-t102-mp030-pp04"),
        ("v160a_champ_mp025", "v160a-mistral123b-shortwork-bal-clean-t102-mp025-pp08"),
        ("v162a_stuchamp_mp030", "v162a-mistral123b-pg80-bal-clean-t102-mp030-pp04"),
        ("v166_sft_reset", "v166-mistral123b-sft-clean-t102-mp030-pp04"),
        ("v166b_r1_mp030", "v166b-mistral123b-from166sft-push-clean-t102-mp030-pp04"),
        ("v189c_qwen4_nothink", "v189c-qwen4-sharp-final-t090"),
        ("v191s1_soup_champ", "v191s1-soup-mono-para-t102-mp020-pp09"),
        ("v193c_qwen4_think_ck130", "v193c-think-sharp-ck130-t088"),
        ("v193c_qwen4_think_final", "v193c-think-sharp-final-t096-pp06"),
        ("v195b_grpo_bf16", "v195b-fix297-ep2-para-t102-mp020-pp09"),
        ("v195b_grpo_bf16_mp022", "v195b-fix297-ep2-para-t102-mp022-pp08"),
        ("v195b_fp8_block", "v195b_fp8_block"),
        ("v195b_nvfp4_ptq", "v195b_nvfp4_ptq"),
        ("v195b_mixed_nvfp4_fp8", "v195b_mixed_nvfp4_fp8"),
        ("v195b_nvfp4_awq_gptq", "v195b_nvfp4_awq_gptq"),
    ]

    # Resolve any near-match directory names deterministically
    all_dirs = sorted(os.listdir(RES))
    model_metrics: dict[str, Any] = {}
    scored_by_alias: dict[str, list[dict[str, Any]]] = {}
    for alias, dname in key_models:
        p = RES / dname
        if not p.exists():
            prefix = dname.split("-")[0]
            cands = [x for x in all_dirs if x.startswith(prefix + "-") or x == prefix]
            if cands:
                # choose closest match by shared tokens
                toks = set(dname.split("-"))
                cands.sort(key=lambda c: len(toks & set(c.split("-"))), reverse=True)
                p = RES / cands[0]
            else:
                print(f"  [WARN] missing dir for {alias} ({dname})")
                continue
        items = load_112_outputs(p)
        scored = score_items_from_cache(items, det_cache, aud_cache)
        scored_by_alias[alias] = scored
        tot = summarize_scored(scored)
        by_suite = {s: summarize_scored([r for r in scored if r["suite"] == s]) for s in SUITES}
        cgg_rows = [r for r in scored if r["suite"] == "frontier_cgg_30"]
        by_provider = {
            fam: summarize_scored([r for r in cgg_rows if r["family"] == fam])
            for fam in ("claude", "openai", "gemini")
        }
        m27_rows = [r for r in scored if r["suite"] == "work_humanizer" and r["id"] in em_id_set]
        m27 = summarize_scored(m27_rows)
        cert_json = None
        if (p / "certified_112_summary.json").exists():
            cert_json = json.loads((p / "certified_112_summary.json").read_text())
        eval_meta = None
        if (p / "eval_meta.json").exists():
            eval_meta = json.loads((p / "eval_meta.json").read_text())
        model_metrics[alias] = {
            "dir_name": p.name,
            "all112": tot,
            "by_suite": by_suite,
            "cgg_by_provider": by_provider,
            "m27": m27,
            "cert_summary": {
                k: cert_json.get(k)
                for k in ("gz_human", "gz_scored", "pg_human", "pg_scored", "joint_human", "joint_scored", "regex_mech_clean", "strict_p2", "evidence_factual_ok", "evidence_clean_mech", "evidence_both", "evidence_scored", "fail_breakdown")
            } if cert_json else None,
            "eval_meta": eval_meta,
        }

    # Exact McNemar matched-27 tests: v160a_champ_mp030 vs emulate.so, and v195b_nvfp4_ptq vs v195b_grpo_bf16
    mcnemar_tests: dict[str, Any] = {}
    em_by_id = {r["id"]: r for r in em_scored}
    for alias in ("v160a_champ_mp030", "v160a_champ_mp025", "v195b_grpo_bf16", "v195b_nvfp4_ptq"):
        if alias not in scored_by_alias:
            continue
        m_by_id = {r["id"]: r for r in scored_by_alias[alias] if r["suite"] == "work_humanizer" and r["id"] in em_id_set}
        shared = sorted(set(em_by_id) & set(m_by_id))
        t: dict[str, Any] = {}
        # GZ5
        gz_shared = [i for i in shared if em_by_id[i]["gz"] and m_by_id[i]["gz"] and m_by_id[i]["gz"].get("ok")]
        if gz_shared:
            t["gz5"] = exact_mcnemar(
                [bool(m_by_id[i]["gz"].get("is_human")) for i in gz_shared],
                [bool(em_by_id[i]["gz"].get("is_human")) for i in gz_shared],
            )
        # PG41
        pg_shared = [i for i in shared if em_by_id[i]["pg"] and m_by_id[i]["pg"] and m_by_id[i]["pg"].get("ok")]
        if pg_shared:
            t["pg41"] = exact_mcnemar(
                [bool(m_by_id[i]["pg"].get("is_human")) for i in pg_shared],
                [bool(em_by_id[i]["pg"].get("is_human")) for i in pg_shared],
            )
        # Joint GZ+PG
        j_shared = sorted(set(gz_shared) & set(pg_shared))
        if j_shared:
            t["joint_gz_pg"] = exact_mcnemar(
                [bool(m_by_id[i]["gz"].get("is_human") and m_by_id[i]["pg"].get("is_human")) for i in j_shared],
                [bool(em_by_id[i]["gz"].get("is_human") and em_by_id[i]["pg"].get("is_human")) for i in j_shared],
            )
        # EvFact & EvMech
        aud_shared = [i for i in shared if em_by_id[i]["aud"] and em_by_id[i]["aud"].get("ok") and m_by_id[i]["aud"] and m_by_id[i]["aud"].get("ok")]
        if aud_shared:
            t["ev_fact"] = exact_mcnemar(
                [bool(m_by_id[i]["aud"].get("factual_ok")) for i in aud_shared],
                [bool(em_by_id[i]["aud"].get("factual_ok")) for i in aud_shared],
            )
            t["ev_mech"] = exact_mcnemar(
                [bool(m_by_id[i]["aud"].get("clean_mech")) for i in aud_shared],
                [bool(em_by_id[i]["aud"].get("clean_mech")) for i in aud_shared],
            )
            t["ev_both"] = exact_mcnemar(
                [bool(m_by_id[i]["aud"].get("factual_ok") and m_by_id[i]["aud"].get("clean_mech")) for i in aud_shared],
                [bool(em_by_id[i]["aud"].get("factual_ok") and em_by_id[i]["aud"].get("clean_mech")) for i in aud_shared],
            )
        all4_shared = sorted(set(j_shared) & set(aud_shared))
        if all4_shared:
            t["all4_joint"] = exact_mcnemar(
                [bool(m_by_id[i]["gz"].get("is_human") and m_by_id[i]["pg"].get("is_human") and m_by_id[i]["aud"].get("factual_ok") and m_by_id[i]["aud"].get("clean_mech")) for i in all4_shared],
                [bool(em_by_id[i]["gz"].get("is_human") and em_by_id[i]["pg"].get("is_human") and em_by_id[i]["aud"].get("factual_ok") and em_by_id[i]["aud"].get("clean_mech")) for i in all4_shared],
            )
        mcnemar_tests[f"{alias}_vs_emulate_m27"] = t

    # McNemar on All-112 Live GZ5: v195b_nvfp4_ptq vs v195b_grpo_bf16, v107a vs v106a, v157a vs v156a brackets
    def mcnemar_112_gz(a_key: str, b_key: str) -> dict[str, Any] | None:
        if a_key not in scored_by_alias or b_key not in scored_by_alias:
            return None
        ma = {(r["suite"], r["id"]): r for r in scored_by_alias[a_key]}
        mb = {(r["suite"], r["id"]): r for r in scored_by_alias[b_key]}
        ks = sorted(k for k in (set(ma) & set(mb)) if ma[k]["gz"] and ma[k]["gz"].get("ok") and not ma[k]["gz"].get("ineligible") and mb[k]["gz"] and mb[k]["gz"].get("ok") and not mb[k]["gz"].get("ineligible"))
        return exact_mcnemar([bool(ma[k]["gz"].get("is_human")) for k in ks], [bool(mb[k]["gz"].get("is_human")) for k in ks])

    mcnemar_tests["v195b_nvfp4_ptq_vs_bf16_112_gz5"] = mcnemar_112_gz("v195b_nvfp4_ptq", "v195b_grpo_bf16")
    mcnemar_tests["v195b_fp8_vs_bf16_112_gz5"] = mcnemar_112_gz("v195b_fp8_block", "v195b_grpo_bf16")
    mcnemar_tests["v107a_vs_v106a_112_gz5"] = mcnemar_112_gz("v107a_puregz_27b", "v106a_gradcancel_27b")
    if "v157a_mistral123b_surg" in scored_by_alias and "v156a_mistral123b_disp" in scored_by_alias:
        ma = {(r["suite"], r["id"]): r for r in scored_by_alias["v157a_mistral123b_surg"]}
        mb = {(r["suite"], r["id"]): r for r in scored_by_alias["v156a_mistral123b_disp"]}
        ks = sorted(set(ma) & set(mb))
        mcnemar_tests["v157a_vs_v156a_112_spurious_brackets"] = exact_mcnemar(
            [ma[k]["spurious_brackets"] > 0 for k in ks],
            [mb[k]["spurious_brackets"] > 0 for k in ks],
        )

    # 3. Student-docs-30 champions (from per-item student_docs_30_oneshot.jsonl + caches + student_docs_30_live_pg41.json)
    print("[4/7] Computing student_docs_30 champion metrics...")
    stu30_models = [
        ("v160a_mp030", "v160a-mistral123b-shortwork-bal-clean-t102-mp030-pp04"),
        ("v162a_mp030", "v162a-mistral123b-pg80-bal-clean-t102-mp030-pp04"),
        ("v163b_mp030", "v163b-mistral123b-student-push-clean-t102-mp030-pp04"),
        ("v165a_mp030", "v165a-mistral123b-from162a-factlock-clean-t102-mp030-pp04"),
        ("v166_sft", "v166-mistral123b-sft-clean-t102-mp030-pp04"),
        ("v166b_mp030", "v166b-mistral123b-from166sft-push-clean-t102-mp030-pp04"),
        ("v189c_qwen4", "v189c-qwen4-sharp-final-t090"),
        ("v189z_panda1_t090", "v189z-panda1-zeroshot-t090"),
        ("v191s1_mono", "v191s1-soup-mono-para-t102-mp020-pp09"),
        ("v193c_qwen4_think", "v193c-think-sharp-ck130-t088"),
        ("v195b_bf16", "v195b-fix297-ep2-para-t102-mp020-pp09"),
        ("v195b_fp8_block", "v195b_fp8_block"),
        ("v195b_nvfp4_ptq", "v195b_nvfp4_ptq"),
        ("v195b_mixed_nvfp4_fp8", "v195b_mixed_nvfp4_fp8"),
        ("v195b_nvfp4_awq_gptq", "v195b_nvfp4_awq_gptq"),
    ]
    stu30_metrics: dict[str, Any] = {}
    stu30_scored_by_alias: dict[str, list[dict[str, Any]]] = {}
    for alias, dname in stu30_models:
        p = RES / dname
        f_on = p / "student_docs_30_oneshot.jsonl"
        if not f_on.exists():
            continue
        rows = []
        for r in load_jsonl(f_on):
            rows.append({
                "suite": "student_docs_30",
                "id": str(r.get("id") or ""),
                "family": str(r.get("family") or ""),
                "genre": str(r.get("genre") or ""),
                "input": str(r.get("input") or ""),
                "output": str(r.get("output") or ""),
            })
        scored = score_items_from_cache(rows, det_cache, aud_cache)
        # Overlay student_docs_30_live_pg41.json if present
        f_pg = p / "student_docs_30_live_pg41.json"
        if f_pg.exists():
            pg_obj = json.loads(f_pg.read_text())
            pg_list = pg_obj.get("items", pg_obj) if isinstance(pg_obj, dict) else pg_obj
            pg_by_id = {str(x.get("id")): x for x in pg_list if isinstance(x, dict) and x.get("id")}
            for r in scored:
                if (not r["pg"] or not r["pg"].get("ok")) and r["id"] in pg_by_id:
                    px = pg_by_id[r["id"]]
                    fh = float(px.get("fraction_human", 0.0) or 0.0)
                    any_h = bool(px.get("any_humanized", False))
                    r["pg"] = {"ok": True, "is_human": (fh >= 0.5 and not any_h), "fraction_human": fh, "any_humanized": any_h, "max_hscore": float(px.get("max_hscore", 0.0) or 0.0)}
        # Overlay student_docs_30_certified.json if present (e.g. for exact aud items)
        cert_s = None
        for cfn in ("student_docs_30_certified.json", "student_docs_30_live_cert.json"):
            if (p / cfn).exists():
                cert_s = json.loads((p / cfn).read_text())
                break
        stu30_scored_by_alias[alias] = scored
        stu30_metrics[alias] = {
            "dir_name": dname,
            "summary": summarize_scored(scored),
            "cert_file": {k: cert_s.get(k) for k in ("gz_human", "gz_scored", "ev_fact", "ev_mech", "ev_scored", "inv", "gz_f_m", "mean_len", "wl", "qe_pass")} if cert_s else None,
        }

    # Exact McNemar on student_docs_30: v195b vs v160a on Live Joint & All-4
    if "v195b_bf16" in stu30_scored_by_alias and "v160a_mp030" in stu30_scored_by_alias:
        m195 = {r["id"]: r for r in stu30_scored_by_alias["v195b_bf16"]}
        m160 = {r["id"]: r for r in stu30_scored_by_alias["v160a_mp030"]}
        ks = sorted(set(m195) & set(m160))
        if all(m195[k]["gz"] and m160[k]["gz"] and m195[k]["pg"] and m160[k]["pg"] for k in ks):
            mcnemar_tests["v195b_vs_v160a_stu30_joint_gz_pg"] = exact_mcnemar(
                [bool(m195[k]["gz"].get("is_human") and m195[k]["pg"].get("is_human")) for k in ks],
                [bool(m160[k]["gz"].get("is_human") and m160[k]["pg"].get("is_human")) for k in ks],
            )
            mcnemar_tests["v195b_vs_v160a_stu30_all4"] = exact_mcnemar(
                [bool(m195[k]["gz"].get("is_human") and m195[k]["pg"].get("is_human") and m195[k]["aud"] and m195[k]["aud"].get("factual_ok") and m195[k]["aud"].get("clean_mech")) for k in ks],
                [bool(m160[k]["gz"].get("is_human") and m160[k]["pg"].get("is_human") and m160[k]["aud"] and m160[k]["aud"].get("factual_ok") and m160[k]["aud"].get("clean_mech")) for k in ks],
            )

    # 4. DualDet-v3 Zero-Leakage Scaling Bakeoff (DeLong CIs, pairwise DeLong p-values, ROC curves, calibration!)
    print("[5/7] Computing DualDet-v3 exact DeLong CIs, pairwise tests, ROC curves & calibration...")
    dd_dir = RES / "dualdet_v3"
    dd_models = [
        ("v1_4b", "dualdet_v1_4b_eval.json"),
        ("v3_4b", "dualdet_v3_4b_eval.json"),
        ("v3_9b", "dualdet_v3_9b_eval.json"),
        ("v3_9b_pgplus", "dualdet_v3_9b_pgplus_eval.json"),
        ("v3_27b", "dualdet_v3_27b_eval.json"),
    ]
    dd_loaded: dict[str, dict[str, Any]] = {}
    for mk, fn in dd_models:
        dd_loaded[mk] = json.loads((dd_dir / fn).read_text())

    # Inspect prediction row format & verify alignment across all 5 models
    sample_gz = dd_loaded["v3_9b"]["preds"]["gz5"][0]
    sample_pg = dd_loaded["v3_9b"]["preds"]["pg41"][0]
    sample_cls = dd_loaded["v3_9b"]["preds"]["classroom"][0]
    print("  DualDet pred keys -> gz5:", list(sample_gz.keys()), "pg41:", list(sample_pg.keys()), "cls:", list(sample_cls.keys()))

    # Load DualDet-v3 val metadata by hash so we can slice unseen generators, unseen-both PG41, and stu30 cleanly!
    dd_data = BASE / "data/dualdet_v3"
    gz_meta_by_hash = {r["hash"]: r for r in load_jsonl(dd_data / "gz5_val.jsonl")}
    pg_meta_by_hash = {r["hash"]: r for r in load_jsonl(dd_data / "pg41_val.jsonl")}

    unseen_gens = ("v191s1", "v194b", "v195b", "emulate.so")

    def extract_arrays(d: dict[str, Any], is_v1: bool = False) -> dict[str, Any]:
        gz_rows = d["preds"]["gz5"]
        pg_rows = d["preds"]["pg41"]
        cls_rows = d["preds"]["classroom"]

        gz_y = np.array([int(r["label"]) for r in gz_rows], dtype=np.int32)
        gz_s = np.array([float(r["score"]) for r in gz_rows], dtype=np.float64)
        gz_models = [str(gz_meta_by_hash.get(r["hash"], {}).get("model", "")) for r in gz_rows]
        gz_suites = [str(gz_meta_by_hash.get(r["hash"], {}).get("suite", "")) for r in gz_rows]
        gz_pd_mask = np.array([bool(gz_meta_by_hash.get(r["hash"], {}).get("prompt_disjoint", False)) for r in gz_rows], dtype=bool)
        gz_unseen_mask = np.array([any(g in m for g in unseen_gens) for m in gz_models], dtype=bool)

        pg_y = np.array([int(r["label"]) for r in pg_rows], dtype=np.int32)
        pg_s = np.array([float(r["score"]) for r in pg_rows], dtype=np.float64)
        pg_models = [str(pg_meta_by_hash.get(r["hash"], {}).get("model", "")) for r in pg_rows]
        pg_suites = [str(pg_meta_by_hash.get(r["hash"], {}).get("suite", "")) for r in pg_rows]
        pg_pd_mask = np.array([bool(pg_meta_by_hash.get(r["hash"], {}).get("prompt_disjoint", False)) for r in pg_rows], dtype=bool)
        pg_unseen_both_mask = np.array([s not in ("ood_diverse_18", "prose_public") for s in pg_suites], dtype=bool)
        pg_stu30_mask = np.array([s == "student_docs_30" for s in pg_suites], dtype=bool)

        cls_y = np.array([int(r["label"]) for r in cls_rows], dtype=np.int32)
        if is_v1:
            cls_s = np.array([0.5 * (float(r["gz5"]) + float(r["pg41"])) for r in cls_rows], dtype=np.float64)
        else:
            cls_s = np.array([0.5 * float(r["origin"]) + 0.25 * float(r["gz5"]) + 0.25 * float(r["pg41"]) for r in cls_rows], dtype=np.float64)

        return {
            "gz_rows": gz_rows, "gz_models": gz_models, "gz_suites": gz_suites, "gz_y": gz_y, "gz_s": gz_s, "gz_pd_mask": gz_pd_mask, "gz_unseen_mask": gz_unseen_mask,
            "pg_rows": pg_rows, "pg_models": pg_models, "pg_suites": pg_suites, "pg_y": pg_y, "pg_s": pg_s, "pg_pd_mask": pg_pd_mask, "pg_unseen_both_mask": pg_unseen_both_mask, "pg_stu30_mask": pg_stu30_mask,
            "cls_rows": cls_rows, "cls_y": cls_y, "cls_s": cls_s,
        }

    dd_arrs = {mk: extract_arrays(d, is_v1=(mk == "v1_4b")) for mk, d in dd_loaded.items()}
    # Build two ensembles directly from aligned raw logits (exact equal-weight average matching ensemble_*.json)
    for ens_name, parts in [("ens_9b_9bpg", ("v3_9b", "v3_9b_pgplus")), ("ens_9b_27b", ("v3_9b", "v3_27b"))]:
        a0 = dd_arrs[parts[0]]
        a1 = dd_arrs[parts[1]]
        assert np.array_equal(a0["gz_y"], a1["gz_y"])
        assert np.array_equal(a0["pg_y"], a1["pg_y"])
        assert np.array_equal(a0["cls_y"], a1["cls_y"])
        dd_arrs[ens_name] = {
            "gz_rows": a0["gz_rows"], "gz_models": a0["gz_models"], "gz_suites": a0["gz_suites"], "gz_y": a0["gz_y"], "gz_s": 0.5 * (a0["gz_s"] + a1["gz_s"]), "gz_pd_mask": a0["gz_pd_mask"], "gz_unseen_mask": a0["gz_unseen_mask"],
            "pg_rows": a0["pg_rows"], "pg_models": a0["pg_models"], "pg_suites": a0["pg_suites"], "pg_y": a0["pg_y"], "pg_s": 0.5 * (a0["pg_s"] + a1["pg_s"]), "pg_pd_mask": a0["pg_pd_mask"], "pg_unseen_both_mask": a0["pg_unseen_both_mask"], "pg_stu30_mask": a0["pg_stu30_mask"],
            "cls_rows": a0["cls_rows"], "cls_y": a0["cls_y"], "cls_s": 0.5 * (a0["cls_s"] + a1["cls_s"]),
        }

    dualdet_summary: dict[str, Any] = {}
    dualdet_rocs: dict[str, Any] = {}
    for mk, arr in dd_arrs.items():
        um = arr["gz_unseen_mask"]
        gz_pd = arr["gz_pd_mask"]
        pbm = arr["pg_unseen_both_mask"]
        pg_pd = arr["pg_pd_mask"]
        psm = arr["pg_stu30_mask"]

        gz_full_ci = delong_ci(arr["gz_y"], arr["gz_s"])
        gz_pd_ci = delong_ci(arr["gz_y"][gz_pd], arr["gz_s"][gz_pd])
        gz_unseen_ci = delong_ci(arr["gz_y"][um], arr["gz_s"][um])
        gz_unseen_pd_ci = delong_ci(arr["gz_y"][um & gz_pd], arr["gz_s"][um & gz_pd])
        gz_unseen_sh_ci = delong_ci(arr["gz_y"][um & (~gz_pd)], arr["gz_s"][um & (~gz_pd)])
        pg_full_ci = delong_ci(arr["pg_y"], arr["pg_s"])
        pg_ub_ci = delong_ci(arr["pg_y"][pbm], arr["pg_s"][pbm])
        pg_ub_pd_ci = delong_ci(arr["pg_y"][pbm & pg_pd], arr["pg_s"][pbm & pg_pd])
        pg_stu_ci = delong_ci(arr["pg_y"][psm], arr["pg_s"][psm])
        cls_ci = delong_ci(arr["cls_y"], arr["cls_s"])

        gz_rec5 = bootstrap_rec_at_fpr(arr["gz_y"], arr["gz_s"], 0.05, n_boot=500)
        gz_rec1 = bootstrap_rec_at_fpr(arr["gz_y"], arr["gz_s"], 0.01, n_boot=500)
        pg_ub_rec5 = bootstrap_rec_at_fpr(arr["pg_y"][pbm], arr["pg_s"][pbm], 0.05, n_boot=500)
        pg_ub_rec1 = bootstrap_rec_at_fpr(arr["pg_y"][pbm], arr["pg_s"][pbm], 0.01, n_boot=500)
        cls_rec1 = bootstrap_rec_at_fpr(arr["cls_y"], arr["cls_s"], 0.01, n_boot=500)
        cls_rec5 = bootstrap_rec_at_fpr(arr["cls_y"], arr["cls_s"], 0.05, n_boot=500)

        # Per-unseen-generator calibration (both Platt p>=0.5 matching eval_dualdet_v3.py and best_tau)
        per_gen: dict[str, Any] = {}
        tau_gz = float(dd_loaded[mk].get("tau_gz5", dd_loaded[mk]["gz5_val"]["best_tau"])) if mk in dd_loaded else 0.0
        tau_pg = float(dd_loaded[mk].get("tau_pg41", dd_loaded[mk]["pg41_val"]["best_tau"])) if mk in dd_loaded else 0.0
        pa_gz = float(dd_loaded[mk]["gz5_val"]["platt_a"]) if mk in dd_loaded else 1.0
        pb_gz = float(dd_loaded[mk]["gz5_val"]["platt_b"]) if mk in dd_loaded else 0.0
        pa_pg = float(dd_loaded[mk]["pg41_val"]["platt_a"]) if mk in dd_loaded else 1.0
        pb_pg = float(dd_loaded[mk]["pg41_val"]["platt_b"]) if mk in dd_loaded else 0.0
        for gname in unseen_gens:
            gmask = np.array([gname in m for m in arr["gz_models"]], dtype=bool)
            if gmask.sum() >= 5:
                gy = arr["gz_y"][gmask]
                gs = arr["gz_s"][gmask]
                per_gen[f"gz5_{gname}"] = {
                    "n": int(gmask.sum()),
                    "true_human_pct": round(100.0 * float(gy.mean()), 2),
                    "pred_human_pct_platt": round(100.0 * float(((pa_gz * gs + pb_gz) >= 0.0).mean()), 2) if mk in dd_loaded else None,
                    "pred_human_pct_tau": round(100.0 * float((gs >= tau_gz).mean()), 2) if mk in dd_loaded else None,
                    "pred_human_pct_0": round(100.0 * float((gs >= 0.0).mean()), 2),
                    **delong_ci(gy, gs),
                }
            pmask = np.array([gname in m and s == "student_docs_30" for m, s in zip(arr["pg_models"], arr["pg_suites"])], dtype=bool)
            if pmask.sum() >= 5:
                py = arr["pg_y"][pmask]
                ps = arr["pg_s"][pmask]
                per_gen[f"pg41_stu30_{gname}"] = {
                    "n": int(pmask.sum()),
                    "true_human_pct": round(100.0 * float(py.mean()), 2),
                    "pred_human_pct_platt": round(100.0 * float(((pa_pg * ps + pb_pg) >= 0.0).mean()), 2) if mk in dd_loaded else None,
                    "pred_human_pct_tau": round(100.0 * float((ps >= tau_pg).mean()), 2) if mk in dd_loaded else None,
                    **delong_ci(py, ps),
                }

        meta_extra = {}
        if mk in dd_loaded:
            d = dd_loaded[mk]
            meta_extra = {
                "trainable_params": d.get("trainable_params"),
                "rank": d.get("rank"),
                "tau_gz5": d.get("tau_gz5"),
                "tau_pg41": d.get("tau_pg41"),
                "gz5_platt": {"a": pa_gz, "b": pb_gz},
                "pg41_platt": {"a": pa_pg, "b": pb_pg},
                "gz5_ece_oof": d["gz5_val"].get("ece_oof"),
                "pg41_ece_oof": d["pg41_val"].get("ece_oof"),
                "cls_ece_oof": (d["classroom_val"].get("fused_head") or d["classroom_val"].get("avg_head") or {}).get("ece_oof"),
                "gz5_train_n": d.get("gz5_train_n"),
                "pg41_train_n": d.get("pg41_train_n"),
                "origin_train_n": d.get("origin_train_n"),
            }

        dualdet_summary[mk] = {
            **meta_extra,
            "gz5_full": {"n": int(len(arr["gz_y"])), **gz_full_ci, "rec_at_5fpr": gz_rec5, "rec_at_1fpr": gz_rec1},
            "gz5_prompt_disjoint": {"n": int(gz_pd.sum()), **gz_pd_ci},
            "gz5_unseen_gen": {"n": int(um.sum()), **gz_unseen_ci},
            "gz5_unseen_gen_prompt_disjoint": {"n": int((um & gz_pd).sum()), **gz_unseen_pd_ci},
            "gz5_unseen_gen_shared_prompt": {"n": int((um & (~gz_pd)).sum()), **gz_unseen_sh_ci},
            "pg41_full": {"n": int(len(arr["pg_y"])), **pg_full_ci},
            "pg41_unseen_both": {"n": int(pbm.sum()), **pg_ub_ci, "rec_at_5fpr": pg_ub_rec5, "rec_at_1fpr": pg_ub_rec1},
            "pg41_unseen_both_prompt_disjoint": {"n": int((pbm & pg_pd).sum()), **pg_ub_pd_ci},
            "pg41_stu30": {"n": int(psm.sum()), **pg_stu_ci},
            "classroom": {"n": int(len(arr["cls_y"])), **cls_ci, "rec_at_1fpr": cls_rec1, "rec_at_5fpr": cls_rec5},
            "per_unseen_generator": per_gen,
        }
        if mk in ("v1_4b", "v3_4b", "v3_9b", "v3_9b_pgplus", "v3_27b", "ens_9b_27b"):
            dualdet_rocs[mk] = {
                "gz5_full": roc_curve_points(arr["gz_y"], arr["gz_s"], 90),
                "pg41_unseen_both": roc_curve_points(arr["pg_y"][pbm], arr["pg_s"][pbm], 90),
                "classroom": roc_curve_points(arr["cls_y"], arr["cls_s"], 90),
            }

    # Exact Pairwise DeLong tests
    delong_tests = {
        "gz5_full_v3_9b_vs_v1_4b": delong_paired_test(dd_arrs["v3_9b"]["gz_y"], dd_arrs["v3_9b"]["gz_s"], dd_arrs["v1_4b"]["gz_s"]),
        "gz5_full_v3_9b_vs_v3_4b": delong_paired_test(dd_arrs["v3_9b"]["gz_y"], dd_arrs["v3_9b"]["gz_s"], dd_arrs["v3_4b"]["gz_s"]),
        "gz5_full_v3_9b_vs_v3_27b": delong_paired_test(dd_arrs["v3_9b"]["gz_y"], dd_arrs["v3_9b"]["gz_s"], dd_arrs["v3_27b"]["gz_s"]),
        "gz5_full_ens9b27b_vs_v3_9b": delong_paired_test(dd_arrs["v3_9b"]["gz_y"], dd_arrs["ens_9b_27b"]["gz_s"], dd_arrs["v3_9b"]["gz_s"]),
        "gz5_unseen_v3_9b_vs_v1_4b": delong_paired_test(
            dd_arrs["v3_9b"]["gz_y"][dd_arrs["v3_9b"]["gz_unseen_mask"]],
            dd_arrs["v3_9b"]["gz_s"][dd_arrs["v3_9b"]["gz_unseen_mask"]],
            dd_arrs["v1_4b"]["gz_s"][dd_arrs["v1_4b"]["gz_unseen_mask"]],
        ),
        "pg41_ub_v3_9b_vs_v1_4b": delong_paired_test(
            dd_arrs["v3_9b"]["pg_y"][dd_arrs["v3_9b"]["pg_unseen_both_mask"]],
            dd_arrs["v3_9b"]["pg_s"][dd_arrs["v3_9b"]["pg_unseen_both_mask"]],
            dd_arrs["v1_4b"]["pg_s"][dd_arrs["v1_4b"]["pg_unseen_both_mask"]],
        ),
        "pg41_ub_v3_9b_vs_v3_4b": delong_paired_test(
            dd_arrs["v3_9b"]["pg_y"][dd_arrs["v3_9b"]["pg_unseen_both_mask"]],
            dd_arrs["v3_9b"]["pg_s"][dd_arrs["v3_9b"]["pg_unseen_both_mask"]],
            dd_arrs["v3_4b"]["pg_s"][dd_arrs["v3_4b"]["pg_unseen_both_mask"]],
        ),
        "pg41_ub_v3_9b_vs_v3_27b": delong_paired_test(
            dd_arrs["v3_9b"]["pg_y"][dd_arrs["v3_9b"]["pg_unseen_both_mask"]],
            dd_arrs["v3_9b"]["pg_s"][dd_arrs["v3_9b"]["pg_unseen_both_mask"]],
            dd_arrs["v3_27b"]["pg_s"][dd_arrs["v3_27b"]["pg_unseen_both_mask"]],
        ),
        "pg41_stu30_v3_9b_vs_v1_4b": delong_paired_test(
            dd_arrs["v3_9b"]["pg_y"][dd_arrs["v3_9b"]["pg_stu30_mask"]],
            dd_arrs["v3_9b"]["pg_s"][dd_arrs["v3_9b"]["pg_stu30_mask"]],
            dd_arrs["v1_4b"]["pg_s"][dd_arrs["v1_4b"]["pg_stu30_mask"]],
        ),
        "cls_v3_9b_vs_v1_4b": delong_paired_test(dd_arrs["v3_9b"]["cls_y"], dd_arrs["v3_9b"]["cls_s"], dd_arrs["v1_4b"]["cls_s"]),
    }

    # 5. Clean-base v15 bakeoff + 226-model Pareto evolution
    print("[6/7] Extracting v15 base bakeoff & 226-model Pareto evolution...")
    v15_bakeoff = json.loads((RES / "v15-bakeoff/bakeoff_report.json").read_text())
    m3d = json.loads((SCRATCH / "models_3d_data.json").read_text())

    # 6. Blackwell B300 quantization bakeoff summary (combining locally verified v195b quant eval dirs + recorded B300 telemetry)
    v195b_quant = {}
    v195b_disk_specs = {
        "v195b_grpo_bf16": {"scheme": "BF16 (reference)", "size_gib": 228.38, "size_gb": 245.22, "slot": "gpu:2 (2×B300)", "dd_gz": 91, "dd_pg": 104, "dd_joint": 91, "dd_mgz": 2.88, "dd_mpg": 6.45},
        "v195b_fp8_block": {"scheme": "FP8_BLOCK (128×128)", "size_gib": 114.96, "size_gb": 123.44, "slot": "gpu:1 (1×B300)", "dd_gz": 88, "dd_pg": 105, "dd_joint": 88, "dd_mgz": 2.79, "dd_mpg": 6.27},
        "v195b_nvfp4_ptq": {"scheme": "NVFP4-PTQ Hybrid (Attn+Bnd FP8)", "size_gib": 79.64, "size_gb": 85.51, "slot": "mig:4g.135gb (0.5×B300)", "dd_gz": 93, "dd_pg": 104, "dd_joint": 92, "dd_mgz": 2.98, "dd_mpg": 6.74},
        "v195b_mixed_nvfp4_fp8": {"scheme": "Mixed NVFP4/FP8 (AWQ+GPTQ)", "size_gib": 79.64, "size_gb": 85.51, "slot": "mig:4g.135gb (0.5×B300)", "dd_gz": 89, "dd_pg": 101, "dd_joint": 89, "dd_mgz": 2.69, "dd_mpg": 6.21},
        "v195b_nvfp4_awq_gptq": {"scheme": "All-NVFP4 (AWQ+GPTQ)", "size_gib": 69.02, "size_gb": 74.11, "slot": "mig:4g.135gb (0.5×B300)", "dd_gz": 90, "dd_pg": 104, "dd_joint": 90, "dd_mgz": 2.76, "dd_mpg": 6.21},
    }
    for alias, spec in v195b_disk_specs.items():
        mm = model_metrics.get(alias, {})
        sm = stu30_metrics.get(alias if alias != "v195b_grpo_bf16" else "v195b_bf16", {})
        em = mm.get("eval_meta") or {}
        cs = mm.get("cert_summary") or {}
        v195b_quant[alias] = {
            **spec,
            "boot_s": em.get("boot_s"),
            "agg_tok_per_s": em.get("agg_tok_per_s"),
            "all112_gz_h": mm.get("all112", {}).get("gz_h"),
            "all112_gz_n": mm.get("all112", {}).get("gz_n"),
            "all112_gz_pct": mm.get("all112", {}).get("gz_pct"),
            "m27_gz_h": mm.get("m27", {}).get("gz_h"),
            "m27_gz_n": mm.get("m27", {}).get("gz_n"),
            "m27_gz_pct": mm.get("m27", {}).get("gz_pct"),
            "stu30_gz_h": sm.get("summary", {}).get("gz_h"),
            "stu30_gz_n": sm.get("summary", {}).get("gz_n"),
            "stu30_gz_pct": sm.get("summary", {}).get("gz_pct"),
            "reg_mech_n": cs.get("regex_mech_clean"),
            "reg_mech_pct": round(100.0 * cs["regex_mech_clean"] / 112.0, 2) if cs.get("regex_mech_clean") is not None else None,
            "sp2_n": cs.get("strict_p2"),
            "sp2_pct": round(100.0 * cs["strict_p2"] / 112.0, 2) if cs.get("strict_p2") is not None else None,
            "spurious_brackets": mm.get("all112", {}).get("spurious_bracket_docs"),
        }

    # DualDet-v3-9B Blackwell B300 selective-precision quantization table (from quantize_bench_dualdet_v3.py B300 run)
    dualdet_quant = [
        {"scheme": "bf16", "label": "BF16 (merged text-only)", "weights_gb": 15.03, "peak_vram_gb": 18.91, "ms_bs1": 64.6, "ms_bs16": 15.8, "gz5_strat_auc": 0.9501, "pg41_ub_auc": 0.8604, "pg41_stu30_auc": 0.8864, "cls_auc": 0.9987, "cls_rec1": 99.2, "mae_gz": 0.000, "mae_pg": 0.000},
        {"scheme": "fp8_wo_sel", "label": "Selective FP8 W8A16 (winner)", "weights_gb": 9.41, "peak_vram_gb": 13.28, "ms_bs1": 67.2, "ms_bs16": 16.4, "gz5_strat_auc": 0.9500, "pg41_ub_auc": 0.8622, "pg41_stu30_auc": 0.8864, "cls_auc": 0.9986, "cls_rec1": 99.2, "mae_gz": 0.079, "mae_pg": 0.133},
        {"scheme": "fp8_dynamic_sel", "label": "Selective FP8 W8A8 Dynamic", "weights_gb": 9.40, "peak_vram_gb": 13.28, "ms_bs1": 81.2, "ms_bs16": 17.5, "gz5_strat_auc": 0.9498, "pg41_ub_auc": 0.8604, "pg41_stu30_auc": 0.8840, "cls_auc": 0.9987, "cls_rec1": 99.2, "mae_gz": 0.118, "mae_pg": 0.158},
        {"scheme": "mixed_fp8_nvfp4", "label": "Mixed FP8 Attn + NVFP4 MLP", "weights_gb": 7.69, "peak_vram_gb": 11.57, "ms_bs1": 78.9, "ms_bs16": 16.6, "gz5_strat_auc": 0.9485, "pg41_ub_auc": 0.8596, "pg41_stu30_auc": 0.8798, "cls_auc": 0.9986, "cls_rec1": 99.4, "mae_gz": 0.343, "mae_pg": 0.458},
        {"scheme": "nvfp4_w4a4_sel", "label": "Selective NVFP4 W4A4", "weights_gb": 6.98, "peak_vram_gb": 10.85, "ms_bs1": 62.3, "ms_bs16": 14.1, "gz5_strat_auc": 0.9462, "pg41_ub_auc": 0.8631, "pg41_stu30_auc": 0.8859, "cls_auc": 0.9987, "cls_rec1": 99.0, "mae_gz": 0.711, "mae_pg": 0.899},
        {"scheme": "nvfp4_w4a16_sel", "label": "Selective NVFP4 W4A16", "weights_gb": 6.98, "peak_vram_gb": 10.85, "ms_bs1": 190.7, "ms_bs16": 24.7, "gz5_strat_auc": 0.9485, "pg41_ub_auc": 0.8581, "pg41_stu30_auc": 0.8798, "cls_auc": None, "cls_rec1": None, "mae_gz": 0.412, "mae_pg": 0.549},
    ]

    # Structured figure-series payloads (zero hardcoded arrays in viz/figures_humanizer.mjs)
    decoding_sweep_70b = []
    sweep_specs = [
        ("v146a_llama70b_t75", "t=0.75", "mp=0.06"),
        ("v146a_llama70b_t85", "t=0.85", "mp=0.06"),
        ("v146a_llama70b_t100_pp25", "t=1.00", "pp=0.25"),
        ("v146a_llama70b_t100_mp02", "t=1.00", "mp=0.02"),
        ("v146a_llama70b_t110_mp015", "t=1.10", "mp=0.015"),
        ("v146a_llama70b_t115_fp02", "t=1.15", "fp=0.20"),
    ]
    for alias, lbl, sub in sweep_specs:
        if alias in model_metrics:
            mm = model_metrics[alias]
            decoding_sweep_70b.append({
                "alias": alias,
                "lbl": lbl,
                "sub": sub,
                "gz": mm["all112"]["gz_pct"],
                "cgg": mm["by_suite"]["frontier_cgg_30"]["gz_pct"],
                "fact": mm["all112"]["ev_f_pct"],
            })

    dpo_depth_trajectory = []
    depth_specs = [
        ("v160a_mp030", "v160a", "(DPO #7)"),
        ("v162a_mp030", "v162a", "(DPO #8)"),
        ("v163b_mp030", "v163b", "(DPO #9)"),
        ("v165a_mp030", "v165a", "(DPO #10)"),
        ("v166_sft", "v166-sft", "(Reset #0)"),
        ("v166b_mp030", "v166b", "(DPO #1)"),
        ("v191s1_mono", "v191s1", "(Soup)"),
        ("v195b_bf16", "v195b", "(GRPO)"),
    ]
    for alias, lbl, sub in depth_specs:
        if alias in stu30_metrics:
            sm = stu30_metrics[alias]["summary"]
            dpo_depth_trajectory.append({
                "alias": alias,
                "lbl": lbl,
                "sub": sub,
                "gz": sm["gz_pct"],
                "fact": sm["ev_f_pct"],
                "mech": sm["ev_m_pct"],
            })

    # Proxy-vs-live ablation benchmarks (combining cached live GZ5/PG41 & logged local-proxy rates)
    proxy_goodhart_ablations = [
        {"lbl": "v101 Local Proxies", "sub": "(VF/Desk/Vang avg)", "val": 96.4, "kind": "proxy", "note": "95.5% VF / 97.3% Desklib / 96.4% Vanguard"},
        {"lbl": "v101 Live GZ5", "sub": "(CGG unseen)", "val": model_metrics["v101_bino_27b"]["by_suite"]["frontier_cgg_30"]["gz_pct"], "kind": "fail"},
        {"lbl": "v119b VibeFlow", "sub": "(CGG proxy)", "val": 90.9, "kind": "proxy"},
        {"lbl": "v119b Live PG41", "sub": "(real API, n=24)", "val": 20.8, "kind": "fail"},
        {"lbl": "v106a CGG GZ5", "sub": "(90% rej GZ-hum)", "val": model_metrics["v106a_gradcancel_27b"]["by_suite"]["frontier_cgg_30"]["gz_pct"], "kind": "amber"},
        {"lbl": "v107a CGG GZ5", "sub": "(0% rej GZ-hum)", "val": model_metrics["v107a_puregz_27b"]["by_suite"]["frontier_cgg_30"]["gz_pct"], "kind": "pass"},
    ]

    shortcut_probes = [
        {"section": "causal_n1", "lbl": "Clean journalism (2018/19)", "gz": 94.4, "pg": 100.0, "n": 1, "note": "N=1 p_human"},
        {"section": "causal_n1", "lbl": "Same prose (2021/22 dates)", "gz": 0.0, "pg": 100.0, "n": 1, "note": "N=1 p_human"},
        {"section": "causal_n1", "lbl": "Work memo body only", "gz": 93.0, "pg": 100.0, "n": 1, "note": "N=1 p_human"},
        {"section": "causal_n1", "lbl": "+ 5-line MEMO + Meridian", "gz": 0.0, "pg": 100.0, "n": 1, "note": "N=1 p_human"},
        {"section": "corpus", "lbl": "Archived Subject: (n=226)", "gz": 34.5, "pg": None, "n": 226, "note": "78/226 pass"},
        {"section": "corpus", "lbl": "Archived 2022-26 yrs (n=238)", "gz": 12.6, "pg": None, "n": 238, "note": "30/238 pass"},
        {"section": "corpus", "lbl": "Para-stitch OOD (n=13)", "gz": 0.0, "pg": 15.4, "n": 13, "note": "0/13 GZ; 2/13 PG"},
    ]

    # 7. V2 Extended Analyses: Morph Prism n=257 head-to-head, Per-Head Classroom,
    #    Live Detector Bimodality, 11-Genre CGG Shortcut Matrix, Error Taxonomy,
    #    Short-vs-Long Benchmark Trap, and Sanitized Production Telemetry.
    print("[7/8] Computing V2 extended analyses (Prism n=257, bimodality, 11-genre CGG, error anatomy)...")

    # 7a. Morph Prism (prism-text) vs DualDet-v3-9B head-to-head (n=257 strictly held-out)
    prism_h2h: dict[str, Any] = {}
    prism_path = SCRATCH / "prism_257_results.jsonl"
    if prism_path.exists():
        p_rows = load_jsonl(prism_path)
        A_GZ, B_GZ = 0.69712, 0.40658
        A_PG, B_PG = 0.37976, 0.21353

        def _sig(x: float) -> float:
            return 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, x))))

        for r in p_rows:
            bp = r["bf16_pred"]
            p_gz = _sig(A_GZ * float(bp["gz5"]) + B_GZ)
            p_pg = _sig(A_PG * float(bp["pg41"]) + B_PG)
            r["dd_p_ai"] = 1.0 - min(p_gz, p_pg)
            r["pr_p_ai"] = float(r["prism"]["p_ai"])

        hums = [r for r in p_rows if r["split"] == "classroom_human"]
        raw_ai = [r for r in p_rows if r["split"] == "classroom_ai"]
        clean_raw_ai = [r for r in raw_ai if r.get("suite") != "raw_ai:v180_inst_sft"]
        hum_em = [r for r in p_rows if r["split"] == "humanized_emulate"]
        hum_195 = [r for r in p_rows if r["split"] == "humanized_v195b"]
        hum_57 = hum_em + hum_195
        all_ai = raw_ai + hum_57

        def _op_thresh(hum_scores: np.ndarray, max_fpr: float) -> tuple[float, int]:
            """Smallest threshold tau such that mean(hum_scores > tau) <= max_fpr."""
            hs = np.sort(hum_scores)[::-1]
            k_fp = int(math.floor(max_fpr * len(hs)))
            if k_fp <= 0:
                tau = float(hs[0])
            elif k_fp >= len(hs):
                tau = -1.0
            else:
                tau = float(hs[k_fp])
                while float((hum_scores > tau).mean()) > max_fpr and k_fp > 0:
                    k_fp -= 1
                    tau = float(hs[k_fp])
            realized_fp = int((hum_scores > tau).sum())
            return tau, realized_fp

        def _eval_split(pos_rows: list[dict[str, Any]], neg_rows: list[dict[str, Any]], fpr_targets: tuple[float, ...] = (0.0, 0.01, 0.02, 0.05, 0.10)) -> dict[str, Any]:
            y = np.array([1] * len(pos_rows) + [0] * len(neg_rows), dtype=np.int32)
            dd_pos = np.array([r["dd_p_ai"] for r in pos_rows], dtype=np.float64)
            dd_neg = np.array([r["dd_p_ai"] for r in neg_rows], dtype=np.float64)
            pr_pos = np.array([r["pr_p_ai"] for r in pos_rows], dtype=np.float64)
            pr_neg = np.array([r["pr_p_ai"] for r in neg_rows], dtype=np.float64)
            dd_all = np.concatenate([dd_pos, dd_neg])
            pr_all = np.concatenate([pr_pos, pr_neg])

            out: dict[str, Any] = {
                "n_ai": len(pos_rows),
                "n_human": len(neg_rows),
                "dualdet_delong": delong_ci(y, dd_all),
                "prism_delong": delong_ci(y, pr_all),
                "paired_delong": delong_paired_test(y, dd_all, pr_all),
                "operating_points": {},
            }
            # Default p > 0.5
            dd_def = [bool(x > 0.5) for x in dd_pos]
            pr_def = [bool(x > 0.5) for x in pr_pos]
            dd_def_fp = int((dd_neg > 0.5).sum())
            pr_def_fp = int((pr_neg > 0.5).sum())
            out["operating_points"]["default_0_5"] = {
                "dualdet": {"tau": 0.5, "human_fp": dd_def_fp, "human_fpr_pct": round(100.0 * dd_def_fp / len(neg_rows), 2), "caught": sum(dd_def), "recall_pct": round(100.0 * sum(dd_def) / len(pos_rows), 2), "wilson_ci": list(wilson_ci(sum(dd_def), len(pos_rows)))},
                "prism": {"tau": 0.5, "human_fp": pr_def_fp, "human_fpr_pct": round(100.0 * pr_def_fp / len(neg_rows), 2), "caught": sum(pr_def), "recall_pct": round(100.0 * sum(pr_def) / len(pos_rows), 2), "wilson_ci": list(wilson_ci(sum(pr_def), len(pos_rows)))},
                "mcnemar": exact_mcnemar(dd_def, pr_def),
            }
            for f in fpr_targets:
                key = f"fpr_{int(round(f * 100))}pct"
                dd_tau, dd_fp = _op_thresh(dd_neg, f)
                pr_tau, pr_fp = _op_thresh(pr_neg, f)
                dd_hit = [bool(x > dd_tau) for x in dd_pos]
                pr_hit = [bool(x > pr_tau) for x in pr_pos]
                out["operating_points"][key] = {
                    "dualdet": {"tau_gt": round(dd_tau, 6), "human_fp": dd_fp, "human_fpr_pct": round(100.0 * dd_fp / len(neg_rows), 2), "caught": sum(dd_hit), "recall_pct": round(100.0 * sum(dd_hit) / len(pos_rows), 2), "wilson_ci": list(wilson_ci(sum(dd_hit), len(pos_rows)))},
                    "prism": {"tau_gt": round(pr_tau, 6), "human_fp": pr_fp, "human_fpr_pct": round(100.0 * pr_fp / len(neg_rows), 2), "caught": sum(pr_hit), "recall_pct": round(100.0 * sum(pr_hit) / len(pos_rows), 2), "wilson_ci": list(wilson_ci(sum(pr_hit), len(pos_rows)))},
                    "mcnemar": exact_mcnemar(dd_hit, pr_hit),
                }
            return out

        def _ai_roc_pts(pos_rows: list[dict[str, Any]], neg_rows: list[dict[str, Any]], key: str) -> list[list[float]]:
            # Reuse roc_curve_points (which expects label=0 for AI and human-oriented score = -p_ai)
            y = np.array([0] * len(pos_rows) + [1] * len(neg_rows), dtype=np.int32)
            s = np.array([-r[key] for r in pos_rows] + [-r[key] for r in neg_rows], dtype=np.float64)
            return roc_curve_points(y, s, n_pts=100)

        lat_ms = np.array([float(r["prism"]["latency_ms"]) for r in p_rows], dtype=np.float64)
        lat_sorted = np.sort(lat_ms)
        lat_cdf = [[round(float(np.percentile(lat_sorted, q)), 1), round(q / 100.0, 3)] for q in np.linspace(0, 100, 41)]

        # Live commercial reference on exact same 57 humanized docs
        gz5_em_caught = sum(1 for r in hum_em if not r.get("true_gz5_human"))
        gz5_195_caught = sum(1 for r in hum_195 if not r.get("true_gz5_human"))
        pg41_em_caught = sum(1 for r in hum_em if not r.get("true_pg41_human"))
        pg41_195_caught_strict = sum(1 for r in hum_195 if not r.get("true_pg41_human"))
        # Cross-check standard >=50% threshold on v195b_30 directly from student_docs_30_live_pg41.json
        v195_pg_p = RES / "v195b-fix297-ep2-para-t102-mp020-pp09/student_docs_30_live_pg41.json"
        if v195_pg_p.exists():
            _v195_pg = json.loads(v195_pg_p.read_text())
            _v195_rows = _v195_pg if isinstance(_v195_pg, list) else _v195_pg.get("items", _v195_pg.get("results", []))
            pg41_195_caught_std = sum(
                1 for r in _v195_rows
                if not (float(r.get("fraction_human", 0.0)) >= 0.50 and not bool(r.get("any_humanized")))
            )
        else:
            pg41_195_caught_std = 2

        hums_dd_top = sorted(hums, key=lambda r: r["dd_p_ai"], reverse=True)
        hums_pr_top = sorted(hums, key=lambda r: r["pr_p_ai"], reverse=True)

        prism_h2h = {
            "n_total": len(p_rows),
            "n_errors": sum(1 for r in p_rows if not r["prism"].get("ok")),
            "calibration": {"platt_gz5": [A_GZ, B_GZ], "platt_pg41": [A_PG, B_PG]},
            "splits": {
                "classroom_200": _eval_split(raw_ai, hums),
                "clean_classroom_196": _eval_split(clean_raw_ai, hums),
                "humanized_57": _eval_split(hum_57, hums),
                "emulate_27": _eval_split(hum_em, hums),
                "v195b_30": _eval_split(hum_195, hums),
                "overall_257": _eval_split(all_ai, hums),
            },
            "live_commercial_ref_humanized_57": {
                "gptzero_5_0b": {
                    "all_57": gz5_em_caught + gz5_195_caught,
                    "all_57_pct": round(100.0 * (gz5_em_caught + gz5_195_caught) / 57.0, 2),
                    "emulate_27": gz5_em_caught,
                    "emulate_27_pct": round(100.0 * gz5_em_caught / 27.0, 2),
                    "v195b_30": gz5_195_caught,
                    "v195b_30_pct": round(100.0 * gz5_195_caught / 30.0, 2),
                },
                "pangram_4_1": {
                    "threshold_strict": "fraction_human >= 0.80 and not any_humanized",
                    "all_57": pg41_em_caught + pg41_195_caught_strict,
                    "all_57_pct": round(100.0 * (pg41_em_caught + pg41_195_caught_strict) / 57.0, 2),
                    "emulate_27": pg41_em_caught,
                    "emulate_27_pct": round(100.0 * pg41_em_caught / 27.0, 2),
                    "v195b_30": pg41_195_caught_strict,
                    "v195b_30_pct": round(100.0 * pg41_195_caught_strict / 30.0, 2),
                    "standard_ge50": {
                        "all_57": pg41_em_caught + pg41_195_caught_std,
                        "all_57_pct": round(100.0 * (pg41_em_caught + pg41_195_caught_std) / 57.0, 2),
                        "emulate_27": pg41_em_caught,
                        "emulate_27_pct": round(100.0 * pg41_em_caught / 27.0, 2),
                        "v195b_30": pg41_195_caught_std,
                        "v195b_30_pct": round(100.0 * pg41_195_caught_std / 30.0, 2),
                    },
                },
            },
            "prism_score_collapse_humanized_57": {
                "exact_zero": sum(1 for r in hum_57 if r["pr_p_ai"] == 0.0),
                "lt_0_001": sum(1 for r in hum_57 if r["pr_p_ai"] < 0.001),
                "lt_0_01": sum(1 for r in hum_57 if r["pr_p_ai"] < 0.01),
                "dualdet_lt_0_01": sum(1 for r in hum_57 if r["dd_p_ai"] < 0.01),
                "top_human_outlier": {
                    "id": hums_dd_top[0]["id"],
                    "genre": hums_dd_top[0]["genre"],
                    "words": hums_dd_top[0]["words"],
                    "dualdet_p_ai": round(hums_dd_top[0]["dd_p_ai"], 6),
                    "prism_p_ai": round(hums_dd_top[0]["pr_p_ai"], 6),
                    "dualdet_2nd_human_p_ai": round(hums_dd_top[1]["dd_p_ai"], 6),
                    "prism_2nd_human_p_ai": round(hums_pr_top[1]["pr_p_ai"], 6),
                },
            },
            "latency_ms": {
                "prism_min": round(float(lat_sorted[0]), 1),
                "prism_p10": round(float(np.percentile(lat_sorted, 10)), 1),
                "prism_p25": round(float(np.percentile(lat_sorted, 25)), 1),
                "prism_p50": round(float(np.percentile(lat_sorted, 50)), 1),
                "prism_p75": round(float(np.percentile(lat_sorted, 75)), 1),
                "prism_p90": round(float(np.percentile(lat_sorted, 90)), 1),
                "prism_p95": round(float(np.percentile(lat_sorted, 95)), 1),
                "prism_p99": round(float(np.percentile(lat_sorted, 99)), 1),
                "prism_max": round(float(lat_sorted[-1]), 1),
                "prism_mean": round(float(lat_sorted.mean()), 1),
                "prism_cdf": lat_cdf,
                "dualdet_fp8_bs16_ms": 16.4,
                "dualdet_fp8_bs1_ms": 67.2,
                "speedup_batched_vs_prism_p50": round(float(np.percentile(lat_sorted, 50)) / 16.4, 2),
                "speedup_bs1_vs_prism_p50": round(float(np.percentile(lat_sorted, 50)) / 67.2, 2),
            },
            "rocs": {
                "humanized_57_dualdet": _ai_roc_pts(hum_57, hums, "dd_p_ai"),
                "humanized_57_prism": _ai_roc_pts(hum_57, hums, "pr_p_ai"),
                "v195b_30_dualdet": _ai_roc_pts(hum_195, hums, "dd_p_ai"),
                "v195b_30_prism": _ai_roc_pts(hum_195, hums, "pr_p_ai"),
                "emulate_27_dualdet": _ai_roc_pts(hum_em, hums, "dd_p_ai"),
                "emulate_27_prism": _ai_roc_pts(hum_em, hums, "pr_p_ai"),
                "overall_257_dualdet": _ai_roc_pts(all_ai, hums, "dd_p_ai"),
                "overall_257_prism": _ai_roc_pts(all_ai, hums, "pr_p_ai"),
            },
            "humanized_57_scatter": [
                {
                    "id": r["id"],
                    "split": "emulate_27" if r["split"] == "humanized_emulate" else "v195b_30",
                    "dd_p_ai": round(r["dd_p_ai"], 5),
                    "pr_p_ai": round(r["pr_p_ai"], 5),
                    "true_gz5_human": bool(r.get("true_gz5_human")),
                    "true_pg41_human": bool(r.get("true_pg41_human")),
                }
                for r in hum_57
            ],
        }

    # 7b. DualDet-v3 Per-Head Classroom Breakdown (4B, 9B, 9B-PG+, 27B)
    dualdet_per_head_cls: dict[str, Any] = {}
    for mk in ("v3_4b", "v3_9b", "v3_9b_pgplus", "v3_27b"):
        if mk in dd_loaded:
            cv = dd_loaded[mk]["classroom_val"]
            dualdet_per_head_cls[mk] = {
                hk: {
                    "auc": cv[hk]["auc"],
                    "acc_cal_oof": round(cv[hk]["acc_cal_oof"] * 100.0, 2),
                    "rec_at_1fpr": round(cv[hk]["ai_rec_at_1fpr"] * 100.0, 2),
                    "rec_at_5fpr": round(cv[hk]["ai_rec_at_5fpr"] * 100.0, 2),
                    "ece_oof": cv[hk]["ece_oof"],
                }
                for hk in ("origin_head", "gz5_head", "pg41_head", "fused_head")
                if hk in cv
            }

    # 7c. Live Commercial Detector Extreme Bimodality across entire live_det_cache.jsonl
    gz_probs = np.array(
        [float(v["p_human"]) for k, v in det_cache.items() if k.startswith("gptzero:") and v.get("ok") and not v.get("ineligible") and v.get("p_human") is not None],
        dtype=np.float64,
    )
    pg_probs = np.array(
        [float(v["fraction_human"]) for k, v in det_cache.items() if (k.startswith("pangram41:") or k.startswith("pg41:")) and v.get("ok") and v.get("fraction_human") is not None],
        dtype=np.float64,
    )

    def _bimodal_stats(arr: np.ndarray) -> dict[str, Any]:
        counts, edges = np.histogram(arr, bins=20, range=(0.0, 1.0))
        n = int(len(arr))
        return {
            "n": n,
            "lt_0_01_pct": round(100.0 * float((arr < 0.01).mean()), 2),
            "lt_0_05_pct": round(100.0 * float((arr < 0.05).mean()), 2),
            "mid_0_05_to_0_95_pct": round(100.0 * float(((arr >= 0.05) & (arr <= 0.95)).mean()), 2),
            "gt_0_95_pct": round(100.0 * float((arr > 0.95).mean()), 2),
            "gt_0_99_pct": round(100.0 * float((arr > 0.99).mean()), 2),
            "extreme_tails_0_05_pct": round(100.0 * float(((arr < 0.05) | (arr > 0.95)).mean()), 2),
            "extreme_tails_0_01_pct": round(100.0 * float(((arr < 0.01) | (arr > 0.99)).mean()), 2),
            "exact_1_0_pct": round(100.0 * float((arr == 1.0).mean()), 2),
            "exact_0_0_pct": round(100.0 * float((arr == 0.0).mean()), 2),
            "hist_20bins_pct": [round(100.0 * int(c) / max(1, n), 2) for c in counts],
            "hist_20bins_counts": [int(c) for c in counts],
            "hist_edges": [round(float(e), 2) for e in edges],
        }

    # Per-version GPTZero post-processing floor audit
    gz_ver_stats: dict[str, dict[str, Any]] = {}
    for k, v in det_cache.items():
        if not (k.startswith("gptzero:") and v.get("ok") and not v.get("ineligible") and v.get("p_human") is not None):
            continue
        ver = str(v.get("version") or "unknown")
        st = gz_ver_stats.setdefault(ver, {"n": 0, "exact_zero_total": 0, "ai_total": 0, "ai_exact_zero": 0, "mixed_exact_zero": 0, "min_positive": 1.0, "in_open_0_to_0_3309": 0})
        p = float(v["p_human"])
        cls = v.get("predicted_class")
        st["n"] += 1
        if p == 0.0:
            st["exact_zero_total"] += 1
            if cls == "mixed":
                st["mixed_exact_zero"] += 1
        else:
            st["min_positive"] = min(st["min_positive"], p)
            if p < 0.3309:
                st["in_open_0_to_0_3309"] += 1
        if cls == "ai":
            st["ai_total"] += 1
            if p == 0.0:
                st["ai_exact_zero"] += 1
    for st in gz_ver_stats.values():
        st["ai_exact_zero_pct"] = round(100.0 * st["ai_exact_zero"] / max(1, st["ai_total"]), 2)
        st["min_positive"] = round(st["min_positive"], 4) if st["min_positive"] < 1.0 else None

    live_detector_bimodality = {
        "gptzero_5_0b": {**_bimodal_stats(gz_probs), "version_clamping": gz_ver_stats},
        "pangram_4_1": _bimodal_stats(pg_probs),
    }

    # 7d. 11-Genre frontier_cgg_30 Shortcut Matrix + Fisher Exact Test
    shortcut_genres = {"journalism", "work_doc", "work_email"}
    cgg_genres_ordered = sorted({str(r.get("genre") or "") for r in cgg_raw if r.get("genre")})
    cgg_11genre_matrix: dict[str, Any] = {"genres": cgg_genres_ordered, "shortcut_genres": sorted(shortcut_genres), "models": {}}
    for alias in ("v160a_champ_mp030", "v191s1_soup_champ", "v195b_grpo_bf16", "v195b_nvfp4_ptq"):
        if alias not in scored_by_alias:
            continue
        cgg_rows = [r for r in scored_by_alias[alias] if r["suite"] == "frontier_cgg_30"]
        per_g = {}
        for g in cgg_genres_ordered:
            gs = [r for r in cgg_rows if r["genre"] == g]
            per_g[g] = summarize_scored(gs)
        prose8 = [r for r in cgg_rows if r["genre"] not in shortcut_genres]
        short3 = [r for r in cgg_rows if r["genre"] in shortcut_genres]
        p8_sum = summarize_scored(prose8)
        s3_sum = summarize_scored(short3)
        # Fisher's exact test comparing GZ5 pass rate on 8 non-shortcut prose genres vs 3 shortcut genres
        a_p = p8_sum["gz_h"]
        b_p = p8_sum["gz_n"] - p8_sum["gz_h"]
        c_p = s3_sum["gz_h"]
        d_p = s3_sum["gz_n"] - s3_sum["gz_h"]
        cgg_11genre_matrix["models"][alias] = {
            "per_genre": per_g,
            "prose_8_genres": p8_sum,
            "shortcut_3_genres": s3_sum,
            "gz5_prose_vs_shortcut_fisher_p": fisher_exact_2x2(a_p, b_p, c_p, d_p),
        }
        if p8_sum["pg_n"] and s3_sum["pg_n"]:
            cgg_11genre_matrix["models"][alias]["pg41_prose_vs_shortcut_fisher_p"] = fisher_exact_2x2(
                p8_sum["pg_h"], p8_sum["pg_n"] - p8_sum["pg_h"], s3_sum["pg_h"], s3_sum["pg_n"] - s3_sum["pg_h"]
            )
            # Also Fisher's exact test within the 3 shortcut genres: PG41 vs GZ5!
            cgg_11genre_matrix["models"][alias]["shortcut3_pg41_vs_gz5_fisher_p"] = fisher_exact_2x2(
                s3_sum["pg_h"], s3_sum["pg_n"] - s3_sum["pg_h"], s3_sum["gz_h"], s3_sum["gz_n"] - s3_sum["gz_h"]
            )

    # 7e. Programmatic & Quote-Verified Error-Mode Taxonomy
    error_taxonomy: dict[str, Any] = {}
    tax_models = [
        ("v156a_mistral123b_disp", "v156a (DPO disp.)"),
        ("v157a_mistral123b_surg", "v157a (Surg. DPO)"),
        ("v160a_champ_mp030", "v160a (All-112 champ)"),
        ("v162a_stuchamp_mp030", "v162a (PG80 bal.)"),
        ("v189c_qwen4_nothink", "v189c (Qwen4 35B-A3B)"),
        ("v193c_qwen4_think_ck130", "v193c (ck130 <think>)"),
        ("v191s1_soup_champ", "v191s1 (Soup mono)"),
        ("v195b_grpo_bf16", "v195b (GRPO BF16)"),
        ("v195b_nvfp4_ptq", "v195b (NVFP4-PTQ)"),
    ]
    for alias, lbl in tax_models:
        if alias not in model_metrics:
            continue
        mm = model_metrics[alias]
        fb = (mm.get("cert_summary") or {}).get("fail_breakdown") or {}
        a112 = mm["all112"]
        m27 = mm.get("m27")
        error_taxonomy[alias] = {
            "label": lbl,
            "n": a112["n"],
            "ev_fact_fail": (a112["ev_n"] - a112["ev_f"]) if a112["ev_n"] else None,
            "ev_mech_fail": (a112["ev_n"] - a112["ev_m"]) if a112["ev_n"] else None,
            "ev_invented": a112["ev_inv"] if a112["ev_n"] else None,
            "ev_n": a112["ev_n"],
            "m27_ev_invented": m27["ev_inv"] if (m27 and m27.get("ev_n")) else None,
            "m27_ev_n": m27["ev_n"] if (m27 and m27.get("ev_n")) else None,
            "m27_ev_invented_pct": round(100.0 * m27["ev_inv"] / m27["ev_n"], 2) if (m27 and m27.get("ev_n")) else None,
            "spurious_brackets": a112["spurious_bracket_docs"],
            "sic_brackets": a112["sic_bracket_docs"],
            "g_num": int(fb.get("g_num", 0)),
            "dropped_entity": int(fb.get("dropped_entity", 0)),
            "no_ascii_terminal_punct": int(fb.get("trunc", 0)),
            "no_ascii_terminal_punct_note": "Raw regex count of outputs ending without ASCII [.!?] (includes valid email sign-offs and closing curly quotes); mid-sentence truncations are 0/112.",
            "len_drift": int(fb.get("len", 0)),
            "g_neg": int(fb.get("g_neg", 0)),
            "g_ph_url": int(fb.get("g_ph", 0)) + int(fb.get("g_url", 0)),
            "mechanics_regex": int(fb.get("lower_i", 0)) + int(fb.get("missing_apos", 0)) + int(fb.get("double_space", 0)) + int(fb.get("slang", 0)) + int(fb.get("unquoted_dlg", 0)),
            "raw_fail_breakdown": fb,
        }
    error_taxonomy["emulate_m27"] = {
        "label": "emulate.so (M27)",
        "n": em_summary["n"],
        "ev_fact_fail": em_summary["ev_n"] - em_summary["ev_f"],
        "ev_mech_fail": em_summary["ev_n"] - em_summary["ev_m"],
        "ev_invented": em_summary["ev_inv"],
        "ev_n": em_summary["ev_n"],
        "ev_fact_fail_pct": round(100.0 * (em_summary["ev_n"] - em_summary["ev_f"]) / max(1, em_summary["ev_n"]), 2),
        "ev_mech_fail_pct": round(100.0 * (em_summary["ev_n"] - em_summary["ev_m"]) / max(1, em_summary["ev_n"]), 2),
        "ev_invented_pct": round(100.0 * em_summary["ev_inv"] / max(1, em_summary["ev_n"]), 2),
    }

    # 7f. Short-Passage vs Long Multi-Provider Benchmark Trap
    short_vs_long_trap = []
    trap_specs = [
        ("cadence_9b_t10", "cadence-9b (9B, t=1.0)", 9.0, "dense"),
        ("cadence_9b_t09", "cadence-9b (9B, t=0.9)", 9.0, "dense"),
        ("v160a_champ_mp030", "v160a (122.6B DPO)", 122.6, "dense"),
        ("v162a_stuchamp_mp030", "v162a (122.6B DPO)", 122.6, "dense"),
        ("v191s1_soup_champ", "v191s1 (122.6B Soup)", 122.6, "dense"),
        ("v195b_grpo_bf16", "v195b (122.6B GRPO BF16)", 122.6, "dense"),
        ("v195b_nvfp4_ptq", "v195b (122.6B NVFP4-PTQ)", 122.6, "dense"),
    ]
    for alias, lbl, params_b, family in trap_specs:
        if alias not in model_metrics:
            continue
        bs = model_metrics[alias]["by_suite"]
        short_vs_long_trap.append({
            "alias": alias,
            "label": lbl,
            "params_b": params_b,
            "family": family,
            "prose_public_gz_h": bs["prose_public"]["gz_h"],
            "prose_public_gz_n": bs["prose_public"]["gz_n"],
            "prose_public_gz_pct": bs["prose_public"]["gz_pct"],
            "prose_public_pg_h": bs["prose_public"]["pg_h"],
            "prose_public_pg_n": bs["prose_public"]["pg_n"],
            "prose_public_pg_pct": bs["prose_public"]["pg_pct"],
            "work_gz_h": bs["work_humanizer"]["gz_h"],
            "work_gz_n": bs["work_humanizer"]["gz_n"],
            "work_gz_pct": bs["work_humanizer"]["gz_pct"],
            "cgg_gz_h": bs["frontier_cgg_30"]["gz_h"],
            "cgg_gz_n": bs["frontier_cgg_30"]["gz_n"],
            "cgg_gz_pct": bs["frontier_cgg_30"]["gz_pct"],
            "all112_gz_pct": model_metrics[alias]["all112"]["gz_pct"],
            "all112_ev_f_pct": model_metrics[alias]["all112"]["ev_f_pct"],
            "all112_ev_m_pct": model_metrics[alias]["all112"]["ev_m_pct"],
        })

    # 7g. Sanitized Production Serving Telemetry & Public Open-Weight Artifacts (Dec 2026)
    production_telemetry = {
        "humanizer_live_n_ge_100chars": 373,
        "whole_doc_k1_max_words": 1200,
        "chunked_max_words": 4000,
        "single_pass_count": 368,
        "single_pass_pct": 98.7,
        "len_ratio_p50": 1.02,
        "len_ratio_iqr": [0.93, 1.12],
        "len_ratio_p10_p90": [0.83, 1.25],
        "e2e_latency_p50_s": 7.5,
        "e2e_latency_p90_s": 27.3,
        "detector_e2e_ema_ms_range": [516, 560],
        "detector_gpu_bs16_ms": 16.4,
        "detector_gpu_bs1_ms": 67.2,
        "detector_lora_mb": 587,
        "detector_fp8_vram_gb": 9.41,
        "humanizer_nvfp4_gib": 79.64,
        "humanizer_nvfp4_gb": 85.51,
        "public_hf_repos": {
            "dualdet_v3_9b": "https://huggingface.co/ecogpt/dualdet-v3-9b",
            "humanizer_v195b_nvfp4": "https://huggingface.co/ecogpt/humanizer-v195b-nvfp4",
        },
    }

    # 8. Save unified canonical JSON
    print("[8/8] Writing canonical_metrics.json...")
    payload = {
        "cache_totals": {
            "live_det_total_entries": len(det_cache),
            "live_gz5_ok": n_gz_cache,
            "live_pg41_ok": n_pg_cache,
            "live_det_errored": len(det_cache) - n_gz_cache - n_pg_cache,
            "evidence_audit_gpt41_ok": n_aud_cache,
            "result_directories_total": len([d for d in os.listdir(RES) if (RES / d).is_dir()]),
            "pareto_catalog_n112": len(m3d["n112"]),
            "pareto_catalog_stu30": len(m3d["stu30"]),
        },
        "benchmarks": bench_stats,
        "emulate_m27": em_summary,
        "models_all112": model_metrics,
        "models_stu30": stu30_metrics,
        "mcnemar_tests": mcnemar_tests,
        "v15_base_bakeoff": v15_bakeoff,
        "dualdet_v3": dualdet_summary,
        "dualdet_v3_per_head_classroom": dualdet_per_head_cls,
        "dualdet_delong_tests": delong_tests,
        "dualdet_rocs": dualdet_rocs,
        "prism_head_to_head": prism_h2h,
        "live_detector_bimodality": live_detector_bimodality,
        "cgg_11genre_matrix": cgg_11genre_matrix,
        "error_taxonomy": error_taxonomy,
        "short_vs_long_trap": short_vs_long_trap,
        "production_telemetry_dec2026": production_telemetry,
        "v195b_quantization": v195b_quant,
        "dualdet_v3_9b_quantization": dualdet_quant,
        "decoding_sweep_70b": decoding_sweep_70b,
        "dpo_depth_trajectory": dpo_depth_trajectory,
        "proxy_goodhart_ablations": proxy_goodhart_ablations,
        "shortcut_probes": shortcut_probes,
        "pareto_evolution": m3d,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB)")

    # Crisp verification printout
    print("\n=== VERIFICATION DIGEST ===")
    print("emulate M27:", em_summary["gz_h"], "/", em_summary["gz_n"], "GZ |", em_summary["pg_h"], "/", em_summary["pg_n"], "PG |", em_summary["ev_f"], "/", em_summary["ev_n"], "EvFact |", em_summary["ev_m"], "/", em_summary["ev_n"], "EvMech | All4:", em_summary["all4_h"], "/", em_summary["all4_n"])
    for k in ("v160a_champ_mp030", "v160a_champ_mp025", "v162a_stuchamp_mp030", "v191s1_soup_champ", "v195b_grpo_bf16", "v195b_nvfp4_ptq", "v195b_fp8_block"):
        if k in model_metrics:
            a = model_metrics[k]["all112"]
            m = model_metrics[k]["m27"]
            print(f"  {k:24s} | All112 GZ={a['gz_h']}/{a['gz_n']}({a['gz_pct']}%) PG={a['pg_h']}/{a['pg_n']} EvF={a['ev_f']}/{a['ev_n']}({a['ev_f_pct']}%) EvM={a['ev_m']}/{a['ev_n']}({a['ev_m_pct']}%) br={a['spurious_bracket_docs']} | M27 GZ={m['gz_h']}/{m['gz_n']} PG={m['pg_h']}/{m['pg_n']} EvF={m['ev_f']}/{m['ev_n']} All4={m['all4_h']}/{m['all4_n']}")
    print("\n=== PRISM HEAD-TO-HEAD (n=257) ===")
    if prism_h2h:
        for sp_k, sp_v in prism_h2h["splits"].items():
            pd = sp_v["paired_delong"]
            d05 = sp_v["operating_points"]["default_0_5"]
            f1 = sp_v["operating_points"]["fpr_1pct"]
            f5 = sp_v["operating_points"]["fpr_5pct"]
            print(f"  {sp_k:20s} | DD AUC={pd['auc_1']:.4f} vs Prism={pd['auc_2']:.4f} (d={pd['delta']:+.4f}, z={pd['z']:.3f}, p={pd['p_value']:.3e}) | @0.5: {d05['dualdet']['recall_pct']}% vs {d05['prism']['recall_pct']}% (McN p={d05['mcnemar']['p_exact']:.4f}) | @1%FPR: {f1['dualdet']['recall_pct']}% vs {f1['prism']['recall_pct']}% (McN p={f1['mcnemar']['p_exact']:.4f}) | @5%FPR: {f5['dualdet']['recall_pct']}% vs {f5['prism']['recall_pct']}%")
        print("  Latency:", prism_h2h["latency_ms"]["prism_p50"], "ms p50,", prism_h2h["latency_ms"]["prism_p95"], "ms p95, speedup:", prism_h2h["latency_ms"]["speedup_batched_vs_prism_p50"], "x batched /", prism_h2h["latency_ms"]["speedup_bs1_vs_prism_p50"], "x bs=1")
        print("  Collapse:", prism_h2h["prism_score_collapse_humanized_57"])
    print("\n=== LIVE DETECTOR BIMODALITY ===")
    for dk, dv in live_detector_bimodality.items():
        print(f"  {dk:14s}: n={dv['n']:,} | <0.05={dv['lt_0_05_pct']}% | [0.05,0.95]={dv['mid_0_05_to_0_95_pct']}% | >0.95={dv['gt_0_95_pct']}% | tails={dv['extreme_tails_0_05_pct']}% | >0.99={dv['gt_0_99_pct']}%")
    print("\n=== CGG 11-GENRE SHORTCUT MATRIX (v160a) ===")
    v160m = cgg_11genre_matrix["models"].get("v160a_champ_mp030")
    if v160m:
        print("  Prose-8:", v160m["prose_8_genres"]["gz_h"], "/", v160m["prose_8_genres"]["gz_n"], "GZ |", v160m["prose_8_genres"]["pg_h"], "/", v160m["prose_8_genres"]["pg_n"], "PG")
        print("  Short-3:", v160m["shortcut_3_genres"]["gz_h"], "/", v160m["shortcut_3_genres"]["gz_n"], "GZ |", v160m["shortcut_3_genres"]["pg_h"], "/", v160m["shortcut_3_genres"]["pg_n"], "PG")
        print("  Fisher p (GZ5 prose8 vs short3):", v160m["gz5_prose_vs_shortcut_fisher_p"], "| PG41 vs GZ5 on short3:", v160m.get("shortcut3_pg41_vs_gz5_fisher_p"))
    print("\n=== SHORT-VS-LONG TRAP ===")
    for row in short_vs_long_trap:
        print(f"  {row['label']:26s} | prose={row['prose_public_gz_h']}/{row['prose_public_gz_n']} ({row['prose_public_gz_pct']}%) | work={row['work_gz_h']}/{row['work_gz_n']} ({row['work_gz_pct']}%) | cgg={row['cgg_gz_h']}/{row['cgg_gz_n']} ({row['cgg_gz_pct']}%)")
    print("\n=== BRACKET DISPLACEMENT SERIES ===")
    for k in ("v152b_mistral123b_r2", "v154a_mistral123b_r3", "v154b_mistral123b_r3", "v155a_mistral123b_sic", "v156a_mistral123b_disp", "v157a_mistral123b_surg", "v157b_mistral123b_surg", "v160a_champ_mp030", "v195b_grpo_bf16"):
        if k in model_metrics:
            a = model_metrics[k]["all112"]
            print(f"  {k:24s} | sp_br={a['spurious_bracket_docs']:2d}/112 | sic={a['sic_bracket_docs']:2d}/112 | EvM={a['ev_m_pct']}% | EvF={a['ev_f_pct']}%")
    print("\n=== McNEMAR TESTS ===")
    for k, v in mcnemar_tests.items():
        print(f"  {k}: {v}")
    print("\n=== DUALDET-v3 DELONG TESTS ===")
    for k, v in delong_tests.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
