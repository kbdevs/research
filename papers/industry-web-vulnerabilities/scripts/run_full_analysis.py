#!/usr/bin/env python3
"""
Reproducible statistical analysis pipeline for:
"Does Industry Explain Differences in Observed Web Vulnerabilities?
 Confounding, Measurement Sensitivity, and Operational Prioritization
 Across 5,696 Automated Security Assessments"

Reads private target-level datasets from ~/.config/disclosure-ops/research/peak-industry-study-2026-12-01/
and writes ONLY aggregate, privacy-safe summary statistics to
outputs/peak-industry-study-2026-12-01/study_results_final.json.

No target domains, company names, run IDs, or individual vulnerability reports
are written to the public output directory.
"""

from __future__ import annotations

import glob
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from sklearn.metrics import brier_score_loss, cohen_kappa_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

_SCRIPT_DIR = Path(__file__).resolve().parent
PRIVATE_DIR = Path.home() / ".config/disclosure-ops/research/peak-industry-study-2026-12-01"
PUBLIC_DIR = _SCRIPT_DIR.parent if _SCRIPT_DIR.name == "scripts" else _SCRIPT_DIR
OUT_JSON = (
    PUBLIC_DIR / "data" / "study_results_final.json"
    if (PUBLIC_DIR / "data").is_dir()
    else PUBLIC_DIR / "study_results_final.json"
)

RNG_SEED = 20261201

VERTICAL_LABELS = {
    "real_estate_hospitality": "Real Estate & Hospitality",
    "education_gov_nonprofit": "Education, Gov & Nonprofit",
    "logistics_transport": "Logistics & Transport",
    "retail_commerce": "Retail & E-Commerce",
    "industrial_energy": "Industrial & Energy",
    "media_telecom_marketing": "Media, Telecom & Marketing",
    "professional_business": "Professional & Business",
    "healthcare": "Healthcare & Life Sciences",
    "horizontal_tech": "Horizontal Tech & SaaS",
    "finance": "Finance & Insurance",
}

NAICS_LABELS = {
    "real_estate_hospitality_travel": "Real Estate & Hospitality",
    "education_government_nonprofit": "Education, Gov & Nonprofit",
    "logistics_transport_supply_chain": "Logistics & Transport",
    "retail_ecommerce_consumer": "Retail & E-Commerce",
    "manufacturing_industrial_energy": "Manufacturing, Ind. & Energy",
    "media_telecom_marketing": "Media, Telecom & Marketing",
    "professional_business_services": "Professional Services",
    "healthcare_life_sciences": "Healthcare & Life Sciences",
    "software_it": "Software & IT",
    "finance_insurance": "Finance & Insurance",
}

VULN_LABELS = {
    "broken_access_control_idor": "Broken Access Control / IDOR",
    "secret_data_exposure": "Secret / Sensitive Data Exposure",
    "injection_rce_ssrf": "Injection / RCE / SSRF",
    "auth_session_bypass": "Auth / Session Bypass",
    "xss_csrf_cors_client": "XSS / CSRF / CORS / Client",
    "misconfig_admin_storage": "Misconfig / Admin / Storage",
    "business_logic_payment": "Business Logic / Payment",
    "other": "Other",
}


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float, float]:
    if n <= 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (p, max(0.0, center - half), min(1.0, center + half))


def two_prop_ztest(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float]:
    if n1 == 0 or n2 == 0:
        return (0.0, 1.0)
    p1 = k1 / n1
    p2 = k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2))
    if se == 0:
        return (0.0, 1.0)
    z = (p1 - p2) / se
    p = 2.0 * (1.0 - stats.norm.cdf(abs(z)))
    return (float(z), float(p))


def holm_bonferroni(pvals: list[float]) -> list[float]:
    m = len(pvals)
    if m == 0:
        return []
    indexed = sorted(enumerate(pvals), key=lambda x: x[1])
    adj = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        val = min(1.0, p * (m - rank))
        running_max = max(running_max, val)
        adj[orig_idx] = running_max
    return adj


def cramers_v(chi2: float, n: int, r: int, c: int) -> float:
    denom = n * min(r - 1, c - 1)
    if denom <= 0:
        return 0.0
    return math.sqrt(chi2 / denom)


