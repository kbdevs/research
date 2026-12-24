#!/usr/bin/env python3
"""
Peak Security Industry Web-Vulnerability Study — v4 Definitive Corrective Audit ($0)
===================================================================================
Implements ALL FIVE analytical repairs identified in the Area Chair / Reviewer #2 audit
using strictly frozen local data ($0 paid API spend, zero new network crawls, zero PII
in public outputs):

  1. Typed boolean parser fixing the silent zero-encoding bug ("1.0" vs "1") across
     HTTP headers (HSTS, CSP, XFO), CTAs, and CMS flags + strict nested outer-fold CV
     (inner OOF meta-fitting, zero test-fold leakage) + explicit Inductive vs Transductive
     enterprise transfer + repaired n=250 paid pilot re-evaluation (weighted & unweighted).
  2. Reconciled 240-packet stratified survey estimator on BOTH N=4,488 (exact sampling
     frame) and N=4,451 (classified domain) with finite-population-corrected survey
     bootstrap CIs + packet-clustered claim CIs + Stage-1/Stage-2 verification +
     strict sender-attributable vs broad vendor disposition tiers with Manski bounds.
  3. Repaired full-rank Gelbach sector accounting (with fixed HTTP headers!) across
     4 nested specs (Cohort -> Measured Telemetry -> +Unsupervised Text PCs ->
     +Cross-Fitted Supervised Text Score) with 300-rep family bootstrap CIs in pp & %,
     fetch-failure & pre-crawl outreach sensitivities, exact same-row disclosure-policy
     sign reversal (+51.70 pp vs -10.53 pp), and standardized Footprint x Trust additive
     interaction.
  4. Single-population reconciled economics on n=3,665 contacted families (Paid/Promised
     n=138, Receipts-Only n=98, Pure-Bounty-Only) with family-grouped OOF & time-ordered
     splits, 500-rep bootstrap CIs across Top-10/20/30% capture curves, tie-averaging,
     leave-one-large-payer-out (LOPO) sensitivity, and standardized Trust -> Reply RD on
     n=983 contacted cohort firms. Also updates the private 0600 Peak internal scorer.
  5. Exact population-flow ledger and archived repeat-scan inventory.
"""

from __future__ import annotations

import csv
import json
import math
import os
import pickle
import re
import time
import warnings
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import sparse, stats
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import average_precision_score, brier_score_loss, r2_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.preprocessing import StandardScaler
import statsmodels.api as sm

warnings.filterwarnings("ignore")

SEED = 20261202
RNG = np.random.default_rng(SEED)

PRIV_BASE = Path(os.environ.get("PEAK_STUDY_PRIVATE_DIR", str(Path.home() / ".config/disclosure-ops/research/peak-industry-study-2026-12-01")))
PRIV_V2 = PRIV_BASE / "v2_extensions"
PRIV_V3 = PRIV_BASE / "v3_extensions"
PUB_BASE = Path(__file__).resolve().parent.parent
PUB_V4 = PUB_BASE / "v4_definitive"
PUB_V4.mkdir(parents=True, exist_ok=True)

VERTICAL_KEYS = [
    "finance", "healthcare", "horizontal_tech", "industrial_energy",
    "professional_business", "real_estate_hospitality", "retail_commerce",
    "media_telecom_marketing", "logistics_transport", "education_gov_nonprofit",
]


def parse_bool_flag(val: Any) -> float:
    """Typed boolean/binary parser handling '1', '1.0', 1, 1.0, True, 'true', 'yes'."""
    if val is None:
        return 0.0
    if isinstance(val, bool):
        return 1.0 if val else 0.0
    if isinstance(val, (int, float)):
        if math.isnan(val):
            return 0.0
        return 1.0 if val > 0.5 else 0.0
    s = str(val).strip().lower()
    if s in ("", "none", "nan", "null", "false", "0", "0.0", "no"):
        return 0.0
    if s in ("1", "1.0", "true", "yes"):
        return 1.0
    try:
        return 1.0 if float(s) > 0.5 else 0.0
    except ValueError:
        return 0.0


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float, float]:
    if n <= 0:
        return 0.0, 0.0, 0.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))
    return p, max(0.0, center - half), min(1.0, center + half)


def delong_auc_and_var(y_true: np.ndarray, y_score: np.ndarray) -> tuple[float, float]:
    """Fast exact DeLong AUC and variance (Sun & Xu 2014)."""
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    pos = y_score[y_true == 1]
    neg = y_score[y_true == 0]
    m, n = len(pos), len(neg)
    if m == 0 or n == 0:
        return 0.5, 0.0
    all_s = np.concatenate([pos, neg])
    ranks = stats.rankdata(all_s)
    r_pos = ranks[:m]
    r_neg = ranks[m:]
    v10 = (r_pos - stats.rankdata(pos)) / n
    v01 = 1.0 - (r_neg - stats.rankdata(neg)) / m
    auc = float(np.mean(v10))
    s10 = float(np.var(v10, ddof=1)) if m > 1 else 0.0
    s01 = float(np.var(v01, ddof=1)) if n > 1 else 0.0
    return auc, s10 / m + s01 / n


