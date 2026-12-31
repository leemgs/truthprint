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
\extrafloats{256}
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
\title{Truthprint: Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance Under Translation---A Closed-Domain Feasibility Study}
\author{Anonymous ACL Submission}

"""

IEEE_KEYWORDS = r"""\begin{IEEEkeywords}
Intermediate representation, authenticated provenance, LLM watermarking, paraphrase robustness, semantic provenance, SynthID-Text, translation robustness
\end{IEEEkeywords}"""
# The ACL template has no keyword block (OpenReview collects keywords in the
# submission form), so the IEEE keyword block is dropped from the ACL build.
ACL_KEYWORDS = ""

# --------------------------------------------------------------------------- #
# Unified appendix (all appendices A--Z in the single ACL PDF).
#
# The canonical manuscript (main.tex) carries the full appendix. The ACL build
# keeps every appendix section verbatim (so appendix letters and continuous
# table numbers 1--97 match the full-length appendix) and inserts
# appendix_moved/guide.tex after \appendix in place of the short
# "Table numbering." note: the guide is the Appendix Guide (Tables G1--G2)
# listing every appendix A--Z. No label bridge or counter reset is needed or
# applied: each appendix label is defined once, in its own section.
# --------------------------------------------------------------------------- #
SLIM_DIR = ROOT / "appendix_moved"
SLIM_GUIDE = SLIM_DIR / "guide.tex"


def _with_appendix_guide(body: str) -> str:
    """Insert the Appendix Guide after \\appendix, keeping every appendix section."""
    if not SLIM_GUIDE.exists():
        return body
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
    body = _with_appendix_guide(body)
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
