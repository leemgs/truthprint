#!/usr/bin/env python3
"""Generate the anonymous ACL source from the canonical manuscript body."""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "main.tex"
OUTPUT = ROOT / "acl_main.tex"

PREAMBLE = r"""\documentclass[11pt]{article}
\usepackage[review]{acl}
% ACL requires Times. The official template loads times/fontenc/latexsym; mathptmx
% also sets math (numbers are typeset in math mode throughout) in Times, and
% Latin Modern Typewriter (Type 1) replaces Computer Modern Typewriter in T1.
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{mathptmx}
\usepackage{latexsym}
\renewcommand{\ttdefault}{lmtt}
\usepackage{amsmath,amssymb,amsthm}
\usepackage{booktabs,multirow,array,tabularx,graphicx,xcolor,url,listings,enumitem,microtype,tikz,pgfplots}
\usepackage{needspace}
\usetikzlibrary{arrows.meta,positioning,fit,backgrounds}
\definecolor{codegray}{gray}{0.95}
\lstset{basicstyle=\ttfamily\footnotesize,backgroundcolor=\color{codegray},frame=single,framesep=3pt,framerule=0.4pt,xleftmargin=3.4pt,xrightmargin=3.4pt,breaklines=true,columns=fullflexible,keepspaces=true,showstringspaces=false,tabsize=2}
% Tighter float and display spacing, mirroring main.tex.
\setlength{\textfloatsep}{9pt plus 2pt minus 2pt}
\setlength{\intextsep}{9pt plus 2pt minus 2pt}
\setlength{\abovecaptionskip}{5pt}
\setlength{\belowcaptionskip}{2pt}
\setlength{\abovedisplayskip}{5pt plus 1pt minus 1pt}
\setlength{\belowdisplayskip}{5pt plus 1pt minus 1pt}
\setlength{\abovedisplayshortskip}{2pt plus 1pt}
\setlength{\belowdisplayshortskip}{2pt plus 1pt}
\newtheorem{theorem}{Theorem}
\newtheorem{proposition}{Proposition}
\newtheorem{lemma}{Lemma}
\newtheorem{corollary}{Corollary}
\newtheorem{definition}{Definition}
\newtheorem{assumption}{Assumption}
\newtheorem{remark}{Remark}
\title{Truthprint: Meaning Entropy, Not Tag Length, Bounds Authenticated Semantic Provenance Under Translation---A Closed-Domain Template Feasibility Study}
\author{Anonymous ACL Submission}

"""

IEEE_KEYWORDS = r"""\begin{IEEEkeywords}
Intermediate representation, authenticated provenance, LLM watermarking, paraphrase robustness, semantic provenance, SynthID-Text, translation robustness
\end{IEEEkeywords}"""
# The ACL template has no keyword block (OpenReview collects keywords in the
# submission form), so the IEEE keyword block is dropped from the ACL build.
ACL_KEYWORDS = ""

# --------------------------------------------------------------------------- #
# R19 appendix slimming (number-preserving split).
#
# The canonical manuscript (main.tex) keeps the full appendix. The ACL build
# keeps in the PDF only the appendices NOT listed in appendix_moved/manifest.json;
# the moved appendices are stored verbatim in appendix_moved/S*.tex and are
# compiled as the supplementary appendix (appendix_moved/appendix_moved.pdf)
# with the same appendix letters and table numbers. appendix_moved/guide.tex is
# the Appendix Guide inserted after \appendix (kept/moved map + a label bridge
# that re-declares the moved labels with their full-length values). Before each
# kept section the LaTeX counters are restored to their full-length values, so
# every number printed or cross-referenced in the paper is unchanged.
# --------------------------------------------------------------------------- #
SLIM_DIR = ROOT / "appendix_moved"
SLIM_MANIFEST = SLIM_DIR / "manifest.json"
SLIM_GUIDE = SLIM_DIR / "guide.tex"


def _section_title(line: str) -> str:
    """Return the brace-balanced argument of a top-level \\section{...} line."""
    i = line.index("{") + 1
    depth, j = 1, i
    while j < len(line):
        if line[j] == "\\":
            j += 2
            continue
        if line[j] == "{":
            depth += 1
        elif line[j] == "}":
            depth -= 1
            if depth == 0:
                return line[i:j]
        j += 1
    raise ValueError("unbalanced section title: " + line[:120])


def _slim_appendix(body: str) -> str:
    """Replace the full appendix by the Appendix Guide + kept appendices (R19)."""
    import json

    if not SLIM_MANIFEST.exists() or not SLIM_GUIDE.exists():
        return body
    manifest = json.loads(SLIM_MANIFEST.read_text(encoding="utf-8"))
    moved = {m["title"] for m in manifest["moved"]}
    resets = manifest.get("kept_resets", {})
    lines = body.split("\n")
    app_i = next((i for i, l in enumerate(lines) if l.strip() == r"\appendix"), None)
    if app_i is None:
        return body
    n = len(lines)
    sec_idx = [i for i in range(app_i + 1, n)
               if lines[i].startswith(r"\section{") or lines[i].startswith(r"\section*{")]
    out = lines[: app_i + 1]
    out.append(SLIM_GUIDE.read_text(encoding="utf-8").rstrip("\n"))
    tail = []
    for k, s in enumerate(sec_idx):
        e = sec_idx[k + 1] if k + 1 < len(sec_idx) else n
        block = lines[s:e]
        doc_end = next((j for j, l in enumerate(block) if l.strip() == r"\end{document}"), None)
        if doc_end is not None:
            tail = block[doc_end:]
            block = block[:doc_end]
        title = _section_title(block[0])
        if title in moved:
            continue
        if title in resets:
            out.append(resets[title].rstrip("\n"))
        out.extend(block)
    out.extend(tail)
    return "\n".join(out)


def render() -> str:
    source = SOURCE.read_text(encoding="utf-8")
    body = source[source.index(r"\begin{document}") :]
    body = body.replace(IEEE_KEYWORDS, ACL_KEYWORDS)
    # The balance command sits at the very end of main.tex (after the last
    # appendix text); keep it there so the final text page is balanced.
    # ACL uses the official author-year style (acl.sty + acl_natbib.bst) via
    # BibTeX; the IEEE build keeps its manual numeric bibliography.
    start = body.index(r"\begin{thebibliography}")
    end = body.index(r"\end{thebibliography}") + len(r"\end{thebibliography}")
    body = body[:start] + r"\bibliography{references}" + body[end:]
    body = _slim_appendix(body)
    return PREAMBLE + body


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true",
                        help="fail if acl_main.tex is not synchronized")
    args = parser.parse_args()
    expected = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != expected:
            print("acl_main.tex is stale; run python3 make_acl_source.py")
            return 1
        return 0
    OUTPUT.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
