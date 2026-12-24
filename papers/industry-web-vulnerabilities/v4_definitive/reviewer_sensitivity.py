"""Compare independent archive reviews on the same packets and severity-tier weights."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from math import isclose, sqrt
from pathlib import Path
from statistics import variance


def load_verdicts(files, packet_ids):
    result = {}
    for path in files:
        with path.open() as stream:
            for line in stream:
                row = json.loads(line)
                pid = row["pid"]
                value = row["company_supported_high_crit"]
                if pid in result or type(value) is not bool:
                    raise ValueError("Duplicate packet or invalid verdict")
                result[pid] = int(value)
    if result.keys() != packet_ids:
        raise ValueError("Reviewer packets differ from the sampling frame")
    return result


def calculate(private):
    audit = private / "phase3_adjudication"
    with (private / "master_analytic_5696_enriched.csv").open() as stream:
        tiers = {r["run_id"]: (int(float(r["any_claim"])), int(float(r["high_crit"])))
                 for r in csv.DictReader(stream)
                 if r["cohort"] == "peak4500" and r["has_report"] == "True"}
    records = json.loads((audit / "sampling_frame_private.json").read_text())["records"]
    ids = {r["pid"] for r in records}
    if len(ids) != len(records) or len({r["run_id"] for r in records}) != len(records):
        raise ValueError("Packets must have unique identifiers and assessments")
    population = Counter(tiers.values())
    strata = defaultdict(list)
    tier_weights = Counter()
    for r in records:
        strata[r["vert_bucket"], r["packet_type"]].append(r)
        tier_weights[tiers[r["run_id"]]] += r["weight"]
    if not isclose(sum(tier_weights.values()), len(tiers)):
        raise ValueError("Weights do not recover the lead population")

    def estimate(verdicts):
        sums = Counter()
        for r in records:
            sums[tiers[r["run_id"]]] += r["weight"] * verdicts[r["pid"]]
        means = {t: sums[t] / tier_weights[t] for t in population}
        value = sum(population[t]*means[t] for t in population) / len(tiers)
        var = 0.0
        for group in strata.values():
            w = group[0]["weight"]
            if any(r["weight"] != w for r in group):
                raise ValueError("Unequal weights within sampling stratum")
            lin = []
            for r in group:
                t = tiers[r["run_id"]]
                lin.append(population[t] / len(tiers) / tier_weights[t]
                           * (verdicts[r["pid"]]-means[t]))
            var += len(group)*w*w*(1-1/w)*variance(lin)
        half = 1.96*sqrt(var)
        return {"estimate": round(value, 6),
                "ci95_linearized": [round(value-half, 6), round(value+half, 6)]}

    a = load_verdicts((audit/"outputs_ember").glob("adj_shard_*.jsonl"), ids)
    b = load_verdicts((audit/"outputs_neon").glob("adj_shard_*.jsonl"), ids)
    c = load_verdicts([audit/"outputs_adjudicated"/"consensus_240.jsonl"], ids)
    return {"lead_completions": len(tiers), "audit_packets": len(ids),
            "original_rate": population[1,1] / len(tiers),
            "reviewer_a": estimate(a), "reviewer_b": estimate(b),
            "adjudicated": estimate(c),
            "paired_a_minus_b": estimate({pid:a[pid]-b[pid] for pid in ids}),
            "n_reviewers_disagree": sum(a[pid] != b[pid] for pid in ids)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    print(json.dumps(calculate(parser.parse_args().private), indent=2))
