#!/usr/bin/env python3
"""
Generate 6 publication-grade figures (300 DPI PNG + vector PDF) from
study_results_final.json (aggregate, privacy-safe statistics only).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_SCRIPT_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = _SCRIPT_DIR.parent if _SCRIPT_DIR.name == "scripts" else _SCRIPT_DIR
RESULTS_JSON = (
    PUBLIC_DIR / "data" / "study_results_final.json"
    if (PUBLIC_DIR / "data" / "study_results_final.json").exists()
    else PUBLIC_DIR / "study_results_final.json"
)
FIG_DIR = PUBLIC_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Clean academic publication styling (USENIX / ACM IMC aesthetic)
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "DejaVu Sans", "Arial"],
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.labelweight": "medium",
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#475569",
    "axes.linewidth": 0.8,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

# Colorblind-safe palette
C_NAVY = "#1E3A5F"
C_TEAL = "#0F766E"
C_CORAL = "#D94E3B"
C_AMBER = "#D97706"
C_SLATE = "#64748B"
C_INDIGO = "#4338CA"
C_LIGHT_BG = "#F8FAFC"

SHORT_VERT = {
    "real_estate_hospitality": "Real Estate & Hosp.",
    "education_gov_nonprofit": "Education & Gov",
    "logistics_transport": "Logistics & Trans.",
    "retail_commerce": "Retail & E-Comm.",
    "industrial_energy": "Industrial & Energy",
    "media_telecom_marketing": "Media & Telecom",
    "professional_business": "Prof. & Business",
    "healthcare": "Healthcare",
    "horizontal_tech": "Horizontal Tech",
    "finance": "Finance & Insur.",
}

SHORT_STRATUM = {
    "real_estate_hospitality": "Real Estate & Hosp.",
    "retail_commerce": "Retail & E-Comm.",
    "industrial_energy": "Industrial & Energy",
    "other_vert": "Other Verticals*",
    "other_verticals": "Other Verticals*",
    "professional_business": "Prof. & Business",
    "healthcare": "Healthcare",
    "horizontal_tech": "Horizontal Tech",
    "finance": "Finance & Insur.",
}


def save_fig(fig: plt.Figure, name: str) -> None:
    fig.savefig(FIG_DIR / f"{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.12)
    fig.savefig(FIG_DIR / f"{name}.pdf", bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"Saved {name}.png / .pdf")


def fig1_sector_replication_and_vsaas(d: dict) -> None:
    lead_rows = d["q1_yield"]["lead_vertical"]["rows"]
    fort_map = {r["key"]: r for r in d["q1_yield"]["fortune_vertical"]["rows"]}
    vsaas_rows = d["q2_confounding"]["vertical_saas_pooled"]["rows"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.2), gridspec_kw={"width_ratios": [1.22, 1.0], "wspace": 0.42})

    # Panel A: Lead vs Fortune High/Crit rates with 95% Wilson CIs
    keys = [r["key"] for r in lead_rows][::-1]
    y = np.arange(len(keys))
    l_map = {r["key"]: r for r in lead_rows}

    lead_hc = np.array([l_map[k]["hc_rate"] * 100 for k in keys])
    lead_lo = lead_hc - np.array([l_map[k]["hc_ci"][0] * 100 for k in keys])
    lead_hi = np.array([l_map[k]["hc_ci"][1] * 100 for k in keys]) - lead_hc

    fort_hc = np.array([fort_map[k]["hc_rate"] * 100 for k in keys])
    fort_lo = fort_hc - np.array([fort_map[k]["hc_ci"][0] * 100 for k in keys])
    fort_hi = np.array([fort_map[k]["hc_ci"][1] * 100 for k in keys]) - fort_hc

    ax1.grid(axis="x", linestyle="--", alpha=0.8, zorder=0)
    ax1.axvline(d["q1_yield"]["lead_vertical"]["overall_hc_rate"] * 100, color=C_NAVY, linestyle=":", linewidth=1.0, alpha=0.6)
    ax1.errorbar(lead_hc, y + 0.16, xerr=[lead_lo, lead_hi], fmt="o", color=C_NAVY, ecolor=C_NAVY,
                 capsize=2.5, markersize=6, elinewidth=1.3,
                 label=f"Lead Mid-Market (peak-4500, 2h, n={d['q1_yield']['lead_vertical']['n_total']:,})", zorder=4)
    ax1.errorbar(fort_hc, y - 0.16, xerr=[fort_lo, fort_hi], fmt="D", color=C_CORAL, ecolor=C_CORAL,
                 capsize=2.5, markersize=5.2, elinewidth=1.2, alpha=0.92,
                 label=f"Fortune Replication (Waves 3+4, 3.5h, n={d['q1_yield']['fortune_vertical']['n_total']:,})", zorder=3)

    for i, k in enumerate(keys):
        ax1.text(lead_hc[i] + lead_hi[i] + 1.1, y[i] + 0.16, f"{lead_hc[i]:.1f}%", va="center", fontsize=7.6, color=C_NAVY, fontweight="bold")
        n_f = fort_map[k]["n"]
        suffix = "*" if n_f < 25 else ""
        ax1.text(fort_hc[i] + fort_hi[i] + 1.1, y[i] - 0.16, f"{fort_hc[i]:.1f}%{suffix}", va="center", fontsize=7.3, color=C_CORAL)

    ax1.set_yticks(y)
    ax1.set_yticklabels([f"{SHORT_VERT[k]} (n={l_map[k]['n']})" for k in keys])
    ax1.set_xlabel("Companies with ≥1 High/Critical Finding (%)")
    ax1.set_xlim(15, 95)
    ax1.set_ylim(-0.6, len(keys) - 0.4)
    ax1.set_title("A. High/Critical Finding Yield: Lead vs. Fortune Replication", pad=48)
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=1, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.6)

    # Panel B: Vertical SaaS vs Non-Software Operating Firms (Pooled N=5,617)
    vr = sorted(vsaas_rows, key=lambda r: r["sw_minus_non_pp"])
    y2 = np.arange(len(vr))
    ax2.grid(axis="x", linestyle="--", alpha=0.8, zorder=0)

    for i, r in enumerate(vr):
        sw = r["hc_sw"] * 100
        non = r["hc_non_sw"] * 100
        color = C_TEAL if sw > non else C_AMBER
        ax2.plot([non, sw], [i, i], color=color, linewidth=2.3, alpha=0.80, zorder=2)
        ax2.scatter(non, i, color=C_SLATE, s=55, marker="s", zorder=4, label="Non-Software Operating Firm" if i == 0 else "")
        ax2.scatter(sw, i, color=C_TEAL, s=62, marker="o", zorder=5, label="Vertical SaaS / Software Vendor" if i == 0 else "")
        diff = r["sw_minus_non_pp"]
        sign = "+" if diff > 0 else ""
        sig = "†" if r["p_value"] < 0.05 else ""
        x_txt = max(sw, non) + 1.5
        ax2.text(x_txt, i, f"{sign}{diff:.1f} pp{sig}", va="center", fontsize=7.8,
                 color=C_TEAL if diff > 0 else "#B45309", fontweight="bold" if r["p_value"] < 0.05 else "normal")

    ax2.set_yticks(y2)
    ax2.set_yticklabels([SHORT_VERT[r["key"]] for r in vr])
    ax2.set_xlabel("High/Critical Finding Rate (Pooled N=5,617, %)")
    ax2.set_xlim(22, 76)
    ax2.set_ylim(-0.6, len(vr) - 0.4)
    ax2.set_title("B. Vertical SaaS vs. Operating Firms Within Same Vertical", pad=48)
    ax2.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=1, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.6)

    save_fig(fig, "fig1_sector_yield_and_replication")


def fig2_confounding_and_posture(d: dict) -> None:
    std = d["q2_confounding"]["direct_standardization_lead"]
    nm = d["q2_confounding"]["nested_models_lead_hc"]
    ph = d["q2_confounding"]["passive_http_lead"]
    l_map = {r["key"]: r for r in d["q1_yield"]["lead_vertical"]["rows"]}

    fig, axes = plt.subplots(1, 3, figsize=(15.4, 4.7), gridspec_kw={"width_ratios": [1.0, 1.25, 1.0], "wspace": 0.62})

    # Panel A: Direct Standardization of Real Estate - Finance Gap
    ax = axes[0]
    raw_gap = l_map["real_estate_hospitality"]["hc_diff_vs_ref_pp"]
    p1, n1 = l_map["real_estate_hospitality"]["hc_rate"], l_map["real_estate_hospitality"]["n"]
    p0, n0 = l_map["finance"]["hc_rate"], l_map["finance"]["n"]
    se_raw = np.sqrt(p1*(1-p1)/n1 + p0*(1-p0)/n0) * 100
    stages = [
        ("Raw\nUnadj.", raw_gap, raw_gap - 1.96*se_raw, raw_gap + 1.96*se_raw, C_NAVY),
        ("Blind Arch.\n× Headers", std["hc_blind_archetype_headers"]["re_minus_finance"]["gap_pp"],
         std["hc_blind_archetype_headers"]["re_minus_finance"]["ci_pp"][0], std["hc_blind_archetype_headers"]["re_minus_finance"]["ci_pp"][1], C_TEAL),
        ("Achieved\nAccess", std["hc_achieved_access"]["re_minus_finance"]["gap_pp"],
         std["hc_achieved_access"]["re_minus_finance"]["ci_pp"][0], std["hc_achieved_access"]["re_minus_finance"]["ci_pp"][1], C_INDIGO),
        ("Blind Arch.\n× Access", std["hc_blind_arch_x_access"]["re_minus_finance"]["gap_pp"],
         std["hc_blind_arch_x_access"]["re_minus_finance"]["ci_pp"][0], std["hc_blind_arch_x_access"]["re_minus_finance"]["ci_pp"][1], C_CORAL),
    ]
    x = np.arange(len(stages))
    ax.grid(axis="y", linestyle="--", alpha=0.8, zorder=0)
    for i, (lbl, val, lo, hi, col) in enumerate(stages):
        ax.bar(i, val, width=0.55, color=col, alpha=0.88, zorder=3)
        ax.errorbar(i, val, yerr=[[val - lo], [hi - val]], fmt="none", ecolor="#1E293B", capsize=4, elinewidth=1.4, zorder=4)
        ax.text(i, hi + 0.9, f"+{val:.1f} pp", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=col)

    ax.set_xticks(x)
    ax.set_xticklabels([s[0] for s in stages], fontsize=7.8)
    ax.set_ylabel("Real Estate − Finance H/C Gap (pp)")
    ax.set_ylim(0, 32.5)
    ax.set_title("A. Direct Standardization (Common Support)")

    # Panel B: Nested Logistic Models (CV AUC & McFadden R2)
    ax = axes[1]
    model_order = [
        ("M1_blind_archetype", "M1: Blind Archetype (df=10)", C_SLATE),
        ("M2_blind_passive_http", "M2: Passive HTTP (df=12)", C_SLATE),
        ("M0_industry_only", "M0: Industry Only (df=9)", C_NAVY),
        ("M3_all_blind_tech", "M3: All Blind Tech (df=22)", C_TEAL),
        ("M5_access_only", "M5: Run-Time Access (df=2)", C_AMBER),
        ("M4_industry_plus_blind_tech", "M4: Ind. + Blind Tech (df=31)", C_INDIGO),
        ("M6_no_industry_blind_plus_access", "M6a: Blind Tech + Access", C_TEAL),
        ("M6_full_industry_blind_plus_access", "M6b: Full (Ind.+Tech+Access)", C_CORAL),
    ]
    y2 = np.arange(len(model_order))
    aucs = [nm["models"][k]["cv_auc"] for k, _, _ in model_order]
    r2s = [nm["models"][k]["mcfadden_r2"] * 100 for k, _, _ in model_order]
    cols = [c for _, _, c in model_order]

    ax.grid(axis="x", linestyle="--", alpha=0.8, zorder=0)
    ax.axvline(0.50, color="#94A3B8", linestyle="-", linewidth=0.9)
    ax.barh(y2, [a - 0.50 for a in aucs], left=0.50, height=0.60, color=cols, alpha=0.88, zorder=3)
    for i, (a, r2) in enumerate(zip(aucs, r2s)):
        ax.text(a + 0.003, i, f"{a:.3f} (R²={r2:.2f}%)", va="center", fontsize=7.5, color="#0F172A", fontweight="bold" if i in (2, 4, 7) else "normal")
    ax.set_yticks(y2)
    ax.set_yticklabels([lbl for _, lbl, _ in model_order], fontsize=7.8)
    ax.set_xlim(0.50, 0.715)
    ax.set_xlabel("5-Fold CV ROC-AUC (Leakage-Free)")
    ax.set_title("B. Explanatory Power (Lead H/C, n=4,355)")

    # Panel C: Passive HTTP Security Header Score Gradient
    ax = axes[2]
    grad = ph["header_score_gradient"]
    gx = np.arange(len(grad))
    hc_vals = [r["hc_rate"] * 100 for r in grad]
    hc_lo = [r["hc_rate"] * 100 - r["hc_ci"][0] * 100 for r in grad]
    hc_hi = [r["hc_ci"][1] * 100 - r["hc_rate"] * 100 for r in grad]
    any_vals = [r["any_rate"] * 100 for r in grad]
    any_lo = [r["any_rate"] * 100 - r["any_ci"][0] * 100 for r in grad]
    any_hi = [r["any_ci"][1] * 100 - r["any_rate"] * 100 for r in grad]

    ax.grid(axis="y", linestyle="--", alpha=0.8, zorder=0)
    ax.errorbar(gx - 0.05, any_vals, yerr=[any_lo, any_hi], fmt="s-", color=C_SLATE, linewidth=1.8, capsize=3.5, markersize=5.5, label="Any Finding Claim", zorder=3)
    ax.errorbar(gx + 0.05, hc_vals, yerr=[hc_lo, hc_hi], fmt="o-", color=C_TEAL, linewidth=2.2, capsize=3.5, markersize=6.5, label="High/Critical Claim", zorder=4)
    for i, r in enumerate(grad):
        x_any_lbl = gx[i] + (0.14 if i == 0 else -0.05)
        ax.text(gx[i] + 0.05, hc_vals[i] - hc_lo[i] - 1.6, f"{hc_vals[i]:.1f}%", ha="center", va="top", fontsize=7.8, fontweight="bold", color=C_TEAL)
        ax.text(x_any_lbl, any_vals[i] + any_hi[i] + 1.4, f"{any_vals[i]:.1f}%", ha="center", va="bottom", fontsize=7.6, color=C_SLATE)

    ax.set_xticks(gx)
    ax.set_xticklabels([f"{r['header_count']}/3\n(n={r['n']})" for r in grad], fontsize=8.0)
    ax.set_xlabel("Root Homepage Security Headers (HSTS, CSP, XFO)")
    ax.set_ylabel("Observed Vulnerability Yield (%)")
    ax.set_xlim(-0.35, 3.35)
    ax.set_ylim(28, 76)
    ax.set_title("C. Root HTTP Posture vs. Deep Yield")
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.6)

    save_fig(fig, "fig2_confounding_and_posture")


def fig3_measurement_pitfalls(d: dict) -> None:
    pit = d["q2_confounding"]["measurement_pitfalls"]
    ph = {r["signal"]: r for r in d["q2_confounding"]["passive_http_lead"]["binary_signals"]}

    items = [
        ("TRAP 1: Downstream VDP Registry\n(has_vdp_or_bounty = 1 vs 0)",
         pit["disclosure_route_ascertainment"]["vdp_any_claim_rate"] * 100,
         pit["disclosure_route_ascertainment"]["non_vdp_any_claim_rate"] * 100, True),
        ("TRAP 2: Report-Derived Blocker\n(blocker = none vs closed_auth)",
         pit["report_derived_blocker_asymmetry"]["none_blocker_any_claim_rate"] * 100,
         pit["report_derived_blocker_asymmetry"]["closed_auth_any_claim_rate"] * 100, True),
        ("TRAP 3: Report-Derived Surface\n(single app surface vs multi_surface)",
         pit["report_derived_surface_granularity_asymmetry"]["single_app_surface_any_claim_rate"] * 100,
         pit["report_derived_surface_granularity_asymmetry"]["multi_surface_any_claim_rate"] * 100, True),
        ("CLEAN: Outcome-Blind HSTS\n(absent vs present on GET /)",
         ph["has_hsts"]["any_absent"] * 100,
         ph["has_hsts"]["any_present"] * 100, False),
        ("CLEAN: Outcome-Blind CSP\n(absent vs present on GET /)",
         ph["has_csp"]["any_absent"] * 100,
         ph["has_csp"]["any_present"] * 100, False),
    ][::-1]

    fig, ax = plt.subplots(figsize=(10.2, 4.4))
    y = np.arange(len(items))
    ax.grid(axis="x", linestyle="--", alpha=0.8, zorder=0)

    for i, (lbl, hi_v, lo_v, is_trap) in enumerate(items):
        col = C_CORAL if is_trap else C_TEAL
        ax.plot([lo_v, hi_v], [i, i], color=col, linewidth=3.2, alpha=0.85, zorder=3)
        ax.scatter(lo_v, i, color="white", edgecolors=col, s=75, linewidths=2.0, zorder=4)
        ax.scatter(hi_v, i, color=col, s=80, zorder=5)
        gap = hi_v - lo_v
        tag = f"Δ = +{gap:.1f} pp (Spurious Leakage)" if is_trap else f"Δ = {lo_v - hi_v:.1f} pp when present (Blind)"
        ax.text(max(hi_v, lo_v) + 2.0, i, tag,
                va="center", fontsize=8.0, fontweight="bold", color=col)
        ax.text(lo_v - 1.8, i, f"{lo_v:.1f}%", va="center", ha="right", fontsize=7.6, color="#334155")
        ax.text(hi_v, i + 0.24, f"{hi_v:.1f}%", ha="center", va="bottom", fontsize=7.5, color=col)

    ax.axhline(1.5, color="#94A3B8", linestyle="--", linewidth=1.0)
    ax.set_yticks(y)
    ax.set_yticklabels([t[0] for t in items], fontsize=8.3)
    ax.set_xlabel("Observed Any-Claim Rate Across Covariate Contrast (%)")
    ax.set_xlim(-10, 144)
    ax.set_ylim(-0.6, 4.78)
    ax.set_title("Methodological Warning: Post-Outcome Leakage Traps vs. Outcome-Blind Signals", pad=12)

    save_fig(fig, "fig3_post_outcome_leakage_pitfalls")


def fig4_measurement_sensitivity(d: dict) -> None:
    p3 = d["q3_measurement_sensitivity"]["phase3_adjudication"]
    adj_key = "consensus" if p3.get("consensus") else "ember"
    adj = p3[adj_key]
    label_adj = "Layer C: Consensus GCS Audit (Post-Stratified Calibrated H/C, 95% CI)" if adj_key == "consensus" else "Layer C: Blinded GCS Archive Audit (Calibrated H/C, 95% CI)"

    lb_map = {r["key"]: r for r in d["q4_operational_priority"]["by_sector"]}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.4), gridspec_kw={"width_ratios": [1.30, 1.0], "wspace": 0.34})

    # Panel A: Paired Layer A (pop) -> Layer B (pop) -> Layer C (Post-Stratified Calibrated H/C) across 8 buckets
    def pop_layer_ab(st: str) -> tuple[float, float]:
        if st in lb_map:
            return lb_map[st]["layer_a_hc_rate"] * 100, lb_map[st]["layer_b_ext_hc_rate_of_assessed"] * 100
        others = [lb_map[k] for k in ["education_gov_nonprofit", "logistics_transport", "media_telecom_marketing"]]
        tot_n = sum(o["n_assessed"] for o in others)
        la_p = sum(o["layer_a_hc_rate"] * o["n_assessed"] for o in others) / tot_n * 100
        lb_p = sum(o["layer_b_ext_hc_rate_of_assessed"] * o["n_assessed"] for o in others) / tot_n * 100
        return la_p, lb_p

    strata = sorted(adj["by_stratum"], key=lambda r: pop_layer_ab(r["stratum"])[0])
    y = np.arange(len(strata))
    ax1.grid(axis="x", linestyle="--", alpha=0.8, zorder=0)

    for i, r in enumerate(strata):
        st = r["stratum"]
        la, lb = pop_layer_ab(st)
        cal = r["cal_sup_hc"]
        lc = cal["est"] * 100
        lc_lo = cal["ci"][0] * 100
        lc_hi = cal["ci"][1] * 100

        ax1.plot([lc, la], [i, i], color="#CBD5E1", linewidth=2.0, zorder=2)
        ax1.scatter(la, i + 0.16, color=C_NAVY, s=55, marker="o", zorder=4, label="Layer A: Population AI High/Crit Claims (N=4,451)" if i == 0 else "")
        ax1.scatter(lb, i, color=C_AMBER, s=55, marker="s", zorder=4, label="Layer B: Operational report-sort Retained H/C (N=4,451)" if i == 0 else "")
        ax1.errorbar(lc, i - 0.16, xerr=[[lc - lc_lo], [lc_hi - lc]], fmt="D", color=C_TEAL, ecolor=C_TEAL,
                     markersize=5.5, capsize=2.5, elinewidth=1.2, zorder=5, label=label_adj if i == 0 else "")

    ax1.set_yticks(y)
    ax1.set_yticklabels([SHORT_STRATUM.get(r["stratum"], r["stratum"]) for r in strata])
    ax1.set_xlabel("High/Critical Finding Prevalence (% of Assessed Companies)")
    ax1.set_xlim(14, 66)
    ax1.set_ylim(-0.6, len(strata) - 0.4)
    ax1.set_title("A. Sector Sensitivity Across Three Nested Measurement Layers", pad=64)
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=1, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.4)

    # Panel B: Zero-Claim Audit & Authentication-Censoring Sensitivity Bounds
    zv = adj["zero_audit_verdicts"]
    n_z = adj["n_zero_packets"]
    bounds = adj["auth_censoring_sensitivity_bounds_any"]

    b_labels = [
        "Observed\n(0% Hidden)",
        "Low\n(15% Hidden)",
        "Moderate\n(35% Hidden)",
        "Cond. Upper*\n(100% Hidden)",
    ]
    b_vals = [
        bounds["observed_0pct"] * 100,
        bounds["moderate_15pct"] * 100,
        bounds["high_35pct"] * 100,
        bounds["manski_upper_100pct"] * 100,
    ]
    b_cols = [C_TEAL, C_INDIGO, C_AMBER, C_CORAL]
    bx = np.arange(len(b_labels))
    ax2.grid(axis="y", linestyle="--", alpha=0.8, zorder=0)
    ax2.bar(bx, b_vals, width=0.56, color=b_cols, alpha=0.88, zorder=3)
    for i, v in enumerate(b_vals):
        ax2.text(i, v + 1.6, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=b_cols[i])

    ax2.axhline(adj["overall_ipw"]["orig_any"]["est"] * 100, color=C_NAVY, linestyle="--", linewidth=1.2,
                label=f"Raw Layer A Claim Rate ({adj['overall_ipw']['orig_any']['est']*100:.1f}%)")
    ax2.set_xticks(bx)
    ax2.set_xticklabels(b_labels, fontsize=7.8)
    ax2.set_ylabel("Population Vulnerability Prevalence (%)")
    ax2.set_ylim(0, 110)
    lim_cnt = zv.get("evaluable_zero_limited_auth", 0)
    blk_cnt = zv.get("non_evaluable_blocked", 0)
    thor_cnt = zv.get("evaluable_zero_thorough", 0)
    ax2.set_title("B. Authentication-Censoring Bounds (Zero-Claim Audit)", pad=64)
    ax2.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.6)
    ax2.text(0.03, 0.94,
             f"Zero-claim GCS audits (n={n_z}):\n• {lim_cnt}/{n_z} limited-auth + {blk_cnt}/{n_z} blocked\n• {thor_cnt}/{n_z} ({thor_cnt/n_z*100:.1f}%) thorough zero\n• Censored pop. share: {adj['auth_censoring_pop_share']*100:.1f}%",
             transform=ax2.transAxes, va="top", fontsize=7.3,
             bbox=dict(boxstyle="round,pad=0.38", facecolor=C_LIGHT_BG, edgecolor="#CBD5E1"))

    save_fig(fig, "fig4_measurement_sensitivity_layers")


def fig5_vulnerability_taxonomy(d: dict) -> None:
    vt = d["vuln_taxonomy"]["pooled"]
    v_keys = [
        "broken_access_control_idor",
        "secret_data_exposure",
        "injection_rce_ssrf",
        "auth_session_bypass",
        "xss_csrf_cors_client",
        "misconfig_admin_storage",
        "business_logic_payment",
    ]
    v_short = [
        "Access Ctrl\n/ IDOR",
        "Secret / Data\nExposure",
        "Injection /\nRCE / SSRF",
        "Auth / Session\nBypass",
        "XSS / CSRF\n/ Client",
        "Misconfig /\nAdmin / Cloud",
        "Business Logic\n/ Payment",
    ]
    rows = vt["by_sector"]
    mat = np.array([[r[vk] * 100 for vk in v_keys] for r in rows])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.0), gridspec_kw={"width_ratios": [2.7, 1.0], "wspace": 0.25})

    im = ax1.imshow(mat, cmap="YlGnBu", aspect="auto", vmin=0, vmax=45)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            val = mat[i, j]
            txt_col = "white" if val >= 25 else "#0F172A"
            ax1.text(j, i, f"{val:.1f}%", ha="center", va="center", fontsize=8.0, color=txt_col, fontweight="bold" if val >= 20 else "normal")

    ax1.set_xticks(np.arange(len(v_short)))
    ax1.set_xticklabels(v_short, fontsize=8.0)
    ax1.set_yticks(np.arange(len(rows)))
    ax1.set_yticklabels([f"{SHORT_VERT[r['key']]} (n={r['n_pos']})" for r in rows], fontsize=8.3)
    ax1.set_title(f"A. Lead Vulnerability Class Share by Sector (Pooled Positive Runs, N={vt['n_positive']:,})", pad=14)
    cbar = fig.colorbar(im, ax=ax1, fraction=0.032, pad=0.03)
    cbar.set_label("Row Share (%)", fontsize=8.0)

    # Panel B: Unauthenticated Exploit Share
    y = np.arange(len(rows))
    unauth = [r["unauth_exploit_share"] * 100 for r in rows]
    auth_req = [100.0 - u for u in unauth]
    ax2.barh(y, unauth, color=C_CORAL, alpha=0.88, height=0.66, label="Unauthenticated Exploit")
    ax2.barh(y, auth_req, left=unauth, color=C_NAVY, alpha=0.82, height=0.66, label="Self-Reg / Auth Required")
    for i, u in enumerate(unauth):
        ax2.text(u / 2, i, f"{u:.0f}%", ha="center", va="center", color="white", fontsize=7.8, fontweight="bold")
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 100)
    ax2.set_xlabel("Share of Positive Runs (%)")
    ax2.set_title("B. Lead Exploit Auth Tier", pad=14)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.6)

    save_fig(fig, "fig5_vulnerability_taxonomy")


def fig6_yield_vs_operational_priority(d: dict) -> None:
    q4 = d["q4_operational_priority"]
    rows = q4["by_sector"]
    ols = q4["ols_queue_pct"]["coefs"]
    omni = q4["ols_queue_pct"]["sector_omnibus_f"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0), gridspec_kw={"width_ratios": [1.2, 1.0], "wspace": 0.50})

    # Panel A: Technical High/Crit Yield vs External Top-Quartile Priority, colored by Live Human Reply Rate
    x = np.array([r["layer_a_hc_rate"] * 100 for r in rows])
    y = np.array([r["top_q_rate_of_ext"] * 100 for r in rows])
    rep = np.array([r["reply_rate_of_ext"] * 100 for r in rows])
    sz = np.array([max(75, r["n_external"] * 0.65) for r in rows])

    ax1.grid(True, linestyle="--", alpha=0.75, zorder=0)
    ax1.axvline(np.median(x), color="#94A3B8", linestyle=":", linewidth=1.0)
    ax1.axhline(np.median(y), color="#94A3B8", linestyle=":", linewidth=1.0)

    sc = ax1.scatter(x, y, s=sz, c=rep, cmap="viridis", alpha=0.90, edgecolors="#0F172A", linewidths=0.9, zorder=4)
    cbar = fig.colorbar(sc, ax=ax1, fraction=0.042, pad=0.03)
    cbar.set_label("Live Human Reply Rate (%)", fontsize=8.0)

    label_pos = {
        "logistics_transport": (53.2, 31.3),
        "media_telecom_marketing": (49.8, 28.0),
        "horizontal_tech": (35.0, 27.6),
        "healthcare": (43.8, 23.8),
        "professional_business": (43.8, 20.6),
        "finance": (36.8, 15.6),
        "real_estate_hospitality": (54.4, 22.3),
        "industrial_energy": (44.0, 17.5),
        "retail_commerce": (42.8, 14.3),
        "education_gov_nonprofit": (48.0, 11.2),
    }
    for r in rows:
        k = r["key"]
        px, py = r["layer_a_hc_rate"] * 100, r["top_q_rate_of_ext"] * 100
        tx, ty = label_pos.get(k, (px + 0.8, py + 0.8))
        ax1.annotate(
            f"{SHORT_VERT[k]} ({r['reply_rate_of_ext']*100:.1f}%)",
            (px, py),
            xytext=(tx, ty),
            fontsize=7.3,
            color="#0F172A",
            fontweight="bold" if k in ("education_gov_nonprofit", "retail_commerce", "horizontal_tech", "finance") else "normal",
            arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.7, shrinkA=0, shrinkB=5),
        )

    ax1.set_xlabel("Technical High/Critical Finding Yield (% of Assessed)")
    ax1.set_ylabel("External Top-Quartile Priority Rate (% of Ranked)")
    ax1.set_xlim(33.5, 62.5)
    ax1.set_ylim(10.0, 34.0)
    rho = q4["yield_vs_top_q_spearman"]["rho"]
    p_rho = q4["yield_vs_top_q_spearman"]["p_value"]
    ax1.set_title(f"A. Yield vs. Priority (ρ = {rho:.2f}, p = {p_rho:.2f})")

    # Panel B: Conditional OLS Queue Percentile Coefficients vs Finance
    sec_coefs = []
    for k, lbl in SHORT_VERT.items():
        if k == "finance":
            continue
        ck = f"C(vertical_domain, Treatment('finance'))[T.{k}]"
        if ck in ols:
            c = ols[ck]
            sec_coefs.append((lbl, c["coef"], c["ci"][0], c["ci"][1], c["p_value"], c.get("p_holm", 1.0)))
    sec_coefs.sort(key=lambda t: t[1])

    y2 = np.arange(len(sec_coefs))
    ax2.grid(axis="x", linestyle="--", alpha=0.8, zorder=0)
    ax2.axvline(0.0, color="#334155", linestyle="-", linewidth=1.0)
    for i, (lbl, coef, lo, hi, pv, pholm) in enumerate(sec_coefs):
        col = C_TEAL if coef > 0 and pv < 0.05 else (C_CORAL if coef < 0 and pv < 0.10 else C_SLATE)
        ax2.errorbar(coef, i, xerr=[[coef - lo], [hi - coef]], fmt="o", color=col, ecolor=col, capsize=3, markersize=6, elinewidth=1.4, zorder=4)
        sign = "+" if coef > 0 else ""
        sig = "†" if pv < 0.05 else ""
        ax2.text(hi + 0.35, i, f"{sign}{coef:.1f} pp{sig}", va="center", fontsize=7.6, color=col, fontweight="bold" if pv < 0.05 else "normal")

    ax2.set_yticks(y2)
    ax2.set_yticklabels([t[0] for t in sec_coefs], fontsize=8.0)
    ax2.set_xlabel("Conditional Queue Percentile vs. Finance (pp, 95% HC3 CI)")
    ax2.set_xlim(-9.5, 11.8)
    ax2.set_title(f"B. Adj. Queue Δ (Omnibus F={omni['f_stat']:.2f}, p={omni['p_value']:.3f})")

    save_fig(fig, "fig6_yield_vs_operational_priority")


def main() -> None:
    with open(RESULTS_JSON) as f:
        d = json.load(f)
    fig1_sector_replication_and_vsaas(d)
    fig2_confounding_and_posture(d)
    fig3_measurement_pitfalls(d)
    fig4_measurement_sensitivity(d)
    fig5_vulnerability_taxonomy(d)
    fig6_yield_vs_operational_priority(d)
    print(f"All 6 polished sequential figures written to {FIG_DIR}")


if __name__ == "__main__":
    main()