def load_master_df() -> pd.DataFrame:
    df = pd.read_csv(PRIVATE_DIR / "master_analytic_5696_enriched.csv", low_memory=False)
    for col in ["has_report", "is_software_vendor", "auth_surface_exposed"]:
        df[col] = df[col].map(lambda x: True if str(x).lower() == "true" else (False if str(x).lower() == "false" else np.nan))
    for col in ["any_claim", "high_crit", "critical", "finding_count", "has_vdp_or_bounty",
                "has_paid_bounty", "wave_in", "wave_external", "wave_excluded",
                "wave_corrected", "wave_top_q", "wave_top_10", "live_human_reply",
                "probe_ok", "has_hsts", "has_csp", "has_xfo", "has_signup_cta",
                "has_login_cta", "has_cart_cue", "is_wp"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["wave_pct"] = pd.to_numeric(df["wave_pct"], errors="coerce")
    df["live_bounty_usd"] = pd.to_numeric(df["live_bounty_usd"], errors="coerce").fillna(0.0)
    df["waf"] = df["waf"].fillna("unprobed").replace("", "none")
    df["sec_header_score"] = df[["has_hsts", "has_csp", "has_xfo"]].sum(axis=1, min_count=3)
    return df


def compute_sector_table(sub: pd.DataFrame, group_col: str, ref_group: str, label_map: dict[str, str]) -> dict[str, Any]:
    s = sub[sub[group_col].isin(label_map.keys())].copy()
    rows = []
    ref_df = s[s[group_col] == ref_group]
    ref_n = len(ref_df)
    ref_any = int(ref_df["any_claim"].sum())
    ref_hc = int(ref_df["high_crit"].sum())
    ref_cr = int(ref_df["critical"].sum())

    # Omnibus chi2
    omnibus = {}
    for outcome in ["any_claim", "high_crit", "critical"]:
        ct = pd.crosstab(s[group_col], s[outcome])
        chi2, p, dof, _ = stats.chi2_contingency(ct)
        omnibus[outcome] = {
            "chi2": round(float(chi2), 3),
            "dof": int(dof),
            "p_value": float(p),
            "cramers_v": round(cramers_v(float(chi2), len(s), ct.shape[0], ct.shape[1]), 4),
        }

    pvals_hc = []
    pvals_any = []
    temp_rows = []
    for key, g in s.groupby(group_col):
        n = len(g)
        k_any = int(g["any_claim"].sum())
        k_hc = int(g["high_crit"].sum())
        k_cr = int(g["critical"].sum())
        p_any, lo_any, hi_any = wilson_ci(k_any, n)
        p_hc, lo_hc, hi_hc = wilson_ci(k_hc, n)
        p_cr, lo_cr, hi_cr = wilson_ci(k_cr, n)
        z_hc, pv_hc = two_prop_ztest(k_hc, n, ref_hc, ref_n) if key != ref_group else (0.0, 1.0)
        z_any, pv_any = two_prop_ztest(k_any, n, ref_any, ref_n) if key != ref_group else (0.0, 1.0)
        self_reg_rate = float((g["achieved_access"] == "self_registration_trial").mean())
        auth_any_rate = float(g["achieved_access"].isin(["self_registration_trial", "authenticated_other", "sso_oauth_multitenant"]).mean())
        mean_findings = float(g["finding_count"].mean())
        mean_findings_pos = float(g.loc[g["any_claim"] == 1, "finding_count"].mean()) if k_any > 0 else 0.0
        temp_rows.append({
            "key": key,
            "label": label_map[key],
            "n": n,
            "any_k": k_any,
            "any_rate": round(p_any, 4),
            "any_ci": [round(lo_any, 4), round(hi_any, 4)],
            "hc_k": k_hc,
            "hc_rate": round(p_hc, 4),
            "hc_ci": [round(lo_hc, 4), round(hi_hc, 4)],
            "crit_k": k_cr,
            "crit_rate": round(p_cr, 4),
            "crit_ci": [round(lo_cr, 4), round(hi_cr, 4)],
            "mean_findings": round(mean_findings, 3),
            "mean_findings_pos": round(mean_findings_pos, 3),
            "self_reg_rate": round(self_reg_rate, 4),
            "auth_any_rate": round(auth_any_rate, 4),
            "hc_diff_vs_ref_pp": round((p_hc - (ref_hc / ref_n)) * 100.0, 2) if ref_n else 0.0,
            "any_diff_vs_ref_pp": round((p_any - (ref_any / ref_n)) * 100.0, 2) if ref_n else 0.0,
            "hc_p_raw": pv_hc,
            "any_p_raw": pv_any,
        })

    # Holm-Bonferroni on non-ref contrasts
    non_ref_idx = [i for i, r in enumerate(temp_rows) if r["key"] != ref_group]
    adj_hc = holm_bonferroni([temp_rows[i]["hc_p_raw"] for i in non_ref_idx])
    adj_any = holm_bonferroni([temp_rows[i]["any_p_raw"] for i in non_ref_idx])
    for pos, idx in enumerate(non_ref_idx):
        temp_rows[idx]["hc_p_holm"] = adj_hc[pos]
        temp_rows[idx]["any_p_holm"] = adj_any[pos]
    for r in temp_rows:
        if r["key"] == ref_group:
            r["hc_p_holm"] = None
            r["any_p_holm"] = None

    temp_rows.sort(key=lambda r: r["hc_rate"], reverse=True)
    return {
        "n_total": int(len(s)),
        "overall_any_rate": round(float(s["any_claim"].mean()), 4),
        "overall_hc_rate": round(float(s["high_crit"].mean()), 4),
        "overall_crit_rate": round(float(s["critical"].mean()), 4),
        "ref_group": ref_group,
        "omnibus": omnibus,
        "rows": temp_rows,
    }


def direct_standardization(
    df: pd.DataFrame,
    sector_col: str,
    strata_cols: list[str],
    outcome_col: str,
    n_boot: int = 1000,
    min_cell_sectors: int = 2,
) -> dict[str, Any]:
    """Direct standardization to the pooled marginal distribution of strata_cols
    within common-support strata, with bootstrap 95% CIs."""
    sub = df.dropna(subset=[sector_col, outcome_col] + strata_cols).copy()
    sub["_stratum"] = sub[strata_cols].astype(str).agg("|".join, axis=1)
    sectors = sorted(sub[sector_col].unique())

    # Identify common-support strata present in at least most sectors or compute sector-available weights
    # Strict common support: strata that appear in >= 8 of 10 sectors (or all sectors present in >=5)
    # Better: use pooled stratum weights over strata present in a sector, renormalizing only if a tiny stratum is absent,
    # AND report exact overlap coverage!
    stratum_counts = sub["_stratum"].value_counts()
    pooled_w = (stratum_counts / stratum_counts.sum()).to_dict()

    def _compute_rates(d: pd.DataFrame) -> dict[str, float]:
        sc = d["_stratum"].value_counts()
        pw = (sc / sc.sum()).to_dict()
        out = {}
        for sec, g in d.groupby(sector_col):
            grp = g.groupby("_stratum")[outcome_col].mean()
            w_sum = sum(pw.get(st, 0.0) for st in grp.index)
            if w_sum > 0:
                rate = sum(float(grp[st]) * pw.get(st, 0.0) for st in grp.index) / w_sum
            else:
                rate = float(g[outcome_col].mean())
            out[sec] = rate
        return out

    point = _compute_rates(sub)
    # Coverage of pooled weight per sector
    coverage = {}
    for sec, g in sub.groupby(sector_col):
        present = set(g["_stratum"].unique())
        coverage[sec] = round(sum(w for st, w in pooled_w.items() if st in present), 4)

    rng = np.random.default_rng(RNG_SEED)
    boot_vals = {sec: [] for sec in sectors}
    n = len(sub)
    idx_arr = np.arange(n)
    # Vectorized-ish fast bootstrap using numpy indices
    sec_arr = sub[sector_col].to_numpy()
    st_arr = sub["_stratum"].to_numpy()
    y_arr = sub[outcome_col].to_numpy(dtype=float)

    uniq_st, st_codes = np.unique(st_arr, return_inverse=True)
    uniq_sec, sec_codes = np.unique(sec_arr, return_inverse=True)
    n_st = len(uniq_st)
    n_sec = len(uniq_sec)

    for _ in range(n_boot):
        b_idx = rng.integers(0, n, size=n)
        b_st = st_codes[b_idx]
        b_sec = sec_codes[b_idx]
        b_y = y_arr[b_idx]

        st_tot = np.bincount(b_st, minlength=n_st).astype(float)
        pw_vec = st_tot / st_tot.sum()

        # Cell sums and counts via 2D index
        cell_idx = b_sec * n_st + b_st
        cell_cnt = np.bincount(cell_idx, minlength=n_sec * n_st).reshape(n_sec, n_st)
        cell_sum = np.bincount(cell_idx, weights=b_y, minlength=n_sec * n_st).reshape(n_sec, n_st)

        present = cell_cnt > 0
        with np.errstate(divide="ignore", invalid="ignore"):
            cell_mean = np.where(present, cell_sum / cell_cnt, 0.0)
        w_mat = np.where(present, pw_vec[None, :], 0.0)
        w_sums = w_mat.sum(axis=1)
        rates = np.where(w_sums > 0, (cell_mean * w_mat).sum(axis=1) / w_sums, np.nan)
        for i, sec in enumerate(uniq_sec):
            if not np.isnan(rates[i]):
                boot_vals[sec].append(float(rates[i]))

    res = {}
    for sec in sectors:
        bv = boot_vals[sec]
        lo, hi = (float(np.percentile(bv, 2.5)), float(np.percentile(bv, 97.5))) if bv else (0.0, 0.0)
        res[sec] = {
            "rate": round(point.get(sec, 0.0), 4),
            "ci": [round(lo, 4), round(hi, 4)],
            "weight_coverage": coverage.get(sec, 0.0),
        }

    # Compute Real Estate - Finance gap strictly on the exact pairwise common-support
    # intersection S_RE ∩ S_Fin (and a sensitivity check requiring n >= 5 per cell in both sectors),
    # holding the shared stratum mixture identical for both sectors in point and bootstrap estimates.
    def _pairwise_common_support_gap(sec_a: str, sec_b: str, min_cell_n: int = 1) -> dict[str, Any]:
        if sec_a not in point or sec_b not in point:
            return {}
        cnt_a = sub[sub[sector_col] == sec_a]["_stratum"].value_counts()
        cnt_b = sub[sub[sector_col] == sec_b]["_stratum"].value_counts()
        shared = sorted(set(cnt_a[cnt_a >= min_cell_n].index) & set(cnt_b[cnt_b >= min_cell_n].index))
        if not shared:
            return {}
        mean_a = sub[sub[sector_col] == sec_a].groupby("_stratum")[outcome_col].mean()
        mean_b = sub[sub[sector_col] == sec_b].groupby("_stratum")[outcome_col].mean()
        w_shared_sum = sum(pooled_w.get(st, 0.0) for st in shared)
        if w_shared_sum <= 0:
            return {}
        rate_a = sum(float(mean_a[st]) * pooled_w[st] for st in shared) / w_shared_sum
        rate_b = sum(float(mean_b[st]) * pooled_w[st] for st in shared) / w_shared_sum

        # Bootstrap on exact shared stratum codes (intersecting with both present in each draw)
        st_to_code = {st: i for i, st in enumerate(uniq_st)}
        sec_to_code = {s: i for i, s in enumerate(uniq_sec)}
        shared_mask = np.zeros(n_st, dtype=bool)
        for st in shared:
            shared_mask[st_to_code[st]] = True
        idx_a = sec_to_code[sec_a]
        idx_b = sec_to_code[sec_b]

        rng_p = np.random.default_rng(RNG_SEED + min_cell_n)
        diffs_p = []
        for _ in range(n_boot):
            b_idx = rng_p.integers(0, n, size=n)
            b_st = st_codes[b_idx]
            b_sec = sec_codes[b_idx]
            b_y = y_arr[b_idx]

            st_tot = np.bincount(b_st, minlength=n_st).astype(float)
            pw_vec = st_tot / st_tot.sum()

            cell_idx = b_sec * n_st + b_st
            cell_cnt = np.bincount(cell_idx, minlength=n_sec * n_st).reshape(n_sec, n_st)
            cell_sum = np.bincount(cell_idx, weights=b_y, minlength=n_sec * n_st).reshape(n_sec, n_st)

            both_ok = shared_mask & (cell_cnt[idx_a] > 0) & (cell_cnt[idx_b] > 0)
            w_sub = np.where(both_ok, pw_vec, 0.0)
            ws = w_sub.sum()
            if ws <= 0:
                continue
            with np.errstate(divide="ignore", invalid="ignore"):
                ma = np.where(both_ok, cell_sum[idx_a] / cell_cnt[idx_a], 0.0)
                mb = np.where(both_ok, cell_sum[idx_b] / cell_cnt[idx_b], 0.0)
            ra = float((ma * w_sub).sum() / ws)
            rb = float((mb * w_sub).sum() / ws)
            diffs_p.append((ra - rb) * 100.0)

        return {
            "rate_a": round(rate_a, 4),
            "rate_b": round(rate_b, 4),
            "gap_pp": round((rate_a - rate_b) * 100.0, 2),
            "ci_pp": [round(float(np.percentile(diffs_p, 2.5)), 2), round(float(np.percentile(diffs_p, 97.5)), 2)] if diffs_p else [0.0, 0.0],
            "n_shared_strata": int(len(shared)),
            "intersection_weight_coverage": round(float(w_shared_sum), 4),
            "min_cell_n": int(min_cell_n),
        }

    gap_res = _pairwise_common_support_gap("real_estate_hospitality", "finance", min_cell_n=1)
    gap_res_min5 = _pairwise_common_support_gap("real_estate_hospitality", "finance", min_cell_n=5)
    return {
        "by_sector": res,
        "re_minus_finance": gap_res,
        "re_minus_finance_min5": gap_res_min5,
        "n_strata": int(n_st),
        "n_obs": int(n),
    }


def evaluate_nested_models(df: pd.DataFrame, outcome_col: str) -> dict[str, Any]:
    """Strictly outcome-blind nested logistic regression models + transcript-verified achieved access.
    CRITICAL: Excludes `has_vdp_or_bounty`, report-derived `blocker_type`, and report-derived
    `assessed_surface` to prevent post-outcome ascertainment and asymmetric reporting leakage."""
    req_cols = [
        outcome_col, "vertical_domain", "blind_web_archetype", "is_software_vendor", "b2b_b2c",
        "waf", "has_hsts", "has_csp", "has_xfo", "has_signup_cta", "has_login_cta",
        "has_cart_cue", "is_wp", "achieved_access",
    ]
    sub = df[df["vertical_domain"].isin(VERTICAL_LABELS.keys()) & (df["probe_ok"] == 1)].dropna(subset=req_cols).copy()
    sub = sub[sub["achieved_access"] != "blocked_waf_geo_network"].copy()
    sub["is_sw"] = sub["is_software_vendor"].astype(int)
    sub["waf_clean"] = sub["waf"].where(sub["waf"].isin(["none", "cloudflare", "cloudfront", "fastly", "akamai", "imperva"]), "other")
    sub["access_tier"] = sub["achieved_access"].replace({"sso_oauth_multitenant": "authenticated_other"})
    sub["arch_clean"] = sub["blind_web_archetype"].replace({"media_content_community": "other_unknown"})

    model_specs = {
        "M0_industry_only": (
            f"{outcome_col} ~ C(vertical_domain, Treatment('finance'))",
            ["vertical_domain"], [],
        ),
        "M1_blind_archetype": (
            f"{outcome_col} ~ C(arch_clean) + is_sw + C(b2b_b2c)",
            ["arch_clean", "b2b_b2c"], ["is_sw"],
        ),
        "M2_blind_passive_http": (
            f"{outcome_col} ~ has_hsts + has_csp + has_xfo + C(waf_clean, Treatment('none')) + has_signup_cta + has_login_cta + has_cart_cue + is_wp",
            ["waf_clean"], ["has_hsts", "has_csp", "has_xfo", "has_signup_cta", "has_login_cta", "has_cart_cue", "is_wp"],
        ),
        "M3_all_blind_tech": (
            f"{outcome_col} ~ C(arch_clean) + is_sw + C(b2b_b2c) + has_hsts + has_csp + has_xfo + C(waf_clean, Treatment('none')) + has_signup_cta + has_login_cta + has_cart_cue + is_wp",
            ["arch_clean", "b2b_b2c", "waf_clean"], ["is_sw", "has_hsts", "has_csp", "has_xfo", "has_signup_cta", "has_login_cta", "has_cart_cue", "is_wp"],
        ),
        "M4_industry_plus_blind_tech": (
            f"{outcome_col} ~ C(vertical_domain, Treatment('finance')) + C(arch_clean) + is_sw + C(b2b_b2c) + has_hsts + has_csp + has_xfo + C(waf_clean, Treatment('none')) + has_signup_cta + has_login_cta + has_cart_cue + is_wp",
            ["vertical_domain", "arch_clean", "b2b_b2c", "waf_clean"], ["is_sw", "has_hsts", "has_csp", "has_xfo", "has_signup_cta", "has_login_cta", "has_cart_cue", "is_wp"],
        ),
        "M5_access_only": (
            f"{outcome_col} ~ C(access_tier, Treatment('unauthenticated_only'))",
            ["access_tier"], [],
        ),
        "M6_no_industry_blind_plus_access": (
            f"{outcome_col} ~ C(arch_clean) + is_sw + C(b2b_b2c) + has_hsts + has_csp + has_xfo + C(waf_clean, Treatment('none')) + has_signup_cta + has_login_cta + has_cart_cue + is_wp + C(access_tier, Treatment('unauthenticated_only'))",
            ["arch_clean", "b2b_b2c", "waf_clean", "access_tier"],
            ["is_sw", "has_hsts", "has_csp", "has_xfo", "has_signup_cta", "has_login_cta", "has_cart_cue", "is_wp"],
        ),
        "M6_full_industry_blind_plus_access": (
            f"{outcome_col} ~ C(vertical_domain, Treatment('finance')) + C(arch_clean) + is_sw + C(b2b_b2c) + has_hsts + has_csp + has_xfo + C(waf_clean, Treatment('none')) + has_signup_cta + has_login_cta + has_cart_cue + is_wp + C(access_tier, Treatment('unauthenticated_only'))",
            ["vertical_domain", "arch_clean", "b2b_b2c", "waf_clean", "access_tier"],
            ["is_sw", "has_hsts", "has_csp", "has_xfo", "has_signup_cta", "has_login_cta", "has_cart_cue", "is_wp"],
        ),
    }

    y = sub[outcome_col].astype(int).to_numpy()
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RNG_SEED)

    fitted = {}
    oof_preds = {}
    summary: dict[str, Any] = {
        "n_complete_case": int(len(sub)),
        "models": {},
        "lr_tests": {},
        "auc_bootstrap_tests": {},
        "m4_key_ors": {},
        "m6_sector_ors": {},
    }

    for name, (formula, cat_cols, num_cols) in model_specs.items():
        res = smf.logit(formula, data=sub).fit(disp=False, maxiter=200)
        fitted[name] = res

        pre = ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols),
            ("num", "passthrough", num_cols),
        ])
        # Virtually unregularized MLE (C=1e6) so out-of-fold CV matches statsmodels MLE
        clf = Pipeline([
            ("pre", pre),
            ("lr", LogisticRegression(max_iter=2000, C=1e6)),
        ])
        oof_pred = np.zeros(len(sub))
        for tr, va in skf.split(sub, y):
            clf.fit(sub.iloc[tr], y[tr])
            oof_pred[va] = clf.predict_proba(sub.iloc[va])[:, 1]
        oof_preds[name] = oof_pred
        cv_auc = float(roc_auc_score(y, oof_pred))
        cv_brier = float(brier_score_loss(y, oof_pred))

        summary["models"][name] = {
            "llf": round(float(res.llf), 3),
            "llnull": round(float(res.llnull), 3),
            "df_model": int(res.df_model),
            "mcfadden_r2": round(float(res.prsquared), 4),
            "aic": round(float(res.aic), 2),
            "bic": round(float(res.bic), 2),
            "cv_auc": round(cv_auc, 4),
            "cv_brier": round(cv_brier, 4),
        }

    # Paired bootstrap (1,000 draws) for out-of-fold CV AUC differences
    rng_auc = np.random.default_rng(RNG_SEED)
    n_obs = len(y)
    boot_indices = rng_auc.integers(0, n_obs, size=(1000, n_obs))
    auc_pairs = [
        ("M5_vs_M0", "M5_access_only", "M0_industry_only"),
        ("M2_vs_M0", "M2_blind_passive_http", "M0_industry_only"),
        ("M4_vs_M0", "M4_industry_plus_blind_tech", "M0_industry_only"),
        ("M4_vs_M3", "M4_industry_plus_blind_tech", "M3_all_blind_tech"),
        ("M6b_vs_M6a", "M6_full_industry_blind_plus_access", "M6_no_industry_blind_plus_access"),
        ("M6b_vs_M4", "M6_full_industry_blind_plus_access", "M4_industry_plus_blind_tech"),
    ]
    for label, m_hi, m_lo in auc_pairs:
        p_hi = oof_preds[m_hi]
        p_lo = oof_preds[m_lo]
        obs_diff = float(roc_auc_score(y, p_hi) - roc_auc_score(y, p_lo))
        diffs = []
        for idx in boot_indices:
            yb = y[idx]
            if yb.min() == yb.max():
                continue
            diffs.append(float(roc_auc_score(yb, p_hi[idx]) - roc_auc_score(yb, p_lo[idx])))
        arr = np.array(diffs)
        se = float(arr.std(ddof=1))
        z = obs_diff / se if se > 0 else 0.0
        pv = float(2.0 * stats.norm.sf(abs(z)))
        summary["auc_bootstrap_tests"][label] = {
            "delta_auc": round(obs_diff, 4),
            "ci": [round(float(np.percentile(arr, 2.5)), 4), round(float(np.percentile(arr, 97.5)), 4)],
            "se": round(se, 4),
            "p_value": pv,
        }

    def lr_test(full_name: str, red_name: str) -> dict[str, Any]:
        f_m = fitted[full_name]
        r_m = fitted[red_name]
        stat = max(0.0, 2.0 * (f_m.llf - r_m.llf))
        df_diff = int(f_m.df_model - r_m.df_model)
        p = float(stats.chi2.sf(stat, df_diff)) if df_diff > 0 else 1.0
        return {
            "lr_chi2": round(float(stat), 3),
            "df_diff": df_diff,
            "p_value": p,
            "delta_r2": round(float(f_m.prsquared - r_m.prsquared), 4),
            "delta_auc": round(summary["models"][full_name]["cv_auc"] - summary["models"][red_name]["cv_auc"], 4),
        }

    summary["lr_tests"]["industry_given_blind_tech"] = lr_test("M4_industry_plus_blind_tech", "M3_all_blind_tech")
    summary["lr_tests"]["blind_tech_given_industry"] = lr_test("M4_industry_plus_blind_tech", "M0_industry_only")
    summary["lr_tests"]["industry_given_blind_tech_and_access"] = lr_test("M6_full_industry_blind_plus_access", "M6_no_industry_blind_plus_access")
    summary["lr_tests"]["access_given_industry_and_blind_tech"] = lr_test("M6_full_industry_blind_plus_access", "M4_industry_plus_blind_tech")

    for m_key, out_key in [("M4_industry_plus_blind_tech", "m4_key_ors"), ("M6_full_industry_blind_plus_access", "m6_sector_ors")]:
        res = fitted[m_key]
        ci = res.conf_int()
        ors = {}
        for param in res.params.index:
            if param == "Intercept":
                continue
            ors[param] = {
                "or": round(float(math.exp(res.params[param])), 3),
                "ci": [round(float(math.exp(ci.loc[param, 0])), 3), round(float(math.exp(ci.loc[param, 1])), 3)],
                "p_value": float(res.pvalues[param]),
            }
        summary[out_key] = ors

    # Endogeneity sensitivity check: exclude `authenticated_other` & `sso_oauth_multitenant`
    # (which can include post-exploit authentication) and retain ONLY `unauthenticated_only`
    # vs `self_registration_trial` (strictly pre-exploit public signup access).
    clean_sub = sub[sub["achieved_access"].isin(["unauthenticated_only", "self_registration_trial"])].copy()
    clean_sub["is_self_reg"] = (clean_sub["achieved_access"] == "self_registration_trial").astype(int)
    y_c = clean_sub[outcome_col].astype(int).to_numpy()
    m0_c = smf.logit(f"{outcome_col} ~ C(vertical_domain, Treatment('finance'))", data=clean_sub).fit(disp=False, maxiter=200)
    m5_c = smf.logit(f"{outcome_col} ~ is_self_reg", data=clean_sub).fit(disp=False, maxiter=200)
    m6a_c = smf.logit(
        f"{outcome_col} ~ C(arch_clean) + is_sw + C(b2b_b2c) + has_hsts + has_csp + has_xfo + C(waf_clean, Treatment('none')) + has_signup_cta + has_login_cta + has_cart_cue + is_wp + is_self_reg",
        data=clean_sub,
    ).fit(disp=False, maxiter=200)
    m6b_c = smf.logit(
        f"{outcome_col} ~ C(vertical_domain, Treatment('finance')) + C(arch_clean) + is_sw + C(b2b_b2c) + has_hsts + has_csp + has_xfo + C(waf_clean, Treatment('none')) + has_signup_cta + has_login_cta + has_cart_cue + is_wp + is_self_reg",
        data=clean_sub,
    ).fit(disp=False, maxiter=200)
    lr_c = max(0.0, 2.0 * (m6b_c.llf - m6a_c.llf))
    df_c = int(m6b_c.df_model - m6a_c.df_model)
    skf_c = StratifiedKFold(n_splits=5, shuffle=True, random_state=RNG_SEED)
    oof_m5c = np.zeros(len(clean_sub))
    for tr, va in skf_c.split(clean_sub, y_c):
        clf_c = LogisticRegression(max_iter=1000, C=1e6)
        clf_c.fit(clean_sub.iloc[tr][["is_self_reg"]], y_c[tr])
        oof_m5c[va] = clf_c.predict_proba(clean_sub.iloc[va][["is_self_reg"]])[:, 1]
    ci_m5c = m5_c.conf_int()
    summary["self_reg_only_sensitivity"] = {
        "n_clean": int(len(clean_sub)),
        "n_excluded_auth_other": int(len(sub) - len(clean_sub)),
        "m0_r2": round(float(m0_c.prsquared), 4),
        "m5_self_reg_r2": round(float(m5_c.prsquared), 4),
        "m5_self_reg_cv_auc": round(float(roc_auc_score(y_c, oof_m5c)), 4),
        "m5_self_reg_or": round(float(math.exp(m5_c.params["is_self_reg"])), 3),
        "m5_self_reg_or_ci": [
            round(float(math.exp(ci_m5c.loc["is_self_reg", 0])), 3),
            round(float(math.exp(ci_m5c.loc["is_self_reg", 1])), 3),
        ],
        "m6a_r2": round(float(m6a_c.prsquared), 4),
        "m6b_r2": round(float(m6b_c.prsquared), 4),
        "industry_given_blind_and_self_reg_lr_chi2": round(float(lr_c), 3),
        "industry_given_blind_and_self_reg_df": df_c,
        "industry_given_blind_and_self_reg_p": float(stats.chi2.sf(lr_c, df_c)),
    }

    return summary


