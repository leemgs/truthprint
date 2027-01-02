"""Numerical verification of Propositions 1--5, 7 and Lemmas 1--3 (2027-01-02, iteration 8).

Pins ``paper/results/theory_checks.json`` and the App. Z.15 verification paragraph.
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
    return json.loads((RESULTS / "theory_checks.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_floor_and_tag_bound_all_cells():
    fl = _load()["floor_bound_prop4_lemma3"]
    cells = 0
    for cname, rec in fl["named_contracts"].items():
        for tau, v in rec["by_tau"].items():
            cells += 1
            assert v["bound_holds_max_le_a_le_2max"] is True, (cname, tau)
            assert v["crossover_condition_matches"] is True, (cname, tau)
    assert cells == 30
    cr = fl["complete_record_check"]
    assert abs(cr["core6"]["all_fields_read_share"] - 0.777292) < 1e-5
    assert abs(cr["core6"]["f_C_times_read_share"] - 0.004003) < 1e-5
    assert abs(cr["cat4"]["f_C_times_read_share"] - 0.020552) < 1e-5


def test_one_bit_budget_crossing():
    b = _load()["one_bit_budget_cor1_lemma1"]
    c = b["finite_n_16_majority_crossing"]
    assert abs(c["s_star"] - 0.469408) < 1e-5
    assert abs(c["L_star_bits"] - 1.0911) < 1e-3
    assert abs(c["B_16_at_half"] - 0.59819) < 1e-4
    fm = b["field_additivity_and_majority"]
    assert fm["cat4"]["mae_field_product_sentence_tpr"] < 0.001
    assert fm["core6"]["mae_field_product_sentence_tpr"] < 0.01
    assert fm["core6"]["max_gap_field_product_sentence_tpr"] < 0.02


def test_prop7_tightness_and_monotonicity():
    p7 = _load()["distinct_contract_bound_prop7"]
    rows = p7["by_repeat_s"]
    assert abs(rows["1"]["sentence_rule_exact"] - 1.277501e-05) < 1e-10
    assert abs(rows["2"]["sentence_rule_exact"] - 0.002244181) < 1e-9
    assert abs(rows["2"]["distinct_rule_exact"] - 2.049254e-10) < 1e-15
    assert abs(rows["2"]["bound_P_bin_m_qD_ge_t_avg_over_D"] - 1.805546e-09) < 1e-14
    assert abs(rows["2"]["bound_B_n_qD_avg_over_D"] - 1.277501e-05) < 1e-10
    assert rows["2"]["distinct_le_intermediate_bound_avg"] is True
    assert rows["4"]["distinct_rule_exact"] == 0.0
    assert rows["8"]["distinct_rule_exact"] == 0.0
    assert rows["16"]["distinct_rule_exact"] == 0.0
    for s in ("1", "2"):
        assert rows[s]["distinct_le_intermediate_bound_avg"]
    assert abs(p7["paper_quoted_value_at_s2"]["P_bin_8_qD_ge_8"] - 1.626004e-09) < 1e-12
    assert p7["monotonicity_B_d_le_B_n_holds"] is True
    # sentence rule exact reproduces the committed block-null table
    assert abs(p7["paper_blocknull_exact_sentence_rule"]["2"] - 0.002244180871) < 1e-12


def test_other_props_and_assumptions():
    o = _load()["other_props_and_assumptions"]
    assert o["prop1_metric_ball"]["paper_48.6pct_ci_matches"] is True
    assert o["prop1_metric_ball"]["n_ratio"] == "175/360"
    assert o["prop5_selective_disclosure"]["monotonicity_checks"] == 18660
    assert o["prop5_selective_disclosure"]["monotonicity_violations"] == 0
    real = o["assumption_A1_skew"]["real_extractor_repeated_block"]
    assert abs(real["1"]["ratio_to_model"] - 5.2524) < 1e-3
    assert abs(real["2"]["ratio_to_model"] - 2.2240) < 1e-3


def test_recomputes_deterministically():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "theory_checks"
        subprocess.run([sys.executable, str(CODE / "scripts" / "eval_theory_checks.py"),
                        "--out", str(out)], check=True, capture_output=True)
        got = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert got == _load()


def test_paper_reports_theory_verification():
    tex = _paper_tex()
    for s in ("\\paragraph{Numerical verification of Propositions 1--5, 7 and Lemmas 1--3.}",
              "$2.05\\times10^{-10}$", "=1.81\\times10^{-9}$", "$8.8\\times$ conservative",
              "$s^*=0.4694$", "$L^*=1.091$ bits", "$175/360=0.486$", "=0.0206$", "=0.0040$"):
        assert s in tex, s