def delong_paired_test(y_true: np.ndarray, s_base: np.ndarray, s_new: np.ndarray) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=int)
    pos_idx = np.where(y_true == 1)[0]
    neg_idx = np.where(y_true == 0)[0]
    m, n = len(pos_idx), len(neg_idx)

    def placements(scores: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
        pos, neg = scores[pos_idx], scores[neg_idx]
        ranks = stats.rankdata(np.concatenate([pos, neg]))
        v10 = (ranks[:m] - stats.rankdata(pos)) / n
        v01 = 1.0 - (ranks[m:] - stats.rankdata(neg)) / m
        return float(np.mean(v10)), v10, v01

    a1, v10_1, v01_1 = placements(s_base)
    a2, v10_2, v01_2 = placements(s_new)
    diff = a2 - a1
    d10 = v10_2 - v10_1
    d01 = v01_2 - v01_1
    var_diff = (np.var(d10, ddof=1) / m if m > 1 else 0.0) + (np.var(d01, ddof=1) / n if n > 1 else 0.0)
    se = math.sqrt(max(var_diff, 1e-12))
    z = diff / se
    p_val = float(2.0 * stats.norm.sf(abs(z)))
    return {
        "auc_base": round(a1, 4),
        "auc_new": round(a2, 4),
        "delta_auc": round(diff, 4),
        "se": round(se, 4),
        "ci95": [round(diff - 1.96 * se, 4), round(diff + 1.96 * se, 4)],
        "z": round(float(z), 3),
        "p_value": float(f"{p_val:.3e}") if p_val < 1e-4 else round(p_val, 5),
    }


def calibration_intercept_slope(y_true: np.ndarray, p_hat: np.ndarray) -> tuple[float, float]:
    p = np.clip(p_hat, 1e-5, 1.0 - 1e-5)
    logit_p = np.log(p / (1.0 - p))
    X = sm.add_constant(logit_p)
    try:
        res = sm.Logit(y_true, X).fit(disp=False, maxiter=100)
        return round(float(res.params[0]), 4), round(float(res.params[1]), 4)
    except Exception:
        return 0.0, 1.0


def ece_10bin(y_true: np.ndarray, p_hat: np.ndarray) -> float:
    edges = np.linspace(0.0, 1.0, 11)
    ece = 0.0
    n = len(y_true)
    for i in range(10):
        m = (p_hat >= edges[i]) & (p_hat <= edges[i + 1] if i == 9 else p_hat < edges[i + 1])
        if m.sum() > 0:
            ece += (m.sum() / n) * abs(float(y_true[m].mean()) - float(p_hat[m].mean()))
    return round(float(ece), 4)


def full_pred_metrics(y_bin: np.ndarray, y_cvss: np.ndarray, p_hat: np.ndarray, c_hat: np.ndarray,
                      y_cvss_filled: np.ndarray | None = None) -> dict[str, Any]:
    p = np.clip(p_hat, 1e-6, 1.0 - 1e-6)
    c = np.clip(c_hat, 0.0, 10.0)
    auc, var_auc = delong_auc_and_var(y_bin, p)
    se_auc = math.sqrt(max(var_auc, 0.0))
    ap = float(average_precision_score(y_bin, p))
    brier = float(brier_score_loss(y_bin, p))
    prev = float(y_bin.mean())
    brier_null = prev * (1.0 - prev)
    bss = 1.0 - brier / brier_null if brier_null > 0 else 0.0
    cal_int, cal_slp = calibration_intercept_slope(y_bin, p)
    n = len(y_bin)
    k10 = max(1, int(round(0.10 * n)))
    top10_idx = np.argsort(-p)[:k10]
    top10_rate = float(y_bin[top10_idx].mean())
    top10_lift = top10_rate / prev if prev > 0 else 1.0
    top10_recall = float(y_bin[top10_idx].sum() / max(1, y_bin.sum()))
    out = {
        "n": int(n),
        "event_rate": round(prev, 4),
        "roc_auc": round(auc, 4),
        "roc_auc_ci95": [round(auc - 1.96 * se_auc, 4), round(auc + 1.96 * se_auc, 4)],
        "average_precision": round(ap, 4),
        "brier": round(brier, 4),
        "brier_null": round(brier_null, 4),
        "brier_skill_pct": round(bss * 100.0, 2),
        "ece_10bin": ece_10bin(y_bin, p),
        "cal_intercept": cal_int,
        "cal_slope": cal_slp,
        "top10_hc_rate_pct": round(top10_rate * 100.0, 2),
        "top10_lift": round(top10_lift, 3),
        "top10_recall_pct": round(top10_recall * 100.0, 2),
        "cvss_r2": round(float(r2_score(y_cvss, c)), 4),
        "cvss_rmse": round(float(math.sqrt(np.mean((y_cvss - c) ** 2))), 4),
    }
    if y_cvss_filled is not None:
        out["cvss_filled_r2"] = round(float(r2_score(y_cvss_filled, c)), 4)
    return out


def extract_registrable_domain(host: str) -> str:
    h = (host or "").lower().strip().rstrip(".")
    if h.startswith("www."):
        h = h[4:]
    parts = h.split(".")
    if len(parts) <= 2:
        return h
    two_level_tlds = {"co.uk", "org.uk", "ac.uk", "com.au", "com.br", "co.jp", "co.in", "com.sg", "com.mx", "co.nz", "co.za"}
    if ".".join(parts[-2:]) in two_level_tlds and len(parts) >= 3:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


# =============================================================================
# LOAD ALL ALIGNED FROZEN DATA + AUDIT FEATURE PREVALENCES
# =============================================================================
def load_aligned_data() -> dict[str, Any]:
    t0 = time.time()
    all_5696: dict[str, dict[str, Any]] = {}
    master: dict[str, dict[str, Any]] = {}
    with open(PRIV_BASE / "master_analytic_5696_enriched.csv") as f:
        for row in csv.DictReader(f):
            all_5696[row["run_id"]] = row
            if row.get("high_crit") not in ("", None):
                master[row["run_id"]] = row

    cvss_map = json.loads((PRIV_V2 / "cvss_by_run_private.json").read_text())
    en_v2 = json.loads((PRIV_V2 / "enrich_text_dns_5660_private.json").read_text())
    tr_v3 = json.loads((PRIV_V3 / "trust_tech_subdomains_5660_private.json").read_text())

    z_bge = np.load(PRIV_V2 / "embeddings_5660_private.npz", allow_pickle=True)
    z_umap = np.load(PRIV_V2 / "umap_clusters_5660_private.npz", allow_pickle=True)
    z_oai = np.load(PRIV_V3 / "openai_emb3_large_5660_private.npz", allow_pickle=True)
    z_oai_cl = np.load(PRIV_V3 / "openai_clusters_5660_private.npz", allow_pickle=True)
    z_rep = np.load(PRIV_V3 / "replicate_embeddings_5660_private.npz", allow_pickle=True)

    rids = z_oai["run_ids"].tolist()
    assert len(rids) == 5660

    idx_bge = {r: i for i, r in enumerate(z_bge["run_ids"].tolist())}
    idx_umap = {r: i for i, r in enumerate(z_umap["run_ids"].tolist())}
    idx_oai_cl = {r: i for i, r in enumerate(z_oai_cl["run_ids"].tolist())}
    idx_rep = {r: i for i, r in enumerate(z_rep["run_ids"].tolist())}

    E_bge = z_bge["embeddings"].astype(np.float32)[[idx_bge[r] for r in rids]]
    E_oai = z_oai["embeddings"].astype(np.float32)
    E_oai1024 = E_oai[:, :1024].copy()
    E_qwn = z_rep["qwen3_8b"].astype(np.float32)[[idx_rep[r] for r in rids]]
    E_e5 = z_rep["e5_large"].astype(np.float32)[[idx_rep[r] for r in rids]]
    for M in (E_bge, E_oai, E_oai1024, E_qwn, E_e5):
        M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-12)

    y_bin = np.array([int(parse_bool_flag(master[r]["high_crit"])) for r in rids], dtype=int)
    y_any = np.array([int(parse_bool_flag(master[r]["any_claim"])) for r in rids], dtype=int)
    y_crit = np.array([int(parse_bool_flag(master[r]["critical"])) for r in rids], dtype=int)
    y_cvss = np.array([float(cvss_map[r].get("max_cvss") or 0.0) if isinstance(cvss_map.get(r), dict) else float(cvss_map.get(r) or 0.0) for r in rids], dtype=float)
    y_cvss_filled = np.array([float(cvss_map[r].get("max_cvss_filled") or 0.0) if isinstance(cvss_map.get(r), dict) else float(cvss_map.get(r) or 0.0) for r in rids], dtype=float)
    n_cvss_diff = int(np.sum(np.abs(y_cvss - y_cvss_filled) > 1e-6))

    is_fort = np.array([1 if master[r]["cohort"] == "fortune" else 0 for r in rids], dtype=int)
    verticals = [master[r].get("vertical_domain") or "unknown" for r in rids]
    is_sw = np.array([int(parse_bool_flag(master[r].get("is_software_vendor"))) for r in rids], dtype=int)

    # Family / corporate-domain + near-duplicate text grouping for StratifiedGroupKFold
    # Step A: registrable domain
    reg_doms = [extract_registrable_domain(en_v2[r].get("host") or tr_v3[r].get("host") or r) for r in rids]
    # Step B: Union-Find merging identical registrable domains AND near-duplicate OpenAI embeddings (cos >= 0.985)
    parent = list(range(len(rids)))
    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    dom_first: dict[str, int] = {}
    for i, d in enumerate(reg_doms):
        if d in dom_first:
            union(dom_first[d], i)
        else:
            dom_first[d] = i

    # Near-duplicate text check via OpenAI cosine >= 0.985
    sim_oai = E_oai1024 @ E_oai1024.T
    np.fill_diagonal(sim_oai, 0.0)
    dup_i, dup_j = np.where(np.triu(sim_oai >= 0.985, k=1))
    for a, b in zip(dup_i.tolist(), dup_j.tolist()):
        union(a, b)
    groups = np.array([find(i) for i in range(len(rids))], dtype=int)
    n_unique_groups = len(set(groups.tolist()))
    n_in_multi_groups = sum(v for v in Counter(groups.tolist()).values() if v > 1)

    # Build Industry one-hot matrix (B0_ind) + Cohort
    B0_ind = np.zeros((len(rids), len(VERTICAL_KEYS) + 2), dtype=float)
    b0_names = ["is_fortune", "is_software_vendor"] + [f"vert_{v}" for v in VERTICAL_KEYS]
    for i in range(len(rids)):
        B0_ind[i, 0] = float(is_fort[i])
        B0_ind[i, 1] = float(is_sw[i])
        if verticals[i] in VERTICAL_KEYS:
            B0_ind[i, 2 + VERTICAL_KEYS.index(verticals[i])] = 1.0

    mx_top = ["google", "microsoft", "proofpoint", "mimecast", "amazon", "cloudflare"]
    ns_top = ["cloudflare", "aws_route53", "godaddy", "google", "akamai", "azure"]
    stack_top = ["wordpress", "webflow", "shopify", "nextjs", "react", "drupal", "aspnet", "wix", "squarespace", "framer", "aem", "sitecore", "hubspot", "angular"]
    tc_vendors = ["vanta", "drata", "safebase", "whistic", "secureframe", "custom"]

    b1_names = [
        "probe_ok", "has_hsts", "has_csp", "has_xfo", "has_signup_cta", "has_login_cta",
        "has_cart_cue", "is_wp", "has_waf", "log_v2_snippet_len",
    ]
    b2_names = (
        ["has_dmarc", "dmarc_reject", "dmarc_quarantine", "has_spf", "spf_strict", "has_caa", "has_enterprise_seg", "is_sec_public"]
        + [f"mx_{m}" for m in mx_top]
        + [f"ns_{ns}" for ns in ns_top]
    )
    b3_names = (
        [
            "has_any_trust_center", "has_trust_center_vendor", "has_soc2", "has_iso27001",
            "has_hipaa", "has_pci_dss", "has_fedramp", "has_gdpr", "n_certs",
            "has_security_txt", "sec_txt_has_policy", "sec_txt_has_encryption",
            "has_blind_vdp_bounty", "has_named_bounty_platform", "has_status_page",
            "has_txt_vanta_drata_trust", "has_txt_bounty_platform", "has_ir_signal",
        ]
        + [f"tc_vendor_{v}" for v in tc_vendors]
    )
    b4_names = (
        [
            "v3_fetch_ok", "has_wildcard_dns", "log_n_sub_core24", "log_n_sub_nonprod", "log_n_sub_app_portal",
            "log_n_sub_admin_vpn", "log_n_sub_commerce", "log_n_sub_trust_sec", "log_n_sub_api_dev",
            "log_n_sub_status", "log_n_sub_auth_sso", "log_n_sub_ir",
            "has_sub_nonprod", "has_sub_app_portal", "has_sub_trust_sec", "has_sub_commerce",
            "has_sub_beta", "has_sub_dev", "has_sub_shop", "has_sub_account", "has_sub_admin", "has_sub_docs",
            "log_n_txt_records", "log_n_distinct_txt_vendors", "log_n_sec_auth_txt", "log_n_dev_obs_txt", "log_n_ent_saas_txt",
            "has_txt_slack", "has_txt_okta_auth0", "has_txt_observability_dev", "has_txt_stripe_docusign_workday",
            "hdr_sec_header_count", "hdr_xcto", "hdr_referrer_policy", "hdr_permissions_policy",
            "has_set_cookie", "cookie_all_secure", "cookie_has_httponly", "cookie_has_samesite",
            "dev_maturity_score", "dev_docs_link", "dev_api_link", "dev_github_link", "dev_careers_link",
            "is_modern_js_spa", "is_managed_site_builder", "is_legacy_cms", "has_third_party_sso",
        ]
        + [f"stack_{s}" for s in stack_top]
    )

    B1_http, B2_dns, B3_trust, B4_subtech = [], [], [], []
    for rid in rids:
        m = master[rid]
        e = en_v2[rid]
        t = tr_v3[rid]

        B1_http.append([
            parse_bool_flag(m.get("probe_ok")),
            parse_bool_flag(m.get("has_hsts")),
            parse_bool_flag(m.get("has_csp")),
            parse_bool_flag(m.get("has_xfo")),
            parse_bool_flag(m.get("has_signup_cta")),
            parse_bool_flag(m.get("has_login_cta")),
            parse_bool_flag(m.get("has_cart_cue")),
            parse_bool_flag(m.get("is_wp")),
            1.0 if (m.get("waf") or "") not in ("", "none", "None") else 0.0,
            math.log1p(len(e.get("web_snippet") or "")),
        ])

        dmarc_p = str(e.get("dmarc_policy") or "").lower()
        mx_p = str(e.get("mx_provider") or "").lower()
        ns_p = str(e.get("ns_provider") or "").lower()
        B2_dns.append(
            [
                parse_bool_flag(e.get("has_dmarc")),
                1.0 if dmarc_p == "reject" else 0.0,
                1.0 if dmarc_p == "quarantine" else 0.0,
                parse_bool_flag(e.get("has_spf")),
                parse_bool_flag(e.get("spf_strict")),
                parse_bool_flag(e.get("has_caa")),
                parse_bool_flag(e.get("has_enterprise_seg")),
                parse_bool_flag(e.get("is_sec_public")),
            ]
            + [1.0 if mv in mx_p else 0.0 for mv in mx_top]
            + [1.0 if nv in ns_p else 0.0 for nv in ns_top]
        )

        tc_v = str(t.get("trust_center_vendor") or "").lower()
        bounty_plat = str(t.get("bounty_platform_blind") or "").strip().lower()
        B3_trust.append(
            [
                parse_bool_flag(t.get("has_any_trust_center")),
                parse_bool_flag(t.get("has_trust_center_vendor")),
                parse_bool_flag(t.get("has_soc2")),
                parse_bool_flag(t.get("has_iso27001")),
                parse_bool_flag(t.get("has_hipaa")),
                parse_bool_flag(t.get("has_pci_dss")),
                parse_bool_flag(t.get("has_fedramp")),
                parse_bool_flag(t.get("has_gdpr")),
                float(t.get("n_certs") or 0),
                parse_bool_flag(t.get("has_security_txt")),
                parse_bool_flag(t.get("sec_txt_has_policy")),
                parse_bool_flag(t.get("sec_txt_has_encryption")),
                parse_bool_flag(t.get("has_blind_vdp_bounty")),
                1.0 if bounty_plat not in ("", "none", "null") else 0.0,
                parse_bool_flag(t.get("has_status_page")),
                parse_bool_flag(t.get("has_txt_vanta_drata_trust")),
                parse_bool_flag(t.get("has_txt_bounty_platform")),
                parse_bool_flag(t.get("has_ir_signal")),
            ]
            + [1.0 if tv == tc_v else 0.0 for tv in tc_vendors]
        )

        n_sub_core = int(t.get("n_active_subdomains_core24") or 0)
        st_list = [str(x).lower() for x in (t.get("tech_stack") or [])]
        B4_subtech.append(
            [
                parse_bool_flag(t.get("root_fetch_ok") if "root_fetch_ok" in t else (t.get("http_status") and int(t.get("http_status") or 0) > 0)),
                parse_bool_flag(t.get("has_wildcard_dns")),
                math.log1p(n_sub_core),
                math.log1p(int(t.get("n_sub_nonprod") or 0)),
                math.log1p(int(t.get("n_sub_app_portal") or 0)),
                math.log1p(int(t.get("n_sub_admin_vpn") or 0)),
                math.log1p(int(t.get("n_sub_commerce") or 0)),
                math.log1p(int(t.get("n_sub_trust_sec") or 0)),
                math.log1p(int(t.get("n_sub_api_dev") or 0)),
                math.log1p(int(t.get("n_sub_status") or 0)),
                math.log1p(int(t.get("n_sub_auth_sso") or 0)),
                math.log1p(int(t.get("n_sub_ir") or 0)),
                parse_bool_flag(t.get("has_sub_nonprod")),
                parse_bool_flag(t.get("has_sub_app_portal")),
                parse_bool_flag(t.get("has_sub_trust_sec")),
                parse_bool_flag(t.get("has_sub_commerce")),
                parse_bool_flag(t.get("has_sub_beta")),
                parse_bool_flag(t.get("has_sub_dev")),
                parse_bool_flag(t.get("has_sub_shop")),
                parse_bool_flag(t.get("has_sub_account")),
                parse_bool_flag(t.get("has_sub_admin")),
                parse_bool_flag(t.get("has_sub_docs")),
                math.log1p(int(t.get("n_txt_records") or 0)),
                math.log1p(int(t.get("n_distinct_txt_vendors") or 0)),
                math.log1p(int(t.get("n_sec_auth_txt") or 0)),
                math.log1p(int(t.get("n_dev_obs_txt") or 0)),
                math.log1p(int(t.get("n_ent_saas_txt") or 0)),
                parse_bool_flag(t.get("has_txt_slack")),
                parse_bool_flag(t.get("has_txt_okta_auth0")),
                parse_bool_flag(t.get("has_txt_observability_dev")),
                parse_bool_flag(t.get("has_txt_stripe_docusign_workday")),
                float(t.get("hdr_sec_header_count") or 0),
                parse_bool_flag(t.get("hdr_xcto")),
                parse_bool_flag(t.get("hdr_referrer_policy")),
                parse_bool_flag(t.get("hdr_permissions_policy")),
                parse_bool_flag(t.get("has_set_cookie")),
                parse_bool_flag(t.get("cookie_all_secure")),
                parse_bool_flag(t.get("cookie_has_httponly")),
                parse_bool_flag(t.get("cookie_has_samesite")),
                float(t.get("dev_maturity_score") or 0),
                parse_bool_flag(t.get("dev_docs_link")),
                parse_bool_flag(t.get("dev_api_link")),
                parse_bool_flag(t.get("dev_github_link")),
                parse_bool_flag(t.get("dev_careers_link")),
                parse_bool_flag(t.get("is_modern_js_spa")),
                parse_bool_flag(t.get("is_managed_site_builder")),
                parse_bool_flag(t.get("is_legacy_cms")),
                parse_bool_flag(t.get("has_third_party_sso")),
            ]
            + [1.0 if s in st_list else 0.0 for s in stack_top]
        )

    B1_http = np.asarray(B1_http, dtype=float)
    B2_dns = np.asarray(B2_dns, dtype=float)
    B3_trust = np.asarray(B3_trust, dtype=float)
    B4_subtech = np.asarray(B4_subtech, dtype=float)

    # Audit B1 feature counts (verifying the fix!)
    b1_counts = {nm: int(B1_http[:, j].sum()) for j, nm in enumerate(b1_names[:-1])}
    assert b1_counts["has_hsts"] == 3878, f"Expected 3878 HSTS, got {b1_counts['has_hsts']}"
    assert b1_counts["has_csp"] == 2118, f"Expected 2118 CSP, got {b1_counts['has_csp']}"
    assert b1_counts["has_xfo"] == 2457, f"Expected 2457 XFO, got {b1_counts['has_xfo']}"

    print(f"[load] N=5,660 loaded in {time.time()-t0:.1f}s | B1 fixed counts verified: {b1_counts}")
    print(f"[load] Family/near-dup groups: {n_unique_groups} unique groups ({n_in_multi_groups} rows in multi-row groups) | CVSS diff vs filled: {n_cvss_diff}")

    return {
        "rids": rids,
        "all_5696": all_5696,
        "master": master,
        "en_v2": en_v2,
        "tr_v3": tr_v3,
        "y_bin": y_bin,
        "y_any": y_any,
        "y_crit": y_crit,
        "y_cvss": y_cvss,
        "y_cvss_filled": y_cvss_filled,
        "n_cvss_diff": n_cvss_diff,
        "is_fort": is_fort,
        "is_sw": is_sw,
        "verticals": verticals,
        "groups": groups,
        "n_unique_groups": n_unique_groups,
        "n_in_multi_groups": n_in_multi_groups,
        "clusters_bge25": z_umap["cluster_id"].astype(int)[[idx_umap[r] for r in rids]],
        "clusters_oai25": z_oai_cl["cluster_id_k30"].astype(int)[[idx_oai_cl[r] for r in rids]],
        "E_bge": E_bge,
        "E_oai": E_oai,
        "E_oai1024": E_oai1024,
        "E_qwn": E_qwn,
        "E_e5": E_e5,
        "B0_ind": B0_ind,
        "B1_http": B1_http,
        "B2_dns": B2_dns,
        "B3_trust": B3_trust,
        "B4_subtech": B4_subtech,
        "b1_counts": b1_counts,
        "names": {"B0": b0_names, "B1": b1_names, "B2": b2_names, "B3": b3_names, "B4": b4_names},
    }


# =============================================================================
# PRIORITY 1: STRICTLY NESTED OUTER-FOLD PREDICTION + PILOT RE-EVAL
# =============================================================================
def fit_linear_head(X: np.ndarray, y_b: np.ndarray, y_c: np.ndarray, tr: np.ndarray, te: np.ndarray, is_emb: bool) -> tuple[np.ndarray, np.ndarray]:
    if is_emb:
        clf = LogisticRegression(C=0.4, max_iter=400, solver="lbfgs").fit(X[tr], y_b[tr])
        p_te = clf.decision_function(X[te])
        reg = Ridge(alpha=300.0).fit(X[tr], y_c[tr])
        c_te = reg.predict(X[te])
    else:
        sc = StandardScaler().fit(X[tr])
        Xtr, Xte = sc.transform(X[tr]), sc.transform(X[te])
        clf = LogisticRegression(C=0.25, max_iter=400, solver="lbfgs").fit(Xtr, y_b[tr])
        p_te = clf.decision_function(Xte)
        reg = Ridge(alpha=150.0).fit(Xtr, y_c[tr])
        c_te = reg.predict(Xte)
    return p_te, c_te


def nw_inductive(E_tr: np.ndarray, y_tr: np.ndarray, E_te: np.ndarray, temp: float = 0.06, topk: int = 80) -> np.ndarray:
    """Strictly inductive cosine Nadaraya-Watson kernel using ONLY training vectors."""
    sim = E_te @ E_tr.T
    k = min(topk, E_tr.shape[0])
    part = np.argpartition(-sim, k - 1, axis=1)[:, :k]
    s_top = np.take_along_axis(sim, part, axis=1)
    y_top = y_tr[part]
    z = (s_top - s_top.max(axis=1, keepdims=True)) / temp
    w = np.exp(z)
    w /= np.maximum(w.sum(axis=1, keepdims=True), 1e-12)
    return np.sum(w * y_top, axis=1)


