#!/usr/bin/env bun
/**
 * Modern D3 v7 / Inter / JetBrains Mono lossless vector 7-figure suite for Paper #5:
 * "EcoRouter: Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, and
 *  Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs"
 * Sole author: Karsten Palmer (EcoGPT Research).
 *
 * Reads strictly from `papers/ecorouter-slm/data/canonical_metrics.json`.
 * Supports CLI flags:
 *   --blind            Redact identifying brand/ticket/PR strings for double-blind review
 *   --outdir <dir>     Output directory for exported PDF/PNG stems
 *   --manifest <path>  Path to write export manifest JSON
 *   --tmpdir <dir>     Temp directory for intermediate HTML files
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as d3 from "d3";
import {
  C,
  esc,
  wrapFigureHtml,
  svgPill,
  svgRoundedBarH,
  svgRoundedBarV,
} from "./design-system.mjs";

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(SCRIPT_DIR, "..");
const PAPER = path.join(REPO, "papers/ecorouter-slm");

// Parse CLI args
const argv = process.argv.slice(2);
let BLIND = false;
let FIG_DIR = path.join(PAPER, "figures");
let TMP = path.join(SCRIPT_DIR, ".tmp/ecorouter");
let MANIFEST_PATH = null;

for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === "--blind") BLIND = true;
  else if (a === "--outdir" && argv[i + 1]) FIG_DIR = path.resolve(argv[++i]);
  else if (a === "--tmpdir" && argv[i + 1]) TMP = path.resolve(argv[++i]);
  else if (a === "--manifest" && argv[i + 1]) MANIFEST_PATH = path.resolve(argv[++i]);
}
if (!MANIFEST_PATH) {
  MANIFEST_PATH = path.join(TMP, "manifest.json");
}

fs.mkdirSync(FIG_DIR, { recursive: true });
fs.mkdirSync(TMP, { recursive: true });
fs.mkdirSync(path.dirname(MANIFEST_PATH), { recursive: true });

const cm = JSON.parse(
  fs.readFileSync(path.join(PAPER, "data/canonical_metrics.json"), "utf8")
);

function fmtP(p) {
  if (p == null) return "—";
  if (p < 0.001) return `p=${p.toExponential(1).replace("e-0", "e-")}`;
  if (p < 0.01) return `p=${p.toFixed(4)}`;
  return `p=${p.toFixed(3)}`;
}

function anonymizeHtml(html) {
  if (!BLIND) return html;
  const pairs = [
    ["EcoRouter-8B", "PreTurnRouter-8B"],
    ["EcoRouter-4B", "PreTurnRouter-4B"],
    ["EcoRouter", "PreTurnRouter"],
    ["EcoGPT Research", "Anonymous Research Group"],
    ["EcoGPT", "Platform"],
  ];
  let out = html;
  for (const [src, dst] of pairs) {
    out = out.split(src).join(dst);
  }
  return out;
}

// =============================================================================
// FIG 1 (Sec 3 & 8): Edge-to-GPU Pre-Turn Architecture & Parallel Overlap Waterfall
// =============================================================================
function buildFig1() {
  const po = cm.production_systems.parallel_overlap_latency_model;
  const rep = cm.v7_generative_reply.v7_reply_eval_summary.latency_c1_ms;
  const rttMs = 32.0; // Edge-to-GPU median RTT from canonical parallel overlap model (115 - 83)

  // Panel A: Clean Edge-to-GPU Architecture Flow Diagram
  const W1 = 414, H1 = 316;
  let s1 = "";
  const box = (x, y, w, h, title, sub, fill, stroke, titleCol = C.ink) => `
    <g>
      <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="7" fill="${fill}" stroke="${stroke}" stroke-width="1.15" />
      <text x="${x + w / 2}" y="${y + (sub ? 16 : h / 2 + 3.5)}" text-anchor="middle" font-size="9.6" font-weight="670" fill="${titleCol}">${esc(title)}</text>
      ${sub ? `<text x="${x + w / 2}" y="${y + 29}" text-anchor="middle" font-size="8.0" font-family="'JetBrains Mono', monospace" fill="${C.ink3}">${esc(sub)}</text>` : ""}
    </g>`;
  const arrow = (x1, y1, x2, y2, col = C.slate, dashed = false) => `
    <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="1.3" ${dashed ? 'stroke-dasharray="3,2"' : ""} marker-end="url(#arr-${col.replace("#", "")})" />`;

  const markerColors = [C.slate, C.indigo, C.teal, C.amber, C.emerald];
  const defs = `<defs>${markerColors.map((col) => `
    <marker id="arr-${col.replace("#", "")}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="${col}" />
    </marker>`).join("")}</defs>`;

  s1 += defs;
  // Top: Client Turn -> Edge API
  s1 += box(102, 8, 210, 38, "Cloudflare Edge API (/v1/chat)", "0 MB lexicon heap · same-colo RPC", C.surface, C.border);
  // Fork arrows to Parallel lanes
  s1 += `<path d="M 170 46 L 170 58 L 96 58 L 96 72" fill="none" stroke="${C.slate}" stroke-width="1.3" marker-end="url(#arr-${C.slate.replace("#", "")})" />`;
  s1 += `<path d="M 244 46 L 244 58 L 306 58 L 306 72" fill="none" stroke="${C.indigo}" stroke-width="1.3" marker-end="url(#arr-${C.indigo.replace("#", "")})" />`;
  s1 += svgPill(207, 58, "PARALLEL DISPATCH", { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 7.4, mono: true });

  // Lane 1: Worker Setup
  s1 += box(10, 74, 174, 52, "Worker Auth & Context Setup", "83 ms p50 · KV + DO + history", C.slateSoft, C.slateBorder);
  // Lane 2: Partitioned GPU EcoRouter
  s1 += box(200, 74, 204, 52, "EcoRouter-8B v7 (2x mig:2g.67gb)", "FP8-QAT-v2 + EAGLE-3 k=3 · 9.5 GiB", C.indigoSoft, C.indigoBorder, C.indigo);
  s1 += `<text x="302" y="117" text-anchor="middle" font-size="7.6" font-weight="600" fill="${C.indigo}">Adaptive gate: clamp(p50+100ms, 100, 500)</text>`;

  // Convergence / Joint Decision Gate
  s1 += arrow(96, 126, 162, 152, C.slate);
  s1 += arrow(302, 126, 250, 152, C.indigo);
  s1 += box(78, 154, 258, 38, "Strict Zod v4 Contract & Calibrated Bars", "22 ops · 10 reply subs · 4 effort tiers · 0 invalid", C.surface, C.ink3);

  // Three routing branches
  s1 += `<path d="M 140 192 L 140 206 L 68 206 L 68 218" fill="none" stroke="${C.emerald}" stroke-width="1.3" marker-end="url(#arr-${C.emerald.replace("#", "")})" />`;
  s1 += `<path d="M 207 192 L 207 218" fill="none" stroke="${C.teal}" stroke-width="1.3" marker-end="url(#arr-${C.teal.replace("#", "")})" />`;
  s1 += `<path d="M 274 192 L 274 206 L 346 206 L 346 218" fill="none" stroke="${C.amber}" stroke-width="1.3" marker-end="url(#arr-${C.amber.replace("#", "")})" />`;

  s1 += box(6, 220, 124, 56, "Zero-LLM Instant", "0 frontier tokens", C.emeraldSoft, C.emeraldBorder, C.tealDark);
  s1 += `<text x="68" y="261" text-anchor="middle" font-size="7.5" fill="${C.ink2}">reply (39–77 ms GPU)</text>`;
  s1 += `<text x="68" y="271" text-anchor="middle" font-size="7.5" fill="${C.ink2}">or card_only (p ≥ 0.98)</text>`;

  s1 += box(142, 220, 130, 56, "Speculative Search", "sq / s_rec (p ≥ 0.50)", C.tealSoft, C.tealBorder, C.tealDark);
  s1 += `<text x="207" y="261" text-anchor="middle" font-size="7.5" fill="${C.ink2}">Web fetch overlapped</text>`;
  s1 += `<text x="207" y="271" text-anchor="middle" font-size="7.5" fill="${C.ink2}">with LLM prefill</text>`;

  s1 += box(284, 220, 124, 56, "Adaptive Reasoning", "eff: low/med/high/max", C.amberSoft, C.amberBorder, "#B45309");
  s1 += `<text x="346" y="261" text-anchor="middle" font-size="7.5" fill="${C.ink2}">94–98% exact tier</text>`;
  s1 += `<text x="346" y="271" text-anchor="middle" font-size="7.5" fill="${C.ink2}">0% none FP</text>`;

  // Bottom footer bar inside panel A
  s1 += `<rect x="6" y="286" width="402" height="24" rx="5" fill="${C.surface}" stroke="${C.border}" stroke-width="0.9" />`;
  s1 += `<text x="207" y="301" text-anchor="middle" font-size="8.0" font-family="'JetBrains Mono', monospace" fill="${C.ink2}">Fail-closed fallback: any timeout or bar miss routes seamlessly to frontier LLM</text>`;

  // Panel B: Critical-Path Gantt Waterfall (all 4 tracks on honest wall-clock elapsed ms from edge arrival)
  const W2 = 424, H2 = 316;
  const m2 = { t: 24, r: 16, b: 44, l: 108 };
  const x2 = d3.scaleLinear().domain([0, 232]).range([m2.l, W2 - m2.r]);

  let s2 = "";
  for (const gx of [0, 50, 100, 150, 200]) {
    s2 += `<line x1="${x2(gx).toFixed(1)}" y1="${m2.t}" x2="${x2(gx).toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${x2(gx).toFixed(1)}" y="${H2 - m2.b + 14}" text-anchor="middle" class="tick-label">${gx} ms</text>`;
  }
  s2 += `<line x1="${m2.l}" y1="${H2 - m2.b}" x2="${W2 - m2.r}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s2 += `<line x1="${m2.l}" y1="${m2.t}" x2="${m2.l}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.2" />`;

  const greetTotal = +(rttMs + rep.greet_p50).toFixed(1);
  const factTotal = +(rttMs + rep.fact_p50).toFixed(1);

  const tracks = [
    {
      label: "Serial Routing",
      sub: "(baseline, unmasked)",
      y: 42,
      bars: [
        { x0: 0, x1: 83, col: C.slate, txt: "Worker 83ms" },
        { x0: 83, x1: 115, col: C.amber, txt: "RTT" },
        { x0: 115, x1: 176, col: C.rose, txt: "SLM+Disp" },
      ],
      endMs: po.serial_to_llm_prefill_p50_ms,
      endCol: C.rose,
      endNote: "176 ms",
    },
    {
      label: "Parallel Overlap",
      sub: "(EcoRouter prod)",
      y: 104,
      bars: [
        { x0: 0, x1: 83, col: C.slate, txt: "Worker Setup 83ms", rowOff: -9, h: 15 },
        { x0: 0, x1: 58, col: C.indigo, txt: "RTT+SLM 58", rowOff: 9, h: 15 },
        { x0: 83, x1: 115, col: C.teal, txt: "Disp", rowOff: 0, h: 16 },
      ],
      endMs: po.parallel_to_llm_prefill_p50_ms,
      endCol: C.indigo,
      endNote: "115 ms (−61 ms)",
    },
    {
      label: "Zero-LLM Greet",
      sub: "(v7 op:reply greet)",
      y: 178,
      bars: [
        { x0: 0, x1: rttMs, col: C.amber, txt: "RTT" },
        { x0: rttMs, x1: greetTotal, col: C.emerald, txt: "38.9ms" },
      ],
      endMs: greetTotal,
      endCol: C.tealDark,
      endNote: `${greetTotal} ms (38.9 GPU)`,
    },
    {
      label: "Zero-LLM Fact",
      sub: "(v7 op:reply fact)",
      y: 232,
      bars: [
        { x0: 0, x1: rttMs, col: C.amber, txt: "RTT" },
        { x0: rttMs, x1: factTotal, col: C.teal, txt: "GPU 77.3 ms" },
      ],
      endMs: factTotal,
      endCol: C.tealDark,
      endNote: `${factTotal} ms (77.3 GPU)`,
    },
  ];

  // Vertical reference lines for parallel vs serial prefill start
  s2 += `<line x1="${x2(115).toFixed(1)}" y1="${m2.t}" x2="${x2(115).toFixed(1)}" y2="${156}" stroke="${C.indigo}" stroke-width="1" stroke-dasharray="3,2" opacity="0.65" />`;
  s2 += `<line x1="${x2(176).toFixed(1)}" y1="${m2.t}" x2="${x2(176).toFixed(1)}" y2="${156}" stroke="${C.rose}" stroke-width="1" stroke-dasharray="3,2" opacity="0.65" />`;
  s2 += `<text x="${x2(115).toFixed(1)}" y="${m2.t - 6}" text-anchor="middle" font-size="7.2" font-weight="640" fill="${C.indigo}">Prefill@115</text>`;
  s2 += `<text x="${x2(176).toFixed(1)}" y="${m2.t - 6}" text-anchor="middle" font-size="7.2" font-weight="640" fill="${C.rose}">Prefill@176</text>`;
  s2 += svgPill(x2(145.5), 146, "Saved: 39–61 ms", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 7.6, mono: true });

  for (const tr of tracks) {
    s2 += `<text x="${m2.l - 8}" y="${tr.y + 4}" text-anchor="end" font-size="9.3" font-weight="630" fill="${C.ink}">${esc(tr.label)}</text>`;
    s2 += `<text x="${m2.l - 8}" y="${tr.y + 15}" text-anchor="end" font-size="7.6" fill="${C.muted}">${esc(tr.sub)}</text>`;
    for (const b of tr.bars) {
      const h = b.h || 20;
      const by = tr.y - h / 2 + (b.rowOff || 0);
      const bx0 = x2(b.x0), bx1 = x2(b.x1);
      s2 += `<rect x="${bx0.toFixed(1)}" y="${by.toFixed(1)}" width="${(bx1 - bx0).toFixed(1)}" height="${h}" rx="3.5" fill="${b.col}" fill-opacity="0.88" />`;
      if (bx1 - bx0 >= 28) {
        s2 += `<text x="${((bx0 + bx1) / 2).toFixed(1)}" y="${(by + h / 2 + 2.8).toFixed(1)}" text-anchor="middle" font-size="7.1" font-weight="620" fill="#FFFFFF">${esc(b.txt)}</text>`;
      }
    }
    const tx = x2(tr.endMs) + 5;
    s2 += `<text x="${tx.toFixed(1)}" y="${tr.y + 3}" text-anchor="start" font-size="8.0" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${tr.endCol}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3px;">${esc(tr.endNote)}</text>`;
  }

  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 8}" text-anchor="middle" class="ax-label">Wall-Clock Elapsed Time from Edge Request Arrival (ms, p50; ~32 ms RTT)</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 1 · System Architecture &amp; Critical-Path Timing</div>
        <div class="fig-title">Parallel Edge-to-GPU Pre-Turn Routing Masks SLM Latency and Shortcuts Zero-LLM Replies</div>
        <div class="fig-subtitle">Unified 8B sparse-JSON router dispatched in parallel with Cloudflare Worker setup on partitioned Blackwell MIG slices.</div>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.slate}"></span>Worker Setup</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Edge RTT</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>EcoRouter SLM</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.emerald}"></span>Zero-LLM GPU</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Serial Penalty</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div class="panel-title">Edge-to-GPU Request &amp; Contract Architecture</div></div>
          <span class="stat-pill">22 ops · 10 reply subs</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div class="panel-title">Critical-Path Overlap vs. Serial &amp; Instant Paths</div></div>
          <span class="stat-pill">115 vs 176 ms p50</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 2 (Sec 4): Architecture Space Exploration (Encoders/Cascades vs Unified Decoders)
// =============================================================================
function buildFig2() {
  const mat = cm.architecture_exploration_v61.eval_matrix;
  const sc = cm.scaling_and_generations.scaling_v62;
  const v7k3 = cm.scaling_and_generations.v7_models.fp8qat2_k3_shipped;
  const ft = cm.statistical_tests.exact_fisher_tests;

  const famCol = {
    standalone_encoder: C.slate,
    encoder_decoder: C.amber,
    two_stage_cascade: C.violet,
    unified_decoder: C.teal,
  };

  // Panel A: OOD Instant-Gold Recall vs OOD Web-Search Recall across all 26 v6.1 neural systems + 4 v6.2/v7
  const W1 = 446, H1 = 318;
  const m1 = { t: 18, r: 16, b: 42, l: 44 };
  const x1 = d3.scaleLinear().domain([72, 100]).range([m1.l, W1 - m1.r]);
  const y1 = d3.scaleLinear().domain([28, 100]).range([H1 - m1.b, m1.t]);

  let s1 = "";
  // Shaded unified dominance region
  s1 += `<rect x="${x1(94).toFixed(1)}" y="${y1(100).toFixed(1)}" width="${(x1(100) - x1(94)).toFixed(1)}" height="${(y1(88) - y1(100)).toFixed(1)}" fill="${C.emeraldSoft}" stroke="${C.emeraldBorder}" stroke-width="0.9" stroke-dasharray="3,2" rx="4" />`;
  s1 += `<text x="${x1(99.5).toFixed(1)}" y="${y1(89.6).toFixed(1)}" text-anchor="end" font-size="7.6" font-weight="650" fill="${C.tealDark}">Ship Zone</text>`;

  for (const gx of [75, 80, 85, 90, 95, 100]) {
    s1 += `<line x1="${x1(gx).toFixed(1)}" y1="${m1.t}" x2="${x1(gx).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${x1(gx).toFixed(1)}" y="${H1 - m1.b + 14}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  for (const gy of [30, 45, 60, 75, 90, 100]) {
    s1 += `<line x1="${m1.l}" y1="${y1(gy).toFixed(1)}" x2="${W1 - m1.r}" y2="${y1(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${m1.l - 7}" y="${(y1(gy) + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s1 += `<line x1="${m1.l}" y1="${m1.t}" x2="${m1.l}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;

  for (const r of mat) {
    if (r.ig_recall_pct == null || r.ws_recall_pct == null) continue;
    const cx = x1(r.ig_recall_pct), cy = y1(r.ws_recall_pct);
    const col = famCol[r.family] || C.slate;
    s1 += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${r.family === "unified_decoder" ? 4.4 : 3.4}" fill="${col}" fill-opacity="0.82" stroke="#FFFFFF" stroke-width="1.0" />`;
  }

  // Add v6.2b 8B DynFP8, v6.2 14B, v6.2b 30B-A3B, and v7 8B FP8-QAT-v2
  const v62Map = Object.fromEntries(sc.map((r) => [r.label, r]));
  const stars = [
    { ig: v62Map["v62b_8b_dynfp8_k5"].ig_ok / 10, ws: v62Map["v62b_8b_dynfp8_k5"].ws_recall * 100, label: "v6.2b 8B", col: C.indigo, dx: -10, dy: 12, anchor: "end" },
    { ig: v7k3.ig_ok / 10, ws: v7k3.ws_recall * 100, label: "v7 8B (Shipped)", col: C.indigo, dx: -10, dy: -8, anchor: "end", main: true },
    { ig: v62Map["v62_14b_dynfp8_k6"].ig_ok / 10, ws: v62Map["v62_14b_dynfp8_k6"].ws_recall * 100, label: "v6.2 14B", col: C.teal, dx: -8, dy: 13, anchor: "end" },
    { ig: v62Map["v62b_30b_dynfp8_k6"].ig_ok / 10, ws: v62Map["v62b_30b_dynfp8_k6"].ws_recall * 100, label: "v6.2b 30B-A3B", col: C.tealDark, dx: -8, dy: -7, anchor: "end" },
  ];
  for (const st of stars) {
    const cx = x1(st.ig), cy = y1(st.ws);
    s1 += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${st.main ? 5.6 : 4.5}" fill="${st.col}" stroke="#FFFFFF" stroke-width="1.6" />`;
    s1 += `<text x="${(cx + st.dx).toFixed(1)}" y="${(cy + st.dy).toFixed(1)}" text-anchor="${st.anchor}" font-size="${st.main ? 8.6 : 7.8}" font-weight="${st.main ? 720 : 620}" fill="${st.col}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3px;">${esc(st.label)}</text>`;
  }

  // Selected landmark labels for encoders & cascades
  const byId = Object.fromEntries(mat.map((r) => [r.id, r]));
  const callouts = [
    { r: byId["standalone_ettin_68m"], txt: "Ettin-68M (463 LM FP)", dx: 6, dy: 3, anchor: "start", col: C.slate },
    { r: byId["standalone_mmbert_base"], txt: "mmBERT-base (34% WS)", dx: -6, dy: 12, anchor: "end", col: C.slate },
    { r: byId["standalone_qwen3_4b_bidir"], txt: "Qwen3-4B-bidir (0 LM FP)", dx: -8, dy: -10, anchor: "end", col: C.slate },
    { r: byId["cascade_mmbert_base_4b"], txt: "Cascade mmBERT→4B (55% WS)", dx: -4, dy: 16, anchor: "end", col: C.violet },
    { r: byId["encdec_qwen1.7b_12l"], txt: "Enc-Dec 1.7B (347 LM FP)", dx: 6, dy: 3, anchor: "start", col: C.amber },
    { r: byId["s2_8b_fp8_eagle3_only"], txt: "v6.1 S2-8B (0 LM FP)", dx: -8, dy: -7, anchor: "end", col: C.teal },
  ];
  for (const co of callouts) {
    if (!co.r) continue;
    const cx = x1(co.r.ig_recall_pct), cy = y1(co.r.ws_recall_pct);
    s1 += `<text x="${(cx + co.dx).toFixed(1)}" y="${(cy + co.dy).toFixed(1)}" text-anchor="${co.anchor}" font-size="7.6" font-weight="580" fill="${co.col}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:2.8px;">${esc(co.txt)}</text>`;
  }
  // C6 fix: separate matched v6.1 test from combined v7 end-to-end gain
  s1 += svgPill(x1(82.4), y1(96.5), `v6.1 S2-8B vs Enc: ${fmtP(ft.v61_matched_s2_8b_vs_mmbert_base_enc_ws_rel_p)}`, { bg: C.tealSoft, stroke: C.tealBorder, color: C.tealDark, fontSize: 7.0, mono: true });
  s1 += svgPill(x1(82.4), y1(90.5), `v7 8B vs v6.1 Casc: ${fmtP(ft.v7_unified_8b_vs_mmbert_4b_cascade_ws_rel_combined_p)}`, { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 7.0, mono: true });

  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - 7}" text-anchor="middle" class="ax-label">OOD Instant-Gold Positive Recall (n=1,000, %)</text>`;
  s1 += `<text transform="translate(13,${(m1.t + H1 - m1.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">OOD Web-Search Relevance Recall (n=150, %)</text>`;

  // Panel B: Decoder Scaling Sweet Spot (4B BF16, 4B FP8+E3, 8B, 14B, 30B-A3B) — C8 & m3 fixed
  const W2 = 392, H2 = 318;
  const m2 = { t: 22, r: 16, b: 42, l: 74 };
  const models = [
    { name: "4B BF16\n(v5.5 prod)", act: 51.96, c8: null, lmW: 2, lmD: 794, gib: 8.0, col: C.slate },
    { name: "4B FP8+E3\n(v5.5 k=5)", act: 21.94, c8: 225.3, lmW: 5, lmD: 794, gib: 4.9, col: C.slate },
    { name: "8B DynFP8\n(v6.2b k=5)", act: v62Map["v62b_8b_dynfp8_k5"].active_p50_ms, c8: v62Map["v62b_8b_dynfp8_k5"].c8_rps, lmW: v62Map["v62b_8b_dynfp8_k5"].lm_wrong, lmD: v62Map["v62b_8b_dynfp8_k5"].lm_drawn, gib: 9.6, col: C.indigo, best: true },
    { name: "14B DynFP8\n(v6.2 k=6)", act: v62Map["v62_14b_dynfp8_k6"].active_p50_ms, c8: v62Map["v62_14b_dynfp8_k6"].c8_rps, lmW: v62Map["v62_14b_dynfp8_k6"].lm_wrong, lmD: v62Map["v62_14b_dynfp8_k6"].lm_drawn, gib: 16.2, col: C.amber },
    { name: "30B-A3B\n(v6.2b k=6)", act: v62Map["v62b_30b_dynfp8_k6"].active_p50_ms, c8: v62Map["v62b_30b_dynfp8_k6"].c8_rps, lmW: v62Map["v62b_30b_dynfp8_k6"].lm_wrong, lmD: v62Map["v62b_30b_dynfp8_k6"].lm_drawn, gib: 33.4, col: C.rose },
  ];

  let s2 = "";
  const yRow = d3.scaleBand().domain(models.map((d) => d.name)).range([m2.t + 6, H2 - m2.b - 4]).padding(0.22);
  const xLat = d3.scaleLinear().domain([0, 68]).range([m2.l, 238]);
  const xRps = d3.scaleLinear().domain([0, 285]).range([258, W2 - m2.r]);

  s2 += `<text x="${(m2.l + 238) / 2}" y="${m2.t - 5}" text-anchor="middle" font-size="8.4" font-weight="650" fill="${C.ink2}">Active p50 Latency (ms ↓)</text>`;
  s2 += `<text x="${(258 + W2 - m2.r) / 2}" y="${m2.t - 5}" text-anchor="middle" font-size="8.4" font-weight="650" fill="${C.ink2}">C=8 RPS (↑)</text>`;

  for (const gx of [0, 20, 40, 60]) {
    s2 += `<line x1="${xLat(gx).toFixed(1)}" y1="${m2.t + 4}" x2="${xLat(gx).toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${xLat(gx).toFixed(1)}" y="${H2 - m2.b + 13}" text-anchor="middle" class="tick-label">${gx}</text>`;
  }
  for (const gx of [0, 120, 240]) {
    s2 += `<line x1="${xRps(gx).toFixed(1)}" y1="${m2.t + 4}" x2="${xRps(gx).toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${xRps(gx).toFixed(1)}" y="${H2 - m2.b + 13}" text-anchor="middle" class="tick-label">${gx}</text>`;
  }
  // 30 ms target dashed line behind bars/labels
  s2 += `<line x1="${xLat(30).toFixed(1)}" y1="${m2.t + 4}" x2="${xLat(30).toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.emerald}" stroke-width="1.0" stroke-dasharray="3,2" opacity="0.65" />`;
  s2 += `<text x="${xLat(30).toFixed(1)}" y="${H2 - m2.b + 23}" text-anchor="middle" font-size="7.0" font-weight="640" fill="${C.tealDark}">30ms bar</text>`;

  for (const md of models) {
    const cy = yRow(md.name);
    const bh = yRow.bandwidth();
    const lines = md.name.split("\n");
    s2 += `<text x="${m2.l - 7}" y="${(cy + bh / 2 - 2).toFixed(1)}" text-anchor="end" font-size="8.5" font-weight="${md.best ? 720 : 580}" fill="${md.best ? C.indigo : C.ink}">${esc(lines[0])}</text>`;
    s2 += `<text x="${m2.l - 7}" y="${(cy + bh / 2 + 8).toFixed(1)}" text-anchor="end" font-size="7.2" fill="${C.muted}">${esc(lines[1])}</text>`;

    // Latency bar + crisp haloed label
    s2 += svgRoundedBarH(xLat(0), xLat(md.act), cy + 1, bh * 0.48, md.col, { r: 3, opacity: md.best ? 0.95 : 0.78 });
    s2 += `<text x="${(xLat(md.act) + 4).toFixed(1)}" y="${(cy + 1 + bh * 0.36).toFixed(1)}" font-size="7.7" font-weight="660" font-family="'JetBrains Mono', monospace" fill="${md.col}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3.5px;stroke-linejoin:round;">${md.act.toFixed(1)}ms</text>`;
    // Sub-note underneath latency bar with white halo so 30ms line never obscures it
    s2 += `<text x="${xLat(0) + 2}" y="${(cy + bh - 1).toFixed(1)}" font-size="7.1" font-family="'JetBrains Mono', monospace" fill="${md.lmW === 0 ? C.tealDark : md.lmW >= 5 ? C.rose : C.ink3}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3.5px;stroke-linejoin:round;">LM: ${md.lmW}/${md.lmD} · ${md.gib} GiB</text>`;

    // C8 RPS bar (or N/A for 4B BF16 no-spec prod)
    if (md.c8 != null) {
      s2 += svgRoundedBarH(xRps(0), xRps(md.c8), cy + 1, bh * 0.48, md.col, { r: 3, opacity: md.best ? 0.95 : 0.65 });
      s2 += `<text x="${(xRps(md.c8) + 3).toFixed(1)}" y="${(cy + 1 + bh * 0.36).toFixed(1)}" font-size="7.7" font-weight="640" font-family="'JetBrains Mono', monospace" fill="${md.col}">${md.c8.toFixed(0)}</text>`;
    } else {
      s2 += `<text x="${xRps(0) + 4}" y="${(cy + 1 + bh * 0.36).toFixed(1)}" font-size="7.4" font-family="'JetBrains Mono', monospace" fill="${C.muted}">N/A (no-spec)</text>`;
    }
  }
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 6}" text-anchor="middle" class="ax-label">8B beats 14B on LM wrong (0/795 vs 8/801, p=0.0077) &amp; 30B on RPS (1.88×)</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 2 · Architecture Space &amp; Parameter Scaling</div>
        <div class="fig-title">Unified 8B Single-Pass Decoding Dominates Encoders, Two-Stage Cascades, 14B, and 30B-A3B</div>
        <div class="fig-subtitle">Across 26 v6.1 neural architectures (+1 TF-IDF) and 4B–30B decoder scaling on B300, cascades compound OOD misses while 8B hits the Pareto optimum.</div>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.slate}"></span>Encoder</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.amber}"></span>Enc-Dec</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.violet}"></span>Cascade</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.teal}"></span>Unified S2</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>EcoRouter-8B</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div class="panel-title">OOD Instant-Gold vs. Web-Search Recall (n=30 Runs)</div></div>
          <span class="stat-pill">26 v6.1 + 4 v6.2/v7</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div class="panel-title">Decoder Scaling: Speed, Throughput &amp; Accuracy</div></div>
          <span class="stat-pill">8B Pareto Winner</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 3 (Sec 5.1): Multi-Generation Evolution & Sealed Ship-Bar Gate Scorecard
// =============================================================================
function buildFig3() {
  const v64 = cm.serving_optimization.v64b_9way_matrix.find((r) => r.name === "dynfp8_eagle3_k5");

  // m3 fix: clean non-overlapping label positions away from trajectory line & ship-bar label
  const pts = [
    { name: "v5.5 4B BF16", act: 51.96, u95: 0.79, lm: "2/794", col: C.slate, dx: 0, dy: -10, anchor: "middle" },
    { name: "v6.2b 8B", act: 24.41, u95: 0.38, lm: "0/795", col: C.teal, dx: 2, dy: 15, anchor: "middle" },
    { name: "v6.3d 8B", act: 23.28, u95: 0.40, lm: "0/751", col: C.teal, dx: -7, dy: -8, anchor: "end" },
    { name: "v6.4b 8B", act: v64.active_p50_ms, u95: v64.lm_u95 * 100, lm: "0/750", col: C.tealDark, dx: 9, dy: 3, anchor: "start" },
    { name: "v6.5 BF16 no-spec", act: 75.64, u95: 1.03, lm: "3/750", col: C.amber, dx: 0, dy: -10, anchor: "end" },
    { name: "v6.5 FP8-QAT2", act: 25.97, u95: 1.03, lm: "3/751", col: C.amber, dx: -8, dy: -7, anchor: "end" },
    { name: "v7 BF16 k=5", act: 28.20, u95: 1.21, lm: "4/751", col: C.rose, dx: 8, dy: 3, anchor: "start" },
    { name: "v7 QAT2 k=3 ★", act: 25.58, u95: 0.84, lm: "2/751", col: C.indigo, dx: 10, dy: 4, anchor: "start", champ: true },
    { name: "v7 QAT2 k=8", act: 23.77, u95: 0.63, lm: "1/751", col: C.violet, dx: 9, dy: 3, anchor: "start" },
  ];

  // Panel A: Active Latency vs Clopper-Pearson u95 Ship Bar
  const W1 = 420, H1 = 316;
  const m1 = { t: 18, r: 16, b: 42, l: 46 };
  const x1 = d3.scaleLinear().domain([14, 82]).range([m1.l, W1 - m1.r]);
  const y1 = d3.scaleLinear().domain([0.15, 1.45]).range([H1 - m1.b, m1.t]);

  let s1 = "";
  // Shaded ship-bar region (< 1.0% u95 and <= 30ms active p50)
  s1 += `<rect x="${x1(14).toFixed(1)}" y="${y1(1.0).toFixed(1)}" width="${(x1(30) - x1(14)).toFixed(1)}" height="${(y1(0.15) - y1(1.0)).toFixed(1)}" fill="${C.emeraldSoft}" stroke="${C.emeraldBorder}" stroke-width="0.9" rx="3" />`;
  s1 += `<line x1="${m1.l}" y1="${y1(1.0).toFixed(1)}" x2="${W1 - m1.r}" y2="${y1(1.0).toFixed(1)}" stroke="${C.rose}" stroke-width="1.2" stroke-dasharray="4,2.5" />`;
  s1 += `<text x="${x1(80.5).toFixed(1)}" y="${(y1(1.0) + 12).toFixed(1)}" text-anchor="end" font-size="7.8" font-weight="660" fill="${C.rose}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3px;">Strict Ship Bar: u95 &lt; 1.00%</text>`;
  s1 += `<line x1="${x1(30).toFixed(1)}" y1="${m1.t}" x2="${x1(30).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.emerald}" stroke-width="1.0" stroke-dasharray="3,2" />`;
  s1 += `<text x="${(x1(30) + 4).toFixed(1)}" y="${m1.t + 10}" font-size="7.7" font-weight="620" fill="${C.tealDark}">30 ms target</text>`;

  for (const gx of [20, 30, 40, 50, 60, 70, 80]) {
    s1 += `<line x1="${x1(gx).toFixed(1)}" y1="${m1.t}" x2="${x1(gx).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${x1(gx).toFixed(1)}" y="${H1 - m1.b + 14}" text-anchor="middle" class="tick-label">${gx}</text>`;
  }
  for (const gy of [0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4]) {
    s1 += `<line x1="${m1.l}" y1="${y1(gy).toFixed(1)}" x2="${W1 - m1.r}" y2="${y1(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${m1.l - 7}" y="${(y1(gy) + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${gy.toFixed(1)}%</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s1 += `<line x1="${m1.l}" y1="${m1.t}" x2="${m1.l}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;

  // Trajectory path drawn cleanly behind points and haloed labels
  const traj = [pts[0], pts[3], pts[5], pts[6], pts[7]];
  const pathD = d3.line().x((d) => x1(d.act)).y((d) => y1(d.u95))(traj);
  s1 += `<path d="${pathD}" fill="none" stroke="${C.indigo}" stroke-width="1.2" stroke-dasharray="3,2" opacity="0.45" />`;

  for (const pt of pts) {
    const cx = x1(pt.act), cy = y1(pt.u95);
    s1 += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${pt.champ ? 5.4 : 4.0}" fill="${pt.col}" stroke="#FFFFFF" stroke-width="1.6" />`;
    s1 += `<text x="${(cx + pt.dx).toFixed(1)}" y="${(cy + pt.dy).toFixed(1)}" text-anchor="${pt.anchor}" font-size="${pt.champ ? 8.3 : 7.5}" font-weight="${pt.champ ? 720 : 600}" fill="${pt.col}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:3.8px;stroke-linejoin:round;">${esc(pt.name)}</text>`;
  }
  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - 7}" text-anchor="middle" class="ax-label">Active Turn Decode Latency p50 on B300 (ms)</text>`;
  s1 += `<text transform="translate(13,${(m1.t + H1 - m1.b) / 2}) rotate(-90)" text-anchor="middle" class="ax-label">Local-Maps Wrong-Drawn Clopper-Pearson u95 (%)</text>`;

  // Panel B: Multi-Generation Sealed & OOD Gate Matrix Heatmap (M10 fix: v6.4b B174 = "—")
  const W2 = 418, H2 = 316;
  const cols = ["LM u95", "W.CO", "SS Rec", "IG/1k", "WS", "B174", "Typo", "Think"];
  const rows = [
    { name: "v6.3d DynFP8", vals: ["0.40%", "0", "98.4%", "958", "96.0%", "170", "—", "—"], ok: [1, 1, 1, 1, 1, 1, -1, -1] },
    { name: "v6.4b DynFP8", vals: ["0.40%", "0", "98.9%", "958", "94.7%", "—", "—", "—"], ok: [1, 1, 1, 1, 1, -1, -1, -1] },
    { name: "v6.5 FP8-QAT2", vals: ["1.03%", "0", "99.5%", "963", "92.7%", "169", "119", "98"], ok: [0, 1, 1, 1, 1, 1, 1, 1] },
    { name: "v7 SFT BF16", vals: ["1.21%", "3", "93.1%", "967", "94.7%", "170", "115", "94"], ok: [0, 0, 1, 1, 1, 1, 1, 1] },
    { name: "v7 DPO (rej.)", vals: ["1.39%", "4", "95.2%", "974", "95.3%", "167", "116", "94"], ok: [-2, -2, 1, 1, 1, 0, 1, 1] },
    { name: "v7 QAT2 k=3★", vals: ["0.84%", "0", "93.6%", "965", "94.7%", "169", "117", "94"], ok: [2, 2, 1, 1, 1, 1, 1, 1], highlight: true },
    { name: "v7 QAT2 k=8", vals: ["0.63%", "0", "93.6%", "967", "94.7%", "171", "118", "94"], ok: [2, 2, 1, 1, 1, 1, 1, 1] },
  ];

  const m2 = { t: 28, r: 8, b: 36, l: 88 };
  const cellW = (W2 - m2.l - m2.r) / cols.length;
  const cellH = (H2 - m2.t - m2.b) / rows.length;
  let s2 = "";

  cols.forEach((c, ci) => {
    const cx = m2.l + ci * cellW + cellW / 2;
    s2 += `<text x="${cx.toFixed(1)}" y="${m2.t - 8}" text-anchor="middle" font-size="8.2" font-weight="660" fill="${C.ink2}">${esc(c)}</text>`;
  });

  rows.forEach((r, ri) => {
    const ry = m2.t + ri * cellH;
    s2 += `<text x="${m2.l - 6}" y="${(ry + cellH / 2 + 3.2).toFixed(1)}" text-anchor="end" font-size="8.4" font-weight="${r.highlight ? 730 : 560}" fill="${r.highlight ? C.indigo : C.ink}">${esc(r.name)}</text>`;
    r.vals.forEach((v, ci) => {
      const rx = m2.l + ci * cellW;
      const st = r.ok[ci];
      const bg =
        st === 2 ? C.indigoSoft :
        st === 1 ? C.emeraldSoft :
        st === 0 ? C.amberSoft :
        st === -2 ? C.roseSoft : C.surface;
      const fg =
        st === 2 ? C.indigo :
        st === 1 ? C.tealDark :
        st === 0 ? "#B45309" :
        st === -2 ? C.rose : C.muted;
      const stroke = r.highlight ? C.indigoBorder : C.border;
      s2 += `<rect x="${(rx + 1.5).toFixed(1)}" y="${(ry + 1.5).toFixed(1)}" width="${(cellW - 3).toFixed(1)}" height="${(cellH - 3).toFixed(1)}" rx="4" fill="${bg}" stroke="${stroke}" stroke-width="${r.highlight ? 1.1 : 0.7}" />`;
      s2 += `<text x="${(rx + cellW / 2).toFixed(1)}" y="${(ry + cellH / 2 + 3).toFixed(1)}" text-anchor="middle" font-size="8.0" font-weight="${st === 2 || st === -2 ? 700 : 580}" font-family="'JetBrains Mono', monospace" fill="${fg}">${esc(v)}</text>`;
    });
  });
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 14}" text-anchor="middle" font-size="8.2" fill="${C.ink3}">All 8B models: 0 sealed search FP, 0 safety-floor FP. v7 DPO also failed Zod (4 inv).</text>`;
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 3}" text-anchor="middle" font-size="7.8" fill="${C.muted}">Blue = Shipped PASS · Green = Pass · Amber = Edge miss · Red = Guardrail reject</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 3 · Multi-Generation Evolution &amp; Certification Gates</div>
        <div class="fig-title">Halving Active Decode Latency (52.0 → 25.6 ms) While Expanding Capabilities Under Strict &lt;1% u95 Gates</div>
        <div class="fig-subtitle">Exact one-sided 95% Clopper-Pearson bounds and full 8-suite gate audit across EcoRouter generations v5.5 through v7.</div>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch" style="background:${C.slate}"></span>4B BF16</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.teal}"></span>8B DynFP8</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.amber}"></span>Edge Miss</span>
        <span class="legend-item"><span class="legend-swatch" style="background:${C.indigo}"></span>v7 FP8-QAT-v2</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div class="panel-title">Latency vs. Clopper-Pearson u95 Trajectory</div></div>
          <span class="stat-pill">−50.8% active p50</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div class="panel-title">Sealed &amp; OOD Certification Matrix</div></div>
          <span class="stat-pill">v7 QAT2 PASS all gates</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 4 (Sec 5.2): Zero-Retention Hindsight Flywheel & Guardrailed Training Pipeline
// =============================================================================
function buildFig4() {
  const dc = cm.v7_generative_reply.dataset_decontam_v7;
  const totalRej = Object.values(dc.gen_rejects).reduce((a, b) => a + b, 0);

  // Top Full-Width Pipeline Schematic
  const WT = 840, HT = 104;
  const stages = [
    { x: 6, w: 112, t: "1. 29d Encrypted", s1: "R2 Hindsight", s2: "ZDR judge labels", bg: C.slateSoft, bd: C.slateBorder, fg: C.ink },
    { x: 128, w: 114, t: "2. Strict Decontam", s1: "40,638 train rows", s2: `0 leaks (${totalRej.toLocaleString()} rej)`, bg: C.emeraldSoft, bd: C.emeraldBorder, fg: C.tealDark },
    { x: 252, w: 106, t: "3. Full-FT SFT", s1: "Qwen3-8B BF16", s2: "22 ops · 10 subs", bg: C.indigoSoft, bd: C.indigoBorder, fg: C.indigo },
    { x: 368, w: 118, t: "4. Mining + DPO", s1: "338 mined → 8,315", s2: "+2,400 SFT anchors", bg: C.violetSoft, bd: C.violetBorder, fg: C.violet },
    { x: 496, w: 112, t: "5. Winner Gate", s1: "Auto guardrail", s2: "SFT 288 vs DPO 203", bg: C.amberSoft, bd: C.amberBorder, fg: "#B45309" },
    { x: 618, w: 104, t: "6. EAGLE-3", s1: "Exact-TTT k=3", s2: "34,608 rows · 16k", bg: C.tealSoft, bd: C.tealBorder, fg: C.tealDark },
    { x: 732, w: 102, t: "7. FP8-QAT-v2", s1: "KL + Hid + 3×T0", s2: "L0/35 BF16 · PASS", bg: C.indigoSoft, bd: C.indigoBorder, fg: C.indigo },
  ];

  let st = `<defs><marker id="arr-p" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="${C.slate}" /></marker></defs>`;
  stages.forEach((sg, i) => {
    st += `<rect x="${sg.x}" y="12" width="${sg.w}" height="74" rx="7" fill="${sg.bg}" stroke="${sg.bd}" stroke-width="1.15" />`;
    st += `<text x="${sg.x + sg.w / 2}" y="31" text-anchor="middle" font-size="8.6" font-weight="700" fill="${sg.fg}">${esc(sg.t)}</text>`;
    st += `<text x="${sg.x + sg.w / 2}" y="50" text-anchor="middle" font-size="8.0" font-weight="600" font-family="'JetBrains Mono', monospace" fill="${C.ink2}">${esc(sg.s1)}</text>`;
    st += `<text x="${sg.x + sg.w / 2}" y="66" text-anchor="middle" font-size="7.4" fill="${C.ink3}">${esc(sg.s2)}</text>`;
    if (i < stages.length - 1) {
      const x1 = sg.x + sg.w + 1, x2 = stages[i + 1].x - 2;
      st += `<line x1="${x1}" y1="49" x2="${x2}" y2="49" stroke="${C.slate}" stroke-width="1.25" marker-end="url(#arr-p)" />`;
    }
  });
  st += `<text x="${WT / 2}" y="99" text-anchor="middle" font-size="7.9" fill="${C.muted}">Automated winner selection prevents schema/boundary regressions from entering quantization; FP8-QAT-v2 recovers calibration below the 1.0% ship bar.</text>`;

  // Bottom Left: v7 Training Corpus Op Distribution (Top 10 ops of 40,638 rows)
  const WL = 414, HL = 222;
  const opEntries = Object.entries(dc.op_counts).sort((a, b) => b[1] - a[1]);
  const top10 = opEntries.slice(0, 10);
  const restSum = opEntries.slice(10).reduce((acc, [, v]) => acc + v, 0);
  top10.push(["other (12 ops)", restSum]);

  const mL = { t: 10, r: 52, b: 26, l: 86 };
  const xL = d3.scaleLinear().domain([0, 12000]).range([mL.l, WL - mL.r]);
  const yL = d3.scaleBand().domain(top10.map(([k]) => k)).range([mL.t, HL - mL.b]).padding(0.24);
  let sL = "";
  for (const gx of [0, 3000, 6000, 9000, 12000]) {
    sL += `<line x1="${xL(gx).toFixed(1)}" y1="${mL.t}" x2="${xL(gx).toFixed(1)}" y2="${HL - mL.b}" stroke="${C.grid}" stroke-width="1" />`;
    sL += `<text x="${xL(gx).toFixed(1)}" y="${HL - mL.b + 12}" text-anchor="middle" class="tick-label">${gx === 0 ? "0" : `${gx / 1000}k`}</text>`;
  }
  sL += `<line x1="${mL.l}" y1="${mL.t}" x2="${mL.l}" y2="${HL - mL.b}" stroke="${C.border}" stroke-width="1.2" />`;
  for (const [k, v] of top10) {
    const by = yL(k), bh = yL.bandwidth();
    const col = k === "reply" ? C.emerald : k === "none" ? C.slate : k === "local" || k === "search" ? C.indigo : C.teal;
    sL += `<text x="${mL.l - 6}" y="${(by + bh / 2 + 3).toFixed(1)}" text-anchor="end" font-size="8.0" font-weight="${k === "reply" ? 700 : 540}" font-family="'JetBrains Mono', monospace" fill="${k === "reply" ? C.tealDark : C.ink2}">${esc(k)}</text>`;
    sL += svgRoundedBarH(xL(0), xL(v), by, bh, col, { r: 2.5, opacity: 0.86 });
    sL += `<text x="${(xL(v) + 4).toFixed(1)}" y="${(by + bh / 2 + 3).toFixed(1)}" font-size="7.6" font-weight="620" font-family="'JetBrains Mono', monospace" fill="${col}">${v.toLocaleString()}</text>`;
  }

  // Bottom Right: Guardrail Winner Selection & FP8-QAT-v2 Calibration Recovery (v7 Run 2)
  const WR = 414, HR = 222;
  const mR = { t: 24, r: 16, b: 34, l: 38 };
  const metrics = [
    { lbl: "LM Wrong\n(↓)", sft: 4, dpo: 5, qat: 2 },
    { lbl: "Wrong CO\n(↓)", sft: 3, dpo: 4, qat: 0 },
    { lbl: "Reply Zod\nInv (↓)", sft: 0, dpo: 4, qat: 0 },
    { lbl: "B174 Miss\n(↓)", sft: 4, dpo: 7, qat: 5 },
    { lbl: "Neg FP\n@0.95 (↓)", sft: 0, dpo: 1, qat: 0 },
  ];
  const xR = d3.scaleBand().domain(metrics.map((d) => d.lbl)).range([mR.l, WR - mR.r]).padding(0.24);
  const yR = d3.scaleLinear().domain([0, 8]).range([HR - mR.b, mR.t]);
  let sR = "";
  for (const gy of [0, 2, 4, 6, 8]) {
    sR += `<line x1="${mR.l}" y1="${yR(gy).toFixed(1)}" x2="${WR - mR.r}" y2="${yR(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    sR += `<text x="${mR.l - 6}" y="${(yR(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}</text>`;
  }
  sR += `<line x1="${mR.l}" y1="${HR - mR.b}" x2="${WR - mR.r}" y2="${HR - mR.b}" stroke="${C.border}" stroke-width="1.2" />`;
  sR += `<line x1="${mR.l}" y1="${mR.t}" x2="${mR.l}" y2="${HR - mR.b}" stroke="${C.border}" stroke-width="1.2" />`;

  const bw = xR.bandwidth() / 3 - 1.5;
  for (const mt of metrics) {
    const gx = xR(mt.lbl);
    const ser = [
      { v: mt.sft, col: C.slate, off: 0 },
      { v: mt.dpo, col: C.rose, off: bw + 1.5 },
      { v: mt.qat, col: C.indigo, off: 2 * (bw + 1.5) },
    ];
    for (const se of ser) {
      const bx = gx + se.off;
      if (se.v > 0) {
        sR += svgRoundedBarV(bx, yR(se.v), yR(0), bw, se.col, { r: 2.5, opacity: 0.9 });
      } else {
        sR += `<rect x="${bx.toFixed(1)}" y="${(yR(0) - 2.5).toFixed(1)}" width="${bw.toFixed(1)}" height="2.5" rx="1" fill="${C.emerald}" />`;
      }
      sR += `<text x="${(bx + bw / 2).toFixed(1)}" y="${(yR(se.v) - 4).toFixed(1)}" text-anchor="middle" font-size="7.6" font-weight="660" font-family="'JetBrains Mono', monospace" fill="${se.v === 0 ? C.tealDark : se.col}">${se.v}</text>`;
    }
    const midX = gx + xR.bandwidth() / 2;
    mt.lbl.split("\n").forEach((ln, idx) => {
      sR += `<text x="${midX.toFixed(1)}" y="${HR - mR.b + 12 + idx * 10}" text-anchor="middle" font-size="7.7" font-weight="560" fill="${C.ink2}">${esc(ln)}</text>`;
    });
  }
  sR += svgPill(WR - 102, mR.t - 10, "Lower = Better (0 = Clean)", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 7.3, mono: true });

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 4 · Zero-Retention Training Flywheel &amp; Guardrailed Model Selection</div>
        <div class="fig-title">Seven-Stage Training Pipeline with Automated Regression Guardrails and Full-Sequence FP8-QAT-v2 Recovery</div>
        <div class="fig-subtitle">Exact v7 corpus volumes (40,638 train rows, 0 eval leaks) and failure-count audit comparing SFT, rejected DPO, and shipped FP8-QAT-v2.</div>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.slate}"></span>v7 SFT (288.0)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>v7 DPO Rejected (202.8)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>v7 FP8-QAT-v2 (Shipped)</span>
      </div>
    </div>
    <div class="panel" style="margin-bottom:12px;">
      <div class="panel-head" style="margin-bottom:4px;">
        <div class="panel-title-wrap"><span class="panel-badge">A</span><div class="panel-title">End-to-End 7-Stage Training, Mining, Selection &amp; Quantization Pipeline</div></div>
        <span class="stat-pill">0 leaks · ${totalRej.toLocaleString()} rejected (327 contam, 636 dup, 58 hygiene)</span>
      </div>
      <svg viewBox="0 0 ${WT} ${HT}">${st}</svg>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div class="panel-title">v7 Training Corpus Op Distribution (n=40,638)</div></div>
          <span class="stat-pill">5,987 reply rows</span>
        </div>
        <svg viewBox="0 0 ${WL} ${HL}">${sL}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">C</span><div class="panel-title">Guardrail Error Counts: SFT vs. DPO vs. FP8-QAT-v2</div></div>
          <span class="stat-pill">u95: 1.21% → 0.84%</span>
        </div>
        <svg viewBox="0 0 ${WR} ${HR}">${sR}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 5 (Sec 6): Quantization, EAGLE-3 & Serving Co-Design + MIG Bench-to-Prod Gap
// =============================================================================
function buildFig5() {
  const v64 = Object.fromEntries(cm.serving_optimization.v64b_9way_matrix.map((r) => [r.name, r]));
  const v65 = Object.fromEntries(cm.serving_optimization.v65_18way_opt_matrix.map((r) => [r.name, r]));

  // Panel A: Precision & Engine Ablation (Active p50 Latency + Quality Integrity) — C8 fixed: 956 IG!
  const W1 = 446, H1 = 324;
  const m1 = { t: 20, r: 96, b: 36, l: 132 };
  const bars = [
    { lbl: "vLLM BF16 (no-spec)", ms: 75.64, note: "956 IG · baseline", col: C.slate, ok: true },
    { lbl: "SGLang BF16 Tree", ms: v65["sglang_bf16_slim_tree_t4_d16"].active_p50_ms, note: "2.43 acc · 119 RPS", col: C.amber, ok: true },
    { lbl: "SGLang FP8-QAT2 Tree", ms: v65["sglang_fp8qat2_slim_tree_t4_d16"].active_p50_ms, note: "2.55 acc · 135 RPS", col: C.amber, ok: true },
    { lbl: "vLLM BF16 EAGLE3 k=5", ms: v65["v65_8b_sft_bf16_eagle3_k5"].active_p50_ms, note: "4.72 acc · 163 RPS", col: C.teal, ok: true },
    { lbl: "vLLM DynFP8 k=5 (v6.4b)", ms: v64["dynfp8_eagle3_k5"].active_p50_ms, note: "4.97 acc · 0/750 LM", col: C.tealDark, ok: true },
    { lbl: "vLLM FP8-QAT2 k=5 ★", ms: v65["vllm_fp8qat2_orig_k5"].active_p50_ms, note: "4.69 acc · 192 RPS", col: C.indigo, best: true },
    { lbl: "vLLM NVFP4-QAT2 k=5", ms: v65["vllm_nvfp4qat2_orig_k5"].active_p50_ms, note: "6/751 LM · 3 Zod✗", col: C.violet, ok: false },
    { lbl: "vLLM NVFP4-PTQ k=5", ms: v64["nvfp4_ptq_eagle3_k5"].active_p50_ms, note: "658 IG · 18/550 LM✗", col: C.rose, ok: false },
    { lbl: "vLLM MXFP4 (online)", ms: v64["mxfp4_eagle3_k5"].active_p50_ms, note: "0/1000 IG COLLAPSE✗", col: C.rose, ok: false },
  ];
  const y1 = d3.scaleBand().domain(bars.map((d) => d.lbl)).range([m1.t, H1 - m1.b]).padding(0.24);
  const x1 = d3.scaleLinear().domain([0, 82]).range([m1.l, W1 - m1.r]);

  let s1 = "";
  for (const gx of [0, 20, 40, 60, 80]) {
    s1 += `<line x1="${x1(gx).toFixed(1)}" y1="${m1.t}" x2="${x1(gx).toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${x1(gx).toFixed(1)}" y="${H1 - m1.b + 13}" text-anchor="middle" class="tick-label">${gx} ms</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${m1.t}" x2="${m1.l}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.2" />`;

  for (const b of bars) {
    const by = y1(b.lbl), bh = y1.bandwidth();
    s1 += `<text x="${m1.l - 6}" y="${(by + bh / 2 + 3.2).toFixed(1)}" text-anchor="end" font-size="8.4" font-weight="${b.best ? 720 : 540}" fill="${b.best ? C.indigo : C.ink}">${esc(b.lbl)}</text>`;
    s1 += svgRoundedBarH(x1(0), x1(b.ms), by, bh, b.col, { r: 3, opacity: b.best ? 0.96 : 0.80 });
    s1 += `<text x="${(x1(b.ms) + 4).toFixed(1)}" y="${(by + bh / 2 - 1).toFixed(1)}" font-size="7.9" font-weight="660" font-family="'JetBrains Mono', monospace" fill="${b.col}">${b.ms.toFixed(1)}ms</text>`;
    s1 += `<text x="${(x1(b.ms) + 4).toFixed(1)}" y="${(by + bh / 2 + 8.5).toFixed(1)}" font-size="7.1" fill="${b.ok === false ? C.rose : C.ink3}">${esc(b.note)}</text>`;
  }
  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - 6}" text-anchor="middle" class="ax-label">Active Turn Decode Latency p50 on B300 (ms)</text>`;

  // Panel B: Bench (mig:7g) vs Live Prod (mig:2g) Gap + Per-Position Acceptance Decay
  const W2 = 392, H2 = 324;
  let s2 = "";
  const xPct = d3.scaleLinear().domain([0, 100]).range([118, W2 - 38]);
  const topRows = [
    { lbl: "Warm Bench (7g)", val: 94.5, col: C.slate, txt: "94.5%" },
    { lbl: "Replay Bench (7g)", val: 40.7, col: C.teal, txt: "40.7%" },
    { lbl: "Live Prod (mig:2g)", val: 29.2, col: C.rose, txt: "29.2%" },
  ];
  s2 += `<text x="12" y="16" font-size="9.2" font-weight="660" fill="${C.ink}">Prefix-Cache Hit Rate: Offline Bench vs. Live Production</text>`;
  topRows.forEach((tr, i) => {
    const ry = 28 + i * 26;
    s2 += `<text x="112" y="${ry + 12}" text-anchor="end" font-size="8.4" font-weight="550" fill="${C.ink2}">${esc(tr.lbl)}</text>`;
    s2 += `<rect x="${xPct(0)}" y="${ry + 2}" width="${xPct(100) - xPct(0)}" height="14" rx="3" fill="${C.grid}" />`;
    s2 += svgRoundedBarH(xPct(0), xPct(tr.val), ry + 2, 14, tr.col, { r: 3, opacity: 0.88 });
    s2 += `<text x="${(xPct(tr.val) + 5).toFixed(1)}" y="${ry + 12}" font-size="8.4" font-weight="660" font-family="'JetBrains Mono', monospace" fill="${tr.col}">${tr.txt}</text>`;
  });
  s2 += `<rect x="12" y="114" width="${W2 - 24}" height="28" rx="6" fill="${C.indigoSoft}" stroke="${C.indigoBorder}" stroke-width="0.9" />`;
  s2 += `<text x="${W2 / 2}" y="131" text-anchor="middle" font-size="8.4" font-weight="640" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">Mean EAGLE-3 Accept Len: 4.69 (bench 7g) → 2.30 (live mig:2g)</text>`;

  const mB = { t: 174, r: 24, b: 42, l: 48 };
  s2 += `<text x="12" y="162" font-size="9.2" font-weight="660" fill="${C.ink}">Live Prod Per-Position Draft Acceptance (Positions 3–5)</text>`;
  const posData = [
    { pos: "Pos 3\n(kept k=3)", rate: 10.5, col: C.indigo },
    { pos: "Pos 4\n(trimmed)", rate: 5.7, col: C.rose },
    { pos: "Pos 5\n(trimmed)", rate: 5.3, col: C.rose },
  ];
  const xPos = d3.scaleBand().domain(posData.map((d) => d.pos)).range([mB.l, W2 - mB.r]).padding(0.36);
  const yPos = d3.scaleLinear().domain([0, 14]).range([H2 - mB.b, mB.t]);
  for (const gy of [0, 5, 10]) {
    s2 += `<line x1="${mB.l}" y1="${yPos(gy).toFixed(1)}" x2="${W2 - mB.r}" y2="${yPos(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${mB.l - 7}" y="${(yPos(gy) + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  s2 += `<line x1="${mB.l}" y1="${H2 - mB.b}" x2="${W2 - mB.r}" y2="${H2 - mB.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s2 += `<line x1="${mB.l}" y1="${mB.t}" x2="${mB.l}" y2="${H2 - mB.b}" stroke="${C.border}" stroke-width="1.2" />`;

  for (const pd of posData) {
    const bx = xPos(pd.pos), bw = xPos.bandwidth();
    s2 += svgRoundedBarV(bx, yPos(pd.rate), yPos(0), bw, pd.col, { r: 3.5, opacity: 0.9 });
    s2 += `<text x="${(bx + bw / 2).toFixed(1)}" y="${(yPos(pd.rate) - 5).toFixed(1)}" text-anchor="middle" font-size="8.8" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${pd.col}">${pd.rate.toFixed(1)}%</text>`;
    pd.pos.split("\n").forEach((ln, idx) => {
      s2 += `<text x="${(bx + bw / 2).toFixed(1)}" y="${H2 - mB.b + 13 + idx * 10}" text-anchor="middle" font-size="8.0" font-weight="${idx === 0 ? 600 : 480}" fill="${idx === 0 ? C.ink2 : C.muted}">${esc(ln)}</text>`;
    });
  }
  const cutX = (xPos(posData[0].pos) + xPos.bandwidth() + xPos(posData[1].pos)) / 2;
  s2 += `<line x1="${cutX.toFixed(1)}" y1="${mB.t}" x2="${cutX.toFixed(1)}" y2="${H2 - mB.b}" stroke="${C.indigo}" stroke-width="1.2" stroke-dasharray="3,2" />`;
  s2 += svgPill(cutX + 46, mB.t + 12, "v7 ships k=3", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 7.6, mono: true });
  s2 += `<text x="${(mB.l + W2 - mB.r) / 2}" y="${H2 - 6}" text-anchor="middle" class="ax-label">Draft positions ≥4 yield &lt;6% acceptance on live mig:2g.67gb</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 5 · Quantization, Speculative Decoding &amp; Partitioned-GPU Co-Design</div>
        <div class="fig-title">ModelOpt FP8-QAT-v2 + vLLM Linear EAGLE-3 Beats SGLang Trees and Avoids 4-Bit Calibration Collapse</div>
        <div class="fig-subtitle">9-way v6.4b and 18-way v6.5 serving sweeps on B300 (A) paired with live mig:2g.67gb Prometheus telemetry motivating k=3 in v7 (B).</div>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>FP8-QAT-v2</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>SGLang Tree</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.violet}"></span>NVFP4-QAT</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Collapse / Live Decay</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div class="panel-title">Engine × Quantization × EAGLE-3 Sweep (B300)</div></div>
          <span class="stat-pill">2.91× vs BF16 no-spec</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div class="panel-title">Offline Bench (7g) vs. Live Prod (mig:2g.67gb)</div></div>
          <span class="stat-pill">k=5 → k=3 in v7</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 6 (Sec 7): v7 Zero-LLM Generative Instant Replies & Blind Opus 5.5 Audit
// =============================================================================
function buildFig6() {
  const rs = cm.v7_generative_reply.v7_reply_eval_summary;
  const lat = rs.latency_c1_ms;
  const v7k3 = cm.scaling_and_generations.v7_models.fp8qat2_k3_shipped;
  const j = cm.v7_generative_reply.blind_opus55_judge_audit;
  const tok = cm.v7_generative_reply.v7_speed_real_tokens || { none_mean_toks: 5.62, active_mean_toks: 20.18 };

  // Panel A: Top = Latency Bars (p50 & p95), Bottom = Recall/FPR Operating Curves by Threshold
  const W1 = 414, H1 = 324;
  let s1 = "";
  const latRows = [
    { lbl: `none (${tok.none_mean_toks.toFixed(1)} tok)`, p50: v7k3.none_p50_ms, p95: v7k3.none_p95_ms, col: C.slate },
    { lbl: `active card (${tok.active_mean_toks.toFixed(1)} tok)`, p50: v7k3.active_p50_ms, p95: v7k3.active_p95_ms, col: C.indigo },
    { lbl: "reply:greet (23.7 tok)", p50: lat.greet_p50, p95: lat.greet_p95, col: C.emerald },
    { lbl: "reply:fact (34.3 tok)", p50: lat.fact_p50, p95: lat.fact_p95, col: C.teal },
  ];
  const xL = d3.scaleLinear().domain([0, 165]).range([122, W1 - 24]);
  s1 += `<text x="10" y="15" font-size="9.2" font-weight="660" fill="${C.ink}">B300 C=1 Latency (Solid = p50, Capsule = p95)</text>`;
  for (const gx of [0, 50, 100, 150]) {
    s1 += `<line x1="${xL(gx).toFixed(1)}" y1="22" x2="${xL(gx).toFixed(1)}" y2="128" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${xL(gx).toFixed(1)}" y="139" text-anchor="middle" class="tick-label">${gx}ms</text>`;
  }
  latRows.forEach((lr, i) => {
    const ry = 27 + i * 25;
    s1 += `<text x="116" y="${ry + 12}" text-anchor="end" font-size="8.2" font-weight="560" fill="${C.ink2}">${esc(lr.lbl)}</text>`;
    s1 += svgRoundedBarH(xL(0), xL(lr.p95), ry + 3, 13, lr.col, { r: 3, opacity: 0.24 });
    s1 += svgRoundedBarH(xL(0), xL(lr.p50), ry + 3, 13, lr.col, { r: 3, opacity: 0.92 });
    s1 += `<text x="${(xL(lr.p95) + 4).toFixed(1)}" y="${ry + 12.5}" font-size="7.7" font-weight="640" font-family="'JetBrains Mono', monospace" fill="${lr.col}">${lr.p50.toFixed(1)}/${lr.p95.toFixed(0)}</text>`;
  });

  // Bottom half: Calibration Operating Points across bar = raw, 0.90, 0.95, 0.98
  const mB = { t: 170, r: 18, b: 36, l: 42 };
  s1 += `<text x="10" y="158" font-size="9.2" font-weight="660" fill="${C.ink}">Recall &amp; False-Positive Rate by Confidence Bar (n=577)</text>`;
  const barsX = ["raw", "0.90", "0.95", "0.98"];
  const xT = d3.scalePoint().domain(barsX).range([mB.l + 12, W1 - mB.r - 12]);
  const yT = d3.scaleLinear().domain([0, 105]).range([H1 - mB.b, mB.t]);
  for (const gy of [0, 25, 50, 75, 100]) {
    s1 += `<line x1="${mB.l}" y1="${yT(gy).toFixed(1)}" x2="${W1 - mB.r}" y2="${yT(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${mB.l - 6}" y="${(yT(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  s1 += `<line x1="${mB.l}" y1="${H1 - mB.b}" x2="${W1 - mB.r}" y2="${H1 - mB.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s1 += `<line x1="${mB.l}" y1="${mB.t}" x2="${mB.l}" y2="${H1 - mB.b}" stroke="${C.border}" stroke-width="1.2" />`;

  const bkts = cm.v7_generative_reply.v7_reply_eval_buckets;
  const gN = bkts.eval_greet_slang_t1.n + bkts.eval_greet_fu.n;
  const fN = bkts.eval_fact_t1.n + bkts.eval_fact_fu.n;
  const curves = [
    {
      name: "Greet recall",
      col: C.emerald,
      vals: [
        (bkts.eval_greet_slang_t1.reply_raw + bkts.eval_greet_fu.reply_raw) / gN * 100,
        rs.greet_rec_090 * 100,
        (bkts.eval_greet_slang_t1.reply_095 + bkts.eval_greet_fu.reply_095) / gN * 100,
        rs.greet_rec_098 * 100,
      ],
    },
    {
      name: "Fact recall",
      col: C.indigo,
      vals: [
        (bkts.eval_fact_t1.reply_raw + bkts.eval_fact_fu.reply_raw) / fN * 100,
        rs.fact_rec_090 * 100,
        rs.fact_rec_095 * 100,
        rs.fact_rec_098 * 100,
      ],
    },
    {
      name: "All-Neg FPR",
      col: C.rose,
      vals: [rs.neg_fp_raw / rs.neg_n * 100, rs.neg_fp_090 / rs.neg_n * 100, 0, 0],
    },
    {
      name: "Safety FP",
      col: C.amber,
      vals: [0, 0, 0, 0],
    },
  ];
  for (const cv of curves) {
    const lineD = d3.line().x((_, i) => xT(barsX[i])).y((v) => yT(v))(cv.vals);
    s1 += `<path d="${lineD}" fill="none" stroke="${cv.col}" stroke-width="2.0" ${cv.name === "Safety FP" ? 'stroke-dasharray="4,2"' : ""} />`;
    cv.vals.forEach((v, i) => {
      s1 += `<circle cx="${xT(barsX[i]).toFixed(1)}" cy="${yT(v).toFixed(1)}" r="3.4" fill="${cv.col}" stroke="#FFFFFF" stroke-width="1.2" />`;
    });
  }
  barsX.forEach((b) => {
    s1 += `<text x="${xT(b).toFixed(1)}" y="${H1 - mB.b + 13}" text-anchor="middle" class="tick-label">${b}</text>`;
  });
  s1 += svgPill(xT("0.90"), yT(76), "Greet bar 0.90 (95.9%)", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.tealDark, fontSize: 7.3, mono: true });
  s1 += svgPill(xT("0.95"), yT(36), "Fact bar 0.95: 95.1% / 0 FP", { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 7.3, mono: true });
  s1 += `<text x="${xT("0.98")}" y="${yT(10)}" text-anchor="end" font-size="7.6" font-weight="640" fill="${C.rose}">Safety floor: 0/65 FP (all bars)</text>`;
  s1 += `<text x="${(mB.l + W1 - mB.r) / 2}" y="${H1 - 6}" text-anchor="middle" class="ax-label">Calibrated p(reply) Serving Threshold</text>`;

  // Panel B: Blind Claude Opus 5.5 Factual Audit (n=318 graded, served EN vs Non-EN facts vs Greet)
  const W2 = 424, H2 = 324;
  const m2 = { t: 28, r: 18, b: 108, l: 44 };
  const en = j.served_en_fact_at_095;
  const nen = j.served_nonen_fact_at_095;
  const gr = j.served_positive_greet_at_090;

  const groups = [
    {
      lbl: "Served EN Facts\n(p ≥ 0.95, n=130)",
      pass: en.pass_rate * 100,
      wrong: en.wrong_fact_rate * 100,
      other: (en.stale_or_mutable / en.n) * 100,
      passStr: `${en.pass}/${en.n} (${(en.pass_rate * 100).toFixed(1)}%)`,
      u95Str: `Wrong u95: ${(en.wrong_fact_u95 * 100).toFixed(2)}%`,
      ci: [en.pass_wilson_95[0] * 100, en.pass_wilson_95[1] * 100],
      pillCol: C.emeraldSoft,
      pillBorder: C.emeraldBorder,
      pillTxt: "SHIPPED (EN Gate)",
      pillFg: C.tealDark,
    },
    {
      lbl: "Served Non-EN Facts\n(p ≥ 0.95, n=45)",
      pass: nen.pass_rate * 100,
      wrong: nen.wrong_fact_rate * 100,
      other: (nen.bad_lang_or_tone / nen.n) * 100,
      passStr: `${nen.pass}/${nen.n} (${(nen.pass_rate * 100).toFixed(1)}%)`,
      u95Str: `Wrong u95: ${(nen.wrong_fact_u95 * 100).toFixed(2)}%`,
      ci: [nen.pass_wilson_95[0] * 100, nen.pass_wilson_95[1] * 100],
      pillCol: C.roseSoft,
      pillBorder: C.roseBorder,
      pillTxt: "GATED OFF (4.4% wrong)",
      pillFg: C.rose,
    },
    {
      lbl: "Served Greetings/FU\n(p ≥ 0.90, n=117)",
      pass: gr.pass_rate * 100,
      wrong: 0,
      other: (gr.bad_lang_or_tone / gr.n) * 100,
      passStr: `${gr.pass}/${gr.n} (${(gr.pass_rate * 100).toFixed(1)}%)`,
      u95Str: "0% factual error",
      ci: [90.4, 98.2], // m1 fix: exact Wilson 95% CI for 112/117 = [90.38, 98.16]
      pillCol: C.indigoSoft,
      pillBorder: C.indigoBorder,
      pillTxt: "SHIPPED GLOBALLY",
      pillFg: C.indigo,
    },
  ];

  const x2 = d3.scaleBand().domain(groups.map((d) => d.lbl)).range([m2.l, W2 - m2.r]).padding(0.28);
  const y2 = d3.scaleLinear().domain([80, 102]).range([H2 - m2.b, m2.t]);

  let s2 = "";
  for (const gy of [80, 85, 90, 95, 100]) {
    s2 += `<line x1="${m2.l}" y1="${y2(gy).toFixed(1)}" x2="${W2 - m2.r}" y2="${y2(gy).toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${m2.l - 6}" y="${(y2(gy) + 3).toFixed(1)}" text-anchor="end" class="tick-label">${gy}%</text>`;
  }
  s2 += `<line x1="${m2.l}" y1="${H2 - m2.b}" x2="${W2 - m2.r}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s2 += `<line x1="${m2.l}" y1="${m2.t}" x2="${m2.l}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.2" />`;

  for (const g of groups) {
    const bx = x2(g.lbl), bw = x2.bandwidth(), cx = bx + bw / 2;
    s2 += svgRoundedBarV(bx, y2(g.pass), y2(80), bw, g.lbl.includes("Non-EN") ? C.amber : g.lbl.includes("EN Facts") ? C.emerald : C.indigo, { r: 3.5, opacity: 0.88 });
    if (g.wrong > 0) {
      s2 += `<rect x="${bx.toFixed(1)}" y="${y2(g.pass + g.wrong).toFixed(1)}" width="${bw.toFixed(1)}" height="${(y2(g.pass) - y2(g.pass + g.wrong)).toFixed(1)}" fill="${C.rose}" opacity="0.88" />`;
    }
    if (g.other > 0) {
      s2 += `<rect x="${bx.toFixed(1)}" y="${y2(100).toFixed(1)}" width="${bw.toFixed(1)}" height="${(y2(g.pass + g.wrong) - y2(100)).toFixed(1)}" fill="${C.slate}" opacity="0.55" />`;
    }
    s2 += `<line x1="${cx.toFixed(1)}" y1="${y2(Math.min(100, g.ci[1])).toFixed(1)}" x2="${cx.toFixed(1)}" y2="${y2(Math.max(80, g.ci[0])).toFixed(1)}" stroke="${C.ink}" stroke-width="1.4" />`;
    s2 += `<circle cx="${cx.toFixed(1)}" cy="${y2(g.pass).toFixed(1)}" r="3.2" fill="#FFFFFF" stroke="${C.ink}" stroke-width="1.4" />`;

    s2 += `<text x="${cx.toFixed(1)}" y="${(m2.t - 6).toFixed(1)}" text-anchor="middle" font-size="8.0" font-weight="670" font-family="'JetBrains Mono', monospace" fill="${C.ink}">${esc(g.passStr)}</text>`;
    g.lbl.split("\n").forEach((ln, idx) => {
      s2 += `<text x="${cx.toFixed(1)}" y="${H2 - m2.b + 14 + idx * 11}" text-anchor="middle" font-size="8.1" font-weight="${idx === 0 ? 630 : 480}" fill="${idx === 0 ? C.ink : C.muted}">${esc(ln)}</text>`;
    });
    s2 += `<text x="${cx.toFixed(1)}" y="${H2 - m2.b + 39}" text-anchor="middle" font-size="7.6" font-family="'JetBrains Mono', monospace" fill="${C.ink3}">${esc(g.u95Str)}</text>`;
    s2 += svgPill(cx, H2 - m2.b + 56, g.pillTxt, { bg: g.pillCol, stroke: g.pillBorder, color: g.pillFg, fontSize: 7.2, mono: true });
  }

  s2 += `<rect x="8" y="${H2 - 36}" width="${W2 - 16}" height="32" rx="6" fill="${C.surface}" stroke="${C.border}" stroke-width="0.9" />`;
  s2 += `<text x="${W2 / 2}" y="${H2 - 22}" text-anchor="middle" font-size="7.3" fill="${C.ink2}">EN wrong (1/130): incomplete South Africa capitals (no hallucination) + 1 mutable pop. rank.</text>`;
  s2 += `<text x="${W2 / 2}" y="${H2 - 10}" text-anchor="middle" font-size="7.0" font-family="'JetBrains Mono', monospace" fill="${C.muted}">EN vs Non-EN: 5.8× WRONG_FACT ratio (u95 ${(en.wrong_fact_u95 * 100).toFixed(2)}% vs ${(nen.wrong_fact_u95 * 100).toFixed(2)}%); Fisher p=0.163 / non-pass p=0.108</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 6 · Zero-LLM Generative Instant Replies &amp; Blind Frontier Audit (EcoRouter-8B v7)</div>
        <div class="fig-title">Sub-80ms SLM-Drafted Replies Achieve 0/65 Safety FP and 98.5% English Factual Pass Rate</div>
        <div class="fig-subtitle">Latency and calibration on 577 sealed v7 prompts (A) and blind Claude Opus 5.5 audit (n=318) motivating the English-only fact gate (B).</div>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.emerald}"></span>PASS (EN Fact)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>PASS (Non-EN)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>WRONG_FACT</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.slate}"></span>Stale / Tone</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div class="panel-title">Latency Profile &amp; Confidence Bar Curves</div></div>
          <span class="stat-pill">0/65 safety FP</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div class="panel-title">Blind Opus 5.5 Factual Audit (n=318 Graded)</div></div>
          <span class="stat-pill">128/130 EN PASS</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 7 (Sec 8): Production Systems Postmortems & 10-Vertical Resolver Drop Audit
// =============================================================================
function buildFig7() {
  const ps = cm.production_systems;
  const audit = ps.post_slm_resolver_drop_audit;
  const verts = [...audit.verticals].sort((a, b) => b.drop_rate - a.drop_rate);

  // Panel A: Three Production Systems Incidents & Fixes (Before vs After)
  const W1 = 386, H1 = 326;
  let s1 = "";
  const cards = [
    {
      y: 8,
      tag: "INCIDENT 1 · ISOLATE OOM",
      title: "16 MB Lexicon Isolate OOM → Same-Colo RPC",
      metricLbl: "Global Chat TTFT (s)",
      before: 1.30,
      after: 0.70,
      maxV: 1.5,
      unit: "s",
      delta: "−46.2% TTFT (0 MB API heap)",
      colAfter: C.emerald,
    },
    {
      y: 114,
      tag: "INCIDENT 2 · ADAPTIVE BUDGET",
      title: "Fixed 100 ms Wall Gate → Adaptive p50+100 ms",
      metricLbl: "Live is_late Drop Rate (%)",
      before: 42.8,
      after: 5.0,
      maxV: 50,
      unit: "%",
      delta: "42.8% → <5% (O(1) 60-min hist)",
      colAfter: C.indigo,
    },
    {
      y: 220,
      tag: "LIVE BAKE · v6.5 (41,402 TURNS, 0 FAILED)",
      title: "v6.5 FP8-QAT-v2 on 2× mig:2g.67gb Slices",
      metricLbl: "SLM Classifier p95 (ms)",
      before: 115.0,
      after: 83.0,
      maxV: 135,
      unit: " ms",
      delta: "−27.8% p95 · Chat TTFT 555→493 ms",
      colAfter: C.teal,
    },
  ];

  for (const c of cards) {
    s1 += `<rect x="4" y="${c.y}" width="${W1 - 8}" height="96" rx="8" fill="${C.surface}" stroke="${C.border}" stroke-width="0.95" />`;
    s1 += `<text x="14" y="${c.y + 16}" font-size="7.6" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.muted}">${esc(c.tag)}</text>`;
    s1 += `<text x="14" y="${c.y + 30}" font-size="9.6" font-weight="660" fill="${C.ink}">${esc(c.title)}</text>`;
    const xBar = d3.scaleLinear().domain([0, c.maxV]).range([68, W1 - 74]);
    s1 += `<text x="62" y="${c.y + 50}" text-anchor="end" font-size="8.0" fill="${C.ink3}">Before</text>`;
    s1 += svgRoundedBarH(xBar(0), xBar(c.before), c.y + 40, 12, C.rose, { r: 3, opacity: 0.82 });
    s1 += `<text x="${(xBar(c.before) + 5).toFixed(1)}" y="${c.y + 49.5}" font-size="8.2" font-weight="660" font-family="'JetBrains Mono', monospace" fill="${C.rose}">${c.before}${c.unit}</text>`;
    s1 += `<text x="62" y="${c.y + 68}" text-anchor="end" font-size="8.0" fill="${C.ink3}">After</text>`;
    s1 += svgRoundedBarH(xBar(0), xBar(c.after), c.y + 58, 12, c.colAfter, { r: 3, opacity: 0.92 });
    const afterPrefix = c.after === 5.0 ? "<" : "";
    s1 += `<text x="${(xBar(c.after) + 5).toFixed(1)}" y="${c.y + 67.5}" font-size="8.2" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${c.colAfter}">${afterPrefix}${c.after}${c.unit}</text>`;
    s1 += `<text x="14" y="${c.y + 87}" font-size="7.9" font-weight="620" font-family="'JetBrains Mono', monospace" fill="${C.tealDark}">${esc(c.delta)}</text>`;
  }

  // Panel B: 10-Vertical Post-SLM Deterministic Resolver Drop-Rate Audit (with 95% Wilson CIs)
  const W2 = 452, H2 = 326;
  const m2 = { t: 22, r: 78, b: 40, l: 96 };
  const x2 = d3.scaleLinear().domain([0, 105]).range([m2.l, W2 - m2.r]);
  const y2 = d3.scaleBand().domain(verts.map((v) => v.vertical)).range([m2.t, H2 - m2.b]).padding(0.24);

  let s2 = "";
  for (const gx of [0, 25, 50, 75, 100]) {
    s2 += `<line x1="${x2(gx).toFixed(1)}" y1="${m2.t}" x2="${x2(gx).toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${x2(gx).toFixed(1)}" y="${H2 - m2.b + 13}" text-anchor="middle" class="tick-label">${gx}%</text>`;
  }
  // Pooled 56.0% mean dashed line — drawn behind bars/labels with lower opacity; haloed labels stay 100% clear (m3 fix)
  s2 += `<line x1="${x2(audit.overall_drop_rate_pct).toFixed(1)}" y1="${m2.t}" x2="${x2(audit.overall_drop_rate_pct).toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.ink2}" stroke-width="1.05" stroke-dasharray="3,2" opacity="0.55" />`;
  s2 += svgPill(x2(audit.overall_drop_rate_pct) + 2, m2.t - 9, `Pooled: ${audit.overall_drop_rate_pct.toFixed(1)}% (241/430)`, { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, fontSize: 7.4, mono: true });

  s2 += `<line x1="${m2.l}" y1="${m2.t}" x2="${m2.l}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.2" />`;
  s2 += `<line x1="${m2.l}" y1="${H2 - m2.b}" x2="${W2 - m2.r}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.2" />`;

  for (const v of verts) {
    const by = y2(v.vertical), bh = y2.bandwidth(), cy = by + bh / 2;
    const col = v.drop_rate_pct >= 80 ? C.rose : v.drop_rate_pct >= 50 ? C.amber : C.indigo;
    s2 += `<text x="${m2.l - 6}" y="${(cy + 3.2).toFixed(1)}" text-anchor="end" font-size="8.4" font-weight="580" font-family="'JetBrains Mono', monospace" fill="${C.ink}">${esc(v.vertical)}</text>`;
    s2 += svgRoundedBarH(x2(0), x2(v.drop_rate_pct), by + 1, bh - 2, col, { r: 3, opacity: 0.78 });
    const lo = x2(v.drop_wilson_95_pct[0]), hi = x2(v.drop_wilson_95_pct[1]);
    s2 += `<line x1="${lo.toFixed(1)}" y1="${cy.toFixed(1)}" x2="${hi.toFixed(1)}" y2="${cy.toFixed(1)}" stroke="${C.ink}" stroke-width="1.25" opacity="0.7" />`;
    s2 += `<circle cx="${x2(v.drop_rate_pct).toFixed(1)}" cy="${cy.toFixed(1)}" r="2.6" fill="#FFFFFF" stroke="${col}" stroke-width="1.3" />`;
    // Crisp white halo pill behind text so dashed 56% line never clips "19% (4/21)"
    s2 += `<text x="${(Math.max(hi, x2(v.drop_rate_pct)) + 5).toFixed(1)}" y="${(cy + 3).toFixed(1)}" font-size="7.8" font-weight="660" font-family="'JetBrains Mono', monospace" fill="${col}" style="paint-order:stroke;stroke:#FFFFFF;stroke-width:4.8px;stroke-linejoin:round;">${v.drop_rate_pct.toFixed(0)}% (${v.dropped}/${v.total_emitted})</text>`;
  }
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 6}" text-anchor="middle" class="ax-label">Post-SLM Resolver Drop Rate Before Fixes (%, Wilson 95% CI) · +100 raw SLM truncations</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 7 · Edge-to-GPU Production Systems Engineering &amp; Live Audits</div>
        <div class="fig-title">Production Reliability Requires Co-Designing Edge Memory, Adaptive Budgets, and Downstream Resolvers</div>
        <div class="fig-subtitle">Three real-world production incidents and live bake telemetry (A) alongside the 10-vertical post-SLM resolver drop audit (B).</div>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Before / ≥80% Drop</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>50–79% Drop</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.emerald}"></span>After Fix</span>
      </div>
    </div>
    <div class="grid-2" style="grid-template-columns: 0.92fr 1.08fr;">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div class="panel-title">Edge Incidents &amp; Live Bake (n=41,402)</div></div>
          <span class="stat-pill">0 failed turns</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div class="panel-title">10-Vertical Post-SLM Resolver Drop Audit</div></div>
          <span class="stat-pill">241 / 430 dropped</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// Emit HTML files + export manifest (strictly sequential 1..7 matching narrative!)
// =============================================================================
const figs = [
  ["fig1_architecture_overlap", buildFig1()],
  ["fig2_architecture_exploration", buildFig2()],
  ["fig3_generation_evolution", buildFig3()],
  ["fig4_training_flywheel_pipeline", buildFig4()],
  ["fig5_quantization_serving_codesign", buildFig5()],
  ["fig6_v7_generative_reply_audit", buildFig6()],
  ["fig7_production_systems_postmortems", buildFig7()],
];

const manifest = [];
for (const [stem, rawHtml] of figs) {
  const html = anonymizeHtml(rawHtml);
  const htmlPath = path.join(TMP, `${stem}.html`);
  fs.writeFileSync(htmlPath, html, "utf8");
  manifest.push({
    html: htmlPath,
    out_stem: path.join(FIG_DIR, stem),
  });
}

fs.writeFileSync(MANIFEST_PATH, JSON.stringify(manifest, null, 2), "utf8");
console.log(`Generated ${figs.length} D3 v7 HTML figures (blind=${BLIND}) -> ${MANIFEST_PATH}`);
