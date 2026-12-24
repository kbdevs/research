#!/usr/bin/env bun
/**
 * Modern Emil-Kowalski / D3 v7 vector figures for Paper #2 (Adversarial-Audit Remediated):
 * "Comparing Industries in Automated Web Security Assessments"
 *
 * Generates self-contained HTML specs in viz/.tmp/industry/ and writes a manifest
 * for headless Chrome lossless vector PDF + 3x Retina PNG export.
 */
import fs from "node:fs";
import path from "node:path";
import * as d3 from "d3";
import { C, esc, wrapFigureHtml, svgPill, svgCiPoint } from "./design-system.mjs";

const REPO = path.resolve(import.meta.dir, "..");
const PAPER = path.join(REPO, "papers/industry-web-vulnerabilities");
const TMP = path.join(import.meta.dir, ".tmp/industry");
fs.mkdirSync(TMP, { recursive: true });

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(PAPER, rel), "utf8"));

// =============================================================================
// FIG 1: Industry by Cohort (10 economic verticals, Lead 2h vs Enterprise 3.5h)
// =============================================================================
function buildIndustryByCohort() {
  const rates = readJson("data/study_results_final.json").q1_yield;
  const lead = [...rates.lead_vertical.rows].sort((a, b) => b.hc_rate - a.hc_rate);
  const entMap = Object.fromEntries(rates.fortune_vertical.rows.map((r) => [r.key, r]));

  const W = 784;
  const ml = 195, mr = 104, mt = 14, mb = 38;
  const rowH = 34;
  const plotW = W - ml - mr;
  const plotH = lead.length * rowH;
  const H = mt + plotH + mb;

  const x = d3.scaleLinear().domain([0, 100]).range([ml, ml + plotW]);
  const ticks = [0, 20, 40, 60, 80, 100];

  const leadMean = 44.0;
  const entMean = 47.4;

  let svgParts = [];
  lead.forEach((_, i) => {
    if (i % 2 === 0) {
      svgParts.push(`<rect x="0" y="${mt + i * rowH}" width="${W}" height="${rowH}" rx="4" fill="#FAFAFB" />`);
    }
  });
  ticks.forEach((t) => {
    const gx = x(t);
    svgParts.push(`<line x1="${gx}" y1="${mt}" x2="${gx}" y2="${mt + plotH}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgParts.push(`<text x="${gx}" y="${mt + plotH + 17}" text-anchor="middle" class="tick-label">${t}%</text>`);
  });

  svgParts.push(`<line x1="${x(leadMean)}" y1="${mt - 4}" x2="${x(leadMean)}" y2="${mt + plotH}" stroke="${C.indigo}" stroke-width="1" stroke-dasharray="2.5,2.5" opacity="0.55" />`);
  svgParts.push(`<line x1="${x(entMean)}" y1="${mt - 4}" x2="${x(entMean)}" y2="${mt + plotH}" stroke="${C.amber}" stroke-width="1" stroke-dasharray="2.5,2.5" opacity="0.55" />`);

  lead.forEach((r, i) => {
    const e = entMap[r.key];
    const cy = mt + i * rowH + rowH / 2;
    const cyL = cy - 5.5;
    const cyE = cy + 5.5;

    const xL = x(r.hc_rate * 100);
    const xE = x(e.hc_rate * 100);
    svgParts.push(`<line x1="${xL}" y1="${cyL}" x2="${xE}" y2="${cyE}" stroke="${C.border}" stroke-width="1.2" />`);

    svgParts.push(svgCiPoint(xL, cyL, x(r.hc_ci[0] * 100), x(r.hc_ci[1] * 100), C.indigo, { r: 4.1, shape: "circle", capsuleH: 4.2 }));
    svgParts.push(svgCiPoint(xE, cyE, x(e.hc_ci[0] * 100), x(e.hc_ci[1] * 100), C.amber, { r: 4.1, shape: "diamond", capsuleH: 4.2 }));

    const isHighlight = r.key === "real_estate_hospitality" || r.key === "finance";
    svgParts.push(`<text x="${ml - 12}" y="${cy + 3.5}" text-anchor="end" class="cat-label" style="font-weight:${isHighlight ? 640 : 510}; fill:${isHighlight ? C.ink : C.ink2};">${esc(r.label)}</text>`);

    svgParts.push(`<text x="${W - mr + 12}" y="${cyL + 3.2}" class="val-label" fill="${C.indigo}">${(r.hc_rate * 100).toFixed(1)}%</text>`);
    svgParts.push(`<text x="${W - mr + 52}" y="${cyL + 3.2}" class="mono" font-size="8.6" fill="${C.muted}">n=${r.n.toLocaleString()}</text>`);
    svgParts.push(`<text x="${W - mr + 12}" y="${cyE + 3.2}" class="val-label" fill="${C.amber}">${(e.hc_rate * 100).toFixed(1)}%</text>`);
    svgParts.push(`<text x="${W - mr + 52}" y="${cyE + 3.2}" class="mono" font-size="8.6" fill="${C.muted}">n=${e.n.toLocaleString()}</text>`);
  });

  svgParts.push(`<text x="${ml + plotW / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">Completed assessments reporting at least one High or Critical finding (%, 95% Wilson CI)</text>`);

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">COHORT YIELD BY ECONOMIC VERTICAL · N = 5,617 CLASSIFIED</div>
        <h2 class="fig-title">Reported High or Critical Yield Across Ten Industries</h2>
        <p class="fig-subtitle">Sorted by two-hour Lead yield; dashed guides mark full-cohort means (44.0% Lead, 47.4% Enterprise)</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>Lead · 2h (n=4,451)</span>
        <span class="legend-item"><span class="legend-swatch diamond" style="background:${C.amber}"></span>Enterprise · 3.5h (n=1,166)</span>
      </div>
    </div>
    <svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${svgParts.join("")}</svg>
    <div class="stat-strip">
      <span class="metric-chip">Lead–Enterprise rank corr: <strong>ρ = 0.35</strong> (p = 0.33)</span>
      <span class="metric-chip">RE&amp;H vs Finance: <strong>+21.5 pp Lead</strong> · <strong>+14.7 pp Ent</strong></span>
      <span class="metric-chip">Cramér’s V (vertical): <strong>0.134</strong> (NAICS 0.094)</span>
    </div>
  `;
  return wrapFigureHtml({ width: 820, bodyHtml });
}

// =============================================================================
// FIG 2: Outcome-Blind Standardization vs Post-Outcome Collider & Audit Stages
// =============================================================================
function buildPairedSectorGap() {
  const paired = readJson("v4_definitive/paired_sector_results.json");
  const study = readJson("data/study_results_final.json");
  const sectors = study.q1_yield.lead_vertical.rows;
  const rates = Object.fromEntries(sectors.map((r) => [r.key, r.hc_rate]));
  const diff = (r) => 100 * (r.real_estate_hospitality - r.finance);
  const dstd = study.q2_confounding.direct_standardization_lead;
  const bxh = dstd.hc_blind_archetype_headers.re_minus_finance;
  const bxa = dstd.hc_blind_arch_x_access.re_minus_finance;
  const stdReport = diff(paired.frame_standardized_report_rates);
  const pchg = paired.paired_change;
  const diffEst = stdReport + pchg.gap_pp;
  const diffSe = (pchg.conditional_ci95_pp[1] - pchg.gap_pp) / 1.96;

  const rows = [
    { group: "Pre-outcome / frame", label: "Unadjusted Lead cohort", sub: "All classified: 274 RE&H vs 1,224 Finance", val: diff(rates), ci: null, color: C.indigo, shape: "circle" },
    { group: "Pre-outcome / frame", label: "Blind archetype × HTTP headers", sub: "Pre-assessment only (9 shared strata, 86% wt)", val: bxh.gap_pp, ci: bxh.ci_pp, color: C.teal, shape: "circle" },
    { group: "Pre-outcome / frame", label: "Blind archetype × achieved access", sub: "Outcome-blind surface (8 strata, 89% wt)", val: bxa.gap_pp, ci: bxa.ci_pp, color: C.teal, shape: "circle" },
    { group: "Post-outcome collider", label: "Report surface × access (collider)", sub: "3 post-outcome overlap cells (n = 840; 60% match)", val: stdReport, ci: null, color: C.violet, shape: "diamond" },
    { group: "Audited packets", label: "Audit subsample: original reports", sub: "40 matched packets (ratio estimator)", val: paired.report.gap_pp, ci: paired.report.conditional_ci95_pp, color: C.amber, shape: "square" },
    { group: "Audited packets", label: "Audit subsample: model-adjudicated", sub: "40 matched packets (ratio estimator)", val: paired.supported.gap_pp, ci: paired.supported.conditional_ci95_pp, color: C.rose, shape: "square" },
    { group: "Audited packets", label: "Difference estimator (frame + Δ)", sub: "Full overlap (+12.5) + paired shift (+9.6 pp)", val: diffEst, ci: [diffEst - 1.96 * diffSe, diffEst + 1.96 * diffSe], color: C.rose, shape: "square" },
  ];

  const W = 784;
  const ml = 238, mr = 114, mt = 14, mb = 38;
  const rowH = 38;
  const gap1 = 16, gap2 = 16;
  const plotW = W - ml - mr;
  const plotH = rows.length * rowH + gap1 + gap2;
  const H = mt + plotH + mb;

  const x = d3.scaleLinear().domain([-20, 48]).range([ml, ml + plotW]);
  const ticks = [-20, -10, 0, 10, 20, 30, 40];

  const yOf = (i) => mt + i * rowH + (i >= 3 ? gap1 : 0) + (i >= 4 ? gap2 : 0) + rowH / 2;

  let svgParts = [];
  svgParts.push(`<rect x="${ml}" y="${mt}" width="${x(0) - ml}" height="${plotH}" fill="#FAFAFB" />`);
  ticks.forEach((t) => {
    const gx = x(t);
    const isZero = t === 0;
    svgParts.push(`<line x1="${gx}" y1="${mt}" x2="${gx}" y2="${mt + plotH}" stroke="${isZero ? C.ink3 : C.grid}" stroke-width="${isZero ? 1.2 : 1}" ${isZero ? 'stroke-dasharray="3,2.5"' : ""} />`);
    svgParts.push(`<text x="${gx}" y="${mt + plotH + 17}" text-anchor="middle" class="tick-label" style="${isZero ? `font-weight:650;fill:${C.ink2};` : ""}">${t > 0 ? `+${t}` : t}</text>`);
  });

  // Divider 1: Outcome-blind vs Post-outcome collider
  const div1 = mt + 3 * rowH + gap1 / 2;
  svgParts.push(`<line x1="0" y1="${div1}" x2="${W}" y2="${div1}" stroke="${C.violetBorder}" stroke-width="1" stroke-dasharray="3,3" />`);
  svgParts.push(svgPill(ml + plotW - 4, div1, "POST-OUTCOME REPORT-DERIVED SURFACE (COLLIDER WARNING)", { bg: C.violetSoft, stroke: C.violetBorder, color: C.violet, anchor: "end", fontSize: 8.0 }));

  // Divider 2: Full overlap vs 40-packet audit subsample
  const div2 = mt + 4 * rowH + gap1 + gap2 / 2;
  svgParts.push(`<line x1="0" y1="${div2}" x2="${W}" y2="${div2}" stroke="${C.border}" stroke-width="1" stroke-dasharray="3,3" />`);
  svgParts.push(svgPill(ml + plotW - 4, div2, "BLINDED MODEL ARCHIVE AUDIT SUBSAMPLE (n = 40)", { bg: C.white, stroke: C.border, color: C.muted, anchor: "end", fontSize: 8.0 }));

  rows.forEach((r, i) => {
    const cy = yOf(i);
    const px = x(r.val);
    const x0 = x(0);
    if (!r.ci) {
      svgParts.push(`<line x1="${x0}" y1="${cy}" x2="${px}" y2="${cy}" stroke="${r.color}" stroke-width="2.2" stroke-opacity="0.28" stroke-linecap="round" />`);
      svgParts.push(svgCiPoint(px, cy, px, px, r.color, { r: 4.8, shape: r.shape }));
    } else {
      svgParts.push(svgCiPoint(px, cy, x(r.ci[0]), x(r.ci[1]), r.color, { r: 4.8, shape: r.shape, capsuleH: 5.4 }));
    }
    svgParts.push(`<text x="${ml - 12}" y="${cy - 2}" text-anchor="end" class="cat-label" style="font-weight:610;fill:${C.ink};">${esc(r.label)}</text>`);
    svgParts.push(`<text x="${ml - 12}" y="${cy + 10}" text-anchor="end" font-size="8.7" fill="${C.muted}">${esc(r.sub)}</text>`);

    const valStr = `${r.val >= 0 ? "+" : ""}${r.val.toFixed(1)} pp`;
    svgParts.push(`<text x="${W - mr + 12}" y="${cy - (r.ci ? 2 : -3.5)}" class="val-label" font-size="10.0" fill="${r.color}">${valStr}</text>`);
    if (r.ci) {
      svgParts.push(`<text x="${W - mr + 12}" y="${cy + 10}" class="mono" font-size="8.4" fill="${C.muted}">[${r.ci[0].toFixed(1)}, ${r.ci[1].toFixed(1)}]</text>`);
    }
  });

  svgParts.push(`<text x="${ml + plotW / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">Real Estate &amp; Hospitality minus Finance &amp; Insurance High/Critical yield (percentage points, 95% CI)</text>`);

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">SECTOR CONTRAST DECOMPOSITION · TWO-HOUR LEAD COHORT</div>
        <h2 class="fig-title">Outcome-Blind Standardization, Post-Outcome Conditioning, and Archive Audit</h2>
        <p class="fig-subtitle">Outcome-blind standardization preserves +18.2 pp; post-outcome surface conditioning drops to +12.5 pp; 40-packet audit intervals remain wide</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>Raw</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.teal}"></span>Blind Std.</span>
        <span class="legend-item"><span class="legend-swatch diamond" style="background:${C.violet}"></span>Collider</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Audit Orig.</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Adjudicated</span>
      </div>
    </div>
    <svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${svgParts.join("")}</svg>
  `;
  return wrapFigureHtml({ width: 820, bodyHtml });
}

// =============================================================================
// FIG 3: Reviewer Sensitivity (240-packet blinded model archive audit)
// =============================================================================
function buildReviewerComparison() {
  const s = readJson("v4_definitive/reviewer_sensitivity.json");
  const orig = s.original_rate * 100;
  const rows = [
    { label: "Original report rate", sub: "Unreviewed operational reports (N = 4,488)", val: orig, ci: null, color: C.slate, shape: "diamond" },
    { label: "Blinded LLM Reviewer A", sub: "Independent archive reading (240 packets)", val: s.reviewer_a.estimate * 100, ci: s.reviewer_a.ci95_linearized.map((v) => v * 100), color: C.indigo, shape: "circle" },
    { label: "Blinded LLM Reviewer B", sub: "Independent archive reading (240 packets)", val: s.reviewer_b.estimate * 100, ci: s.reviewer_b.ci95_linearized.map((v) => v * 100), color: C.amber, shape: "circle" },
    { label: "Model-adjudicated consensus", sub: "Third-model tie-break (19/21 → Rev. B)", val: s.adjudicated.estimate * 100, ci: s.adjudicated.ci95_linearized.map((v) => v * 100), color: C.teal, shape: "square" },
  ];

  const W = 784;
  const ml = 232, mr = 114, mt = 14, mb = 36;
  const rowH = 42;
  const plotW = W - ml - mr;
  const plotH = rows.length * rowH;
  const H = mt + plotH + mb;

  const x = d3.scaleLinear().domain([28, 48]).range([ml, ml + plotW]);
  const ticks = [30, 34, 38, 42, 46];

  let svgParts = [];
  rows.forEach((_, i) => {
    if (i === 3) {
      svgParts.push(`<rect x="0" y="${mt + i * rowH + 2}" width="${W}" height="${rowH - 4}" rx="6" fill="${C.tealSoft}" stroke="${C.tealBorder}" stroke-width="0.7" />`);
    }
  });
  ticks.forEach((t) => {
    const gx = x(t);
    svgParts.push(`<line x1="${gx}" y1="${mt}" x2="${gx}" y2="${mt + plotH}" stroke="${C.grid}" stroke-width="1" />`);
    svgParts.push(`<text x="${gx}" y="${mt + plotH + 16}" text-anchor="middle" class="tick-label">${t}%</text>`);
  });

  svgParts.push(`<line x1="${x(orig)}" y1="${mt - 4}" x2="${x(orig)}" y2="${mt + plotH}" stroke="${C.slate}" stroke-width="1.2" stroke-dasharray="3,2.5" />`);

  const yA = mt + 1 * rowH + rowH / 2;
  const yB = mt + 2 * rowH + rowH / 2;
  svgParts.push(`<line x1="${x(rows[2].val)}" y1="${(yA + yB) / 2}" x2="${x(rows[1].val)}" y2="${(yA + yB) / 2}" stroke="${C.rose}" stroke-width="1.3" stroke-dasharray="2,2" />`);
  svgParts.push(svgPill((x(rows[1].val) + x(rows[2].val)) / 2, (yA + yB) / 2, "Δ = 7.1 pp", { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, fontSize: 8.6, mono: true }));

  rows.forEach((r, i) => {
    const cy = mt + i * rowH + rowH / 2;
    const px = x(r.val);
    if (r.ci) {
      svgParts.push(svgCiPoint(px, cy, x(r.ci[0]), x(r.ci[1]), r.color, { r: 5.0, shape: r.shape, capsuleH: 6.0 }));
    } else {
      svgParts.push(svgCiPoint(px, cy, px, px, r.color, { r: 5.0, shape: r.shape }));
    }
    svgParts.push(`<text x="${ml - 14}" y="${cy - 2}" text-anchor="end" class="cat-label" style="font-weight:${i === 3 ? 680 : 600}; fill:${C.ink};">${esc(r.label)}</text>`);
    svgParts.push(`<text x="${ml - 14}" y="${cy + 10.5}" text-anchor="end" font-size="9.1" fill="${C.muted}">${esc(r.sub)}</text>`);

    svgParts.push(`<text x="${W - mr + 14}" y="${cy - (r.ci ? 2 : -3.5)}" class="val-label" font-size="10.4" fill="${r.color}">${r.val.toFixed(1)}%</text>`);
    if (r.ci) {
      svgParts.push(`<text x="${W - mr + 14}" y="${cy + 10.5}" class="mono" font-size="8.6" fill="${C.muted}">[${r.ci[0].toFixed(1)}, ${r.ci[1].toFixed(1)}]</text>`);
    }
  });

  svgParts.push(`<text x="${ml + plotW / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">Estimated Lead-Cohort High or Critical Rate (%, 95% stratum-FPC Taylor-linearized CI)</text>`);

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">BLINDED MODEL ARCHIVE AUDIT · 240 STRATIFIED EVIDENCE PACKETS</div>
        <h2 class="fig-title">Reviewer Sensitivity and Model-Adjudicated Severity Adjustment</h2>
        <p class="fig-subtitle">Both blinded LLM reviewers lower yield below 44.0%, but disagree on 21/240 packets (no human calibration yet)</p>
      </div>
      <div class="stat-pill" style="background:${C.roseSoft};border-color:${C.roseBorder};color:${C.rose};">A − B = +7.1 pp [4.0, 10.1]</div>
    </div>
    <svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${svgParts.join("")}</svg>
  `;
  return wrapFigureHtml({ width: 820, bodyHtml });
}

// =============================================================================
// FIG 4: 2D Business Description Semantic Map (Masked at n_eff >= 60, clean!)
// =============================================================================
function buildBusinessDescriptionMap() {
  const emb = readJson("v2_extensions/embedding_landscape_results.json");
  const hm = emb.umap_heatmap;
  const ny = hm.density_grid.length;
  const nx = hm.density_grid[0].length;
  const xEdges = hm.x_edges;
  const yEdges = hm.y_edges;
  const rawMask = hm.valid_mask;
  const neff = hm.n_eff_grid;
  const dens = hm.density_grid;
  const hc = hm.high_crit_grid;

  // Enforce strict n_eff >= 60 floor to eliminate sparse crawl-artifact boundary peaks!
  const MIN_NEFF_DISPLAY = 60.0;
  const mask = Array.from({ length: ny }, (_, iy) =>
    Array.from({ length: nx }, (_, ix) => Boolean(rawMask[iy][ix] && neff[iy][ix] != null && neff[iy][ix] >= MIN_NEFF_DISPLAY))
  );

  const panelW = 368;
  const panelH = 298;
  const pad = 12;

  const xScale = d3.scaleLinear().domain([xEdges[0], xEdges[nx]]).range([pad, panelW - pad]);
  const yScale = d3.scaleLinear().domain([yEdges[0], yEdges[ny]]).range([panelH - pad, pad]);

  // Perceptually uniform monotonic sequential ramp (YlOrRd-inspired, colorblind-safe, no rainbow!)
  const yieldInterp = d3.interpolateRgbBasis(["#FEFCE8", "#FDE68A", "#F59E0B", "#EA580C", "#B91C1C", "#5C0A15"]);
  const yieldColor = (v) => yieldInterp(Math.max(0, Math.min(1, (v - 15) / 50)));

  let cellsA = [];
  const cw = (panelW - 2 * pad) / nx;
  const ch = (panelH - 2 * pad) / ny;
  for (let iy = 0; iy < ny; iy++) {
    for (let ix = 0; ix < nx; ix++) {
      if (!mask[iy][ix]) continue;
      const valPct = hc[iy][ix] * 100;
      const rx = pad + ix * cw;
      const ry = panelH - pad - (iy + 1) * ch;
      cellsA.push(`<rect x="${rx.toFixed(2)}" y="${ry.toFixed(2)}" width="${(cw + 0.45).toFixed(2)}" height="${(ch + 0.45).toFixed(2)}" fill="${yieldColor(valPct)}" />`);
    }
  }

  // Smooth density contours (using rawMask so Panel B shows the full density including crawl-artifact lobe!)
  const flatDens = new Float64Array(nx * ny);
  const flatMask60 = new Float64Array(nx * ny);
  let maxD = 0;
  for (let iy = 0; iy < ny; iy++) {
    for (let ix = 0; ix < nx; ix++) {
      const mRaw = rawMask[iy][ix] ? 1 : 0;
      const v = mRaw ? dens[iy][ix] : 0;
      if (v > maxD) maxD = v;
      flatDens[(ny - 1 - iy) * nx + ix] = v;
      flatMask60[(ny - 1 - iy) * nx + ix] = mask[iy][ix] ? 1 : 0;
    }
  }
  const levels = d3.range(1, 10).map((k) => (maxD * k) / 10);
  const contours = d3.contours().size([nx, ny]).thresholds(levels)(flatDens);
  const outerContour60 = d3.contours().size([nx, ny]).thresholds([0.5])(flatMask60);
  const pathGen = d3.geoPath(
    d3.geoTransform({
      point(gx, gy) {
        this.stream.point(pad + (gx / nx) * (panelW - 2 * pad), pad + (gy / ny) * (panelH - 2 * pad));
      },
    })
  );
  const smoothClipPath = outerContour60.map((c) => pathGen(c)).join(" ");

  const densColor = d3.scaleSequential(d3.interpolateRgbBasis(["#F1F5F9", "#DBEAFE", "#93C5FD", "#3B82F6", "#1D4ED8"])).domain([0, maxD]);
  const contourPathsB = contours
    .map((c) => `<path d="${pathGen(c)}" fill="${densColor(c.value)}" fill-opacity="0.88" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="0.6" />`)
    .join("");

  // Subtle white density contour hairlines on Panel A (explicitly documented in caption!)
  const contourOutlineA = contours
    .filter((_, idx) => idx % 2 === 1)
    .map((c) => `<path d="${pathGen(c)}" fill="none" stroke="#FFFFFF" stroke-opacity="0.52" stroke-width="0.7" />`)
    .join("");

  // Annotate key semantic niches + crawl-artifact lobe on Panel B (zero overlap, 100% inside panel)
  const clustById = Object.fromEntries(emb.micro_clusters.clusters.map((c) => [c.cluster_id, c]));
  const cents = hm.coarse_vertical_umap_centroids;
  const pins = [
    { x: clustById[11].umap_centroid[0], y: clustById[11].umap_centroid[1], label: "JS/CSS Artifacts (n=266)", dx: 6, dy: -22, anchor: "middle", color: C.slate, bg: "#F4F4F5" },
    { x: clustById[6].umap_centroid[0], y: clustById[6].umap_centroid[1], label: "VC Firms (17%)", dx: 10, dy: -22, anchor: "start", color: C.indigo, bg: "#FFFFFF" },
    { x: clustById[18].umap_centroid[0], y: clustById[18].umap_centroid[1], label: "Public REITs (40%)", dx: -8, dy: 20, anchor: "end", color: C.teal, bg: "#FFFFFF" },
    { x: cents.finance.median_x, y: cents.finance.median_y, label: `Finance Med. (${(cents.finance.high_crit_rate * 100).toFixed(0)}%)`, dx: -16, dy: 24, anchor: "middle", color: C.indigo, bg: "#FFFFFF" },
    { x: clustById[17].umap_centroid[0], y: clustById[17].umap_centroid[1], label: "PropTech SaaS (58%)", dx: 4, dy: 26, anchor: "middle", color: C.amber, bg: "#FFFFFF" },
    { x: clustById[22].umap_centroid[0], y: clustById[22].umap_centroid[1], label: "EdTech (62%)", dx: -10, dy: -20, anchor: "end", color: C.rose, bg: "#FFFFFF" },
  ];
  let pinSvg = [];
  for (const p of pins) {
    const px = xScale(p.x);
    const py = yScale(p.y);
    const lx = px + p.dx;
    const ly = py + p.dy;
    pinSvg.push(`<line x1="${px.toFixed(1)}" y1="${py.toFixed(1)}" x2="${lx.toFixed(1)}" y2="${ly.toFixed(1)}" stroke="${C.ink2}" stroke-width="0.9" />`);
    pinSvg.push(`<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="4.0" fill="${p.color}" stroke="#FFFFFF" stroke-width="1.6" />`);
    pinSvg.push(svgPill(lx, ly, p.label, { bg: p.bg, stroke: C.border, color: C.ink, anchor: p.anchor, fontSize: 8.1 }));
  }

  const barStops = [0, 0.25, 0.5, 0.75, 1]
    .map((t) => `<stop offset="${t * 100}%" stop-color="${yieldInterp(t)}" />`)
    .join("");

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">SEMANTIC EMBEDDING LANDSCAPE · BGE-SMALL 384-D UMAP · N = 5,660</div>
        <h2 class="fig-title">Local Vulnerability Yield and Micro-Niche Density Across Business Descriptions</h2>
        <p class="fig-subtitle">Within-vertical Moran’s I = 0.0265 (p = 0.001 on 384-d vectors); 27 clean semantic clusters span 16.5% (VC) to 61.6% (EdTech)</p>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
          <div class="panel-head">
          <div class="panel-title-wrap">
            <span class="panel-badge">A</span>
            <h3 class="panel-title">Smoothed H/C Yield (%)</h3>
          </div>
          <span class="stat-pill">BW = ${hm.bandwidth} · n_eff ≥ 60</span>
        </div>
        <svg width="${panelW}" height="${panelH}" viewBox="0 0 ${panelW} ${panelH}">
          <defs>
            <linearGradient id="yieldGrad">${barStops}</linearGradient>
            <clipPath id="smoothMask"><path d="${smoothClipPath}" /></clipPath>
          </defs>
          <rect x="0" y="0" width="${panelW}" height="${panelH}" rx="7" fill="#FAFAFB" stroke="${C.grid}" stroke-width="1" />
          <g clip-path="url(#smoothMask)">${cellsA.join("")}</g>
          <path d="${smoothClipPath}" fill="none" stroke="${C.border}" stroke-width="0.9" />
          <g clip-path="url(#smoothMask)">${contourOutlineA}</g>
          <g transform="translate(14, ${panelH - 30})">
            <rect x="-4" y="-5" width="154" height="24" rx="5" fill="#FFFFFF" fill-opacity="0.95" stroke="${C.border}" stroke-width="0.7" />
            <rect x="2" y="1" width="142" height="6.5" rx="3" fill="url(#yieldGrad)" />
            <text x="2" y="16" font-size="8.1" class="mono" fill="${C.ink3}">≤15%</text>
            <text x="73" y="16" text-anchor="middle" font-size="8.1" class="mono" fill="${C.ink3}">40%</text>
            <text x="144" y="16" text-anchor="end" font-size="8.1" class="mono" fill="${C.ink3}">≥65%</text>
          </g>
        </svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap">
            <span class="panel-badge">B</span>
            <h3 class="panel-title">Density &amp; Key Micro-Niches</h3>
          </div>
          <span class="stat-pill">27 Niches + 3 Artifacts</span>
        </div>
        <svg width="${panelW}" height="${panelH}" viewBox="0 0 ${panelW} ${panelH}">
          <rect x="0" y="0" width="${panelW}" height="${panelH}" rx="7" fill="#FAFAFB" stroke="${C.grid}" stroke-width="1" />
          ${contourPathsB}
          ${pinSvg.join("")}
        </svg>
      </div>
    </div>
  `;
  return wrapFigureHtml({ width: 820, bodyHtml });
}

const specs = [
  { stem: "industry-by-cohort", html: buildIndustryByCohort() },
  { stem: "paired-sector-gap", html: buildPairedSectorGap() },
  { stem: "reviewer-comparison", html: buildReviewerComparison() },
  { stem: "business-description-map", html: buildBusinessDescriptionMap() },
];

const manifest = [];
for (const s of specs) {
  const hp = path.join(TMP, `${s.stem}.html`);
  fs.writeFileSync(hp, s.html, "utf8");
  manifest.push({ html: hp, out_stem: path.join(PAPER, "figures", s.stem) });
}
const manPath = path.join(TMP, "manifest.json");
fs.writeFileSync(manPath, JSON.stringify(manifest, null, 2));
console.log(`Generated ${specs.length} modern D3 figure HTML specs -> ${manPath}`);