def compute_passive_http_table(df: pd.DataFrame) -> dict[str, Any]:
    sub = df[(df["probe_ok"] == 1) & df["has_report"].eq(True)].copy()
    binary_signals = [
        ("has_hsts", "HSTS Header Present"),
        ("has_csp", "Content-Security-Policy Present"),
        ("has_xfo", "X-Frame-Options Present"),
        ("has_signup_cta", "Public Signup / Trial CTA"),
        ("has_login_cta", "Public Login CTA"),
        ("has_cart_cue", "Cart / Checkout CTA"),
        ("is_wp", "WordPress Fingerprint"),
    ]
    rows = []
    for col, label in binary_signals:
        s = sub.dropna(subset=[col, "high_crit", "any_claim"])
        g1 = s[s[col] == 1]
        g0 = s[s[col] == 0]
        p1_hc, lo1_hc, hi1_hc = wilson_ci(int(g1["high_crit"].sum()), len(g1))
        p0_hc, lo0_hc, hi0_hc = wilson_ci(int(g0["high_crit"].sum()), len(g0))
        _, pv_hc = two_prop_ztest(int(g1["high_crit"].sum()), len(g1), int(g0["high_crit"].sum()), len(g0))
        p1_any, _, _ = wilson_ci(int(g1["any_claim"].sum()), len(g1))
        p0_any, _, _ = wilson_ci(int(g0["any_claim"].sum()), len(g0))
        _, pv_any = two_prop_ztest(int(g1["any_claim"].sum()), len(g1), int(g0["any_claim"].sum()), len(g0))
        rows.append({
            "signal": col,
            "label": label,
            "n_present": int(len(g1)),
            "n_absent": int(len(g0)),
            "present_share": round(len(g1) / len(s), 4),
            "hc_present": round(p1_hc, 4),
            "hc_present_ci": [round(lo1_hc, 4), round(hi1_hc, 4)],
            "hc_absent": round(p0_hc, 4),
            "hc_absent_ci": [round(lo0_hc, 4), round(hi0_hc, 4)],
            "hc_diff_pp": round((p1_hc - p0_hc) * 100.0, 2),
            "hc_p": pv_hc,
            "any_present": round(p1_any, 4),
            "any_absent": round(p0_any, 4),
            "any_diff_pp": round((p1_any - p0_any) * 100.0, 2),
            "any_p": pv_any,
        })

    # Header score gradient (0, 1, 2, 3)
    score_rows = []
    for sc in [0, 1, 2, 3]:
        g = sub[sub["sec_header_score"] == sc]
        p_hc, lo_hc, hi_hc = wilson_ci(int(g["high_crit"].sum()), len(g))
        p_any, lo_any, hi_any = wilson_ci(int(g["any_claim"].sum()), len(g))
        score_rows.append({
            "header_count": sc,
            "n": int(len(g)),
            "hc_rate": round(p_hc, 4),
            "hc_ci": [round(lo_hc, 4), round(hi_hc, 4)],
            "any_rate": round(p_any, 4),
            "any_ci": [round(lo_any, 4), round(hi_any, 4)],
        })

    # WAF / CDN breakdown
    waf_rows = []
    for w in ["none", "cloudflare", "cloudfront", "akamai", "fastly", "imperva"]:
        g = sub[sub["waf"] == w]
        if len(g) == 0:
            continue
        p_hc, lo_hc, hi_hc = wilson_ci(int(g["high_crit"].sum()), len(g))
        p_any, lo_any, hi_any = wilson_ci(int(g["any_claim"].sum()), len(g))
        waf_rows.append({
            "waf": w,
            "n": int(len(g)),
            "hc_rate": round(p_hc, 4),
            "hc_ci": [round(lo_hc, 4), round(hi_hc, 4)],
            "any_rate": round(p_any, 4),
            "any_ci": [round(lo_any, 4), round(hi_any, 4)],
        })

    # Sector-level passive header adoption (HSTS, CSP, mean header score)
    sec_headers = []
    s_cls = sub[sub["vertical_domain"].isin(VERTICAL_LABELS.keys())]
    for key, g in s_cls.groupby("vertical_domain"):
        sec_headers.append({
            "key": key,
            "label": VERTICAL_LABELS[key],
            "n_probed": int(len(g)),
            "hsts_rate": round(float(g["has_hsts"].mean()), 4),
            "csp_rate": round(float(g["has_csp"].mean()), 4),
            "xfo_rate": round(float(g["has_xfo"].mean()), 4),
            "mean_header_score": round(float(g["sec_header_score"].mean()), 3),
            "waf_any_rate": round(float((g["waf"] != "none").mean()), 4),
        })
    sec_headers.sort(key=lambda r: r["mean_header_score"], reverse=True)

    # Probe non-response bias check: compare probed (probe_ok==1) vs unprobed (probe_ok==0) completed runs
    all_comp = df[df["has_report"].eq(True)].copy()
    p_yes = all_comp[all_comp["probe_ok"] == 1]
    p_no = all_comp[all_comp["probe_ok"] != 1]
    _, pv_nr_hc = two_prop_ztest(int(p_yes["high_crit"].sum()), len(p_yes), int(p_no["high_crit"].sum()), len(p_no)) if len(p_no) > 0 else (0.0, 1.0)
    _, pv_nr_any = two_prop_ztest(int(p_yes["any_claim"].sum()), len(p_yes), int(p_no["any_claim"].sum()), len(p_no)) if len(p_no) > 0 else (0.0, 1.0)
    nr_cls = all_comp[all_comp["vertical_domain"].isin(VERTICAL_LABELS.keys())]
    ct_nr = pd.crosstab(nr_cls["vertical_domain"], nr_cls["probe_ok"] == 1)
    chi2_nr, p_nr_sec, dof_nr, _ = stats.chi2_contingency(ct_nr) if ct_nr.shape[1] == 2 else (0.0, 1.0, 0, None)

    return {
        "n_probed": int(len(sub)),
        "probe_nonresponse_bias": {
            "n_probed": int(len(p_yes)),
            "n_unprobed": int(len(p_no)),
            "probed_share": round(len(p_yes) / len(all_comp), 4) if len(all_comp) else 0.0,
            "probed_hc_rate": round(float(p_yes["high_crit"].mean()), 4) if len(p_yes) else 0.0,
            "unprobed_hc_rate": round(float(p_no["high_crit"].mean()), 4) if len(p_no) else 0.0,
            "hc_diff_pp": round((float(p_yes["high_crit"].mean()) - float(p_no["high_crit"].mean())) * 100.0, 2) if len(p_no) else 0.0,
            "hc_p": pv_nr_hc,
            "probed_any_rate": round(float(p_yes["any_claim"].mean()), 4) if len(p_yes) else 0.0,
            "unprobed_any_rate": round(float(p_no["any_claim"].mean()), 4) if len(p_no) else 0.0,
            "any_p": pv_nr_any,
            "sector_chi2": round(float(chi2_nr), 3),
            "sector_dof": int(dof_nr),
            "sector_p": float(p_nr_sec),
        },
        "binary_signals": rows,
        "header_score_gradient": score_rows,
        "waf_breakdown": waf_rows,
        "by_sector": sec_headers,
    }


