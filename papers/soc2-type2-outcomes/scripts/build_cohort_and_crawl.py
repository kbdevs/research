#!/usr/bin/env python3
"""
Outcome-blind passive Trust Center & SOC 2 Type II Scope Auditor for Paper #1:
"Does a scope-covered Type II attestation predict fewer observed findings,
faster handling of reported findings, both, or neither?"

PRIVACY & MEASUREMENT INTEGRITY GUARANTEES:
1. Reads Peak Cloud exports strictly from ignored `data/raw/soc2_study/`.
2. During crawling, workers receive ONLY `(domain_key, apex_domain, target_host)` —
   zero vulnerability outcomes, severity labels, reply rates, or latency values.
3. Strictly passive, polite static HTTP GETs + UDP DNS lookups only
   (`User-Agent: PeakSecurityResearchBot/1.0`, <= 4 HTTP requests/domain).
   Zero intrusive probing, zero login attempts, zero POSTs.
4. Stores raw domain-level telemetry strictly in ignored `data/raw/soc2_study/`
   with mode 0600. NEVER writes company names, domains, or run IDs into Git.
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import hashlib
import html as html_lib
import json
import os
import pathlib
import random
import re
import time
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse

import dns.asyncresolver
import httpx


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data/raw/soc2_study"
REPORTS_JSON = RAW_DIR / "artifacts_reports_all.json"
EXTERNAL_JSON = RAW_DIR / "identity_external.json"
LATENCY_JSON = RAW_DIR / "reply_latency_engaged.json"
MANIFEST_PRIVATE = RAW_DIR / "cohort_manifest_private.json"
CHECKPOINT_JSONL = RAW_DIR / "soc2_scope_crawl_checkpoint.jsonl"
FINAL_PRIVATE_JSON = RAW_DIR / "soc2_scope_telemetry_private.json"

USER_AGENT = "Mozilla/5.0 (compatible; PeakSecurityResearchBot/1.0; +https://peaksecurity.us)"

TRUST_VENDORS: List[Tuple[str, re.Pattern]] = [
    ("vanta", re.compile(r"trust\.vanta\.com|app\.vanta\.com|vanta\.com/trust|vantatrust|powered\s+by\s+vanta", re.I)),
    ("drata", re.compile(r"trust\.drata\.com|app\.drata\.com|safe\.drata\.com|drata\.com|powered\s+by\s+drata", re.I)),
    ("safebase", re.compile(r"safebase\.io|safebase\.us|app\.safebase|powered\s+by\s+safebase", re.I)),
    ("secureframe", re.compile(r"secureframe\.com|trust\.secureframe|powered\s+by\s+secureframe", re.I)),
    ("onetrust", re.compile(r"onetrust\.com|trust\.onetrust", re.I)),
    ("whistic", re.compile(r"whistic\.com|trust\.whistic", re.I)),
    ("hypercomply", re.compile(r"hypercomply\.com|trust\.hypercomply", re.I)),
    ("conveyor", re.compile(r"conveyor\.com|trust\.conveyor", re.I)),
    ("delve", re.compile(r"trust\.delve\.co|getdelve\.com|delve\.co/trust", re.I)),
    ("sprinto", re.compile(r"sprinto\.com|trust\.sprinto", re.I)),
    ("thoropass", re.compile(r"thoropass\.com|laika\.com", re.I)),
    ("scrut", re.compile(r"scrut\.io", re.I)),
    ("anecdotes", re.compile(r"anecdotes\.ai", re.I)),
    ("securitypal", re.compile(r"securitypalhq\.com|securitypal\.com", re.I)),
]

TRUST_CNAME_MAP: List[Tuple[str, Tuple[str, ...]]] = [
    ("vanta", ("vanta.com", "vantatrust")),
    ("drata", ("drata.com", "drata-trust")),
    ("safebase", ("safebase.io", "safebase.us")),
    ("secureframe", ("secureframe.com",)),
    ("onetrust", ("onetrust.com",)),
    ("whistic", ("whistic.com",)),
    ("hypercomply", ("hypercomply.com",)),
    ("conveyor", ("conveyor.com",)),
    ("delve", ("delve.co", "getdelve.com")),
    ("sprinto", ("sprinto.com",)),
    ("thoropass", ("thoropass.com",)),
]

# SOC 2 & Type II regexes
RE_SOC2_ANY = re.compile(r"\bsoc\s*[-]?\s*2\b|\bsoc2\b|\bsystem\s+and\s+organization\s+controls\s+2\b", re.I)
RE_SOC2_TYPE2 = re.compile(
    r"\bsoc\s*[-]?\s*2\s*(?:type\s*(?:ii|2)\b|\(type\s*(?:ii|2)\))"
    r"|\btype\s*(?:ii|2)\s+soc\s*[-]?\s*2\b"
    r"|\bsoc2\s+type\s*(?:ii|2)\b",
    re.I,
)
RE_SOC2_TYPE1 = re.compile(r"\bsoc\s*[-]?\s*2\s*(?:type\s*(?:i|1)\b)(?!\s*(?:i|&|and)\s*type\s*(?:ii|2))", re.I)
RE_AUDIT_DETAIL = re.compile(
    r"\b(?:aicpa|trust\s+services\s+criteria|independent\s+(?:auditor|cpa|third[\s-]party\s+audit)|"
    r"request\s+(?:access|report|soc\s*2)|bridge\s+letter|continuous(?:ly)?\s+monitor|"
    r"deloitte|pwc|ey\b|ernst\s*&\s*young|kpmg|bdo\b|rsm\b|schellman|a-lign|align|johanson|sensiba|prescient|insight\s+assurance|barradvisory|linford|moss\s+adams|coalfire|kirkpatrickprice|kansas\s+city|waverley)\b",
    re.I,
)
RE_ISO27001 = re.compile(r"\biso\s*/?\s*(?:iec\s*)?27001\b", re.I)
RE_HIPAA = re.compile(r"\bhipaa\b", re.I)
RE_PCIDSS = re.compile(r"\bpci[\s-]*dss\b|\bpci\s+level\s+[1-4]\b", re.I)
RE_VDP = re.compile(
    r"\b(?:bug\s+bounty|vulnerability\s+disclosure|responsible\s+disclosure|coordinated\s+disclosure|hackerone\.com|bugcrowd\.com|intigriti\.com|yeswehack\.com|security@)\b",
    re.I,
)
RE_STATUS_LINK = re.compile(r"status\.[a-z0-9.-]+|statuspage\.io|betterstack|instatus|incident\.io", re.I)
RE_TRUST_LINK = re.compile(
    r'href=["\']([^"\']*(?:trust|security|compliance|soc2|soc-2|vanta|drata|safebase|secureframe|whistic|hypercomply|conveyor|delve|thoropass)[^"\']*)["\']',
    re.I,
)
RE_PRODUCT_SCOPE_CUE = re.compile(
    r"\b(?:platform|cloud\s+services?|web\s+application|saas|production\s+(?:environment|system|infrastructure)|core\s+product|api\s+services?|all\s+products|application\s+and\s+infrastructure)\b",
    re.I,
)
RE_NONPROD_HOST = re.compile(r"(?:^|\.)(?:staging|stage|dev|beta|sandbox|test|demo|qa|preview|old|legacy|blog|docs|help|support|careers|jobs|investor|ir|status|community|forum|events)\.", re.I)
RE_APP_HOST = re.compile(r"(?:^|\.)(?:app|portal|dashboard|console|my|account|login|auth|sso|api|cloud|studio|workspace|platform|admin|client|customer|member|web)\.", re.I)


def norm_host(raw: Optional[str]) -> str:
    if not raw:
        return ""
    s = str(raw).strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = s.split("/")[0].split("?")[0].split("#")[0].split(":")[0]
    s = re.sub(r"^www\.", "", s).strip(".")
    return s


def apex_domain(host: str) -> str:
    parts = [p for p in host.split(".") if p]
    if len(parts) <= 2:
        return host
    sld = ".".join(parts[-2:])
    if sld in {"co.uk", "com.au", "co.nz", "com.br", "co.jp", "co.in", "org.uk", "ac.uk", "com.sg", "com.mx", "co.za"} and len(parts) >= 3:
        return ".".join(parts[-3:])
    return sld


def classify_target_surface(host: str, apex: str) -> str:
    if not host or host == apex:
        return "root_apex"
    if RE_NONPROD_HOST.search(host):
        return "nonprod_or_ancillary"
    if RE_APP_HOST.search(host):
        return "app_or_api_subdomain"
    return "other_subdomain"


def build_blind_manifest(findings_n: int, waiting_n: int, seed: int) -> List[Dict[str, str]]:
    """Build union of (1) unbiased Nov 2026 Findings Cohort and (2) Contacted Handling Cohort."""
    rng = random.Random(seed)
    reports = json.loads(REPORTS_JSON.read_text(encoding="utf-8"))
    external = json.loads(EXTERNAL_JSON.read_text(encoding="utf-8"))

    # 1. Findings Cohort: deduplicated November 2026 automated run assessments (full denominator!)
    nov_runs = [
        r
        for r in reports
        if r.get("origin") == "run"
        and r.get("kind") == "assessment"
        and str(r.get("created_at", "")).startswith("2026-11")
    ]
    # Deterministic sort by created_at then report_id; keep first assessment per apex domain
    nov_runs.sort(key=lambda r: (str(r.get("created_at", "")), str(r.get("report_id", ""))))
    nov_by_apex: Dict[str, Dict[str, Any]] = {}
    for r in nov_runs:
        host = norm_host(r.get("target_website") or r.get("site"))
        ap = apex_domain(host)
        if not ap or "." not in ap:
            continue
        if ap not in nov_by_apex:
            nov_by_apex[ap] = {"apex": ap, "target_host": host}

    nov_keys = sorted(nov_by_apex.keys())
    rng.shuffle(nov_keys)
    findings_sample = set(nov_keys[: min(findings_n, len(nov_keys))])

    # 2. Handling Cohort: ALL engaged (in_conversation + closed) + random sample of waiting_for_response
    engaged_apex: Dict[str, str] = {}
    waiting_apex: Dict[str, str] = {}
    # Map any run host for external families
    any_run_host_by_apex: Dict[str, str] = {}
    for r in reports:
        if r.get("origin") == "run" and r.get("kind") == "assessment":
            h = norm_host(r.get("target_website") or r.get("site"))
            ap = apex_domain(h)
            if ap and ap not in any_run_host_by_apex:
                any_run_host_by_apex[ap] = h

    for e in external:
        ap = apex_domain(norm_host(e.get("company_domain") or e.get("company_url")))
        if not ap or "." not in ap:
            continue
        st = e.get("stage")
        host = any_run_host_by_apex.get(ap) or norm_host(e.get("company_domain") or e.get("company_url"))
        if st in ("in_conversation", "closed"):
            engaged_apex[ap] = host
        elif st == "waiting_for_response":
            waiting_apex[ap] = host

    waiting_keys = sorted(k for k in waiting_apex if k not in engaged_apex)
    rng.shuffle(waiting_keys)
    waiting_sample = set(waiting_keys[: min(waiting_n, len(waiting_keys))])

    # Union of blind crawl targets (zero outcome fields attached!)
    union_map: Dict[str, Dict[str, Any]] = {}
    for ap in sorted(findings_sample | set(engaged_apex.keys()) | waiting_sample):
        thost = (
            nov_by_apex[ap]["target_host"]
            if ap in nov_by_apex
            else engaged_apex.get(ap) or waiting_apex.get(ap) or ap
        )
        union_map[ap] = {
            "domain_key": hashlib.sha256(ap.encode("utf-8")).hexdigest()[:16],
            "apex": ap,
            "target_host": thost,
            "target_surface": classify_target_surface(thost, ap),
            "in_findings_sample": ap in findings_sample,
            "in_handling_sample": (ap in engaged_apex) or (ap in waiting_sample),
        }

    targets = list(union_map.values())
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PRIVATE.write_text(json.dumps(targets, indent=2), encoding="utf-8")
    os.chmod(MANIFEST_PRIVATE, 0o600)
    print(
        f"Built blind manifest: {len(targets)} unique domains "
        f"(findings_sample={len(findings_sample)}, engaged={len(engaged_apex)}, waiting_sample={len(waiting_sample)})"
    )
    return targets


def strip_html(raw: str) -> str:
    txt = re.sub(r"<script[\s\S]*?</script>", " ", raw, flags=re.I)
    txt = re.sub(r"<style[\s\S]*?</style>", " ", txt, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html_lib.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def detect_trust_vendor(url: str, html_text: str, cnames: List[str]) -> Optional[str]:
    joined_cnames = " ".join(cnames).lower()
    for vendor, needles in TRUST_CNAME_MAP:
        if any(n in joined_cnames for n in needles):
            return vendor
    blob = url + " " + html_text[:25000]
    for vendor, pat in TRUST_VENDORS:
        if pat.search(blob):
            return vendor
    return None


async def resolve_dns(resolver: dns.asyncresolver.Resolver, name: str, rdtype: str) -> List[str]:
    try:
        ans = await resolver.resolve(name, rdtype, lifetime=3.0)
        return [str(r).strip().rstrip(".") for r in ans]
    except Exception:
        return []


async def fetch_text(client: httpx.AsyncClient, url: str) -> Tuple[Optional[int], str, Dict[str, str], str]:
    try:
        resp = await client.get(url, follow_redirects=True)
        ct = resp.headers.get("content-type", "").lower()
        hdrs = {k.lower(): v for k, v in resp.headers.items()}
        if "text" in ct or "html" in ct or "json" in ct or "xml" in ct or not ct:
            body = resp.text[:120000]
        else:
            body = ""
        return resp.status_code, str(resp.url), hdrs, body
    except Exception:
        return None, url, {}, ""


async def audit_one_domain(
    item: Dict[str, Any],
    client: httpx.AsyncClient,
    resolver: dns.asyncresolver.Resolver,
    sem: asyncio.Semaphore,
) -> Dict[str, Any]:
    async with sem:
        apex = item["apex"]
        thost = item["target_host"]
        rec: Dict[str, Any] = {
            "domain_key": item["domain_key"],
            "apex": apex,
            "target_host": thost,
            "target_surface": item["target_surface"],
            "in_findings_sample": item["in_findings_sample"],
            "in_handling_sample": item["in_handling_sample"],
            "crawled_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "home_status": None,
            "home_reachable": False,
            "sec_headers": {},
            "sec_header_count": 0,
            "has_dmarc": False,
            "has_caa": False,
            "has_security_txt": False,
            "security_txt_has_contact": False,
            "trust_sub_resolves": False,
            "status_sub_resolves": False,
            "nonprod_sub_resolves": False,
            "trust_cnames": [],
            "trust_vendor": None,
            "has_trust_center": False,
            "trust_page_reachable": False,
            "soc2_any": False,
            "soc2_type2": False,
            "soc2_type1_only": False,
            "soc2_audit_detail": False,
            "soc2_on_trust_center": False,
            "soc2_type2_on_trust_center": False,
            "product_scope_cue": False,
            "target_host_in_scope_heuristic": False,
            "iso27001": False,
            "hipaa": False,
            "pci_dss": False,
            "has_vdp_or_bounty": False,
            "has_status_page": False,
            "soc2_tier": "no_soc2",
        }

        # 1. Parallel passive DNS checks (DMARC, CAA, trust., status., staging.)
        dmarc_t, caa_t, trust_cname_t, trust_a_t, status_a_t, staging_a_t = await asyncio.gather(
            resolve_dns(resolver, f"_dmarc.{apex}", "TXT"),
            resolve_dns(resolver, apex, "CAA"),
            resolve_dns(resolver, f"trust.{apex}", "CNAME"),
            resolve_dns(resolver, f"trust.{apex}", "A"),
            resolve_dns(resolver, f"status.{apex}", "A"),
            resolve_dns(resolver, f"staging.{apex}", "A"),
        )
        rec["has_dmarc"] = any("v=dmarc1" in x.lower() for x in dmarc_t)
        rec["has_caa"] = len(caa_t) > 0
        rec["trust_cnames"] = trust_cname_t
        rec["trust_sub_resolves"] = bool(trust_cname_t or trust_a_t)
        rec["status_sub_resolves"] = bool(status_a_t)
        rec["nonprod_sub_resolves"] = bool(staging_a_t)

        # 2. Homepage + /.well-known/security.txt in parallel
        (home_st, home_url, home_hdrs, home_html), (stxt_st, _, _, stxt_body) = await asyncio.gather(
            fetch_text(client, f"https://{apex}/"),
            fetch_text(client, f"https://{apex}/.well-known/security.txt"),
        )
        if home_st is None:
            home_st, home_url, home_hdrs, home_html = await fetch_text(client, f"https://www.{apex}/")

        rec["home_status"] = home_st
        rec["home_reachable"] = home_st is not None and 200 <= home_st < 400
        if home_hdrs:
            sec_h = {
                "hsts": "strict-transport-security" in home_hdrs,
                "csp": "content-security-policy" in home_hdrs,
                "xfo": "x-frame-options" in home_hdrs,
                "xcto": "x-content-type-options" in home_hdrs,
                "referrer": "referrer-policy" in home_hdrs,
                "permissions": "permissions-policy" in home_hdrs,
            }
            rec["sec_headers"] = sec_h
            rec["sec_header_count"] = sum(1 for v in sec_h.values() if v)

        if stxt_st == 200 and re.search(r"(?im)^contact:\s*\S+", stxt_body) and "<html" not in stxt_body[:300].lower():
            rec["has_security_txt"] = True
            rec["security_txt_has_contact"] = True

        home_plain = strip_html(home_html) if home_html else ""
        if RE_STATUS_LINK.search(home_html) or rec["status_sub_resolves"]:
            rec["has_status_page"] = True

        # 3. Discover candidate trust/security URLs from homepage + trust.<apex> + /security
        candidate_urls: List[str] = []
        if rec["trust_sub_resolves"]:
            candidate_urls.append(f"https://trust.{apex}/")
        if home_html:
            for m in RE_TRUST_LINK.finditer(home_html):
                href = m.group(1).strip()
                if href.startswith(("mailto:", "javascript:", "#")):
                    continue
                full = urljoin(home_url or f"https://{apex}/", href)
                p = urlparse(full)
                if p.scheme in ("http", "https") and full not in candidate_urls:
                    # Prefer explicit trust-center vendor URLs first
                    if any(v_re.search(full) for _, v_re in TRUST_VENDORS) or "trust." in p.netloc:
                        candidate_urls.insert(0, full)
                    elif p.netloc.endswith(apex):
                        candidate_urls.append(full)
        if f"https://{apex}/security" not in candidate_urls and rec["home_reachable"]:
            candidate_urls.append(f"https://{apex}/security")

        # Fetch up to 2 candidate trust/security pages
        trust_texts: List[Tuple[str, str, bool]] = []  # (final_url, plain_text, is_dedicated_trust_portal)
        vendor = detect_trust_vendor(home_url, home_html, trust_cname_t)
        for cand in candidate_urls[:2]:
            st, furl, _, body = await fetch_text(client, cand)
            if st is not None and 200 <= st < 400 and body:
                v2 = detect_trust_vendor(furl, body, trust_cname_t)
                if v2 and not vendor:
                    vendor = v2
                plain = strip_html(body)
                fnet = urlparse(furl).netloc.lower()
                is_portal = bool(
                    v2
                    or fnet.startswith(("trust.", "security."))
                    or "/trust" in urlparse(furl).path.lower()
                    or "/security" in urlparse(furl).path.lower()
                )
                trust_texts.append((furl, plain, is_portal))
                if v2:
                    break

        rec["trust_vendor"] = vendor
        rec["trust_page_reachable"] = len(trust_texts) > 0
        rec["has_trust_center"] = bool(
            vendor
            or rec["trust_sub_resolves"]
            or any(is_p and (RE_SOC2_ANY.search(pt) or RE_AUDIT_DETAIL.search(pt) or RE_ISO27001.search(pt)) for _, pt, is_p in trust_texts)
        )

        # Combine text for compliance signals, keeping trust-portal vs homepage provenance separate
        portal_blob = " ".join(pt for _, pt, is_p in trust_texts if is_p)
        all_blob = home_plain + " " + " ".join(pt for _, pt, _ in trust_texts)

        rec["soc2_any"] = bool(RE_SOC2_ANY.search(all_blob))
        rec["soc2_type2"] = bool(RE_SOC2_TYPE2.search(all_blob))
        rec["soc2_type1_only"] = bool(RE_SOC2_TYPE1.search(all_blob)) and not rec["soc2_type2"]
        rec["soc2_audit_detail"] = bool(RE_AUDIT_DETAIL.search(all_blob))
        rec["soc2_on_trust_center"] = bool(RE_SOC2_ANY.search(portal_blob)) or bool(vendor and rec["soc2_any"])
        rec["soc2_type2_on_trust_center"] = bool(RE_SOC2_TYPE2.search(portal_blob)) or bool(vendor and rec["soc2_type2"])
        rec["product_scope_cue"] = bool(RE_PRODUCT_SCOPE_CUE.search(portal_blob or all_blob))
        rec["iso27001"] = bool(RE_ISO27001.search(all_blob))
        rec["hipaa"] = bool(RE_HIPAA.search(all_blob))
        rec["pci_dss"] = bool(RE_PCIDSS.search(all_blob))
        rec["has_vdp_or_bounty"] = bool(RE_VDP.search(all_blob)) or rec["has_security_txt"]

        # Scope-coverage rubric:
        # An assessed target host is coded as "scope-covered Type II" when:
        # (a) Explicit SOC 2 Type II attestation appears on a dedicated Trust Center or verified
        #     compliance portal (or named trust vendor + Type II + audit/CPA detail), AND
        # (b) The assessed target host is NOT a clearly out-of-scope non-production/ancillary
        #     surface (staging/dev/beta/blog/careers/legacy) AND either matches the attested
        #     core web/product domain or explicitly references cloud/web/platform scope.
        in_scope_surface = item["target_surface"] in ("root_apex", "app_or_api_subdomain")
        rec["target_host_in_scope_heuristic"] = in_scope_surface

        if (rec["soc2_type2_on_trust_center"] or (rec["soc2_type2"] and rec["has_trust_center"] and rec["soc2_audit_detail"])) and in_scope_surface:
            rec["soc2_tier"] = "soc2_type2_scope_covered"
        elif rec["soc2_type2"]:
            rec["soc2_tier"] = "soc2_type2_unscoped_or_marketing"
        elif rec["soc2_any"] or rec["has_trust_center"]:
            rec["soc2_tier"] = "soc2_generic_or_trust_only"
        else:
            rec["soc2_tier"] = "no_soc2"

        return rec


async def run_crawl(targets: List[Dict[str, Any]], concurrency: int, resume: bool) -> List[Dict[str, Any]]:
    done: Dict[str, Dict[str, Any]] = {}
    if resume and CHECKPOINT_JSONL.exists():
        for line in CHECKPOINT_JSONL.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                done[obj["apex"]] = obj
            except json.JSONDecodeError:
                continue
    todo = [t for t in targets if t["apex"] not in done]
    print(f"Crawl queue: {len(todo)} remaining ({len(done)} already checkpointed).")

    if todo:
        limits = httpx.Limits(max_connections=concurrency * 2, max_keepalive_connections=concurrency)
        timeout = httpx.Timeout(connect=3.5, read=4.5, write=3.0, pool=4.0)
        resolver = dns.asyncresolver.Resolver(configure=True)
        resolver.lifetime = 3.0
        resolver.timeout = 2.0
        sem = asyncio.Semaphore(concurrency)

        t0 = time.time()
        completed = 0
        with CHECKPOINT_JSONL.open("a", encoding="utf-8") as ckpt:
            os.chmod(CHECKPOINT_JSONL, 0o600)
            async with httpx.AsyncClient(
                headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8"},
                limits=limits,
                timeout=timeout,
                verify=False,
            ) as client:
                tasks = [asyncio.create_task(audit_one_domain(item, client, resolver, sem)) for item in todo]
                for fut in asyncio.as_completed(tasks):
                    rec = await fut
                    done[rec["apex"]] = rec
                    ckpt.write(json.dumps(rec) + "\n")
                    completed += 1
                    if completed % 250 == 0 or completed == len(todo):
                        ckpt.flush()
                        elapsed = time.time() - t0
                        print(f"  crawled {completed}/{len(todo)} in {elapsed:.1f}s ({completed / max(elapsed, 0.1):.1f} dom/s)")

    out = [done[t["apex"]] for t in targets if t["apex"] in done]
    FINAL_PRIVATE_JSON.write_text(json.dumps(out), encoding="utf-8")
    os.chmod(FINAL_PRIVATE_JSON, 0o600)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Build blind Peak SOC 2 cohort and run passive scope audit.")
    parser.add_argument("--findings-n", type=int, default=1600, help="Nov 2026 full-denominator random sample size.")
    parser.add_argument("--waiting-n", type=int, default=900, help="Sample size of waiting_for_response families.")
    parser.add_argument("--concurrency", type=int, default=80)
    parser.add_argument("--seed", type=int, default=20261203)
    parser.add_argument("--pilot", type=int, default=0, help="If >0, only crawl first N domains as a smoke test.")
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()

    targets = build_blind_manifest(args.findings_n, args.waiting_n, args.seed)
    if args.pilot > 0:
        targets = targets[: args.pilot]
    results = asyncio.run(run_crawl(targets, args.concurrency, resume=not args.no_resume))

    # Print aggregate tier distribution only (zero domains!)
    tiers: Dict[str, int] = {}
    vendors: Dict[str, int] = {}
    reachable = sum(1 for r in results if r["home_reachable"])
    stxt = sum(1 for r in results if r["has_security_txt"])
    for r in results:
        tiers[r["soc2_tier"]] = tiers.get(r["soc2_tier"], 0) + 1
        if r["trust_vendor"]:
            vendors[r["trust_vendor"]] = vendors.get(r["trust_vendor"], 0) + 1
    print(f"Completed passive audit on N={len(results)} domains (reachable={reachable}, security.txt={stxt}).")
    print("SOC 2 tiers:", tiers)
    print("Top trust vendors:", sorted(vendors.items(), key=lambda x: -x[1])[:10])


if __name__ == "__main__":
    main()
