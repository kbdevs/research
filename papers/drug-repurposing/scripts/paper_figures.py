"""Publication figures for the drug repurposing paper; all inputs are checked-in aggregates."""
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
    return json.loads((ROOT / "data/drug_repurposing_results.json").read_text(encoding="utf-8"))


def save(fig, stem: str) -> None:
    (ROOT / "figures").mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(ROOT / "figures" / f"{stem}.{ext}", dpi=240, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def preapproval_signal_overview() -> None:
    """Figure 1: Strictly pre-approval incidental-benefit rates across 15 FDA supplemental approvals."""
    d = read_results()
    pairs = d["benchmark_pairs"]
    per = sorted([p for p in pairs if p["category"] == "perceptible"], key=lambda x: x["benefit_channel"]["rate1"], reverse=True)
    sil = sorted([p for p in pairs if p["category"] == "silent"], key=lambda x: x["benefit_channel"]["rate1"], reverse=True)
    ordered = per + sil

    fig, ax = plt.subplots(figsize=(7.2, 3.3), layout="constrained")
    y = np.arange(len(ordered))
    labels = []
    for i, p in enumerate(ordered):
        b = p["benefit_channel"]
        color = NAVY if p["category"] == "perceptible" else RUST
        r1 = 100.0 * b["rate1"]
        lo1, hi1 = 100.0 * b["ci1"][0], 100.0 * b["ci1"][1]
        r0 = 100.0 * b["rate0"]

        ax.plot(r0, i + 0.14, "D", ms=3.8, color="#8fa1a8", zorder=2, label="Matched comparator" if i == 0 else None)
        ax.errorbar(
            r1,
            i - 0.12,
            xerr=[[max(0.0, r1 - lo1)], [max(0.0, hi1 - r1)]],
            fmt="o",
            ms=4.5,
            lw=1.25,
            capsize=2.2,
            color=color,
            zorder=3,
            label=("Perceptible (drug)" if i == 0 else ("Clinically silent (drug)" if i == len(per) else None)),
        )
        lead = p["lead_time"]["lead_months_before_fda"]
        tag = f"{r1:.1f}%  (−{lead:.0f}m)" if lead is not None else f"{r1:.1f}%"
        ax.annotate(tag, (max(hi1, r0) + 1.1, i - 0.04), va="center", ha="left", fontsize=7.4, color=color, weight="bold" if lead else "normal")
        labels.append(f"{p['label']}   n={p['n_pre_orig']:,}")

    ax.axhline(len(per) - 0.5, color="#b8c4c9", lw=0.9, ls="--")
    ax.text(64.0, len(per) - 0.65, "Patient-perceptible endpoints", ha="right", va="bottom", fontsize=7.4, color=NAVY, style="italic")
    ax.text(64.0, len(per) - 0.35, "Clinically silent organ endpoints", ha="right", va="top", fontsize=7.4, color=RUST, style="italic")

    ax.set(
        yticks=y,
        yticklabels=labels,
        xlabel="Strictly pre-approval on-label reviews reporting target benefit (%)",
        xlim=(-1.0, 66.0),
        ylim=(len(ordered) - 0.3, -0.7),
    )
    ax.grid(axis="x", alpha=0.16)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=7.6)
    handles, lbls = ax.get_legend_handles_labels()
    fig.legend(handles, lbls, loc="upper center", bbox_to_anchor=(0.56, 1.06), ncol=3, frameon=False, fontsize=7.8)
    save(fig, "preapproval-signal-overview")