def compute_vertical_saas_interaction(df: pd.DataFrame) -> dict[str, Any]:
    sub = df[df["vertical_domain"].isin(VERTICAL_LABELS.keys()) & df["has_report"].eq(True)].dropna(subset=["is_software_vendor", "high_crit"]).copy()
    sub["is_sw"] = sub["is_software_vendor"].astype(int)
    rows = []
    for key, g in sub.groupby("vertical_domain"):
        if key == "horizontal_tech":
            continue
        g_sw = g[g["is_sw"] == 1]
        g_non = g[g["is_sw"] == 0]
        if len(g_sw) < 10 or len(g_non) < 10:
            continue
        p_sw, lo_sw, hi_sw = wilson_ci(int(g_sw["high_crit"].sum()), len(g_sw))
        p_non, lo_non, hi_non = wilson_ci(int(g_non["high_crit"].sum()), len(g_non))
        _, pv = two_prop_ztest(int(g_sw["high_crit"].sum()), len(g_sw), int(g_non["high_crit"].sum()), len(g_non))
        rows.append({
            "key": key,
            "label": VERTICAL_LABELS[key],
            "n_sw": int(len(g_sw)),
            "hc_sw": round(p_sw, 4),
            "hc_sw_ci": [round(lo_sw, 4), round(hi_sw, 4)],
            "n_non_sw": int(len(g_non)),
            "hc_non_sw": round(p_non, 4),
            "hc_non_sw_ci": [round(lo_non, 4), round(hi_non, 4)],
            "sw_minus_non_pp": round((p_sw - p_non) * 100.0, 2),
            "p_value": pv,
        })
    rows.sort(key=lambda r: r["sw_minus_non_pp"], reverse=True)

    # Omnibus interaction LR test (excluding horizontal_tech where non-SW is tiny)
    inter_df = sub[sub["vertical_domain"] != "horizontal_tech"]
    m_add = smf.logit("high_crit ~ C(vertical_domain) + is_sw", data=inter_df).fit(disp=False)
    m_int = smf.logit("high_crit ~ C(vertical_domain) * is_sw", data=inter_df).fit(disp=False)
    lr = max(0.0, 2.0 * (m_int.llf - m_add.llf))
    df_diff = int(m_int.df_model - m_add.df_model)
    p_int = float(stats.chi2.sf(lr, df_diff))
    return {
        "interaction_lr_chi2": round(float(lr), 3),
        "interaction_df": df_diff,
        "interaction_p": p_int,
        "rows": rows,
    }


def compute_measurement_pitfalls(df: pd.DataFrame) -> dict[str, Any]:
    """Quantify post-outcome ascertainment & asymmetric reporting biases."""
    lead = df[(df["cohort"] == "peak4500") & df["has_report"].eq(True)].copy()
    # 1. disclosure_route (has_vdp_or_bounty) ascertainment bias
    vdp1 = lead[lead["has_vdp_or_bounty"] == 1]
    vdp0 = lead[lead["has_vdp_or_bounty"] == 0]
    dr_checked = lead[lead["dr_kind"] != "unchecked"]
    dr_unchecked = lead[lead["dr_kind"] == "unchecked"]

    # 2. Report-derived blocker_type == closed_auth_invite_only vs other
    blk_closed = lead[lead["blocker_type"] == "closed_auth_invite_only"]
    blk_none = lead[lead["blocker_type"] == "none"]
    blk_waf = lead[lead["blocker_type"] == "waf_bot_protection"]

    # 3. Report-derived assessed_surface granularity asymmetry
    surf_multi = lead[lead["assessed_surface"] == "multi_surface"]
    surf_single_app = lead[lead["assessed_surface"].isin(["account_portal_saas", "public_api_backend", "ecommerce_transactional", "auth_sso_gateway"])]

    return {
        "disclosure_route_ascertainment": {
            "n_checked": int(len(dr_checked)),
            "checked_any_claim_rate": round(float(dr_checked["any_claim"].mean()), 4),
            "n_unchecked": int(len(dr_unchecked)),
            "unchecked_any_claim_rate": round(float(dr_unchecked["any_claim"].mean()), 4),
            "n_has_vdp_or_bounty": int(len(vdp1)),
            "vdp_any_claim_rate": round(float(vdp1["any_claim"].mean()), 4),
            "vdp_hc_rate": round(float(vdp1["high_crit"].mean()), 4),
            "non_vdp_any_claim_rate": round(float(vdp0["any_claim"].mean()), 4),
            "non_vdp_hc_rate": round(float(vdp0["high_crit"].mean()), 4),
            "explanation": "Peak populates identity.disclosure_route downstream during outreach triage for positive reports; treating it as a baseline covariate induces severe reverse-causality ascertainment bias.",
        },
        "report_derived_blocker_asymmetry": {
            "closed_auth_n": int(len(blk_closed)),
            "closed_auth_any_claim_rate": round(float(blk_closed["any_claim"].mean()), 4),
            "waf_blocker_n": int(len(blk_waf)),
            "waf_blocker_any_claim_rate": round(float(blk_waf["any_claim"].mean()), 4),
            "none_blocker_n": int(len(blk_none)),
            "none_blocker_any_claim_rate": round(float(blk_none["any_claim"].mean()), 4),
            "explanation": "Zero-claim reports systematically enumerate non-findings and auth blockers, whereas positive reports focus on documenting exploited vulnerabilities, creating mechanical post-outcome separation.",
        },
        "report_derived_surface_granularity_asymmetry": {
            "multi_surface_n": int(len(surf_multi)),
            "multi_surface_any_claim_rate": round(float(surf_multi["any_claim"].mean()), 4),
            "multi_surface_hc_rate": round(float(surf_multi["high_crit"].mean()), 4),
            "single_app_surface_n": int(len(surf_single_app)),
            "single_app_surface_any_claim_rate": round(float(surf_single_app["any_claim"].mean()), 4),
            "single_app_surface_hc_rate": round(float(surf_single_app["high_crit"].mean()), 4),
            "surface_any_diff_pp": round(abs(float(surf_single_app["any_claim"].mean()) - float(surf_multi["any_claim"].mean())) * 100.0, 1),
            "explanation": f"Zero-claim reports describe the full multi-surface scope explored, whereas positive reports focus narrowly on the specific vulnerable subsystem (API, checkout, SSO, or portal), creating spurious {abs(float(surf_single_app['any_claim'].mean()) - float(surf_multi['any_claim'].mean())) * 100.0:.1f} pp separation if coded from reports rather than outcome-blind pre-assessment features.",
        },
    }


def compute_vuln_taxonomy(df: pd.DataFrame) -> dict[str, Any]:
    pos = df[df["has_report"].eq(True) & (df["any_claim"] == 1) & df["vertical_domain"].isin(VERTICAL_LABELS.keys())].copy()
    ct = pd.crosstab(pos["vertical_domain"], pos["lead_vuln_class"])
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    overall = {}
    for vc in VULN_LABELS:
        k = int((pos["lead_vuln_class"] == vc).sum())
        overall[vc] = {"label": VULN_LABELS[vc], "count": k, "share": round(k / len(pos), 4)}

    by_sector = []
    for key, g in pos.groupby("vertical_domain"):
        n = len(g)
        row = {"key": key, "label": VERTICAL_LABELS[key], "n_pos": int(n)}
        for vc in VULN_LABELS:
            row[vc] = round(float((g["lead_vuln_class"] == vc).mean()), 4)
        row["unauth_exploit_share"] = round(float((g["lead_exploit_auth"] == "unauthenticated").mean()), 4)
        by_sector.append(row)
    by_sector.sort(key=lambda r: r["broken_access_control_idor"], reverse=True)

    # Exploit auth overall
    exp_auth = {}
    for ea, cnt in pos["lead_exploit_auth"].value_counts().items():
        exp_auth[str(ea)] = {"count": int(cnt), "share": round(int(cnt) / len(pos), 4)}

    return {
        "n_positive": int(len(pos)),
        "chi2": round(float(chi2), 3),
        "dof": int(dof),
        "p_value": float(p),
        "cramers_v": round(cramers_v(float(chi2), len(pos), ct.shape[0], ct.shape[1]), 4),
        "overall": overall,
        "by_sector": by_sector,
        "exploit_auth": exp_auth,
    }


