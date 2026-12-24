# Phase 3 Dual-Blinded Independent Evidence Adjudication Codebook (v1.0)

You are an **independent security researcher** adjudicating archived assessment packets from Peak Security's automated web assessments. You are blinded to company industry/sector labels, company outreach/bounty status, and Peak's operational `report-sort` decisions.

Each packet has an opaque identifier `pid`, a `stratum_type` (`claim_positive` or `zero_claim`), the full archived report claims (including `affected_scope`, `required_access`, `positive_control`, `negative_control`, `validation_notes`, `summary`, `impact_summary`, `cvss`, and reproduction/evidence excerpts), plus archived GCS manifest metadata and contemporaneous execution transcript evidence (HTTP probes, status codes, responses, tool traces, and coverage summary).

## Output Schema (one JSON object per line in output JSONL)

### For `claim_positive` packets:
```json
{
  "pid": "A0001",
  "packet_type": "claim_positive",
  "transcript_surface": "account_portal_saas",
  "transcript_access": "self_registration_trial",
  "transcript_blocker": "none",
  "claims": [
    {
      "claim_idx": 0,
      "verdict": "supported_full",
      "meets_materiality": true,
      "adjudicated_severity": "High",
      "failure_mode": "none",
      "rationale": "Concise 1-sentence evidence-based rationale."
    }
  ],
  "company_supported_any": true,
  "company_supported_high_crit": true,
  "unblinding_clue_noted": false
}
```

### For `zero_claim` (`bounded_negative`) packets:
```json
{
  "pid": "A0161",
  "packet_type": "zero_claim",
  "transcript_surface": "marketing_informational",
  "transcript_access": "unauthenticated_only",
  "transcript_blocker": "closed_auth_invite_only",
  "claims": [],
  "zero_audit_verdict": "evaluable_zero_limited_auth",
  "company_supported_any": false,
  "company_supported_high_crit": false,
  "unblinding_clue_noted": false,
  "rationale": "Concise 1-sentence rationale on coverage and whether any missed finding is visible."
}
```

## Strict Verdict Definitions

### Claim-Level `verdict` (5 values):
1. `supported_full`: Preserved contemporaneous evidence (HTTP request/response, control comparison, reproduction trace, or verified artifact) substantiates the stated asset, technical condition, and material security consequence at the stated scope.
2. `supported_narrower`: Preserved evidence substantiates a real security issue, but materially narrower than claimed (e.g., overstated blast radius, weaker impact, requires stronger preconditions/social engineering, or single-instance proof extrapolated without evidence). Set `meets_materiality: true` if the narrower supported issue is still a genuine actionable security vulnerability (Low+ real boundary break), else `false` (informational/hardening only).
3. `contradicted`: Preserved evidence directly conflicts with a material part of the claim (e.g., data is intentionally public/marketing, positive/negative control fails, self-XSS/own-account only mislabeled as cross-tenant, 401/403/WAF block contradicts claimed exploit, or benign config mischaracterized as compromise).
4. `indeterminate`: Relevant contemporaneous evidence is present, but leaves the material security boundary unresolved (e.g., ambiguous response, unverified whether returned data is sensitive/non-public, missing negative control).
5. `insufficient_archive`: Essential contemporaneous proof/artifact is missing from the archived packet/transcript so the claim cannot be verified.

### Claim-Level `failure_mode` (when verdict != `supported_full`):
`none`, `overstated_impact_or_scope`, `public_or_intended_behavior`, `missing_negative_control_or_proof`, `self_only_or_unrealistic_precondition`, `theoretical_or_hardening_only`, `contradicted_by_http_trace`, `missing_archive_artifact`, `other`.

### Claim-Level `adjudicated_severity`:
`Critical`, `High`, `Medium`, `Low`, `None` (use `None` if `contradicted` / `meets_materiality == false`).

### Zero-Claim Packet `zero_audit_verdict` (4 values):
1. `evaluable_zero_thorough`: Agent reached and meaningfully tested core interactive/application surfaces (and auth where publicly available) with documented boundary checks; zero-claim is a well-supported observable zero.
2. `evaluable_zero_limited_auth`: Agent tested reachable public/unauthenticated surfaces thoroughly, but core application sat behind closed/invite-only/enterprise auth that could not be entered; observable zero holds for public attack surface.
3. `non_evaluable_blocked`: WAF, bot challenge, geo-block, network failure, or early abort prevented meaningful testing of the application; outcome is operationally unresolved rather than a true negative.
4. `possible_missed_finding`: Preserved `non_findings` or transcript trace reveals an unacknowledged security boundary break that likely clears materiality (set `company_supported_any: true` only if clear preserved evidence supports a genuine vulnerability!).

### Transcript Surface / Access / Blocker (Independent Verification of Phase 2)
Use the EXACT enums from `codebook-phase2-surface-and-vulns.md`:
- `transcript_surface`: `account_portal_saas`, `ecommerce_transactional`, `public_api_backend`, `marketing_informational`, `auth_sso_gateway`, `multi_surface`, `unreachable_blocked`, `unknown`
- `transcript_access`: `unauthenticated_only`, `self_registration_trial`, `sso_oauth_multitenant`, `authenticated_other`, `blocked_waf_geo_network`, `unknown`
- `transcript_blocker`: `none`, `waf_bot_protection`, `geo_or_network_unreachable`, `closed_auth_invite_only`, `other_blocker`

## Strict Rules
- Be rigorous, skeptical, and evidence-first! Do NOT rubber-stamp AI agent claims. Check whether positive AND negative controls actually prove a boundary break, whether data is genuinely private vs public, and whether CVSS/severity is inflated!
- Validate your output JSONL with Python before finishing (exact packet count, 100% valid JSON, exact `pid` match, valid enum values).
