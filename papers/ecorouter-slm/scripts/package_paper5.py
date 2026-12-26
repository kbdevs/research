#!/usr/bin/env python3
"""Build self-contained submission packages for Paper #5 (EcoRouter) into `submissions/`:

  1. Full Preprint PDF (`Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving.pdf`)
  2. arXiv `.tar.gz` bundle (`Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving-arXiv.tar.gz`)
     - Pure 7-bit ASCII `.tex` starting with guarded `\\pdfoutput=1`, standard pdfLaTeX
       preamble (`XCharter` + `tgheros` + `lmodern`, zero `fontspec`), neutral masthead,
       0 non-ASCII bytes, <=1,920-char plain-text abstract, 100% cited refs, all 7 vector
       `figures/*.pdf`, and verified live `tectonic` compilation prior to archiving.
  3. Strictly 1-Page Research Abstract PDF (`Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving-1Page-Abstract.pdf`)
  4. Double-Blind Review PDF & `.tex` (`ecorouter-pre-turn-slm-routing-double-blind.{pdf,tex}`)
     - Redacts author name, email, affiliation (`EcoGPT Research`), product/system brand
       names (`EcoRouter`, `EcoGPT`), re-exports anonymized vector figures via
       `viz/figures_ecorouter.mjs --blind`, scrubs PDF metadata, and passes an automated
       regex zero-leak audit over every page and metadata field.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

import pymupdf

REPO = Path(__file__).resolve().parents[3]
PAPER_DIR = REPO / "papers/ecorouter-slm"
SUB_DIR = REPO / "submissions"
STEM = "Palmer-2026-EcoRouter-Pre-Turn-SLM-Routing-and-Sub-30ms-Serving"
BLIND_STEM = "ecorouter-pre-turn-slm-routing-double-blind"
TEX_SRC = PAPER_DIR / f"{STEM}.tex"
PDF_SRC = PAPER_DIR / f"{STEM}.pdf"

# Strictly banned across ALL outputs (preprint, arXiv, 1-page abstract, double-blind)
GLOBAL_POLICY_FORBIDDEN = [
    r"\bethic\w*\b",
    r"\bmenlo\b",
    r"\birb\b",
    r"45\s*cfr",
    r"\bsequoia\b",
    r"\bethan\b",
    r"ornn-node",
    r"bos-4p",
    r"\bHQ-\d{3,}\b",
    r"\bPR\s*#?\d{4,}\b",
    r"turn-router",
    r"\bTinybird\b",
]

# Additional identity patterns forbidden in double-blind artifacts
FORBIDDEN_BLIND_PATTERNS = GLOBAL_POLICY_FORBIDDEN + [
    r"\bEcoGPT\b",
    r"\bEcoRouter\b",
    r"\becogpt\b",
    r"\bKarsten\b",
    r"\bPalmer\b",
    r"karstenpalmer",
    r"kbdevs",
]


def extract_arxiv_math_abstract(tex: str) -> str:
    """Extract abstract text preserving inline LaTeX math (as counted by arXiv's 1,920-char limit)."""
    m = re.search(
        r"\\begin\{center\}\\textbf\{\\normalsize Abstract\}\\end\{center\}.*?\{\\small\\linespread\{1\.08\}\\selectfont\s*(.*?)\\par\}",
        tex,
        re.S,
    )
    assert m, "Could not locate Abstract block in .tex"
    s = m.group(1).strip()
    for _ in range(3):
        s = re.sub(r"\\(?:texttt|textbf|emph)\{([^{}]*)\}", r"\1", s)
    s = (
        s.replace("---", " -- ")
        .replace("--", "-")
        .replace("~", " ")
        .replace(r"\%", "%")
        .replace(r"\_", "_")
        .replace(r"\&", "&")
        .replace(r"\#", "#")
        .replace(r".\ ", ". ")
    )
    return re.sub(r"\s+", " ", s).strip()


def extract_plain_abstract(tex: str) -> str:
    s = extract_arxiv_math_abstract(tex)
    s = re.sub(r"\$([^$]*)\$", r"\1", s)
    s = (
        re.sub(r"\\times\b", "x", s)
        .replace(r"\to", "->")
        .replace(r"\le", "<=")
        .replace(r"\ge", ">=")
        .replace("{,}", ",")
        .replace("u_{95}", "u95")
    )
    s = re.sub(r"(\d)x\s+10\^\{(-\d+)\}", r"\1x10^\2", s)
    return re.sub(r"\s+", " ", s).strip()


def make_arxiv_tex(tex: str) -> str:
    """Convert dual-engine .tex to pure pdfLaTeX arXiv .tex (zero fontspec, neutral masthead)."""
    out = re.sub(
        r"\\usepackage\{iftex\}\s*\\ifPDFTeX\s*(.*?)\\else\s*.*?\\fi",
        lambda m: "\n".join(line.strip() for line in m.group(1).strip().splitlines()),
        tex,
        flags=re.S,
    )
    out = re.sub(
        r"Machine Learning Systems \\& NLP \$\\cdot\$ Research Preprint",
        r"Preprint $\\cdot$ Working Paper",
        out,
    )
    assert "fontspec" not in out, "fontspec leaked into arXiv tex!"
    assert r"\pdfoutput=1" in out.splitlines()[0], "Missing \\pdfoutput=1 on line 1!"
    non_ascii = [ch for ch in out if ord(ch) > 127]
    assert not non_ascii, f"Non-ASCII chars in arXiv tex: {set(non_ascii)}"
    return out


def make_blind_tex(tex: str) -> str:
    """Redact all identifying author, email, affiliation, product, and internal PR strings."""
    out = re.sub(r"\\hypersetup\{\n.*?\n\}\n", "", tex, flags=re.S)
    out = out.replace(
        r"\fancyhead[R]{\fontsize{8.2}{10}\selectfont\sffamily\color{mutedgray} Karsten Palmer}",
        r"\fancyhead[R]{\fontsize{8.2}{10}\selectfont\sffamily\color{mutedgray} Anonymous Submission}",
    )
    out = out.replace(
        r"EcoRouter: Sub-30ms Pre-Turn SLM Routing \& Zero-LLM Replies",
        r"PreTurnRouter: Sub-30ms Pre-Turn SLM Routing \& Zero-LLM Replies",
    )
    out = re.sub(
        r"Machine Learning Systems \\& NLP \$\\cdot\$ Research Preprint",
        r"Anonymous Submission $\\cdot$ Double-Blind Review",
        out,
    )
    out = out.replace(
        r"Correspondence: \texttt{me@karstenpalmer.com}",
        r"Double-Blind Review Copy (Identifying Details Redacted)",
    )
    out = out.replace(
        r"\begin{tabular}{c}\textbf{Karsten Palmer} \\[-1pt] {\small\texttt{me@karstenpalmer.com}}\end{tabular} \par",
        r"\textbf{Anonymous Author(s)} \par",
    )
    out = out.replace(
        r"{\small\itshape\color{mutedgray} EcoGPT Research \par}",
        r"{\small\itshape\color{mutedgray} Affiliation Redacted for Double-Blind Review \par}",
    )
    # Redact product and organization identifiers
    replacements = [
        ("EcoRouter-8B", "PreTurnRouter-8B"),
        ("EcoRouter-4B", "PreTurnRouter-4B"),
        ("EcoRouter", "PreTurnRouter"),
        ("EcoGPT Research", "Anonymous Research Group"),
        ("EcoGPT's", "our platform's"),
        ("EcoGPT", "our assistant platform"),
        ("Karsten Palmer", "Anonymous Author"),
        ("figures\\_ecorouter.mjs", "figures\\_router.mjs"),
    ]
    for src, dst in replacements:
        out = out.replace(src, dst)
    non_ascii = [ch for ch in out if ord(ch) > 127]
    assert not non_ascii, f"Non-ASCII chars in double-blind tex: {set(non_ascii)}"
    return out


def make_onepage_abstract_tex(tex: str, n_pages: int, n_figs: int, n_tables: int, n_refs: int) -> str:
    m = re.search(
        r"\\begin\{center\}\\textbf\{\\normalsize Abstract\}\\end\{center\}.*?\{\\small\\linespread\{1\.08\}\\selectfont\s*(.*?)\\par\}",
        tex,
        re.S,
    )
    assert m
    abs_tex = m.group(1).strip()
    highlights = [
        r"\textbf{Unified 8B Decoder Beats Encoders, Cascades, 14B \& 30B-A3B:} Across 26 \texttt{v6.1} neural architectures (+1 TF-IDF), standalone \texttt{mmBERT-base} hits 34.0\% OOD search recall vs.\ 70.0\% for matched \texttt{v6.1 S2-8B} (Fisher $p=6.00\times 10^{-10}$), and all 6 4B cascades cap at 55.3--58.0\% with 14--32 local-maps FP vs.\ 0 ($p=2.94\times 10^{-5}$; \texttt{v7} reaches 94.7\%, $p=4.57\times 10^{-16}$). Dense \texttt{Qwen3-8B} halves active latency vs.\ \texttt{4B BF16} (51.96$\to$25.58~ms), beats \texttt{14B DynFP8} on live local-maps errors (0/795 vs.\ 8/801, $p=7.68\times 10^{-3}$), and achieves $1.88\times$ the C=8 throughput of \texttt{30B-A3B} (238.6 vs.\ 126.7~RPS) in 9.5--9.6~GiB weights.",
        r"\textbf{Blackwell B300 Serving Co-Design \& 4-Bit Calibration Cliffs:} Across 27 serving sweeps, static ModelOpt \texttt{FP8-QAT-v2} (KL + CE + hidden-state MSE + $3\times$ Token-0 weighting, BF16 layers 0/35) with stock \texttt{vLLM} linear Exact-TTT EAGLE-3 speeds active decode $2.91\times$ vs.\ BF16 no-spec (75.64$\to$25.97~ms, 192.2~RPS) and beats \texttt{SGLang} EAGLE-3 trees (35.80~ms, 134.5~RPS, 2.55 vs.\ 4.69 accept len), while exposing severe calibration collapse in online \texttt{MXFP4} (0/1,000 IG, 0.0\% catalog reply recall) and \texttt{NVFP4-PTQ} (658/1,000 IG, $p=1.04\times 10^{-71}$; 18/550 LM wrong, $p=1.60\times 10^{-7}$; 29.0\% catalog reply recall).",
        r"\textbf{Offline-to-MIG Reality Gap \& Guardrailed Training Flywheel:} Live \texttt{2x mig:2g.67gb} telemetry exposes prefix-cache drop (94.5\%$\to$29.2\%) and acceptance compression (4.69$\to$2.30, pos 3--5: 10.5\%/5.7\%/5.3\%), motivating $k=3$ in \texttt{v7}. Decontamination rejects 1,021 candidates (0 leaks, 40,638 clean rows); automated winner selection rejected \texttt{v7} failure-mining DPO (202.8 vs.\ 288.0) on Zod/boundary regressions; \texttt{FP8-QAT-v2} shifted \texttt{lm\_wrong} from 4/751 ($u_{95}=1.21\%$) to 2/751 ($u_{95}=0.84\%<1.0\%$, $p=0.687$) and wrong \texttt{card\_only} from 3/276 to 0/279 ($p=0.122$), clearing both ship gates.",
        r"\textbf{Zero-LLM Generative Replies \& Blind Opus 5.5 Factual Audit ($n=318$):} \texttt{v7} drafts natural prose \texttt{ans} at 38.9~ms GPU p50 (greet) and 77.3~ms GPU p50 (fact), hitting 95.9\% greet@0.90, 95.1\% fact@0.95, 98.3\% follow-up@0.90, 0/271 neg FP@0.95, and \textbf{0/65} safety-floor FP. Blind Opus~5.5 auditing yields 128/130 (98.5\%, 1/130 wrong $u_{95}=3.60\%$) on English served facts vs.\ 42/45 (93.3\%, 2/45 wrong $u_{95}=13.34\%$; Fisher $p=0.163$ wrong / $p=0.108$ non-pass) on non-English facts, motivating an English-only fact gate.",
        r"\textbf{Parallel Edge Overlap, Adaptive Budget \& 41,402-Turn Clean Bake:} Parallel Cloudflare Worker + GPU dispatch cuts prefill start from 176 to 115~ms (saving 39--61~ms); an $O(1)$ 60-minute \texttt{Uint32Array} budget $\mathrm{clamp}(p_{50}+100,100,500)$~ms cut live \texttt{is\_late} drops from 42.8\% to $<5\%$. Live \texttt{v6.5} served 41,402 turns with 0 failures, $-27.8\%$ p95 latency (115$\to$83~ms), and chat TTFT 555$\to$493~ms.",
        r"\textbf{Systems Postmortems \& Cross-Industry Control Plane:} A 16~MB decoded lexicon caused Cloudflare isolate OOM churn (TTFT 0.7$\to$1.3~s, fixed via same-colo RPC), and a live audit uncovered \textbf{56.0\% (241/430)} silent downstream resolver drops across 10 verticals (plus 100 \texttt{MAX\_TOKENS=96} truncations). We generalize this three-tier control plane beyond consumer chat to six industries---including coding AI agents pre-searching repository files and MCP/API tool schemas ahead of frontier prefill, enterprise RAG, support, finance/legal, clinical EHR, and real-time voice.",
    ]
    bullets = "\n".join(f"  \\item {h}" for h in highlights)
    return rf"""\documentclass[10pt,letterpaper]{{article}}
\usepackage[top=0.40in,bottom=0.40in,left=0.72in,right=0.72in]{{geometry}}
\usepackage[T1]{{fontenc}}
\usepackage[utf8]{{inputenc}}
\usepackage{{lmodern}}
\usepackage{{XCharter}}
\usepackage[scale=0.88]{{tgheros}}
\usepackage{{microtype}}
\usepackage{{amsmath,amssymb}}
\usepackage{{xcolor}}
\usepackage{{enumitem}}
\usepackage[hidelinks]{{hyperref}}
\usepackage{{xurl}}
\hypersetup{{pdftitle={{EcoRouter: Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, and Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs - Research Abstract}},pdfauthor={{Karsten Palmer}},pdfkeywords={{small language models, pre-turn routing, speculative decoding, EAGLE-3, FP8 quantization-aware training, Blackwell MIG, vLLM, SGLang}}}}
\definecolor{{inkblack}}{{gray}}{{0.0}}
\definecolor{{mutedgray}}{{gray}}{{0.32}}
\definecolor{{rulegray}}{{gray}}{{0.75}}
\color{{inkblack}}
\setlength{{\parindent}}{{0pt}}
\setlength{{\parskip}}{{2.0pt}}
\linespread{{1.01}}
\pagestyle{{empty}}
\begin{{document}}
{{\sffamily\footnotesize\bfseries\color{{inkblack}} RESEARCH ABSTRACT \hfill \normalfont\color{{mutedgray}} cs.CL / cs.DC $\cdot$ December 2026}}\\[2pt]
{{\color{{rulegray}}\rule{{\textwidth}}{{0.6pt}}}}\\[4pt]
\begin{{center}}
  {{\fontsize{{12.8}}{{15.4}}\selectfont\bfseries EcoRouter: Sub-30ms Unified Pre-Turn Routing, Adaptive Reasoning Effort, and Zero-LLM Generative Instant Replies on Partitioned Blackwell GPUs \par}}
  \vspace{{3pt}}
  \begin{{tabular}}{{c}}\textbf{{Karsten Palmer}} \\[-2pt] {{\footnotesize\texttt{{me@karstenpalmer.com}}}}\end{{tabular}} \par
  \vspace{{1.5pt}}
  {{\small\itshape\color{{mutedgray}} EcoGPT Research \par}}
\end{{center}}
\vspace{{0.5pt}}
{{\color{{rulegray}}\rule{{\textwidth}}{{0.45pt}}}}\\[3pt]
{{\normalsize\bfseries Abstract}}\\[1pt]
{{\footnotesize\linespread{{1.03}}\selectfont {abs_tex}\par}}
\vspace{{2.5pt}}
{{\normalsize\bfseries Key Empirical Findings}}\\[0.5pt]
{{\footnotesize\linespread{{1.03}}\selectfont
\begin{{itemize}}[leftmargin=1.35em,itemsep=1.4pt,topsep=1.0pt,parsep=0pt]
{bullets}
\end{{itemize}}
}}
\vspace{{1.5pt}}
{{\footnotesize\color{{mutedgray}}\textbf{{Keywords:}} small language models, pre-turn routing, speculative decoding, EAGLE-3, FP8 quantization-aware training, Blackwell MIG, vLLM, SGLang, structured generation, adaptive latency budgets\par}}
\vspace{{1.5pt}}
{{\color{{rulegray}}\rule{{\textwidth}}{{0.45pt}}}}\\[2.5pt]
{{\footnotesize\color{{mutedgray}}\textbf{{Full Manuscript:}} {n_pages} pages, {n_figs} vector figures, {n_tables} tables, {n_refs} references (LaTeX preprint). All empirical metrics compile deterministically from frozen \texttt{{canonical\_metrics.json}} and reproducible extraction scripts.\par}}
\end{{document}}
"""


def scrub_pdf_metadata(pdf_path: Path) -> None:
    doc = pymupdf.open(pdf_path)
    doc.set_metadata({"title": "", "author": "", "subject": "", "keywords": "", "creator": "", "producer": ""})
    tmp = pdf_path.with_suffix(".scrub.pdf")
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    tmp.replace(pdf_path)


def compile_tectonic(tex_path: Path, outdir: Path) -> Path:
    tectonic = shutil.which("tectonic") or "/opt/homebrew/bin/tectonic"
    proc = subprocess.run(
        [tectonic, "-X", "compile", str(tex_path), "--outdir", str(outdir)],
        cwd=str(outdir),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(proc.stdout[-1500:])
        print(proc.stderr[-2500:])
        raise RuntimeError(f"tectonic compile failed on {tex_path}")
    return outdir / f"{tex_path.stem}.pdf"


def audit_pdf_patterns(pdf_path: Path, patterns: list[str], label: str) -> int:
    doc = pymupdf.open(pdf_path)
    leaks = []
    meta_s = " ".join(str(v or "") for v in (doc.metadata or {}).values())
    for pat in patterns:
        if re.search(pat, meta_s, flags=re.I):
            leaks.append(f"metadata [{pat}]: {meta_s}")
    for pno, pg in enumerate(doc, 1):
        txt = pg.get_text("text")
        if "[?]" in txt or "??" in txt:
            leaks.append(f"p.{pno}: unresolved citation/ref ([?] or ??)")
        for pat in patterns:
            for m in re.finditer(pat, txt, flags=re.I):
                ctx = txt[max(0, m.start() - 25):min(len(txt), m.end() + 25)].replace("\n", " ")
                leaks.append(f"p.{pno} [{pat}]: ...{ctx}...")
    n_pages = len(doc)
    doc.close()
    if leaks:
        raise RuntimeError(f"{label} audit failed ({len(leaks)} issues):\n" + "\n".join(leaks[:12]))
    return n_pages


def main() -> None:
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    tex = TEX_SRC.read_text(encoding="utf-8")
    abs_math = extract_arxiv_math_abstract(tex)
    abs_plain = extract_plain_abstract(tex)
    assert len(abs_math) <= 1920, f"arXiv math abstract too long: {len(abs_math)} > 1920"
    assert len(abs_plain) <= 1920, f"Plain abstract too long: {len(abs_plain)} > 1920"

    # 1. Full Preprint PDF
    full_out = SUB_DIR / f"{STEM}.pdf"
    shutil.copy2(PDF_SRC, full_out)
    n_pages = audit_pdf_patterns(full_out, GLOBAL_POLICY_FORBIDDEN, "Full Preprint PDF")
    doc = pymupdf.open(full_out)
    assert (doc.metadata or {}).get("title"), "Missing PDF title metadata"
    doc.close()
    print(f"  [Full PDF] {full_out.relative_to(REPO)} ({n_pages} pp., policy+metadata PASS)")

    # 2. arXiv .tar.gz bundle (verified live compile inside temp extract dir)
    arxiv_tex = make_arxiv_tex(tex)
    figs = sorted(set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", arxiv_tex)))
    n_tables = len(re.findall(r"\\begin\{table\}", arxiv_tex))
    n_refs = len(re.findall(r"\\bibitem\{", arxiv_tex))
    tar_path = SUB_DIR / f"{STEM}-arXiv.tar.gz"
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        (tdir / f"{STEM}.tex").write_text(arxiv_tex, encoding="utf-8")
        for frel in figs:
            src = PAPER_DIR / frel
            assert src.exists(), f"Missing figure {src}"
            dst = tdir / frel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        built = compile_tectonic(tdir / f"{STEM}.tex", tdir)
        a_pages = audit_pdf_patterns(built, GLOBAL_POLICY_FORBIDDEN, "arXiv PDF")
        with tarfile.open(tar_path, "w:gz") as tf:
            tf.add(tdir / f"{STEM}.tex", arcname=f"{STEM}.tex")
            for frel in figs:
                tf.add(tdir / frel, arcname=frel)
    print(
        f"  [arXiv] {tar_path.relative_to(REPO)} "
        f"({tar_path.stat().st_size / 1024:.1f} KB, {a_pages} pp., {len(figs)} figs, {n_tables} tables, "
        f"{n_refs} refs, {len(abs_math)}/{len(abs_plain)}/1920 abs chars [math/plain], 0 non-ASCII, compile PASS)"
    )

    # 3. 1-Page Research Abstract PDF
    abs_out = SUB_DIR / f"{STEM}-1Page-Abstract.pdf"
    abs_tex = make_onepage_abstract_tex(tex, a_pages, len(figs), n_tables, n_refs)
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        tp = tdir / f"{STEM}-1Page-Abstract.tex"
        tp.write_text(abs_tex, encoding="utf-8")
        built = compile_tectonic(tp, tdir)
        shutil.copy2(built, abs_out)
    abs_pages = audit_pdf_patterns(abs_out, GLOBAL_POLICY_FORBIDDEN, "1-Page Abstract PDF")
    assert abs_pages == 1, f"1-page abstract spilled to {abs_pages} pages!"
    print(f"  [1-Page Abstract] {abs_out.relative_to(REPO)} (1 p., policy PASS)")

    # 4. Double-Blind Review PDF + .tex with anonymized vector figures & zero-leak scan
    blind_tex = make_blind_tex(tex)
    blind_pdf_out = SUB_DIR / f"{BLIND_STEM}.pdf"
    blind_tex_out = SUB_DIR / f"{BLIND_STEM}.tex"
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        bfig_dir = tdir / "figures"
        btmp_dir = tdir / "html_tmp"
        bmanifest = tdir / "blind_manifest.json"
        bfig_dir.mkdir(parents=True, exist_ok=True)
        # Render anonymized lossless vector PDFs directly via viz/figures_ecorouter.mjs --blind + viz/export.py
        js_runtime = shutil.which("bun") or shutil.which("node")
        assert js_runtime, "Neither bun nor node found in PATH!"
        proc = subprocess.run(
            [
                js_runtime,
                str(REPO / "viz/figures_ecorouter.mjs"),
                "--blind",
                "--outdir",
                str(bfig_dir),
                "--tmpdir",
                str(btmp_dir),
                "--manifest",
                str(bmanifest),
            ],
            cwd=str(REPO),
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print(proc.stdout[-1500:])
            print(proc.stderr[-1500:])
            raise RuntimeError("Blind figure HTML generation failed!")
        proc2 = subprocess.run(
            ["uv", "run", "--with", "playwright", "python", str(REPO / "viz/export.py"), str(bmanifest)],
            cwd=str(REPO),
            capture_output=True,
            text=True,
        )
        if proc2.returncode != 0:
            print(proc2.stdout[-1500:])
            print(proc2.stderr[-1500:])
            raise RuntimeError("Blind figure Playwright PDF export failed!")
        tp = tdir / f"{BLIND_STEM}.tex"
        tp.write_text(blind_tex, encoding="utf-8")
        built = compile_tectonic(tp, tdir)
        shutil.copy2(built, blind_pdf_out)
        shutil.copy2(tp, blind_tex_out)
    scrub_pdf_metadata(blind_pdf_out)
    n_bp = audit_pdf_patterns(blind_pdf_out, FORBIDDEN_BLIND_PATTERNS, "Double-Blind PDF")
    print(f"  [Double-Blind] {blind_pdf_out.relative_to(REPO)} ({n_bp} pp., 0 identity/figure/metadata leaks PASS)")
    print(f"\nARXIV MATH ABSTRACT ({len(abs_math)} / 1,920 chars) | PLAIN ({len(abs_plain)} / 1,920 chars):\n{abs_plain}")


if __name__ == "__main__":
    main()
