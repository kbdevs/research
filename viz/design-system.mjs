/**
 * Emil-Kowalski-inspired modern Swiss/Linear/Stripe-Press design system for
 * lossless vector research figures (D3 v7 + Inter Variable + JetBrains Mono).
 */
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

export const FONT_INTER_NORMAL = path.join(
  __dirname,
  "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2"
);
export const FONT_INTER_ITALIC = path.join(
  __dirname,
  "node_modules/@fontsource-variable/inter/files/inter-latin-wght-italic.woff2"
);
export const FONT_MONO_NORMAL = path.join(
  __dirname,
  "node_modules/@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2"
);

// Refined editorial palette — crisp, modern, pops cleanly against strictly B&W/greyscale paper
export const C = {
  ink: "#09090B",        // Zinc 950
  ink2: "#27272A",       // Zinc 800
  ink3: "#52525B",       // Zinc 600
  muted: "#71717A",      // Zinc 500
  subtle: "#A1A1AA",     // Zinc 400
  border: "#E4E4E7",     // Zinc 200
  grid: "#F1F1F4",       // Delicate hairline grid
  surface: "#FAFAFA",    // Soft panel inset
  white: "#FFFFFF",

  // Semantic chromatic accents
  indigo: "#2563EB",     // Primary active / Lead / Core model
  indigoSoft: "#EFF6FF",
  indigoBorder: "#BFDBFE",

  teal: "#0D9488",       // Protective / Perceptible / Organic Pre-Ph3
  tealDark: "#0F766E",
  tealSoft: "#F0FDFA",
  tealBorder: "#99F6E4",

  emerald: "#059669",    // Ideal / security.txt / Positive confirmation
  emeraldSoft: "#ECFDF5",
  emeraldBorder: "#A7F3D0",

  amber: "#D97706",      // Secondary cohort / Trial window / Channel caution
  amberSoft: "#FFFBEB",
  amberBorder: "#FDE68A",

  rose: "#E11D48",       // Trap / Silent / Adverse / Suppressor
  roseSoft: "#FFF1F2",
  roseBorder: "#FECDD3",

  violet: "#7C3AED",     // External disclosure / Bounty / Semantic
  violetSoft: "#F5F3FF",
  violetBorder: "#DDD6FE",

  slate: "#64748B",      // Control / Neutral / Baseline
  slateSoft: "#F8FAFC",
  slateBorder: "#CBD5E1",
};