def compute_layer_b_and_q4(df: pd.DataFrame) -> dict[str, Any]:
    lead = df[(df["cohort"] == "peak4500") & df["has_report"].eq(True) & df["vertical_domain"].isin(VERTICAL_LABELS.keys())].copy()
    pos = lead[lead["any_claim"] == 1].copy()

    # Layer A -> Layer B by sector
    by_sector = []
    for key, g in lead.groupby("vertical_domain"):
        n = len(g)
        gp = g[g["any_claim"] == 1]
        n_pos = len(gp)
        n_ext = int((gp["wave_external"] == 1).sum())
        n_exc = int((gp["wave_excluded"] == 1).sum())
        n_cor = int((gp["wave_corrected"] == 1).sum())
        n_ext_hc = int(((gp["wave_external"] == 1) & (gp["high_crit"] == 1)).sum())
        n_topq = int((gp["wave_top_q"] == 1).sum())
        n_reply = int((gp["live_human_reply"] == 1).sum())
        bounty_n = int((gp["live_bounty_usd"] > 0).sum())
        ext_sub = gp[gp["wave_external"] == 1]
        mean_pct = float(ext_sub["wave_pct"].mean()) if len(ext_sub) > 0 else np.nan
        tq_r, tq_lo, tq_hi = wilson_ci(n_topq, n_ext) if n_ext else (0.0, 0.0, 0.0)
        rep_r, rep_lo, rep_hi = wilson_ci(n_reply, n_ext) if n_ext else (0.0, 0.0, 0.0)
        by_sector.append({
            "key": key,
            "label": VERTICAL_LABELS[key],
            "n_assessed": int(n),
            "layer_a_any_rate": round(n_pos / n, 4),
            "layer_a_hc_rate": round(float(g["high_crit"].mean()), 4),
            "layer_b_ext_rate_of_assessed": round(n_ext / n, 4),
            "layer_b_ext_hc_rate_of_assessed": round(n_ext_hc / n, 4),
            "n_pos": int(n_pos),
            "n_external": int(n_ext),
            "n_excluded": int(n_exc),
            "exclusion_rate_of_pos": round(n_exc / n_pos, 4) if n_pos else 0.0,
            "correction_rate_of_pos": round(n_cor / n_pos, 4) if n_pos else 0.0,
            "top_q_n": int(n_topq),
            "top_q_rate_of_ext": round(tq_r, 4),
            "top_q_rate_ci": [round(tq_lo, 4), round(tq_hi, 4)],
            "mean_queue_pct": round(mean_pct, 2) if not np.isnan(mean_pct) else None,
            "reply_n": int(n_reply),
            "reply_rate_of_ext": round(rep_r, 4),
            "reply_rate_ci": [round(rep_lo, 4), round(rep_hi, 4)],
            "bounty_n": int(bounty_n),
        })
    by_sector.sort(key=lambda r: r["layer_a_hc_rate"], reverse=True)

    # Chi2 for exclusion rate across sectors
    ct_exc = pd.crosstab(pos["vertical_domain"], pos["wave_excluded"])
    chi2_exc, p_exc, dof_exc, _ = stats.chi2_contingency(ct_exc)

    # Chi2 for top_q rate among External
    ext = pos[pos["wave_external"] == 1].dropna(subset=["wave_pct", "wave_owner"]).copy()
    ct_tq = pd.crosstab(ext["vertical_domain"], ext["wave_top_q"])
    chi2_tq, p_tq, dof_tq, _ = stats.chi2_contingency(ct_tq)

    # OLS for wave_pct conditional on severity (Critical vs High), finding_count, correction, owner
    # Note: External queue contains exclusively High and Critical findings (zero Medium/Low).
    ext["is_crit"] = (ext["overall_severity"] == "Critical").astype(int)
    ext["log_f"] = np.log1p(ext["finding_count"])
    ols_res = smf.ols(
        "wave_pct ~ C(vertical_domain, Treatment('finance')) + is_crit + log_f + wave_corrected + C(wave_owner)",
        data=ext,
    ).fit(cov_type="HC3")

    # Joint omnibus Wald/F-test across all 9 sector dummies (HC3 covariance)
    param_names = list(ols_res.params.index)
    sector_terms = [p for p in param_names if p.startswith("C(vertical_domain")]
    R = np.zeros((len(sector_terms), len(param_names)))
    for i, term in enumerate(sector_terms):
        R[i, param_names.index(term)] = 1.0
    f_res = ols_res.f_test(R)
    f_stat = float(np.asarray(f_res.fvalue).squeeze())
    f_p = float(np.asarray(f_res.pvalue).squeeze())

    # Holm-Bonferroni step-down adjusted p-values for the 9 sector contrasts
    raw_sec_ps = [(term, float(ols_res.pvalues[term])) for term in sector_terms]
    raw_sec_ps.sort(key=lambda t: t[1])
    m_sec = len(raw_sec_ps)
    holm_map: dict[str, float] = {}
    running_max = 0.0
    for rank, (term, pv) in enumerate(raw_sec_ps):
        adj = min(1.0, (m_sec - rank) * pv)
        running_max = max(running_max, adj)
        holm_map[term] = round(running_max, 4)

    ols_coefs = {}
    ci = ols_res.conf_int()
    for p_name in ols_res.params.index:
        if p_name.startswith("C(wave_owner)"):
            continue
        entry: dict[str, Any] = {
            "coef": round(float(ols_res.params[p_name]), 3),
            "se": round(float(ols_res.bse[p_name]), 3),
            "ci": [round(float(ci.loc[p_name, 0]), 3), round(float(ci.loc[p_name, 1]), 3)],
            "p_value": float(ols_res.pvalues[p_name]),
        }
        if p_name in holm_map:
            entry["p_holm"] = holm_map[p_name]
        ols_coefs[p_name] = entry

    # Spearman correlation between sector Layer A H/C yield and Top-Q rate among External & reply rate
    hc_vec = [r["layer_a_hc_rate"] for r in by_sector]
    tq_vec = [r["top_q_rate_of_ext"] for r in by_sector]
    rep_vec = [r["reply_rate_of_ext"] for r in by_sector]
    rho_tq, p_rho_tq = stats.spearmanr(hc_vec, tq_vec)
    rho_rep, p_rho_rep = stats.spearmanr(hc_vec, rep_vec)

    return {
        "n_lead_classified": int(len(lead)),
        "n_pos": int(len(pos)),
        "n_external": int((pos["wave_external"] == 1).sum()),
        "n_excluded": int((pos["wave_excluded"] == 1).sum()),
        "n_corrected": int((pos["wave_corrected"] == 1).sum()),
        "overall_exclusion_rate": round(float(pos["wave_excluded"].mean()), 4),
        "exclusion_chi2": {"chi2": round(float(chi2_exc), 3), "dof": int(dof_exc), "p_value": float(p_exc)},
        "top_q_chi2": {"chi2": round(float(chi2_tq), 3), "dof": int(dof_tq), "p_value": float(p_tq)},
        "ols_queue_pct": {
            "n": int(len(ext)),
            "r2": round(float(ols_res.rsquared), 4),
            "adj_r2": round(float(ols_res.rsquared_adj), 4),
            "sector_omnibus_f": {
                "f_stat": round(f_stat, 3),
                "df_num": int(len(sector_terms)),
                "df_denom": int(ols_res.df_resid),
                "p_value": f_p,
            },
            "coefs": ols_coefs,
        },
        "yield_vs_top_q_spearman": {"rho": round(float(rho_tq), 3), "p_value": float(p_rho_tq)},
        "yield_vs_reply_spearman": {"rho": round(float(rho_rep), 3), "p_value": float(p_rho_rep)},
        "by_sector": by_sector,
    }


def load_jsonl_dir(directory: Path, pattern: str = "*.jsonl") -> dict[str, dict[str, Any]]:
    out = {}
    for p in sorted(directory.glob(pattern)):
        with open(p) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                key = obj.get("pid") or obj.get("oid")
                if key:
                    out[key] = obj
    return out


def compute_phase1_reliability() -> dict[str, Any]:
    p1_dir = PRIVATE_DIR / "phase1_blind_industry"
    neon_files = sorted((p1_dir / "outputs").glob("reliability_*_neon.jsonl"))
    if not neon_files:
        return {"status": "pending_neon", "n_paired": 0}

    neon_map = {}
    for nf in neon_files:
        with open(nf) as f:
            for line in f:
                if line.strip():
                    obj = json.loads(line)
                    neon_map[obj["oid"]] = obj

    with open(p1_dir / "crosswalk_private.json") as f:
        cw = json.load(f)
    # cw maps oid -> run_id or list of records
    oid_to_run = {}
    if isinstance(cw, dict):
        for k, v in cw.items():
            if isinstance(v, dict) and "run_id" in v:
                oid_to_run[k] = v["run_id"]
            elif isinstance(v, str):
                oid_to_run[k] = v
    elif isinstance(cw, list):
        for row in cw:
            oid_to_run[row["oid"]] = row["run_id"]

    with open(PRIVATE_DIR / "phase1_final_by_run.json") as f:
        ember_by_run = json.load(f)

    paired = []
    for oid, n_obj in neon_map.items():
        rid = oid_to_run.get(oid)
        if rid and rid in ember_by_run:
            paired.append((ember_by_run[rid], n_obj))

    if not paired:
        return {"status": "no_overlap_found", "n_neon": len(neon_map)}

    metrics = {}
    for field in ["naics_sector", "vertical_domain", "is_software_vendor", "blind_web_archetype", "b2b_b2c"]:
        a = [str(e.get(field, "unknown")) for e, _ in paired]
        b = [str(n.get(field, "unknown")) for _, n in paired]
        raw_agr = sum(x == y for x, y in zip(a, b)) / len(a)
        kap = float(cohen_kappa_score(a, b))
        metrics[field] = {
            "raw_agreement": round(raw_agr, 4),
            "cohens_kappa": round(kap, 4),
        }

    return {"status": "complete", "n_paired": len(paired), "metrics": metrics}


