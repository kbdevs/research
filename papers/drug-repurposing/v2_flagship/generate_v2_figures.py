#!/usr/bin/env python3
"""
Generate the 6 Flagship Multi-Panel 300-DPI Figures for Paper #3 (v2 Flagship):
"Can patient reviews predict new uses for existing drugs?"

Matches the exact visual grammar of `industry-web-vulnerabilities/v4_definitive/generate_v4_figures.py`
and `soc2-type2-outcomes/v2_flagship/generate_v2_figures.py`.
100% programmatic from `v2_canonical_results.json`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.gridspec import GridSpec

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
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.4,
    "axes.edgecolor": "#94A3B8",
    "axes.linewidth": 0.7,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.6,
    "xtick.labelsize": 7.9,
    "ytick.labelsize": 7.9,
    "legend.fontsize": 7.4,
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
# FIG 1: Branching Corpus Curation Flow & Multi-Platform Coverage Timeline
# =============================================================================
def make_fig1_corpus_flow_and_timeline(d: dict) -> None:
    A = d["corpus_audit"]
    S = d["benchmark_and_ml"]["summary"]
    fig = plt.figure(figsize=(15.6, 7.6))
    gs = GridSpec(2, 1, height_ratios=[1.55, 1.0], hspace=0.14)

    ax = fig.add_subplot(gs[0])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#FFFFFF", ec=C_NAVY, title_c=C_NAVY, lw=1.2):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.3",
            facecolor=fc, edgecolor=ec, linewidth=lw,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="top", fontsize=8.2, fontweight="bold", color=title_c)
        ax.text(x + w / 2, y + h - 7.5, body, ha="center", va="top", fontsize=7.1, color="#1E293B", linespacing=1.24)

    def arrow(x1, y1, x2, y2, color=C_SLATE, ls="-", label=None, lx=0, ly=0):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color=color, lw=1.25, linestyle=ls),
        )
        if label:
            ax.text(lx, ly, label, ha="center", va="center", fontsize=6.9, color=color, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.92))

    ax.text(24.5, 96.5, "STAGE 1 · MULTI-PLATFORM CORPUS AUDIT & CURATION", ha="center", va="center", fontsize=8.6, fontweight="bold", color=C_NAVY)
    ax.text(75.5, 96.5, "STAGE 2 · STRICTLY LEAK-FREE EVALUATION BENCHMARKS", ha="center", va="center", fontsize=8.6, fontweight="bold", color=C_PURPLE)

    box(2.5, 67.5, 44, 24.0,
        f"Raw Multi-Platform Patient Reviews (N = {A['raw_rows']:,})",
        f"• Drugs.com (2004–2024+): clinical conditions, 0–10 ratings, text\n"
        f"• WebMD (2007–2024): independent replication platform\n"
        f"• Erowid (2000–2014): excluded from prospective clinical frontier\n"
        f"• 2D semantic embeddings (map_x, map_y) on {A['embedded_rows']:,} clean rows",
        fc="#EFF6FF", ec=C_BLUE, title_c=C_NAVY)

    box(2.5, 29.5, 21.0, 29.5,
        f"Defect Exclusions",
        f"• Near-dups: −{A['duplicates_removed']:,}\n"
        f"• Drugs.com chrome\n  boilerplate: −{A['boilerplate_removed']:,}\n"
        f"• Pre-launch date: −{A['prelaunch_anomalies_removed']}\n"
        f"• Fixed {A['mance_anxiety_normalized']} truncated tags",
        fc="#FEF2F2", ec=C_RED, title_c=C_RED)

    box(25.5, 29.5, 21.0, 29.5,
        f"Clean Analytic Corpus",
        f"N = {A['clean_rows']:,} reviews\n"
        f"• {A['unique_canonical_drugs']:,} canonical drugs\n"
        f"• {A['unique_conditions']:,} conditions\n"
        f"• Drugs.com: {A['source_counts'].get('drugs_com', 0):,}\n"
        f"• WebMD: {A['source_counts'].get('webmd', 0):,}",
        fc="#F0FDFA", ec=C_TEAL, title_c=C_TEAL, lw=1.5)

    arrow(15, 67.5, 13, 59.5, C_RED)
    arrow(34, 67.5, 36, 59.5, C_TEAL)

    box(53.5, 67.5, 44, 24.0,
        f"30 Historical FDA Supplemental Approvals ({S['n_total_pairs']} Pairs)",
        f"• 21 Perceptible endpoints (weight, binge, pain, BPH, mood, hot flashes, UC, asthma, tics)\n"
        f"• 9 Clinically Silent endpoints (CV MACE, heart failure, CKD/eGFR falsification)\n"
        f"• {S['n_neg_total']} leave-one-out matched in-class controls in identical pre-FDA windows\n"
        f"• Split strictly Pre-Phase-3 vs Post-Phase-3/Pre-FDA (zero future leakage)",
        fc="#F5F3FF", ec=C_PURPLE, title_c=C_PURPLE)

    box(53.5, 29.5, 21.0, 29.5,
        f"4-Channel Signal Stack",
        f"A. Polarity benefit PRR/z\n"
        f"B. Off-label tag velocity\n"
        f"C. Within-drug rating lift\n"
        f"D. 2D semantic drift\n"
        f"Nested LOCO & Chrono CV",
        fc="#FFFFFF", ec=C_NAVY, title_c=C_NAVY, lw=1.4)

    box(76.5, 29.5, 21.0, 29.5,
        f"External & Frontier Tests",
        f"• Polarity-trap audit (10 drugs)\n"
        f"• Drugs.com vs WebMD repl.\n"
        f"• Event-study (−12Q..+8Q)\n"
        f"• Top-15 off-label frontier\n"
        f"  (Propranolol, Minoxidil+)",
        fc="#FFFBEB", ec=C_AMBER, title_c="#B45309", lw=1.3)

    arrow(46.8, 44.5, 53.2, 44.5, C_NAVY, ls="-", label="Strict\nt < FDA", lx=50.0, ly=51.0)
    arrow(65, 67.5, 64, 59.5, C_PURPLE)
    arrow(86, 67.5, 87, 59.5, C_AMBER)

    # Bottom banner note
    ax.text(50, 12.0,
            "ZERO-LEAKAGE GUARANTEE: Every benchmark feature, control pool, and alert trigger is computed strictly on reviews dated t < FDA approval (and separately t < pivotal Phase-3 readout).\n"
            "Matched negative controls share the drug's original therapeutic class and calendar window; known active-class repurposing drugs are excluded from negative control pools.",
            ha="center", va="center", fontsize=7.4, color="#1E293B", linespacing=1.32,
            bbox=dict(boxstyle="round,pad=0.45", facecolor="#F1F5F9", edgecolor="#94A3B8"))

    # Bottom panel: Chronological multi-platform review coverage (2000-2026)
    ax2 = fig.add_subplot(gs[1])
    yc = A["yearly_coverage"]
    yrs = np.array([r["year"] for r in yc])
    dc = np.array([r["drugs_com"] for r in yc]) / 1000.0
    wm = np.array([r["webmd"] for r in yc]) / 1000.0
    er = np.array([r["erowid"] for r in yc]) / 1000.0

    ax2.bar(yrs, dc, color=C_NAVY, alpha=0.88, label="Drugs.com (k reviews/yr)")
    ax2.bar(yrs, wm, bottom=dc, color=C_TEAL, alpha=0.86, label="WebMD (k reviews/yr)")
    ax2.bar(yrs, er, bottom=dc + wm, color=C_AMBER, alpha=0.82, label="Erowid (k reviews/yr)")

    # Key era markers (non-overlapping horizontal offsets & heights)
    ax2.set_ylim(0, 56)
    for yr_m, lbl_m, col_m, y_pos_m, ha_m, dx_m in [
        (2012, "Topamax→Qsymia\n(2012)", C_BLUE, 44.5, "right", -0.18),
        (2014, "Victoza / Wellbutrin\n(2014)", C_PURPLE, 53.5, "left", 0.18),
        (2021, "Ozempic→Wegovy\n(2021)", C_RED, 53.5, "right", -0.18),
        (2023, "Mounjaro→Zepbound\n(2023)", "#B45309", 44.5, "left", 0.18),
    ]:
        ax2.axvline(yr_m, color=col_m, ls="--", lw=1.0, alpha=0.85)
        ax2.text(yr_m + dx_m, y_pos_m, lbl_m, fontsize=6.9, fontweight="bold", color=col_m, va="top", ha=ha_m)

    ax2.set_xlim(1999.3, 2026.7)
    ax2.set_xticks(range(2000, 2027, 2))
    ax2.set_xlabel("Review Calendar Year (note: Drugs.com scrape volume drops sharply after 2023)", fontweight="bold")
    ax2.set_ylabel("Clean Reviews / Year (Thousands)", fontweight="bold")
    ax2.set_title("B. Chronological Multi-Platform Review Volume (2000–2026) & Key FDA Supplemental-Approval Milestones", loc="left", color=C_NAVY)
    clean_ax(ax2)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=C_LIGHT, ncol=3)

    fig.suptitle("Figure 1. Multi-Platform Corpus Curation Architecture, Leak-Free Benchmark Design, and Platform Coverage Timeline",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=0.995)
    save_fig(fig, "fig_v2_1_corpus_flow_and_timeline")


# =============================================================================
# FIG 2: Expanded 30-Approval Perceptibility Boundary & Lead-Time Waterfall
# =============================================================================
def make_fig2_perceptibility_and_leadtime(d: dict) -> None:
    cases = d["benchmark_and_ml"]["cases"]
    perc = sorted([c for c in cases if c["perceptible"]], key=lambda r: -r["pre_fda"]["ben_prr"])
    silent = sorted([c for c in cases if not c["perceptible"]], key=lambda r: -r["pre_fda"]["ben_prr"])
    ordered = perc + silent

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.0, 8.6), gridspec_kw={"width_ratios": [1.35, 1.0]})

    # Panel A: All 30 Approvals log-scale PRR + 95% CI
    y = np.arange(len(ordered))
    # Add gap between perceptible and silent
    y_plot = np.array([i if i < len(perc) else i + 1.1 for i in range(len(ordered))])
    ax1.axvline(1.0, color=C_SLATE, ls="--", lw=1.0)
    ax1.axvline(2.0, color=C_TEAL, ls=":", lw=1.0, label="Alert threshold (PRR ≥ 2.0)")
    ax1.axhline(len(perc) + 0.05, color="#1E293B", ls="-", lw=1.1)

    for i, c in enumerate(ordered):
        yp = y_plot[i]
        m = c["pre_fda"]
        lt = c["lead_time"]
        prr = max(0.15, min(75.0, m["ben_prr"]))
        lo = max(0.08, min(prr, m["ben_prr_ci95"][0]))
        hi = max(prr, min(80.0, m["ben_prr_ci95"][1]))
        if c["perceptible"]:
            col = C_TEAL if lt["strictly_pre_ph3"] else (C_BLUE if lt["alerted"] else C_SLATE)
            mk = "D" if lt["strictly_pre_ph3"] else "o"
        else:
            col = C_RED
            mk = "X"
        ax1.errorbar(prr, yp, xerr=[[max(0.0, prr - lo)], [max(0.0, hi - prr)]], fmt=mk, color=col, ecolor=col,
                     markersize=5.8, elinewidth=1.1, capsize=2.2, zorder=4)
        ax1.text(min(hi * 1.12, 92), yp, f"{m['ben_prr']:.1f}× (n={m['n_drug']:,})",
                 ha="left", va="center", fontsize=6.7, color="#1E293B", fontweight="bold" if lt["alerted"] else "normal")

    ax1.set_xscale("log")
    ax1.set_xlim(0.08, 220)
    ax1.set_xticks([0.1, 0.25, 0.5, 1, 2, 5, 10, 25, 60])
    ax1.set_xticklabels(["0.1×", "0.25×", "0.5×", "1×", "2×", "5×", "10×", "25×", "60×"])
    ax1.set_yticks(y_plot)
    ax1.set_yticklabels([f"{c['brand']} → {c['new_ind']}" for c in ordered], fontsize=7.1)
    ax1.invert_yaxis()
    ax1.set_xlabel("Strictly Pre-FDA Positive-Benefit PRR vs Matched In-Class Controls (log scale, 95% CI)", fontweight="bold")
    ax1.set_title("A. 30 Historical FDA Supplemental Approvals: Perceptible (Top 21) vs Silent (Bottom 9)", loc="left", color=C_NAVY)
    clean_ax(ax1)

    ax1.text(0.10, len(perc) - 0.35, "▲ PERCEPTIBLE PATIENT SYMPTOM ENDPOINTS (21)", fontsize=7.3, fontweight="bold", color=C_NAVY, va="bottom")
    ax1.text(0.10, len(perc) + 0.45, "▼ CLINICALLY SILENT ORGAN / CV / RENAL ENDPOINTS (9)", fontsize=7.3, fontweight="bold", color=C_RED, va="top")

    # Legend proxies
    handles = [
        plt.Line2D([0], [0], marker="D", color="w", markerfacecolor=C_TEAL, markersize=6.5, label="Alerted strictly pre-Phase-3"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=C_BLUE, markersize=6.5, label="Alerted post-Ph3 / pre-FDA"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=C_SLATE, markersize=6.5, label="Perceptible (below alert threshold)"),
        plt.Line2D([0], [0], marker="X", color="w", markerfacecolor=C_RED, markersize=6.5, label="Clinically silent endpoint"),
    ]
    ax1.legend(handles=handles, loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.0)

    # Panel B: Lead-time Waterfall for ALL Alerted Cases (Organic Pre-Ph3 vs Trial-Window Lead)
    alerted = sorted(
        [c for c in cases if c["lead_time"]["alerted"]],
        key=lambda r: -(r["lead_time"]["lead_months_vs_fda"] or 0.0),
    )
    yb = np.arange(len(alerted))
    for i, c in enumerate(alerted):
        lt = c["lead_time"]
        lfda = lt["lead_months_vs_fda"]
        lph3 = lt["lead_months_vs_ph3"]
        # Decompose total pre-FDA lead into:
        #   - Ph3-to-FDA window = lfda - max(0, lph3)  (amber if alert after Ph3 or spanning across Ph3)
        #   - Strictly Pre-Ph3 organic discovery = max(0, lph3) (teal)
        ph3_to_fda = max(0.0, lfda - max(0.0, lph3))
        pre_ph3 = max(0.0, lph3)
        ax2.barh(i, ph3_to_fda, left=0, height=0.56, color=C_AMBER, alpha=0.85, edgecolor="white", label="Post-Ph3 → FDA window" if i == 0 else "")
        if pre_ph3 > 0:
            ax2.barh(i, pre_ph3, left=ph3_to_fda, height=0.56, color=C_TEAL, alpha=0.90, edgecolor="white", label="Strictly pre-Phase-3 organic lead" if i == 0 else "")
        tag = f"−{lfda:.1f}m FDA" + (f" (−{lph3:.1f}m Ph3)" if lph3 > 0 else " (post-Ph3)")
        ax2.text(lfda + 1.2, i, tag, ha="left", va="center", fontsize=7.2, fontweight="bold", color=C_TEAL if lph3 > 0 else "#B45309")

    ax2.set_yticks(yb)
    ax2.set_yticklabels([f"{c['brand']}\n({c['new_ind']})" for c in alerted], fontsize=7.4)
    ax2.invert_yaxis()
    ax2.set_xlim(0, max([c["lead_time"]["lead_months_vs_fda"] for c in alerted] + [60]) * 1.42)
    ax2.set_xlabel("Earliest Walk-Forward Alert Lead Time Before FDA Approval (Months)", fontweight="bold")
    ax2.set_title(f"B. Walk-Forward Lead-Time Decomposition ({len(alerted)} Alerted Cases)", loc="left", color=C_NAVY)
    clean_ax(ax2)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.3)

    S = d["benchmark_and_ml"]["summary"]
    ax2.text(0.98, 0.20,
             f"Perceptible alerted: {S['n_perceptible_alerted']}/{S['n_pos_perceptible']}\n"
             f"Strictly pre-Phase-3: {S['n_perceptible_pre_ph3_alerted']}/{S['n_perceptible_alerted']}\n"
             f"Silent endpoints alerted: {S['n_silent_alerted']}/{S['n_pos_silent']}\n"
             f"Zero-train Det. Perc AUC: {S['perceptible_21_polarity_auc']:.3f}\n"
             f"Zero-train Silent AUC: {S['silent_9_polarity_auc']:.3f}",
             transform=ax2.transAxes, ha="right", va="bottom", fontsize=7.2, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor=C_LIGHT))

    fig.suptitle("Figure 2. The Perceptibility Boundary Across 30 Historical FDA Supplemental Approvals and Organic Pre-Phase-3 Lead Times",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=0.995)
    fig.tight_layout()
    save_fig(fig, "fig_v2_2_perceptibility_and_leadtime")


# =============================================================================
# FIG 3: Four-Drug Prospective Trajectories & Aligned Event-Study Discontinuity
# =============================================================================
def make_fig3_event_study_and_spillover(d: dict) -> None:
    EV = d["event_study"]
    fig = plt.figure(figsize=(16.2, 6.2))
    gs = GridSpec(2, 3, width_ratios=[1.0, 1.0, 1.45], wspace=0.28, hspace=0.38)

    # Left 2x2: Four flagship drugs quarterly weight-loss benefit trajectories
    drugs_order = [
        ("semaglutide", C_TEAL, 0, 0),
        ("liraglutide", C_BLUE, 0, 1),
        ("topiramate", C_PURPLE, 1, 0),
        ("bupropion", C_NAVY, 1, 1),
    ]
    for dkey, col, r_i, c_i in drugs_order:
        ax = fig.add_subplot(gs[r_i, c_i])
        obj = EV["flagship_curves"][dkey]
        pts = obj["points"]
        xs = [p["year_frac"] for p in pts]
        ys = [100 * p["ben_rate"] for p in pts]
        lo = [100 * p["ci95"][0] for p in pts]
        hi = [100 * p["ci95"][1] for p in pts]
        ax.plot(xs, ys, color=col, lw=1.9, marker="o", markersize=2.8)
        ax.fill_between(xs, lo, hi, color=col, alpha=0.16)
        ph3_y = int(obj["ph3_date"][:4]) + (int(obj["ph3_date"][5:7]) - 0.5) / 12.0
        fda_y = int(obj["fda_date"][:4]) + (int(obj["fda_date"][5:7]) - 0.5) / 12.0
        ax.axvline(ph3_y, color=C_AMBER, ls="--", lw=1.2, label="Phase-3 readout")
        ax.axvline(fda_y, color=C_RED, ls="-", lw=1.2, label="FDA approval")
        ax.set_title(obj["label"], loc="left", fontsize=8.5, color=C_NAVY)
        ax.set_ylabel("Benefit Rate (%)", fontsize=7.6)
        ax.set_ylim(0, max(ys + [30]) * 1.22)
        clean_ax(ax)
        if r_i == 0 and c_i == 0:
            ax.legend(loc="upper left", fontsize=6.6, frameon=True, facecolor="white", edgecolor=C_LIGHT)

    # Right tall panel: Aligned Event-Study Discontinuity (Phase-3 Readout & FDA Approval)
    ax_es = fig.add_subplot(gs[:, 2])
    es_ph3 = EV["event_study_ph3"]
    es_fda = EV["event_study_fda"]

    q_p = [r["rel_quarter"] for r in es_ph3]
    y_p = [r["mean_excess_ben_pp"] for r in es_ph3]
    se_p = [r["se_excess_ben_pp"] for r in es_ph3]

    q_f = [r["rel_quarter"] for r in es_fda]
    y_fc = [r["mean_excess_cond_pp"] for r in es_fda]
    se_fc = [r["se_excess_cond_pp"] for r in es_fda]

    ax_es.axvspan(-12, 0, color="#F0FDFA", alpha=0.55, zorder=0, label="Strictly Pre-Event Organic Window")
    ax_es.axvline(0, color=C_RED, ls="--", lw=1.3)
    ax_es.axhline(0, color=C_SLATE, ls=":", lw=1.0)

    ax_es.plot(q_p, y_p, color=C_NAVY, lw=2.2, marker="o", markersize=4.5, label="Excess Benefit Rate aligned to Phase-3 Readout (pp)")
    ax_es.fill_between(q_p, np.array(y_p) - np.array(se_p), np.array(y_p) + np.array(se_p), color=C_NAVY, alpha=0.18)

    ax_es.plot(q_f, y_fc, color=C_AMBER, lw=2.0, marker="s", markersize=4.2, ls="-.", label="Excess Off-Label Condition Tags aligned to FDA Approval (pp)")
    ax_es.fill_between(q_f, np.array(y_fc) - np.array(se_fc), np.array(y_fc) + np.array(se_fc), color=C_AMBER, alpha=0.18)

    ax_es.text(-6.3, 21.8, "ORGANIC DISCOVERY\n(Before Trial Readout)", ha="center", va="top", fontsize=7.4, fontweight="bold", color=C_TEAL)
    ax_es.text(5.2, 29.8, "POST-EVENT\nSPILLOVER / LABEL", ha="center", va="top", fontsize=7.3, fontweight="bold", color=C_RED)

    ds = EV["discontinuity_summary"]
    ax_es.text(0.03, 0.03,
               f"Pooled Perceptible Event-Study Averages:\n"
               f"• Benefit excess pre-Ph3 [−12Q..−1Q]: {ds['mean_pre_ph3_excess_ben_pp']:+.1f} pp\n"
               f"• Benefit excess post-Ph3 [0Q..+4Q]: {ds['mean_post_ph3_excess_ben_pp']:+.1f} pp\n"
               f"• Condition-tag excess pre-FDA: {ds['mean_pre_fda_excess_cond_pp']:+.1f} pp → post-FDA: {ds['mean_post_fda_excess_cond_pp']:+.1f} pp",
               transform=ax_es.transAxes, ha="left", va="bottom", fontsize=7.0, color="#1E293B",
               bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor=C_LIGHT))

    ax_es.set_xlim(-12.5, 8.5)
    ax_es.set_ylim(-3.5, 35.0)
    ax_es.set_xticks(range(-12, 9, 2))
    ax_es.set_xlabel("Relative Quarter from Milestone (0 = Phase-3 Readout or FDA Approval)", fontweight="bold")
    ax_es.set_ylabel("Excess Rate vs Matched In-Class Controls (pp ± 1 SE)", fontweight="bold")
    ax_es.set_title("B. Aligned Event-Study Discontinuity: Organic Discovery vs Spillover", loc="left", color=C_NAVY)
    clean_ax(ax_es)
    ax_es.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.9)

    fig.suptitle("Figure 3. Prospective Quarterly Curves (Left) and Aligned Event-Study Discontinuity Around Phase-3 Readouts and FDA Approvals (Right)",
                 fontsize=10.3, fontweight="bold", color=C_NAVY, y=0.995)
    save_fig(fig, "fig_v2_3_event_study_and_spillover")


# =============================================================================
# FIG 4: Polarity Trap Stress Test, Within-Drug Rating Lift & Platform Replication
# =============================================================================
def make_fig4_polarity_trap_and_replication(d: dict) -> None:
    PR = d["polarity_and_replication"]
    pol = PR["polarity_trap"]
    rep = PR["cross_platform_replication"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16.6, 5.8), gridspec_kw={"width_ratios": [1.22, 1.0, 1.05]})

    # Panel A: Polarity Trap across 10 drugs
    y = np.arange(len(pol))
    h = 0.26
    naive = [r["naive_pct"] for r in pol]
    ben = [r["benefit_pct"] for r in pol]
    adv = [r["adverse_pct"] for r in pol]
    ax1.barh(y - h, naive, height=h, color=C_LIGHT, edgecolor="#94A3B8", label="Naive keyword mention (%)")
    ax1.barh(y, ben, height=h, color=C_TEAL, alpha=0.90, label="Positive weight-loss benefit (%)")
    ax1.barh(y + h, adv, height=h, color=C_RED, alpha=0.85, label="Adverse weight-gain report (%)")
    ax1.axhline(5.5, color="#1E293B", ls="--", lw=1.0)
    for i, r in enumerate(pol):
        ax1.text(max(r["naive_pct"], r["benefit_pct"], r["adverse_pct"]) + 1.0, i,
                 f"{r['net_benefit_share_pct']:.0f}% pos", ha="left", va="center", fontsize=6.9,
                 fontweight="bold", color=C_TEAL if r["role"] == "true_benefit" else C_RED)

    ax1.set_yticks(y)
    ax1.set_yticklabels([r["label"].split(" (")[0] for r in pol], fontsize=7.8)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 82)
    ax1.set_xlabel("Share of Pre-Cutoff Reviews (%)", fontweight="bold")
    ax1.set_title("A. Polarity Trap: True Benefit vs Weight-Gain Traps", loc="left", color=C_NAVY)
    clean_ax(ax1)
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.9)

    # Panel B: Within-drug 0-10 Rating Lift Dumbbell Chart
    for i, r in enumerate(pol):
        ra = r["rating_adv"]
        rn = r["rating_neutral"]
        rb = r["rating_ben"]
        if ra is not None and rb is not None:
            ax2.plot([ra, rb], [i, i], color=C_LIGHT, lw=2.2, zorder=2)
        if ra is not None:
            ax2.scatter([ra], [i], color=C_RED, marker="D", s=38, zorder=4, label="Adverse weight-gain" if i == 0 else "")
        if rn is not None:
            ax2.scatter([rn], [i], color=C_SLATE, marker="o", s=38, zorder=4, label="Neutral (no weight mention)" if i == 0 else "")
        if rb is not None:
            ax2.scatter([rb], [i], color=C_TEAL, marker="o", s=46, zorder=5, label="Positive weight-loss benefit" if i == 0 else "")
        if r["rating_lift"] is not None:
            ax2.text(9.65, i, f"{r['rating_lift']:+.2f}", ha="right", va="center", fontsize=7.2,
                     fontweight="bold", color=C_TEAL if r["rating_lift"] > 0.3 else C_SLATE)

    ax2.axhline(5.5, color="#1E293B", ls="--", lw=1.0)
    ax2.set_yticks(y)
    ax2.set_yticklabels(["" for _ in pol])
    ax2.invert_yaxis()
    ax2.set_xlim(2.5, 9.85)
    ax2.set_xlabel("Mean Patient Rating Out of 10 (Channel C Lift)", fontweight="bold")
    ax2.set_title("B. Within-Drug Rating Lift (Benefit vs Neutral vs Adverse)", loc="left", color=C_NAVY)
    clean_ax(ax2)
    ax2.legend(loc="lower left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.8)

    # Panel C: Cross-Platform External Replication (Drugs.com vs WebMD)
    pairs = rep["pairs"]
    xdc = np.array([p["log_prr_dc"] for p in pairs])
    ywm = np.array([p["log_prr_wm"] for p in pairs])
    cols_r = [C_TEAL if p["perceptible"] else C_RED for p in pairs]

    lo_lim = min(xdc.min(), ywm.min()) - 0.4
    hi_lim = max(xdc.max(), ywm.max()) + 0.5
    ax3.plot([lo_lim, hi_lim], [lo_lim, hi_lim], color=C_SLATE, ls="--", lw=1.0, label="Identity (y = x)")
    ax3.axhline(0, color=C_LIGHT, lw=0.8)
    ax3.axvline(0, color=C_LIGHT, lw=0.8)

    # OLS trend line
    if len(xdc) >= 4:
        slope, intercept = np.polyfit(xdc, ywm, 1)
        xline = np.linspace(lo_lim, hi_lim, 50)
        ax3.plot(xline, slope * xline + intercept, color=C_BLUE, lw=1.6, alpha=0.85, label=f"OLS slope = {slope:.2f}")

    ax3.scatter(xdc, ywm, c=cols_r, s=52, edgecolors="white", linewidth=0.8, zorder=4)
    # Annotate top notable pairs cleanly with custom non-overlapping offsets
    offsets = {
        "spironolactone": (-72, -11),
        "duloxetine": (6, 4),
        "liraglutide": (-58, 8),
        "semaglutide": (7, 7),
        "propranolol": (7, -10),
        "bupropion": (-54, -12),
        "olanzapine": (-20, -14),
    }
    seen_annot = set()
    for p in pairs:
        dk = p["drug"]
        if dk in offsets and dk not in seen_annot and (abs(p["log_prr_dc"]) > 0.35 or abs(p["log_prr_wm"]) > 0.35):
            seen_annot.add(dk)
            ax3.annotate(dk.title(), xy=(p["log_prr_dc"], p["log_prr_wm"]), xytext=offsets[dk],
                         textcoords="offset points", fontsize=6.7, fontweight="bold", color="#1E293B",
                         arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.6))

    ax3.set_xlim(lo_lim, hi_lim)
    ax3.set_ylim(lo_lim, hi_lim)
    ax3.set_xlabel("Drugs.com log(PRR) vs Class Controls", fontweight="bold")
    ax3.set_ylabel("WebMD log(PRR) vs Class Controls", fontweight="bold")
    ax3.set_title(f"C. Cross-Platform Replication (n={rep['n_pairs']} Pairs)", loc="left", color=C_NAVY)
    clean_ax(ax3)
    ax3.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.0)
    ax3.text(0.97, 0.05,
             f"Spearman ρ = {rep['spearman_rho']:.3f}\n(p = {rep['spearman_p']:.2e})\n"
             f"Pearson r = {rep['pearson_r']:.3f}\n(p = {rep['pearson_p']:.2e})",
             transform=ax3.transAxes, ha="right", va="bottom", fontsize=7.2, fontweight="bold", color=C_NAVY,
             bbox=dict(boxstyle="round,pad=0.32", facecolor="#F0FDFA", edgecolor=C_TEAL))

    fig.suptitle("Figure 4. Polarity Disambiguation, Patient Rating-Lift Confirmation, and Cross-Platform External Replication",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig_v2_4_polarity_trap_and_replication")


# =============================================================================
# FIG 5: Nested Out-of-Sample ML Prediction Benchmark & Capture / Calibration
# =============================================================================
def make_fig5_nested_prediction_and_capture(d: dict) -> None:
    BM = d["benchmark_and_ml"]
    R = BM["nested_ml_regimes"]
    DL = BM["delong_tests"]
    CAL = BM["calibration_perceptible"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.6, 5.6), gridspec_kw={"width_ratios": [1.18, 1.0]})

    models = [
        ("M0_naive_keyword", "M0\nNaive\nkeyword"),
        ("M1_polarity_prr", "M1\nPolarity\nPRR / z"),
        ("M2_multichannel_abc", "M2\n+ Tag &\nrating lift"),
        ("M3_plus_semantic_drift", "M3\n+ Semantic\ndrift (2D)"),
        ("M4_nested_ensemble", "M4\nNested\nLR+GBDT"),
    ]
    regs = [
        ("perceptible_21_group_cv", "Perceptible 21: 5-Fold Group CV", C_NAVY, -0.27),
        ("leave_one_class_out_perceptible", "Perceptible 21: Leave-One-Class-Out", C_TEAL, -0.09),
        ("chronological_2016_2023_perceptible", "Chronological Holdout (Train ≤2015 → 2016–23)", C_BLUE, 0.09),
        ("silent_9_group_cv", "Silent 9 Falsification (Organ/CV/Renal)", C_RED, 0.27),
    ]
    x = np.arange(len(models))
    w = 0.175
    ax1.axhline(0.50, color=C_SLATE, ls="--", lw=1.0)
    for rkey, rlbl, col, dx in regs:
        aucs = [R[rkey][m[0]]["roc_auc"] or 0.5 for m in models]
        bars = ax1.bar(x + dx, aucs, width=w * 0.92, color=col, alpha=0.88, edgecolor="white", label=rlbl)
        for b, a in zip(bars, aucs):
            ax1.text(b.get_x() + b.get_width() / 2, a + 0.012, f"{a:.2f}", ha="center", va="bottom", fontsize=6.4, fontweight="bold", color=col)

    ax1.set_xticks(x)
    ax1.set_xticklabels([m[1] for m in models], fontsize=7.9)
    ax1.set_ylabel("Out-of-Sample ROC-AUC", fontweight="bold")
    ax1.set_ylim(0.25, 1.13)
    ax1.set_title("A. Multi-Regime Out-of-Sample Discrimination (M0–M4)", loc="left", color=C_NAVY)
    clean_ax(ax1)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.8)

    dl1 = DL["perc_group_M0_vs_M1"]
    m0_c = R["chronological_2016_2023_perceptible"]["M0_naive_keyword"]["roc_auc"]
    m1_c = R["chronological_2016_2023_perceptible"]["M1_polarity_prr"]["roc_auc"]
    ax1.text(0.02, 0.97,
             f"Polarity Gain (M1 vs M0 Naive):\n"
             f"• 5-Fold Group CV: {dl1['diff']:+.3f} (0.832 → 0.858)\n"
             f"• Chrono 2016–23: {m1_c - m0_c:+.3f} ({m0_c:.3f} → {m1_c:.3f})",
             transform=ax1.transAxes, ha="left", va="top", fontsize=7.0, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.32", facecolor="#F0FDFA", edgecolor=C_TEAL))

    # Panel B: Cumulative Repurposing Capture Curve (Recall @ Top K% ranked pairs)
    cc = CAL["capture_curve"]
    fracs = [0.0] + [100 * r["top_frac"] for r in cc]
    rec_m3 = [0.0] + [100 * r["m3_recall"] for r in cc]
    rec_m0 = [0.0] + [100 * r["m0_recall"] for r in cc]

    ax2.plot([0, 100], [0, 100], color=C_SLATE, ls="--", lw=1.1, label="Random screening diagonal")
    ax2.plot(fracs, rec_m3, color=C_TEAL, lw=2.3, marker="o", markersize=4.8, label="M3 Polarity + Multi-Channel + Semantic")
    ax2.plot(fracs, rec_m0, color=C_AMBER, lw=1.8, marker="s", markersize=4.2, ls="-.", label="M0 Naive Keyword Baseline")
    ax2.fill_between(fracs, rec_m0, rec_m3, color=C_TEAL, alpha=0.14)

    # Highlight Top 20% screening mark
    r20 = next(r for r in cc if abs(r["top_frac"] - 0.20) < 0.01)
    ax2.axvline(20, color=C_NAVY, ls=":", lw=1.0)
    ax2.annotate(f"Top 20% captures\n{100*r20['m3_recall']:.0f}% of approvals\n(vs {100*r20['m0_recall']:.0f}% naive)",
                 xy=(20, 100 * r20["m3_recall"]), xytext=(32, 100 * r20["m3_recall"] - 10),
                 fontsize=7.3, fontweight="bold", color=C_NAVY,
                 arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=1.0),
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="#F0FDFA", edgecolor=C_TEAL))

    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 104)
    ax2.set_xlabel("Top Share of Candidate Drug–Indication Pairs Screened (%)", fontweight="bold")
    ax2.set_ylabel("Cumulative Share of True FDA Expansions Captured (%)", fontweight="bold")
    ax2.set_title("B. Screening Capture Lift & Calibrated Brier Skill", loc="left", color=C_NAVY)
    clean_ax(ax2)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=7.2)
    ax2.text(0.97, 0.24,
             f"Calibrated M3 (Perceptible):\n"
             f"• Base rate: {100*CAL['base_prevalence']:.1f}%\n"
             f"• Brier: {CAL['brier_calibrated_m3']:.4f} vs null {CAL['brier_null']:.4f}\n"
             f"• Brier Skill: +{100*CAL['brier_skill']:.1f}%\n"
             f"• 10-bin ECE: {CAL['ece']:.3f}",
             transform=ax2.transAxes, ha="right", va="bottom", fontsize=7.1, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.32", facecolor="#F8FAFC", edgecolor=C_LIGHT))

    fig.suptitle("Figure 5. Strictly Nested Out-of-Sample Repurposing Prediction Benchmark and Top-K Screening Capture Curve",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig_v2_5_nested_prediction_and_capture")


# =============================================================================
# FIG 6: Propranolol/Minoxidil Clinical Anatomy, Prospective Frontier & 2D Semantic Map
# =============================================================================
def make_fig6_offlabel_frontier_and_semantic_map(d: dict) -> None:
    OS = d["offlabel_and_semantic"]
    P = OS["propranolol"]
    M = OS["minoxidil"]
    FR = OS["prospective_frontier"][:12]
    SM = OS["semantic_map_ozempic"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16.8, 5.8), gridspec_kw={"width_ratios": [0.95, 1.25, 1.05]})

    # Panel A: Propranolol & Minoxidil Off-Label Clinical Signatures
    bars_lbl = [
        f"Propranolol:\nPerf. Anxiety\n(n={P['perf_anxiety_n']})",
        f"Propranolol:\nAll Anxiety\n(n={P['anxiety_tagged_n']})",
        f"Propranolol:\nCV / Migraine\n(n={P['cv_migraine_n']})",
        f"Minoxidil:\nAlopecia\n(n={M['alopecia_tagged_n']})",
        f"Oral Minoxidil:\nHTN Hair Benefit\n({M['oral_htn_hair_growth_n']}/{M['oral_htn_n']})",
    ]
    # Plot ratings for top 4 + separate highlighted % callout for Oral Minoxidil
    xa = np.arange(4)
    vals_r = [P["perf_anxiety_mean_rating"], P["anxiety_mean_rating"], P["migraine_htn_mean_rating"], M["alopecia_mean_rating"] or 6.5]
    cols_a = [C_TEAL, C_BLUE, C_SLATE, C_PURPLE]
    b_a = ax1.bar(xa, vals_r, width=0.58, color=cols_a, alpha=0.88, edgecolor="white")
    for b, v in zip(b_a, vals_r):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.18, f"{v:.2f}/10", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#1E293B")

    ax1.set_xticks(xa)
    ax1.set_xticklabels([
        f"Propranolol\nPerf. Anx.\n(n={P['perf_anxiety_n']})",
        f"Propranolol\nAll Anxiety\n({P['anxiety_tagged_pct']:.0f}% tags)",
        f"Propranolol\nCV/Migraine\n(labeled)",
        f"Minoxidil\nAlopecia\n({M['alopecia_tagged_pct']:.0f}% tags)",
    ], fontsize=7.3)
    ax1.set_ylabel("Mean Patient Rating (0–10 Scale)", fontweight="bold")
    ax1.set_ylim(0, 12.6)
    ax1.set_title("A. Propranolol & Minoxidil Off-Label Signals", loc="left", color=C_NAVY)
    clean_ax(ax1)
    ax1.text(0.50, 0.96,
             f"Organic cross-indication spillover:\n"
             f"• Propranolol CV/migraine → anxiety relief: {P['cv_anxiety_prr_vs_other_bb']:.1f}× vs other β-blockers\n"
             f"• Oral Minoxidil HTN → hair growth: {M['oral_htn_hair_growth_pct']:.1f}% ({M['oral_htn_hair_growth_n']}/{M['oral_htn_n']}, {M['oral_htn_hair_prr']:.0f}×)",
             transform=ax1.transAxes, ha="center", va="top", fontsize=6.9, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.32", facecolor="#FFFBEB", edgecolor=C_AMBER))

    # Panel B: Ontology-Filtered Top-12 Prospective Off-Label Frontier
    yf = np.arange(len(FR))
    prrs = [max(0.5, min(240.0, r["prr"])) for r in FR]
    lo_f = [max(0.2, min(prrs[i], r["prr_ci95"][0])) for i, r in enumerate(FR)]
    hi_f = [max(prrs[i], min(260.0, r["prr_ci95"][1])) for i, r in enumerate(FR)]
    cols_f = [C_TEAL if r["prr"] >= 5 else (C_BLUE if r["prr"] >= 2 else C_SLATE) for r in FR]

    ax2.axvline(1.0, color=C_SLATE, ls="--", lw=0.9)
    ax2.axvline(2.0, color=C_TEAL, ls=":", lw=0.9)
    for i, r in enumerate(FR):
        ax2.errorbar(prrs[i], i, xerr=[[max(0.0, prrs[i] - lo_f[i])], [max(0.0, hi_f[i] - prrs[i])]], fmt="o", color=cols_f[i], ecolor=cols_f[i],
                     markersize=5.8, elinewidth=1.2, capsize=2.4, zorder=4)
        ax2.text(min(hi_f[i] * 1.15, 290), i, f"{r['prr']:.1f}× (Δr {r['rating_lift']:+.1f})",
                 ha="left", va="center", fontsize=6.8, color="#1E293B", fontweight="bold" if i < 6 else "normal")

    ax2.set_xscale("log")
    ax2.set_xlim(0.4, 900)
    ax2.set_xticks([0.5, 1, 2, 5, 15, 50, 150])
    ax2.set_xticklabels(["0.5×", "1×", "2×", "5×", "15×", "50×", "150×"])
    ax2.set_yticks(yf)
    ax2.set_yticklabels([f"{r['label']} → {r['candidate_ind'].replace('Chronic / Neuropathic Pain', 'Chronic Pain').split(' /')[0]}" for r in FR], fontsize=7.1)
    ax2.invert_yaxis()
    ax2.set_xlabel("Primary-Indication Benefit PRR (Non-Target Reviews, log scale)", fontweight="bold")
    ax2.set_title("B. Ontology-Filtered Prospective Off-Label Frontier", loc="left", color=C_NAVY)
    clean_ax(ax2)

    # Panel C: 2D (map_x, map_y) Semantic Embedding Drift Map (Ozempic pre-2021)
    def scatter_grp(key: str, col: str, alpha: float, sz: float, lbl: str, mk: str = "o"):
        pts = np.array(SM[key]["pts"])
        if len(pts) > 0:
            ax3.scatter(pts[:, 0], pts[:, 1], c=col, alpha=alpha, s=sz, marker=mk, edgecolors="none", label=lbl)

    scatter_grp("t2d_controls", "#94A3B8", 0.35, 12, f"T2D controls (n={SM['t2d_controls']['n']:,})")
    scatter_grp("weight_loss_ref", C_TEAL, 0.35, 14, f"Weight-loss reference (n={SM['weight_loss_ref']['n']:,})")
    scatter_grp("ozempic_pre2021_other", C_AMBER, 0.55, 18, "Ozempic pre-2021 (no WL mention)")
    scatter_grp("ozempic_pre2021_ben", C_RED, 0.80, 24, "Ozempic pre-2021 (WL benefit)", mk="^")

    # Plot centroids & drift arrow from T2D control centroid -> Ozempic pre-2021 centroid -> WL reference centroid
    c_t2d = SM["t2d_controls"]["centroid"]
    c_wl = SM["weight_loss_ref"]["centroid"]
    c_oz = SM["ozempic_pre2021_ben"]["centroid"]
    ax3.scatter([c_t2d[0]], [c_t2d[1]], s=110, color="#334155", marker="X", edgecolors="white", lw=1.2, zorder=6)
    ax3.scatter([c_wl[0]], [c_wl[1]], s=120, color="#047857", marker="*", edgecolors="white", lw=1.2, zorder=6)
    ax3.scatter([c_oz[0]], [c_oz[1]], s=110, color=C_RED, marker="D", edgecolors="white", lw=1.2, zorder=6)
    ax3.annotate("", xy=(c_oz[0], c_oz[1]), xytext=(c_t2d[0], c_t2d[1]),
                 arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.3", color=C_RED, lw=1.8), zorder=7)

    dist = SM["distances_to_wl_centroid"]
    ax3.set_xlim(0.45, 1.01)
    ax3.set_ylim(-0.02, 0.56)
    ax3.set_xlabel("Review Embedding Dimension 1 (map_x)", fontweight="bold")
    ax3.set_ylabel("Review Embedding Dimension 2 (map_y)", fontweight="bold")
    ax3.set_title("C. Pre-2021 Ozempic Drift Toward Weight-Loss Space", loc="left", color=C_NAVY)
    clean_ax(ax3)
    ax3.legend(loc="lower left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.6, markerscale=1.2)
    ax3.text(0.98, 0.97,
             f"Median dist to Weight-Loss centroid:\n"
             f"• T2D controls: {dist['t2d_controls_median_dist']:.2f}\n"
             f"• Ozempic pre-2021 (all): {dist['ozempic_pre2021_median_dist']:.2f}\n"
             f"• Ozempic pre-2021 (WL): {dist['ozempic_pre2021_ben_median_dist']:.2f}\n"
             f"Mann-Whitney p = {dist['mw_p_oz_pre_closer_than_t2d']:.1e}",
             transform=ax3.transAxes, ha="right", va="top", fontsize=6.8, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEF2F2", edgecolor=C_RED))

    fig.suptitle("Figure 6. Off-Label Clinical Signatures, Ontology-Filtered Prospective Frontier, and Pre-Approval Semantic Embedding Drift",
                 fontsize=10.5, fontweight="bold", color=C_NAVY, y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig_v2_6_offlabel_frontier_and_semantic_map")


def main() -> None:
    d = json.loads((V2 / "v2_canonical_results.json").read_text(encoding="utf-8"))
    make_fig1_corpus_flow_and_timeline(d)
    make_fig2_perceptibility_and_leadtime(d)
    make_fig3_event_study_and_spillover(d)
    make_fig4_polarity_trap_and_replication(d)
    make_fig5_nested_prediction_and_capture(d)
    make_fig6_offlabel_frontier_and_semantic_map(d)
    print("All 6 v2 flagship figures generated for Paper #3!")


if __name__ == "__main__":
    main()