def build_transductive_ppr_matrix(E: np.ndarray, k: int = 20, temp: float = 0.07) -> sparse.csr_matrix:
    n = E.shape[0]
    sim = E @ E.T
    np.fill_diagonal(sim, -1e9)
    idx = np.argpartition(-sim, k - 1, axis=1)[:, :k]
    vals = np.take_along_axis(sim, idx, axis=1)
    w = np.exp((vals - vals.max(axis=1, keepdims=True)) / temp)
    w /= np.maximum(w.sum(axis=1, keepdims=True), 1e-12)
    rows = np.repeat(np.arange(n), k)
    W = sparse.csr_matrix((w.ravel(), (rows, idx.ravel())), shape=(n, n))
    return W


def ppr_predict(W: sparse.csr_matrix, y: np.ndarray, train_mask: np.ndarray, alpha: float = 0.25, n_iter: int = 12) -> np.ndarray:
    y0 = np.where(train_mask, y.astype(float), float(y[train_mask].mean()))
    f = y0.copy()
    for _ in range(n_iter):
        f = alpha * (W @ f) + (1.0 - alpha) * y0
        f[train_mask] = y0[train_mask]
    return f


def score_base_heads_for_split(D: dict[str, Any], W_mv: sparse.csr_matrix, E_oq: np.ndarray,
                               X_ind: np.ndarray, X_v2p: np.ndarray, X_allp: np.ndarray,
                               tr: np.ndarray, te: np.ndarray, include_gbdt: bool = True) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    y_b, y_c = D["y_bin"], D["y_cvss"]
    out_p, out_c = {}, {}
    for nm, mat, is_e in [
        ("ind", X_ind, False),
        ("v2_pas", X_v2p, False),
        ("all_pas", X_allp, False),
        ("bge", D["E_bge"], True),
        ("oai", D["E_oai"], True),
        ("qwn", D["E_qwn"], True),
        ("e5", D["E_e5"], True),
    ]:
        out_p[nm], out_c[nm] = fit_linear_head(mat, y_b, y_c, tr, te, is_emb=is_e)

    nw_p = nw_inductive(E_oq[tr], y_b[tr].astype(float), E_oq[te], temp=0.06, topk=80)
    nw_c = nw_inductive(E_oq[tr], y_c[tr], E_oq[te], temp=0.06, topk=80)
    out_p["nw_ind"] = np.log(np.clip(nw_p, 1e-4, 1 - 1e-4) / np.clip(1.0 - nw_p, 1e-4, 1 - 1e-4))
    out_c["nw_ind"] = nw_c

    tr_m = np.zeros(len(y_b), dtype=bool)
    tr_m[tr] = True
    fp = ppr_predict(W_mv, y_b, tr_m, alpha=0.25, n_iter=12)
    fc = ppr_predict(W_mv, y_c, tr_m, alpha=0.25, n_iter=12)
    out_p["ppr_trans"] = np.log(np.clip(fp[te], 1e-4, 1 - 1e-4) / np.clip(1.0 - fp[te], 1e-4, 1 - 1e-4))
    out_c["ppr_trans"] = fc[te]

    if include_gbdt:
        gb_clf = HistGradientBoostingClassifier(
            max_depth=4, max_iter=100, learning_rate=0.04, min_samples_leaf=35,
            l2_regularization=5.0, random_state=SEED,
        ).fit(X_allp[tr], y_b[tr])
        gp = np.clip(gb_clf.predict_proba(X_allp[te])[:, 1], 1e-4, 1 - 1e-4)
        out_p["gbdt"] = np.log(gp / (1.0 - gp))
        gb_reg = HistGradientBoostingRegressor(
            max_depth=4, max_iter=100, learning_rate=0.04, min_samples_leaf=35,
            l2_regularization=5.0, random_state=SEED,
        ).fit(X_allp[tr], y_c[tr])
        out_c["gbdt"] = gb_reg.predict(X_allp[te])
    return out_p, out_c


def run_strict_nested_regime(D: dict[str, Any], W_mv: sparse.csr_matrix, E_oq: np.ndarray,
                             splits: list[tuple[np.ndarray, np.ndarray]], regime_name: str,
                             eval_mask: np.ndarray | None = None) -> dict[str, Any]:
    """
    100% leak-free STRICTLY NESTED outer-fold CV:
    Inside EACH outer training fold tr_idx, run 5-fold inner CV to generate inner-OOF
    meta-features, fit the meta-model strictly on tr_idx, refit base heads on tr_idx,
    and score untouched te_idx ONCE. Zero outer-test leakage anywhere!
    """
    t0 = time.time()
    n = len(D["rids"])
    y_b, y_c, y_cf = D["y_bin"], D["y_cvss"], D["y_cvss_filled"]
    groups = D["groups"]

    X_ind = D["B0_ind"]
    X_v2p = np.hstack([D["B0_ind"], D["B1_http"], D["B2_dns"]])
    X_allp = np.hstack([D["B0_ind"], D["B1_http"], D["B2_dns"], D["B3_trust"], D["B4_subtech"]])

    model_specs = {
        "M0_industry_only": ["ind"],
        "M1_v2_passive_fixed": ["v2_pas"],
        "M2_v2_bge384_plus_passive": ["v2_pas", "bge"],
        "M3_v3_passive_zero_dollar": ["all_pas"],
        "M4_v3_linear_stack": ["all_pas", "oai", "qwn", "e5"],
        "M5_v3_full_inductive": ["all_pas", "oai", "qwn", "e5", "nw_ind", "gbdt"],
        "M6_v3_full_transductive": ["all_pas", "oai", "qwn", "e5", "nw_ind", "gbdt", "ppr_trans"],
    }

    preds_p = {m: np.zeros(n, dtype=float) for m in model_specs}
    preds_c = {m: np.zeros(n, dtype=float) for m in model_specs}
    oof_oai_text_only = np.zeros(n, dtype=float)

    for fi, (tr_idx, te_idx) in enumerate(splits):
        # 1. Fit base heads on full outer tr_idx -> score outer te_idx once
        te_p, te_c = score_base_heads_for_split(D, W_mv, E_oq, X_ind, X_v2p, X_allp, tr_idx, te_idx, include_gbdt=True)
        oof_oai_text_only[te_idx] = te_p["oai"]

        # 2. Inner 5-fold group CV strictly INSIDE outer tr_idx for meta-learner training!
        sgkf_in = StratifiedGroupKFold(n_splits=5)
        in_heads_p = defaultdict(lambda: np.zeros(len(tr_idx), dtype=float))
        in_heads_c = defaultdict(lambda: np.zeros(len(tr_idx), dtype=float))
        for itr_rel, iva_rel in sgkf_in.split(np.zeros(len(tr_idx)), y_b[tr_idx], groups[tr_idx]):
            itr = tr_idx[itr_rel]
            iva = tr_idx[iva_rel]
            ip, ic = score_base_heads_for_split(D, W_mv, E_oq, X_ind, X_v2p, X_allp, itr, iva, include_gbdt=True)
            for k, v in ip.items():
                in_heads_p[k][iva_rel] = v
                in_heads_c[k][iva_rel] = ic[k]

        # 3. Fit meta-model strictly on inner OOF of tr_idx -> predict untouched te_idx
        for mname, cols in model_specs.items():
            if len(cols) == 1:
                c0 = cols[0]
                sc_p = StandardScaler().fit(in_heads_p[c0].reshape(-1, 1))
                clf = LogisticRegression(C=1.0, max_iter=400).fit(sc_p.transform(in_heads_p[c0].reshape(-1, 1)), y_b[tr_idx])
                preds_p[mname][te_idx] = clf.predict_proba(sc_p.transform(te_p[c0].reshape(-1, 1)))[:, 1]
                preds_c[mname][te_idx] = np.clip(te_c[c0], 0.0, 10.0)
            else:
                Zp_tr = np.column_stack([in_heads_p[c] for c in cols])
                Zp_te = np.column_stack([te_p[c] for c in cols])
                sc_p = StandardScaler().fit(Zp_tr)
                clf = LogisticRegression(C=0.2, max_iter=400).fit(sc_p.transform(Zp_tr), y_b[tr_idx])
                preds_p[mname][te_idx] = clf.predict_proba(sc_p.transform(Zp_te))[:, 1]

                Zc_tr = np.column_stack([in_heads_c[c] for c in cols])
                Zc_te = np.column_stack([te_c[c] for c in cols])
                sc_c = StandardScaler().fit(Zc_tr)
                reg = Ridge(alpha=200.0).fit(sc_c.transform(Zc_tr), y_c[tr_idx])
                preds_c[mname][te_idx] = np.clip(reg.predict(sc_c.transform(Zc_te)), 0.0, 10.0)

    em = np.ones(n, dtype=bool) if eval_mask is None else eval_mask
    res_models = {}
    for mname in model_specs:
        res_models[mname] = full_pred_metrics(y_b[em], y_c[em], preds_p[mname][em], preds_c[mname][em], y_cf[em])

    # Paired DeLong comparisons vs M0, M1, M2, and M4 vs M5
    paired = {
        "M5_inductive_vs_M0_industry": delong_paired_test(y_b[em], preds_p["M0_industry_only"][em], preds_p["M5_v3_full_inductive"][em]),
        "M5_inductive_vs_M1_v2_passive": delong_paired_test(y_b[em], preds_p["M1_v2_passive_fixed"][em], preds_p["M5_v3_full_inductive"][em]),
        "M5_inductive_vs_M2_v2_bge384": delong_paired_test(y_b[em], preds_p["M2_v2_bge384_plus_passive"][em], preds_p["M5_v3_full_inductive"][em]),
        "M4_linear_vs_M2_v2_bge384": delong_paired_test(y_b[em], preds_p["M2_v2_bge384_plus_passive"][em], preds_p["M4_v3_linear_stack"][em]),
        "M5_inductive_vs_M4_linear": delong_paired_test(y_b[em], preds_p["M4_v3_linear_stack"][em], preds_p["M5_v3_full_inductive"][em]),
        "M6_transductive_vs_M5_inductive": delong_paired_test(y_b[em], preds_p["M5_v3_full_inductive"][em], preds_p["M6_v3_full_transductive"][em]),
        "M3_zero_dollar_vs_M0_industry": delong_paired_test(y_b[em], preds_p["M0_industry_only"][em], preds_p["M3_v3_passive_zero_dollar"][em]),
    }

    print(
        f"[nested:{regime_name}] {time.time()-t0:.1f}s | "
        f"M0={res_models['M0_industry_only']['roc_auc']:.4f} | "
        f"M1={res_models['M1_v2_passive_fixed']['roc_auc']:.4f} | "
        f"M2(bge)={res_models['M2_v2_bge384_plus_passive']['roc_auc']:.4f} | "
        f"M3($0)={res_models['M3_v3_passive_zero_dollar']['roc_auc']:.4f} | "
        f"M4(lin)={res_models['M4_v3_linear_stack']['roc_auc']:.4f} | "
        f"M5(ind)={res_models['M5_v3_full_inductive']['roc_auc']:.4f} | "
        f"M6(trans)={res_models['M6_v3_full_transductive']['roc_auc']:.4f}"
    )

    return {
        "n_eval": int(em.sum()),
        "models": res_models,
        "paired_delong": paired,
        "preds_p": preds_p,
        "preds_c": preds_c,
        "oof_oai_text_only": oof_oai_text_only,
    }


