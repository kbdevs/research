#!/usr/bin/env bun
/**
 * Modern Emil-Kowalski / D3 v7 vector figures for Paper #3 (Adversarial-Audit Remediated):
 * "Can Patient Reviews Predict New Uses for Existing Drugs? A Temporal Benchmark Across
 * 397,223 Deduplicated Multi-Platform Medication Reviews"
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
const PAPER = path.join(REPO, "papers/drug-repurposing");
const TMP = path.join(import.meta.dir, ".tmp/drug");
fs.mkdirSync(TMP, { recursive: true });

const d = JSON.parse(
  fs.readFileSync(path.join(PAPER, "v2_flagship/v2_canonical_results.json"), "utf8")
);

// =============================================================================
// FIG 1: Multi-Platform Corpus Architecture & 2000-2026 Review Volume Timeline
// =============================================================================
function buildFig1() {
  const A = d.corpus_audit;
  const S = d.benchmark_and_ml.summary;
  const yc = A.yearly_coverage;

  const extraCss = `
    .arch-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .arch-grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
    .stage-lbl {
      font-size: 9.2px; font-weight: 680; letter-spacing: 0.07em; text-transform: uppercase;
      display: flex; align-items: center; gap: 6px; margin-bottom: 6px;
    }
    .dot { width: 7px; height: 7px; border-radius: 99px; display: inline-block; flex-shrink: 0; }
    .node-card {
      background: #FFFFFF; border: 1px solid ${C.border}; border-radius: 9px;
      padding: 10px 12px; box-shadow: 0 1px 2px rgba(9,9,11,0.03);
    }
    .node-card.tinted-indigo { background: linear-gradient(180deg, #F8FAFF 0%, #FFFFFF 100%); border-color: ${C.indigoBorder}; }
    .node-card.tinted-violet { background: linear-gradient(180deg, #FAF8FF 0%, #FFFFFF 100%); border-color: ${C.violetBorder}; }
    .node-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 5px; }
    .node-title { font-size: 11.2px; font-weight: 650; letter-spacing: -0.015em; color: ${C.ink}; margin: 0; }
    .node-kpi {
      font-family: 'JetBrains Mono', monospace; font-size: 9.2px; font-weight: 650;
      padding: 2px 6px; border-radius: 5px; white-space: nowrap;
    }
    .node-list { margin: 0; padding: 0; list-style: none; font-size: 9.4px; color: ${C.ink3}; line-height: 1.42; }
    .node-list li { display: flex; gap: 5px; }
    .node-list li::before { content: "·"; font-weight: 800; color: ${C.subtle}; }
    .sub-card {
      background: #FFFFFF; border: 1px solid ${C.border}; border-radius: 8px; padding: 8px 10px;
      border-top-width: 2.5px;
    }
    .sub-title { font-size: 10.2px; font-weight: 650; color: ${C.ink}; margin: 0 0 3px 0; }
    .sub-meta { font-size: 8.9px; color: ${C.ink3}; line-height: 1.38; margin: 0; }
    .guarantee {
      margin: 10px 0 12px 0; padding: 8px 12px; border-radius: 8px;
      background: #FAFAFB; border: 1px solid ${C.border};
      font-size: 9.2px; color: ${C.ink2}; line-height: 1.42;
      display: flex; align-items: center; gap: 10px;
    }
    .g-tag {
      font-family: 'JetBrains Mono', monospace; font-size: 8.4px; font-weight: 700;
      padding: 3px 7px; border-radius: 5px; background: ${C.ink}; color: #FFFFFF;
      white-space: nowrap; letter-spacing: 0.04em;
    }
  `;

  const connSvg = `<svg width="816" height="22" viewBox="0 0 816 22">
    <defs>
      <marker id="ar-r" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.rose}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
      <marker id="ar-t" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.teal}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
      <marker id="ar-v" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.violet}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
      <marker id="ar-a" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.amber}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
      <marker id="ar-k" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M1,1.5 L6.5,4 L1,6.5" fill="none" stroke="${C.ink2}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></marker>
    </defs>
    <path d="M164,0 C164,11 98,9 98,19" fill="none" stroke="${C.rose}" stroke-width="1.35" marker-end="url(#ar-r)" />
    <path d="M240,0 C240,11 306,9 306,19" fill="none" stroke="${C.teal}" stroke-width="1.35" marker-end="url(#ar-t)" />
    <path d="M576,0 C576,11 510,9 510,19" fill="none" stroke="${C.violet}" stroke-width="1.35" marker-end="url(#ar-v)" />
    <path d="M652,0 C652,11 718,9 718,19" fill="none" stroke="${C.amber}" stroke-width="1.35" marker-end="url(#ar-a)" />
    <line x1="352" y1="11" x2="464" y2="11" stroke="${C.ink2}" stroke-width="1.3" marker-end="url(#ar-k)" />
    ${svgPill(408, 11, "t < FDA & Non-Tgt", { bg: "#FFFFFF", stroke: C.ink2, color: C.ink, fontSize: 8.1, mono: true })}
  </svg>`;

  const wB = 816, hB = 204;
  const mlB = 42, mrB = 14, mtB = 30, mbB = 34;
  const plotWB = wB - mlB - mrB;
  const plotHB = hB - mtB - mbB;
  const yrs = yc.map((r) => r.year);
  const maxTot = Math.ceil(Math.max(...yc.map((r) => r.total)) / 1000 / 10) * 10 + 5;
  const xB = d3.scaleBand().domain(yrs).range([mlB, mlB + plotWB]).padding(0.22);
  const yB = d3.scaleLinear().domain([0, maxTot]).range([mtB + plotHB, mtB]);

  let svgB = [];
  yB.ticks(4).forEach((t) => {
    const gy = yB(t);
    svgB.push(`<line x1="${mlB}" y1="${gy}" x2="${wB - mrB}" y2="${gy}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${mlB - 7}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t}k</text>`);
  });
  yc.forEach((r) => {
    const bx = xB(r.year), bw = xB.bandwidth();
    const vDc = r.drugs_com / 1000;
    const vWm = r.webmd / 1000;
    const vEr = r.erowid / 1000;
    if (vDc > 0) svgB.push(`<rect x="${bx.toFixed(1)}" y="${yB(vDc).toFixed(1)}" width="${bw.toFixed(1)}" height="${(yB(0) - yB(vDc)).toFixed(1)}" fill="${C.indigo}" fill-opacity="0.88" rx="1.5" />`);
    if (vWm > 0) svgB.push(`<rect x="${bx.toFixed(1)}" y="${yB(vDc + vWm).toFixed(1)}" width="${bw.toFixed(1)}" height="${(yB(vDc) - yB(vDc + vWm)).toFixed(1)}" fill="${C.teal}" fill-opacity="0.88" rx="1.5" />`);
    if (vEr > 0) svgB.push(`<rect x="${bx.toFixed(1)}" y="${yB(vDc + vWm + vEr).toFixed(1)}" width="${bw.toFixed(1)}" height="${(yB(vDc + vWm) - yB(vDc + vWm + vEr)).toFixed(1)}" fill="${C.amber}" fill-opacity="0.86" rx="1.5" />`);
    if (r.year % 2 === 0) {
      svgB.push(`<text x="${bx + bw / 2}" y="${mtB + plotHB + 14}" text-anchor="middle" class="tick-label">${r.year}</text>`);
    }
  });
  const milestones = [
    { yr: 2012, lbl: "Topamax→Qsymia '12", col: C.indigo, py: mtB - 12, anchor: "end", dx: -4 },
    { yr: 2014, lbl: "Victoza / Wellbutrin '14", col: C.violet, py: mtB - 12, anchor: "middle", dx: 0 },
    { yr: 2021, lbl: "Ozempic→Wegovy '21", col: C.rose, py: mtB - 12, anchor: "end", dx: -4 },
    { yr: 2023, lbl: "Mounjaro→Zepbound '23", col: C.amber, py: mtB - 12, anchor: "start", dx: 4 },
  ];
  milestones.forEach((m) => {
    const mx = xB(m.yr) + xB.bandwidth() / 2;
    svgB.push(`<line x1="${mx}" y1="${mtB}" x2="${mx}" y2="${mtB + plotHB}" stroke="${m.col}" stroke-width="1.15" stroke-dasharray="3,2.5" opacity="0.8" />`);
    svgB.push(svgPill(mx + m.dx, m.py, m.lbl, { bg: "#FFFFFF", stroke: m.col, color: m.col, anchor: m.anchor, fontSize: 7.6 }));
  });
  svgB.push(`<text x="${mlB + plotWB / 2}" y="${hB - 2}" text-anchor="middle" class="ax-label">Review Calendar Year (Clean deduplicated volume; Drugs.com archive tapers after 2023)</text>`);

  const nDropTot = A.raw_rows - A.clean_rows;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">UNIFIED TWO-STAGE DEDUPLICATION &amp; TEMPORAL BENCHMARK · ${A.raw_rows.toLocaleString()} RAW → ${A.clean_rows.toLocaleString()} CLEAN</div>
        <h2 class="fig-title">Multi-Platform Curation Architecture and Chronological Coverage</h2>
        <p class="fig-subtitle">Two-stage header-stripped deduplication (${A.post_dedup_rows.toLocaleString()} unique bodies) paired with ${S.n_pos_total} historical FDA expansions</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>Drugs.com</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>WebMD</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Erowid</span>
      </div>
    </div>

    <div class="panel" style="margin-bottom:10px;">
      <div class="panel-head">
        <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">Corpus Curation Pipeline and Temporal Benchmark Design</h3></div>
        <span class="stat-pill">0 Duplicate ≥120-Char Bodies</span>
      </div>
      <div class="arch-grid-2">
        <div>
          <div class="stage-lbl" style="color:${C.indigo};"><span class="dot" style="background:${C.indigo};"></span>Stage 1 · Multi-Platform Corpus Audit</div>
          <div class="node-card tinted-indigo">
            <div class="node-head"><h3 class="node-title">Raw Patient Review Archive</h3><span class="node-kpi" style="background:${C.indigoSoft};color:${C.indigo};border:1px solid ${C.indigoBorder};">${A.raw_rows.toLocaleString()} rows</span></div>
            <ul class="node-list">
              <li><span>Drugs.com (2007–2026): clinical conditions, 0–10 ratings &amp; narratives</span></li>
              <li><span>WebMD (2007–2024): independent external replication platform</span></li>
              <li><span>Erowid (2000–2014): retained in provenance only (excluded clinically)</span></li>
              <li><span>Earliest-date sort prevents post-cutoff mirrors displacing history</span></li>
            </ul>
          </div>
        </div>
        <div>
          <div class="stage-lbl" style="color:${C.violet};"><span class="dot" style="background:${C.violet};"></span>Stage 2 · Historical Expansion Benchmark</div>
          <div class="node-card tinted-violet">
            <div class="node-head"><h3 class="node-title">30 Historical FDA Expansions</h3><span class="node-kpi" style="background:${C.violetSoft};color:${C.violet};border:1px solid ${C.violetBorder};">${S.n_total_pairs} pairs</span></div>
            <ul class="node-list">
              <li><span><strong>21 Perceptible</strong> expansions (19 sNDAs/sBLAs + 11 new/combo NDAs)</span></li>
              <li><span><strong>9 Organ / CV / Renal</strong> falsification endpoints (7 silent MACE/CKD + 2 HF)</span></li>
              <li><span><strong>${S.n_neg_total}</strong> matched in-class controls across <strong>${S.n_unique_drugs_in_benchmark}</strong> unique active moieties</span></li>
              <li><span>Anchored to primary-source <strong>Phase-3</strong> and <strong>FDA approval</strong> dates</span></li>
            </ul>
          </div>
        </div>
      </div>

      ${connSvg}

      <div class="arch-grid-4">
        <div class="sub-card" style="border-top-color:${C.rose};">
          <div class="node-head"><h4 class="sub-title">Dedup &amp; Chrome</h4><span class="mono" style="font-size:8.6px;color:${C.rose};font-weight:650;">−${nDropTot.toLocaleString()}</span></div>
          <p class="sub-meta">−${A.stage1_same_drug_dups_removed.toLocaleString()} S1 · −${A.stage2_cross_drug_dups_removed.toLocaleString()} S2 · −${A.boilerplate_removed.toLocaleString()} chrome · −${A.prelaunch_anomalies_removed} pre-launch</p>
        </div>
        <div class="sub-card" style="border-top-color:${C.teal};">
          <div class="node-head"><h4 class="sub-title">Clean Corpus</h4><span class="mono" style="font-size:8.6px;color:${C.teal};font-weight:650;">${A.clean_rows.toLocaleString()}</span></div>
          <p class="sub-meta">DC ${(A.source_counts.drugs_com / 1000).toFixed(1)}k · WM ${(A.source_counts.webmd / 1000).toFixed(1)}k · ER ${(A.source_counts.erowid / 1000).toFixed(1)}k · ${A.unique_canonical_drugs.toLocaleString()} drugs</p>
        </div>
        <div class="sub-card" style="border-top-color:${C.indigo};">
          <div class="node-head"><h4 class="sub-title">Leak-Free Stack</h4><span class="mono" style="font-size:8.6px;color:${C.indigo};font-weight:650;">M0–M4</span></div>
          <p class="sub-meta">DuMouchel EB-PRR · Non-target Ch. A · Pre-cutoff TF-IDF · Active-moiety CV</p>
        </div>
        <div class="sub-card" style="border-top-color:${C.amber};">
          <div class="node-head"><h4 class="sub-title">Audits &amp; Controls</h4><span class="mono" style="font-size:8.6px;color:${C.amber};font-weight:650;">5 suites</span></div>
          <p class="sub-meta">Full-control FAR · Schuemie null · Balanced DiD · DC↔WebMD · 14 off-label</p>
        </div>
      </div>

      <div class="guarantee" style="margin-bottom:0;">
        <span class="g-tag">TEMPORAL ISOLATION</span>
        <span>All narrative features exclude target-condition tags and use strictly <strong>t &lt; FDA</strong> (and <strong>t &lt; Ph3</strong>); Channel D fits TF-IDF+SVD solely on pre-cutoff non-pool reviews; CV groups strictly by active moiety.</span>
      </div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Chronological Multi-Platform Review Volume (2000–2026) &amp; Flagship Approvals</h3></div>
        <span class="stat-pill">${A.clean_rows.toLocaleString()} Clean Reviews</span>
      </div>
      <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml, extraCss });
}

// =============================================================================
// FIG 2: 30-Approval Perceptibility Boundary & Persistent Lead-Time Waterfall
// =============================================================================
function buildFig2() {
  const cases = d.benchmark_and_ml.cases;
  const S = d.benchmark_and_ml.summary;
  const WA = d.benchmark_and_ml.walk_forward_audit;
  const perc = cases.filter((c) => c.perceptible).sort((a, b) => b.pre_fda.ben_prr - a.pre_fda.ben_prr);
  const silent = cases.filter((c) => !c.perceptible).sort((a, b) => b.pre_fda.ben_prr - a.pre_fda.ben_prr);
  const ordered = [...perc, ...silent];

  const wA = 502, hA = 564;
  const mlA = 192, mrA = 92, mtA = 18, mbA = 34;
  const plotWA = wA - mlA - mrA;
  const rowHA = 16.4;
  const gapSec = 20;
  const plotHA = ordered.length * rowHA + gapSec;
  const xA = d3.scaleLog().domain([0.12, 36]).range([mlA, mlA + plotWA]);
  const yOfA = (i) => mtA + i * rowHA + (i >= perc.length ? gapSec : 0) + rowHA / 2;

  let svgA = [];
  const silentTop = mtA + perc.length * rowHA + gapSec - 2;
  svgA.push(`<rect x="0" y="${silentTop}" width="${wA}" height="${silent.length * rowHA + 4}" rx="6" fill="${C.roseSoft}" fill-opacity="0.55" />`);

  [0.2, 0.5, 1, 2, 5, 10, 25].forEach((t) => {
    const gx = xA(t);
    const isOne = t === 1, isTwo = t === 2;
    svgA.push(`<line x1="${gx}" y1="${mtA - 4}" x2="${gx}" y2="${mtA + plotHA}" stroke="${isOne ? C.ink3 : isTwo ? C.teal : C.grid}" stroke-width="${isOne || isTwo ? 1.1 : 1}" ${isOne || isTwo ? 'stroke-dasharray="3,2.5"' : ""} />`);
    svgA.push(`<text x="${gx}" y="${mtA + plotHA + 14}" text-anchor="middle" class="tick-label" style="${isTwo ? `fill:${C.tealDark};font-weight:650;` : ""}">${t}×</text>`);
  });
  svgA.push(svgPill(mlA + 4, mtA - 8, "PERCEPTIBLE SYMPTOM ENDPOINTS (21)", { bg: C.tealSoft, stroke: C.tealBorder, color: C.tealDark, anchor: "start", fontSize: 7.7 }));
  const divY = mtA + perc.length * rowHA + gapSec / 2;
  svgA.push(`<line x1="0" y1="${divY}" x2="${wA}" y2="${divY}" stroke="${C.roseBorder}" stroke-width="1" stroke-dasharray="3,2.5" />`);
  svgA.push(svgPill(mlA + 4, divY, "ORGAN / CV / RENAL FALSIFICATION ENDPOINTS (9)", { bg: "#FFFFFF", stroke: C.roseBorder, color: C.rose, anchor: "start", fontSize: 7.7 }));

  ordered.forEach((c, i) => {
    const cy = yOfA(i);
    const m = c.pre_fda;
    const wf = c.walk_forward;
    const prr = Math.max(0.14, Math.min(34, m.ben_prr));
    const hasCi = m.ben_prr_ci95[0] != null && m.ben_prr_ci95[1] != null;
    const col = !c.perceptible
      ? C.rose
      : wf.ch_a_pre_ph3
      ? C.teal
      : wf.ch_a_persistent
      ? C.indigo
      : wf.ch_b_persistent
      ? C.amber
      : C.slate;
    const shape = !c.perceptible ? "x" : wf.ch_a_pre_ph3 ? "diamond" : wf.ch_b_persistent ? "square" : "circle";

    if (hasCi) {
      const lo = Math.max(0.12, Math.min(prr, m.ben_prr_ci95[0]));
      const hi = Math.max(prr, Math.min(35, m.ben_prr_ci95[1]));
      svgA.push(svgCiPoint(xA(prr), cy, xA(lo), xA(hi), col, { r: 3.4, shape, capsuleH: 3.4 }));
    } else {
      // Hollow ring at 1.00x for exact k1 = k0 = 0 (no fabricated CI!)
      svgA.push(`<circle cx="${xA(1.0).toFixed(1)}" cy="${cy.toFixed(1)}" r="3.2" fill="#FFFFFF" stroke="${col}" stroke-width="1.4" />`);
    }
    const shortName = `${c.brand} → ${c.new_ind}`
      .replace("Chronic Musculoskeletal Pain", "Chronic Pain")
      .replace("Menopausal Hot Flashes", "Hot Flashes")
      .replace("Adjunctive MDD", "Adj. MDD")
      .replace("Obesity (Qsymia combo)", "Obesity (combo)")
      .replace("Obesity (Contrave combo)", "Obesity (combo)")
      .replace("Obesity / Weight Loss", "Obesity");
    svgA.push(`<text x="${mlA - 8}" y="${cy + 3.0}" text-anchor="end" font-size="8.4" font-weight="${wf.any_persistent_alert ? 630 : 480}" fill="${c.perceptible ? C.ink : C.rose}">${esc(shortName)}</text>`);
    svgA.push(`<text x="${wA - mrA + 8}" y="${cy + 3.0}" class="val-label" font-size="8.2" fill="${col}">${m.ben_prr.toFixed(2)}×</text>`);
    svgA.push(`<text x="${wA - mrA + 46}" y="${cy + 3.0}" class="mono" font-size="7.6" fill="${C.muted}">k=${m.k_ben}</text>`);
  });
  svgA.push(`<text x="${mlA + plotWA / 2}" y="${hA - 3}" text-anchor="middle" class="ax-label">Pre-FDA Non-Target DuMouchel EB-PRR (log scale, 95% Gamma CrI; ○ = k₁=k₀=0)</text>`);

  // Panel B: Persistent Lead-Time Waterfall (all 8 persistent alerts, separated by Ch-A vs Ch-B!)
  const alerted = cases
    .filter((c) => c.walk_forward.any_persistent_alert)
    .map((c) => {
      const wf = c.walk_forward;
      const isA = wf.ch_a_persistent;
      return {
        c,
        channel: isA ? "Ch-A" : "Ch-B",
        lfda: isA ? wf.ch_a_lead_fda : wf.ch_b_lead_fda,
        lph3: isA ? wf.ch_a_lead_ph3 : wf.ch_b_lead_ph3,
      };
    })
    .sort((a, b) => b.lfda - a.lfda);

  const wB = 324, hB = 450;
  const mlB = 104, mrB = 78, mtB = 14, mbB = 34;
  const plotWB = wB - mlB - mrB;
  const plotHB = hB - mtB - mbB;
  const rowHB = plotHB / alerted.length;
  const xB = d3.scaleLinear().domain([0, 62]).range([mlB, mlB + plotWB]);

  let svgB = [];
  [0, 15, 30, 45, 60].forEach((t) => {
    const gx = xB(t);
    svgB.push(`<line x1="${gx}" y1="${mtB}" x2="${gx}" y2="${mtB + plotHB}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${gx}" y="${mtB + plotHB + 14}" text-anchor="middle" class="tick-label">${t}m</text>`);
  });
  alerted.forEach((item, i) => {
    const { c, channel, lfda, lph3 } = item;
    const cy = mtB + i * rowHB + rowHB / 2;
    const ph3Win = Math.max(0, lfda - Math.max(0, lph3));
    const prePh3 = Math.max(0, lph3);
    const barCol = channel === "Ch-A" ? C.teal : C.amber;
    if (ph3Win > 0) {
      svgB.push(`<rect x="${xB(0).toFixed(1)}" y="${(cy - 8).toFixed(1)}" width="${(xB(ph3Win) - xB(0)).toFixed(1)}" height="16" rx="${prePh3 > 0 ? 1.5 : 3.5}" fill="${C.indigo}" fill-opacity="0.72" />`);
    }
    if (prePh3 > 0) {
      svgB.push(svgRoundedBarH(xB(ph3Win), xB(lfda), cy - 8, 16, barCol, { r: 3.5, opacity: 0.92 }));
    }
    const indShort = c.new_ind.replace("Chronic Musculoskeletal Pain", "Chronic Pain").replace("Menopausal Hot Flashes", "Hot Flashes").replace("Obesity / Weight Loss", "Obesity").replace("Obesity (Qsymia combo)", "Obesity");
    svgB.push(`<text x="${mlB - 8}" y="${cy - 1}" text-anchor="end" font-size="8.8" font-weight="630" fill="${C.ink}">${esc(c.brand.split(" →")[0])}</text>`);
    svgB.push(`<text x="${mlB - 8}" y="${cy + 9}" text-anchor="end" font-size="7.6" fill="${C.muted}">${esc(indShort)} · ${channel}</text>`);
    svgB.push(`<text x="${wB - mrB + 8}" y="${cy - 1}" class="val-label" font-size="8.4" fill="${lph3 > 0 ? barCol : C.indigo}">−${lfda.toFixed(1)}m FDA</text>`);
    svgB.push(`<text x="${wB - mrB + 8}" y="${cy + 9}" class="mono" font-size="7.6" fill="${C.muted}">${lph3 > 0 ? `−${lph3.toFixed(1)}m Ph3` : "post-Ph3"}</text>`);
  });
  svgB.push(`<text x="${mlB + plotWB / 2}" y="${hB - 2}" text-anchor="middle" class="ax-label">Months Prior to FDA Approval (Persistent Alerts Only)</text>`);

  const wfA = WA.perceptible_ch_a_persistent_z25;
  const wfAB = WA.perceptible_any_a_or_b_persistent_z25;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">PERCEPTIBILITY BOUNDARY &amp; FULL-CONTROL WALK-FORWARD AUDIT · ${S.n_total_pairs} PRE-FDA PAIRS</div>
        <h2 class="fig-title">Patient-Perceptible vs Organ Endpoints and Persistent Lead Times</h2>
        <p class="fig-subtitle">Channel A alerts on ${wfA.tp}/21 perceptible (FAR ${(100 * wfA.false_alarm_rate).toFixed(1)}%, p=${wfA.fisher_two_sided_p.toFixed(3)}); A-or-B reaches ${wfAB.tp}/21 (FAR ${(100 * wfAB.false_alarm_rate).toFixed(1)}%) vs 0/9 organ endpoints</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch diamond" style="background:${C.teal}"></span>Ch-A Pre-Ph3</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>Post-Ph3</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Ch-B Tag</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.slate}"></span>No Alert</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.rose}"></span>Organ/Silent</span>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:1.40fr 0.94fr;gap:12px;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">All 30 Expansions: Pre-FDA EB-PRR</h3></div>
          <span class="stat-pill" style="background:${C.tealSoft};border-color:${C.tealBorder};color:${C.tealDark};">Schuemie Null: ${S.n_perceptible_emp_null_p05}/21 vs 0/9</span>
        </div>
        <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
      </div>
      <div class="panel" style="justify-content:space-between;">
        <div>
          <div class="panel-head">
            <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Persistent Alerts (${alerted.length} Cases)</h3></div>
            <span class="stat-pill">${S.n_perceptible_ab_pre_ph3}/${alerted.length} Pre-Ph3</span>
          </div>
          <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
        </div>
        <div class="stat-strip" style="flex-direction:column;gap:5px;align-items:stretch;">
          <span class="metric-chip">Ch-A Organic: <strong>${wfA.tp}/21</strong> TP · Ctrl FAR <strong>${(100 * wfA.false_alarm_rate).toFixed(1)}%</strong> (7/131)</span>
          <span class="metric-chip">Ch-A or B: <strong>${wfAB.tp}/21</strong> TP · Ctrl FAR <strong>${(100 * wfAB.false_alarm_rate).toFixed(1)}%</strong> · Silent <strong>0/9</strong></span>
        </div>
      </div>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 3: Flagship Quarterly Curves + SEPARATE Phase-3 and FDA Balanced Panels
// =============================================================================
function buildFig3() {
  const EV = d.event_study;
  const drugs = [
    { key: "semaglutide", col: C.teal },
    { key: "liraglutide", col: C.indigo },
    { key: "topiramate", col: C.violet },
    { key: "bupropion", col: C.ink2 },
  ];

  const miniCards = drugs
    .map(({ key, col }) => {
      const obj = EV.flagship_curves[key];
      const pts = obj.points;
      const w = 186, h = 136;
      const ml = 28, mr = 8, mt = 14, mb = 22;
      const pw = w - ml - mr, ph = h - mt - mb;
      const xs = pts.map((p) => p.year_frac);
      const ys = pts.map((p) => 100 * p.ci95[1]);
      const maxY = Math.min(100, Math.max(35, Math.ceil(Math.max(...ys) / 10) * 10));
      const x = d3.scaleLinear().domain([Math.min(...xs), Math.max(...xs)]).range([ml, ml + pw]);
      const y = d3.scaleLinear().domain([0, maxY]).range([mt + ph, mt]);
      const ph3Y = +obj.ph3_date.slice(0, 4) + (+obj.ph3_date.slice(5, 7) - 0.5) / 12;
      const fdaY = +obj.fda_date.slice(0, 4) + (+obj.fda_date.slice(5, 7) - 0.5) / 12;

      // Clamp CI strictly inside [0, maxY] and use linear/monotone without dipping below 0!
      const area = d3
        .area()
        .x((p) => x(p.year_frac))
        .y0((p) => y(Math.max(0, 100 * p.ci95[0])))
        .y1((p) => y(Math.min(maxY, 100 * p.ci95[1])))
        .curve(d3.curveLinear);
      const line = d3
        .line()
        .x((p) => x(p.year_frac))
        .y((p) => y(Math.max(0, 100 * p.ben_rate)))
        .curve(d3.curveLinear);

      let parts = [];
      y.ticks(3).forEach((t) => {
        parts.push(`<line x1="${ml}" y1="${y(t)}" x2="${w - mr}" y2="${y(t)}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
        parts.push(`<text x="${ml - 5}" y="${y(t) + 3}" text-anchor="end" font-size="8.0" class="tick-label">${t}%</text>`);
      });
      x.ticks(4).forEach((t) => {
        parts.push(`<text x="${x(t)}" y="${mt + ph + 13}" text-anchor="middle" font-size="8.0" class="tick-label">${Math.round(t)}</text>`);
      });
      parts.push(`<path d="${area(pts)}" fill="${col}" fill-opacity="0.16" />`);
      parts.push(`<path d="${line(pts)}" fill="none" stroke="${col}" stroke-width="1.8" stroke-linecap="round" />`);
      if (ph3Y >= x.domain()[0] && ph3Y <= x.domain()[1]) {
        parts.push(`<line x1="${x(ph3Y)}" y1="${mt}" x2="${x(ph3Y)}" y2="${mt + ph}" stroke="${C.amber}" stroke-width="1.2" stroke-dasharray="3,2" />`);
        parts.push(`<text x="${x(ph3Y) - 2}" y="${mt - 3}" text-anchor="end" font-size="7.3" font-weight="680" fill="${C.amber}">Ph3</text>`);
      }
      if (fdaY >= x.domain()[0] && fdaY <= x.domain()[1]) {
        parts.push(`<line x1="${x(fdaY)}" y1="${mt}" x2="${x(fdaY)}" y2="${mt + ph}" stroke="${C.rose}" stroke-width="1.2" />`);
        parts.push(`<text x="${x(fdaY) + 2}" y="${mt - 3}" text-anchor="start" font-size="7.3" font-weight="680" fill="${C.rose}">FDA</text>`);
      }
      return `<div style="background:#FAFAFB;border:1px solid ${C.border};border-radius:7px;padding:7px 8px 4px 8px;min-width:0;">
        <div style="font-size:9.4px;font-weight:650;color:${C.ink};margin-bottom:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(obj.label)}</div>
        <svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${parts.join("")}</svg>
      </div>`;
    })
    .join("");

  // Separate stacked balanced-panel event studies (NEVER overlaying two different 0Q anchors!)
  function buildSubEventSvg(rows, yKey, seKey, col, yDomain, titleTag, xLbl) {
    const wR = 408, hR = 148;
    const mlR = 38, mrR = 12, mtR = 18, mbR = 28;
    const pwR = wR - mlR - mrR, phR = hR - mtR - mbR;
    const xR = d3.scaleLinear().domain([-12.3, 8.3]).range([mlR, mlR + pwR]);
    const yR = d3.scaleLinear().domain(yDomain).range([mtR + phR, mtR]);
    const area = d3.area().x((r) => xR(r.rel_quarter)).y0((r) => yR(Math.max(yDomain[0], r[yKey] - r[seKey]))).y1((r) => yR(Math.min(yDomain[1], r[yKey] + r[seKey]))).curve(d3.curveLinear);
    const line = d3.line().x((r) => xR(r.rel_quarter)).y((r) => yR(r[yKey])).curve(d3.curveLinear);
    let s = [];
    s.push(`<rect x="${xR(-12)}" y="${mtR}" width="${xR(0) - xR(-12)}" height="${phR}" fill="${C.tealSoft}" fill-opacity="0.65" />`);
    yR.ticks(3).forEach((t) => {
      const gy = yR(t);
      s.push(`<line x1="${mlR}" y1="${gy}" x2="${wR - mrR}" y2="${gy}" stroke="${t === 0 ? C.subtle : C.grid}" stroke-width="1" ${t === 0 ? 'stroke-dasharray="2.5,2.5"' : ""} />`);
      s.push(`<text x="${mlR - 6}" y="${gy + 3}" text-anchor="end" font-size="8.0" class="tick-label">${t > 0 ? `+${t}` : t}</text>`);
    });
    [-12, -8, -4, 0, 4, 8].forEach((q) => {
      const gx = xR(q);
      s.push(`<line x1="${gx}" y1="${mtR}" x2="${gx}" y2="${mtR + phR}" stroke="${q === 0 ? C.rose : C.grid}" stroke-width="${q === 0 ? 1.25 : 1}" ${q === 0 ? 'stroke-dasharray="3.5,2.5"' : ""} />`);
      s.push(`<text x="${gx}" y="${mtR + phR + 12}" text-anchor="middle" font-size="8.0" class="tick-label" style="${q === 0 ? `fill:${C.rose};font-weight:680;` : ""}">${q > 0 ? `+${q}Q` : `${q}Q`}</text>`);
    });
    s.push(`<path d="${area(rows)}" fill="${col}" fill-opacity="0.18" />`);
    s.push(`<path d="${line(rows)}" fill="none" stroke="${col}" stroke-width="2.0" />`);
    rows.forEach((r) => {
      s.push(`<circle cx="${xR(r.rel_quarter).toFixed(1)}" cy="${yR(r[yKey]).toFixed(1)}" r="2.5" fill="${col}" stroke="#FFFFFF" stroke-width="1.1" />`);
    });
    s.push(svgPill(mlR + 4, mtR + 10, titleTag, { bg: "#FFFFFF", stroke: C.border, color: col, anchor: "start", fontSize: 7.7 }));
    s.push(`<text x="${mlR + pwR / 2}" y="${hR - 2}" text-anchor="middle" font-size="8.2" class="ax-label">${esc(xLbl)}</text>`);
    return `<svg width="${wR}" height="${hR}" viewBox="0 0 ${wR} ${hR}">${s.join("")}</svg>`;
  }

  const ds = EV.discontinuity_summary;
  const svgB1 = buildSubEventSvg(
    EV.event_study_ph3_balanced,
    "mean_excess_ben_pp",
    "se_excess_ben_pp",
    C.indigo,
    [-2, 22],
    `B1 · Non-Target Benefit Excess (Balanced n=${EV.did_ph3.n_balanced_cases})`,
    "Quarters Relative to Phase-3 Readout (0Q = Phase-3)"
  );
  const svgB2 = buildSubEventSvg(
    EV.event_study_fda_balanced,
    "mean_excess_cond_pp",
    "se_excess_cond_pp",
    C.amber,
    [-2, 34],
    `B2 · Target-Condition Tags: Off-Label → On-Label (Balanced n=${EV.did_fda.n_balanced_cases})`,
    "Quarters Relative to FDA Approval (0Q = FDA Approval)"
  );

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">BALANCED EVENT-STUDY DISCONTINUITY · NON-TARGET NARRATIVES VS CONDITION TAGS</div>
        <h2 class="fig-title">Prospective Non-Target Trajectories and Separate Phase-3 / FDA Event Studies</h2>
        <p class="fig-subtitle">Non-target narratives are already +${ds.mean_pre_ph3_excess_ben_pp.toFixed(1)} pp before Phase-3; target-indication tags jump +${EV.did_fda.within_case_cond_diff_pp.toFixed(1)} pp (p=${EV.did_fda.within_case_cond_p.toFixed(3)}) after FDA approval</p>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:1.02fr 1.06fr;gap:12px;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">Four Flagship Non-Target Trajectories</h3></div>
          <span class="stat-pill">Quarterly ± 95% Wilson</span>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;flex:1;">${miniCards}</div>
      </div>
      <div class="panel" style="gap:6px;">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Balanced-Panel Event Studies (±1 Cluster SE)</h3></div>
          <span class="stat-pill" style="background:${C.tealSoft};border-color:${C.tealBorder};color:${C.tealDark};">Separate 0Q Anchors</span>
        </div>
        ${svgB1}
        ${svgB2}
      </div>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 4: Polarity Trap + Within-Drug Rating Profiles + Non-Target Replication
// =============================================================================
function buildFig4() {
  const PR = d.polarity_and_replication;
  const pol = PR.polarity_trap;
  const rep = PR.cross_platform_replication;

  const wA = 420, hA = 274;
  const mlA = 104, mrA = 54, mtA = 10, mbA = 28;
  const pwA = wA - mlA - mrA, phA = hA - mtA - mbA;
  const rowHA = phA / pol.length;
  const xA = d3.scaleLinear().domain([0, 84]).range([mlA, mlA + pwA]);

  let svgA = [];
  const splitY = mtA + 6 * rowHA;
  svgA.push(`<rect x="0" y="${splitY}" width="${wA}" height="${4 * rowHA + 2}" rx="5" fill="${C.roseSoft}" fill-opacity="0.55" />`);
  [0, 20, 40, 60, 80].forEach((t) => {
    const gx = xA(t);
    svgA.push(`<line x1="${gx}" y1="${mtA}" x2="${gx}" y2="${mtA + phA}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgA.push(`<text x="${gx}" y="${mtA + phA + 14}" text-anchor="middle" class="tick-label">${t}%</text>`);
  });
  svgA.push(`<line x1="0" y1="${splitY}" x2="${wA}" y2="${splitY}" stroke="${C.roseBorder}" stroke-width="1" stroke-dasharray="3,2" />`);

  pol.forEach((r, i) => {
    const cy = mtA + i * rowHA + rowHA / 2;
    const bh = 5.4;
    svgA.push(svgRoundedBarH(xA(0), xA(r.naive_pct), cy - bh * 1.55, bh, C.subtle, { r: 2, opacity: 0.65 }));
    svgA.push(svgRoundedBarH(xA(0), xA(r.benefit_pct), cy - bh * 0.5, bh, C.teal, { r: 2, opacity: 0.94 }));
    svgA.push(svgRoundedBarH(xA(0), xA(r.adverse_pct), cy + bh * 0.55, bh, C.rose, { r: 2, opacity: 0.90 }));
    const name = r.label.split(" (")[0];
    svgA.push(`<text x="${mlA - 8}" y="${cy + 3.1}" text-anchor="end" font-size="9.0" font-weight="580" fill="${r.role === "true_benefit" ? C.ink : C.rose}">${esc(name)}</text>`);
    svgA.push(`<text x="${wA - mrA + 6}" y="${cy + 3.1}" class="val-label" font-size="8.4" fill="${r.role === "true_benefit" ? C.tealDark : C.rose}">${r.net_benefit_share_pct.toFixed(0)}% pos</text>`);
  });
  svgA.push(`<text x="${mlA + pwA / 2}" y="${hA - 2}" text-anchor="middle" class="ax-label">Share of Non-Target Pre-Cutoff Reviews (%)</text>`);

  // Panel B: Within-Drug 0-10 Rating Profiles WITH explicit drug names on y-axis!
  const wB = 380, hB = 274;
  const mlB = 82, mrB = 46, mtB = 10, mbB = 28;
  const pwB = wB - mlB - mrB, phB = hB - mtB - mbB;
  const rowHB = phB / pol.length;
  const xB = d3.scaleLinear().domain([3.0, 9.6]).range([mlB, mlB + pwB]);

  let svgB = [];
  svgB.push(`<rect x="0" y="${mtB + 6 * rowHB}" width="${wB}" height="${4 * rowHB + 2}" rx="5" fill="${C.roseSoft}" fill-opacity="0.55" />`);
  [3, 5, 7, 9].forEach((t) => {
    const gx = xB(t);
    svgB.push(`<line x1="${gx}" y1="${mtB}" x2="${gx}" y2="${mtB + phB}" stroke="${C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${gx}" y="${mtB + phB + 14}" text-anchor="middle" class="tick-label">${t}.0</text>`);
  });
  svgB.push(`<line x1="0" y1="${mtB + 6 * rowHB}" x2="${wB}" y2="${mtB + 6 * rowHB}" stroke="${C.roseBorder}" stroke-width="1" stroke-dasharray="3,2" />`);

  pol.forEach((r, i) => {
    const cy = mtB + i * rowHB + rowHB / 2;
    const ra = r.rating_adv, rn = r.rating_neutral, rb = r.rating_ben;
    const vals = [ra, rn, rb].filter((v) => v != null);
    if (vals.length >= 2) {
      svgB.push(`<line x1="${xB(Math.min(...vals))}" y1="${cy}" x2="${xB(Math.max(...vals))}" y2="${cy}" stroke="${C.border}" stroke-width="2.2" stroke-linecap="round" />`);
    }
    // Slight vertical offset when markers nearly collide
    if (ra != null) svgB.push(svgCiPoint(xB(ra), cy + 1.5, xB(ra), xB(ra), C.rose, { r: 3.5, shape: "diamond" }));
    if (rn != null) svgB.push(svgCiPoint(xB(rn), cy, xB(rn), xB(rn), C.slate, { r: 3.4, shape: "circle" }));
    if (rb != null) svgB.push(svgCiPoint(xB(rb), cy - 1.5, xB(rb), xB(rb), C.teal, { r: 4.0, shape: "circle" }));
    const name = r.label.split(" (")[0];
    svgB.push(`<text x="${mlB - 7}" y="${cy + 3.0}" text-anchor="end" font-size="8.4" fill="${r.role === "true_benefit" ? C.ink2 : C.rose}">${esc(name)}</text>`);
    if (r.rating_lift != null) {
      svgB.push(`<text x="${wB - mrB + 6}" y="${cy + 3.1}" class="val-label" font-size="8.4" fill="${r.rating_lift > 0.3 ? C.tealDark : C.muted}">${r.rating_lift >= 0 ? "+" : ""}${r.rating_lift.toFixed(2)}</text>`);
    }
  });
  svgB.push(`<text x="${mlB + pwB / 2}" y="${hB - 2}" text-anchor="middle" class="ax-label">Mean 0–10 Rating (Adverse ♦ · Neutral ● · Benefit ●)</text>`);

  // Panel C: Cross-Platform Replication (Drugs.com vs WebMD, non-target DuMouchel EB-PRR!)
  const pairs = rep.pairs;
  const wC = 816, hC = 222;
  const mlC = 50, mrC = 24, mtC = 14, mbC = 34;
  const pwC = wC - mlC - mrC, phC = hC - mtC - mbC;
  const xMin = Math.min(...pairs.map((p) => p.log_prr_dc)) - 0.35;
  const xMax = Math.max(...pairs.map((p) => p.log_prr_dc)) + 0.45;
  const yMin = Math.min(...pairs.map((p) => p.log_prr_wm)) - 0.35;
  const yMax = Math.max(...pairs.map((p) => p.log_prr_wm)) + 0.45;
  const xC = d3.scaleLinear().domain([xMin, xMax]).range([mlC, mlC + pwC]);
  const yC = d3.scaleLinear().domain([yMin, yMax]).range([mtC + phC, mtC]);

  const xm = d3.mean(pairs, (p) => p.log_prr_dc);
  const ym = d3.mean(pairs, (p) => p.log_prr_wm);
  const slope = d3.sum(pairs, (p) => (p.log_prr_dc - xm) * (p.log_prr_wm - ym)) / d3.sum(pairs, (p) => (p.log_prr_dc - xm) ** 2);
  const intercept = ym - slope * xm;

  let svgC = [];
  xC.ticks(6).forEach((t) => {
    svgC.push(`<line x1="${xC(t)}" y1="${mtC}" x2="${xC(t)}" y2="${mtC + phC}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgC.push(`<text x="${xC(t)}" y="${mtC + phC + 14}" text-anchor="middle" class="tick-label">${t.toFixed(1)}</text>`);
  });
  yC.ticks(5).forEach((t) => {
    svgC.push(`<line x1="${mlC}" y1="${yC(t)}" x2="${wC - mrC}" y2="${yC(t)}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgC.push(`<text x="${mlC - 7}" y="${yC(t) + 3.2}" text-anchor="end" class="tick-label">${t.toFixed(1)}</text>`);
  });
  const dLo = Math.max(xMin, yMin), dHi = Math.min(xMax, yMax);
  svgC.push(`<line x1="${xC(dLo)}" y1="${yC(dLo)}" x2="${xC(dHi)}" y2="${yC(dHi)}" stroke="${C.subtle}" stroke-width="1.1" stroke-dasharray="4,3" />`);
  svgC.push(`<line x1="${xC(xMin)}" y1="${yC(slope * xMin + intercept)}" x2="${xC(xMax)}" y2="${yC(slope * xMax + intercept)}" stroke="${C.indigo}" stroke-width="1.8" opacity="0.85" />`);

  const annCfg = {
    tirzepatide: { lbl: "Mounjaro", dx: -16, dy: -16, anchor: "end" },
    liraglutide: { lbl: "Victoza", dx: -18, dy: -14, anchor: "end" },
    semaglutide: { lbl: "Ozempic", dx: 20, dy: 14, anchor: "start" },
    duloxetine: { lbl: "Cymbalta", dx: 18, dy: 8, anchor: "start" },
    propranolol: { lbl: "Propranolol", dx: 16, dy: 18, anchor: "start" },
    olanzapine: { lbl: "Olanzapine", dx: 18, dy: 16, anchor: "start" },
    paroxetine: { lbl: "Paxil (discord.)", dx: 16, dy: 14, anchor: "start" },
    lurasidone: { lbl: "Latuda (discord.)", dx: 16, dy: -16, anchor: "start" },
  };
  const seen = new Set();
  pairs.forEach((p) => {
    const px = xC(p.log_prr_dc), py = yC(p.log_prr_wm);
    const col = p.perceptible ? C.teal : C.rose;
    svgC.push(`<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="4.4" fill="${col}" fill-opacity="0.88" stroke="#FFFFFF" stroke-width="1.4" />`);
  });
  pairs.forEach((p) => {
    const px = xC(p.log_prr_dc), py = yC(p.log_prr_wm);
    if (annCfg[p.drug] && !seen.has(p.drug) && (p.perceptible || p.drug === "olanzapine")) {
      seen.add(p.drug);
      const a = annCfg[p.drug];
      svgC.push(`<line x1="${px}" y1="${py}" x2="${px + a.dx}" y2="${py + a.dy}" stroke="${C.ink3}" stroke-width="0.8" />`);
      svgC.push(svgPill(px + a.dx, py + a.dy, a.lbl, { bg: "#FFFFFF", stroke: C.border, color: C.ink, anchor: a.anchor, fontSize: 8.1 }));
    }
  });
  // Explicit colored inline legend inside Panel C for Teal=Perceptible vs Rose=Organ/Silent
  svgC.push(`<rect x="${mlC + 6}" y="${mtC + 3}" width="268" height="18" rx="5" fill="#FFFFFF" fill-opacity="0.95" stroke="${C.border}" stroke-width="0.8" />`);
  svgC.push(`<circle cx="${mlC + 16}" cy="${mtC + 12}" r="3.4" fill="${C.teal}" />`);
  svgC.push(`<text x="${mlC + 24}" y="${mtC + 14.8}" font-size="7.9" fill="${C.ink2}">Perceptible (ρ = ${rep.perceptible_only.spearman_rho.toFixed(3)})</text>`);
  svgC.push(`<circle cx="${mlC + 146}" cy="${mtC + 12}" r="3.4" fill="${C.rose}" />`);
  svgC.push(`<text x="${mlC + 154}" y="${mtC + 14.8}" font-size="7.9" fill="${C.ink2}">Organ/Silent (clustered at 0,0)</text>`);
  svgC.push(`<text x="${mlC + pwC / 2}" y="${hC - 2}" text-anchor="middle" class="ax-label">Drugs.com log(EB-PRR) vs WebMD log(EB-PRR) · Non-Target Reviews Only · OLS slope ${slope.toFixed(2)}</text>`);

  const trueLifts = pol.filter((r) => r.role === "true_benefit" && r.rating_lift != null).map((r) => r.rating_lift);
  const minL = Math.min(...trueLifts), maxL = Math.max(...trueLifts);

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">POLARITY DISAMBIGUATION &amp; EXTERNAL VALIDATION · NON-TARGET COHORTS</div>
        <h2 class="fig-title">Polarity Trap, Within-Drug Rating Profiles, and Drugs.com ↔ WebMD Replication</h2>
        <p class="fig-subtitle">Polarity lexicons reject adverse weight-gain traps; non-target DuMouchel EB-PRRs replicate strongly across platforms (ρ=${rep.spearman_rho.toFixed(3)}, r=${rep.pearson_r.toFixed(3)})</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.subtle}"></span>Naive</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>Benefit</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Adverse</span>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:1.14fr 1.04fr;gap:12px;margin-bottom:12px;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">10-Drug Polarity Stress Test</h3></div>
          <span class="stat-pill" style="background:${C.roseSoft};border-color:${C.roseBorder};color:${C.rose};">Top 6 True · Bot 4 Traps</span>
        </div>
        <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Within-Drug 0–10 Rating Profiles</h3></div>
          <span class="stat-pill" style="background:${C.tealSoft};border-color:${C.tealBorder};color:${C.tealDark};">True WL: +${minL.toFixed(2)} to +${maxL.toFixed(2)}</span>
        </div>
        <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
      </div>
    </div>
    <div class="panel">
      <div class="panel-head">
        <div class="panel-title-wrap"><span class="panel-badge">C</span><h3 class="panel-title">Non-Target Cross-Platform Replication: Drugs.com vs WebMD (n = ${rep.n_pairs} Pairs)</h3></div>
        <span class="stat-pill" style="background:${C.tealSoft};border-color:${C.tealBorder};color:${C.tealDark};">ρ = ${rep.spearman_rho.toFixed(3)} (p=${rep.spearman_p.toFixed(4)}) · r = ${rep.pearson_r.toFixed(3)}</span>
      </div>
      <svg width="${wC}" height="${hC}" viewBox="0 0 ${wC} ${hC}">${svgC.join("")}</svg>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 5: Active-Moiety-Grouped ML Benchmark & Unified Top-K Capture Curve
// =============================================================================
function buildFig5() {
  const BM = d.benchmark_and_ml;
  const R = BM.nested_ml_regimes;
  const DL = BM.delong_tests;
  const CAL = BM.calibration_perceptible;

  const models = [
    ["M0_naive_keyword", "M0", "Naive"],
    ["M1_polarity_prr", "M1", "Polarity"],
    ["M2_multichannel_abc", "M2", "+Tag/Lift"],
    ["M3_plus_tfidf_sem", "M3", "+TF-IDF"],
    ["M4_ensemble", "M4", "Ensemble"],
  ];
  const regs = [
    ["perceptible_21_moiety_cv", C.indigo],
    ["leave_one_class_out_perceptible", C.teal],
    ["chronological_2016_2023_perceptible", C.violet],
    ["silent_9_moiety_cv", C.rose],
  ];

  const wA = 418, hA = 270;
  const mlA = 36, mrA = 8, mtA = 14, mbA = 40;
  const pwA = wA - mlA - mrA, phA = hA - mtA - mbA;
  const xG = d3.scaleBand().domain([0, 1, 2, 3, 4]).range([mlA, mlA + pwA]).paddingInner(0.16).paddingOuter(0.05);
  const bw = xG.bandwidth() / 4 - 1.2;
  const yA = d3.scaleLinear().domain([0.35, 0.96]).range([mtA + phA, mtA]);

  let svgA = [];
  [0.4, 0.5, 0.6, 0.7, 0.8, 0.9].forEach((t) => {
    const gy = yA(t);
    svgA.push(`<line x1="${mlA}" y1="${gy}" x2="${wA - mrA}" y2="${gy}" stroke="${t === 0.5 ? C.subtle : C.grid}" stroke-width="1" ${t === 0.5 ? 'stroke-dasharray="3.5,2.5"' : ""} />`);
    svgA.push(`<text x="${mlA - 6}" y="${gy + 3.2}" text-anchor="end" class="tick-label">${t.toFixed(1)}</text>`);
  });
  models.forEach(([mk, code, sub], mi) => {
    const gx = xG(mi);
    regs.forEach(([rk, col], ri) => {
      const a = R[rk][mk].roc_auc || 0.5;
      const bx = gx + ri * (bw + 1.2);
      svgA.push(svgRoundedBarV(bx, yA(a), yA(0.35), bw, col, { r: 2.5, opacity: 0.90 }));
      svgA.push(`<text x="${bx + bw / 2}" y="${yA(a) - 3.5}" text-anchor="middle" font-size="6.8" font-weight="650" class="mono" fill="${col}">${a.toFixed(2).slice(1)}</text>`);
    });
    const tx = gx + xG.bandwidth() / 2;
    svgA.push(`<text x="${tx}" y="${mtA + phA + 15}" text-anchor="middle" font-size="9.5" font-weight="650" fill="${C.ink}">${code}</text>`);
    svgA.push(`<text x="${tx}" y="${mtA + phA + 27}" text-anchor="middle" font-size="8.3" fill="${C.muted}">${sub}</text>`);
  });

  // Panel B: Piecewise-linear Top-K Capture Curve (Unified M1 & M3 vs M0, explicit legend, honest shading!)
  const cc = CAL.capture_curve;
  const ptsM1 = [{ x: 0, y: 0 }, ...cc.map((r) => ({ x: 100 * r.top_frac, y: 100 * r.m1_recall }))];
  const ptsM3 = [{ x: 0, y: 0 }, ...cc.map((r) => ({ x: 100 * r.top_frac, y: 100 * r.m3_recall }))];
  const ptsM0 = [{ x: 0, y: 0 }, ...cc.map((r) => ({ x: 100 * r.top_frac, y: 100 * r.m0_recall }))];
  const r20 = cc.find((r) => Math.abs(r.top_frac - 0.20) < 0.01);

  const wB = 394, hB = 270;
  const mlB = 38, mrB = 14, mtB = 14, mbB = 40;
  const pwB = wB - mlB - mrB, phB = hB - mtB - mbB;
  const xB = d3.scaleLinear().domain([0, 100]).range([mlB, mlB + pwB]);
  const yB = d3.scaleLinear().domain([0, 102]).range([mtB + phB, mtB]);

  let svgB = [];
  [0, 25, 50, 75, 100].forEach((t) => {
    svgB.push(`<line x1="${mlB}" y1="${yB(t)}" x2="${wB - mrB}" y2="${yB(t)}" stroke="${C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${mlB - 6}" y="${yB(t) + 3.2}" text-anchor="end" class="tick-label">${t}%</text>`);
    svgB.push(`<line x1="${xB(t)}" y1="${mtB}" x2="${xB(t)}" y2="${mtB + phB}" stroke="${C.grid}" stroke-width="1" />`);
    svgB.push(`<text x="${xB(t)}" y="${mtB + phB + 15}" text-anchor="middle" class="tick-label">${t}%</text>`);
  });
  const line = d3.line().x((p) => xB(p.x)).y((p) => yB(p.y)).curve(d3.curveLinear);
  // Shade teal ONLY where M1 >= M0 (never mislead where M0 > M1!)
  const gainArea = d3
    .area()
    .x((_, i) => xB(ptsM1[i].x))
    .y0((_, i) => yB(ptsM0[i].y))
    .y1((_, i) => yB(Math.max(ptsM0[i].y, ptsM1[i].y)))
    .curve(d3.curveLinear);

  svgB.push(`<line x1="${xB(0)}" y1="${yB(0)}" x2="${xB(100)}" y2="${yB(100)}" stroke="${C.subtle}" stroke-width="1.15" stroke-dasharray="4,3" />`);
  svgB.push(`<line x1="${xB(20)}" y1="${mtB}" x2="${xB(20)}" y2="${mtB + phB}" stroke="${C.indigoBorder}" stroke-width="1.1" stroke-dasharray="3,2.5" />`);
  svgB.push(`<path d="${gainArea(ptsM1)}" fill="${C.teal}" fill-opacity="0.16" />`);
  svgB.push(`<path d="${line(ptsM0)}" fill="none" stroke="${C.amber}" stroke-width="1.8" stroke-dasharray="4,3" />`);
  svgB.push(`<path d="${line(ptsM3)}" fill="none" stroke="${C.indigo}" stroke-width="1.8" stroke-dasharray="2,2" />`);
  svgB.push(`<path d="${line(ptsM1)}" fill="none" stroke="${C.teal}" stroke-width="2.3" />`);
  ptsM1.forEach((p, idx) => {
    if (idx > 0) svgB.push(`<circle cx="${xB(p.x).toFixed(1)}" cy="${yB(p.y).toFixed(1)}" r="3.2" fill="${C.teal}" stroke="#FFFFFF" stroke-width="1.3" />`);
  });
  // Explicit curve legend inside Panel B (bottom-right open whitespace)
  svgB.push(`<rect x="${xB(46)}" y="${yB(36)}" width="174" height="58" rx="6" fill="#FFFFFF" fill-opacity="0.95" stroke="${C.border}" stroke-width="0.8" />`);
  svgB.push(`<line x1="${xB(49)}" y1="${yB(29)}" x2="${xB(56)}" y2="${yB(29)}" stroke="${C.teal}" stroke-width="2.3" /><text x="${xB(58)}" y="${yB(29) + 3}" font-size="8.0" font-weight="600" fill="${C.ink}">M1 Polarity (BSS +${(100 * CAL.m1.brier_skill).toFixed(1)}%)</text>`);
  svgB.push(`<line x1="${xB(49)}" y1="${yB(20)}" x2="${xB(56)}" y2="${yB(20)}" stroke="${C.indigo}" stroke-width="1.8" stroke-dasharray="2,2" /><text x="${xB(58)}" y="${yB(20) + 3}" font-size="8.0" fill="${C.ink2}">M3 +Pre-Cutoff TF-IDF</text>`);
  svgB.push(`<line x1="${xB(49)}" y1="${yB(11)}" x2="${xB(56)}" y2="${yB(11)}" stroke="${C.amber}" stroke-width="1.8" stroke-dasharray="4,3" /><text x="${xB(58)}" y="${yB(11) + 3}" font-size="8.0" fill="${C.ink2}">M0 Naive · Dashed = Rand.</text>`);

  svgB.push(`<line x1="${xB(20)}" y1="${yB(100 * r20.m1_recall)}" x2="${xB(16)}" y2="${yB(84)}" stroke="${C.tealDark}" stroke-width="0.9" stroke-dasharray="2,2" />`);
  svgB.push(svgPill(xB(5), yB(90), `Top 20%: ${(100 * r20.m1_recall).toFixed(0)}% M1 vs ${(100 * r20.m0_recall).toFixed(0)}% M0`, { bg: C.tealSoft, stroke: C.tealBorder, color: C.tealDark, anchor: "start", fontSize: 7.9, mono: true }));
  svgB.push(`<text x="${mlB + pwB / 2}" y="${hB - 3}" text-anchor="middle" class="ax-label">Top Share of Candidate Pairs Screened (%) → True Approvals Captured</text>`);

  const m0M = R.perceptible_21_moiety_cv.M0_naive_keyword;
  const m1M = R.perceptible_21_moiety_cv.M1_polarity_prr;
  const m0C = R.chronological_2016_2023_perceptible.M0_naive_keyword.roc_auc;
  const m4C = R.chronological_2016_2023_perceptible.M4_ensemble.roc_auc;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">ACTIVE-MOIETY-ISOLATED OUT-OF-SAMPLE ML · ZERO POST-CUTOFF FEATURES</div>
        <h2 class="fig-title">Multi-Regime Discrimination and Unified-Model Top-K Capture Curve</h2>
        <p class="fig-subtitle">Polarity disambiguation reaches ${m1M.roc_auc.toFixed(3)} moiety CV (+${(100 * m1M.brier_skill).toFixed(1)}% BSS) and ${m4C.toFixed(3)} chronological ensemble transfer; silent endpoints have negative BSS</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>Moiety CV</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>LOCO</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.violet}"></span>Chrono 16–23</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Silent 9</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">Out-of-Sample ROC-AUC (M0–M4)</h3></div>
          <span class="stat-pill" style="background:${C.tealSoft};border-color:${C.tealBorder};color:${C.tealDark};">M1 ${m1M.roc_auc.toFixed(3)} · M4 ${R.perceptible_21_moiety_cv.M4_ensemble.roc_auc.toFixed(3)}</span>
        </div>
        <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
        <div class="stat-strip">
          <span class="metric-chip">M1 vs M0 CV: <strong>+${DL.perc_moiety_M0_vs_M1.diff.toFixed(3)}</strong> (p=${DL.perc_moiety_M0_vs_M1.p.toFixed(3)})</span>
          <span class="metric-chip">Chrono M0→M4: <strong>${m0C.toFixed(3)}→${m4C.toFixed(3)}</strong></span>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">Unified-Model Screening Capture</h3></div>
          <span class="stat-pill">M1 Brier Skill +${(100 * CAL.m1.brier_skill).toFixed(1)}%</span>
        </div>
        <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
        <div class="stat-strip">
          <span class="metric-chip">M1 Brier: <strong>${CAL.m1.brier.toFixed(4)}</strong> (null ${CAL.m1.brier_null.toFixed(4)})</span>
          <span class="metric-chip">10-bin ECE: <strong>${CAL.m1.ece.toFixed(3)}</strong></span>
        </div>
      </div>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 6: Propranolol/Minoxidil + ALL 14 Off-Label Audit + Exploratory 2D Map
// =============================================================================
function buildFig6() {
  const OS = d.offlabel_and_semantic;
  const P = OS.propranolol;
  const M = OS.minoxidil;
  const FR = OS.targeted_offlabel_audit;
  const SM = OS.semantic_map_ozempic;

  const barsA = [
    { lbl: ["Propranolol", "Perf. Anx."], sub: `n=${P.perf_anxiety_n}`, val: P.perf_anxiety_mean_rating, col: C.teal },
    { lbl: ["Propranolol", "All Anxiety"], sub: `${P.anxiety_tagged_pct.toFixed(0)}% tags`, val: P.anxiety_mean_rating, col: C.indigo },
    { lbl: ["Propranolol", "CV/Migraine"], sub: "labeled", val: P.migraine_htn_mean_rating, col: C.slate },
    { lbl: ["Minoxidil", "Alop/Rogaine"], sub: `${M.alopecia_or_rogaine_pct.toFixed(0)}% tags`, val: M.alopecia_mean_rating || 5.3, col: C.violet },
  ];
  const wA = 336, hA = 250;
  const mlA = 30, mrA = 8, mtA = 18, mbA = 42;
  const pwA = wA - mlA - mrA, phA = hA - mtA - mbA;
  const xA = d3.scaleBand().domain([0, 1, 2, 3]).range([mlA, mlA + pwA]).padding(0.28);
  const yA = d3.scaleLinear().domain([0, 10.8]).range([mtA + phA, mtA]);

  let svgA = [];
  [0, 2, 4, 6, 8, 10].forEach((t) => {
    svgA.push(`<line x1="${mlA}" y1="${yA(t)}" x2="${wA - mrA}" y2="${yA(t)}" stroke="${t === 0 ? C.border : C.grid}" stroke-width="1" />`);
    svgA.push(`<text x="${mlA - 5}" y="${yA(t) + 3}" text-anchor="end" class="tick-label">${t}</text>`);
  });
  barsA.forEach((b, i) => {
    const bx = xA(i), bw = xA.bandwidth(), cx = bx + bw / 2;
    svgA.push(svgRoundedBarV(bx, yA(b.val), yA(0), bw, b.col, { r: 4, opacity: 0.90 }));
    svgA.push(`<text x="${cx}" y="${yA(b.val) - 5}" text-anchor="middle" class="val-label" font-size="9.0" fill="${b.col}">${b.val.toFixed(2)}</text>`);
    svgA.push(`<text x="${cx}" y="${mtA + phA + 13}" text-anchor="middle" font-size="8.4" font-weight="600" fill="${C.ink}">${b.lbl[0]}</text>`);
    svgA.push(`<text x="${cx}" y="${mtA + phA + 23}" text-anchor="middle" font-size="8.1" fill="${C.ink2}">${b.lbl[1]}</text>`);
    svgA.push(`<text x="${cx}" y="${mtA + phA + 34}" text-anchor="middle" font-size="7.5" class="mono" fill="${C.muted}">${b.sub}</text>`);
  });

  // Panel B: ALL 14 Pre-Specified Off-Label Hypotheses (including nulls!)
  const wB = 476, hB = 286;
  const mlB = 192, mrB = 96, mtB = 10, mbB = 28;
  const pwB = wB - mlB - mrB, phB = hB - mtB - mbB;
  const rowHB = phB / FR.length;
  const xB = d3.scaleLog().domain([0.12, 18]).range([mlB, mlB + pwB]);

  let svgB = [];
  [0.2, 0.5, 1, 2.5, 5, 10].forEach((t) => {
    const gx = xB(t);
    svgB.push(`<line x1="${gx}" y1="${mtB}" x2="${gx}" y2="${mtB + phB}" stroke="${t === 1 ? C.ink3 : t === 2.5 ? C.teal : C.grid}" stroke-width="1" ${t === 1 || t === 2.5 ? 'stroke-dasharray="3,2.5"' : ""} />`);
    svgB.push(`<text x="${gx}" y="${mtB + phB + 14}" text-anchor="middle" class="tick-label">${t}×</text>`);
  });
  FR.forEach((r, i) => {
    const cy = mtB + i * rowHB + rowHB / 2;
    const prr = Math.max(0.14, Math.min(16, r.prr));
    const col = r.prr >= 2.5 ? C.teal : r.prr >= 1.5 ? C.indigo : C.slate;
    if (r.prr_ci95[0] != null && r.prr_ci95[1] != null) {
      const lo = Math.max(0.12, Math.min(prr, r.prr_ci95[0]));
      const hi = Math.max(prr, Math.min(17.5, r.prr_ci95[1]));
      svgB.push(svgCiPoint(xB(prr), cy, xB(lo), xB(hi), col, { r: 3.3, capsuleH: 3.3 }));
    } else {
      svgB.push(`<circle cx="${xB(prr).toFixed(1)}" cy="${cy.toFixed(1)}" r="3.2" fill="#FFFFFF" stroke="${col}" stroke-width="1.3" />`);
    }
    const indShort = r.candidate_ind.replace("Chronic / Neuropathic Pain", "Chronic Pain").replace("Female Pattern Hair Loss", "Hair Loss").replace("PTSD Hyperarousal / Anxiety", "PTSD/Anx.").replace("Anxiety / Withdrawal Calm", "Anxiety").replace("Anxiety / Stage Fright", "Anxiety").replace("Anxiety / Social Anxiety", "Anxiety").split(" /")[0];
    const dLbl = r.label.replace(" (Trulicity)", "").replace(" (HTN only)", " [HTN]").replace(" (VMS)", "").replace(" (Anxiety)", "").replace(" (Acne)", "").replace(" (Hair)", "");
    svgB.push(`<text x="${mlB - 8}" y="${cy + 3.0}" text-anchor="end" font-size="8.2" font-weight="${r.prr >= 2.5 ? 620 : 480}" fill="${r.prr >= 1.5 ? C.ink : C.muted}">${esc(`${dLbl} → ${indShort}`)}</text>`);
    svgB.push(`<text x="${wB - mrB + 8}" y="${cy + 3.0}" class="val-label" font-size="8.1" fill="${col}">${r.prr.toFixed(2)}×</text>`);
    svgB.push(`<text x="${wB - mrB + 48}" y="${cy + 3.0}" class="mono" font-size="7.5" fill="${C.muted}">k=${r.k_primary_benefit}</text>`);
  });
  svgB.push(`<text x="${wB / 2}" y="${hB - 2}" text-anchor="middle" class="ax-label">Primary-Indication EB-PRR (log · Teal ≥2.5× · Indigo ≥1.5× · Slate Null)</text>`);

  // Panel C: Exploratory Retrospective 2D Semantic Map (ALL GLP-1s excluded from WL anchor!)
  const wC = 816, hC = 224;
  const mlC = 44, mrC = 20, mtC = 14, mbC = 32;
  const pwC = wC - mlC - mrC, phC = hC - mtC - mbC;
  const xC = d3.scaleLinear().domain([0.44, 1.02]).range([mlC, mlC + pwC]);
  const yC = d3.scaleLinear().domain([-0.04, 0.58]).range([mtC + phC, mtC]);

  let svgC = [];
  [0.5, 0.6, 0.7, 0.8, 0.9, 1.0].forEach((t) => {
    svgC.push(`<line x1="${xC(t)}" y1="${mtC}" x2="${xC(t)}" y2="${mtC + phC}" stroke="${C.grid}" stroke-width="1" />`);
    svgC.push(`<text x="${xC(t)}" y="${mtC + phC + 14}" text-anchor="middle" class="tick-label">${t.toFixed(1)}</text>`);
  });
  [0.0, 0.15, 0.3, 0.45].forEach((t) => {
    svgC.push(`<line x1="${mlC}" y1="${yC(t)}" x2="${wC - mrC}" y2="${yC(t)}" stroke="${C.grid}" stroke-width="1" />`);
    svgC.push(`<text x="${mlC - 7}" y="${yC(t) + 3.2}" text-anchor="end" class="tick-label">${t.toFixed(2)}</text>`);
  });

  const drawPts = (key, col, op, r) => {
    const pts = SM[key].pts;
    for (const [px, py] of pts) {
      if (px < 0.44 || px > 1.02 || py < -0.04 || py > 0.58) continue;
      svgC.push(`<circle cx="${xC(px).toFixed(1)}" cy="${yC(py).toFixed(1)}" r="${r}" fill="${col}" fill-opacity="${op}" />`);
    }
  };
  drawPts("t2d_controls", C.subtle, 0.36, 2.2);
  drawPts("weight_loss_ref", C.teal, 0.36, 2.4);
  drawPts("ozempic_pre2021_other", C.amber, 0.62, 2.8);
  drawPts("ozempic_pre2021_ben", C.rose, 0.86, 3.3);

  const cT2d = SM.t2d_controls.centroid;
  const cWl = SM.weight_loss_ref.centroid;
  const cOz = SM.ozempic_pre2021_ben.centroid;
  svgC.push(`<defs><marker id="driftArr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M1,1.5 L8,5 L1,8.5" fill="none" stroke="${C.rose}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></marker></defs>`);
  svgC.push(`<path d="M${xC(cT2d[0]).toFixed(1)},${yC(cT2d[1]).toFixed(1)} Q${((xC(cT2d[0]) + xC(cOz[0])) / 2 - 20).toFixed(1)},${((yC(cT2d[1]) + yC(cOz[1])) / 2 - 22).toFixed(1)} ${xC(cOz[0]).toFixed(1)},${yC(cOz[1]).toFixed(1)}" fill="none" stroke="${C.rose}" stroke-width="2.2" marker-end="url(#driftArr)" />`);
  svgC.push(`<circle cx="${xC(cT2d[0]).toFixed(1)}" cy="${yC(cT2d[1]).toFixed(1)}" r="6" fill="${C.ink2}" stroke="#FFFFFF" stroke-width="2" />`);
  svgC.push(`<circle cx="${xC(cWl[0]).toFixed(1)}" cy="${yC(cWl[1]).toFixed(1)}" r="6.5" fill="${C.emerald}" stroke="#FFFFFF" stroke-width="2" />`);
  svgC.push(`<circle cx="${xC(cOz[0]).toFixed(1)}" cy="${yC(cOz[1]).toFixed(1)}" r="6" fill="${C.rose}" stroke="#FFFFFF" stroke-width="2" />`);

  svgC.push(`<line x1="${xC(cT2d[0]).toFixed(1)}" y1="${yC(cT2d[1]).toFixed(1)}" x2="${(xC(cT2d[0]) - 26).toFixed(1)}" y2="${(yC(cT2d[1]) - 36).toFixed(1)}" stroke="${C.ink2}" stroke-width="0.9" />`);
  svgC.push(`<line x1="${xC(cOz[0]).toFixed(1)}" y1="${yC(cOz[1]).toFixed(1)}" x2="${(xC(cOz[0]) + 18).toFixed(1)}" y2="${(yC(cOz[1]) - 38).toFixed(1)}" stroke="${C.rose}" stroke-width="0.9" />`);
  svgC.push(`<line x1="${xC(cWl[0]).toFixed(1)}" y1="${yC(cWl[1]).toFixed(1)}" x2="${(xC(cWl[0]) - 34).toFixed(1)}" y2="${(yC(cWl[1]) + 14).toFixed(1)}" stroke="${C.emerald}" stroke-width="0.9" />`);

  svgC.push(svgPill(xC(cT2d[0]) - 28, yC(cT2d[1]) - 38, "T2D Controls Centroid", { bg: "#FFFFFF", stroke: C.border, color: C.ink2, anchor: "end", fontSize: 8.2 }));
  svgC.push(svgPill(xC(cOz[0]) + 18, yC(cOz[1]) - 40, "Ozempic Pre-2021 (WL)", { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, anchor: "middle", fontSize: 8.2 }));
  svgC.push(svgPill(xC(cWl[0]) - 36, yC(cWl[1]) + 16, "Non-GLP-1 WL Anchor", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.emerald, anchor: "end", fontSize: 8.2 }));
  svgC.push(`<text x="${mlC + pwC / 2}" y="${hC - 2}" text-anchor="middle" class="ax-label">Exploratory Retrospective 2D Embedding (map_x vs map_y; ${SM.in_display_bounds_pct}% of points in view; excluded from ML models)</text>`);

  const dist = SM.distances_to_wl_centroid;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">TARGETED OFF-LABEL AUDIT (ALL 14 HYPOTHESES) &amp; EXPLORATORY SEMANTIC MAP</div>
        <h2 class="fig-title">Clinical Rating Signatures, 14-Hypothesis Off-Label Audit, and Pre-2021 Ozempic Map</h2>
        <p class="fig-subtitle">Primary-indication screening highlights oral minoxidil, zonisamide, venlafaxine, propranolol, gabapentin &amp; dulaglutide while showing all null boundaries</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.subtle}"></span>T2D Ctrl</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.teal}"></span>WL Anchor</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.amber}"></span>Ozempic (other)</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.rose}"></span>Ozempic (WL)</span>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:0.86fr 1.26fr;gap:12px;margin-bottom:12px;">
      <div class="panel" style="justify-content:space-between;">
        <div>
          <div class="panel-head">
            <div class="panel-title-wrap"><span class="panel-badge">A</span><h3 class="panel-title">Propranolol &amp; Minoxidil</h3></div>
            <span class="stat-pill">0–10 Rating</span>
          </div>
          <svg width="${wA}" height="${hA}" viewBox="0 0 ${wA} ${hA}">${svgA.join("")}</svg>
        </div>
        <div class="stat-strip" style="flex-direction:column;gap:4px;align-items:stretch;">
          <span class="metric-chip">Propranolol CV→Anx: <strong>${P.cv_anxiety_prr_vs_other_bb.toFixed(2)}×</strong> (z=${P.cv_anxiety_z.toFixed(1)})</span>
          <span class="metric-chip">Minoxidil Oral HTN (n=${M.oral_htn_n}): <strong>${M.oral_htn_hair_growth_pct.toFixed(1)}%</strong> (${M.oral_htn_hair_prr.toFixed(1)}×)</span>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><h3 class="panel-title">All 14 Pre-Specified Off-Label Hypotheses</h3></div>
          <span class="stat-pill" style="background:${C.tealSoft};border-color:${C.tealBorder};color:${C.tealDark};">Primary-Ind. Only</span>
        </div>
        <svg width="${wB}" height="${hB}" viewBox="0 0 ${wB} ${hB}">${svgB.join("")}</svg>
      </div>
    </div>
    <div class="panel">
      <div class="panel-head">
        <div class="panel-title-wrap"><span class="panel-badge">C</span><h3 class="panel-title">Exploratory Retrospective 2D Visualization: Pre-2021 Ozempic vs Non-GLP-1 WL Anchor</h3></div>
        <span class="stat-pill" style="background:${C.roseSoft};border-color:${C.roseBorder};color:${C.rose};">Δ=${dist.median_diff_oz_minus_t2d.toFixed(3)} · Block Boot CI [${dist.block_boot_ci95[0].toFixed(3)}, ${dist.block_boot_ci95[1].toFixed(3)}]</span>
      </div>
      <svg width="${wC}" height="${hC}" viewBox="0 0 ${wC} ${hC}">${svgC.join("")}</svg>
    </div>
  `;
  return wrapFigureHtml({ width: 880, bodyHtml });
}

const specs = [
  { stem: "fig_v2_1_corpus_flow_and_timeline", html: buildFig1() },
  { stem: "fig_v2_2_perceptibility_and_leadtime", html: buildFig2() },
  { stem: "fig_v2_3_event_study_and_spillover", html: buildFig3() },
  { stem: "fig_v2_4_polarity_trap_and_replication", html: buildFig4() },
  { stem: "fig_v2_5_nested_prediction_and_capture", html: buildFig5() },
  { stem: "fig_v2_6_offlabel_frontier_and_semantic_map", html: buildFig6() },
];

const manifest = [];
for (const s of specs) {
  const hp = path.join(TMP, `${s.stem}.html`);
  fs.writeFileSync(hp, s.html, "utf8");
  manifest.push({ html: hp, out_stem: path.join(PAPER, "figures", s.stem) });
}
const manPath = path.join(TMP, "manifest.json");
fs.writeFileSync(manPath, JSON.stringify(manifest, null, 2));
console.log(`Generated ${specs.length} modern D3 figure HTML specs for Drug Repurposing -> ${manPath}`);
