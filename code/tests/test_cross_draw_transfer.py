"""Symmetric cross-draw transfer of the frozen nested selection rule (2027-01-01).

Pins ``paper/results/cross_draw_transfer.json`` (recomputed offline from the two
committed 50-document draws -- primary ``realmt_b2`` and second draw
``w4_kaggle_gpu`` -- by ``scripts/eval_cross_draw_transfer.py``; no new data,
no model call) and the sentences that report it in App. Z.1 and the Conclusion.

The committed analyses report one direction (primary selection cat4 at 8/16 on
the W4 draw: 298/300).  The symmetric direction -- the selection made on the W4
draw (cat6 at 7/16) applied unchanged to the primary draw -- must recompute to
280/300 = 0.9333 and agree with the committed in-sample lattice.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
PAPER = RESULTS.parent
CODE = Path(__file__).resolve().parents[1]


def _load():
    return json.loads((RESULTS / "cross_draw_transfer.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_symmetric_table_numbers():
    d = _load()
    p = d["primary_selection"]
    w = d["w4_selection"]
    assert p["contract"] == "cat4" and p["threshold"] == 0.5 and p["threshold_of_16"] == 8
    assert w["contract"] == "cat6" and w["threshold"] == 0.4375 and w["threshold_of_16"] == 7
    # own draw
    assert p["own_draw_doc_attribution"]["hits"] == 300
    assert p["own_draw_doc_attribution"]["pooled"] == 1.0
    assert w["own_draw_doc_attribution"]["hits"] == 300
    assert w["own_draw_doc_attribution"]["pooled"] == 1.0
    # other draw: forward 298/300 (re-derived), reverse 280/300 (new)
    assert p["other_draw_doc_attribution"]["hits"] == 298
    assert abs(p["other_draw_doc_attribution"]["pooled"] - 0.993333) < 1e-6
    assert w["other_draw_doc_attribution"]["hits"] == 280
    assert abs(w["other_draw_doc_attribution"]["pooled"] - 0.933333) < 1e-6
    pc = {k: v["hits"] for k, v in w["other_draw_doc_attribution"]["per_condition"].items()}
    assert pc == {"rt": 43, "ko": 47, "hi": 50, "zh": 41, "ar": 50, "de": 49}
    s = d["symmetric_summary"]
    assert s["contract_identity_stable"] is False
    assert abs(s["other_draw_doc_attribution_min"] - 0.933333) < 1e-6
    assert abs(s["other_draw_doc_attribution_max"] - 0.993333) < 1e-6


def test_verification_against_committed_analyses():
    d = _load()
    assert d["verification"]["matches"] is True
    for name, c in d["verification"]["checks"].items():
        assert c["abs_diff"] == 0.0, name
    hg = json.loads((RESULTS / "holdout_generalization.json").read_text(encoding="utf-8"))
    w4 = json.loads((RESULTS / "w4_frozen_rule.json").read_text(encoding="utf-8"))
    # reverse direction equals the committed in-sample lattice cell cat6 @ 7/16
    assert hg["in_sample"]["cat6"]["doc_attribution"]["0.4375"]["pooled"] == 0.933333
    # forward direction equals the committed frozen-primary-rule application
    assert w4["frozen_primary_rule"]["w4_doc_attribution"]["hits"] == 298


def test_recomputes_from_committed_draws():
    """Re-run the script from committed extractions into a temp file and compare."""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "cross_draw_transfer"
        subprocess.run([sys.executable, str(CODE / "scripts" / "eval_cross_draw_transfer.py"),
                        "--out", str(out)], check=True, capture_output=True)
        got = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    d = _load()
    assert got["symmetric_summary"] == d["symmetric_summary"]
    assert got["w4_selection"]["other_draw_doc_attribution"] == d["w4_selection"]["other_draw_doc_attribution"]
    assert got["primary_selection"]["other_draw_doc_attribution"] == d["primary_selection"]["other_draw_doc_attribution"]


def test_paper_reports_the_symmetric_transfer():
    tex = _paper_tex()
    for s in ("\\paragraph{Symmetric cross-draw transfer.}",
              "unchanged to the primary draw---attributes $280/300{=}0.933$ documents",
              "cat6 sentence TPR $0.508$--$0.878$ on the primary draw against $0.764$--$0.988$ for cat4",
              "The contract selected does not transfer (cat4 vs.\\ cat6); attribution of a closed-categorical contract does, at $0.933$--$1.000$ over the two draws in both directions.",
              "What transfers is attribution of a closed-categorical contract, not the selected one ($0.933$--$0.993$ both ways; App. Z.1)."):
        assert s in tex, s
    # the W4 paragraph keeps its forward number and now points to the symmetric check
    assert "applying the W4 selection (cat6, $7/16$) back to the primary draw gives $280/300{=}0.933$" in tex
    assert "selects cat6 at $7/16$ and attributes $300/300{=}1.000$" in tex


def test_mirror_appendix_carries_the_same_paragraph():
    mirror = PAPER / "appendix_moved" / "S6_lexical_audit.tex"
    if not mirror.exists():
        return
    t = mirror.read_text(encoding="utf-8")
    assert "\\paragraph{Symmetric cross-draw transfer.}" in t
    assert "unchanged to the primary draw---attributes $280/300{=}0.933$ documents" in t
