"""End-to-end FPR calibration: committed results, script helpers, paper quotes."""
import importlib.util
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
CAL = RESULTS / "e2e_fpr_calibration.json"


def _res():
    return json.loads(CAL.read_text(encoding="utf-8"))


def _tex() -> str:
    src = RESULTS.parent / "main.tex"
    if not src.exists():
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _load_script(name):
    root = RESULTS.parent.parent / "code" / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, root)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_semantic_floor_rates_are_internally_consistent():
    r = _res()
    sf = r["semantic_floor"]
    assert sf["candidate_set_sizes"]["single"]["mean_q"] == 1.0
    assert sf["candidate_set_sizes"]["all"]["mean_q"] > 2.0
    assert sf["candidate_set_sizes"]["all"]["max_q"] <= 5
    for cname in ("core6", "robust7", "full9"):
        pol = sf[cname]["policies"]
        for p in ("single", "ambig", "variants", "langs", "all"):
            v = pol[p]
            assert v["sentence_null_trials"] == 4800 * 799
            assert v["sentence_null_accepts"] == round(
                v["sentence_fpr"][0] * v["sentence_null_trials"]) or abs(
                v["sentence_fpr"][0] - v["sentence_null_accepts"] / v["sentence_null_trials"]) < 1e-6
            assert v["doc_pairs"] == 14700
            assert v["doc_false_pairs"] == 0
        # candidate parser search never lowers the floor; language search stays flat
        assert pol["all"]["sentence_null_accepts"] >= pol["single"]["sentence_null_accepts"]
        assert pol["langs"]["sentence_null_accepts"] == pol["single"]["sentence_null_accepts"]
        # the reference single parser reproduces the committed ledger-search rate
    assert abs(sf["core6"]["policies"]["single"]["sentence_fpr"][0] - 0.004101) < 1e-6
    assert sf["core6"]["policies"]["single"]["queries_with_any_unrelated_match"][2] == 0.7638


def test_tag_guess_scaling_obeys_the_2_minus_tau_law():
    r = _res()
    tg = r["tag_guess_scaling"]
    rows = tg["rows"]
    # the 8-bit truncation is measurable and matches the law within a few %
    for q in ("1", "4", "16", "64"):
        assert 0.90 < rows["8"][q]["ratio"] < 1.10
    # increasing Q multiplies the tag-guess rate at fixed tau'
    assert rows["8"]["64"]["observed"] > 50 * rows["8"]["1"]["observed"]
    # at tau = 32 no accidental tag match was observed
    for q in ("1", "4", "16", "64"):
        assert rows["32"][q]["observed"] == 0
        assert rows["32"][q]["observed_distinct"] == 0
    assert tg["predicted_tau32_q64"] == 64 * 2.0 ** -32
    assert abs(tg["tau32_zero_upper_bound_95"] - (1 - 0.05 ** (1 / tg["tag_guess_trials"]))) < 1e-12

    # independent trial unit: distinct (digest, entry) pairs, not weighted repeats
    assert tg["distinct_extracted_digests"] == 449
    assert tg["active_distinct_pairs"] == 358322
    assert tg["tag_guess_trials"] == 3819470
    assert tg["weighted_mean_multiplicity"] > 10.0
    assert abs(tg["tau32_zero_upper_bound_95_distinct"]
               - (1 - 0.05 ** (1 / tg["active_distinct_pairs"]))) < 1e-12
    # tau'=16: the distinct-pair counts are within 1.5 sigma of the prediction
    # (the old weighted count 9 vs 58.3 was the same comparison repeated ~10.7x)
    assert rows["16"]["1"]["observed_distinct"] == 2
    assert abs(rows["16"]["1"]["expected_distinct"] - 5.4676) < 0.01
    for q in ("1", "4", "16", "64"):
        assert abs(rows["16"][q]["z_distinct"]) <= 1.5
        assert rows["16"][q]["p_two_sided_distinct"] >= 0.15
    # tau'=24, Q=64: 0 observed vs 1.37 distinct pairs expected is ordinary
    assert rows["24"]["64"]["observed_distinct"] == 0
    assert abs(rows["24"]["64"]["expected_distinct"] - 1.3669) < 0.01
    assert abs(rows["24"]["64"]["p_lower_distinct"] - 0.255) < 0.01
    # 8-bit distinct-pair ratio tracks the law within 1%
    for q in ("1", "4", "16", "64"):
        assert 0.99 < rows["8"][q]["ratio_distinct"] < 1.01


def test_fallback_z_is_miscalibrated_under_nominal_n0_1_and_corrected_stat_is_calibrated():
    fb = _res()["fallback_calibration"]
    no = fb["conditions"]["no_erasure"]
    assert no["decoded_frac"] == 1.0 and no["attributed_frac"] == 0.0
    # nominal H0 (k/sqrt(n) bias) vs measured
    assert no["z_measured"]["mean"] > 4.0
    assert no["z_measured"]["frac_at_or_above_2.326"] > 0.99
    # the k-adjusted residual statistic is back on N(0,1)
    zc = no["z_corrected_measured"]
    assert abs(zc["mean"]) < 0.15 and abs(zc["sd"] - 1.0) < 0.15
    assert 2.0 < zc["q99"] < 2.6
    assert zc["frac_at_or_above_2.326"] < 0.03
    # with 25% erasures the same pattern holds at n ~ 72
    er = fb["conditions"]["erasure_25pct"]
    assert er["z_measured"]["mean"] > 5.0
    assert abs(er["z_corrected_measured"]["mean"]) < 0.15


def test_script_helpers_reproduce_candidate_policies_on_a_real_sentence():
    mod = _load_script("eval_e2e_fpr_calibration")
    text = "전날, 사업자는 정전으로 인해 5개의 구성 도로를 고정해야 합니다."
    c = mod.candidate_records(text, "ko")
    assert len(c["single"]) == 1 and len(c["langs"]) == 6
    assert c["single"][0] in c["ambig"] and c["single"][0] in c["all"]
    # field-ambiguity candidates always include the frozen parse
    amb = mod.ambiguous_candidates(text, "ko")
    assert c["single"][0] in amb


def test_paper_quotes_the_measured_end_to_end_numbers():
    tex = _tex()
    r = _res()
    pol = r["semantic_floor"]["core6"]["policies"]
    assert f"${pol['single']['sentence_fpr'][0]:.4f}$" in tex
    assert f"${pol['all']['sentence_fpr'][0]:.4f}$" in tex
    assert "$3{,}835{,}200$" in tex and "$3{,}819{,}470$" in tex
    assert "$358{,}322$" in tex and "$8.4\\times10^{-6}$" in tex
    assert "$7{,}654{,}670$" in tex
    z = r["fallback_calibration"]["conditions"]["no_erasure"]["z_measured"]["mean"]
    assert f"${z:.2f}$" in tex
    assert "tab:threatmodel" in tex and "tab:e2efallback" in tex
    assert "0/{14{,}700}" in tex or "$0/{14{,}700}$" in tex