def quarterly_lead_time() -> None:
    """Figure 2: Prospective quarterly benefit curves before Phase 3 readout and FDA approval."""
    d = read_results()
    by_id = {p["id"]: p for p in d["benchmark_pairs"]}
    focal = [
        ("semaglutide_weight", "Semaglutide (Ozempic → Wegovy)"),
        ("liraglutide_weight", "Liraglutide (Victoza → Saxenda)"),
        ("topiramate_weight", "Topiramate (Migraine → Qsymia)"),
        ("bupropion_weight", "Bupropion (Depression → Contrave)"),
    ]

    def date_to_year(ds: str) -> float:
        parts = ds.split("-")
        return int(parts[0]) + (int(parts[1]) - 1) / 12.0 + (int(parts[2]) - 1) / 365.25

    fig, axes = plt.subplots(2, 2, figsize=(7.2, 2.58), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.08, w_pad=0.08)
    for ax, (pid, title) in zip(axes.flat, focal):
        p = by_id[pid]
        traj = p["lead_time"]["trajectory"]
        xs = [date_to_year(t["date_end"]) for t in traj]
        y_drug = [100.0 * t["rate"] for t in traj]
        y_comp = [100.0 * t["comp_rate"] for t in traj]

        ax.plot(xs, y_drug, color=NAVY, lw=1.75, label="Repurposed drug (on-label)")
        ax.plot(xs, y_comp, color="#8fa1a8", lw=1.15, ls="--", label="Matched class baseline")
        ax.fill_between(xs, y_comp, y_drug, where=np.array(y_drug) >= np.array(y_comp), color=NAVY, alpha=0.10)

        p3_x = date_to_year(p["phase3_date"])
        fda_x = date_to_year(p["fda_date"])
        det_d = p["lead_time"]["first_detect_date"]
        det_x = date_to_year(det_d) if det_d else None

        ax.axvline(p3_x, color=RUST, lw=1.0, ls=":", alpha=0.9)
        ax.axvline(fda_x, color="#222f36", lw=1.1, ls="-", alpha=0.85)
        if det_x is not None:
            det_y = next((100.0 * t["rate"] for t in traj if t["date_end"] == det_d), y_drug[0])
            ax.scatter([det_x], [det_y], color=RUST, s=24, zorder=5)
            lead_m = p["lead_time"]["lead_months_before_fda"]
            ax.annotate(
                f"Alert −{lead_m:.0f}m",
                (det_x, det_y),
                xytext=(5, -11 if det_y > 20 else 6),
                textcoords="offset points",
                fontsize=7.2,
                color=RUST,
                weight="bold",
            )

        ymax = max(max(y_drug, default=10), max(y_comp, default=5)) * 1.22
        ax.text(p3_x, ymax * 0.96, "Ph3", color=RUST, fontsize=6.9, ha="right", va="top")
        ax.text(fda_x, ymax * 0.96, "FDA", color="#222f36", fontsize=6.9, ha="right", va="top")
        ax.set_title(title, fontsize=8.4, loc="left", color="#153f51", weight="bold", pad=3)
        ax.set_ylim(0, ymax)
        ax.grid(axis="y", alpha=0.15)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=7.3)

    fig.supylabel("Cumulative weight-loss benefit (%)", fontsize=8.1)
    handles, lbls = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, lbls, loc="upper center", bbox_to_anchor=(0.52, 1.09), ncol=2, frameon=False, fontsize=8.0)
    save(fig, "quarterly-lead-time")


