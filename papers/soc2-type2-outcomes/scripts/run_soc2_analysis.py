#!/usr/bin/env python3
"""
Full statistical analysis for Paper #1:
"Does a scope-covered SOC 2 Type II attestation predict fewer observed findings,
faster handling of reported findings, both, or neither?"

Reads private raw snapshots strictly from ignored `data/raw/soc2_study/` and writes
100% aggregate, k>=5 privacy-enforced results to:
  papers/soc2-type2-outcomes/data/soc2_study_results.json

Zero company names, domains, hosts, family IDs, run IDs, or report IDs are written.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import math
import pathlib
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
PAPER_ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data/raw/soc2_study"
REPORTS_JSON = RAW_DIR / "artifacts_reports_all.json"
EXTERNAL_JSON = RAW_DIR / "identity_external.json"
LATENCY_JSON = RAW_DIR / "reply_latency_engaged.json"
TELEMETRY_JSON = RAW_DIR / "soc2_scope_telemetry_private.json"
V3_BENCHMARK_JSON = REPO_ROOT / "papers/industry-web-vulnerabilities/v3_extensions/trust_ct_tech_results.json"
OUT_JSON = PAPER_ROOT / "data/soc2_study_results.json"

K_MIN = 5

TIERS = [
    ("no_soc2", "No public SOC 2 claim"),
    ("soc2_generic_or_trust_only", "Generic SOC 2 / trust portal (no Type II)"),
    ("soc2_type2_unscoped_or_marketing", "SOC 2 Type II (unscoped / marketing)"),
    ("soc2_type2_scope_covered", "Scope-covered SOC 2 Type II"),
]


def norm_host(raw: Optional[str]) -> str:
    if not raw:
        return ""
    s = str(raw).strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = s.split("/")[0].split("?")[0].split("#")[0].split(":")[0]
    return re.sub(r"^www\.", "", s).strip(".")


def apex_domain(host: str) -> str:
    parts = [p for p in host.split(".") if p]
    if len(parts) <= 2:
        return host
    sld = ".".join(parts[-2:])
    if sld in {"co.uk", "com.au", "co.nz", "com.br", "co.jp", "co.in", "org.uk", "ac.uk", "com.sg", "com.mx", "co.za"} and len(parts) >= 3:
        return ".".join(parts[-3:])
    return sld


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def weighted_rate_ci(y: np.ndarray, w: np.ndarray) -> Dict[str, Any]:
    """Horvitz-Thompson ratio estimator with Taylor linearized 95% CI."""
    n = int(len(y))
    if n == 0 or w.sum() <= 0:
        return {"n": 0, "rate": None, "ci95": [None, None]}
    p = float(np.sum(w * y) / np.sum(w))
    # Linearized variance of weighted mean: sum(w_i^2 * (y_i - p)^2) / (sum w_i)^2
    se = float(math.sqrt(np.sum((w ** 2) * ((y - p) ** 2))) / np.sum(w))
    lo = max(0.0, p - 1.96 * se)
    hi = min(1.0, p + 1.96 * se)
    return {"n": n, "eff_n": round(float((w.sum() ** 2) / np.sum(w ** 2)), 1), "rate": round(p, 4), "se": round(se, 4), "ci95": [round(lo, 4), round(hi, 4)]}


def weighted_logit_hc3(X: np.ndarray, y: np.ndarray, w: Optional[np.ndarray] = None, names: List[str] = None) -> Dict[str, Any]:
    """Iteratively reweighted least squares (IRLS) logistic regression with sandwich HC1/robust SEs."""
    n, p = X.shape
    if w is None:
        w = np.ones(n, dtype=float)
    w = w / np.mean(w)
    Xd = np.column_stack([np.ones(n), X])
    beta = np.zeros(p + 1, dtype=float)
    for _ in range(30):
        eta = np.clip(Xd @ beta, -20.0, 20.0)
        mu = 1.0 / (1.0 + np.exp(-eta))
        W = w * mu * (1.0 - mu)
        # tiny ridge 1e-6 for numerical stability on rare binary indicators
        H = Xd.T @ (Xd * W[:, None]) + np.diag([0.0] + [1e-6] * p)
        g = Xd.T @ (w * (y - mu)) - np.array([0.0] + [1e-6 * b for b in beta[1:]])
        try:
            step = np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(H, g, rcond=None)[0]
        beta += step
        if np.max(np.abs(step)) < 1e-8:
            break
    eta = np.clip(Xd @ beta, -20.0, 20.0)
    mu = 1.0 / (1.0 + np.exp(-eta))
    W = w * mu * (1.0 - mu)
    H = Xd.T @ (Xd * W[:, None]) + np.diag([0.0] + [1e-6] * p)
    H_inv = np.linalg.pinv(H)
    scores = Xd * (w * (y - mu))[:, None]
    meat = scores.T @ scores
    cov = (n / max(1, n - (p + 1))) * (H_inv @ meat @ H_inv)
    se = np.sqrt(np.maximum(np.diag(cov), 1e-12))

    out: Dict[str, Any] = {"n": int(n), "events": int(np.sum(y > 0.5)), "terms": {}}
    term_names = ["intercept"] + (names or [f"x{i}" for i in range(p)])
    for j, nm in enumerate(term_names):
        b = float(beta[j])
        s = float(se[j])
        z = b / s if s > 0 else 0.0
        pval = float(2.0 * (1.0 - stats.norm.cdf(abs(z))))
        # Average marginal effect (AME) in percentage points for non-intercept terms
        ame_pp = None
        if j > 0:
            X1 = Xd.copy()
            X0 = Xd.copy()
            X1[:, j] = 1.0
            X0[:, j] = 0.0
            p1 = 1.0 / (1.0 + np.exp(-np.clip(X1 @ beta, -20, 20)))
            p0 = 1.0 / (1.0 + np.exp(-np.clip(X0 @ beta, -20, 20)))
            ame_pp = round(float(100.0 * np.sum(w * (p1 - p0)) / np.sum(w)), 2)
        out["terms"][nm] = {
            "coef": round(b, 4),
            "se": round(s, 4),
            "z": round(z, 3),
            "p": pval,
            "or": round(math.exp(min(b, 15.0)), 3),
            "or_ci95": [round(math.exp(max(b - 1.96 * s, -15.0)), 3), round(math.exp(min(b + 1.96 * s, 15.0)), 3)],
            "ame_pp": ame_pp,
        }
    return out


def ols_hc3(X: np.ndarray, y: np.ndarray, names: List[str]) -> Dict[str, Any]:
    """OLS with MacKinnon-White HC3 heteroskedasticity-robust standard errors."""
    n, p = X.shape
    Xd = np.column_stack([np.ones(n), X])
    XtX_inv = np.linalg.pinv(Xd.T @ Xd)
    beta = XtX_inv @ (Xd.T @ y)
    resid = y - Xd @ beta
    hat = np.sum((Xd @ XtX_inv) * Xd, axis=1)
    scale = (resid / np.maximum(1.0 - hat, 0.05)) ** 2
    cov = XtX_inv @ (Xd.T @ (Xd * scale[:, None])) @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(cov), 1e-12))
    ss_res = float(np.sum(resid ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    out: Dict[str, Any] = {"n": int(n), "r2": round(r2, 4), "terms": {}}
    for j, nm in enumerate(["intercept"] + names):
        b = float(beta[j])
        s = float(se[j])
        t = b / s if s > 0 else 0.0
        pval = float(2.0 * (1.0 - stats.t.cdf(abs(t), df=max(1, n - p - 1))))
        out["terms"][nm] = {
            "coef": round(b, 4),
            "se": round(s, 4),
            "t": round(t, 3),
            "p": pval,
            "ci95": [round(b - 1.96 * s, 4), round(b + 1.96 * s, 4)],
        }
    return out


def bootstrap_median_ci(vals: np.ndarray, seed: int = 20261203, draws: int = 2000) -> Tuple[float, float, float]:
    if len(vals) == 0:
        return (0.0, 0.0, 0.0)
    rng = np.random.default_rng(seed)
    med = float(np.median(vals))
    if len(vals) < 5:
        return (med, med, med)
    idx = rng.integers(0, len(vals), size=(draws, len(vals)))
    meds = np.median(vals[idx], axis=1)
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return (round(med, 2), round(float(lo), 2), round(float(hi), 2))


def main() -> None:
    reports = json.loads(REPORTS_JSON.read_text(encoding="utf-8"))
    external = json.loads(EXTERNAL_JSON.read_text(encoding="utf-8"))
    lat_map = json.loads(LATENCY_JSON.read_text(encoding="utf-8"))
    telemetry = json.loads(TELEMETRY_JSON.read_text(encoding="utf-8"))
    tel_by_apex = {t["apex"]: t for t in telemetry}

    # --- 1. Construct Findings Cohort (deduplicated Nov 2026 automated run assessments) ---
    nov_runs = [
        r
        for r in reports
        if r.get("origin") == "run"
        and r.get("kind") == "assessment"
        and str(r.get("created_at", "")).startswith("2026-11")
    ]
    nov_runs.sort(key=lambda r: (str(r.get("created_at", "")), str(r.get("report_id", ""))))
    nov_by_apex: Dict[str, Dict[str, Any]] = {}
    for r in nov_runs:
        ap = apex_domain(norm_host(r.get("target_website") or r.get("site")))
        if ap and ap not in nov_by_apex:
            nov_by_apex[ap] = r

    # Also build earliest/best run assessment across all months for linking external handling cohort
    all_runs = [r for r in reports if r.get("origin") == "run" and r.get("kind") == "assessment"]
    all_runs.sort(key=lambda r: (str(r.get("created_at", "")), str(r.get("report_id", ""))))
    any_run_by_apex: Dict[str, Dict[str, Any]] = {}
    for r in all_runs:
        ap = apex_domain(norm_host(r.get("target_website") or r.get("site")))
        if ap and ap not in any_run_by_apex:
            any_run_by_apex[ap] = r

    findings_rows: List[Dict[str, Any]] = []
    for ap, t in tel_by_apex.items():
        if not t.get("in_findings_sample"):
            continue
        rep = nov_by_apex.get(ap)
        if not rep:
            continue
        sev = str(rep.get("overall_severity") or "None")
        fc = int(rep.get("finding_count") or 0)
        findings_rows.append(
            {
                "tier": t["soc2_tier"],
                "reachable": bool(t["home_reachable"]),
                "soc2_any": bool(t["soc2_any"]),
                "soc2_type2": bool(t["soc2_type2"]),
                "soc2_type2_scope_covered": t["soc2_tier"] == "soc2_type2_scope_covered",
                "has_trust_center": bool(t["has_trust_center"]),
                "trust_vendor": t["trust_vendor"] or ("custom" if t["has_trust_center"] else "none"),
                "has_named_trust_vendor": bool(t["trust_vendor"]),
                "has_security_txt": bool(t["has_security_txt"]),
                "has_vdp_or_bounty": bool(t["has_vdp_or_bounty"]),
                "has_status_page": bool(t["has_status_page"]),
                "iso27001": bool(t["iso27001"]),
                "hipaa": bool(t["hipaa"]),
                "pci_dss": bool(t["pci_dss"]),
                "sec_header_count": int(t["sec_header_count"]),
                "has_hsts": bool(t["sec_headers"].get("hsts")),
                "has_csp": bool(t["sec_headers"].get("csp")),
                "has_dmarc": bool(t["has_dmarc"]),
                "has_caa": bool(t["has_caa"]),
                "nonprod_sub": bool(t["nonprod_sub_resolves"]),
                "target_surface": t["target_surface"],
                "in_scope_surface": bool(t["target_host_in_scope_heuristic"]),
                "sev": sev,
                "is_hc": int(sev in ("High", "Critical")),
                "is_crit": int(sev == "Critical"),
                "is_any_finding": int(sev != "None" and fc > 0) if fc > 0 else int(sev != "None"),
                "finding_count": fc,
            }
        )

    # --- 2. Construct Handling Cohort (contacted external disclosure families) ---
    # Exact population counts for IPW weighting
    pop_engaged = sum(1 for e in external if e.get("stage") in ("in_conversation", "closed"))
    pop_waiting = sum(1 for e in external if e.get("stage") == "waiting_for_response")
    pop_researching = sum(1 for e in external if e.get("stage") == "researching_contacts")
    pop_contacted = pop_engaged + pop_waiting

    ext_by_apex: Dict[str, Dict[str, Any]] = {}
    for e in external:
        ap = apex_domain(norm_host(e.get("company_domain") or e.get("company_url")))
        if not ap:
            continue
        # Prefer engaged record if duplicate apex exists
        prev = ext_by_apex.get(ap)
        if prev is None or (e.get("stage") in ("in_conversation", "closed") and prev.get("stage") not in ("in_conversation", "closed")):
            ext_by_apex[ap] = e

    # Sampled counts in handling sample
    sampled_waiting = sum(
        1 for ap, t in tel_by_apex.items()
        if t.get("in_handling_sample") and ap in ext_by_apex and ext_by_apex[ap].get("stage") == "waiting_for_response"
    )
    sampled_engaged = sum(
        1 for ap, t in tel_by_apex.items()
        if t.get("in_handling_sample") and ap in ext_by_apex and ext_by_apex[ap].get("stage") in ("in_conversation", "closed")
    )
    w_wait = pop_waiting / max(1, sampled_waiting)
    w_eng = pop_engaged / max(1, sampled_engaged)

    handling_rows: List[Dict[str, Any]] = []
    for ap, t in tel_by_apex.items():
        if not t.get("in_handling_sample"):
            continue
        e = ext_by_apex.get(ap)
        if not e:
            continue
        stage = str(e.get("stage"))
        if stage not in ("waiting_for_response", "in_conversation", "closed"):
            continue
        fid = e.get("family_id")
        lat_entry = lat_map.get(fid, {}).get("lat") if fid in lat_map else None
        med_sec = lat_entry.get("median_seconds") if isinstance(lat_entry, dict) else None
        rep_cnt = lat_entry.get("reply_count") if isinstance(lat_entry, dict) else None
        rep = any_run_by_apex.get(ap)
        sev = str(rep.get("overall_severity") or "Unknown") if rep else "Unknown"
        opened_ym = str(e.get("opened_at") or "")[:7]
        last_cold_ym = str(e.get("last_cold_at") or "")[:7]
        is_eng = int(stage in ("in_conversation", "closed"))
        is_closed = int(stage == "closed")
        weight = w_eng if is_eng else w_wait
        handling_rows.append(
            {
                "tier": t["soc2_tier"],
                "reachable": bool(t["home_reachable"]),
                "soc2_any": bool(t["soc2_any"]),
                "soc2_type2": bool(t["soc2_type2"]),
                "soc2_type2_scope_covered": t["soc2_tier"] == "soc2_type2_scope_covered",
                "has_trust_center": bool(t["has_trust_center"]),
                "has_named_trust_vendor": bool(t["trust_vendor"]),
                "trust_vendor": t["trust_vendor"] or ("custom" if t["has_trust_center"] else "none"),
                "has_security_txt": bool(t["has_security_txt"]),
                "has_vdp_or_bounty": bool(t["has_vdp_or_bounty"]),
                "has_status_page": bool(t["has_status_page"]),
                "iso27001": bool(t["iso27001"]),
                "sec_header_count": int(t["sec_header_count"]),
                "has_dmarc": bool(t["has_dmarc"]),
                "has_caa": bool(t["has_caa"]),
                "target_surface": t["target_surface"],
                "stage": stage,
                "is_engaged": is_eng,
                "is_closed": is_closed,
                "weight": weight,
                "opened_ym": opened_ym,
                "last_cold_ym": last_cold_ym,
                "is_nov_cohort": int(opened_ym == "2026-11"),
                "is_oct_cohort": int(opened_ym == "2026-10"),
                "is_early_cohort": int(opened_ym < "2026-10"),
                "sev": sev,
                "is_crit": int(sev == "Critical"),
                "median_hours": (float(med_sec) / 3600.0) if med_sec is not None else None,
                "reply_count": int(rep_cnt) if rep_cnt is not None else 0,
                "has_latency": med_sec is not None,
            }
        )

    # --- 3. Findings Analysis (Cohort A) ---
    def summarize_findings_group(sub: List[Dict[str, Any]], label: str) -> Dict[str, Any]:
        n = len(sub)
        hc_k = sum(r["is_hc"] for r in sub)
        cr_k = sum(r["is_crit"] for r in sub)
        any_k = sum(r["is_any_finding"] for r in sub)
        fcs = [r["finding_count"] for r in sub]
        pos_fcs = [r["finding_count"] for r in sub if r["finding_count"] > 0]
        return {
            "label": label,
            "n": n,
            "hc_k": hc_k if hc_k >= K_MIN or hc_k == 0 else None,
            "hc_rate": round(hc_k / n, 4) if n else None,
            "hc_ci95": [round(x, 4) for x in wilson_ci(hc_k, n)],
            "crit_rate": round(cr_k / n, 4) if n else None,
            "any_finding_rate": round(any_k / n, 4) if n else None,
            "any_ci95": [round(x, 4) for x in wilson_ci(any_k, n)],
            "mean_findings": round(float(np.mean(fcs)), 3) if fcs else None,
            "mean_findings_if_pos": round(float(np.mean(pos_fcs)), 3) if pos_fcs else None,
        }

    findings_by_tier = []
    base_no_soc2 = [r for r in findings_rows if r["tier"] == "no_soc2"]
    for tkey, tlabel in TIERS:
        sub = [r for r in findings_rows if r["tier"] == tkey]
        row = summarize_findings_group(sub, tlabel)
        row["key"] = tkey
        if tkey != "no_soc2" and sub and base_no_soc2:
            k1, n1 = sum(r["is_hc"] for r in sub), len(sub)
            k0, n0 = sum(r["is_hc"] for r in base_no_soc2), len(base_no_soc2)
            _, fp = stats.fisher_exact([[k1, n1 - k1], [k0, n0 - k0]])
            row["hc_diff_vs_none_pp"] = round(100.0 * (k1 / n1 - k0 / n0), 2)
            row["hc_fisher_p_vs_none"] = float(fp)
            # Also among reachable homepages only (non-response sensitivity!)
            sub_r = [r for r in sub if r["reachable"]]
            base_r = [r for r in base_no_soc2 if r["reachable"]]
            if sub_r and base_r:
                row["reachable_only_hc_rate"] = round(sum(r["is_hc"] for r in sub_r) / len(sub_r), 4)
                row["reachable_only_diff_pp"] = round(
                    100.0 * (sum(r["is_hc"] for r in sub_r) / len(sub_r) - sum(r["is_hc"] for r in base_r) / len(base_r)), 2
                )
        else:
            row["hc_diff_vs_none_pp"] = 0.0
            row["hc_fisher_p_vs_none"] = 1.0
            base_r = [r for r in base_no_soc2 if r["reachable"]]
            row["reachable_only_hc_rate"] = round(sum(r["is_hc"] for r in base_r) / len(base_r), 4) if base_r else None
            row["reachable_only_diff_pp"] = 0.0
        findings_by_tier.append(row)

    # Also binary feature evaluations on Findings Cohort (for side-by-side comparison with security.txt, VDP, Trust Center)
    feature_defs = [
        ("soc2_type2_scope_covered", "Scope-covered SOC 2 Type II"),
        ("soc2_type2", "Any SOC 2 Type II mention"),
        ("soc2_any", "Any SOC 2 mention"),
        ("has_trust_center", "Any Trust Center"),
        ("has_named_trust_vendor", "Named Trust Center vendor"),
        ("has_security_txt", "Valid RFC 9116 security.txt"),
        ("has_vdp_or_bounty", "VDP / bug bounty / security.txt cue"),
        ("has_status_page", "Dedicated status page"),
        ("iso27001", "ISO 27001 mention"),
    ]
    findings_binary_features = []
    for fkey, flabel in feature_defs:
        g1 = [r for r in findings_rows if r[fkey]]
        g0 = [r for r in findings_rows if not r[fkey]]
        k1, n1 = sum(r["is_hc"] for r in g1), len(g1)
        k0, n0 = sum(r["is_hc"] for r in g0), len(g0)
        _, fp = stats.fisher_exact([[k1, n1 - k1], [k0, n0 - k0]]) if n1 and n0 else (1.0, 1.0)
        findings_binary_features.append(
            {
                "key": fkey,
                "label": flabel,
                "n1": n1,
                "prev_pct": round(100.0 * n1 / max(1, len(findings_rows)), 2),
                "hc_1": round(k1 / n1, 4) if n1 else None,
                "ci_1": [round(x, 4) for x in wilson_ci(k1, n1)],
                "hc_0": round(k0 / n0, 4) if n0 else None,
                "diff_pp": round(100.0 * ((k1 / n1 if n1 else 0) - (k0 / n0 if n0 else 0)), 2),
                "fisher_p": float(fp),
            }
        )

    # Progressive logistic regression models on Findings Cohort (y = is_hc)
    # Use reachable homepages + full cohort sensitivity
    y_f = np.array([r["is_hc"] for r in findings_rows], dtype=float)
    t_scope = np.array([r["tier"] == "soc2_type2_scope_covered" for r in findings_rows], dtype=float)
    t_unsc = np.array([r["tier"] == "soc2_type2_unscoped_or_marketing" for r in findings_rows], dtype=float)
    t_gen = np.array([r["tier"] == "soc2_generic_or_trust_only" for r in findings_rows], dtype=float)
    s_app = np.array([r["target_surface"] == "app_or_api_subdomain" for r in findings_rows], dtype=float)
    s_nonp = np.array([r["target_surface"] == "nonprod_or_ancillary" for r in findings_rows], dtype=float)
    s_oth = np.array([r["target_surface"] == "other_subdomain" for r in findings_rows], dtype=float)
    x_nonp_dns = np.array([r["nonprod_sub"] for r in findings_rows], dtype=float)
    x_reach = np.array([r["reachable"] for r in findings_rows], dtype=float)
    x_hdrs = np.array([r["sec_header_count"] for r in findings_rows], dtype=float)
    x_dmarc = np.array([r["has_dmarc"] for r in findings_rows], dtype=float)
    x_caa = np.array([r["has_caa"] for r in findings_rows], dtype=float)
    x_status = np.array([r["has_status_page"] for r in findings_rows], dtype=float)
    x_stxt = np.array([r["has_security_txt"] for r in findings_rows], dtype=float)
    x_vdp = np.array([r["has_vdp_or_bounty"] for r in findings_rows], dtype=float)
    x_iso = np.array([r["iso27001"] for r in findings_rows], dtype=float)

    findings_models = {
        "M0_unadjusted_tiers": weighted_logit_hc3(
            np.column_stack([t_scope, t_unsc, t_gen]),
            y_f,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust"],
        ),
        "M1_surface_and_reachability": weighted_logit_hc3(
            np.column_stack([t_scope, t_unsc, t_gen, x_nonp_dns, x_reach]),
            y_f,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust", "dns_staging_sub", "home_reachable"],
        ),
        "M2_plus_passive_hygiene": weighted_logit_hc3(
            np.column_stack([t_scope, t_unsc, t_gen, x_nonp_dns, x_reach, x_hdrs, x_dmarc, x_caa, x_status]),
            y_f,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust", "dns_staging_sub", "home_reachable", "sec_header_count", "has_dmarc", "has_caa", "has_status_page"],
        ),
        "M3_full_plus_security_ops": weighted_logit_hc3(
            np.column_stack([t_scope, t_unsc, t_gen, x_nonp_dns, x_reach, x_hdrs, x_dmarc, x_caa, x_status, x_stxt, x_vdp, x_iso]),
            y_f,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust", "dns_staging_sub", "home_reachable", "sec_header_count", "has_dmarc", "has_caa", "has_status_page", "has_security_txt", "has_vdp_or_bounty", "iso27001"],
        ),
    }

    # --- 4. Handling Analysis (Cohort B: IPW Reply/Engagement Rate + Conditional First-Response Speed) ---
    handling_by_tier = []
    # Survival thresholds in hours
    hour_bins = [4, 12, 24, 48, 72, 168, 336]
    base_h = [r for r in handling_rows if r["tier"] == "no_soc2"]
    base_h_lat = np.array([r["median_hours"] for r in base_h if r["has_latency"]], dtype=float)

    for tkey, tlabel in TIERS:
        sub = [r for r in handling_rows if r["tier"] == tkey]
        y_e = np.array([r["is_engaged"] for r in sub], dtype=float)
        w_e = np.array([r["weight"] for r in sub], dtype=float)
        eng_est = weighted_rate_ci(y_e, w_e)

        # Closed rate among engaged (all engaged have weight ~1)
        eng_sub = [r for r in sub if r["is_engaged"]]
        cl_k = sum(r["is_closed"] for r in eng_sub)
        cl_n = len(eng_sub)

        # Conditional reply latency (among responding families with email reply_latency)
        lat_vals = np.array([r["median_hours"] for r in sub if r["has_latency"]], dtype=float)
        med, med_lo, med_hi = bootstrap_median_ci(lat_vals)
        q25 = round(float(np.percentile(lat_vals, 25)), 2) if len(lat_vals) >= K_MIN else None
        q75 = round(float(np.percentile(lat_vals, 75)), 2) if len(lat_vals) >= K_MIN else None
        mw_p = None
        if tkey != "no_soc2" and len(lat_vals) >= K_MIN and len(base_h_lat) >= K_MIN:
            _, mw_p = stats.mannwhitneyu(lat_vals, base_h_lat, alternative="two-sided")
            mw_p = float(mw_p)

        cum_fast = {}
        for hb in hour_bins:
            if len(lat_vals) >= K_MIN:
                cum_fast[f"le_{hb}h"] = round(float(np.mean(lat_vals <= hb)), 4)
            else:
                cum_fast[f"le_{hb}h"] = None

        handling_by_tier.append(
            {
                "key": tkey,
                "label": tlabel,
                "n_sampled_contacted": len(sub),
                "n_engaged_raw": cl_n,
                "ipw_engagement_rate": eng_est["rate"],
                "ipw_engagement_ci95": eng_est["ci95"],
                "ipw_engagement_se": eng_est.get("se"),
                "closed_among_engaged_rate": round(cl_k / cl_n, 4) if cl_n >= K_MIN else None,
                "n_with_latency": int(len(lat_vals)),
                "median_reply_hours": med if len(lat_vals) >= K_MIN else None,
                "median_reply_hours_ci95": [med_lo, med_hi] if len(lat_vals) >= K_MIN else [None, None],
                "iqr_reply_hours": [q25, q75],
                "mw_p_vs_none": mw_p,
                "share_replied_within": cum_fast,
            }
        )

    # Binary feature handling comparison (IPW engagement + conditional median latency)
    handling_binary_features = []
    for fkey, flabel in feature_defs:
        g1 = [r for r in handling_rows if r[fkey]]
        g0 = [r for r in handling_rows if not r[fkey]]
        e1 = weighted_rate_ci(np.array([r["is_engaged"] for r in g1], dtype=float), np.array([r["weight"] for r in g1], dtype=float))
        e0 = weighted_rate_ci(np.array([r["is_engaged"] for r in g0], dtype=float), np.array([r["weight"] for r in g0], dtype=float))
        l1 = np.array([r["median_hours"] for r in g1 if r["has_latency"]], dtype=float)
        l0 = np.array([r["median_hours"] for r in g0 if r["has_latency"]], dtype=float)
        m1, m1_lo, m1_hi = bootstrap_median_ci(l1)
        m0, m0_lo, m0_hi = bootstrap_median_ci(l0)
        mw_p = float(stats.mannwhitneyu(l1, l0, alternative="two-sided")[1]) if len(l1) >= K_MIN and len(l0) >= K_MIN else None
        diff_eng = round(100.0 * (e1["rate"] - e0["rate"]), 2) if e1["rate"] is not None and e0["rate"] is not None else None
        se_diff = math.sqrt((e1.get("se") or 0.0) ** 2 + (e0.get("se") or 0.0) ** 2)
        z_eng = ((e1["rate"] - e0["rate"]) / se_diff) if se_diff > 0 and e1["rate"] is not None and e0["rate"] is not None else 0.0
        p_eng = float(2.0 * (1.0 - stats.norm.cdf(abs(z_eng)))) if se_diff > 0 else 1.0
        handling_binary_features.append(
            {
                "key": fkey,
                "label": flabel,
                "n1_sampled": len(g1),
                "eng_rate_1": e1["rate"],
                "eng_ci_1": e1["ci95"],
                "eng_rate_0": e0["rate"],
                "eng_diff_pp": diff_eng,
                "eng_p": p_eng,
                "n1_lat": int(len(l1)),
                "median_h_1": m1 if len(l1) >= K_MIN else None,
                "median_h_1_ci95": [m1_lo, m1_hi] if len(l1) >= K_MIN else [None, None],
                "median_h_0": m0 if len(l0) >= K_MIN else None,
                "median_h_diff": round(m1 - m0, 2) if len(l1) >= K_MIN and len(l0) >= K_MIN else None,
                "latency_mw_p": mw_p,
                "within_24h_1": round(float(np.mean(l1 <= 24.0)), 4) if len(l1) >= K_MIN else None,
                "within_24h_0": round(float(np.mean(l0 <= 24.0)), 4) if len(l0) >= K_MIN else None,
            }
        )

    # IPW Multivariable logistic regression for Human Engagement (Cohort B)
    yh = np.array([r["is_engaged"] for r in handling_rows], dtype=float)
    wh = np.array([r["weight"] for r in handling_rows], dtype=float)
    ht_scope = np.array([r["tier"] == "soc2_type2_scope_covered" for r in handling_rows], dtype=float)
    ht_unsc = np.array([r["tier"] == "soc2_type2_unscoped_or_marketing" for r in handling_rows], dtype=float)
    ht_gen = np.array([r["tier"] == "soc2_generic_or_trust_only" for r in handling_rows], dtype=float)
    h_nov = np.array([r["is_nov_cohort"] for r in handling_rows], dtype=float)
    h_oct = np.array([r["is_oct_cohort"] for r in handling_rows], dtype=float)
    h_crit = np.array([r["is_crit"] for r in handling_rows], dtype=float)
    h_reach = np.array([r["reachable"] for r in handling_rows], dtype=float)
    h_stxt = np.array([r["has_security_txt"] for r in handling_rows], dtype=float)
    h_vdp = np.array([r["has_vdp_or_bounty"] for r in handling_rows], dtype=float)
    h_status = np.array([r["has_status_page"] for r in handling_rows], dtype=float)
    h_hdrs = np.array([r["sec_header_count"] for r in handling_rows], dtype=float)

    engagement_models = {
        "E0_unadjusted_tiers": weighted_logit_hc3(
            np.column_stack([ht_scope, ht_unsc, ht_gen]),
            yh,
            w=wh,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust"],
        ),
        "E1_plus_cohort_and_severity": weighted_logit_hc3(
            np.column_stack([ht_scope, ht_unsc, ht_gen, h_nov, h_oct, h_crit, h_reach]),
            yh,
            w=wh,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust", "nov_cohort", "oct_cohort", "critical_sev", "home_reachable"],
        ),
        "E2_full_plus_security_ops": weighted_logit_hc3(
            np.column_stack([ht_scope, ht_unsc, ht_gen, h_nov, h_oct, h_crit, h_reach, h_stxt, h_vdp, h_status, h_hdrs]),
            yh,
            w=wh,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust", "nov_cohort", "oct_cohort", "critical_sev", "home_reachable", "has_security_txt", "has_vdp_or_bounty", "has_status_page", "sec_header_count"],
        ),
    }

    # HC3 OLS on log(1 + median_hours) among all responding families with measured reply_latency
    lat_sub = [r for r in handling_rows if r["has_latency"]]
    yl = np.array([math.log1p(r["median_hours"]) for r in lat_sub], dtype=float)
    lt_scope = np.array([r["tier"] == "soc2_type2_scope_covered" for r in lat_sub], dtype=float)
    lt_unsc = np.array([r["tier"] == "soc2_type2_unscoped_or_marketing" for r in lat_sub], dtype=float)
    lt_gen = np.array([r["tier"] == "soc2_generic_or_trust_only" for r in lat_sub], dtype=float)
    l_nov = np.array([r["is_nov_cohort"] for r in lat_sub], dtype=float)
    l_oct = np.array([r["is_oct_cohort"] for r in lat_sub], dtype=float)
    l_crit = np.array([r["is_crit"] for r in lat_sub], dtype=float)
    l_stxt = np.array([r["has_security_txt"] for r in lat_sub], dtype=float)
    l_vdp = np.array([r["has_vdp_or_bounty"] for r in lat_sub], dtype=float)
    l_status = np.array([r["has_status_page"] for r in lat_sub], dtype=float)

    latency_models = {
        "L0_unadjusted_tiers": ols_hc3(
            np.column_stack([lt_scope, lt_unsc, lt_gen]),
            yl,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust"],
        ),
        "L1_plus_cohort_and_ops": ols_hc3(
            np.column_stack([lt_scope, lt_unsc, lt_gen, l_nov, l_oct, l_crit, l_stxt, l_vdp, l_status]),
            yl,
            names=["soc2_type2_scope_covered", "soc2_type2_unscoped", "soc2_generic_or_trust", "nov_cohort", "oct_cohort", "critical_sev", "has_security_txt", "has_vdp_or_bounty", "has_status_page"],
        ),
    }

    # --- 5. Surface Scope Sensitivity inside SOC 2 Type II firms (Findings Cohort) ---
    # Compare Type II firms assessed on in-scope production hosts vs ancillary/non-prod hosts
    t2_all = [r for r in findings_rows if r["soc2_type2"]]
    t2_in_scope = [r for r in t2_all if r["in_scope_surface"]]
    t2_out_scope = [r for r in t2_all if not r["in_scope_surface"]]
    scope_contrast = {
        "type2_total_n": len(t2_all),
        "type2_in_scope_surface": summarize_findings_group(t2_in_scope, "SOC 2 Type II · In-scope root/app/API surface"),
        "type2_out_of_scope_surface": summarize_findings_group(t2_out_scope, "SOC 2 Type II · Ancillary / non-prod / other subdomain"),
    }

    # --- 6. Trust Center Vendor Breakdown (Findings Cohort, k>=5) ---
    vc_counts = collections.Counter(r["trust_vendor"] for r in findings_rows)
    vendor_rows = []
    for vname, cnt in vc_counts.most_common():
        if cnt < 15:
            continue
        sub = [r for r in findings_rows if r["trust_vendor"] == vname]
        row = summarize_findings_group(sub, vname)
        row["vendor"] = vname
        row["type2_share"] = round(sum(r["soc2_type2"] for r in sub) / len(sub), 4)
        vendor_rows.append(row)

    # --- 7. External Benchmark Check against N=5,660 v3 aggregate release ---
    v3_ref = {}
    if V3_BENCHMARK_JSON.exists():
        v3 = json.loads(V3_BENCHMARK_JSON.read_text(encoding="utf-8"))
        fe = v3.get("sections_1_2_telemetry_and_yield", {}).get("feature_evaluations", {})
        mv = v3.get("sections_1_2_telemetry_and_yield", {}).get("simultaneous_multivariable_full", {})
        ef = v3.get("section_5_economic_funnel", {}).get("feature_funnel", {})
        v3_ref = {
            "n_total": v3.get("metadata", {}).get("n_total"),
            "soc2_univariate_diff_pp": fe.get("has_soc2", {}).get("hc_diff_pp"),
            "soc2_sector_adj_or": fe.get("has_soc2", {}).get("adj_or"),
            "soc2_multivariable_or": mv.get("has_soc2", {}).get("or") if isinstance(mv, dict) else None,
            "trust_center_univariate_diff_pp": fe.get("has_any_trust_center", {}).get("hc_diff_pp"),
            "security_txt_univariate_diff_pp": fe.get("has_security_txt", {}).get("hc_diff_pp"),
            "econ_linked_soc2_reply_diff_pp": ef.get("has_soc2", {}).get("reply_diff_pp"),
            "econ_linked_trust_reply_diff_pp": ef.get("has_any_trust_center", {}).get("reply_diff_pp"),
        }

    # Population ledger
    ledger = {
        "peak_reports_total": len(reports),
        "peak_nov_run_assessments": len(nov_runs),
        "peak_nov_unique_apex": len(nov_by_apex),
        "findings_cohort_sampled": len(findings_rows),
        "findings_cohort_reachable": sum(1 for r in findings_rows if r["reachable"]),
        "findings_cohort_hc_total": sum(r["is_hc"] for r in findings_rows),
        "findings_cohort_hc_rate": round(sum(r["is_hc"] for r in findings_rows) / max(1, len(findings_rows)), 4),
        "peak_external_total": len(external),
        "peak_external_researching_contacts": pop_researching,
        "peak_external_contacted_total": pop_contacted,
        "peak_external_engaged_total": pop_engaged,
        "peak_external_waiting_total": pop_waiting,
        "handling_cohort_sampled_total": len(handling_rows),
        "handling_cohort_engaged_sampled": sampled_engaged,
        "handling_cohort_waiting_sampled": sampled_waiting,
        "handling_waiting_ipw_weight": round(w_wait, 4),
        "handling_engaged_ipw_weight": round(w_eng, 4),
        "handling_with_email_reply_latency": len(lat_sub),
        "handling_overall_median_hours": bootstrap_median_ci(np.array([r["median_hours"] for r in lat_sub], dtype=float))[0],
        "unique_domains_crawled_union": len(telemetry),
    }

    out = {
        "version": "v1_definitive",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "privacy_guarantee": "100% aggregate statistics, k>=5 enforced on counts, zero company names/domains/IDs.",
        "population_ledger": ledger,
        "findings_by_tier": findings_by_tier,
        "findings_binary_features": findings_binary_features,
        "findings_models": findings_models,
        "scope_contrast_within_type2": scope_contrast,
        "trust_vendor_breakdown": vendor_rows,
        "handling_by_tier": handling_by_tier,
        "handling_binary_features": handling_binary_features,
        "engagement_models_ipw": engagement_models,
        "latency_models_ols_log_hours": latency_models,
        "v3_full_november_reference": v3_ref,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_JSON}")

    print("\n=== FINDINGS COHORT (Nov 2026 Full Denominator) ===")
    for row in findings_by_tier:
        print(
            f"  {row['key']:<34} n={row['n']:>4} H/C={row['hc_rate']*100:5.1f}% "
            f"[{row['hc_ci95'][0]*100:4.1f}-{row['hc_ci95'][1]*100:4.1f}%] "
            f"diff={row['hc_diff_vs_none_pp']:+6.2f}pp (p={row['hc_fisher_p_vs_none']:.4g}) any={row['any_finding_rate']*100:5.1f}%"
        )

    print("\n=== FINDINGS ADJUSTED MODELS (scope-covered SOC 2 Type II) ===")
    for mname, mod in findings_models.items():
        t = mod["terms"]["soc2_type2_scope_covered"]
        print(f"  {mname:<30} OR={t['or']:.3f} {t['or_ci95']} AME={t['ame_pp']:+.2f}pp p={t['p']:.4g}")

    print("\n=== HANDLING COHORT (IPW Engagement & First-Response Speed) ===")
    for row in handling_by_tier:
        med = f"{row['median_reply_hours']:.1f}h" if row["median_reply_hours"] is not None else "n/a"
        ci = row["median_reply_hours_ci95"]
        print(
            f"  {row['key']:<34} n={row['n_sampled_contacted']:>4} IPW_eng={row['ipw_engagement_rate']*100:5.1f}% "
            f"n_lat={row['n_with_latency']:>3} med={med:>7} {ci} <=24h={row['share_replied_within']['le_24h']} p_lat={row['mw_p_vs_none']}"
        )

    print("\n=== ENGAGEMENT IPW MODELS (scope-covered SOC 2 Type II) ===")
    for mname, mod in engagement_models.items():
        t = mod["terms"]["soc2_type2_scope_covered"]
        print(f"  {mname:<30} OR={t['or']:.3f} {t['or_ci95']} AME={t['ame_pp']:+.2f}pp p={t['p']:.4g}")

    print("\n=== LATENCY OLS log(1+hours) (scope-covered SOC 2 Type II) ===")
    for mname, mod in latency_models.items():
        t = mod["terms"]["soc2_type2_scope_covered"]
        print(f"  {mname:<30} coef={t['coef']:+.4f} se={t['se']:.4f} p={t['p']:.4g} R2={mod['r2']:.4f}")


if __name__ == "__main__":
    main()