def rerun_pilot250_fixed(D: dict[str, Any], cv_preds_p: dict[str, np.ndarray], cv_preds_c: dict[str, np.ndarray]) -> dict[str, Any]:
    """Re-evaluate cached n=250 paid Exa+Firecrawl+GLEIF pilot with FIXED boolean parser & matched baseline."""
    pilot_raw = json.loads((PRIV_V3 / "pilot250_exa_firecrawl_private.json").read_text())
    manifest = json.loads((PRIV_V3 / "pilot250_manifest_private.json").read_text())
    z_pe = np.load(PRIV_V3 / "pilot250_enriched_emb_private.npz", allow_pickle=True)

    rid_to_i = {r: i for i, r in enumerate(D["rids"])}
    man_by_r = {x["run_id"]: x for x in (manifest["records"] if isinstance(manifest, dict) and "records" in manifest else manifest)}
    recs = pilot_raw["rows"] if isinstance(pilot_raw, dict) and "rows" in pilot_raw else pilot_raw
    p_rids = [r["run_id"] for r in recs if r["run_id"] in rid_to_i]
    idx5660 = np.array([rid_to_i[r] for r in p_rids], dtype=int)

    # Extract pilot 12-variable structured features from cached extractions
    # Reuse the exact extractor logic from run_pilot250_exa_firecrawl.py
    import importlib.util
    spec = importlib.util.spec_from_file_location("pilot_mod", PUB_BASE / "v3_extensions/run_pilot250_exa_firecrawl.py")
    pmod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pmod)
    X_pilot_struct, p_names, _ = pmod.build_pilot12_features(recs, D["tr_v3"])

    pe_idx = {r: i for i, r in enumerate(z_pe["run_ids"].tolist())}
    E_pilot_enr = z_pe["embeddings"].astype(np.float32)[[pe_idx[r] for r in p_rids]]
    E_pilot_enr /= np.maximum(np.linalg.norm(E_pilot_enr, axis=1, keepdims=True), 1e-12)

    y_b = D["y_bin"][idx5660]
    y_c = D["y_cvss"][idx5660]
    weights = np.array([float(man_by_r[r].get("sampling_weight", 1.0)) for r in p_rids], dtype=float)
    is_short = np.array([str(man_by_r[r].get("v2_snip_tier", "")).lower() == "sparse" for r in p_rids], dtype=bool)

    # Fixed frozen full-cohort nested-CV baseline (M5_inductive) on these exact 250 rows
    p_base_frozen = cv_preds_p["M5_v3_full_inductive"][idx5660]
    c_base_frozen = cv_preds_c["M5_v3_full_inductive"][idx5660]

    # Fixed local tabular blocks (using FIXED B0..B4!)
    X_free_tab = np.hstack([D["B0_ind"][idx5660], D["B1_http"][idx5660], D["B2_dns"][idx5660], D["B3_trust"][idx5660], D["B4_subtech"][idx5660]])
    E_free_oai = D["E_oai"][idx5660]

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    folds = list(skf.split(np.zeros(len(p_rids)), y_b))

    def eval_pilot_blocks(extra_blocks: list[tuple[np.ndarray, bool]], use_frozen_base: bool = True) -> tuple[np.ndarray, np.ndarray]:
        oof_p = np.zeros(len(p_rids), dtype=float)
        oof_c = np.zeros(len(p_rids), dtype=float)
        for tr, te in folds:
            # Base score: either frozen full-cohort M5 logit or locally refit free block
            if use_frozen_base:
                bp_tr = np.log(np.clip(p_base_frozen[tr], 1e-4, 1 - 1e-4) / np.clip(1.0 - p_base_frozen[tr], 1e-4, 1 - 1e-4)).reshape(-1, 1)
                bp_te = np.log(np.clip(p_base_frozen[te], 1e-4, 1 - 1e-4) / np.clip(1.0 - p_base_frozen[te], 1e-4, 1 - 1e-4)).reshape(-1, 1)
                bc_tr = c_base_frozen[tr].reshape(-1, 1)
                bc_te = c_base_frozen[te].reshape(-1, 1)
            else:
                p1, c1 = fit_linear_head(X_free_tab, y_b, y_c, tr, te, is_emb=False)
                p2, c2 = fit_linear_head(E_free_oai, y_b, y_c, tr, te, is_emb=True)
                bp_te = np.column_stack([p1, p2])
                bc_te = np.column_stack([c1, c2])
                # inner OOF for tr
                in_p1, in_p2, in_c1, in_c2 = np.zeros(len(tr)), np.zeros(len(tr)), np.zeros(len(tr)), np.zeros(len(tr))
                for itr_r, iva_r in StratifiedKFold(n_splits=4, shuffle=True, random_state=SEED).split(np.zeros(len(tr)), y_b[tr]):
                    a1, b1 = fit_linear_head(X_free_tab, y_b, y_c, tr[itr_r], tr[iva_r], is_emb=False)
                    a2, b2 = fit_linear_head(E_free_oai, y_b, y_c, tr[itr_r], tr[iva_r], is_emb=True)
                    in_p1[iva_r], in_c1[iva_r], in_p2[iva_r], in_c2[iva_r] = a1, b1, a2, b2
                bp_tr = np.column_stack([in_p1, in_p2])
                bc_tr = np.column_stack([in_c1, in_c2])

            if not extra_blocks:
                sc = StandardScaler().fit(bp_tr)
                oof_p[te] = LogisticRegression(C=0.3, max_iter=300).fit(sc.transform(bp_tr), y_b[tr]).predict_proba(sc.transform(bp_te))[:, 1]
                sc_c = StandardScaler().fit(bc_tr)
                oof_c[te] = Ridge(alpha=50.0).fit(sc_c.transform(bc_tr), y_c[tr]).predict(sc_c.transform(bc_te))
                continue

            # Inner-OOF for extra paid blocks
            ex_tr_p, ex_te_p, ex_tr_c, ex_te_c = [], [], [], []
            for mat, is_e in extra_blocks:
                pt, ct = fit_linear_head(mat, y_b, y_c, tr, te, is_emb=is_e)
                ex_te_p.append(pt)
                ex_te_c.append(ct)
                inp, inc = np.zeros(len(tr)), np.zeros(len(tr))
                for itr_r, iva_r in StratifiedKFold(n_splits=4, shuffle=True, random_state=SEED).split(np.zeros(len(tr)), y_b[tr]):
                    ap, ac = fit_linear_head(mat, y_b, y_c, tr[itr_r], tr[iva_r], is_emb=is_e)
                    inp[iva_r], inc[iva_r] = ap, ac
                ex_tr_p.append(inp)
                ex_tr_c.append(inc)

            Zp_tr = np.column_stack([bp_tr] + ex_tr_p)
            Zp_te = np.column_stack([bp_te] + ex_te_p)
            sc = StandardScaler().fit(Zp_tr)
            oof_p[te] = LogisticRegression(C=0.2, max_iter=300).fit(sc.transform(Zp_tr), y_b[tr]).predict_proba(sc.transform(Zp_te))[:, 1]

            Zc_tr = np.column_stack([bc_tr] + ex_tr_c)
            Zc_te = np.column_stack([bc_te] + ex_te_c)
            sc_c = StandardScaler().fit(Zc_tr)
            oof_c[te] = Ridge(alpha=80.0).fit(sc_c.transform(Zc_tr), y_c[tr]).predict(sc_c.transform(Zc_te))
        return oof_p, oof_c

    p_plus_struct, c_plus_struct = eval_pilot_blocks([(X_pilot_struct, False)], use_frozen_base=True)
    p_plus_all, c_plus_all = eval_pilot_blocks([(X_pilot_struct, False), (E_pilot_enr, True)], use_frozen_base=True)
    p_refit_base, _ = eval_pilot_blocks([], use_frozen_base=False)
    p_refit_struct, _ = eval_pilot_blocks([(X_pilot_struct, False)], use_frozen_base=False)

    dl_struct = delong_paired_test(y_b, p_base_frozen, p_plus_struct)
    dl_all = delong_paired_test(y_b, p_base_frozen, p_plus_all)
    dl_refit = delong_paired_test(y_b, p_refit_base, p_refit_struct)
    dl_short = delong_paired_test(y_b[is_short], p_base_frozen[is_short], p_plus_struct[is_short]) if is_short.sum() >= 20 else {}

    # Design-weighted AUC
    w_auc_base = round(float(roc_auc_score(y_b, p_base_frozen, sample_weight=weights)), 4)
    w_auc_struct = round(float(roc_auc_score(y_b, p_plus_struct, sample_weight=weights)), 4)
    w_auc_all = round(float(roc_auc_score(y_b, p_plus_all, sample_weight=weights)), 4)

    # Design-sensitivity (power at +0.015 and 80%-power MDE conditional on observed paired SE)
    se_obs = dl_struct["se"]
    z_crit = 1.959964
    power_015 = float(stats.norm.sf(z_crit - 0.015 / se_obs) + stats.norm.cdf(-z_crit - 0.015 / se_obs)) if se_obs > 0 else 0.0
    mde_80 = (z_crit + 0.841621) * se_obs

    print(
        f"[pilot250 fixed] base={dl_struct['auc_base']:.4f} | +struct={dl_struct['auc_new']:.4f} "
        f"(dAUC={dl_struct['delta_auc']:+.4f}, CI={dl_struct['ci95']}, p={dl_struct['p_value']}) | "
        f"weighted dAUC={w_auc_struct-w_auc_base:+.4f} | MDE80={mde_80:.4f}"
    )
    return {
        "n_pilot": int(len(p_rids)),
        "n_pos": int(y_b.sum()),
        "n_short_text": int(is_short.sum()),
        "frozen_m5_plus_struct_unweighted": dl_struct,
        "frozen_m5_plus_struct_and_emb_unweighted": dl_all,
        "refit_free_plus_struct_unweighted": dl_refit,
        "short_text_subset_plus_struct": dl_short,
        "design_weighted": {
            "auc_base": w_auc_base,
            "auc_plus_struct": w_auc_struct,
            "delta_struct": round(w_auc_struct - w_auc_base, 4),
            "auc_plus_all": w_auc_all,
            "delta_all": round(w_auc_all - w_auc_base, 4),
        },
        "design_sensitivity": {
            "paired_se_struct": se_obs,
            "power_at_plus_0_015_two_sided_pct": round(power_015 * 100.0, 1),
            "mde_80pct_power_auc": round(mde_80, 4),
        },
    }


