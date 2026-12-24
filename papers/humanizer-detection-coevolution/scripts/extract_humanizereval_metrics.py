#!/usr/bin/env python3
"""Reproducibly extract & cryptographically verify December 19, 2026 HumanizerEval
external benchmark metrics into `papers/humanizer-detection-coevolution/data/humanizereval_2026_12_19.json`.

Verifies SHA-256 checksums of every public CSV/JSON artifact against StealthGPT Labs'
`release-manifest.json` (`2026-12-19-ecogpt-comparison`) prior to computing paired
McNemar, exact sign, Fisher exact, Pareto-frontier, per-genre, and bimodality statistics.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import statistics
import urllib.request
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
OUT_JSON = REPO / "papers/humanizer-detection-coevolution/data/humanizereval_2026_12_19.json"
BASE_URL = "https://www.humanizereval.com/data/2026-12-19"

REQUIRED_FILES = [
    "release-manifest.json",
    "scores.csv",
    "source-commitments.csv",
    "final-leaderboard-exact.json",
    "judge-consistency.csv",
]

DETECTORS = [
    ("pangram", "Pangram 4.1", 30),
    ("gptzero", "GPTZero 5.0b", 25),
    ("originality", "Originality.ai 5.0", 20),
    ("copyleaks", "Copyleaks v11.0", 15),
    ("winston", "Winston AI 5.3", 5),
    ("zerogpt", "ZeroGPT", 4),
    ("wasitaigenerated", "WasItAIGenerated", 1),
]

QUALITY_METRICS = [
    ("readability", "Readability", 25),
    ("meaning", "Meaning", 20),
    ("structure", "Structure", 15),
    ("factual_consistency", "Factual consistency", 10),
    ("completeness", "Completeness", 10),
    ("grammar_syntax", "Grammar & syntax", 10),
    ("hallucination_free", "Hallucination-free", 5),
    ("stance_preservation", "Stance preservation", 5),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def exact_binomial_two_sided(b: int, c: int) -> float:
    """Two-sided exact McNemar / sign test p-value."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * p)


def fisher_exact_two_sided(a: int, b: int, c: int, d: int) -> float:
    r1, r2 = a + b, c + d
    c1 = a + c
    n = r1 + r2

    def prob(x: int) -> float:
        return math.comb(r1, x) * math.comb(r2, c1 - x) / math.comb(n, c1)

    p0 = prob(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    return min(1.0, sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= p0 + 1e-12))


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - half) * 100.0, 2), round(min(1.0, center + half) * 100.0, 2)]


