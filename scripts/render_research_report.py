#!/usr/bin/env python3
"""
Unified Real-LaTeX Research Report PDF Renderer (`tectonic` XeTeX engine).

Modeled directly on our empirical audit of 12 landmark published research reports
(DeepSeek-R1 2025, Google DeepMind Gemini 2023/2025, DeepMind Chinchilla 2022,
Meta Llama 3 2024, OpenAI GPT-4 2023, Anthropic Sleeper Agents 2024, USENIX
Security 2016/2017, NeurIPS 2017, and NBER Working Papers):

  - True LaTeX typesetting via `tectonic` (Knuth-Plass justification, ligatures,
    optical kerning, hyphenation, lossless vector `.pdf` figures).
  - Clean single-column Research Report geometry (US Letter, 0.92in top/bottom,
    0.95in left/right -> 6.6in measure, matching DeepMind Gemini & DeepSeek-R1).
  - Authentic OpenType academic serif typography bundled portably in Tectonic:
    `XCharter` (the exact body & bold heading face of Google DeepMind Gemini &
    Chinchilla) paired with `TeX Gyre Heros` sans for subtle masthead/headers
    and `Latin Modern Mono` for correspondence emails and URLs.
  - Crisp Page-1 masthead: hairline top rule, subtle report series & date header,
    16.5pt bold serif title, centered two-researcher author block with monospace
    emails, centered bold Abstract & Keywords framed by hairline rules, and a
    correspondence footer.
  - Interior pages: subtle 0.4pt running header (short title + authors) and page
    number footer.
  - Authentic `booktabs` tables (`\\toprule`/`\\midrule`/`\\bottomrule`, zero
    vertical rules, bold caption above table) using proportional `tabularx` for
    wide descriptive tables and `\\resizebox{\\textwidth}{!}` for dense 5+ column
    empirical tables so ZERO tables ever overflow the page margins.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List


RESEARCHERS = [
    {"name": "Karsten Palmer", "affiliation": "Peak Security", "email": "me@karstenpalmer.com"},
    {"name": "Nickita Khylkouski", "affiliation": "Peak Security", "email": "nickitakhy@gmail.com"},
]

CANONICAL_PAPER_STEMS: Dict[str, str] = {
    "soc2-type2-outcomes": "Palmer-Khylkouski-2026-SOC2-Type-II-Web-Security",
    "industry-web-vulnerabilities": "Khylkouski-Palmer-2026-Industry-Web-Security-Assessments",
    "drug-repurposing": "Palmer-Khylkouski-2026-Patient-Reviews-Drug-Repurposing",
}


def _pdf_meta_ascii(s: str) -> str:
    """Sanitize a string to clean 7-bit ASCII safe inside hyperref \\hypersetup{...}."""
    out = str(s)
    for src, dst in [
        ("\u2014", " -- "),
        ("\u2013", "-"),
        ("\u2212", "-"),
        ("\u2018", "'"),
        ("\u2019", "'"),
        ("\u201c", '"'),
        ("\u201d", '"'),
        ("\u00b7", " - "),
        ("\u2022", " - "),
        ("\u00a0", " "),
    ]:
        out = out.replace(src, dst)
    out = out.encode("ascii", "ignore").decode("ascii")
    out = re.sub(r"\s+", " ", out).strip()
    for ch in ("\\", "{", "}", "#", "%", "&", "$", "_", "^", "~"):
        out = out.replace(ch, "")
    return out


def tex_escape(s: str, *, allow_slash_breaks: bool = True) -> str:
    """Escape plain Unicode prose/table strings cleanly for XeLaTeX (`tectonic`)."""
    out = str(s)

    # 1. Extract URLs into placeholders so escaping & slash breaks never corrupt URLs
    urls: List[str] = []

    def _stash_url(m: re.Match[str]) -> str:
        raw_url = m.group(1)
        # Strip trailing sentence period/comma/paren if accidentally captured
        trail = ""
        while raw_url and raw_url[-1] in ".,;)":
            trail = raw_url[-1] + trail
            raw_url = raw_url[:-1]
        idx = len(urls)
        urls.append(raw_url)
        return f"@@URL{idx}@@{trail}"

    out = re.sub(r"(https?://[^\s]+)", _stash_url, out)

    # 1b. Stash matched markdown inline-code spans `...` (never double-backticks)
    codes: List[str] = []

    def _stash_code(m: re.Match[str]) -> str:
        idx = len(codes)
        codes.append(m.group(1))
        return f"@@CODE{idx}@@"

    out = re.sub(r"(?<!`)`([^`\n]+)`(?!`)", _stash_code, out)

    # 2. Convert matched straight double quotes "..." into proper LaTeX ``...''
    out = re.sub(r'"([^"\n]+)"', lambda m: "``" + m.group(1) + "''", out)

    # 3. Escape LaTeX specials
    repl_pre = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    for a, b in repl_pre:
        out = out.replace(a, b)

    # 4. Clean inline mathematical notation & inequalities before `<`/`>` substitution
    out = re.sub(r"\bn\\_eff\b", lambda _: r"$n_{\mathrm{eff}}$", out)
    out = re.sub(r"\bp\\_0\b", lambda _: r"$p_0$", out)
    out = re.sub(r"\bp\\_1\b", lambda _: r"$p_1$", out)
    out = re.sub(r"\bn\\_0\b", lambda _: r"$n_0$", out)
    out = re.sub(r"\bn\\_1\b", lambda _: r"$n_1$", out)
    out = re.sub(r"\bk\\_0\b", lambda _: r"$k_0$", out)
    out = re.sub(r"\bk\\_1\b", lambda _: r"$k_1$", out)
    out = re.sub(r"\bk\s*>=\s*(\d+)\b", lambda m: rf"$k \ge {m.group(1)}$", out)
    out = re.sub(r"\bn\s*>=\s*(\d+)\b", lambda m: rf"$n \ge {m.group(1)}$", out)
    out = re.sub(r"\bk\s*≥\s*(\d+)\b", lambda m: rf"$k \ge {m.group(1)}$", out)
    out = re.sub(r"\bn\s*≥\s*(\d+)\b", lambda m: rf"$n \ge {m.group(1)}$", out)
    out = re.sub(r"(?<=[\[\(\s])-(\d+(?:\.\d+)?)", lambda m: rf"$-${m.group(1)}", out)
    out = out.replace(">=", r"$\ge$").replace("<=", r"$\le$")
    # Allow clean line breaks after remaining literal underscores (e.g. filenames)
    out = out.replace(r"\_", r"\_\allowbreak{}")

    # 5. Convert math/typographic Unicode symbols to proper LaTeX commands
    # First convert ANY Unicode superscript run (e.g. ⁻²⁶, ⁻¹⁰⁶, ²) before individual replacements
    _sup_map = str.maketrans("⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹", "-+0123456789")
    out = re.sub(
        r"χ²",
        lambda _: r"$\chi^2$",
        out,
    )
    out = re.sub(
        r"([⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]+)",
        lambda m: f"$^{{{m.group(1).translate(_sup_map)}}}$",
        out,
    )
    repl_uni = [
        ("→", r"$\rightarrow$"),
        ("↔", r"$\leftrightarrow$"),
        ("≥", r"$\ge$"),
        ("≤", r"$\le$"),
        ("×", r"$\times$"),
        ("−", r"$-$"),
        ("±", r"$\pm$"),
        ("·", r"$\cdot$"),
        ("∩", r"$\cap$"),
        ("Δ", r"$\Delta$"),
        ("ρ", r"$\rho$"),
        ("κ", r"$\kappa$"),
        ("β", r"$\beta$"),
        ("μ", r"$\mu$"),
        ("σ", r"$\sigma$"),
        ("α", r"$\alpha$"),
        ("—", "---"),
        ("–", "--"),
        ("’", "'"),
        ("‘", "`"),
        ("“", "``"),
        ("”", "''"),
        ("\u00a0", " "),
        ("<", r"$<$"),
        (">", r"$>$"),
        # Pure 7-bit ASCII LaTeX diacritics so paper.tex compiles cleanly in both pdfLaTeX (arXiv) and XeTeX
        ("é", r"\'e"),
        ("è", r"\`e"),
        ("ê", r"\^e"),
        ("ë", r"\"e"),
        ("á", r"\'a"),
        ("à", r"\`a"),
        ("â", r"\^a"),
        ("ä", r"\"a"),
        ("ó", r"\'o"),
        ("ò", r"\`o"),
        ("ô", r"\^o"),
        ("ö", r"\"o"),
        ("ú", r"\'u"),
        ("ù", r"\`u"),
        ("û", r"\^u"),
        ("ü", r"\"u"),
        ("í", r"\'i"),
        ("ï", r"\"i"),
        ("ñ", r"\~n"),
        ("ç", r"\c{c}"),
        ("Ç", r"\c{C}"),
        ("ń", r"\'n"),
        ("ć", r"\'c"),
        ("ł", r"\l{}"),
        ("ø", r"\o{}"),
        ("ß", r"\ss{}"),
        ("É", r"\'E"),
        ("Ä", r"\"A"),
        ("Ö", r"\"O"),
        ("Ü", r"\"U"),
    ]
    for a, b in repl_uni:
        out = out.replace(a, b)

    # 6. Allow clean line wrapping after slashes in prose compounds (e.g. High/Critical)
    if allow_slash_breaks:
        out = re.sub(r"([A-Za-z]{2,})/([A-Za-z]{2,})", lambda m: m.group(1) + r"/\allowbreak " + m.group(2), out)

    # 7. Restore stashed inline code spans cleanly as \texttt{...}
    for idx, raw_code in enumerate(codes):
        c_esc = raw_code
        for a, b in repl_pre:
            c_esc = c_esc.replace(a, b)
        c_esc = (
            c_esc.replace("->", r" $\rightarrow$ ")
            .replace("→", r" $\rightarrow$ ")
            .replace("×", r"$\times$")
            .replace(">=", r"$\ge$")
            .replace("<=", r"$\le$")
            .replace("≥", r"$\ge$")
            .replace("≤", r"$\le$")
            .replace("−", r"$-$")
            .replace("<", r"$<$")
            .replace(">", r"$>$")
            .replace(r"\_", r"\_\allowbreak{}")
        )
        out = out.replace(f"@@CODE{idx}@@", rf"\texttt{{\small {c_esc}}}")

    # 8. Restore stashed URLs inside \url{...}
    for idx, raw_url in enumerate(urls):
        out = out.replace(f"@@URL{idx}@@", rf"\url{{{raw_url}}}")

    return out


def _is_numeric_col(rows: List[List[str]], col_idx: int) -> bool:
    """Return True if column values are predominantly numeric / statistical intervals."""
    if col_idx == 0:
        return False
    non_empty = [str(r[col_idx]).strip() for r in rows if col_idx < len(r) and str(r[col_idx]).strip()]
    if not non_empty:
        return False
    num_pat = re.compile(
        r"^(?:[+\-−±~<>≤≥$]|\[|\d|—|--|N/A|None$|p\s*[=<>]|0\.\d|1\.\d|10\^)"
    )
    hits = sum(1 for v in non_empty if num_pat.match(v))
    return hits / len(non_empty) >= 0.6


def anonymize_text(s: str) -> str:
    """Redact author, organization, and repository identifiers for double-blind review."""
    out = str(s)
    # Redact CRediT division-of-labor sentences cleanly in double-blind mode
    out = re.sub(
        r"Author contributions\s*\(CRediT\):.*?(?=\n|$)",
        "Author contributions (CRediT): Redacted for double-blind review; full contributor roles will be disclosed upon acceptance.",
        out,
    )
    repls = [
        (r"\bKarsten Palmer\b", "Author A"),
        (r"\bNickita Khylkouski\b", "Author B"),
        (r"me@karstenpalmer\.com", "author-a@anonymous.invalid"),
        (r"nickitakhy@gmail\.com", "author-b@anonymous.invalid"),
        (r"\bSequoia High School\b", "the authors' institution"),
        (r"\bSequoia\b", "the institution"),
        (r"\bPeakSecurityResearchBot/[0-9.]+\b", "ResearchCrawler/1.0"),
        (r"\bPeak Security Research\b", "the research team"),
        (r"\bPeak Security assessment reports\b", "commercial security assessment reports"),
        (r"\bPeak Security assessment cohorts\b", "commercial security assessment cohorts"),
        (r"\barchived Peak Cloud reports\b", "archived assessment reports"),
        (r"\bPeak Cloud report archive\b", "assessment report archive"),
        (r"\bPeak Cloud reports\b", "archived assessment reports"),
        (r"\bPeak Cloud exports\b", "internal assessment exports"),
        (r"\bPeak Cloud\b", "the assessment archive"),
        (r"\bPeak snapshots\b", "internal operational snapshots"),
        (r"\bPeak bounty entries\b", "recorded bounty entries"),
        (r"\bPeak Security\b", "the assessment organization"),
        (r"\bPeak['’]s\b", "the assessment organization's"),
        (r"\bPeak\b", "the assessment organization"),
        (r"papers/[a-z0-9\-]+/[a-zA-Z0-9_./\-]+", "the supplementary artifact archive"),
        (r"viz/figures_[a-z0-9_]+\.mjs", "the figure generation script"),
        (r"scripts/[a-zA-Z0-9_.\-]+\.py", "the build script"),
        (r"\b(?:run_v2_flagship_analysis|run_v4_corrective_audit|paired_sector_audit|reviewer_sensitivity|enrich_v2_telemetry|build_cohort_and_crawl)\.py\b", "the canonical analysis script"),
        (r"\b(?:v2_canonical_results|v4_canonical_results|study_results_final|paired_sector_results|reviewer_sensitivity|peak_calibration_results|embedding_landscape_results)\.json\b", "the canonical aggregate JSON"),
        (r"\bdrug-repurposing-salutovigilance\b", "a companion corpus-wide study"),
        (r"\bv3_01_canonical_corpus_and_scoring\.py\b", "the companion deduplication script"),
        (r"\bpeer-review-log\.md\b", "the supplementary audit log"),
        (r"https?://github\.com/kbdevs/research(?:-papers)?", "the anonymous artifact repository"),
        (r"kbdevs/research(?:-papers)?", "the anonymous artifact repository"),
    ]
    for pat, rep in repls:
        out = re.sub(pat, rep, out)
    # Fix sentence-start capitalization after replacing "Peak ..." at start of a sentence or string
    out = re.sub(r"(^|[.?!]\s+)the assessment organization", lambda m: m.group(1) + "The assessment organization", out)
    out = re.sub(r"(^|[.?!]\s+)the research team", lambda m: m.group(1) + "The research team", out)
    # Collapse accidental duplicated words
    out = re.sub(r"\brecorded\s+recorded\b", "recorded", out)
    out = re.sub(r"\barchived\s+archived\b", "archived", out)
    return out


def render_research_report_tex(
    paper: Dict[str, Any],
    paper_root: Path,
    report_series: str = "Peak Security Research · Technical Report",
    *,
    for_arxiv: bool = False,
    anonymous: bool = False,
    for_medrxiv: bool = False,
    fig_override: Dict[str, str] | None = None,
) -> str:
    def prep(s: str) -> str:
        return anonymize_text(s) if anonymous else str(s)

    title = prep(paper["title"])
    short_title = prep(
        paper.get("short_title") or (
            paper["title"] if len(paper["title"]) <= 68 else paper["title"][:65].rsplit(" ", 1)[0] + "..."
        )
    )
    date_str = paper.get("date", "December 2026")
    date_clean = date_str.split("·")[0].strip() if "·" in date_str else date_str

    if anonymous:
        author_line = r"\begin{tabular}{c}\textbf{Anonymous Author(s)}\end{tabular}"
        affil = "Submission for Double-Blind Review"
        header_authors = "Anonymous Submission"
        series_lbl = "Double-Blind Review Submission"
        corresp_footer = "Anonymous review copy --- author and organizational identifiers redacted."
    else:
        authors = paper.get("authors") or RESEARCHERS
        author_blocks = []
        for a in authors:
            nm = tex_escape(a["name"], allow_slash_breaks=False)
            em = a.get("email", "")
            if em:
                author_blocks.append(
                    rf"\begin{{tabular}}{{c}}\textbf{{{nm}}} \\[-1pt] {{\small\texttt{{{tex_escape(em, allow_slash_breaks=False)}}}}}\end{{tabular}}"
                )
            else:
                author_blocks.append(rf"\begin{{tabular}}{{c}}\textbf{{{nm}}}\end{{tabular}}")
        author_line = r" \hspace{2.6em} ".join(author_blocks)
        unique_affils: List[str] = []
        for a in authors:
            af = a.get("affiliation", "").strip()
            if af and af not in unique_affils:
                unique_affils.append(af)
        affil_raw = " ; ".join(unique_affils) if unique_affils else "Peak Security"
        affil = tex_escape(affil_raw, allow_slash_breaks=False)
        surnames = [tex_escape(a["name"].split()[-1], allow_slash_breaks=False) for a in authors if a.get("name")]
        header_authors = r" \& ".join(surnames) if surnames else r"Palmer \& Khylkouski"
        if for_medrxiv:
            series_lbl = "Preprint --- Not Certified by Peer Review"
        elif for_arxiv:
            series_lbl = tex_escape("Preprint · Working Paper", allow_slash_breaks=False)
        else:
            series_lbl = tex_escape(report_series, allow_slash_breaks=False)
        corresp_emails = ", ".join(a["email"] for a in authors if a.get("email"))
        corresp_footer = rf"Correspondence: \texttt{{{tex_escape(corresp_emails, allow_slash_breaks=False)}}}"

    preamble_top: List[str] = []
    if for_arxiv:
        preamble_top.extend([
            r"\ifx\XeTeXrevision\undefined\ifx\directlua\undefined\pdfoutput=1\fi\fi",
            r"\documentclass[11pt,letterpaper]{article}",
            r"\usepackage[top=0.92in,bottom=0.92in,left=0.95in,right=0.95in,headheight=14pt,headsep=16pt,footskip=24pt]{geometry}",
            r"\usepackage[T1]{fontenc}",
            r"\usepackage[utf8]{inputenc}",
            r"\usepackage{lmodern}",
            r"\usepackage{XCharter}",
            r"\usepackage[scale=0.88]{tgheros}",
        ])
    else:
        preamble_top.extend([
            r"\documentclass[11pt,letterpaper]{article}",
            r"\usepackage[top=0.92in,bottom=0.92in,left=0.95in,right=0.95in,headheight=14pt,headsep=16pt,footskip=24pt]{geometry}",
            r"\usepackage{iftex}",
            r"\ifPDFTeX",
            r"  \usepackage[T1]{fontenc}",
            r"  \usepackage[utf8]{inputenc}",
            r"  \usepackage{lmodern}",
            r"  \usepackage{XCharter}",
            r"  \usepackage[scale=0.88]{tgheros}",
            r"\else",
            r"  \usepackage{fontspec}",
            r"  \setmainfont{XCharter-Roman.otf}[",
            r"    BoldFont = XCharter-Bold.otf,",
            r"    ItalicFont = XCharter-Italic.otf,",
            r"    BoldItalicFont = XCharter-BoldItalic.otf,",
            r"  ]",
            r"  \setsansfont{texgyreheros-regular.otf}[",
            r"    Scale = 0.88,",
            r"    BoldFont = texgyreheros-bold.otf,",
            r"    ItalicFont = texgyreheros-italic.otf,",
            r"  ]",
            r"  \setmonofont{lmmono10-regular.otf}[Scale = 0.88]",
            r"\fi",
        ])
    if for_medrxiv:
        preamble_top.append(r"\usepackage{lineno}")

    lines: List[str] = preamble_top + [
        r"\usepackage{microtype}",
        r"\usepackage{amsmath,amssymb}",
        r"\usepackage{graphicx}",
        r"\usepackage{booktabs}",
        r"\usepackage{tabularx}",
        r"\usepackage{array}",
        r"\usepackage{xcolor}",
        r"\usepackage{caption}",
        r"\usepackage{fancyhdr}",
        r"\usepackage{titlesec}",
        r"\usepackage{enumitem}",
        r"\usepackage{float}",
        r"\usepackage[colorlinks=true,linkcolor=inkblack,citecolor=inkblack,urlcolor=mutedgray]{hyperref}",
        r"\usepackage{xurl}",
    ] + (
        [
            rf"\hypersetup{{pdftitle={{{_pdf_meta_ascii(title)}}},pdfauthor={{{_pdf_meta_ascii(', '.join(a['name'] for a in (paper.get('authors') or RESEARCHERS)))}}},pdfkeywords={{{_pdf_meta_ascii(', '.join(paper.get('keywords', [])))}}}}}"
        ]
        if not anonymous
        else []
    ) + [
        r"",
        r"% Strict black & greyscale document typography (embedded figures retain full color)",
        r"\definecolor{inkblack}{gray}{0.0}",
        r"\definecolor{mutedgray}{gray}{0.32}",
        r"\definecolor{rulegray}{gray}{0.76}",
        r"",
        r"\color{inkblack}",
        r"\linespread{1.09}",
        r"\setlength{\parskip}{4.5pt}",
        r"\setlength{\parindent}{0pt}",
        r"\setlength{\emergencystretch}{1.8em}",
        r"\clubpenalty=10000",
        r"\widowpenalty=10000",
        r"\displaywidowpenalty=10000",
        r"",
        r"% Section typography (crisp numbered bold serif, zero web boxes)",
        r"\titleformat{\section}{\large\bfseries\color{inkblack}}{\thesection.}{0.55em}{}",
        r"\titlespacing*{\section}{0pt}{14pt plus 3pt minus 2pt}{5pt plus 1pt}",
        r"\titleformat{\subsection}{\normalsize\bfseries\color{inkblack}}{\thesubsection}{0.55em}{}",
        r"\titlespacing*{\subsection}{0pt}{10pt plus 2pt minus 1pt}{3pt plus 1pt}",
        r"",
        r"% Captions: crisp 9pt serif with bold label",
        r"\captionsetup{font={small},labelfont={bf},textfont={normalfont},skip=6pt,justification=justified,singlelinecheck=false}",
        r"\captionsetup[table]{position=top,skip=5pt}",
        r"\captionsetup[figure]{position=bottom,skip=6pt}",
        r"",
        r"% Running header and footer (pure greyscale)",
        r"\pagestyle{fancy}",
        r"\fancyhf{}",
        rf"\fancyhead[L]{{\fontsize{{8.2}}{{10}}\selectfont\sffamily\color{{mutedgray}} {tex_escape(short_title, allow_slash_breaks=False)}}}",
        rf"\fancyhead[R]{{\fontsize{{8.2}}{{10}}\selectfont\sffamily\color{{mutedgray}} {header_authors}}}",
        r"\fancyfoot[C]{\fontsize{8.8}{10}\selectfont\color{mutedgray}\thepage}",
        r"\renewcommand{\headrulewidth}{0.4pt}",
        r"\renewcommand{\footrulewidth}{0.4pt}",
        r"\renewcommand{\headrule}{\hbox to\headwidth{\color{rulegray}\leaders\hrule height \headrulewidth\hfill}}",
        r"\renewcommand{\footrule}{\hbox to\headwidth{\color{rulegray}\leaders\hrule height \footrulewidth\hfill}}",
        r"",
        r"% First-page masthead style (monochrome series header + correspondence footer)",
        r"\fancypagestyle{firstpage}{",
        r"  \fancyhf{}",
        rf"  \fancyhead[L]{{\fontsize{{8.4}}{{10}}\selectfont\sffamily\bfseries\color{{inkblack}} {series_lbl}}}",
        rf"  \fancyhead[R]{{\fontsize{{8.4}}{{10}}\selectfont\sffamily\color{{mutedgray}} {tex_escape(date_clean, allow_slash_breaks=False)}}}",
        rf"  \fancyfoot[L]{{\fontsize{{7.8}}{{10}}\selectfont\color{{mutedgray}} {corresp_footer}}}",
        r"  \fancyfoot[R]{\fontsize{8.5}{10}\selectfont\color{mutedgray} 1}",
        r"  \renewcommand{\headrulewidth}{0.6pt}",
        r"  \renewcommand{\footrulewidth}{0.4pt}",
        r"}",
        r"",
        r"\begin{document}",
        r"\thispagestyle{firstpage}",
    ] + ([r"\linenumbers"] if for_medrxiv else []) + [
        r"",
        r"% --- TITLE & AUTHOR BLOCK ---",
        r"\vspace*{4pt}",
        r"\begin{center}",
        rf"  {{\fontsize{{16.5}}{{20.5}}\selectfont\bfseries\color{{inkblack}} {tex_escape(title, allow_slash_breaks=False)} \par}}",
        r"  \vspace{11pt}",
        rf"  {author_line} \par",
        r"  \vspace{5pt}",
        rf"  {{\small\itshape\color{{mutedgray}} {affil} \par}}",
        r"\end{center}",
        r"\vspace{5pt}",
        r"",
        r"% --- ABSTRACT BLOCK (DeepMind Gemini / DeepSeek-R1 style) ---",
        r"\noindent{\color{rulegray}\rule{\textwidth}{0.5pt}}\par",
        r"\vspace{-2pt}",
        r"\begin{center}\textbf{\normalsize Abstract}\end{center}",
        r"\vspace{-4pt}",
        r"{\small\linespread{1.08}\selectfont",
        tex_escape(prep(paper["abstract"])),
        r"\par}",
        r"\vspace{4pt}",
        rf"{{\footnotesize\color{{mutedgray}}\textbf{{Keywords:}} {tex_escape(', '.join(paper.get('keywords', [])), allow_slash_breaks=False)}\par}}",
        r"\vspace{3pt}",
        r"\noindent{\color{rulegray}\rule{\textwidth}{0.5pt}}\par",
        r"\vspace{8pt}",
        r"",
    ]

    def resolve_fig_path(src: str) -> str:
        # Prefer lossless vector PDF sibling whenever it exists
        pdf_cand = src[:-4] + ".pdf" if src.lower().endswith(".png") else src
        if fig_override and pdf_cand in fig_override:
            return fig_override[pdf_cand]
        if fig_override and src in fig_override:
            return fig_override[src]
        if (paper_root / pdf_cand).exists():
            return pdf_cand
        return src

    def emit_table(tbl: Dict[str, Any]) -> None:
        headers = [prep(h) for h in tbl["headers"]]
        rows = [[prep(c) for c in r] for r in tbl["rows"]]
        ncols = len(headers)
        max_lens = [
            max([len(str(headers[c]))] + [len(str(r[c])) for r in rows if c < len(r)])
            for c in range(ncols)
        ]
        sum_max = sum(max_lens)
        aligns = ["r" if _is_numeric_col(rows, c) else "l" for c in range(ncols)]

        # Strip redundant "Table N. " prefix because LaTeX \caption adds "Table N:" automatically
        cap_raw = re.sub(r"^Table\s+\d+\.\s*", "", prep(tbl["caption"])).strip()
        lines.append(r"\begin{table}[htbp]")
        lines.append(r"\centering")
        lines.append(rf"\caption{{{tex_escape(cap_raw)}}}")
        lines.append(r"\footnotesize")
        lines.append(r"\renewcommand{\arraystretch}{1.20}")

        if ncols <= 4 and sum_max > 88:
            # Proportional wrapping tabularx so descriptive 3-4 column tables sit 100% flush inside \textwidth
            x_cols = [c for c in range(ncols) if max_lens[c] >= 30]
            if not x_cols:
                x_cols = [ncols - 1]
            total_x_len = sum(max_lens[c] for c in x_cols)
            n_x = len(x_cols)
            col_specs = []
            for c in range(ncols):
                if c in x_cols:
                    weight = n_x * max_lens[c] / total_x_len
                    col_specs.append(rf">{{\hsize={weight:.2f}\hsize\raggedright\arraybackslash}}X")
                else:
                    col_specs.append(aligns[c])
            spec_str = "".join(col_specs)
            lines.append(rf"\begin{{tabularx}}{{\textwidth}}{{@{{}}{spec_str}@{{}}}}")
            lines.append(r"\toprule")
            lines.append(" & ".join(rf"\textbf{{{tex_escape(h, allow_slash_breaks=False)}}}" for h in headers) + r" \\")
            lines.append(r"\midrule")
            for row in rows:
                lines.append(" & ".join(tex_escape(c) for c in row) + r" \\")
            lines.append(r"\bottomrule")
            lines.append(r"\end{tabularx}")
        else:
            use_resize = ncols >= 5 or sum_max > 88
            spec_str = "".join(aligns)
            if use_resize:
                lines.append(r"\resizebox{\textwidth}{!}{%")
            lines.append(rf"\begin{{tabular}}{{@{{}}{spec_str}@{{}}}}")
            lines.append(r"\toprule")
            lines.append(" & ".join(rf"\textbf{{{tex_escape(h, allow_slash_breaks=False)}}}" for h in headers) + r" \\")
            lines.append(r"\midrule")
            for row in rows:
                lines.append(" & ".join(tex_escape(c, allow_slash_breaks=False) for c in row) + r" \\")
            lines.append(r"\bottomrule")
            lines.append(r"\end{tabular}")
            if use_resize:
                lines.append(r"}")

        lines.append(r"\end{table}")
        lines.append("")

    def emit_figure(fig: Dict[str, Any]) -> None:
        fsrc = resolve_fig_path(fig["src"])
        cap_raw = re.sub(r"^Figure\s+\d+\.\s*", "", prep(fig["caption"])).strip()
        lines.append(r"\begin{figure}[htbp]")
        lines.append(r"\centering")
        lines.append(rf"\includegraphics[width=\textwidth,height=0.72\textheight,keepaspectratio]{{{fsrc}}}")
        lines.append(rf"\caption{{{tex_escape(cap_raw)}}}")
        lines.append(r"\end{figure}")
        lines.append("")

    def emit_section(sec: Dict[str, Any], depth: int = 1, is_appendix: bool = False) -> None:
        heading = prep(sec["heading"])
        cmd = r"\section" if depth == 1 else r"\subsection"
        if is_appendix and depth == 1:
            heading_clean = re.sub(r"^Appendix\s+[A-Z]\.\s*", "", heading).strip()
            lines.append(rf"{cmd}{{{tex_escape(heading_clean, allow_slash_breaks=False)}}}")
        else:
            lines.append(rf"{cmd}{{{tex_escape(heading, allow_slash_breaks=False)}}}")
        for p in sec.get("paragraphs", []):
            if anonymous and str(p).lstrip().startswith("Version history"):
                continue
            lines.append(tex_escape(prep(p)))
            lines.append("")
        if sec.get("bullets"):
            lines.append(r"\begin{itemize}[leftmargin=1.5em,itemsep=2pt,topsep=3pt]")
            for b in sec["bullets"]:
                lines.append(rf"  \item {tex_escape(prep(b))}")
            lines.append(r"\end{itemize}")
            lines.append("")
        for fig in sec.get("figures", []):
            emit_figure(fig)
        for tbl in sec.get("tables", []):
            emit_table(tbl)
        for sub in sec.get("subsections", []):
            emit_section(sub, depth=depth + 1, is_appendix=is_appendix)

    for sec in paper.get("sections", []):
        emit_section(sec, depth=1, is_appendix=False)

    # References (authentic numbered hanging-indent academic bibliography)
    refs = paper.get("references", [])
    if refs:
        lines.append(r"\section*{References}")
        lines.append(r"\addcontentsline{toc}{section}{References}")
        lines.append(r"{\small\linespread{1.06}\selectfont")
        lines.append(r"\begin{enumerate}[label={[\arabic*]},leftmargin=2.2em,itemsep=3pt,topsep=4pt]")
        for r in refs:
            lines.append(rf"  \item {tex_escape(r['text'])}")
        lines.append(r"\end{enumerate}")
        lines.append(r"}")
        lines.append("")

    # Appendices
    apps = paper.get("appendices", [])
    if apps:
        lines.append(r"\clearpage")
        lines.append(r"\appendix")
        lines.append(r"\renewcommand{\thesection}{Appendix \Alph{section}}")
        lines.append(r"\titleformat{\section}{\large\bfseries\color{inkblack}}{\thesection.}{0.55em}{}")
        for app in apps:
            emit_section(app, depth=1, is_appendix=True)

    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n"


def compile_paper_pdf(
    paper_root: Path,
    report_series: str = "Peak Security · Research Preprint",
    enforce_two_researchers: bool = False,
    output_stem: str | None = None,
) -> Path:
    pjson = paper_root / "paper.json"
    paper = json.loads(pjson.read_text(encoding="utf-8"))
    if enforce_two_researchers:
        paper["authors"] = list(RESEARCHERS)
        pjson.write_text(json.dumps(paper, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    stem = output_stem or CANONICAL_PAPER_STEMS.get(paper_root.name, "paper")
    tex_src = render_research_report_tex(paper, paper_root, report_series=report_series)
    tex_path = paper_root / f"{stem}.tex"
    tex_path.write_text(tex_src, encoding="utf-8")

    tectonic_bin = shutil.which("tectonic") or "/opt/homebrew/bin/tectonic"
    proc = subprocess.run(
        [tectonic_bin, "-X", "compile", str(tex_path), "--outdir", str(paper_root)],
        cwd=str(paper_root),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print("TECTONIC STDOUT:\n", proc.stdout[-1500:])
        print("TECTONIC STDERR:\n", proc.stderr[-2500:])
        raise RuntimeError(f"tectonic failed on {tex_path} (exit {proc.returncode})")

    pdf_path = paper_root / f"{stem}.pdf"
    if not pdf_path.exists():
        raise RuntimeError(f"Expected {pdf_path} not created")
    return pdf_path


def render_onepage_abstract_tex(
    paper: Dict[str, Any],
    *,
    category_label: str,
    highlights: List[str],
    full_pages: int,
    full_refs: int,
    full_figs: int,
) -> str:
    """Render a crisp, strictly 1-page Research Abstract PDF (for college research supplements & arXiv overview)."""
    title = tex_escape(paper["title"], allow_slash_breaks=False)
    date_clean = tex_escape(paper.get("date", "December 2026").split("·")[0].strip(), allow_slash_breaks=False)
    authors = paper.get("authors") or RESEARCHERS
    author_blocks = []
    unique_affils: List[str] = []
    for a in authors:
        nm = tex_escape(a["name"], allow_slash_breaks=False)
        em = a.get("email", "")
        af = a.get("affiliation", "").strip()
        if af and af not in unique_affils:
            unique_affils.append(af)
        if em:
            author_blocks.append(
                rf"\begin{{tabular}}{{c}}\textbf{{{nm}}} \\[-2pt] {{\footnotesize\texttt{{{tex_escape(em, allow_slash_breaks=False)}}}}}\end{{tabular}}"
            )
        else:
            author_blocks.append(rf"\begin{{tabular}}{{c}}\textbf{{{nm}}}\end{{tabular}}")
    author_line = r" \hspace{2.4em} ".join(author_blocks)
    affil = tex_escape(" ; ".join(unique_affils), allow_slash_breaks=False)
    abs_tex = tex_escape(paper["abstract"])
    kw_tex = tex_escape(", ".join(paper.get("keywords", [])), allow_slash_breaks=False)
    cat_tex = tex_escape(category_label, allow_slash_breaks=False)

    bullet_lines = [r"\begin{itemize}[leftmargin=1.35em,itemsep=2pt,topsep=2pt,parsep=0pt]"]
    for h in highlights:
        bullet_lines.append(rf"  \item {tex_escape(h)}")
    bullet_lines.append(r"\end{itemize}")

    lines = [
        r"\documentclass[10pt,letterpaper]{article}",
        r"\usepackage[top=0.58in,bottom=0.58in,left=0.82in,right=0.82in]{geometry}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage{lmodern}",
        r"\usepackage{XCharter}",
        r"\usepackage[scale=0.88]{tgheros}",
        r"\usepackage{microtype}",
        r"\usepackage{amsmath,amssymb}",
        r"\usepackage{xcolor}",
        r"\usepackage{enumitem}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\usepackage{xurl}",
        rf"\hypersetup{{pdftitle={{{_pdf_meta_ascii(paper['title'])} - Research Abstract}},pdfauthor={{{_pdf_meta_ascii(', '.join(a['name'] for a in authors))}}},pdfkeywords={{{_pdf_meta_ascii(', '.join(paper.get('keywords', [])))}}}}}",
        r"\definecolor{inkblack}{gray}{0.0}",
        r"\definecolor{mutedgray}{gray}{0.32}",
        r"\definecolor{rulegray}{gray}{0.75}",
        r"\color{inkblack}",
        r"\setlength{\parindent}{0pt}",
        r"\setlength{\parskip}{3.5pt}",
        r"\linespread{1.05}",
        r"\pagestyle{empty}",
        r"\begin{document}",
        rf"{{\sffamily\footnotesize\bfseries\color{{inkblack}} RESEARCH ABSTRACT \hfill \normalfont\color{{mutedgray}} {cat_tex} $\cdot$ {date_clean}}}\\[3pt]",
        r"{\color{rulegray}\rule{\textwidth}{0.6pt}}\\[8pt]",
        r"\begin{center}",
        rf"  {{\fontsize{{14.5}}{{18}}\selectfont\bfseries {title} \par}}",
        r"  \vspace{6pt}",
        rf"  {author_line} \par",
        r"  \vspace{3pt}",
        rf"  {{\small\itshape\color{{mutedgray}} {affil} \par}}",
        r"\end{center}",
        r"\vspace{2pt}",
        r"{\color{rulegray}\rule{\textwidth}{0.45pt}}\\[6pt]",
        r"{\normalsize\bfseries Abstract}\\[2pt]",
        r"{\small " + abs_tex + r"\par}",
        r"\vspace{4pt}",
        r"{\normalsize\bfseries Key Empirical Findings}\\[1pt]",
        r"{\small",
    ] + bullet_lines + [
        r"}",
        r"\vspace{4pt}",
        rf"{{\footnotesize\color{{mutedgray}}\textbf{{Keywords:}} {kw_tex}\par}}",
        r"\vspace{3pt}",
        r"{\color{rulegray}\rule{\textwidth}{0.45pt}}\\[4pt]",
        rf"{{\footnotesize\color{{mutedgray}}\textbf{{Full Manuscript:}} {full_pages} pages, {full_figs} figures, {full_refs} references (LaTeX preprint). All empirical estimates compile deterministically from frozen aggregate JSON outputs and reproducible analysis scripts.\par}}",
        r"\end{document}",
    ]
    return "\n".join(lines) + "\n"


def render_clean_markdown(paper: Dict[str, Any]) -> str:
    lines = [f"# {paper['title']}", ""]
    auths = " · ".join(
        f"**{a['name']}** ({a['affiliation']}, {a['email']})" for a in paper["authors"]
    )
    date_clean = paper.get("date", "December 2026").split("·")[0].strip()
    lines += [f"{auths} · *{date_clean}*", ""]
    lines += ["## Abstract", "", paper["abstract"], ""]
    if paper.get("keywords"):
        lines += [f"**Keywords:** {', '.join(paper['keywords'])}", ""]

    def emit_sec(sec: dict, num: str, depth: int = 2) -> None:
        hdr = "#" * depth
        lines.append(f"{hdr} {num} {sec['heading']}" if num else f"{hdr} {sec['heading']}")
        lines.append("")
        for p in sec.get("paragraphs", []):
            lines.extend([p, ""])
        for b in sec.get("bullets", []):
            lines.append(f"- {b}")
        if sec.get("bullets"):
            lines.append("")
        for fig in sec.get("figures", []):
            lines.extend([f"![{fig['alt']}]({fig['src']})", "", f"*{fig['caption']}*", ""])
        for tbl in sec.get("tables", []):
            lines.extend([f"**{tbl['caption']}**", ""])
            lines.append("| " + " | ".join(tbl["headers"]) + " |")
            lines.append("| " + " | ".join(["---"] * len(tbl["headers"])) + " |")
            for row in tbl["rows"]:
                lines.append("| " + " | ".join(row) + " |")
            lines.append("")
        for j, sub in enumerate(sec.get("subsections", []), 1):
            emit_sec(sub, f"{num.rstrip('.')}.{j}" if num else "", depth + 1)

    for i, sec in enumerate(paper.get("sections", []), 1):
        emit_sec(sec, f"{i}.")

    lines += ["## References", ""]
    for i, ref in enumerate(paper.get("references", []), 1):
        lines.append(f"[{i}] {ref['text']}")
    lines.append("")

    for app in paper.get("appendices", []):
        emit_sec(app, "")

    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/render_research_report.py <paper_dir> [series_label]")
        sys.exit(1)
    root = Path(sys.argv[1]).resolve()
    series = sys.argv[2] if len(sys.argv) > 2 else "Peak Security Research · Technical Report"
    pdf = compile_paper_pdf(root, report_series=series)
    paper = json.loads((root / "paper.json").read_text(encoding="utf-8"))
    (root / "manuscript.md").write_text(render_clean_markdown(paper), encoding="utf-8")
    print(f"Compiled real LaTeX research report -> {pdf}")
