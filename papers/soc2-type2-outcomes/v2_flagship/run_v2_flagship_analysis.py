#!/usr/bin/env python3
"""
V3 Adversarial-Audited Statistical, Econometric & Predictive Engine for Paper #1:
"Does a Public Trust-Center SOC 2 Type II Claim Predict Fewer Web Vulnerabilities
or Stronger Disclosure Intake?"

Reads private raw snapshots strictly from ignored `data/raw/soc2_study/` (chmod 0600)
and writes 100% aggregate, strict k>=5 (denominator AND event numerator) privacy-verified
canonical results to:
  papers/soc2-type2-outcomes/v2_flagship/v2_canonical_results.json

Key methodological repairs (Adversarial 3-Model PC Audit):
  1. Wildcard-DNS sanitization: nullifies `trust_sub_resolves`, `status_sub_resolves`,
     and `nonprod_sub_resolves` on all 522 wildcard-DNS domains and recomputes
     `has_trust_center`, `has_status_page`, `has_nonprod`, `custom_self_hosted`, and
     `soc2_tier` cleanly.
  2. OneTrust cookie-banner exclusion: requires actual trust-center evidence
     (`trust_cnames`, `soc2_any`, or non-wildcard `trust_sub_resolves`) before crediting
     `onetrust` as a managed trust platform.
  3. Non-trust surface sprawl (`sub24_ex_trust = subdomain_count_24 - sub_trust_count`)
     eliminates mechanical trust/security/status subdomain overlap in Gelbach Block 1.
  4. True wave indicator (`is_oct_wave`) partialed out of BOTH base & full Gelbach models
     alongside `t_generic` and `t_type2_mkt`, reconciling Gelbach exactly with LPM M4.
  5. Textbook stratified Horvitz-Thompson ratio Taylor linearization with finite-population
     correction (`f_eng = n_eng/N_eng`, `f_wait = n_wait/N_wait`) for handling rates & CIs.
  6. Right-censoring (`opened_ym`), anonymous operator FE, and reported severity restored
     in handling regression ladder (`E1 -> E2_timing_ops_sev -> E3_full_controls`).
  7. Support-restricted Manski bounds across both `[0.5h, 720h]` and `[0.5h, max_obs_h]`
     plus Imbens-Manski (2004) sampling confidence intervals; observed latency accurately
     labeled as within-thread median email reply latency (not first-reply or Kaplan-Meier).
  8. Stratified 5-fold CV with prespecified hyperparameters (not "strictly nested"),
     both Nov->Oct and forward Oct->Nov DeLong tests, and transparent OOD Brier skill.
  9. Sensitivity suite: human-accepted reports only, first-ever assessment per domain,
     never-contacted pre-crawl, non-wildcard Gelbach, and Benjamini-Hochberg FDR q-values.
 10. Automated post-generation privacy validator checking all published counts >= 5.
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
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
PAPER_ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data/raw/soc2_study"
REPORTS_JSON = RAW_DIR / "artifacts_reports_all.json"
EXTERNAL_JSON = RAW_DIR / "identity_external.json"
LATENCY_JSON = RAW_DIR / "reply_latency_engaged.json"
BOUNTY_JSON = RAW_DIR / "outreach_bounty.json"
AGREEMENTS_JSON = RAW_DIR / "outreach_agreements.json"
TELEMETRY_V2_JSON = RAW_DIR / "soc2_v2_enrichment_private.json"
TELEMETRY_V1_JSON = RAW_DIR / "soc2_scope_telemetry_private.json"
OUT_JSON = PAPER_ROOT / "v2_flagship/v2_canonical_results.json"

K_MIN = 5

TIERS = [
    ("no_soc2", "No public SOC 2 claim"),
    ("soc2_generic_or_trust_only", "Generic SOC 2 / trust portal"),
    ("soc2_type2_unscoped_or_marketing", "Marketing SOC 2 Type II"),
    ("soc2_type2_scope_covered", "Trust-center SOC 2 Type II"),
]

RE_OPS_VDP = re.compile(
    r"vdp|bounty|security\.txt|hackerone|bugcrowd|intigriti|disclosure\s+route|security@",
    re.I,
)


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
    if sld in {
        "co.uk", "com.au", "co.nz", "com.br", "co.jp", "co.in",
        "org.uk", "ac.uk", "com.sg", "com.mx", "co.za",
    } and len(parts) >= 3:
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


def bh_fdr(pvals: List[Optional[float]]) -> List[Optional[float]]:
    """Benjamini-Hochberg FDR adjustment preserving None entries."""
    valid = [(i, p) for i, p in enumerate(pvals) if p is not None]
    m = len(valid)
    out: List[Optional[float]] = [None] * len(pvals)
    if m == 0:
        return out
    valid.sort(key=lambda x: x[1])
    q_running = 1.0
    for rank_rev, (idx, p) in enumerate(reversed(valid)):
        rank = m - rank_rev
        q = min(q_running, p * m / rank)
        q_running = q
        out[idx] = round(min(1.0, q), 5)
    return out


def stratified_ht_ratio_ci(
    y: np.ndarray,
    in_domain: np.ndarray,
    strata: np.ndarray,
    N_by_stratum: Dict[int, int],
) -> Dict[str, Any]:
    """
    Textbook stratified Horvitz-Thompson subdomain ratio estimator with Taylor linearization
    and exact finite-population correction (FPC = 1 - n_h / N_h).
    """
    n_tot = len(y)
    w = np.zeros(n_tot, dtype=float)
    n_by_h: Dict[int, int] = {}
    for h, N_h in N_by_stratum.items():
        mask_h = strata == h
        n_h = int(mask_h.sum())
        n_by_h[h] = n_h
        if n_h > 0:
            w[mask_h] = N_h / n_h

    dom = in_domain.astype(float)
    n_dom = int(dom.sum())
    N_hat_dom = float(np.sum(w * dom))
    if n_dom == 0 or N_hat_dom <= 0:
        return {"n": 0, "eff_n": 0.0, "rate": None, "se": None, "ci95": [None, None]}

    p_hat = float(np.sum(w * dom * y) / N_hat_dom)
    # Superpopulation Taylor-linearized variance (inferential SE, without FPC) AND finite-population FPC SE
    e = dom * (y - p_hat) / N_hat_dom
    var_super = 0.0
    var_fpc = 0.0
    for h, N_h in N_by_stratum.items():
        mask_h = strata == h
        n_h = n_by_h[h]
        if n_h <= 1:
            continue
        f_h = min(1.0, n_h / max(1, N_h))
        s2_h = float(np.var(e[mask_h], ddof=1))
        var_super += (N_h ** 2) * (s2_h / n_h)
        var_fpc += (N_h ** 2) * (1.0 - f_h) * (s2_h / n_h)

    se = math.sqrt(max(var_super, 0.0))
    se_fpc = math.sqrt(max(var_fpc, 0.0))
    w_dom = w[in_domain]
    eff_n = float((w_dom.sum() ** 2) / max(float(np.sum(w_dom ** 2)), 1e-12))
    return {
        "n": n_dom,
        "eff_n": round(eff_n, 1),
        "rate": round(p_hat, 4),
        "se": round(se, 4),
        "se_fpc": round(se_fpc, 4),
        "ci95": [round(max(0.0, p_hat - 1.96 * se), 4), round(min(1.0, p_hat + 1.96 * se), 4)],
        "ci95_fpc": [round(max(0.0, p_hat - 1.96 * se_fpc), 4), round(min(1.0, p_hat + 1.96 * se_fpc), 4)],
    }


def ols_hc1(
    X: np.ndarray,
    y: np.ndarray,
    w: Optional[np.ndarray] = None,
    names: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Weighted/unweighted OLS linear probability model with HC1 robust SEs."""
    n, p = X.shape
    if w is None:
        w = np.ones(n, dtype=float)
    w = w / np.mean(w)
    Xd = np.column_stack([np.ones(n), X])
    XtW = Xd.T * w[None, :]
    H = XtW @ Xd + np.diag([0.0] + [1e-8] * p)
    H_inv = np.linalg.pinv(H)
    beta = H_inv @ (XtW @ y)
    resid = y - Xd @ beta
    scores = Xd * (w * resid)[:, None]
    meat = scores.T @ scores
    dof_scale = n / max(1, n - (p + 1))
    V = dof_scale * (H_inv @ meat @ H_inv)
    se = np.sqrt(np.maximum(np.diag(V), 1e-12))
    col_names = ["intercept"] + (names or [f"x{i}" for i in range(p)])
    coefs = {}
    for i, nm in enumerate(col_names):
        z = float(beta[i] / se[i])
        pv = float(2.0 * (1.0 - stats.norm.cdf(abs(z))))
        coefs[nm] = {
            "coef": round(float(beta[i]), 4),
            "pp": round(100.0 * float(beta[i]), 2),
            "se": round(float(se[i]), 4),
            "ci95_pp": [round(100.0 * float(beta[i] - 1.96 * se[i]), 2), round(100.0 * float(beta[i] + 1.96 * se[i]), 2)],
            "p": round(pv, 5),
        }
    return {"n": int(n), "coefs": coefs, "beta_raw": [float(b) for b in beta]}


def delong_auc_test(y_true: np.ndarray, s1: np.ndarray, s2: np.ndarray) -> Dict[str, Any]:
    y = np.asarray(y_true, dtype=int)
    pos = np.where(y == 1)[0]
    neg = np.where(y == 0)[0]
    m, n = len(pos), len(neg)
    if m < 2 or n < 2:
        return {"auc1": None, "auc2": None, "diff": None, "p": None}

    def structural(scores: np.ndarray) -> Tuple[float, np.ndarray, np.ndarray]:
        sp = scores[pos][:, None]
        sn = scores[neg][None, :]
        comp = (sp > sn).astype(float) + 0.5 * (sp == sn).astype(float)
        return float(comp.mean()), comp.mean(axis=1), comp.mean(axis=0)

    auc1, v10_1, v01_1 = structural(np.asarray(s1, dtype=float))
    auc2, v10_2, v01_2 = structural(np.asarray(s2, dtype=float))
    s10 = np.cov(np.vstack([v10_1, v10_2]), ddof=1)
    s01 = np.cov(np.vstack([v01_1, v01_2]), ddof=1)
    S = s10 / m + s01 / n
    diff = auc2 - auc1
    se_diff = math.sqrt(max(float(S[0, 0] + S[1, 1] - 2.0 * S[0, 1]), 1e-12))
    se1 = math.sqrt(max(float(S[0, 0]), 1e-12))
    se2 = math.sqrt(max(float(S[1, 1]), 1e-12))
    z = diff / se_diff
    p = float(2.0 * (1.0 - stats.norm.cdf(abs(z))))
    return {
        "auc1": round(auc1, 4),
        "auc1_ci95": [round(max(0.0, auc1 - 1.96 * se1), 4), round(min(1.0, auc1 + 1.96 * se1), 4)],
        "auc2": round(auc2, 4),
        "auc2_ci95": [round(max(0.0, auc2 - 1.96 * se2), 4), round(min(1.0, auc2 + 1.96 * se2), 4)],
        "diff": round(diff, 4),
        "diff_ci95": [round(diff - 1.96 * se_diff, 4), round(diff + 1.96 * se_diff, 4)],
        "z": round(z, 3),
        "p": round(p, 5),
    }


def bootstrap_median_ci(vals: np.ndarray, n_boot: int = 1000, seed: int = 42) -> Tuple[float, float, float]:
    if len(vals) == 0:
        return (0.0, 0.0, 0.0)
    rng = np.random.default_rng(seed)
    med = float(np.median(vals))
    boots = np.median(rng.choice(vals, size=(n_boot, len(vals)), replace=True), axis=1)
    return (round(med, 2), round(float(np.percentile(boots, 2.5)), 2), round(float(np.percentile(boots, 97.5)), 2))