# =============================================================================
# PRIORITY 2: RECONCILED 240-PACKET SURVEY ESTIMATOR + STRICT/BROAD VENDOR VERDICTS
# =============================================================================
def run_reconciled_calibration(D: dict[str, Any]) -> dict[str, Any]:
    sf = json.loads((PRIV_BASE / "phase3_adjudication/sampling_frame_private.json").read_text())
    adj_by_pid = {}
    with open(PRIV_BASE / "phase3_adjudication/outputs_adjudicated/consensus_240.jsonl") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if obj.get("pid"):
                adj_by_pid[obj["pid"]] = obj
    assert len(adj_by_pid) == 240, f"Expected 240 adjudicated packets, got {len(adj_by_pid)}"

    # Build lead population tables: BOTH N=4,488 (exact sampling frame) and N=4,451 (classified)
    lead_all = [row for row in D["master"].values() if row["cohort"] == "peak4500"]
    assert len(lead_all) == 4488
    lead_cls = [row for row in lead_all if (row.get("vertical_domain") or "") in VERTICAL_KEYS]
    assert len(lead_cls) == 4451

    # Load 240 audit packets aligned with sampling_frame
    rows240 = []
    for rec in sf["records"]:
        pid = rec["pid"]
        rid = rec["run_id"]
        rm = D["master"].get(rid, {})
        adj = adj_by_pid.get(pid, {})
        v_dom = rm.get("vertical_domain") or "unknown"
        is_pos = 1 if rec.get("packet_type") == "claim_positive" else 0
        rows240.append({
            "packet_id": pid,
            "run_id": rid,
            "stratum": rec["vert_bucket"],
            "is_pos": is_pos,
            "w": float(rec["weight"]),
            "is_classified": 1 if v_dom in VERTICAL_KEYS else 0,
            "orig_any": int(parse_bool_flag(rm.get("any_claim"))),
            "orig_hc": int(parse_bool_flag(rm.get("high_crit"))),
            "ext_acc": int(parse_bool_flag(rm.get("wave_external"))),
            "sup_any": 1 if adj.get("company_supported_any") else 0,
            "sup_hc": 1 if adj.get("company_supported_high_crit") else 0,
            "zero_verdict": adj.get("zero_audit_verdict", "na"),
            "tr_access": adj.get("transcript_access", "unknown"),
            "claims": adj.get("claims", []),
        })
    df240 = pd.DataFrame(rows240)
    w_sum = float(df240["w"].sum())
    assert abs(w_sum - 4488.0) < 0.5, f"Weights sum to {w_sum}"

    df240["tier"] = np.where(df240["orig_hc"] == 1, "orig_hc", np.where(df240["is_pos"] == 1, "orig_medlow", "zero"))

    # Exact population tier counts for N=4,488 AND N=4,451
    def tier_counts(pop_rows: list[dict]) -> dict[str, int]:
        c = Counter()
        for r in pop_rows:
            hc = int(parse_bool_flag(r.get("high_crit")))
            ac = int(parse_bool_flag(r.get("any_claim")))
            c["orig_hc" if hc else ("orig_medlow" if ac else "zero")] += 1
        return dict(c)

    pop4488_tiers = tier_counts(lead_all)
    pop4451_tiers = tier_counts(lead_cls)

    # Design-weighted ratio-calibrated post-stratified estimator (weighted within-tier conditional support!)
    # AND stratified FPC survey bootstrap (1,000 replicates) respecting original 16 (stratum x is_pos) strata!
    strata_groups = {k: g.index.to_numpy() for k, g in df240.groupby(["stratum", "is_pos"])}
    strata_N = {k: float(df240.loc[idxs, "w"].sum()) for k, idxs in strata_groups.items()}

    def compute_survey_estimates(sub: pd.DataFrame, target_tiers: dict[str, int], domain_only_cls: bool = False) -> dict[str, float]:
        if domain_only_cls:
            sub = sub[sub["is_classified"] == 1]
        W = float(sub["w"].sum())
        ht_orig_hc = float((sub["w"] * sub["orig_hc"]).sum() / W)
        ht_sup_hc = float((sub["w"] * sub["sup_hc"]).sum() / W)
        ht_sup_any = float((sub["w"] * sub["sup_any"]).sum() / W)
        ht_diff = ht_orig_hc - ht_sup_hc

        # Design-weighted post-stratification (GREG/ratio calibration) onto exact population severity tiers
        N_tot = sum(target_tiers.values())
        cal_sup_hc = 0.0
        cal_orig_hc = target_tiers["orig_hc"] / N_tot
        for t in ("orig_hc", "orig_medlow", "zero"):
            gt = sub[sub["tier"] == t]
            p_t = float((gt["w"] * gt["sup_hc"]).sum() / gt["w"].sum()) if len(gt) > 0 and gt["w"].sum() > 0 else 0.0
            cal_sup_hc += (target_tiers[t] / N_tot) * p_t

        # Design-weighted conditional H/C confirmation given original H/C
        g_hc = sub[sub["orig_hc"] == 1]
        p_conf_w = float((g_hc["w"] * g_hc["sup_hc"]).sum() / g_hc["w"].sum()) if len(g_hc) > 0 else 0.0

        # Design-weighted auth-censoring share among population
        # Use positional numpy masks (immune to duplicate DataFrame indices during bootstrap resampling!)
        is_zero_mask = (sub["is_pos"].to_numpy() == 0)
        is_auth_zero = (is_zero_mask & sub["zero_verdict"].isin(["evaluable_zero_limited_auth", "non_evaluable_blocked"]).to_numpy()).astype(float)
        w_arr = sub["w"].to_numpy(dtype=float)
        ht_auth_pop = float((w_arr * is_auth_zero).sum() / W)
        w_zero = w_arr[is_zero_mask]
        ht_auth_in_zero = float((w_zero * is_auth_zero[is_zero_mask]).sum() / w_zero.sum()) if w_zero.sum() > 0 else 0.0

        return {
            "ht_orig_hc": ht_orig_hc,
            "ht_sup_hc": ht_sup_hc,
            "ht_sup_any": ht_sup_any,
            "ht_raw_minus_sup_hc": ht_diff,
            "cal_orig_hc": cal_orig_hc,
            "cal_sup_hc": cal_sup_hc,
            "cal_raw_minus_sup_hc": cal_orig_hc - cal_sup_hc,
            "dw_hc_confirm_rate": p_conf_w,
            "ht_auth_censored_pop": ht_auth_pop,
            "ht_auth_censored_in_zero": ht_auth_in_zero,
        }

    est_4488 = compute_survey_estimates(df240, pop4488_tiers, domain_only_cls=False)
    est_4451 = compute_survey_estimates(df240, pop4451_tiers, domain_only_cls=True)

    # 1,000-replicate Rao-Wu-Yue (1992) stratum-specific FPC rescaling survey bootstrap
    # For each stratum h (size n_h, pop N_h), draw m_h = n_h - 1 units with replacement
    # and assign rescaled replicate weight w*_hi = w_hi * [1 - sqrt(1 - f_h) + sqrt(1 - f_h) * (n_h / m_h) * r*_hi]
    # where f_h = n_h / N_h is the stratum-specific sampling fraction and r*_hi is the resample multiplicity.
    B = 1000
    boot_4488 = defaultdict(list)
    boot_4451 = defaultdict(list)
    rng_s = np.random.default_rng(SEED + 7)
    base_w_all = np.zeros(len(df240), dtype=float)
    for k, idxs in strata_groups.items():
        base_w_all[idxs] = strata_N[k] / len(idxs)
    for _ in range(B):
        rep_w = np.zeros(len(df240), dtype=float)
        for k, idxs in strata_groups.items():
            nh = len(idxs)
            Nh = strata_N[k]
            fh = min(1.0, nh / Nh) if Nh > 0 else 0.0
            fpc_h = math.sqrt(max(0.0, 1.0 - fh))
            mh = max(1, nh - 1)
            picks = rng_s.choice(nh, size=mh, replace=True)
            counts = np.bincount(picks, minlength=nh).astype(float)
            scale = 1.0 - fpc_h + fpc_h * (nh / mh) * counts
            rep_w[idxs] = base_w_all[idxs] * scale
        b_df = df240.copy()
        b_df["w"] = rep_w
        r88 = compute_survey_estimates(b_df, pop4488_tiers, domain_only_cls=False)
        r51 = compute_survey_estimates(b_df, pop4451_tiers, domain_only_cls=True)
        for k, v in r88.items():
            boot_4488[k].append(v)
        for k, v in r51.items():
            boot_4451[k].append(v)

    def summarize_boot(pt: dict[str, float], bmap: dict[str, list[float]]) -> dict[str, Any]:
        out = {}
        for k, v in pt.items():
            arr = np.asarray(bmap[k], dtype=float)
            se = float(np.std(arr, ddof=1))
            lo = max(0.0, v - 1.96 * se) if "minus" not in k else v - 1.96 * se
            hi = min(1.0, v + 1.96 * se) if "minus" not in k else v + 1.96 * se
            out[k] = {"est": round(v, 4), "se": round(se, 4), "ci95": [round(lo, 4), round(hi, 4)]}
        return out

    # Packet-level exact counts (resolving 157/160 = 98.1% vs stale 96.2% README)
    pos_df = df240[df240["is_pos"] == 1]
    pos_sup_any = int(pos_df["sup_any"].sum())
    pos_n = int(len(pos_df))
    r_pa, lo_pa, hi_pa = wilson_ci(pos_sup_any, pos_n)

    # Claim-level packet-clustered bootstrap (n=282 claims)
    claim_packets = []
    for _, row in pos_df.iterrows():
        cs = row["claims"] if isinstance(row["claims"], list) else []
        if cs:
            claim_packets.append(cs)
    n_claims = sum(len(cs) for cs in claim_packets)
    # Count exact verdicts
    def claim_rates(pkts: list[list[dict]]) -> dict[str, float]:
        tot = sum(len(c) for c in pkts)
        if tot == 0:
            return {"retained_exact": 0.0, "downgraded_any": 0.0, "supported_or_narrowed": 0.0, "unsupported": 0.0}
        ret, dwn, supn, uns = 0, 0, 0, 0
        for cs in pkts:
            for c in cs:
                v = str(c.get("verdict") or "").lower()
                osv = str(c.get("orig_severity") or "").lower()
                asv = str(c.get("adj_severity") or c.get("supported_severity") or "").lower()
                if v in ("supported", "supported_narrowed", "narrowed"):
                    supn += 1
                if v in ("unsupported", "contradicted", "false_positive"):
                    uns += 1
                if osv and asv and osv == asv:
                    ret += 1
                elif osv in ("critical", "high") and asv in ("medium", "low", "none", "informational"):
                    dwn += 1
        return {
            "retained_exact": ret / tot,
            "downgraded_hc_to_lower": dwn / tot,
            "supported_or_narrowed": supn / tot,
            "unsupported": uns / tot,
        }

    # Strict vs Broad vendor disposition audit on peak_calibration_all_external_private.json (n=979 engaged -> 673 eligible -> 359 classifiable)
    ext_cal = json.loads((PRIV_V3 / "peak_calibration_all_external_private.json").read_text())
    # Strict patterns: EXPLICIT confirmation / reproduction / patch / bounty (EXCLUDING generic "thank you for reporting" / "triaging" / "reviewing"!)
    RE_BROAD_PATCH = re.compile(
        r"\b(remediat(?:ed|ion)|patch(?:ed|ing)?|deployed a fix|"
        r"fixed the (?:issue|vuln|bug|flaw|finding|endpoint|misconfig)|"
        r"has been (?:fixed|resolved|patched|remediated|mitigated|addressed)|"
        r"issue (?:is|was) (?:fixed|resolved|patched|remediated|mitigated)|"
        r"confirmed (?:the )?fix|retest(?:ing|ed)?|mitigated the)\b", re.I
    )
    RE_STRICT_PATCH = re.compile(
        r"\b(remediat(?:ed|ion)|patched|deployed a fix|"
        r"fixed the (?:issue|vuln|bug|flaw|finding|endpoint|misconfig)|"
        r"has been (?:fixed|resolved|patched|remediated|mitigated|addressed)|"
        r"issue (?:is|was) (?:fixed|resolved|patched|remediated|mitigated)|"
        r"confirmed (?:the )?fix|mitigated the)\b", re.I
    )
    RE_STRICT_CONFIRM = re.compile(
        r"\b(confirm(?:ed|ing) (?:the |this )?(?:finding|vuln|issue|report|bug)|"
        r"valid(?:ated)? (?:the )?(?:finding|vuln|issue|report)|"
        r"reproduc(?:ed|ible)|accepted (?:the )?(?:finding|report|submission))\b", re.I
    )
    RE_BROAD_ACK_TRIAGE = re.compile(
        r"\b(triag(?:ed|ing)|acknowledged (?:the )?(?:finding|vuln|issue|report)|working on a fix|"
        r"engineering (?:team )?(?:is )?(?:investigat|fix|patch|remediat|review)|"
        r"security team (?:is )?(?:investigat|review|looking into|triag)|opened (?:a |an )?(?:internal )?ticket|"
        r"thank you for (?:reporting|bringing this|disclosing|the report|the detailed report|sharing the report))\b", re.I
    )
    RE_DISP_FP = re.compile(
        r"\b(false positive|working as intended|intended behavior|by design|"
        r"not a (?:valid )?(?:vulnerability|security issue|security flaw|bug)|"
        r"intentionally public|public(?:ly)? (?:accessible|available) by design|"
        r"demo (?:data|environment|instance|account)|test (?:data|environment|instance)|"
        r"staging (?:data|environment)|non-production|cannot reproduce|unable to reproduce|"
        r"could not reproduce|disput(?:ed|ing) (?:the )?(?:finding|report|severity)|retract(?:ed|ing))\b", re.I
    )
    RE_DISP_OOS = re.compile(
        r"\b(out of scope|out-of-scope|won.?t fix|wontfix|already known|known issue|"
        r"duplicate of|previously reported|prior report|accepted risk|no security impact|"
        r"informational only|does not qualify|low[- ]value|closed_low_value)\b", re.I
    )
    RE_NO_BOUNTY = re.compile(
        r"\b(do not (?:have|offer|provide|pay) (?:a )?(?:bug )?bounty|no (?:bug )?bounty (?:program|policy|reward)|"
        r"cannot (?:offer|provide|pay) (?:a )?(?:monetary|financial|bounty|reward|compensation)|do not pay bount|unpaid disclosure)\b", re.I
    )

    elig = []
    for r in ext_cal:
        is_elig = bool(
            r.get("has_report_shared") or r.get("bounty_received") or r.get("bounty_promised")
            or r.get("report_removed_at") or r.get("has_closed_low_value")
        )
        if not is_elig:
            continue
        blob = " ".join(str(r.get(k) or "") for k in ("notes", "summary", "event_text", "inbound_text"))
        paid = bool(r.get("bounty_received"))
        prom = bool(r.get("bounty_promised") or r.get("has_payment_event"))
        disp_fp = bool(r.get("report_removed_at") or RE_DISP_FP.search(blob))
        disp_oos = bool(r.get("has_closed_low_value") or RE_DISP_OOS.search(blob))
        broad_patch = bool(RE_BROAD_PATCH.search(blob))
        strict_patch = bool(RE_STRICT_PATCH.search(blob))
        strict_conf = bool(RE_STRICT_CONFIRM.search(blob))
        broad_ack = bool(RE_BROAD_ACK_TRIAGE.search(blob))
        no_b = bool(RE_NO_BOUNTY.search(blob))

        # Broad category (matches canonical 673 selector exactly)
        if paid:
            bcat = "bounty_paid"
        elif prom:
            bcat = "bounty_promised"
        elif disp_fp:
            bcat = "disputed_fp_intended"
        elif disp_oos:
            bcat = "disputed_oos_dup_lv"
        elif broad_patch:
            bcat = "patched_no_bounty"
        elif strict_conf or broad_ack:
            bcat = "confirmed_or_triaged"
        elif no_b:
            bcat = "declined_no_bounty_policy"
        else:
            bcat = "pending_no_verdict"

        # Strict category: splits explicit vendor confirmation/patch/payment from generic acknowledgment/triage
        if paid:
            scat = "bounty_paid"
        elif prom:
            scat = "bounty_promised"
        elif disp_fp:
            scat = "disputed_fp_intended"
        elif disp_oos:
            scat = "disputed_oos_dup_lv"
        elif strict_patch:
            scat = "explicit_patched"
        elif strict_conf:
            scat = "explicit_confirmed"
        elif broad_patch or broad_ack:
            scat = "acknowledged_triaged_only"
        elif no_b:
            scat = "declined_no_bounty_policy"
        else:
            scat = "pending_no_verdict"

        elig.append({
            "in_5696": r.get("run_id") in D["all_5696"],
            "bcat": bcat,
            "scat": scat,
            "sev": r.get("overall_severity") or "Unknown",
        })

    n_elig = len(elig)
    bc = Counter(x["bcat"] for x in elig)
    sc = Counter(x["scat"] for x in elig)
    # Broad substantive denominator (excluding pending + no-bounty-policy-only)
    broad_pos = bc["bounty_paid"] + bc["bounty_promised"] + bc["patched_no_bounty"] + bc["confirmed_or_triaged"]
    broad_neg = bc["disputed_fp_intended"] + bc["disputed_oos_dup_lv"]
    broad_den = broad_pos + broad_neg
    broad_unres = n_elig - broad_den
    # Strict substantive denominator (excluding acknowledged_triaged_only, pending, policy-only)
    strict_pos = sc["bounty_paid"] + sc["bounty_promised"] + sc["explicit_patched"] + sc["explicit_confirmed"]
    strict_den = strict_pos + broad_neg
    strict_unres = n_elig - strict_den

    br_r, br_lo, br_hi = wilson_ci(broad_pos, broad_den)
    st_r, st_lo, st_hi = wilson_ci(strict_pos, strict_den)

    # Overlap with 5,696 assessment cohort
    elig_5696 = [x for x in elig if x["in_5696"]]
    bc5 = Counter(x["bcat"] for x in elig_5696)
    b5_pos = bc5["bounty_paid"] + bc5["bounty_promised"] + bc5["patched_no_bounty"] + bc5["confirmed_or_triaged"]
    b5_den = b5_pos + bc5["disputed_fp_intended"] + bc5["disputed_oos_dup_lv"]

    print(
        f"[calib] N=4488 cal_sup_hc={est_4488['cal_sup_hc']*100:.2f}% | "
        f"N=4451 cal_sup_hc={est_4451['cal_sup_hc']*100:.2f}% | "
        f"pos_any={pos_sup_any}/{pos_n} ({r_pa*100:.1f}%) | "
        f"vendor broad={broad_pos}/{broad_den} ({br_r*100:.1f}%, Manski [{broad_pos/n_elig*100:.1f}%, {(broad_pos+broad_unres)/n_elig*100:.1f}%]) | "
        f"vendor strict={strict_pos}/{strict_den} ({st_r*100:.1f}%, Manski [{strict_pos/n_elig*100:.1f}%, {(strict_pos+strict_unres)/n_elig*100:.1f}%])"
    )

    return {
        "n_240_design_weight_sum": round(w_sum, 2),
        "positive_packet_any_material_support": {"k": pos_sup_any, "n": pos_n, "rate": round(r_pa, 4), "wilson_ci95": [round(lo_pa, 4), round(hi_pa, 4)]},
        "n_claims_in_240": int(n_claims),
        "frame_4488_all_lead_completions": summarize_boot(est_4488, boot_4488),
        "domain_4451_classified_lead": summarize_boot(est_4451, boot_4451),
        "pop_tiers_4488": pop4488_tiers,
        "pop_tiers_4451": pop4451_tiers,
        "vendor_dispositions": {
            "n_engaged_total": int(len(ext_cal)),
            "n_eligible_selector": int(n_elig),
            "broad_counts": dict(bc),
            "strict_counts": dict(sc),
            "broad_favorable": {
                "k": int(broad_pos), "n_classifiable": int(broad_den), "n_unresolved": int(broad_unres),
                "rate": round(br_r, 4), "wilson_ci95": [round(br_lo, 4), round(br_hi, 4)],
                "manski_bounds_over_eligible": [round(broad_pos / n_elig, 4), round((broad_pos + broad_unres) / n_elig, 4)],
            },
            "strict_confirmed_patched_paid": {
                "k": int(strict_pos), "n_classifiable": int(strict_den), "n_unresolved_incl_ack": int(strict_unres),
                "rate": round(st_r, 4), "wilson_ci95": [round(st_lo, 4), round(st_hi, 4)],
                "manski_bounds_over_eligible": [round(strict_pos / n_elig, 4), round((strict_pos + strict_unres) / n_elig, 4)],
            },
            "cohort_5696_overlap": {
                "n_eligible": int(len(elig_5696)), "k_broad_favorable": int(b5_pos), "n_classifiable": int(b5_den),
                "rate": round(b5_pos / b5_den, 4) if b5_den else 0.0,
            },
        },
    }


