"""Exhaustive field-subset contract search and selective-disclosure frontier (2027-01-02).

Pins ``paper/results/exhaustive_contract_search.json`` (offline, committed
extractions only; post-hoc exploratory) and the paragraphs reporting it in
App. Z.1 (holdout) and App. R (PVSA) and the body sentence of Sec. 8.4.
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
    return json.loads((RESULTS / "exhaustive_contract_search.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_named_lattice_reproduces_committed_nested_result():
    d = _load()
    ecs = d["exhaustive_contract_search"]
    assert ecs["named_reproduces_committed"] is True
    h = ecs["named_lattice"]["heldout_doc_attribution"]
    assert (h["hits"], h["n"]) == (298, 300)
    assert ecs["named_lattice"]["selection_counts"] == {
        "polarity,quantity,time_dir,attribution": 9,
        "agent,predicate,polarity,quantity,time_dir,attribution": 1,
    }


def test_exhaustive_search_result_and_policy_variant():
    ecs = _load()["exhaustive_contract_search"]
    ex = ecs["exhaustive_all_subsets"]
    assert ex["heldout_doc_attribution"]["hits"] == 300
    assert ex["heldout_doc_attribution"]["n"] == 300
    assert ex["heldout_doc_attribution"]["cluster_boot_ci"] == [1.0, 1.0, 1.0]
    # same six-field contract selected in all 10 folds
    assert ex["selection_counts"] == {"agent,polarity,quantity,time_dir,modality,attribution": 10}
    wp = ecs["exhaustive_with_predicate"]
    assert wp["heldout_doc_attribution"]["hits"] == 299
    assert list(wp["selection_counts"]) == ["agent,predicate,polarity,quantity,time_dir,attribution"]
    # the selected contract's properties
    sel = ecs["selected_contract_details"]
    assert sel["fields"] == ["agent", "polarity", "quantity", "time_dir", "modality", "attribution"]
    assert sel["threshold_of_16"] == 6
    assert abs(sel["H2_deg_bits"] - 9.1774) < 1e-3
    assert abs(sel["H2_hat_plugin_bits"] - 8.3929) < 1e-3
    assert abs(sel["collision_probability_f_C"] - 0.00172716) < 1e-7
    assert abs(sel["L_max_bits"] - 0.74) < 1e-3
    assert sel["mean_sentence_tpr"] < 0.74  # lower than cat4's 0.918
    # honest caveats: vocabulary holdout collapses, tamper 0.010, control matches
    sem = ecs["selected_contract_semantic_checks"]
    assert sem["vocabulary_holdout"]["ood_both_entities_held_out"]["rate"] == 0.0
    assert sem["vocabulary_holdout"]["ood_one_entity_held_out"]["rate"] > 0.7
    assert abs(sem["edited_tamper"]["selected_contract"]["false_accept_in_contract"] - 0.010) < 1e-6
    assert sem["edited_tamper"]["control_matches_committed"] is True
    # fold-assignment sensitivity
    fs = ecs["fold_sensitivity_exhaustive"]
    assert fs["random_partitions"]["partitions_all_folds_same_contract"] == 200
    assert fs["random_partitions"]["min"] == 1.0
    assert fs["leave_one_document_out"]["heldout_hits"] == 300
    # id-free template nulls at both thresholds
    assert sem["selected_threshold"]["id_free_sentence_rule_false_pairs"] == 0
    assert sem["half_sentences_8_of_16"]["id_free_sentence_rule_false_pairs"] == 0


def test_selective_disclosure_frontier():
    disc = _load()["selective_disclosure_frontier"]
    assert disc["n_subsets"] == 511
    assert disc["monotonicity_violations"] == 0
    assert disc["monotonicity_checks"] == 18660
    assert abs(disc["full_disclosure_H2_deg_bits"] - 12.4786) < 1e-3
    b4 = disc["best_subset_by_disclosed_field_count"]["4"]
    assert b4["fields"] == ["agent", "patient", "quantity", "modality"]
    assert abs(b4["H2_deg_bits"] - 7.6108) < 1e-3
    b8 = disc["best_subset_by_disclosed_field_count"]["8"]
    assert abs(b8["H2_deg_bits"] - disc["full_disclosure_H2_deg_bits"]) < 1e-9


def test_recomputes_deterministically():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "exhaustive_contract_search"
        subprocess.run([sys.executable, str(CODE / "scripts" / "eval_exhaustive_contract_search.py"),
                        "--out", str(out), "--random-partitions", "3"],
                       check=True, capture_output=True)
        got = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    d = _load()
    assert got["exhaustive_contract_search"]["exhaustive_all_subsets"]["heldout_doc_attribution"] == \
        d["exhaustive_contract_search"]["exhaustive_all_subsets"]["heldout_doc_attribution"]
    assert got["exhaustive_contract_search"]["selected_contract_details"] == \
        d["exhaustive_contract_search"]["selected_contract_details"]
    assert got["selective_disclosure_frontier"] == d["selective_disclosure_frontier"]


def test_paper_reports_the_exhaustive_search():
    tex = _paper_tex()
    assert "\\paragraph{Exhaustive field-subset search (post-hoc).}" in tex
    assert "a six-field contract at $6/16$ with $300/300$ held-out documents" in tex
    assert "\\paragraph*{Selective-disclosure frontier (measured).}" in tex
    for s in ("$f_{\\mathcal C}{=}1.73\\times10^{-3}$", "bias-corrected $9.18$ bits",
              "$L_{\\max}{=}0.740$ bits", "held-out $299/300{=}0.997$",
              "lexicon folds A/B document attribution at $6/16$ $0.540/0.547$",
              "every ordered pair $S\\subset T$ ($0$ violations in $18{,}660$ pairs)"):
        assert s in tex, s
