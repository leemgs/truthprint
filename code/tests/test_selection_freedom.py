"""Selection-freedom and overfitting diagnostics (2027-01-02, iteration 8).

Pins ``paper/results/selection_freedom.json`` (offline, committed extractions
only; post-hoc exploratory) and the paragraphs reporting it in App. Z.1 and the
body sentence of Sec. 8.4.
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
    return json.loads((RESULTS / "selection_freedom.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_lattice_census_and_effective_dof():
    cen = _load()["lattice_census"]
    assert cen["nominal_lattice"]["nominal_contract_threshold_pairs"] == 2555
    assert cen["admissible_subsets_Lmax_le_1bit"] == 207
    assert cen["admissible_pairs_total"] == 401
    pooled = cen["pooled_admissible_candidates"]
    assert pooled["n"] == 401
    assert pooled["unique_hit_patterns_on_300_units"] == 274
    assert abs(pooled["effective_rank_participation_ratio"] - 5.5431) < 1e-3
    assert pooled["insample_attribution_eq_1.000"] == 24
    assert pooled["insample_attribution_ge_0.95"] == 135
    sim = cen["selected_six_field_contract_similarity"]
    assert sim["candidates_with_identical_300_unit_pattern"] == 24
    assert sim["candidates_jaccard_ge_0.99"] == 37
    assert abs(sim["median_jaccard"] - 0.9) < 1e-3


def test_permutation_nulls():
    pn = _load()["permutation_null"]
    assert pn["n_permutations"] == 200
    na = pn["null_A_wrong_document_correspondence"]
    assert na["strict_rule_abstains_folds"] == 200  # 200 permutations x 10 folds
    assert na["strict_rule_heldout"]["max"] == 0.0
    assert na["relaxed_rule_selection_511"]["max"] == 0.0
    assert na["hindsight_oracle_doc_null_admissible"]["max"] == 0.0
    assert abs(na["relaxed_rule_selection_511"]["permutation_pvalue_vs_300_of_300"] - 1 / 201) < 1e-6
    nb = pn["null_B_sentence_reshuffle_within_condition"]
    proc = nb["procedure_511_subsets"]
    assert abs(proc["mean"] - 0.996533) < 5e-6
    assert proc["max"] == 1.0
    assert abs(proc["permutation_pvalue_vs_300_of_300"] - 0.343284) < 5e-6


def test_split_half_and_rule_sensitivity():
    sh = _load()["split_half"]
    assert sh["n_splits"] == 500
    h = sh["heldout_doc_attribution"]
    assert abs(h["mean"] - 0.995933) < 5e-6
    assert abs(h["min"] - 0.966667) < 5e-6
    assert sh["selection_counts"]["agent,polarity,quantity,time_dir,modality,attribution@6/16"] == 431
    assert abs(sh["selection_optimism_mean_dev_minus_heldout"] - 0.004067) < 5e-6
    rs = _load()["rule_sensitivity"]
    vals = [cell["heldout"] for row in rs.values() for cell in row.values()]
    assert len(vals) == 24
    assert min(vals) >= 0.9966 and max(vals) == 1.0
    tg = _load()["threshold_grid_sensitivity"]
    assert tg["single_8_of_16"]["heldout_hits"] == 300
    assert tg["single_10_of_16"]["heldout_hits"] == 299
    assert tg["6_to_10_of_16_paper"]["selection"] == {
        "agent,polarity,quantity,time_dir,modality,attribution@6/16": 10}


def test_closed_class_only_search():
    cc = _load()["closed_class_search"]
    assert cc["subsets_in_family"] == 63
    assert cc["heldout_hits"] == 300 and cc["heldout_n"] == 300
    assert cc["selected_fields"] == ["polarity", "quantity", "time_dir", "attribution", "causation"]
    assert cc["threshold_of_16"] == 6
    sem = cc["semantic_checks"]
    assert abs(sem["vocabulary_holdout"]["ood_both_entities_held_out"]["rate"] - 0.778772) < 1e-6
    assert sem["vocabulary_holdout"]["doc_attribution_lexicon_A_selected_threshold"] == 1.0
    assert sem["vocabulary_holdout"]["doc_attribution_lexicon_B_selected_threshold"] == 1.0
    assert abs(sem["edited_tamper"]["selected_contract"]["false_accept_in_contract"] - 0.023667) < 1e-6
    assert sem["selected_threshold"]["id_free_sentence_rule_false_pairs"] == 90
    assert sem["selected_threshold"]["id_free_distinct_value_rule_false_pairs"] == 24
    assert sem["half_sentences_8_of_16"]["id_free_sentence_rule_false_pairs"] == 9
    assert sem["half_sentences_8_of_16"]["id_free_distinct_value_rule_false_pairs"] == 0


def test_w4_cross_draw():
    w = _load()["w4_cross_draw"]
    assert w["sanity_reproduces_committed_w4"]["matches"] is True
    a = w["primary_selected_contract_applied_to_w4"]
    assert a["pooled_hits"] == 298 and a["pooled_n"] == 300
    assert a["per_condition"]["rt"]["hits"] == 49 and a["per_condition"]["zh"]["hits"] == 49
    assert w["core6_6_of_16_applied_to_w4"]["pooled_hits"] == 296
    assert w["exhaustive_nested_on_w4"]["heldout_hits"] == 300
    b = w["w4_selected_contract_transferred_to_primary"]
    assert b["pooled_hits"] == 283
    assert b["fields"] == ["agent", "polarity", "quantity", "time_dir", "attribution", "causation"]
    assert b["threshold_of_16"] == 7


def test_recomputes_deterministically():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "selection_freedom"
        subprocess.run([sys.executable, str(CODE / "scripts" / "eval_selection_freedom.py"),
                        "--out", str(out), "--permutations", "1", "--splits", "2"],
                       check=True, capture_output=True)
        got = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    d = _load()
    assert got["lattice_census"] == d["lattice_census"]
    assert got["closed_class_search"] == d["closed_class_search"]
    assert got["w4_cross_draw"] == d["w4_cross_draw"]


def test_paper_reports_selection_freedom():
    tex = _paper_tex()
    for s in ("Selection diagnostics and a closed-class-only search",
              "\\paragraph{Selection-freedom and overfitting diagnostics (post-hoc).}",
              "\\paragraph{Out-of-draw validation and a closed-class-only search (post-hoc).}",
              "$401$ pairs", "$5.54$", "$0.9959$ (SD $0.0102$, min $0.9667$)",
              "$298/300{=}0.993$ (rt $49/50$, zh $49/50$",
              "$283/300{=}0.943$ (rt $40/50$, ko $45/50$)",
              "$63$ subsets of the six closed-class fields", "$0.0237$ against $0.010$",
              "$0.779$; lexicon folds A/B document attribution $1.000/1.000$"):
        assert s in tex, s