def polarity_confounding_audit() -> None:
    """Figure 3: Polarity trap — naive weight keyword rate vs positive benefit vs adverse weight gain."""
    d = read_results()
    rows = d["polarity_audit"]
    labels = [f"{r['label']}  (n={r['n']:,})" for r in rows]
    naive = np.array([100.0 * r["naive_rate"] for r in rows])
    ben = np.array([100.0 * r["benefit_rate"] for r in rows])
    adv = np.array([100.0 * r["adverse_rate"] for r in rows])
    y = np.arange(len(rows))

    fig, ax = plt.subplots(figsize=(7.2, 2.85), layout="constrained")
    h = 0.26
    ax.barh(y - h, naive, height=h, color="#b7c6cc", label="Naive keyword ('weight' / 'lbs')")
    ax.barh(y, ben, height=h, color=NAVY, label="Polarity benefit (weight loss)")
    ax.barh(y + h, adv, height=h, color=RUST, label="Polarity adverse (weight gain)")

    for i in range(len(rows)):
        ax.text(naive[i] + 0.8, i - h, f"{naive[i]:.1f}%", va="center", fontsize=6.8, color="#4e616b")
        ax.text(ben[i] + 0.8, i, f"{ben[i]:.1f}%", va="center", fontsize=6.8, color=NAVY, weight="bold")
        ax.text(adv[i] + 0.8, i + h, f"{adv[i]:.1f}%", va="center", fontsize=6.8, color=RUST)

    ax.axhline(3.5, color="#8fa1a8", lw=0.9, ls="--")
    ax.text(74.5, 3.25, "Weight-loss approvals ↑", ha="right", va="bottom", fontsize=7.3, color=NAVY, style="italic")
    ax.text(74.5, 3.75, "Weight-gain controls ↓", ha="right", va="top", fontsize=7.3, color=RUST, style="italic")

    ax.set(
        yticks=y,
        yticklabels=labels,
        xlabel="Share of on-label reviews mentioning weight (%)",
        xlim=(0, 76),
        ylim=(len(rows) - 0.35, -0.65),
    )
    ax.grid(axis="x", alpha=0.16)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=7.6)
    handles, lbls = ax.get_legend_handles_labels()
    fig.legend(handles, lbls, loc="upper center", bbox_to_anchor=(0.56, 1.07), ncol=3, frameon=False, fontsize=7.5)
    save(fig, "polarity-confounding-audit")


def review_semantic_map() -> None:
    """Figure 4: 2D review embedding map — weight-loss benefit rate and observation density with focal centroids."""
    d = read_results()
    sm = d["semantic_map"]
    x = np.array(sm["x_edges"], dtype=float)
    y = np.array(sm["y_edges"], dtype=float)
    xc, yc = (x[:-1] + x[1:]) / 2.0, (y[:-1] + y[1:]) / 2.0
    dens = np.array(sm["density_grid"], dtype=float)
    wt = np.array([[np.nan if v is None else 100.0 * float(v) for v in row] for row in sm["weight_benefit_rate_grid"]], dtype=float)
    centroids = sm["centroids"]

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.55), layout="constrained")
    surf = axes[0].pcolormesh(x, y, wt, cmap="viridis", vmin=0, vmax=35, rasterized=True)
    fig.colorbar(surf, ax=axes[0], pad=0.025, shrink=0.85, label="Weight-loss benefit rate (%)")
    axes[1].contourf(xc, yc, np.log1p(dens), levels=10, cmap="Blues", alpha=0.88)

    markers = [
        ("Type 2 Diabetes (non-GLP1)", "T2D (non-GLP1)", (-74, 16), NAVY),
        ("Semaglutide (pre-2021 T2D)", "Ozempic (pre-2021)", (10, 6), RUST),
        ("Weight Loss (all other drugs)", "Weight loss", (-66, -12), NAVY),
        ("Propranolol (Anxiety)", "Propranolol (anxiety)", (-44, 16), "#2f5f4f"),
        ("Minoxidil (Alopecia)", "Minoxidil", (10, -10), "#5a4673"),
    ]
    for key, short, offset, col in markers:
        if key not in centroids:
            continue
        pt = (centroids[key]["median_x"], centroids[key]["median_y"])
        axes[1].scatter(*pt, s=22, facecolor="white", edgecolor=col, lw=1.2, zorder=4)
        axes[1].annotate(
            short,
            pt,
            xytext=offset,
            textcoords="offset points",
            fontsize=7.2,
            color=col,
            weight="bold" if "Ozempic" in short else "normal",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.8, alpha=0.92),
            arrowprops=dict(arrowstyle="-", lw=0.65, color=col),
        )

    for ax, title in zip(axes, ["Incidental weight-loss benefit rate", "Review density & drug centroids"]):
        ax.set(title=title, aspect="equal", xticks=[], yticks=[], xlim=(x[0], x[-1]), ylim=(y[0], y[-1]))
        ax.title.set_fontsize(9.3)
        ax.spines[:].set_visible(False)
    save(fig, "review-semantic-map")


def generate_all() -> None:
    preapproval_signal_overview()
    quarterly_lead_time()
    polarity_confounding_audit()
    review_semantic_map()


if __name__ == "__main__":
    generate_all()
