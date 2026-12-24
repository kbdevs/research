#!/usr/bin/env bun
/**
 * Modern D3 v7 / Inter vector 9-figure suite for Paper #4 (V3 Flagship Monograph):
 * "Co-Evolution of Fidelity-Preserving Adversarial Style Transfer and Multi-Head
 *  AI Text Detection: Scaling Laws, Alignment Pathologies, Commercial Head-to-Head
 *  Auditing, External Validation, and Mixed-Precision Deployment"
 * Sole author: Karsten Palmer.
 *
 * Reads strictly from `papers/humanizer-detection-coevolution/data/canonical_metrics.json`
 * and `papers/humanizer-detection-coevolution/data/humanizereval_2026_12_19.json`.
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
const PAPER = path.join(REPO, "papers/humanizer-detection-coevolution");
const FIG_DIR = path.join(PAPER, "figures");
const TMP = path.join(import.meta.dir, ".tmp/humanizer");
fs.mkdirSync(FIG_DIR, { recursive: true });
fs.mkdirSync(TMP, { recursive: true });

const cm = JSON.parse(
  fs.readFileSync(path.join(PAPER, "data/canonical_metrics.json"), "utf8")
);
const he = JSON.parse(
  fs.readFileSync(path.join(PAPER, "data/humanizereval_2026_12_19.json"), "utf8")
);

function fmtP(p) {
  if (p == null) return "—";
  if (p < 0.001) return `p=${p.toExponential(1).replace("e-0", "e-")}`;
  if (p < 0.01) return `p=${p.toFixed(4)}`;
  return `p=${p.toFixed(3)}`;
}

// =============================================================================
// FIG 1: 195-Iteration Fidelity-Stealth Pareto Frontier & Matched-27 Head-to-Head
// =============================================================================
function buildFig1() {
  const n112 = cm.pareto_evolution.n112.filter(
    (r) => r.gz != null && r.fact != null && !r.id.includes("emulate")
  );

  function phaseOf(r) {
    const f = String(r.family || "").toLowerCase();
    const id = String(r.id || "").toLowerCase();
    if (id.includes("v195") || id.includes("v194") || id.includes("v191") || id.includes("v190") || id.includes("v187") || id.includes("v188") || id.includes("v186")) {
      return "grpo123b";
    }
    if (id.includes("v189") || id.includes("v193") || f.includes("qwen4")) return "moe3b";
    if (/v1(5[1-9]|6[0-9]|7[0-9]|8[0-5])/.test(id)) return "dpo123b";
    if (id.includes("v148") || id.includes("v149") || id.includes("v150")) return "moe12b";
    if (id.includes("v143") || id.includes("v144") || id.includes("v145") || id.includes("v146") || id.includes("v147")) return "dense70b";
    if (id.includes("v135") || id.includes("v136") || id.includes("v137") || id.includes("v138") || id.includes("v139") || id.includes("v140") || id.includes("v141") || id.includes("v142")) return "dense24b";
    return "early27b";
  }

  const phaseColors = {
    early27b: C.slate,
    dense24b: "#94A3B8",
    dense70b: C.amber,
    moe12b: C.violet,
    moe3b: "#A855F7",
    dpo123b: C.teal,
    grpo123b: C.indigo,
  };

  const W1 = 446, H1 = 316;
  const m1 = { t: 18, r: 16, b: 42, l: 44 };
  const x1 = d3.scaleLinear().domain([10, 96]).range([m1.l, W1 - m1.r]);
  const y1 = d3.scaleLinear().domain([18, 98]).range([H1 - m1.b, m1.t]);

  const sorted = [...n112].sort((a, b) => b.gz - a.gz || b.fact - a.fact);
  const frontier = [];
  let maxFact = -1;
  for (const pt of sorted) {
    if (pt.fact > maxFact) {
      frontier.push(pt);
      maxFact = pt.fact;
    }
  }
  frontier.sort((a, b) => a.gz - b.gz);

  let s1 = "";
  s1 += `<rect x="${x1(78).toFixed(1)}" y="${y1(98).toFixed(1)}" width="${(x1(96) - x1(78)).toFixed(1)}" height="${(y1(80) - y1(98)).toFixed(1)}" fill="${C.emeraldSoft}" stroke="${C.emeraldBorder}" stroke-width="0.9" stroke-dasharray="3,2" rx="4" />`;
  s1 += `<text x="${x1(95).toFixed(1)}" y="${y1(95.8).toFixed(1)}" text-anchor="end" font-size="8.4" font-weight="650" fill="${C.tealDark}">Target Zone</text>`;
  s1 += `<text x="${x1(95).toFixed(1)}" y="${y1(92.4).toFixed(1)}" text-anchor="end" font-size="7.8" fill="${C.tealDark}">GZ ≥78% &amp; Fact ≥80%</text>`;

  for (const gx of [20, 40, 60, 80]) {
    s1 += `<line x1="${x1(gx).toFixed(1)}" y1="${m1.t}" x2="${x1(gx).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${x1(gx).toFixed(1)}" y="${H1 - m1.b + 14}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  for (const gy of [20, 40, 60, 80, 95]) {
    s1 += `<line x1="${m1.l}" y1="${y1(gy).toFixed(1)}" x2="${W1 - m1.r}" y2="${y1(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${m1.l - 7}" y="${(y1(gy) + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s1 += `<line x1="${m1.l}" y1="${m1.t}" x2="${m1.l}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - 7}" text-anchor="middle" class="ax-label">Live GPTZero 5.0b Human Rate — All-112 Suite (%)</text>`;
  s1 += `<text transform="translate(13,${(m1.t + H1 - m1.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">Evidence-Verified Factual Accuracy (gpt-4.1, %)</text>`;

  const fLine = d3.line().x((d) => x1(d.gz)).y((d) => y1(d.fact))(frontier);
  s1 += `<path d="${fLine}" fill="none" stroke="${C.indigo}" stroke-width="1.6" stroke-dasharray="4,2.5" opacity="0.7" />`;

  for (const pt of n112) {
    const ph = phaseOf(pt);
    const col = phaseColors[ph];
    const isChamp =
      pt.id === "v160a-mistral123b-shortwork-bal-clean-t102-mp030-pp04" ||
      pt.id === "v191s1-soup-mono-para-t102-mp020-pp09" ||
      pt.id === "v195b-fix297-ep2-para-t102-mp020-pp09";
    if (!isChamp) {
      s1 += `<circle cx="${x1(pt.gz).toFixed(1)}" cy="${y1(pt.fact).toFixed(1)}" r="2.7" fill="${col}" fill-opacity="0.58" stroke="#FFFFFF" stroke-width="0.45" />`;
    }
  }

  const landmarks = [
    { gz: cm.emulate_m27.gz_pct, fact: cm.emulate_m27.ev_f_pct, label: "emulate.so (M27: 77.8 / 44.4%)", col: C.rose, shape: "diamond", dx: -9, dy: 4, anchor: "end" },
    { gz: cm.models_all112.v143a_llama70b_sft.all112.gz_pct, fact: cm.models_all112.v143a_llama70b_sft.all112.ev_f_pct, label: "v143a 70B SFT (90.2%)", col: C.amber, shape: "circle", dx: 8, dy: 3, anchor: "start" },
    { gz: cm.models_all112.v148a_glm110b_simpo.all112.gz_pct, fact: cm.models_all112.v148a_glm110b_simpo.all112.ev_f_pct, label: "v148a 110B MoE SimPO", col: C.violet, shape: "circle", dx: -8, dy: 3, anchor: "end" },
    { gz: cm.models_all112.v189c_qwen4_nothink.all112.gz_pct, fact: cm.models_all112.v189c_qwen4_nothink.all112.ev_f_pct, label: "v189c 3B-MoE", col: "#A855F7", shape: "circle", dx: -9, dy: 3, anchor: "end" },
    { gz: cm.models_all112.v160a_champ_mp030.all112.gz_pct, fact: cm.models_all112.v160a_champ_mp030.all112.ev_f_pct, label: "v160a (83.0 / 83.9%)", col: C.teal, shape: "circle", dx: -44, dy: -16, anchor: "end", champ: true },
    { gz: cm.models_all112.v195b_grpo_bf16.all112.gz_pct, fact: cm.models_all112.v195b_grpo_bf16.all112.ev_f_pct, label: "v195b (79.5 / 87.5%)", col: C.indigo, shape: "circle", dx: -36, dy: -12, anchor: "end", champ: true },
  ];
  for (const lm of landmarks) {
    const cx = x1(lm.gz), cy = y1(lm.fact);
    if (lm.shape === "diamond") {
      const r = 5.4;
      s1 += `<polygon points="${cx},${cy - r} ${cx + r},${cy} ${cx},${cy + r} ${cx - r},${cy}" fill="${lm.col}" stroke="#FFFFFF" stroke-width="1.5" />`;
    } else {
      s1 += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${lm.champ ? 5.2 : 4.2}" fill="${lm.col}" stroke="#FFFFFF" stroke-width="1.6" />`;
    }
    if (lm.champ) {
      s1 += `<line x1="${cx.toFixed(1)}" y1="${cy.toFixed(1)}" x2="${(cx + lm.dx + 4).toFixed(1)}" y2="${(cy + lm.dy - 2).toFixed(1)}" stroke="${lm.col}" stroke-width="1.0" opacity="0.85" />`;
    }
    s1 += `<text x="${(cx + lm.dx).toFixed(1)}" y="${(cy + lm.dy).toFixed(1)}" text-anchor="${lm.anchor}" font-size="${lm.champ ? 8.6 : 8.1}" font-weight="${lm.champ ? 700 : 600}" fill="${lm.col}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3px;stroke-linejoin:round;">${esc(lm.label)}</text>`;
  }

  // Panel B: Matched-27 head-to-head grouped bars + Wilson 95% CIs
  const W2 = 382, H2 = 316;
  const m2 = { t: 22, r: 14, b: 56, l: 40 };
  const em = cm.emulate_m27;
  const m160 = cm.models_all112.v160a_champ_mp030.m27;
  const m160p = cm.models_all112.v160a_champ_mp025.m27;
  const mc = cm.mcnemar_tests.v160a_champ_mp030_vs_emulate_m27;

  const metrics = [
    { key: "gz", label: "Live\nGZ 5.0b", em: em.gz_pct, emCi: em.gz_ci, a: m160.gz_pct, aCi: m160.gz_ci, b: m160p.gz_pct, bCi: m160p.gz_ci, sig: "ns" },
    { key: "pg", label: "Live\nPG 4.1", em: em.pg_pct, emCi: em.pg_ci, a: m160.pg_pct, aCi: m160.pg_ci, b: m160p.pg_pct, bCi: m160p.pg_ci, sig: "tie" },
    { key: "fact", label: "EvFact\n(gpt-4.1)", em: em.ev_f_pct, emCi: em.ev_f_ci, a: m160.ev_f_pct, aCi: m160.ev_f_ci, b: m160p.ev_f_pct, bCi: m160p.ev_f_ci, sig: fmtP(mc.ev_fact.p_exact) },
    { key: "mech", label: "EvMech\n(gpt-4.1)", em: em.ev_m_pct, emCi: em.ev_m_ci, a: m160.ev_m_pct, aCi: m160.ev_m_ci, b: m160p.ev_m_pct, bCi: m160p.ev_m_ci, sig: fmtP(mc.ev_mech.p_exact) },
    { key: "all4", label: "All-4\nJoint", em: em.all4_pct, emCi: em.all4_ci, a: m160.all4_pct, aCi: m160.all4_ci, b: m160p.all4_pct, bCi: m160p.all4_ci, sig: fmtP(mc.all4_joint.p_exact) },
  ];

  const x2 = d3.scaleBand().domain(metrics.map((m) => m.key)).range([m2.l, W2 - m2.r]).paddingInner(0.24).paddingOuter(0.10);
  const y2 = d3.scaleLinear().domain([0, 108]).range([H2 - m2.b, m2.t]);

  let s2 = "";
  for (const gy of [0, 25, 50, 75, 100]) {
    s2 += `<line x1="${m2.l}" y1="${y2(gy).toFixed(1)}" x2="${W2 - m2.r}" y2="${y2(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${m2.l - 6}" y="${(y2(gy) + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  s2 += `<line x1="${m2.l}" y1="${H2 - m2.b}" x2="${W2 - m2.r}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.2" />`;

  const bw = x2.bandwidth() / 3 - 2;
  for (const mt of metrics) {
    const gx = x2(mt.key);
    const series = [
      { v: mt.em, ci: mt.emCi, col: C.rose, off: 0 },
      { v: mt.a, ci: mt.aCi, col: C.teal, off: bw + 2 },
      { v: mt.b, ci: mt.bCi, col: C.indigo, off: 2 * (bw + 2) },
    ];
    for (const se of series) {
      const bx = gx + se.off;
      s2 += svgRoundedBarV(bx, y2(se.v), y2(0), bw, se.col, { r: 2.8, opacity: 0.9 });
      const cx = bx + bw / 2;
      s2 += `<line x1="${cx.toFixed(1)}" y1="${y2(se.ci[1]).toFixed(1)}" x2="${cx.toFixed(1)}" y2="${y2(se.ci[0]).toFixed(1)}" stroke="${C.ink}" stroke-width="1.0" opacity="0.55" />`;
    }
    const midX = gx + x2.bandwidth() / 2;
    if (mt.sig.startsWith("p=")) {
      s2 += svgPill(midX, m2.t - 6, mt.sig, { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 7.4, mono: true });
    }
    mt.label.split("\n").forEach((ln, idx) => {
      s2 += `<text x="${midX.toFixed(1)}" y="${H2 - m2.b + 14 + idx * 11}" text-anchor="middle" font-size="8.8" font-weight="${mt.key === "all4" ? 700 : 550}" fill="${C.ink2}">${esc(ln)}</text>`;
    });
  }
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 6}" text-anchor="middle" class="ax-label">Matched-27 Work Humanizer Benchmark (exact McNemar p)</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 1 · Empirical Evolution &amp; Commercial Head-to-Head</div>
        <h2 class="fig-title">195-Iteration Fidelity–Stealth Frontier and Matched Commercial Comparison</h2>
        <p class="fig-subtitle">Panel A maps 225 evaluated K=1 checkpoints across seven architecture phases on the frozen All-112 suite; Panel B compares champion v160a against emulate.so on Matched-27 business texts.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>122.6B GRPO</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.teal}"></span>122.6B KL-DPO</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.amber}"></span>70B Dense</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.violet}"></span>Sparse MoE</span>
        <span class="legend-item"><span class="legend-swatch diamond" style="background:${C.rose}"></span>emulate.so</span>
      </div>
    </div>
    <div class="grid-2" style="grid-template-columns: 1.16fr 1fr;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">All-112 Pareto Evolution (225 Runs)</div><div class="panel-sub">Live GPTZero 5.0b vs. quote-verified gpt-4.1 factual accuracy</div></div></div>
          <span class="stat-pill">${(cm.cache_totals.live_gz5_ok + cm.cache_totals.live_pg41_ok).toLocaleString()} valid live calls</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Matched-27 Work Humanizer (n = 27)</div><div class="panel-sub">Red: emulate.so · Teal: v160a (mp030) · Blue: v160a (mp025)</div></div></div>
          <span class="stat-pill">3.4×–4.0× All-4</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>
    <div class="stat-strip">
      <div class="metric-chip">emulate.so All-4: <strong>${em.all4_h}/27 (${em.all4_pct.toFixed(1)}%)</strong></div>
      <div class="metric-chip">v160a (mp030) All-4: <strong>${m160.all4_h}/27 (${m160.all4_pct.toFixed(1)}%, p=4.9e-4)</strong></div>
      <div class="metric-chip">v160a (mp025) All-4: <strong>${m160p.all4_h}/27 (${m160p.all4_pct.toFixed(1)}%, p=6.1e-5)</strong></div>
      <div class="metric-chip">v195b-NVFP4 M27 GZ5: <strong>${cm.models_all112.v195b_nvfp4_ptq.m27.gz_h}/27 (${cm.models_all112.v195b_nvfp4_ptq.m27.gz_pct.toFixed(1)}%)</strong></div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 2: Active-Parameter Capacity Scaling Law (Dense vs MoE) & stu30 Champions
// =============================================================================
function buildFig2() {
  const m = cm.models_all112;
  const pts = [
    { name: "Qwen4-35B-A3B\n(no-think, v189c)", activeB: 3.0, moe: true, fact: m.v189c_qwen4_nothink.all112.ev_f_pct, dx: 8, dy: -16, anchor: "start" },
    { name: "Qwen4-35B-A3B\n(<think>, v193c final)", activeB: 3.0, moe: true, fact: m.v193c_qwen4_think_final.all112.ev_f_pct, dx: 8, dy: 12, anchor: "start" },
    { name: "GLM-4.5-Air (110.5B)\nKL-DPO (v150b)", activeB: 12.0, moe: true, fact: m.v150b_glm110b_kldpo.all112.ev_f_pct, dx: 8, dy: 8, anchor: "start" },
    { name: "GLM-4.5-Air (110.5B)\nSimPO (v148a)", activeB: 12.0, moe: true, fact: m.v148a_glm110b_simpo.all112.ev_f_pct, dx: 8, dy: 2, anchor: "start" },
    { name: "Mistral-24B Base\n(v142a)", activeB: 24.0, moe: false, fact: m.v142a_mistral24b_eossimpo.all112.ev_f_pct, dx: -8, dy: -14, anchor: "end" },
    { name: "Qwen3.8-27B\n(v133s-65/35)", activeB: 27.0, moe: false, fact: m.v133s65_soup_27b.all112.ev_f_pct, dx: 6, dy: 15, anchor: "start" },
    { name: "Llama-3.1-70B\n(v147b EDist)", activeB: 70.0, moe: false, fact: m.v147b_llama70b_edist.all112.ev_f_pct, dx: -8, dy: 14, anchor: "end" },
    { name: "Mistral-Large 122.6B\n(v160a KL-DPO)", activeB: 122.6, moe: false, fact: m.v160a_champ_mp030.all112.ev_f_pct, dx: -9, dy: 12, anchor: "end" },
    { name: "Mistral-Large 122.6B\n(v195b GRPO)", activeB: 122.6, moe: false, fact: m.v195b_grpo_bf16.all112.ev_f_pct, dx: -9, dy: -10, anchor: "end" },
  ];

  const W1 = 446, H1 = 316;
  const m1 = { t: 20, r: 22, b: 44, l: 44 };
  const x1 = d3.scaleLog().domain([2.2, 165]).range([m1.l, W1 - m1.r]);
  const y1 = d3.scaleLinear().domain([15, 96]).range([H1 - m1.b, m1.t]);

  let s1 = "";
  s1 += `<rect x="${m1.l}" y="${y1(62).toFixed(1)}" width="${(x1(18) - m1.l).toFixed(1)}" height="${(y1(18) - y1(62)).toFixed(1)}" fill="${C.violetSoft}" stroke="${C.violetBorder}" stroke-width="0.9" stroke-dasharray="3,2" rx="4" />`;
  s1 += `<text x="${(m1.l + 6).toFixed(1)}" y="${y1(21).toFixed(1)}" font-size="8.0" font-weight="620" fill="${C.violet}">Sparse MoE Ceiling (≤60.4% EvFact)</text>`;

  for (const gx of [3, 12, 24, 70, 122.6]) {
    s1 += `<line x1="${x1(gx).toFixed(1)}" y1="${m1.t}" x2="${x1(gx).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${x1(gx).toFixed(1)}" y="${H1 - m1.b + 14}" text-anchor="middle" class="tick-label">${gx === 122.6 ? "123B" : gx + "B"}</text>`;
  }
  for (const gy of [20, 40, 60, 80, 95]) {
    s1 += `<line x1="${m1.l}" y1="${y1(gy).toFixed(1)}" x2="${W1 - m1.r}" y2="${y1(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${m1.l - 7}" y="${(y1(gy) + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s1 += `<line x1="${m1.l}" y1="${m1.t}" x2="${m1.l}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;

  const denseBest = [
    { activeB: 3.0, fact: m.v189c_qwen4_nothink.all112.ev_f_pct },
    { activeB: 12.0, fact: m.v150b_glm110b_kldpo.all112.ev_f_pct },
    { activeB: 24.0, fact: m.v142a_mistral24b_eossimpo.all112.ev_f_pct },
    { activeB: 27.0, fact: m.v133s65_soup_27b.all112.ev_f_pct },
    { activeB: 70.0, fact: m.v147b_llama70b_edist.all112.ev_f_pct },
    { activeB: 122.6, fact: m.v195b_grpo_bf16.all112.ev_f_pct },
  ];
  s1 += `<path d="${d3.line().x((d) => x1(d.activeB)).y((d) => y1(d.fact))(denseBest)}" fill="none" stroke="${C.indigo}" stroke-width="1.5" stroke-dasharray="4,2.5" opacity="0.65" />`;

  for (const pt of pts) {
    const cx = x1(pt.activeB), cy = y1(pt.fact);
    const col = pt.moe ? C.violet : (pt.activeB > 100 ? C.indigo : C.teal);
    if (pt.moe) {
      const r = 5.0;
      s1 += `<rect x="${(cx - r).toFixed(1)}" y="${(cy - r).toFixed(1)}" width="${2 * r}" height="${2 * r}" rx="1.8" fill="${col}" stroke="#FFFFFF" stroke-width="1.5" />`;
    } else {
      s1 += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${pt.activeB > 100 ? 5.6 : 4.8}" fill="${col}" stroke="#FFFFFF" stroke-width="1.5" />`;
    }
    pt.name.split("\n").forEach((ln, idx) => {
      s1 += `<text x="${(cx + pt.dx).toFixed(1)}" y="${(cy + pt.dy + idx * 9.5).toFixed(1)}" text-anchor="${pt.anchor}" font-size="7.9" font-weight="${pt.activeB > 100 ? 680 : 540}" fill="${col}">${esc(ln)}</text>`;
    });
  }
  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - 7}" text-anchor="middle" class="ax-label">Active Parameters per Token (Log Scale, Billions)</text>`;
  s1 += `<text transform="translate(13,${(m1.t + H1 - m1.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">All-112 EvFact at High Stealth (70–88% GZ5, %)</text>`;

  const st = cm.models_stu30;
  const rows = [
    { label: "panda-1 (3B MoE)", gz: st.v189z_panda1_t090.summary.gz_pct, pg: null, fact: st.v189z_panda1_t090.summary.ev_f_pct, all4: null },
    { label: "v189c (3B MoE)", gz: st.v189c_qwen4.summary.gz_pct, pg: null, fact: st.v189c_qwen4.summary.ev_f_pct, all4: null },
    { label: "v193c ck130 (<think>)", gz: st.v193c_qwen4_think.summary.gz_pct, pg: null, fact: st.v193c_qwen4_think.summary.ev_f_pct, all4: null },
    { label: "v160a (123B DPO)", gz: st.v160a_mp030.summary.gz_pct, pg: st.v160a_mp030.summary.pg_pct80, fact: st.v160a_mp030.summary.ev_f_pct, all4: st.v160a_mp030.summary.all4_pct80 },
    { label: "v162a (123B PG80)", gz: st.v162a_mp030.summary.gz_pct, pg: st.v162a_mp030.summary.pg_pct80, fact: st.v162a_mp030.summary.ev_f_pct, all4: st.v162a_mp030.summary.all4_pct80 },
    { label: "v191s1 (123B Soup)", gz: st.v191s1_mono.summary.gz_pct, pg: st.v191s1_mono.summary.pg_pct80, fact: st.v191s1_mono.summary.ev_f_pct, all4: st.v191s1_mono.summary.all4_pct80 },
    { label: "v195b (123B GRPO)", gz: st.v195b_bf16.summary.gz_pct, pg: st.v195b_bf16.summary.pg_pct80, fact: st.v195b_bf16.summary.ev_f_pct, all4: st.v195b_bf16.summary.all4_pct80 },
  ];

  const W2 = 382, H2 = 316;
  const m2 = { t: 28, r: 16, b: 36, l: 108 };
  const x2 = d3.scaleLinear().domain([0, 104]).range([m2.l, W2 - m2.r]);
  const y2 = d3.scaleBand().domain(rows.map((r) => r.label)).range([m2.t, H2 - m2.b]).padding(0.28);

  let s2 = "";
  for (const gx of [0, 25, 50, 75, 100]) {
    s2 += `<line x1="${x2(gx).toFixed(1)}" y1="${m2.t}" x2="${x2(gx).toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${x2(gx).toFixed(1)}" y="${H2 - m2.b + 13}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  const leg2 = [
    { t: "Live GZ5", col: C.indigo, sh: "sq" },
    { t: "PG41≥80%", col: C.teal, sh: "circ" },
    { t: "EvFact", col: C.amber, sh: "dia" },
    { t: "All-4 Live", col: C.emerald, sh: "bar" },
  ];
  let lx = m2.l;
  for (const lg of leg2) {
    if (lg.sh === "bar") s2 += `<rect x="${lx}" y="8" width="10" height="6" rx="1.5" fill="${lg.col}" fill-opacity="0.35" stroke="${lg.col}" stroke-width="1" />`;
    else if (lg.sh === "sq") s2 += `<rect x="${lx + 1}" y="7.5" width="7" height="7" rx="1.5" fill="${lg.col}" />`;
    else if (lg.sh === "dia") s2 += `<polygon points="${lx + 4.5},7 ${lx + 8.5},11 ${lx + 4.5},15 ${lx + 0.5},11" fill="${lg.col}" />`;
    else s2 += `<circle cx="${lx + 4.5}" cy="11" r="3.6" fill="${lg.col}" />`;
    s2 += `<text x="${lx + 12}" y="14" font-size="8.2" font-weight="580" fill="${C.ink2}">${lg.t}</text>`;
    lx += lg.t.length * 5.2 + 22;
  }

  for (const row of rows) {
    const cy = y2(row.label) + y2.bandwidth() / 2;
    s2 += `<line x1="${m2.l}" y1="${cy.toFixed(1)}" x2="${W2 - m2.r}" y2="${cy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${m2.l - 7}" y="${(cy + 3.2).toFixed(1)}" text-anchor="end" font-size="8.8" font-weight="${row.label.includes("123B") ? 650 : 500}" fill="${C.ink2}">${esc(row.label)}</text>`;
    if (row.all4 != null) {
      s2 += svgRoundedBarH(x2(0), x2(row.all4), cy - 6.5, 13, C.emerald, { r: 3, opacity: 0.22, stroke: C.emerald });
      s2 += `<text x="${(x2(row.all4) - 4).toFixed(1)}" y="${(cy + 3.0).toFixed(1)}" text-anchor="end" font-size="7.6" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.tealDark}">${row.all4.toFixed(0)}%</text>`;
    }
    if (row.fact != null) {
      const fx = x2(row.fact), r = 4.6;
      s2 += `<polygon points="${fx},${cy - r} ${fx + r},${cy} ${fx},${cy + r} ${fx - r},${cy}" fill="${C.amber}" stroke="#FFFFFF" stroke-width="1.2" />`;
    }
    if (row.pg != null) s2 += `<circle cx="${x2(row.pg).toFixed(1)}" cy="${(cy - 3).toFixed(1)}" r="4.0" fill="${C.teal}" stroke="#FFFFFF" stroke-width="1.2" />`;
    if (row.gz != null) {
      const gx = x2(row.gz);
      s2 += `<rect x="${(gx - 3.6).toFixed(1)}" y="${(cy - 0.6).toFixed(1)}" width="7.2" height="7.2" rx="1.4" fill="${C.indigo}" stroke="#FFFFFF" stroke-width="1.2" />`;
    }
  }
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 6}" text-anchor="middle" class="ax-label">Held-Out Academic Suite (student_docs_30, n = 30)</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 2 · Capacity Scaling Law Across Seven Architectures</div>
        <h2 class="fig-title">Active-Parameter Density Governs Factual Preservation Under Adversarial Style Transfer</h2>
        <p class="fig-subtitle">Sparse MoEs (3B–12B active) match high detector evasion but saturate ≤60.4% EvFact; scaling all-active dense capacity to 122.6B breaks through to 83.9–87.5% EvFact.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>122.6B Dense</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.teal}"></span>24B–70B Dense</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.violet}"></span>Sparse MoE (3B/12B active)</span>
      </div>
    </div>
    <div class="grid-2" style="grid-template-columns: 1.15fr 1fr;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Active Params vs. Factual Fidelity</div><div class="panel-sub">All-112 EvFact at matched high live GPTZero 5.0b stealth</div></div></div>
          <span class="stat-pill">+27.1 pp dense gain</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Held-Out Academic Suite (n = 30)</div><div class="panel-sub">122.6B GRPO/Soup vs. 3B-active MoE &amp; external panda-1</div></div></div>
          <span class="stat-pill">v195b: 86.7% Live Joint</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>
    <div class="stat-strip">
      <div class="metric-chip">3B-MoE ceiling (v189c/v193c): <strong>57.8–60.4% EvFact</strong></div>
      <div class="metric-chip">12B-MoE 110.5B total (v150b): <strong>57.3% EvFact</strong></div>
      <div class="metric-chip">122.6B Dense (v195b): <strong>87.5% All-112 EvFact</strong></div>
      <div class="metric-chip">v191s1 / v195b stu30 All-4 (≥80%): <strong>70.0% / 66.7%</strong></div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 3: Four Mechanistically Isolated Alignment Pathologies & Surgical Fixes
// =============================================================================
function buildFig3() {
  const m = cm.models_all112;
  const W = 408, H = 205;

  const bSeries = [
    { k: "v152b", br: m.v152b_mistral123b_r2.all112.spurious_bracket_docs, mech: m.v152b_mistral123b_r2.all112.ev_m_pct },
    { k: "v154a", br: m.v154a_mistral123b_r3.all112.spurious_bracket_docs, mech: m.v154a_mistral123b_r3.all112.ev_m_pct },
    { k: "v155a", br: m.v155a_mistral123b_sic.all112.spurious_bracket_docs, mech: m.v155a_mistral123b_sic.all112.ev_m_pct },
    { k: "v156a*", br: m.v156a_mistral123b_disp.all112.spurious_bracket_docs, mech: m.v156a_mistral123b_disp.all112.ev_m_pct },
    { k: "v157a", br: m.v157a_mistral123b_surg.all112.spurious_bracket_docs, mech: m.v157a_mistral123b_surg.all112.ev_m_pct },
    { k: "v157b", br: m.v157b_mistral123b_surg.all112.spurious_bracket_docs, mech: m.v157b_mistral123b_surg.all112.ev_m_pct },
    { k: "v160a", br: m.v160a_champ_mp030.all112.spurious_bracket_docs, mech: m.v160a_champ_mp030.all112.ev_m_pct },
    { k: "v195b", br: m.v195b_grpo_bf16.all112.spurious_bracket_docs, mech: m.v195b_grpo_bf16.all112.ev_m_pct },
  ];
  const mA = { t: 22, r: 38, b: 32, l: 36 };
  const xA = d3.scaleBand().domain(bSeries.map((d) => d.k)).range([mA.l, W - mA.r]).padding(0.32);
  const yAb = d3.scaleLinear().domain([0, 66]).range([H - mA.b, mA.t]);
  const yAm = d3.scaleLinear().domain([60, 102]).range([H - mA.b, mA.t]);
  let sA = "";
  for (const gy of [0, 20, 40, 60]) {
    sA += `<line x1="${mA.l}" y1="${yAb(gy).toFixed(1)}" x2="${W - mA.r}" y2="${yAb(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sA += `<text x="${mA.l - 5}" y="${(yAb(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}</text>`;
  }
  for (const gy of [70, 85, 100]) {
    sA += `<text x="${W - mA.r + 5}" y="${(yAm(gy) + 3).toFixed(1)}" text-anchor="start" font-size="8.4" fill="${C.teal}">${gy}%</text>`;
  }
  const divX = (xA("v156a*") + xA.bandwidth() + xA("v157a")) / 2;
  sA += `<line x1="${divX.toFixed(1)}" y1="${mA.t}" x2="${divX.toFixed(1)}" y2="${H - mA.b}" stroke="${C.emerald}" stroke-width="1.2" stroke-dasharray="3,2" />`;
  sA += svgPill(divX + 62, mA.t + 6, "br_ul + SumLP (p=1.4e-17)", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 7.4, mono: true });
  for (const b of bSeries) {
    const bx = xA(b.k);
    if (b.br > 0) sA += svgRoundedBarV(bx, yAb(b.br), yAb(0), xA.bandwidth(), C.rose, { r: 2.5, opacity: 0.85 });
    const insideBar = b.k === "v154a";
    const ly = insideBar ? yAb(b.br) + 12 : yAb(b.br) - 4;
    const lcol = insideBar ? "#FFFFFF" : (b.br > 0 ? C.rose : C.emerald);
    sA += `<text x="${(bx + xA.bandwidth() / 2).toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" font-size="8.0" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${lcol}">${b.br}</text>`;
    sA += `<text x="${(bx + xA.bandwidth() / 2).toFixed(1)}" y="${H - mA.b + 13}" text-anchor="middle" font-size="8.2" fill="${C.ink2}">${b.k}</text>`;
  }
  sA += `<path d="${d3.line().x((d) => xA(d.k) + xA.bandwidth() / 2).y((d) => yAm(d.mech))(bSeries)}" fill="none" stroke="${C.teal}" stroke-width="1.9" />`;
  for (const b of bSeries) sA += `<circle cx="${(xA(b.k) + xA.bandwidth() / 2).toFixed(1)}" cy="${yAm(b.mech).toFixed(1)}" r="3.2" fill="${C.teal}" stroke="#FFFFFF" stroke-width="1.2" />`;
  sA += `<text x="${(mA.l + W - mA.r) / 2}" y="${H - 4}" text-anchor="middle" font-size="8.4" fill="${C.muted}">*v156a had 0/1,207 chosen brackets yet spiked to 57/112 via |dl| displacement</text>`;

  const kindCol = { proxy: C.slate, fail: C.rose, amber: C.amber, pass: C.emerald };
  const pBars = cm.proxy_goodhart_ablations.map((d) => ({ lbl: `${d.lbl}\n${d.sub}`, val: d.val, col: kindCol[d.kind] || C.slate }));
  const mB = { t: 12, r: 40, b: 24, l: 112 };
  const xB = d3.scaleLinear().domain([0, 105]).range([mB.l, W - mB.r]);
  const yB = d3.scaleBand().domain(pBars.map((d) => d.lbl)).range([mB.t, H - mB.b]).padding(0.24);
  let sB = "";
  for (const gx of [0, 25, 50, 75, 100]) {
    sB += `<line x1="${xB(gx).toFixed(1)}" y1="${mB.t}" x2="${xB(gx).toFixed(1)}" y2="${H - mB.b}" stroke="${C.grid}" stroke-width="1" />`;
    sB += `<text x="${xB(gx).toFixed(1)}" y="${H - mB.b + 12}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  for (const pb of pBars) {
    const by = yB(pb.lbl);
    sB += svgRoundedBarH(xB(0), xB(pb.val), by, yB.bandwidth(), pb.col, { r: 3, opacity: 0.9 });
    sB += `<text x="${(xB(pb.val) + 5).toFixed(1)}" y="${(by + yB.bandwidth() / 2 + 3.2).toFixed(1)}" font-size="8.4" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${pb.col}">${pb.val.toFixed(1)}%</text>`;
    const lns = pb.lbl.split("\n");
    sB += `<text x="${mB.l - 6}" y="${(by + yB.bandwidth() / 2 - 1.5).toFixed(1)}" text-anchor="end" font-size="8.0" font-weight="600" fill="${C.ink2}">${esc(lns[0])}</text>`;
    sB += `<text x="${mB.l - 6}" y="${(by + yB.bandwidth() / 2 + 8.0).toFixed(1)}" text-anchor="end" font-size="7.4" fill="${C.muted}">${esc(lns[1])}</text>`;
  }

  const decPts = cm.decoding_sweep_70b.map((d) => ({ lbl: `${d.lbl}\n${d.sub}`, gz: d.gz, cgg: d.cgg, fact: d.fact }));
  const mC = { t: 20, r: 16, b: 36, l: 38 };
  const xC = d3.scalePoint().domain(decPts.map((d) => d.lbl)).range([mC.l + 14, W - mC.r - 14]);
  const yC = d3.scaleLinear().domain([25, 90]).range([H - mC.b, mC.t]);
  let sC = "";
  for (const gy of [30, 50, 70, 85]) {
    sC += `<line x1="${mC.l}" y1="${yC(gy).toFixed(1)}" x2="${W - mC.r}" y2="${yC(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sC += `<text x="${mC.l - 5}" y="${(yC(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  for (const ls of [{ key: "gz", col: C.indigo }, { key: "cgg", col: C.teal }, { key: "fact", col: C.amber }]) {
    sC += `<path d="${d3.line().x((d) => xC(d.lbl)).y((d) => yC(d[ls.key]))(decPts)}" fill="none" stroke="${ls.col}" stroke-width="2.0" />`;
    for (const dp of decPts) sC += `<circle cx="${xC(dp.lbl).toFixed(1)}" cy="${yC(dp[ls.key]).toFixed(1)}" r="3.4" fill="${ls.col}" stroke="#FFFFFF" stroke-width="1.2" />`;
  }
  for (const dp of decPts) {
    const lns = dp.lbl.split("\n");
    sC += `<text x="${xC(dp.lbl).toFixed(1)}" y="${H - mC.b + 12}" text-anchor="middle" font-size="7.6" font-weight="600" fill="${C.ink2}">${lns[0]}</text>`;
    sC += `<text x="${xC(dp.lbl).toFixed(1)}" y="${H - mC.b + 21}" text-anchor="middle" font-size="7.2" fill="${C.muted}">${lns[1]}</text>`;
  }
  const lastDec = decPts[decPts.length - 1];
  sC += `<text x="${xC(lastDec.lbl).toFixed(1)}" y="${(yC(lastDec.gz) - 7).toFixed(1)}" text-anchor="end" font-size="7.8" font-weight="700" fill="${C.indigo}">All-112 +20.5 pp</text>`;
  sC += `<text x="${xC(lastDec.lbl).toFixed(1)}" y="${(yC(lastDec.cgg) - 7).toFixed(1)}" text-anchor="end" font-size="7.8" font-weight="700" fill="${C.teal}">CGG +39.4 pp</text>`;
  sC += `<text x="${xC(lastDec.lbl).toFixed(1)}" y="${(yC(lastDec.fact) + 12).toFixed(1)}" text-anchor="end" font-size="7.8" font-weight="700" fill="${C.amber}">EvFact −25.3 pp</text>`;

  const depPts = cm.dpo_depth_trajectory.map((d) => ({ lbl: `${d.lbl}\n${d.sub}`, fact: d.fact, mech: d.mech, gz: d.gz }));
  const mD = { t: 20, r: 16, b: 36, l: 38 };
  const xD = d3.scalePoint().domain(depPts.map((d) => d.lbl)).range([mD.l + 14, W - mD.r - 14]);
  const yD = d3.scaleLinear().domain([48, 105]).range([H - mD.b, mD.t]);
  let sD = "";
  for (const gy of [55, 70, 85, 100]) {
    sD += `<line x1="${mD.l}" y1="${yD(gy).toFixed(1)}" x2="${W - mD.r}" y2="${yD(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sD += `<text x="${mD.l - 5}" y="${(yD(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  const rxD = (xD("v165a\n(DPO #10)") + xD("v166-sft\n(Reset #0)")) / 2;
  sD += `<line x1="${rxD.toFixed(1)}" y1="${mD.t}" x2="${rxD.toFixed(1)}" y2="${H - mD.b}" stroke="${C.emerald}" stroke-width="1.2" stroke-dasharray="3,2" />`;
  sD += svgPill(rxD + 44, mD.t + 6, "SFT Reset (Depth 10→0)", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 7.4, mono: true });
  for (const ls of [{ key: "mech", col: C.teal }, { key: "fact", col: C.amber }, { key: "gz", col: C.indigo }]) {
    sD += `<path d="${d3.line().x((d) => xD(d.lbl)).y((d) => yD(d[ls.key]))(depPts)}" fill="none" stroke="${ls.col}" stroke-width="1.9" />`;
    for (const dp of depPts) sD += `<circle cx="${xD(dp.lbl).toFixed(1)}" cy="${yD(dp[ls.key]).toFixed(1)}" r="3.2" fill="${ls.col}" stroke="#FFFFFF" stroke-width="1.1" />`;
  }
  for (const dp of depPts) {
    const lns = dp.lbl.split("\n");
    sD += `<text x="${xD(dp.lbl).toFixed(1)}" y="${H - mD.b + 12}" text-anchor="middle" font-size="7.4" font-weight="600" fill="${C.ink2}">${lns[0]}</text>`;
    sD += `<text x="${xD(dp.lbl).toFixed(1)}" y="${H - mD.b + 21}" text-anchor="middle" font-size="7.0" fill="${C.muted}">${lns[1]}</text>`;
  }

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 4 · Mechanistic Alignment Pathologies</div>
        <h2 class="fig-title">Four Failure Modes in Preference Optimization and Their Surgical Remediations</h2>
        <p class="fig-subtitle">Controlled ablations isolating likelihood displacement ([sic] spillover), local-proxy Goodhart divergence, decoding-entropy sharpness, and stacked-DPO depth saturation.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch line" style="background:${C.indigo}"></span>Live GZ5</span>
        <span class="legend-item"><span class="legend-swatch line" style="background:${C.teal}"></span>EvMech / CGG</span>
        <span class="legend-item"><span class="legend-swatch line" style="background:${C.amber}"></span>EvFact</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Failure / Brackets</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Likelihood Displacement &amp; [sic] Unlikelihood</div><div class="panel-sub">Spurious bracket docs (/112, bars) &amp; EvMech % (line)</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sA}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Proxy Goodharting &amp; Gradient Cancellation</div><div class="panel-sub">Local proxy optimism vs. live API &amp; rejected_GZ==0 fix</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sB}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">C</span><div><div class="panel-title">Decoding-Entropy Mechanism (Frozen 70B)</div><div class="panel-sub">Identical v146a weights swept over (T, min_p, penalty)</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sC}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">D</span><div><div class="panel-title">Stacked-DPO Collapse vs. Pure-SFT Reset</div><div class="panel-sub">student_docs_30 EvMech (teal), EvFact (amber), GZ5 (blue)</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sD}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 4 (NEW V2): Error-Mode Anatomy & Short-vs-Long Benchmark Trap
// =============================================================================
function buildFig4() {
  const et = cm.error_taxonomy;
  const rowsA = [
    { k: "emulate_m27", lbl: "emulate.so (M27)", factFail: 100 * et.emulate_m27.ev_fact_fail / et.emulate_m27.ev_n, inv: 100 * et.emulate_m27.ev_invented / et.emulate_m27.ev_n, mechFail: 100 * et.emulate_m27.ev_mech_fail / et.emulate_m27.ev_n, note: "11/27 inv." },
    { k: "v156a_mistral123b_disp", lbl: "v156a (DPO disp.)", factFail: 100 * et.v156a_mistral123b_disp.ev_fact_fail / et.v156a_mistral123b_disp.ev_n, inv: 100 * et.v156a_mistral123b_disp.ev_invented / et.v156a_mistral123b_disp.ev_n, mechFail: 100 * et.v156a_mistral123b_disp.ev_mech_fail / et.v156a_mistral123b_disp.ev_n, note: "57 br / 40 num" },
    { k: "v189c_qwen4_nothink", lbl: "v189c (3B MoE)", factFail: 100 * et.v189c_qwen4_nothink.ev_fact_fail / et.v189c_qwen4_nothink.ev_n, inv: 100 * et.v189c_qwen4_nothink.ev_invented / et.v189c_qwen4_nothink.ev_n, mechFail: 100 * et.v189c_qwen4_nothink.ev_mech_fail / et.v189c_qwen4_nothink.ev_n, note: "25 inv / 37 num" },
    { k: "v193c_qwen4_think_ck130", lbl: "v193c (ck130 <think>)", factFail: 100 * et.v193c_qwen4_think_ck130.ev_fact_fail / et.v193c_qwen4_think_ck130.ev_n, inv: 100 * et.v193c_qwen4_think_ck130.ev_invented / et.v193c_qwen4_think_ck130.ev_n, mechFail: 100 * et.v193c_qwen4_think_ck130.ev_mech_fail / et.v193c_qwen4_think_ck130.ev_n, note: "29 inv / 9 len" },
    { k: "v160a_champ_mp030", lbl: "v160a (123B DPO)", factFail: 100 * et.v160a_champ_mp030.ev_fact_fail / et.v160a_champ_mp030.ev_n, inv: 100 * et.v160a_champ_mp030.ev_invented / et.v160a_champ_mp030.ev_n, mechFail: 100 * et.v160a_champ_mp030.ev_mech_fail / et.v160a_champ_mp030.ev_n, note: "0 br / 8 len" },
    { k: "v191s1_soup_champ", lbl: "v191s1 (123B Soup)", factFail: 100 * et.v191s1_soup_champ.ev_fact_fail / et.v191s1_soup_champ.ev_n, inv: 100 * et.v191s1_soup_champ.ev_invented / et.v191s1_soup_champ.ev_n, mechFail: 100 * et.v191s1_soup_champ.ev_mech_fail / et.v191s1_soup_champ.ev_n, note: "9 inv / 3 len" },
    { k: "v195b_grpo_bf16", lbl: "v195b (123B GRPO)", factFail: 100 * et.v195b_grpo_bf16.ev_fact_fail / et.v195b_grpo_bf16.ev_n, inv: 100 * et.v195b_grpo_bf16.ev_invented / et.v195b_grpo_bf16.ev_n, mechFail: 100 * et.v195b_grpo_bf16.ev_mech_fail / et.v195b_grpo_bf16.ev_n, note: "9 inv / 0 len ★", best: true },
  ];

  const W1 = 446, H1 = 316;
  const m1 = { t: 22, r: 62, b: 40, l: 106 };
  const x1 = d3.scaleLinear().domain([0, 72]).range([m1.l, W1 - m1.r]);
  const y1 = d3.scaleBand().domain(rowsA.map((r) => r.lbl)).range([m1.t, H1 - m1.b]).padding(0.22);

  let s1 = "";
  for (const gx of [0, 15, 30, 45, 60]) {
    s1 += `<line x1="${x1(gx).toFixed(1)}" y1="${m1.t}" x2="${x1(gx).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${x1(gx).toFixed(1)}" y="${H1 - m1.b + 13}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  const bh1 = y1.bandwidth() / 3 - 0.9;
  for (const row of rowsA) {
    const py = y1(row.lbl);
    if (row.best) {
      s1 += `<rect x="${m1.l}" y="${(py - 2).toFixed(1)}" width="${W1 - m1.r - m1.l}" height="${(y1.bandwidth() + 4).toFixed(1)}" rx="3" fill="${C.emeraldSoft}" opacity="0.6" />`;
    }
    s1 += svgRoundedBarH(x1(0), x1(row.factFail), py, bh1, C.rose, { r: 2, opacity: 0.9 });
    s1 += svgRoundedBarH(x1(0), x1(row.inv), py + bh1 + 1, bh1, C.amber, { r: 2, opacity: 0.92 });
    s1 += svgRoundedBarH(x1(0), x1(row.mechFail), py + 2 * (bh1 + 1), bh1, C.violet, { r: 2, opacity: 0.85 });
    s1 += `<text x="${m1.l - 6}" y="${(py + y1.bandwidth() / 2 + 3.2).toFixed(1)}" text-anchor="end" font-size="8.2" font-weight="${row.best ? 700 : 540}" fill="${row.best ? C.indigo : C.ink2}">${esc(row.lbl)}</text>`;
    const mx = Math.max(row.factFail, row.inv, row.mechFail);
    s1 += `<text x="${(x1(mx) + 5).toFixed(1)}" y="${(py + y1.bandwidth() / 2 - 1).toFixed(1)}" font-size="7.3" font-weight="650" font-family="'JetBrains Mono', monospace" fill="${C.ink2}">${row.factFail.toFixed(1)} / ${row.inv.toFixed(1)} / ${row.mechFail.toFixed(1)}%</text>`;
    s1 += `<text x="${(x1(mx) + 5).toFixed(1)}" y="${(py + y1.bandwidth() / 2 + 8.5).toFixed(1)}" font-size="7.0" font-family="'JetBrains Mono', monospace" fill="${row.best ? C.tealDark : C.muted}">${esc(row.note)}</text>`;
  }
  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - 6}" text-anchor="middle" class="ax-label">Objective Failure Rate (% of Audited Docs — Lower is Better)</text>`;

  // Panel B: Short-Passage vs Long Multi-Provider Benchmark Trap
  const trap = cm.short_vs_long_trap;
  const v160_prose8 = cm.cgg_11genre_matrix.models.v160a_champ_mp030.prose_8_genres.gz_pct;
  const stages = [
    { k: "prose", lbl: "prose_public\n(med 144.5w, n=30)" },
    { k: "work", lbl: "work_humanizer\n(business, n=28*)" },
    { k: "cgg", lbl: "frontier_cgg_30\n(med 303w, n=33)" },
  ];
  const W2 = 382, H2 = 316;
  const m2 = { t: 24, r: 74, b: 44, l: 38 };
  const x2 = d3.scalePoint().domain(stages.map((d) => d.k)).range([m2.l + 18, W2 - m2.r - 8]);
  const y2 = d3.scaleLinear().domain([0, 108]).range([H2 - m2.b, m2.t]);

  let s2 = "";
  for (const gy of [0, 25, 50, 75, 100]) {
    s2 += `<line x1="${m2.l}" y1="${y2(gy).toFixed(1)}" x2="${W2 - m2.r}" y2="${y2(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${m2.l - 6}" y="${(y2(gy) + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  s2 += `<line x1="${m2.l}" y1="${H2 - m2.b}" x2="${W2 - m2.r}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.2" />`;

  // Shaded "short-benchmark illusion" gap at CGG
  s2 += `<rect x="${(x2("cgg") - 16).toFixed(1)}" y="${y2(76).toFixed(1)}" width="32" height="${(y2(0) - y2(76)).toFixed(1)}" fill="${C.roseSoft}" opacity="0.45" rx="4" />`;

  const trapLines = [
    { alias: "v160a_champ_mp030", name: "v160a (123B DPO)", col: C.teal, w: 2.3, dash: "", dyEnd: -6 },
    { alias: "v195b_grpo_bf16", name: "v195b (123B BF16)", col: C.indigo, w: 2.2, dash: "", dyEnd: 11 },
    { alias: "v195b_nvfp4_ptq", name: "v195b (NVFP4)", col: C.emerald, w: 1.7, dash: "4,2", dyEnd: 14 },
    { alias: "cadence_9b_t10", name: "cadence-9b (t=1.0)", col: C.rose, w: 2.3, dash: "", dyEnd: -10 },
    { alias: "cadence_9b_t09", name: "cadence-9b (t=0.9)", col: C.amber, w: 1.7, dash: "3,2", dyEnd: 10 },
  ];
  for (const tl of trapLines) {
    const r = trap.find((d) => d.alias === tl.alias);
    if (!r) continue;
    const pts = [
      { k: "prose", v: r.prose_public_gz_pct },
      { k: "work", v: r.work_gz_pct },
      { k: "cgg", v: r.cgg_gz_pct },
    ];
    s2 += `<path d="${d3.line().x((p) => x2(p.k)).y((p) => y2(p.v))(pts)}" fill="none" stroke="${tl.col}" stroke-width="${tl.w}" ${tl.dash ? `stroke-dasharray="${tl.dash}"` : ""} />`;
    for (const p of pts) {
      s2 += `<circle cx="${x2(p.k).toFixed(1)}" cy="${y2(p.v).toFixed(1)}" r="4.0" fill="${tl.col}" stroke="#FFFFFF" stroke-width="1.3" />`;
    }
  }
  // Annotate v160a 8 non-shortcut prose genres dot on CGG column
  s2 += `<polygon points="${x2("cgg")},${y2(v160_prose8) - 5} ${x2("cgg") + 5},${y2(v160_prose8)} ${x2("cgg")},${y2(v160_prose8) + 5} ${x2("cgg") - 5},${y2(v160_prose8)}" fill="${C.teal}" stroke="#FFFFFF" stroke-width="1.3" />`;
  s2 += `<text x="${(x2("cgg") - 9).toFixed(1)}" y="${(y2(v160_prose8) + 3).toFixed(1)}" text-anchor="end" font-size="7.4" font-weight="700" fill="${C.tealDark}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3px;stroke-linejoin:round;">8 prose genres: 95.8%</text>`;

  // Clean direct callouts (right-placed on CGG column, zero line overlap)
  s2 += `<text x="${(x2("prose") + 8).toFixed(1)}" y="${(y2(100) - 6).toFixed(1)}" font-size="7.6" font-weight="700" fill="${C.indigo}">All 5 123B: 30/30 (100%)</text>`;
  s2 += `<text x="${(x2("prose") + 16).toFixed(1)}" y="${(y2(84)).toFixed(1)}" font-size="7.3" font-weight="650" fill="${C.rose}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3px;stroke-linejoin:round;">cadence-9b: 86.7–90.0%</text>`;
  s2 += `<text x="${(x2("work") - 10).toFixed(1)}" y="${(y2(28)).toFixed(1)}" text-anchor="end" font-size="7.4" font-weight="700" fill="${C.rose}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3px;stroke-linejoin:round;">−66 pp drop</text>`;
  s2 += `<text x="${(x2("cgg") + 8).toFixed(1)}" y="${(y2(72.7) + 2).toFixed(1)}" text-anchor="start" font-size="7.6" font-weight="700" fill="${C.teal}">v160a 72.7%</text>`;
  s2 += `<text x="${(x2("cgg") + 8).toFixed(1)}" y="${(y2(66.7) + 3).toFixed(1)}" text-anchor="start" font-size="7.4" font-weight="650" fill="${C.indigo}">v195b 66.7%</text>`;
  s2 += `<text x="${(x2("cgg") + 8).toFixed(1)}" y="${(y2(60.6) + 5).toFixed(1)}" text-anchor="start" font-size="7.2" font-weight="620" fill="${C.emerald}">NVFP4 60.6%</text>`;
  s2 += svgPill(x2("cgg") - 16, y2(14), "cadence-9b: 1/33 (3.0%)", { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, fontSize: 7.2, mono: true });

  for (const st of stages) {
    const lns = st.lbl.split("\n");
    s2 += `<text x="${x2(st.k).toFixed(1)}" y="${H2 - m2.b + 14}" text-anchor="middle" font-size="8.2" font-weight="620" fill="${C.ink2}">${lns[0]}</text>`;
    s2 += `<text x="${x2(st.k).toFixed(1)}" y="${H2 - m2.b + 24}" text-anchor="middle" font-size="7.2" fill="${C.muted}">${lns[1]}</text>`;
  }
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 5}" text-anchor="middle" class="ax-label">Live GPTZero 5.0b Pass Rate Across Increasing Difficulty</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 5 · Failure-Mode Anatomy &amp; Short-Benchmark Trap</div>
        <h2 class="fig-title">Hallucination Suppression Across Model Scales and Length-Collapse in Short-Passage Benchmarks</h2>
        <p class="fig-subtitle">Panel A decomposes quote-verified factual, invention, and mechanical failure rates; Panel B shows why short 145-word public prose suites mask catastrophic collapse on 300-word multi-provider drafts.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>EvFact Fail</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Invented Fact</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.violet}"></span>EvMech Fail</span>
      </div>
    </div>
    <div class="grid-2" style="grid-template-columns: 1.15fr 1fr;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Objective Error-Mode Anatomy</div><div class="panel-sub">All-112 (n=109–112) &amp; emulate.so M27 (n=27) — lower is better</div></div></div>
          <span class="stat-pill">11.0× M27 / 3.3× MoE</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Short-Passage vs. Long Multi-Provider Cliff</div><div class="panel-sub">cadence-9b drops 90.0% → 3.0% (*25–27 eligible on work); 123B hits 100% prose</div></div></div>
          <span class="stat-pill">−87.0 pp cliff</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>
    <div class="stat-strip">
      <div class="metric-chip">Matched-27 Inventions: <strong>40.7% emulate → 3.7% v160a/v195b (11.0×) · 0% v191s1</strong></div>
      <div class="metric-chip">All-112 Inventions: <strong>26.1% 3B-MoE → 8.0% v195b (3.3×)</strong></div>
      <div class="metric-chip">g_num / len_drift: <strong>40→21 num · 8→0/112 len</strong></div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 5 (UPGRADED V2): Live Detector Bimodality, Causal Shortcuts & 11-Genre CGG Matrix
// =============================================================================
function buildFig5() {
  const W = 408, H = 216;

  // Panel A: Extreme Probability Bimodality across 106k live API records
  const gzBi = cm.live_detector_bimodality.gptzero_5_0b;
  const pgBi = cm.live_detector_bimodality.pangram_4_1;
  const mA = { t: 22, r: 16, b: 36, l: 38 };
  const xA = d3.scaleLinear().domain([0, 1]).range([mA.l, W - mA.r]);
  const yA = d3.scaleLinear().domain([0, 88]).range([H - mA.b, mA.t]);

  let sA = "";
  // Shaded dead-zone / sparse middle [0.05, 0.95]
  sA += `<rect x="${xA(0.05).toFixed(1)}" y="${mA.t}" width="${(xA(0.95) - xA(0.05)).toFixed(1)}" height="${H - mA.b - mA.t}" fill="${C.slateSoft}" />`;
  for (const gy of [0, 20, 40, 60, 80]) {
    sA += `<line x1="${mA.l}" y1="${yA(gy).toFixed(1)}" x2="${W - mA.r}" y2="${yA(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sA += `<text x="${mA.l - 5}" y="${(yA(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  for (const gx of [0, 0.25, 0.5, 0.75, 1.0]) {
    sA += `<text x="${xA(gx).toFixed(1)}" y="${H - mA.b + 13}" text-anchor="middle" class="tick-label">${gx.toFixed(2)}</text>`;
  }
  const binW = (W - mA.r - mA.l) / 20;
  for (let i = 0; i < 20; i++) {
    const bx = mA.l + i * binW;
    const gVal = gzBi.hist_20bins_pct[i];
    const pVal = pgBi.hist_20bins_pct[i];
    sA += svgRoundedBarV(bx + 1, yA(gVal), yA(0), binW / 2 - 1.2, C.indigo, { r: 1.5, opacity: 0.9 });
    sA += svgRoundedBarV(bx + binW / 2 + 0.4, yA(pVal), yA(0), binW / 2 - 1.2, C.teal, { r: 1.5, opacity: 0.9 });
  }
  sA += svgPill(xA(0.50), yA(68), `Middle [0.05, 0.95]: GZ5 ${gzBi.mid_0_05_to_0_95_pct.toFixed(1)}% · PG41 ${pgBi.mid_0_05_to_0_95_pct.toFixed(1)}%`, { bg: "#FFFFFF", stroke: C.border, color: C.ink2, fontSize: 7.3, mono: true });
  sA += `<text x="${xA(0.06).toFixed(1)}" y="${(yA(33)).toFixed(1)}" font-size="7.4" font-weight="680" fill="${C.indigo}">31.1%</text>`;
  sA += `<text x="${xA(0.92).toFixed(1)}" y="${(yA(59.5)).toFixed(1)}" text-anchor="end" font-size="7.4" font-weight="680" fill="${C.indigo}">57.9%</text>`;
  sA += `<text x="${xA(0.95).toFixed(1)}" y="${(yA(83.5)).toFixed(1)}" text-anchor="end" font-size="7.4" font-weight="680" fill="${C.tealDark}">PG 82.4%</text>`;
  sA += `<text x="${(mA.l + W - mA.r) / 2}" y="${H - 5}" text-anchor="middle" class="ax-label">Reported Human Probability (p_human / fraction_human)</text>`;

  // Panel B: Controlled N=1 Causal Minimal-Pair Probes vs Corpus Pass Rates
  const probes = cm.shortcut_probes;
  const mB = { t: 20, r: 28, b: 26, l: 124 };
  const xB = d3.scaleLinear().domain([0, 108]).range([mB.l, W - mB.r]);
  const rH = 19, gapB = 13;
  const rY = (i) => mB.t + i * (rH + 3.5) + (i >= 4 ? gapB : 0);
  let sB = "";
  const botB = rY(probes.length - 1) + rH + 2;
  for (const gx of [0, 25, 50, 75, 100]) {
    sB += `<line x1="${xB(gx).toFixed(1)}" y1="${mB.t - 3}" x2="${xB(gx).toFixed(1)}" y2="${botB}" stroke="${C.grid}" stroke-width="1" />`;
    sB += `<text x="${xB(gx).toFixed(1)}" y="${botB + 11}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  sB += `<text x="${mB.l}" y="${mB.t - 8}" font-size="7.0" font-weight="700" fill="${C.indigo}">B1. N=1 CAUSAL MINIMAL PAIRS (p_human)</text>`;
  const sepB = rY(3) + rH + 4;
  sB += `<line x1="${mB.l}" y1="${sepB.toFixed(1)}" x2="${W - mB.r}" y2="${sepB.toFixed(1)}" stroke="${C.border}" stroke-width="1" stroke-dasharray="3,2" />`;
  sB += `<text x="${mB.l}" y="${(sepB + 9).toFixed(1)}" font-size="7.0" font-weight="700" fill="${C.ink2}">B2. ARCHIVED CORPUS &amp; STITCH PASS RATES</text>`;

  probes.forEach((pr, idx) => {
    const py = rY(idx);
    const bh = 8.2;
    const gCol = pr.gz < 20 ? C.rose : C.indigo;
    sB += svgRoundedBarH(xB(0), xB(Math.max(1.2, pr.gz)), py, bh, gCol, { r: 2, opacity: 0.9 });
    sB += `<text x="${(xB(Math.max(1.2, pr.gz)) + 3).toFixed(1)}" y="${(py + bh - 1.0).toFixed(1)}" font-size="6.8" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${gCol}">${pr.gz.toFixed(1)}%</text>`;
    if (pr.pg != null) {
      const pCol = pr.pg < 30 ? C.rose : C.teal;
      sB += svgRoundedBarH(xB(0), xB(Math.max(1.2, pr.pg)), py + bh + 1.4, bh, pCol, { r: 2, opacity: 0.9 });
      sB += `<text x="${(xB(Math.max(1.2, pr.pg)) + 3).toFixed(1)}" y="${(py + 2 * bh + 0.5).toFixed(1)}" font-size="6.8" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${pCol}">${pr.pg.toFixed(1)}%</text>`;
    }
    sB += `<text x="${mB.l - 5}" y="${(py + 11.5).toFixed(1)}" text-anchor="end" font-size="7.2" font-weight="580" fill="${C.ink2}">${esc(pr.lbl)}</text>`;
  });

  // Panel C: 11-Genre frontier_cgg_30 Shortcut Matrix (v160a Live GZ5 vs Live PG41)
  const cgg11 = cm.cgg_11genre_matrix.models.v160a_champ_mp030;
  const gOrder = [
    "academic_essay", "blog_post", "howto_guide", "linkedin_newsletter",
    "opinion_essay", "personal_essay", "product_review_explainer", "fiction",
    "journalism", "work_doc", "work_email",
  ];
  const gShort = {
    academic_essay: "Academic essay", blog_post: "Blog post", howto_guide: "How-to guide",
    linkedin_newsletter: "LinkedIn news.", opinion_essay: "Opinion essay", personal_essay: "Personal essay",
    product_review_explainer: "Product review", fiction: "Fiction",
    journalism: "Journalism ★", work_doc: "Work doc ★", work_email: "Work email ★",
  };
  const mC = { t: 22, r: 26, b: 28, l: 96 };
  const xC = d3.scaleLinear().domain([0, 108]).range([mC.l, W - mC.r]);
  const yC = d3.scaleBand().domain(gOrder).range([mC.t, H - mC.b]).padding(0.18);

  let sC = "";
  for (const gx of [0, 33.3, 66.7, 100]) {
    sC += `<line x1="${xC(gx).toFixed(1)}" y1="${mC.t}" x2="${xC(gx).toFixed(1)}" y2="${H - mC.b}" stroke="${C.grid}" stroke-width="1" />`;
    sC += `<text x="${xC(gx).toFixed(1)}" y="${H - mC.b + 11}" text-anchor="middle" class="tick-label">${Math.round(gx)}%</text>`;
  }
  // Highlight 3 shortcut genres band
  const yShortTop = yC("journalism") - 2;
  sC += `<rect x="${mC.l}" y="${yShortTop.toFixed(1)}" width="${W - mC.r - mC.l}" height="${(H - mC.b - yShortTop + 1).toFixed(1)}" fill="${C.roseSoft}" opacity="0.55" rx="3" />`;
  sC += svgPill(xC(56), mC.t - 8, "Prose-8: 95.8% GZ/PG · Short-3: 11.1% GZ vs 55.6% PG (p=5.6e-6)", { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, fontSize: 6.7, mono: true });

  const bhC = yC.bandwidth() / 2 - 0.6;
  for (const g of gOrder) {
    const py = yC(g);
    const row = cgg11.per_genre[g];
    const isShort = ["journalism", "work_doc", "work_email"].includes(g);
    sC += svgRoundedBarH(xC(0), xC(Math.max(1.5, row.gz_pct)), py, bhC, isShort ? C.rose : C.indigo, { r: 1.8, opacity: 0.9 });
    sC += svgRoundedBarH(xC(0), xC(Math.max(1.5, row.pg_pct)), py + bhC + 1, bhC, C.teal, { r: 1.8, opacity: 0.9 });
    sC += `<text x="${mC.l - 5}" y="${(py + yC.bandwidth() / 2 + 2.8).toFixed(1)}" text-anchor="end" font-size="7.3" font-weight="${isShort ? 700 : 530}" fill="${isShort ? C.rose : C.ink2}">${gShort[g]}</text>`;
    sC += `<text x="${(xC(Math.max(row.gz_pct, row.pg_pct)) + 4).toFixed(1)}" y="${(py + yC.bandwidth() / 2 + 2.6).toFixed(1)}" font-size="6.8" font-family="'JetBrains Mono', monospace" fill="${C.ink3}">${row.gz_h}/${row.pg_h}</text>`;
  }
  sC += `<text x="${(mC.l + W - mC.r) / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">v160a CGG 11-Genre Live GZ5 (top) vs. PG41 (bottom; right: GZ/PG of 3)</text>`;

  // Panel D: Pure Single-Checkpoint Suite & Provider Transfer
  const v160 = cm.models_all112.v160a_champ_mp030;
  const st195 = cm.models_stu30.v195b_bf16.summary;
  const st191 = cm.models_stu30.v191s1_mono.summary;
  const splits = [
    { lbl: "prose_public (v160a)", gz: v160.by_suite.prose_public.gz_pct, pg: v160.by_suite.prose_public.pg_pct, f: v160.by_suite.prose_public.ev_f_pct },
    { lbl: "work_hum (v160a)", gz: v160.by_suite.work_humanizer.gz_pct, pg: v160.by_suite.work_humanizer.pg_pct, f: v160.by_suite.work_humanizer.ev_f_pct },
    { lbl: "ood_diverse (v160a)", gz: v160.by_suite.ood_diverse_18.gz_pct, pg: v160.by_suite.ood_diverse_18.pg_pct, f: v160.by_suite.ood_diverse_18.ev_f_pct },
    { lbl: "CGG Claude (v160a)", gz: v160.cgg_by_provider.claude.gz_pct, pg: v160.cgg_by_provider.claude.pg_pct, f: v160.cgg_by_provider.claude.ev_f_pct },
    { lbl: "CGG OpenAI (v160a)", gz: v160.cgg_by_provider.openai.gz_pct, pg: v160.cgg_by_provider.openai.pg_pct, f: v160.cgg_by_provider.openai.ev_f_pct },
    { lbl: "CGG Gemini (v160a)", gz: v160.cgg_by_provider.gemini.gz_pct, pg: v160.cgg_by_provider.gemini.pg_pct, f: v160.cgg_by_provider.gemini.ev_f_pct },
    { lbl: "stu30 (v191s1 Soup)", gz: st191.gz_pct, pg: st191.pg_pct80, f: st191.ev_f_pct, hi: true },
    { lbl: "stu30 (v195b GRPO)", gz: st195.gz_pct, pg: st195.pg_pct80, f: st195.ev_f_pct, hi: true },
  ];
  const mD = { t: 18, r: 34, b: 28, l: 100 };
  const xD = d3.scaleLinear().domain([0, 108]).range([mD.l, W - mD.r]);
  const yD = d3.scaleBand().domain(splits.map((d) => d.lbl)).range([mD.t, H - mD.b]).padding(0.22);
  let sD = "";
  for (const gx of [0, 25, 50, 75, 100]) {
    sD += `<line x1="${xD(gx).toFixed(1)}" y1="${mD.t}" x2="${xD(gx).toFixed(1)}" y2="${H - mD.b}" stroke="${C.grid}" stroke-width="1" />`;
    sD += `<text x="${xD(gx).toFixed(1)}" y="${H - mD.b + 11}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  const bhD = yD.bandwidth() / 3 - 0.6;
  for (const sp of splits) {
    const py = yD(sp.lbl);
    sD += svgRoundedBarH(xD(0), xD(sp.gz), py, bhD, C.indigo, { r: 1.8, opacity: 0.9 });
    sD += svgRoundedBarH(xD(0), xD(sp.pg), py + bhD + 0.8, bhD, C.teal, { r: 1.8, opacity: 0.9 });
    sD += svgRoundedBarH(xD(0), xD(sp.f), py + 2 * (bhD + 0.8), bhD, C.amber, { r: 1.8, opacity: 0.9 });
    sD += `<text x="${mD.l - 5}" y="${(py + yD.bandwidth() / 2 + 2.8).toFixed(1)}" text-anchor="end" font-size="7.4" font-weight="${sp.hi ? 680 : 530}" fill="${C.ink2}">${esc(sp.lbl)}</text>`;
    sD += `<text x="${(xD(Math.max(sp.gz, sp.pg, sp.f)) + 3).toFixed(1)}" y="${(py + yD.bandwidth() / 2 + 2.6).toFixed(1)}" font-size="6.8" font-family="'JetBrains Mono', monospace" fill="${C.ink3}">${sp.gz.toFixed(0)}/${sp.pg.toFixed(0)}/${sp.f.toFixed(0)}</text>`;
  }
  sD += `<text x="${(mD.l + W - mD.r) / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">Single-Checkpoint Pass Rates (GZ5 / PG41 / EvFact, %)</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 6 · Commercial Detector Forensics, Bimodality &amp; Shortcut Asymmetry</div>
        <h2 class="fig-title">Extreme Tail Saturation, Temporal/Header Shortcuts, and 11-Genre Transfer Asymmetry</h2>
        <p class="fig-subtitle">Empirical anatomy of live GPTZero 5.0b and Pangram 4.1 across 105,959 valid API evaluations, causal minimal-pair probes, and all 11 frontier_cgg_30 genres.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>Live GZ5</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>Live PG41</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>EvFact</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Shortcut Collapse</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Live API Extreme Bimodality</div><div class="panel-sub">GZ5 (n=104,615: 89.0% tails) &amp; PG41 (n=1,344: 94.3% tails)</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sA}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Causal Shortcut Probes &amp; Corpus Harvest</div><div class="panel-sub">GZ5 collapses on post-2021 dates &amp; MEMO; PG41 100% invariant</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sB}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">C</span><div><div class="panel-title">11-Genre CGG Shortcut Proof (v160a)</div><div class="panel-sub">8/9 GZ5 misses concentrate in 3 shortcut genres (★)</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sC}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">D</span><div><div class="panel-title">Multi-Provider &amp; Suite Generalization</div><div class="panel-sub">Un-spliced per-model rows across Claude, OpenAI, Gemini &amp; stu30</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sD}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 6: DualDet-v3 Zero-Leakage Scaling (4B -> 9B -> 27B), Per-Head & Calibration
// =============================================================================
function buildFig6() {
  const dd = cm.dualdet_v3;
  const rocs = cm.dualdet_rocs;
  const W = 408, H = 210;

  const mA = { t: 18, r: 16, b: 36, l: 40 };
  const xA = d3.scaleLinear().domain([0, 1]).range([mA.l, W - mA.r]);
  const yA = d3.scaleLinear().domain([0, 1.02]).range([H - mA.b, mA.t]);
  let sA = "";
  for (const g of [0, 0.25, 0.5, 0.75, 1.0]) {
    sA += `<line x1="${xA(g).toFixed(1)}" y1="${mA.t}" x2="${xA(g).toFixed(1)}" y2="${H - mA.b}" stroke="${C.grid}" stroke-width="1" />`;
    sA += `<line x1="${mA.l}" y1="${yA(g).toFixed(1)}" x2="${W - mA.r}" y2="${yA(g).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sA += `<text x="${xA(g).toFixed(1)}" y="${H - mA.b + 13}" text-anchor="middle" class="tick-label">${(g * 100).toFixed(0)}%</text>`;
    sA += `<text x="${mA.l - 5}" y="${(yA(g) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${(g * 100).toFixed(0)}%</text>`;
  }
  sA += `<line x1="${xA(0)}" y1="${yA(0)}" x2="${xA(1)}" y2="${yA(1)}" stroke="${C.subtle}" stroke-width="0.9" stroke-dasharray="3,2" />`;
  const rocSpecs = [
    { mk: "v1_4b", split: "gz5_full", col: C.slate, dash: "3,2", w: 1.5, lbl: "v1-4B GZ5 (0.9205)" },
    { mk: "v3_4b", split: "gz5_full", col: C.amber, dash: "", w: 1.6, lbl: "v3-4B GZ5 (0.9425)" },
    { mk: "v3_9b", split: "gz5_full", col: C.indigo, dash: "", w: 2.2, lbl: "v3-9B GZ5 (0.9470)" },
    { mk: "ens_9b_27b", split: "gz5_full", col: C.violet, dash: "5,2", w: 1.7, lbl: "9B+27B GZ5 (0.9503)" },
    { mk: "v3_9b", split: "classroom", col: C.emerald, dash: "", w: 2.2, lbl: "v3-9B Classroom (0.9996)" },
  ];
  for (const rs of rocSpecs) {
    sA += `<path d="${d3.line().x((p) => xA(p[0])).y((p) => yA(p[1]))(rocs[rs.mk][rs.split])}" fill="none" stroke="${rs.col}" stroke-width="${rs.w}" ${rs.dash ? `stroke-dasharray="${rs.dash}"` : ""} />`;
  }
  sA += `<rect x="${xA(0.38).toFixed(1)}" y="${yA(0.55).toFixed(1)}" width="198" height="74" rx="5" fill="#FFFFFF" fill-opacity="0.94" stroke="${C.border}" stroke-width="0.8" />`;
  rocSpecs.forEach((rs, idx) => {
    const ly = yA(0.55) + 12 + idx * 13;
    sA += `<line x1="${(xA(0.38) + 8).toFixed(1)}" y1="${ly.toFixed(1)}" x2="${(xA(0.38) + 22).toFixed(1)}" y2="${ly.toFixed(1)}" stroke="${rs.col}" stroke-width="${rs.w}" ${rs.dash ? `stroke-dasharray="${rs.dash}"` : ""} />`;
    sA += `<text x="${(xA(0.38) + 27).toFixed(1)}" y="${(ly + 3).toFixed(1)}" font-size="8.0" font-weight="${rs.mk === "v3_9b" ? 680 : 520}" font-family="'JetBrains Mono', monospace" fill="${C.ink2}">${rs.lbl}</text>`;
  });
  sA += `<text x="${(mA.l + W - mA.r) / 2}" y="${H - 5}" text-anchor="middle" class="ax-label">Human False Positive Rate (FPR, %)</text>`;
  sA += `<text transform="translate(12,${(mA.t + H - mA.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">AI True Positive Rate (%)</text>`;

  const fModels = [
    { k: "v1_4b", lbl: "v1-4B (base)" },
    { k: "v3_4b", lbl: "v3-4B (r=32)" },
    { k: "v3_9b", lbl: "v3-9B (winner)" },
    { k: "v3_9b_pgplus", lbl: "v3-9B-PG+" },
    { k: "v3_27b", lbl: "v3-27B (r=32)" },
    { k: "ens_9b_27b", lbl: "9B+27B Ens." },
  ];
  const mB = { t: 22, r: 16, b: 34, l: 84 };
  const xB = d3.scaleLinear().domain([0.78, 0.985]).range([mB.l, W - mB.r]);
  const yB = d3.scaleBand().domain(fModels.map((d) => d.lbl)).range([mB.t, H - mB.b]).padding(0.28);
  let sB = "";
  for (const gx of [0.80, 0.85, 0.90, 0.95]) {
    sB += `<line x1="${xB(gx).toFixed(1)}" y1="${mB.t}" x2="${xB(gx).toFixed(1)}" y2="${H - mB.b}" stroke="${C.grid}" stroke-width="1" />`;
    sB += `<text x="${xB(gx).toFixed(1)}" y="${H - mB.b + 13}" text-anchor="middle" class="tick-label">${gx.toFixed(2)}</text>`;
  }
  sB += `<circle cx="${mB.l + 6}" cy="10" r="3.4" fill="${C.indigo}" /><text x="${mB.l + 13}" y="13" font-size="7.8" font-weight="600" fill="${C.ink2}">GZ5 Full (33k)</text>`;
  sB += `<rect x="${mB.l + 88}" y="6.8" width="6.4" height="6.4" rx="1.2" fill="${C.violet}" /><text x="${mB.l + 98}" y="13" font-size="7.8" font-weight="600" fill="${C.ink2}">GZ5 Unseen (950)</text>`;
  sB += `<polygon points="${mB.l + 190},6.2 ${mB.l + 194},10.2 ${mB.l + 190},14.2 ${mB.l + 186},10.2" fill="${C.teal}" /><text x="${mB.l + 198}" y="13" font-size="7.8" font-weight="600" fill="${C.ink2}">PG41 Unseen (812)</text>`;

  for (const fm of fModels) {
    const cy = yB(fm.lbl) + yB.bandwidth() / 2;
    const row = dd[fm.k];
    sB += `<line x1="${mB.l}" y1="${cy.toFixed(1)}" x2="${W - mB.r}" y2="${cy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sB += `<text x="${mB.l - 6}" y="${(cy + 3).toFixed(1)}" text-anchor="end" font-size="8.4" font-weight="${fm.k === "v3_9b" ? 700 : 520}" fill="${fm.k === "v3_9b" ? C.indigo : C.ink2}">${fm.lbl}</text>`;
    sB += svgCiPoint(xB(row.gz5_full.auc), cy - 4, xB(row.gz5_full.ci_lo), xB(row.gz5_full.ci_hi), C.indigo, { r: 3.4, shape: "circle" });
    sB += svgCiPoint(xB(row.gz5_unseen_gen.auc), cy + 4, xB(row.gz5_unseen_gen.ci_lo), xB(row.gz5_unseen_gen.ci_hi), C.violet, { r: 3.1, shape: "square" });
    sB += svgCiPoint(xB(row.pg41_unseen_both.auc), cy, xB(row.pg41_unseen_both.ci_lo), xB(row.pg41_unseen_both.ci_hi), C.teal, { r: 3.5, shape: "diamond" });
  }
  sB += `<text x="${(mB.l + W - mB.r) / 2}" y="${H - 5}" text-anchor="middle" class="ax-label">Zero-Leakage Held-Out ROC-AUC (Exact DeLong 95% CI)</text>`;

  const cMods = [
    { k: "v1_4b", lbl: "v1-4B", rec: dd.v1_4b.classroom.rec_at_1fpr.rec, ece: dd.v1_4b.cls_ece_oof * 100 },
    { k: "v3_4b", lbl: "v3-4B", rec: dd.v3_4b.classroom.rec_at_1fpr.rec, ece: dd.v3_4b.cls_ece_oof * 100 },
    { k: "v3_9b", lbl: "v3-9B", rec: dd.v3_9b.classroom.rec_at_1fpr.rec, ece: dd.v3_9b.cls_ece_oof * 100 },
    { k: "v3_9b_pgplus", lbl: "v3-9B-PG+", rec: dd.v3_9b_pgplus.classroom.rec_at_1fpr.rec, ece: dd.v3_9b_pgplus.cls_ece_oof * 100 },
    { k: "v3_27b", lbl: "v3-27B", rec: dd.v3_27b.classroom.rec_at_1fpr.rec, ece: dd.v3_27b.cls_ece_oof * 100 },
  ];
  const mC = { t: 22, r: 38, b: 34, l: 38 };
  const xC = d3.scaleBand().domain(cMods.map((d) => d.lbl)).range([mC.l, W - mC.r]).padding(0.32);
  const yCr = d3.scaleLinear().domain([84, 101.5]).range([H - mC.b, mC.t]);
  const yCe = d3.scaleLinear().domain([0, 11.5]).range([H - mC.b, mC.t]);
  let sC = "";
  for (const gy of [85, 90, 95, 100]) {
    sC += `<line x1="${mC.l}" y1="${yCr(gy).toFixed(1)}" x2="${W - mC.r}" y2="${yCr(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sC += `<text x="${mC.l - 5}" y="${(yCr(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  for (const ge of [0, 5, 10]) sC += `<text x="${W - mC.r + 5}" y="${(yCe(ge) + 3).toFixed(1)}" text-anchor="start" font-size="8.2" fill="${C.rose}">${ge}%</text>`;
  for (const cm_i of cMods) {
    const bx = xC(cm_i.lbl);
    const col = cm_i.k === "v1_4b" ? C.slate : (cm_i.k.includes("9b") ? C.emerald : C.teal);
    sC += svgRoundedBarV(bx, yCr(cm_i.rec), yCr(84), xC.bandwidth(), col, { r: 3, opacity: 0.88 });
    sC += `<text x="${(bx + xC.bandwidth() / 2).toFixed(1)}" y="${(yCr(cm_i.rec) - 4).toFixed(1)}" text-anchor="middle" font-size="8.0" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${col}">${cm_i.rec.toFixed(1)}%</text>`;
    sC += `<text x="${(bx + xC.bandwidth() / 2).toFixed(1)}" y="${H - mC.b + 13}" text-anchor="middle" font-size="8.2" fill="${C.ink2}">${cm_i.lbl}</text>`;
  }
  sC += `<path d="${d3.line().x((d) => xC(d.lbl) + xC.bandwidth() / 2).y((d) => yCe(d.ece))(cMods)}" fill="none" stroke="${C.rose}" stroke-width="2.0" />`;
  for (const cm_i of cMods) sC += `<circle cx="${(xC(cm_i.lbl) + xC.bandwidth() / 2).toFixed(1)}" cy="${yCe(cm_i.ece).toFixed(1)}" r="3.4" fill="${C.rose}" stroke="#FFFFFF" stroke-width="1.2" />`;
  sC += svgPill(xC("v3-9B") + xC.bandwidth() / 2 + 16, yCe(0.63) - 16, "Fused ECE 9.68% → 0.63% (15.4×)", { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, fontSize: 7.2, mono: true });
  sC += `<text x="${(mC.l + W - mC.r) / 2}" y="${H - 5}" text-anchor="middle" class="ax-label">Classroom 500v500: AI Recall@1% FPR (bars) &amp; ECE (red line)</text>`;

  const gV1 = dd.v1_4b.per_unseen_generator;
  const gV3 = dd.v3_9b.per_unseen_generator;
  const calPts = [
    { key: "gz5_emulate.so", g: "emulate GZ" },
    { key: "gz5_v191s1", g: "v191s1 GZ" },
    { key: "gz5_v194b", g: "v194b GZ" },
    { key: "gz5_v195b", g: "v195b GZ" },
    { key: "pg41_stu30_v195b", g: "v195b PG" },
    { key: "pg41_stu30_v191s1", g: "v191s1 PG" },
  ].map((cs) => ({ g: cs.g, trueP: gV3[cs.key].true_human_pct, v1: gV1[cs.key].pred_human_pct_platt, v3: gV3[cs.key].pred_human_pct_platt }));
  const mD = { t: 18, r: 22, b: 36, l: 42 };
  const xD = d3.scaleLinear().domain([74, 99]).range([mD.l, W - mD.r]);
  const yD = d3.scaleLinear().domain([74, 99]).range([H - mD.b, mD.t]);
  let sD = "";
  for (const g of [75, 80, 85, 90, 95]) {
    sD += `<line x1="${xD(g).toFixed(1)}" y1="${mD.t}" x2="${xD(g).toFixed(1)}" y2="${H - mD.b}" stroke="${C.grid}" stroke-width="1" />`;
    sD += `<line x1="${mD.l}" y1="${yD(g).toFixed(1)}" x2="${W - mD.r}" y2="${yD(g).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sD += `<text x="${xD(g).toFixed(1)}" y="${H - mD.b + 13}" text-anchor="middle" class="tick-label">${g}%</text>`;
    sD += `<text x="${mD.l - 5}" y="${(yD(g) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${g}%</text>`;
  }
  sD += `<line x1="${xD(74)}" y1="${yD(74)}" x2="${xD(99)}" y2="${yD(99)}" stroke="${C.ink2}" stroke-width="1.1" stroke-dasharray="4,2" />`;
  sD += `<text x="${xD(97.8).toFixed(1)}" y="${yD(95.2).toFixed(1)}" text-anchor="end" font-size="7.6" fill="${C.muted}">Perfect y = x</text>`;
  for (const cp of calPts) {
    sD += `<line x1="${xD(cp.trueP).toFixed(1)}" y1="${yD(cp.v1).toFixed(1)}" x2="${xD(cp.trueP).toFixed(1)}" y2="${yD(cp.v3).toFixed(1)}" stroke="${C.indigo}" stroke-width="1.0" stroke-dasharray="2,1.5" opacity="0.55" />`;
    sD += `<circle cx="${xD(cp.trueP).toFixed(1)}" cy="${yD(cp.v1).toFixed(1)}" r="4.0" fill="${C.rose}" fill-opacity="0.78" stroke="#FFFFFF" stroke-width="1.1" />`;
    sD += `<circle cx="${xD(cp.trueP).toFixed(1)}" cy="${yD(cp.v3).toFixed(1)}" r="4.6" fill="${C.indigo}" stroke="#FFFFFF" stroke-width="1.3" />`;
  }
  sD += `<text x="${(xD(77.8) + 8).toFixed(1)}" y="${(yD(77.8) + 4).toFixed(1)}" font-size="7.8" font-weight="650" fill="${C.indigo}">emulate.so (77.8→77.8%)</text>`;
  sD += `<text x="${(xD(90.0) + 7).toFixed(1)}" y="${(yD(90.0) + 12).toFixed(1)}" text-anchor="start" font-size="7.8" font-weight="650" fill="${C.indigo}">v195b PG</text>`;
  sD += `<text x="${(xD(90.0) + 7).toFixed(1)}" y="${(yD(90.0) + 21).toFixed(1)}" text-anchor="start" font-size="7.4" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">90.0→90.0%</text>`;
  sD += `<text x="${(xD(81.3) - 6).toFixed(1)}" y="${(yD(85.6) - 6).toFixed(1)}" text-anchor="end" font-size="7.6" font-weight="600" fill="${C.rose}">v1-4B (+4.3 to +10.0 pp bias)</text>`;
  sD += `<text x="${(mD.l + W - mD.r) / 2}" y="${H - 5}" text-anchor="middle" class="ax-label">True Live Commercial API Pass Rate (%)</text>`;
  sD += `<text transform="translate(12,${(mD.t + H - mD.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">Calibrated Proxy Prediction (%)</text>`;

  const ph9 = cm.dualdet_v3_per_head_classroom.v3_9b;
  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 7 · DualDet-v3 Zero-Leakage Detector Scaling &amp; Calibration</div>
        <h2 class="fig-title">Multi-Head Open-Weights Detection Scaling (4B → 9B → 27B) on Held-Out Generators</h2>
        <p class="fig-subtitle">0% text-hash overlap &amp; 100% generator holdout globally (full n=33,127 GZ5, n=812 PG41; prompt-disjoint n=32,682 GZ5, n=754 PG41).</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>DualDet-v3-9B</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.emerald}"></span>Classroom 500v500</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.rose}"></span>v1-4B Baseline</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Empirical ROC Curves</div><div class="panel-sub">Full Held-Out GZ5 (n=33,127) &amp; Classroom (n=1,000)</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sA}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">DeLong 95% CI Scaling Profile</div><div class="panel-sub">9B beats 4B (p=3.5e-11) &amp; 27B (p=2.6e-3) on GZ5/PG41</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sB}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">C</span><div><div class="panel-title">Classroom AI Recall@1% FPR &amp; ECE</div><div class="panel-sub">500 unseen Pre-2022 Human vs. 500 unseen Raw Frontier AI</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sC}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">D</span><div><div class="panel-title">Unseen-Generator Pass-Rate Calibration</div><div class="panel-sub">v3-9B (blue) removes v1-4B's +4.3–10.0 pp optimism bias (red)</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sD}</svg>
      </div>
    </div>
    <div class="stat-strip">
      <div class="metric-chip">v3-9B Per-Head Classroom ECE: <strong>origin ${(ph9.origin_head.ece_oof * 100).toFixed(2)}% · gz5 ${(ph9.gz5_head.ece_oof * 100).toFixed(2)}% · pg41 ${(ph9.pg41_head.ece_oof * 100).toFixed(2)}% · fused ${(ph9.fused_head.ece_oof * 100).toFixed(2)}%</strong></div>
      <div class="metric-chip">Open-Weights Artifact (Attribution License): <strong>587 MB LoRA · 9.41 GB FP8 weights (13.28 GB peak)</strong></div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 7 (NEW V2 FLAGSHIP): Open DualDet-v3-9B vs Commercial Morph Prism (n=257)
// =============================================================================
function buildFig7() {
  const pr = cm.prism_head_to_head;
  const sp = pr.splits;
  const W = 408, H = 212;

  // Panel A: Empirical ROC Curves (Humanized-57, v195b-30, Overall-257)
  const mA = { t: 18, r: 16, b: 34, l: 40 };
  const xA = d3.scaleLinear().domain([0, 1]).range([mA.l, W - mA.r]);
  const yA = d3.scaleLinear().domain([0, 1.02]).range([H - mA.b, mA.t]);
  let sA = "";
  for (const g of [0, 0.25, 0.5, 0.75, 1.0]) {
    sA += `<line x1="${xA(g).toFixed(1)}" y1="${mA.t}" x2="${xA(g).toFixed(1)}" y2="${H - mA.b}" stroke="${C.grid}" stroke-width="1" />`;
    sA += `<line x1="${mA.l}" y1="${yA(g).toFixed(1)}" x2="${W - mA.r}" y2="${yA(g).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sA += `<text x="${xA(g).toFixed(1)}" y="${H - mA.b + 12}" text-anchor="middle" class="tick-label">${(g * 100).toFixed(0)}%</text>`;
    sA += `<text x="${mA.l - 5}" y="${(yA(g) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${(g * 100).toFixed(0)}%</text>`;
  }
  sA += `<line x1="${xA(0)}" y1="${yA(0)}" x2="${xA(1)}" y2="${yA(1)}" stroke="${C.subtle}" stroke-width="0.9" stroke-dasharray="3,2" />`;
  const rSpecs = [
    { key: "overall_257_dualdet", col: C.emerald, w: 2.1, dash: "", lbl: `DD-v3-9B All-257 (${sp.overall_257.dualdet_delong.auc.toFixed(4)})` },
    { key: "overall_257_prism", col: C.amber, w: 1.7, dash: "4,2", lbl: `Prism All-257 (${sp.overall_257.prism_delong.auc.toFixed(4)})` },
    { key: "v195b_30_dualdet", col: C.indigo, w: 2.2, dash: "", lbl: `DD-v3-9B v195b-30 (${sp.v195b_30.dualdet_delong.auc.toFixed(4)})` },
    { key: "humanized_57_dualdet", col: C.teal, w: 2.0, dash: "", lbl: `DD-v3-9B Hum-57 (${sp.humanized_57.dualdet_delong.auc.toFixed(4)})` },
    { key: "humanized_57_prism", col: C.rose, w: 1.9, dash: "3,2", lbl: `Prism Hum-57 (${sp.humanized_57.prism_delong.auc.toFixed(4)})` },
    { key: "v195b_30_prism", col: "#9F1239", w: 1.5, dash: "2,2", lbl: `Prism v195b-30 (${sp.v195b_30.prism_delong.auc.toFixed(4)})` },
  ];
  for (const rs of rSpecs) {
    sA += `<path d="${d3.line().x((p) => xA(p[0])).y((p) => yA(p[1]))(pr.rocs[rs.key])}" fill="none" stroke="${rs.col}" stroke-width="${rs.w}" ${rs.dash ? `stroke-dasharray="${rs.dash}"` : ""} />`;
  }
  sA += `<rect x="${xA(0.32).toFixed(1)}" y="${yA(0.57).toFixed(1)}" width="218" height="82" rx="5" fill="#FFFFFF" fill-opacity="0.95" stroke="${C.border}" stroke-width="0.8" />`;
  rSpecs.forEach((rs, idx) => {
    const ly = yA(0.57) + 11 + idx * 12.6;
    sA += `<line x1="${(xA(0.32) + 7).toFixed(1)}" y1="${ly.toFixed(1)}" x2="${(xA(0.32) + 21).toFixed(1)}" y2="${ly.toFixed(1)}" stroke="${rs.col}" stroke-width="${rs.w}" ${rs.dash ? `stroke-dasharray="${rs.dash}"` : ""} />`;
    sA += `<text x="${(xA(0.32) + 26).toFixed(1)}" y="${(ly + 2.8).toFixed(1)}" font-size="7.4" font-weight="${rs.key.includes("dualdet") ? 650 : 500}" font-family="'JetBrains Mono', monospace" fill="${C.ink2}">${rs.lbl}</text>`;
  });
  sA += `<text x="${(mA.l + W - mA.r) / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">Human False Positive Rate (FPR, %)</text>`;
  sA += `<text transform="translate(12,${(mA.t + H - mA.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">AI True Positive Rate (%)</text>`;

  // Panel B: Operating-Point AI Recall Comparison + Live GZ5 & PG41 on Humanized-57
  const ops = [
    { k: "cls05", lbl: "Cls-200\n@0.5", dd: sp.classroom_200.operating_points.default_0_5.dualdet.recall_pct, pr: sp.classroom_200.operating_points.default_0_5.prism.recall_pct, p: fmtP(sp.classroom_200.operating_points.default_0_5.mcnemar.p_exact) },
    { k: "cls1", lbl: "Cls-200\n@1% FPR", dd: sp.classroom_200.operating_points.fpr_1pct.dualdet.recall_pct, pr: sp.classroom_200.operating_points.fpr_1pct.prism.recall_pct, p: null },
    { k: "h05", lbl: "Hum-57\n@0.5*", dd: sp.humanized_57.operating_points.default_0_5.dualdet.recall_pct, pr: sp.humanized_57.operating_points.default_0_5.prism.recall_pct, p: null },
    { k: "h1", lbl: "Hum-57\n@1% FPR", dd: sp.humanized_57.operating_points.fpr_1pct.dualdet.recall_pct, pr: sp.humanized_57.operating_points.fpr_1pct.prism.recall_pct, p: fmtP(sp.humanized_57.operating_points.fpr_1pct.mcnemar.p_exact) },
    { k: "h5", lbl: "Hum-57\n@5% FPR", dd: sp.humanized_57.operating_points.fpr_5pct.dualdet.recall_pct, pr: sp.humanized_57.operating_points.fpr_5pct.prism.recall_pct, p: fmtP(sp.humanized_57.operating_points.fpr_5pct.mcnemar.p_exact) },
    { k: "v5", lbl: "v195b-30\n@5% FPR", dd: sp.v195b_30.operating_points.fpr_5pct.dualdet.recall_pct, pr: sp.v195b_30.operating_points.fpr_5pct.prism.recall_pct, p: fmtP(sp.v195b_30.operating_points.fpr_5pct.mcnemar.p_exact) },
  ];
  const mB = { t: 24, r: 12, b: 40, l: 36 };
  const xB = d3.scaleBand().domain(ops.map((d) => d.k)).range([mB.l, W - mB.r]).paddingInner(0.24).paddingOuter(0.08);
  const yB = d3.scaleLinear().domain([0, 112]).range([H - mB.b, mB.t]);
  let sB = "";
  for (const gy of [0, 25, 50, 75, 100]) {
    sB += `<line x1="${mB.l}" y1="${yB(gy).toFixed(1)}" x2="${W - mB.r}" y2="${yB(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sB += `<text x="${mB.l - 5}" y="${(yB(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  const bwB = xB.bandwidth() / 2 - 1.5;
  for (const op of ops) {
    const gx = xB(op.k);
    sB += svgRoundedBarV(gx, yB(op.dd), yB(0), bwB, C.indigo, { r: 2.5, opacity: 0.92 });
    sB += svgRoundedBarV(gx + bwB + 3, yB(op.pr), yB(0), bwB, C.rose, { r: 2.5, opacity: 0.88 });
    sB += `<text x="${(gx + bwB / 2).toFixed(1)}" y="${(yB(op.dd) - 3).toFixed(1)}" text-anchor="middle" font-size="6.8" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">${op.dd.toFixed(0)}%</text>`;
    sB += `<text x="${(gx + bwB + 3 + bwB / 2).toFixed(1)}" y="${(yB(op.pr) - 3).toFixed(1)}" text-anchor="middle" font-size="6.8" font-weight="650" font-family="'JetBrains Mono', monospace" fill="${C.rose}">${op.pr.toFixed(0)}%</text>`;
    const mid = gx + xB.bandwidth() / 2;
    if (op.p) sB += svgPill(mid, mB.t - 10, op.p, { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 6.5, mono: true });
    op.lbl.split("\n").forEach((ln, idx) => {
      sB += `<text x="${mid.toFixed(1)}" y="${H - mB.b + 11 + idx * 9.5}" text-anchor="middle" font-size="7.3" font-weight="580" fill="${C.ink2}">${ln}</text>`;
    });
  }
  sB += `<text x="${(mB.l + W - mB.r) / 2}" y="${H - 4}" text-anchor="middle" font-size="7.1" fill="${C.muted}">*Exact Hum-57: Live GZ5 8/57 (14.0%), Live PG41 4/57 (7.0% @≥80%; 3/57 = 5.3% @≥50%)</text>`;

  // Panel C: Per-Document Score Collapse Scatter on Humanized-57 (log-spaced axes)
  const sc = pr.humanized_57_scatter;
  const mC = { t: 18, r: 16, b: 36, l: 44 };
  const xC = d3.scaleLinear().domain([-4.3, 0.15]).range([mC.l, W - mC.r]); // log10(max(1e-4, p_ai))
  const yC = d3.scaleLinear().domain([-4.3, 0.15]).range([H - mC.b, mC.t]);
  const lp = (v) => Math.log10(Math.max(1e-4, v));

  let sC = "";
  // Shaded Morph Prism blind-spot region (Prism < 0.001, DualDet > 0.057 [1% FPR])
  sC += `<rect x="${xC(-4.3).toFixed(1)}" y="${yC(0.15).toFixed(1)}" width="${(xC(-3.0) - xC(-4.3)).toFixed(1)}" height="${(yC(lp(0.0572)) - yC(0.15)).toFixed(1)}" fill="${C.indigoSoft}" stroke="${C.indigoBorder}" stroke-width="0.9" stroke-dasharray="3,2" rx="3" />`;
  for (const gx of [-4, -3, -2, -1, 0]) {
    const lbl = gx === -4 ? "≤1e-4" : (gx === 0 ? "1.0" : `1e${gx}`);
    sC += `<line x1="${xC(gx).toFixed(1)}" y1="${mC.t}" x2="${xC(gx).toFixed(1)}" y2="${H - mC.b}" stroke="${C.grid}" stroke-width="1" />`;
    sC += `<line x1="${mC.l}" y1="${yC(gx).toFixed(1)}" x2="${W - mC.r}" y2="${yC(gx).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sC += `<text x="${xC(gx).toFixed(1)}" y="${H - mC.b + 12}" text-anchor="middle" class="tick-label">${lbl}</text>`;
    sC += `<text x="${mC.l - 5}" y="${(yC(gx) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${lbl}</text>`;
  }
  sC += `<line x1="${xC(-4.3)}" y1="${yC(-4.3)}" x2="${xC(0.15)}" y2="${yC(0.15)}" stroke="${C.subtle}" stroke-width="1" stroke-dasharray="3,2" />`;
  // 1% FPR threshold lines
  sC += `<line x1="${mC.l}" y1="${yC(lp(0.0572)).toFixed(1)}" x2="${W - mC.r}" y2="${yC(lp(0.0572)).toFixed(1)}" stroke="${C.indigo}" stroke-width="1.0" stroke-dasharray="3,2" opacity="0.7" />`;
  sC += `<line x1="${xC(lp(0.0011)).toFixed(1)}" y1="${mC.t}" x2="${xC(lp(0.0011)).toFixed(1)}" y2="${H - mC.b}" stroke="${C.rose}" stroke-width="1.0" stroke-dasharray="3,2" opacity="0.7" />`;

  for (const pt of sc) {
    const cx = xC(lp(pt.pr_p_ai)), cy = yC(lp(pt.dd_p_ai));
    const is195 = pt.split === "v195b_30";
    if (is195) {
      sC += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="3.4" fill="${C.indigo}" fill-opacity="0.82" stroke="#FFFFFF" stroke-width="0.9" />`;
    } else {
      const r = 3.6;
      sC += `<polygon points="${cx},${cy - r} ${cx + r},${cy} ${cx},${cy + r} ${cx - r},${cy}" fill="${C.teal}" fill-opacity="0.85" stroke="#FFFFFF" stroke-width="0.9" />`;
    }
  }
  sC += `<text x="${xC(-3.65).toFixed(1)}" y="${(mC.t - 4).toFixed(1)}" text-anchor="middle" font-size="6.9" font-weight="700" fill="${C.indigo}">Prism blind spot (p_ai &lt; 1e-3)</text>`;
  // Crisp annotation card in empty lower-right quadrant (zero dot occlusion)
  sC += `<rect x="${xC(-1.95).toFixed(1)}" y="${yC(-2.25).toFixed(1)}" width="156" height="44" rx="4" fill="#FFFFFF" fill-opacity="0.96" stroke="${C.border}" stroke-width="0.8" />`;
  sC += `<text x="${(xC(-1.95) + 7).toFixed(1)}" y="${(yC(-2.25) + 12).toFixed(1)}" font-size="7.1" font-weight="700" fill="${C.ink}">Morph Prism Score Collapse</text>`;
  sC += `<text x="${(xC(-1.95) + 7).toFixed(1)}" y="${(yC(-2.25) + 24).toFixed(1)}" font-size="6.9" font-family="'JetBrains Mono', monospace" fill="${C.rose}">31/57 &lt; 0.001 · 15/57 = 0.0000</text>`;
  sC += `<text x="${(xC(-1.95) + 7).toFixed(1)}" y="${(yC(-2.25) + 36).toFixed(1)}" font-size="6.9" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">DualDet-v3-9B: only 3/57 &lt; 0.01</text>`;
  sC += `<text x="${(W - mC.r - 4).toFixed(1)}" y="${(yC(lp(0.0572)) - 4).toFixed(1)}" text-anchor="end" font-size="6.8" font-weight="650" fill="${C.indigo}">DD 1% FPR (0.057)</text>`;
  sC += `<text x="${(mC.l + W - mC.r) / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">Morph Prism p_ai (log10 scale; ○ v195b-30 · ◆ Emulate-27)</text>`;
  sC += `<text transform="translate(12,${(mC.t + H - mC.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">DualDet-v3-9B p_ai (log10)</text>`;

  // Panel D: Latency Empirical CDF (257 Prism API calls vs DualDet-v3-9B GPU)
  const lat = pr.latency_ms;
  const mD = { t: 20, r: 16, b: 36, l: 40 };
  const xD = d3.scaleLinear().domain([0, 950]).range([mD.l, W - mD.r]);
  const yD = d3.scaleLinear().domain([0, 1.05]).range([H - mD.b, mD.t]);
  let sD = "";
  for (const gx of [0, 200, 400, 600, 800]) {
    sD += `<line x1="${xD(gx).toFixed(1)}" y1="${mD.t}" x2="${xD(gx).toFixed(1)}" y2="${H - mD.b}" stroke="${C.grid}" stroke-width="1" />`;
    sD += `<text x="${xD(gx).toFixed(1)}" y="${H - mD.b + 12}" text-anchor="middle" class="tick-label">${gx} ms</text>`;
  }
  for (const gy of [0, 0.25, 0.5, 0.75, 1.0]) {
    sD += `<line x1="${mD.l}" y1="${yD(gy).toFixed(1)}" x2="${W - mD.r}" y2="${yD(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sD += `<text x="${mD.l - 5}" y="${(yD(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${(gy * 100).toFixed(0)}%</text>`;
  }
  // Vertical lines for DualDet-v3-9B GPU latencies
  sD += `<line x1="${xD(lat.dualdet_fp8_bs16_ms).toFixed(1)}" y1="${mD.t}" x2="${xD(lat.dualdet_fp8_bs16_ms).toFixed(1)}" y2="${H - mD.b}" stroke="${C.emerald}" stroke-width="2.2" />`;
  sD += `<line x1="${xD(lat.dualdet_fp8_bs1_ms).toFixed(1)}" y1="${mD.t}" x2="${xD(lat.dualdet_fp8_bs1_ms).toFixed(1)}" y2="${H - mD.b}" stroke="${C.indigo}" stroke-width="2.0" stroke-dasharray="4,2" />`;
  // Morph Prism CDF curve
  sD += `<path d="${d3.line().x((p) => xD(p[0])).y((p) => yD(p[1]))(lat.prism_cdf)}" fill="none" stroke="${C.rose}" stroke-width="2.2" />`;
  // Callouts
  sD += `<circle cx="${xD(lat.prism_p50).toFixed(1)}" cy="${yD(0.5).toFixed(1)}" r="4.0" fill="${C.rose}" stroke="#FFFFFF" stroke-width="1.3" />`;
  sD += `<circle cx="${xD(lat.prism_p95).toFixed(1)}" cy="${yD(0.95).toFixed(1)}" r="4.0" fill="${C.rose}" stroke="#FFFFFF" stroke-width="1.3" />`;
  sD += `<text x="${(xD(lat.prism_p50) + 10).toFixed(1)}" y="${(yD(0.5) + 4).toFixed(1)}" font-size="7.8" font-weight="700" fill="${C.rose}">Prism p50: ${lat.prism_p50} ms</text>`;
  sD += `<text x="${(xD(lat.prism_p95) + 12).toFixed(1)}" y="${(yD(0.95) + 14).toFixed(1)}" font-size="7.6" font-weight="650" fill="${C.rose}">p95: ${lat.prism_p95} ms</text>`;
  sD += svgPill(xD(212), yD(0.94), `FP8 bs16: ${lat.dualdet_fp8_bs16_ms} ms (${lat.speedup_batched_vs_prism_p50.toFixed(1)}×)`, { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 6.9, mono: true });
  sD += svgPill(xD(212), yD(0.80), `FP8 bs1: ${lat.dualdet_fp8_bs1_ms} ms (${lat.speedup_bs1_vs_prism_p50.toFixed(1)}×)`, { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 6.9, mono: true });
  sD += `<text x="${(mD.l + W - mD.r) / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">Per-Document Latency (ms; Prism API n=257 vs. DualDet-v3-9B B300)</text>`;
  sD += `<text transform="translate(12,${(mD.t + H - mD.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">Empirical CDF (%)</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 8 · Commercial Head-to-Head Evaluation (n = 257 Strictly Held-Out Docs)</div>
        <h2 class="fig-title">Open-Weights DualDet-v3-9B vs. Paid Morph Prism (prism-text), GPTZero 5.0b &amp; Pangram 4.1</h2>
        <p class="fig-subtitle">100 pre-2022 human + 100 raw frontier AI + 57 unseen humanized texts (27 emulate.so + 30 v195b), 0% overlap with DualDet-v3 training and 0 API errors.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>DualDet-v3-9B (Open)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Morph Prism (Paid API)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>Emulate-27</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Empirical ROC Curves (DeLong Tests)</div><div class="panel-sub">Hum-57: +0.146 AUC (p=5.7e-4); v195b-30: +0.237 (p=3.4e-5)</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sA}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Operating-Point AI Recall &amp; McNemar p</div><div class="panel-sub">DualDet leads Classroom @0.5, Hum-57 @1% &amp; @5% FPR</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sB}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">C</span><div><div class="panel-title">Humanized-57 Score Collapse Scatter</div><div class="panel-sub">Prism crushes 31/57 &lt;0.001 (15 exact 0.0); DualDet only 3/57 &lt;0.01</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sC}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">D</span><div><div class="panel-title">Measured Latency CDF &amp; Cost Advantage</div><div class="panel-sub">18.8× faster batched (16.4 ms) · 4.6× bs=1 (67.2 ms) · $0/call</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sD}</svg>
      </div>
    </div>
    <div class="stat-strip">
      <div class="metric-chip">Overall-257 AUC: <strong>0.9819 vs. 0.9284 (p=1.0e-3)</strong></div>
      <div class="metric-chip">Humanized-57 @1% FPR: <strong>61.4% vs. 45.6% (p=0.049)</strong></div>
      <div class="metric-chip">Humanized-57 @5% FPR: <strong>87.7% vs. 56.1% (p=1.2e-4)</strong></div>
      <div class="metric-chip">v195b-30 @5% FPR: <strong>30/30 (100.0%) vs. 17/30 (56.7%)</strong></div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 8: Blackwell B300 Mixed-Precision Quantization, Co-Location & Live Telemetry
// =============================================================================
function buildFig8() {
  const vq = cm.v195b_quantization;
  const dq = cm.dualdet_v3_9b_quantization;
  const tel = cm.production_telemetry_dec2026;

  const qRows = [
    { k: "v195b_grpo_bf16", lbl: "BF16 Ref (2×B300)", gib: vq.v195b_grpo_bf16.size_gib, tok: vq.v195b_grpo_bf16.agg_tok_per_s, gz: vq.v195b_grpo_bf16.all112_gz_pct, ddj: vq.v195b_grpo_bf16.dd_joint, col: C.slate },
    { k: "v195b_fp8_block", lbl: "FP8_BLOCK (1×B300)", gib: vq.v195b_fp8_block.size_gib, tok: vq.v195b_fp8_block.agg_tok_per_s, gz: vq.v195b_fp8_block.all112_gz_pct, ddj: vq.v195b_fp8_block.dd_joint, col: C.teal },
    { k: "v195b_nvfp4_ptq", lbl: "NVFP4-PTQ Hybrid ★", gib: vq.v195b_nvfp4_ptq.size_gib, tok: vq.v195b_nvfp4_ptq.agg_tok_per_s, gz: vq.v195b_nvfp4_ptq.all112_gz_pct, ddj: vq.v195b_nvfp4_ptq.dd_joint, col: C.indigo },
    { k: "v195b_mixed_nvfp4_fp8", lbl: "Mixed AWQ+GPTQ", gib: vq.v195b_mixed_nvfp4_fp8.size_gib, tok: vq.v195b_mixed_nvfp4_fp8.agg_tok_per_s, gz: vq.v195b_mixed_nvfp4_fp8.all112_gz_pct, ddj: vq.v195b_mixed_nvfp4_fp8.dd_joint, col: C.amber },
    { k: "v195b_nvfp4_awq_gptq", lbl: "All-NVFP4 AWQ+GPTQ", gib: vq.v195b_nvfp4_awq_gptq.size_gib, tok: vq.v195b_nvfp4_awq_gptq.agg_tok_per_s, gz: vq.v195b_nvfp4_awq_gptq.all112_gz_pct, ddj: vq.v195b_nvfp4_awq_gptq.dd_joint, col: C.violet },
  ];

  const W1 = 446, H1 = 266;
  const m1 = { t: 24, r: 54, b: 36, l: 118 };
  const x1 = d3.scaleLinear().domain([0, 250]).range([m1.l, W1 - m1.r]);
  const y1 = d3.scaleBand().domain(qRows.map((d) => d.lbl)).range([m1.t, H1 - m1.b]).padding(0.28);

  let s1 = "";
  s1 += `<line x1="${x1(135).toFixed(1)}" y1="${m1.t}" x2="${x1(135).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.emerald}" stroke-width="1.3" stroke-dasharray="4,2" />`;
  s1 += svgPill(x1(135), m1.t - 8, "mig:4g.135gb (0.5×B300)", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 7.6, mono: true });
  for (const gx of [0, 50, 100, 150, 200, 250]) {
    s1 += `<line x1="${x1(gx).toFixed(1)}" y1="${m1.t}" x2="${x1(gx).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${x1(gx).toFixed(1)}" y="${H1 - m1.b + 13}" text-anchor="middle" class="tick-label">${gx} GiB</text>`;
  }
  for (const qr of qRows) {
    const py = y1(qr.lbl);
    s1 += svgRoundedBarH(x1(0), x1(qr.gib), py, y1.bandwidth(), qr.col, { r: 3.5, opacity: qr.k === "v195b_nvfp4_ptq" ? 0.96 : 0.78 });
    s1 += `<text x="${m1.l - 6}" y="${(py + y1.bandwidth() / 2 + 3.2).toFixed(1)}" text-anchor="end" font-size="8.4" font-weight="${qr.k === "v195b_nvfp4_ptq" ? 700 : 540}" fill="${qr.k === "v195b_nvfp4_ptq" ? C.indigo : C.ink2}">${esc(qr.lbl)}</text>`;
    const tokStr = qr.tok ? `${qr.tok.toFixed(0)} tok/s · ` : "";
    const inside = qr.gib > 140;
    const tx = inside ? x1(qr.gib) - 6 : x1(qr.gib) + 6;
    const anch = inside ? "end" : "start";
    const tcol = inside ? "#FFFFFF" : C.ink2;
    s1 += `<text x="${tx.toFixed(1)}" y="${(py + y1.bandwidth() / 2 + 3.0).toFixed(1)}" text-anchor="${anch}" font-size="7.8" font-weight="650" font-family="'JetBrains Mono', monospace" fill="${tcol}" ${inside ? "" : 'style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3.5px;stroke-linejoin:round;"'}>${tokStr}GZ ${qr.gz.toFixed(1)}% · J ${qr.ddj}/112</text>`;
  }
  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - 6}" text-anchor="middle" class="ax-label">122.6B v195b Checkpoint Footprint (GiB), Throughput &amp; Live GZ5 Parity</text>`;

  const W2 = 382, H2 = 266;
  const m2 = { t: 24, r: 44, b: 36, l: 42 };
  const x2 = d3.scaleLinear().domain([6.0, 16.0]).range([m2.l, W2 - m2.r]);
  const y2 = d3.scaleLinear().domain([0.9445, 0.9515]).range([H2 - m2.b, m2.t]);
  let s2 = "";
  for (const gx of [7, 9, 11, 13, 15]) {
    s2 += `<line x1="${x2(gx).toFixed(1)}" y1="${m2.t}" x2="${x2(gx).toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${x2(gx).toFixed(1)}" y="${H2 - m2.b + 13}" text-anchor="middle" class="tick-label">${gx} GB</text>`;
  }
  for (const gy of [0.945, 0.947, 0.949, 0.951]) {
    s2 += `<line x1="${m2.l}" y1="${y2(gy).toFixed(1)}" x2="${W2 - m2.r}" y2="${y2(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${m2.l - 5}" y="${(y2(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy.toFixed(3)}</text>`;
  }
  s2 += `<rect x="${m2.l}" y="${y2(0.9506).toFixed(1)}" width="${W2 - m2.r - m2.l}" height="${(y2(0.9496) - y2(0.9506)).toFixed(1)}" fill="${C.emeraldSoft}" opacity="0.65" />`;
  const dqSpecs = [
    { sc: "bf16", lbl: "BF16 Ref (15.0 GB)", col: C.slate, dx: -8, dy: 14, anch: "end" },
    { sc: "fp8_wo_sel", lbl: "fp8_wo_sel ★\n9.41 GB · MAE 0.079", col: C.indigo, dx: 9, dy: -8, anch: "start" },
    { sc: "fp8_dynamic_sel", lbl: "fp8_dyn (9.40 GB)", col: C.teal, dx: 9, dy: 16, anch: "start" },
    { sc: "mixed_fp8_nvfp4", lbl: "mixed FP8+NVFP4", col: C.amber, dx: 8, dy: 4, anch: "start" },
    { sc: "nvfp4_w4a4_sel", lbl: "NVFP4 W4A4\n6.98 GB · 14.1ms", col: C.violet, dx: 8, dy: -2, anch: "start" },
    { sc: "nvfp4_w4a16_sel", lbl: "NVFP4 W4A16", col: C.rose, dx: 8, dy: -8, anch: "start" },
  ];
  for (const ds of dqSpecs) {
    const row = dq.find((r) => r.scheme === ds.sc);
    const cx = x2(row.weights_gb), cy = y2(row.gz5_strat_auc);
    s2 += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${ds.sc === "fp8_wo_sel" ? 6.0 : 4.6}" fill="${ds.col}" stroke="#FFFFFF" stroke-width="1.6" />`;
    ds.lbl.split("\n").forEach((ln, idx) => {
      s2 += `<text x="${(cx + ds.dx).toFixed(1)}" y="${(cy + ds.dy + idx * 9.5).toFixed(1)}" text-anchor="${ds.anch}" font-size="7.8" font-weight="${ds.sc === "fp8_wo_sel" ? 700 : 540}" fill="${ds.col}">${esc(ln)}</text>`;
    });
  }
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 6}" text-anchor="middle" class="ax-label">DualDet-v3-9B Weights (GB) vs. Stratified GZ5 Val AUC</text>`;

  const migHtml = `
    <div style="margin-top:10px; padding:10px 12px; border:1px solid ${C.border}; border-radius:8px; background:${C.surface};">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <div style="font-size:10.2px; font-weight:650; color:${C.ink};">Single Blackwell B300 (7g.268gb) Production Co-Location — Zero-Host-RAM Streaming Loader</div>
        <span class="stat-pill">2.87× Humanizer · 1.60× Detector Compression</span>
      </div>
      <div style="display:grid; grid-template-columns: 4fr 1fr 2fr; gap:6px; height:32px;">
        <div style="background:${C.indigo}; color:#fff; border-radius:6px; display:flex; align-items:center; justify-content:space-between; padding:0 10px; font-size:9px; font-weight:620;">
          <span>mig:4g.135gb — v195b NVFP4-PTQ (79.6 GiB + ~55 GiB KV &amp; headroom)</span>
          <span class="mono" style="font-size:8.6px;">486 tok/s</span>
        </div>
        <div style="background:${C.teal}; color:#fff; border-radius:6px; display:flex; align-items:center; justify-content:center; padding:0 5px; font-size:8.0px; font-weight:620; text-align:center; white-space:nowrap;">
          1g.34gb · DualDet 9.4G
        </div>
        <div style="background:#FFFFFF; color:${C.muted}; border:1.2px dashed ${C.subtle}; border-radius:6px; display:flex; align-items:center; justify-content:center; font-size:8.8px; font-weight:560;">
          2g.67gb Unallocated Headroom
        </div>
      </div>
    </div>
    <div class="stat-strip">
      <div class="metric-chip">Live Serving (n=${tel.humanizer_live_n_ge_100chars}): <strong>${tel.single_pass_pct}% single-pass (${tel.single_pass_count}/${tel.humanizer_live_n_ge_100chars})</strong></div>
      <div class="metric-chip">Output/Input Ratio: <strong>p50 ${tel.len_ratio_p50.toFixed(2)}× (IQR ${tel.len_ratio_iqr[0]}–${tel.len_ratio_iqr[1]}×)</strong></div>
      <div class="metric-chip">Humanizer E2E: <strong>p50 ${tel.e2e_latency_p50_s}s · p90 ${tel.e2e_latency_p90_s}s</strong></div>
      <div class="metric-chip">Detector Live E2E EMA: <strong>${tel.detector_e2e_ema_ms_range[0]}–${tel.detector_e2e_ema_ms_range[1]} ms</strong></div>
    </div>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 9 · Hardware-Aware Quantization &amp; Live Production Telemetry</div>
        <h2 class="fig-title">Near-Lossless Selective-Precision Compression, Single-B300 Co-Location &amp; Production Serving</h2>
        <p class="fig-subtitle">Boundary/attention protection preserves live stealth &amp; Classroom 99.2% Rec@1% FPR while shrinking memory 2.87× and serving n=373 live requests at 1.02× median length.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>Selected Production Winner (★)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>FP8 Baseline</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.violet}"></span>4-Bit All-Linear</span>
      </div>
    </div>
    <div class="grid-2" style="grid-template-columns: 1.16fr 1fr;">
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">122.6B v195b Quantization Bakeoff</div><div class="panel-sub">NVFP4 middle MLPs (2..83) + FP8 attn/boundary (0,1,84..87) + BF16 head</div></div></div></div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">DualDet-v3-9B Selective Quantization</div><div class="panel-sub">Layers 0,1,30,31 + DeltaNet gates + MultiScalePool kept in BF16</div></div></div></div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>
    ${migHtml}`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 9 (NEW V3 FLAGSHIP): Independent Third-Party HumanizerEval (24 Tools, 7 Detectors)
// =============================================================================
function buildFig9() {
  const lb = he.leaderboard;
  const W = 408, H = 224;

  // Panel A: 24-Humanizer Quality-Bypass Pareto Frontier
  const mA = { t: 18, r: 14, b: 34, l: 38 };
  const xA = d3.scaleLinear().domain([0, 112]).range([mA.l, W - mA.r]);
  const yA = d3.scaleLinear().domain([37, 84]).range([H - mA.b, mA.t]);
  let sA = "";
  for (const gx of [0, 20, 40, 60, 80, 100]) {
    sA += `<line x1="${xA(gx).toFixed(1)}" y1="${mA.t}" x2="${xA(gx).toFixed(1)}" y2="${H - mA.b}" stroke="${C.grid}" stroke-width="1" />`;
    sA += `<text x="${xA(gx).toFixed(1)}" y="${H - mA.b + 12}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  for (const gy of [40, 50, 60, 70, 80]) {
    sA += `<line x1="${mA.l}" y1="${yA(gy).toFixed(1)}" x2="${W - mA.r}" y2="${yA(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sA += `<text x="${mA.l - 5}" y="${(yA(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}</text>`;
  }
  // Highlighted region strictly dominated by v195b-NVFP4 (x < 79, y < 75)
  sA += `<rect x="${xA(0).toFixed(1)}" y="${yA(75.0).toFixed(1)}" width="${(xA(79.0) - xA(0)).toFixed(1)}" height="${(yA(37) - yA(75.0)).toFixed(1)}" fill="${C.indigoSoft}" opacity="0.45" />`;
  sA += svgPill(xA(51), yA(40.2), "17/23 paid tools dominated on both axes", { bg: "#FFFFFF", stroke: C.indigoBorder, color: C.indigo, fontSize: 6.5 });

  // Pareto frontier polyline (sorted by bypass asc: Ink -> DeftWriting -> v195b -> Phrasly)
  const paretoPts = lb.filter((d) => d.pareto_optimal).sort((a, b) => a.weighted_strict_bypass_pct - b.weighted_strict_bypass_pct);
  sA += `<path d="${d3.line().x((d) => xA(d.weighted_strict_bypass_pct)).y((d) => yA(d.quality_score))(paretoPts)}" fill="none" stroke="${C.indigo}" stroke-width="1.6" stroke-dasharray="4,2" opacity="0.75" />`;

  const labelSpecs = {
    phrasly: { txt: "Phrasly (#1)", dx: -4, dy: -8, anch: "end", col: C.tealDark, bold: true },
    writehuman: { txt: "WriteHuman (#2)", dx: 5, dy: -5, anch: "start", col: C.ink2 },
    stealth: { txt: "StealthGPT (#3)", dx: 5, dy: 7, anch: "start", col: C.ink2 },
    ecogpt: { txt: "v195b-NVFP4 (Ours ★)\n#4 Base · #1 Qual (>20%)", dx: -8, dy: -15, anch: "end", col: C.indigo, bold: true },
    rephrasy: { txt: "Rephrasy (#5)", dx: 5, dy: 11, anch: "start", col: C.muted },
    emulate: { txt: "Emulate (#6)", dx: -7, dy: 11, anch: "end", col: C.rose, bold: true },
    deftwriting: { txt: "DeftWriting", dx: 6, dy: 9, anch: "start", col: C.muted },
    ink: { txt: "Ink (3.7% byp)", dx: 7, dy: 2, anch: "start", col: C.muted },
  };
  for (const row of lb) {
    const cx = xA(row.weighted_strict_bypass_pct), cy = yA(row.quality_score);
    const isOurs = row.humanizer_id === "ecogpt";
    const isEm = row.humanizer_id === "emulate";
    const isTop = ["phrasly", "writehuman", "stealth", "rephrasy"].includes(row.humanizer_id);
    if (isOurs) {
      sA += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="9.0" fill="${C.indigo}" fill-opacity="0.16" />`;
      sA += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="5.4" fill="${C.indigo}" stroke="#FFFFFF" stroke-width="1.8" />`;
    } else if (isEm) {
      sA += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="4.4" fill="${C.rose}" stroke="#FFFFFF" stroke-width="1.3" />`;
    } else if (isTop) {
      sA += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="4.1" fill="${C.teal}" fill-opacity="0.88" stroke="#FFFFFF" stroke-width="1.2" />`;
    } else {
      sA += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="3.1" fill="${C.slateLight}" fill-opacity="0.72" stroke="#FFFFFF" stroke-width="0.9" />`;
    }
  }
  for (const [hid, sp] of Object.entries(labelSpecs)) {
    const row = lb.find((d) => d.humanizer_id === hid);
    const cx = xA(row.weighted_strict_bypass_pct), cy = yA(row.quality_score);
    sp.txt.split("\n").forEach((ln, idx) => {
      sA += `<text x="${(cx + sp.dx).toFixed(1)}" y="${(cy + sp.dy + idx * 9.0).toFixed(1)}" text-anchor="${sp.anch}" font-size="${sp.bold ? 7.3 : 6.8}" font-weight="${sp.bold ? 700 : 540}" fill="${sp.col}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3px;stroke-linejoin:round;">${esc(ln)}</text>`;
    });
  }
  sA += `<text x="${(mA.l + W - mA.r) / 2}" y="${H - 4}" text-anchor="middle" class="ax-label">Weighted Strict Detector Bypass (% across 7 commercial detectors)</text>`;
  sA += `<text transform="translate(12,${(mA.t + H - mA.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">3-Judge Writing Quality (/100)</text>`;

  // Panel B: 7-Detector Pass Rates (2 In-Loop vs 5 Zero-Shot OOD)
  const ecoRow = lb.find((d) => d.humanizer_id === "ecogpt");
  const stRow = lb.find((d) => d.humanizer_id === "stealth");
  const emRow = lb.find((d) => d.humanizer_id === "emulate");
  const detOrder = [
    { k: "pangram", lbl: "PG 4.1\n(30%)", ood: false },
    { k: "gptzero", lbl: "GZ 5.0b\n(25%)", ood: false },
    { k: "copyleaks", lbl: "Copyleaks\n(15%)", ood: true },
    { k: "winston", lbl: "Winston\n(5%)", ood: true },
    { k: "wasitaigenerated", lbl: "WasItAI\n(1%)", ood: true },
    { k: "zerogpt", lbl: "ZeroGPT\n(4%)", ood: true },
    { k: "originality", lbl: "Orig 5.0\n(20%)", ood: true },
  ];
  const mB = { t: 24, r: 10, b: 38, l: 34 };
  const xB = d3.scaleBand().domain(detOrder.map((d) => d.k)).range([mB.l, W - mB.r]).paddingInner(0.20).paddingOuter(0.06);
  const yB = d3.scaleLinear().domain([0, 114]).range([H - mB.b, mB.t]);
  let sB = "";
  for (const gy of [0, 25, 50, 75, 100]) {
    sB += `<line x1="${mB.l}" y1="${yB(gy).toFixed(1)}" x2="${W - mB.r}" y2="${yB(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sB += `<text x="${mB.l - 4}" y="${(yB(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  // Divider between 2 in-loop detectors and 5 zero-shot OOD detectors
  const sepX = (xB("gptzero") + xB.bandwidth() + xB("copyleaks")) / 2;
  sB += `<line x1="${sepX.toFixed(1)}" y1="${mB.t - 4}" x2="${sepX.toFixed(1)}" y2="${H - mB.b}" stroke="${C.subtle}" stroke-width="1.1" stroke-dasharray="3,2" />`;
  sB += svgPill((mB.l + sepX) / 2, mB.t - 10, "In-Loop (2)", { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 6.7 });
  sB += svgPill((sepX + W - mB.r) / 2, mB.t - 10, "Zero-Shot Unseen Detectors (5)", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 6.7 });

  const bwB = (xB.bandwidth() - 3) / 3;
  for (const dt of detOrder) {
    const gx = xB(dt.k);
    const vEco = ecoRow.detectors[dt.k].pct;
    const vSt = stRow.detectors[dt.k].pct;
    const vEm = emRow.detectors[dt.k].pct;
    sB += svgRoundedBarV(gx, yB(vEco), yB(0), bwB, C.indigo, { r: 2, opacity: 0.94 });
    sB += svgRoundedBarV(gx + bwB + 1.5, yB(vSt), yB(0), bwB, C.teal, { r: 2, opacity: 0.78 });
    sB += svgRoundedBarV(gx + 2 * (bwB + 1.5), yB(vEm), yB(0), bwB, C.rose, { r: 2, opacity: 0.78 });
    sB += `<text x="${(gx + bwB / 2).toFixed(1)}" y="${(yB(vEco) - 3).toFixed(1)}" text-anchor="middle" font-size="6.4" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">${vEco.toFixed(0)}</text>`;
    const mid = gx + xB.bandwidth() / 2;
    dt.lbl.split("\n").forEach((ln, idx) => {
      sB += `<text x="${mid.toFixed(1)}" y="${H - mB.b + 11 + idx * 9.0}" text-anchor="middle" font-size="6.9" font-weight="${idx === 0 ? 600 : 480}" fill="${idx === 0 ? C.ink2 : C.muted}">${ln}</text>`;
    });
  }
  sB += `<text x="${(mB.l + W - mB.r) / 2}" y="${H - 4}" text-anchor="middle" font-size="7.0" fill="${C.muted}">Numbers above indigo bars = v195b-NVFP4 strict pass % (vs. StealthGPT Super &amp; Emulate)</text>`;

  // Panel C: 8-Metric Writing Quality Profile (Horizontal grouped dot/lollipop chart)
  const phRow = lb.find((d) => d.humanizer_id === "phrasly");
  const qMetrics = [
    { k: "factual_consistency", lbl: "Factual Consist. (10%)" },
    { k: "structure", lbl: "Structure (15%)" },
    { k: "readability", lbl: "Readability (25%)" },
    { k: "meaning", lbl: "Meaning (20%)" },
    { k: "grammar_syntax", lbl: "Grammar & Syntax (10%)" },
    { k: "stance_preservation", lbl: "Stance Preserv. (5%)" },
    { k: "completeness", lbl: "Completeness (10%)" },
    { k: "hallucination_free", lbl: "Zero-Add Rubric* (5%)" },
  ];
  const mC = { t: 16, r: 24, b: 32, l: 108 };
  const xC = d3.scaleLinear().domain([0, 104]).range([mC.l, W - mC.r]);
  const yC = d3.scaleBand().domain(qMetrics.map((d) => d.k)).range([mC.t, H - mC.b]).padding(0.24);
  let sC = "";
  for (const gx of [0, 25, 50, 75, 100]) {
    sC += `<line x1="${xC(gx).toFixed(1)}" y1="${mC.t}" x2="${xC(gx).toFixed(1)}" y2="${H - mC.b}" stroke="${C.grid}" stroke-width="1" />`;
    sC += `<text x="${xC(gx).toFixed(1)}" y="${H - mC.b + 12}" text-anchor="middle" class="tick-label">${gx}</text>`;
  }
  for (const qm of qMetrics) {
    const cy = yC(qm.k) + yC.bandwidth() / 2;
    const vEco = ecoRow.quality_metrics[qm.k];
    const vPh = phRow.quality_metrics[qm.k];
    const vSt = stRow.quality_metrics[qm.k];
    const vEm = emRow.quality_metrics[qm.k];
    const lo = Math.min(vEco, vPh, vSt, vEm);
    const hi = Math.max(vEco, vPh, vSt, vEm);
    sC += `<line x1="${xC(lo).toFixed(1)}" y1="${cy.toFixed(1)}" x2="${xC(hi).toFixed(1)}" y2="${cy.toFixed(1)}" stroke="#CBD5E1" stroke-width="1.8" />`;
    sC += `<text x="${mC.l - 5}" y="${(cy + 2.8).toFixed(1)}" text-anchor="end" font-size="7.3" font-weight="${qm.k === "factual_consistency" || qm.k === "grammar_syntax" || qm.k === "readability" ? 680 : 520}" fill="${C.ink2}">${qm.lbl}</text>`;
    // Draw competitors first, then ours on top
    sC += `<circle cx="${xC(vEm).toFixed(1)}" cy="${cy.toFixed(1)}" r="3.4" fill="${C.rose}" stroke="#FFFFFF" stroke-width="0.9" />`;
    sC += `<circle cx="${xC(vSt).toFixed(1)}" cy="${cy.toFixed(1)}" r="3.4" fill="${C.teal}" stroke="#FFFFFF" stroke-width="0.9" />`;
    const pr = 3.5;
    sC += `<polygon points="${xC(vPh)},${cy - pr} ${xC(vPh) + pr},${cy} ${xC(vPh)},${cy + pr} ${xC(vPh) - pr},${cy}" fill="${C.amber}" stroke="#FFFFFF" stroke-width="0.9" />`;
    sC += `<circle cx="${xC(vEco).toFixed(1)}" cy="${cy.toFixed(1)}" r="4.5" fill="${C.indigo}" stroke="#FFFFFF" stroke-width="1.3" />`;
    if (vEco >= hi - 0.1) {
      sC += `<text x="${Math.min(W - 4, xC(hi) + 7).toFixed(1)}" y="${(cy + 2.8).toFixed(1)}" text-anchor="start" font-size="7.0" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">${vEco.toFixed(0)}</text>`;
    } else {
      sC += `<text x="${(xC(vEco) - 7).toFixed(1)}" y="${(cy - 5.5).toFixed(1)}" text-anchor="middle" font-size="6.8" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">${vEco.toFixed(0)}</text>`;
    }
  }
  sC += `<text x="${(mC.l + W - mC.r) / 2}" y="${H - 4}" text-anchor="middle" font-size="6.9" fill="${C.muted}">● Ours (indigo) · ◆ Phrasly (amber) · ● Super (teal) · ● Emulate (rose) · *20/24 tools ≤4%</text>`;

  // Panel D: 10-Genre Independent Replication Matrix (sorted by EcoGPT bypass)
  const gRows = [...he.ecogpt_by_genre].sort((a, b) => b.weighted_bypass_pct - a.weighted_bypass_pct);
  const mD = { t: 16, r: 62, b: 32, l: 96 };
  const xD = d3.scaleLinear().domain([0, 102]).range([mD.l, W - mD.r]);
  const yD = d3.scaleBand().domain(gRows.map((d) => d.genre)).range([mD.t, H - mD.b]).padding(0.22);
  let sD = "";
  for (const gx of [0, 25, 50, 75, 100]) {
    sD += `<line x1="${xD(gx).toFixed(1)}" y1="${mD.t}" x2="${xD(gx).toFixed(1)}" y2="${H - mD.b}" stroke="${C.grid}" stroke-width="1" />`;
    sD += `<text x="${xD(gx).toFixed(1)}" y="${H - mD.b + 12}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  for (const gr of gRows) {
    const py = yD(gr.genre);
    const isAcadSci = gr.category === "Academic and analytical" || gr.category === "Science and technology";
    const isEdit = gr.category === "Editorial and practical";
    const barCol = isAcadSci ? C.indigo : (isEdit ? C.teal : C.rose);
    sD += svgRoundedBarH(xD(0), xD(gr.weighted_bypass_pct), py, yD.bandwidth(), barCol, { r: 2.5, opacity: 0.90 });
    sD += `<text x="${mD.l - 5}" y="${(py + yD.bandwidth() / 2 + 2.8).toFixed(1)}" text-anchor="end" font-size="7.3" font-weight="${isAcadSci ? 640 : 520}" fill="${C.ink2}">${esc(gr.genre)}</text>`;
    const badge = `${gr.weighted_bypass_pct.toFixed(0)}% · Or ${gr.originality_pass}/5`;
    sD += `<text x="${(xD(gr.weighted_bypass_pct) + 4).toFixed(1)}" y="${(py + yD.bandwidth() / 2 + 2.8).toFixed(1)}" text-anchor="start" font-size="6.8" font-weight="650" font-family="'JetBrains Mono', monospace" fill="${barCol}">${badge}</text>`;
  }
  sD += `<text x="${(mD.l + W - mD.r) / 2}" y="${H - 4}" text-anchor="middle" font-size="6.9" fill="${C.muted}">■ Acad+Sci (20/20 PG+GZ) · ■ Editorial · ■ Bus+Pers (Orig5: 80% vs 5%, p=2.2e-6)</text>`;

  const emP = he.paired_vs_ecogpt.emulate;
  const gTest = he.ecogpt_genre_group_tests;
  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 3 · Independent Third-Party External Validation (HumanizerEval, Dec 19, 2026)</div>
        <h2 class="fig-title">24-Humanizer Benchmark: 50 Unseen 518-Word Texts, 7 Detectors &amp; 3 Judges</h2>
        <p class="fig-subtitle">SHA-256 committed external audit by StealthGPT Labs across 5 source LLMs × 10 genres (1,200 rewrites, 8,400 detector calls); single-pass v195b-NVFP4 is the sole open model.</p>
      </div>
      <div class="legend-row" style="max-width: 260px; flex-wrap: wrap; justify-content: flex-end; gap: 4px 10px;">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>v195b (Ours ★)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Phrasly (#1)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>Super (#3)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Emulate (#6)</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Quality–Bypass Pareto Frontier (24 Tools)</div><div class="panel-sub">Sole open model on 4-point Pareto frontier; dominates 17/23 paid tools</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sA}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">In-Loop vs. Zero-Shot 7-Detector Transfer</div><div class="panel-sub">100% Copyleaks · 98% Winston · 68% ZeroGPT · 44% OOD Originality 5.0</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sB}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">C</span><div><div class="panel-title">8-Metric Quality Profile (3-Judge Median)</div><div class="panel-sub">#1 Readability (75.6) · Tied #1 Factual (98%) · +42–50 pp Grammar</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sC}</svg>
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title-wrap"><span class="panel-badge">D</span><div><div class="panel-title">10-Genre Independent Replication (n=5/genre)</div><div class="panel-sub">Acad+Sci: 20/20 PG+GZ &amp; 16/20 Orig5 vs. Bus+Pers: 10/20 &amp; 1/20</div></div></div></div>
        <svg viewBox="0 0 ${W} ${H}">${sD}</svg>
      </div>
    </div>
    <div class="stat-strip">
      <div class="metric-chip">Overall Rank: <strong>#4 / 24 (77.80) · #1 Qual (&gt;20% Byp): 75.00</strong></div>
      <div class="metric-chip">vs. Emulate Qual: <strong>+15.42 pts (48/50 wins, ${fmtP(emP.quality_score_diff.sign_test_p)})</strong></div>
      <div class="metric-chip">vs. Emulate PG+GZ: <strong>78% vs. 60% (${fmtP(emP.detectors.pg_gz_joint.mcnemar_p)})</strong></div>
      <div class="metric-chip">Acad+Sci vs. Bus+Pers Orig5: <strong>80% vs. 5% (${fmtP(gTest.originality.fisher_p_two_sided)})</strong></div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

const figs = [
  { name: "fig_1_pareto_trajectory", html: buildFig1() },
  { name: "fig_2_capacity_scaling", html: buildFig2() },
  { name: "fig_3_alignment_pathologies", html: buildFig3() },
  { name: "fig_4_error_anatomy", html: buildFig4() },
  { name: "fig_5_detector_shortcuts", html: buildFig5() },
  { name: "fig_6_dualdet_v3_scaling", html: buildFig6() },
  { name: "fig_7_prism_head_to_head", html: buildFig7() },
  { name: "fig_8_blackwell_quantization", html: buildFig8() },
  { name: "fig_9_humanizereval_external", html: buildFig9() },
];

const manifest = [];
for (const f of figs) {
  const htmlPath = path.join(TMP, `${f.name}.html`);
  fs.writeFileSync(htmlPath, f.html, "utf8");
  manifest.push({ html: htmlPath, out_stem: path.join(FIG_DIR, f.name) });
}
const manPath = path.join(TMP, "manifest.json");
fs.writeFileSync(manPath, JSON.stringify(manifest, null, 2) + "\n", "utf8");
console.log(`Generated ${figs.length} HTML figures -> ${manPath}`);
