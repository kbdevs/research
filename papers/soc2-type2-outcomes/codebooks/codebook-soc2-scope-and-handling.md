# Codebook: SOC 2 Type II Scope Taxonomy & Disclosure Handling Outcomes

## 1. Four-Tier Public Attestation & Scope Taxonomy (Outcome-Blind)
Coded strictly from passive static HTTP GETs (`homepage`, `/.well-known/security.txt`, `trust.<apex>`, discovered `/trust` or `/security` link) and passive DNS (`_dmarc`, `CAA`, `trust.`, `status.`, `staging.`), blinded to all Peak assessment and outreach outcomes:

| Tier key | Label | Definition |
| --- | --- | --- |
| `no_soc2` | No public SOC 2 claim | No public SOC 2 mention and no reachable trust center on inspected public pages. |
| `soc2_generic_or_trust_only` | Generic SOC 2 / trust portal (no Type II) | Mentions SOC 2 generically (or Type I only), or exposes a trust portal without explicit SOC 2 Type II text. |
| `soc2_type2_unscoped_or_marketing` | SOC 2 Type II (unscoped / marketing) | Explicitly claims SOC 2 Type II on marketing/homepage/security pages without a verified trust center / audit detail, OR claims Type II while the assessed Peak host is an ancillary/non-production subdomain (`staging`, `dev`, `beta`, `blog`, `other_subdomain`). |
| `soc2_type2_scope_covered` | Scope-covered SOC 2 Type II | Dedicated trust center (Vanta, Drata, SafeBase, Secureframe, OneTrust, Whistic, HyperComply, Conveyor, Delve, Sprinto, Thoropass, or `trust.`/`security.` portal) explicitly attesting **SOC 2 Type II** (with CPA/audit/report-request cues) **and** assessed on an in-scope core production web/product host (`root_apex` or `app_or_api_subdomain`). |

## 2. Two Separate Outcome Families
1. **Observed findings (Findings Cohort):** Deduplicated November 2026 automated Peak Security web assessments (full denominator including `None` zero-finding reports). Primary endpoint: High or Critical finding (`overall_severity in {High, Critical}`). Secondary endpoints: any finding (`overall_severity != None`), Critical only, and finding count.
2. **Handling of reported findings (Handling Cohort):** Contacted external disclosure families (`stage in {waiting_for_response, in_conversation, closed}`) with inverse-probability sampling weights (`w_waiting = N_waiting / n_waiting`, `w_engaged = N_engaged / n_engaged`) so engagement rates reflect the full contacted population.
   - **Engagement rate:** IPW share reaching `in_conversation` or `closed`.
   - **First-response handling speed:** `outreach.reply_latency.median_seconds` (converted to hours) among responding families with email-tracked threads (`w ≈ 1`).
   - **Construct boundary:** `outreach.reply_latency` measures **email response time for a company family**, NOT verified patch or remediation completion time (`DATA_ACCESS.md`).

## 3. Privacy & Anonymization Standard
- Raw domain telemetry and Peak exports stay in ignored `data/raw/soc2_study/` (`chmod 0600`).
- Checked-in aggregate JSON enforces $k \ge 5$ cell suppression and contains zero company names, domains, hosts, family IDs, run IDs, or report IDs.
