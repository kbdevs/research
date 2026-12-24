#!/usr/bin/env bun
/**
 * Modern D3 v7 lossless vector figures for Paper #1 (V3 Adversarial-Audited):
 * "Does a Public Trust-Center SOC 2 Type II Claim Predict Fewer Web Vulnerabilities
 * or Stronger Disclosure Intake?"
 *
 * All numbers bound dynamically to `v2_flagship/v2_canonical_results.json`.
 */
import fs from "node:fs";
import path from "node:path";
import * as d3 from "d3";
import {
  C,
  esc,
  wrapFigureHtml,
  svgPill,
  svgCiPoint,
  svgRoundedBarH,
  svgRoundedBarV,
} from "./design-system.mjs";

const REPO = path.resolve(import.meta.dir, "..");
const PAPER = path.join(REPO, "papers/soc2-type2-outcomes");
const TMP = path.join(import.meta.dir, ".tmp/soc2");
fs.mkdirSync(TMP, { recursive: true });

const d = JSON.parse(
  fs.readFileSync(path.join(PAPER, "v2_flagship/v2_canonical_results.json"), "utf8")
);

// =============================================================================
// FIG 1: Dual-Origin Population Architecture & Chronological Measurement Timeline
// =============================================================================
function buildFig1() {
  const L = d.population_ledger;
  const nonEmailPct = ((100 * L.handling_engaged_missing_email_latency) / L.handling_engaged_audited).toFixed(1);
  const pooledN = L.pooled_findings_audited;

  const extraCss = `
    .arch-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .arch-grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
    .arch-origin-label {
      font-size: 9.2px; font-weight: 680; letter-spacing: 0.07em; text-transform: uppercase;
      display: flex; align-items: center; gap: 6px; margin-bottom: 6px;
    }
    .dot { width: 7px; height: 7px; border-radius: 99px; display: inline-block; flex-shrink: 0; }
    .node-card {
      background: #FFFFFF; border: 1px solid ${C.border}; border-radius: 9px;
      padding: 10px 12px; position: relative;
      box-shadow: 0 1px 2px rgba(9,9,11,0.03);
    }
    .node-card.tinted-indigo { background: linear-gradient(180deg, #F8FAFF 0%, #FFFFFF 100%); border-color: ${C.indigoBorder}; }
    .node-card.tinted-violet { background: linear-gradient(180deg, #FAF8FF 0%, #FFFFFF 100%); border-color: ${C.violetBorder}; }
    .node-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 5px; }
    .node-title { font-size: 11.4px; font-weight: 650; letter-spacing: -0.015em; color: ${C.ink}; margin: 0; }
    .node-kpi {
      font-family: 'JetBrains Mono', monospace; font-size: 9.2px; font-weight: 650;
      padding: 2px 6px; border-radius: 5px; white-space: nowrap;
    }
    .node-list { margin: 0; padding: 0; list-style: none; font-size: 9.8px; color: ${C.ink3}; line-height: 1.44; }
    .node-list li { display: flex; gap: 5px; }
    .node-list li::before { content: "·"; font-weight: 800; color: ${C.subtle}; }
    .sub-card {
      background: #FFFFFF; border: 1px solid ${C.border}; border-radius: 8px; padding: 9px 10px;
      border-top-width: 2.5px;
    }
    .sub-title { font-size: 10.6px; font-weight: 650; color: ${C.ink}; margin: 0 0 4px 0; letter-spacing: -0.012em; }
    .sub-meta { font-size: 9.2px; color: ${C.ink3}; line-height: 1.4; margin: 0; }
    .telemetry-band {
      background: #FAFAFB; border: 1px solid ${C.border}; border-radius: 10px; padding: 11px 14px;
    }
    .telemetry-cols { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 8px; }
    .tel-pillar {
      background: #FFFFFF; border: 1px solid ${C.border}; border-radius: 7px; padding: 8px 10px;
    }
    .tel-pillar h4 { font-size: 10px; font-weight: 650; color: ${C.ink}; margin: 0 0 3px 0; }
    .tel-pillar p { font-size: 9.1px; color: ${C.ink3}; margin: 0; line-height: 1.38; }
    .timeline-box {
      margin-top: 10px; background: #FFFFFF; border: 1px solid ${C.border}; border-radius: 9px; padding: 10px 14px 11px 14px;
    }
    .timeline-head {
      font-size: 9.2px; font-weight: 680; letter-spacing: 0.07em; text-transform: uppercase;
      color: ${C.muted}; margin: 0 0 8px 0; display: flex; justify-content: space-between;
    }
    .tl-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; position: relative; }
    .tl-step { position: relative; padding-top: 14px; }
    .tl-tag { font-family: 'JetBrains Mono', monospace; font-size: 9.4px; font-weight: 680; margin-bottom: 2px; }
    .tl-desc { font-size: 9.1px; color: ${C.ink3}; line-height: 1.35; }
  `;

  const connTop = `<svg width="844" height="24" viewBox="0 0 844 24">
    <defs>
      <marker id="arr-i" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.indigo}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
      <marker id="arr-t" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.teal}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
      <marker id="arr-v" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.violet}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
      <marker id="arr-a" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.amber}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
    </defs>
    <path d="M170,0 C170,12 102,10 102,21" fill="none" stroke="${C.indigo}" stroke-width="1.4" marker-end="url(#arr-i)" />
    <path d="M250,0 C250,12 318,10 318,21" fill="none" stroke="${C.teal}" stroke-width="1.4" marker-end="url(#arr-t)" />
    <path d="M594,0 C594,12 526,10 526,21" fill="none" stroke="${C.violet}" stroke-width="1.4" marker-end="url(#arr-v)" />
    <path d="M674,0 C674,12 742,10 742,21" fill="none" stroke="${C.amber}" stroke-width="1.4" marker-end="url(#arr-a)" />
    <line x1="352" y1="12" x2="492" y2="12" stroke="${C.subtle}" stroke-width="1.1" stroke-dasharray="3,2.5" />
    ${svgPill(422, 12, `Overlap: ${L.external_overlap_with_runs.toLocaleString()} unique apex`, { bg: "#FFFFFF", stroke: C.border, color: C.ink3, fontSize: 8.4, mono: true })}
  </svg>`;

  const connMid = `<svg width="844" height="22" viewBox="0 0 844 22">
    <defs>
      <marker id="arr-s" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.slate}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
    </defs>
    <path d="M102,0 C102,12 220,10 220,19" fill="none" stroke="${C.slate}" stroke-width="1.3" marker-end="url(#arr-s)" />
    <path d="M318,0 C318,11 360,10 360,19" fill="none" stroke="${C.slate}" stroke-width="1.3" marker-end="url(#arr-s)" />
    <path d="M526,0 C526,11 484,10 484,19" fill="none" stroke="${C.slate}" stroke-width="1.3" marker-end="url(#arr-s)" />
    <path d="M742,0 C742,12 624,10 624,19" fill="none" stroke="${C.slate}" stroke-width="1.3" marker-end="url(#arr-s)" />
  </svg>`;

  const tlTrack = `<svg width="814" height="14" viewBox="0 0 814 14" style="margin-bottom:-12px;">
    <line x1="12" y1="7" x2="802" y2="7" stroke="${C.border}" stroke-width="2" stroke-linecap="round" />
    <circle cx="12" cy="7" r="4.5" fill="${C.violet}" stroke="#FFFFFF" stroke-width="1.8" />
    <circle cx="218" cy="7" r="4.5" fill="${C.teal}" stroke="#FFFFFF" stroke-width="1.8" />
    <circle cx="424" cy="7" r="4.5" fill="${C.indigo}" stroke="#FFFFFF" stroke-width="1.8" />
    <circle cx="630" cy="7" r="4.5" fill="${C.amber}" stroke="#FFFFFF" stroke-width="1.8" />
  </svg>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">STUDY DESIGN &amp; SANITIZED PASSIVE AUDIT · N = ${L.passive_audited_total.toLocaleString()} UNIQUE DOMAINS</div>
        <h2 class="fig-title">Dual-Origin Population Ledger, Outcome-Blind Telemetry, and Timing</h2>
        <p class="fig-subtitle">Two operational frames joined to an outcome-blind passive collector sanitized for wildcard DNS and cookie-banner noise</p>
      </div>
      <span class="stat-pill">Strict k ≥ 5 Enforced</span>
    </div>

    <div class="arch-grid-2">
      <div>
        <div class="arch-origin-label" style="color:${C.indigo};"><span class="dot" style="background:${C.indigo};"></span>Origin A · Automated Assessment Archive</div>
        <div class="node-card tinted-indigo">
          <div class="node-head">
            <h3 class="node-title">${process.env.ANONYMOUS === "1" ? "Assessment Report Ledger" : "Peak Cloud Report Ledger"}</h3>
            <span class="node-kpi" style="background:${C.indigoSoft};color:${C.indigo};border:1px solid ${C.indigoBorder};">${L.total_peak_reports.toLocaleString()} reports</span>
          </div>
          <ul class="node-list">
            <li><span><strong>${L.total_automated_runs.toLocaleString()}</strong> automated runs (Jun–Dec 2026; <strong>${L.oct_nov_automated_runs.toLocaleString()}</strong> in Oct–Nov)</span></li>
            <li><span>Nov 2026 wave: <strong>${L.nov_2026_runs.toLocaleString()}</strong> runs across <strong>${L.nov_2026_unique_apex.toLocaleString()}</strong> unique apex</span></li>
            <li><span>Oct 2026 wave: <strong>${L.oct_2026_runs.toLocaleString()}</strong> runs across <strong>${L.oct_2026_unique_apex.toLocaleString()}</strong> unique apex</span></li>
          </ul>
        </div>
      </div>
      <div>
        <div class="arch-origin-label" style="color:${C.violet};"><span class="dot" style="background:${C.violet};"></span>Origin B · External Disclosure &amp; Bounty Ledger</div>
        <div class="node-card tinted-violet">
          <div class="node-head">
            <h3 class="node-title">External Disclosure Families</h3>
            <span class="node-kpi" style="background:${C.violetSoft};color:${C.violet};border:1px solid ${C.violetBorder};">${L.external_families_total.toLocaleString()} family rows</span>
          </div>
          <ul class="node-list">
            <li><span>Contacted universe: <strong>${L.external_contacted_unique_apex.toLocaleString()}</strong> apex (${L.external_engaged_unique_apex.toLocaleString()} engaged + ${L.external_waiting_unique_apex.toLocaleString()} waiting)</span></li>
            <li><span>Pre-contact queue excluded: <strong>${L.external_stages.researching_contacts.toLocaleString()}</strong> researching rows</span></li>
            <li><span>Payout records: <strong>${L.bounties_total_records}</strong> awards (${L.bounties_unique_companies} firms, Gini ${d.handling.bounty_concentration.gini.toFixed(3)}) · <strong>${L.agreements_total_records}</strong> SOWs</span></li>
          </ul>
        </div>
      </div>
    </div>

    ${connTop}

    <div class="arch-grid-4">
      <div class="sub-card" style="border-top-color:${C.indigo};">
        <div class="node-head"><h4 class="sub-title">Nov 2026 Findings</h4><span class="mono" style="font-size:9px;font-weight:650;color:${C.indigo};">N=${L.nov_findings_audited.toLocaleString()}</span></div>
        <p class="sub-meta">Unbiased SRS primary frame · H/C endpoints · 5-fold CV (prespecified)</p>
      </div>
      <div class="sub-card" style="border-top-color:${C.teal};">
        <div class="node-head"><h4 class="sub-title">Oct 2026 OOD</h4><span class="mono" style="font-size:9px;font-weight:650;color:${C.teal};">N=${L.oct_ood_audited.toLocaleString()}</span></div>
        <p class="sub-meta">Disjoint SRS (0 overlap) · Equal-prob draw · Pooled <strong>N=${pooledN.toLocaleString()}</strong></p>
      </div>
      <div class="sub-card" style="border-top-color:${C.violet};">
        <div class="node-head"><h4 class="sub-title">IPW Handling</h4><span class="mono" style="font-size:9px;font-weight:650;color:${C.violet};">N=${L.handling_audited.toLocaleString()}</span></div>
        <p class="sub-meta">All ${L.handling_engaged_audited} engaged (w=1.0) + ${L.handling_waiting_audited.toLocaleString()} waiting (w=${L.ipw_waiting_weight.toFixed(2)}) → ${L.external_contacted_unique_apex.toLocaleString()}</p>
      </div>
      <div class="sub-card" style="border-top-color:${C.amber};">
        <div class="node-head"><h4 class="sub-title">Latency &amp; Manski</h4><span class="mono" style="font-size:9px;font-weight:650;color:${C.amber};">n=${L.handling_latency_observed}/${L.handling_engaged_missing_email_latency}</span></div>
        <p class="sub-meta">${L.handling_latency_observed} within-thread email medians · ${nonEmailPct}% non-email bounded</p>
      </div>
    </div>

    ${connMid}

    <div class="telemetry-band">
      <div class="node-head" style="margin-bottom:2px;">
        <h3 class="node-title">Unified Outcome-Blind Passive Telemetry Collector</h3>
        <span class="stat-pill" style="background:#FFFFFF;color:${C.ink};">N = ${L.passive_audited_total.toLocaleString()} Unique Apex · Zero Outcome Labels Passed</span>
      </div>
      <div class="telemetry-cols">
        <div class="tel-pillar">
          <h4>Trust Center &amp; SOC 2 Tiering</h4>
          <p>Homepage, security/trust links &amp; verified <span class="mono">trust.&lt;apex&gt;</span> CNAMEs (<strong>${L.onetrust_cookie_excluded_union}</strong> OneTrust cookie-banner hits excluded).</p>
        </div>
        <div class="tel-pillar">
          <h4>Non-Trust Surface Sprawl</h4>
          <p>Canary-checked DNS (<strong>${L.wildcards_union_total} wildcards</strong>; <strong>${L.wildcards_reclassified_union}</strong> reclassified to No SOC 2) + non-trust 24-sub count &amp; TXT SaaS.</p>
        </div>
        <div class="tel-pillar">
          <h4>HTTP/DNS Hygiene &amp; Disclosure</h4>
          <p>HSTS, CSP, XFO, XCTO, Referrer-Policy, DMARC, CAA, MX gateways, status pages, accessible <span class="mono">security.txt</span> &amp; VDP pages.</p>
        </div>
      </div>
    </div>

    <div class="timeline-box">
      <div class="timeline-head">
        <span>Chronological Measurement Timeline &amp; Retrospective Telemetry Disclosure</span>
        <span class="mono" style="font-size:8.8px;color:${C.ink3};">Jul 2026 → Dec 2026</span>
      </div>
      ${tlTrack}
      <div class="tl-grid">
        <div class="tl-step"><div class="tl-tag" style="color:${C.violet};">T1 · Jul–Nov 2026</div><div class="tl-desc">Multi-wave disclosure outreach (3,237 contacted; right-censored)</div></div>
        <div class="tl-step"><div class="tl-tag" style="color:${C.teal};">T2 · Oct 2026</div><div class="tl-desc">${L.oct_2026_runs.toLocaleString()} automated runs (disjoint OOD holdout frame)</div></div>
        <div class="tl-step"><div class="tl-tag" style="color:${C.indigo};">T3 · Nov 2026</div><div class="tl-desc">${L.nov_2026_runs.toLocaleString()} automated runs (primary findings frame)</div></div>
        <div class="tl-step"><div class="tl-tag" style="color:${C.amber};">T4 · Dec 3, 2026</div><div class="tl-desc">Retrospective outcome-blind passive HTTP &amp; DNS audit (${L.passive_audited_total.toLocaleString()})</div></div>
      </div>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml, extraCss });
}

// =============================================================================
// FIG 2: 4-Tier SOC 2 Findings Replication & Sanitized Platform Heterogeneity
// =============================================================================
function buildFig2() {
  const novT = d.findings_nov.tiers;
  const octT = d.findings_oct_ood.tiers;
  const poolT = d.findings_pooled.tiers;
  const poolMean = 100 * d.findings_pooled.overall_hc_rate;

  const tierNames = [
    ["No public", "SOC 2"],
    ["Generic SOC 2 /", "trust portal"],
    ["Marketing", "SOC 2 Type II"],
    ["Trust-center", "SOC 2 Type II"],
  ];
  const wA = 404, hA = 286;
  const mlA = 36, mrA = 10, mtA = 20, mbA = 50;
  const plotWA = wA - mlA - mrA;
  const plotHA = hA - mtA - mbA;
  const yA = d3.scaleLinear().domain([0, 90]).range([mtA + plotHA, mtA]);
  const xGroup = d3.scaleBand().domain([0, 1, 2, 3]).range([mlA, mlA + plotWA]).paddingInner(0.18).paddingOuter(0.08);
  const bw = xGroup.bandwidth() / 3 - 2;

  let svgA = [];
  [0, 20, 40, 60, 80].forEach((t) => {
    const gy = yA(t);
    svgA.push(`<line x1="${mlA}" y1="${gy}" x2="${wA - mrA}" y2="${gy}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgA.push(`<text x="${mlA - 7}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
  });
  svgA.push(`<line x1="${mlA}" y1="${yA(poolMean)}" x2="${wA - mrA}" y2="${yA(poolMean)}" stroke="${C.subtle}" stroke-width="1" stroke-dasharray="3,2.5" />`);
  svgA.push(svgPill(mlA + 4, mtA + 6, `Pooled mean ${poolMean.toFixed(1)}%`, { bg: C.surface, stroke: C.border, color: C.ink3, anchor: "start", fontSize: 8.2, mono: true }));

  const serA = [
    { data: novT, col: C.indigo, idx: 0 },
    { data: octT, col: C.amber, idx: 1 },
    { data: poolT, col: C.teal, idx: 2 },
  ];
  [0, 1, 2, 3].forEach((ti) => {
    const gx = xGroup(ti);
    serA.forEach(({ data, col, idx }) => {
      const r = data[ti];
      const val = 100 * r.hc_rate;
      const bx = gx + idx * (bw + 2);
      svgA.push(svgRoundedBarV(bx, yA(val), yA(0), bw, col, { r: 3, opacity: idx === 1 ? 0.82 : 0.92 }));
      const cx = bx + bw / 2;
      const hiClamped = Math.min(86, 100 * r.hc_ci95[1]);
      svgA.push(`<line x1="${cx}" y1="${yA(100 * r.hc_ci95[0])}" x2="${cx}" y2="${yA(hiClamped)}" stroke="${C.ink2}" stroke-width="1.2" stroke-linecap="round" />`);
      svgA.push(`<text x="${cx}" y="${Math.min(yA(hiClamped) - 4, yA(val) - 5)}" text-anchor="middle" font-size="7.7" font-weight="640" class="mono" fill="${col}">${val.toFixed(1)}</text>`);
    });
    const tx = gx + xGroup.bandwidth() / 2;
    svgA.push(`<text x="${tx}" y="${mtA + plotHA + 13}" text-anchor="middle" font-size="9.1" font-weight="${ti === 3 ? 650 : 520}" fill="${ti === 3 ? C.ink : C.ink2}">${tierNames[ti][0]}</text>`);
    svgA.push(`<text x="${tx}" y="${mtA + plotHA + 24}" text-anchor="middle" font-size="9.1" font-weight="${ti === 3 ? 650 : 520}" fill="${ti === 3 ? C.ink : C.ink2}">${tierNames[ti][1]}</text>`);
    svgA.push(`<text x="${tx}" y="${mtA + plotHA + 36}" text-anchor="middle" font-size="7.6" class="mono" fill="${C.muted}">${novT[ti].n}/${octT[ti].n}/${poolT[ti].n}</text>`);
  });
  svgA.push(`<text x="${mlA + plotWA / 2}" y="${hA - 2}" text-anchor="middle" class="ax-label">n shown as Nov / Oct / Pooled</text>`);

  // Panel B: Vendor Heterogeneity Forest Plot (distinct neutral/violet palette — ZERO wave-legend collision!)
  const labelMap = {
    other_named_vendors: "Other named (k≥5)",
    safebase: "SafeBase",
    vanta: "Vanta",
    no_trust_center: "No trust center",
    drata: "Drata",
    custom_self_hosted: "Custom / self-hosted",
  };
  const vShow = [...d.vendors_pooled].sort((a, b) => a.hc_rate - b.hc_rate);
  const wB = 408, hB = 286;
  const mlB = 122, mrB = 108, mtB = 24, mbB = 36;
  const plotWB = wB - mlB - mrB;
  const plotHB = hB - mtB - mbB;
  const rowHB = plotHB / vShow.length;
  const xB = d3.scaleLinear().domain([0, 72]).range([mlB, mlB + plotWB]);

  let svgB = [];
  // Explicit mini-legend inside Panel B so colors are 100% self-explanatory
  svgB.push(`<circle cx="${mlB + 6}" cy="10" r="3.5" fill="${C.violet}" /><text x="${mlB + 14}" y="13" font-size="8.2" fill="${C.ink2}">Named platform</text>`);
  svgB.push(`<circle cx="${mlB + 96}" cy="10" r="3.5" fill="${C.rose}" /><text x="${mlB + 104}" y="13" font-size="8.2" fill="${C.ink2}">Self-hosted</text>`);
  svgB.push(`<rect x="${mlB + 165}" y="6.5" width="7" height="7" transform="rotate(45 ${mlB + 168.5} 10)" fill="${C.slate}" /><text x="${mlB + 178}" y="13" font-size="8.2" fill="${C.ink2}">No TC</text>`);

  [0, 20, 40, 60].forEach((t) => {
    const gx = xB(t);
    svgB.push(`<line x1="${gx}" y1="${mtB}" x2="${gx}" y2="${mtB + plotHB}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${gx}" y="${mtB + plotHB + 15}" text-anchor="middle" class="tick-label">${t}%</text>`);
  });
  svgB.push(`<line x1="${xB(poolMean)}" y1="${mtB}" x2="${xB(poolMean)}" y2="${mtB + plotHB}" stroke="${C.subtle}" stroke-width="1" stroke-dasharray="3,2.5" />`);

  vShow.forEach((v, i) => {
    const cy = mtB + i * rowHB + rowHB / 2;
    const isRef = v.vendor === "no_trust_center";
    const isCustom = v.vendor === "custom_self_hosted";
    const col = isRef ? C.slate : isCustom ? C.rose : C.violet;
    if (isCustom || isRef) {
      svgB.push(`<rect x="0" y="${mtB + i * rowHB + 2}" width="${wB}" height="${rowHB - 4}" rx="4" fill="#FAFAFB" />`);
    }
    const val = 100 * v.hc_rate;
    const lo = 100 * v.hc_ci95[0];
    const hi = Math.min(71, 100 * v.hc_ci95[1]);
    svgB.push(svgCiPoint(xB(val), cy, xB(lo), xB(hi), col, { r: 4.1, shape: isRef ? "diamond" : "circle", capsuleH: 4.4 }));
    const bold = ["safebase", "vanta", "custom_self_hosted", "no_trust_center"].includes(v.vendor);
    svgB.push(`<text x="${mlB - 9}" y="${cy + 3.2}" text-anchor="end" font-size="9.5" font-weight="${bold ? 630 : 500}" fill="${bold ? C.ink : C.ink2}">${esc(labelMap[v.vendor] || v.vendor)}</text>`);
    svgB.push(`<text x="${wB - mrB + 8}" y="${cy + 3.1}" class="val-label" font-size="9.2" fill="${col}">${val.toFixed(1)}%</text>`);
    svgB.push(`<text x="${wB - mrB + 46}" y="${cy + 3.1}" class="mono" font-size="8.0" fill="${C.muted}">n=${v.n.toLocaleString()} · ${v.median_sub24_ex_trust.toFixed(0)}s</text>`);
  });
  svgB.push(`<text x="${mlB + plotWB / 2}" y="${hB - 2}" text-anchor="middle" class="ax-label">Pooled H/C Rate (%, 95% CI) · s = med non-trust subs</text>`);

  const ascVendor = d.ascertainment_check.blind_named_trust_vendor;
  const novT2 = novT[3];
  const poolT2 = poolT[3];
  const cust = d.vendors_pooled.find((v) => v.vendor === "custom_self_hosted");

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">FINDINGS AXIS · POOLED N = ${d.population_ledger.pooled_findings_audited.toLocaleString()} (SANITIZED FOR WILDCARD DNS &amp; ONETRUST)</div>
        <h2 class="fig-title">Attestation Tiers Across Waves and Trust-Platform Heterogeneity</h2>
        <p class="fig-subtitle">Modest November Type II contrast attenuates in October and pooled data; named compliance platforms sit below self-hosted pages</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>Nov (1,800)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Oct OOD (898)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>Pooled (2,698)</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">Four-Tier Findings Replication</h3></div>
          <span class="stat-pill" style="background:${C.indigoSoft};border-color:${C.indigoBorder};color:${C.indigo};">Nov ${novT2.delta_vs_none_pp.toFixed(1)} pp (q=${novT2.q_bh_vs_none.toFixed(3)})</span>
        </div>
        <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
        <div class="stat-strip">
          <span class="metric-chip">Pooled Type II: <strong>${poolT2.delta_vs_none_pp.toFixed(1)} pp</strong> (p=${poolT2.p_vs_none.toFixed(2)})</span>
          <span class="metric-chip">Oct OOD Type II: <strong>n=${octT[3].n}</strong> (+${octT[3].delta_vs_none_pp.toFixed(1)} pp)</span>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Trust-Platform Heterogeneity (k ≥ 5)</h3></div>
          <span class="stat-pill" style="background:${C.violetSoft};border-color:${C.violetBorder};color:${C.violet};">Named ${ascVendor.diff_pp.toFixed(1)} pp (q=${ascVendor.q_bh.toFixed(4)})</span>
        </div>
        <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
        <div class="stat-strip">
          <span class="metric-chip">Named platforms (n=${ascVendor.n_present}): <strong>${(100 * ascVendor.rate_present).toFixed(1)}%</strong></span>
          <span class="metric-chip">Self-hosted (n=${cust.n}): <strong>${(100 * cust.hc_rate).toFixed(1)}%</strong></span>
        </div>
      </div>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 3: Ascertainment Trap + Footprint 2x2 + Wave-Adjusted Gelbach Decomposition
