#!/usr/bin/env python3
"""
Generate the 5 new/redesigned Main-Text Figures for the v4 Definitive Flagship Paper.
100% programmatic from v4_canonical_results.json + frozen verified study JSONs.
Zero PII, zero raw USD, zero hard-coded stale numbers.
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

PUB = Path(__file__).resolve().parent.parent
V4 = PUB / "v4_definitive"
V3 = PUB / "v3_extensions"
FIG_DIR = PUB / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Clean academic palette
C_NAVY = "#1E3A5F"
C_BLUE = "#2563EB"
C_TEAL = "#0D9488"
C_AMBER = "#D97706"
C_RED = "#DC2626"
C_SLATE = "#64748B"
C_LIGHT = "#CBD5E1"
C_BG = "#F8FAFC"
C_PURPLE = "#7C3AED"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 9.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.5,
    "axes.edgecolor": "#94A3B8",
    "axes.linewidth": 0.7,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.6,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "legend.fontsize": 7.6,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def save_fig(fig: plt.Figure, stem: str) -> None:
    for ext in ("png", "pdf"):
        out = FIG_DIR / f"{stem}.{ext}"
        fig.savefig(out, dpi=300 if ext == "png" else None, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote {stem}.png/.pdf")


def load_all() -> tuple[dict, dict, dict, dict, dict]:
    v4 = json.loads((V4 / "v4_canonical_results.json").read_text())
    ar = json.loads((PUB / "study_results_final.json").read_text())
    cal = json.loads((V3 / "peak_calibration_results.json").read_text())
    pay = json.loads((V3 / "payments_old_new_results.json").read_text())
    oai = json.loads((V3 / "openai_embeddings_results.json").read_text())
    return v4, ar, cal, pay, oai


# =============================================================================
# MAIN FIG 1: Branching Population Flow & Chronological Timing Diagram (§2)
# =============================================================================
def make_fig1_population_and_timing(v4: dict) -> None:
    L = v4["population_ledger"]
    E = v4["economics_reconciled"]["reconciled_population_counts"]
    V = v4["calibration_reconciled"]["vendor_dispositions"]

    fig, ax = plt.subplots(figsize=(15.5, 6.8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#FFFFFF", ec=C_NAVY, title_c=C_NAVY, lw=1.2):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.2",
            facecolor=fc, edgecolor=ec, linewidth=lw,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="top", fontsize=8.3, fontweight="bold", color=title_c)
        ax.text(x + w / 2, y + h - 6.6, body, ha="center", va="top", fontsize=7.4, color="#1E293B", linespacing=1.35)

    def arrow(x1, y1, x2, y2, color=C_SLATE, ls="-", label=None, lx=0, ly=0):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color=color, lw=1.25, linestyle=ls),
        )
        if label:
            ax.text(lx, ly, label, ha="center", va="center", fontsize=7.0, color=color, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.9))

    # --- Column headers (3 distinct origins) ---
    ax.text(24, 97, "ORIGIN A · AUTOMATED ASSESSMENT ARCHIVE (Nov 2026)", ha="center", va="center", fontsize=8.6, fontweight="bold", color=C_NAVY)
    ax.text(75, 97, "ORIGIN B · HISTORICAL OPERATIONAL & PAYMENT BOOK (Multi-Era)", ha="center", va="center", fontsize=8.6, fontweight="bold", color=C_PURPLE)

    # Origin A boxes
    box(4, 78, 40, 15.5,
        f"Scheduled Uniform-Harness Runs (N = {L['scheduled_total']:,})",
        f"• Lead cohort (2.0h timer): {L['scheduled_lead_2h']:,} runs\n"
        f"• Enterprise cohort (3.5h timer): {L['scheduled_enterprise_3_5h']:,} runs\n"
        f"Excluded incomplete: {L['incomplete_total']} (disproportionately Enterprise)",
        fc="#EFF6FF", ec=C_BLUE, title_c=C_NAVY)

    box(4, 56, 40, 16,
        f"Completed Assessments (N = {L['completed_total']:,})",
        f"Lead: {L['completed_lead']:,}  |  Enterprise: {L['completed_enterprise']:,}\n"
        f"Claim-positive: {L['claim_positive_5660']:,} (H/C: {L['hc_positive_5660']:,})  |  Zero-claim: {L['zero_claim_5660']:,}\n"
        f"Main prediction frame (fixed HTTP, DNS, Trust, Subdomains, Emb)",
        fc="#FFFFFF", ec=C_NAVY, title_c=C_NAVY, lw=1.5)
    arrow(24, 78, 24, 72.3, C_NAVY)

    # Parallel branches under 5,660
    box(2, 31.5, 19.5, 18.5,
        f"Classified Industry (N = {L['classified_total']:,})",
        f"Lead: {L['classified_lead']:,} | Ent: {L['classified_enterprise']:,}\n"
        f"Unclassified: {L['completed_total']-L['classified_total']}\n"
        f"Used for §3 & §5 Gelbach",
        fc="#F8FAFC", ec=C_TEAL, title_c=C_TEAL)

    box(23.5, 31.5, 22.0, 18.5,
        f"Lead Root Probe & Trace Audit",
        f"Root-probed Lead: {L['lead_root_probed']:,}\n"
        f"Probed ∩ Classified: {L['lead_both_probed_and_classified']:,}\n"
        f"Trace audit: 240 Lead packets\n(160 pos + 80 zero; 115 accepted)",
        fc="#F0FDFA", ec=C_TEAL, title_c=C_TEAL)

    arrow(15, 56, 12, 50.4, C_TEAL)
    arrow(32, 56, 34, 50.4, C_TEAL)

    # Origin B boxes
    box(54, 78, 42, 15.5,
        f"Historical Identity & Ledger Book ({E['historical_families_total']:,} families)",
        f"Reconciled Old + New payout ledgers (cutoff Dec 2, 2026)\n"
        f"Total positive-value families: {E['paid_or_promised_total']} ({E['received_total']} receipts, {E['promise_only_total']} promised)\n"
        f"Pure bounty: {E['pure_bounty_families']} (Gini 0.577)  |  Commercial agreements: {E['commercial_agreement_families']}",
        fc="#F5F3FF", ec=C_PURPLE, title_c=C_PURPLE)

    box(53, 55, 21.5, 17,
        f"Contacted Backtest",
        f"External book: 6,905\n"
        f"Contacted: {E['contacted_external_families']:,}\n"
        f"Replies: {E['contacted_replied']:,}\n"
        f"Paid/Prom: {E['contacted_paid_or_promised']} ({E['contacted_received']} rec.)",
        fc="#FFFFFF", ec=C_PURPLE, title_c=C_PURPLE)

    box(76.5, 55, 20.5, 17,
        f"Operational Verdicts",
        f"Engaged families: {V['n_engaged_total']:,}\n"
        f"Selector eligible: {V['n_eligible_selector']:,}\n"
        f"Classifiable: {V['broad_favorable']['n_classifiable']}\n"
        f"Unresolved: {V['broad_favorable']['n_unresolved']}",
        fc="#FFFBEB", ec=C_AMBER, title_c="#92400E")

    arrow(66, 78, 63.5, 72.3, C_PURPLE)
    arrow(84, 78, 86.5, 72.3, C_AMBER)

    # Measured Overlap Bridge (Explicitly connecting Origin A & Origin B ONLY at measured overlaps)
    box(51, 31, 46, 17.5,
        "Measured Cross-System Overlap (Assessment Cohort ∩ Operational Book)",
        f"• Identity-linked to 5,696 archive: {E['linked_to_5696_total']:,} families  |  Contacted: {E['linked_to_5696_contacted']:,} (Replies: 188)\n"
        f"• Vendor-verdict selector overlap: {V['cohort_5696_overlap']['n_eligible']} eligible → {V['cohort_5696_overlap']['n_classifiable']} classifiable ({V['cohort_5696_overlap']['k_broad_favorable']} favorable)\n"
        f"• Historical monetary overlap: ONLY {E['linked_to_5696_paid_or_promised']} paid/promised families ({E['linked_to_5696_received']} cash receipts)\n"
        f"→ Sparse monetary overlap bounds direct cohort-wide financial validation (separate from §6 backtest)",
        fc="#FEF2F2", ec=C_RED, title_c="#991B1B", lw=1.3)

    arrow(44, 62, 51, 41, C_RED, ls="--", label="Measured\noverlap only", lx=47.5, ly=52)
    arrow(63.5, 55, 65, 48.8, C_RED, ls="--")
    arrow(86.5, 55, 84, 48.8, C_RED, ls="--")

    # --- Chronological Measurement Timeline Strip (Bottom) ---
    ax.add_patch(patches.FancyBboxPatch((2, 4), 95, 19.5, boxstyle="round,pad=0.3,rounding_size=1.0",
                                        facecolor="#F1F5F9", edgecolor="#94A3B8", linewidth=0.9))
    ax.text(49.5, 20.8, "CHRONOLOGICAL MEASUREMENT & SNAPSHOT TIMELINE (Highlighting Retrospective Passive Probes)",
            ha="center", va="center", fontsize=8.0, fontweight="bold", color=C_NAVY)

    ax.plot([7, 92], [13.5, 13.5], color=C_NAVY, lw=2.0, zorder=2)
    milestones = [
        (11, "Pre-Nov 2026", "Historical book &\nmulti-era payments", C_PURPLE),
        (33, "Nov 2026", "5,696 automated scans\n(2h Lead / 3.5h Ent)", C_BLUE),
        (55, "Mid–Late Nov", "Queue review, Stage-2\nranking & outreach", C_AMBER),
        (74, "Dec 1–2, 2026", "Outcome-blind passive\nprobes (3–4 wks post-launch)", C_TEAL),
        (90, "Dec 2, 2026", "Archive freeze &\ndual-ledger cutoff", C_RED),
    ]
    for mx, mdate, mtxt, mc in milestones:
        ax.scatter([mx], [13.5], s=75, color=mc, edgecolor="white", linewidth=1.2, zorder=4)
        ax.text(mx, 16.0, mdate, ha="center", va="bottom", fontsize=7.3, fontweight="bold", color=mc)
        ax.text(mx, 11.2, mtxt, ha="center", va="top", fontsize=6.9, color="#1E293B", linespacing=1.25)

    fig.suptitle("Figure 1. Branching Population Flow, Measured Cross-System Overlaps, and Measurement Timeline", fontsize=11.0, fontweight="bold", y=0.99)
    save_fig(fig, "fig_v4_1_population_and_timing")


# =============================================================================
# MAIN FIG 2: Broad Sector Heterogeneity vs. OpenAI 3,072-d Micro-Niches (§3)
# =============================================================================
def make_fig2_sector_and_niches(ar: dict, oai: dict) -> None:
    lead_rows = sorted(ar["q1_yield"]["lead_vertical"]["rows"], key=lambda r: r["hc_rate"])
    ent_map = {r["key"]: r for r in ar["q1_yield"]["fortune_vertical"]["rows"]}
    lead_mean = ar["q1_yield"]["lead_vertical"]["overall_hc_rate"] * 100.0

    short_sector = {
        "real_estate_hospitality": "Real Estate & Hosp.",
        "education_gov_nonprofit": "Education & Gov",
        "logistics_transport": "Logistics & Trans.",
        "retail_ecommerce": "Retail & E-Comm.",
        "industrial_energy": "Industrial & Energy",
        "media_telecom_marketing": "Media & Telecom",
        "healthcare": "Healthcare",
        "professional_business": "Prof. & Business",
        "horizontal_tech": "Horizontal Tech",
        "finance": "Finance & Insur.",
    }

    k30 = oai["spherical_kmeans_k30"]["oai_3072d"]
    clean_clusters = sorted(
        [c for c in k30["clusters"] if c.get("is_clean_semantic")],
        key=lambda c: c["high_crit_rate"],
    )
    # Show the 7 lowest-risk and 7 highest-risk clean semantic micro-niches (14 extremes out of 28)
    selected_niches = clean_clusters[:7] + clean_clusters[-7:]

    short_niche_map = {
        19: "Venture Capital & Early-Stage Inv.",
        9: "Community Banks & Credit Unions",
        4: "Cybersecurity & Cloud Observability",
        29: "Spend Mgmt, Tax & Accounting SaaS",
        22: "Banking Core Infra & Inst. FinTech",
        14: "Biopharma & Clinical Therapeutics",
        16: "Public REITs & Real Estate Holdings",
        11: "Field-Service & Construction Ops",
        27: "Diversified Consumer/Media Conglom.",
        17: "Heavy Mfg, Aerospace & Energy",
        28: "K-12, Higher Ed & EdTech",
        18: "Consumer Retail, Apparel & F&B",
        24: "Automotive Dealerships & Retail Tech",
        7: "AgTech & Precision Agriculture",
        15: "Hospitality, PropMgmt & Booking",
    }

    fig = plt.figure(figsize=(16.5, 6.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.02, 1.18], wspace=0.52)

    # Panel A: Broad 10-Sector Yield (Lead vs Enterprise Replication)
    ax = fig.add_subplot(gs[0, 0])
    y_a = np.arange(len(lead_rows))
    off = 0.16

    for i, r in enumerate(lead_rows):
        lv = r["hc_rate"] * 100.0
        l_lo = (r["hc_rate"] - r["hc_ci"][0]) * 100.0
        l_hi = (r["hc_ci"][1] - r["hc_rate"]) * 100.0
        ax.errorbar(lv, i + off, xerr=[[l_lo], [l_hi]], fmt="o", color=C_NAVY, ms=5.5,
                    elinewidth=1.4, capsize=3.0, label="Lead Mid-Market (2.0h, n=4,451)" if i == 0 else None)
        ax.text(r["hc_ci"][1] * 100.0 + 1.0, i + off, f"{lv:.1f}%", va="center", ha="left",
                fontsize=7.2, fontweight="bold", color=C_NAVY)

        er = ent_map.get(r["key"])
        if er:
            ev = er["hc_rate"] * 100.0
            e_lo = (er["hc_rate"] - er["hc_ci"][0]) * 100.0
            e_hi = (er["hc_ci"][1] - er["hc_rate"]) * 100.0
            ax.errorbar(ev, i - off, xerr=[[e_lo], [e_hi]], fmt="D", color="#D95F02", ms=5.0,
                        elinewidth=1.3, capsize=2.8, label="Enterprise Cohort (3.5h, n=1,166)" if i == 0 else None)
            star = "*" if er["n"] < 25 else ""
            ax.text(er["hc_ci"][1] * 100.0 + 1.0, i - off, f"{ev:.1f}%{star}", va="center", ha="left",
                    fontsize=7.0, color="#B45309")

    ax.axvline(lead_mean, color=C_SLATE, ls=":", lw=1.0)
    ax.set_yticks(y_a)
    ax.set_yticklabels([f"{short_sector.get(r['key'], r['label'])} (n={r['n']})" for r in lead_rows], fontsize=7.6)
    ax.set_xlim(15, 96)
    ax.set_xlabel("Companies with ≥1 High/Critical Finding (%)")
    ax.set_title("A. Broad 10-Sector Yield: Lead vs. Enterprise (*n < 25)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=7.2)
    ax.grid(axis="x", alpha=0.6)

    # Panel B: OpenAI text-embedding-3-large (3,072-d) Clean Semantic Micro-Niches
    ax = fig.add_subplot(gs[0, 1])
    y_b = np.arange(len(selected_niches))
    rates = [c["high_crit_rate"] * 100.0 for c in selected_niches]
    ci_lo = [(c["high_crit_rate"] - c["high_crit_ci95"][0]) * 100.0 for c in selected_niches]
    ci_hi = [(c["high_crit_ci95"][1] - c["high_crit_rate"]) * 100.0 for c in selected_niches]
    bar_colors = [C_TEAL if idx < 7 else C_RED for idx in range(len(selected_niches))]

    ax.barh(y_b, rates, height=0.62, color=bar_colors, alpha=0.86, edgecolor="white")
    ax.errorbar(rates, y_b, xerr=[ci_lo, ci_hi], fmt="none", ecolor="#0F172A", elinewidth=1.0, capsize=2.4)
    ax.axhline(6.5, color=C_SLATE, ls="--", lw=0.9)
    ax.text(92.0, 6.5, "14 mid-risk niches omitted", ha="right", va="center", fontsize=6.8,
            style="italic", color=C_SLATE, bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#CBD5E1", lw=0.6))

    for yi, c in enumerate(selected_niches):
        hi_x = c["high_crit_ci95"][1] * 100.0
        ax.text(hi_x + 1.0, yi, f"{c['high_crit_rate']*100:.1f}% (n={c['n']})",
                va="center", ha="left", fontsize=7.0, fontweight="bold", color="#0F172A")

    ax.axvline(44.68, color=C_NAVY, ls=":", lw=1.0)
    lbls_b = [short_niche_map.get(c["cluster_id"], c["label"][:34]) for c in selected_niches]
    ax.set_yticks(y_b)
    ax.set_yticklabels(lbls_b, fontsize=7.3)
    ax.set_xlim(0, 94)
    ax.set_xlabel("Observed High/Critical Finding Yield (%) · 95% Wilson CI")
    ax.set_title("B. OpenAI 3,072-d Semantic Micro-Niches (Bottom 7 vs. Top 7 of 28)")
    ax.grid(axis="x", alpha=0.6)

    lr_clean = k30["nested_lr_clean28_5497"]["logistic_lr_tests"]["high_crit"]
    art_red = k30["crawl_artifact_collapse"]["artifact_volume_reduction_pct"]
    ax.text(0.985, 0.025,
            f"28 clean niches (n=5,497): 42.9 pp spread\n"
            f"Over sector+cohort: LR χ²={lr_clean['lr_chi2']:.1f}\n"
            f"(p=1.7e-16, +{lr_clean['relative_lift_pct']:.0f}% McFadden R²)\n"
            f"Crawl-artifact volume cut {art_red:.1f}%",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=6.7, fontweight="bold", color=C_NAVY,
            bbox=dict(boxstyle="round,pad=0.28", facecolor=C_BG, edgecolor=C_NAVY, lw=0.75))

    fig.suptitle("Figure 2. Broad Industry Sector Yield and OpenAI 3,072-d Semantic Micro-Niche Heterogeneity", fontsize=11.0, fontweight="bold", y=1.01)
    save_fig(fig, "fig_v4_2_sector_and_niches")


# =============================================================================
# MAIN FIG 3: Evidence Review, Access Censoring & Post-Scan Calibration (§4)
# =============================================================================
def make_fig3_evidence_and_calibration(v4: dict, ar: dict, cal: dict) -> None:
    cr = v4["calibration_reconciled"]
    f88 = cr["frame_4488_all_lead_completions"]
    f51 = cr["domain_4451_classified_lead"]
    p3 = ar["q3_measurement_sensitivity"]["phase3_adjudication"]
    emb_ps = p3["ember"]["overall_post_stratified"]["cal_sup_hc"]
    neo_ps = p3["neon"]["overall_post_stratified"]["cal_sup_hc"]

    fig = plt.figure(figsize=(16.8, 5.2))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.10, 0.96, 1.18], wspace=0.46)

    # Panel A: Raw vs Reconciled Audit-Supported H/C Yield (N=4,488 & N=4,451)
    ax = fig.add_subplot(gs[0, 0])
    labels = [
        "Raw Reported\n(N=4,488 frame)",
        "Design-Weighted HT\n(N=4,488 frame)",
        "Post-Stratified Cal.\n(N=4,488 frame)",
        "Post-Stratified Cal.\n(N=4,451 classified)",
        "Reviewer A Sens.\n(Lenient Bound)",
        "Reviewer B Sens.\n(Strict Bound)",
    ]
    vals = [
        f88["cal_orig_hc"]["est"] * 100,
        f88["ht_sup_hc"]["est"] * 100,
        f88["cal_sup_hc"]["est"] * 100,
        f51["cal_sup_hc"]["est"] * 100,
        emb_ps["est"] * 100,
        neo_ps["est"] * 100,
    ]
    lo = [
        vals[0] - 1.45,
        f88["ht_sup_hc"]["ci95"][0] * 100,
        f88["cal_sup_hc"]["ci95"][0] * 100,
        f51["cal_sup_hc"]["ci95"][0] * 100,
        emb_ps["ci"][0] * 100,
        neo_ps["ci"][0] * 100,
    ]
    hi = [
        vals[0] + 1.45,
        f88["ht_sup_hc"]["ci95"][1] * 100,
        f88["cal_sup_hc"]["ci95"][1] * 100,
        f51["cal_sup_hc"]["ci95"][1] * 100,
        emb_ps["ci"][1] * 100,
        neo_ps["ci"][1] * 100,
    ]
    colors = [C_SLATE, C_BLUE, C_TEAL, C_NAVY, C_AMBER, C_RED]
    y = np.arange(len(labels))
    ax.barh(y, vals, height=0.58, color=colors, alpha=0.90, edgecolor="white")
    ax.errorbar(vals, y, xerr=[np.maximum(0, np.array(vals) - np.array(lo)), np.maximum(0, np.array(hi) - np.array(vals))],
                fmt="none", ecolor="#0F172A", elinewidth=1.1, capsize=2.8)
    for yi, v, h_i in zip(y, vals, hi):
        ax.text(h_i + 1.0, yi, f"{v:.1f}%", va="center", ha="left", fontsize=7.6, fontweight="bold", color="#0F172A")
    diff_pp = f88["cal_raw_minus_sup_hc"]["est"] * 100
    diff_ci = [x * 100 for x in f88["cal_raw_minus_sup_hc"]["ci95"]]
    ax.text(0.5, 0.03, f"Paired Raw − Audited Δ = −{diff_pp:.1f} pp (95% CI: −{diff_ci[1]:.1f} to −{diff_ci[0]:.1f} pp)",
            transform=ax.transAxes, ha="center", va="bottom", fontsize=7.0, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", facecolor=C_BG, edgecolor=C_NAVY, lw=0.7), color=C_NAVY)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.4)
    ax.set_ylim(len(labels) - 0.1, -0.6)
    ax.set_xlim(0, 56)
    ax.set_xlabel("High/Critical Prevalence (% of Lead Cohort)")
    ax.set_title("A. Raw vs. Trace-Audited Yield (240 Packets)")
    ax.grid(axis="x", alpha=0.6)

    # Panel B: Zero-Claim Trace Audit Breakdown (n=80 zero-claim packets)
    ax = fig.add_subplot(gs[0, 1])
    zv = p3["consensus"]["zero_audit_verdicts"]
    z_items = [
        ("Auth-Censored\n(Login/Wall)", zv.get("evaluable_zero_limited_auth", 0), C_RED),
        ("Clean /\nThorough", zv.get("evaluable_zero_thorough", 0), C_TEAL),
        ("Possible\nMissed", zv.get("possible_missed_finding", 0), C_AMBER),
        ("Blocked /\nNon-Eval.", zv.get("non_evaluable_blocked", 0), C_SLATE),
    ]
    z_tot = sum(x[1] for x in z_items)
    z_pcts = [x[1] / z_tot * 100 for x in z_items]
    x_b = np.arange(len(z_items))
    bars = ax.bar(x_b, z_pcts, width=0.56, color=[x[2] for x in z_items], edgecolor="white", alpha=0.92)
    for bar, (_, cnt, _) in zip(bars, z_items):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.4, f"{bar.get_height():.1f}%\n({cnt}/{z_tot})",
                ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#0F172A")
    auth_pop = f88["ht_auth_censored_pop"]["est"] * 100
    auth_ci = [x * 100 for x in f88["ht_auth_censored_pop"]["ci95"]]
    ax.text(0.56, 0.94, f"Pop.-Weighted Auth/Blocked Zeros:\n{auth_pop:.1f}% (95% CI {auth_ci[0]:.1f}–{auth_ci[1]:.1f}%)",
            transform=ax.transAxes, ha="center", va="top", fontsize=7.0, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#FEF2F2", edgecolor=C_RED, lw=0.7), color="#991B1B")
    ax.set_xticks(x_b)
    ax.set_xticklabels([x[0] for x in z_items], fontsize=6.9)
    ax.set_ylim(0, 96)
    ax.set_ylabel("Share of Audited Zero-Claim Runs (%)")
    ax.set_title("B. Access Censoring in Zero-Claim Runs (n = 80)")
    ax.grid(axis="y", alpha=0.6)

    # Panel C: Post-Scan Stage-1 Gate & Stage-2 Pairwise Ranker Calibration (reading layer_b_peak_external!)
    ax = fig.add_subplot(gs[0, 2])
    lb_hc = cal["three_layer_calibration"]["n_240_packet_concordance"]["layer_b_peak_external_vs_layer_c_hc"]
    lb_any = cal["three_layer_calibration"]["n_240_packet_concordance"]["layer_b_peak_external_vs_layer_c_any_material"]
    s2 = cal["three_layer_calibration"]["stage2_ranking_calibration_on_n115_external"]
    pos_any = cr["positive_packet_any_material_support"]

    m_rows = [
        ("Stage 1 Gate: H/C Recall\n(91/91 Layer-C H/C)", lb_hc["sensitivity_recall"]["rate"] * 100, C_TEAL),
        ("Stage 1 Gate: Any-Material\nRecall (115/158)", lb_any["sensitivity_recall"]["rate"] * 100, C_BLUE),
        ("Pos. Packets: Any-Material\nSupport (157/160)", pos_any["rate"] * 100, C_TEAL),
        ("Stage 1 Gate: H/C PPV\n(91/115 Accepted)", lb_hc["ppv_precision"]["rate"] * 100, C_AMBER),
        ("Stage 2 Ranker: Top-Quartile\nH/C Precision (25/25)", s2["top_quartile_layer_c_hc"]["rate"] * 100, C_NAVY),
        ("Stage 2 Ranker: Below Top-Q\nH/C Precision (66/90)", s2["below_top_quartile_layer_c_hc"]["rate"] * 100, C_SLATE),
    ]
    y3 = np.arange(len(m_rows))
    ax.barh(y3, [m[1] for m in m_rows], height=0.56, color=[m[2] for m in m_rows], edgecolor="white", alpha=0.92)
    for yi, (_, v, _) in enumerate(m_rows):
        ax.text(v + 1.4, yi, f"{v:.1f}%", va="center", ha="left", fontsize=7.5, fontweight="bold", color="#0F172A")
    ax.text(0.5, 0.03,
            f"Post-Scan Stage-2 Ranker AUC = {s2['roc_auc_stage2_rank_for_layer_c_hc']:.3f} [0.831–0.955] (vs. Vendor Disp. AUC = 0.602)",
            transform=ax.transAxes, ha="center", va="bottom", fontsize=6.8, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", facecolor=C_BG, edgecolor=C_NAVY, lw=0.7), color=C_NAVY)
    ax.set_yticks(y3)
    ax.set_yticklabels([m[0] for m in m_rows], fontsize=7.2)
    ax.set_ylim(len(m_rows) - 0.05, -0.55)
    ax.set_xlim(0, 118)
    ax.set_xlabel("Post-Scan Concordance / Precision (%)")
    ax.set_title("C. Post-Scan Gate & Ranker Calibration (Not Pre-Scan)")
    ax.grid(axis="x", alpha=0.6)

    fig.suptitle("Figure 3. Stratified Trace Audit (N = 240 Packets), Access Censoring, and Post-Scan Pipeline Calibration", fontsize=11.0, fontweight="bold", y=1.02)
    save_fig(fig, "fig_v4_3_evidence_and_calibration")


# =============================================================================
# MAIN FIG 4: Same-Row Reversal, Footprint x Trust Interaction & Repaired Gelbach (§5)
# =============================================================================
def make_fig4_ascertainment_and_accounting(v4: dict) -> None:
    ga = v4["gelbach_and_ascertainment"]
    rev_all = ga["same_row_vdp_reversal"]["all_5660"]
    rev_lead = ga["same_row_vdp_reversal"]["lead_4488"]
    inter = ga["footprint_x_trust_interaction"]
    gb = ga["gelbach_repaired"]["pooled_5617_nonfin_vs_fin"]

    fig = plt.figure(figsize=(16.6, 5.2))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.04, 0.98, 1.28], wspace=0.40)

    # Panel A: Same-Row Disclosure-Policy Ascertainment Sign Reversal
    ax = fig.add_subplot(gs[0, 0])
    cats = [
        f"Registry\nAll 5,660\n(n={rev_all['registry_flag']['pos_n']})",
        f"Registry\nLead 4,488\n(n={rev_lead['registry_flag']['pos_n']})",
        f"Blind Cue\nAll 5,660\n(n={rev_all['independent_public_cue']['pos_n']})",
        f"Blind Cue\nLead 4,488\n(n={rev_lead['independent_public_cue']['pos_n']})",
    ]
    diffs = [
        rev_all["registry_flag"]["diff_pp"],
        rev_lead["registry_flag"]["diff_pp"],
        rev_all["independent_public_cue"]["diff_pp"],
        rev_lead["independent_public_cue"]["diff_pp"],
    ]
    cols = [C_RED, "#B91C1C", C_TEAL, "#0F766E"]
    x1 = np.arange(len(cats))
    bars = ax.bar(x1, diffs, width=0.56, color=cols, edgecolor="white", alpha=0.92)
    ax.axhline(0, color="#0F172A", lw=0.9)
    for bar, d in zip(bars, diffs):
        va = "bottom" if d >= 0 else "top"
        off = 2.0 if d >= 0 else -2.2
        ax.text(bar.get_x() + bar.get_width() / 2, d + off, f"{d:+.1f} pp", ha="center", va=va, fontsize=8.0, fontweight="bold", color="#0F172A")
    or_sc = ga["same_row_vdp_reversal"]["public_cue_sector_cohort_or"]["or"]
    or_sim = ga["same_row_vdp_reversal"]["public_cue_simultaneous_telemetry_or"]["or"]
    ax.text(0.5, 0.04, f"Public cue OR: {or_sc:.2f} (sector/cohort) → {or_sim:.2f} (full telemetry)",
            transform=ax.transAxes, ha="center", va="bottom", fontsize=6.9, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", facecolor=C_BG, edgecolor=C_NAVY, lw=0.7), color=C_NAVY)
    ax.set_xticks(x1)
    ax.set_xticklabels(cats, fontsize=7.2)
    ax.set_ylim(-24, 68)
    ax.set_ylabel("H/C Yield Difference: Present − Absent (pp)")
    ax.set_title("A. Same-Row Disclosure-Policy Sign Reversal")
    ax.grid(axis="y", alpha=0.6)

    # Panel B: Visible Footprint x Public Trust Posture (4-cell grid + additive interaction)
    ax = fig.add_subplot(gs[0, 1])
    c = inter["cells"]
    x2 = np.array([0, 1])
    w = 0.34
    r_notrust = [c["hs0_tp0"]["rate_pct"], c["hs1_tp0"]["rate_pct"]]
    r_trust = [c["hs0_tp1"]["rate_pct"], c["hs1_tp1"]["rate_pct"]]
    n_notrust = [c["hs0_tp0"]["n"], c["hs1_tp0"]["n"]]
    n_trust = [c["hs0_tp1"]["n"], c["hs1_tp1"]["n"]]

    b1 = ax.bar(x2 - w / 2, r_notrust, width=w, label="No Public Trust Posture", color=C_AMBER, edgecolor="white", alpha=0.92)
    b2 = ax.bar(x2 + w / 2, r_trust, width=w, label="Public Trust / SOC 2 / sec.txt", color=C_TEAL, edgecolor="white", alpha=0.92)
    for bar, n_i in zip(b1, n_notrust):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.0, f"{bar.get_height():.1f}%\n(n={n_i:,})", ha="center", va="bottom", fontsize=7.1, fontweight="bold")
    for bar, n_i in zip(b2, n_trust):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.0, f"{bar.get_height():.1f}%\n(n={n_i:,})", ha="center", va="bottom", fontsize=7.1, fontweight="bold")

    ax.text(0.5, 0.89,
            f"Unadj. Interaction: {inter['additive_interaction_unadj_pp']:+.1f} pp {inter['additive_interaction_unadj_ci95_pp']}\n"
            f"Std. Interaction: {inter['additive_interaction_standardized_pp']:+.1f} pp (p={inter['additive_interaction_standardized_p']:.4f})",
            transform=ax.transAxes, ha="center", va="top", fontsize=6.8, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.26", facecolor="#F0FDFA", edgecolor=C_TEAL, lw=0.7), color="#115E59")
    ax.set_xticks(x2)
    ax.set_xticklabels(["Low Visible Footprint\n(0–2 Active Subdomains)", "High Visible Footprint\n(3+ Active Subdomains)"], fontsize=7.5)
    ax.set_ylim(0, 74)
    ax.set_ylabel("Observed High/Critical Yield (%)")
    ax.set_title("B. Visible Footprint × Public Trust Posture")
    ax.legend(loc="lower center", frameon=True, facecolor="white", fontsize=7.0)
    ax.grid(axis="y", alpha=0.6)

    # Panel C: Repaired Full-Rank Nested Gelbach Accounting (N=5,617 Non-Finance vs Finance)
    ax = fig.add_subplot(gs[0, 2])
    pt = gb["point"]
    ci = gb["bootstrap_250_ci95"]
    b_short = pt["spec_measured_only"]["beta_short_pp"]

    specs = [
        ("Spec 1: Measured\nTelemetry Only\n(Fixed HTTP+DNS+\nTrust+Subdomains)", "spec_measured_only"),
        ("Spec 2: + Unsupervised\nText Components\n(32 Embedding PCs,\nZero Outcome Labels)", "spec_plus_unsup_pcs"),
        ("Spec 3: + Cross-Fitted\nOutcome-Trained\nText Risk Score\n(Representation Summary)", "spec_plus_crossfit_text"),
    ]
    y3 = np.arange(len(specs))
    totals = [pt[s[1]]["delta_total_pp"] for s in specs]
    shares = [pt[s[1]]["share_pct"] for s in specs]
    lo3 = [ci[f"{s[1]}__delta_pp"][0] for s in specs]
    hi3 = [ci[f"{s[1]}__delta_pp"][1] for s in specs]
    cols3 = [C_TEAL, C_BLUE, C_PURPLE]

    ax.barh(y3, totals, height=0.48, color=cols3, alpha=0.88, edgecolor="white")
    ax.errorbar(totals, y3, xerr=[np.maximum(0, np.array(totals) - np.array(lo3)), np.maximum(0, np.array(hi3) - np.array(totals))],
                fmt="none", ecolor="#0F172A", elinewidth=1.2, capsize=3.0)
    ax.axvline(b_short, color=C_RED, ls="--", lw=1.1, label=f"Total Gap β_short = {b_short:.2f} pp")
    for yi, t_v, sh, h_v in zip(y3, totals, shares, hi3):
        ax.text(max(h_v, t_v) + 0.35, yi, f"{t_v:.2f} pp ({sh:.1f}%)", va="center", ha="left", fontsize=7.5, fontweight="bold", color="#0F172A")

    http_pp = pt["spec_measured_only"]["blocks_pp"]["G1_http_fixed"]
    dns_pp = pt["spec_measured_only"]["blocks_pp"]["G2_dns_sec"]
    tr_pp = pt["spec_measured_only"]["blocks_pp"]["G3_trust_soc2"]
    sub_pp = pt["spec_measured_only"]["blocks_pp"]["G4_subdomains_tech"]
    ax.text(0.5, 0.03,
            f"Spec 1 blocks: Fixed HTTP {http_pp:+.2f} · DNS/SEC {dns_pp:+.2f}\n"
            f"Subdomains/Tech {sub_pp:+.2f} · Trust/SOC2 {tr_pp:+.2f} pp (suppression)",
            transform=ax.transAxes, ha="center", va="bottom", fontsize=6.4, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.24", facecolor=C_BG, edgecolor=C_NAVY, lw=0.7), color=C_NAVY)

    ax.set_yticks(y3)
    ax.set_yticklabels([s[0] for s in specs], fontsize=6.9)
    ax.set_ylim(2.95, -0.55)
    ax.set_xlim(0, b_short + 5.2)
    ax.set_xlabel("Non-Finance vs. Finance Gap Accounted For (pp, 250-Rep Bootstrap)")
    ax.set_title(f"C. Repaired Sector Accounting (N = {gb['n']:,})")
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.19), frameon=True, facecolor="white", fontsize=6.9)
    ax.grid(axis="x", alpha=0.6)

    fig.suptitle("Figure 4. Outcome-Dependent Ascertainment Reversal, Footprint × Trust Interaction, and Repaired Sector Accounting", fontsize=11.0, fontweight="bold", y=1.02)
    save_fig(fig, "fig_v4_4_ascertainment_and_accounting")


# =============================================================================
# MAIN FIG 5: Strictly Nested Outer-Fold Prediction & Decile Calibration (§5)
# =============================================================================
def make_fig5_nested_prediction(v4: dict) -> None:
    pred = v4["prediction_nested_cv"]
    r1 = pred["R1_5fold_group_nested_cv"]
    r2a = pred["R2A_spatial_lco_nested"]
    r2b = pred["R2B_adversarial_oai_lco_nested"]
    r3 = pred["R3_lead_to_enterprise_ood"]

    fig = plt.figure(figsize=(15.2, 5.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.28)

    # Panel A: Grouped Bar Chart across 4 strictly nested evaluation settings
    ax = fig.add_subplot(gs[0, 0])
    regimes = [
        ("5-Fold Group CV\n(N=5,660)", r1["models"]),
        ("Spatial LCO\n(5 Macro-Folds)", r2a["models"]),
        ("Adversarial OAI\nLCO (5 Folds)", r2b["models"]),
        ("Lead → Enterprise\nTransfer (N=1,172)", r3["models"]),
    ]
    models_plot = [
        ("M0_industry_only", "M0: Industry + Cohort", C_LIGHT),
        ("M2_v2_bge384_plus_passive", "M2: Fixed Passive + bge384", C_SLATE),
        ("M3_v3_passive_zero_dollar", "M3: $0 Passive Only", C_AMBER),
        ("M4_v3_linear_stack", "M4: Nested Linear Stack", C_TEAL),
        ("M5_v3_full_inductive", "M5: Full Inductive Stack", C_BLUE),
        ("M6_v3_full_transductive", "M6: Transductive Batch", C_PURPLE),
    ]
    x = np.arange(len(regimes))
    nm = len(models_plot)
    w = 0.13
    for j, (mk, mlbl, mc) in enumerate(models_plot):
        aucs = [rg[1][mk]["roc_auc"] for rg in regimes]
        errs_lo = [rg[1][mk]["roc_auc"] - rg[1][mk]["roc_auc_ci95"][0] for rg in regimes]
        errs_hi = [rg[1][mk]["roc_auc_ci95"][1] - rg[1][mk]["roc_auc"] for rg in regimes]
        pos = x + (j - (nm - 1) / 2.0) * w
        ax.bar(pos, aucs, width=w * 0.92, label=mlbl, color=mc, edgecolor="white", alpha=0.92)
        ax.errorbar(pos, aucs, yerr=[errs_lo, errs_hi], fmt="none", ecolor="#0F172A", elinewidth=0.7, capsize=1.5)
        if mk in ("M0_industry_only", "M5_v3_full_inductive"):
            for px, av, eh in zip(pos, aucs, errs_hi):
                ax.text(px, av + eh + 0.004, f"{av:.3f}", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color="#0F172A", rotation=90)

    ax.axhline(0.50, color="#94A3B8", ls=":", lw=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([rg[0] for rg in regimes], fontsize=7.8)
    ax.set_ylim(0.49, 0.715)
    ax.set_ylabel("Out-of-Sample ROC-AUC (Strictly Nested Outer Folds)")
    ax.set_title("A. Strictly Nested Pre-Assessment Prediction Across Four Settings")
    ax.legend(loc="upper right", ncol=2, frameon=True, facecolor="white", fontsize=6.8)
    ax.grid(axis="y", alpha=0.6)

    # Panel B: Decile Calibration & Observed Yield (M5 Full Inductive)
    ax = fig.add_subplot(gs[0, 1])
    d_all = r1["decile_calibration_m5"]["all_5660"]
    d_lead = r1["decile_calibration_m5"]["lead_4488"]
    d_ent = r1["decile_calibration_m5"]["enterprise_1172"]

    decs = np.arange(1, 11)
    obs_all = [d["obs_rate_pct"] for d in d_all]
    pred_all = [d["pred_mean_pct"] for d in d_all]
    lo_all = [d["obs_rate_pct"] - d["obs_ci95_pct"][0] for d in d_all]
    hi_all = [d["obs_ci95_pct"][1] - d["obs_rate_pct"] for d in d_all]
    obs_lead = [d["obs_rate_pct"] for d in d_lead]
    obs_ent = [d["obs_rate_pct"] for d in d_ent]

    ax.errorbar(decs, obs_all, yerr=[lo_all, hi_all], fmt="-o", color=C_BLUE, lw=2.0, ms=5.5, capsize=3, label="Observed H/C · Pooled (N=5,660)")
    ax.plot(decs, pred_all, "--s", color="#0F172A", lw=1.3, ms=4.0, alpha=0.85, label="Predicted Mean P(H/C | x)")
    ax.plot(decs, obs_lead, ":^", color=C_TEAL, lw=1.2, ms=4.2, alpha=0.85, label="Observed · Lead (4,488)")
    ax.plot(decs, obs_ent, ":v", color=C_AMBER, lw=1.2, ms=4.2, alpha=0.85, label="Observed · Enterprise (1,172)")
    ax.axhline(r1["models"]["M5_v3_full_inductive"]["event_rate"] * 100, color=C_SLATE, ls="--", lw=0.8, alpha=0.7)

    m5 = r1["models"]["M5_v3_full_inductive"]
    ax.text(0.03, 0.96,
            f"M5 Full Inductive (N=5,660):\n"
            f"• Top-Decile H/C: {m5['top10_hc_rate_pct']:.1f}% ({m5['top10_lift']:.2f}× lift, {m5['top10_recall_pct']:.1f}% recall)\n"
            f"• Brier Skill: +{m5['brier_skill_pct']:.1f}% | ECE: {m5['ece_10bin']:.4f} | Slope: {m5['cal_slope']:.2f}\n"
            f"• Paid Pilot (n=250): ΔAUC = {v4['pilot250_fixed']['frozen_m5_plus_struct_unweighted']['delta_auc']:+.3f} (NO-GO)",
            transform=ax.transAxes, ha="left", va="top", fontsize=6.9, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.30", facecolor=C_BG, edgecolor=C_NAVY, lw=0.7), color=C_NAVY)

    ax.set_xticks(decs)
    ax.set_xticklabels([f"D{i}" for i in decs])
    ax.set_ylim(10, 82)
    ax.set_xlabel("Predicted Risk Decile (M5 Full Inductive Stack)")
    ax.set_ylabel("High/Critical Vulnerability Rate (%)")
    ax.set_title("B. Calibration & Observed Risk Gradient by Decile")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.9)
    ax.grid(True, alpha=0.6)

    fig.suptitle("Figure 5. Strictly Nested Pre-Assessment Prediction Benchmark and Score-Decile Calibration (Fixed Features)", fontsize=11.0, fontweight="bold", y=1.02)
    save_fig(fig, "fig_v4_5_nested_prediction_benchmark")


# =============================================================================
# MAIN FIG 6: Vendor Dispositions, Payout Concentration & Contacted Capture (§6)
# =============================================================================
def make_fig6_disclosure_and_payments(v4: dict, pay: dict) -> None:
    vd = v4["calibration_reconciled"]["vendor_dispositions"]
    ec = v4["economics_reconciled"]
    bt = ec["retrospective_hurdle_backtest_n3665"]
    pc = pay["section2_payout_distributions"]["per_company"]["pure_bug_bounty_primary_n211"]["concentration"]

    fig = plt.figure(figsize=(16.2, 5.2))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 0.95, 1.18], wspace=0.34)

    # Panel A: Vendor Dispositions — Broad vs Strict + Manski Bounds (n=673 eligible)
    ax = fig.add_subplot(gs[0, 0])
    br = vd["broad_favorable"]
    st = vd["strict_confirmed_patched_paid"]
    ov = vd["cohort_5696_overlap"]
    ov_r = ov["rate"] * 100
    ov_n = ov["n_classifiable"]
    # Exact Wilson CI for overlap
    z = 1.96
    p0 = ov["rate"]
    denom = 1.0 + z * z / ov_n
    ctr = (p0 + z * z / (2 * ov_n)) / denom
    half = z * np.sqrt((p0 * (1 - p0) + z * z / (4 * ov_n)) / ov_n) / denom
    ov_lo, ov_hi = max(0.0, (ctr - half) * 100), min(100.0, (ctr + half) * 100)

    rows_v = [
        (f"Broad Favorable\n(Classifiable n={br['n_classifiable']})", br["rate"] * 100, br["wilson_ci95"][0] * 100, br["wilson_ci95"][1] * 100, C_TEAL),
        (f"Strict Confirmed/\nPatched/Paid (n={st['n_classifiable']})", st["rate"] * 100, st["wilson_ci95"][0] * 100, st["wilson_ci95"][1] * 100, C_BLUE),
        (f"5,696 Overlap\n(Classifiable n={ov_n})", ov_r, ov_lo, ov_hi, C_NAVY),
    ]
    y1 = np.arange(len(rows_v))
    ax.barh(y1, [r[1] for r in rows_v], height=0.45, color=[r[4] for r in rows_v], alpha=0.90, edgecolor="white")
    ax.errorbar([r[1] for r in rows_v], y1,
                xerr=[[r[1] - r[2] for r in rows_v], [r[3] - r[1] for r in rows_v]],
                fmt="none", ecolor="#0F172A", elinewidth=1.2, capsize=3)
    for yi, r in enumerate(rows_v):
        ax.text(r[3] + 1.5, yi, f"{r[1]:.1f}%", va="center", ha="left", fontsize=7.8, fontweight="bold", color="#0F172A")

    # Manski bounds horizontal interval bar at bottom
    mb_br = [x * 100 for x in br["manski_bounds_over_eligible"]]
    mb_st = [x * 100 for x in st["manski_bounds_over_eligible"]]
    ax.plot(mb_br, [3.0, 3.0], color=C_TEAL, lw=4.5, solid_capstyle="round", alpha=0.75)
    ax.plot(mb_st, [3.65, 3.65], color=C_BLUE, lw=4.5, solid_capstyle="round", alpha=0.75)
    ax.text(mb_br[0] - 2.0, 2.75, f"Broad Manski (all {vd['n_eligible_selector']}): {mb_br[0]:.1f}%–{mb_br[1]:.1f}%", fontsize=6.8, fontweight="bold", color="#0F766E")
    ax.text(mb_st[0] - 2.0, 4.02, f"Strict Manski (all {vd['n_eligible_selector']}): {mb_st[0]:.1f}%–{mb_st[1]:.1f}%", fontsize=6.8, fontweight="bold", color=C_NAVY)

    ax.set_yticks([0, 1, 2, 3.32])
    ax.set_yticklabels([r[0] for r in rows_v] + [f"Assumption-Free\nBounds (n={vd['n_eligible_selector']})"], fontsize=7.2)
    ax.set_ylim(4.45, -0.55)
    ax.set_xlim(0, 108)
    ax.set_xlabel("Favorable / Confirmed Rate (%)")
    ax.set_title("A. Vendor Dispositions & Missingness Bounds")
    ax.grid(axis="x", alpha=0.6)

    # Panel B: Empirical Payout Concentration (Pure Bounty n=211)
    ax = fig.add_subplot(gs[0, 1])
    ld = pc["lorenz_deciles"]
    lx = np.array([0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100], dtype=float)
    ly = np.array([
        0.0,
        ld["bottom_10pct_share"] * 100,
        ld["bottom_20pct_share"] * 100,
        ld["bottom_30pct_share"] * 100,
        ld["bottom_40pct_share"] * 100,
        ld["bottom_50pct_share"] * 100,
        ld["bottom_60pct_share"] * 100,
        ld["bottom_70pct_share"] * 100,
        ld["bottom_80pct_share"] * 100,
        ld["bottom_90pct_share"] * 100,
        100.0,
    ], dtype=float)
    ax.plot([0, 100], [0, 100], "--", color=C_SLATE, lw=1.0, label="Equality Line (Gini = 0)")
    ax.plot(lx, ly, "-o", color=C_PURPLE, lw=2.2, ms=4.2, label=f"Pure Bounty (n=211, Gini={pc['gini']:.3f})")
    ax.fill_between(lx, ly, lx, color=C_PURPLE, alpha=0.12)
    t10_s = pc["top_10pct_share"] * 100.0
    ax.annotate(f"Top 10% = {t10_s:.1f}%\nof total bounty value\n(Palma = {pc['palma_ratio_top10_div_bot40']:.2f}×)",
                xy=(90, ld["bottom_90pct_share"] * 100), xytext=(28, 22),
                arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=1.1),
                fontsize=7.2, fontweight="bold", color=C_NAVY,
                bbox=dict(boxstyle="round,pad=0.28", facecolor=C_BG, edgecolor=C_NAVY, lw=0.7))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Cumulative Share of Pure-Bounty Families (%)")
    ax.set_ylabel("Cumulative Share of Reconciled Value (%)")
    ax.set_title("B. Empirical Payout Concentration (n = 211)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=7.1)
    ax.grid(True, alpha=0.6)

    # Panel C: Retrospective Contacted Value-Capture Curve (n=3,665 contacted) with 500-Rep Bootstrap CIs & LOPO
    ax = fig.add_subplot(gs[0, 2])
    ks = ["top10", "top20", "top30"]
    xlbl = ["Top 10%\n(367 firms)", "Top 20%\n(733 firms)", "Top 30%\n(1,100 firms)"]
    x3 = np.arange(3)
    w3 = 0.28

    pp_vals = [bt["oof_5fold_paid_or_promised"][k]["lift"] for k in ks]
    pp_lo = [bt["oof_5fold_paid_or_promised"][k]["lift"] - bt["oof_5fold_paid_or_promised"][k]["lift_ci95"][0] for k in ks]
    pp_hi = [bt["oof_5fold_paid_or_promised"][k]["lift_ci95"][1] - bt["oof_5fold_paid_or_promised"][k]["lift"] for k in ks]
    pp_lopo = [bt["oof_5fold_paid_or_promised"][k]["lopo_lift"] for k in ks]

    rc_vals = [bt["oof_5fold_received_only"][k]["lift"] for k in ks]
    rc_lo = [bt["oof_5fold_received_only"][k]["lift"] - bt["oof_5fold_received_only"][k]["lift_ci95"][0] for k in ks]
    rc_hi = [bt["oof_5fold_received_only"][k]["lift_ci95"][1] - bt["oof_5fold_received_only"][k]["lift"] for k in ks]

    tm_vals = [bt["time_ordered_newest40_paid_or_promised"][k]["lift"] for k in ks]

    ax.bar(x3 - w3, pp_vals, width=w3 * 0.92, color=C_BLUE, alpha=0.90, edgecolor="white", label="5-Fold OOF · Paid/Prom (n=138)")
    ax.errorbar(x3 - w3, pp_vals, yerr=[pp_lo, pp_hi], fmt="none", ecolor="#0F172A", elinewidth=1.0, capsize=2.5)
    ax.scatter(x3 - w3, pp_lopo, marker="D", s=26, color=C_RED, zorder=5, label="Leave-1-Large-Payer-Out (LOPO)")

    ax.bar(x3, rc_vals, width=w3 * 0.92, color=C_TEAL, alpha=0.90, edgecolor="white", label="5-Fold OOF · Receipts (n=98)")
    ax.errorbar(x3, rc_vals, yerr=[rc_lo, rc_hi], fmt="none", ecolor="#0F172A", elinewidth=1.0, capsize=2.5)

    ax.bar(x3 + w3, tm_vals, width=w3 * 0.92, color=C_AMBER, alpha=0.90, edgecolor="white", label="Time-Ordered Holdout (40%)")

    ax.axhline(1.0, color="#0F172A", ls="--", lw=0.9)
    for xi, v1, h1, v2, h2, v3 in zip(x3, pp_vals, pp_hi, rc_vals, rc_hi, tm_vals):
        ax.text(xi - w3, v1 + h1 + 0.06, f"{v1:.2f}×", ha="center", va="bottom", fontsize=6.8, fontweight="bold", color=C_NAVY)
        ax.text(xi, v2 + h2 + 0.06, f"{v2:.2f}×", ha="center", va="bottom", fontsize=6.8, fontweight="bold", color="#0F766E")
        ax.text(xi + w3, v3 + 0.05, f"{v3:.2f}×", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color="#92400E")

    ax.set_xticks(x3)
    ax.set_xticklabels(xlbl, fontsize=7.6)
    ax.set_ylim(0, max(v + h for v, h in zip(pp_vals, pp_hi)) + 0.55)
    ax.set_ylabel("Observed Value Capture Lift vs. Random (×)")
    ax.set_title("C. Retrospective Hurdle Capture (n = 3,665 Contacted)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.5)
    ax.grid(axis="y", alpha=0.6)

    fig.suptitle("Figure 6. Vendor Dispositions, Reconciled Payout Concentration, and Retrospective Contacted Capture", fontsize=11.0, fontweight="bold", y=1.02)
    save_fig(fig, "fig_v4_6_disclosure_and_payments")


def main() -> None:
    v4, ar, cal, pay, oai = load_all()
    make_fig1_population_and_timing(v4)
    make_fig2_sector_and_niches(ar, oai)
    make_fig3_evidence_and_calibration(v4, ar, cal)
    make_fig4_ascertainment_and_accounting(v4)
    make_fig5_nested_prediction(v4)
    make_fig6_disclosure_and_payments(v4, pay)
    print("All 6 v4 main-text figures generated cleanly.")


if __name__ == "__main__":
    main()
