"""Matched-FPR calibration bounds and pooled-null sensitivity (derived, committed)."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
CAL = RESULTS / "matched_fpr_calibration.json"
SEVEN = RESULTS / "same_text_qwen7b" / "same_text_7b.json"
CONDS = ("clean", "ko", "ar", "de", "zh", "hi")
METHODS = ("KGW", "Unigram", "SynthID-Text")


def _res():
    return json.loads(CAL.read_text(encoding="utf-8"))


def test_calibration_bounds_for_50_nulls():
    cb = _res()["calibration_bounds"]
    assert cb["n_null"] == 50
    assert cb["one_pct_cut"]["exceedances"] == 0
    assert cb["one_pct_cut"]["empirical_fpr"] == 0.0
    # Clopper-Pearson one-sided 95% upper bound with 0/50: 1 - 0.05^(1/50) = 0.0581
    assert abs(cb["one_pct_cut"]["cp95_one_sided_upper"] - (1 - 0.05 ** (1 / 50))) < 1e-3
    assert abs(cb["one_pct_cut"]["cp95_two_sided_interval"][1] - (1 - 0.025 ** (1 / 50))) < 1e-3
    assert cb["five_pct_cut"]["exceedances"] == 2
    assert cb["five_pct_cut"]["empirical_fpr"] == 0.04
    assert 0.10 < cb["five_pct_cut"]["cp95_one_sided_upper"] < 0.15
    assert abs(cb["exchangeability_rank_bound"] - 1 / 51) < 1e-4


def test_7b_only_blocks_match_committed_run():
    cal = _res()["seven_b_only"]
    com = json.loads(SEVEN.read_text(encoding="utf-8"))["conditions"]
    for cond in CONDS:
        for m in METHODS:
            a, b = cal[cond][m], com[cond][m]
            assert abs(a["one_pct_cut"]["threshold"] - b["threshold_fpr_1pct"]) < 1.5e-4, (cond, m)
            assert abs(a["five_pct_cut"]["threshold"] - b["threshold_fpr_5pct"]) < 1.5e-4, (cond, m)
            assert a["one_pct_cut"]["tpr"] == b["tpr_at_1pct_fpr"], (cond, m)
            assert a["roc_auc"] == b["roc_auc"], (cond, m)
            # all token watermarks are at chance at the 1% cut
            assert a["one_pct_cut"]["tpr"][0] <= 0.04
            assert a["five_pct_cut"]["tpr"][0] <= 0.08


def test_pooled_null_expands_the_null_sample():
    res = _res()
    pools = res["pooled_null"]["pools"]
    for cond in ("clean", "ko", "ar", "de"):
        assert pools[cond]["n_null"] == 200 and pools[cond]["runs"] == ["0.5b", "3b", "7b", "mistral7b"]
    for cond in ("zh", "hi"):
        assert pools[cond]["n_null"] == 150 and pools[cond]["runs"] == ["3b", "7b", "mistral7b"]
    for cond in CONDS:
        for m in ("KGW", "Unigram"):
            p = res["pooled_null"]["conditions"][cond][m]
            assert p["n_null"] in (200, 150) and p["n_pooled_runs"] == (4 if cond in ("clean", "ko", "ar", "de") else 3)
            assert p["one_pct_cut"]["exceedances"] <= 2
            assert p["one_pct_cut"]["tpr"][0] <= 0.06
            assert "mistral_pos" in p
        # Mistral SynthID is device-dependent and excluded from the CPU re-score
        sm = res["pooled_null"]["conditions"][cond]["SynthID-Text"]
        assert sm["n_null"] in (150, 100) and "mistral_pos" not in sm
    assert res["summary"]["pooled_null_max_tpr_at_1pct"] <= 0.06
    assert res["summary"]["pooled_null_max_tpr_at_5pct"] <= 0.20


def test_mistral_second_family_calibration():
    res = _res()
    com = json.loads((RESULTS / "same_text_mistral7b" / "same_text_7b.json").read_text(encoding="utf-8"))["conditions"]
    for cond in CONDS:
        for m in ("KGW", "Unigram"):
            a, b = res["mistral_7b_only"][cond][m], com[cond][m]
            assert abs(a["one_pct_cut"]["threshold"] - b["threshold_fpr_1pct"]) < 1.5e-4, (cond, m)
            assert a["one_pct_cut"]["tpr"] == b["tpr_at_1pct_fpr"], (cond, m)
            assert a["roc_auc"] == b["roc_auc"], (cond, m)
        # SynthID is not re-scored for Mistral on CPU
        assert "SynthID-Text" not in res["mistral_7b_only"][cond]
    clean = res["mistral_7b_only"]["clean"]
    assert clean["KGW"]["one_pct_cut"]["tpr"][0] == 0.62
    assert clean["Unigram"]["one_pct_cut"]["tpr"][0] == 0.66
    assert res["summary"]["mistral_7b_only_max_translated_tpr_at_1pct"] <= 0.12


def test_calibration_markdown_and_paper_quote():
    md = (RESULTS / "matched_fpr_calibration.md").read_text(encoding="utf-8")
    assert "Pooled-null sensitivity check" in md and "0.058" in md
    tex = (RESULTS.parent / "main.tex")
    if not tex.exists():
        tex = RESULTS.parent / "acl_main.tex"
    src = tex.read_text(encoding="utf-8")
    # the paper's appendix cites the derived calibration analysis
    assert "matched\\_fpr\\_calibration" in src
    assert "Clopper--Pearson $95\\%$ one-sided upper bound on its true FPR is $5.8\\%$" in src