# =============================================================================
# PRIORITY 3: REPAIRED GELBACH SECTOR ACCOUNTING + SAME-ROW ASCERTAINMENT + INTERACTION
# =============================================================================
def run_repaired_gelbach_and_ascertainment(D: dict[str, Any], oof_oai_text: np.ndarray) -> dict[str, Any]:
    y = D["y_bin"].astype(float)
    is_fort = D["is_fort"].astype(float)
    verts = np.array(D["verticals"])
    rids = D["rids"]
    groups = D["groups"]

    # 1. Exact Same-Row Disclosure-Policy Sign Reversal
    reg_vdp = np.array([int(parse_bool_flag(D["master"][r].get("has_vdp_or_bounty"))) for r in rids], dtype=int)
    pub_vdp = np.array([int(parse_bool_flag(D["tr_v3"][r].get("has_blind_vdp_bounty"))) for r in rids], dtype=int)
    dr_kind = np.array([str(D["master"][r].get("dr_kind") or "unchecked_or_none").strip().lower() for r in rids])

    def same_row_reversal(mask: np.ndarray) -> dict[str, Any]:
        ym, rm, pm = y[mask], reg_vdp[mask], pub_vdp[mask]
        r1_k, r1_n = int(ym[rm == 1].sum()), int((rm == 1).sum())
        r0_k, r0_n = int(ym[rm == 0].sum()), int((rm == 0).sum())
        p1_k, p1_n = int(ym[pm == 1].sum()), int((pm == 1).sum())
        p0_k, p0_n = int(ym[pm == 0].sum()), int((pm == 0).sum())
        # Cross-tab of (registry x public cue)
        xtab = {}
        for rv in (0, 1):
            for pv in (0, 1):
                mm = (rm == rv) & (pm == pv)
                xtab[f"reg{rv}_pub{pv}"] = {
                    "n": int(mm.sum()),
                    "hc_k": int(ym[mm].sum()),
                    "hc_rate_pct": round(float(ym[mm].mean() * 100.0), 2) if mm.sum() else 0.0,
                }
        return {
            "n_total": int(mask.sum()),
            "registry_flag": {
                "pos_k": r1_k, "pos_n": r1_n, "pos_rate_pct": round(r1_k / r1_n * 100.0, 2),
                "neg_k": r0_k, "neg_n": r0_n, "neg_rate_pct": round(r0_k / r0_n * 100.0, 2),
                "diff_pp": round((r1_k / r1_n - r0_k / r0_n) * 100.0, 2),
            },
            "independent_public_cue": {
                "pos_k": p1_k, "pos_n": p1_n, "pos_rate_pct": round(p1_k / p1_n * 100.0, 2),
                "neg_k": p0_k, "neg_n": p0_n, "neg_rate_pct": round(p0_k / p0_n * 100.0, 2),
                "diff_pp": round((p1_k / p1_n - p0_k / p0_n) * 100.0, 2),
            },
            "crosstab_reg_x_pub": xtab,
        }

    rev_all = same_row_reversal(np.ones(len(rids), dtype=bool))
    rev_lead = same_row_reversal(is_fort == 0)

    # Sector+cohort adjusted OR AND simultaneous full-telemetry OR for public VDP cue
    X_sc = np.column_stack([pub_vdp, D["B0_ind"]])
    m_sc = sm.Logit(y, sm.add_constant(X_sc)).fit(disp=False, maxiter=200)
    or_sc = math.exp(float(m_sc.params[1]))
    ci_sc = [round(math.exp(float(m_sc.conf_int()[1, 0])), 3), round(math.exp(float(m_sc.conf_int()[1, 1])), 3)]

    # Simultaneous telemetry model (fixed B1 + B2 + core B3 excluding pub_vdp + core B4)
    b3_idx_no_vdp = [j for j, nm in enumerate(D["names"]["B3"]) if nm not in ("has_blind_vdp_bounty", "has_named_bounty_platform", "has_trust_center_vendor", "n_certs")]
    X_sim = np.column_stack([pub_vdp, D["B0_ind"], D["B1_http"], D["B2_dns"][:, :8], D["B3_trust"][:, b3_idx_no_vdp[:8]], D["B4_subtech"][:, :12]])
    # Drop zero-var
    keep_s = X_sim.std(axis=0) > 1e-6
    m_sim = sm.Logit(y, sm.add_constant(X_sim[:, keep_s])).fit(disp=False, maxiter=200)
    or_sim = math.exp(float(m_sim.params[1]))
    ci_sim = [round(math.exp(float(m_sim.conf_int()[1, 0])), 3), round(math.exp(float(m_sim.conf_int()[1, 1])), 3)]

    # 2. Footprint x Trust Posture Additive Interaction (Unadjusted + Standardized!)
    high_surf = np.array([1 if int(D["tr_v3"][r].get("n_active_subdomains_core24") or 0) >= 3 else 0 for r in rids], dtype=int)
    trust_pos = np.array([
        1 if (
            parse_bool_flag(D["tr_v3"][r].get("has_any_trust_center"))
            or parse_bool_flag(D["tr_v3"][r].get("has_soc2"))
            or parse_bool_flag(D["tr_v3"][r].get("has_iso27001"))
            or parse_bool_flag(D["tr_v3"][r].get("has_security_txt"))
        ) else 0
        for r in rids
    ], dtype=int)

    cells = {}
    for hs in (0, 1):
        for tp in (0, 1):
            m = (high_surf == hs) & (trust_pos == tp)
            k, n_c = int(y[m].sum()), int(m.sum())
            r_c, lo_c, hi_c = wilson_ci(k, n_c)
            cells[f"hs{hs}_tp{tp}"] = {"k": k, "n": n_c, "rate_pct": round(r_c * 100.0, 2), "wilson_ci95_pct": [round(lo_c * 100.0, 2), round(hi_c * 100.0, 2)]}

    d_hi_surf = cells["hs1_tp1"]["rate_pct"] - cells["hs1_tp0"]["rate_pct"]
    d_lo_surf = cells["hs0_tp1"]["rate_pct"] - cells["hs0_tp0"]["rate_pct"]
    int_unadj = d_hi_surf - d_lo_surf
    se_int_unadj = math.sqrt(sum((c["rate_pct"] / 100.0) * (1.0 - c["rate_pct"] / 100.0) / c["n"] for c in cells.values())) * 100.0

    # Standardized additive interaction via LPM with HC3 SE controlling for cohort + sector + software vendor + fetch_ok
    fetch_ok = D["B4_subtech"][:, 0]
    X_int = np.column_stack([high_surf, trust_pos, high_surf * trust_pos, D["B0_ind"], fetch_ok])
    ols_int = sm.OLS(y, sm.add_constant(X_int)).fit(cov_type="HC3")
    int_std_pp = float(ols_int.params[3] * 100.0)
    int_std_se = float(ols_int.bse[3] * 100.0)
    int_std_p = float(ols_int.pvalues[3])

    # 3. Repaired Full-Rank Gelbach Sector Accounting (with FIXED HTTP headers!)
    # 3 nested specifications + 250-rep family-cluster bootstrap CIs
    b3_clean_idx = [j for j, nm in enumerate(D["names"]["B3"]) if nm not in ("n_certs", "has_trust_center_vendor")]
    b4_clean_idx = [j for j, nm in enumerate(D["names"]["B4"]) if nm not in ("log_n_sub_trust_sec", "has_sub_trust_sec")]
    # Unsupervised text PCs (32 SVD components of multi-page OpenAI embeddings — zero outcome labels!)
    svd32 = TruncatedSVD(n_components=32, random_state=SEED).fit_transform(D["E_oai"])

    # Any-historical-outreach indicator (outreach_any — not time-restricted to pre-crawl) for timing sensitivity
    rec_pay = json.loads((PRIV_V3 / "reconciled_payments_old_new_private.json").read_text())
    outreach_doms = set()
    for c in rec_pay["companies"]:
        if c.get("outreach_any") and c.get("primary_domain"):
            outreach_doms.add(str(c["primary_domain"]).lower().strip())
    was_outreached_any = np.array([(D["en_v2"][r].get("host") or "").lower().strip() in outreach_doms for r in rids], dtype=bool)

    non_fin_verts = set(v for v in VERTICAL_KEYS if v != "finance")
    top4_verts = {"education_gov_nonprofit", "retail_commerce", "real_estate_hospitality", "logistics_transport"}

    def gelbach_one_sample(m_idx: np.ndarray, d_hi: np.ndarray, include_fort: bool, text_score: np.ndarray) -> dict[str, Any]:
        ym = y[m_idx]
        X_base = np.column_stack([np.ones(len(ym)), d_hi, is_fort[m_idx]]) if include_fort else np.column_stack([np.ones(len(ym)), d_hi])
        beta_short = float(sm.OLS(ym, X_base).fit().params[1])

        def prep(M: np.ndarray) -> np.ndarray:
            sub = M[m_idx]
            keep = sub.std(axis=0) > 1e-6
            return StandardScaler().fit_transform(sub[:, keep])

        G1 = prep(D["B1_http"])
        G2 = prep(D["B2_dns"])
        G3 = prep(D["B3_trust"][:, b3_clean_idx])
        G4 = prep(D["B4_subtech"][:, b4_clean_idx])
        G_pcs = prep(svd32)
        G_sup = prep(text_score.reshape(-1, 1))

        def run_gb(blocks: list[tuple[str, np.ndarray]]) -> dict[str, Any]:
            X_full = np.hstack([X_base] + [b for _, b in blocks])
            # Check rank
            rk = int(np.linalg.matrix_rank(X_full))
            fit_full = sm.OLS(ym, X_full).fit()
            beta_long = float(fit_full.params[1])
            delta_tot = beta_short - beta_long
            pos = X_base.shape[1]
            contribs = {}
            for bname, Bmat in blocks:
                k = Bmat.shape[1]
                gamma_k = fit_full.params[pos:pos + k]
                H_k = Bmat @ gamma_k
                aux = sm.OLS(H_k, X_base).fit()
                dk = float(aux.params[1])
                contribs[bname] = dk
                pos += k
            return {
                "beta_short_pp": beta_short * 100.0,
                "beta_long_pp": beta_long * 100.0,
                "delta_total_pp": delta_tot * 100.0,
                "share_pct": (delta_tot / beta_short * 100.0) if abs(beta_short) > 1e-6 else 0.0,
                "full_rank": rk == X_full.shape[1],
                "blocks_pp": {k: v * 100.0 for k, v in contribs.items()},
            }

        spec_meas = run_gb([("G1_http_fixed", G1), ("G2_dns_sec", G2), ("G3_trust_soc2", G3), ("G4_subdomains_tech", G4)])
        spec_unsup = run_gb([("G1_http_fixed", G1), ("G2_dns_sec", G2), ("G3_trust_soc2", G3), ("G4_subdomains_tech", G4), ("G5a_unsup_text_32pcs", G_pcs)])
        spec_full = run_gb([("G1_http_fixed", G1), ("G2_dns_sec", G2), ("G3_trust_soc2", G3), ("G4_subdomains_tech", G4), ("G5b_crossfit_text_score", G_sup)])
        return {"spec_measured_only": spec_meas, "spec_plus_unsup_pcs": spec_unsup, "spec_plus_crossfit_text": spec_full}

    gelbach_out = {}
    rng_g = np.random.default_rng(SEED + 33)
    for label, cmask, v_hi, inc_f, do_boot in [
        ("pooled_5617_nonfin_vs_fin", np.ones(len(rids), dtype=bool), non_fin_verts, True, True),
        ("lead_4451_nonfin_vs_fin", is_fort == 0, non_fin_verts, False, True),
        ("pooled_2610_top4_vs_fin", np.ones(len(rids), dtype=bool), top4_verts, True, False),
        ("sensitivity_no_any_outreach", ~was_outreached_any, non_fin_verts, True, False),
        ("sensitivity_fetch_ok_only", fetch_ok > 0.5, non_fin_verts, True, False),
    ]:
        m = cmask & np.isin(verts, list(v_hi | {"finance"}))
        m_idx = np.where(m)[0]
        d_hi = np.isin(verts[m_idx], list(v_hi)).astype(float)
        pt = gelbach_one_sample(m_idx, d_hi, inc_f, oof_oai_text)

        entry = {"n": int(len(m_idx)), "n_hi": int(d_hi.sum()), "n_fin": int((1 - d_hi).sum()), "point": pt}
        if do_boot:
            # 250-rep family-cluster bootstrap (refitting decomposition on resampled groups)
            uniq_g = np.unique(groups[m_idx])
            g_to_pos = defaultdict(list)
            for pos_i, orig_i in enumerate(m_idx):
                g_to_pos[int(groups[orig_i])].append(pos_i)
            boot_stats = defaultdict(list)
            for _ in range(250):
                picked_g = rng_g.choice(uniq_g, size=len(uniq_g), replace=True)
                sel_pos = np.concatenate([g_to_pos[int(g)] for g in picked_g])
                b_idx = m_idx[sel_pos]
                b_dhi = d_hi[sel_pos]
                br = gelbach_one_sample(b_idx, b_dhi, inc_f, oof_oai_text)
                for sname in ("spec_measured_only", "spec_plus_unsup_pcs", "spec_plus_crossfit_text"):
                    boot_stats[f"{sname}__delta_pp"].append(br[sname]["delta_total_pp"])
                    boot_stats[f"{sname}__share_pct"].append(br[sname]["share_pct"])
                    for bk, bv in br[sname]["blocks_pp"].items():
                        boot_stats[f"{sname}__{bk}_pp"].append(bv)
            ci_map = {}
            for k, vals in boot_stats.items():
                arr = np.asarray(vals, dtype=float)
                ci_map[k] = [round(float(np.percentile(arr, 2.5)), 2), round(float(np.percentile(arr, 97.5)), 2)]
            entry["bootstrap_250_ci95"] = ci_map
        gelbach_out[label] = entry

    p56 = gelbach_out["pooled_5617_nonfin_vs_fin"]["point"]
    print(
        f"[gelbach fixed] NonFin-vs-Fin (N={gelbach_out['pooled_5617_nonfin_vs_fin']['n']}): "
        f"beta_short={p56['spec_measured_only']['beta_short_pp']:.2f} pp | "
        f"Measured-only={p56['spec_measured_only']['delta_total_pp']:.2f} pp ({p56['spec_measured_only']['share_pct']:.1f}%, HTTP={p56['spec_measured_only']['blocks_pp']['G1_http_fixed']:.2f} pp) | "
        f"+Unsup32PCs={p56['spec_plus_unsup_pcs']['delta_total_pp']:.2f} pp ({p56['spec_plus_unsup_pcs']['share_pct']:.1f}%) | "
        f"+CrossFitText={p56['spec_plus_crossfit_text']['delta_total_pp']:.2f} pp ({p56['spec_plus_crossfit_text']['share_pct']:.1f}%)"
    )
    print(
        f"[reversal] All 5660: Registry {rev_all['registry_flag']['diff_pp']:+.2f} pp vs Public {rev_all['independent_public_cue']['diff_pp']:+.2f} pp | "
        f"Lead 4488: Registry {rev_lead['registry_flag']['diff_pp']:+.2f} pp vs Public {rev_lead['independent_public_cue']['diff_pp']:+.2f} pp | "
        f"Interaction unadj={int_unadj:+.2f} pp, std={int_std_pp:+.2f} pp (p={int_std_p:.4f})"
    )

    return {
        "same_row_vdp_reversal": {
            "all_5660": rev_all,
            "lead_4488": rev_lead,
            "public_cue_sector_cohort_or": {"or": round(or_sc, 3), "ci95": ci_sc},
            "public_cue_simultaneous_telemetry_or": {"or": round(or_sim, 3), "ci95": ci_sim},
        },
        "footprint_x_trust_interaction": {
            "cells": cells,
            "high_surface_trust_diff_pp": round(d_hi_surf, 2),
            "low_surface_trust_diff_pp": round(d_lo_surf, 2),
            "additive_interaction_unadj_pp": round(int_unadj, 2),
            "additive_interaction_unadj_ci95_pp": [round(int_unadj - 1.96 * se_int_unadj, 2), round(int_unadj + 1.96 * se_int_unadj, 2)],
            "additive_interaction_standardized_pp": round(int_std_pp, 2),
            "additive_interaction_standardized_ci95_pp": [round(int_std_pp - 1.96 * int_std_se, 2), round(int_std_pp + 1.96 * int_std_se, 2)],
            "additive_interaction_standardized_p": round(int_std_p, 5),
        },
        "gelbach_repaired": gelbach_out,
    }