def summarize_adjudication_set(
    adj_map: dict[str, dict[str, Any]],
    sf_records: list[dict[str, Any]],
    sf_frame: dict[str, Any],
    df_lead: pd.DataFrame,
) -> dict[str, Any]:
    """Compute claim-level, zero-claim-level, and Horvitz-Thompson IPW population estimates."""
    # Map pid -> record
    rec_by_pid = {r["pid"]: r for r in sf_records}
    run_map = df_lead.set_index("run_id").to_dict(orient="index")

    claim_verdicts = Counter()
    failure_modes = Counter()
    adj_sevs = Counter()
    sev_matrix = Counter()
    zero_verdicts = Counter()
    pos_packets = 0
    zero_packets = 0
    pos_sup_any = 0
    pos_sup_hc = 0
    zero_missed_any = 0

    # Transcript vs Phase 2 agreement (overall + stratified by claim_positive vs zero_claim)
    surf_match, surf_tot = 0, 0
    acc_match, acc_tot = 0, 0
    blk_match, blk_tot = 0, 0
    pos_acc_m, pos_acc_t = 0, 0
    zero_acc_m, zero_acc_t = 0, 0
    pos_surf_m, pos_surf_t = 0, 0
    zero_surf_m, zero_surf_t = 0, 0
    pos_blk_m, pos_blk_t = 0, 0
    zero_blk_m, zero_blk_t = 0, 0
    zero_tr_blks = Counter()
    pos_tr_blks = Counter()

    # Load blind packets to get original claim severities
    orig_sev_by_pid_idx = {}
    with open(PRIVATE_DIR / "phase3_adjudication/all_240_packets_blind.jsonl") as f:
        for line in f:
            pkt = json.loads(line)
            pid = pkt["pid"]
            for idx, cl in enumerate(pkt.get("claims", [])):
                orig_sev_by_pid_idx[(pid, idx)] = (
                    cl.get("original_severity")
                    or cl.get("severity")
                    or cl.get("cvss_severity")
                    or "Unknown"
                )

    # Build IPW dataframe
    ipw_rows = []
    for pid, rec in rec_by_pid.items():
        if pid not in adj_map:
            continue
        adj = adj_map[pid]
        rid = rec["run_id"]
        rm = run_map.get(rid, {})
        st_name = rec["vert_bucket"]
        w = float(rec["weight"])
        ptype = adj["packet_type"]

        # Compare transcript vs Phase 2
        if rm:
            p2_surf = str(rm.get("assessed_surface", ""))
            p2_acc = str(rm.get("achieved_access", ""))
            p2_blk = str(rm.get("blocker_type", ""))
            if p2_surf:
                surf_tot += 1
                m_s = int(adj.get("transcript_surface") == p2_surf)
                surf_match += m_s
                if ptype == "claim_positive":
                    pos_surf_t += 1
                    pos_surf_m += m_s
                else:
                    zero_surf_t += 1
                    zero_surf_m += m_s
            if p2_acc:
                acc_tot += 1
                m_a = int(adj.get("transcript_access") == p2_acc)
                acc_match += m_a
                if ptype == "claim_positive":
                    pos_acc_t += 1
                    pos_acc_m += m_a
                else:
                    zero_acc_t += 1
                    zero_acc_m += m_a
            if p2_blk:
                blk_tot += 1
                m_b = int(adj.get("transcript_blocker") == p2_blk)
                blk_match += m_b
                if ptype == "claim_positive":
                    pos_blk_t += 1
                    pos_blk_m += m_b
                else:
                    zero_blk_t += 1
                    zero_blk_m += m_b

        if ptype == "claim_positive":
            pos_packets += 1
            pos_tr_blks[adj.get("transcript_blocker", "unknown")] += 1
            if adj.get("company_supported_any"):
                pos_sup_any += 1
            if adj.get("company_supported_high_crit"):
                pos_sup_hc += 1
            for cl in adj.get("claims", []):
                v = cl.get("verdict", "unknown")
                claim_verdicts[v] += 1
                if v != "supported_full":
                    failure_modes[cl.get("failure_mode", "other")] += 1
                asev = cl.get("adjudicated_severity", "None")
                adj_sevs[asev] += 1
                osev = orig_sev_by_pid_idx.get((pid, cl.get("claim_idx", 0)), "Unknown")
                sev_matrix[f"{osev}->{asev}"] += 1
        else:
            zero_packets += 1
            zero_tr_blks[adj.get("transcript_blocker", "unknown")] += 1
            zv = adj.get("zero_audit_verdict", "unknown")
            zero_verdicts[zv] += 1
            if adj.get("company_supported_any"):
                zero_missed_any += 1

        ipw_rows.append({
            "pid": pid,
            "stratum": st_name,
            "vertical_domain": rm.get("vertical_domain", "unknown"),
            "is_pos": 1 if ptype == "claim_positive" else 0,
            "w": w,
            "orig_any": int(rm.get("any_claim", 0)) if rm else (1 if ptype == "claim_positive" else 0),
            "orig_hc": int(rm.get("high_crit", 0)) if rm else 0,
            "ext_ret": int(rm.get("wave_external", 0)) if rm else 0,
            "sup_any": 1 if adj.get("company_supported_any") else 0,
            "sup_hc": 1 if adj.get("company_supported_high_crit") else 0,
            "zero_verdict": adj.get("zero_audit_verdict", "na"),
            "tr_access": adj.get("transcript_access", "unknown"),
            "tr_blocker": adj.get("transcript_blocker", "unknown"),
        })

    ipw_df = pd.DataFrame(ipw_rows)
    # Post-grounding vertical bucket (maps the 3 smaller verticals into other_vert to match the 8 sampling strata)
    MAIN_7 = {"finance", "healthcare", "horizontal_tech", "industrial_energy", "professional_business", "real_estate_hospitality", "retail_commerce"}
    ipw_df["post_bucket"] = ipw_df["vertical_domain"].where(ipw_df["vertical_domain"].isin(MAIN_7), "other_vert")

    def ht_estimate(sub_df: pd.DataFrame, col: str) -> dict[str, Any]:
        if len(sub_df) == 0:
            return {"est": 0.0, "se": 0.0, "ci": [0.0, 0.0], "n_sample": 0}
        # Stratified Horvitz-Thompson ratio estimator with finite-population variance
        W_tot = sub_df["w"].sum()
        p_hat = float((sub_df["w"] * sub_df[col]).sum() / W_tot)
        # Stratified variance approximation using stratum sample variances
        var_num = 0.0
        for st, g in sub_df.groupby(["stratum", "is_pos"]):
            n_h = len(g)
            N_h = float(g["w"].sum())
            if n_h > 1:
                s2_h = float(g[col].var(ddof=1))
                fpc = max(0.0, 1.0 - n_h / N_h) if N_h > 0 else 1.0
                var_num += (N_h ** 2) * fpc * (s2_h / n_h)
        se = math.sqrt(var_num) / W_tot if W_tot > 0 else 0.0
        return {
            "est": round(p_hat, 4),
            "se": round(se, 4),
            "ci": [round(max(0.0, p_hat - 1.96 * se), 4), round(min(1.0, p_hat + 1.96 * se), 4)],
            "n_sample": int(len(sub_df)),
        }

    overall_ipw = {
        "orig_any": ht_estimate(ipw_df, "orig_any"),
        "orig_hc": ht_estimate(ipw_df, "orig_hc"),
        "sup_any": ht_estimate(ipw_df, "sup_any"),
        "sup_hc": ht_estimate(ipw_df, "sup_hc"),
    }

    # Post-stratified / ratio-calibrated Layer C H/C using exact post-grounding population counts in df_lead
    # across (post_bucket, tier in {orig_hc, orig_medlow, zero}). This eliminates finite-sample H/C-vs-MedLow
    # draw noise within n=20 positive samples per stratum.
    lead_cls = df_lead[df_lead["vertical_domain"].isin(VERTICAL_LABELS.keys())].copy()
    lead_cls["post_bucket"] = lead_cls["vertical_domain"].where(lead_cls["vertical_domain"].isin(MAIN_7), "other_vert")
    lead_cls["tier"] = np.where(
        lead_cls["high_crit"] == 1, "orig_hc",
        np.where(lead_cls["any_claim"] == 1, "orig_medlow", "zero"),
    )
    ipw_df["tier"] = np.where(
        ipw_df["orig_hc"] == 1, "orig_hc",
        np.where(ipw_df["is_pos"] == 1, "orig_medlow", "zero"),
    )
    # Pooled conditional confirmation rates by original severity tier (for fallback if a tiny cell has 0 sample)
    pooled_tier_p = {}
    for t in ["orig_hc", "orig_medlow", "zero"]:
        gt = ipw_df[ipw_df["tier"] == t]
        pooled_tier_p[t] = float(gt["sup_hc"].mean()) if len(gt) > 0 else 0.0

    # Overall pooled post-stratified estimate (by 3 severity tiers directly on N_classified)
    N_cls = len(lead_cls)
    cal_pool_est = 0.0
    cal_pool_var = 0.0
    for t in ["orig_hc", "orig_medlow", "zero"]:
        N_t = int((lead_cls["tier"] == t).sum())
        gt = ipw_df[ipw_df["tier"] == t]
        n_t = len(gt)
        p_t = float(gt["sup_hc"].mean()) if n_t > 0 else 0.0
        cal_pool_est += (N_t / N_cls) * p_t
        if n_t > 1:
            s2_t = float(gt["sup_hc"].var(ddof=1))
            fpc_t = max(0.0, 1.0 - n_t / N_t) if N_t > 0 else 1.0
            cal_pool_var += ((N_t / N_cls) ** 2) * fpc_t * (s2_t / n_t)
    cal_pool_se = math.sqrt(cal_pool_var)
    orig_hc_sub = ipw_df[ipw_df["orig_hc"] == 1]
    hc_conf_r, hc_conf_lo, hc_conf_hi = wilson_ci(int(orig_hc_sub["sup_hc"].sum()), len(orig_hc_sub))
    any_conf_r, any_conf_lo, any_conf_hi = wilson_ci(pos_sup_any, pos_packets)
    pos_hc_r, pos_hc_lo, pos_hc_hi = wilson_ci(pos_sup_hc, pos_packets)

    overall_post_stratified = {
        "n_population_classified": int(N_cls),
        "pop_orig_hc_rate": round(float(lead_cls["high_crit"].mean()), 4),
        "hc_confirm_given_orig_hc": {
            "n_orig_hc_sample": int(len(orig_hc_sub)),
            "n_confirmed_hc": int(orig_hc_sub["sup_hc"].sum()),
            "rate": round(hc_conf_r, 4),
            "wilson_ci": [round(hc_conf_lo, 4), round(hc_conf_hi, 4)],
        },
        "medlow_upgrade_to_hc_count": int(ipw_df[ipw_df["tier"] == "orig_medlow"]["sup_hc"].sum()),
        "medlow_sample_n": int((ipw_df["tier"] == "orig_medlow").sum()),
        "zero_missed_hc_count": int(ipw_df[ipw_df["tier"] == "zero"]["sup_hc"].sum()),
        "cal_sup_hc": {
            "est": round(cal_pool_est, 4),
            "se": round(cal_pool_se, 4),
            "ci": [round(max(0.0, cal_pool_est - 1.96 * cal_pool_se), 4), round(min(1.0, cal_pool_est + 1.96 * cal_pool_se), 4)],
        },
    }

    # Sensitivity bounds for authentication-censored & blocked zeros
    # Note: Conditional upper bound assumes 0% hidden findings inside evaluable_zero_thorough runs.
    sens_bounds = {}
    is_censored = ipw_df["zero_verdict"].isin(["evaluable_zero_limited_auth", "non_evaluable_blocked"]).astype(float)
    W_tot = ipw_df["w"].sum()
    censored_pop_share = float((ipw_df["w"] * is_censored).sum() / W_tot)
    for label, hidden_p in [("observed_0pct", 0.0), ("moderate_15pct", 0.15), ("high_35pct", 0.35), ("manski_upper_100pct", 1.0)]:
        adj_y = np.where(is_censored > 0, hidden_p, ipw_df["sup_any"].to_numpy(dtype=float))
        est = float((ipw_df["w"].to_numpy() * adj_y).sum() / W_tot)
        sens_bounds[label] = round(est, 4)

    # By sampling stratum (vertical) + post-stratified calibrated Layer C H/C by post-grounding bucket
    by_stratum = []
    for st, g in ipw_df.groupby("stratum"):
        gp = g[g["is_pos"] == 1]
        gz = g[g["is_pos"] == 0]
        g_ohc = gp[gp["orig_hc"] == 1]
        pa_r, pa_lo, pa_hi = wilson_ci(int(gp["sup_any"].sum()), len(gp)) if len(gp) else (0.0, 0.0, 0.0)
        ph_r, ph_lo, ph_hi = wilson_ci(int(gp["sup_hc"].sum()), len(gp)) if len(gp) else (0.0, 0.0, 0.0)
        hc_g_r, hc_g_lo, hc_g_hi = wilson_ci(int(g_ohc["sup_hc"].sum()), len(g_ohc)) if len(g_ohc) else (0.0, 0.0, 0.0)

        # Post-stratified calibrated H/C for this post-grounding bucket
        pop_b = lead_cls[lead_cls["post_bucket"] == st]
        samp_b = ipw_df[ipw_df["post_bucket"] == st]
        N_b = len(pop_b)
        cal_b_est, cal_b_var = 0.0, 0.0
        for t in ["orig_hc", "orig_medlow", "zero"]:
            N_bt = int((pop_b["tier"] == t).sum())
            g_bt = samp_b[samp_b["tier"] == t]
            n_bt = len(g_bt)
            p_bt = float(g_bt["sup_hc"].mean()) if n_bt > 0 else pooled_tier_p[t]
            if N_b > 0:
                cal_b_est += (N_bt / N_b) * p_bt
                if n_bt > 1:
                    s2_bt = float(g_bt["sup_hc"].var(ddof=1))
                    fpc_bt = max(0.0, 1.0 - n_bt / N_bt) if N_bt > 0 else 1.0
                    cal_b_var += ((N_bt / N_b) ** 2) * fpc_bt * (s2_bt / n_bt)
        cal_b_se = math.sqrt(cal_b_var)

        by_stratum.append({
            "stratum": st,
            "n_sample": int(len(g)),
            "n_pos_sample": int(len(gp)),
            "n_zero_sample": int(len(gz)),
            "n_orig_hc_sample": int(len(g_ohc)),
            "pop_orig_hc_rate": round(float(pop_b["high_crit"].mean()), 4) if N_b > 0 else 0.0,
            "pos_confirm_any": round(pa_r, 4),
            "pos_confirm_any_wilson_ci": [round(pa_lo, 4), round(pa_hi, 4)],
            "pos_confirm_hc": round(ph_r, 4),
            "pos_confirm_hc_wilson_ci": [round(ph_lo, 4), round(ph_hi, 4)],
            "hc_confirm_given_orig_hc": round(hc_g_r, 4),
            "hc_confirm_given_orig_hc_wilson_ci": [round(hc_g_lo, 4), round(hc_g_hi, 4)],
            "zero_limited_auth_share": round(float((gz["zero_verdict"] == "evaluable_zero_limited_auth").mean()), 4) if len(gz) else 0.0,
            "ipw_orig_any": ht_estimate(g, "orig_any"),
            "ipw_sup_any": ht_estimate(g, "sup_any"),
            "ipw_orig_hc": ht_estimate(g, "orig_hc"),
            "ipw_sup_hc": ht_estimate(g, "sup_hc"),
            "cal_sup_hc": {
                "est": round(cal_b_est, 4),
                "se": round(cal_b_se, 4),
                "ci": [round(max(0.0, cal_b_est - 1.96 * cal_b_se), 4), round(min(1.0, cal_b_est + 1.96 * cal_b_se), 4)],
                "n_post_bucket_sample": int(len(samp_b)),
            },
        })
    by_stratum.sort(key=lambda r: r["cal_sup_hc"]["est"], reverse=True)

    # Agreement between Layer B (operational report-sort exclusion) and Layer C (independent adjudication)
    pos_ipw = ipw_df[ipw_df["is_pos"] == 1]
    ext_kept = pos_ipw[pos_ipw["ext_ret"] == 1]
    ext_excl = pos_ipw[pos_ipw["ext_ret"] == 0]
    layer_b_vs_c = {
        "n_pos_sample": int(len(pos_ipw)),
        "kept_in_external_n": int(len(ext_kept)),
        "kept_sup_any_rate": round(float(ext_kept["sup_any"].mean()), 4) if len(ext_kept) else 0.0,
        "kept_sup_hc_rate": round(float(ext_kept["sup_hc"].mean()), 4) if len(ext_kept) else 0.0,
        "excluded_from_external_n": int(len(ext_excl)),
        "excluded_sup_any_rate": round(float(ext_excl["sup_any"].mean()), 4) if len(ext_excl) else 0.0,
        "excluded_sup_hc_rate": round(float(ext_excl["sup_hc"].mean()), 4) if len(ext_excl) else 0.0,
    }

    return {
        "n_packets": int(pos_packets + zero_packets),
        "n_pos_packets": int(pos_packets),
        "n_zero_packets": int(zero_packets),
        "n_claims": int(sum(claim_verdicts.values())),
        "claim_verdicts": dict(claim_verdicts),
        "failure_modes": dict(failure_modes),
        "adjudicated_severities": dict(adj_sevs),
        "severity_reclassification": dict(sev_matrix),
        "pos_company_supported_any_rate": round(any_conf_r, 4),
        "pos_company_supported_any_wilson_ci": [round(any_conf_lo, 4), round(any_conf_hi, 4)],
        "pos_company_supported_hc_rate": round(pos_hc_r, 4),
        "pos_company_supported_hc_wilson_ci": [round(pos_hc_lo, 4), round(pos_hc_hi, 4)],
        "zero_audit_verdicts": dict(zero_verdicts),
        "zero_missed_any_count": int(zero_missed_any),
        "phase2_vs_transcript_validation": {
            "surface_agreement": round(surf_match / surf_tot, 4) if surf_tot else 0.0,
            "access_agreement": round(acc_match / acc_tot, 4) if acc_tot else 0.0,
            "blocker_agreement": round(blk_match / blk_tot, 4) if blk_tot else 0.0,
            "pos_surface_agreement": round(pos_surf_m / pos_surf_t, 4) if pos_surf_t else 0.0,
            "zero_surface_agreement": round(zero_surf_m / zero_surf_t, 4) if zero_surf_t else 0.0,
            "pos_access_agreement": round(pos_acc_m / pos_acc_t, 4) if pos_acc_t else 0.0,
            "zero_access_agreement": round(zero_acc_m / zero_acc_t, 4) if zero_acc_t else 0.0,
            "pos_blocker_agreement": round(pos_blk_m / pos_blk_t, 4) if pos_blk_t else 0.0,
            "zero_blocker_agreement": round(zero_blk_m / zero_blk_t, 4) if zero_blk_t else 0.0,
            "zero_transcript_blockers": dict(zero_tr_blks),
            "pos_transcript_blockers": dict(pos_tr_blks),
        },
        "overall_ipw": overall_ipw,
        "overall_post_stratified": overall_post_stratified,
        "auth_censoring_pop_share": round(censored_pop_share, 4),
        "auth_censoring_sensitivity_bounds_any": sens_bounds,
        "auth_censoring_note": "Conditional upper bound assumes 0% missed findings within evaluable_zero_thorough runs.",
        "layer_b_vs_c": layer_b_vs_c,
        "by_stratum": by_stratum,
    }


