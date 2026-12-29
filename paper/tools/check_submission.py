#!/usr/bin/env python3
"""ACL/ARR format gates on the rendered review PDF (desk-reject triggers).

* A4 paper, every font embedded, no author/title in the PDF metadata;
* abstract at most 200 words (rendered text);
* the body ends by page 8: the page that holds the ``Limitations`` heading has
  no body text above it unless that page is <= 8;
* no unresolved references (``??``) in the rendered text.

Usage: python3 tools/check_submission.py main.pdf
"""
import re
import subprocess
import sys

MAX_BODY_PAGES, MAX_ABSTRACT_WORDS = 8, 200


def run(*cmd: str) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def page_text(pdf: str, page: int) -> list[str]:
    lines = run("pdftotext", "-f", str(page), "-l", str(page), pdf, "-").splitlines()
    return [l for l in lines if l.strip() and not re.fullmatch(r"\s*\d+\s*", l)]  # drop line numbers


def main(pdf: str) -> int:
    errors = []
    info = run("pdfinfo", pdf)
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    # Tectonic/xdvipdfmx reports A4 as 595.28 x 841.89 pt while pdfTeX reports
    # 595.276 x 841.89 pt (ISO 216 A4 = 595.2756 x 841.8898 pt), so compare
    # numerically with a 0.5 pt tolerance instead of a fixed width string.
    size = re.search(r"Page size:\s+([0-9.]+)\s+x\s+([0-9.]+)", info)
    if not size or abs(float(size.group(1)) - 595.276) > 0.5 or abs(float(size.group(2)) - 841.89) > 0.5:
        errors.append("paper size is not A4")
    for key in ("Author", "Title"):
        m = re.search(rf"^{key}:[ \t]*(.*)$", info, re.M)
        if m and m.group(1).strip():
            errors.append(f"PDF metadata {key} is set: {m.group(1).strip()!r}")
    fonts = run("pdffonts", pdf).splitlines()[2:]
    unembedded = [f.split()[0] for f in fonts if f.split()[-5] != "yes"]
    if unembedded:
        errors.append(f"fonts not embedded: {unembedded}")
    # ACL requires Times (the official aclpubcheck rejects a Computer Modern
    # main font) and discourages Type 3 (bitmap) fonts.
    type3 = [f.split()[0] for f in fonts if "Type 3" in f]
    if type3:
        errors.append(f"Type 3 fonts present: {type3}")
    if not any("NimbusRomNo9L-Regu" in f or "Times" in f for f in fonts):
        errors.append("body font is not Times (add the times/mathptmx preamble)")

    # -raw keeps reading order on page 1; drop line numbers, re-join hyphenated breaks
    raw = run("pdftotext", "-raw", "-f", "1", "-l", "1", pdf, "-").splitlines()
    i = raw.index("Abstract")
    j = next(k for k in range(i, len(raw)) if re.match(r"(1\s+Introduction|Keywords)", raw[k]))
    body = [l for l in raw[i + 1:j] if not re.fullmatch(r"\s*\d+\s*", l)]
    words = len(re.sub(r"-\n", "", "\n".join(body)).split())
    if words > MAX_ABSTRACT_WORDS:
        errors.append(f"abstract has {words} words (> {MAX_ABSTRACT_WORDS})")

    lim_page = next(p for p in range(1, pages + 1) if "Limitations" in [l.strip() for l in page_text(pdf, p)])
    text = page_text(pdf, lim_page)
    if lim_page > MAX_BODY_PAGES + 1 or (lim_page == MAX_BODY_PAGES + 1 and text[0].strip() != "Limitations"):
        errors.append(f"body runs past page {MAX_BODY_PAGES} (Limitations on page {lim_page})")

    if "??" in run("pdftotext", pdf, "-"):
        errors.append("unresolved reference '??' in the PDF")

    for e in errors:
        print("FAIL:", e)
    if not errors:
        print(f"{pages} pages, A4, fonts embedded (Times, no Type 3), metadata empty, abstract {words} words, "
              f"body ends by page {lim_page - (text[0].strip() == 'Limitations')}, no '??'")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "main.pdf"))
