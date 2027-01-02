"""Adversarial stress suite (R7, 2027-01-02).

Pins ``paper/results/adversarial_stress.json`` and the App. Z.16 reporting.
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
    return json.loads((RESULTS / "adversarial_stress.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_baseline_reproduces_committed():
    s = _load()["baseline_sanity"]
    assert s["cat4"]["doc_attribution"] == 1.0
    assert abs(s["core6"]["doc_attribution"] - 0.96) < 1e-9
    assert s["closed5"]["ci"]["k"] == 295 and s["closed5"]["ci"]["n"] == 300


def test_text_attack_breakpoints():
    ta = _load()["text_attacks"]
    assert abs(ta["negation_flip"]["eligible_share_of_4800"] - 0.963) < 1e-3
    assert ta["negation_flip"]["contracts"]["cat4"]["break_k_doc_attribution_lt_0.5"] == 9
    assert ta["negation_flip"]["contracts"]["core6"]["break_k_doc_attribution_lt_0.5"] == 6
    assert ta["negation_insert"]["contracts"]["cat4"]["break_k_doc_attribution_lt_0.5"] is None
    assert ta["negation_insert"]["contracts"]["cat4"]["final_doc_attribution_at_k16"] == 0.51
    assert ta["agent_oov"]["contracts"]["core6"]["break_k_doc_attribution_lt_0.5"] == 6
    assert ta["agent_oov"]["contracts"]["cat4"]["final_doc_attribution_at_k16"] == 1.0
    assert ta["open_oov_all"]["contracts"]["core6"]["break_k_doc_attribution_lt_0.5"] == 5
    assert abs(ta["open_oov_all"]["contracts"]["core6"]["final_doc_attribution_at_k16"] - 0.033333) < 1e-5
    assert ta["quantity_drift"]["contracts"]["cat4"]["break_k_doc_attribution_lt_0.5"] == 9
    assert ta["time_drift"]["contracts"]["core6"]["break_k_doc_attribution_lt_0.5"] == 6
    # closed-class-only contract is immune to open-class attacks
    for att in ("agent_oov", "patient_oov", "predicate_oov", "open_oov_all"):
        c = ta[att]["contracts"]["closed5"]
        assert c["final_doc_attribution_at_k16"] == c["baseline_doc_attribution"], att
        assert c["break_k_doc_attribution_lt_0.5"] is None, att


def test_splicing_ambiguity():
    sp = _load()["splicing"]["contracts"]
    cat4 = sp["cat4"]
    assert abs(cat4["split_at_k8"]["attr_both"] - 0.446667) < 1e-5
    assert abs(cat4["ambiguity_at_k8"]["units_with_ge2"] - 0.4467) < 1e-3
    assert abs(cat4["ambiguity_at_k8"]["mean_attributed_docs"] - 1.2533) < 1e-3
    core6 = sp["core6"]
    assert abs(core6["split_at_k8"]["attr_A"] - 0.186667) < 1e-5
    assert abs(core6["split_at_k8"]["attr_both"] - 0.05) < 1e-5


def test_truncation_and_reordering():
    tr = _load()["truncation_reorder"]["truncation"]
    c = tr["core6"]
    assert c["fixed8"]["7"]["doc_attribution"] == 0.0
    assert abs(c["fixed8"]["8"]["doc_attribution"] - 0.133333) < 1e-5
    assert abs(c["relative"]["1"]["doc_attribution"] - 0.766667) < 1e-5
    assert abs(c["idfree_relative_rule"]["2"]["idfree_distinct_rule_rate"] - 0.116122) < 1e-5
    assert c["idfree_relative_rule"]["16"]["idfree_distinct_rule_false_pairs"] == 0
    assert c["min_k_distinct_relative_ci_point_le_0.01"] == 5
    assert c["min_k_distinct_relative_ci_point_le_0.0001"] == 7
    assert tr["cat4"]["min_k_distinct_relative_ci_point_le_0.01"] == 13
    assert tr["closed5"]["min_k_distinct_relative_ci_point_le_0.0001"] == 11
    ro = _load()["truncation_reorder"]["reordering"]
    for cname in ("cat4", "core6", "closed5"):
        assert ro[cname]["position_addressed_after_reverse"] == 0.0, cname
    assert ro["cat4"]["unordered_record_set_after_reverse"] == 1.0
    assert abs(ro["core6"]["unordered_record_set_after_reverse"] - 0.966667) < 1e-5
    assert ro["core6"]["id_travels_with_sentence"] == 0.96


def test_distinct_rule_attacks():
    dr = _load()["distinct_rule_attacks"]
    cost = dr["record_oracle_query_cost_uniform192"]
    assert abs(cost["15"]["distinct_rule_t8_draws"] - 139.27) < 0.01
    assert abs(cost["15"]["sentence_rule_s2_t8_draws_need4_distinct"] - 57.28) < 0.01
    stuff = dr["modal_stuffing_wikipedia_clean_x1_cat4"]
    assert stuff["top5"]["false_docs"] == 4 and stuff["top5"]["n_docs"] == 120
    assert abs(stuff["top5"]["rate"] - 0.033333) < 1e-5
    assert stuff["random_doc_pair_distinct5"]["false_pairs"] == 34
    assert stuff["random_doc_pair_distinct5"]["pairs"] == 14280
    assert dr["modal_stuffing_wikipedia_clean_x1_core6"]["template_top8_core6_docs_with_ge8"]["hits"] == 0


def test_recomputes_deterministically():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "adversarial_stress"
        subprocess.run([sys.executable, str(CODE / "scripts" / "eval_adversarial_stress.py"),
                        "--out", str(out)], check=True, capture_output=True)
        got = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert got == _load()


def test_paper_reports_stress_suite():
    tex = _paper_tex()
    for s in ("break-point", "44.7\\%", "139.3", "57.3", "0.983", "0.187"):
        assert s in tex, s