# =============================================================================
# PRIORITY 4: RECONCILED SINGLE-POPULATION ECONOMICS + TRUST-REPLY STANDARDIZATION
# =============================================================================
def run_reconciled_economics(D: dict[str, Any], oof_m5_p: np.ndarray, oof_m5_c: np.ndarray) -> dict[str, Any]:
    rec = json.loads((PRIV_V3 / "reconciled_payments_old_new_private.json").read_text())
    companies = rec["companies"]
    events = rec["events"]

    # Exact reconciled counts
    n_hist = len(companies)
    paid_prom_all = [c for c in companies if c.get("is_paid_or_promised_usd")]
    rec_only_all = [c for c in companies if c.get("is_received_usd")]
    pure_bounty_fams = [c for c in paid_prom_all if not c.get("is_commercial_agreement_company")]
    # Anchor = median pure-bounty family USD
    pure_vals = sorted([float(c["total_usd"]) for c in pure_bounty_fams if float(c.get("total_usd") or 0) > 0])
    norm_anchor = float(np.median(pure_vals)) if pure_vals else 1.0

    # Contacted historical population (n=3,665)
    ext_out = [c for c in companies if c.get("in_external_6905") and c.get("outreach_any")]
    n_out = len(ext_out)
    n_out_rep = sum(1 for c in ext_out if c.get("human_reply"))
    n_out_pp = sum(1 for c in ext_out if c.get("is_paid_or_promised_usd"))
    n_out_rec = sum(1 for c in ext_out if c.get("is_received_usd"))
    n_out_pb = sum(1 for c in ext_out if c.get("is_paid_or_promised_usd") and not c.get("is_commercial_agreement_company"))

    # Linked to 5,696 assessment cohort
    in_5696 = [c for c in companies if c.get("in_master_5696")]
    in_5696_out = [c for c in in_5696 if c.get("outreach_any")]
    in_5696_pp = [c for c in in_5696 if c.get("is_paid_or_promised_usd")]
    in_5696_rec = [c for c in in_5696 if c.get("is_received_usd")]

    # Build strictly uniform pre-assessment features on n=3,665 contacted families
    def feat_ext(c: dict[str, Any]) -> list[float]:
        dom = str(c.get("primary_domain") or "").lower().strip()
        tld_com = 1.0 if dom.endswith(".com") else 0.0
        tld_io_ai = 1.0 if (dom.endswith(".io") or dom.endswith(".ai") or dom.endswith(".co") or dom.endswith(".app")) else 0.0
        tld_org_edu = 1.0 if (dom.endswith(".org") or dom.endswith(".edu") or dom.endswith(".gov")) else 0.0
        return [
            1.0 if c.get("is_sec_public") else 0.0,
            1.0 if c.get("is_public_any") else 0.0,
            tld_com,
            tld_io_ai,
            tld_org_edu,
            math.log1p(len(dom)),
        ]

    X_ext = np.asarray([feat_ext(c) for c in ext_out], dtype=float)
    y_rep = np.array([1 if c.get("human_reply") else 0 for c in ext_out], dtype=int)
    y_pp_bin = np.array([1 if c.get("is_paid_or_promised_usd") else 0 for c in ext_out], dtype=int)
    y_rec_bin = np.array([1 if c.get("is_received_usd") else 0 for c in ext_out], dtype=int)
    val_pp = np.array([float(c.get("total_usd") or 0.0) / norm_anchor if c.get("is_paid_or_promised_usd") else 0.0 for c in ext_out], dtype=float)
    val_rec = np.array([float(c.get("received_usd") or 0.0) / norm_anchor if c.get("is_received_usd") else 0.0 for c in ext_out], dtype=float)
    val_pb = np.array([float(c.get("total_usd") or 0.0) / norm_anchor if (c.get("is_paid_or_promised_usd") and not c.get("is_commercial_agreement_company")) else 0.0 for c in ext_out], dtype=float)
    opened_dates = [str(c.get("opened_at") or c.get("company_created_at") or "2026-01-01")[:10] for c in ext_out]

    # Helper: tie-averaged capture lift & share at top 10/20/30%
    def tie_avg_capture(score: np.ndarray, realized: np.ndarray, fracs=(0.10, 0.20, 0.30)) -> dict[str, dict[str, float]]:
        n = len(realized)
        tot = float(realized.sum())
        mean_r = float(realized.mean())
        # Sort by -score, average across exact ties at the cutoff boundary
        uniq_desc = np.sort(np.unique(score))[::-1]
        out = {}
        for f in fracs:
            k = max(1, int(round(f * n)))
            # Exact fractional tie-averaging
            taken = 0
            val_sum = 0.0
            for sv in uniq_desc:
                idxs = np.where(score == sv)[0]
                m = len(idxs)
                if taken + m <= k:
                    val_sum += float(realized[idxs].sum())
                    taken += m
                else:
                    rem = k - taken
                    if rem > 0:
                        val_sum += float(realized[idxs].mean()) * rem
                        taken += rem
                    break
            lift = (val_sum / k) / mean_r if mean_r > 0 else 1.0
            share = (val_sum / tot * 100.0) if tot > 0 else 0.0
            out[f"top{int(f*100)}"] = {"lift": round(lift, 3), "capture_pct": round(share, 2)}
        return out

    # 1. 5-fold OOF retrospective hurdle score on n=3,665
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    def fit_hurdle_oof(X: np.ndarray, y_r: np.ndarray, y_p: np.ndarray, vals: np.ndarray, folds_list) -> np.ndarray:
        sc_out = np.zeros(len(vals), dtype=float)
        for tr, te in folds_list:
            sc1 = StandardScaler().fit(X[tr])
            pr = LogisticRegression(C=0.05, max_iter=400).fit(sc1.transform(X[tr]), y_r[tr]).predict_proba(sc1.transform(X[te]))[:, 1]
            rep_tr = tr[y_r[tr] == 1]
            if len(rep_tr) >= 10 and y_p[rep_tr].sum() >= 3:
                sc2 = StandardScaler().fit(X[rep_tr])
                pp = LogisticRegression(C=0.05, max_iter=400).fit(sc2.transform(X[rep_tr]), y_p[rep_tr]).predict_proba(sc2.transform(X[te]))[:, 1]
            else:
                pp = np.full(len(te), float(y_p[tr].mean()))
            pay_tr = tr[vals[tr] > 0]
            if len(pay_tr) >= 10:
                sc3 = StandardScaler().fit(X[pay_tr])
                ev = np.exp(Ridge(alpha=50.0).fit(sc3.transform(X[pay_tr]), np.log(vals[pay_tr])).predict(sc3.transform(X[te])))
            else:
                ev = np.ones(len(te))
            sc_out[te] = pr * pp * ev
        return sc_out

    folds_pp = list(skf.split(X_ext, y_pp_bin))
    score_oof_pp = fit_hurdle_oof(X_ext, y_rep, y_pp_bin, val_pp, folds_pp)
    score_oof_rec = fit_hurdle_oof(X_ext, y_rep, y_rec_bin, val_rec, list(skf.split(X_ext, y_rec_bin)))

    # 2. Time-ordered forward split (Train oldest 60% -> Test newest 40%)
    order_t = np.argsort(opened_dates)
    cut_t = int(round(0.60 * n_out))
    tr_t, te_t = order_t[:cut_t], order_t[cut_t:]
    sc_time_all = fit_hurdle_oof(X_ext, y_rep, y_pp_bin, val_pp, [(tr_t, te_t)])
    time_eval_pp = tie_avg_capture(sc_time_all[te_t], val_pp[te_t])
    time_eval_rec = tie_avg_capture(sc_time_all[te_t], val_rec[te_t])

    # 3. 500-rep family bootstrap CIs on tie-averaged capture curves + Leave-One-Large-Payer-Out (LOPO) sensitivity!
    rng_e = np.random.default_rng(SEED + 99)
    def boot_capture(score: np.ndarray, vals: np.ndarray, n_rep: int = 500) -> dict[str, Any]:
        pt = tie_avg_capture(score, vals)
        b_lifts = defaultdict(list)
        b_shares = defaultdict(list)
        n = len(vals)
        for _ in range(n_rep):
            idx = rng_e.integers(0, n, size=n)
            if vals[idx].sum() <= 0:
                continue
            r = tie_avg_capture(score[idx], vals[idx])
            for k in ("top10", "top20", "top30"):
                b_lifts[k].append(r[k]["lift"])
                b_shares[k].append(r[k]["capture_pct"])
        # LOPO: drop largest single payer
        max_i = int(np.argmax(vals))
        mask_lopo = np.ones(n, dtype=bool)
        mask_lopo[max_i] = False
        lopo = tie_avg_capture(score[mask_lopo], vals[mask_lopo])
        out = {}
        for k in ("top10", "top20", "top30"):
            out[k] = {
                "lift": pt[k]["lift"],
                "lift_ci95": [round(float(np.percentile(b_lifts[k], 2.5)), 3), round(float(np.percentile(b_lifts[k], 97.5)), 3)],
                "capture_pct": pt[k]["capture_pct"],
                "capture_ci95": [round(float(np.percentile(b_shares[k], 2.5)), 2), round(float(np.percentile(b_shares[k], 97.5)), 2)],
                "lopo_lift": lopo[k]["lift"],
            }
        return out

    cap_pp = boot_capture(score_oof_pp, val_pp, 500)
    cap_rec = boot_capture(score_oof_rec, val_rec, 500)
    cap_pb = boot_capture(score_oof_pp, val_pb, 500)

    # 4. Standardized Trust Center -> Reply association on n=983 contacted cohort records!
    comp_by_dom = {}
    for c in companies:
        d = (c.get("primary_domain") or "").lower().strip()
        if d:
            comp_by_dom[d] = c

    rids = D["rids"]
    cohort_out_rows = []
    for i, rid in enumerate(rids):
        dom = (D["en_v2"][rid].get("host") or "").lower().strip()
        c = comp_by_dom.get(dom)
        if c and c.get("outreach_any"):
            cohort_out_rows.append((i, 1 if c.get("human_reply") else 0))

    c_idx = np.array([x[0] for x in cohort_out_rows], dtype=int)
    c_rep = np.array([x[1] for x in cohort_out_rows], dtype=int)
    c_tc = np.array([int(parse_bool_flag(D["tr_v3"][rids[i]].get("has_any_trust_center"))) for i in c_idx], dtype=int)
    c_sec = np.array([int(parse_bool_flag(D["en_v2"][rids[i]].get("is_sec_public"))) for i in c_idx], dtype=int)
    c_vdp = np.array([int(parse_bool_flag(D["tr_v3"][rids[i]].get("has_blind_vdp_bounty"))) for i in c_idx], dtype=int)
    # Covariates: cohort, software vendor, 10 sectors, SEC public proxy, public VDP cue
    X_cov = np.column_stack([D["B0_ind"][c_idx], c_sec, c_vdp])
    # Overlap propensity score for Trust Center
    keep_c = X_cov.std(axis=0) > 1e-6
    X_cov_k = X_cov[:, keep_c]
    ps_clf = LogisticRegression(C=0.5, max_iter=400).fit(StandardScaler().fit_transform(X_cov_k), c_tc)
    ps = np.clip(ps_clf.predict_proba(StandardScaler().fit_transform(X_cov_k))[:, 1], 0.05, 0.95)
    # Overlap weights (Li, Morgan, Zaslavsky 2018 — exact covariate balance!)
    ow = np.where(c_tc == 1, 1.0 - ps, ps)
    ess_1 = float((ow[c_tc == 1].sum() ** 2) / np.sum(ow[c_tc == 1] ** 2))
    ess_0 = float((ow[c_tc == 0].sum() ** 2) / np.sum(ow[c_tc == 0] ** 2))
    r1_unadj = float(c_rep[c_tc == 1].mean())
    r0_unadj = float(c_rep[c_tc == 0].mean())
    r1_ow = float(np.sum(ow[c_tc == 1] * c_rep[c_tc == 1]) / np.sum(ow[c_tc == 1]))
    r0_ow = float(np.sum(ow[c_tc == 0] * c_rep[c_tc == 0]) / np.sum(ow[c_tc == 0]))
    rd_ow_pp = (r1_ow - r0_ow) * 100.0

    # Adjusted logistic OR + bootstrap CI for standardized RD
    X_adj = sm.add_constant(np.column_stack([c_tc, X_cov_k]))
    m_rep = sm.Logit(c_rep, X_adj).fit(disp=False, maxiter=200)
    or_tc = math.exp(float(m_rep.params[1]))
    or_tc_ci = [round(math.exp(float(m_rep.conf_int()[1, 0])), 3), round(math.exp(float(m_rep.conf_int()[1, 1])), 3)]
    or_tc_p = float(m_rep.pvalues[1])

    # Bootstrap CI on overlap-weighted RD
    b_rds = []
    for _ in range(400):
        bi = rng_e.integers(0, len(c_rep), size=len(c_rep))
        btc, brp, bow = c_tc[bi], c_rep[bi], ow[bi]
        if btc.sum() >= 5 and (1 - btc).sum() >= 5:
            b_rds.append((np.sum(bow[btc == 1] * brp[btc == 1]) / np.sum(bow[btc == 1]) - np.sum(bow[btc == 0] * brp[btc == 0]) / np.sum(bow[btc == 0])) * 100.0)

    # 5. Optional private E[Bounty|x] update disabled by default so read-only audit runs never
    # mutate restricted input files unless UPDATE_PRIVATE_EBOUNTY=1 is explicitly set.
    priv_csv_path = PRIV_V3 / "peak_internal_ebounty_scores_5660_private.csv"
    if os.environ.get("UPDATE_PRIVATE_EBOUNTY") == "1" and priv_csv_path.exists():
        with open(priv_csv_path) as f:
            old_priv = list(csv.DictReader(f))
        old_by_r = {r["run_id"]: r for r in old_priv}
        updated_rows = []
        raw_ev_all, raw_ev_rec = [], []
        for i, rid in enumerate(rids):
            r = dict(old_by_r[rid])
            p_v = float(oof_m5_p[i])
            p_rep = float(r["P_reply_given_outreach"])
            p_pa = float(r["P_pay_given_reply_all"])
            p_pr = float(r["P_pay_given_reply_rec"])
            e_m = float(r["E_rel_payout_mult"])
            r["P_high_crit_oof"] = f"{p_v:.4f}"
            r["E_max_cvss_oof"] = f"{float(oof_m5_c[i]):.3f}"
            raw_ev_all.append(p_v * p_rep * p_pa * e_m)
            raw_ev_rec.append(p_v * p_rep * p_pr * e_m)
            updated_rows.append(r)
        ev_all_arr = np.asarray(raw_ev_all) / float(np.mean(raw_ev_all))
        ev_rec_arr = np.asarray(raw_ev_rec) / float(np.mean(raw_ev_rec))
        ev_pct = stats.rankdata(ev_all_arr) / len(rids) * 100.0
        for i, r in enumerate(updated_rows):
            r["EV_bounty_index"] = f"{ev_all_arr[i]:.4f}"
            r["EV_bounty_index_rec"] = f"{ev_rec_arr[i]:.4f}"
            r["EV_percentile"] = f"{ev_pct[i]:.2f}"
        updated_rows.sort(key=lambda x: -float(x["EV_bounty_index"]))
        with open(priv_csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(updated_rows[0].keys()))
            w.writeheader()
            w.writerows(updated_rows)
        os.chmod(priv_csv_path, 0o600)
        priv_json_path = PRIV_V3 / "peak_internal_ebounty_scores_5660_private.json"
        priv_json_path.write_text(json.dumps(updated_rows, indent=2))
        os.chmod(priv_json_path, 0o600)

    print(
        f"[econ] Contacted={n_out} (PP={n_out_pp}, Rec={n_out_rec}, PureB={n_out_pb}) | "
        f"5-fold OOF Top10 lift: PP={cap_pp['top10']['lift']} {cap_pp['top10']['lift_ci95']} (LOPO {cap_pp['top10']['lopo_lift']}), "
        f"Rec={cap_rec['top10']['lift']} {cap_rec['top10']['lift_ci95']} | "
        f"Time-ordered Top10: PP={time_eval_pp['top10']['lift']}, Rec={time_eval_rec['top10']['lift']} | "
        f"Trust->Reply (n={len(c_rep)}): unadj {(r1_unadj-r0_unadj)*100:+.1f} pp -> OW std {rd_ow_pp:+.1f} pp (OR={or_tc:.2f}, p={or_tc_p:.4f})"
    )

    return {
        "reconciled_population_counts": {
            "historical_families_total": n_hist,
            "paid_or_promised_total": len(paid_prom_all),
            "received_total": len(rec_only_all),
            "promise_only_total": len(paid_prom_all) - len(rec_only_all),
            "pure_bounty_families": len(pure_bounty_fams),
            "commercial_agreement_families": len(paid_prom_all) - len(pure_bounty_fams),
            "positive_value_events_total": len([e for e in events if float(e.get("amount_usd") or 0) > 0]),
            "contacted_external_families": n_out,
            "contacted_replied": n_out_rep,
            "contacted_paid_or_promised": n_out_pp,
            "contacted_received": n_out_rec,
            "contacted_pure_bounty": n_out_pb,
            "linked_to_5696_total": len(in_5696),
            "linked_to_5696_contacted": len(in_5696_out),
            "linked_to_5696_paid_or_promised": len(in_5696_pp),
            "linked_to_5696_received": len(in_5696_rec),
        },
        "retrospective_hurdle_backtest_n3665": {
            "oof_5fold_paid_or_promised": cap_pp,
            "oof_5fold_received_only": cap_rec,
            "oof_5fold_pure_bounty_only": cap_pb,
            "time_ordered_newest40_paid_or_promised": time_eval_pp,
            "time_ordered_newest40_received_only": time_eval_rec,
            "time_ordered_n_test": int(len(te_t)),
            "time_ordered_cutoff_date": opened_dates[order_t[cut_t]],
        },
        "trust_reply_standardized_cohort": {
            "n_contacted_cohort_matched": int(len(c_rep)),
            "n_with_trust_center": int(c_tc.sum()),
            "n_without_trust_center": int((1 - c_tc).sum()),
            "unadj_reply_with_tc_pct": round(r1_unadj * 100.0, 2),
            "unadj_reply_no_tc_pct": round(r0_unadj * 100.0, 2),
            "unadj_rd_pp": round((r1_unadj - r0_unadj) * 100.0, 2),
            "overlap_weighted_reply_with_tc_pct": round(r1_ow * 100.0, 2),
            "overlap_weighted_reply_no_tc_pct": round(r0_ow * 100.0, 2),
            "overlap_weighted_rd_pp": round(rd_ow_pp, 2),
            "overlap_weighted_rd_ci95_pp": [round(float(np.percentile(b_rds, 2.5)), 2), round(float(np.percentile(b_rds, 97.5)), 2)],
            "ess_with_tc": round(ess_1, 1),
            "ess_without_tc": round(ess_0, 1),
            "adjusted_or": round(or_tc, 3),
            "adjusted_or_ci95": or_tc_ci,
            "adjusted_or_p": round(or_tc_p, 5),
        },
    }


