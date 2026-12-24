#!/usr/bin/env python3
"""Build self-contained submission packages for Paper #4 (V3) into `submissions/`:

  1. Full Preprint PDF (`Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection.pdf`)
  2. arXiv `.tar.gz` bundle (`Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection-arXiv.tar.gz`)
     - Pure 7-bit ASCII `.tex` starting with guarded `\\pdfoutput=1`, standard pdfLaTeX
       preamble (`XCharter` + `tgheros` + `lmodern`, zero `fontspec`), neutral masthead,
       0 non-ASCII bytes, <=1,920-char plain-text abstract, 43/43 cited refs, all 9 vector
       `figures/*.pdf`, and verified live `tectonic` compilation prior to archiving.
  3. Strictly 1-Page Research Abstract PDF (`Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection-1Page-Abstract.pdf`)
  4. Double-Blind Review PDF & `.tex` (`adversarial-style-transfer-ai-text-detection-double-blind.{pdf,tex}`)
     - Redacts author name, email, affiliation (`EcoGPT Research`), public
       release brand names (`EcoHuman-1`, `EcoSlop-9B`, `EcoGPT Humanizer`), public
       `huggingface.co/ecogpt/...` artifact URLs, and `karsten_live3` -> `author_live3`,
       scrubs PDF metadata, and passes an automated regex zero-leak audit over every page
       and metadata field.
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
PAPER_DIR = REPO / "papers/humanizer-detection-coevolution"
SUB_DIR = REPO / "submissions"
STEM = "Palmer-2026-Adversarial-Style-Transfer-and-AI-Text-Detection"
BLIND_STEM = "adversarial-style-transfer-ai-text-detection-double-blind"
TEX_SRC = PAPER_DIR / f"{STEM}.tex"
PDF_SRC = PAPER_DIR / f"{STEM}.pdf"

FORBIDDEN_BLIND_PATTERNS = [
    r"\bEcoGPT\b",
    r"\bEcoHuman\b",
    r"\bEcoSlop\b",
    r"ecogpt-comparison",
    r"\bPeak\s+Security\b",
    r"\bSequoia\b",
    r"\bKarsten\b",
    r"\bPalmer\b",
    r"\bNickita\b",
    r"\bKhylkouski\b",
    r"karstenpalmer",
    r"karsten-ml",
    r"nickitakhy",
    r"kbdevs",
    r"huggingface\.co/ecogpt",
]


def extract_plain_abstract(tex: str) -> str:
    m = re.search(
        r"\\begin\{center\}\\textbf\{\\normalsize Abstract\}\\end\{center\}.*?\{\\small\\linespread\{1\.08\}\\selectfont\s*(.*?)\\par\}",
        tex,
        re.S,
    )
    assert m, "Could not locate Abstract block in .tex"
    s = m.group(1).strip()
    s = re.sub(r"\\texttt\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\emph\{([^}]*)\}", r"\1", s)
    s = s.replace("---", " -- ").replace("--", "-").replace("~", " ").replace(r"\%", "%").replace(r"\_", "_").replace(r"\&", "&").replace(r"\#", "#").replace(r".\ ", ". ")
    s = re.sub(r"\$([^$]*)\$", r"\1", s)
    s = re.sub(r"\\times\b", "x", s).replace(r"\to", "->").replace(r"\le", "<=").replace("{,}", ",").replace(r"_{\mathrm{human}}", "_human")
    s = re.sub(r"(\d)x\s+10\^", r"\1x10^", s)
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
        r"Applied Machine Learning \\& NLP \$\\cdot\$ Research Preprint(?: \(V\d+\))?",
        r"Preprint $\\cdot$ Working Paper",
        out,
    )
    assert "fontspec" not in out, "fontspec leaked into arXiv tex!"
    assert r"\pdfoutput=1" in out.splitlines()[0], "Missing \\pdfoutput=1 on line 1!"
    non_ascii = [ch for ch in out if ord(ch) > 127]
    assert not non_ascii, f"Non-ASCII chars in arXiv tex: {set(non_ascii)}"
    return out


def make_blind_tex(tex: str) -> str:
    """Redact all identifying author, email, affiliation, and suite-name strings."""
    out = re.sub(r"\\hypersetup\{\n.*?\n\}\n", "", tex, flags=re.S)
    out = out.replace(
        r"\fancyhead[R]{\fontsize{8.2}{10}\selectfont\sffamily\color{mutedgray} Karsten Palmer}",
        r"\fancyhead[R]{\fontsize{8.2}{10}\selectfont\sffamily\color{mutedgray} Anonymous Submission}",
    )
    out = re.sub(
        r"Applied Machine Learning \\& NLP \$\\cdot\$ Research Preprint(?: \(V\d+\))?",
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
    out = out.replace(r"\texttt{karsten\_live3}", r"\texttt{author\_live3}")
    out = out.replace(r"EcoGPT Attribution License", r"Open-Weights Attribution License")
    out = out.replace(r"EcoGPT's live website", r"our live web interface")
    out = out.replace(r"EcoGPT's website", r"our hosted web interface")
    out = out.replace(r"via EcoGPT Instant mode as \texttt{EcoGPT Humanizer} and publicly released as \texttt{EcoHuman-1}", r"via our hosted \texttt{Instant} endpoint")
    out = out.replace(r", publicly released as \texttt{EcoHuman-1} and served", r", served")
    out = out.replace(r" / \texttt{EcoHuman-1}, listed on the leaderboard as \texttt{EcoGPT Humanizer}", r", listed as \texttt{[Anonymized System]}")
    out = out.replace(r" / \texttt{EcoHuman-1}, evaluated as \texttt{EcoGPT Humanizer}", r", evaluated as \texttt{[Anonymized System]}")
    out = out.replace(r"(\texttt{EcoGPT})$^{\star\dagger}$", r"(Ours)$^{\star\dagger}$")
    out = out.replace(r" / \texttt{EcoHuman-1}", r"")
    out = out.replace(r" (\texttt{EcoHuman-1})", r"")
    out = out.replace(r" / \texttt{EcoSlop-9B}", r"")
    out = out.replace(r" (\texttt{EcoSlop-9B},", r" (")
    out = out.replace(r" (\texttt{EcoSlop-9B})", r"")
    out = out.replace(r"publicly released as \texttt{EcoSlop-9B} under", r"publicly released under")
    out = out.replace(r"publicly released at 9B as \texttt{EcoSlop-9B} under", r"publicly released at 9B under")
    out = out.replace(r"as \texttt{EcoSlop-9B} (\url{https://huggingface.co/ecogpt/dualdet-v3-9b}) and \texttt{EcoHuman-1} (\url{https://huggingface.co/ecogpt/humanizer-v195b-nvfp4}", r"at \texttt{[anonymized detector URL]} and \texttt{[anonymized rewriter URL]} (")
    out = out.replace(r"2026-12-19-ecogpt-comparison", r"2026-12-19-external-comparison")
    out = out.replace(r"(EcoGPT Addition,", r"(December 2026 Addition,")
    out = re.sub(
        r"\\url\{https://huggingface\.co/ecogpt/[^}]+\}",
        r"\\texttt{[anonymized artifact URL]}",
        out,
    )
    non_ascii = [ch for ch in out if ord(ch) > 127]
    assert not non_ascii, f"Non-ASCII chars in double-blind tex: {set(non_ascii)}"
    return out


def make_onepage_abstract_tex(tex: str, n_pages: int, n_figs: int, n_refs: int) -> str:
    m = re.search(
        r"\\begin\{center\}\\textbf\{\\normalsize Abstract\}\\end\{center\}.*?\{\\small\\linespread\{1\.08\}\\selectfont\s*(.*?)\\par\}",
        tex,
        re.S,
    )
    assert m
    abs_tex = m.group(1).strip()
    highlights = [
        r"\textbf{Single-Pass ($K=1$) Fidelity--Stealth Frontier \& 11.0$\times$ Hallucination Drop:} Across 195 iterations, 106,093 valid live calls, and 59,822 quote-verified \texttt{gpt-4.1} audits, 122.6B dense \texttt{Mistral-Large-2411} (\texttt{v160a mp030}) matches \texttt{emulate.so} on Pangram~4.1 (96.3\%, 0 flags) and edges GPTZero~5.0b (81.5\% vs.\ 77.8\%) on Matched-27 while lifting facts +51.9~pp (96.3\% vs.\ 44.4\%, McNemar $p=1.2\times 10^{-4}$), cutting Matched-27 inventions $11.0\times$ (40.7\%$\to$3.7\%; \texttt{All-112} 8.0\%), and lifting All-4 Joint $3.4\times$ (63.0\% vs.\ 18.5\%, $p=4.9\times 10^{-4}$; exploratory 74.1\%); \texttt{v195b} clears 86.7\% strict live joint on unseen student drafts.",
        r"\textbf{Independent 24-Tool, 7-Detector External Audit (\texttt{HumanizerEval}, Dec 2026):} On StealthGPT Labs' SHA-256-committed 50-text benchmark (518w, 5 frontier source LLMs $\times$ 10 genres, 3 frontier judges), quantized \texttt{v195b-nvfp4} (\texttt{EcoHuman-1}) is the sole open-weights model, ranking \#4/24 overall (77.80), \#1 on quality among all 17 tools $>20\%$ bypass (75.00; \#1 readability 75.6, tied \#1 factual 98.0\%, 1.00$\times$ median length), sitting on the 4-point Pareto frontier while dominating 17/23 paid competitors, beating \texttt{Emulate} by +15.42 quality ($48/50$ wins, $p=2.3\times 10^{-12}$), and transferring zero-shot to Copyleaks (100\%) and Winston (98\%) while exposing an honest 44\% unseen Originality~5.0 gap.",
        r"\textbf{Active-Parameter Capacity Law, Short-Passage Trap \& Surgical Alignment:} Sparse MoEs (3B-active \texttt{Qwen4-35B-A3B}, 12B-active 110.5B \texttt{GLM-4.5-Air}) stall at 57.3--60.4\% \texttt{All-112} facts vs.\ 87.5\% for 122.6B dense (+27.1~pp), while 9B dense collapses $-87.0$~pp from short prose (90.0\%) to 303w multi-provider CGG (3.0\%). Four alignment pathologies---including DPO likelihood displacement injecting \texttt{[sic]} into 57/112 outputs despite 0/1,207 chosen brackets---are cured to 0/112 ($p=1.4\times 10^{-17}$).",
        r"\textbf{Commercial Detector Forensics:} Across 105,959 live calls, 89.0\% of GZ5 and 94.3\% of PG41 scores saturate in $[0,0.05)\cup(0.95,1]$ (replicated on \texttt{HumanizerEval}); $N=1$ causal probes ($p_{\mathrm{human}}$: 94.4\%$\to$0.0\% on post-2021 dates; 93.0\%$\to$0.0\% on 5-line \texttt{MEMO} headers) and an 11-genre audit (11.1\% vs.\ 95.8\%, Fisher $p=5.6\times 10^{-6}$) isolate GPTZero shortcuts absent from Pangram~4.1.",
        r"\textbf{Open Defensive Co-Evolution (\texttt{EcoSlop-9B}) vs.\ Paid Morph Prism ($n=257$):} Open-weights \texttt{DualDet-v3-9B} (EcoGPT Attribution License~v1.0 on Apache-2.0 \texttt{Qwen3.5-9B-Base}) hits 0.9470 GZ5 AUC ($n=33{,}127$; DeLong $p=6.6\times 10^{-109}$ vs.\ \texttt{v1-4B}), 99.4\% classroom recall@1\% FPR ($15.4\times$ lower ECE), and decisively beats paid Morph Prism on unseen humanized text (+0.1461 AUC: 0.9506 vs.\ 0.8046, $p=5.7\times 10^{-4}$; recall@5\% FPR 87.7\% vs.\ 56.1\%, $p=1.2\times 10^{-4}$) at $18.8\times$ lower batched latency (16.4 vs.\ 307.5~ms).",
        r"\textbf{Blackwell B300 Co-Location, Live Telemetry ($n=373$) \& Open Weights:} Selective NVFP4-PTQ ($2.87\times$, 79.64~GiB, 486~tok/s; $n=373$ live requests: 98.7\% single-pass, 1.02$\times$ length, 7.5~s p50) and FP8 W8A16 ($1.60\times$, 9.41~GB weights, 13.28~GB peak VRAM) co-locate both Hugging Face releases (\texttt{EcoHuman-1} + \texttt{EcoSlop-9B}) on one Blackwell B300 GPU.",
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
\hypersetup{{pdftitle={{Co-Evolution of Fidelity-Preserving Adversarial Style Transfer and Multi-Head AI Text Detection - Research Abstract}},pdfauthor={{Karsten Palmer}},pdfkeywords={{AI text detection, adversarial style transfer, preference optimization, likelihood displacement, GRPO, active-parameter scaling, detector forensics, mixed-precision quantization, NVFP4}}}}
\definecolor{{inkblack}}{{gray}}{{0.0}}
\definecolor{{mutedgray}}{{gray}}{{0.32}}
\definecolor{{rulegray}}{{gray}}{{0.75}}
\color{{inkblack}}
\setlength{{\parindent}}{{0pt}}
\setlength{{\parskip}}{{2.0pt}}
\linespread{{1.01}}
\pagestyle{{empty}}
\begin{{document}}
{{\sffamily\footnotesize\bfseries\color{{inkblack}} RESEARCH ABSTRACT (V3) \hfill \normalfont\color{{mutedgray}} cs.CL $\cdot$ December 2026}}\\[2pt]
{{\color{{rulegray}}\rule{{\textwidth}}{{0.6pt}}}}\\[4pt]
\begin{{center}}
  {{\fontsize{{12.8}}{{15.4}}\selectfont\bfseries Co-Evolution of Fidelity-Preserving Adversarial Style Transfer and Multi-Head AI Text Detection: Scaling Laws, Alignment Pathologies, Commercial Forensics, and Mixed-Precision Deployment \par}}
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
\begin{{itemize}}[leftmargin=1.35em,itemsep=1.3pt,topsep=1.0pt,parsep=0pt]
{bullets}
\end{{itemize}}
}}
\vspace{{1.5pt}}
{{\footnotesize\color{{mutedgray}}\textbf{{Keywords:}} AI text detection, adversarial style transfer, preference optimization, likelihood displacement, GRPO, active-parameter scaling, detector forensics, mixed-precision quantization, NVFP4\par}}
\vspace{{1.5pt}}
{{\color{{rulegray}}\rule{{\textwidth}}{{0.45pt}}}}\\[2.5pt]
{{\footnotesize\color{{mutedgray}}\textbf{{Full Manuscript:}} {n_pages} pages, {n_figs} figures, 12 tables, {n_refs} references (LaTeX preprint). All empirical estimates compile deterministically from frozen aggregate JSON outputs and reproducible analysis scripts.\par}}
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
    proc = subprocess.run([tectonic, "-X", "compile", str(tex_path), "--outdir", str(outdir)], cwd=str(outdir), capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout[-1500:])
        print(proc.stderr[-2500:])
        raise RuntimeError(f"tectonic compile failed on {tex_path}")
    return outdir / f"{tex_path.stem}.pdf"


def main() -> None:
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    tex = TEX_SRC.read_text(encoding="utf-8")
    abs_plain = extract_plain_abstract(tex)
    assert len(abs_plain) <= 1920, f"Abstract too long: {len(abs_plain)} > 1920"

    # 1. Full Preprint PDF
    full_out = SUB_DIR / f"{STEM}.pdf"
    shutil.copy2(PDF_SRC, full_out)
    doc = pymupdf.open(full_out)
    n_pages = len(doc)
    assert (doc.metadata or {}).get("title"), "Missing PDF title metadata"
    doc.close()
    print(f"  [Full PDF] {full_out.relative_to(REPO)} ({n_pages} pp., metadata PASS)")

    # 2. arXiv .tar.gz bundle (verified live compile inside temp extract dir!)
    arxiv_tex = make_arxiv_tex(tex)
    figs = sorted(set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", arxiv_tex)))
    bib = arxiv_tex[arxiv_tex.find(r"\section*{References}"):]
    n_refs = len(re.findall(r"^\\item\s", bib, re.M))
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
        adoc = pymupdf.open(built)
        a_pages = len(adoc)
        ftxt = "\n".join(pg.get_text("text") for pg in adoc)
        adoc.close()
        assert "[?]" not in ftxt and "??" not in ftxt, "Unresolved ref in arXiv PDF!"
        with tarfile.open(tar_path, "w:gz") as tf:
            tf.add(tdir / f"{STEM}.tex", arcname=f"{STEM}.tex")
            for frel in figs:
                tf.add(tdir / frel, arcname=frel)
    print(f"  [arXiv] {tar_path.relative_to(REPO)} ({tar_path.stat().st_size / 1024:.1f} KB, {a_pages} pp., {len(figs)} figs, {n_refs} refs, {len(abs_plain)}/1920 abs chars, 0 non-ASCII, compile PASS)")

    # 3. 1-Page Research Abstract PDF
    abs_out = SUB_DIR / f"{STEM}-1Page-Abstract.pdf"
    abs_tex = make_onepage_abstract_tex(tex, a_pages, len(figs), n_refs)
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        tp = tdir / f"{STEM}-1Page-Abstract.tex"
        tp.write_text(abs_tex, encoding="utf-8")
        built = compile_tectonic(tp, tdir)
        shutil.copy2(built, abs_out)
    odoc = pymupdf.open(abs_out)
    assert len(odoc) == 1, f"1-page abstract spilled to {len(odoc)} pages!"
    odoc.close()
    print(f"  [1-Page Abstract] {abs_out.relative_to(REPO)} (1 p., PASS)")

    # 4. Double-Blind Review PDF + .tex with automated zero-leak scan
    blind_tex = make_blind_tex(tex)
    blind_pdf_out = SUB_DIR / f"{BLIND_STEM}.pdf"
    blind_tex_out = SUB_DIR / f"{BLIND_STEM}.tex"
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        shutil.copytree(PAPER_DIR / "figures", tdir / "figures")
        tp = tdir / f"{BLIND_STEM}.tex"
        tp.write_text(blind_tex, encoding="utf-8")
        built = compile_tectonic(tp, tdir)
        shutil.copy2(built, blind_pdf_out)
        shutil.copy2(tp, blind_tex_out)
    scrub_pdf_metadata(blind_pdf_out)
    bdoc = pymupdf.open(blind_pdf_out)
    leaks = []
    meta_s = " ".join(str(v or "") for v in (bdoc.metadata or {}).values())
    for pat in FORBIDDEN_BLIND_PATTERNS:
        if re.search(pat, meta_s, flags=re.I):
            leaks.append(f"metadata [{pat}]: {meta_s}")
    for pno, pg in enumerate(bdoc, 1):
        txt = pg.get_text("text")
        for pat in FORBIDDEN_BLIND_PATTERNS:
            for m in re.finditer(pat, txt, flags=re.I):
                ctx = txt[max(0, m.start() - 25):min(len(txt), m.end() + 25)].replace("\n", " ")
                leaks.append(f"p.{pno} [{pat}]: ...{ctx}...")
    n_bp = len(bdoc)
    bdoc.close()
    if leaks:
        raise RuntimeError("Double-blind leak detected:\n" + "\n".join(leaks[:10]))
    print(f"  [Double-Blind] {blind_pdf_out.relative_to(REPO)} ({n_bp} pp., 0 identity/metadata/filename leaks PASS)")
    print(f"\nPLAIN ABSTRACT ({len(abs_plain)} / 1,920 chars):\n{abs_plain}")


if __name__ == "__main__":
    main()
