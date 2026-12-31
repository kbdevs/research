#!/usr/bin/env python3
"""Build self-contained submission packages for Paper #6 (Preemptive Prompting) into `submissions/`:

  1. Full Preprint PDF (`Palmer-2026-Preemptive-Prompting-Speculative-LLM-Serving.pdf`)
  2. arXiv `.tar.gz` bundle (`Palmer-2026-Preemptive-Prompting-Speculative-LLM-Serving-arXiv.tar.gz`)
     - Pure 7-bit ASCII `.tex` starting with guarded `\\pdfoutput=1`, standard pdfLaTeX
       preamble (`XCharter` + `tgheros` + `lmodern`, zero `fontspec`), neutral masthead,
       0 non-ASCII bytes, <=1,920-char math/plain abstract, 100% cited refs, all 5 vector
       `figures/*.pdf`, and verified live `tectonic` compilation prior to archiving.
  3. Strictly 1-Page Research Abstract PDF (`Palmer-2026-Preemptive-Prompting-Speculative-LLM-Serving-1Page-Abstract.pdf`)
  4. Double-Blind Review PDF & `.tex` (`preemptive-prompting-speculative-llm-serving-double-blind.{pdf,tex}`)
     - Redacts author name, email, affiliation (`EcoGPT Research`), product/system brand
       names (`EcoGPT`, `EcoRouter`), re-exports anonymized vector figures via
       `viz/figures_preemptive.mjs --blind`, scrubs PDF metadata, and passes an automated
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
PAPER_DIR = REPO / "papers/preemptive-prompter"
SUB_DIR = REPO / "submissions"
STEM = "Palmer-2026-Preemptive-Prompting-Speculative-LLM-Serving"
BLIND_STEM = "preemptive-prompting-speculative-llm-serving-double-blind"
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
    r"\bbos-[124]",
    r"\bHQ-\d{3,}\b",
    r"\bPR\s*#?\d{4,}\b",
    r"ecogpt-typing-sample",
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
        .replace(r"\sim", "~")
        .replace("{,}", ",")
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
        r"Machine Learning Systems \\& HCI \$\\cdot\$ Research Preprint",
        r"Preprint $\\cdot$ Working Paper",
        out,
    )
    assert "fontspec" not in out, "fontspec leaked into arXiv tex!"
    assert r"\pdfoutput=1" in out.splitlines()[0], "Missing \\pdfoutput=1 on line 1!"
    non_ascii = [ch for ch in out if ord(ch) > 127]
    assert not non_ascii, f"Non-ASCII chars in arXiv tex: {set(non_ascii)}"
    return out


def make_blind_tex(tex: str) -> str:
    """Redact all identifying author, email, affiliation, and product strings."""
    out = re.sub(r"\\hypersetup\{\n.*?\n\}\n", "", tex, flags=re.S)
    out = out.replace(
        r"\fancyhead[R]{\fontsize{8.2}{10}\selectfont\sffamily\color{mutedgray} Karsten Palmer}",
        r"\fancyhead[R]{\fontsize{8.2}{10}\selectfont\sffamily\color{mutedgray} Anonymous Submission}",
    )
    out = re.sub(
        r"Machine Learning Systems \\& HCI \$\\cdot\$ Research Preprint",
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
    # Anonymize companion self-citation cleanly
    out = out.replace(
        r"\bibitem{palmer2026ecorouter}" + "\n" + r"K.~Palmer." + "\n"
        + r"\newblock {EcoRouter}: Sub-30ms unified pre-turn routing, adaptive reasoning effort, and zero-{LLM} generative instant replies on partitioned {Blackwell} {GPUs}." + "\n"
        + r"\newblock \emph{EcoGPT Research Preprint}, 2026.",
        r"\bibitem{palmer2026ecorouter}" + "\n" + r"Anonymous Author(s)." + "\n"
        + r"\newblock Pre-turn small language model routing, adaptive reasoning effort, and zero-{LLM} generative instant replies on partitioned {Blackwell} {GPUs}." + "\n"
        + r"\newblock \emph{Anonymous Companion Preprint}, 2026.",
    )
    replacements = [
        ("EcoRouter", "PreTurnRouter"),
        ("EcoGPT Research", "Anonymous Research Group"),
        ("written permission from EcoGPT", "written permission from the authors' organization"),
        ("at EcoGPT on", "on our production assistant platform on"),
        ("EcoGPT's", "our platform's"),
        ("EcoGPT", "our assistant platform"),
        ("Karsten Palmer", "Anonymous Author"),
        ("K.~Palmer", "Anonymous Author"),
        ("palmer2026ecorouter", "anon2026preturnrouter"),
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
        r"\textbf{1.11M-Parameter \texttt{int16} On-Device Predictor (2.11~MiB):} Combines an incremental 512-unit character GRU (64c/32s stride, $O(1)$ per keystroke), greedy word-completion head ($\le 14$ chars), weight-tied 148.6K-parameter prior-reply attention encoder (\texttt{a96}, 160-char window), 56-unit event GRU, factorized \texttt{still/wait} head (\texttt{k11b}), and 257-parameter desktop mouse residual net. Executes in $\sim$0.07~ms/key native ($\sim$0.5~ms Web Worker) with cross-platform bit-parity $\le 5\times 10^{-5}$ across PyTorch, TypeScript, Swift, and Kotlin.",
        r"\textbf{Side-Effect-Isolated Server Lattice \& Deterministic Semantic Survival:} Strictly monotonic 4-stage state machine (\texttt{setup} $\to$ \texttt{answer} $\to$ \texttt{sent} $\mid$ \texttt{dropped}) holds DB writes, quotas, ads, and external tools (\texttt{heldTools}) behind atomic Send commit with a 64-token decode buffer and $60+10/\text{sent}$ fail-closed daily caps. Deterministic \texttt{same-meaning} verification refuses 20/20 adversarial pairs (preserving factorials, digit units, and 8 homographs) while expanding usable pre-Send lead time from 578 to 716~ms ($+138$~ms).",
        r"\textbf{Direct Cost-Weighted Episode Replay \& Six-Bug Leakage Taxonomy:} Two-stage training---Stage~1 BCE with 50\% masked-character dropout plus Stage~2 differentiable whole-message replay optimizing $J(\lambda)=\mathrm{WaitSaved}-\lambda\cdot\mathrm{ExtraGPUWork}$ over $\lambda\in[25,2000]$~ms/answer---beats flat-penalty \texttt{h10a} at every GPU budget (73 vs.\ 84~ms at $+77\%$; 37 vs.\ 43~ms at $+192\%$) and pause timers by $10.5\times$ (200 vs.\ 19~ms at 0.33 waste). We document and resolve 6 real leakage bugs (deleted-char oracle, click-induced \texttt{blur}, random splits, prefix drift, test tuning, survivorship bias).",
        r"\textbf{Fixed-Fleet Queueing Collapse, Load-Adaptive Control \& Scaling Saturation:} Across 5,484,238 empirical production turns on 22 GPUs, static aggressive speculation (\texttt{0.02/0.04}, $+92\%$ GPU) collapses fixed-fleet mean TTFT from 580 to 1,146~ms (vs.\ 195~ms elastically scaled). Our 7-knot server \texttt{early-bar} with a 700~ms circuit breaker achieves 345~ms p50 / 378~ms mean (30\% $<100$~ms) at $+16\%$ GPU with zero added hardware. Across 228,246 traces, 23.5k samples recover 95.7\% of 187.2k; a slice audit caught a natural no-\texttt{?} regression ($12$ vs.\ $2$, sign test $p=0.0129$), retaining \texttt{k11b}.",
        r"\textbf{Multi-Modal Intent Signals \& Honest Negative Results:} Learned mouse kinematics cuts click-sent wait 125$\to$90~ms ($+$7\% GPU) and 90$\to$54~ms (0.40 bar) at $+1\%$ fleet GPU, beating hand-crafted rules (84 vs.\ 103~ms); prior-reply \texttt{a96} slashes affirmative offer replies 84$\to$8~ms ($n=96$); voice-silence pre-STT saves 0.57~s (1.54$\to$0.97~s). Residual auditing ($n=2,839$) documents negative results for synthetic head fine-tuning (negative transfer on 9,133 real follow-ups), per-user habit tracking (hurt online), caret-elsewhere guards (2/793), and 600M LLM readers.",
        r"\textbf{Live Previews \& 100\% Web Production Deployment:} Controlled live previews ($n=24$/arm) cut mean TTFT 426$\to$188$\to$111~ms (median 406$\to$63~ms; $<100$~ms: 0/24$\to$14/24 [$p=8.13\times 10^{-6}$] $\to$18/24 [$p=3.68\times 10^{-8}$]), plus $-65$~ms direct-host routing and $-64$~ms CORS warming. Across a 100\% web rollout, fleet web p50 falls 597--619$\to$490--521~ms ($\sim$100~ms raw, $\sim$70~ms DiD vs.\ untreated mobile 592--638$\to$562--603~ms); stratified early turns ($\sim$25\%) achieve 235 vs.\ 579~ms p50 (p95 1,170 vs.\ 1,640~ms) with non-inferior errors (0.18\% vs.\ 0.23\%, Fisher $p=1.000$).",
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
\hypersetup{{pdftitle={{Preemptive Prompting: On-Device Keystroke and Cursor Prediction for Pre-Send Speculative Execution in Production LLM Serving - Research Abstract}},pdfauthor={{Karsten Palmer}},pdfkeywords={{speculative execution, LLM serving, time to first token, keystroke prediction, cursor kinematics, load-adaptive queueing, on-device GRU}}}}
\definecolor{{inkblack}}{{gray}}{{0.0}}
\definecolor{{mutedgray}}{{gray}}{{0.32}}
\definecolor{{rulegray}}{{gray}}{{0.75}}
\color{{inkblack}}
\setlength{{\parindent}}{{0pt}}
\setlength{{\parskip}}{{2.0pt}}
\linespread{{1.01}}
\pagestyle{{empty}}
\begin{{document}}
{{\sffamily\footnotesize\bfseries\color{{inkblack}} RESEARCH ABSTRACT \hfill \normalfont\color{{mutedgray}} cs.LG / cs.DC / cs.HC $\cdot$ December 2026}}\\[2pt]
{{\color{{rulegray}}\rule{{\textwidth}}{{0.6pt}}}}\\[4pt]
\begin{{center}}
  {{\fontsize{{12.8}}{{15.4}}\selectfont\bfseries Preemptive Prompting: On-Device Keystroke and Cursor Prediction for Pre-Send Speculative Execution in Production LLM Serving \par}}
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
{{\footnotesize\color{{mutedgray}}\textbf{{Keywords:}} speculative execution, LLM serving, time to first token, keystroke prediction, cursor kinematics, load-adaptive queueing, on-device GRU, semantic equivalence, pre-send execution\par}}
\vspace{{1.5pt}}
{{\color{{rulegray}}\rule{{\textwidth}}{{0.45pt}}}}\\[2.5pt]
{{\footnotesize\color{{mutedgray}}\textbf{{Full Manuscript:}} {n_pages} pages, {n_figs} vector figures, {n_tables} tables, {n_refs} references (LaTeX preprint). Pretraining uses WildChat-1M/4.8M (ODC-BY); reference code and weights are source-available under a non-commercial license.\par}}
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
        js_runtime = shutil.which("bun") or shutil.which("node")
        assert js_runtime, "Neither bun nor node found in PATH!"
        proc = subprocess.run(
            [
                js_runtime,
                str(REPO / "viz/figures_preemptive.mjs"),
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
