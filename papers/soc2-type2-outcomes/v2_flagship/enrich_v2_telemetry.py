#!/usr/bin/env python3
"""
V2 Flagship Passive Enrichment & October 2026 Temporal OOD Crawler for Paper #1:
"Does a scope-covered SOC 2 Type II attestation predict fewer observed findings,
faster handling of reported findings, both, or neither?"

Upgrades passive, outcome-blind telemetry in ignored `data/raw/soc2_study/` to match
full flagship depth:
  1. Adds a strictly disjoint October 2026 automated-run temporal OOD holdout cohort
     (N = 800 unique apex domains not present in the Nov 2026 or Handling samples),
     crawled with the exact same outcome-blind HTTP/DNS Trust Center & SOC 2 Type II
     pipeline (`<= 4` polite GETs/domain).
  2. Enriches ALL 4,435 domains (3,635 original + 800 Oct 2026 OOD) with:
     - 24-subdomain DNS surface-sprawl probe (prod app/api/auth/login/portal/sso/admin,
       docs/developers/partners/status/trust/security, non-prod staging/dev/sandbox/beta,
       ancillary cdn/mail/vpn/dashboard/support/shop/careers).
     - DNS TXT enterprise & security SaaS vendor verification footprint
       (Google, Microsoft, Atlassian, Stripe, Okta, Duo, DocuSign, Workday, Salesforce,
       HubSpot, Zendesk, Vanta, Drata, HackerOne, Bugcrowd, Apple, SPF) + MX mail provider
       (Google Workspace vs Microsoft 365 vs Proofpoint/Mimecast enterprise gateway).

PRIVACY: Reads/writes strictly inside ignored `data/raw/soc2_study/` with chmod 0600.
Zero outcomes are passed to crawler workers. Zero domains or IDs are written to Git.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import os
import pathlib
import random
import re
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple

import dns.asyncresolver
import httpx

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "papers/soc2-type2-outcomes/scripts"))
from build_cohort_and_crawl import (  # noqa: E402
    RAW_DIR,
    REPORTS_JSON,
    USER_AGENT,
    apex_domain,
    audit_one_domain,
    classify_target_surface,
    norm_host,
)

BASE_TELEMETRY = RAW_DIR / "soc2_scope_telemetry_private.json"
V2_TELEMETRY = RAW_DIR / "soc2_v2_enrichment_private.json"
V2_CHECKPOINT = RAW_DIR / "soc2_v2_enrichment_checkpoint.jsonl"

CORE_SUBDOMAINS: List[Tuple[str, str]] = [
    # (prefix, category)
    ("api", "app"),
    ("app", "app"),
    ("auth", "app"),
    ("login", "app"),
    ("portal", "app"),
    ("sso", "app"),
    ("admin", "app"),
    ("dashboard", "app"),
    ("docs", "dev"),
    ("developers", "dev"),
    ("partners", "dev"),
    ("status", "trust"),
    ("trust", "trust"),
    ("security", "trust"),
    ("staging", "nonprod"),
    ("dev", "nonprod"),
    ("sandbox", "nonprod"),
    ("beta", "nonprod"),
    ("cdn", "infra"),
    ("mail", "infra"),
    ("vpn", "infra"),
    ("support", "biz"),
    ("shop", "biz"),
    ("careers", "biz"),
]

TXT_SIGNALS: List[Tuple[str, re.Pattern]] = [
    ("spf", re.compile(r"v=spf1", re.I)),
    ("google_verify", re.compile(r"google-site-verification=", re.I)),
    ("ms_verify", re.compile(r"ms=ms\d+", re.I)),
    ("atlassian", re.compile(r"atlassian-domain-verification=", re.I)),
    ("stripe", re.compile(r"stripe-verification=", re.I)),
    ("okta", re.compile(r"okta", re.I)),
    ("duo", re.compile(r"duo", re.I)),
    ("docusign", re.compile(r"docusign=", re.I)),
    ("workday", re.compile(r"workday", re.I)),
    ("salesforce", re.compile(r"salesforce|pardot", re.I)),
    ("hubspot", re.compile(r"hubspot", re.I)),
    ("zendesk", re.compile(r"zendesk", re.I)),
    ("apple_verify", re.compile(r"apple-domain-verification=", re.I)),
    ("sec_vdp_txt", re.compile(r"hackerone|bugcrowd|intigriti|vanta|drata|safebase|knowbe4", re.I)),
]


async def resolve_any_a(resolver: dns.asyncresolver.Resolver, name: str) -> bool:
    try:
        ans = await resolver.resolve(name, "A", lifetime=2.2)
        return len(ans) > 0
    except Exception:
        return False


async def resolve_rr(resolver: dns.asyncresolver.Resolver, name: str, rdtype: str) -> List[str]:
    try:
        ans = await resolver.resolve(name, rdtype, lifetime=2.5)
        return [str(r).strip().strip('"').rstrip(".") for r in ans]
    except Exception:
        return []


def classify_mx_provider(mx_records: List[str]) -> str:
    blob = " ".join(mx_records).lower()
    if not blob:
        return "none"
    if any(k in blob for k in ("pphosted.com", "proofpoint", "mimecast", "barracuda", "messagelabs", "iphmx.com", "cisco", "sophos", "ironport")):
        return "enterprise_seg"
    if any(k in blob for k in ("google.com", "googlemail.com", "aspmx.l.google")):
        return "google_workspace"
    if any(k in blob for k in ("protection.outlook.com", "mail.eo.outlook.com", "microsoft.com")):
        return "microsoft_365"
    if any(k in blob for k in ("zoho", "fastmail", "protonmail", "icloud", "yahoodns", "amazonses")):
        return "other_cloud"
    return "custom_or_other"


async def enrich_dns_one(
    apex: str,
    resolver: dns.asyncresolver.Resolver,
    sem: asyncio.Semaphore,
) -> Dict[str, Any]:
    async with sem:
        # Check wildcard DNS via random impossible subdomain first!
        wild_label = f"zz-peak-nowild-{hashlib.md5(apex.encode()).hexdigest()[:10]}.{apex}"
        is_wildcard = await resolve_any_a(resolver, wild_label)

        # Query TXT, MX, and 24 subdomains concurrently
        txt_task = resolve_rr(resolver, apex, "TXT")
        mx_task = resolve_rr(resolver, apex, "MX")
        sub_tasks = [resolve_any_a(resolver, f"{sub}.{apex}") for sub, _ in CORE_SUBDOMAINS]

        results = await asyncio.gather(txt_task, mx_task, *sub_tasks)
        txt_records = results[0]
        mx_records = results[1]
        sub_hits_raw = results[2:]

        # If wildcard DNS is active, raw A hits are uninformative — zero out subdomain sprawl counts
        resolved_subs: List[str] = []
        cat_counts = {"app": 0, "dev": 0, "trust": 0, "nonprod": 0, "infra": 0, "biz": 0}
        if not is_wildcard:
            for (sub, cat), hit in zip(CORE_SUBDOMAINS, sub_hits_raw):
                if hit:
                    resolved_subs.append(sub)
                    cat_counts[cat] += 1

        txt_blob = " ".join(txt_records)
        txt_flags = {name: bool(pat.search(txt_blob)) for name, pat in TXT_SIGNALS}
        saas_verify_count = sum(
            1
            for k in ("google_verify", "ms_verify", "atlassian", "stripe", "okta", "duo", "docusign", "workday", "salesforce", "hubspot", "zendesk", "apple_verify")
            if txt_flags[k]
        )

        return {
            "apex": apex,
            "dns_wildcard": is_wildcard,
            "subdomain_count_24": len(resolved_subs),
            "sub_app_count": cat_counts["app"],
            "sub_dev_count": cat_counts["dev"],
            "sub_trust_count": cat_counts["trust"],
            "sub_nonprod_count": cat_counts["nonprod"],
            "sub_infra_count": cat_counts["infra"],
            "sub_biz_count": cat_counts["biz"],
            "has_api_sub": "api" in resolved_subs,
            "has_app_sub": ("app" in resolved_subs) or ("portal" in resolved_subs) or ("dashboard" in resolved_subs),
            "has_sso_or_auth_sub": ("sso" in resolved_subs) or ("auth" in resolved_subs) or ("login" in resolved_subs),
            "has_nonprod_sub_24": cat_counts["nonprod"] > 0,
            "has_security_or_trust_sub": ("security" in resolved_subs) or ("trust" in resolved_subs),
            "txt_record_count": len(txt_records),
            "txt_saas_verify_count": saas_verify_count,
            "txt_has_spf": txt_flags["spf"],
            "txt_has_okta_or_duo": txt_flags["okta"] or txt_flags["duo"],
            "txt_has_sec_vdp_txt": txt_flags["sec_vdp_txt"],
            "txt_has_atlassian": txt_flags["atlassian"],
            "txt_has_stripe": txt_flags["stripe"],
            "mx_provider": classify_mx_provider(mx_records),
            "has_enterprise_seg_mx": classify_mx_provider(mx_records) == "enterprise_seg",
        }


def build_oct_ood_targets(existing_apexes: Set[str], oct_n: int = 800, seed: int = 202610) -> List[Dict[str, Any]]:
    rng = random.Random(seed)
    reports = json.loads(REPORTS_JSON.read_text(encoding="utf-8"))
    oct_runs = [
        r
        for r in reports
        if r.get("origin") == "run"
        and r.get("kind") == "assessment"
        and str(r.get("created_at", "")).startswith("2026-10")
    ]
    oct_runs.sort(key=lambda r: (str(r.get("created_at", "")), str(r.get("report_id", ""))))
    oct_by_apex: Dict[str, str] = {}
    for r in oct_runs:
        host = norm_host(r.get("target_website") or r.get("site"))
        ap = apex_domain(host)
        if not ap or "." not in ap or ap in existing_apexes:
            continue
        if ap not in oct_by_apex:
            oct_by_apex[ap] = host
    keys = sorted(oct_by_apex.keys())
    rng.shuffle(keys)
    chosen = keys[: min(oct_n, len(keys))]
    out = []
    for ap in chosen:
        thost = oct_by_apex[ap]
        out.append(
            {
                "domain_key": hashlib.sha256(ap.encode("utf-8")).hexdigest()[:16],
                "apex": ap,
                "target_host": thost,
                "target_surface": classify_target_surface(thost, ap),
                "in_findings_sample": False,
                "in_handling_sample": False,
                "in_oct_ood_sample": True,
            }
        )
    return out


async def main() -> None:
    t0 = time.time()
    base_data = json.loads(BASE_TELEMETRY.read_text(encoding="utf-8"))
    if isinstance(base_data, list):
        base_map = {r["apex"]: r for r in base_data}
    else:
        base_map = dict(base_data)

    # Load any existing checkpoint
    done_v2: Dict[str, Dict[str, Any]] = {}
    if V2_CHECKPOINT.exists():
        for line in V2_CHECKPOINT.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            done_v2[row["apex"]] = row

    oct_targets = build_oct_ood_targets(set(base_map.keys()), oct_n=800, seed=202610)
    print(f"Base audited domains: {len(base_map)} | New disjoint Oct 2026 OOD targets: {len(oct_targets)} | Checkpointed: {len(done_v2)}")

    resolver = dns.asyncresolver.Resolver(configure=True)
    resolver.nameservers = ["1.1.1.1", "8.8.8.8", "9.9.9.9"]
    resolver.timeout = 2.0
    resolver.lifetime = 2.8

    # Phase A: Outcome-blind HTTP/DNS Trust Center crawl for new Oct 2026 OOD targets
    oct_need_http = [t for t in oct_targets if t["apex"] not in done_v2]
    oct_base_records: Dict[str, Dict[str, Any]] = {}
    if oct_need_http:
        print(f"Phase A: Running outcome-blind Trust Center HTTP crawl on {len(oct_need_http)} Oct 2026 OOD domains...")
        limits = httpx.Limits(max_connections=120, max_keepalive_connections=40)
        timeout = httpx.Timeout(connect=4.5, read=6.5, write=4.5, pool=4.5)
        sem_http = asyncio.Semaphore(65)
        async with httpx.AsyncClient(
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,text/plain,*/*;q=0.8"},
            limits=limits,
            timeout=timeout,
            verify=False,
        ) as client:
            tasks = [audit_one_domain(item, client, resolver, sem_http) for item in oct_need_http]
            completed = 0
            for coro in asyncio.as_completed(tasks):
                rec = await coro
                rec["in_oct_ood_sample"] = True
                oct_base_records[rec["apex"]] = rec
                completed += 1
                if completed % 200 == 0 or completed == len(oct_need_http):
                    print(f"  Phase A progress: {completed}/{len(oct_need_http)} ({time.time()-t0:.1f}s)")

    # Merge base + oct records
    all_base: Dict[str, Dict[str, Any]] = {}
    for ap, rec in base_map.items():
        r = dict(rec)
        r.setdefault("in_oct_ood_sample", False)
        all_base[ap] = r
    for ap, rec in oct_base_records.items():
        all_base[ap] = rec

    # Phase B: 24-subdomain + DNS TXT + MX enrichment on all domains not yet enriched
    need_dns = [ap for ap in sorted(all_base.keys()) if ap not in done_v2 or "subdomain_count_24" not in done_v2[ap]]
    print(f"Phase B: Running 24-subdomain + DNS TXT/MX enrichment on {len(need_dns)} domains...")
    sem_dns = asyncio.Semaphore(140)
    with V2_CHECKPOINT.open("a", encoding="utf-8") as ck:
        os.chmod(V2_CHECKPOINT, 0o600)
        tasks = [enrich_dns_one(ap, resolver, sem_dns) for ap in need_dns]
        done_cnt = 0
        for coro in asyncio.as_completed(tasks):
            dns_rec = await coro
            ap = dns_rec["apex"]
            merged = dict(all_base[ap])
            merged.update(dns_rec)
            done_v2[ap] = merged
            ck.write(json.dumps(merged) + "\n")
            done_cnt += 1
            if done_cnt % 500 == 0 or done_cnt == len(need_dns):
                ck.flush()
                print(f"  Phase B progress: {done_cnt}/{len(need_dns)} ({time.time()-t0:.1f}s)")

    V2_TELEMETRY.write_text(json.dumps(done_v2), encoding="utf-8")
    os.chmod(V2_TELEMETRY, 0o600)
    # Aggregate-only summary (no domains!)
    tiers: Dict[str, int] = {}
    oct_tiers: Dict[str, int] = {}
    wild = sum(1 for r in done_v2.values() if r.get("dns_wildcard"))
    for r in done_v2.values():
        t = r.get("soc2_tier", "unknown")
        tiers[t] = tiers.get(t, 0) + 1
        if r.get("in_oct_ood_sample"):
            oct_tiers[t] = oct_tiers.get(t, 0) + 1
    print(f"DONE in {time.time()-t0:.1f}s | Total domains={len(done_v2)} | wildcard={wild}")
    print("All tiers:", tiers)
    print("Oct OOD tiers:", oct_tiers)


if __name__ == "__main__":
    asyncio.run(main())
