"""R26: consistency fixes for the fourth blind review's factual mismatches.

Pins:
  * the stale ``(zero collected)`` / ``$0$ human responses`` / ``no human
    rater has scored it`` statements are gone from the paper and the moved
    appendices, and the two returned TPH-001--050 sheets are reported;
  * App. C H2 now gives the exact scope of the two soundness numbers:
    0 of 1,800 Stage-1 tamper probes (C1) and 7/3,000 = 0.002 after real
    NLLB re-translation (Sec. 8.3), recomputed from the committed result
    JSON (challenge_results.json, edited_tamper_eval.json);
  * the appendix guide states that all appendices A--Z are printed in the
    single PDF and that the continuous table range is Tables 1--97 (no
    supplementary-archive claim remains; paper/appendix_moved/ holds the
    source copies and a standalone supplement);
  * no internal round tokens (R10--R29, Round n, (Qn), rebuttal) leak into
    the paper sources.
No model, no network.
"""
import json
import re
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
PAPER = RESULTS.parent


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _all_tex():
    parts = [_paper_tex()]
    moved = PAPER / "appendix_moved"
    for f in sorted(moved.glob("S*.tex")):
        parts.append(f.read_text(encoding="utf-8"))
    return "\n".join(parts)


def test_no_stale_zero_human_collected_statements():
    tex = _all_tex()
    for stale in (
        "zero collected",
        "$0$ human responses have been collected to date",
        "$0$ human responses",
        "zero human responses",
        "no human rater has scored it",
        "blank pre-registered TPH-001--050; $0$ human responses",
    ):
        assert stale not in tex, stale
    # the actual state reported in App. Y / Sec. 8.5: two returned sheets
    assert "two independent non-author volunteers returned the frozen TPH-001--050 packet" in tex
    assert "two independent non-author volunteers returned it (preservation $50/50$, field-cell inter-annotator agreement $449/450$)" in tex
    assert "reports $100$ independent human response rows from the two returned TPH-001--050 sheets" in tex


def test_h2_scope_matches_c1_and_real_translation_numbers():
    ch = json.loads((RESULTS / "challenge_results.json").read_text(encoding="utf-8"))
    per_field = ch["per_field"]
    n_probes = sum(d["n"] for d in per_field.values())
    assert n_probes == 1800
    assert ch["aggregate"]["typed_tamper_detect"][0] == 1.0  # 0 false accepts of 1,800
    assert round(ch["aggregate"]["typed_tamper_detect"][1], 3) == 0.998

    ed = json.loads((RESULTS / "edited_tamper_eval.json").read_text(encoding="utf-8"))
    core6 = ed["contracts"]["core6"]
    n_in = core6["n_in_contract"]
    rate, lo, hi = core6["false_accept_in_contract"]
    assert n_in == 3000
    assert round(rate * n_in) == 7
    assert round(rate, 3) == 0.002
    assert (round(lo, 3), round(hi, 3)) == (0.001, 0.005)

    tex = _paper_tex()
    line = next(l for l in tex.splitlines() if l.strip().startswith(r"\item H2:"))
    assert "$0$ of $1{,}800$ Stage-1 single-field tamper probes" in line
    assert "C1; detection $1.000$, CI $[0.998,1.000]$; App.~\\ref{sec:challenge}" in line
    assert "$7/3{,}000{=}0.002$ in-contract edits (CI $[0.001,0.005]$; Sec.~\\ref{sec:provenance})" in line
    assert "not tested on open text" in line


def test_appendix_guide_lists_all_appendices_and_table_range_1_97():
    guide = (PAPER / "appendix_moved" / "guide.tex").read_text(encoding="utf-8")
    assert guide.count("Tables~1--97") == 3  # opening note + Table G1 + Table G2 captions
    assert "All appendices (Apps.~A--Z, including Apps.~G, N, Q, T, U, and Z) are printed directly in this PDF" in guide
    assert ("Tables~1--" + "92") not in guide
    assert "appear only in the supplementary archive" not in guide
    assert "every other numbered table is in this PDF" not in guide
    assert "appendix_moved.pdf" not in guide
    assert "\\@currentlabel" not in guide  # all labels are defined in main.tex; no bridge
    # Table G1 + G2 list every appendix letter A--Z exactly once
    assert re.findall(r"^([A-Z]) & ", guide, re.M) == [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    # the standalone supplementary cover states the unified range and that it is a copy
    am = (PAPER / "appendix_moved" / "appendix_moved.tex").read_text(encoding="utf-8")
    assert "Tables~1--97" in am
    assert ("Tables~1--" + "92") not in am
    assert "standalone supplementary copy" in am
    assert "also printed directly in the main PDF" in am
    assert "Tables~9--12, 21--23, 28--57 and 70--97" in am

def test_no_internal_round_tokens_in_paper_sources():
    tex = _all_tex()
    for pat in (r"\bR(?:1[0-9]|2[0-9])\b", r"Round\s+[0-9]", r"\(Q[0-9]\)", r"rebuttal"):
        assert not re.search(pat, tex), pat