export function esc(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

export function fmtNum(n, digits = 1) {
  return Number(n).toFixed(digits);
}

/**
 * Wrap figure HTML inside a print-calibrated, font-embedded shell.
 * Width 820px..920px maps cleanly to 6.6in LaTeX \textwidth so labels print at crisp 7.5-9pt.
 */
export function wrapFigureHtml({ width = 840, bodyHtml, extraCss = "" }) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  @font-face {
    font-family: 'Inter';
    src: url('file://${FONT_INTER_NORMAL}') format('woff2-variations');
    font-weight: 100 900;
    font-style: normal;
    font-display: block;
  }
  @font-face {
    font-family: 'Inter';
    src: url('file://${FONT_INTER_ITALIC}') format('woff2-variations');
    font-weight: 100 900;
    font-style: italic;
    font-display: block;
  }
  @font-face {
    font-family: 'JetBrains Mono';
    src: url('file://${FONT_MONO_NORMAL}') format('woff2-variations');
    font-weight: 100 800;
    font-style: normal;
    font-display: block;
  }
  *, *::before, *::after { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    background: #FFFFFF;
    color: ${C.ink};
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    font-feature-settings: "cv02", "cv03", "cv04", "cv11";
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }
  .fig-frame {
    width: ${width}px;
    background: #FFFFFF;
    padding: 16px 18px 14px 18px;
    border: 1px solid ${C.border};
    border-radius: 12px;
  }
  .fig-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 16px;
    padding-bottom: 11px;
    margin-bottom: 13px;
    border-bottom: 1px solid ${C.border};
  }
  .fig-kicker {
    font-size: 9.5px;
    font-weight: 650;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: ${C.muted};
    margin: 0 0 3px 0;
  }
  .fig-title {
    font-size: 14.5px;
    font-weight: 650;
    letter-spacing: -0.024em;
    line-height: 1.2;
    color: ${C.ink};
    margin: 0;
  }
  .fig-subtitle {
    font-size: 11px;
    font-weight: 420;
    color: ${C.ink3};
    margin: 3px 0 0 0;
    line-height: 1.35;
  }
  .legend-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px;
    flex-shrink: 0;
  }
  .legend-item {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 10.5px;
    font-weight: 520;
    color: ${C.ink2};
    white-space: nowrap;
  }
  .legend-swatch {
    width: 8px;
    height: 8px;
    border-radius: 99px;
    display: inline-block;
    flex-shrink: 0;
  }
  .legend-swatch.sq { border-radius: 2.5px; width: 9px; height: 9px; }
  .legend-swatch.diamond {
    border-radius: 1.5px;
    width: 7px;
    height: 7px;
    transform: rotate(45deg);
  }
  .legend-swatch.line {
    width: 14px;
    height: 2.2px;
    border-radius: 2px;
  }
  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
  }
  .grid-3 {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 12px;
  }
  .panel {
    background: #FFFFFF;
    border: 1px solid ${C.border};
    border-radius: 9px;
    padding: 12px 13px 10px 13px;
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .panel-flat {
    background: transparent;
    border: none;
    padding: 0;
  }
  .panel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 8px;
  }
  .panel-title-wrap {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
  }
  .panel-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 19px;
    height: 19px;
    padding: 0 5px;
    border-radius: 5px;
    background: #F4F4F5;
    border: 1px solid ${C.border};
    font-size: 10px;
    font-weight: 700;
    color: ${C.ink};
    flex-shrink: 0;
  }
  .panel-title {
    font-size: 12px;
    font-weight: 630;
    letter-spacing: -0.018em;
    color: ${C.ink};
    margin: 0;
    line-height: 1.25;
  }
  .panel-sub {
    font-size: 10px;
    color: ${C.muted};
    margin: 2px 0 0 0;
  }
  .stat-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2.5px 7px;
    border-radius: 6px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 9.4px;
    font-weight: 560;
    letter-spacing: -0.02em;
    background: ${C.surface};
    border: 1px solid ${C.border};
    color: ${C.ink2};
    white-space: nowrap;
  }
  .stat-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px solid ${C.grid};
  }
  .metric-chip {
    display: inline-flex;
    align-items: baseline;
    gap: 5px;
    padding: 3.5px 8px;
    border-radius: 6px;
    background: ${C.surface};
    border: 1px solid ${C.border};
    font-size: 9.8px;
    color: ${C.ink3};
  }
  .metric-chip strong {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
    font-weight: 650;
    color: ${C.ink};
  }
  .mono {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
  }
  .tnum {
    font-variant-numeric: tabular-nums;
  }
  svg {
    display: block;
    width: 100%;
    height: auto;
    overflow: visible;
    font-family: 'Inter', -apple-system, sans-serif;
  }
  svg text {
    font-variant-numeric: tabular-nums;
  }
  .ax-label {
    font-size: 10px;
    font-weight: 550;
    fill: ${C.ink3};
  }
  .tick-label {
    font-size: 9.6px;
    font-weight: 480;
    fill: ${C.muted};
  }
  .cat-label {
    font-size: 10.2px;
    font-weight: 520;
    fill: ${C.ink2};
  }
  .val-label {
    font-size: 9.8px;
    font-weight: 640;
    font-family: 'JetBrains Mono', monospace;
  }
  ${extraCss}
