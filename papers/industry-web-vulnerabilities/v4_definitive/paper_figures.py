"""Figures for the industry and evidence-audit paper; all inputs are public aggregates."""
import matplotlib.pyplot as plt
import numpy as np

from manuscript import ROOT, read

NAVY = "#185369"
RUST = "#a04a32"


def save(fig, stem):
    for ext in ("png", "pdf"):
        fig.savefig(ROOT / "figures" / f"{stem}.{ext}", dpi=240)
    plt.close(fig)


def industry_comparison():
    rates = read("data/study_results_final.json")["q1_yield"]
    lead = sorted(rates["lead_vertical"]["rows"], key=lambda r: r["label"])
    enterprise = {r["key"]: r for r in rates["fortune_vertical"]["rows"]}
    fig, ax = plt.subplots(figsize=(7.35, 4.1), layout="constrained")
    for rows, delta, color, marker, label in [
        (lead, -.13, NAVY, "o", "Lead · 2 hours"),
        ([enterprise[r["key"]] for r in lead], .13, RUST, "D", "Enterprise · 3.5 hours")
    ]:
        y = np.arange(len(rows)) + delta
        point = np.array([100*r["hc_rate"] for r in rows])
        intervals = np.array([r["hc_ci"] for r in rows]).T*100
        ax.errorbar(point, y, xerr=[point-intervals[0], intervals[1]-point], fmt=marker,
                    ms=4, lw=1.1, capsize=2, color=color, label=label)
    ax.set(yticks=range(len(lead)),
           yticklabels=[f'{r["label"]}   {r["n"]:,} / {enterprise[r["key"]]["n"]:,}' for r in lead],
           xlabel="Completed assessments reporting High or Critical (%)", xlim=(0,100))
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=.16)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=8)
    ax.legend(loc="lower center", bbox_to_anchor=(.5,1.01), ncol=2, frameon=False, fontsize=9)
    save(fig, "industry-by-cohort")


def reviewer_comparison():
    s = read("v4_definitive/reviewer_sensitivity.json")
    fig, ax = plt.subplots(figsize=(7.2, 2.05), layout="constrained")
    for i, key in enumerate(("original_rate","reviewer_a","reviewer_b","adjudicated")):
        if key == "original_rate":
            value = s[key]*100
            ax.axvline(value, color="#a8b3b8", lw=1, ls=":")
            ax.plot(value, i, "D", color=NAVY, ms=5)
        else:
            value = 100*s[key]["estimate"]
            lo, hi = np.array(s[key]["ci95_linearized"])*100
            ax.errorbar(value, i, xerr=[[value-lo],[hi-value]], fmt="o", lw=1.6, capsize=3, color=RUST)
        ax.annotate(f"{value:.1f}%", (value, i), xytext=(0,7), textcoords="offset points",
                    ha="center", fontsize=8)
    ax.set(yticks=range(4), yticklabels=["Original report","Reviewer A","Reviewer B","Adjudicated"],
           xlabel="Lead assessments rated High or Critical (%)", xlim=(27,49), ylim=(3.45,-.65))
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", alpha=.16)
    save(fig, "reviewer-comparison")


def semantic_map():
    hm = read("v2_extensions/embedding_landscape_results.json")["umap_heatmap"]
    mask = np.array(hm["valid_mask"], dtype=bool)
    x, y = np.array(hm["x_edges"]), np.array(hm["y_edges"])
    xc, yc = (x[:-1]+x[1:])/2, (y[:-1]+y[1:])/2
    density = np.where(mask, np.array(hm["density_grid"], dtype=float), np.nan)
    values = np.where(mask, np.array(hm["high_crit_grid"], dtype=float)*100, np.nan)
    fig, axes = plt.subplots(1, 2, figsize=(7.35, 3.0), layout="constrained")
    surf = axes[0].pcolormesh(x,y,values,cmap="viridis", vmin=5, vmax=75, rasterized=True)
    fig.colorbar(surf,ax=axes[0],pad=.025,shrink=.85,label="Reported yield (%)")
    axes[1].contourf(xc,yc,density,levels=np.linspace(0,np.nanmax(density),10),cmap="Blues",alpha=.85)
    # Three broad-sector medians orient the reader on the shared projection.
    for key,label,offset in [("healthcare","Healthcare",(1,13)),("finance","Finance",(6,-12)),
                             ("industrial_energy","Industrial / energy",(2,17))]:
        v = hm["coarse_vertical_umap_centroids"][key]
        pt = v["median_x"],v["median_y"]
        axes[1].scatter(*pt,s=19,facecolor="white",edgecolor=NAVY,zorder=3)
        axes[1].annotate(label,pt,xytext=offset,textcoords="offset points",fontsize=7.5,
                         bbox=dict(facecolor="white",edgecolor="none",pad=.8,alpha=.9),
                         arrowprops=dict(arrowstyle="-",lw=.6,color=NAVY))
    for ax,title in zip(axes,["Reported High/Critical yield","Density of business descriptions"]):
        ax.set(title=title, aspect="equal", xticks=[], yticks=[],xlim=(x[0],x[-1]),ylim=(y[0],y[-1]))
        ax.title.set_fontsize(10)
        ax.spines[:].set_visible(False)
    save(fig, "business-description-map")
