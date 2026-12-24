"""Manuscript and brief assembled from frozen, aggregate study results (Adversarial-Audit Remediated)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def section(heading, *paragraphs, tables=(), figures=(), subsections=()):
    return dict(
        heading=heading,
        paragraphs=list(paragraphs),
        tables=list(tables),
        figures=list(figures),
        subsections=list(subsections),
    )


def table(caption, headers, rows):
    return dict(caption=caption, headers=headers, rows=rows)


def manuscript():
    v = read("v4_definitive/v4_canonical_results.json")
    paired = read("v4_definitive/paired_sector_results.json")
    study = read("data/study_results_final.json")
    reviewers = read("v4_definitive/reviewer_sensitivity.json")
    emb = read("v2_extensions/embedding_landscape_results.json")
    pc = read("v3_extensions/peak_calibration_results.json")

    lead = {r["key"]: r for r in study["q1_yield"]["lead_vertical"]["rows"]}
    ent = {r["key"]: r for r in study["q1_yield"]["fortune_vertical"]["rows"]}
    a, b = lead["real_estate_hospitality"], lead["finance"]
    ea, eb = ent["real_estate_hospitality"], ent["finance"]

    raw_lead = 100.0 * (a["hc_rate"] - b["hc_rate"])
    raw_ent = 100.0 * (ea["hc_rate"] - eb["hc_rate"])

    # Outcome-blind direct standardization from study_results_final.json
    dstd = study["q2_confounding"]["direct_standardization_lead"]
    std_blind_hdr = dstd["hc_blind_archetype_headers"]["re_minus_finance"]
    std_blind_hdr_m5 = dstd["hc_blind_archetype_headers"]["re_minus_finance_min5"]
    std_acc = dstd["hc_achieved_access"]["re_minus_finance"]
    std_bxa = dstd["hc_blind_arch_x_access"]["re_minus_finance"]
    std_bxa_m5 = dstd["hc_blind_arch_x_access"]["re_minus_finance_min5"]

    # Post-outcome report-derived overlap contrast (explicitly flagged as collider-sensitive descriptive contrast)
    frame_rates = paired["frame_standardized_report_rates"]
    std_report = 100.0 * (frame_rates[a["key"]] - frame_rates[b["key"]])
    reviewed = paired["supported"]
    lo_rev, hi_rev = reviewed["conditional_ci95_pp"]
    pchg = paired["paired_change"]
    diff_est = std_report + pchg["gap_pp"]
    diff_se = (pchg["conditional_ci95_pp"][1] - pchg["gap_pp"]) / 1.96
    diff_lo, diff_hi = diff_est - 1.96 * diff_se, diff_est + 1.96 * diff_se

    # Reviewer sensitivity (exact stratum-specific FPC Taylor-linearized CIs from reviewer_sensitivity.json)
    adj_est = reviewers["adjudicated"]["estimate"] * 100.0
    adj_lo, adj_hi = [x * 100.0 for x in reviewers["adjudicated"]["ci95_linearized"]]
    ra_est = reviewers["reviewer_a"]["estimate"] * 100.0
    ra_lo, ra_hi = [x * 100.0 for x in reviewers["reviewer_a"]["ci95_linearized"]]
    rb_est = reviewers["reviewer_b"]["estimate"] * 100.0
    rb_lo, rb_hi = [x * 100.0 for x in reviewers["reviewer_b"]["ci95_linearized"]]
    ab_diff = reviewers["paired_a_minus_b"]["estimate"] * 100.0
    ab_lo, ab_hi = [x * 100.0 for x in reviewers["paired_a_minus_b"]["ci95_linearized"]]
    orig_rate = reviewers["original_rate"] * 100.0

    # Phase 1 & Phase 3 IRR and consensus tallies
    p1_irr = study["q3_measurement_sensitivity"]["phase1_reliability"]["metrics"]
    p3 = study["q3_measurement_sensitivity"]["phase3_adjudication"]
    p3_irr = p3["inter_rater_reliability"]
    p3_tb = p3["tiebreak_alignment"]
    p3_con = p3["consensus"]
    p3_zero = p3_con["zero_audit_verdicts"]
    p3_sev = p3_con["severity_reclassification"]

    # Vulnerability taxonomy & Gelbach & prediction
    vtax = study["vuln_taxonomy"]["pooled"]
    pop = v["population_ledger"]
    pred = v["prediction_nested_cv"]
    full = "M5_v3_full_inductive"
    r1 = pred["R1_5fold_group_nested_cv"]["models"]
    r3 = pred["R3_lead_to_enterprise_ood"]["models"]
    auc_m0 = r1["M0_industry_only"]["roc_auc"]
    auc_m5 = r1[full]["roc_auc"]
    auc_m5_ci = r1[full]["roc_auc_ci95"]
    auc_ent = r3[full]["roc_auc"]
    auc_ent_ci = r3[full]["roc_auc_ci95"]
    gb = v["gelbach_and_ascertainment"]["gelbach_repaired"]["pooled_5617_nonfin_vs_fin"]
    gb_pt = gb["point"]
    gb_ci = gb["bootstrap_250_ci95"]
    stg2 = pc["three_layer_calibration"]["stage2_ranking_calibration_on_n115_external"]
    tr_all = pc["three_layer_calibration"]["full_corpus_funnel"] if "full_corpus_funnel" in pc["three_layer_calibration"] else None

    title = "Comparing Industries in Automated Web Security Assessments: Measurement, Standardization, and Blinded Archive Audit"

    abstract = (
        f"Peak Security completed {pop['completed_total']:,} AI-assisted web security assessments across two operational waves in November 2026 "
        f"({pop['completed_lead']:,} two-hour lead assessments and {pop['completed_enterprise']:,} 3.5-hour enterprise assessments). "
        f"We investigate how industry comparisons across ten economic verticals shift once assessment access, outcome-blind application structure, "
        f"evidence adjudication, and intra-sector business heterogeneity are measured explicitly. "
        f"In the lead cohort, original High or Critical report yield was {raw_lead:.1f} percentage points higher in real estate and hospitality "
        f"({a['hc_rate']:.1%}) than in finance and insurance ({b['hc_rate']:.1%}); in the separate enterprise cohort, the same contrast was +{raw_ent:.1f} points "
        f"({ea['hc_rate']:.1%} vs. {eb['hc_rate']:.1%}). "
        f"Direct standardization on outcome-blind homepage archetype and achieved access reduced the lead contrast modestly to +{std_bxa['gap_pp']:.1f} points "
        f"(95% CI {std_bxa['ci_pp'][0]:.1f} to {std_bxa['ci_pp'][1]:.1f}; n >= 5 cells: +{std_bxa_m5['gap_pp']:.1f} points), whereas conditioning on report-derived "
        f"assessed surface—a post-outcome variable subject to collider bias and 60% transcript concordance—compressed the descriptive contrast to +{std_report:.1f} points "
        f"(n = 840). Across 240 stratified lead packets undergoing blinded multi-LLM archive review (no independent human security-engineer validation yet), "
        f"model-adjudicated High or Critical yield declined from {orig_rate:.1f}% to {adj_est:.1f}% (stratum-FPC Taylor-linearized 95% CI {adj_lo:.1f}% to {adj_hi:.1f}%), "
        f"with independent model reviewers disagreeing by {ab_diff:.1f} points ({ra_est:.1f}% vs. {rb_est:.1f}%; 95% CI {ab_lo:.1f} to {ab_hi:.1f}). "
        f"Continuous homepage embeddings reveal 35-to-38-point yield spreads inside single verticals (e.g., public REITs 29.5% vs. property-management SaaS 65.1%), "
        f"showing that coarse industry labels mask substantial product-surface and review-calibration variation."
    )

    intro = section(
        "Introduction: Industry Labels and the Unit of Comparison",
        "Cross-sector security benchmarks routinely rank entire industries by vulnerability rate, yet two organizations tested under an identical two-hour protocol rarely expose comparable testing conditions. One web application may permit self-registration into a rich multi-tenant dashboard, whereas another exposes only a static marketing page behind a closed enterprise sign-in wall. Naive sector averages pool both outcomes into a single denominator, conflating differences in underlying software security with differences in reachable attack surface and authentication barriers. A second measurement layer follows discovery: an original operational report and an independent reviewer auditing its archived request-response evidence can disagree sharply on whether a verified bug meets High or Critical severity criteria.",
        "This study analyzes all 5,660 completed AI-assisted web assessments from two November 2026 operational waves conducted by Peak Security (4,488 two-hour lead assessments and 1,172 3.5-hour enterprise assessments; zero-claim completions retained in full). Our unit of observation is one completed assessment of a distinct target host, and our primary estimand is agent-observed High or Critical vulnerability yield—explicitly bounded by the assessment protocol and observable reach rather than true population vulnerability prevalence or breach risk. We structure the analysis around four empirical questions: (1) How stable are sector rankings across operational cohorts and classification rules, and do vulnerability classes differ across sectors? (2) How much of a salient cross-sector gap persists under outcome-blind surface standardization versus post-assessment report-derived conditioning, where collider bias enters? (3) How strongly does blinded archive adjudication shift overall severity estimates, and how sensitive are those estimates to reviewer calibration? (4) How much yield heterogeneity sits inside coarse industry labels when companies are positioned in continuous business-description embedding space?",
        "Prior empirical security measurement has traced server software exposure across more than 150,000 U.S. organizations [1], mapped global HTTPS deployment, Heartbleed remediation, and internet-wide scan surfaces [2, 5, 6], and evaluated vulnerability remediation and disclosure notification efficacy at scale [8, 9, 15, 16, 17]. Commercial application reports have compared web findings across broad sectors [3], while controlled evaluations of web vulnerability scanners [4], empirical studies of bug-bounty markets [18], and recent benchmarks of LLM-assisted penetration testing [19] demonstrate that authentication state, application navigation, and workflow design strongly constrain what automated tools discover. Similarly, qualitative comparisons of human vulnerability hunters versus human software testers highlight how testing objectives and access paths shape reported outcomes [7], and internet-risk studies show how firm observables predict incident rates [20, 21]. Building on survey calibration [12, 22], causal graph reasoning about post-outcome conditioning [23], and spatial/embedding analysis [13, 14], we separate pre-assessment product structure from post-assessment measurement artifacts across a full-denominator operational assessment archive.",
    )

    t1 = table(
        "Table 1. Study Populations and Analytic Subsets Across the Two November 2026 Operational Waves.",
        ["Population / Analytic Subset", "Lead (2h)", "Enterprise (3.5h)", "Total"],
        [
            ["Scheduled assessments", f"{pop['scheduled_lead_2h']:,}", f"{pop['scheduled_enterprise_3_5h']:,}", f"{pop['scheduled_total']:,}"],
            ["Completed assessments (full denominator)", f"{pop['completed_lead']:,}", f"{pop['completed_enterprise']:,}", f"{pop['completed_total']:,}"],
            ["Completed with classified economic vertical", "4,451", "1,166", "5,617"],
            ["Completed with passive homepage HTTP probe", "4,390", "1,149", "5,539"],
            ["Completed with vertical + homepage probe", "4,357", "1,144", "5,501"],
            ["Claim-positive completions (any severity)", "2,624", "777", "3,401"],
            ["Original High or Critical report yield", "1,973 (44.0%)", "556 (47.4%)", "2,529 (44.7%)"],
            ["Blinded archive evidence packets audited (Phase 3)", "240", "—", "240"],
        ],
    )
    methods = section(
        "Cohorts, Measurement Architecture, and Post-Outcome Collider Structure",
        "Peak Security selected target hosts for two non-overlapping operational waves in November 2026. The lead wave allocated a two-hour assessment window plus one planned follow-up pass; the enterprise wave targeted larger public and enterprise organizations with a three-and-a-half-hour budget. Because host selection and assessment effort changed simultaneously across waves, the enterprise cohort is an out-of-distribution operational comparison rather than an identically sampled replication. Across all 5,660 completions (36 scheduled runs produced no report), 3,401 reports contained at least one vulnerability claim, 2,259 recorded zero claims, and 2,529 reported at least one High or Critical finding. Exact hostnames do not repeat across the 5,660 records, though multiple hosts can belong to one corporate family; predictive validation therefore groups strictly by corporate family.",
        "Three distinct coding phases annotate the archive—all executed using blinded frontier LLM coding pipelines with explicit structured rubrics rather than manual human teams, an important methodological scope condition we quantify directly via inter-rater reliability. In Phase 1 (outcome-blind), coders assigned each company's economic vertical served, NAICS principal sector, software-vendor indicator, B2B/B2C focus, and pre-assessment public web archetype (`blind_web_archetype`) using only company identity and homepage metadata, strictly blinded to assessment outcomes. In Phase 2 (report-derived), coders extracted the application subsystem described in the report (`assessed_surface`) and the authentication tier actually reached (`achieved_access`). Because both Phase 2 variables occur downstream of assessment execution, they sit on a post-outcome causal graph (`Sector -> Public Surface -> Achieved Access -> Findings -> Report-Derived Surface Label`) [23]. Critically, our own diagnostic audit (`measurement_pitfalls`) proves that report-derived `assessed_surface` exhibits severe post-outcome granularity bias: zero-claim reports summarize the full multi-surface scope explored (22.7% any-claim rate, n = 1,804), whereas positive reports focus narrowly on the specific exploited subsystem (85.9% any-claim rate, n = 2,393)—a mechanical 63.2-point separation that turns conditioning on `assessed_surface` into a post-outcome collider rather than clean pre-treatment confounder adjustment.",
        "In Phase 3 (blinded archive audit), we drew a stratified probability sample of 240 lead-wave evidence packets (20 claim-positive and 10 zero-claim packets from each of eight vertical sampling buckets, yielding 160 positive packets covering 282 individual claims and 80 zero-claim packets). Two independent frontier LLM reviewers (Reviewer A and Reviewer B) read each archived report, control proof, and execution transcript blinded to economic vertical and operational routing decisions; disagreements went to a third frontier LLM adjudicator. A claim counted as supported at a narrower scope if evidence verified an actionable security boundary break below the originally claimed impact. Because all three archive reviewers are automated language models and no independent human security-engineer calibration has yet been executed on these packets, Phase 3 measures model-adjudicated archive support conditional on archived evidence rather than human-verified ground truth or fresh re-testing of live targets.",
        tables=(t1,),
    )

    t_tax = table(
        "Table 2. Pooled Vulnerability Class Distribution Across Classified Claim-Positive Completions (n = 3,374).",
        ["Vulnerability Class", "Positive Runs", "Share (%)", "Cross-Sector Omnibus"],
        [
            ["Broken Access Control / IDOR", f"{vtax['overall']['broken_access_control_idor']['count']:,}", f"{100*vtax['overall']['broken_access_control_idor']['share']:.1f}%", "Highest in Logistics (40.6%)"],
            ["Secret / Sensitive Data Exposure", f"{vtax['overall']['secret_data_exposure']['count']:,}", f"{100*vtax['overall']['secret_data_exposure']['share']:.1f}%", "Highest in Prof. Services (31.5%)"],
            ["Authentication / Session Bypass", f"{vtax['overall']['auth_session_bypass']['count']:,}", f"{100*vtax['overall']['auth_session_bypass']['share']:.1f}%", "Broadly uniform across sectors"],
            ["Injection / RCE / SSRF", f"{vtax['overall']['injection_rce_ssrf']['count']:,}", f"{100*vtax['overall']['injection_rce_ssrf']['share']:.1f}%", "Highest in Industrial / Media"],
            ["XSS / CSRF / CORS / Client-Side", f"{vtax['overall']['xss_csrf_cors_client']['count']:,}", f"{100*vtax['overall']['xss_csrf_cors_client']['share']:.1f}%", "Client-heavy retail & web apps"],
            ["Misconfiguration / Admin / Storage", f"{vtax['overall']['misconfig_admin_storage']['count']:,}", f"{100*vtax['overall']['misconfig_admin_storage']['share']:.1f}%", "Low share across all verticals"],
            ["Business Logic / Payment Abuse", f"{vtax['overall']['business_logic_payment']['count']:,}", f"{100*vtax['overall']['business_logic_payment']['share']:.1f}%", "Concentrated in commerce/SaaS"],
            ["Other (suppressed n < 5)", "<5", "<0.1%", f"Omnibus χ² = {vtax['chi2']:.1f}, p = {vtax['p_value']:.3f}, V = {vtax['cramers_v']:.3f}"],
        ],
    )
    sectors = section(
        "Reported Yield and Vulnerability Classes Across Ten Industries",
        "Figure 1 plots original High or Critical report yield with 95% Wilson intervals [11] separately for the two-hour lead cohort (4,451 classified completions; overall rate 44.0% across all 4,488 lead completions) and the 3.5-hour enterprise cohort (1,166 classified completions; overall rate 47.4% across all 1,172 completions). Within the lead wave, yield spans 21.5 percentage points from Real Estate & Hospitality (57.7%, 158/274) and Education, Government & Nonprofit (56.2%) down to Finance & Insurance (36.2%, 443/1,224). Across the enterprise wave, overall yield rises slightly with the longer time budget, yet Finance & Insurance remains lowest (27.7%, 39/141) and Healthcare second-lowest (36.5%, 85/233), while Real Estate & Hospitality drops to 42.4% (50/118)—preserving a +14.7 percentage-point Real Estate minus Finance gap in the enterprise wave despite a 15.3-point drop in Real Estate's own rate.",
        "Rank ordering across all ten verticals correlates only weakly between waves (Spearman ρ = 0.35, p = 0.33), reflecting both small enterprise strata (Education/Gov/Nonprofit n = 13; Professional Services n = 21, 71.4%) and systematic compositional shifts between growth-stage lead targets and public enterprise targets that Section 6 traces directly in semantic embedding space. Sector association is also sensitive to taxonomy definition: grouping hosts by economic vertical served yields Cramér's V = 0.134 in the lead cohort versus V = 0.094 when grouping by NAICS principal industry (which separates vertical-SaaS vendors from the industries they serve). Moreover, Table 2 shows that once an assessment finds a vulnerability (n = 3,374 classified claim-positive runs), the mix of vulnerability classes is remarkably stable across industries (Cramér's V = 0.060, χ² = 86.3, df = 63, p = 0.027): Broken Access Control / IDOR (36.5%) and Secret / Sensitive Data Exposure (27.2%) dominate every economic vertical.",
        tables=(t_tax,),
        figures=(dict(
            src="figures/industry-by-cohort.png",
            alt="Reported High or Critical yield across ten economic verticals for Lead (2h) and Enterprise (3.5h) cohorts with 95% Wilson intervals",
            caption="Figure 1. Original High or Critical report yield by economic vertical served, sorted by two-hour Lead yield (n = 4,451) alongside Enterprise 3.5h yield (n = 1,166). Inline labels show point estimates and stratum counts; bars show 95% Wilson intervals [11]. Dashed guides mark full-cohort means (44.0% Lead, 47.4% Enterprise).",
        ),),
    )

    contrast = section(
        "Outcome-Blind Standardization Versus Post-Outcome Conditioning",
        f"To examine how assessment structure alters cross-sector contrasts, we analyze the lead wave's widest extreme-pole comparison—Real Estate & Hospitality ({a['hc_k']}/{a['n']}, {a['hc_rate']:.1%}) versus Finance & Insurance ({b['hc_k']}/{b['n']:,}, {b['hc_rate']:.1%}), a raw gap of +{raw_lead:.1f} percentage points. Because we selected this pair after inspecting the ten-vertical distribution, all intervals below are conditional on the selected contrast rather than multiplicity-adjusted across all 45 sector pairs. For reference, the same sector pair in the independent Enterprise cohort showed a +{raw_ent:.1f}-point raw gap ({ea['hc_k']}/{ea['n']}, {ea['hc_rate']:.1%} vs. {eb['hc_k']}/{eb['n']}, {eb['hc_rate']:.1%}).",
        f"We first apply strictly pre-outcome and access-controlled direct standardization on the exact pairwise common-support intersection (Figure 2, top panel). Standardizing solely on outcome-blind homepage archetype and passive HTTP security-header tier—variables measured without reading any vulnerability report—reduces the gap only marginally from +{raw_lead:.1f} to +{std_blind_hdr['gap_pp']:.1f} points (95% bootstrap CI {std_blind_hdr['ci_pp'][0]:.1f} to {std_blind_hdr['ci_pp'][1]:.1f}; 9 shared strata covering {100*std_blind_hdr['intersection_weight_coverage']:.1f}% of frame weight; enforcing n >= 5 per sector per cell gives +{std_blind_hdr_m5['gap_pp']:.1f} points [{std_blind_hdr_m5['ci_pp'][0]:.1f}, {std_blind_hdr_m5['ci_pp'][1]:.1f}]). Standardizing on `achieved_access` alone yields +{std_acc['gap_pp']:.1f} points ([{std_acc['ci_pp'][0]:.1f}, {std_acc['ci_pp'][1]:.1f}]). Jointly standardizing on outcome-blind `web_archetype × achieved_access`—our cleanest surface-and-access specification free of report-granularity bias—retains +{std_bxa['gap_pp']:.1f} points ([{std_bxa['ci_pp'][0]:.1f}, {std_bxa['ci_pp'][1]:.1f}], 8 shared strata, {100*std_bxa['intersection_weight_coverage']:.1f}% weight coverage; n >= 5 sensitivity: +{std_bxa_m5['gap_pp']:.1f} points [{std_bxa_m5['ci_pp'][0]:.1f}, {std_bxa_m5['ci_pp'][1]:.1f}]).",
        f"Next, we contrast that outcome-blind benchmark against conditioning on report-derived `assessed_surface × achieved_access`—the post-assessment descriptive overlap that restricts to the three combinations containing at least five audited packets per sector (self-registration portals, unauthenticated public APIs, and unauthenticated multi-surface assessments; n = 840: 162/274 Real Estate and 678/1,224 Finance). Restricting to those 840 assessments yields an unadjusted gap of +19.2 points (89/162 vs. 242/678), and reweighting them to the pooled mix drops the descriptive contrast to +{std_report:.1f} points. Crucially, this additional reduction from +{std_bxa['gap_pp']:.1f} to +{std_report:.1f} points cannot be interpreted as causal confounder removal: because `assessed_surface` is coded from the final report and depends on whether a vulnerability was found (63.2-point granularity split), conditioning on it induces post-outcome collider selection [23]. Transcript audit confirms severe measurement error in those report-derived strata: across the {paired['trace_label_agreement']['packets']} audited packets inside the three overlap cells, report-based and transcript-based codes agreed on access in {paired['trace_label_agreement']['same_access']}/40 (90%) cases but on assessed surface in only {paired['trace_label_agreement']['same_surface']}/40 (60%) cases—matching the exact joint cell only 60% of the time.",
        f"Evaluating severity adjudication inside those same 40 audited overlap packets (20 per sector) underscores the precision limit of sub-sector audits (Figure 2, bottom panel). With design-based ratio weights inside the three overlap cells, original reports yielded a +{paired['report']['gap_pp']:.1f}-point gap (conditional 95% CI {paired['report']['conditional_ci95_pp'][0]:.1f} to {paired['report']['conditional_ci95_pp'][1]:.1f}) and model-adjudicated archive support yielded +{reviewed['gap_pp']:.1f} points ({lo_rev:.1f} to {hi_rev:.1f}). The within-packet paired change (reviewed minus original) was +{pchg['gap_pp']:.1f} points (95% CI {pchg['conditional_ci95_pp'][0]:.1f} to {pchg['conditional_ci95_pp'][1]:.1f}) because finance packets experienced steeper downgrade rates (−11.9 pp) than real-estate packets (−2.3 pp). Anchoring that paired shift onto the exact full-frame overlap contrast (`+{std_report:.1f} + {pchg['gap_pp']:.1f}`) produces a difference-estimator point estimate of +{diff_est:.1f} points (conditional 95% CI {diff_lo:.1f} to {diff_hi:.1f}), whereas the uncalibrated 40-packet ratio interval spans from {lo_rev:.1f} to +{hi_rev:.1f} points. Both estimators are conditional on post-outcome strata with 40% surface misclassification; thus the 40-packet subsample lacks statistical power to pin down the exact residual sector difference after adjudication.",
        figures=(dict(
            src="figures/paired-sector-gap.png",
            alt="Real Estate minus Finance yield gap across raw, outcome-blind standardization, post-outcome collider overlap, and 40-packet archive audit stages",
            caption="Figure 2. Real Estate & Hospitality minus Finance & Insurance High/Critical yield gap across estimation stages in the two-hour Lead cohort. Top rows show full-frame raw and outcome-blind standardization (`blind_web_archetype × achieved_access`); middle row marks the post-outcome report-derived overlap (collider warning); bottom rows show 40-packet archive audit ratio, paired-change, and difference estimates with conditional 95% intervals.",
        ),),
    )

    t_irr = table(
        "Table 3. Complete Inter-Rater Reliability (Phases 1 & 3) and Adjudicator Alignment Across All Coded Dimensions.",
        ["Coding Phase & Dimension", "Units (n)", "Raw Agreement", "Cohen's κ [10]", "Diagnostic Interpretation"],
        [
            ["Phase 1 · NAICS Principal Sector", "200", f"{100*p1_irr['naics_sector']['raw_agreement']:.1f}%", f"{p1_irr['naics_sector']['cohens_kappa']:.3f}", "Substantial blind agreement"],
            ["Phase 1 · Economic Vertical Served", "200", f"{100*p1_irr['vertical_domain']['raw_agreement']:.1f}%", f"{p1_irr['vertical_domain']['cohens_kappa']:.3f}", "Substantial blind agreement"],
            ["Phase 1 · Blind Web Archetype", "200", f"{100*p1_irr['blind_web_archetype']['raw_agreement']:.1f}%", f"{p1_irr['blind_web_archetype']['cohens_kappa']:.3f}", "Substantial pre-outcome agreement"],
            ["Phase 1 · Software Vendor Flag", "200", f"{100*p1_irr['is_software_vendor']['raw_agreement']:.1f}%", f"{p1_irr['is_software_vendor']['cohens_kappa']:.3f}", "Substantial agreement"],
            ["Phase 1 · B2B / B2C Customer Focus", "200", f"{100*p1_irr['b2b_b2c']['raw_agreement']:.1f}%", f"{p1_irr['b2b_b2c']['cohens_kappa']:.3f}", "Moderate (high B2B prevalence skew)"],
            ["Phase 3 · Packet Supported Any Issue", "240", f"{100*p3_irr['company_supported_any']['raw_agreement']:.1f}%", f"{p3_irr['company_supported_any']['cohens_kappa']:.3f}", "Near-ceiling binary agreement"],
            ["Phase 3 · Packet Supported High/Crit", "240", f"{100*p3_irr['company_supported_hc']['raw_agreement']:.1f}%", f"{p3_irr['company_supported_hc']['cohens_kappa']:.3f}", "21 disagreements (19/21 → Rev. B)"],
            ["Phase 3 · Transcript Achieved Access", "240", f"{100*p3_irr['transcript_access']['raw_agreement']:.1f}%", f"{p3_irr['transcript_access']['cohens_kappa']:.3f}", "Substantial transcript concordance"],
            ["Phase 3 · Claim Adjudicated Severity", "282", f"{100*p3_irr['claim_adjudicated_severity']['raw_agreement']:.1f}%", f"{p3_irr['claim_adjudicated_severity']['cohens_kappa']:.3f}", "Moderate (90 disag.; 73/90 → Rev. B)"],
            ["Phase 3 · Zero-Claim Audit Verdict", "80", f"{100*p3_irr['zero_audit_verdict']['raw_agreement']:.1f}%", f"{p3_irr['zero_audit_verdict']['cohens_kappa']:.3f}", "Moderate (18 disag.; 9 A vs 8 B)"],
            ["Phase 3 · Claim Materiality (Binary)", "282", f"{100*p3_irr['claim_materiality']['raw_agreement']:.1f}%", f"{p3_irr['claim_materiality']['cohens_kappa']:.3f}", "Low κ despite 96.5% raw (prevalence skew)"],
            ["Phase 3 · Claim Support Verdict (5-cat)", "282", f"{100*p3_irr['claim_verdict_5cat']['raw_agreement']:.1f}%", f"{p3_irr['claim_verdict_5cat']['cohens_kappa']:.3f}", "Weak κ: Reviewer A rubber-stamped full"],
        ],
    )

    t_sev = table(
        "Table 4. 282-Claim Severity Transition Matrix (Original Operational Report vs. Model-Adjudicated Archive Support).",
        ["Original Claim Severity", "Claims (n)", "Retained Same Tier", "Downgraded 1 Tier", "Downgraded 2+ / None", "Upgraded"],
        [
            ["Critical", "64", f"{p3_sev['Critical->Critical']} (70.3%)", f"{p3_sev['Critical->High']} → High", f"{p3_sev['Critical->Medium']} → Med", "—"],
            ["High", "130", f"{p3_sev['High->High']} (65.4%)", f"{p3_sev['High->Medium']} → Med", f"{p3_sev['High->Low']} → Low, {p3_sev['High->None']} → None", "0"],
            ["Medium", "88", f"{p3_sev['Medium->Medium']} (52.3%)", f"{p3_sev['Medium->Low']} → Low", f"{p3_sev['Medium->None']} → None", f"{p3_sev['Medium->High']} → High"],
            ["Total Audited Claims", "282", "176 (62.4%)", "88 (31.2%)", "17 (6.0%)", "1 (0.4%)"],
        ],
    )

    audit = section(
        "Model-Adjudicated Archive Audit, Reviewer Sensitivity, and Censoring",
        f"Across all 160 claim-positive packets in the 240-packet lead audit, 157 contained at least one materially supported security issue (98.1%, Wilson 95% CI 94.6% to 99.4% [11]). Disaggregating to the 282 individual claims reveals why severity calibration still shifts population yield sharply (Table 4): adjudicators upheld 202 claims (71.6%) at full reported scope, narrowed 72 claims (25.5%) to a lower actionable impact, found 2 claims contradicted by the transcript, and rated 6 claims indeterminate due to incomplete proof. While 70.3% of Critical claims (45/64) and 65.4% of High claims (85/130) retained their original severity tier, 40 High claims dropped to Medium, 16 Critical claims dropped to High, and 10 High/Medium claims dropped to None. At the packet level, 91 of 115 originally High/Critical packets retained High/Critical status (79.1%, Wilson CI 70.8% to 85.6%).",
        f"Post-stratifying the 240-packet audit onto the exact lead-population severity tiers (N = 4,488: 1,973 High/Critical, 651 Medium/Low, 1,864 zero-claim [12]) lowers the estimated model-adjudicated High/Critical rate from {orig_rate:.1f}% to {adj_est:.1f}% (stratum-specific FPC Taylor-linearized 95% CI {adj_lo:.1f}% to {adj_hi:.1f}%; Figure 3)—an overall severity reduction of 8.5 percentage points (5.2 to 11.7; uncalibrated Horvitz-Thompson paired reduction 8.1 points, 4.9 to 11.4). Crucially, however, reviewer calibration drives the magnitude of this adjustment. Reporting every inter-rater dimension transparently (Table 3) shows that while packet-level High/Critical agreement was substantial (91.3%, κ = 0.821), claim-level verdict agreement was weak (κ = 0.210) because Reviewer A was systematically lenient—upholding 160/160 positive packets for any material issue and 110/115 original High/Critical packets, yielding a population estimate of {ra_est:.1f}% ({ra_lo:.1f}% to {ra_hi:.1f}%). Stricter Reviewer B estimated {rb_est:.1f}% ({rb_lo:.1f}% to {rb_hi:.1f}%), a paired A-minus-B difference of +{ab_diff:.1f} percentage points ({ab_lo:.1f} to {ab_hi:.1f}). On {p3_tb['company_hc_disagreements']['agreed_with_neon_b']} of {p3_tb['company_hc_disagreements']['n']} packet High/Critical disagreements (and {p3_tb['claim_severity_disagreements']['agreed_with_neon_b']} of {p3_tb['claim_severity_disagreements']['n']} claim-severity disagreements), the third-model adjudicator sided with stricter Reviewer B—while splitting almost evenly ({p3_tb['zero_verdict_disagreements']['agreed_with_ember_a']} vs. {p3_tb['zero_verdict_disagreements']['agreed_with_neon_b']}) on the 18 zero-claim disagreements. Because all three reviewers are frontier LLMs, Taylor-linearized intervals quantify sampling variance conditional on this model panel and cannot bound shared human-vs-LLM systematic bias.",
        f"Auditing the 80 zero-claim packets exposes a symmetric denominator boundary: {p3_zero['evaluable_zero_limited_auth']} packets (71.3%) ended with zero findings because authentication boundaries prevented reaching protected application states, {p3_zero['evaluable_zero_thorough']} (23.8%) achieved thorough coverage of the reachable surface without finding an issue, {p3_zero['possible_missed_finding']} packets (3.8%) were flagged for a possible missed finding in the transcript, and {p3_zero['non_evaluable_blocked']} packet (1.3%) was blocked by network/WAF controls. Weighting back to the lead population implies that roughly 29.9% of all lead assessments (95% CI 25.4% to 34.3%) terminated as auth-censored or blocked zero-claim runs. A zero-claim completion therefore records absence of findings under achieved access—never proof that unauthenticated or credential-gated features are secure.",
        tables=(t_irr, t_sev),
        figures=(dict(
            src="figures/reviewer-comparison.png",
            alt="Original lead report rate compared against Blinded AI Reviewer A, Reviewer B, and Adjudicated consensus with 95% Taylor-linearized CIs",
            caption="Figure 3. Lead-cohort High or Critical yield: original report rate (44.0%, N = 4,488) versus model-adjudicated estimates from the same 240 stratified archive packets. Bars show exact stratum-specific FPC Taylor-linearized 95% confidence intervals.",
        ),),
    )

    t_niche = table(
        "Table 5. Intra-Sector Semantic Micro-Niche Heterogeneity (27 Clean BGE-Small Clusters, n = 5,203; Within-Vertical Cells n >= 25).",
        ["Coarse Vertical", "Lowest-Yield Micro-Niche (n)", "Highest-Yield Micro-Niche (n)", "Within-Vertical Spread"],
        [
            ["Finance & Insurance", "Venture Capital & Early-Stage Investing (80): 15.0%", "Insurance, Reinsurance & Claims Platforms (154): 48.7%", "+33.7 pp (37.9 pp incl. Prop-FinTech)"],
            ["Real Estate & Hospitality", "Publicly Traded REITs & Property Holdings (61): 29.5%", "Property Mgmt & Field-Service SaaS (83): 65.1%", "+35.6 pp"],
            ["Horizontal Technology", "Cloud Infra, Data & Observability (126): 31.8%", "Field-Service / Property Workflow SaaS (45): 64.4%", "+32.6 pp"],
            ["Retail & Commerce", "AdTech & Programmatic Marketing (30): 43.3%", "Automotive Dealership & Retail Tech (53): 64.1%", "+20.8 pp"],
            ["Healthcare", "Biopharma & Clinical Therapeutics (189): 33.3%", "Healthcare Providers, EHR & Billing (359): 44.0%", "+10.7 pp"],
        ],
    )

    semantic = section(
        "Intra-Sector Heterogeneity in Business-Description Embedding Space",
        "Why do coarse industry labels explain so little variance (Cramér's V = 0.134) and shift rankings between the Lead and Enterprise cohorts? To test whether product and business-model variation inside each sector drives reported yield, we encoded public company descriptions for all 5,660 completions using a frozen 384-dimensional sentence encoder (`BAAI/bge-small-en-v1.5`, strictly blinded to finding text; 5,344 hosts used scraped homepage title/meta/headings collected retrospectively after assessment, while 316 relied on fallback text). Unsupervised spherical k-means (k = 30, min n = 50) reveals an important data-hygiene boundary: 457 hosts (8.1%) cluster into three HTML/crawl-artifact groups—inline JavaScript loaders (C00, n = 50, 56.0% H/C), unstripped CSS blocks (C11, n = 216, 46.8%), and fallback/challenge/non-English pages (C04, n = 191, 50.8%). Excluding those three crawl-artifact clusters leaves 27 clean semantic micro-niches (n = 5,203) whose association with High/Critical yield (Cramér's V = 0.190, χ² = 187.4, df = 26, p = 2.2 × 10⁻²⁶) exceeds that of the ten coarse industry labels.",
        "Continuous nearest-neighbor spatial tests confirm statistically significant within-sector clustering on the original 384-dimensional vectors before any 2D projection: 15-nearest-neighbor Moran's I [13] is 0.0445 unconditionally and 0.0265 after centering outcomes within the ten verticals (1,000 within-vertical permutations, p = 0.001; 0.0276 on the 5,344 homepage-rich subset). Table 5 exposes why single industry averages obscure operational reality: inside Real Estate & Hospitality, publicly traded REITs (C18, n = 61) register 29.5% High/Critical yield—below the Finance cohort mean—whereas property-management and field-service SaaS platforms (C17, n = 83) reach 65.1%, a 35.6-point spread inside one sector. Inside Finance & Insurance, venture-capital firms (C06, n = 80) sit at 15.0% and commercial banks (C15, n = 176) at 28.4%, while insurance/claims portals (C28, n = 154) reach 48.7%. This intra-sector split directly explains the Lead-to-Enterprise Real Estate inversion (57.7% → 42.4%): projecting Enterprise hosts into Lead embedding space shows that 85.6% of Enterprise organizations fall below the Lead cohort's 20th density percentile, shifting Real Estate composition from consumer/PropTech SaaS toward large public REITs.",
        f"Figure 4 visualizes the 2D UMAP projection [14] of the 384-dimensional `bge-small` embeddings, masking all low-support regions (`n_eff < 60`, capping smoothed yield at 64.7% and eliminating sparse boundary artifacts near the C00/C11 crawl-artifact lobe annotated in Panel B). Separately, to quantify predictive overlap between website text and the pooled non-finance minus finance gap across all 5,617 classified completions, we fitted a Gelbach linear-probability decomposition [24] using four measured passive-telemetry blocks (G1 HTTP security headers, G2 DNS/email posture, G3 trust-center/SOC 2 claims, G4 subdomain/tech footprint) plus 32 unsupervised SVD components extracted from a separate multi-page OpenAI `text-embedding-3-large` representation. The cohort-adjusted non-finance minus finance gap of +{gb_pt['spec_measured_only']['beta_short_pp']:.2f} percentage points barely moved when adding measured infrastructure telemetry alone (leaving +{gb_pt['spec_measured_only']['beta_long_pp']:.2f} pp; shift +{gb_pt['spec_measured_only']['delta_total_pp']:.2f} pp, family-clustered 95% CI {gb_ci['spec_measured_only__delta_pp'][0]:.2f} to {gb_ci['spec_measured_only__delta_pp'][1]:.2f}), whereas adding the 32 unsupervised website-text components moved the partial contrast to +{gb_pt['spec_plus_unsup_pcs']['beta_long_pp']:.2f} points (total shift +{gb_pt['spec_plus_unsup_pcs']['delta_total_pp']:.2f} pp, 95% CI {gb_ci['spec_plus_unsup_pcs__delta_pp'][0]:.2f} to {gb_ci['spec_plus_unsup_pcs__delta_pp'][1]:.2f}). Because homepage text directly encodes product type, customer portal structure, and vertical identity itself, this decomposition quantifies shared predictive information rather than a causal pathway.",
        tables=(t_niche,),
        figures=(dict(
            src="figures/business-description-map.png",
            alt="Two-panel UMAP landscape showing kernel-smoothed High/Critical yield masked at n_eff >= 60 alongside description density contours, sector medians, and crawl-artifact lobe",
            caption=f"Figure 4. Shared 2D UMAP projection [14] of 384-dimensional `bge-small` business descriptions (N = 5,660). Panel A displays kernel-smoothed original High/Critical yield (bandwidth {emb['umap_heatmap']['bandwidth']}, masked strictly at effective local sample size `n_eff >= 60`, range 13.6%–64.7%) overlaid with white iso-density contours from Panel B. Panel B plots local description density, Finance median, key micro-niche extrema (pooled Lead+Enterprise yield), and the top crawl-artifact lobe (C00/C11 JS/CSS, n = 266).",
        ),),
    )

    discussion = section(
        "Discussion, Interpretation, and Limitations",
        "Taken together, four empirical findings caution against taking raw industry vulnerability league tables at face value. First, sector gaps depend strongly on intra-sector business-model mix: public REITs and venture-capital firms behave nothing like consumer PropTech SaaS or insurance-claims portals carrying the same broad vertical label, while vulnerability classes themselves (dominated by IDOR and secret exposure) vary little across sectors. Second, assessment reach and post-outcome reporting structure act differently: outcome-blind standardization on public web archetype and achieved access preserves most of the lead Real Estate–Finance gap (+21.5 → +18.2 pp), whereas conditioning on report-derived `assessed_surface` (+12.5 pp) introduces post-outcome collider selection and 40% surface misclassification. Third, blinded archive review meaningfully compresses overall High/Critical yield (44.0% → 35.5%), yet two independent model reviewers disagree by 7.1 percentage points on the identical evidence—proving that reviewer calibration is a first-order determinant of headline rates. Fourth, 29.9% of all lead assessments end as auth-censored zero-claim runs, making unauthenticated zero findings fundamentally non-comparable to authenticated testing.",
        "Six scope boundaries govern interpretation. (1) Operational selection: Peak Security selected both cohorts commercially, and Enterprise runs combined different firm size with a longer 3.5-hour budget; estimates apply to Peak's automated assessment yield rather than random national firm samples or breach incidence. (2) Absence of human ground truth in Phase 3: all 240 archive reviews used frontier LLMs; shared model blind spots cannot be ruled out until independent human security engineers audit the prepared blinded 40-packet calibration subset. (3) No same-host test-retest replicates: we cannot partition variance into target state versus stochastic agent exploration. (4) Retrospective website scraping: homepage text and passive headers were fetched up to three weeks after assessment, creating minor remediation drift (though no-outreach sensitivity checks preserve all qualitative conclusions) and leaving 8.1% of hosts in JS/CSS/fallback crawl-artifact clusters. (5) Post-selection contrast: the Real Estate versus Finance comparison was chosen after inspecting all ten verticals; its sub-sector audit intervals are wide and conditional on that choice. (6) Controlled data access: because raw transcripts and company crosswalks contain sensitive third-party security records, independent re-execution of packet-level scripts requires authorized controlled access.",
    )

    endmatter = section(
        "Data Availability, Competing Interests, Funding, and Author Contributions",
        "Data Availability and Privacy Safeguards. This study performs a retrospective statistical analysis of archived November 2026 Peak Security operational assessment records paired with passive public homepage fetches, introducing zero new active vulnerability testing. Privacy-safe aggregate datasets, annotation codebooks, figure scripts, and survey-estimator code (upgraded with exact Rao-Wu-Yue stratum-specific FPC rescaling [22]) are publicly archived at https://github.com/kbdevs/research; raw company crosswalks and assessment transcripts remain access-controlled. Only aggregate results are published, with zero company names, hostnames, domains, exploit payloads, or verbatim transcripts anywhere in this manuscript or public release: every published company-level table stratum enforces n >= 5, global semantic clusters enforce n >= 50 (k = 30), within-vertical micro-niche cross-tabulations enforce n >= 25, and Figure 4 masks all kernel-smoothed yield cells with effective local sample size n_eff < 60 (well above the archive grid floor n_eff = 10). Unstratified diagnostic tallies in the archived JSON contain no host or firm identifiers.",
        "Competing Interests, Funding, AI Disclosure, and Author Contributions. Both authors are co-founders of Peak Security, an independent security research initiative that generated the November 2026 assessments analyzed here and operates the external disclosure workflow (which has received bug-bounty awards or remediation agreements); neither author received funding from any industry association, cyber insurer, or external security vendor. This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors; assessment and analysis infrastructure was self-funded by the authors through Peak Security. Frontier LLMs performed Phase 1–3 coding and blinded archive adjudication as documented in Sections 2 and 5, and generative AI coding assistants supported software verification and editing under author supervision; the authors independently verified and take full responsibility for all analyses and text. Author contributions (CRediT): Nickita Khylkouski—Conceptualization, Methodology, Formal Analysis, Data Curation, Software, Validation, Writing (original draft & review); Karsten Palmer—Conceptualization, Data Curation, Resources, Visualization, Validation, Writing (review & editing).",
    )

    appendix = section(
        "Appendix A. Survey Estimators, Post-Stratification, and Predictive Benchmarks",
        "Lead-Wide Calibration & Exact Stratum-Specific Variance. Across all 240 stratified archive packets (16 sampling strata: 8 vertical buckets × positive/zero status), post-stratified estimates compute design-weighted conditional confirmation rates within each known lead-population severity tier (N = 4,488: 1,973 High/Critical, 651 Medium/Low, 1,864 zero) and average over exact population tier shares [12]. All confidence intervals reported in Section 5 and Figure 3 (`35.5% [32.2%, 38.8%]`, Reviewer A `42.2% [40.4%, 43.9%]`, Reviewer B `35.1% [31.7%, 38.4%]`, paired A − B `7.1 pp [4.0, 10.1]`) use exact Taylor ratio linearization within the 16 original strata with stratum-specific finite-population corrections (`1 - n_h / N_h`) from `reviewer_sensitivity.py`. In the companion corrective audit script (`run_v4_corrective_audit.py`), we replaced an earlier global-FPC bootstrap scaling with exact Rao-Wu-Yue (1992) stratum-specific FPC replicate weights [22] and repaired a duplicate-index alignment bug in the zero-claim auth-censoring ratio. Restricting calibration to the 4,451 classified lead completions yields 35.46%, virtually identical to 35.51% on all 4,488 completions.",
        f"Paired Overlap Estimation. For the 40 audited packets falling inside the three shared report-derived `assessed_surface × achieved_access` cells, within-cell ratio estimates use inverse inclusion weights from the 16 sampling strata and combine across cells using pooled two-sector frame weights, with variance computed by stratum-specific FPC Taylor linearization setting non-overlap units to zero influence. Overlap-threshold sensitivity: requiring 3 or 4 audited packets per sector per cell retains the identical three cells (40 packets, +19.5 pp [−3.2, +42.3]); requiring 6 retains two cells (29 packets, +12.8 pp [−14.7, +40.3]); requiring 7 retains one cell (16 packets, +22.8 pp [−27.5, +73.2]).",
        f"Nested Corporate-Family Predictive Benchmarks. Using strictly pre-assessment public features against original High/Critical yield under 5-fold corporate-family-grouped nested cross-validation (inner out-of-fold stacking; inductive nearest-neighbor scoring with zero test-fold leakage), a coarse baseline (vertical, software-vendor indicator, cohort) achieves ROC-AUC {auc_m0:.4f} (Brier 0.2434 vs. prevalence null 0.2472). Adding passive HTTP headers, DNS/trust telemetry, subdomain/tech footprint, and multi-page website embeddings (`M5_v3_full_inductive`) raises 5-fold grouped AUC to {auc_m5:.4f} (95% CI {auc_m5_ci[0]:.4f} to {auc_m5_ci[1]:.4f}; Brier 0.2312, Brier Skill +6.5%) and transfers to the held-out Enterprise cohort at AUC {auc_ent:.4f} ({auc_ent_ci[0]:.4f} to {auc_ent_ci[1]:.4f}; Brier 0.2454 vs. null 0.2493). On a 250-company web-enrichment pilot, adding structured search/crawl features yielded ΔAUC = +0.0330 (95% CI −0.0128 to +0.0788, p = 0.158), remaining statistically inconclusive.",
    )

    supplement = section(
        "Appendix B. Operational Priority Ranking and Policy Ascertainment Reversal",
        f"Post-Assessment Disclosure Priority Ranking. In Peak's operational review funnel across wave-triaged positive reports (`peak_calibration_results.json`), 1,957 of 2,631 positive reports (74.4%; 1,931 of 2,602 in classified Lead) passed Stage-1 quality gates for external disclosure ranking. Among the {stg2['n_external_accepted_in_240']} accepted reports inside the 240-packet audit, the post-assessment priority percentile separated the 91 archive-supported High/Critical reports from the 24 downgraded reports with ROC-AUC {stg2['roc_auc_stage2_rank_for_layer_c_hc']:.3f} (Mann-Whitney p = {stg2['mann_whitney_p_rank_higher_for_hc']:.2e}; top quartile 25/25 = 100% retained H/C). Because the operational ranker reads the completed vulnerability report, this conditional metric evaluates internal triage calibration rather than pre-assessment prediction.",
        "Reverse-Causality Policy Ascertainment Trap. Across all 5,660 completions, comparing hosts flagged with a vulnerability disclosure policy (VDP) or bug-bounty program in Peak's historical operations registry against unflagged hosts produces an apparent +51.7 percentage-point higher High/Critical yield (94.8% vs. 43.1%; +55.5 pp in Lead). Replacing that operational registry flag with an independent, outcome-blind public VDP/security.txt crawl reverses the association completely to −10.5 percentage points (34.8% vs. 45.4%, sector/cohort-adjusted OR = 0.68). The reversal occurs because disclosure routes are systematically recorded in the operations registry during outreach triage only after a High/Critical finding triggers notification—a textbook demonstration of outcome-dependent covariate ascertainment that contaminates observational security benchmarks whenever operational metadata are mistaken for baseline predictors.",
    )

    refs = [
        dict(id="murciano", text="Murciano-Goroff R, Zhuo R, Greenstein S. Navigating Software Vulnerabilities: Eighteen Years of Evidence from Medium and Large U.S. Organizations. NBER Working Paper 32696, 2024. https://doi.org/10.3386/w32696"),
        dict(id="felt", text="Felt AP, Barnes R, King A, Palmer C, Bentzel C, Tabriz P. Measuring HTTPS Adoption on the Web. USENIX Security Symposium, 2017. https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/felt"),
        dict(id="pt", text="Positive Technologies. Web Application Vulnerabilities: 2018 Report on 2017 Assessments. Positive Technologies Research, 2018."),
        dict(id="doupe", text="Doupé A, Cova M, Vigna G. Why Johnny Can't Pentest: An Analysis of Black-box Web Vulnerability Scanners. Detection of Intrusions and Malware, and Vulnerability Assessment (DIMVA), pp. 111–131, 2010."),
        dict(id="durumeric2014", text="Durumeric Z, Li F, Kasten J, Amann J, Beekman J, Payer M, Weaver N, Adrian D, Paxson V, Bailey M, Halderman JA. The Matter of Heartbleed. ACM Internet Measurement Conference (IMC), pp. 475–488, 2014. https://doi.org/10.1145/2663716.2663755"),
        dict(id="durumeric2015", text="Durumeric Z, Adrian D, Mirian A, Bailey M, Halderman JA. A Search Engine Backed by Internet-Wide Scanning. ACM CCS, pp. 542–553, 2015. https://doi.org/10.1145/2810103.2813703"),
        dict(id="votipka2018", text="Votipka D, Stevens R, Redmiles EM, Hu J, Mazurek ML. Hackers vs. Testers: A Comparison of Software Vulnerability Discovery Processes. IEEE Symposium on Security and Privacy (S&P), pp. 374–391, 2018. https://doi.org/10.1109/SP.2018.00003"),
        dict(id="stock2016", text="Stock B, Pellegrino G, Rossow C, Johns M, Backes M. Hey, You Have a Problem: On the Feasibility of Large-Scale Web Vulnerability Notification. USENIX Security Symposium, pp. 1015–1032, 2016."),
        dict(id="li2016", text="Li F, Durumeric Z, Czyz J, Karami M, Bailey M, McCoy D, Savage S, Paxson V. You've Got Vulnerability: Exploring Effective Vulnerability Notifications. USENIX Security Symposium, pp. 1033–1050, 2016."),
        dict(id="cohen1960", text="Cohen J. A Coefficient of Agreement for Nominal Scales. Educational and Psychological Measurement 20(1):37–46, 1960. https://doi.org/10.1177/001316446002000104"),
        dict(id="wilson1927", text="Wilson EB. Probable Inference, the Law of Succession, and Statistical Inference. Journal of the American Statistical Association 22(158):209–212, 1927. https://doi.org/10.1080/01621459.1927.10502953"),
        dict(id="deville1992", text="Deville J-C, Särndal C-E. Calibration Estimators in Survey Sampling. Journal of the American Statistical Association 87(418):376–382, 1992. https://doi.org/10.1080/01621459.1992.10475217"),
        dict(id="moran1950", text="Moran PAP. Notes on Continuous Stochastic Phenomena. Biometrika 37(1/2):17–23, 1950. https://doi.org/10.1093/biomet/37.1-2.17"),
        dict(id="mcinnes2018", text="McInnes L, Healy J, Melville J. UMAP: Uniform Manifold Approximation and Projection for Dimension Reduction. arXiv:1802.03426, 2018. https://doi.org/10.48550/arXiv.1802.03426"),
        dict(id="cetin2017", text="Çetin O, Gañán C, Korczyński M, van Eeten M. Make Notifications Great Again: Learning How to Notify in the Age of Large-Scale Vulnerability Scanning. Workshop on the Economics of Information Security (WEIS), 2017."),
        dict(id="stock2018", text="Stock B, Pellegrino G, Li F, Backes M, Rossow C. Didn't You Hear Me? Towards More Successful Web Vulnerability Notifications. NDSS Symposium, 2018. https://doi.org/10.14722/ndss.2018.23171"),
        dict(id="weichselbaum2016", text="Weichselbaum L, Spagnuolo M, Lekies S, Janc A. CSP Is Dead, Long Live CSP! On the Insecurity of Whitelists and the Future of Content Security Policy. ACM CCS, pp. 1376–1387, 2016. https://doi.org/10.1145/2976749.2978363"),
        dict(id="finifter2013", text="Finifter M, Akhawe D, Wagner D. An Empirical Study of Vulnerability Rewards Programs. USENIX Security Symposium, pp. 273–288, 2013."),
        dict(id="deng2024", text="Deng G, Liu Y, Mayoral-Vilches V, Liu P, Li Y, Xu Y, Zhang T, Liu Y, Pinzger M, Rass S. PentestGPT: Evaluating and Harnessing Large Language Models for Automated Penetration Testing. USENIX Security Symposium, 2024."),
        dict(id="liu2015", text="Liu Y, Sarabi A, Zhang J, Naghizadeh P, Karir M, Bailey M, Liu M. Cloudy with a Chance of Breach: Forecasting Cyber Security Incidents. USENIX Security Symposium, pp. 1009–1024, 2015."),
        dict(id="sarabi2016", text="Sarabi A, Naghizadeh P, Liu Y, Liu M. Risky Business: Fine-Grained Data Breach Prediction Using Business Profiles. Journal of Cybersecurity 2(1):15–28, 2016. https://doi.org/10.1093/cybsec/tyw004"),
        dict(id="raowuyue1992", text="Rao JNK, Wu CFJ, Yue K. Some Recent Work on Resampling Methods for Complex Surveys. Survey Methodology 18(2):209–217, 1992."),
        dict(id="pearl2009", text="Pearl J. Causality: Models, Reasoning, and Inference, 2nd ed. Cambridge University Press, 2009."),
        dict(id="gelbach2016", text="Gelbach JB. When Do Covariates Matter? And Which Ones, and How Much? Journal of Labor Economics 34(2):509–543, 2016. https://doi.org/10.1086/683668"),
    ]

    return dict(
        title=title,
        short_title="Comparing Industries in Automated Web Security Assessments",
        date="December 2026",
        authors=[
            dict(name="Nickita Khylkouski", affiliation="Peak Security", email="nickitakhy@gmail.com"),
            dict(name="Karsten Palmer", affiliation="Peak Security", email="me@karstenpalmer.com"),
        ],
        abstract=abstract,
        keywords=["web security assessment", "measurement error", "collider bias", "archive audit", "industry comparison", "semantic embeddings"],
        sections=[intro, methods, sectors, contrast, audit, semantic, discussion, endmatter],
        appendices=[appendix, supplement],
        references=refs,
    )
