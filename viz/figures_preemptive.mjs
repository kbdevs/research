#!/usr/bin/env bun
/**
 * Modern D3 v7 / Inter / JetBrains Mono lossless vector 5-figure suite for Paper #6:
 * "Preemptive Prompting: On-Device Keystroke and Cursor Prediction for Pre-Send
 *  Speculative Execution in Production LLM Serving"
 * Sole author: Karsten Palmer (EcoGPT Research).
 *
 * Reads strictly from `papers/preemptive-prompter/data/canonical_metrics.json`.
 * Supports CLI flags:
 *   --blind            Redact identifying brand/org strings for double-blind review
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
const PAPER = path.join(REPO, "papers/preemptive-prompter");

const argv = process.argv.slice(2);
let BLIND = false;
let FIG_DIR = path.join(PAPER, "figures");
let TMP = path.join(SCRIPT_DIR, ".tmp/preemptive");
let MANIFEST_PATH = null;

for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === "--blind") BLIND = true;
  else if (a === "--outdir" && argv[i + 1]) FIG_DIR = path.resolve(argv[++i]);
  else if (a === "--tmpdir" && argv[i + 1]) TMP = path.resolve(argv[++i]);
  else if (a === "--manifest" && argv[i + 1]) MANIFEST_PATH = path.resolve(argv[++i]);
}
if (!MANIFEST_PATH) MANIFEST_PATH = path.join(TMP, "manifest.json");

fs.mkdirSync(FIG_DIR, { recursive: true });
fs.mkdirSync(TMP, { recursive: true });
fs.mkdirSync(path.dirname(MANIFEST_PATH), { recursive: true });

const cm = JSON.parse(
  fs.readFileSync(path.join(PAPER, "data/canonical_metrics.json"), "utf8")
);

function anonymizeHtml(html) {
  if (!BLIND) return html;
  const pairs = [
    ["EcoGPT Research", "Anonymous Research Group"],
    ["EcoGPT", "Platform"],
    ["EcoRouter", "Pre-Turn SLM"],
  ];
  let out = html;
  for (const [src, dst] of pairs) out = out.split(src).join(dst);
  return out;
}

// =============================================================================
// FIG 1: System Architecture, 4-Stage Speculative Lattice & Pre-Send Timeline
// =============================================================================
function buildFig1() {
  // Panel A: On-Device + Edge-to-GPU Architecture
  const W1 = 414, H1 = 318;
  const markerCols = [C.slate, C.indigo, C.teal, C.amber, C.emerald, C.rose, C.violet];
  let s1 = `<defs>${markerCols.map((col) => `
    <marker id="arr-${col.replace("#", "")}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="${col}" />
    </marker>`).join("")}</defs>`;

  const box = (x, y, w, h, title, sub, fill, stroke, tCol = C.ink) => `
    <g>
      <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="7" fill="${fill}" stroke="${stroke}" stroke-width="1.15" />
      <text x="${x + w / 2}" y="${y + (sub ? 15.5 : h / 2 + 3.5)}" text-anchor="middle" font-size="9.5" font-weight="670" fill="${tCol}">${esc(title)}</text>
      ${sub ? `<text x="${x + w / 2}" y="${y + 28.5}" text-anchor="middle" font-size="7.8" font-family="'JetBrains Mono', monospace" fill="${C.ink3}">${esc(sub)}</text>` : ""}
    </g>`;

  // Client container
  s1 += `<rect x="6" y="6" width="402" height="122" rx="9" fill="${C.surface}" stroke="${C.border}" stroke-dasharray="3.5,2.5" stroke-width="1" />`;
  s1 += `<text x="16" y="21" font-size="8.4" font-weight="700" letter-spacing="0.06em" fill="${C.muted}">ON-DEVICE PREDICTOR · 1.11M INT16 PARAMS (2.11 MiB) · ~0.07 ms/KEY</text>`;

  s1 += box(14, 28, 192, 38, "Text GRU r10 + Prior-Reply a96", "512-d · 64c/32s + 160c reply", C.indigoSoft, C.indigoBorder, C.indigo);
  s1 += box(214, 28, 186, 38, "Event GRU + Static Context", "22 kinds · 56-d · 34 ctx", C.slateSoft, C.slateBorder);

  s1 += box(14, 80, 242, 40, "Factorized Policy Head k11b", "still 192 + wait 3 -> mid 64 -> p", C.white, C.indigoBorder, C.ink);
  s1 += box(274, 80, 126, 40, "Mouse Net (Desktop)", "13 kinem + logit -> Δz", C.violetSoft, C.violetBorder, C.violet);

  // Arrows inside client: Encoders -> k11b -> Mouse Net (downstream residual)
  s1 += `<line x1="110" y1="66" x2="110" y2="80" stroke="${C.indigo}" stroke-width="1.2" marker-end="url(#arr-${C.indigo.replace("#", "")})" />`;
  s1 += `<line x1="234" y1="66" x2="234" y2="80" stroke="${C.slate}" stroke-width="1.2" marker-end="url(#arr-${C.slate.replace("#", "")})" />`;
  s1 += `<line x1="256" y1="100" x2="274" y2="100" stroke="${C.violet}" stroke-width="1.25" marker-end="url(#arr-${C.violet.replace("#", "")})" />`;
  // Merge k11b and Mouse residual into exit bus at y=124 -> Server
  s1 += `<path d="M 135 120 L 135 125 L 337 125 L 337 120" fill="none" stroke="${C.indigo}" stroke-width="1.0" stroke-opacity="0.65" />`;

  // Client -> Server Edge
  s1 += `<line x1="207" y1="125" x2="207" y2="148" stroke="${C.indigo}" stroke-width="1.4" marker-end="url(#arr-${C.indigo.replace("#", "")})" />`;
  s1 += svgPill(207, 138, "p >= 0.05 (SLM)  ·  p >= earlyBar (LLM)", { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 7.5, mono: true });

  // Server Speculative Coordinator
  s1 += `<rect x="6" y="150" width="402" height="162" rx="9" fill="${C.white}" stroke="${C.border}" stroke-width="1.1" />`;
  s1 += `<text x="16" y="165" font-size="8.4" font-weight="700" letter-spacing="0.06em" fill="${C.muted}">SERVER SPECULATIVE LATTICE & ISOLATION GATES (EARLY-TURN)</text>`;

  // Stage boxes
  s1 += box(16, 174, 86, 40, "0. Setup", "read-only + SLM", C.slateSoft, C.slateBorder);
  s1 += box(116, 174, 96, 40, "1. Answer", "LLM prefill + 64t", C.tealSoft, C.tealBorder, C.tealDark);
  s1 += box(226, 174, 86, 40, "2. Sent", "atomic commit", C.emeraldSoft, C.emeraldBorder, C.emerald);
  s1 += box(326, 174, 72, 40, "3. Dropped", "cancel ~120ms", C.roseSoft, C.roseBorder, C.rose);

  s1 += `<line x1="102" y1="194" x2="116" y2="194" stroke="${C.teal}" stroke-width="1.3" marker-end="url(#arr-${C.teal.replace("#", "")})" />`;
  s1 += `<line x1="212" y1="194" x2="226" y2="194" stroke="${C.emerald}" stroke-width="1.3" marker-end="url(#arr-${C.emerald.replace("#", "")})" />`;
  s1 += `<path d="M 164 214 L 164 226 L 362 226 L 362 214" fill="none" stroke="${C.rose}" stroke-width="1.15" stroke-dasharray="3,2" marker-end="url(#arr-${C.rose.replace("#", "")})" />`;
  s1 += svgPill(263, 226, "meaning diverges or 90s TTL", { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, fontSize: 7.4, mono: true });

  // Three invariant boxes along bottom
  s1 += box(16, 244, 122, 58, "Load-Adaptive Bar", "220..464ms -> 0.08..0.55", C.amberSoft, C.amberBorder, C.amber);
  s1 += `<text x="77" y="292" text-anchor="middle" font-size="7.3" fill="${C.ink3}">circuit breaker >=700ms</text>`;

  s1 += box(146, 244, 122, 58, "same-meaning", "server-verified at Send", C.tealSoft, C.tealBorder, C.tealDark);
  s1 += `<text x="207" y="292" text-anchor="middle" font-size="7.3" fill="${C.ink3}">20/20 adversarial refused</text>`;

  s1 += box(276, 244, 122, 58, "Zero Pre-Send Effects", "no lock / DB / tools", C.emeraldSoft, C.emeraldBorder, C.emerald);
  s1 += `<text x="337" y="292" text-anchor="middle" font-size="7.3" fill="${C.ink3}">60 + 10/sent daily cap</text>`;

  // Panel B: Millisecond Timeline Waterfall around t = 0 (Send)
  const W2 = 414, H2 = 318;
  const xScale = d3.scaleLinear().domain([-650, 620]).range([16, W2 - 14]);
  const x0 = xScale(0);

  let s2 = "";
  // Gridlines
  for (const t of [-600, -400, -200, 0, 200, 400, 600]) {
    const x = xScale(t);
    s2 += `<line x1="${x.toFixed(1)}" y1="22" x2="${x.toFixed(1)}" y2="274" stroke="${t === 0 ? C.ink : C.grid}" stroke-opacity="${t === 0 ? 0.5 : 1}" stroke-width="${t === 0 ? 1.3 : 1}" ${t === 0 ? 'stroke-dasharray="4,2.5"' : ""} />`;
    s2 += `<text x="${x.toFixed(1)}" y="290" text-anchor="middle" class="tick-label" ${t === 0 ? `font-weight="700" fill="${C.ink}"` : ""}>${t === 0 ? "0 (Send)" : `${t > 0 ? "+" : ""}${t}`}</text>`;
  }
  s2 += `<text x="${(W2 / 2).toFixed(1)}" y="307" text-anchor="middle" class="ax-label">Time Relative to User Press of Send (ms)</text>`;
  s2 += svgPill(x0, 14, "USER PRESSES SEND (t = 0)", { bg: C.ink, stroke: C.ink, color: C.white, fontSize: 7.4, mono: true });

  const drawBar = (y, tStart, tEnd, h, fill, label, textCol = C.white) => {
    const xA = xScale(tStart), xB = xScale(tEnd);
    const w = Math.max(2, xB - xA);
    const fits = label && w >= label.length * 4.4 + 6;
    return `
      <rect x="${xA.toFixed(1)}" y="${y}" width="${w.toFixed(1)}" height="${h}" rx="4" fill="${fill}" fill-opacity="0.92" />
      ${fits ? `<text x="${(xA + w / 2).toFixed(1)}" y="${y + h / 2 + 2.9}" text-anchor="middle" font-size="7.4" font-weight="640" fill="${textCol}">${esc(label)}</text>` : ""}
    `;
  };

  // Track 1: Baseline Post-Send
  s2 += `<text x="16" y="44" font-size="9.3" font-weight="680" fill="${C.ink}">1. Standard Post-Send Serving (0% pre-Send overlap)</text>`;
  s2 += drawBar(50, -580, -30, 22, C.border, "User types draft + pauses", C.ink3);
  s2 += drawBar(50, 0, 40, 22, C.slate, "");
  s2 += drawBar(50, 40, 120, 22, C.amber, "SLM");
  s2 += drawBar(50, 120, 475, 22, C.rose, "LLM Prefill + Queueing");
  s2 += drawBar(50, 475, 515, 22, C.slate, "");
  s2 += `<text x="${(xScale(515) + 5).toFixed(1)}" y="64" class="val-label" fill="${C.rose}">515 ms</text>`;

  // Track 2: Preemptive Prompting (Completed Suffix / Punctuation Survival)
  s2 += `<text x="16" y="102" font-size="9.3" font-weight="680" fill="${C.indigo}">2. Preemptive Prompting (Two-Stage + Semantic Survival)</text>`;
  s2 += drawBar(108, -600, -490, 20, C.slateSoft, "Setup", C.ink2);
  s2 += `<rect x="${xScale(-600).toFixed(1)}" y="108" width="${(xScale(-490) - xScale(-600)).toFixed(1)}" height="20" rx="4" fill="none" stroke="${C.slateBorder}" />`;
  s2 += drawBar(108, -482, -392, 20, C.amber, "SLM");
  s2 += drawBar(108, -384, -22, 20, C.indigo, "Spec. LLM Prefill + 64t");
  s2 += drawBar(108, -18, 0, 20, C.teal, "");
  s2 += drawBar(108, 0, 58, 20, C.emerald, "");
  s2 += `<text x="${(xScale(58) + 6).toFixed(1)}" y="121" class="val-label" fill="${C.emerald}">0–63 ms</text>`;
  s2 += `<text x="16" y="141" font-size="7.8" fill="${C.ink3}">Final "?" or completed word survives via same-meaning; held tokens flush at Send.</text>`;

  // Track 3: Mouse-to-Send Kinematics Boost
  s2 += `<text x="16" y="168" font-size="9.3" font-weight="680" fill="${C.violet}">3. Desktop Mouse-to-Send Approach (Unfinished-Sounding Draft)</text>`;
  s2 += drawBar(174, -590, -415, 20, C.violet, "Cursor");
  s2 += drawBar(174, -407, -12, 20, C.indigo, "Δlogit >= bar -> Prefill");
  s2 += drawBar(174, 0, 42, 20, C.emerald, "");
  s2 += `<text x="${(xScale(42) + 6).toFixed(1)}" y="187" class="val-label" fill="${C.emerald}">35–44 ms</text>`;
  s2 += `<text x="16" y="207" font-size="7.8" fill="${C.ink3}">Starts 0–166 px away vs 820–1,070 ms with Enter; 71% of hovers click (0.42 s med).</text>`;

  // Track 4: Mispredicted Draft Cancellation
  s2 += `<text x="16" y="232" font-size="9.3" font-weight="680" fill="${C.rose}">4. Divergent Edit (Fail-Closed Cancellation &amp; Zero Side Effects)</text>`;
  s2 += drawBar(238, -485, -285, 20, C.indigo, "Spec. start");
  s2 += drawBar(238, -277, -152, 20, C.rose, "Cancel");
  s2 += drawBar(238, -142, 240, 20, C.teal, "Re-spec. / Send");
  s2 += `<text x="16" y="269" font-size="7.8" fill="${C.ink3}">Early edit kills draft (~120 ms, 4.4% answer cost); held tools &amp; DB never fire pre-Send.</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 1 · System Architecture &amp; Pre-Send Execution Timeline</div>
        <h2 class="fig-title">Preemptive Prompting Shifts Setup, Routing, and LLM Prefill Ahead of Send</h2>
        <p class="fig-subtitle">On-device 1.11M-parameter int16 predictor paired with a four-stage, side-effect-isolated server speculative coordinator.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>Speculative LLM</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.emerald}"></span>Committed / Visible</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.rose}"></span>Baseline / Cancelled</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">On-Device Predictor &amp; Server State Machine</div></div></div>
          <span class="stat-pill">2.11 MiB int16</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Millisecond Execution Waterfall Around Send</div></div></div>
          <span class="stat-pill">~120 ms stop</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 2: Queueing Collapse on Fixed vs Scaled Fleet & Load-Adaptive Bar
// =============================================================================
function buildFig2() {
  const rows = cm.round11_direct_objective_and_queueing.full_day_queueing_simulation_22gpu;
  const fixedRows = rows.filter((r) => r.label !== "Load-Adaptive Bar");
  const adaptRow = rows.find((r) => r.label === "Load-Adaptive Bar");
  const buckets = cm.round11_direct_objective_and_queueing.production_load_curve_empirical.buckets;
  const knots = cm.round11_direct_objective_and_queueing.load_adaptive_bar_schedule.knots;

  // Panel A: Extra GPU % vs Mean Post-Send Wait (Fixed 22 GPUs vs Scaled vs Adaptive)
  const W1 = 414, H1 = 290;
  const m1 = { t: 22, r: 22, b: 44, l: 48 };
  const x1 = d3.scaleLinear().domain([0, 98]).range([m1.l, W1 - m1.r]);
  const y1 = d3.scaleLinear().domain([140, 1220]).range([H1 - m1.b, m1.t]);

  let s1 = "";
  // Shaded collapse zone on fixed fleet (> 20% extra compute)
  s1 += `<rect x="${x1(20).toFixed(1)}" y="${m1.t}" width="${(x1(98) - x1(20)).toFixed(1)}" height="${(H1 - m1.b - m1.t).toFixed(1)}" fill="${C.roseSoft}" fill-opacity="0.55" />`;
  s1 += `<text x="${x1(59).toFixed(1)}" y="${m1.t + 14}" text-anchor="middle" font-size="8.2" font-weight="660" fill="${C.rose}">FIXED-FLEET QUEUEING COLLAPSE ZONE</text>`;

  // Gridlines
  for (const v of [200, 400, 600, 800, 1000, 1200]) {
    const yy = y1(v);
    s1 += `<line x1="${m1.l}" y1="${yy.toFixed(1)}" x2="${W1 - m1.r}" y2="${yy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${m1.l - 7}" y="${(yy + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${v}</text>`;
  }
  for (const v of [0, 20, 40, 60, 80]) {
    const xx = x1(v);
    s1 += `<line x1="${xx.toFixed(1)}" y1="${m1.t}" x2="${xx.toFixed(1)}" y2="${H1 - m1.b}" stroke="${C.grid}" stroke-width="0.9" />`;
    s1 += `<text x="${xx.toFixed(1)}" y="${H1 - m1.b + 15}" text-anchor="middle" class="tick-label">+${v}%</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.1" />`;

  // Off baseline horizontal dotted line
  s1 += `<line x1="${m1.l}" y1="${y1(580).toFixed(1)}" x2="${W1 - m1.r}" y2="${y1(580).toFixed(1)}" stroke="${C.slate}" stroke-width="1" stroke-dasharray="3,3" />`;
  s1 += `<text x="${W1 - m1.r - 4}" y="${(y1(580) - 5).toFixed(1)}" text-anchor="end" font-size="8.0" fill="${C.slate}">Off baseline: 580 ms</text>`;

  const lineFixed = d3.line().x((d) => x1(d.extra_gpu_pct)).y((d) => y1(d.fixed22_mean_ms));
  const lineScaled = d3.line().x((d) => x1(d.extra_gpu_pct)).y((d) => y1(d.scaled_mean_ms));

  s1 += `<path d="${lineFixed(fixedRows)}" fill="none" stroke="${C.rose}" stroke-width="2.2" />`;
  s1 += `<path d="${lineScaled(fixedRows)}" fill="none" stroke="${C.teal}" stroke-width="2.2" stroke-dasharray="5,2.5" />`;

  for (const r of fixedRows) {
    s1 += `<circle cx="${x1(r.extra_gpu_pct).toFixed(1)}" cy="${y1(r.fixed22_mean_ms).toFixed(1)}" r="3.6" fill="${C.rose}" stroke="${C.white}" stroke-width="1.4" />`;
    s1 += `<circle cx="${x1(r.extra_gpu_pct).toFixed(1)}" cy="${y1(r.scaled_mean_ms).toFixed(1)}" r="3.4" fill="${C.teal}" stroke="${C.white}" stroke-width="1.4" />`;
  }

  // Direct point annotations (carefully placed with zero overlap)
  s1 += `<text x="${x1(9).toFixed(1)}" y="${(y1(465)).toFixed(1)}" text-anchor="start" font-size="7.8" font-weight="630" fill="${C.rose}">0.06/0.40: 390</text>`;
  s1 += `<line x1="${x1(9).toFixed(1)}" y1="${(y1(456)).toFixed(1)}" x2="${x1(7).toFixed(1)}" y2="${(y1(398)).toFixed(1)}" stroke="${C.rose}" stroke-width="0.9" stroke-opacity="0.7" />`;
  s1 += `<text x="${x1(24).toFixed(1)}" y="${(y1(525)).toFixed(1)}" text-anchor="middle" font-size="7.8" font-weight="620" fill="${C.rose}">0.05/0.20: 473</text>`;
  s1 += `<line x1="${x1(25).toFixed(1)}" y1="${(y1(515)).toFixed(1)}" x2="${x1(26).toFixed(1)}" y2="${(y1(480)).toFixed(1)}" stroke="${C.rose}" stroke-width="0.9" stroke-opacity="0.7" />`;
  s1 += `<text x="${(x1(86)).toFixed(1)}" y="${(y1(1110)).toFixed(1)}" text-anchor="end" font-size="8.0" font-weight="700" fill="${C.rose}">0.02/0.04: 1,146 ms</text>`;

  s1 += `<text x="${x1(26).toFixed(1)}" y="${(y1(281) + 15).toFixed(1)}" text-anchor="middle" font-size="7.9" font-weight="620" fill="${C.tealDark}">+5.5 GPUs: 281 ms</text>`;
  s1 += `<text x="${(x1(93)).toFixed(1)}" y="${(y1(195) - 9).toFixed(1)}" text-anchor="end" font-size="7.9" font-weight="640" fill="${C.tealDark}">Scaled: 195 ms (0 med)</text>`;

  // Hero diamond: Load-Adaptive Bar on Fixed 22 GPUs
  const ax = x1(adaptRow.extra_gpu_pct), ay = y1(adaptRow.fixed22_mean_ms);
  s1 += `<polygon points="${ax.toFixed(1)},${(ay - 6.5).toFixed(1)} ${(ax + 6.5).toFixed(1)},${ay.toFixed(1)} ${ax.toFixed(1)},${(ay + 6.5).toFixed(1)} ${(ax - 6.5).toFixed(1)},${ay.toFixed(1)}" fill="${C.indigo}" stroke="${C.white}" stroke-width="1.6" />`;
  s1 += `<line x1="${(ax + 6).toFixed(1)}" y1="${ay.toFixed(1)}" x2="${x1(37).toFixed(1)}" y2="${(y1(358)).toFixed(1)}" stroke="${C.indigo}" stroke-width="1.1" />`;
  s1 += svgPill(x1(38), y1(355), "Adaptive: 378 ms (+16%)", { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, anchor: "start", fontSize: 7.7, mono: true });

  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - 7}" text-anchor="middle" class="ax-label">Extra Fleet GPU Compute Over Standard Serving (%)</text>`;
  s1 += `<text transform="rotate(-90)" x="${-(m1.t + H1 - m1.b) / 2}" y="14" text-anchor="middle" class="ax-label">Full-Day Mean Post-Send Wait (ms)</text>`;

  // Panel B: Empirical Fleet Load-Latency Curve (5.48M turns) + Adaptive Bar Mapping
  const W2 = 414, H2 = 290;
  const m2 = { t: 22, r: 44, b: 44, l: 48 };
  const x2 = d3.scaleLinear().domain([520, 1770]).range([m2.l, W2 - m2.r]);
  const yLat = d3.scaleLinear().domain([0, 1100]).range([H2 - m2.b, m2.t]);
  const yBar = d3.scaleLinear().domain([0, 1.05]).range([H2 - m2.b, m2.t]);
  const maxMsgs = d3.max(buckets, (d) => d.messages);
  const yHist = d3.scaleLinear().domain([0, maxMsgs]).range([0, 72]);

  let s2 = "";
  for (const v of [0, 200, 400, 600, 800, 1000]) {
    const yy = yLat(v);
    s2 += `<line x1="${m2.l}" y1="${yy.toFixed(1)}" x2="${W2 - m2.r}" y2="${yy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${m2.l - 7}" y="${(yy + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${v}</text>`;
  }
  for (const b of [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]) {
    const yy = yBar(b);
    s2 += `<text x="${W2 - m2.r + 7}" y="${(yy + 3.2).toFixed(1)}" text-anchor="start" class="tick-label" fill="${C.indigo}">${b.toFixed(1)}</text>`;
  }
  for (const v of [600, 900, 1200, 1500, 1700]) {
    s2 += `<text x="${x2(v).toFixed(1)}" y="${H2 - m2.b + 15}" text-anchor="middle" class="tick-label">${v}</text>`;
  }

  // Diurnal traffic share bars in background
  for (const bk of buckets) {
    if (bk.messages <= 0) continue;
    const h = yHist(bk.messages);
    const xx = x2(bk.turns_per_min_node) - 10;
    s2 += svgRoundedBarV(xx, H2 - m2.b - h, H2 - m2.b, 20, C.slateBorder, { r: 2.5, opacity: 0.45 });
  }
  s2 += `<rect x="${x2(560).toFixed(1)}" y="${yLat(785).toFixed(1)}" width="8" height="8" rx="1.5" fill="${C.slateBorder}" fill-opacity="0.7" />`;
  s2 += `<text x="${(x2(560) + 12).toFixed(1)}" y="${(yLat(785) + 7).toFixed(1)}" font-size="7.6" fill="${C.muted}">Grey bars: diurnal load (5.48M turns)</text>`;

  // Median TTFT curve
  const lineMed = d3.line().x((d) => x2(d.turns_per_min_node)).y((d) => yLat(d.p50_ttft_ms));
  s2 += `<path d="${lineMed(buckets)}" fill="none" stroke="${C.amber}" stroke-width="2.2" />`;
  for (const bk of buckets) {
    s2 += `<circle cx="${x2(bk.turns_per_min_node).toFixed(1)}" cy="${yLat(bk.p50_ttft_ms).toFixed(1)}" r="3.1" fill="${C.amber}" stroke="${C.white}" stroke-width="1.2" />`;
  }

  // Adaptive Bar mapped over load buckets
  const barPts = buckets.map((bk) => {
    const ms = bk.p50_ttft_ms;
    let bar;
    if (ms >= 700) bar = 1.0;
    else if (ms <= 220) bar = 0.08;
    else if (ms >= 464) bar = 0.55;
    else {
      let lo = knots[0], hi = knots[knots.length - 1];
      for (let i = 0; i < knots.length - 1; i++) {
        if (ms >= knots[i].median_ttft_ms && ms <= knots[i + 1].median_ttft_ms) {
          lo = knots[i]; hi = knots[i + 1]; break;
        }
      }
      bar = lo.bar + ((ms - lo.median_ttft_ms) / (hi.median_ttft_ms - lo.median_ttft_ms)) * (hi.bar - lo.bar);
    }
    return { x: bk.turns_per_min_node, bar, ms };
  });
  const lineBar = d3.line().x((d) => x2(d.x)).y((d) => yBar(d.bar));
  s2 += `<path d="${lineBar(barPts)}" fill="none" stroke="${C.indigo}" stroke-width="2.2" />`;
  for (const p of barPts) {
    s2 += `<rect x="${(x2(p.x) - 2.6).toFixed(1)}" y="${(yBar(p.bar) - 2.6).toFixed(1)}" width="5.2" height="5.2" rx="1" fill="${C.indigo}" stroke="${C.white}" stroke-width="1" />`;
  }

  // 700 ms Circuit Breaker callout
  const cbX = x2(1554);
  s2 += `<line x1="${cbX.toFixed(1)}" y1="${m2.t}" x2="${cbX.toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.rose}" stroke-width="1.1" stroke-dasharray="3,2" />`;
  s2 += svgPill(cbX - 6, m2.t + 14, "Circuit Breaker (>=700 ms -> OFF)", { bg: C.roseSoft, stroke: C.roseBorder, color: C.rose, anchor: "end", fontSize: 7.4, mono: true });

  s2 += `<text x="${x2(700).toFixed(1)}" y="${(yBar(0.03)).toFixed(1)}" font-size="7.8" font-weight="640" fill="${C.indigo}">bar 0.08–0.15</text>`;
  s2 += `<text x="${x2(1310).toFixed(1)}" y="${(yBar(0.61)).toFixed(1)}" text-anchor="end" font-size="7.8" font-weight="640" fill="${C.indigo}">bar 0.55</text>`;
  s2 += `<text x="${x2(1705).toFixed(1)}" y="${(yLat(986) + 3).toFixed(1)}" text-anchor="end" font-size="7.8" font-weight="640" fill="${C.amber}">986 ms</text>`;

  s2 += `<line x1="${m2.l}" y1="${H2 - m2.b}" x2="${W2 - m2.r}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.1" />`;
  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 7}" text-anchor="middle" class="ax-label">Production Node Load (Turns / Min / Node)</text>`;
  s2 += `<text transform="rotate(-90)" x="${-(m2.t + H2 - m2.b) / 2}" y="14" text-anchor="middle" class="ax-label" fill="${C.amber}">Median Server TTFT (ms)</text>`;
  s2 += `<text transform="rotate(90)" x="${(m2.t + H2 - m2.b) / 2}" y="${-(W2 - 11)}" text-anchor="middle" class="ax-label" fill="${C.indigo}">Admission Bar (earlyBar)</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 2 · Fleet Queueing Collapse &amp; Load-Adaptive Control</div>
        <h2 class="fig-title">Aggressive Fixed Thresholds Collapse on Fixed GPUs; Load-Adaptive Control Dominates</h2>
        <p class="fig-subtitle">Full-day discrete-event simulation calibrated on 5,484,238 production turns (22 GPUs; 1,700 prompt / 319 output tokens avg).</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch line" style="background:${C.rose}"></span>Fixed 22 GPUs</span>
        <span class="legend-item"><span class="legend-swatch line" style="background:${C.teal}"></span>Scaled Fleet</span>
        <span class="legend-item"><span class="legend-swatch diamond" style="background:${C.indigo}"></span>Load-Adaptive Bar</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Latency vs. Speculative Compute Frontier</div></div></div>
          <span class="stat-pill">378 vs 580 ms</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Empirical Load Curve &amp; Adaptive Bar Policy</div></div></div>
          <span class="stat-pill">5.48M turns</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 3: Direct Policy Objective (k11b vs h10a) & Data Scaling Saturation Law
// =============================================================================
function buildFig3() {
  const kv = cm.round11_direct_objective_and_queueing.k11b_vs_h10a_matched_gpu_work;
  const ds = cm.round12_scaling_and_saturation.data_scaling_curve;
  const pt = cm.round1_pilot_and_baselines.pause_timer_at_matched_waste_033;
  const sem = cm.round1_pilot_and_baselines.semantic_equivalence_and_word_completion_ablation;

  // Panel A: Direct Objective k11b vs Flat-Penalty h10a + Baseline Ablations
  const W1 = 414, H1 = 290;
  const m1 = { t: 18, r: 18, b: 108, l: 48 };
  const x1 = d3.scaleLinear().domain([65, 205]).range([m1.l, W1 - m1.r]);
  const y1 = d3.scaleLinear().domain([30, 95]).range([H1 - m1.b, m1.t]);

  let s1 = "";
  for (const v of [40, 55, 70, 85]) {
    const yy = y1(v);
    s1 += `<line x1="${m1.l}" y1="${yy.toFixed(1)}" x2="${W1 - m1.r}" y2="${yy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${m1.l - 7}" y="${(yy + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${v}</text>`;
  }
  for (const d of kv) {
    s1 += `<text x="${x1(d.extra_gpu_pct).toFixed(1)}" y="${H1 - m1.b + 14}" text-anchor="middle" class="tick-label">+${d.extra_gpu_pct}%</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.1" />`;

  const lK = d3.line().x((d) => x1(d.extra_gpu_pct)).y((d) => y1(d.k11b_wait_ms));
  const lH = d3.line().x((d) => x1(d.extra_gpu_pct)).y((d) => y1(d.h10a_wait_ms));
  s1 += `<path d="${lH(kv)}" fill="none" stroke="${C.slate}" stroke-width="2" stroke-dasharray="4,2.5" />`;
  s1 += `<path d="${lK(kv)}" fill="none" stroke="${C.indigo}" stroke-width="2.4" />`;

  for (const d of kv) {
    const xx = x1(d.extra_gpu_pct);
    s1 += `<circle cx="${xx.toFixed(1)}" cy="${y1(d.h10a_wait_ms).toFixed(1)}" r="3.6" fill="${C.slate}" stroke="${C.white}" stroke-width="1.3" />`;
    s1 += `<text x="${xx.toFixed(1)}" y="${(y1(d.h10a_wait_ms) - 8).toFixed(1)}" text-anchor="middle" font-size="8.2" font-family="'JetBrains Mono', monospace" fill="${C.slate}">${d.h10a_wait_ms}</text>`;
    s1 += `<circle cx="${xx.toFixed(1)}" cy="${y1(d.k11b_wait_ms).toFixed(1)}" r="4.0" fill="${C.indigo}" stroke="${C.white}" stroke-width="1.4" />`;
    s1 += `<text x="${xx.toFixed(1)}" y="${(y1(d.k11b_wait_ms) + 14).toFixed(1)}" text-anchor="middle" font-size="8.4" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">${d.k11b_wait_ms}</text>`;
  }
  s1 += `<text x="${x1(153).toFixed(1)}" y="${(y1(86)).toFixed(1)}" text-anchor="middle" font-size="8.0" fill="${C.muted}">Quiet baseline (Off): 330 ms</text>`;
  s1 += `<text x="${(m1.l + W1 - m1.r) / 2}" y="${H1 - m1.b + 28}" text-anchor="middle" class="ax-label">Extra GPU Work (Quiet Servers, 150 ms TTFT)</text>`;
  s1 += `<text transform="rotate(-90)" x="${-(m1.t + H1 - m1.b) / 2}" y="14" text-anchor="middle" class="ax-label">Mean Wait (ms)</text>`;

  // Bottom mini-bars in Panel A: Pause Timer (10.5x) & Semantic Survival (+68 ms)
  s1 += `<line x1="12" y1="${H1 - 74}" x2="${W1 - 12}" y2="${H1 - 74}" stroke="${C.border}" stroke-width="0.9" />`;
  s1 += `<text x="14" y="${H1 - 60}" font-size="8.4" font-weight="670" fill="${C.ink2}">Pilot &amp; Survival Ablations (Saved Latency, ms)</text>`;
  const xBar = d3.scaleLinear().domain([0, 460]).range([136, W1 - 46]);
  const miniRows = [
    { label: "Pause timer (0.33w)", val: pt.pause_timer_saved_ms, col: C.slate, tag: "19 ms" },
    { label: "Neural R1 (0.33w)", val: pt.model_saved_ms, col: C.indigo, tag: "200 ms (10.5x)" },
    { label: "Exact match (2.0w)", val: sem.model_saved_at_2_waste_exact_ms, col: C.amber, tag: "310 ms" },
    { label: "+Semantic & Finish", val: sem.model_saved_at_2_waste_semantic_completion_ms, col: C.teal, tag: "378 ms (+68)" },
  ];
  miniRows.forEach((r, idx) => {
    const yy = H1 - 52 + idx * 13.5;
    s1 += `<text x="131" y="${(yy + 8).toFixed(1)}" text-anchor="end" font-size="7.9" fill="${C.ink2}">${esc(r.label)}</text>`;
    s1 += svgRoundedBarH(xBar(0), xBar(r.val), yy, 9.5, r.col, { r: 2.5 });
    s1 += `<text x="${(xBar(r.val) + 5).toFixed(1)}" y="${(yy + 8).toFixed(1)}" font-size="7.8" font-weight="650" font-family="'JetBrains Mono', monospace" fill="${r.col}">${r.tag}</text>`;
  });

  // Panel B: Data Scaling Saturation Law (23.5k -> 187.2k traces, log x-axis)
  const W2 = 414, H2 = 290;
  const m2 = { t: 22, r: 44, b: 48, l: 48 };
  const x2 = d3.scaleLog().domain([18000, 240000]).range([m2.l, W2 - m2.r]);
  const ySave = d3.scaleLinear().domain([95, 415]).range([H2 - m2.b, m2.t]);
  const yRank = d3.scaleLinear().domain([88, 96]).range([H2 - m2.b, m2.t]);

  let s2 = "";
  for (const v of [100, 150, 200, 250, 300, 350, 400]) {
    const yy = ySave(v);
    s2 += `<line x1="${m2.l}" y1="${yy.toFixed(1)}" x2="${W2 - m2.r}" y2="${yy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${m2.l - 7}" y="${(yy + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${v}</text>`;
  }
  for (const v of [88, 90, 92, 94, 96]) {
    const yy = yRank(v);
    s2 += `<text x="${W2 - m2.r + 7}" y="${(yy + 3.2).toFixed(1)}" text-anchor="start" class="tick-label" fill="${C.tealDark}">${v}%</text>`;
  }
  for (const d of ds) {
    const xx = x2(d.train_messages);
    s2 += `<line x1="${xx.toFixed(1)}" y1="${m2.t}" x2="${xx.toFixed(1)}" y2="${H2 - m2.b}" stroke="${C.grid}" stroke-width="0.9" />`;
    s2 += `<text x="${xx.toFixed(1)}" y="${H2 - m2.b + 15}" text-anchor="middle" class="tick-label">${(d.train_messages / 1000).toFixed(1)}k</text>`;
  }
  s2 += `<line x1="${m2.l}" y1="${H2 - m2.b}" x2="${W2 - m2.r}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.1" />`;

  // Oracle ceiling line at 383 ms
  s2 += `<line x1="${m2.l}" y1="${ySave(383).toFixed(1)}" x2="${W2 - m2.r}" y2="${ySave(383).toFixed(1)}" stroke="${C.amber}" stroke-width="1.5" stroke-dasharray="5,3" />`;
  s2 += svgPill(x2(70000), ySave(383) - 13, "Clairvoyant Oracle Ceiling (+7% GPU): 383 ms", { bg: C.amberSoft, stroke: C.amberBorder, color: C.amber, fontSize: 7.6, mono: true });

  // Irreducible uncertainty annotation bracket
  const bx = x2(187161);
  s2 += `<line x1="${bx.toFixed(1)}" y1="${(ySave(383) + 4).toFixed(1)}" x2="${bx.toFixed(1)}" y2="${(ySave(164) - 8).toFixed(1)}" stroke="${C.subtle}" stroke-width="1.1" stroke-dasharray="2,2" />`;
  s2 += `<text x="${(bx - 7).toFixed(1)}" y="${ySave(278).toFixed(1)}" text-anchor="end" font-size="7.8" fill="${C.ink3}">219 ms irreducible</text>`;
  s2 += `<text x="${(bx - 7).toFixed(1)}" y="${(ySave(278) + 10.5).toFixed(1)}" text-anchor="end" font-size="7.8" fill="${C.ink3}">typing ambiguity</text>`;

  // Pairwise rank curve (secondary axis, teal)
  const lRank = d3.line().x((d) => x2(d.train_messages)).y((d) => yRank(d.pairwise_rank_pct));
  s2 += `<path d="${lRank(ds)}" fill="none" stroke="${C.teal}" stroke-width="2.1" stroke-dasharray="4,2" />`;
  ds.forEach((d, idx) => {
    const xx = x2(d.train_messages), yy = yRank(d.pairwise_rank_pct);
    s2 += `<rect x="${(xx - 3.2).toFixed(1)}" y="${(yy - 3.2).toFixed(1)}" width="6.4" height="6.4" rx="1.2" fill="${C.teal}" stroke="${C.white}" stroke-width="1.2" />`;
    const tx = idx === ds.length - 1 ? xx - 6 : xx;
    const anc = idx === ds.length - 1 ? "end" : "middle";
    s2 += `<text x="${tx.toFixed(1)}" y="${(yy - 8).toFixed(1)}" text-anchor="${anc}" font-size="8.0" font-weight="640" font-family="'JetBrains Mono', monospace" fill="${C.tealDark}">${d.pairwise_rank_pct.toFixed(1)}%</text>`;
  });

  // Wait saved curve (primary axis, indigo)
  const lSave = d3.line().x((d) => x2(d.train_messages)).y((d) => ySave(d.saved_at_7pct_ms));
  s2 += `<path d="${lSave(ds)}" fill="none" stroke="${C.indigo}" stroke-width="2.5" />`;
  for (const d of ds) {
    const xx = x2(d.train_messages), yy = ySave(d.saved_at_7pct_ms);
    s2 += `<circle cx="${xx.toFixed(1)}" cy="${yy.toFixed(1)}" r="4.2" fill="${C.indigo}" stroke="${C.white}" stroke-width="1.5" />`;
    s2 += `<text x="${xx.toFixed(1)}" y="${(yy + 14).toFixed(1)}" text-anchor="middle" font-size="8.1" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">${d.saved_at_7pct_ms} ms</text>`;
  }

  s2 += svgPill(x2(66000), ySave(113), "8x more traces -> +7 ms (23.5k recovers 95.7%)", { bg: C.indigoSoft, stroke: C.indigoBorder, color: C.indigo, fontSize: 7.4, mono: true });

  s2 += `<text x="${(m2.l + W2 - m2.r) / 2}" y="${H2 - 12}" text-anchor="middle" class="ax-label">Training Messages (Log Scale · Chronological Holdout n = 22,825)</text>`;
  s2 += `<text transform="rotate(-90)" x="${-(m2.t + H2 - m2.b) / 2}" y="14" text-anchor="middle" class="ax-label" fill="${C.indigo}">Wait Saved at +7% GPU (ms)</text>`;
  s2 += `<text transform="rotate(90)" x="${(m2.t + H2 - m2.b) / 2}" y="${-(W2 - 11)}" text-anchor="middle" class="ax-label" fill="${C.tealDark}">Pairwise Ranking (%)</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 3 · Direct Policy Optimization &amp; Data Scaling Saturation</div>
        <h2 class="fig-title">Cost-Weighted Episode Replay Dominates Flat Penalties; Keystroke Data Saturates Early</h2>
        <p class="fig-subtitle">Chronological holdout evaluations (82% train / 8% validation / 10% test; 144.8k and 228.2k production web messages).</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch line" style="background:${C.indigo}"></span>Direct Policy (k11b) / Saved ms</span>
        <span class="legend-item"><span class="legend-swatch line" style="background:${C.slate}"></span>Flat Penalty (h10a)</span>
        <span class="legend-item"><span class="legend-swatch line" style="background:${C.teal}"></span>Pairwise Ranking (%)</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Direct Objective &amp; Pilot Ablations</div></div></div>
          <span class="stat-pill">10.5x vs timer</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Keystroke Data Scaling Saturation Law</div></div></div>
          <span class="stat-pill">95.7% @ 23.5k</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 4: Multi-Modal Intent Signals (Mouse, Prior Reply a96, Voice & Ceiling)
// =============================================================================
function buildFig4() {
  const mk = cm.multimodal_signals.mouse_kinematics;
  const pr = cm.multimodal_signals.prior_reply_a96;
  const vc = cm.multimodal_signals.voice_silence_pretranscription;
  const sc = cm.multimodal_signals.signal_ceiling_audit;

  // Panel A: Mouse Kinematics (5-fold CV click-sent wait)
  const W1 = 272, H1 = 276;
  const m1 = { t: 22, r: 14, b: 44, l: 38 };
  const groups1 = [
    { label: "+7% GPU\n(Click-Sent)", base: mk.at_7pct_gpu_no_mouse_click_ms, net: mk.at_7pct_gpu_net_click_ms, delta: "-28%" },
    { label: "0.40 Bar\n(Click-Sent)", base: mk.at_040_bar_no_mouse_click_ms, net: mk.at_040_bar_net_click_ms, delta: "-40%" },
    { label: "R12 Holdout\n(vs Hand Rule)", base: mk.hand_rule_comparison_r12.no_mouse_click_ms, net: mk.hand_rule_comparison_r12.learned_net_click_ms, rule: mk.hand_rule_comparison_r12.hand_rule_click_ms, delta: "-29%" },
  ];
  const x1 = d3.scaleBand().domain(groups1.map((g) => g.label)).range([m1.l, W1 - m1.r]).padding(0.24);
  const y1 = d3.scaleLinear().domain([0, 150]).range([H1 - m1.b, m1.t]);

  let s1 = "";
  for (const v of [0, 30, 60, 90, 120, 150]) {
    const yy = y1(v);
    s1 += `<line x1="${m1.l}" y1="${yy.toFixed(1)}" x2="${W1 - m1.r}" y2="${yy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${m1.l - 6}" y="${(yy + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${v}</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.1" />`;

  for (const g of groups1) {
    const gx = x1(g.label), bw = x1.bandwidth();
    const wBar = g.rule ? bw / 3.2 : bw / 2.2;
    s1 += svgRoundedBarV(gx, y1(g.base), y1(0), wBar, C.slate, { r: 3 });
    s1 += `<text x="${(gx + wBar / 2).toFixed(1)}" y="${(y1(g.base) - 4).toFixed(1)}" text-anchor="middle" font-size="8.0" font-family="'JetBrains Mono', monospace" fill="${C.slate}">${g.base}</text>`;
    if (g.rule) {
      const rx = gx + wBar + 2;
      s1 += svgRoundedBarV(rx, y1(g.rule), y1(0), wBar, C.amber, { r: 3 });
      s1 += `<text x="${(rx + wBar / 2).toFixed(1)}" y="${(y1(g.rule) - 4).toFixed(1)}" text-anchor="middle" font-size="8.0" font-family="'JetBrains Mono', monospace" fill="${C.amber}">${g.rule}</text>`;
      const nx = gx + 2 * (wBar + 2);
      s1 += svgRoundedBarV(nx, y1(g.net), y1(0), wBar, C.violet, { r: 3 });
      s1 += `<text x="${(nx + wBar / 2).toFixed(1)}" y="${(y1(g.net) - 4).toFixed(1)}" text-anchor="middle" font-size="8.2" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.violet}">${g.net}</text>`;
    } else {
      const nx = gx + wBar + 3;
      s1 += svgRoundedBarV(nx, y1(g.net), y1(0), wBar, C.violet, { r: 3 });
      s1 += `<text x="${(nx + wBar / 2).toFixed(1)}" y="${(y1(g.net) - 4).toFixed(1)}" text-anchor="middle" font-size="8.2" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.violet}">${g.net}</text>`;
    }
    const lines = g.label.split("\n");
    lines.forEach((ln, li) => {
      s1 += `<text x="${(gx + bw / 2).toFixed(1)}" y="${H1 - m1.b + 13 + li * 10.5}" text-anchor="middle" font-size="8.0" fill="${C.ink2}">${esc(ln)}</text>`;
    });
  }
  s1 += svgPill(W1 / 2 + 10, m1.t + 10, "Live click: 35–44 ms vs 820–1,070 Enter", { bg: C.violetSoft, stroke: C.violetBorder, color: C.violet, fontSize: 7.4, mono: true });
  s1 += `<text transform="rotate(-90)" x="${-(m1.t + H1 - m1.b) / 2}" y="12" text-anchor="middle" class="ax-label">Click-Sent Wait (ms)</text>`;

  // Panel B: Prior-Reply Context Encoder a96
  const W2 = 272, H2 = 276;
  const m2 = { t: 22, r: 14, b: 44, l: 38 };
  const groups2 = [
    { label: "All Follow-Ups\n(n=228, 0.20)", base: pr.session_replay_all_followups.without_reply_wait_ms, withR: pr.session_replay_all_followups.with_reply_020_wait_ms, sub: "39% -> 30% >100ms" },
    { label: "All Follow-Ups\n(Matched GPU)", base: pr.session_replay_all_followups.without_reply_wait_ms, withR: pr.session_replay_all_followups.with_reply_025_matched_wait_ms, sub: "328 -> 324 ms waste" },
    { label: "Offer Replies\n(n=96, Yes/No)", base: pr.session_replay_affirmative_offers.without_reply_wait_ms, withR: pr.session_replay_affirmative_offers.with_reply_wait_ms, sub: "32% -> 4% (-90%)" },
  ];
  const x2 = d3.scaleBand().domain(groups2.map((g) => g.label)).range([m2.l, W2 - m2.r]).padding(0.24);
  const y2 = d3.scaleLinear().domain([0, 130]).range([H2 - m2.b, m2.t]);

  let s2 = "";
  for (const v of [0, 25, 50, 75, 100, 125]) {
    const yy = y2(v);
    s2 += `<line x1="${m2.l}" y1="${yy.toFixed(1)}" x2="${W2 - m2.r}" y2="${yy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${m2.l - 6}" y="${(yy + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${v}</text>`;
  }
  s2 += `<line x1="${m2.l}" y1="${H2 - m2.b}" x2="${W2 - m2.r}" y2="${H2 - m2.b}" stroke="${C.border}" stroke-width="1.1" />`;

  for (const g of groups2) {
    const gx = x2(g.label), bw = x2.bandwidth(), wBar = bw / 2.2;
    s2 += svgRoundedBarV(gx, y2(g.base), y2(0), wBar, C.slate, { r: 3 });
    s2 += `<text x="${(gx + wBar / 2).toFixed(1)}" y="${(y2(g.base) - 4).toFixed(1)}" text-anchor="middle" font-size="8.0" font-family="'JetBrains Mono', monospace" fill="${C.slate}">${g.base}</text>`;
    const nx = gx + wBar + 3;
    s2 += svgRoundedBarV(nx, y2(g.withR), y2(0), wBar, C.teal, { r: 3 });
    s2 += `<text x="${(nx + wBar / 2).toFixed(1)}" y="${(y2(g.withR) - 4).toFixed(1)}" text-anchor="middle" font-size="8.4" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${C.tealDark}">${g.withR}</text>`;
    g.label.split("\n").forEach((ln, li) => {
      s2 += `<text x="${(gx + bw / 2).toFixed(1)}" y="${H2 - m2.b + 13 + li * 10.5}" text-anchor="middle" font-size="8.0" fill="${C.ink2}">${esc(ln)}</text>`;
    });
  }
  s2 += svgPill(W2 / 2 + 12, m2.t + 10, "First-12-char NLL: 1.71 -> 1.63 nats", { bg: C.tealSoft, stroke: C.tealBorder, color: C.tealDark, fontSize: 7.4, mono: true });
  s2 += `<text transform="rotate(-90)" x="${-(m2.t + H2 - m2.b) / 2}" y="12" text-anchor="middle" class="ax-label">Follow-Up Wait (ms)</text>`;

  // Panel C: Voice Silence Pre-Transcription + Residual Signal Ceiling Audit
  const W3 = 272, H3 = 276;
  let s3 = "";
  // Top half: Voice Pre-Transcription (n=9 live turns)
  s3 += `<text x="6" y="15" font-size="8.5" font-weight="680" fill="${C.ink}">Voice Pre-Transcription (n = 9 live)</text>`;
  const xV = d3.scaleLinear().domain([0, 1.95]).range([74, W3 - 40]);
  const vRows = [
    { lbl: "Text (Base)", v: vc.text_landed_baseline_s, col: C.slate },
    { lbl: "Text (Early)", v: vc.text_landed_early_s, col: C.emerald },
    { lbl: "TTFT (Base)", v: vc.first_word_baseline_s, col: C.slate },
    { lbl: "TTFT (Early)", v: vc.first_word_early_s, col: C.indigo },
  ];
  vRows.forEach((r, i) => {
    const yy = 23 + i * 18;
    s3 += `<text x="69" y="${yy + 9.2}" text-anchor="end" font-size="7.9" fill="${C.ink2}">${r.lbl}</text>`;
    s3 += svgRoundedBarH(xV(0), xV(r.v), yy, 11.5, r.col, { r: 3 });
    s3 += `<text x="${(xV(r.v) + 5).toFixed(1)}" y="${yy + 9.2}" font-size="8.0" font-weight="660" font-family="'JetBrains Mono', monospace" fill="${r.col}">${r.v.toFixed(2)}s</text>`;
  });
  s3 += svgPill(W3 - 4, 102, "TTFT: 1.54s -> 0.97s (-0.57 s)", { bg: C.emeraldSoft, stroke: C.emeraldBorder, color: C.emerald, anchor: "end", fontSize: 7.3, mono: true });

  // Divider + Bottom half: Residual Signal Ceiling Breakdown (n=2,839)
  s3 += `<line x1="6" y1="116" x2="${W3 - 6}" y2="116" stroke="${C.border}" stroke-width="0.9" />`;
  s3 += `<text x="6" y="131" font-size="8.5" font-weight="680" fill="${C.ink}">Signal Ceiling Audit (n = 2,839 · 112 ms left)</text>`;
  const xC = d3.scaleLinear().domain([0, 42]).range([100, W3 - 40]);
  const sigRows = [
    { lbl: "Prior reply (31%)", v: 34, col: C.teal, tag: "34 ms" },
    { lbl: "User habits (oracle)", v: 5, col: C.rose, tag: "5 ms*" },
    { lbl: "Shift before '?'", v: 3, col: C.slate, tag: "3 ms" },
    { lbl: "Paste event (10%)", v: 1, col: C.slate, tag: "1 ms" },
    { lbl: "Send click (5%)", v: 1, col: C.slate, tag: "1 ms" },
    { lbl: "Web voice stop", v: 0.5, col: C.slate, tag: "<1 ms" },
  ];
  sigRows.forEach((r, i) => {
    const yy = 140 + i * 19.5;
    s3 += `<text x="95" y="${yy + 9.2}" text-anchor="end" font-size="7.9" fill="${C.ink2}">${esc(r.lbl)}</text>`;
    s3 += svgRoundedBarH(xC(0), xC(r.v), yy, 11.5, r.col, { r: 3 });
    s3 += `<text x="${(xC(r.v) + 5).toFixed(1)}" y="${yy + 9.2}" font-size="7.9" font-weight="650" font-family="'JetBrains Mono', monospace" fill="${r.col}">${r.tag}</text>`;
  });
  s3 += `<text x="6" y="269" font-size="7.4" fill="${C.muted}">*Online per-user habit adaptation hurt at matched GPU work (omitted).</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 4 · Multi-Modal Intent Signals &amp; Residual Ceiling Audit</div>
        <h2 class="fig-title">Cursor Kinematics, Prior-Reply Conditioning, and Voice Silence Capture the Major Remaining Gains</h2>
        <p class="fig-subtitle">Cross-validated desktop pointer trajectories, zero-leakage prior-reply initialization (a96), live voice silence, and oracle signal ceilings.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.slate}"></span>Baseline</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.violet}"></span>Mouse Net (16-d)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.teal}"></span>Prior Reply (a96)</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Hand Rule</span>
      </div>
    </div>
    <div class="grid-3">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Mouse Kinematics (5-CV)</div></div></div>
          <span class="stat-pill">+1% GPU</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">Prior-Reply (a96)</div></div></div>
          <span class="stat-pill">84 -> 8 ms</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">C</span><div><div class="panel-title">Voice &amp; Residual Ceiling</div></div></div>
          <span class="stat-pill">-0.57 s</span>
        </div>
        <svg viewBox="0 0 ${W3} ${H3}">${s3}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// =============================================================================
// FIG 5: Live Preview, Send-Path Optimizations & 100% Web Production Launch
// =============================================================================
function buildFig5() {
  const pv = cm.live_preview_and_production.preview_side_by_side_gates;
  const sp = cm.live_preview_and_production.send_path_micro_optimizations;
  const prd = cm.live_preview_and_production.production_100pct_web_rollout;

  // Panel A: Controlled Live Preview (n=24) + Send-Path Optimizations
  const W1 = 414, H1 = 290;
  const m1 = { t: 22, r: 44, b: 106, l: 42 };
  const pGroups = [
    { lbl: "Off\n(0/24 <100ms)", mean: pv.off_mean_ms, med: pv.off_median_ms, col: C.slate },
    { lbl: "0.06 / 0.40\n(14/24 <100ms)", mean: pv.bar_006_040_mean_ms, med: pv.bar_006_040_median_ms, col: C.teal },
    { lbl: "0.05 / 0.20\n(18/24 <100ms)", mean: pv.bar_005_020_mean_ms, med: pv.bar_005_020_median_ms, col: C.indigo },
  ];
  const x1 = d3.scaleBand().domain(pGroups.map((g) => g.lbl)).range([m1.l, W1 - m1.r]).padding(0.28);
  const y1 = d3.scaleLinear().domain([0, 500]).range([H1 - m1.b, m1.t]);

  let s1 = "";
  for (const v of [0, 100, 200, 300, 400, 500]) {
    const yy = y1(v);
    s1 += `<line x1="${m1.l}" y1="${yy.toFixed(1)}" x2="${W1 - m1.r}" y2="${yy.toFixed(1)}" stroke="${C.grid}" stroke-width="1" />`;
    s1 += `<text x="${m1.l - 6}" y="${(yy + 3.2).toFixed(1)}" text-anchor="end" class="tick-label">${v}</text>`;
  }
  s1 += `<line x1="${m1.l}" y1="${y1(100).toFixed(1)}" x2="${W1 - m1.r}" y2="${y1(100).toFixed(1)}" stroke="${C.emerald}" stroke-width="1.1" stroke-dasharray="3,2" />`;
  s1 += `<text x="${W1 - m1.r + 4}" y="${(y1(100) + 2.8).toFixed(1)}" text-anchor="start" font-size="7.3" font-weight="650" fill="${C.emerald}">100 ms</text>`;
  s1 += `<text x="${W1 - m1.r + 4}" y="${(y1(100) + 11.5).toFixed(1)}" text-anchor="start" font-size="6.9" fill="${C.emerald}">target</text>`;
  s1 += `<line x1="${m1.l}" y1="${H1 - m1.b}" x2="${W1 - m1.r}" y2="${H1 - m1.b}" stroke="${C.border}" stroke-width="1.1" />`;

  for (const g of pGroups) {
    const gx = x1(g.lbl), bw = x1.bandwidth(), wBar = bw / 2.25;
    // Mean bar
    s1 += svgRoundedBarV(gx, y1(g.mean), y1(0), wBar, g.col, { r: 3.5, opacity: 0.92 });
    s1 += `<text x="${(gx + wBar / 2).toFixed(1)}" y="${(y1(g.mean) - 5).toFixed(1)}" text-anchor="middle" font-size="8.2" font-weight="700" font-family="'JetBrains Mono', monospace" fill="${g.col}">${g.mean}</text>`;
    // Median bar (lighter tint)
    const mx = gx + wBar + 4;
    s1 += svgRoundedBarV(mx, y1(g.med), y1(0), wBar, g.col, { r: 3.5, opacity: 0.42 });
    const medY = g.med === 79 ? y1(g.med) + 11 : y1(g.med) - 5;
    s1 += `<text x="${(mx + wBar / 2).toFixed(1)}" y="${medY.toFixed(1)}" text-anchor="middle" font-size="8.0" font-weight="620" font-family="'JetBrains Mono', monospace" fill="${C.ink2}">${g.med}</text>`;
    g.lbl.split("\n").forEach((ln, li) => {
      s1 += `<text x="${(gx + bw / 2).toFixed(1)}" y="${H1 - m1.b + 13 + li * 10.5}" text-anchor="middle" font-size="8.1" font-weight="${li === 0 ? 640 : 480}" fill="${li === 0 ? C.ink : C.muted}">${esc(ln)}</text>`;
    });
  }
  s1 += `<text x="${W1 - m1.r}" y="${m1.t + 10}" text-anchor="end" font-size="7.7" fill="${C.muted}">Solid = Mean · Light = Median (n = 24/arm)</text>`;
  s1 += `<text transform="rotate(-90)" x="${-(m1.t + H1 - m1.b) / 2}" y="12" text-anchor="middle" class="ax-label">Post-Send Wait (ms)</text>`;

  // Bottom mini section in Panel A: Send-path micro-optimizations
  s1 += `<line x1="12" y1="${H1 - 72}" x2="${W1 - 12}" y2="${H1 - 72}" stroke="${C.border}" stroke-width="0.9" />`;
  s1 += `<text x="14" y="${H1 - 58}" font-size="8.5" font-weight="680" fill="${C.ink}">Send-Path Engineering (60 ms Pre-Send Pause)</text>`;
  const xS = d3.scaleLinear().domain([0, 420]).range([136, W1 - 62]);
  const sRows = [
    { lbl: "Direct host routing", b: sp.direct_host_routing_before_ms, a: sp.direct_host_routing_after_ms, d: "-65 ms" },
    { lbl: "CORS preflight warm", b: sp.cors_preflight_warm_before_ms, a: sp.cors_preflight_warm_after_ms, d: "-64 ms" },
  ];
  sRows.forEach((r, i) => {
    const yy = H1 - 46 + i * 24;
    s1 += `<text x="131" y="${yy + 10}" text-anchor="end" font-size="8.3" fill="${C.ink2}">${esc(r.lbl)}</text>`;
    s1 += svgRoundedBarH(xS(0), xS(r.b), yy, 7, C.slateBorder, { r: 2 });
    s1 += svgRoundedBarH(xS(0), xS(r.a), yy + 8.5, 7, C.indigo, { r: 2 });
    s1 += `<text x="${(xS(r.b) + 5).toFixed(1)}" y="${yy + 11.5}" font-size="8.0" font-weight="680" font-family="'JetBrains Mono', monospace" fill="${C.indigo}">${r.b}->${r.a} (${r.d})</text>`;
  });

  // Panel B: 100% Web Production Launch (Dec 29, 2026)
  const W2 = 414, H2 = 290;
  let s2 = "";
  const xP = d3.scaleLinear().domain([0, 660]).range([110, W2 - 118]);

  // Top section: Day-over-Day Fleet TTFT p50 Range (2:30-2:45 PM ET)
  s2 += `<text x="12" y="16" font-size="8.9" font-weight="680" fill="${C.ink}">Fleet Day-over-Day TTFT p50 (14:30–14:45 ET)</text>`;
  for (const v of [0, 200, 400, 600]) {
    const xx = xP(v);
    s2 += `<line x1="${xx.toFixed(1)}" y1="24" x2="${xx.toFixed(1)}" y2="112" stroke="${C.grid}" stroke-width="1" />`;
    s2 += `<text x="${xx.toFixed(1)}" y="124" text-anchor="middle" class="tick-label">${v} ms</text>`;
  }

  const dodRows = [
    { lbl: "Web (Prior Day)", rng: prd.web_fleet_p50_prior_day_ms_range, col: C.slate, txt: "597–619 ms" },
    { lbl: "Web (100% Live)", rng: prd.web_fleet_p50_launch_day_ms_range, col: C.indigo, txt: "490–521 ms (-103 ms)" },
    { lbl: "Phone Control (Prior)", rng: prd.phone_control_p50_prior_day_ms_range, col: C.slateBorder, txt: "592–638 ms" },
    { lbl: "Phone Control (Live)", rng: prd.phone_control_p50_launch_day_ms_range, col: C.amber, txt: "562–603 ms (-33 ms)" },
  ];
  dodRows.forEach((r, i) => {
    const yy = 32 + i * 20;
    const mid = (r.rng[0] + r.rng[1]) / 2;
    s2 += `<text x="104" y="${yy + 9}" text-anchor="end" font-size="8.2" font-weight="${i === 1 ? 680 : 480}" fill="${i === 1 ? C.indigo : C.ink2}">${esc(r.lbl)}</text>`;
    // Base bar up to min, emphasized band across min..max
    s2 += svgRoundedBarH(xP(0), xP(r.rng[0]), yy + 2, 8, r.col, { r: 2, opacity: 0.25 });
    s2 += `<rect x="${xP(r.rng[0]).toFixed(1)}" y="${yy}" width="${Math.max(4, xP(r.rng[1]) - xP(r.rng[0])).toFixed(1)}" height="12" rx="3" fill="${r.col}" />`;
    s2 += `<circle cx="${xP(mid).toFixed(1)}" cy="${yy + 6}" r="3.2" fill="${C.white}" stroke="${r.col}" stroke-width="1.6" />`;
    s2 += `<text x="${(xP(r.rng[1]) + 6).toFixed(1)}" y="${yy + 9.2}" font-size="7.9" font-weight="${i === 1 ? 700 : 560}" font-family="'JetBrains Mono', monospace" fill="${i === 1 ? C.indigo : C.ink2}">${r.txt}</text>`;
  });

  // Bottom section: Stratified Early vs Non-Early Web Turns (with observational caveat)
  s2 += `<line x1="12" y1="138" x2="${W2 - 12}" y2="138" stroke="${C.border}" stroke-width="0.9" />`;
  s2 += `<text x="12" y="154" font-size="8.9" font-weight="680" fill="${C.ink}">Live Web Stratification (Observational · ~25% Early)</text>`;
  const xStrat = d3.scaleLinear().domain([0, 1850]).range([110, W2 - 58]);
  const stRows = [
    { lbl: "Non-Early p50", v: prd.steady_post_1355_et_non_early_p50_ms, col: C.slate, tag: "579 ms" },
    { lbl: "Early p50 (Steady)", v: prd.steady_post_1355_et_early_p50_ms, col: C.emerald, tag: "235 ms (-59%)" },
    { lbl: "Early p50 (1st 30m)", v: prd.first_30min_early_p50_ms, col: C.teal, tag: "273 ms" },
    { lbl: "Non-Early p95", v: prd.steady_non_early_p95_ms, col: C.slate, tag: "1,640 ms" },
    { lbl: "Early p95 (Steady)", v: prd.steady_early_p95_ms, col: C.indigo, tag: "1,170 ms (-29%)" },
  ];
  stRows.forEach((r, i) => {
    const yy = 164 + i * 20;
    s2 += `<text x="104" y="${yy + 9.5}" text-anchor="end" font-size="8.2" fill="${C.ink2}">${esc(r.lbl)}</text>`;
    s2 += svgRoundedBarH(xStrat(0), xStrat(r.v), yy, 12, r.col, { r: 3 });
    s2 += `<text x="${(xStrat(r.v) + 5).toFixed(1)}" y="${yy + 9.5}" font-size="8.0" font-weight="660" font-family="'JetBrains Mono', monospace" fill="${r.col}">${r.tag}</text>`;
  });
  s2 += `<text x="12" y="276" font-size="7.6" fill="${C.muted}">Errors: 0.18% early (2/1,105; 1/546) vs 0.23% non-early (4/1,776). Selection caveats noted in Sec. 6.</text>`;

  const bodyHtml = `
    <div class="fig-header">
      <div>
        <div class="fig-kicker">Figure 5 · Live Preview Benchmarks &amp; 100% Web Production Rollout</div>
        <h2 class="fig-title">Preemptive Prompting Cuts Live Preview Wait 74% and Shifts Fleet Web p50 by ~100 ms</h2>
        <p class="fig-subtitle">Controlled side-by-side preview trials (n = 24/arm) and December 29, 2026 production web deployment with untreated mobile control.</p>
      </div>
      <div class="legend-row">
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.indigo}"></span>Active / Early</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.emerald}"></span>Steady Early p50</span>
        <span class="legend-item"><span class="legend-swatch sq" style="background:${C.amber}"></span>Untreated Phones</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">A</span><div><div class="panel-title">Controlled Live Preview &amp; Send Path</div></div></div>
          <span class="stat-pill">426 -> 111 ms</span>
        </div>
        <svg viewBox="0 0 ${W1} ${H1}">${s1}</svg>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="panel-title-wrap"><span class="panel-badge">B</span><div><div class="panel-title">100% Web Production Launch (Dec 29)</div></div></div>
          <span class="stat-pill">0.18% err</span>
        </div>
        <svg viewBox="0 0 ${W2} ${H2}">${s2}</svg>
      </div>
    </div>`;

  return wrapFigureHtml({ width: 880, bodyHtml });
}

// Write HTMLs & export manifest
const specs = [
  { stem: "fig1_architecture_timeline", build: buildFig1 },
  { stem: "fig2_queueing_collapse_pareto", build: buildFig2 },
  { stem: "fig3_objective_and_scaling", build: buildFig3 },
  { stem: "fig4_multimodal_signals", build: buildFig4 },
  { stem: "fig5_live_preview_and_production", build: buildFig5 },
];

const manifest = [];
for (const sp of specs) {
  const html = anonymizeHtml(sp.build());
  const htmlPath = path.join(TMP, `${sp.stem}.html`);
  fs.writeFileSync(htmlPath, html, "utf8");
  manifest.push({
    html: htmlPath,
    out_stem: path.join(FIG_DIR, sp.stem),
  });
}
fs.writeFileSync(MANIFEST_PATH, JSON.stringify(manifest, null, 2), "utf8");
console.log(`Wrote ${manifest.length} figure HTMLs -> ${MANIFEST_PATH} (BLIND=${BLIND})`);