</style>
</head>
<body>
<div class="fig-frame" id="fig-root">
${bodyHtml}
</div>
</body>
</html>`;
}

/**
 * Helper: crisp pill badge inside SVG (e.g. for zero-line or event callouts).
 */
export function svgPill(x, y, text, { bg = C.surface, stroke = C.border, color = C.ink2, anchor = "middle", fontSize = 9.2, mono = false } = {}) {
  const padX = 6;
  const charW = fontSize * (mono ? 0.61 : 0.55);
  const w = Math.max(28, text.length * charW + padX * 2);
  const h = fontSize + 7;
  const rx = anchor === "start" ? x : anchor === "end" ? x - w : x - w / 2;
  const tx = rx + w / 2;
  return `<g>
    <rect x="${rx.toFixed(1)}" y="${(y - h / 2).toFixed(1)}" width="${w.toFixed(1)}" height="${h.toFixed(1)}" rx="4.5" fill="${bg}" stroke="${stroke}" stroke-width="0.8" />
    <text x="${tx.toFixed(1)}" y="${(y + fontSize * 0.34).toFixed(1)}" text-anchor="middle" font-size="${fontSize}" font-weight="620" ${mono ? `font-family="'JetBrains Mono', monospace"` : ""} fill="${color}">${esc(text)}</text>
  </g>`;
}

/**
 * Helper: modern rounded CI capsule + haloed center point (Kowalski style — zero chunky matplotlib T-caps).
 */
export function svgCiPoint(cx, cy, xLo, xHi, color, { r = 4.4, shape = "circle", capsuleH = 4.4 } = {}) {
  const parts = [];
  if (xHi > xLo + 0.5) {
    parts.push(
      `<rect x="${xLo.toFixed(1)}" y="${(cy - capsuleH / 2).toFixed(1)}" width="${(xHi - xLo).toFixed(1)}" height="${capsuleH}" rx="${(capsuleH / 2).toFixed(1)}" fill="${color}" fill-opacity="0.18" />`,
      `<line x1="${xLo.toFixed(1)}" y1="${cy.toFixed(1)}" x2="${xHi.toFixed(1)}" y2="${cy.toFixed(1)}" stroke="${color}" stroke-width="1.6" stroke-linecap="round" />`
    );
  }
  if (shape === "diamond") {
    const s = r * 1.15;
    parts.push(
      `<polygon points="${cx.toFixed(1)},${(cy - s).toFixed(1)} ${(cx + s).toFixed(1)},${cy.toFixed(1)} ${cx.toFixed(1)},${(cy + s).toFixed(1)} ${(cx - s).toFixed(1)},${cy.toFixed(1)}" fill="${color}" stroke="#FFFFFF" stroke-width="1.6" />`
    );
  } else if (shape === "square") {
    const s = r * 1.7;
    parts.push(
      `<rect x="${(cx - s / 2).toFixed(1)}" y="${(cy - s / 2).toFixed(1)}" width="${s.toFixed(1)}" height="${s.toFixed(1)}" rx="1.8" fill="${color}" stroke="#FFFFFF" stroke-width="1.6" />`
    );
  } else if (shape === "x") {
    const s = r * 0.85;
    parts.push(
      `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(r + 1.2).toFixed(1)}" fill="#FFFFFF" />`,
      `<line x1="${(cx - s).toFixed(1)}" y1="${(cy - s).toFixed(1)}" x2="${(cx + s).toFixed(1)}" y2="${(cy + s).toFixed(1)}" stroke="${color}" stroke-width="2" stroke-linecap="round" />`,
      `<line x1="${(cx - s).toFixed(1)}" y1="${(cy + s).toFixed(1)}" x2="${(cx + s).toFixed(1)}" y2="${(cy - s).toFixed(1)}" stroke="${color}" stroke-width="2" stroke-linecap="round" />`
    );
  } else {
    parts.push(
      `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${r}" fill="${color}" stroke="#FFFFFF" stroke-width="1.7" />`
    );
  }
  return parts.join("");
}

/**
 * Helper: rounded bar on the leading end only (horizontal or vertical).
 */
export function svgRoundedBarH(x0, x1, y, h, fill, { r = 3.5, opacity = 0.92, stroke = "none" } = {}) {
  const left = Math.min(x0, x1);
  const w = Math.abs(x1 - x0);
  if (w < 0.5) return "";
  const rad = Math.min(r, w / 2, h / 2);
  const rightSide = x1 >= x0;
  let d;
  if (rightSide) {
    d = `M${left.toFixed(1)},${y.toFixed(1)} H${(left + w - rad).toFixed(1)} Q${(left + w).toFixed(1)},${y.toFixed(1)} ${(left + w).toFixed(1)},${(y + rad).toFixed(1)} V${(y + h - rad).toFixed(1)} Q${(left + w).toFixed(1)},${(y + h).toFixed(1)} ${(left + w - rad).toFixed(1)},${(y + h).toFixed(1)} H${left.toFixed(1)} Z`;
  } else {
    d = `M${(left + w).toFixed(1)},${y.toFixed(1)} H${(left + rad).toFixed(1)} Q${left.toFixed(1)},${y.toFixed(1)} ${left.toFixed(1)},${(y + rad).toFixed(1)} V${(y + h - rad).toFixed(1)} Q${left.toFixed(1)},${(y + h).toFixed(1)} ${(left + rad).toFixed(1)},${(y + h).toFixed(1)} H${(left + w).toFixed(1)} Z`;
  }
  return `<path d="${d}" fill="${fill}" fill-opacity="${opacity}" stroke="${stroke}" stroke-width="${stroke === "none" ? 0 : 0.7}" />`;
}

export function svgRoundedBarV(x, yTop, yBase, w, fill, { r = 3.5, opacity = 0.92 } = {}) {
  const h = yBase - yTop;
  if (h < 0.5) return "";
  const rad = Math.min(r, w / 2, h / 2);
  const d = `M${x.toFixed(1)},${yBase.toFixed(1)} V${(yTop + rad).toFixed(1)} Q${x.toFixed(1)},${yTop.toFixed(1)} ${(x + rad).toFixed(1)},${yTop.toFixed(1)} H${(x + w - rad).toFixed(1)} Q${(x + w).toFixed(1)},${yTop.toFixed(1)} ${(x + w).toFixed(1)},${(yTop + rad).toFixed(1)} V${yBase.toFixed(1)} Z`;
  return `<path d="${d}" fill="${fill}" fill-opacity="${opacity}" />`;
}
