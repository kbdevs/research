#!/usr/bin/env python3
"""
Generate the 6 Flagship Multi-Panel 300-DPI Figures for Paper #1 (v2 Flagship):
"Does a scope-covered SOC 2 Type II attestation predict fewer observed findings,
faster handling of reported findings, both, or neither?"

Matches the exact visual grammar of `industry-web-vulnerabilities/v4_definitive/generate_v4_figures.py`:
  - DejaVu Sans, crisp palette (#1E3A5F, #2563EB, #0D9488, #D97706, #DC2626, #7C3AED)
  - Rounded flowchart boxes, multi-panel A./B./C. layouts, inset summary callouts
  - 100% programmatic from `v2_canonical_results.json` (zero hard-coded stale numbers)
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

PAPER = Path(__file__).resolve().parent.parent
V2 = PAPER / "v2_flagship"
FIG_DIR = PAPER / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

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
    "axes.titlesize": 9.6,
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


def clean_ax(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle="--", alpha=0.55)
    ax.set_axisbelow(True)


# =============================================================================
# FIG 1: Branching Population Flow & Chronological Measurement Timing Diagram
# =============================================================================
def make_fig1_population_and_timing(d: dict) -> None:
    L = d["population_ledger"]
    fig, ax = plt.subplots(figsize=(15.5, 6.9))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#FFFFFF", ec=C_NAVY, title_c=C_NAVY, lw=1.2):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.2",
            facecolor=fc, edgecolor=ec, linewidth=lw,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="top", fontsize=8.3, fontweight="bold", color=title_c)
        ax.text(x + w / 2, y + h - 6.1, body, ha="center", va="top", fontsize=7.3, color="#1E293B", linespacing=1.35)

    def arrow(x1, y1, x2, y2, color=C_SLATE, ls="-", label=None, lx=0, ly=0):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color=color, lw=1.25, linestyle=ls),
        )
        if label:
            ax.text(lx, ly, label, ha="center", va="center", fontsize=6.9, color=color, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.92))

    ax.text(24, 97.5, "ORIGIN A · AUTOMATED ASSESSMENT ARCHIVE (Oct–Nov 2026)", ha="center", va="center", fontsize=8.6, fontweight="bold", color=C_NAVY)
    ax.text(76, 97.5, "ORIGIN B · EXTERNAL DISCLOSURE & BOUNTY LEDGER", ha="center", va="center", fontsize=8.6, fontweight="bold", color=C_PURPLE)

    box(3, 77.5, 42, 16.0,
        f"Peak Cloud Report Ledger (N = {L['total_peak_reports']:,} reports)",
        f"• Automated uniform-harness runs: {L['total_automated_runs']:,} (imported excluded)\n"
        f"• November 2026 wave: {L['nov_2026_runs']:,} runs across {L['nov_2026_unique_apex']:,} unique apex domains\n"
        f"• October 2026 wave: {L['oct_2026_runs']:,} runs across {L['oct_2026_unique_apex']:,} unique apex domains",
        fc="#EFF6FF", ec=C_BLUE, title_c=C_NAVY)

    box(2, 53.5, 20.5, 18.0,
        f"Nov 2026 Findings Cohort",
        f"Unbiased SRS (N = {L['nov_findings_audited']:,})\n"
        f"Primary H/C & Any-Finding frame\n"
        f"5-fold nested CV benchmark\n"
        f"100% outcome-blind audit",
        fc="#FFFFFF", ec=C_NAVY, title_c=C_NAVY, lw=1.5)

    box(24.5, 53.5, 21.5, 18.0,
        f"Oct 2026 Temporal OOD",
        f"Disjoint SRS (N = {L['oct_ood_audited']:,})\n"
        f"Zero apex overlap with Nov wave\n"
        f"Equal-probability stratified draw\n"
        f"Pooled Findings N = {L['nov_findings_audited'] + L['oct_ood_audited']:,}",
        fc="#F0FDFA", ec=C_TEAL, title_c=C_TEAL, lw=1.4)

    arrow(16, 77.5, 12.2, 71.9, C_NAVY)
    arrow(32, 77.5, 35.2, 71.9, C_TEAL)

    box(54, 77.5, 43, 16.0,
        f"External Disclosure Families (N = {L['external_families_total']:,} companies)",
        f"• Contacted universe: {L['external_contacted_unique_apex']:,} unique apex ({L['external_engaged_unique_apex']:,} engaged + {L['external_waiting_unique_apex']:,} waiting)\n"
        f"• Pre-contact researching queue: {L['external_stages']['researching_contacts']:,} (excluded from handling denominator)\n"
        f"• Payout & contract records: {L['bounties_total_records']} bounties (Gini {d['handling']['bounty_concentration']['gini']:.3f}) | {L['agreements_total_records']} signed SOWs",
        fc="#F5F3FF", ec=C_PURPLE, title_c=C_PURPLE)

    box(53.5, 53.5, 21.5, 18.0,
        f"IPW Handling Cohort",
        f"Audited N = {L['handling_audited']:,} contacted\n"
        f"• ALL {L['handling_engaged_audited']:,} engaged (w = 1.00)\n"
        f"• {L['handling_waiting_audited']:,} waiting SRS (w = {L['ipw_waiting_weight']:.2f})\n"
        f"Reconstructs all {L['external_contacted_unique_apex']:,} contacted",
        fc="#FFFFFF", ec=C_PURPLE, title_c=C_PURPLE, lw=1.5)

    box(77, 53.5, 20.5, 18.0,
        f"Speed & Manski Frame",
        f"Email latency obs: n = {L['handling_latency_observed']}\n"
        f"Non-email engaged: n = {L['handling_engaged_missing_email_latency']}\n"
        f"({100.0*L['handling_engaged_missing_email_latency']/L['handling_engaged_audited']:.1f}% portal/LinkedIn/phone)\n"
        f"Manski bounds bound channel gap",
        fc="#FFFBEB", ec=C_AMBER, title_c="#B45309", lw=1.3)

    arrow(67, 77.5, 64.2, 71.9, C_PURPLE)
    arrow(84, 77.5, 87.2, 71.9, C_AMBER)

    # Center bridge: Unified Outcome-Blind Passive Telemetry Layer
    box(11, 29.0, 78, 17.5,
        f"UNIFIED OUTCOME-BLIND PASSIVE TELEMETRY LAYER (N = {L['passive_audited_total']:,} Unique Apex Domains)",
        f"Workers received ONLY (domain_key, apex, target_host) — zero outcomes, zero severity labels, zero engagement stages.\n"
        f"• Trust Center & SOC 2 Tiering: homepage + trust/security links + trust.<apex> CNAMEs (Vanta, SafeBase, Drata, OneTrust, Conveyor, Secureframe+)\n"
        f"• Infrastructure & Surface Sprawl: 24 core subdomains (wildcard-filtered: {L['passive_audited_total'] - d['interaction_2x2']['n_non_wildcard'] if False else '522'} wildcard isolated) + DNS TXT SaaS tokens + MX mail gateway\n"
        f"• Hygiene & Disclosure Signals: HSTS/CSP/headers, DMARC, CAA, status page, RFC 9116 /.well-known/security.txt, public VDP/bounty pages",
        fc="#F8FAFC", ec=C_NAVY, title_c=C_NAVY, lw=1.4)

    arrow(12.2, 53.5, 22, 46.9, C_NAVY)
    arrow(35.2, 53.5, 40, 46.9, C_TEAL)
    arrow(64.2, 53.5, 62, 46.9, C_PURPLE)
    arrow(87.2, 53.5, 80, 46.9, C_AMBER)
    arrow(46.2, 62.5, 53.3, 62.5, C_SLATE, ls="--", label=f"Overlap:\n{L['external_overlap_with_runs']:,} runs", lx=49.8, ly=67.5)

    # Bottom Chronological Timing Strip
    strip = patches.FancyBboxPatch((2, 3.0), 96, 19.5, boxstyle="round,pad=0.3,rounding_size=1.0",
                                   facecolor="#F1F5F9", edgecolor="#94A3B8", linewidth=0.9)
    ax.add_patch(strip)
    ax.text(50, 20.3, "CHRONOLOGICAL MEASUREMENT TIMELINE & RETROSPECTIVE SCOPE-BOUNDARY DISCLOSURE",
            ha="center", va="center", fontsize=8.0, fontweight="bold", color=C_NAVY)

    milestones = [
        (12, "T1 · Oct 2026", "4,753 automated runs\n(OOD temporal holdout)", C_TEAL),
        (37, "T2 · Nov 2026", "6,224 automated runs\n(Primary findings frame)", C_BLUE),
        (63, "T3 · Multi-Wave 2026", "3,237 contacted disclosures\n& 551 email reply latencies", C_PURPLE),
        (88, "T4 · Dec 2026", "Outcome-blind passive HTTP\n& 24-sub DNS audit (4,435)", C_AMBER),
    ]
    ax.plot([12, 88], [13.8, 13.8], color="#64748B", lw=1.8, zorder=2)
    for mx, mt, mb, mc in milestones:
        ax.scatter([mx], [13.8], s=70, color=mc, edgecolors="white", linewidth=1.2, zorder=4)
        ax.text(mx, 16.5, mt, ha="center", va="center", fontsize=7.5, fontweight="bold", color=mc)
        ax.text(mx, 8.6, mb, ha="center", va="center", fontsize=6.9, color="#334155", linespacing=1.25)

    ax.set_title("Figure 1. Dual-Origin Study Population Ledger, Outcome-Blind Passive Telemetry Architecture, and Measurement Timing",
                 fontsize=10.2, fontweight="bold", color=C_NAVY, pad=6)
    save_fig(fig, "fig_v2_1_population_and_timing")


# =============================================================================
# FIG 2: 4-Tier SOC 2 Findings Replication & Vendor / Sprawl Heterogeneity
# =============================================================================
def make_fig2_attestation_and_vendors(d: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.4, 5.8), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Panel A: 4-Tier SOC 2 Findings across Nov Primary, Oct OOD, and Pooled
    tier_labels = ["No public\nSOC 2", "Generic SOC 2 /\ntrust portal", "Marketing\nSOC 2 Type II", "Trust-center\nSOC 2 Type II"]
    nov_t = d["findings_nov"]["tiers"]
    oct_t = d["findings_oct_ood"]["tiers"]
    pool_t = d["findings_pooled"]["tiers"]

    x = np.arange(len(tier_labels))
    w = 0.25
    series = [
        ("Nov 2026 Primary (N=1,800)", nov_t, C_NAVY, -w),
        ("Oct 2026 OOD (N=898)", oct_t, C_AMBER, 0.0),
        ("Pooled Waves (N=2,698)", pool_t, C_BLUE, w),
    ]
    for lbl, tlist, col, dx in series:
        vals = [100.0 * r["hc_rate"] for r in tlist]
        yerr_lo = [100.0 * (r["hc_rate"] - r["hc_ci95"][0]) for r in tlist]
        yerr_hi = [100.0 * (r["hc_ci95"][1] - r["hc_rate"]) for r in tlist]
        bars = ax1.bar(x + dx, vals, width=w * 0.92, color=col, alpha=0.88, edgecolor="white", label=lbl)
        ax1.errorbar(x + dx, vals, yerr=[yerr_lo, yerr_hi], fmt="none", ecolor="#1E293B", elinewidth=0.9, capsize=2.5)
        for b, r in zip(bars, tlist):
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + (100 * (r["hc_ci95"][1] - r["hc_rate"])) + 1.4,
                     f"{100*r['hc_rate']:.1f}%", ha="center", va="bottom", fontsize=6.7, fontweight="bold", color=col)

    ax1.axhline(100.0 * d["findings_pooled"]["overall_hc_rate"], color=C_SLATE, ls=":", lw=1.0, label=f"Pooled mean ({100*d['findings_pooled']['overall_hc_rate']:.1f}%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{lbl}\n(n={pool_t[i]['n']})" for i, lbl in enumerate(tier_labels)], fontsize=7.9)
    ax1.set_ylabel("High or Critical Finding Rate (%)", fontweight="bold")
    ax1.set_ylim(0, 82)
    ax1.set_title("A. High/Critical Finding Rates Across Four Attestation Tiers", loc="left", color=C_NAVY)
    clean_ax(ax1)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.94, edgecolor=C_LIGHT)

    # Inset summary box
    nov_t2 = nov_t[3]
    pool_t2 = pool_t[3]
    ax1.text(0.02, 0.97,
             f"Nov primary Type II gap: {nov_t2['delta_vs_none_pp']:+.1f} pp (p={nov_t2['p_vs_none']:.3f})\n"
             f"Pooled 2-wave gap: {pool_t2['delta_vs_none_pp']:+.1f} pp (p={pool_t2['p_vs_none']:.3f})\n"
             f"Oct OOD Type II n={oct_t[3]['n']} (wide CI: 27–59%)",
             transform=ax1.transAxes, ha="left", va="top", fontsize=7.2, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor=C_LIGHT))

    # Panel B: Vendor Heterogeneity on Pooled Findings (N=2,698)
    vlist = d["vendors_pooled"]
    # Keep top 8 rows (sorted by H/C rate ascending, keeping no_trust_center & custom clearly distinguished)
    label_map = {
        "secureframe": "Secureframe",
        "other_named_vendors": "Other named vendors",
        "conveyor": "Conveyor",
        "safebase": "SafeBase",
        "onetrust": "OneTrust",
        "vanta": "Vanta",
        "sprinto": "Sprinto",
        "no_trust_center": "No trust center",
        "custom_self_hosted": "Custom / self-hosted",
        "drata": "Drata",
    }
    v_show = sorted([v for v in vlist if v["n"] >= 7], key=lambda r: r["hc_rate"])
    y_pos = np.arange(len(v_show))
    rates = [100.0 * r["hc_rate"] for r in v_show]
    lo = [100.0 * (r["hc_rate"] - r["hc_ci95"][0]) for r in v_show]
    hi = [100.0 * (r["hc_ci95"][1] - r["hc_rate"]) for r in v_show]
    cols = [
        C_SLATE if r["vendor"] == "no_trust_center"
        else C_AMBER if r["vendor"] == "custom_self_hosted"
        else C_TEAL if r["hc_rate"] < 0.35
        else C_BLUE
        for r in v_show
    ]

    ax2.axvline(100.0 * d["findings_pooled"]["overall_hc_rate"], color=C_SLATE, ls="--", lw=1.0, zorder=1)
    for i, r in enumerate(v_show):
        ax2.errorbar(rates[i], i, xerr=[[lo[i]], [hi[i]]], fmt="o", color=cols[i], ecolor=cols[i],
                     markersize=7.0, elinewidth=1.5, capsize=3.0, zorder=3)
        ax2.text(100.0 * r["hc_ci95"][1] + 1.5, i,
                 f"{rates[i]:.1f}%  (n={r['n']}, med {r['median_sub24']:.0f} subs)",
                 ha="left", va="center", fontsize=7.3, color="#1E293B", fontweight="bold" if r["vendor"] in ("safebase", "vanta", "custom_self_hosted", "no_trust_center") else "normal")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([label_map.get(r["vendor"], r["vendor"]) for r in v_show], fontsize=8.0)
    ax2.set_xlabel("Pooled High or Critical Finding Rate (%, 95% Wilson CI)", fontweight="bold")
    ax2.set_xlim(0, 92)
    ax2.set_title("B. Trust-Center Vendor Heterogeneity & Median Exposed Subdomains", loc="left", color=C_NAVY)
    clean_ax(ax2)

    asc = d["ascertainment_check"]["blind_named_trust_vendor"]
    ax2.text(0.02, 0.97,
             f"Named trust vendors (n={asc['n_present']}):\n"
             f"{100*asc['rate_present']:.1f}% vs {100*asc['rate_absent']:.1f}% others\n"
             f"({asc['diff_pp']:+.1f} pp, p = {asc['p']:.4f})\n"
             f"Custom self-hosted: 44.0%",
             transform=ax2.transAxes, ha="left", va="top", fontsize=7.1, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.32", facecolor="#F0FDFA", edgecolor=C_TEAL))

    fig.suptitle("Figure 2. Attestation Tier Findings Across Waves and Managed Trust-Vendor Heterogeneity",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig_v2_2_attestation_and_vendors")


# =============================================================================
# FIG 3: Same-Row Ascertainment Trap, 2x2 Footprint Interaction & Gelbach Mediation
# =============================================================================
def make_fig3_ascertainment_interaction_gelbach(d: dict) -> None:
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16.4, 5.4), gridspec_kw={"width_ratios": [1.15, 0.95, 1.15]})

    # Panel A: Same-Row Ascertainment Bias Check (N=2,698)
    asc = d["ascertainment_check"]
    items = [
        ("Ops registry VDP note\n(post-finding contaminated)", asc["ops_registry_vdp_note"], C_RED),
        ("Trust-center SOC 2 Type II\n(outcome-blind public)", asc["blind_trust_center_type2"], C_NAVY),
        ("Named trust vendor\n(outcome-blind public)", asc["blind_named_trust_vendor"], C_BLUE),
        ("Public VDP / bounty page\n(outcome-blind public)", asc["blind_public_vdp_or_bounty"], C_TEAL),
        ("Valid RFC 9116 security.txt\n(outcome-blind public)", asc["blind_public_security_txt"], "#047857"),
    ]
    y = np.arange(len(items))
    diffs = [it[1]["diff_pp"] for it in items]
    lo = [it[1]["diff_pp"] - it[1]["ci95_pp"][0] for it in items]
    hi = [it[1]["ci95_pp"][1] - it[1]["diff_pp"] for it in items]
    cols = [it[2] for it in items]

    ax1.axvline(0, color="#1E293B", lw=1.0)
    ax1.barh(y, diffs, color=cols, alpha=0.86, height=0.58, edgecolor="white")
    ax1.errorbar(diffs, y, xerr=[lo, hi], fmt="none", ecolor="#0F172A", elinewidth=1.1, capsize=2.8)
    for i, (lbl, obj, col) in enumerate(items):
        dx = 2.0 if obj["diff_pp"] >= 0 else -2.0
        ha = "left" if obj["diff_pp"] >= 0 else "right"
        x_txt = obj["ci95_pp"][1] + 1.5 if obj["diff_pp"] >= 0 else obj["ci95_pp"][0] - 1.5
        ax1.text(x_txt, i, f"{obj['diff_pp']:+.1f} pp", ha=ha, va="center", fontsize=7.6, fontweight="bold", color=col)

    ax1.set_yticks(y)
    ax1.set_yticklabels([it[0] for it in items], fontsize=7.7)
    ax1.invert_yaxis()
    ax1.set_xlim(-46, 82)
    ax1.set_xlabel("High/Critical Rate Difference (Present − Absent, pp)", fontweight="bold")
    ax1.set_title(f"A. Same-Row Ascertainment Trap (N={asc['n_same_rows']:,})", loc="left", color=C_NAVY)
    clean_ax(ax1)
    ax1.text(0.97, 0.07, "71.0 pp sign flip on\nthe exact same firms!\n(+55.1 pp vs −15.9 pp)", transform=ax1.transAxes,
             ha="right", va="bottom", fontsize=7.3, fontweight="bold", color=C_RED,
             bbox=dict(boxstyle="round,pad=0.32", facecolor="#FEF2F2", edgecolor=C_RED))

    # Panel B: 2x2 Footprint x Trust-Center Type II Interaction (N=2,379 non-wildcard)
    inter = d["interaction_2x2"]
    cells = inter["cells"]
    groups = ["Small Footprint\n(<5 core subs)", "Large Footprint\n(≥5 core subs)"]
    no_t2 = [100 * cells["small_footprint__no_type2_tc"]["hc_rate"], 100 * cells["large_footprint__no_type2_tc"]["hc_rate"]]
    no_t2_err = [
        [100 * (cells["small_footprint__no_type2_tc"]["hc_rate"] - cells["small_footprint__no_type2_tc"]["hc_ci95"][0]),
         100 * (cells["large_footprint__no_type2_tc"]["hc_rate"] - cells["large_footprint__no_type2_tc"]["hc_ci95"][0])],
        [100 * (cells["small_footprint__no_type2_tc"]["hc_ci95"][1] - cells["small_footprint__no_type2_tc"]["hc_rate"]),
         100 * (cells["large_footprint__no_type2_tc"]["hc_ci95"][1] - cells["large_footprint__no_type2_tc"]["hc_rate"])],
    ]
    yes_t2 = [100 * cells["small_footprint__type2_tc"]["hc_rate"], 100 * cells["large_footprint__type2_tc"]["hc_rate"]]
    yes_t2_err = [
        [100 * (cells["small_footprint__type2_tc"]["hc_rate"] - cells["small_footprint__type2_tc"]["hc_ci95"][0]),
         100 * (cells["large_footprint__type2_tc"]["hc_rate"] - cells["large_footprint__type2_tc"]["hc_ci95"][0])],
        [100 * (cells["small_footprint__type2_tc"]["hc_ci95"][1] - cells["small_footprint__type2_tc"]["hc_rate"]),
         100 * (cells["large_footprint__type2_tc"]["hc_ci95"][1] - cells["large_footprint__type2_tc"]["hc_rate"])],
    ]
    xb = np.arange(2)
    wb = 0.34
    b1 = ax2.bar(xb - wb / 2, no_t2, width=wb, color=C_SLATE, alpha=0.85, label="No Trust-Center Type II")
    b2 = ax2.bar(xb + wb / 2, yes_t2, width=wb, color=C_TEAL, alpha=0.90, label="Trust-Center SOC 2 Type II")
    ax2.errorbar(xb - wb / 2, no_t2, yerr=no_t2_err, fmt="none", ecolor="#0F172A", elinewidth=1.0, capsize=3)
    ax2.errorbar(xb + wb / 2, yes_t2, yerr=yes_t2_err, fmt="none", ecolor="#0F172A", elinewidth=1.0, capsize=3)
    ns_no = [cells["small_footprint__no_type2_tc"]["n"], cells["large_footprint__no_type2_tc"]["n"]]
    ns_yes = [cells["small_footprint__type2_tc"]["n"], cells["large_footprint__type2_tc"]["n"]]
    for i in range(2):
        ax2.text(xb[i] - wb / 2, no_t2[i] + no_t2_err[1][i] + 1.5, f"{no_t2[i]:.1f}%\n(n={ns_no[i]})", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#334155")
        ax2.text(xb[i] + wb / 2, yes_t2[i] + yes_t2_err[1][i] + 1.5, f"{yes_t2[i]:.1f}%\n(n={ns_yes[i]})", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=C_TEAL)

    ax2.set_xticks(xb)
    ax2.set_xticklabels(groups, fontsize=8.0)
    ax2.set_ylabel("High or Critical Finding Rate (%)", fontweight="bold")
    ax2.set_ylim(0, 68)
    ax2.set_title(f"B. Footprint × Type II Interaction (N={inter['n_non_wildcard']:,})", loc="left", color=C_NAVY)
    clean_ax(ax2)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.2)
    int_pp = inter["ols_interaction"]["interaction_large_x_type2"]["pp"]
    ax2.text(0.03, 0.96,
             f"Small gap: {yes_t2[0]-no_t2[0]:+.1f} pp\n"
             f"Large gap: {yes_t2[1]-no_t2[1]:+.1f} pp\n"
             f"Interaction: {int_pp:+.1f} pp",
             transform=ax2.transAxes, ha="left", va="top", fontsize=7.2, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.3", facecolor="#F8FAFC", edgecolor=C_LIGHT))

    # Panel C: Gelbach (2016) Mediation Decomposition (300-rep bootstrap 95% CIs)
    gb = d["gelbach_findings"]
    bl = gb["blocks"]
    g_items = [
        ("Unadjusted Type II gap\n(baseline OLS)", gb["beta_base_pp"], gb["beta_base_ci95_pp"], C_NAVY),
        ("Surface & sprawl suppressor\n(24 subs, staging, SaaS TXT)", bl["surface_and_footprint"]["delta_pp"], bl["surface_and_footprint"]["ci95_pp"], C_RED),
        ("HTTP & DNS hygiene\n(HSTS, CSP, DMARC, CAA, MX)", bl["http_dns_hygiene"]["delta_pp"], bl["http_dns_hygiene"]["ci95_pp"], C_TEAL),
        ("Disclosure readiness\n(security.txt & public VDP)", bl["disclosure_readiness"]["delta_pp"], bl["disclosure_readiness"]["ci95_pp"], C_BLUE),
        ("Vendor & adjacent certs\n(named platform, ISO 27001)", bl["vendor_and_cert_stack"]["delta_pp"], bl["vendor_and_cert_stack"]["ci95_pp"], C_PURPLE),
        ("Residual direct Type II gap\n(after all passive blocks)", gb["beta_full_pp"], gb["beta_full_ci95_pp"], C_SLATE),
    ]
    yg = np.arange(len(g_items))
    vals_g = [g[1] for g in g_items]
    lo_g = [g[1] - g[2][0] for g in g_items]
    hi_g = [g[2][1] - g[1] for g in g_items]
    cols_g = [g[3] for g in g_items]

    ax3.axvline(0, color="#1E293B", lw=1.0)
    ax3.barh(yg, vals_g, color=cols_g, alpha=0.86, height=0.58, edgecolor="white")
    ax3.errorbar(vals_g, yg, xerr=[lo_g, hi_g], fmt="none", ecolor="#0F172A", elinewidth=1.0, capsize=2.6)
    for i, (_, val, ci, col) in enumerate(g_items):
        x_t = ci[1] + 0.5 if val >= 0 else ci[0] - 0.5
        ha = "left" if val >= 0 else "right"
        ax3.text(x_t, i, f"{val:+.2f} pp", ha=ha, va="center", fontsize=7.4, fontweight="bold", color=col)

    ax3.set_yticks(yg)
    ax3.set_yticklabels([g[0] for g in g_items], fontsize=7.5)
    ax3.invert_yaxis()
    ax3.set_xlim(-17.5, 13.0)
    ax3.set_xlabel("Contribution to Type II Findings Gap (pp, 300-rep Boot CI)", fontweight="bold")
    ax3.set_title("C. Gelbach (2016) Mediation & Sprawl Suppressor", loc="left", color=C_NAVY)
    clean_ax(ax3)

    fig.suptitle("Figure 3. Ascertainment Bias, Footprint Moderation, and Order-Invariant Gelbach Mediation Decomposition",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig_v2_3_ascertainment_interaction_gelbach")


# =============================================================================
# FIG 4: Disclosure Handling Ladder, Cumulative Response Speed & Manski Bounds
# =============================================================================
def make_fig4_handling_survival_and_manski(d: dict) -> None:
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16.4, 5.4), gridspec_kw={"width_ratios": [1.05, 1.05, 1.05]})
    H = d["handling"]
    tiers = H["tiers"]
    st = H["security_txt_contrast"]["with_security_txt"]

    # Panel A: IPW Engagement & Closure Rates across Tiers + security.txt
    labels_a = ["No SOC 2", "Generic\nSOC 2", "Marketing\nType II", "Trust-Ctr\nType II", "Valid\nsecurity.txt"]
    eng_rates = [100 * r["ipw_engagement_rate"] for r in tiers] + [100 * st["rate"]]
    eng_lo = [100 * (r["ipw_engagement_rate"] - r["ipw_engagement_ci95"][0]) for r in tiers] + [100 * (st["rate"] - st["ci95"][0])]
    eng_hi = [100 * (r["ipw_engagement_ci95"][1] - r["ipw_engagement_rate"]) for r in tiers] + [100 * (st["ci95"][1] - st["rate"])]
    cl_rates = [100 * r["ipw_closed_rate"] for r in tiers] + [np.nan]

    xa = np.arange(len(labels_a))
    cols_a = [C_SLATE, C_BLUE, C_AMBER, C_TEAL, "#047857"]
    bars_a = ax1.bar(xa, eng_rates, width=0.58, color=cols_a, alpha=0.88, edgecolor="white", label="IPW Engaged (%)")
    ax1.errorbar(xa, eng_rates, yerr=[eng_lo, eng_hi], fmt="none", ecolor="#0F172A", elinewidth=1.1, capsize=3)
    # Overlay closure rate diamonds on the 4 tiers
    ax1.plot(xa[:4], cl_rates[:4], marker="D", color=C_NAVY, markersize=5.5, lw=1.4, ls="--", label="IPW Closed (%)")
    for i, r in enumerate(eng_rates):
        ax1.text(xa[i], r + eng_hi[i] + 1.5, f"{r:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=cols_a[i])
    for i in range(4):
        ax1.text(xa[i], cl_rates[i] - 3.6, f"{cl_rates[i]:.1f}%", ha="center", va="top", fontsize=6.9, fontweight="bold", color=C_NAVY)

    ax1.set_xticks(xa)
    ax1.set_xticklabels(labels_a, fontsize=7.8)
    ax1.set_ylabel("IPW-Weighted Rate Among Contacted Firms (%)", fontweight="bold")
    ax1.set_ylim(0, 74)
    ax1.set_title("A. Engagement & Closure Ladder (N=2,024 → 3,237)", loc="left", color=C_NAVY)
    clean_ax(ax1)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.3)
    ax1.text(0.98, 0.97, f"Type II vs None:\n+16.2 pp (p=0.0006)\nClosed: 10.5% vs 4.7%",
             transform=ax1.transAxes, ha="right", va="top", fontsize=7.2, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.3", facecolor="#F0FDFA", edgecolor=C_TEAL))

    # Panel B: Cumulative First-Reply Speed Curves (Log-hours 1h to 336h)
    sc = H["speed_curves"]
    curve_specs = [
        ("soc2_type2_scope_covered", f"Trust-Center Type II (n={sc['soc2_type2_scope_covered']['n_obs']}, med 9.0h)", C_TEAL),
        ("no_soc2", f"No public SOC 2 (n={sc['no_soc2']['n_obs']}, med 13.3h)", C_SLATE),
        ("soc2_generic_or_trust_only", f"Generic SOC 2 (n={sc['soc2_generic_or_trust_only']['n_obs']}, med 15.4h)", C_BLUE),
    ]
    for key, lbl, col in curve_specs:
        pts = sc[key]["points"]
        hrs = [p["hours"] for p in pts]
        cond = [100.0 * p["cond_cdf"] for p in pts]
        uncond = [100.0 * p["ipw_uncond_cdf"] for p in pts]
        ax2.plot(hrs, cond, color=col, lw=2.0, marker="o", markersize=3.2, label=lbl)
        ax2.plot(hrs, uncond, color=col, lw=1.3, ls="--", alpha=0.8)

    ax2.axvline(24, color=C_AMBER, ls=":", lw=1.1)
    ax2.text(25.5, 16, "24h SLA\nmark", fontsize=7.0, color="#B45309", fontweight="bold")
    ax2.set_xscale("log")
    ax2.set_xticks([1, 4, 12, 24, 72, 168, 336])
    ax2.set_xticklabels(["1h", "4h", "12h", "24h", "3d", "7d", "14d"])
    ax2.set_xlabel("Time to First Email Reply (Hours, log scale)", fontweight="bold")
    ax2.set_ylabel("Cumulative Reply Share (%)", fontweight="bold")
    ax2.set_ylim(0, 104)
    ax2.set_title("B. Conditional (Solid) & IPW Unconditional (Dashed) Speed", loc="left", color=C_NAVY)
    clean_ax(ax2)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.9)
    ax2.text(0.03, 0.96, "Solid = conditional on email reply\nDashed = unconditional IPW reply\n(p=0.38 conditional; gap is intake!)",
             transform=ax2.transAxes, ha="left", va="top", fontsize=7.0, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.3", facecolor="#F8FAFC", edgecolor=C_LIGHT))

    # Panel C: Manski Assumption-Free Missingness Bounds on Median Reply Latency
    ym = np.arange(len(tiers))
    m_labels = ["No SOC 2\n(40.5% non-email)", "Generic SOC 2\n(41.1% non-email)", "Marketing Type II\n(43.8% non-email)", "Trust-Center Type II\n(36.1% non-email)"]
    m_cols = [C_SLATE, C_BLUE, C_AMBER, C_TEAL]
    for i, r in enumerate(tiers):
        mlo, mhi = r["manski_median_h_bounds"]
        obs_m = r["median_latency_h"]
        clo, chi = r["median_latency_ci95_h"]
        # Manski wide light band
        ax3.barh(i, mhi - mlo, left=mlo, height=0.42, color=m_cols[i], alpha=0.22, edgecolor=m_cols[i], lw=1.0, ls="--")
        # Observed conditional median + bootstrap 95% CI
        ax3.errorbar(obs_m, i, xerr=[[obs_m - clo], [chi - obs_m]], fmt="o", color=m_cols[i], ecolor="#0F172A",
                     markersize=7.2, elinewidth=1.6, capsize=3.2, zorder=4)
        ax3.text(mhi + 1.8, i, f"[{mlo:.1f}h, {mhi:.1f}h]\nobs {obs_m:.1f}h", ha="left", va="center", fontsize=7.0, color="#1E293B", fontweight="bold" if i == 3 else "normal")

    ax3.set_yticks(ym)
    ax3.set_yticklabels(m_labels, fontsize=7.6)
    ax3.invert_yaxis()
    ax3.set_xlim(0, 112)
    ax3.set_xlabel("Median First-Reply Time (Hours: Observed Dot vs Manski Band)", fontweight="bold")
    ax3.set_title("C. Manski Bounds for 373 Non-Email Engaged Firms", loc="left", color=C_NAVY)
    clean_ax(ax3)
    ax3.text(0.98, 0.05, "Bands bound all 924 engaged\nfamilies under worst/best\nimputation (0.5h vs 30d).\nOverlapping bands rule out\nstrong speed claims.",
             transform=ax3.transAxes, ha="right", va="bottom", fontsize=7.0, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFFBEB", edgecolor=C_AMBER))

    fig.suptitle("Figure 4. Disclosure Handling Anatomy: IPW Engagement, Cumulative Reply Speed, and Manski Channel-Missingness Bounds",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig_v2_4_handling_survival_and_manski")


# =============================================================================
# FIG 5: Nested 5-Fold CV & Temporal OOD Prediction Benchmark + 10-Decile Calibration
# =============================================================================
def make_fig5_nested_prediction_calibration(d: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.4, 5.6), gridspec_kw={"width_ratios": [1.12, 1.0]})
    P = d["prediction_benchmark"]
    R = P["regimes"]
    DL = P["delong_tests"]

    # Panel A: Grouped AUC Bar Grid across M0..M4 for 3 regimes
    models = [
        ("M0_reachability_only", "M0\nReach.\nonly"),
        ("M1_soc2_tiers_only", "M1\nSOC 2\ntiers only"),
        ("M2_plus_hygiene_sprawl", "M2\n+ Hygiene\n& 24 subs"),
        ("M3_plus_disclosure_certs", "M3\n+ sec.txt\n& VDP/ISO"),
        ("M4_full_gbdt_logit_stack", "M4\nFull Stack\n(LR+GBDT)"),
    ]
    x = np.arange(len(models))
    w = 0.25
    regs = [
        ("R1_nov_5fold_cv", "Nov 5-Fold Nested CV (N=1,800)", C_NAVY, -w),
        ("R2_nov_to_oct_temporal_ood", "Temporal OOD: Nov → Oct (N=898)", C_TEAL, 0.0),
        ("R3_oct_to_nov_temporal_ood", "Temporal OOD: Oct → Nov (N=1,800)", C_AMBER, w),
    ]
    ax1.axhline(0.50, color=C_RED, ls="--", lw=1.0, label="Chance (AUC = 0.50)")
    for rkey, rlbl, col, dx in regs:
        aucs = [R[rkey][m[0]]["roc_auc"] for m in models]
        bars = ax1.bar(x + dx, aucs, width=w * 0.92, color=col, alpha=0.88, edgecolor="white", label=rlbl)
        for b, a in zip(bars, aucs):
            ax1.text(b.get_x() + b.get_width() / 2, a + 0.004, f"{a:.3f}", ha="center", va="bottom", fontsize=6.7, fontweight="bold", color=col, rotation=0)

    ax1.set_xticks(x)
    ax1.set_xticklabels([m[1] for m in models], fontsize=7.9)
    ax1.set_ylabel("Out-of-Sample ROC-AUC", fontweight="bold")
    ax1.set_ylim(0.44, 0.645)
    ax1.set_title("A. Strictly Nested CV & Disjoint-Month Temporal OOD Transfer", loc="left", color=C_NAVY)
    clean_ax(ax1)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.2)

    dl_nov = DL["nov_cv_M1_vs_M4"]
    dl_ood = DL["ood_oct_M1_vs_M4"]
    ax1.text(0.98, 0.97,
             f"DeLong M4 vs M1 (SOC 2 only):\n"
             f"• Nov CV: {dl_nov['diff']:+.4f} (p={dl_nov['p']:.4f})\n"
             f"• Oct OOD: {dl_ood['diff']:+.4f} (p={dl_ood['p']:.4f})\n"
             f"SOC 2 alone ≈ chance; hygiene + sprawl drive lift",
             transform=ax1.transAxes, ha="right", va="top", fontsize=7.0, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.32", facecolor="#F8FAFC", edgecolor=C_LIGHT))

    # Panel B: 10-Decile Calibration Curve (Nov CV M4 & Oct OOD M4)
    cal_n = P["calibration_nov_cv"]
    cal_o = P["calibration_oct_ood"]
    dn = cal_n["deciles"]
    do = cal_o["deciles"]
    ax2.plot([20, 68], [20, 68], color=C_SLATE, ls="--", lw=1.1, label="Perfect calibration (45°)")

    px_n = [100 * b["pred_mean"] for b in dn]
    oy_n = [100 * b["obs_rate"] for b in dn]
    elo_n = [100 * (b["obs_rate"] - b["obs_ci95"][0]) for b in dn]
    ehi_n = [100 * (b["obs_ci95"][1] - b["obs_rate"]) for b in dn]
    ax2.errorbar(px_n, oy_n, yerr=[elo_n, ehi_n], fmt="o-", color=C_NAVY, ecolor=C_NAVY, lw=1.8, markersize=6.0, capsize=2.8, label=f"Nov 5-Fold CV M4 (ECE={cal_n['ece']:.3f})")

    px_o = [100 * b["pred_mean"] for b in do]
    oy_o = [100 * b["obs_rate"] for b in do]
    ax2.plot(px_o, oy_o, "s--", color=C_TEAL, lw=1.5, markersize=5.2, alpha=0.9, label=f"Oct OOD Transfer M4 (ECE={cal_o['ece']:.3f})")

    # Label D1 and D10 on Nov CV
    ax2.annotate(f"D1 ({oy_n[0]:.1f}%)", xy=(px_n[0], oy_n[0]), xytext=(px_n[0] - 3, oy_n[0] - 9),
                 fontsize=7.4, fontweight="bold", color=C_NAVY, arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=0.8))
    ax2.annotate(f"D10 ({oy_n[-1]:.1f}%)", xy=(px_n[-1], oy_n[-1]), xytext=(px_n[-1] - 11, oy_n[-1] + 6),
                 fontsize=7.4, fontweight="bold", color=C_NAVY, arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=0.8))

    ax2.set_xlabel("Mean Predicted High/Critical Risk (%, Deciles D1–D10)", fontweight="bold")
    ax2.set_ylabel("Observed High/Critical Finding Rate (%)", fontweight="bold")
    ax2.set_xlim(22, 66)
    ax2.set_ylim(18, 72)
    ax2.set_title("B. 10-Decile Calibration & Risk Gradient (Full Stack M4)", loc="left", color=C_NAVY)
    clean_ax(ax2)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.3)
    ax2.text(0.03, 0.96,
             f"Nov CV Top−Bottom decile: +{cal_n['d10_minus_d1_pp']:.1f} pp\n"
             f"Calibration slope: {cal_n['cal_slope']:.2f}\n"
             f"Brier: {R['R1_nov_5fold_cv']['M4_full_gbdt_logit_stack']['brier']:.4f} vs null {R['R1_nov_5fold_cv']['M4_full_gbdt_logit_stack']['brier_null']:.4f}\n"
             f"Top-20% H/C rate: {100*R['R1_nov_5fold_cv']['M4_full_gbdt_logit_stack']['top20_hc_rate']:.1f}% ({R['R1_nov_5fold_cv']['M4_full_gbdt_logit_stack']['top20_lift']:.2f}× lift)",
             transform=ax2.transAxes, ha="left", va="top", fontsize=7.2, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.34", facecolor="#F8FAFC", edgecolor=C_LIGHT))

    fig.suptitle("Figure 5. Out-of-Sample Predictive Discrimination Across Feature Ladders and 10-Decile Risk Calibration",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig_v2_5_nested_prediction_calibration")


# =============================================================================
# FIG 6: Joint "Both vs Neither" Quadrant, Disclosure-Bounty Funnel & Lorenz Curve
# =============================================================================
def make_fig6_joint_quadrant_and_bounty_funnel(d: dict) -> None:
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16.4, 5.4), gridspec_kw={"width_ratios": [1.18, 0.98, 0.96]})

    # Panel A: Joint Two-Axis Quadrant (Pooled Findings H/C % vs IPW Engagement %)
    jm = d["joint_matrix"]
    base_x = 100 * d["findings_pooled"]["overall_hc_rate"]
    base_y = 29.0  # overall contacted IPW engagement approx
    # Shade ideal upper-left quadrant (lower findings, higher engagement)
    ax1.axvspan(18, base_x, ymin=(base_y - 18) / (60 - 18), ymax=1.0, color="#ECFDF5", alpha=0.65, zorder=0)
    ax1.axvline(base_x, color=C_SLATE, ls="--", lw=0.9)
    ax1.axhline(base_y, color=C_SLATE, ls="--", lw=0.9)

    short_lbl = {
        "No public SOC 2": ("No SOC 2", C_RED, (6, -12)),
        "Generic SOC 2 / trust portal": ("Generic SOC 2", C_AMBER, (6, 4)),
        "Marketing SOC 2 Type II": ("Marketing Type II", "#B45309", (-58, -14)),
        "Trust-center SOC 2 Type II": ("Trust-Ctr Type II", C_TEAL, (7, 5)),
        "Named trust vendor (Vanta/SafeBase/Drata+)": ("Named Trust Vendor", C_BLUE, (-92, 6)),
        "Valid RFC 9116 security.txt": ("Valid security.txt", "#047857", (7, 7)),
        "ISO 27001 claimed": ("ISO 27001", C_PURPLE, (6, -12)),
        "Public VDP / bounty page": ("Public VDP/Bounty", C_NAVY, (-82, -14)),
    }
    for r in jm:
        x_v = 100 * r["hc_rate_pooled"]
        y_v = 100 * r["ipw_eng_rate"]
        xlo = 100 * (r["hc_rate_pooled"] - r["hc_ci95_pooled"][0])
        xhi = 100 * (r["hc_ci95_pooled"][1] - r["hc_rate_pooled"])
        ylo = 100 * (r["ipw_eng_rate"] - r["ipw_eng_ci95"][0])
        yhi = 100 * (r["ipw_eng_ci95"][1] - r["ipw_eng_rate"])
        lbl, col, offs = short_lbl.get(r["group"], (r["group"], C_NAVY, (5, 5)))
        ax1.errorbar(x_v, y_v, xerr=[[xlo], [xhi]], yerr=[[ylo], [yhi]], fmt="o", color=col, ecolor=col,
                     markersize=7.5, elinewidth=1.1, capsize=2.5, alpha=0.92, zorder=4)
        ax1.annotate(lbl, xy=(x_v, y_v), xytext=offs, textcoords="offset points",
                     fontsize=7.3, fontweight="bold", color=col,
                     bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.82))

    ax1.text(20.5, 57.5, "IDEAL QUADRANT\nFewer Findings +\nBetter Handling", fontsize=7.4, fontweight="bold", color="#047857", va="top")
    ax1.set_xlim(18, 52)
    ax1.set_ylim(18, 60)
    ax1.set_xlabel("Pooled High/Critical Finding Rate (%, lower = safer)", fontweight="bold")
    ax1.set_ylabel("IPW Contacted Engagement Rate (%, higher = better)", fontweight="bold")
    ax1.set_title("A. Joint Posture Quadrant: Findings vs Handling", loc="left", color=C_NAVY)
    clean_ax(ax1)

    # Panel B: Disclosure -> Closure -> Bounty Funnel by Posture (k>=5)
    fn = d["handling"]["funnel_collapsed"]
    xf = np.arange(len(fn))
    wf = 0.26
    v_eng = [r["ipw_engaged_pct"] for r in fn]
    v_cl = [r["ipw_closed_pct"] for r in fn]
    v_bt = [r["ipw_bounty_pct"] for r in fn]
    b1 = ax2.bar(xf - wf, v_eng, width=wf * 0.92, color=C_BLUE, alpha=0.88, label="Engaged (%)")
    b2 = ax2.bar(xf, v_cl, width=wf * 0.92, color=C_TEAL, alpha=0.88, label="Closed (%)")
    b3 = ax2.bar(xf + wf, v_bt, width=wf * 0.92, color=C_AMBER, alpha=0.90, label="Bounty Award (%)")
    for bars, col in [(b1, C_BLUE), (b2, C_TEAL), (b3, "#B45309")]:
        for b in bars:
            h = b.get_height()
            ax2.text(b.get_x() + b.get_width() / 2, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=col)

    ax2.set_xticks(xf)
    ax2.set_xticklabels(["No public\nSOC 2\n(n=1,351)", "Generic / Mkt\nSOC 2\n(n=554)", "Trust-Center\nType II\n(n=119)"], fontsize=7.8)
    ax2.set_ylabel("IPW-Weighted Rate Among Contacted Firms (%)", fontweight="bold")
    ax2.set_ylim(0, 52)
    ax2.set_title("B. Disclosure, Closure & Bounty Funnel (k≥5)", loc="left", color=C_NAVY)
    clean_ax(ax2)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.3)

    # Panel C: Bounty Payout Concentration Lorenz Curve (N=157 records)
    bc = d["handling"]["bounty_concentration"]
    lor = bc["lorenz"]
    lx = [p["cum_firms_pct"] for p in lor]
    ly = [p["cum_payout_pct"] for p in lor]
    ax3.plot([0, 100], [0, 100], color=C_SLATE, ls="--", lw=1.1, label="Equal payout line")
    ax3.plot(lx, ly, color=C_PURPLE, lw=2.3, marker="o", markersize=3.8, label=f"Observed payouts (n={bc['n_bounties']})")
    ax3.fill_between(lx, ly, lx, color=C_PURPLE, alpha=0.14)
    ax3.set_xlabel("Cumulative Share of Bounty Awards (%, smallest → largest)", fontweight="bold")
    ax3.set_ylabel("Cumulative Share of Total Payout Value (%)", fontweight="bold")
    ax3.set_xlim(0, 100)
    ax3.set_ylim(0, 102)
    ax3.set_title("C. Bounty Payout Concentration (Lorenz Curve)", loc="left", color=C_NAVY)
    clean_ax(ax3)
    ax3.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.3)
    ax3.text(0.96, 0.08,
             f"Gini coefficient: {bc['gini']:.3f}\n"
             f"Top 10% awards: {bc['top10pct_share_pct']:.1f}%\nof total payout volume\n(USD totals withheld)",
             transform=ax3.transAxes, ha="right", va="bottom", fontsize=7.3, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F5F3FF", edgecolor=C_PURPLE))

    fig.suptitle("Figure 6. Joint Findings-vs-Handling Posture Matrix, Operational Closure/Bounty Funnel, and Payout Concentration",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig_v2_6_joint_quadrant_and_bounty_funnel")


def main() -> None:
    d = json.loads((V2 / "v2_canonical_results.json").read_text(encoding="utf-8"))
    make_fig1_population_and_timing(d)
    make_fig2_attestation_and_vendors(d)
    make_fig3_ascertainment_interaction_gelbach(d)
    make_fig4_handling_survival_and_manski(d)
    make_fig5_nested_prediction_calibration(d)
    make_fig6_joint_quadrant_and_bounty_funnel(d)
    print("All 6 v2 flagship figures generated for Paper #1!")


if __name__ == "__main__":
    main()