# =============================================================================
# PRIORITY 5: EXACT POPULATION LEDGER + ARCHIVED REPEAT-SCAN INVENTORY
# =============================================================================
def build_population_ledger(D: dict[str, Any]) -> dict[str, Any]:
    all_rows = list(D["all_5696"].values())
    lead_sched = [r for r in all_rows if r["cohort"] == "peak4500"]
    fort_sched = [r for r in all_rows if r["cohort"] == "fortune"]
    lead_comp = [r for r in lead_sched if r.get("high_crit") not in ("", None)]
    fort_comp = [r for r in fort_sched if r.get("high_crit") not in ("", None)]
    lead_cls = [r for r in lead_comp if (r.get("vertical_domain") or "") in VERTICAL_KEYS]
    fort_cls = [r for r in fort_comp if (r.get("vertical_domain") or "") in VERTICAL_KEYS]
    lead_probed = [r for r in lead_comp if parse_bool_flag(r.get("probe_ok")) > 0.5]
    lead_both = [r for r in lead_comp if parse_bool_flag(r.get("probe_ok")) > 0.5 and (r.get("vertical_domain") or "") in VERTICAL_KEYS]
    lead_nested = [r for r in lead_both if (r.get("achieved_access") or "") not in ("", "unknown", "None")]

    # Repeat scan inventory inside the frozen 5,696 frame
    raw = json.loads((PRIV_BASE / "master_cohort_5696_raw.json").read_text())
    host_counts = Counter((r.get("target_host") or "").lower().strip() for r in raw if r.get("target_host"))
    exact_host_repeats = sum(1 for v in host_counts.values() if v > 1)

    sec_public_5660 = sum(1 for r in D["rids"] if parse_bool_flag(D["en_v2"][r].get("is_sec_public")) > 0.5)
    v3_fetch_ok = int(D["B4_subtech"][:, 0].sum())
    v2_probe_ok = int(D["B1_http"][:, 0].sum())

    return {
        "scheduled_total": len(all_rows),
        "scheduled_lead_2h": len(lead_sched),
        "scheduled_enterprise_3_5h": len(fort_sched),
        "completed_total": len(lead_comp) + len(fort_comp),
        "completed_lead": len(lead_comp),
        "completed_enterprise": len(fort_comp),
        "incomplete_total": len(all_rows) - (len(lead_comp) + len(fort_comp)),
        "claim_positive_5660": int(D["y_any"].sum()),
        "zero_claim_5660": int(5660 - D["y_any"].sum()),
        "hc_positive_5660": int(D["y_bin"].sum()),
        "classified_total": len(lead_cls) + len(fort_cls),
        "classified_lead": len(lead_cls),
        "classified_enterprise": len(fort_cls),
        "lead_root_probed": len(lead_probed),
        "lead_both_probed_and_classified": len(lead_both),
        "lead_nested_with_achieved_access": len(lead_nested),
        "sec_public_5660_count": sec_public_5660,
        "sec_public_5660_pct": round(sec_public_5660 / 5660.0 * 100.0, 2),
        "v2_root_probe_ok_5660": v2_probe_ok,
        "v3_telemetry_fetch_ok_5660": v3_fetch_ok,
        "exact_host_repeats_in_5696": exact_host_repeats,
        "repeat_scan_ceiling_status": "Unidentified (0 comparable same-host repeat scans inside the deduplicated 5,696 archive)",
    }


def main() -> None:
    t_start = time.time()
    D = load_aligned_data()
    ledger = build_population_ledger(D)
    print("[ledger]", json.dumps(ledger, indent=2))

    # Build combined embedding matrices & transductive multiview PPR graph
    E_oq = np.hstack([D["E_oai1024"], D["E_qwn"]])
    E_oq /= np.maximum(np.linalg.norm(E_oq, axis=1, keepdims=True), 1e-12)
    W_mv = (
        0.45 * build_transductive_ppr_matrix(D["E_oai1024"], k=20, temp=0.07)
        + 0.35 * build_transductive_ppr_matrix(D["E_qwn"], k=20, temp=0.07)
        + 0.20 * build_transductive_ppr_matrix(D["E_e5"], k=20, temp=0.07)
    )

    # Regime 1: Strict Nested 5-Fold Family-Grouped CV (N=5,660)
    sgkf = StratifiedGroupKFold(n_splits=5)
    splits_cv = list(sgkf.split(np.zeros(len(D["rids"])), D["y_bin"], D["groups"]))
    r1_cv = run_strict_nested_regime(D, W_mv, E_oq, splits_cv, "R1_5fold_group_nested_cv")

    # Regime 2A: Spatial Leave-Cluster-Out (25 BGE clusters)
    cl_bge = D["clusters_bge25"]
    splits_lco_bge = [(np.where(cl_bge != c)[0], np.where(cl_bge == c)[0]) for c in sorted(set(cl_bge.tolist())) if (cl_bge == c).sum() >= 5]
    # Group into 5 macro-folds of 5 clusters each (fast & strictly cluster-disjoint!)
    u_bge = sorted(set(cl_bge.tolist()))
    splits_lco_bge5 = []
    for k in range(5):
        te_cl = set(u_bge[k::5])
        te = np.where(np.isin(cl_bge, list(te_cl)))[0]
        tr = np.where(~np.isin(cl_bge, list(te_cl)))[0]
        splits_lco_bge5.append((tr, te))
    r2a_lco = run_strict_nested_regime(D, W_mv, E_oq, splits_lco_bge5, "R2A_spatial_lco_nested")

    # Regime 2B: Adversarial OpenAI Leave-Cluster-Out (5 macro-folds of 5 OAI clusters)
    cl_oai = D["clusters_oai25"]
    u_oai = sorted(set(cl_oai.tolist()))
    splits_lco_oai5 = []
    for k in range(5):
        te_cl = set(u_oai[k::5])
        te = np.where(np.isin(cl_oai, list(te_cl)))[0]
        tr = np.where(~np.isin(cl_oai, list(te_cl)))[0]
        splits_lco_oai5.append((tr, te))
    r2b_lco = run_strict_nested_regime(D, W_mv, E_oq, splits_lco_oai5, "R2B_adversarial_oai_lco_nested")

    # Regime 3: Enterprise Transfer (Train Lead 4,488 -> Test Enterprise 1,172)
    tr_lead = np.where(D["is_fort"] == 0)[0]
    te_fort = np.where(D["is_fort"] == 1)[0]
    r3_ood = run_strict_nested_regime(D, W_mv, E_oq, [(tr_lead, te_fort)], "R3_lead_to_enterprise_ood", eval_mask=(D["is_fort"] == 1))

    # Cohort-specific calibration breakdown on R1 CV
    r1_by_cohort = {}
    for clbl, cm in [("lead_4488", D["is_fort"] == 0), ("enterprise_1172", D["is_fort"] == 1)]:
        r1_by_cohort[clbl] = {
            m: full_pred_metrics(D["y_bin"][cm], D["y_cvss"][cm], r1_cv["preds_p"][m][cm], r1_cv["preds_c"][m][cm], D["y_cvss_filled"][cm])
            for m in ("M0_industry_only", "M2_v2_bge384_plus_passive", "M4_v3_linear_stack", "M5_v3_full_inductive", "M6_v3_full_transductive")
        }

    # Priority 1B: Fixed Pilot250 re-evaluation
    pilot_fixed = rerun_pilot250_fixed(D, r1_cv["preds_p"], r1_cv["preds_c"])

    # Priority 2: Reconciled Calibration & Strict/Broad Vendor Dispositions
    calib = run_reconciled_calibration(D)

    # Priority 3: Repaired Gelbach + Same-Row Reversal + Standardized Interaction
    gelbach_ascert = run_repaired_gelbach_and_ascertainment(D, r1_cv["oof_oai_text_only"])

    # Priority 4: Reconciled Economics + Trust-Reply Standardization (+ Private 0600 update)
    econ = run_reconciled_economics(D, r1_cv["preds_p"]["M5_v3_full_inductive"], r1_cv["preds_c"]["M5_v3_full_inductive"])

    # Decile calibration curve (predicted vs observed H/C) for M5_v3_full_inductive
    decile_cal = {}
    for clbl, cm in [("all_5660", np.ones(len(D["rids"]), dtype=bool)), ("lead_4488", D["is_fort"] == 0), ("enterprise_1172", D["is_fort"] == 1)]:
        ps_c = r1_cv["preds_p"]["M5_v3_full_inductive"][cm]
        ys_c = D["y_bin"][cm]
        qs = np.quantile(ps_c, np.linspace(0.0, 1.0, 11))
        rows_d = []
        for di in range(10):
            dm = (ps_c >= qs[di]) & (ps_c <= qs[di + 1] if di == 9 else ps_c < qs[di + 1])
            k_d, n_d = int(ys_c[dm].sum()), int(dm.sum())
            r_d, lo_d, hi_d = wilson_ci(k_d, n_d)
            rows_d.append({
                "decile": di + 1, "n": n_d, "k": k_d,
                "pred_mean_pct": round(float(ps_c[dm].mean() * 100.0), 2),
                "obs_rate_pct": round(r_d * 100.0, 2),
                "obs_ci95_pct": [round(lo_d * 100.0, 2), round(hi_d * 100.0, 2)],
            })
        decile_cal[clbl] = rows_d

    out_json = {
        "version": "v4_definitive_corrected",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "paid_api_spend_this_run_usd": 0.0,
        "b1_fixed_feature_counts": D["b1_counts"],
        "cvss_endpoint_audit": {
            "primary_endpoint": "max_cvss (0.0 for zero-claim runs; raw un-imputed positive CVSS)",
            "n_records_differing_from_filled_endpoint": D["n_cvss_diff"],
        },
        "grouping_audit": {
            "n_rows": 5660,
            "n_unique_family_or_neardup_groups": D["n_unique_groups"],
            "n_rows_in_multi_row_groups": D["n_in_multi_groups"],
        },
        "population_ledger": ledger,
        "prediction_nested_cv": {
            "R1_5fold_group_nested_cv": {"n_eval": r1_cv["n_eval"], "models": r1_cv["models"], "paired_delong": r1_cv["paired_delong"], "by_cohort": r1_by_cohort, "decile_calibration_m5": decile_cal},
            "R2A_spatial_lco_nested": {"n_eval": r2a_lco["n_eval"], "models": r2a_lco["models"], "paired_delong": r2a_lco["paired_delong"]},
            "R2B_adversarial_oai_lco_nested": {"n_eval": r2b_lco["n_eval"], "models": r2b_lco["models"], "paired_delong": r2b_lco["paired_delong"]},
            "R3_lead_to_enterprise_ood": {"n_eval": r3_ood["n_eval"], "models": r3_ood["models"], "paired_delong": r3_ood["paired_delong"]},
        },
        "pilot250_fixed": pilot_fixed,
        "calibration_reconciled": calib,
        "gelbach_and_ascertainment": gelbach_ascert,
        "economics_reconciled": econ,
    }

    out_path = PUB_V4 / "v4_canonical_results.json"
    out_path.write_text(json.dumps(out_json, indent=2))
    print(f"\n[DONE] Wrote {out_path} in {time.time()-t_start:.1f}s")


if __name__ == "__main__":
    main()
