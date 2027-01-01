"""R14 framing and operating-point tables (#394; review W1/W2/W3/W5).

Text-only checks (no new measurement) pinning the R14 edits: the scope-restrained
title, the id-addressed vs id-free operating-point table (``tab:holdout``), the
complete-record meaning of "floor", the spec-fidelity vs meaning-preservation
separation (``tab:fidelitytargets``), the comparator threat-model table
(``tab:comparatormodels``) and the git record of what was fixed when
(``tab:fixedwhen``).
"""
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_title_and_abstract_state_scope_and_id_addressed():
    tex = _paper_tex()
    assert "Under Translation---A Closed-Domain Feasibility Study" in tex
    i = tex.index("\\begin{abstract}")
    j = tex.index("\\end{abstract}")
    ab = tex[i:j]
    for s in ("id-addressed", "selection-stability check on the same $50$ documents, not independent generalization",
              "complete-record floor", "pair null $0.0505$",
              "unseen-template exact $0/800$", "declared-spec gold"):
        assert s in ab, s
    assert "keyless detectors" in tex


def test_operating_point_table_separates_id_addressed_and_id_free():
    tex = _paper_tex()
    i = tex.index("\\label{tab:holdout}")
    table = tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]
    for s in ("id-addressed: verification, entry supplied",
              "id-free: detection, search over the ledger",
              "Sentence FPR ($\\tau{=}32$) & 0.0201 [0.0200,0.0203] & 0.0041 [0.00404,0.00417]",
              "Doc attribution $8/16$ & --- & 0.90--1.00",
              "False pairs; sent.\\ match & --- & 0/2,450 per cond.; 0.66--0.89",
              "Null/pair id-free $8/16$ & $0.0505^{\\dagger}$ & $1.1{\\times}10^{-5}$"):
        assert s in table, s
    assert "id-free cat4 has no usable point" in tex
    assert "pair null $0.0505$" in tex


def test_floor_is_defined_conditional_on_a_complete_record():
    tex = _paper_tex()
    assert "\\paragraph{Reading the floor as an alphabet size.}" in tex
    assert "is a floor conditional on a complete record" in tex
    assert "complete-record floor" in tex
    assert "sentence floor: single / full search" not in tex
    assert "sentence FPR (meas.): single / full search" in tex


def test_appendix_framing_tables_exist():
    tex = _paper_tex()
    for s in ("\\label{tab:fidelitytargets}", "\\label{tab:comparatormodels}",
              "\\label{tab:fixedwhen}", "\\label{app:neuraldefense}",
              "spec fidelity", "meaning preservation",
              "Keyless detection & not applicable",
              "96f11bc", "e04537f", "defe979"):
        assert s in tex, s


def test_pre_r14_contract_role_strings_kept():
    tex = _paper_tex()
    for s in ("\\label{tab:holdout}", "cat4 (nested) & core6 (post hoc)",
              "In-sample $8/16$ (doc) & 1.000 [1.000,1.000] & 0.960 [0.937,0.980]",
              "Sentence TPR & 0.918 [0.910,0.925] & 0.740 [0.727,0.752]",
              "Null/pair id-addr. $8/16$ & $4.4{\\times}10^{-10}$ & $6.1{\\times}10^{-15}$"):
        assert s in tex, s
