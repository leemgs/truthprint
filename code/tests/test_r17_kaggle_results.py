"""R17: Kaggle $0 arms — open-weight open-domain extractor X5 (W4-B),
official KGW on high-entropy natural documents (W6-A), the blocked official
SemStamp attempt (W6-B), and the R17 incomplete 2B stress-test record
(superseded in R21 by the completed run, see test_r21_realdoc_2b.py).

Pins the committed result files under ``paper/results/w4b_openweight/`` and
``paper/results/w6_kgw_natural/`` and the appendix tables (``tab:x5open``,
``tab:officialkgw_natural``) quoted in the paper.  No model, no network.
"""
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _table(tex, label):
    i = tex.index("\\label{" + label + "}")
    return tex[tex.rindex("\\begin{table", 0, i):tex.index("\\end{table", i)]


# --------------------------------------------------------------------------- #
# W4-B: open-weight extractor X5
# --------------------------------------------------------------------------- #
X5 = RESULTS / "w4b_openweight" / "open_domain_openweight_X5.json"


def test_x5_committed_result_invariants():
    d = json.loads(X5.read_text(encoding="utf-8"))
    assert d["meta"] == {"model": "Qwen/Qwen2.5-7B-Instruct", "batch_size": 6,
                         "max_new_tokens": 700, "extractor": "X5"}
    assert set(d["contracts"]) == {"core6", "robust7", "full9", "cat4", "cat6"}
    # raw coverage 120/120 in every one of the seven conditions
    assert len(d["coverage_x5"]) == 7
    for cond, c in d["coverage_x5"].items():
        assert c["raw_ok"] == c["n"] == c["n_expected"] == 120, cond
    s5 = d["summary_x5"]
    assert abs(s5["core6"]["sentence_rate"]["clean"] - 0.675) < 1e-9
    assert abs(s5["core6"]["sentence_rate"]["para"] - 0.025) < 1e-9
    assert abs(s5["core6"]["sentence_tpr_mean_trans"] - 0.0813) < 1e-4
    assert s5["core6"]["doc_attr_mean_trans"] == 0.0
    assert abs(s5["cat4"]["sentence_rate"]["clean"] - 0.683333) < 1e-5
    assert abs(s5["cat4"]["doc_attr_mean_trans"] - 0.75) < 1e-9
    assert abs(s5["cat4"]["clean_all9_exact"] - 0.525) < 1e-9
    # hosted X1 comparison values are the committed open-domain numbers
    s1 = d["summary_x1"]
    assert abs(s1["core6"]["sentence_tpr_mean_trans"] - 0.3604) < 1e-4
    assert abs(s1["core6"]["doc_attr_mean_trans"] - 0.25) < 1e-9
    assert abs(s1["cat4"]["doc_attr_mean_trans"] - 1.0) < 1e-9
    # record-level agreement with X1 (core6): 90/120 clean ... 75/120 edits
    ag = d["agreement"]["record_agreement_core6"]
    assert (ag["clean"]["agree"], ag["clean"]["n"]) == (90, 120)
    assert (ag["para"]["agree"], ag["para"]["n"]) == (63, 120)
    assert (ag["edit"]["agree"], ag["edit"]["n"]) == (75, 120)
    assert [ag[k]["agree"] for k in ("t1_ko", "t1_zh", "t1_de", "t1_ar")] == [17, 19, 9, 17]


def test_x5_table_matches_result():
    tex = _paper_tex()
    table = _table(tex, "tab:x5open")
    rows = [
        "cat4 & X5 & 0.683 & 0.575 & 0.542 & 0.750 & 0.525 \\\\",
        "     & X1 & 0.767 & 0.675 & 0.758 & 1.000 & 0.608 \\\\",
        "cat6 & X5 & 0.567 & 0.350 & 0.308 & 0.167 & 0.525 \\\\",
        "     & X1 & 0.658 & 0.500 & 0.642 & 0.896 & 0.608 \\\\",
        "core6 & X5 & 0.675 & 0.025 & 0.081 & 0.000 & 0.525 \\\\",
        "      & X1 & 0.767 & 0.042 & 0.360 & 0.250 & 0.608 \\\\",
        "robust7 & X5 & 0.650 & 0.017 & 0.067 & 0.000 & 0.525 \\\\",
        "        & X1 & 0.758 & 0.033 & 0.348 & 0.229 & 0.608 \\\\",
        "full9 & X5 & 0.525 & 0.017 & 0.015 & 0.000 & 0.525 \\\\",
        "      & X1 & 0.608 & 0.017 & 0.202 & 0.062 & 0.608 \\\\",
    ]
    for r in rows:
        assert r in table, r
    for needle in ("app:w4b", "tab:x5open", "X5", "Qwen2.5-7B-Instruct"):
        assert needle in tex, needle


