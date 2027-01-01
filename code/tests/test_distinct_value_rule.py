"""Repetition-robust (distinct-contract) document rule (2027-01-01).

Pins ``paper/results/distinct_value_rule.json`` recomputed offline from the
committed extractions (template ``realmt_b2``, open-domain ``open_domain``,
Wikipedia ``realdoc_2b``) by ``scripts/eval_distinct_value_rule.py`` -- no new
data, no model call -- and the paragraph that reports it in App. dependence.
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
    return json.loads((RESULTS / "distinct_value_rule.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_standard_rule_reproduces_committed_counts():
    d = _load()
    assert all(v["ok"] for v in d["verification"].values())
    t = d["results"]["template"]
    assert t["cat4"]["standard"]["false_pairs"] == 742
    assert t["cat6"]["standard"]["false_pairs"] == 0
    assert t["core6"]["standard"]["false_pairs"] == 0
    w = d["results"]["wikipedia"]
    assert w["cat4"]["standard"]["false_pairs"] == 57306
    assert w["cat6"]["standard"]["false_pairs"] == 48733
    assert w["core6"]["standard"]["false_pairs"] == 40
    assert w["robust7"]["standard"]["false_pairs"] == 40
    assert w["full9"]["standard"]["false_pairs"] == 14


def test_distinct_value_rule_numbers():
    d = _load()
    t = d["results"]["template"]
    # template id-addressed nearly unchanged
    assert t["cat4"]["standard"]["doc_attribution_hits/n"] == [300, 300]
    assert t["cat4"]["distinct_value"]["doc_attribution_hits/n"] == [299, 300]
    assert t["core6"]["distinct_value"]["doc_attribution_hits/n"] == [287, 300]
    assert t["full9"]["distinct_value"]["doc_attribution_hits/n"] == [129, 300]
    # template cat4 id-free false pairs 742 -> 75
    assert t["cat4"]["distinct_value"]["false_pairs"] == 75
    assert t["cat4"]["distinct_value"]["false_pair_rate"]["rate"] == 0.005102
    # open domain identical
    o = d["results"]["open_domain"]
    for c in ("cat4", "cat6", "core6", "robust7", "full9"):
        assert o[c]["standard"]["false_pairs"] == 0
        assert o[c]["distinct_value"]["false_pairs"] == 0
        assert o[c]["standard"]["doc_attribution_hits/n"] == o[c]["distinct_value"]["doc_attribution_hits/n"]
    assert o["cat4"]["distinct_value"]["doc_attribution_hits/n"] == [72, 72]
    # Wikipedia: core6/robust7/full9 repeated -> removed; cat4 reduced but TPR lost
    w = d["results"]["wikipedia"]
    for c in ("core6", "robust7", "full9"):
        assert w[c]["distinct_value"]["false_pairs"] == 0
        assert w[c]["standard"]["max_distinct_values_in_standard_false_pair"] == 2
    assert w["cat4"]["distinct_value"]["false_pairs"] == 200
    assert round(w["cat4"]["standard"]["translated_doc_attribution"]["rate"], 3) == 0.673
    assert round(w["cat4"]["distinct_value"]["translated_doc_attribution"]["rate"], 3) == 0.032
    # zero false pairs gives a Wilson upper well below the pre-registered 5e-4 bar
    assert w["core6"]["distinct_value"]["false_pair_rate"]["wilson_hi"] < 5e-4
    # no Wikipedia contract meets the usable criterion under either rule
    meets = [k for k, v in d["usable_point_check"]["wikipedia"].items() if v["meets"]]
    assert meets == []


def test_recomputes_from_committed_extractions():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "distinct_value_rule"
        subprocess.run([sys.executable, str(CODE / "scripts" / "eval_distinct_value_rule.py"),
                        "--out", str(out)], check=True, capture_output=True)
        got = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    d = _load()
    assert got["verification"] == d["verification"]
    assert got["ledger_envelope"] == d["ledger_envelope"]
    for corpus in ("template", "open_domain", "wikipedia"):
        for c in ("cat4", "cat6", "core6", "robust7", "full9"):
            for rule in ("standard", "distinct_value"):
                assert got["results"][corpus][c][rule]["false_pairs"] == d["results"][corpus][c][rule]["false_pairs"]
                assert got["results"][corpus][c][rule]["doc_attribution_hits/n"] == d["results"][corpus][c][rule]["doc_attribution_hits/n"]


def test_paper_reports_the_repetition_robust_rule():
    tex = _paper_tex()
    assert "\\paragraph{Repetition-robust (distinct-contract) document rule.}" in tex
    assert "counting distinct values removes all $40$ ($0/73{,}304$; post hoc, App.~\\ref{app:dependence})" in tex
    assert "eval\\_\\allowbreak distinct\\_\\allowbreak value\\_\\allowbreak rule.py" in tex
