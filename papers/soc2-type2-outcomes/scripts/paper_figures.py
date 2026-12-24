"""Publication figures for Paper #1 (SOC 2 Type II attestation vs findings and handling)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NAVY = "#185369"
RUST = "#a04a32"
SLATE = "#6a787e"


def read_results() -> dict:
    return json.loads((ROOT / "data/soc2_study_results.json").read_text(encoding="utf-8"))


def save(fig, stem: str) -> None:
    (ROOT / "figures").mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(ROOT / "figures" / f"{stem}.{ext}", dpi=240, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def soc2_findings_by_tier() -> None:
    """Figure 1: Observed finding rates across SOC 2 attestation tiers and operational cues."""
    d = read_results()
    tiers = d["findings_by_tier"]
    bins = {r["key"]: r for r in d["findings_binary_features"]}

    rows = [
        (tiers[0]["label"], tiers[0]["n"], tiers[0]["hc_rate"], tiers[0]["hc_ci95"], tiers[0]["any_finding_rate"], tiers[0]["any_ci95"], False),
        ("Generic SOC 2 / trust portal (no Type II)", tiers[1]["n"], tiers[1]["hc_rate"], tiers[1]["hc_ci95"], tiers[1]["any_finding_rate"], tiers[1]["any_ci95"], False),
        ("Marketing-only SOC 2 Type II", tiers[2]["n"], tiers[2]["hc_rate"], tiers[2]["hc_ci95"], tiers[2]["any_finding_rate"], tiers[2]["any_ci95"], False),
        ("Trust-center SOC 2 Type II (scope-covered)", tiers[3]["n"], tiers[3]["hc_rate"], tiers[3]["hc_ci95"], tiers[3]["any_finding_rate"], tiers[3]["any_ci95"], False),
        ("Named trust-center vendor (Vanta/SafeBase/etc.)", bins["has_named_trust_vendor"]["n1"], bins["has_named_trust_vendor"]["hc_1"], bins["has_named_trust_vendor"]["ci_1"], None, None, True),
        ("Valid RFC 9116 security.txt", bins["has_security_txt"]["n1"], bins["has_security_txt"]["hc_1"], bins["has_security_txt"]["ci_1"], None, None, True),
    ]

    fig, ax = plt.subplots(figsize=(7.2, 3.05), layout="constrained")
    y = np.arange(len(rows))
    for i, (lbl, n, hc, hc_ci, any_r, any_ci, is_cue) in enumerate(rows):
        h_val = 100.0 * hc
        h_lo, h_hi = 100.0 * hc_ci[0], 100.0 * hc_ci[1]
        dy = -0.13 if any_r is not None else 0.0
        col = NAVY if not is_cue else "#2c6b57"
        ax.errorbar(
            h_val,
            i + dy,
            xerr=[[h_val - h_lo], [h_hi - h_val]],
            fmt="o" if not is_cue else "s",
            ms=4.8,
            lw=1.35,
            capsize=2.5,
            color=col,
            label="High or Critical" if i == 0 else ("Operational cue (H/C)" if i == 4 else None),
        )
        ax.annotate(f"{h_val:.1f}%", (h_hi + 1.0, i + dy), va="center", fontsize=7.6, color=col, weight="bold")
        if any_r is not None and any_ci is not None:
            a_val = 100.0 * any_r
            a_lo, a_hi = 100.0 * any_ci[0], 100.0 * any_ci[1]
            ax.errorbar(
                a_val,
                i + 0.14,
                xerr=[[a_val - a_lo], [a_hi - a_val]],
                fmt="D",
                ms=4.0,
                lw=1.15,
                capsize=2.2,
                color=RUST,
                label="Any finding (Low–Crit)" if i == 0 else None,
            )
            ax.annotate(f"{a_val:.1f}%", (a_hi + 1.0, i + 0.14), va="center", fontsize=7.3, color=RUST)

    ax.axhline(3.5, color="#b8c4c9", lw=0.9, ls="--")
    ax.set(
        yticks=y,
        yticklabels=[f"{r[0]}   n={r[1]:,}" for r in rows],
        xlabel="Completed November 2026 Peak assessments with finding (%)",
        xlim=(15, 76),
        ylim=(len(rows) - 0.35, -0.65),
    )
    ax.grid(axis="x", alpha=0.16)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=7.8)
    handles, lbls = ax.get_legend_handles_labels()
    fig.legend(handles, lbls, loc="upper center", bbox_to_anchor=(0.56, 1.07), ncol=3, frameon=False, fontsize=7.8)
    save(fig, "soc2-findings-by-tier")


def soc2_adjustment_ladder() -> None:
    """Figure 2: Multivariable adjustment ladders for Findings (left) and Engagement (right)."""
    d = read_results()
    fm = d["findings_models"]
    em = d["engagement_models_ipw"]

    def get_ame_ci(term: dict):
        ame = term["ame_pp"]
        if abs(term["coef"]) > 1e-6:
            scale = abs(ame / term["coef"])
            half = 1.96 * term["se"] * scale
        else:
            half = 1.96 * term["se"] * 25.0
        return ame, half

    left_items = [
        ("M0 · Unadjusted Type II", fm["M0_unadjusted_tiers"]["terms"]["soc2_type2_scope_covered"], NAVY),
        ("M1 · + Staging DNS & reach.", fm["M1_surface_and_reachability"]["terms"]["soc2_type2_scope_covered"], NAVY),
        ("M2 · + HTTP/DNS hygiene", fm["M2_plus_passive_hygiene"]["terms"]["soc2_type2_scope_covered"], NAVY),
        ("M3 · + security.txt & VDP", fm["M3_full_plus_security_ops"]["terms"]["soc2_type2_scope_covered"], NAVY),
        ("M3 · Valid security.txt (ref)", fm["M3_full_plus_security_ops"]["terms"]["has_security_txt"], RUST),
    ]
    right_items = [
        ("E0 · Unadjusted Type II (IPW)", em["E0_unadjusted_tiers"]["terms"]["soc2_type2_scope_covered"], NAVY),
        ("E1 · + Cohort & severity", em["E1_plus_cohort_and_severity"]["terms"]["soc2_type2_scope_covered"], NAVY),
        ("E2 · + security.txt & VDP", em["E2_full_plus_security_ops"]["terms"]["soc2_type2_scope_covered"], NAVY),
        ("E2 · Valid security.txt (ref)", em["E2_full_plus_security_ops"]["terms"]["has_security_txt"], RUST),
        ("E2 · VDP / bounty cue (ref)", em["E2_full_plus_security_ops"]["terms"]["has_vdp_or_bounty"], RUST),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.75), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.12)
    for ax, items, title, xlim in [
        (ax1, left_items, "A. High/Critical findings", (-38, 8)),
        (ax2, right_items, "B. Disclosure engagement (IPW)", (-6, 36)),
    ]:
        for i, (lbl, term, col) in enumerate(items):
            ame, half = get_ame_ci(term)
            ax.errorbar(ame, i, xerr=[[half], [half]], fmt="o" if col == NAVY else "s", ms=4.5, lw=1.3, capsize=2.5, color=col)
            ax.annotate(f"{ame:+.1f}", (ame, i), xytext=(0, 6.5), textcoords="offset points", ha="center", fontsize=7.4, color=col, weight="bold")
        ax.axvline(0, lw=0.9, color=SLATE)
        ax.set(
            yticks=range(len(items)),
            yticklabels=[x[0] for x in items],
            xlabel="Marginal effect vs no SOC 2 (pp)",
            xlim=xlim,
            ylim=(len(items) - 0.35, -0.7),
        )
        ax.set_title(title, loc="center", fontsize=8.8, color="#153f51", weight="bold")
        ax.grid(axis="x", alpha=0.15)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0, labelsize=7.3)
        ax.tick_params(axis="x", labelsize=7.4)

    save(fig, "soc2-adjustment-ladder")


def handling_engagement_and_speed() -> None:
    """Figure 3: Two-panel handling anatomy — IPW engagement rate vs conditional first-response speed."""
    d = read_results()
    ht = d["handling_by_tier"]
    hb = {r["key"]: r for r in d["handling_binary_features"]}

    labels = [
        "No public SOC 2",
        "Generic SOC 2 / trust",
        "Marketing Type II",
        "Trust-center Type II",
        "Valid security.txt",
    ]
    eng_vals = [100 * ht[0]["ipw_engagement_rate"], 100 * ht[1]["ipw_engagement_rate"], 100 * ht[2]["ipw_engagement_rate"], 100 * ht[3]["ipw_engagement_rate"], 100 * hb["has_security_txt"]["eng_rate_1"]]
    eng_cis = [ht[0]["ipw_engagement_ci95"], ht[1]["ipw_engagement_ci95"], ht[2]["ipw_engagement_ci95"], ht[3]["ipw_engagement_ci95"], hb["has_security_txt"]["eng_ci_1"]]

    lat_vals = [ht[0]["median_reply_hours"], ht[1]["median_reply_hours"], ht[2]["median_reply_hours"], ht[3]["median_reply_hours"], hb["has_security_txt"]["median_h_1"]]
    lat_cis = [ht[0]["median_reply_hours_ci95"], ht[1]["median_reply_hours_ci95"], ht[2]["median_reply_hours_ci95"], ht[3]["median_reply_hours_ci95"], hb["has_security_txt"]["median_h_1_ci95"]]
    lat_ns = [ht[0]["n_with_latency"], ht[1]["n_with_latency"], ht[2]["n_with_latency"], ht[3]["n_with_latency"], hb["has_security_txt"]["n1_lat"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.75), layout="constrained", sharey=True)
    fig.get_layout_engine().set(w_pad=0.14)
    y = np.arange(len(labels))
    for i in range(len(labels)):
        col = RUST if i == 4 else NAVY
        lo_e, hi_e = 100 * eng_cis[i][0], 100 * eng_cis[i][1]
        ax1.errorbar(eng_vals[i], i, xerr=[[eng_vals[i] - lo_e], [hi_e - eng_vals[i]]], fmt="o" if i < 4 else "s", ms=4.8, lw=1.35, capsize=2.5, color=col)
        ax1.annotate(f"{eng_vals[i]:.1f}%", (hi_e + 1.2, i), va="center", fontsize=7.5, color=col, weight="bold")

        lo_l, hi_l = lat_cis[i][0], min(lat_cis[i][1], 40.0)
        ax2.errorbar(lat_vals[i], i, xerr=[[max(0.0, lat_vals[i] - lo_l)], [max(0.0, hi_l - lat_vals[i])]], fmt="o" if i < 4 else "s", ms=4.8, lw=1.35, capsize=2.5, color=col)
        suffix = " (CI→68h)" if lat_cis[i][1] > 40.0 else ""
        ax2.annotate(f"{lat_vals[i]:.1f}h (n={lat_ns[i]}){suffix}", (hi_l + 0.9, i), va="center", fontsize=7.1, color=col, weight="bold" if i == 3 else "normal")

    ax1.axhline(3.5, color="#b8c4c9", lw=0.8, ls="--")
    ax2.axhline(3.5, color="#b8c4c9", lw=0.8, ls="--")
    ax1.set(yticks=y, yticklabels=labels, xlabel="Engaged families (%)", xlim=(12, 70), ylim=(len(labels) - 0.35, -0.65))
    ax2.set(xlabel="Median email reply latency (hours)", xlim=(0, 58))
    ax1.set_title("A. Engagement rate (IPW, N=2,024)", loc="left", fontsize=8.4, color="#153f51", weight="bold")
    ax2.set_title("B. Conditional reply speed (n=550)", loc="left", fontsize=8.4, color="#153f51", weight="bold")
    for ax in (ax1, ax2):
        ax.grid(axis="x", alpha=0.16)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0, labelsize=7.7)
        ax.tick_params(axis="x", labelsize=7.4)
    save(fig, "handling-engagement-and-speed")


def trust_posture_matrix() -> None:
    """Figure 4: Two-axis quadrant map answering 'fewer findings, better handling, both, or neither?'."""
    d = read_results()
    fb = {r["key"]: r for r in d["findings_binary_features"]}
    hb = {r["key"]: r for r in d["handling_binary_features"]}
    ft = {r["key"]: r for r in d["findings_by_tier"]}
    ht = {r["key"]: r for r in d["handling_by_tier"]}
    base_eng = 100.0 * ht["no_soc2"]["ipw_engagement_rate"]

    pts = [
        ("Trust-center SOC 2 Type II", ft["soc2_type2_scope_covered"]["hc_diff_vs_none_pp"], 100 * ht["soc2_type2_scope_covered"]["ipw_engagement_rate"] - base_eng, NAVY, (-2, 8)),
        ("Generic SOC 2 / trust only", ft["soc2_generic_or_trust_only"]["hc_diff_vs_none_pp"], 100 * ht["soc2_generic_or_trust_only"]["ipw_engagement_rate"] - base_eng, SLATE, (6, -3)),
        ("Marketing Type II only", ft["soc2_type2_unscoped_or_marketing"]["hc_diff_vs_none_pp"], 100 * ht["soc2_type2_unscoped_or_marketing"]["ipw_engagement_rate"] - base_eng, SLATE, (-14, -12)),
        ("Valid security.txt", fb["has_security_txt"]["diff_pp"], hb["has_security_txt"]["eng_diff_pp"], RUST, (6, -4)),
        ("Named trust vendor", fb["has_named_trust_vendor"]["diff_pp"], hb["has_named_trust_vendor"]["eng_diff_pp"], NAVY, (-44, 8)),
        ("VDP / bounty cue", fb["has_vdp_or_bounty"]["diff_pp"], hb["has_vdp_or_bounty"]["eng_diff_pp"], RUST, (6, 4)),
        ("Dedicated status page", fb["has_status_page"]["diff_pp"], hb["has_status_page"]["eng_diff_pp"], SLATE, (6, 3)),
        ("ISO 27001 mention", fb["iso27001"]["diff_pp"], hb["iso27001"]["eng_diff_pp"], NAVY, (6, 3)),
    ]

    fig, ax = plt.subplots(figsize=(7.2, 2.55), layout="constrained")
    ax.axvline(0, color="#8fa1a8", lw=0.9, ls="--")
    ax.axhline(0, color="#8fa1a8", lw=0.9, ls="--")
    ax.axvspan(-22, 0, ymin=0.18, ymax=1.0, color="#eef5f7", alpha=0.55, zorder=0)

    for lbl, xval, yval, col, offset in pts:
        ax.scatter([xval], [yval], s=40, color=col, edgecolor="white", lw=0.8, zorder=4)
        ax.annotate(lbl, (xval, yval), xytext=offset, textcoords="offset points", fontsize=7.5, color=col, weight="bold" if col != SLATE else "normal")

    ax.text(-21.2, 25.2, "BOTH: Fewer findings & higher engagement", fontsize=7.6, color=NAVY, weight="bold", va="top")
    ax.text(0.4, 25.2, "Engagement only", fontsize=7.3, color=SLATE, ha="left", va="top")
    ax.text(-21.2, -5.0, "Fewer findings only", fontsize=7.3, color=SLATE, va="bottom")
    ax.text(5.4, -5.0, "Neither", fontsize=7.3, color=SLATE, ha="right", va="bottom")

    ax.set(
        xlabel="Observed High/Critical findings vs comparator (pp; negative = fewer findings)",
        ylabel="Engagement lift (IPW pp)",
        xlim=(-22, 6),
        ylim=(-6, 27),
    )
    ax.grid(alpha=0.14)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=7.6)
    save(fig, "trust-posture-matrix")


def generate_all() -> None:
    soc2_findings_by_tier()
    soc2_adjustment_ladder()
    handling_engagement_and_speed()
    trust_posture_matrix()


if __name__ == "__main__":
    generate_all()