# --------------------------------------------------------------------------- #
# W6-A: official KGW on high-entropy natural documents
# --------------------------------------------------------------------------- #
W6 = RESULTS / "w6_kgw_natural"


def test_w6_natural_kgw_result():
    a = json.loads((W6 / "w6a_armA.json").read_text(encoding="utf-8"))
    assert a["arm"] == "A" and a["docs"] == 50 and a["temperature"] == 0.7
    assert a["continuation_max_new_tokens"] == 256
    assert a["generator"] == "Qwen/Qwen2.5-7B-Instruct"
    p = a["primary_w6a"]
    assert p["clean_tpr_at_1pct"] == 0.98 and p["sanity_clean_geq_0.80"] is True
    assert p["translation_mean_tpr_at_1pct"] == 0.02
    assert p["translation_tpr_at_1pct"] == {"ko": 0.04, "ar": 0.0, "de": 0.02, "zh": 0.02, "hi": 0.02}
    assert p["verdict"] == "PASS_TRANSLATION_COLLAPSE_REPRODUCED"
    assert a["diagnostics"]["identical_clean_docs_none_vs_kgw"] == 0
    s = json.loads((W6 / "SUMMARY.json").read_text(encoding="utf-8"))
    assert s["w6a_confirm_arm"] == "A" and s["env_status"] == "ENVIRONMENT_BLOCKED"
    env = json.loads((W6 / "semstamp_env_build.json").read_text(encoding="utf-8"))
    assert env["status"] == "ENVIRONMENT_BLOCKED"
    assert "conda not found" in env["log"][0]["error"]


def test_w6_table_matches_result():
    tex = _paper_tex()
    table = _table(tex, "tab:officialkgw_natural")
    rows = [
        "clean & 4.176 / $-0.783$ & 0.980 [0.895,0.997] & [0.940,1.000] & 1.000 & 0.999 & 0.560 / 0.000 \\\\",
        "KO & 0.599 / 0.381 & 0.040 [0.011,0.135] & [0.000,0.140] & 0.100 & 0.561 & 0.000 / 0.000 \\\\",
        "AR & $-0.566$ / $-0.566$ & 0.000 [0.000,0.071] & [0.000,0.000] & 0.000 & 0.513 & 0.000 / 0.000 \\\\",
        "DE & $-0.139$ / $-0.250$ & 0.020 [0.004,0.105] & [0.000,0.100] & 0.040 & 0.511 & 0.000 / 0.000 \\\\",
        "ZH & $-0.110$ / $-0.061$ & 0.020 [0.004,0.105] & [0.000,0.060] & 0.020 & 0.487 & 0.000 / 0.000 \\\\",
        "HI & $-1.391$ / $-1.238$ & 0.020 [0.004,0.105] & [0.000,0.100] & 0.040 & 0.450 & 0.000 / 0.000 \\\\",
        "Mean translation & --- & 0.020 & --- & --- & --- & 0.000 / 0.000 \\\\",
    ]
    for r in rows:
        assert r in table, r
    for needle in ("app:officialkgw_natural", "tab:officialkgw_natural",
                   "pass\\_\\allowbreak translation\\_\\allowbreak collapse\\_\\allowbreak reproduced",
                   "app:semstamp_blocked", "ENVIRONMENT\\_BLOCKED"):
        assert needle in tex, needle


def test_2b_incomplete_record_is_superseded():
    # R17 kept the stopped 12-hour 2B attempt with no score; R21 committed the completed v2 run
    # under paper/results/realdoc_2b/ and reports it in the paper.
    assert not (RESULTS / "realdoc_2b_incomplete").exists()
    assert (RESULTS / "realdoc_2b" / "realdoc_2b.json").exists()
    tex = _paper_tex()
    assert "remains unmeasured" not in tex
