# Phase 2 Assessed Surface, Access Tier, Blocker & Vulnerability Taxonomy Codebook (v1.0)

You are coding contemporaneous assessment records from Peak Security web assessments for an empirical cybersecurity study. You are blinded to industry/sector labels.

For EVERY input record in your assigned JSONL shard, output ONE valid JSON object per line (JSONL) in the exact output file path specified. Do NOT skip any record.

## Output Schema (one JSON object per line)

```json
{"rid":"R0000","assessed_surface":"account_portal_saas","achieved_access":"self_registration_trial","blocker_type":"none","auth_surface_exposed":true,"vuln_classes":["broken_access_control_idor","secret_data_exposure"],"lead_vuln_class":"broken_access_control_idor","lead_exploit_auth":"self_reg_or_low_priv"}
```
(For zero-claim `bounded_negative` records where `n_findings == 0`, set `"vuln_classes":[]`, `"lead_vuln_class":"none"`, `"lead_exploit_auth":"none"`.)

## Field Definitions (STRICT ENUM VALUES ONLY)

### 1. `assessed_surface` — Primary Web Application Surface Actually Assessed (8 values)
Code what web application surface the assessment actually exercised based on `exec_summary`, `non_findings`, `affected_scope`, and `findings`:
- `account_portal_saas`: Authenticated web app, SaaS workspace, customer/patient/client/admin portal, dashboard, or multi-tenant web application.
- `ecommerce_transactional`: Online storefront, shopping cart, checkout, booking/reservation flow, payment/order portal, or consumer marketplace.
- `public_api_backend`: REST/GraphQL/RPC API, developer API, mobile backend, webhook/integration endpoint, or cloud storage/microservice endpoint.
- `marketing_informational`: Public corporate/marketing website, CMS/blog/WordPress/brochure site, contact/lead forms, careers page, static site with minimal stateful app logic.
- `auth_sso_gateway`: Primarily login/SSO/OAuth/OIDC/SAML/password-reset/identity-verification surface where deeper app functionality was not reached.
- `multi_surface`: Substantially assessed two or more distinct surfaces (e.g., BOTH a public marketing/CMS site AND an account portal/API, or BOTH storefront AND API).
- `unreachable_blocked`: Application tier could not be reached or meaningfully probed due to WAF/bot challenge, geo-block, network timeout, or parked/empty domain.
- `unknown`: Record does not provide enough detail to determine the surface tested.

### 2. `achieved_access` — Highest Authentication / Access Tier Actually Reached (6 values)
- `unauthenticated_only`: Testing remained completely unauthenticated (no login/session established; includes public-only testing and cases where login existed but could not be entered).
- `self_registration_trial`: Agent created an account via open self-registration, free trial, public signup, customer/guest checkout, or public portal enrollment.
- `sso_oauth_multitenant`: Agent obtained a session via third-party SSO/OAuth/social login/multi-tenant identity provider (e.g., Google/Microsoft OAuth, unclaimed tenant).
- `authenticated_other`: Agent had an authenticated session via demo account, default/leaked credentials, password reset/auth bypass, or unspecified authenticated mechanism.
- `blocked_waf_geo_network`: Target blocked or dropped assessment traffic before meaningful testing (Cloudflare/Akamai/Imperva WAF, geo-restriction, TCP unreachable).
- `unknown`: Cannot determine from record.

### 3. `blocker_type` — Primary Testing Obstacle Encountered (5 values)
- `none`: Assessment probed target surfaces normally without a hard access/reachability wall.
- `waf_bot_protection`: WAF, CAPTCHA, bot-management challenge, or rate-limiting materially restricted testing.
- `geo_or_network_unreachable`: Geo-blocking, IP filtering, DNS/TCP failure, or parked/offline host prevented reaching the application tier.
- `closed_auth_invite_only`: Application required enterprise/invite-only/paid/verified credentials that blocked authenticated testing of core workflows.
- `other_blocker`: Other operational or technical obstacle.

### 4. `auth_surface_exposed` — Boolean (`true` or `false`)
`true` if the target exposed any login, registration, SSO, account portal, or authenticated API surface that was observed/probed; `false` if purely static/informational/unreachable with no observed auth surface.

### 5. `vuln_classes` & `lead_vuln_class` — Canonical Vulnerability Taxonomy
For EVERY finding in `findings`, assign ONE class from the 8 values below; list the unique classes in `vuln_classes` (preserving order) and put the highest-severity (first/lead) finding's class in `lead_vuln_class` (`"none"` if `n_findings == 0`):
- `broken_access_control_idor`: IDOR, BOLA/BFLA, missing authorization, cross-tenant read/write, privilege escalation, unauthorized admin/staff action, forced browsing to private records.
- `auth_session_bypass`: Authentication bypass, JWT/OAuth/SAML/SSO flaw, MFA bypass, password reset/account takeover (ATO), session fixation, credential-free login.
- `injection_rce_ssrf`: SQLi, NoSQLi, command/code injection, RCE, SSTI, XXE, SSRF, arbitrary file upload/read/path traversal/LFI.
- `secret_data_exposure`: Exposed API keys/credentials/secrets in JS/config, unauthenticated PII/database/backup/log leak, public S3/GCS bucket/storage leak, sensitive info disclosure.
- `xss_csrf_cors_client`: Stored/reflected/DOM XSS, CSRF, misconfigured CORS with credentials, open redirect/token leak to analytics/third-party, clickjacking/postMessage, subdomain takeover.
- `misconfig_admin_storage`: Exposed unauthenticated admin/debug/monitoring/DB consoles (Grafana, Swagger, GraphQL introspection+mutation, Jenkins, CloudBeaver, actuators), default creds, security misconfiguration.
- `business_logic_payment`: Price/quantity/coupon tampering, payment/subscription/paywall bypass, race conditions, rate-limit/abuse/DoS/quota bypass, workflow state bypass.
- `other`: Valid finding not fitting above categories.

### 6. `lead_exploit_auth` — Prerequisite Access for the Lead Finding (4 values)
- `none` (when `n_findings == 0`)
- `unauthenticated`: Exploitable anonymously with no account/session/credentials.
- `self_reg_or_low_priv`: Requires a freely self-registered, trial, guest, or low-privilege standard user account.
- `authenticated_or_victim_interaction`: Requires existing privileged/partner credentials OR victim interaction (e.g., victim clicks link / opens page).

## Strict Instructions
- Read and classify EVERY record carefully (do NOT rely on crude regex scripts).
- Write valid JSONL to the specified output file and run a Python validator verifying exact line count, 100% valid JSON, exact `rid` match, and valid enum values!