def fetch_missing(data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    for fn in REQUIRED_FILES:
        dst = data_dir / fn
        if not dst.exists():
            req = urllib.request.Request(f"{BASE_URL}/{fn}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                dst.write_bytes(resp.read())


def extract(data_dir: Path, fetch: bool = False) -> dict[str, Any]:
    if fetch:
        fetch_missing(data_dir)

    manifest = json.loads((data_dir / "release-manifest.json").read_text(encoding="utf-8"))
    verified_hashes: dict[str, dict[str, Any]] = {}
    for fn in REQUIRED_FILES:
        if fn == "release-manifest.json":
            verified_hashes[fn] = {"sha256": sha256_file(data_dir / fn), "bytes": (data_dir / fn).stat().st_size}
            continue
        actual = sha256_file(data_dir / fn)
        expected = manifest["files"][fn]["sha256"]
        assert actual == expected, f"SHA-256 mismatch for {fn}: {actual} != {expected}"
        verified_hashes[fn] = {"sha256": actual, "bytes": (data_dir / fn).stat().st_size, "verified": True}

    exact_lb = {row["humanizer_id"]: row for row in json.loads((data_dir / "final-leaderboard-exact.json").read_text(encoding="utf-8"))}
    sources = {r["sample_id"]: r for r in csv.DictReader((data_dir / "source-commitments.csv").open(encoding="utf-8"))}
    rows = list(csv.DictReader((data_dir / "scores.csv").open(encoding="utf-8")))
    assert len(rows) == 1200, f"Expected 1,200 rows, got {len(rows)}"

    by_h: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for r in rows:
        by_h[r["humanizer_id"]].append(r)
    assert len(by_h) == 24, f"Expected 24 humanizers, got {len(by_h)}"

    leaderboard: list[dict[str, Any]] = []
    for hid, hrows in by_h.items():
        n = len(hrows)
        assert n == 50
        ex = exact_lb[hid]
        w_bypass = statistics.mean(float(r["weighted_strict_bypass_pct"]) for r in hrows)
        qual = statistics.mean(float(r["quality_score"]) for r in hrows)
        base = statistics.mean(float(r["base_overall_score"]) for r in hrows)
        final_score = ex["final_overall_score"]["numerator"] / ex["final_overall_score"]["denominator"]
        pref_bonus = ex["preference_bonus_applied"]["numerator"] / ex["preference_bonus_applied"]["denominator"]
        det_stats = {}
        for dk, _, _ in DETECTORS:
            k = sum(1 for r in hrows if r[f"{dk}_strict_human"] == "True")
            det_stats[dk] = {"pass": k, "n": n, "pct": round(k / n * 100.0, 2), "wilson_95": wilson_ci(k, n)}
        pg_gz = sum(1 for r in hrows if r["pangram_strict_human"] == "True" and r["gptzero_strict_human"] == "True")
        all7 = sum(1 for r in hrows if all(r[f"{dk}_strict_human"] == "True" for dk, _, _ in DETECTORS))
        q_stats = {qk: round(statistics.mean(float(r[qk]) for r in hrows), 2) for qk, _, _ in QUALITY_METRICS}
        ratios = [float(r["output_words"]) / float(r["source_words"]) for r in hrows]
        winston_para = sum(1 for r in hrows if r["winston_paraphrase_detected"] == "True")
        leaderboard.append({
            "humanizer_id": hid,
            "humanizer": hrows[0]["humanizer"],
            "final_rank": int(ex["final_rank"]),
            "base_overall_rank": int(ex["base_overall_rank"]),
            "quality_rank": int(ex["quality_rank"]),
            "weighted_strict_bypass_pct": round(w_bypass, 2),
            "quality_score": round(qual, 2),
            "base_overall_score": round(base, 2),
            "preference_status": ex["preference_status"],
            "preference_bonus_applied": round(pref_bonus, 2),
            "final_overall_score": round(final_score, 2),
            "pg_gz_joint_pass": pg_gz,
            "pg_gz_joint_pct": round(pg_gz / n * 100.0, 2),
            "all7_pass": all7,
            "all7_pct": round(all7 / n * 100.0, 2),
            "len_ratio_median": round(statistics.median(ratios), 3),
            "len_ratio_mean": round(statistics.mean(ratios), 3),
            "winston_paraphrase_flags": winston_para,
            "detectors": det_stats,
            "quality_metrics": q_stats,
            "is_open_weights": hid == "ecogpt",
        })

    leaderboard.sort(key=lambda x: x["final_rank"])

    # Compute Pareto frontier on (weighted_strict_bypass_pct, quality_score) and dominance counts
    for a in leaderboard:
        dominated = any(
            (b["weighted_strict_bypass_pct"] >= a["weighted_strict_bypass_pct"]
             and b["quality_score"] >= a["quality_score"]
             and (b["weighted_strict_bypass_pct"] > a["weighted_strict_bypass_pct"]
                  or b["quality_score"] > a["quality_score"]))
            for b in leaderboard if b["humanizer_id"] != a["humanizer_id"]
        )
        a["pareto_optimal"] = not dominated
        a["strictly_dominates_count"] = sum(
            1 for b in leaderboard
            if b["humanizer_id"] != a["humanizer_id"]
            and a["weighted_strict_bypass_pct"] > b["weighted_strict_bypass_pct"]
            and a["quality_score"] > b["quality_score"]
        )

    # Quality rank among tools with >20% weighted bypass
    bypass_gt20 = sorted([x for x in leaderboard if x["weighted_strict_bypass_pct"] > 20.0], key=lambda x: x["quality_score"], reverse=True)
    for idx, x in enumerate(bypass_gt20, 1):
        x["quality_rank_among_bypass_gt20"] = idx

    # Paired comparisons: EcoGPT vs key competitors
    eco_map = {r["sample_id"]: r for r in by_h["ecogpt"]}
    paired_vs: dict[str, Any] = {}
    for comp in ["emulate", "stealth", "writehuman", "rephrasy", "phrasly"]:
        oth_map = {r["sample_id"]: r for r in by_h[comp]}
        det_cmp = {}
        for dk, _, _ in DETECTORS:
            ea = sum(1 for s in eco_map if eco_map[s][f"{dk}_strict_human"] == "True")
            oa = sum(1 for s in oth_map if oth_map[s][f"{dk}_strict_human"] == "True")
            b = sum(1 for s in eco_map if eco_map[s][f"{dk}_strict_human"] == "True" and oth_map[s][f"{dk}_strict_human"] != "True")
            c = sum(1 for s in eco_map if eco_map[s][f"{dk}_strict_human"] != "True" and oth_map[s][f"{dk}_strict_human"] == "True")
            det_cmp[dk] = {"eco_pass": ea, "other_pass": oa, "delta_pp": round((ea - oa) / 50.0 * 100.0, 1), "b": b, "c": c, "mcnemar_p": exact_binomial_two_sided(b, c)}

        # PG41 + GZ5 joint & All-7
        for jkey, fn in [
            ("pg_gz_joint", lambda r: r["pangram_strict_human"] == "True" and r["gptzero_strict_human"] == "True"),
            ("all7", lambda r: all(r[f"{dk}_strict_human"] == "True" for dk, _, _ in DETECTORS)),
        ]:
            ea = sum(1 for s in eco_map if fn(eco_map[s]))
            oa = sum(1 for s in oth_map if fn(oth_map[s]))
            b = sum(1 for s in eco_map if fn(eco_map[s]) and not fn(oth_map[s]))
            c = sum(1 for s in eco_map if not fn(eco_map[s]) and fn(oth_map[s]))
            det_cmp[jkey] = {"eco_pass": ea, "other_pass": oa, "delta_pp": round((ea - oa) / 50.0 * 100.0, 1), "b": b, "c": c, "mcnemar_p": exact_binomial_two_sided(b, c)}

        q_diffs = [float(eco_map[s]["quality_score"]) - float(oth_map[s]["quality_score"]) for s in eco_map]
        b_diffs = [float(eco_map[s]["base_overall_score"]) - float(oth_map[s]["base_overall_score"]) for s in eco_map]
        q_w, q_t, q_l = sum(x > 0 for x in q_diffs), sum(x == 0 for x in q_diffs), sum(x < 0 for x in q_diffs)
        b_w, b_t, b_l = sum(x > 0 for x in b_diffs), sum(x == 0 for x in b_diffs), sum(x < 0 for x in b_diffs)

        # Binary quality checks: factual_consistency, grammar_syntax
        q_bin = {}
        for qk in ["factual_consistency", "grammar_syntax", "hallucination_free"]:
            ea = sum(1 for s in eco_map if float(eco_map[s][qk]) >= 99.9)
            oa = sum(1 for s in oth_map if float(oth_map[s][qk]) >= 99.9)
            b = sum(1 for s in eco_map if float(eco_map[s][qk]) >= 99.9 and float(oth_map[s][qk]) < 99.9)
            c = sum(1 for s in eco_map if float(eco_map[s][qk]) < 99.9 and float(oth_map[s][qk]) >= 99.9)
            q_bin[qk] = {"eco_pass": ea, "other_pass": oa, "delta_pp": round((ea - oa) / 50.0 * 100.0, 1), "b": b, "c": c, "mcnemar_p": exact_binomial_two_sided(b, c)}

        paired_vs[comp] = {
            "other_name": by_h[comp][0]["humanizer"],
            "detectors": det_cmp,
            "quality_binary": q_bin,
            "quality_score_diff": {
                "mean": round(statistics.mean(q_diffs), 2),
                "median": round(statistics.median(q_diffs), 2),
                "wins": q_w, "ties": q_t, "losses": q_l,
                "sign_test_p": exact_binomial_two_sided(q_w, q_l),
            },
            "base_overall_diff": {
                "mean": round(statistics.mean(b_diffs), 2),
                "median": round(statistics.median(b_diffs), 2),
                "wins": b_w, "ties": b_t, "losses": b_l,
                "sign_test_p": exact_binomial_two_sided(b_w, b_l),
            },
        }

    # Per-genre & per-source-model breakdowns for EcoGPT
    genre_order = []
    for sid in sorted(sources):
        g = sources[sid]["genre"]
        if g not in genre_order:
            genre_order.append(g)

    ecogpt_by_genre = []
    for g in genre_order:
        grows = [r for r in by_h["ecogpt"] if sources[r["sample_id"]]["genre"] == g]
        cat = sources[grows[0]["sample_id"]]["category"]
        ecogpt_by_genre.append({
            "genre": g,
            "category": cat,
            "n": len(grows),
            "weighted_bypass_pct": round(statistics.mean(float(r["weighted_strict_bypass_pct"]) for r in grows), 2),
            "quality_score": round(statistics.mean(float(r["quality_score"]) for r in grows), 2),
            "pangram_pass": sum(1 for r in grows if r["pangram_strict_human"] == "True"),
            "gptzero_pass": sum(1 for r in grows if r["gptzero_strict_human"] == "True"),
            "originality_pass": sum(1 for r in grows if r["originality_strict_human"] == "True"),
            "copyleaks_pass": sum(1 for r in grows if r["copyleaks_strict_human"] == "True"),
            "winston_pass": sum(1 for r in grows if r["winston_strict_human"] == "True"),
            "zerogpt_pass": sum(1 for r in grows if r["zerogpt_strict_human"] == "True"),
            "wasitai_pass": sum(1 for r in grows if r["wasitaigenerated_strict_human"] == "True"),
            "pg_gz_joint_pass": sum(1 for r in grows if r["pangram_strict_human"] == "True" and r["gptzero_strict_human"] == "True"),
            "all7_pass": sum(1 for r in grows if all(r[f"{dk}_strict_human"] == "True" for dk, _, _ in DETECTORS)),
        })

    # Academic+Science (n=20) vs Business+Personal (n=20) Fisher exact tests
    acad_sci = [r for r in by_h["ecogpt"] if sources[r["sample_id"]]["category"] in ("Academic and analytical", "Science and technology")]
    edit_prac = [r for r in by_h["ecogpt"] if sources[r["sample_id"]]["category"] == "Editorial and practical"]
    bus_pers = [r for r in by_h["ecogpt"] if sources[r["sample_id"]]["category"] in ("Business and professional", "Personal and application")]
    genre_group_tests = {}
    for label, cond in [
        ("pangram", lambda r: r["pangram_strict_human"] == "True"),
        ("gptzero", lambda r: r["gptzero_strict_human"] == "True"),
        ("pg_gz_joint", lambda r: r["pangram_strict_human"] == "True" and r["gptzero_strict_human"] == "True"),
        ("originality", lambda r: r["originality_strict_human"] == "True"),
        ("all7", lambda r: all(r[f"{dk}_strict_human"] == "True" for dk, _, _ in DETECTORS)),
    ]:
        a = sum(1 for r in acad_sci if cond(r))
        c = sum(1 for r in bus_pers if cond(r))
        genre_group_tests[label] = {
            "acad_sci_pass": a, "acad_sci_n": len(acad_sci), "acad_sci_pct": round(a / len(acad_sci) * 100.0, 1),
            "edit_prac_pass": sum(1 for r in edit_prac if cond(r)), "edit_prac_n": len(edit_prac),
            "bus_pers_pass": c, "bus_pers_n": len(bus_pers), "bus_pers_pct": round(c / len(bus_pers) * 100.0, 1),
            "fisher_p_two_sided": fisher_exact_two_sided(a, len(acad_sci) - a, c, len(bus_pers) - c),
        }

    # Per-source-model breakdown for EcoGPT
    model_order = []
    for sid in sorted(sources):
        m = sources[sid]["source_model"]
        if m not in model_order:
            model_order.append(m)
    ecogpt_by_source_model = []
    for m in model_order:
        mrows = [r for r in by_h["ecogpt"] if sources[r["sample_id"]]["source_model"] == m]
        ecogpt_by_source_model.append({
            "source_model": m,
            "n": len(mrows),
            "weighted_bypass_pct": round(statistics.mean(float(r["weighted_strict_bypass_pct"]) for r in mrows), 2),
            "quality_score": round(statistics.mean(float(r["quality_score"]) for r in mrows), 2),
            "pangram_pass": sum(1 for r in mrows if r["pangram_strict_human"] == "True"),
            "gptzero_pass": sum(1 for r in mrows if r["gptzero_strict_human"] == "True"),
            "originality_pass": sum(1 for r in mrows if r["originality_strict_human"] == "True"),
            "all7_pass": sum(1 for r in mrows if all(r[f"{dk}_strict_human"] == "True" for dk, _, _ in DETECTORS)),
        })

    # Bimodality across all 1,200 rewrites
    bimodality = {}
    for dk, dlabel, _ in DETECTORS:
        sc = [float(r[f"{dk}_human_score"]) for r in rows if r[f"{dk}_human_score"] != ""]
        mx = max(sc)
        norm = [x / 100.0 if mx > 1.5 else x for x in sc]
        ext = sum(1 for x in norm if x < 0.05 or x > 0.95)
        bimodality[dk] = {"label": dlabel, "n": len(norm), "extreme_count": ext, "extreme_pct": round(ext / len(norm) * 100.0, 2)}

    # Sample 041 sensitivity check (EcoGPT stopped 806-word export)
    eco_no41 = [r for r in by_h["ecogpt"] if r["sample_id"] != "sample_041"]
    sw = [int(r["source_words"]) for r in by_h["ecogpt"]]

    return {
        "source_benchmark": {
            "name": "HumanizerEval (December 2026 EcoGPT Addition)",
            "operator": "StealthGPT Labs",
            "report_id": manifest["report_id"],
            "run_date": manifest["run_date"],
            "url": "https://www.humanizereval.com/",
            "ecogpt_review_url": "https://www.humanizereval.com/humanizers/ecogpt/",
            "repo_url": "https://github.com/StealthGPT-Labs/humanizer-benchmark",
            "coverage": manifest["coverage"],
            "detector_weights_percent": manifest["detector_weights_percent"],
            "quality_weights_percent": manifest["quality_weights_percent"],
            "source_word_stats": {
                "n": len(sw),
                "min": min(sw),
                "median": statistics.median(sw),
                "mean": round(statistics.mean(sw), 1),
                "max": max(sw),
            },
            "verified_files": verified_hashes,
        },
        "leaderboard": leaderboard,
        "pareto_frontier_ids": [x["humanizer_id"] for x in leaderboard if x["pareto_optimal"]],
        "paired_vs_ecogpt": paired_vs,
        "ecogpt_by_genre": ecogpt_by_genre,
        "ecogpt_genre_group_tests": genre_group_tests,
        "ecogpt_by_source_model": ecogpt_by_source_model,
        "detector_bimodality_n1200": bimodality,
        "sample_041_sensitivity": {
            "all_50": {
                "base_overall": round(statistics.mean(float(r["base_overall_score"]) for r in by_h["ecogpt"]), 2),
                "weighted_bypass_pct": round(statistics.mean(float(r["weighted_strict_bypass_pct"]) for r in by_h["ecogpt"]), 2),
                "quality_score": round(statistics.mean(float(r["quality_score"]) for r in by_h["ecogpt"]), 2),
            },
            "excluding_sample_041_n49": {
                "base_overall": round(statistics.mean(float(r["base_overall_score"]) for r in eco_no41), 2),
                "weighted_bypass_pct": round(statistics.mean(float(r["weighted_strict_bypass_pct"]) for r in eco_no41), 2),
                "quality_score": round(statistics.mean(float(r["quality_score"]) for r in eco_no41), 2),
            },
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", type=Path, required=True, help="Directory with HumanizerEval 2026-12-19 CSV/JSON files")
    ap.add_argument("--fetch", action="store_true", help="Download missing files from humanizereval.com")
    ap.add_argument("--out", type=Path, default=OUT_JSON)
    args = ap.parse_args()

    out = extract(args.input_dir, fetch=args.fetch)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    eco = next(x for x in out["leaderboard"] if x["humanizer_id"] == "ecogpt")
    print(f"Wrote {args.out} (SHA-256 verified 4/4 files)")
    print(f"  EcoGPT rank={eco['final_rank']}/24, base={eco['base_overall_score']}, bypass={eco['weighted_strict_bypass_pct']}%, qual={eco['quality_score']} (#{eco['quality_rank']}/24, #{eco['quality_rank_among_bypass_gt20']} among >20% bypassers)")
    print(f"  Pareto frontier: {out['pareto_frontier_ids']} (EcoGPT strictly dominates {eco['strictly_dominates_count']}/23 competitors)")
    em = out["paired_vs_ecogpt"]["emulate"]
    print(f"  vs Emulate: quality {em['quality_score_diff']['mean']:+.2f} (W/L={em['quality_score_diff']['wins']}/{em['quality_score_diff']['losses']}, p={em['quality_score_diff']['sign_test_p']:.3g}), GZ5 p={em['detectors']['gptzero']['mcnemar_p']:.4g}, PG+GZ p={em['detectors']['pg_gz_joint']['mcnemar_p']:.4g}, Factual p={em['quality_binary']['factual_consistency']['mcnemar_p']:.4g}, Grammar p={em['quality_binary']['grammar_syntax']['mcnemar_p']:.4g}")


if __name__ == "__main__":
    main()