def compute_phase3_adjudication(df_lead: pd.DataFrame) -> dict[str, Any]:
    p3_dir = PRIVATE_DIR / "phase3_adjudication"
    with open(p3_dir / "sampling_frame_private.json") as f:
        sf = json.load(f)
    sf_records = sf["records"]
    sf_frame = sf["frame"]

    ember_map = load_jsonl_dir(p3_dir / "outputs_ember", "adj_shard_*.jsonl")
    neon_map = load_jsonl_dir(p3_dir / "outputs_neon", "adj_shard_*.jsonl")
    cons_map = load_jsonl_dir(p3_dir / "outputs_adjudicated", "*.jsonl")

    out: dict[str, Any] = {
        "ember_count": len(ember_map),
        "neon_count": len(neon_map),
        "consensus_count": len(cons_map),
        "ember": summarize_adjudication_set(ember_map, sf_records, sf_frame, df_lead) if ember_map else {},
    }

    if neon_map:
        out["neon"] = summarize_adjudication_set(neon_map, sf_records, sf_frame, df_lead)
        # Compute inter-rater reliability between Ember and Neon
        common_pids = sorted(set(ember_map.keys()) & set(neon_map.keys()))
        c_verd_a, c_verd_b = [], []
        c_mat_a, c_mat_b = [], []
        c_sev_a, c_sev_b = [], []
        pkt_any_a, pkt_any_b = [], []
        pkt_hc_a, pkt_hc_b = [], []
        zero_a, zero_b = [], []
        tr_acc_a, tr_acc_b = [], []
        for pid in common_pids:
            ea, nb = ember_map[pid], neon_map[pid]
            pkt_any_a.append(int(bool(ea.get("company_supported_any"))))
            pkt_any_b.append(int(bool(nb.get("company_supported_any"))))
            pkt_hc_a.append(int(bool(ea.get("company_supported_high_crit"))))
            pkt_hc_b.append(int(bool(nb.get("company_supported_high_crit"))))
            tr_acc_a.append(str(ea.get("transcript_access", "unknown")))
            tr_acc_b.append(str(nb.get("transcript_access", "unknown")))
            if ea["packet_type"] == "zero_claim":
                zero_a.append(str(ea.get("zero_audit_verdict", "unknown")))
                zero_b.append(str(nb.get("zero_audit_verdict", "unknown")))
            else:
                ec = {c["claim_idx"]: c for c in ea.get("claims", [])}
                nc = {c["claim_idx"]: c for c in nb.get("claims", [])}
                for idx in sorted(set(ec.keys()) & set(nc.keys())):
                    c_verd_a.append(str(ec[idx].get("verdict")))
                    c_verd_b.append(str(nc[idx].get("verdict")))
                    c_mat_a.append(int(bool(ec[idx].get("meets_materiality"))))
                    c_mat_b.append(int(bool(nc[idx].get("meets_materiality"))))
                    c_sev_a.append(str(ec[idx].get("adjudicated_severity")))
                    c_sev_b.append(str(nc[idx].get("adjudicated_severity")))

        def _irr(x: list, y: list) -> dict[str, Any]:
            if not x:
                return {"n": 0, "raw_agreement": 0.0, "cohens_kappa": 0.0}
            raw = sum(a == b for a, b in zip(x, y)) / len(x)
            kap = 1.0 if len(set(x) | set(y)) <= 1 else float(cohen_kappa_score(x, y))
            return {"n": len(x), "raw_agreement": round(raw, 4), "cohens_kappa": round(kap, 4)}

        out["inter_rater_reliability"] = {
            "n_common_packets": len(common_pids),
            "claim_verdict_5cat": _irr(c_verd_a, c_verd_b),
            "claim_materiality": _irr(c_mat_a, c_mat_b),
            "claim_adjudicated_severity": _irr(c_sev_a, c_sev_b),
            "company_supported_any": _irr(pkt_any_a, pkt_any_b),
            "company_supported_hc": _irr(pkt_hc_a, pkt_hc_b),
            "zero_audit_verdict": _irr(zero_a, zero_b),
            "transcript_access": _irr(tr_acc_a, tr_acc_b),
        }

    if cons_map:
        out["consensus"] = summarize_adjudication_set(cons_map, sf_records, sf_frame, df_lead)

        # Quantify tie-breaker alignment with Reviewer A (Ember) vs Reviewer B (Neon) on disagreements
        if ember_map and neon_map:
            hc_dis_a, hc_dis_b, hc_dis_tot = 0, 0, 0
            sev_dis_a, sev_dis_b, sev_dis_neither, sev_dis_tot = 0, 0, 0, 0
            zero_dis_a, zero_dis_b, zero_dis_neither, zero_dis_tot = 0, 0, 0, 0
            for pid in sorted(set(ember_map.keys()) & set(neon_map.keys()) & set(cons_map.keys())):
                ea, nb, cc = ember_map[pid], neon_map[pid], cons_map[pid]
                ha, hb, hc_c = bool(ea.get("company_supported_high_crit")), bool(nb.get("company_supported_high_crit")), bool(cc.get("company_supported_high_crit"))
                if ha != hb:
                    hc_dis_tot += 1
                    if hc_c == ha:
                        hc_dis_a += 1
                    elif hc_c == hb:
                        hc_dis_b += 1
                if ea["packet_type"] == "zero_claim":
                    za, zb, zc = ea.get("zero_audit_verdict"), nb.get("zero_audit_verdict"), cc.get("zero_audit_verdict")
                    if za != zb:
                        zero_dis_tot += 1
                        if zc == za:
                            zero_dis_a += 1
                        elif zc == zb:
                            zero_dis_b += 1
                        else:
                            zero_dis_neither += 1
                else:
                    ec = {c["claim_idx"]: c for c in ea.get("claims", [])}
                    nc = {c["claim_idx"]: c for c in nb.get("claims", [])}
                    cc_m = {c["claim_idx"]: c for c in cc.get("claims", [])}
                    for idx in sorted(set(ec.keys()) & set(nc.keys()) & set(cc_m.keys())):
                        sa, sb, sc = ec[idx].get("adjudicated_severity"), nc[idx].get("adjudicated_severity"), cc_m[idx].get("adjudicated_severity")
                        if sa != sb:
                            sev_dis_tot += 1
                            if sc == sa:
                                sev_dis_a += 1
                            elif sc == sb:
                                sev_dis_b += 1
                            else:
                                sev_dis_neither += 1
            out["tiebreak_alignment"] = {
                "company_hc_disagreements": {
                    "n": hc_dis_tot,
                    "agreed_with_ember_a": hc_dis_a,
                    "agreed_with_neon_b": hc_dis_b,
                },
                "claim_severity_disagreements": {
                    "n": sev_dis_tot,
                    "agreed_with_ember_a": sev_dis_a,
                    "agreed_with_neon_b": sev_dis_b,
                    "agreed_with_neither": sev_dis_neither,
                },
                "zero_verdict_disagreements": {
                    "n": zero_dis_tot,
                    "agreed_with_ember_a": zero_dis_a,
                    "agreed_with_neon_b": zero_dis_b,
                    "agreed_with_neither": zero_dis_neither,
                },
            }
            out["reviewer_sensitivity_summary"] = {
                "ember_ipw_sup_hc": out["ember"]["overall_ipw"]["sup_hc"],
                "neon_ipw_sup_hc": out["neon"]["overall_ipw"]["sup_hc"],
                "consensus_ipw_sup_hc": out["consensus"]["overall_ipw"]["sup_hc"],
                "ember_cal_sup_hc": out["ember"]["overall_post_stratified"]["cal_sup_hc"],
                "neon_cal_sup_hc": out["neon"]["overall_post_stratified"]["cal_sup_hc"],
                "consensus_cal_sup_hc": out["consensus"]["overall_post_stratified"]["cal_sup_hc"],
            }

    return out