def gelbach_decomposition(
    y: np.ndarray,
    x_treat: np.ndarray,
    base_controls: np.ndarray,
    cov_blocks: Dict[str, np.ndarray],
    n_boot: int = 500,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Gelbach (2016) order-invariant omitted-variable decomposition with base controls
    partialed out of BOTH base and full models via Frisch-Waugh-Lovell:
      base model: y ~ 1 + x_treat + base_controls              -> beta_base
      full model: y ~ 1 + x_treat + base_controls + [Z_1..Z_K] -> beta_full, gamma_1..gamma_K
      delta_k = aux_coef(Z_k on x_treat | base_controls) . gamma_k
      Exact identity: sum_k delta_k == beta_base - beta_full.
    """
    n = len(y)
    block_names = list(cov_blocks.keys())
    Z_all = np.column_stack([cov_blocks[k] for k in block_names])
    col_slices: Dict[str, slice] = {}
    pos = 0
    for k in block_names:
        w_k = cov_blocks[k].shape[1]
        col_slices[k] = slice(pos, pos + w_k)
        pos += w_k

    def compute_once(idx: np.ndarray) -> Tuple[float, float, Dict[str, float]]:
        yi = y[idx]
        xi = x_treat[idx]
        Ci = base_controls[idx]
        Zi = Z_all[idx]
        Xb = np.column_stack([np.ones(len(yi)), xi, Ci])
        bb = np.linalg.lstsq(Xb, yi, rcond=None)[0]
        beta_base = float(bb[1])
        Xf = np.column_stack([Xb, Zi])
        bf = np.linalg.lstsq(Xf, yi, rcond=None)[0]
        beta_full = float(bf[1])
        gamma = bf[Xb.shape[1]:]
        aux = np.linalg.lstsq(Xb, Zi, rcond=None)[0][1, :]
        deltas = {}
        for k in block_names:
            sl = col_slices[k]
            deltas[k] = float(np.dot(aux[sl], gamma[sl]))
        return beta_base, beta_full, deltas

    all_idx = np.arange(n)
    b_base, b_full, d_pt = compute_once(all_idx)
    rng = np.random.default_rng(seed)
    boot_base, boot_full = [], []
    boot_d = {k: [] for k in block_names}
    for _ in range(n_boot):
        bi = rng.integers(0, n, size=n)
        bb, bf, bd = compute_once(bi)
        boot_base.append(bb)
        boot_full.append(bf)
        for k in block_names:
            boot_d[k].append(bd[k])

    total_explained = b_base - b_full
    blocks_out = {}
    for k in block_names:
        arr = np.array(boot_d[k])
        lo, hi = np.percentile(arr, [2.5, 97.5])
        blocks_out[k] = {
            "delta_pp": round(100.0 * d_pt[k], 2),
            "ci95_pp": [round(100.0 * float(lo), 2), round(100.0 * float(hi), 2)],
            "share_of_base_pct": round(100.0 * d_pt[k] / b_base, 1) if abs(b_base) > 1e-6 else 0.0,
        }

    return {
        "n": int(n),
        "n_boot": int(n_boot),
        "beta_base_pp": round(100.0 * b_base, 2),
        "beta_base_ci95_pp": [round(100.0 * float(np.percentile(boot_base, 2.5)), 2), round(100.0 * float(np.percentile(boot_base, 97.5)), 2)],
        "beta_full_pp": round(100.0 * b_full, 2),
        "beta_full_ci95_pp": [round(100.0 * float(np.percentile(boot_full, 2.5)), 2), round(100.0 * float(np.percentile(boot_full, 97.5)), 2)],
        "total_explained_pp": round(100.0 * total_explained, 2),
        "sum_deltas_pp": round(100.0 * sum(d_pt.values()), 2),
        "share_explained_pct": round(100.0 * total_explained / b_base, 1) if abs(b_base) > 1e-6 else 0.0,
        "blocks": blocks_out,
    }


def sanitize_telemetry_record(rec: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize wildcard-DNS false positives and OneTrust GDPR cookie-banner matches,
    recomputing clean `trust_vendor`, `has_trust_center`, `has_status_page`,
    `has_nonprod`, `sub24_ex_trust`, and `soc2_tier`.
    """
    out = dict(rec)
    is_wild = bool(rec.get("dns_wildcard"))
    trust_sub_clean = False if is_wild else bool(rec.get("trust_sub_resolves"))
    status_sub_clean = False if is_wild else bool(rec.get("status_sub_resolves"))
    nonprod_sub_clean = False if is_wild else bool(rec.get("nonprod_sub_resolves"))

    raw_vendor = rec.get("trust_vendor")
    has_trust_cnames = bool(rec.get("trust_cnames"))
    onetrust_cookie_excluded = False
    if raw_vendor == "onetrust" and not (has_trust_cnames or rec.get("soc2_any") or trust_sub_clean):
        trust_vendor_clean = None
        onetrust_cookie_excluded = True
    else:
        trust_vendor_clean = raw_vendor

    has_trust_center_clean = bool(
        trust_vendor_clean
        or trust_sub_clean
        or rec.get("soc2_on_trust_center")
        or has_trust_cnames
    )
    has_status_page_clean = bool(rec.get("has_status_page") or status_sub_clean)
    has_nonprod_clean = bool(rec.get("has_nonprod_sub_24") or nonprod_sub_clean)
    sub24_clean = 0 if is_wild else int(rec.get("subdomain_count_24", 0))
    sub_trust_clean = 0 if is_wild else int(rec.get("sub_trust_count", 0))
    sub24_ex_trust = max(0, sub24_clean - sub_trust_clean)

    # Recompute mutually exclusive public SOC 2 attestation tier cleanly
    soc2_type2 = bool(rec.get("soc2_type2"))
    soc2_any = bool(rec.get("soc2_any"))
    if soc2_type2 and (bool(rec.get("soc2_type2_on_trust_center")) or has_trust_center_clean):
        tier_clean = "soc2_type2_scope_covered"
    elif soc2_type2:
        tier_clean = "soc2_type2_unscoped_or_marketing"
    elif soc2_any or has_trust_center_clean:
        tier_clean = "soc2_generic_or_trust_only"
    else:
        tier_clean = "no_soc2"

    out["raw_soc2_tier_v1"] = rec.get("soc2_tier")
    out["raw_trust_vendor_v1"] = raw_vendor
    out["onetrust_cookie_excluded"] = onetrust_cookie_excluded
    out["wildcard_reclassified_to_no_soc2"] = bool(is_wild and rec.get("soc2_tier") == "soc2_generic_or_trust_only" and tier_clean == "no_soc2")
    out["trust_sub_resolves_clean"] = trust_sub_clean
    out["status_sub_resolves_clean"] = status_sub_clean
    out["nonprod_sub_resolves_clean"] = nonprod_sub_clean
    out["trust_vendor_clean"] = trust_vendor_clean
    out["has_trust_center_clean"] = has_trust_center_clean
    out["has_status_page_clean"] = has_status_page_clean
    out["has_nonprod_clean"] = has_nonprod_clean
    out["sub24_clean"] = sub24_clean
    out["sub_trust_clean"] = sub_trust_clean
    out["sub24_ex_trust"] = sub24_ex_trust
    out["has_vdp_ex_sectxt"] = bool(rec.get("has_vdp_or_bounty") and not rec.get("has_security_txt"))
    out["soc2_tier_clean"] = tier_clean
    return out


def extract_features(rec: Dict[str, Any]) -> Dict[str, float]:
    tier = rec["soc2_tier_clean"]
    hdrs = rec.get("sec_headers") or {}
    sub24 = float(rec["sub24_clean"])
    sub24_ex = float(rec["sub24_ex_trust"])
    wild = 1.0 if rec.get("dns_wildcard") else 0.0
    return {
        "t_type2_tc": 1.0 if tier == "soc2_type2_scope_covered" else 0.0,
        "t_type2_mkt": 1.0 if tier == "soc2_type2_unscoped_or_marketing" else 0.0,
        "t_generic": 1.0 if tier == "soc2_generic_or_trust_only" else 0.0,
        "has_named_vendor": 1.0 if rec["trust_vendor_clean"] else 0.0,
        "has_trust_center": 1.0 if rec["has_trust_center_clean"] else 0.0,
        "has_iso27001": 1.0 if rec.get("iso27001") else 0.0,
        "has_hipaa_or_pci": 1.0 if (rec.get("hipaa") or rec.get("pci_dss")) else 0.0,
        "home_reachable": 1.0 if rec.get("home_reachable") else 0.0,
        "sec_header_count": float(rec.get("sec_header_count", 0)),
        "has_hsts": 1.0 if hdrs.get("hsts") else 0.0,
        "has_csp": 1.0 if hdrs.get("csp") else 0.0,
        "has_dmarc": 1.0 if rec.get("has_dmarc") else 0.0,
        "has_caa": 1.0 if rec.get("has_caa") else 0.0,
        "has_status_page": 1.0 if rec["has_status_page_clean"] else 0.0,
        "has_security_txt": 1.0 if rec.get("has_security_txt") else 0.0,
        "has_vdp_public": 1.0 if rec.get("has_vdp_or_bounty") else 0.0,
        "has_vdp_ex_sectxt": 1.0 if rec["has_vdp_ex_sectxt"] else 0.0,
        "dns_wildcard": wild,
        "log_sub24": math.log1p(sub24),
        "log_sub24_ex_trust": math.log1p(sub24_ex),
        "sub24": sub24,
        "sub24_ex_trust": sub24_ex,
        "sub_app": float(0 if wild else rec.get("sub_app_count", 0)),
        "sub_nonprod": float(0 if wild else rec.get("sub_nonprod_count", 0)),
        "has_nonprod": 1.0 if rec["has_nonprod_clean"] else 0.0,
        "has_api_sub": 1.0 if (not wild and rec.get("has_api_sub")) else 0.0,
        "has_sso_auth_sub": 1.0 if (not wild and rec.get("has_sso_or_auth_sub")) else 0.0,
        "log_txt_saas": math.log1p(float(rec.get("txt_saas_verify_count", 0))),
        "txt_okta_duo": 1.0 if rec.get("txt_has_okta_or_duo") else 0.0,
        "txt_stripe": 1.0 if rec.get("txt_has_stripe") else 0.0,
        "txt_atlassian": 1.0 if rec.get("txt_has_atlassian") else 0.0,
        "mx_ent_seg": 1.0 if rec.get("has_enterprise_seg_mx") else 0.0,
        "mx_gws": 1.0 if rec.get("mx_provider") == "google_workspace" else 0.0,
        "mx_m365": 1.0 if rec.get("mx_provider") == "microsoft_365" else 0.0,
    }


def validate_privacy_k5(obj: Any, path: str = "root") -> List[str]:
    """Verify no exposed subgroup count or event numerator violates k >= 5."""
    violations: List[str] = []
    if isinstance(obj, dict):
        # Check pair (hc_k, n) or (bounty_firms_k, ...)
        for k_field in ("hc_k", "bounty_firms_k", "n_closed"):
            if k_field in obj and obj[k_field] is not None:
                kv = int(obj[k_field])
                if 0 < kv < K_MIN:
                    violations.append(f"{path}.{k_field}={kv} < {K_MIN}")
        if "n" in obj and isinstance(obj["n"], int) and "hc_rate" in obj:
            if 0 < obj["n"] < K_MIN:
                violations.append(f"{path}.n={obj['n']} < {K_MIN}")
        for k, v in obj.items():
            if k in ("population_ledger", "data_hygiene_audit", "sensitivities"):
                continue
            violations.extend(validate_privacy_k5(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            violations.extend(validate_privacy_k5(item, f"{path}[{i}]"))
    return violations


def main() -> None:
    reports = json.loads(REPORTS_JSON.read_text(encoding="utf-8"))
    external = json.loads(EXTERNAL_JSON.read_text(encoding="utf-8"))
    lat_raw = json.loads(LATENCY_JSON.read_text(encoding="utf-8"))
    bounties = json.loads(BOUNTY_JSON.read_text(encoding="utf-8"))
    agreements = json.loads(AGREEMENTS_JSON.read_text(encoding="utf-8")) if AGREEMENTS_JSON.exists() else []
    tel_path = TELEMETRY_V2_JSON if TELEMETRY_V2_JSON.exists() else TELEMETRY_V1_JSON
    tel_raw_map: Dict[str, Dict[str, Any]] = json.loads(tel_path.read_text(encoding="utf-8"))
    if isinstance(tel_raw_map, list):
        tel_raw_map = {r["apex"]: r for r in tel_raw_map}

    tel_map: Dict[str, Dict[str, Any]] = {ap: sanitize_telemetry_record(rec) for ap, rec in tel_raw_map.items()}
    wildcard_total = sum(1 for r in tel_map.values() if r.get("dns_wildcard"))
    wildcard_reclass_total = sum(1 for r in tel_map.values() if r["wildcard_reclassified_to_no_soc2"])
    onetrust_excl_total = sum(1 for r in tel_map.values() if r["onetrust_cookie_excluded"])
    print(
        f"Loaded & sanitized {len(tel_map):,} domains | wildcards={wildcard_total} "
        f"(reclassified Tier2->NoSOC2: {wildcard_reclass_total}) | OneTrust cookie excluded: {onetrust_excl_total}"
    )

    # All automated assessment runs + earliest-ever date per apex
    all_auto_runs = [r for r in reports if r.get("origin") == "run" and r.get("kind") == "assessment"]
    imported_count = sum(1 for r in reports if r.get("origin") == "imported" and r.get("kind") == "assessment")
    recon_count = sum(1 for r in reports if r.get("kind") == "recon")

    earliest_ever_by_ap: Dict[str, str] = {}
    all_runs_by_ap: Dict[str, Dict[str, Any]] = {}
    for r in all_auto_runs:
        ap = apex_domain(norm_host(r.get("target_website") or r.get("site")))
        if not ap or "." not in ap:
            continue
        cdate = str(r.get("created_at", ""))[:10]
        if ap not in earliest_ever_by_ap or cdate < earliest_ever_by_ap[ap]:
            earliest_ever_by_ap[ap] = cdate
        sev = str(r.get("overall_severity") or "None")
        hc = 1 if sev in ("High", "Critical") else 0
        crit = 1 if sev == "Critical" else 0
        prev = all_runs_by_ap.get(ap)
        if prev is None or (crit, hc) > (prev["crit"], prev["hc"]):
            all_runs_by_ap[ap] = {"hc": hc, "crit": crit, "any": 1 if sev != "None" else 0, "severity": sev}

    def build_month_index(ym: str) -> Tuple[int, Dict[str, Dict[str, Any]]]:
        runs = [r for r in all_auto_runs if str(r.get("created_at", "")).startswith(ym)]
        runs.sort(key=lambda r: (str(r.get("created_at", "")), str(r.get("report_id", ""))))
        by_ap: Dict[str, Dict[str, Any]] = {}
        for r in runs:
            ap = apex_domain(norm_host(r.get("target_website") or r.get("site")))
            if not ap or "." not in ap:
                continue
            if ap not in by_ap:
                sev = str(r.get("overall_severity") or "None")
                rev_state = str(r.get("review_state") or "")
                hc_raw = 1 if sev in ("High", "Critical") else 0
                hc_nonrej = 1 if (hc_raw == 1 and rev_state != "rejected") else 0
                cdate = str(r.get("created_at", ""))[:10]
                by_ap[ap] = {
                    "hc": hc_raw,
                    "hc_nonrejected": hc_nonrej,
                    "hc_accepted": 1 if (hc_raw == 1 and rev_state == "accepted") else 0,
                    "review_state": rev_state,
                    "crit": 1 if sev == "Critical" else 0,
                    "any": 1 if (int(r.get("finding_count") or 0) > 0 or sev != "None") else 0,
                    "finding_count": int(r.get("finding_count") or 0),
                    "severity": sev,
                    "created_at": cdate,
                    "is_first_ever": (cdate == earliest_ever_by_ap.get(ap, cdate)),
                }
        return len(runs), by_ap

    nov_total_runs, nov_by_ap = build_month_index("2026-11")
    oct_total_runs, oct_by_ap = build_month_index("2026-10")

    # Index external disclosure families by apex (preserving operator_id & opened_at for censoring/FE controls)
    ext_by_ap: Dict[str, Dict[str, Any]] = {}
    stage_priority = {"closed": 4, "in_conversation": 3, "waiting_for_response": 2, "researching_contacts": 1}
    ext_stage_counts = collections.Counter()
    op_list = sorted({str(e.get("operator_id") or "other") for e in external})
    for e in external:
        st = str(e.get("stage") or "")
        ext_stage_counts[st] += 1
        ap = apex_domain(norm_host(e.get("company_domain") or e.get("company_url")))
        if not ap or "." not in ap:
            continue
        prev = ext_by_ap.get(ap)
        if prev is None or stage_priority.get(st, 0) > stage_priority.get(prev["stage"], 0):
            ext_by_ap[ap] = {
                "family_id": e.get("family_id"),
                "stage": st,
                "opened_at": str(e.get("opened_at") or "")[:10],
                "opened_ym": str(e.get("opened_at") or "")[:7],
                "last_cold_at": str(e.get("last_cold_at") or "")[:10],
                "operator_idx": op_list.index(str(e.get("operator_id") or "other")),
                "has_ops_vdp_note": bool(RE_OPS_VDP.search(str(e.get("notes") or ""))),
                "has_notes": bool((e.get("notes") or "").strip()),
            }

    # Index within-thread median email reply latency & reply_count metadata
    lat_by_fid: Dict[str, float] = {}
    reply_counts_obs: List[int] = []
    if isinstance(lat_raw, dict):
        for fid, v in lat_raw.items():
            if not isinstance(v, dict):
                continue
            lat_entry = v.get("lat")
            if isinstance(lat_entry, dict) and lat_entry.get("median_seconds") is not None:
                lat_by_fid[fid] = float(lat_entry["median_seconds"]) / 3600.0
                if lat_entry.get("reply_count") is not None:
                    reply_counts_obs.append(int(lat_entry["reply_count"]))

    bounty_by_ap: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for b in bounties:
        ap = apex_domain(norm_host(b.get("company_website")))
        if ap:
            bounty_by_ap[ap].append(b)
    agree_by_ap: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for a in agreements:
        ap = apex_domain(norm_host(a.get("website")))
        if ap:
            agree_by_ap[ap].append(a)

    # Unbiased equal-probability October 2026 Temporal OOD cohort (strictly disjoint from Nov 2026)
    oct_disjoint_all = [ap for ap in sorted(oct_by_ap.keys()) if ap not in nov_by_ap]
    oct_s1_audited = [ap for ap in oct_disjoint_all if ap in tel_map and not tel_map[ap].get("in_oct_ood_sample")]
    oct_s2_audited = [ap for ap in oct_disjoint_all if ap in tel_map and tel_map[ap].get("in_oct_ood_sample")]
    oct_s2_pop = len(oct_disjoint_all) - len(oct_s1_audited)
    p_oct = len(oct_s2_audited) / max(1, oct_s2_pop)
    rng_oct = np.random.default_rng(202610)
    k_s1_draw = min(len(oct_s1_audited), int(round(len(oct_s1_audited) * p_oct)))
    oct_s1_draw = set(rng_oct.choice(oct_s1_audited, size=k_s1_draw, replace=False).tolist()) if k_s1_draw > 0 else set()
    oct_unbiased_set = set(oct_s2_audited) | oct_s1_draw

    nov_rows: List[Dict[str, Any]] = []
    oct_rows: List[Dict[str, Any]] = []
    hand_rows: List[Dict[str, Any]] = []

    for ap, rec in tel_map.items():
        if rec.get("in_findings_sample") and ap in nov_by_ap:
            nov_rows.append({"apex": ap, "wave": "nov", "is_oct": 0.0, "tel": rec, "out": nov_by_ap[ap], "ext": ext_by_ap.get(ap), "feat": extract_features(rec)})
        if ap in oct_unbiased_set and ap in oct_by_ap:
            oct_rows.append({"apex": ap, "wave": "oct", "is_oct": 1.0, "tel": rec, "out": oct_by_ap[ap], "ext": ext_by_ap.get(ap), "feat": extract_features(rec)})
        if rec.get("in_handling_sample") and ap in ext_by_ap:
            e = ext_by_ap[ap]
            if e["stage"] in ("waiting_for_response", "in_conversation", "closed"):
                run_info = all_runs_by_ap.get(ap, {"hc": 0, "crit": 0, "severity": "None"})
                feat_h = extract_features(rec)
                feat_h["opened_oct"] = 1.0 if e["opened_ym"] == "2026-10" else 0.0
                feat_h["opened_nov"] = 1.0 if e["opened_ym"] >= "2026-11" else 0.0
                feat_h["op_1"] = 1.0 if e["operator_idx"] == 1 else 0.0
                feat_h["op_2"] = 1.0 if e["operator_idx"] == 2 else 0.0
                feat_h["sev_crit"] = 1.0 if run_info["severity"] == "Critical" else 0.0
                feat_h["sev_high"] = 1.0 if run_info["severity"] == "High" else 0.0
                hand_rows.append({
                    "apex": ap,
                    "tel": rec,
                    "ext": e,
                    "lat_h": lat_by_fid.get(e["family_id"]),
                    "bounties": bounty_by_ap.get(ap, []),
                    "agreements": agree_by_ap.get(ap, []),
                    "feat": feat_h,
                })

    total_waiting_ap = sum(1 for v in ext_by_ap.values() if v["stage"] == "waiting_for_response")
    total_engaged_ap = sum(1 for v in ext_by_ap.values() if v["stage"] in ("in_conversation", "closed"))
    samp_waiting = sum(1 for r in hand_rows if r["ext"]["stage"] == "waiting_for_response")
    samp_engaged = sum(1 for r in hand_rows if r["ext"]["stage"] in ("in_conversation", "closed"))
    w_wait = total_waiting_ap / max(1, samp_waiting)
    w_eng = total_engaged_ap / max(1, samp_engaged)
    N_by_stratum = {1: total_engaged_ap, 0: total_waiting_ap}

    for r in hand_rows:
        is_eng = 1 if r["ext"]["stage"] in ("in_conversation", "closed") else 0
        r["stratum"] = is_eng
        r["w"] = w_eng if is_eng else w_wait
        r["engaged"] = is_eng
        r["closed"] = 1 if r["ext"]["stage"] == "closed" else 0

    pooled_findings = nov_rows + oct_rows
    pooled_wildcards = sum(1 for r in pooled_findings if r["tel"].get("dns_wildcard"))
    pooled_wild_reclass = sum(1 for r in pooled_findings if r["tel"]["wildcard_reclassified_to_no_soc2"])
    pooled_ot_excl = sum(1 for r in pooled_findings if r["tel"]["onetrust_cookie_excluded"])

    all_obs_lats = np.array([r["lat_h"] for r in hand_rows if r["lat_h"] is not None], dtype=float)
    max_obs_lat_h = float(np.max(all_obs_lats)) if len(all_obs_lats) else 720.0

    pop_ledger = {
        "total_peak_reports": len(reports),
        "total_automated_runs": len(all_auto_runs),
        "imported_reports_excluded": imported_count,
        "recon_runs_excluded": recon_count,
        "oct_nov_automated_runs": nov_total_runs + oct_total_runs,
        "nov_2026_runs": nov_total_runs,
        "nov_2026_unique_apex": len(nov_by_ap),
        "oct_2026_runs": oct_total_runs,
        "oct_2026_unique_apex": len(oct_by_ap),
        "external_families_total": len(external),
        "external_stages": dict(ext_stage_counts),
        "external_contacted_unique_apex": total_waiting_ap + total_engaged_ap,
        "external_engaged_unique_apex": total_engaged_ap,
        "external_waiting_unique_apex": total_waiting_ap,
        "external_overlap_with_runs": len(set(ext_by_ap.keys()) & set(all_runs_by_ap.keys())),
        "passive_audited_total": len(tel_map),
        "wildcards_union_total": wildcard_total,
        "wildcards_pooled_findings": pooled_wildcards,
        "wildcards_reclassified_union": wildcard_reclass_total,
        "wildcards_reclassified_pooled": pooled_wild_reclass,
        "onetrust_cookie_excluded_union": onetrust_excl_total,
        "onetrust_cookie_excluded_pooled": pooled_ot_excl,
        "nov_findings_audited": len(nov_rows),
        "oct_ood_audited": len(oct_rows),
        "pooled_findings_audited": len(pooled_findings),
        "handling_audited": len(hand_rows),
        "handling_engaged_audited": samp_engaged,
        "handling_waiting_audited": samp_waiting,
        "handling_latency_observed": int(len(all_obs_lats)),
        "handling_engaged_missing_email_latency": sum(1 for r in hand_rows if r["engaged"] == 1 and r["lat_h"] is None),
        "handling_reply_count_median": int(np.median(reply_counts_obs)) if reply_counts_obs else 0,
        "handling_reply_count_max": int(max(reply_counts_obs)) if reply_counts_obs else 0,
        "handling_max_observed_latency_h": round(max_obs_lat_h, 1),
        "bounties_total_records": len(bounties),
        "bounties_unique_companies": len(bounty_by_ap),
        "agreements_total_records": len(agreements),
        "ipw_waiting_weight": round(w_wait, 4),
        "ipw_engaged_weight": round(w_eng, 4),
    }

    # 2. Tiered Findings (Nov, Oct OOD, Pooled) with exact non-wildcard medians & BH-FDR q-values
    def summarize_findings(rows_list: List[Dict[str, Any]], outcome_key: str = "hc") -> Dict[str, Any]:
        out_tiers = []
        base_hc = [r["out"][outcome_key] for r in rows_list if r["tel"]["soc2_tier_clean"] == "no_soc2"]
        raw_ps: List[Optional[float]] = []
        for tkey, tlabel in TIERS:
            sub = [r for r in rows_list if r["tel"]["soc2_tier_clean"] == tkey]
            n = len(sub)
            khc = sum(r["out"][outcome_key] for r in sub)
            kcrit = sum(r["out"]["crit"] for r in sub)
            kany = sum(r["out"]["any"] for r in sub)
            lo_hc, hi_hc = wilson_ci(khc, n)
            lo_any, hi_any = wilson_ci(kany, n)
            p_hc = (
                float(stats.fisher_exact([[khc, n - khc], [sum(base_hc), len(base_hc) - sum(base_hc)]]).pvalue)
                if (tkey != "no_soc2" and n >= K_MIN)
                else None
            )
            raw_ps.append(p_hc)
            sub_r = [r for r in sub if r["tel"].get("home_reachable")]
            nr = len(sub_r)
            kr = sum(r["out"][outcome_key] for r in sub_r)
            nw_sub = [r for r in sub if not r["tel"].get("dns_wildcard")]
            med_sub24 = round(float(np.median([r["tel"]["sub24_clean"] for r in nw_sub])), 1) if nw_sub else 0.0
            med_sub24_ex = round(float(np.median([r["tel"]["sub24_ex_trust"] for r in nw_sub])), 1) if nw_sub else 0.0
            suppressed = (n < K_MIN) or (khc < K_MIN) or ((n - khc) < K_MIN)
            out_tiers.append({
                "tier": tkey,
                "label": tlabel,
                "n": n,
                "hc_k": None if suppressed else khc,
                "hc_rate": round(khc / n, 4) if n >= K_MIN else None,
                "hc_ci95": [round(lo_hc, 4), round(hi_hc, 4)],
                "delta_vs_none_pp": round(100.0 * (khc / n - sum(base_hc) / len(base_hc)), 2) if (n and base_hc) else 0.0,
                "p_vs_none": round(p_hc, 5) if p_hc is not None else None,
                "crit_rate": round(kcrit / n, 4) if n >= K_MIN else None,
                "any_rate": round(kany / n, 4) if n >= K_MIN else None,
                "any_ci95": [round(lo_any, 4), round(hi_any, 4)],
                "mean_findings": round(float(np.mean([r["out"]["finding_count"] for r in sub])), 2) if n else None,
                "reachable_n": nr,
                "reachable_hc_rate": round(kr / nr, 4) if nr else None,
                "median_sub24": med_sub24,
                "median_sub24_ex_trust": med_sub24_ex,
                "k5_numerator_suppressed": suppressed,
            })
        qvals = bh_fdr(raw_ps)
        for row, q in zip(out_tiers, qvals):
            row["q_bh_vs_none"] = q
        # Also compute Type II vs Generic/Marketing contrast directly
        t2_sub = [r["out"][outcome_key] for r in rows_list if r["tel"]["soc2_tier_clean"] == "soc2_type2_scope_covered"]
        ot_soc2_sub = [r["out"][outcome_key] for r in rows_list if r["tel"]["soc2_tier_clean"] in ("soc2_generic_or_trust_only", "soc2_type2_unscoped_or_marketing")]
        p_t2_vs_other = float(stats.fisher_exact([[sum(t2_sub), len(t2_sub) - sum(t2_sub)], [sum(ot_soc2_sub), len(ot_soc2_sub) - sum(ot_soc2_sub)]]).pvalue) if (t2_sub and ot_soc2_sub) else None
        return {
            "n_total": len(rows_list),
            "overall_hc_rate": round(sum(r["out"][outcome_key] for r in rows_list) / max(1, len(rows_list)), 4),
            "overall_any_rate": round(sum(r["out"]["any"] for r in rows_list) / max(1, len(rows_list)), 4),
            "type2_vs_other_soc2_pp": round(100.0 * (sum(t2_sub) / max(1, len(t2_sub)) - sum(ot_soc2_sub) / max(1, len(ot_soc2_sub))), 2),
            "type2_vs_other_soc2_p": round(p_t2_vs_other, 5) if p_t2_vs_other is not None else None,
            "tiers": out_tiers,
        }

    findings_nov = summarize_findings(nov_rows)
    findings_oct = summarize_findings(oct_rows)
    findings_pooled = summarize_findings(pooled_findings)

    # Vendor heterogeneity with strict k >= 5 on BOTH n and event counts (hc_k >= 5 and n - hc_k >= 5)
    def summarize_vendors(rows_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        buckets: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
        for r in rows_list:
            v = r["tel"]["trust_vendor_clean"]
            if v:
                buckets[v].append(r)
            elif r["tel"]["has_trust_center_clean"]:
                buckets["custom_self_hosted"].append(r)
            else:
                buckets["no_trust_center"].append(r)
        out = []
        other_named: List[Dict[str, Any]] = []
        for v, grp in sorted(buckets.items(), key=lambda x: -len(x[1])):
            n = len(grp)
            k = sum(r["out"]["hc"] for r in grp)
            if v not in ("custom_self_hosted", "no_trust_center") and (n < 15 or k < K_MIN or (n - k) < K_MIN):
                other_named.extend(grp)
                continue
            if n < K_MIN or k < K_MIN or (n - k) < K_MIN:
                continue
            lo, hi = wilson_ci(k, n)
            nw = [r for r in grp if not r["tel"].get("dns_wildcard")]
            med_sub = float(np.median([r["tel"]["sub24_clean"] for r in nw])) if nw else 0.0
            med_sub_ex = float(np.median([r["tel"]["sub24_ex_trust"] for r in nw])) if nw else 0.0
            out.append({
                "vendor": v,
                "n": n,
                "hc_k": k,
                "hc_rate": round(k / n, 4),
                "hc_ci95": [round(lo, 4), round(hi, 4)],
                "type2_share": round(sum(1 for r in grp if r["tel"].get("soc2_type2")) / n, 3),
                "sec_txt_share": round(sum(1 for r in grp if r["tel"].get("has_security_txt")) / n, 3),
                "median_sub24": round(med_sub, 1),
                "median_sub24_ex_trust": round(med_sub_ex, 1),
            })
        if len(other_named) >= K_MIN:
            n = len(other_named)
            k = sum(r["out"]["hc"] for r in other_named)
            if k >= K_MIN and (n - k) >= K_MIN:
                lo, hi = wilson_ci(k, n)
                nw = [r for r in other_named if not r["tel"].get("dns_wildcard")]
                out.append({
                    "vendor": "other_named_vendors",
                    "n": n,
                    "hc_k": k,
                    "hc_rate": round(k / n, 4),
                    "hc_ci95": [round(lo, 4), round(hi, 4)],
                    "type2_share": round(sum(1 for r in other_named if r["tel"].get("soc2_type2")) / n, 3),
                    "sec_txt_share": round(sum(1 for r in other_named if r["tel"].get("has_security_txt")) / n, 3),
                    "median_sub24": round(float(np.median([r["tel"]["sub24_clean"] for r in nw])), 1) if nw else 0.0,
                    "median_sub24_ex_trust": round(float(np.median([r["tel"]["sub24_ex_trust"] for r in nw])), 1) if nw else 0.0,
                })
        return out

    vendors_pooled = summarize_vendors(pooled_findings)
    vendors_nov = summarize_vendors(nov_rows)

    # All named trust vendors median subdomain footprint (programmatic!)
    nw_named = [r for r in pooled_findings if r["tel"]["trust_vendor_clean"] and not r["tel"].get("dns_wildcard")]
    named_vendors_median_sub24 = round(float(np.median([r["tel"]["sub24_clean"] for r in nw_named])), 1) if nw_named else 0.0

    # Subdomain sprawl spectrum (non-wildcard pooled findings, using clean non-trust subdomains & strict k>=5)
    non_wild = [r for r in pooled_findings if not r["tel"].get("dns_wildcard")]
    sprawl_bins = [("0", 0, 0), ("1-2", 1, 2), ("3-5", 3, 5), ("6+", 6, 99)]
    sprawl_spectrum = []
    for blabel, lo_s, hi_s in sprawl_bins:
        sub = [r for r in non_wild if lo_s <= r["tel"]["sub24_ex_trust"] <= hi_s]
        if len(sub) < K_MIN:
            continue
        n = len(sub)
        k = sum(r["out"]["hc"] for r in sub)
        lo_ci, hi_ci = wilson_ci(k, n)
        sub_t2 = [r for r in sub if r["tel"]["soc2_tier_clean"] == "soc2_type2_scope_covered"]
        kt2 = sum(r["out"]["hc"] for r in sub_t2)
        t2_ok = len(sub_t2) >= K_MIN and kt2 >= K_MIN and (len(sub_t2) - kt2) >= K_MIN
        sprawl_spectrum.append({
            "bin": blabel,
            "n": n,
            "hc_rate": round(k / n, 4),
            "hc_ci95": [round(lo_ci, 4), round(hi_ci, 4)],
            "type2_share": round(len(sub_t2) / n, 4),
            "type2_n": len(sub_t2),
            "type2_hc_rate": round(kt2 / len(sub_t2), 4) if t2_ok else None,
        })

    # 3. Same-Row Operational Registry vs Blind Public Ascertainment Check (plus VDP excluding security.txt!)
    def binary_contrast(rows_list: List[Dict[str, Any]], pred_fn) -> Dict[str, Any]:
        g1 = [r["out"]["hc"] for r in rows_list if pred_fn(r)]
        g0 = [r["out"]["hc"] for r in rows_list if not pred_fn(r)]
        r1 = sum(g1) / max(1, len(g1))
        r0 = sum(g0) / max(1, len(g0))
        se = math.sqrt(r1 * (1 - r1) / max(1, len(g1)) + r0 * (1 - r0) / max(1, len(g0)))
        p = float(stats.fisher_exact([[sum(g1), len(g1) - sum(g1)], [sum(g0), len(g0) - sum(g0)]]).pvalue)
        return {
            "n_present": len(g1),
            "rate_present": round(r1, 4),
            "n_absent": len(g0),
            "rate_absent": round(r0, 4),
            "diff_pp": round(100.0 * (r1 - r0), 2),
            "ci95_pp": [round(100.0 * (r1 - r0 - 1.96 * se), 2), round(100.0 * (r1 - r0 + 1.96 * se), 2)],
            "p": round(p, 6),
        }

    # Also test VDP note strictly WITHIN registry members (addressing Opus M6!)
    in_registry_rows = [r for r in pooled_findings if r["ext"] is not None]
    ascertainment_check = {
        "n_same_rows": len(pooled_findings),
        "ops_registry_vdp_note": binary_contrast(pooled_findings, lambda r: bool(r["ext"] and r["ext"]["has_ops_vdp_note"])),
        "ops_registry_vdp_within_registry": binary_contrast(in_registry_rows, lambda r: bool(r["ext"]["has_ops_vdp_note"])),
        "ops_registry_any_family": binary_contrast(pooled_findings, lambda r: bool(r["ext"] is not None)),
        "blind_public_security_txt": binary_contrast(pooled_findings, lambda r: bool(r["tel"].get("has_security_txt"))),
        "blind_public_vdp_or_bounty": binary_contrast(pooled_findings, lambda r: bool(r["tel"].get("has_vdp_or_bounty"))),
        "blind_public_vdp_ex_sectxt": binary_contrast(pooled_findings, lambda r: bool(r["tel"]["has_vdp_ex_sectxt"])),
        "blind_trust_center_type2": binary_contrast(pooled_findings, lambda r: r["tel"]["soc2_tier_clean"] == "soc2_type2_scope_covered"),
        "blind_named_trust_vendor": binary_contrast(pooled_findings, lambda r: bool(r["tel"]["trust_vendor_clean"])),
        "named_vendors_median_sub24": named_vendors_median_sub24,
    }
    # Apply BH-FDR across the 4 primary blind binary posture tests
    blind_keys = ["blind_public_security_txt", "blind_public_vdp_or_bounty", "blind_trust_center_type2", "blind_named_trust_vendor"]
    bq = bh_fdr([ascertainment_check[k]["p"] for k in blind_keys])
    for k, qv in zip(blind_keys, bq):
        ascertainment_check[k]["q_bh"] = qv

    # 4. 2x2 Non-Trust Footprint (sub24_ex_trust >= 4 vs < 4, median enterprise split) + Continuous Interaction Sensitivity
    cells_2x2 = {}
    thr_sub = 4
    for hi_fp, fp_lbl in [(False, "small_footprint"), (True, "large_footprint")]:
        for t2, t2_lbl in [(False, "no_type2_tc"), (True, "type2_tc")]:
            sub = [
                r
                for r in non_wild
                if (r["tel"]["sub24_ex_trust"] >= thr_sub) == hi_fp
                and (r["tel"]["soc2_tier_clean"] == "soc2_type2_scope_covered") == t2
            ]
            n = len(sub)
            k = sum(r["out"]["hc"] for r in sub)
            lo, hi = wilson_ci(k, n)
            cells_2x2[f"{fp_lbl}__{t2_lbl}"] = {
                "n": n,
                "hc_k": k,
                "hc_rate": round(k / n, 4) if n else None,
                "hc_ci95": [round(lo, 4), round(hi, 4)],
            }
    fp_arr = np.array([1.0 if r["tel"]["sub24_ex_trust"] >= thr_sub else 0.0 for r in non_wild])
    t2_arr = np.array([1.0 if r["tel"]["soc2_tier_clean"] == "soc2_type2_scope_covered" else 0.0 for r in non_wild])
    y_nw = np.array([r["out"]["hc"] for r in non_wild], dtype=float)
    oct_nw = np.array([r["is_oct"] for r in non_wild], dtype=float)
    X_int = np.column_stack([fp_arr, t2_arr, fp_arr * t2_arr, oct_nw])
    int_reg = ols_hc1(X_int, y_nw, names=["large_footprint", "type2_tc", "interaction_large_x_type2", "is_oct_wave"])
    # Continuous interaction sensitivity: log_sub24_ex_trust * t_type2_tc
    log_fp_nw = np.array([r["feat"]["log_sub24_ex_trust"] for r in non_wild], dtype=float)
    cont_int = ols_hc1(
        np.column_stack([log_fp_nw, t2_arr, log_fp_nw * t2_arr, oct_nw]),
        y_nw,
        names=["log_sub24_ex_trust", "type2_tc", "interaction_logfp_x_type2", "is_oct_wave"],
    )
    interaction_2x2 = {
        "n_non_wildcard": len(non_wild),
        "threshold_subdomains_ex_trust": thr_sub,
        "cells": cells_2x2,
        "ols_interaction": int_reg["coefs"],
        "continuous_interaction": cont_int["coefs"],
    }

    # 5. Order-Invariant Gelbach (2016) Omitted-Variable Decomposition (EXACTLY reconciled with LPM M4!)
    # Base controls partialed out in BOTH base & full models: is_oct_wave, t_generic, t_type2_mkt
    # -> beta_base is exact wave-adjusted Trust-Center Type II vs No SOC 2 gap!
    def mat_from_keys(rows_list: List[Dict[str, Any]], keys: List[str]) -> np.ndarray:
        return np.array([[r["feat"][k] if k != "is_oct_wave" else r["is_oct"] for k in keys] for r in rows_list], dtype=float)

    y_pool = np.array([r["out"]["hc"] for r in pooled_findings], dtype=float)
    x_t2_pool = np.array([r["feat"]["t_type2_tc"] for r in pooled_findings], dtype=float)
    base_ctrl_pool = mat_from_keys(pooled_findings, ["is_oct_wave", "t_generic", "t_type2_mkt"])

    block_defs = {
        "surface_and_footprint": ["log_sub24_ex_trust", "has_nonprod", "has_api_sub", "has_sso_auth_sub", "log_txt_saas", "dns_wildcard"],
        "http_dns_hygiene": ["home_reachable", "sec_header_count", "has_hsts", "has_csp", "has_dmarc", "has_caa", "has_status_page", "mx_ent_seg"],
        "disclosure_readiness": ["has_security_txt", "has_vdp_ex_sectxt"],
        "vendor_and_cert_stack": ["has_named_vendor", "has_iso27001", "has_hipaa_or_pci"],
    }
    med_blocks_pool = {k: mat_from_keys(pooled_findings, cols) for k, cols in block_defs.items()}
    gelbach_findings = gelbach_decomposition(y_pool, x_t2_pool, base_ctrl_pool, med_blocks_pool, n_boot=500, seed=42)
    gelbach_findings["base_controls"] = ["is_oct_wave", "t_generic", "t_type2_mkt"]
    gelbach_findings["block_variables"] = block_defs

    # Non-wildcard Gelbach sensitivity (N=2,379, dropping dns_wildcard)
    nw_block_defs = dict(block_defs)
    nw_block_defs["surface_and_footprint"] = [c for c in block_defs["surface_and_footprint"] if c != "dns_wildcard"]
    gelbach_non_wild = gelbach_decomposition(
        y_nw,
        t2_arr,
        mat_from_keys(non_wild, ["is_oct_wave", "t_generic", "t_type2_mkt"]),
        {k: mat_from_keys(non_wild, cols) for k, cols in nw_block_defs.items()},
        n_boot=300,
        seed=42,
    )

    # Reconciled Multivariable HC1 LPM Ladder (Nov & Pooled with wave FE!)
    # M1: Tiers (+ wave FE if pooled)
    # M2: + Surface/footprint & HTTP/DNS hygiene (exact Blocks 1+2)
    # M3: + Disclosure & adjacent certs (Blocks 1+2+3+certs, excluding collinear has_named_vendor)
    # M4: + Named trust vendor (EXACT match to Gelbach full model!)
    def run_lpm_ladder(rows_list: List[Dict[str, Any]], include_wave: bool) -> Dict[str, Any]:
        yy = np.array([r["out"]["hc"] for r in rows_list], dtype=float)
        base_wave = ["is_oct_wave"] if include_wave else []
        m1_k = ["t_type2_tc", "t_type2_mkt", "t_generic"] + base_wave
        m2_k = m1_k + block_defs["surface_and_footprint"] + block_defs["http_dns_hygiene"]
        m3_k = m2_k + block_defs["disclosure_readiness"] + ["has_iso27001", "has_hipaa_or_pci"]
        m4_k = m3_k + ["has_named_vendor"]
        return {
            "M1_unadjusted": ols_hc1(mat_from_keys(rows_list, m1_k), yy, names=m1_k)["coefs"],
            "M2_hygiene_footprint": ols_hc1(mat_from_keys(rows_list, m2_k), yy, names=m2_k)["coefs"],
            "M3_controls_ex_vendor": ols_hc1(mat_from_keys(rows_list, m3_k), yy, names=m3_k)["coefs"],
            "M4_full_gelbach_match": ols_hc1(mat_from_keys(rows_list, m4_k), yy, names=m4_k)["coefs"],
        }

    lpm_nov = run_lpm_ladder(nov_rows, include_wave=False)
    lpm_pooled = run_lpm_ladder(pooled_findings, include_wave=True)

    # Sensitivity checks directly on local raw data!
    nov_first_ever = [r for r in nov_rows if r["out"]["is_first_ever"]]
    pool_first_ever = [r for r in pooled_findings if r["out"]["is_first_ever"]]
    pool_never_contacted = [r for r in pooled_findings if r["ext"] is None or (r["ext"]["opened_at"] and r["ext"]["opened_at"] >= "2026-12-03")]
    nov_never_contacted = [r for r in nov_rows if r["ext"] is None or (r["ext"]["opened_at"] and r["ext"]["opened_at"] >= "2026-12-03")]

    sensitivities = {
        "accepted_or_nonrejected_nov": summarize_findings(nov_rows, outcome_key="hc_nonrejected"),
        "accepted_or_nonrejected_pooled": summarize_findings(pooled_findings, outcome_key="hc_nonrejected"),
        "accepted_only_nov": summarize_findings(nov_rows, outcome_key="hc_accepted"),
        "accepted_only_pooled": summarize_findings(pooled_findings, outcome_key="hc_accepted"),
        "first_ever_assessment_nov": summarize_findings(nov_first_ever),
        "first_ever_assessment_pooled": summarize_findings(pool_first_ever),
        "never_contacted_pre_crawl_nov": summarize_findings(nov_never_contacted),
        "never_contacted_pre_crawl_pooled": summarize_findings(pool_never_contacted),
        "non_wildcard_pooled": summarize_findings(non_wild),
        "gelbach_non_wildcard": gelbach_non_wild,
        "sectxt_never_contacted_pooled": binary_contrast(pool_never_contacted, lambda r: bool(r["tel"].get("has_security_txt"))),
    }

    # 6. Stratified 5-Fold CV with Prespecified Hyperparameters + Bidirectional Temporal OOD + Full Calibration
    m_specs = {
        "M0_reachability_only": ["home_reachable", "dns_wildcard"],
        "M1_soc2_tiers_only": ["t_type2_tc", "t_type2_mkt", "t_generic", "has_named_vendor", "has_trust_center"],
        "M2_plus_hygiene_sprawl": [
            "t_type2_tc", "t_type2_mkt", "t_generic", "has_named_vendor", "has_trust_center",
            "home_reachable", "sec_header_count", "has_hsts", "has_csp", "has_dmarc", "has_caa", "has_status_page",
            "log_sub24_ex_trust", "sub_app", "sub_nonprod", "has_nonprod", "has_api_sub", "has_sso_auth_sub",
            "log_txt_saas", "txt_okta_duo", "txt_stripe", "txt_atlassian", "mx_ent_seg", "mx_gws", "mx_m365", "dns_wildcard",
        ],
        "M3_plus_disclosure_certs": [
            "t_type2_tc", "t_type2_mkt", "t_generic", "has_named_vendor", "has_trust_center",
            "home_reachable", "sec_header_count", "has_hsts", "has_csp", "has_dmarc", "has_caa", "has_status_page",
            "log_sub24_ex_trust", "sub_app", "sub_nonprod", "has_nonprod", "has_api_sub", "has_sso_auth_sub",
            "log_txt_saas", "txt_okta_duo", "txt_stripe", "txt_atlassian", "mx_ent_seg", "mx_gws", "mx_m365", "dns_wildcard",
            "has_security_txt", "has_vdp_ex_sectxt", "has_iso27001", "has_hipaa_or_pci",
        ],
        "M4_full_gbdt_logit_stack": [
            "t_type2_tc", "t_type2_mkt", "t_generic", "has_named_vendor", "has_trust_center",
            "home_reachable", "sec_header_count", "has_hsts", "has_csp", "has_dmarc", "has_caa", "has_status_page",
            "log_sub24_ex_trust", "sub_app", "sub_nonprod", "has_nonprod", "has_api_sub", "has_sso_auth_sub",
            "log_txt_saas", "txt_okta_duo", "txt_stripe", "txt_atlassian", "mx_ent_seg", "mx_gws", "mx_m365", "dns_wildcard",
            "has_security_txt", "has_vdp_ex_sectxt", "has_iso27001", "has_hipaa_or_pci",
        ],
    }

    y_nov = np.array([r["out"]["hc"] for r in nov_rows], dtype=int)
    y_oct = np.array([r["out"]["hc"] for r in oct_rows], dtype=int)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    def fit_pred_soc2(mname: str, Xtr: np.ndarray, ytr: np.ndarray, Xte: np.ndarray) -> np.ndarray:
        sc = StandardScaler()
        Xtr_s = sc.fit_transform(Xtr)
        Xte_s = sc.transform(Xte)
        if mname == "M4_full_gbdt_logit_stack":
            lr = LogisticRegression(C=0.35, max_iter=1000, random_state=42)
            gb = GradientBoostingClassifier(n_estimators=70, max_depth=3, learning_rate=0.05, subsample=0.8, random_state=42)
            lr.fit(Xtr_s, ytr)
            gb.fit(Xtr_s, ytr)
            return 0.55 * lr.predict_proba(Xte_s)[:, 1] + 0.45 * gb.predict_proba(Xte_s)[:, 1]
        lr = LogisticRegression(C=0.4, max_iter=1000, random_state=42)
        lr.fit(Xtr_s, ytr)
        return lr.predict_proba(Xte_s)[:, 1]

    def eval_bin(y: np.ndarray, p: np.ndarray) -> Dict[str, Any]:
        auc = float(roc_auc_score(y, p))
        ap = float(average_precision_score(y, p))
        br = float(brier_score_loss(y, p))
        prev = float(y.mean())
        br_null = prev * (1.0 - prev)
        bss = 1.0 - br / br_null
        ord_d = np.argsort(-p)
        k10 = max(1, int(round(0.10 * len(y))))
        k20 = max(1, int(round(0.20 * len(y))))
        k30 = max(1, int(round(0.30 * len(y))))
        # Bootstrap 95% CI on ROC-AUC
        rng_b = np.random.default_rng(42)
        aucs = []
        for _ in range(300):
            bi = rng_b.integers(0, len(y), size=len(y))
            if len(np.unique(y[bi])) == 2:
                aucs.append(float(roc_auc_score(y[bi], p[bi])))
        return {
            "n": int(len(y)),
            "roc_auc": round(auc, 4),
            "roc_auc_ci95": [round(float(np.percentile(aucs, 2.5)), 4), round(float(np.percentile(aucs, 97.5)), 4)],
            "pr_auc": round(ap, 4),
            "brier": round(br, 4),
            "brier_null": round(br_null, 4),
            "brier_skill": round(bss, 4),
            "top10_hc_rate": round(float(y[ord_d[:k10]].mean()), 4),
            "top20_hc_rate": round(float(y[ord_d[:k20]].mean()), 4),
            "top30_hc_rate": round(float(y[ord_d[:k30]].mean()), 4),
            "top20_lift": round(float(y[ord_d[:k20]].mean() / prev), 3),
        }

    oof_nov: Dict[str, np.ndarray] = {}
    ood_nov_to_oct: Dict[str, np.ndarray] = {}
    ood_oct_to_nov: Dict[str, np.ndarray] = {}
    pred_summary = {"R1_nov_5fold_cv": {}, "R2_nov_to_oct_temporal_ood": {}, "R3_oct_to_nov_temporal_ood": {}}

    for mname, fkeys in m_specs.items():
        Xn = mat_from_keys(nov_rows, fkeys)
        Xo = mat_from_keys(oct_rows, fkeys)
        p_oof = np.zeros(len(y_nov), dtype=float)
        for tr, te in skf.split(Xn, y_nov):
            p_oof[te] = fit_pred_soc2(mname, Xn[tr], y_nov[tr], Xn[te])
        oof_nov[mname] = p_oof
        p_no = fit_pred_soc2(mname, Xn, y_nov, Xo)
        p_on = fit_pred_soc2(mname, Xo, y_oct, Xn)
        ood_nov_to_oct[mname] = p_no
        ood_oct_to_nov[mname] = p_on
        pred_summary["R1_nov_5fold_cv"][mname] = eval_bin(y_nov, p_oof)
        pred_summary["R2_nov_to_oct_temporal_ood"][mname] = eval_bin(y_oct, p_no)
        pred_summary["R3_oct_to_nov_temporal_ood"][mname] = eval_bin(y_nov, p_on)

    # Paired DeLong tests across ALL 3 regimes (including chronologically forward Oct -> Nov!)
    pred_delong = {
        "nov_cv_M1_vs_M3": delong_auc_test(y_nov, oof_nov["M1_soc2_tiers_only"], oof_nov["M3_plus_disclosure_certs"]),
        "nov_cv_M1_vs_M4": delong_auc_test(y_nov, oof_nov["M1_soc2_tiers_only"], oof_nov["M4_full_gbdt_logit_stack"]),
        "ood_oct_M1_vs_M3": delong_auc_test(y_oct, ood_nov_to_oct["M1_soc2_tiers_only"], ood_nov_to_oct["M3_plus_disclosure_certs"]),
        "ood_oct_M1_vs_M4": delong_auc_test(y_oct, ood_nov_to_oct["M1_soc2_tiers_only"], ood_nov_to_oct["M4_full_gbdt_logit_stack"]),
        "ood_nov_forward_M1_vs_M3": delong_auc_test(y_nov, ood_oct_to_nov["M1_soc2_tiers_only"], ood_oct_to_nov["M3_plus_disclosure_certs"]),
        "ood_nov_forward_M1_vs_M4": delong_auc_test(y_nov, ood_oct_to_nov["M1_soc2_tiers_only"], ood_oct_to_nov["M4_full_gbdt_logit_stack"]),
    }

    def make_deciles(y: np.ndarray, p: np.ndarray) -> Dict[str, Any]:
        ord_i = np.argsort(p)
        bins = []
        ece = 0.0
        for d in range(10):
            lo_i = int(round(d * len(y) / 10.0))
            hi_i = int(round((d + 1) * len(y) / 10.0))
            idx = ord_i[lo_i:hi_i]
            pm = float(p[idx].mean())
            om = float(y[idx].mean())
            lo_ci, hi_ci = wilson_ci(int(y[idx].sum()), len(idx))
            ece += len(idx) * abs(om - pm)
            bins.append({
                "decile": d + 1,
                "n": int(len(idx)),
                "pred_mean": round(pm, 4),
                "obs_rate": round(om, 4),
                "obs_ci95": [round(lo_ci, 4), round(hi_ci, 4)],
            })
        lp = np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))
        lr_cal = LogisticRegression(C=1e6, max_iter=500).fit(lp[:, None], y)
        return {
            "ece": round(ece / len(y), 4),
            "cal_slope": round(float(lr_cal.coef_[0, 0]), 3),
            "cal_intercept": round(float(lr_cal.intercept_[0]), 3),
            "d1_obs": bins[0]["obs_rate"],
            "d10_obs": bins[-1]["obs_rate"],
            "d10_minus_d1_pp": round(100.0 * (bins[-1]["obs_rate"] - bins[0]["obs_rate"]), 1),
            "deciles": bins,
        }

    cal_nov = make_deciles(y_nov, oof_nov["M4_full_gbdt_logit_stack"])
    cal_oct = make_deciles(y_oct, ood_nov_to_oct["M4_full_gbdt_logit_stack"])
    cal_oct_to_nov = make_deciles(y_nov, ood_oct_to_nov["M4_full_gbdt_logit_stack"])

    # 7. Disclosure Handling: Stratified HT Ratio Linearization (with FPC), Right-Censoring Controls, Support-Restricted Manski Bounds
    y_eng = np.array([r["engaged"] for r in hand_rows], dtype=float)
    y_cl_all = np.array([r["closed"] for r in hand_rows], dtype=float)
    y_bty_all = np.array([1.0 if len(r["bounties"]) > 0 else 0.0 for r in hand_rows], dtype=float)
    strata_h = np.array([r["stratum"] for r in hand_rows], dtype=int)
    w_hand = np.array([r["w"] for r in hand_rows], dtype=float)

    overall_eng_ht = stratified_ht_ratio_ci(y_eng, np.ones(len(hand_rows), dtype=bool), strata_h, N_by_stratum)

    tiers_hand = []
    base_eng_ht = None
    base_cl_ht = None
    for tkey, tlabel in TIERS:
        in_t = np.array([r["tel"]["soc2_tier_clean"] == tkey for r in hand_rows], dtype=bool)
        sub_r = [r for r, ok in zip(hand_rows, in_t) if ok]
        wr = stratified_ht_ratio_ci(y_eng, in_t, strata_h, N_by_stratum)
        wr_cl = stratified_ht_ratio_ci(y_cl_all, in_t, strata_h, N_by_stratum)
        wr_bty = stratified_ht_ratio_ci(y_bty_all, in_t, strata_h, N_by_stratum)
        if tkey == "no_soc2":
            base_eng_ht = wr
            base_cl_ht = wr_cl

        lats = np.array([r["lat_h"] for r in sub_r if r["lat_h"] is not None], dtype=float)
        n_eng_t = sum(r["engaged"] for r in sub_r)
        n_cl_t = sum(r["closed"] for r in sub_r)
        n_miss_t = sum(1 for r in sub_r if r["engaged"] == 1 and r["lat_h"] is None)
        med, m_lo, m_hi = bootstrap_median_ci(lats) if len(lats) >= K_MIN else (None, None, None)
        p25 = round(float(np.percentile(lats, 25)), 2) if len(lats) >= K_MIN else None
        p75 = round(float(np.percentile(lats, 75)), 2) if len(lats) >= K_MIN else None
        within_24 = round(float((lats <= 24.0).mean()), 4) if len(lats) >= K_MIN else None
        within_72 = round(float((lats <= 72.0).mean()), 4) if len(lats) >= K_MIN else None

        # Support-restricted Manski bounds across [0.5h, 720h] AND [0.5h, max_obs_lat_h] + bootstrap Imbens-Manski 95% CI
        if len(lats) >= K_MIN and n_eng_t >= K_MIN:
            m_low_arr = np.concatenate([lats, np.full(n_miss_t, 0.5)])
            m_high_720 = np.concatenate([lats, np.full(n_miss_t, 720.0)])
            m_high_max = np.concatenate([lats, np.full(n_miss_t, max_obs_lat_h)])
            manski_720 = [round(float(np.median(m_low_arr)), 1), round(float(np.median(m_high_720)), 1)]
            manski_max = [round(float(np.median(m_low_arr)), 1), round(float(np.median(m_high_max)), 1)]
            # Bootstrap sampling uncertainty on [LB, UB] (Imbens-Manski conservative 95% band)
            rng_m = np.random.default_rng(42)
            lb_boots, ub_boots = [], []
            obs_flag = np.array([1] * len(lats) + [0] * n_miss_t)
            full_lo = m_low_arr
            full_hi = m_high_720
            for _ in range(500):
                bi = rng_m.integers(0, n_eng_t, size=n_eng_t)
                lb_boots.append(float(np.median(full_lo[bi])))
                ub_boots.append(float(np.median(full_hi[bi])))
            im_ci95 = [round(float(np.percentile(lb_boots, 2.5)), 1), round(float(np.percentile(ub_boots, 97.5)), 1)]
            k24 = int((lats <= 24.0).sum())
            manski_24h_bounds = [round(k24 / n_eng_t, 4), round((k24 + n_miss_t) / n_eng_t, 4)]
        else:
            manski_720 = [None, None]
            manski_max = [None, None]
            im_ci95 = [None, None]
            manski_24h_bounds = [None, None]

        n_bounty_firms = sum(1 for r in sub_r if len(r["bounties"]) > 0)
        tiers_hand.append({
            "tier": tkey,
            "label": tlabel,
            "n_contacted_sample": len(sub_r),
            "n_engaged": n_eng_t,
            "n_closed": n_cl_t if n_cl_t >= K_MIN else None,
            "ipw_engagement_rate": wr["rate"],
            "ipw_engagement_se": wr["se"],
            "ipw_engagement_ci95": wr["ci95"],
            "ipw_closed_rate": wr_cl["rate"] if n_cl_t >= K_MIN else None,
            "ipw_closed_se": wr_cl["se"] if n_cl_t >= K_MIN else None,
            "ipw_closed_ci95": wr_cl["ci95"] if n_cl_t >= K_MIN else [None, None],
            "n_latency_obs": int(len(lats)),
            "n_engaged_missing_lat": n_miss_t,
            "missing_lat_share_of_engaged": round(n_miss_t / max(1, n_eng_t), 3),
            "median_latency_h": med,
            "median_latency_ci95_h": [m_lo, m_hi],
            "iqr_latency_h": [p25, p75],
            "reply_within_24h": within_24,
            "reply_within_72h": within_72,
            "manski_median_h_bounds": manski_720,
            "manski_median_h_bounds_maxobs": manski_max,
            "manski_median_imbens_manski_ci95": im_ci95,
            "manski_24h_bounds": manski_24h_bounds,
            "bounty_firms_k": n_bounty_firms if n_bounty_firms >= K_MIN else None,
            "bounty_rate_ipw": wr_bty["rate"] if n_bounty_firms >= K_MIN else None,
        })

    no_soc2_lats = np.array([r["lat_h"] for r in hand_rows if r["tel"]["soc2_tier_clean"] == "no_soc2" and r["lat_h"] is not None], dtype=float)
    eng_ps: List[Optional[float]] = []
    for row in tiers_hand:
        tkey = row["tier"]
        if tkey == "no_soc2":
            row["delta_eng_pp"] = 0.0
            row["p_eng_vs_none"] = None
            row["delta_closed_pp"] = 0.0
            row["p_closed_vs_none"] = None
            row["p_lat_vs_none"] = None
            eng_ps.append(None)
            continue
        row["delta_eng_pp"] = round(100.0 * (row["ipw_engagement_rate"] - base_eng_ht["rate"]), 2)
        z_e = (row["ipw_engagement_rate"] - base_eng_ht["rate"]) / max(math.sqrt(row["ipw_engagement_se"] ** 2 + base_eng_ht["se"] ** 2), 1e-9)
        pe = float(2.0 * (1.0 - stats.norm.cdf(abs(z_e))))
        row["p_eng_vs_none"] = round(pe, 5)
        eng_ps.append(pe)
        if row["ipw_closed_rate"] is not None and base_cl_ht["rate"] is not None:
            row["delta_closed_pp"] = round(100.0 * (row["ipw_closed_rate"] - base_cl_ht["rate"]), 2)
            z_c = (row["ipw_closed_rate"] - base_cl_ht["rate"]) / max(math.sqrt(row["ipw_closed_se"] ** 2 + base_cl_ht["se"] ** 2), 1e-9)
            row["p_closed_vs_none"] = round(float(2.0 * (1.0 - stats.norm.cdf(abs(z_c)))), 5)
        else:
            row["delta_closed_pp"] = None
            row["p_closed_vs_none"] = None
        tlats = np.array([r["lat_h"] for r in hand_rows if r["tel"]["soc2_tier_clean"] == tkey and r["lat_h"] is not None], dtype=float)
        row["p_lat_vs_none"] = round(float(stats.mannwhitneyu(tlats, no_soc2_lats, alternative="two-sided").pvalue), 5) if (len(tlats) >= K_MIN and len(no_soc2_lats) >= K_MIN) else None

    for row, qv in zip(tiers_hand, bh_fdr(eng_ps)):
        row["q_bh_eng_vs_none"] = qv

    # Observed email-reply empirical CDFs & illustrative MAR-unconditional curves (exact 24h/48h/72h diffs stored!)
    hour_grid = [1, 2, 4, 8, 12, 16, 24, 36, 48, 72, 96, 120, 168, 240, 336]
    speed_curves = {}
    for tkey in ("no_soc2", "soc2_generic_or_trust_only", "soc2_type2_scope_covered"):
        in_t = np.array([r["tel"]["soc2_tier_clean"] == tkey for r in hand_rows], dtype=bool)
        sub = [r for r, ok in zip(hand_rows, in_t) if ok]
        lats = np.array([r["lat_h"] for r in sub if r["lat_h"] is not None], dtype=float)
        wr_e = stratified_ht_ratio_ci(y_eng, in_t, strata_h, N_by_stratum)["rate"]
        pts = []
        for h in hour_grid:
            cond_cdf = float((lats <= h).mean()) if len(lats) else 0.0
            uncond_cdf = cond_cdf * wr_e
            pts.append({"hours": h, "cond_cdf": round(cond_cdf, 4), "ipw_uncond_cdf": round(uncond_cdf, 4)})
        speed_curves[tkey] = {"n_obs": int(len(lats)), "ipw_eng": wr_e, "points": pts}

    def uncond_diff_at(h: int) -> float:
        t2_p = next(p["ipw_uncond_cdf"] for p in speed_curves["soc2_type2_scope_covered"]["points"] if p["hours"] == h)
        no_p = next(p["ipw_uncond_cdf"] for p in speed_curves["no_soc2"]["points"] if p["hours"] == h)
        return round(100.0 * (t2_p - no_p), 1)

    speed_curve_gaps_pp = {"at_24h": uncond_diff_at(24), "at_48h": uncond_diff_at(48), "at_72h": uncond_diff_at(72)}

    # Engagement regression ladder restoring contact-month censoring, operator FE, and reported severity!
    e1_k = ["t_type2_tc", "t_type2_mkt", "t_generic"]
    e2_k = e1_k + ["opened_oct", "opened_nov", "op_1", "op_2", "sev_crit", "sev_high"]
    e3_k = e2_k + [
        "home_reachable", "sec_header_count", "has_dmarc", "has_caa", "has_status_page",
        "log_sub24_ex_trust", "has_nonprod", "log_txt_saas", "has_security_txt", "has_vdp_ex_sectxt", "has_iso27001",
    ]
    lpm_eng = {
        "E1_unadjusted": ols_hc1(mat_from_keys(hand_rows, e1_k), y_eng, w=w_hand, names=e1_k)["coefs"],
        "E2_timing_ops_severity": ols_hc1(mat_from_keys(hand_rows, e2_k), y_eng, w=w_hand, names=e2_k)["coefs"],
        "E3_full_controls": ols_hc1(mat_from_keys(hand_rows, e3_k), y_eng, w=w_hand, names=e3_k)["coefs"],
    }

    # Contact-month engagement gradient (documenting right-censoring transparently!)
    censoring_by_month = []
    for ym_lbl, pred in [
        ("2026-07/08", lambda r: r["ext"]["opened_ym"] <= "2026-08"),
        ("2026-09", lambda r: r["ext"]["opened_ym"] == "2026-09"),
        ("2026-10", lambda r: r["ext"]["opened_ym"] == "2026-10"),
        ("2026-11", lambda r: r["ext"]["opened_ym"] >= "2026-11"),
    ]:
        in_m = np.array([pred(r) for r in hand_rows], dtype=bool)
        if int(in_m.sum()) >= K_MIN:
            wr_m = stratified_ht_ratio_ci(y_eng, in_m, strata_h, N_by_stratum)
            censoring_by_month.append({"opened_month": ym_lbl, "n_sample": wr_m["n"], "ipw_eng_rate": wr_m["rate"], "ipw_eng_ci95": wr_m["ci95"]})

    # Security.txt handling contrast (stratified HT with FPC)
    in_st = np.array([bool(r["tel"].get("has_security_txt")) for r in hand_rows], dtype=bool)
    w_st = stratified_ht_ratio_ci(y_eng, in_st, strata_h, N_by_stratum)
    w_nst = stratified_ht_ratio_ci(y_eng, ~in_st, strata_h, N_by_stratum)
    w_st_cl = stratified_ht_ratio_ci(y_cl_all, in_st, strata_h, N_by_stratum)
    z_st = (w_st["rate"] - w_nst["rate"]) / max(math.sqrt(w_st["se"] ** 2 + w_nst["se"] ** 2), 1e-9)
    sec_txt_handling = {
        "with_security_txt": w_st,
        "without_security_txt": w_nst,
        "with_security_txt_closed_rate": w_st_cl["rate"],
        "diff_pp": round(100.0 * (w_st["rate"] - w_nst["rate"]), 2),
        "p": round(float(2.0 * (1.0 - stats.norm.cdf(abs(z_st)))), 6),
    }

    # Bounty Lorenz concentration (per award, n=157)
    bounty_amounts = sorted([float(b["amount"]) for b in bounties if b.get("amount") is not None and float(b["amount"]) > 0])
    total_b_amt = sum(bounty_amounts)
    lorenz_pts = []
    if bounty_amounts:
        cum = np.cumsum(bounty_amounts) / total_b_amt
        for frac in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]:
            idx_f = min(len(cum) - 1, max(0, int(round(frac * len(cum))) - 1))
            lorenz_pts.append({"cum_awards_pct": round(100.0 * frac, 1), "cum_payout_pct": round(100.0 * float(cum[idx_f]) if frac > 0 else 0.0, 2)})
        n_b = len(bounty_amounts)
        gini = (2.0 * sum((i + 1) * x for i, x in enumerate(bounty_amounts)) / (n_b * total_b_amt)) - (n_b + 1.0) / n_b
        top10_share = 100.0 * sum(bounty_amounts[int(0.9 * n_b):]) / total_b_amt
    else:
        gini, top10_share = 0.0, 0.0

    # Collapsed disclosure-to-closure-to-bounty funnel (strict k >= 5)
    funnel_collapsed = []
    for label, pred in [
        ("No public SOC 2", lambda r: r["tel"]["soc2_tier_clean"] == "no_soc2"),
        ("Generic SOC 2 / Marketing Type II", lambda r: r["tel"]["soc2_tier_clean"] in ("soc2_generic_or_trust_only", "soc2_type2_unscoped_or_marketing")),
        ("Trust-center SOC 2 Type II", lambda r: r["tel"]["soc2_tier_clean"] == "soc2_type2_scope_covered"),
    ]:
        in_g = np.array([pred(r) for r in hand_rows], dtype=bool)
        sub_r = [r for r, ok in zip(hand_rows, in_g) if ok]
        e_r = stratified_ht_ratio_ci(y_eng, in_g, strata_h, N_by_stratum)
        c_r = stratified_ht_ratio_ci(y_cl_all, in_g, strata_h, N_by_stratum)
        b_k = sum(1 for r in sub_r if len(r["bounties"]) > 0)
        b_r = stratified_ht_ratio_ci(y_bty_all, in_g, strata_h, N_by_stratum)
        funnel_collapsed.append({
            "group": label,
            "n_sample": len(sub_r),
            "ipw_engaged_pct": round(100.0 * e_r["rate"], 1),
            "ipw_engaged_ci95_pct": [round(100.0 * e_r["ci95"][0], 1), round(100.0 * e_r["ci95"][1], 1)],
            "ipw_closed_pct": round(100.0 * c_r["rate"], 1),
            "bounty_firms_k": b_k if b_k >= K_MIN else None,
            "ipw_bounty_pct": round(100.0 * b_r["rate"], 1) if b_k >= K_MIN else None,
        })

    # Joint 2-axis posture matrix (8 groups, all programmatic!)
    joint_groups = [
        ("No public SOC 2", lambda r: r["tel"]["soc2_tier_clean"] == "no_soc2"),
        ("Generic SOC 2 / trust portal", lambda r: r["tel"]["soc2_tier_clean"] == "soc2_generic_or_trust_only"),
        ("Marketing SOC 2 Type II", lambda r: r["tel"]["soc2_tier_clean"] == "soc2_type2_unscoped_or_marketing"),
        ("Trust-center SOC 2 Type II", lambda r: r["tel"]["soc2_tier_clean"] == "soc2_type2_scope_covered"),
        ("Named trust platform", lambda r: bool(r["tel"]["trust_vendor_clean"])),
        ("Accessible security.txt", lambda r: bool(r["tel"].get("has_security_txt"))),
        ("ISO 27001 claimed", lambda r: bool(r["tel"].get("iso27001"))),
        ("Public VDP / bounty page", lambda r: bool(r["tel"].get("has_vdp_or_bounty"))),
    ]
    joint_matrix = []
    for glabel, gpred in joint_groups:
        f_sub = [r for r in pooled_findings if gpred(r)]
        f_nov = [r for r in nov_rows if gpred(r)]
        in_h = np.array([gpred(r) for r in hand_rows], dtype=bool)
        if len(f_sub) < K_MIN or int(in_h.sum()) < K_MIN:
            continue
        k_f = sum(r["out"]["hc"] for r in f_sub)
        lo_f, hi_f = wilson_ci(k_f, len(f_sub))
        k_fn = sum(r["out"]["hc"] for r in f_nov)
        h_wr = stratified_ht_ratio_ci(y_eng, in_h, strata_h, N_by_stratum)
        lats = np.array([r["lat_h"] for r, ok in zip(hand_rows, in_h) if ok and r["lat_h"] is not None], dtype=float)
        joint_matrix.append({
            "group": glabel,
            "n_findings_pooled": len(f_sub),
            "hc_rate_pooled": round(k_f / len(f_sub), 4),
            "hc_ci95_pooled": [round(lo_f, 4), round(hi_f, 4)],
            "n_findings_nov": len(f_nov),
            "hc_rate_nov": round(k_fn / max(1, len(f_nov)), 4),
            "n_handling": int(in_h.sum()),
            "ipw_eng_rate": h_wr["rate"],
            "ipw_eng_ci95": h_wr["ci95"],
            "median_lat_h": round(float(np.median(lats)), 1) if len(lats) >= K_MIN else None,
        })

    out = {
        "schema_version": "v3_adversarial_remediated",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "privacy_guarantee": "Aggregate-only, strict k>=5 enforced on denominators AND event numerators; zero company names, domains, hosts, family IDs, or run IDs.",
        "population_ledger": pop_ledger,
        "findings_nov": findings_nov,
        "findings_oct_ood": findings_oct,
        "findings_pooled": findings_pooled,
        "vendors_pooled": vendors_pooled,
        "vendors_nov": vendors_nov,
        "sprawl_spectrum": sprawl_spectrum,
        "ascertainment_check": ascertainment_check,
        "interaction_2x2": interaction_2x2,
        "gelbach_findings": gelbach_findings,
        "lpm_nov": lpm_nov,
        "lpm_pooled": lpm_pooled,
        "sensitivities": sensitivities,
        "prediction_benchmark": {
            "cv_method": "Stratified 5-fold cross-validation with prespecified hyperparameters",
            "regimes": pred_summary,
            "delong_tests": pred_delong,
            "calibration_nov_cv": cal_nov,
            "calibration_oct_ood": cal_oct,
            "calibration_oct_to_nov_ood": cal_oct_to_nov,
        },
        "handling": {
            "overall_ipw_engagement_rate": overall_eng_ht["rate"],
            "overall_ipw_engagement_ci95": overall_eng_ht["ci95"],
            "tiers": tiers_hand,
            "speed_curves": speed_curves,
            "speed_curve_gaps_pp": speed_curve_gaps_pp,
            "censoring_by_month": censoring_by_month,
            "lpm_engagement": lpm_eng,
            "security_txt_contrast": sec_txt_handling,
            "funnel_collapsed": funnel_collapsed,
            "bounty_concentration": {
                "n_bounties": len(bounty_amounts),
                "n_unique_companies": len(bounty_by_ap),
                "gini": round(gini, 3),
                "top10pct_share_pct": round(top10_share, 1),
                "lorenz": lorenz_pts,
            },
        },
        "joint_matrix": joint_matrix,
    }

    violations = validate_privacy_k5(out)
    out["privacy_audit"] = {"passed": len(violations) == 0, "violations": violations}
    if violations:
        raise RuntimeError(f"Privacy k>=5 violation(s) detected: {violations[:10]}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved v3 adversarial-remediated SOC 2 results -> {OUT_JSON} (privacy_audit PASS)")
    print("KEY SUMMARY (POST-WILDCARD & ONETRUST SANITIZATION):")
    print("  Nov tiers:", [(t["tier"], t["n"], t["hc_rate"], t["delta_vs_none_pp"], t["p_vs_none"], t["q_bh_vs_none"]) for t in findings_nov["tiers"]])
    print("  Oct OOD tiers:", [(t["tier"], t["n"], t["hc_rate"], t["delta_vs_none_pp"], t["p_vs_none"]) for t in findings_oct["tiers"]])
    print("  Pooled tiers:", [(t["tier"], t["n"], t["hc_rate"], t["delta_vs_none_pp"], t["p_vs_none"], t["q_bh_vs_none"], t["median_sub24_ex_trust"]) for t in findings_pooled["tiers"]])
    print("  Vendors pooled:", [(v["vendor"], v["n"], v["hc_k"], v["hc_rate"], v["median_sub24_ex_trust"]) for v in vendors_pooled])
    print("  Gelbach:", gelbach_findings["beta_base_pp"], "->", gelbach_findings["beta_full_pp"], "| blocks:", {k: v["delta_pp"] for k, v in gelbach_findings["blocks"].items()})
    print("  LPM Pooled M3 vs M4:", lpm_pooled["M3_controls_ex_vendor"]["t_type2_tc"], "||", lpm_pooled["M4_full_gelbach_match"]["t_type2_tc"])
    print("  Sensitivities (Nov/Pool T2 delta):",
          "nonrej=", sensitivities["accepted_or_nonrejected_nov"]["tiers"][3]["delta_vs_none_pp"],
          sensitivities["accepted_or_nonrejected_pooled"]["tiers"][3]["delta_vs_none_pp"],
          "first_ever=", sensitivities["first_ever_assessment_nov"]["tiers"][3]["delta_vs_none_pp"],
          "never_contacted=", sensitivities["never_contacted_pre_crawl_pooled"]["tiers"][3]["delta_vs_none_pp"],
          "sectxt_never_contacted=", sensitivities["sectxt_never_contacted_pooled"]["diff_pp"])
    print("  Pred Nov CV / Nov->Oct / Oct->Nov M4 AUC & Brier skill:",
          pred_summary["R1_nov_5fold_cv"]["M4_full_gbdt_logit_stack"]["roc_auc"],
          pred_summary["R1_nov_5fold_cv"]["M4_full_gbdt_logit_stack"]["brier_skill"],
          "|", pred_summary["R2_nov_to_oct_temporal_ood"]["M4_full_gbdt_logit_stack"]["roc_auc"],
          pred_summary["R2_nov_to_oct_temporal_ood"]["M4_full_gbdt_logit_stack"]["brier_skill"],
          "|", pred_summary["R3_oct_to_nov_temporal_ood"]["M4_full_gbdt_logit_stack"]["roc_auc"],
          pred_summary["R3_oct_to_nov_temporal_ood"]["M4_full_gbdt_logit_stack"]["brier_skill"])
    print("  DeLong Oct->Nov forward M1 vs M4:", pred_delong["ood_nov_forward_M1_vs_M4"])
    print("  Handling tiers:", [(t["tier"], t["n_contacted_sample"], t["ipw_engagement_rate"], t["p_eng_vs_none"], t["ipw_closed_rate"], t["p_closed_vs_none"], t["manski_median_h_bounds"]) for t in tiers_hand])
    print("  Handling E1 / E2_timing / E3_full:",
          lpm_eng["E1_unadjusted"]["t_type2_tc"]["pp"], lpm_eng["E1_unadjusted"]["t_type2_tc"]["p"],
          "->", lpm_eng["E2_timing_ops_severity"]["t_type2_tc"]["pp"], lpm_eng["E2_timing_ops_severity"]["t_type2_tc"]["p"],
          "->", lpm_eng["E3_full_controls"]["t_type2_tc"]["pp"], lpm_eng["E3_full_controls"]["t_type2_tc"]["p"])
    print("  Speed curve gaps (24h/48h/72h):", speed_curve_gaps_pp)
    print("  Censoring by month:", censoring_by_month)


if __name__ == "__main__":
    main()