// =============================================================================
function buildFig3() {
  const asc = d.ascertainment_check;
  const vdpFlip = (asc.ops_registry_vdp_note.diff_pp - asc.blind_public_vdp_or_bounty.diff_pp).toFixed(1);
  const itemsA = [
    { lbl: "Ops registry VDP note", sub: "Post-finding selected (all rows)", obj: asc.ops_registry_vdp_note, col: C.rose },
    { lbl: "Ops VDP (within registry)", sub: "Conditioned on registry entry", obj: asc.ops_registry_vdp_within_registry, col: C.amber },
    { lbl: "Blind VDP (ex sec.txt)", sub: "Standalone VDP page only", obj: asc.blind_public_vdp_ex_sectxt, col: C.slate },
    { lbl: "Blind public VDP / bounty", sub: "Outcome-blind public (all)", obj: asc.blind_public_vdp_or_bounty, col: C.indigo },
    { lbl: "Accessible security.txt", sub: "Outcome-blind public", obj: asc.blind_public_security_txt, col: C.emerald },
  ];
  const wA = 468, hA = 212;
  const mlA = 152, mrA = 64, mtA = 8, mbA = 30;
  const plotWA = wA - mlA - mrA;
  const plotHA = hA - mtA - mbA;
  const rowHA = plotHA / itemsA.length;
  const xA = d3.scaleLinear().domain([-30, 68]).range([mlA, mlA + plotWA]);

  let svgA = [];
  [-20, 0, 20, 40, 60].forEach((t) => {
    const gx = xA(t);
    svgA.push(`<line x1="${gx}" y1="${mtA}" x2="${gx}" y2="${mtA + plotHA}" stroke="${t === 0 ? C.ink3 : C.grid}" stroke-width="${t === 0 ? 1.15 : 1}" />`);
    svgA.push(`<text x="${gx}" y="${mtA + plotHA + 14}" text-anchor="middle" class="tick-label">${t > 0 ? `+${t}` : t}</text>`);
  });
  itemsA.forEach((it, i) => {
    const cy = mtA + i * rowHA + rowHA / 2;
    const v = it.obj.diff_pp;
    const ci = it.obj.ci95_pp;
    svgA.push(svgRoundedBarH(xA(0), xA(v), cy - 7.5, 15, it.col, { r: 3.5, opacity: 0.88 }));
    svgA.push(`<line x1="${xA(ci[0])}" y1="${cy}" x2="${xA(ci[1])}" y2="${cy}" stroke="${C.ink}" stroke-width="1.3" stroke-linecap="round" />`);
    svgA.push(`<text x="${mlA - 9}" y="${cy - 1}" text-anchor="end" font-size="9.3" font-weight="${i === 0 || i === 4 ? 630 : 520}" fill="${C.ink}">${esc(it.lbl)}</text>`);
    svgA.push(`<text x="${mlA - 9}" y="${cy + 9.2}" text-anchor="end" font-size="8.0" fill="${i === 0 ? C.rose : C.muted}">${esc(it.sub)}</text>`);
    svgA.push(`<text x="${wA - mrA + 8}" y="${cy + 3.2}" class="val-label" font-size="9.2" fill="${it.col}">${v >= 0 ? "+" : ""}${v.toFixed(1)} pp</text>`);
  });
  svgA.push(`<text x="${mlA + plotWA / 2}" y="${hA - 2}" text-anchor="middle" class="ax-label">High/Critical Difference (Present − Absent, pp)</text>`);

  // Panel B: 2x2 Non-Trust Footprint Interaction (with its own mini-legend inside Panel B!)
  const inter = d.interaction_2x2;
  const cells = inter.cells;
  const wB = 344, hB = 212;
  const mlB = 36, mrB = 12, mtB = 26, mbB = 38;
  const plotWB = wB - mlB - mrB;
  const plotHB = hB - mtB - mbB;
  const yB = d3.scaleLinear().domain([0, 64]).range([mtB + plotHB, mtB]);
  const xB = d3.scaleBand().domain([0, 1]).range([mlB, mlB + plotWB]).paddingInner(0.24).paddingOuter(0.14);
  const bwB = xB.bandwidth() / 2 - 3;

  const groupsB = [
    { name: `Compact (<${inter.threshold_subdomains_ex_trust} subs)`, no: cells.small_footprint__no_type2_tc, yes: cells.small_footprint__type2_tc },
    { name: `Large (≥${inter.threshold_subdomains_ex_trust} subs)`, no: cells.large_footprint__no_type2_tc, yes: cells.large_footprint__type2_tc },
  ];
  let svgB = [];
  // Dedicated mini-legend for Panel B only
  svgB.push(`<rect x="${mlB + 6}" y="5" width="9" height="9" rx="2" fill="${C.slate}" fill-opacity="0.78" /><text x="${mlB + 19}" y="13" font-size="8.4" fill="${C.ink2}">No Type II</text>`);
  svgB.push(`<rect x="${mlB + 90}" y="5" width="9" height="9" rx="2" fill="${C.teal}" fill-opacity="0.92" /><text x="${mlB + 103}" y="13" font-size="8.4" fill="${C.ink2}">Trust-Center Type II</text>`);

  [0, 20, 40, 60].forEach((t) => {
    const gy = yB(t);
    svgB.push(`<line x1="${mlB}" y1="${gy}" x2="${wB - mrB}" y2="${gy}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${mlB - 6}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
  });
  groupsB.forEach((g, i) => {
    const gx = xB(i);
    const vNo = 100 * g.no.hc_rate;
    const vYes = 100 * g.yes.hc_rate;
    svgB.push(svgRoundedBarV(gx, yB(vNo), yB(0), bwB, C.slate, { r: 3.5, opacity: 0.78 }));
    svgB.push(svgRoundedBarV(gx + bwB + 6, yB(vYes), yB(0), bwB, C.teal, { r: 3.5, opacity: 0.92 }));
    const cx1 = gx + bwB / 2, cx2 = gx + bwB + 6 + bwB / 2;
    svgB.push(`<line x1="${cx1}" y1="${yB(100 * g.no.hc_ci95[0])}" x2="${cx1}" y2="${yB(100 * g.no.hc_ci95[1])}" stroke="${C.ink2}" stroke-width="1.3" stroke-linecap="round" />`);
    svgB.push(`<line x1="${cx2}" y1="${yB(100 * g.yes.hc_ci95[0])}" x2="${cx2}" y2="${yB(100 * g.yes.hc_ci95[1])}" stroke="${C.ink2}" stroke-width="1.3" stroke-linecap="round" />`);
    svgB.push(`<text x="${cx1}" y="${yB(100 * g.no.hc_ci95[1]) - 5}" text-anchor="middle" class="val-label" font-size="9.0" fill="${C.ink3}">${vNo.toFixed(1)}%</text>`);
    svgB.push(`<text x="${cx2}" y="${yB(100 * g.yes.hc_ci95[1]) - 5}" text-anchor="middle" class="val-label" font-size="9.0" fill="${C.tealDark}">${vYes.toFixed(1)}%</text>`);
    const gap = vYes - vNo;
    svgB.push(svgPill((cx1 + cx2) / 2, mtB + 4, `${gap.toFixed(1)} pp`, { bg: i === 1 ? C.tealSoft : C.surface, stroke: i === 1 ? C.tealBorder : C.border, color: i === 1 ? C.tealDark : C.ink3, fontSize: 8.3, mono: true }));
    svgB.push(`<text x="${gx + xB.bandwidth() / 2}" y="${mtB + plotHB + 16}" text-anchor="middle" font-size="9.5" font-weight="600" fill="${C.ink}">${esc(g.name)}</text>`);
    svgB.push(`<text x="${gx + xB.bandwidth() / 2}" y="${mtB + plotHB + 28}" text-anchor="middle" font-size="8.0" class="mono" fill="${C.muted}">n=${g.no.n} vs ${g.yes.n}</text>`);
  });

  // Panel C: Wave-Adjusted Gelbach (2016) Omitted-Variable Decomposition (EXACT LPM M4 reconciliation)
  const gb = d.gelbach_findings;
  const bl = gb.blocks;
  const gRows = [
    { lbl: "Wave-adjusted baseline (Type II vs No SOC 2)", val: gb.beta_base_pp, ci: gb.beta_base_ci95_pp, col: C.ink2, kind: "total" },
    { lbl: "Non-trust sprawl (sub24 ex trust, nonprod, API, TXT, wild)", val: bl.surface_and_footprint.delta_pp, ci: bl.surface_and_footprint.ci95_pp, col: C.rose, kind: "med" },
    { lbl: "HTTP & DNS hygiene (reach, headers, DMARC, CAA, MX)", val: bl.http_dns_hygiene.delta_pp, ci: bl.http_dns_hygiene.ci95_pp, col: C.teal, kind: "med" },
    { lbl: "Disclosure readiness (security.txt & standalone VDP)", val: bl.disclosure_readiness.delta_pp, ci: bl.disclosure_readiness.ci95_pp, col: C.indigo, kind: "med" },
    { lbl: "Vendor & adjacent cert stack (named platform, ISO/HIPAA)", val: bl.vendor_and_cert_stack.delta_pp, ci: bl.vendor_and_cert_stack.ci95_pp, col: C.violet, kind: "med" },
    { lbl: "Residual Type II gap (= LPM M4 exact match)", val: gb.beta_full_pp, ci: gb.beta_full_ci95_pp, col: C.slate, kind: "total" },
  ];
  const wC = 816, hC = 196;
  const mlC = 336, mrC = 132, mtC = 8, mbC = 30;
  const plotWC = wC - mlC - mrC;
  const plotHC = hC - mtC - mbC;
  const rowHC = plotHC / gRows.length;
  const xC = d3.scaleLinear().domain([-16, 12]).range([mlC, mlC + plotWC]);

  let svgC = [];
  gRows.forEach((r, i) => {
    if (r.kind === "total" || i === 1) {
      svgC.push(`<rect x="0" y="${mtC + i * rowHC + 1}" width="${wC}" height="${rowHC - 2}" rx="4" fill="${i === 1 ? C.roseSoft : "#FAFAFB"}" />`);
    }
  });
  [-15, -10, -5, 0, 5, 10].forEach((t) => {
    const gx = xC(t);
    svgC.push(`<line x1="${gx}" y1="${mtC}" x2="${gx}" y2="${mtC + plotHC}" stroke="${t === 0 ? C.ink2 : C.grid}" stroke-width="${t === 0 ? 1.2 : 1}" />`);
    svgC.push(`<text x="${gx}" y="${mtC + plotHC + 14}" text-anchor="middle" class="tick-label">${t > 0 ? `+${t}` : t} pp</text>`);
  });
  gRows.forEach((r, i) => {
    const cy = mtC + i * rowHC + rowHC / 2;
    svgC.push(svgRoundedBarH(xC(0), xC(r.val), cy - 6.5, 13, r.col, { r: 3, opacity: 0.88 }));
    svgC.push(`<line x1="${xC(Math.max(-15.8, r.ci[0]))}" y1="${cy}" x2="${xC(Math.min(11.8, r.ci[1]))}" y2="${cy}" stroke="${C.ink}" stroke-width="1.3" stroke-linecap="round" />`);
    svgC.push(`<text x="${mlC - 10}" y="${cy + 3.2}" text-anchor="end" font-size="9.4" font-weight="${r.kind === "total" || i === 1 ? 630 : 500}" fill="${C.ink}">${esc(r.lbl)}</text>`);
    svgC.push(`<text x="${wC - mrC + 8}" y="${cy + 3.2}" class="val-label" font-size="9.2" fill="${r.col}">${r.val >= 0 ? "+" : ""}${r.val.toFixed(2)} pp</text>`);
    svgC.push(`<text x="${wC - mrC + 68}" y="${cy + 3.2}" class="mono" font-size="8.0" fill="${C.muted}">[${r.ci[0].toFixed(1)}, ${r.ci[1].toFixed(1)}]</text>`);
  });
  svgC.push(`<text x="${mlC + plotWC / 2}" y="${hC - 2}" text-anchor="middle" class="ax-label">Wave-Adjusted Gelbach (2016) Omitted-Variable Decomposition (pp, 500-rep Bootstrap 95% CI)</text>`);

  const intObj = inter.ols_interaction.interaction_large_x_type2;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">MECHANISMS &amp; COVARIATE DECOMPOSITION · POOLED N = ${asc.n_same_rows.toLocaleString()}</div>
        <h2 class="fig-title">Ascertainment Trap, Non-Trust Footprint Interaction, and Gelbach Decomposition</h2>
        <p class="fig-subtitle">Operational VDP notes invert by ${vdpFlip} pp vs blind VDP; non-trust sprawl (${bl.surface_and_footprint.delta_pp >= 0 ? "+" : ""}${bl.surface_and_footprint.delta_pp.toFixed(2)} pp) suppresses underlying hygiene and vendor correlates</p>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:1.28fr 0.94fr;gap:12px;margin-bottom:12px;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">Same-Row Ascertainment Trap</h3></div>
          <span class="stat-pill" style="background:${C.roseSoft};border-color:${C.roseBorder};color:${C.rose};">${vdpFlip} pp VDP flip</span>
        </div>
        <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Non-Trust Sprawl × Type II</h3></div>
          <span class="stat-pill">ΔΔ = ${intObj.pp.toFixed(1)} pp (p=${intObj.p.toFixed(2)})</span>
        </div>
        <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
      </div>
    </div>
    <div class="panel">
      <div class="panel-head">
        <div class="panel-title-wrap"><span class="panel-badge">C</span><h3 class="panel-title">Wave-Adjusted Gelbach (2016) Omitted-Variable Decomposition (N = ${gb.n.toLocaleString()})</h3></div>
        <span class="stat-pill" style="background:${C.roseSoft};border-color:${C.roseBorder};color:${C.rose};">Sprawl ${bl.surface_and_footprint.delta_pp >= 0 ? "+" : ""}${bl.surface_and_footprint.delta_pp.toFixed(2)} pp · Residual ${gb.beta_full_pp.toFixed(2)} pp</span>
      </div>
      <svg width="${wC}" height="${hC}" viewBox="0 0 ${wC} ${hC}">${svgC.join("")}</svg>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 4: IPW Handling Ladder + Empirical Email CDF + Support-Restricted Manski Bounds
// =============================================================================
function buildFig4() {
  const H = d.handling;
  const tiers = H.tiers;
  const st = H.security_txt_contrast.with_security_txt;
  const t2 = tiers[3];
  const t0 = tiers[0];

  // Panel A: IPW Engagement & Closure (no dashed line across unordered categories; single clean paint-order halo!)
  const labsA = [["No", "SOC 2"], ["Generic", "SOC 2"], ["Marketing", "Type II"], ["Trust-Ctr", "Type II"], ["Access.", "sec.txt"]];
  const eng = [...tiers.map((r) => 100 * r.ipw_engagement_rate), 100 * st.rate];
  const engCi = [...tiers.map((r) => r.ipw_engagement_ci95.map((v) => 100 * v)), st.ci95.map((v) => 100 * v)];
  const closed = [...tiers.map((r) => (r.ipw_closed_rate !== null ? 100 * r.ipw_closed_rate : null)), 100 * H.security_txt_contrast.with_security_txt_closed_rate];
  const colsA = [C.slate, C.indigo, C.amber, C.teal, C.emerald];

  const wA = 400, hA = 220;
  const mlA = 36, mrA = 10, mtA = 18, mbA = 36;
  const plotWA = wA - mlA - mrA;
  const plotHA = hA - mtA - mbA;
  const xA = d3.scaleBand().domain([0, 1, 2, 3, 4]).range([mlA, mlA + plotWA]).padding(0.28);
  const yA = d3.scaleLinear().domain([0, 68]).range([mtA + plotHA, mtA]);

  let svgA = [];
  [0, 20, 40, 60].forEach((t) => {
    const gy = yA(t);
    svgA.push(`<line x1="${mlA}" y1="${gy}" x2="${wA - mrA}" y2="${gy}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgA.push(`<text x="${mlA - 6}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
  });
  eng.forEach((v, i) => {
    const bx = xA(i), bw = xA.bandwidth(), cx = bx + bw / 2;
    svgA.push(svgRoundedBarV(bx, yA(v), yA(0), bw, colsA[i], { r: 4, opacity: 0.88 }));
    svgA.push(`<line x1="${cx}" y1="${yA(engCi[i][0])}" x2="${cx}" y2="${yA(engCi[i][1])}" stroke="${C.ink}" stroke-width="1.3" stroke-linecap="round" />`);
    svgA.push(`<text x="${cx}" y="${yA(engCi[i][1]) - 5}" text-anchor="middle" class="val-label" font-size="9.0" fill="${colsA[i]}">${v.toFixed(1)}%</text>`);
    svgA.push(`<text x="${cx}" y="${mtA + plotHA + 14}" text-anchor="middle" font-size="9.0" font-weight="550" fill="${C.ink2}">${labsA[i][0]}</text>`);
    svgA.push(`<text x="${cx}" y="${mtA + plotHA + 25}" text-anchor="middle" font-size="9.0" font-weight="550" fill="${C.ink2}">${labsA[i][1]}</text>`);
    if (closed[i] !== null) {
      const cy = yA(closed[i]);
      svgA.push(svgCiPoint(cx, cy, cx, cx, C.ink, { r: 3.8, shape: "diamond" }));
      svgA.push(`<text x="${cx}" y="${cy - 7}" text-anchor="middle" font-size="7.9" font-weight="650" class="mono" fill="${C.ink}" stroke="#FFFFFF" stroke-width="2.8" paint-order="stroke">${closed[i].toFixed(1)}%</text>`);
    }
  });

  // Panel B: Observed Email Reply Empirical CDF + Illustrative MAR Unconditional Curves
  const sc = H.speed_curves;
  const wB = 412, hB = 220;
  const mlB = 38, mrB = 14, mtB = 18, mbB = 36;
  const plotWB = wB - mlB - mrB;
  const plotHB = hB - mtB - mbB;
  const xB = d3.scaleLog().domain([1, 336]).range([mlB, mlB + plotWB]);
  const yB = d3.scaleLinear().domain([0, 102]).range([mtB + plotHB, mtB]);
  const xTicksB = [[1, "1h"], [4, "4h"], [12, "12h"], [24, "24h"], [72, "3d"], [168, "7d"], [336, "14d"]];

  let svgB = [];
  [0, 25, 50, 75, 100].forEach((t) => {
    const gy = yB(t);
    svgB.push(`<line x1="${mlB}" y1="${gy}" x2="${wB - mrB}" y2="${gy}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${mlB - 6}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
  });
  xTicksB.forEach(([h, lbl]) => {
    const gx = xB(h);
    svgB.push(`<line x1="${gx}" y1="${mtB}" x2="${gx}" y2="${mtB + plotHB}" stroke="${h === 24 ? C.amberBorder : C.grid}" stroke-width="${h === 24 ? 1.2 : 1}" ${h === 24 ? 'stroke-dasharray="3,2.5"' : ""} />`);
    svgB.push(`<text x="${gx}" y="${mtB + plotHB + 15}" text-anchor="middle" class="tick-label" style="${h === 24 ? `font-weight:650;fill:${C.amber};` : ""}">${lbl}</text>`);
  });
  svgB.push(svgPill(xB(24), mtB + 6, "24h mark", { bg: C.amberSoft, stroke: C.amberBorder, color: C.amber, fontSize: 8.1, mono: true }));

  const lineCond = d3.line().x((p) => xB(Math.max(1, p.hours))).y((p) => yB(100 * p.cond_cdf)).curve(d3.curveMonotoneX);
  const lineUnc = d3.line().x((p) => xB(Math.max(1, p.hours))).y((p) => yB(100 * p.ipw_uncond_cdf)).curve(d3.curveMonotoneX);

  const curves = [
    { key: "soc2_type2_scope_covered", col: C.teal },
    { key: "no_soc2", col: C.slate },
    { key: "soc2_generic_or_trust_only", col: C.indigo },
  ];
  curves.forEach(({ key, col }) => {
    const pts = sc[key].points;
    svgB.push(`<path d="${lineCond(pts)}" fill="none" stroke="${col}" stroke-width="2.1" stroke-linecap="round" />`);
    svgB.push(`<path d="${lineUnc(pts)}" fill="none" stroke="${col}" stroke-width="1.35" stroke-dasharray="4,3" opacity="0.82" />`);
    pts.forEach((p, idx) => {
      if (idx % 2 === 0 || idx === pts.length - 1) {
        svgB.push(`<circle cx="${xB(Math.max(1, p.hours)).toFixed(1)}" cy="${yB(100 * p.cond_cdf).toFixed(1)}" r="2.5" fill="${col}" stroke="#FFFFFF" stroke-width="1.1" />`);
      }
    });
  });
  svgB.push(`<text x="${mlB + plotWB / 2}" y="${hB - 2}" text-anchor="middle" class="ax-label">Within-Thread Median Latency (h, log) · Solid=Obs CDF, Dashed=MAR</text>`);

  // Panel C: Support-Restricted Manski Bounds ([0.5h, 720h]; x-axis 0..96h covers all bounds cleanly!)
  const mCols = [C.slate, C.indigo, C.amber, C.teal];
  const mTitles = ["No public SOC 2", "Generic SOC 2 / portal", "Marketing SOC 2 Type II", "Trust-center SOC 2 Type II"];
  const wC = 816, hC = 166;
  const mlC = 178, mrC = 176, mtC = 8, mbC = 32;
  const plotWC = wC - mlC - mrC;
  const plotHC = hC - mtC - mbC;
  const rowHC = plotHC / tiers.length;
  const maxBoundH = Math.max(96, Math.ceil(Math.max(...tiers.map((r) => r.manski_median_h_bounds[1])) / 12) * 12);
  const xC = d3.scaleLinear().domain([0, maxBoundH]).range([mlC, mlC + plotWC]);

  let svgC = [];
  [0, 12, 24, 48, 72, maxBoundH].forEach((t) => {
    const gx = xC(t);
    svgC.push(`<line x1="${gx}" y1="${mtC}" x2="${gx}" y2="${mtC + plotHC}" stroke="${t === 24 ? C.amberBorder : C.grid}" stroke-width="1" ${t === 24 ? 'stroke-dasharray="3,2.5"' : ""} />`);
    svgC.push(`<text x="${gx}" y="${mtC + plotHC + 15}" text-anchor="middle" class="tick-label">${t}h</text>`);
  });
  tiers.forEach((r, i) => {
    const cy = mtC + i * rowHC + rowHC / 2;
    const [mlo, mhi] = r.manski_median_h_bounds;
    const obs = r.median_latency_h;
    const [clo, chi] = r.median_latency_ci95_h;
    const col = mCols[i];
    if (i === 3) {
      svgC.push(`<rect x="0" y="${mtC + i * rowHC + 1}" width="${wC}" height="${rowHC - 2}" rx="5" fill="${C.tealSoft}" stroke="${C.tealBorder}" stroke-width="0.6" />`);
    }
    svgC.push(`<rect x="${xC(mlo).toFixed(1)}" y="${(cy - 8).toFixed(1)}" width="${Math.max(4, xC(Math.min(maxBoundH, mhi)) - xC(mlo)).toFixed(1)}" height="16" rx="5" fill="${col}" fill-opacity="0.16" stroke="${col}" stroke-opacity="0.55" stroke-width="1" stroke-dasharray="3,2" />`);
    svgC.push(svgCiPoint(xC(obs), cy, xC(clo), xC(Math.min(maxBoundH, chi)), col, { r: 4.4, capsuleH: 4.4 }));
    svgC.push(`<text x="${mlC - 10}" y="${cy - 1}" text-anchor="end" font-size="9.5" font-weight="${i === 3 ? 650 : 530}" fill="${C.ink}">${mTitles[i]}</text>`);
    svgC.push(`<text x="${mlC - 10}" y="${cy + 9.5}" text-anchor="end" font-size="8.1" fill="${C.muted}">${(100 * r.missing_lat_share_of_engaged).toFixed(1)}% non-email engaged</text>`);
    svgC.push(`<text x="${wC - mrC + 10}" y="${cy + 3.2}" class="val-label" font-size="9.1" fill="${col}">obs ${obs.toFixed(1)}h</text>`);
    svgC.push(`<text x="${wC - mrC + 74}" y="${cy + 3.2}" class="mono" font-size="8.2" fill="${C.muted}">[${mlo.toFixed(1)}h, ${mhi.toFixed(1)}h]</text>`);
  });
  svgC.push(`<text x="${mlC + plotWC / 2}" y="${hC - 2}" text-anchor="middle" class="ax-label">Within-Thread Median Reply Latency (h): Observed Median (Dot) vs Support-Restricted Manski Band [0.5h, 720h]</text>`);

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">DISCLOSURE HANDLING AXIS · N = ${d.population_ledger.handling_audited.toLocaleString()} AUDITED → ${d.population_ledger.external_contacted_unique_apex.toLocaleString()} CONTACTED</div>
        <h2 class="fig-title">Disclosure Intake, Empirical Email-Reply CDFs, and Manski Bounds</h2>
        <p class="fig-subtitle">Trust-center Type II shows higher intake (+${t2.delta_eng_pp.toFixed(1)} pp) and closure (${(100 * t2.ipw_closed_rate).toFixed(1)}% vs ${(100 * t0.ipw_closed_rate).toFixed(1)}%); overlapping Manski bands preclude speed claims</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.teal}"></span>Type II (${t2.median_latency_h.toFixed(1)}h)</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>Generic (${tiers[1].median_latency_h.toFixed(1)}h)</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.slate}"></span>No SOC 2 (${t0.median_latency_h.toFixed(1)}h)</span>
        <span class="legend-item"><span class="legend-swatch diamond" style="background:${C.ink}"></span>IPW Closed</span>
      </div>
    </div>
    <div class="grid-2" style="margin-bottom:12px;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">IPW Engagement &amp; Closure</h3></div>
          <span class="stat-pill" style="background:${C.tealSoft};border-color:${C.tealBorder};color:${C.tealDark};">+${t2.delta_eng_pp.toFixed(1)} pp (p=${t2.p_eng_vs_none.toFixed(4)})</span>
        </div>
        <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Observed Email-Reply CDFs</h3></div>
          <span class="stat-pill">Cond. p = ${t2.p_lat_vs_none.toFixed(2)}</span>
        </div>
        <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
      </div>
    </div>
    <div class="panel">
      <div class="panel-head">
        <div class="panel-title-wrap"><span class="panel-badge">C</span><h3 class="panel-title">Support-Restricted Manski Bounds ([0.5h, 720h]) Across ${d.population_ledger.handling_engaged_missing_email_latency} Non-Email Engaged Firms</h3></div>
        <span class="stat-pill" style="background:${C.amberSoft};border-color:${C.amberBorder};color:${C.amber};">Overlapping Identification Bands</span>
      </div>
      <svg width="${wC}" height="${hC}" viewBox="0 0 ${wC} ${hC}">${svgC.join("")}</svg>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 5: Prespecified 5-Fold CV & Bidirectional OOD Dot Plot + 10-Decile Calibration
// =============================================================================
function buildFig5() {
  const P = d.prediction_benchmark;
  const R = P.regimes;
  const DL = P.delong_tests;

  const models = [
    ["M0_reachability_only", "M0", "Reach."],
    ["M1_soc2_tiers_only", "M1", "SOC 2"],
    ["M2_plus_hygiene_sprawl", "M2", "+Hygiene"],
    ["M3_plus_disclosure_certs", "M3", "+sec.txt"],
    ["M4_full_gbdt_logit_stack", "M4", "Full Stack"],
  ];
  const regs = [
    ["R1_nov_5fold_cv", C.indigo, -19],
    ["R2_nov_to_oct_temporal_ood", C.teal, 0],
    ["R3_oct_to_nov_temporal_ood", C.amber, 19],
  ];

  // Panel A: Clean Dot + 95% Bootstrap CI Plot (NO truncated-bar distortion, NO chance-line collisions!)
  const wA = 414, hA = 278;
  const mlA = 42, mrA = 10, mtA = 16, mbA = 44;
  const plotWA = wA - mlA - mrA;
  const plotHA = hA - mtA - mbA;
  const xG = d3.scaleBand().domain([0, 1, 2, 3, 4]).range([mlA, mlA + plotWA]).paddingInner(0.14).paddingOuter(0.08);
  const yA = d3.scaleLinear().domain([0.44, 0.62]).range([mtA + plotHA, mtA]);

  let svgA = [];
  [0.45, 0.50, 0.55, 0.60].forEach((t) => {
    const gy = yA(t);
    svgA.push(`<line x1="${mlA}" y1="${gy}" x2="${wA - mrA}" y2="${gy}" stroke="${t === 0.5 ? C.rose : C.grid}" stroke-width="${t === 0.5 ? 1.15 : 1}" ${t === 0.5 ? 'stroke-dasharray="3.5,2.5"' : ""} />`);
    svgA.push(`<text x="${mlA - 6}" y="${gy + 3.2}" text-anchor="end" class="tick-label" style="${t === 0.5 ? `fill:${C.rose};font-weight:620;` : ""}">${t.toFixed(2)}</text>`);
  });
  svgA.push(svgPill(mlA + 4, mtA + 8, "Chance (AUC = 0.50) · Dots + 95% CIs", { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, anchor: "start", fontSize: 7.9, mono: true }));

  models.forEach(([mkey, mCode, mSub], mi) => {
    const cxCenter = xG(mi) + xG.bandwidth() / 2;
    regs.forEach(([rkey, col, dx]) => {
      const m = R[rkey][mkey];
      const cx = cxCenter + dx;
      const yPt = yA(m.roc_auc);
      const yLo = yA(Math.max(0.445, m.roc_auc_ci95[0]));
      const yHi = yA(Math.min(0.615, m.roc_auc_ci95[1]));
      svgA.push(`<line x1="${cx}" y1="${yLo}" x2="${cx}" y2="${yHi}" stroke="${col}" stroke-width="1.5" stroke-opacity="0.55" stroke-linecap="round" />`);
      svgA.push(`<circle cx="${cx}" cy="${yPt}" r="3.9" fill="${col}" stroke="#FFFFFF" stroke-width="1.4" />`);
      const lblY = m.roc_auc >= 0.525 ? yHi - 4 : yLo + 10;
      svgA.push(`<text x="${cx}" y="${lblY}" text-anchor="middle" font-size="7.3" font-weight="640" class="mono" fill="${col}">${m.roc_auc.toFixed(3).slice(1)}</text>`);
    });
    svgA.push(`<text x="${cxCenter}" y="${mtA + plotHA + 15}" text-anchor="middle" font-size="9.5" font-weight="650" fill="${C.ink}">${mCode}</text>`);
    svgA.push(`<text x="${cxCenter}" y="${mtA + plotHA + 27}" text-anchor="middle" font-size="8.4" fill="${C.muted}">${mSub}</text>`);
  });
  svgA.push(`<text x="${mlA + plotWA / 2}" y="${hA - 2}" text-anchor="middle" class="ax-label">Cumulative Passive Feature Ladder (ROC-AUC, 95% CI)</text>`);

  // Panel B: 10-Decile Calibration Across ALL 3 Regimes (Nov CV, Nov->Oct, Oct->Nov!)
  const calN = P.calibration_nov_cv;
  const calO = P.calibration_oct_ood;
  const calO2N = P.calibration_oct_to_nov_ood;
  const wB = 398, hB = 278;
  const mlB = 46, mrB = 14, mtB = 16, mbB = 44;
  const plotWB = wB - mlB - mrB;
  const plotHB = hB - mtB - mbB;
  const xB = d3.scaleLinear().domain([20, 68]).range([mlB, mlB + plotWB]);
  const yB = d3.scaleLinear().domain([16, 72]).range([mtB + plotHB, mtB]);

  let svgB = [];
  [20, 30, 40, 50, 60, 70].forEach((t) => {
    const gy = yB(t);
    svgB.push(`<line x1="${mlB}" y1="${gy}" x2="${wB - mrB}" y2="${gy}" stroke="${C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${mlB - 6}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
  });
  [25, 35, 45, 55, 65].forEach((t) => {
    const gx = xB(t);
    svgB.push(`<line x1="${gx}" y1="${mtB}" x2="${gx}" y2="${mtB + plotHB}" stroke="${C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${gx}" y="${mtB + plotHB + 15}" text-anchor="middle" class="tick-label">${t}%</text>`);
  });
  // Y-axis title
  svgB.push(`<text x="12" y="${mtB + plotHB / 2}" text-anchor="middle" transform="rotate(-90 12 ${mtB + plotHB / 2})" class="ax-label">Observed H/C Rate (%)</text>`);
  // 45° calibration diagonal with label
  svgB.push(`<line x1="${xB(20)}" y1="${yB(20)}" x2="${xB(68)}" y2="${yB(68)}" stroke="${C.subtle}" stroke-width="1.2" stroke-dasharray="4,3" />`);
  svgB.push(`<text x="${xB(62)}" y="${yB(64)}" text-anchor="end" font-size="7.8" fill="${C.muted}" font-style="italic">Perfect calibration</text>`);

  const lineCal = d3.line().x((b) => xB(100 * b.pred_mean)).y((b) => yB(100 * b.obs_rate));
  const areaCi = d3.area().x((b) => xB(100 * b.pred_mean)).y0((b) => yB(100 * b.obs_ci95[0])).y1((b) => yB(100 * b.obs_ci95[1]));
  svgB.push(`<path d="${areaCi(calN.deciles)}" fill="${C.indigo}" fill-opacity="0.11" />`);
  svgB.push(`<path d="${lineCal(calO.deciles)}" fill="none" stroke="${C.teal}" stroke-width="1.6" stroke-dasharray="4,3" />`);
  svgB.push(`<path d="${lineCal(calO2N.deciles)}" fill="none" stroke="${C.amber}" stroke-width="1.6" stroke-dasharray="2.5,2.5" />`);
  svgB.push(`<path d="${lineCal(calN.deciles)}" fill="none" stroke="${C.indigo}" stroke-width="2.2" />`);

  calO.deciles.forEach((b) => {
    svgB.push(`<circle cx="${xB(100 * b.pred_mean).toFixed(1)}" cy="${yB(100 * b.obs_rate).toFixed(1)}" r="2.6" fill="${C.teal}" stroke="#FFFFFF" stroke-width="1.1" />`);
  });
  calO2N.deciles.forEach((b) => {
    svgB.push(`<circle cx="${xB(100 * b.pred_mean).toFixed(1)}" cy="${yB(100 * b.obs_rate).toFixed(1)}" r="2.6" fill="${C.amber}" stroke="#FFFFFF" stroke-width="1.1" />`);
  });
  calN.deciles.forEach((b) => {
    svgB.push(`<circle cx="${xB(100 * b.pred_mean).toFixed(1)}" cy="${yB(100 * b.obs_rate).toFixed(1)}" r="3.7" fill="${C.indigo}" stroke="#FFFFFF" stroke-width="1.4" />`);
  });

  const d1 = calN.deciles[0], d10 = calN.deciles[calN.deciles.length - 1];
  svgB.push(svgPill(xB(100 * d1.pred_mean) + 28, yB(100 * d1.obs_rate) + 18, `Nov D1: ${(100 * d1.obs_rate).toFixed(1)}%`, { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 8.1, mono: true }));
  svgB.push(svgPill(xB(100 * d10.pred_mean) - 34, yB(100 * d10.obs_rate) - 16, `Nov D10: ${(100 * d10.obs_rate).toFixed(1)}%`, { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 8.1, mono: true }));
  svgB.push(svgPill(mlB + 6, mtB + 8, "Shaded band: Nov CV 95% Wilson CI", { bg: C.surface, stroke: C.border, color: C.ink3, anchor: "start", fontSize: 7.8 }));
  svgB.push(`<text x="${mlB + plotWB / 2}" y="${hB - 2}" text-anchor="middle" class="ax-label">Mean Predicted Risk (%, Deciles D1–D10)</text>`);

  const dlFwd = DL.ood_nov_forward_M1_vs_M4;
  const dlOod = DL.ood_oct_M1_vs_M4;
  const m4 = R.R1_nov_5fold_cv.M4_full_gbdt_logit_stack;
  const m4Oct = R.R2_nov_to_oct_temporal_ood.M4_full_gbdt_logit_stack;
  const m4Fwd = R.R3_oct_to_nov_temporal_ood.M4_full_gbdt_logit_stack;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">OUT-OF-SAMPLE PREDICTION · PRESPECIFIED 5-FOLD CV &amp; BIDIRECTIONAL OOD TRANSFER</div>
        <h2 class="fig-title">Discrimination Across Feature Ladders and 10-Decile Calibration</h2>
        <p class="fig-subtitle">SOC 2 tiers alone sit near chance; passive telemetry adds weak rank lift (~0.55 AUC) with negative uncalibrated OOD Brier skill</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>Nov 5-Fold CV</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>Nov→Oct OOD</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Oct→Nov OOD</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">ROC-AUC Ladder (M0–M4)</h3></div>
          <span class="stat-pill" style="background:${C.amberSoft};border-color:${C.amberBorder};color:${C.amber};">Oct→Nov p=${dlFwd.p.toFixed(4)}</span>
        </div>
        <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
        <div class="stat-strip">
          <span class="metric-chip">Oct→Nov M4 vs M1: <strong>+${dlFwd.diff.toFixed(3)}</strong></span>
          <span class="metric-chip">Nov→Oct: <strong>+${dlOod.diff.toFixed(3)}</strong> (p=${dlOod.p.toFixed(3)})</span>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">10-Decile Calibration (M4)</h3></div>
          <span class="stat-pill">Nov ECE=${calN.ece.toFixed(3)}</span>
        </div>
        <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
        <div class="stat-strip">
          <span class="metric-chip">CV BSS: <strong>${m4.brier_skill >= 0 ? "+" : ""}${m4.brier_skill.toFixed(3)}</strong></span>
          <span class="metric-chip">Nov→Oct BSS: <strong>${m4Oct.brier_skill.toFixed(3)}</strong></span>
          <span class="metric-chip">Oct→Nov BSS: <strong>${m4Fwd.brier_skill.toFixed(3)}</strong></span>
        </div>
      </div>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 6: Joint Posture Quadrant (CLIPPED CIs!) + Disclosure/Bounty Funnel + Lorenz
// =============================================================================
function buildFig6() {
  const jm = d.joint_matrix;
  const baseX = 100 * d.findings_pooled.overall_hc_rate;
  const baseY = 100 * d.handling.overall_ipw_engagement_rate;

  const wA = 816, hA = 250;
  const mlA = 54, mrA = 26, mtA = 14, mbA = 38;
  const plotWA = wA - mlA - mrA;
  const plotHA = hA - mtA - mbA;
  // Wide bounds [18..54] x [12..62] + explicit SVG clipPath so ZERO CI whiskers ever touch axis labels!
  const xA = d3.scaleLinear().domain([18, 54]).range([mlA, mlA + plotWA]);
  const yA = d3.scaleLinear().domain([12, 62]).range([mtA + plotHA, mtA]);

  let svgA = [];
  svgA.push(`<defs><clipPath id="quadClip"><rect x="${mlA}" y="${mtA}" width="${plotWA}" height="${plotHA}" /></clipPath></defs>`);
  // Shaded upper-left quadrant
  svgA.push(`<rect x="${mlA}" y="${mtA}" width="${xA(baseX) - mlA}" height="${yA(baseY) - mtA}" fill="${C.emeraldSoft}" fill-opacity="0.72" />`);
  [20, 25, 30, 35, 40, 45, 50].forEach((t) => {
    const gx = xA(t);
    svgA.push(`<line x1="${gx}" y1="${mtA}" x2="${gx}" y2="${mtA + plotHA}" stroke="${C.grid}" stroke-width="1" />`);
    svgA.push(`<text x="${gx}" y="${mtA + plotHA + 15}" text-anchor="middle" class="tick-label">${t}%</text>`);
  });
  [15, 25, 35, 45, 55].forEach((t) => {
    const gy = yA(t);
    svgA.push(`<line x1="${mlA}" y1="${gy}" x2="${wA - mrA}" y2="${gy}" stroke="${C.grid}" stroke-width="1" />`);
    svgA.push(`<text x="${mlA - 7}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
  });
  svgA.push(`<text x="14" y="${mtA + plotHA / 2}" text-anchor="middle" transform="rotate(-90 14 ${mtA + plotHA / 2})" class="ax-label">IPW Engagement (%)</text>`);
  // Reference lines with explicit labels
  svgA.push(`<line x1="${xA(baseX)}" y1="${mtA}" x2="${xA(baseX)}" y2="${mtA + plotHA}" stroke="${C.subtle}" stroke-width="1.15" stroke-dasharray="3.5,2.5" />`);
  svgA.push(`<line x1="${mlA}" y1="${yA(baseY)}" x2="${wA - mrA}" y2="${yA(baseY)}" stroke="${C.subtle}" stroke-width="1.15" stroke-dasharray="3.5,2.5" />`);
  svgA.push(`<text x="${xA(baseX) + 5}" y="${mtA + plotHA - 6}" font-size="7.8" class="mono" fill="${C.muted}">Pooled mean ${baseX.toFixed(1)}%</text>`);
  svgA.push(`<text x="${wA - mrA - 4}" y="${yA(baseY) - 5}" text-anchor="end" font-size="7.8" class="mono" fill="${C.muted}">Contacted mean ${baseY.toFixed(1)}%</text>`);
  svgA.push(svgPill(mlA + 10, mtA + 15, "UPPER-LEFT QUADRANT · Below-Mean Findings + Above-Mean Intake", { bg: "#FFFFFF", stroke: C.emeraldBorder, color: C.emerald, anchor: "start", fontSize: 8.5 }));

  const cfg = {
    "No public SOC 2": { lbl: "No SOC 2", col: C.rose, dx: 18, dy: 16, anchor: "start" },
    "Generic SOC 2 / trust portal": { lbl: "Generic SOC 2", col: C.amber, dx: 20, dy: 18, anchor: "start" },
    "Marketing SOC 2 Type II": { lbl: "Marketing Type II", col: "#B45309", dx: -16, dy: 14, anchor: "end" },
    "Trust-center SOC 2 Type II": { lbl: "Trust-Ctr Type II", col: C.teal, dx: 16, dy: -18, anchor: "start" },
    "Named trust platform": { lbl: "Named Platform", col: C.indigo, dx: -18, dy: 14, anchor: "end" },
    "Accessible security.txt": { lbl: "Accessible sec.txt", col: C.emerald, dx: -16, dy: 0, anchor: "end" },
    "ISO 27001 claimed": { lbl: "ISO 27001", col: C.violet, dx: 20, dy: -16, anchor: "start" },
    "Public VDP / bounty page": { lbl: "Public VDP/Bounty", col: C.ink2, dx: 16, dy: -18, anchor: "start" },
  };
  let ciLines = [];
  let ptNodes = [];
  jm.forEach((r) => {
    const c = cfg[r.group] || { lbl: r.group, col: C.ink, dx: 12, dy: -12, anchor: "start" };
    const px = xA(100 * r.hc_rate_pooled);
    const py = yA(100 * r.ipw_eng_rate);
    ciLines.push(`<line x1="${xA(100 * r.hc_ci95_pooled[0])}" y1="${py}" x2="${xA(100 * r.hc_ci95_pooled[1])}" y2="${py}" stroke="${c.col}" stroke-width="1.4" stroke-opacity="0.48" stroke-linecap="round" />`);
    ciLines.push(`<line x1="${px}" y1="${yA(100 * r.ipw_eng_ci95[0])}" x2="${px}" y2="${yA(100 * r.ipw_eng_ci95[1])}" stroke="${c.col}" stroke-width="1.4" stroke-opacity="0.48" stroke-linecap="round" />`);
    const lx = px + c.dx, ly = py + c.dy;
    ptNodes.push(`<line x1="${px}" y1="${py}" x2="${lx}" y2="${ly}" stroke="${c.col}" stroke-width="0.85" stroke-opacity="0.65" />`);
    ptNodes.push(`<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="4.6" fill="${c.col}" stroke="#FFFFFF" stroke-width="1.7" />`);
    ptNodes.push(svgPill(lx, ly, c.lbl, { bg: "#FFFFFF", stroke: C.border, color: c.col, anchor: c.anchor, fontSize: 8.4 }));
  });
  svgA.push(`<g clip-path="url(#quadClip)">${ciLines.join("")}</g>`);
  svgA.push(ptNodes.join(""));
  svgA.push(`<text x="${mlA + plotWA / 2}" y="${hA - 3}" text-anchor="middle" class="ax-label">Pooled High/Critical Finding Rate (%, lower = safer; 95% Wilson &amp; Taylor-Linearized CIs)</text>`);

  // Panel B: Closure & Bounty Funnel (with its own inline legend so ZERO collision with Panel A!)
  const fn = d.handling.funnel_collapsed;
  const wB = 414, hB = 208;
  const mlB = 34, mrB = 10, mtB = 24, mbB = 40;
  const plotWB = wB - mlB - mrB;
  const plotHB = hB - mtB - mbB;
  const xB = d3.scaleBand().domain([0, 1, 2]).range([mlB, mlB + plotWB]).paddingInner(0.22).paddingOuter(0.08);
  const bwB = xB.bandwidth() / 3 - 2;
  const yB = d3.scaleLinear().domain([0, 52]).range([mtB + plotHB, mtB]);
  const fnLabs = [
    ["No public SOC 2", `n=${fn[0].n_sample.toLocaleString()}`],
    ["Generic / Mkt", `n=${fn[1].n_sample.toLocaleString()}`],
    ["Trust-Ctr Type II", `n=${fn[2].n_sample.toLocaleString()}`],
  ];

  let svgB = [];
  svgB.push(`<rect x="${mlB + 4}" y="4" width="8" height="8" rx="2" fill="${C.indigo}" /><text x="${mlB + 16}" y="11.5" font-size="8.2" fill="${C.ink2}">Engaged</text>`);
  svgB.push(`<rect x="${mlB + 74}" y="4" width="8" height="8" rx="2" fill="${C.teal}" /><text x="${mlB + 86}" y="11.5" font-size="8.2" fill="${C.ink2}">Closed</text>`);
  svgB.push(`<rect x="${mlB + 134}" y="4" width="8" height="8" rx="2" fill="${C.amber}" /><text x="${mlB + 146}" y="11.5" font-size="8.2" fill="${C.ink2}">Bounty</text>`);

  [0, 15, 30, 45].forEach((t) => {
    const gy = yB(t);
    svgB.push(`<line x1="${mlB}" y1="${gy}" x2="${wB - mrB}" y2="${gy}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${mlB - 6}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
  });
  fn.forEach((r, i) => {
    const gx = xB(i);
    const vals = [
      [r.ipw_engaged_pct, C.indigo],
      [r.ipw_closed_pct, C.teal],
      [r.ipw_bounty_pct, C.amber],
    ];
    vals.forEach(([v, col], j) => {
      const bx = gx + j * (bwB + 2);
      svgB.push(svgRoundedBarV(bx, yB(v), yB(0), bwB, col, { r: 3, opacity: 0.9 }));
      svgB.push(`<text x="${bx + bwB / 2}" y="${yB(v) - 4}" text-anchor="middle" class="val-label" font-size="8.1" fill="${col}">${v.toFixed(1)}%</text>`);
    });
    const tx = gx + xB.bandwidth() / 2;
    svgB.push(`<text x="${tx}" y="${mtB + plotHB + 15}" text-anchor="middle" font-size="9.3" font-weight="600" fill="${C.ink}">${fnLabs[i][0]}</text>`);
    svgB.push(`<text x="${tx}" y="${mtB + plotHB + 27}" text-anchor="middle" font-size="8.2" class="mono" fill="${C.muted}">${fnLabs[i][1]}</text>`);
  });

  // Panel C: Per-Award Bounty Payout Concentration Lorenz Curve (with Y-axis title!)
  const bc = d.handling.bounty_concentration;
  const wC = 398, hC = 208;
  const mlC = 48, mrC = 14, mtC = 16, mbC = 38;
  const plotWC = wC - mlC - mrC;
  const plotHC = hC - mtC - mbC;
  const xC = d3.scaleLinear().domain([0, 100]).range([mlC, mlC + plotWC]);
  const yC = d3.scaleLinear().domain([0, 100]).range([mtC + plotHC, mtC]);

  let svgC = [];
  [0, 25, 50, 75, 100].forEach((t) => {
    svgC.push(`<line x1="${mlC}" y1="${yC(t)}" x2="${wC - mrC}" y2="${yC(t)}" stroke="${C.grid}" stroke-width="1" />`);
    svgC.push(`<text x="${mlC - 6}" y="${yC(t) + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
    svgC.push(`<line x1="${xC(t)}" y1="${mtC}" x2="${xC(t)}" y2="${mtC + plotHC}" stroke="${C.grid}" stroke-width="1" />`);
    svgC.push(`<text x="${xC(t)}" y="${mtC + plotHC + 15}" text-anchor="middle" class="tick-label">${t}%</text>`);
  });
  svgC.push(`<text x="12" y="${mtC + plotHC / 2}" text-anchor="middle" transform="rotate(-90 12 ${mtC + plotHC / 2})" class="ax-label">Cumulative Payout Share (%)</text>`);
  const lorArea = d3.area().x((p) => xC(p.cum_awards_pct)).y0((p) => yC(p.cum_awards_pct)).y1((p) => yC(p.cum_payout_pct)).curve(d3.curveMonotoneX);
  const lorLine = d3.line().x((p) => xC(p.cum_awards_pct)).y((p) => yC(p.cum_payout_pct)).curve(d3.curveMonotoneX);
  svgC.push(`<defs><linearGradient id="lorGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="${C.violet}" stop-opacity="0.22"/><stop offset="100%" stop-color="${C.violet}" stop-opacity="0.04"/></linearGradient></defs>`);
  svgC.push(`<line x1="${xC(0)}" y1="${yC(0)}" x2="${xC(100)}" y2="${yC(100)}" stroke="${C.subtle}" stroke-width="1.2" stroke-dasharray="4,3" />`);
  svgC.push(`<path d="${lorArea(bc.lorenz)}" fill="url(#lorGrad)" />`);
  svgC.push(`<path d="${lorLine(bc.lorenz)}" fill="none" stroke="${C.violet}" stroke-width="2.2" />`);
  bc.lorenz.forEach((p, idx) => {
    if (idx % 2 === 0 || idx === bc.lorenz.length - 1) {
      svgC.push(`<circle cx="${xC(p.cum_awards_pct).toFixed(1)}" cy="${yC(p.cum_payout_pct).toFixed(1)}" r="2.8" fill="${C.violet}" stroke="#FFFFFF" stroke-width="1.2" />`);
    }
  });
  svgC.push(svgPill(xC(65), yC(22), `Top 10% = ${bc.top10pct_share_pct.toFixed(1)}% vol`, { bg: C.violetSoft, stroke: C.violetBorder, color: C.violet, fontSize: 8.5, mono: true }));
  svgC.push(`<text x="${mlC + plotWC / 2}" y="${hC - 2}" text-anchor="middle" class="ax-label">Cumulative Share of Awards (%, smallest → largest)</text>`);

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">SYNTHESIS · JOINT FINDINGS × HANDLING MATRIX &amp; PAYOUT CONCENTRATION</div>
        <h2 class="fig-title">Both Axes Together: Posture Quadrant, Closure Funnel, and Bounty Lorenz Curve</h2>
        <p class="fig-subtitle">Accessible security.txt and named platforms separate cleanly on both axes; Trust-center Type II separates primarily on intake</p>
      </div>
    </div>
    <div class="panel" style="margin-bottom:12px;">
      <div class="panel-head">
        <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">Joint Posture Quadrant: Pooled Findings vs IPW Engagement (95% CIs)</h3></div>
        <span class="stat-pill" style="background:${C.emeraldSoft};border-color:${C.emeraldBorder};color:${C.emerald};">8 Posture Groups</span>
      </div>
      <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Disclosure → Closure → Bounty Funnel</h3></div>
          <span class="stat-pill">k ≥ 5</span>
        </div>
        <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">C</span><h3 class="panel-title">Per-Award Bounty Concentration (n=${bc.n_bounties})</h3></div>
          <span class="stat-pill" style="background:${C.violetSoft};border-color:${C.violetBorder};color:${C.violet};">Gini = ${bc.gini.toFixed(3)}</span>
        </div>
        <svg width="${wC}" height="${hC}" viewBox="0 0 ${wC} ${hC}">${svgC.join("")}</svg>
      </div>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

const specs = [
  { stem: "fig_v2_1_population_and_timing", html: buildFig1() },
  { stem: "fig_v2_2_attestation_and_vendors", html: buildFig2() },
  { stem: "fig_v2_3_ascertainment_interaction_gelbach", html: buildFig3() },
  { stem: "fig_v2_4_handling_survival_and_manski", html: buildFig4() },
  { stem: "fig_v2_5_nested_prediction_calibration", html: buildFig5() },
  { stem: "fig_v2_6_joint_quadrant_and_bounty_funnel", html: buildFig6() },
];

const isAnon = process.env.ANONYMOUS === "1";
const outDir = isAnon ? path.join(TMP, "anon-out") : path.join(PAPER, "figures");
fs.mkdirSync(outDir, { recursive: true });
const activeSpecs = isAnon ? [specs[0]] : specs;
const manifest = [];
for (const s of activeSpecs) {
  const stemName = isAnon ? `${s.stem}_anon` : s.stem;
  const hp = path.join(TMP, `${stemName}.html`);
  fs.writeFileSync(hp, s.html, "utf8");
  manifest.push({ html: hp, out_stem: path.join(outDir, stemName) });
}
const manPath = path.join(TMP, isAnon ? "manifest-anon.json" : "manifest.json");
fs.writeFileSync(manPath, JSON.stringify(manifest, null, 2));
console.log(`Generated ${activeSpecs.length} modern D3 figure HTML specs for SOC 2 -> ${manPath}`);
