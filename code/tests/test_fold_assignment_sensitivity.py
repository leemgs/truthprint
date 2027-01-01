"""Fold-assignment sensitivity of the nested-selection estimate (2027-01-01).

Pins ``paper/results/holdout_generalization.json`` ->
``nested_doc_cv_split_sensitivity`` (recomputed offline from the committed
closed-domain run by ``scripts/eval_holdout_generalization.py``; no new data,
no model call) and the sentence that reports it in App. Z.1.

The analysis re-runs the identical pre-registered selection rule on 200 random
10-fold partitions of the same 50 documents and on a leave-one-document-out
refit; its reference split must reproduce the paper's systematic split
(298/300, cat4 9 / core6 1).
"""
import json
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
CODE = Path(__file__).resolve().parents[1]


def _load():
    return json.loads((RESULTS / "holdout_generalization.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_split_sensitivity_reference_split_reproduces_nested_doc_cv():
    d = _load()
    ss = d["nested_doc_cv_split_sensitivity"]
    ref = ss["reference_systematic_split"]
    n = d["nested_doc_cv"]
    assert ref["hits"] == n["heldout_doc_attribution"]["hits"] == 298
    assert abs(ref["pooled"] - n["heldout_doc_attribution"]["pooled"]) < 1e-9
    assert ref["selection_counts"] == n["selection_counts"] == {"cat4": 9, "core6": 1}
    assert ss["n_units_per_split"] == 300


def test_split_sensitivity_random_partitions_and_lodo_numbers():
    d = _load()
    ss = d["nested_doc_cv_split_sensitivity"]
    rs = ss["random_splits"]
    assert ss["n_splits"] == 200 and ss["n_folds"] == 10 and ss["seed"] == 20270101
    vals = rs["pooled_values"]
    assert len(vals) == 200
    assert abs(rs["pooled_mean"] - sum(vals) / len(vals)) < 1e-6
    assert abs(rs["pooled_mean"] - 0.993633) < 1e-6
    assert abs(rs["pooled_sd"] - 0.000957) < 1e-6
    # every random partition lands on 298 or 299 of 300 honestly attributed units
    assert set(vals) == {0.993333, 0.996667}
    assert rs["pooled_min"] == 0.993333 and rs["pooled_max"] == 0.996667
    assert rs["splits_below_0.9933"] == 0 and rs["splits_below_0.99"] == 0
    # the nine-cat4 / one-core6 selection pattern recurred in every partition
    assert rs["selection_pattern_counts"] == {"cat4:9,core6:1": 200}
    assert sum(rs["fold_selection_counts_total"].values()) == rs["fold_fits_total"] == 2000
    lodo = ss["leave_one_document_out"]
    assert lodo["n_folds"] == 50 and len(lodo["rows"]) == 50
    assert lodo["heldout_doc_attribution"] == {"pooled": 0.993333, "hits": 298, "n": 300}
    assert lodo["selection_counts"] == {"cat4": 49, "core6": 1}


def test_split_sensitivity_recomputes_from_committed_corpus():
    """Re-run the analysis from committed extractions and compare to the JSON."""
    sys.path.insert(0, str(CODE / "scripts"))
    sys.path.insert(0, str(CODE))
    import eval_holdout_generalization as H

    facts, docs, texts, _ = H.load_closed()
    field_ok = H.field_ok_for(facts, texts)
    flags = {c: H.contract_ok(field_ok, H.ALL_CONTRACTS[c]) for c in H.CONTRACT_ORDER}
    fact_h2 = H.contract_floors()
    hits = H._hits_table(flags, docs)
    doc_ids = sorted(docs)

    # the fast rule on the systematic split equals nested_doc_cv's selections
    d = _load()
    folds = d["nested_doc_cv"]["folds"]
    for fold in folds:
        test = set(fold["test_docs"])
        dev = [x for x in doc_ids if x not in test]
        sel = H._select_from_hits(hits, dev, docs, fact_h2)
        assert sel["contract"] == fold["chosen"]["contract"]
        assert abs(sel["threshold"] - fold["chosen"]["threshold"]) < 1e-12

    # leave-one-document-out pooled count recomputes to 298/300
    lodo = H.nested_doc_cv_leave_one_document_out(facts, docs, flags, fact_h2, hits=hits)
    assert lodo["heldout_doc_attribution"]["hits"] == 298
    assert lodo["heldout_doc_attribution"]["pooled"] == 0.993333
    assert lodo["selection_counts"] == {"cat4": 49, "core6": 1}


def test_paper_reports_the_fold_assignment_sensitivity():
    tex = _paper_tex()
    for s in ("Fold-assignment sensitivity: re-running the identical rule on $200$ random $10$-fold partitions",
              "held-out attribution mean $0.9936$ (SD $0.0010$, range $298$--$299$ of $300$)",
              "nine-cat4/one-core6 selection pattern in every partition ($200/200$)",
              "closed-domain leave-one-document-out refit ($50$ folds) gives $298/300$ with cat4 selected in $49/50$ folds"):
        assert s in tex, s
    # the existing nested-holdout body wording is untouched (still post-hoc, same 50 documents)
    assert "held-out document attribution $298/300{=}0.993$, CI $[0.983,1.000]$" in tex
