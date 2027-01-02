"""Tolerance-specificity duality and diversity condition (R7, 2027-01-02).

Pins ``paper/results/tolerance_theory.json`` and the new App. Z.16 statement.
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
    return json.loads((RESULTS / "tolerance_theory.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_hamming_ball_duality():
    hb = _load()["hamming_ball_duality"]
    tg = hb["template_gold"]
    assert abs(tg["cat4"]["F_exact"][0] - 0.020729) < 1e-5
    assert abs(tg["cat4"]["inflation_exact_F_d_over_F_0"][1] - 8.0468) < 1e-3
    assert abs(tg["core6"]["F_exact"][0] - 0.005344) < 1e-5
    assert abs(tg["core6"]["inflation_exact_F_d_over_F_0"][1] - 10.6961) < 1e-3
    assert abs(tg["core6"]["inflation_exact_F_d_over_F_0"][2] - 47.7699) < 1e-2
    assert abs(tg["closed5"]["inflation_exact_F_d_over_F_0"][1] - 10.2681) < 1e-3
    assert abs(tg["full9"]["inflation_exact_F_d_over_F_0"][1] - 14.4) < 1e-2
    # F_0 matches the bias-corrected floors of App. I (template generator sample)
    gen = hb["template_generator"]
    assert abs(gen["core6"]["F_exact"][0] - 0.00515) < 1e-5
    assert abs(gen["cat4"]["F_exact"][0] - 0.021161) < 1e-5
    assert abs(gen["full9"]["F_exact"][0] - 0.000175) < 2e-6
    assert tg["cat4"]["corollary_condition_met_F1_ge_m_plus_1_F0"] is True
    assert tg["core6"]["corollary_condition_met_F1_ge_m_plus_1_F0"] is True  # predicate c=1 omitted
    assert tg["full9"]["corollary_condition_met_F1_ge_m_plus_1_F0"] is True
    # Wikipedia clean records are genuinely correlated/repeated (cat6 F0 ~0.19 vs product 0.177)
    assert hb["wikipedia_clean"]["cat4"]["F_exact"][0] > 0.2
    assert hb["wikipedia_clean"]["core6"]["independence_product_close"] is False
    for ds, ent in hb.items():
        for cname, r in ent.items():
            assert r["monotone_F0_le_F1_le_F2"] is True, (ds, cname)


def test_soft_frontier_identity():
    sf = _load()["soft_frontier_identity"]
    sm = sf["summary"]
    assert sm["cells_checked"] == 30
    assert sm["max_abs_TPR_diff"] <= 2e-6
    assert sm["max_abs_F_diff_vs_sampled"] <= 0.005
    assert sm["F_d_ge_F_0_every_cell"] is True
    n = sf["neural_closed_qwen3_06b"]["cat4"]["rows"]
    assert abs(n["0"]["F_exact_recomputed"] - 0.019819) < 1e-5
    assert abs(n["1"]["F_exact_recomputed"] - 0.159229) < 1e-5
    assert abs(n["1"]["inflation_vs_d0"] - 8.0343) < 1e-3
    w = sf["wikipedia_realdoc_x1"]["core6"]["rows"]
    assert abs(w["1"]["F_exact_recomputed"] - 0.034671) < 1e-5
    assert abs(w["1"]["inflation_vs_d0"] - 62.4689) < 1e-2


def test_channel_distortion_side():
    ct = _load()["channel_tables"]
    t = ct["template_lexicon"]["core6"]["rows"]
    assert abs(t["0"]["T_d_exact_channel"] - 0.74) < 1e-6
    assert abs(t["0"]["F_d_exact_unrelated"] - 0.005021) < 1e-5
    assert abs(t["1"]["T_d_exact_channel"] - 0.970833) < 1e-5
    assert abs(t["1"]["F_d_exact_unrelated"] - 0.047638) < 1e-5
    assert abs(t["1"]["inflation_F_d_over_F_0"] - 9.487) < 1e-2
    assert t["1"]["budget_met_sentence_FPR_le_1pct"] is False
    assert abs(ct["template_lexicon"]["full9"]["rows"]["0"]["F_d_exact_unrelated"] - 0.000668) < 1e-4
    # neural cat4 dictionary: d=1 TPR 0.679, F 0.1592
    n = ct["neural_qwen3_06b"]["cat4"]["rows"]["1"]
    assert abs(n["T_d_exact_channel"] - 0.678958) < 1e-5
    assert abs(n["F_d_exact_unrelated"] - 0.159229) < 1e-5


def test_repetition_diversity_condition():
    rd = _load()["repetition_diversity"]
    dt = rd["distinct_rule_null_by_query_diversity_d"]
    for d in range(1, 8):
        assert dt[str(d)]["zero_if_d_lt_t"] is True
    assert abs(dt["8"]["null_exact_avg_over_D"] - 1.8055e-09) < 1e-13
    assert abs(dt["16"]["null_exact_avg_over_D"] - 1.278e-05) < 1e-8
    rows = rd["sentence_vs_distinct_by_repeat_s"]
    assert abs(rows["2"]["sentence_rule_exact"] - 2.2442e-03) < 1e-7
    assert abs(rows["2"]["distinct_rule_exact"] - 1.8055e-09) < 1e-13
    assert rows["4"]["distinct_rule_exact"] == 0.0
    assert rows["2"]["sanwich_distinct_le_sentence"] is True
    dm = rd["diversity_condition"]["d_min_by_alpha"]
    assert dm["1e-09"]["d_min"] == 9
    assert dm["1e-05"]["d_min"] == 5
    assert dm["1e-11"]["d_min"] == 11
    tmin = rd["diversity_condition"]["minimal_safe_threshold_t_min_by_d_and_alpha"]
    assert tmin["8"]["1e-09"] is None
    assert tmin["9"]["1e-09"] == 9
    assert tmin["16"]["1e-09"] == 12
    emp = rd["empirical_diversity"]
    assert abs(emp["template_gold"]["core6"]["mean_distinct_per_doc"] - 15.28) < 1e-2
    assert abs(emp["wikipedia_clean_gold"]["cat4"]["mean_distinct_per_doc"] - 4.425) < 1e-2
    assert emp["template_gold"]["core6"]["docs_with_d_lt_8"] == 0
    assert emp["wikipedia_clean_gold"]["cat4"]["docs_with_d_lt_5"] == 62


def test_exactness_corollary():
    ec = _load()["exactness_corollary"]
    assert ec["summary"]["cells"] == 30
    assert ec["summary"]["usable_cells_docTPR>=0.5_and_false_pair<=0.01"] == 0
    assert ec["summary"]["F_0_le_F_d_every_cell"] is True
    ed = ec["edit_false_accept"]
    assert abs(ed["cat4"]["k=4"]["false_accept_in_contract_edit"] - 0.005417) < 1e-6
    assert abs(ed["cat4"]["k=3"]["false_accept_in_contract_edit"] - 0.940417) < 1e-6
    assert abs(ed["core6"]["k=6"]["false_accept_in_contract_edit"] - 0.002333) < 1e-6
    assert abs(ed["core6"]["k=5"]["false_accept_in_contract_edit"] - 0.769667) < 1e-6


def test_recomputes_deterministically():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "tolerance_theory"
        subprocess.run([sys.executable, str(CODE / "scripts" / "eval_tolerance_theory.py"),
                        "--out", str(out)], check=True, capture_output=True)
        got = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert got == _load()


def test_paper_reports_r7_theory():
    tex = _paper_tex()
    for s in ("Tolerance--specificity duality", "diversity condition",
              "10.70\\times", "8.05\\times", "14.40\\times", "1.81\\times10^{-9}", "d_{\\min}"):
        assert s in tex, s
