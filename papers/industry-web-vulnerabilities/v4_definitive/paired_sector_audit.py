"""Estimate paired report and archive outcomes on the same surface/access mix.

Input is the restricted November cohort. Output contains only aggregate results.
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path
from statistics import variance

SECTORS = ("real_estate_hospitality", "finance")


def compare(private, minimum_per_sector=5):
    with (private / "master_analytic_5696_enriched.csv").open() as stream:
        frame = {r["run_id"]: r for r in csv.DictReader(stream)
                 if r["cohort"] == "peak4500" and r["has_report"] == "True"
                 and r["vertical_domain"] in SECTORS}
    records = json.loads((private / "phase3_adjudication/sampling_frame_private.json").read_text())["records"]
    with (private / "phase3_adjudication/outputs_adjudicated/consensus_240.jsonl").open() as stream:
        audit = {r["pid"]: r for r in map(json.loads, stream)}
    population = Counter()
    reviewed = Counter()
    sample = []
    for r in frame.values():
        population[r["vertical_domain"], (r["assessed_surface"], r["achieved_access"])] += 1
    for item in records:
        design = item["vert_bucket"], item["packet_type"]
        if item["run_id"] not in frame:
            sample.append((None, None, design, item["weight"], 0, 0))
            continue
        r = frame[item["run_id"]]
        sector = r["vertical_domain"]
        cell = r["assessed_surface"], r["achieved_access"]
        reviewed[sector, cell] += 1
        sample.append((sector, cell, design, item["weight"],
                       float(r["high_crit"]), int(audit[item["pid"]]["company_supported_high_crit"])))
    cells = {c for _, c in population if all(reviewed[s, c] >= minimum_per_sector for s in SECTORS)}
    if not cells:
        return {"common_cells": []}
    total = sum(n for (_, c), n in population.items() if c in cells)
    mix = {c: sum(population[s, c] for s in SECTORS) / total for c in cells}
    orig = defaultdict(float)
    overlap_reported = Counter()
    for r in frame.values():
        c = r["assessed_surface"], r["achieved_access"]
        if c in cells:
            s = r["vertical_domain"]
            overlap_reported[s] += int(float(r["high_crit"]))
            orig[s] += mix[c] * float(r["high_crit"]) / population[s, c]

    def survey(which):
        # Ratio estimator per sector/cell, then direct standardization. Use the
        # original outcome-stratified design, including zero influence outside overlap.
        numer, denom = Counter(), Counter()
        for s, c, _, w, y, z in sample:
            if c in cells:
                numer[s, c] += w * (z if which == "supported" else y if which == "report" else z-y)
                denom[s, c] += w
        means = {key: numer[key] / d for key, d in denom.items()}
        rates = {s: sum(mix[c]*means[s, c] for c in cells) for s in SECTORS}
        linearized = defaultdict(list)
        for s, c, h, w, y, z in sample:
            value = z if which == "supported" else y if which == "report" else z-y
            influence = mix[c] * (value-means[s,c]) / denom[s,c] if c in cells else 0.0
            sign = -1 if s == SECTORS[1] else 1
            linearized[h,w].append(sign * influence)
        var = sum((len(v)*w)**2 * (1-1/w) * variance(v)/len(v)
                  for (_,w),v in linearized.items())
        gap = rates[SECTORS[0]] - rates[SECTORS[1]]
        return {"rates": rates, "gap_pp": 100*gap,
                "conditional_ci95_pp": [100*(gap-1.96*sqrt(var)), 100*(gap+1.96*sqrt(var))]}
    label_agreement = Counter()
    for record in records:
        row = frame.get(record["run_id"])
        if row is None or (row["assessed_surface"], row["achieved_access"]) not in cells:
            continue
        review = audit[record["pid"]]
        surface = row["assessed_surface"] == review["transcript_surface"]
        access = row["achieved_access"] == review["transcript_access"]
        label_agreement.update(packets=1, same_surface=int(surface), same_access=int(access),
                               same_joint_cell=int(surface and access))
    return {"common_cells": sorted(cells), "trace_label_agreement": dict(label_agreement),
            "frame_n": dict(Counter(r["vertical_domain"] for r in frame.values())),
            "overlap_frame_n": {s: sum(population[s,c] for c in cells) for s in SECTORS},
            "overlap_audit_n": {s: sum(reviewed[s,c] for c in cells) for s in SECTORS},
            "overlap_frame_reported_hc": dict(overlap_reported),
            "frame_standardized_report_rates": dict(orig),
            "report": survey("report"), "supported": survey("supported"), "paired_change": survey("change")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    parser.add_argument("--sensitivity", action="store_true",
                        help="Summarize overlap at three to seven audited packets per sector per cell")
    args = parser.parse_args()
    if args.sensitivity:
        result = []
        for minimum in range(3, 8):
            d = compare(args.private, minimum)
            row = {"minimum": minimum, "cells": len(d["common_cells"])}
            if d["common_cells"]:
                row.update(packets=sum(d["overlap_audit_n"].values()),
                           completions=sum(d["overlap_frame_n"].values()),
                           gap_pp=round(d["supported"]["gap_pp"], 2),
                           ci95_pp=[round(x, 2) for x in d["supported"]["conditional_ci95_pp"]])
            result.append(row)
    else:
        result = compare(args.private)
    print(json.dumps(result, indent=2))