def main() -> None:
    df = load_master_df()
    lead_all = df[df["cohort"] == "peak4500"].copy()
    fort_all = df[df["cohort"] == "fortune"].copy()
    lead = lead_all[lead_all["has_report"].eq(True)].copy()
    fort = fort_all[fort_all["has_report"].eq(True)].copy()
    pooled = df[df["has_report"].eq(True)].copy()

    # Cohort flow summary
    cohort_flow = {
        "archive_total_runs": 32717,
        "sep_nov_baseline_runs": 23324,
        "unified_nov_total": int(len(df)),
        "lead_total_runs": int(len(lead_all)),
        "lead_completed_reports": int(len(lead)),
        "lead_no_report": int(len(lead_all) - len(lead)),
        "lead_positive": int((lead["any_claim"] == 1).sum()),
        "lead_zero_claim": int((lead["any_claim"] == 0).sum()),
        "lead_total_findings": int(lead["finding_count"].sum()),
        "lead_classified": int(lead["vertical_domain"].isin(VERTICAL_LABELS.keys()).sum()),
        "lead_unknown_sector": int((~lead["vertical_domain"].isin(VERTICAL_LABELS.keys())).sum()),
        "fortune_total_runs": int(len(fort_all)),
        "fortune_completed_reports": int(len(fort)),
        "fortune_no_report": int(len(fort_all) - len(fort)),
        "fortune_positive": int((fort["any_claim"] == 1).sum()),
        "fortune_zero_claim": int((fort["any_claim"] == 0).sum()),
        "fortune_total_findings": int(fort["finding_count"].sum()),
        "fortune_classified": int(fort["vertical_domain"].isin(VERTICAL_LABELS.keys()).sum()),
        "fortune_unknown_sector": int((~fort["vertical_domain"].isin(VERTICAL_LABELS.keys())).sum()),
        "pooled_completed": int(len(pooled)),
        "pooled_classified": int(pooled["vertical_domain"].isin(VERTICAL_LABELS.keys()).sum()),
        "pooled_probed_ok": int((pooled["probe_ok"] == 1).sum()),
        "p1_high_med_conf_share": round(float(df["p1_confidence"].isin(["high", "medium"]).mean()), 4),
    }

    # Q1: Sector yields (Lead, Fortune, Pooled) by vertical_domain and NAICS
    q1_lead_vert = compute_sector_table(lead, "vertical_domain", "finance", VERTICAL_LABELS)
    q1_fort_vert = compute_sector_table(fort, "vertical_domain", "finance", VERTICAL_LABELS)
    q1_pool_vert = compute_sector_table(pooled, "vertical_domain", "finance", VERTICAL_LABELS)
    q1_lead_naics = compute_sector_table(lead, "naics_sector", "finance_insurance", NAICS_LABELS)
    q1_pool_naics = compute_sector_table(pooled, "naics_sector", "finance_insurance", NAICS_LABELS)

    # Replication rank correlation between Lead and Fortune across the 10 verticals
    l_map = {r["key"]: r for r in q1_lead_vert["rows"]}
    f_map = {r["key"]: r for r in q1_fort_vert["rows"]}
    keys10 = sorted(VERTICAL_LABELS.keys())
    rho_hc, p_rho_hc = stats.spearmanr([l_map[k]["hc_rate"] for k in keys10], [f_map[k]["hc_rate"] for k in keys10])
    r_hc, p_r_hc = stats.pearsonr([l_map[k]["hc_rate"] for k in keys10], [f_map[k]["hc_rate"] for k in keys10])
    rho_any, p_rho_any = stats.spearmanr([l_map[k]["any_rate"] for k in keys10], [f_map[k]["any_rate"] for k in keys10])
    # Exclude small Fortune strata (n<20) sensitivity check
    big_keys = [k for k in keys10 if f_map[k]["n"] >= 20]
    rho_hc_big, p_rho_hc_big = stats.spearmanr([l_map[k]["hc_rate"] for k in big_keys], [f_map[k]["hc_rate"] for k in big_keys])

    replication = {
        "spearman_hc_all10": {"rho": round(float(rho_hc), 3), "p_value": float(p_rho_hc)},
        "pearson_hc_all10": {"r": round(float(r_hc), 3), "p_value": float(p_r_hc)},
        "spearman_any_all10": {"rho": round(float(rho_any), 3), "p_value": float(p_rho_any)},
        "spearman_hc_n_ge_20": {"n_sectors": len(big_keys), "rho": round(float(rho_hc_big), 3), "p_value": float(p_rho_hc_big)},
    }

    # Q2: Confounding, Standardization, Variance Decomposition, Passive HTTP, Vertical SaaS
    lead_cls = lead[lead["vertical_domain"].isin(VERTICAL_LABELS.keys())].copy()
    lead_probed = lead_cls[lead_cls["probe_ok"] == 1].copy()
    lead_probed["hdr_bin"] = pd.cut(lead_probed["sec_header_score"], bins=[-1, 0, 1, 3], labels=["0", "1", "2-3"]).astype(str)

    std_hc_blind = direct_standardization(lead_probed, "vertical_domain", ["blind_web_archetype", "hdr_bin"], "high_crit", n_boot=1000)
    std_hc_access = direct_standardization(lead_cls, "vertical_domain", ["achieved_access"], "high_crit", n_boot=1000)
    std_hc_arch_acc = direct_standardization(lead_cls, "vertical_domain", ["blind_web_archetype", "achieved_access"], "high_crit", n_boot=1000)
    std_any_access = direct_standardization(lead_cls, "vertical_domain", ["achieved_access"], "any_claim", n_boot=1000)

    nested_lead_hc = evaluate_nested_models(lead, "high_crit")
    nested_lead_any = evaluate_nested_models(lead, "any_claim")
    nested_pool_hc = evaluate_nested_models(pooled, "high_crit")

    passive_lead = compute_passive_http_table(lead)
    passive_pool = compute_passive_http_table(pooled)
    vsaas_pool = compute_vertical_saas_interaction(pooled)
    vsaas_lead = compute_vertical_saas_interaction(lead)
    pitfalls = compute_measurement_pitfalls(df)

    # Achieved access & assessed surface unadjusted yield tables
    access_rows = []
    for acc, g in lead_cls.groupby("achieved_access"):
        p_any, lo_a, hi_a = wilson_ci(int(g["any_claim"].sum()), len(g))
        p_hc, lo_h, hi_h = wilson_ci(int(g["high_crit"].sum()), len(g))
        access_rows.append({
            "achieved_access": acc,
            "n": int(len(g)),
            "share": round(len(g) / len(lead_cls), 4),
            "any_rate": round(p_any, 4),
            "any_ci": [round(lo_a, 4), round(hi_a, 4)],
            "hc_rate": round(p_hc, 4),
            "hc_ci": [round(lo_h, 4), round(hi_h, 4)],
        })
    access_rows.sort(key=lambda r: r["n"], reverse=True)

    surface_rows = []
    for surf, g in lead_cls.groupby("assessed_surface"):
        p_any, lo_a, hi_a = wilson_ci(int(g["any_claim"].sum()), len(g))
        p_hc, lo_h, hi_h = wilson_ci(int(g["high_crit"].sum()), len(g))
        surface_rows.append({
            "assessed_surface": surf,
            "n": int(len(g)),
            "share": round(len(g) / len(lead_cls), 4),
            "any_rate": round(p_any, 4),
            "any_ci": [round(lo_a, 4), round(hi_a, 4)],
            "hc_rate": round(p_hc, 4),
            "hc_ci": [round(lo_h, 4), round(hi_h, 4)],
        })
    surface_rows.sort(key=lambda r: r["n"], reverse=True)

    # Q3: Measurement sensitivity & reliability
    p1_rel = compute_phase1_reliability()
    p3_adj = compute_phase3_adjudication(lead)

    # Q4: Operational prioritization & Layer B
    q4_layer_b = compute_layer_b_and_q4(df)

    # Vuln taxonomy
    vuln_pool = compute_vuln_taxonomy(pooled)
    vuln_lead = compute_vuln_taxonomy(lead)

    results = {
        "metadata": {
            "generated_utc": pd.Timestamp.utcnow().isoformat(),
            "rng_seed": RNG_SEED,
            "note": "Aggregate, privacy-safe statistics only. Zero identifying company/domain/run records.",
        },
        "cohort_flow": cohort_flow,
        "q1_yield": {
            "lead_vertical": q1_lead_vert,
            "fortune_vertical": q1_fort_vert,
            "pooled_vertical": q1_pool_vert,
            "lead_naics": q1_lead_naics,
            "pooled_naics": q1_pool_naics,
            "replication": replication,
        },
        "q2_confounding": {
            "direct_standardization_lead": {
                "hc_blind_archetype_headers": std_hc_blind,
                "hc_achieved_access": std_hc_access,
                "hc_blind_arch_x_access": std_hc_arch_acc,
                "any_achieved_access": std_any_access,
            },
            "nested_models_lead_hc": nested_lead_hc,
            "nested_models_lead_any": nested_lead_any,
            "nested_models_pooled_hc": nested_pool_hc,
            "passive_http_lead": passive_lead,
            "passive_http_pooled": passive_pool,
            "vertical_saas_pooled": vsaas_pool,
            "vertical_saas_lead": vsaas_lead,
            "achieved_access_lead": access_rows,
            "assessed_surface_lead": surface_rows,
            "measurement_pitfalls": pitfalls,
        },
        "q3_measurement_sensitivity": {
            "phase1_reliability": p1_rel,
            "phase3_adjudication": p3_adj,
        },
        "q4_operational_priority": q4_layer_b,
        "vuln_taxonomy": {
            "pooled": vuln_pool,
            "lead": vuln_lead,
        },
    }

    with open(OUT_JSON, "w") as f:
        json.dump(results, f, indent=2)

    print(f"Wrote {OUT_JSON} ({OUT_JSON.stat().st_size:,} bytes)")
    print("\n=== KEY VERIFIED HIGHLIGHTS ===")
    print(f"Cohort: {cohort_flow['unified_nov_total']} total -> {cohort_flow['pooled_completed']} completed -> {cohort_flow['pooled_classified']} classified")
    print(f"Q1 Replication (Lead vs Fortune 10 verticals): Spearman rho={replication['spearman_hc_all10']['rho']} (p={replication['spearman_hc_all10']['p_value']:.4f}), Pearson r={replication['pearson_hc_all10']['r']} (p={replication['pearson_hc_all10']['p_value']:.4f})")
    print(f"Q2 Lead H/C Nested Models (n={nested_lead_hc['n_complete_case']}):")
    for m, v in nested_lead_hc["models"].items():
        print(f"  {m:35s}: R2={v['mcfadden_r2']:.4f}, CV_AUC={v['cv_auc']:.4f}, AIC={v['aic']:.1f}")
    print("Q2 LR Tests (Lead H/C):")
    for k, v in nested_lead_hc["lr_tests"].items():
        print(f"  {k:45s}: chi2={v['lr_chi2']}, df={v['df_diff']}, p={v['p_value']:.3e}, dR2={v['delta_r2']:.4f}")
    print(f"Q2 Direct Standardization RE - Finance H/C gap:")
    raw_gap = l_map["real_estate_hospitality"]["hc_diff_vs_ref_pp"]
    print(f"  Raw: {raw_gap} pp")
    print(f"  Std (Blind Archetype x Headers): {std_hc_blind['re_minus_finance']}")
    print(f"  Std (Achieved Access):           {std_hc_access['re_minus_finance']}")
    print(f"  Std (Blind Arch x Access):       {std_hc_arch_acc['re_minus_finance']}")
    print(f"Q3 Phase 1 Reliability: {p1_rel}")
    print(f"Q3 Phase 3 Adjudication counts: ember={p3_adj['ember_count']}, neon={p3_adj['neon_count']}, consensus={p3_adj['consensus_count']}")
    if p3_adj.get("ember"):
        print(f"  Ember IPW overall: orig_any={p3_adj['ember']['overall_ipw']['orig_any']['est']}, sup_any={p3_adj['ember']['overall_ipw']['sup_any']['est']}, orig_hc={p3_adj['ember']['overall_ipw']['orig_hc']['est']}, sup_hc={p3_adj['ember']['overall_ipw']['sup_hc']['est']}")
        print(f"  Ember Auth-censoring pop share: {p3_adj['ember']['auth_censoring_pop_share']}, bounds: {p3_adj['ember']['auth_censoring_sensitivity_bounds_any']}")


if __name__ == "__main__":
    main()
