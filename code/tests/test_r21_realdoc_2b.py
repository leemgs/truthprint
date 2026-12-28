"""R21: pre-registered Wikipedia stress test (2B v2) — committed results and paper text.

Pins ``paper/results/realdoc_2b/`` (delivered primary ``exclude`` and sensitivity
``no-match`` scoring, both missing-row conventions of the translation
abstentions) and the appendix tables ``tab:realdocnull``, ``tab:realdocblock``
and ``tab:realdocladder`` (App. Z.12, ``app:realdoc2b``) quoted in the paper.
No model, no network.
"""
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
R21 = RESULTS / "realdoc_2b"
PAPER = RESULTS.parent


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _moved(name):
    return (PAPER / "appendix_moved" / name).read_text(encoding="utf-8")


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


D = _json(R21 / "realdoc_2b.json")
EX = D["primary_exclude"]
NM = D["sensitivity_nomatch"]


def test_committed_result_file_has_both_missing_conventions():
    assert D["primary_missing_handling"] == "exclude"
    assert D["sensitivity_missing_handling"] == "nomatch"
    assert "exclude" in D["note"] and "nomatch" in D["note"]
    cfg = EX["config"]
    assert (cfg["n_docs"], cfg["n_sentences"], cfg["sentences_per_doc"]) == (120, 1200, 10)
    assert (cfg["doc_threshold"], cfg["block_n"], cfg["block_threshold"]) == (5, 16, 8)
    assert cfg["block_s"] == [2, 4, 8] and cfg["block_docs"] == 60
    assert cfg["conditions"] == ["clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"]
    assert EX["config"]["missing_mode"] == "exclude"
    assert NM["config"]["missing_mode"] == "nomatch"


def test_coverage_and_translation_abstentions():
    cov = EX["coverage"]["X1"]
    assert {c: cov[c]["records"] for c in cov} == {
        "clean": 1200, "para": 1200, "t1_ko": 900, "t1_zh": 1010,
        "t1_de": 1100, "t1_ar": 750}
    assert cov["para"]["raw_ok"] == 1194
    x2 = EX["coverage"]["X2"]
    assert {c: x2[c]["records"] for c in x2} == {
        "clean": 240, "para": 240, "t1_ko": 190, "t1_zh": 240}
    # whole-document translation abstentions: ko 30, zh 19, de 10, ar 45 docs; X2 t1_ko 5 docs
    assert (1200 - cov["t1_ko"]["records"]) // 10 == 30
    assert (1200 - cov["t1_zh"]["records"]) // 10 == 19
    assert (1200 - cov["t1_de"]["records"]) // 10 == 10
    assert (1200 - cov["t1_ar"]["records"]) // 10 == 45
    assert (240 - x2["t1_ko"]["records"]) // 10 == 5
    assert 30 + 19 + 10 + 45 == 104


def test_h2b_a_document_level_null_fails_both_conventions():
    a = EX["h2b_a_document_level_null"]
    assert (a["primary_contract"], a["n_pairs"], a["false_pairs"]) == ("core6", 73304, 40)
    assert a["rate"]["rate"] == 0.000546 and a["wilson_upper"] == 0.000743
    assert a["pass_zero_false_and_wilson_upper_lt_5e-4"] is False
    assert a["by_contract_false_pairs_6cond"] == {
        "cat4": 57306, "cat6": 48733, "core6": 40, "robust7": 40, "full9": 14}
    assert a["by_contract_false_pairs_4cond"] == {
        "cat4": 39945, "cat6": 34179, "core6": 33, "robust7": 33, "full9": 10}
    b = NM["h2b_a_document_level_null"]
    assert (b["n_pairs"], b["false_pairs"]) == (85680, 40)
    assert b["rate"]["rate"] == 0.000467 and b["wilson_upper"] == 0.000636
    assert b["pass_zero_false_and_wilson_upper_lt_5e-4"] is False
    assert b["by_contract_false_pairs_6cond"] == a["by_contract_false_pairs_6cond"]
    # the 40 core6 false pairs: 7 of 616 present query-document-condition units
    dn = EX["doc_null"]["core6"]["six_condition"]["doc_null_distinct_rule"]
    assert dn["query_docs_with_any_false_doc"] == [7, 616]
    assert dn["false_pairs_by_condition"] == {
        "clean": 1, "para": 0, "t1_ko": 5, "t1_zh": 27, "t1_de": 2, "t1_ar": 5}
    assert dn["max_query_sentences_matched_in_wrong_pair"] == 8
    assert dn["histogram_distinct_matches_0_to_5"]["0"] == 71335
    hm = EX["doc_null"]["core6"]["six_condition"]["doc_null_hit_multiplicity_sensitivity"]
    assert (hm["false_pairs"], hm["max_hits_in_wrong_pair"]) == (102, 22)


def test_h2b_b_block_stress_breaks_majority_rule():
    v = EX["h2b_b_block_stress"]["verdict_cat4"]["cat4_block_stress_verdict"]
    assert v["2"]["observed_4cond_rate"] == 0.878107
    assert v["2"]["observed_4cond_false_pairs"] == 12434
    assert v["2"]["design_matched_prediction"] > 0.836
    assert abs(v["2"]["prereg_occupancy_prediction_open_floor"] - 0.012823) < 1e-6
    for s, rate, dm in (("2", 0.878107, 0.837030), ("4", 0.602825, 0.779256),
                        ("8", 0.484393, 0.698349)):
        assert v[s]["observed_4cond_rate"] == rate
        assert abs(v[s]["design_matched_prediction"] - dm) < 1e-5
        assert v[s]["ge_5e-3_majority_rule_break"] is True
        assert v[s]["consistent_within_factor2_of_design_matched"] is True
    # identical under both missing-row conventions (clean gold records)
    assert EX["h2b_b_block_stress"] == NM["h2b_b_block_stress"]
    assert EX["repetition"] == NM["repetition"]
    val = _json(R21 / "block_stress_model_validation.json")
    assert val["seed"] == 20261225 and val["n_trials"] == 300000
    assert len(val["cases"]) == 7
    assert sum(1 for c in val["cases"] if c["iid_matches_within_3se"]) == 6


def test_h2b_c_ladder_and_x2_cross_extractor():
    lx = EX["ladder_X1"]
    assert lx["cat4"]["translated_pooled"]["sentence_tpr"]["hits"] == 2027
    assert lx["cat4"]["translated_pooled"]["sentence_tpr"]["n"] == 3760
    assert round(lx["cat4"]["translated_pooled"]["sentence_tpr"]["rate"], 3) == 0.539
    assert lx["cat4"]["translated_pooled"]["doc_attribution"]["hits"] == 253
    assert lx["cat4"]["translated_pooled"]["doc_attribution"]["n"] == 376
    assert round(lx["core6"]["translated_pooled"]["sentence_tpr"]["rate"], 3) == 0.032
    assert lx["core6"]["translated_pooled"]["doc_attribution"]["rate"] == 0.0
    assert round(lx["full9"]["translated_pooled"]["sentence_tpr"]["rate"], 3) == 0.010
    ln = NM["ladder_X1"]
    assert round(ln["cat4"]["translated_pooled"]["sentence_tpr"]["rate"], 3) == 0.422
    assert ln["cat4"]["translated_pooled"]["sentence_tpr"]["n"] == 4800
    assert round(ln["cat4"]["translated_pooled"]["doc_attribution"]["rate"], 3) == 0.527
    assert ln["core6"]["translated_pooled"]["sentence_tpr"]["rate"] == 0.025
    x2 = EX["X2_cross_extractor"]
    assert x2["doc_null"]["core6"]["false_pairs"] == 0 and x2["doc_null"]["core6"]["pairs"] == 1368
    x2n = NM["X2_cross_extractor"]
    assert x2n["doc_null"]["core6"]["false_pairs"] == 0 and x2n["doc_null"]["core6"]["pairs"] == 2208


def test_runs_and_constructions_committed():
    assert not (RESULTS / "realdoc_2b_incomplete").exists()
    runs = R21 / "runs"
    n_ext = _read_jsonl(runs / "05_extractions.jsonl")
    assert len(n_ext) == 7070
    assert len(_read_jsonl(runs / "03_paraphrases.jsonl")) == 1200
    trans = _read_jsonl(runs / "04_translations.jsonl")
    assert len(trans) == 4800 and sum(1 for r in trans if r["raw_ok"]) == 3760
    assert len(_read_jsonl(runs / "raw_responses.jsonl")) == 1672
    assert len(_read_jsonl(R21 / "data" / "02_sentences.jsonl")) == 1200
    assert len(_read_jsonl(R21 / "data" / "01_documents.jsonl")) == 120
    assert _json(runs / "x2_subset_docs.json")["n"] == 24
    con = _json(R21 / "block_stress_construction.json")
    assert set(con) == {"cat4", "cat6", "core6", "robust7", "full9"}
    assert con["cat4"]["2"]["meta"]["n_docs"] == 60
    assert len(con["cat4"]["2"]["docs"]) == 60
    assert "8" not in con["full9"]  # no value occurs eight times: not constructible
    assert EX["h2b_b_block_stress"]["results"]["full9"]["8"]["constructible"] is False


def test_paper_text_reports_2b_results_honestly():
    tex = _paper_tex()
    # old "incomplete run / remains unmeasured" wording is gone
    assert "remains unmeasured" not in tex
    assert "no result from that run is reported" not in tex
    assert "realdoc\\_2b\\_incomplete" not in tex
    # kept text (Limitations + App. W) and bridges resolve to the new appendix
    for needle in ("app:realdoc2b", "tab:realdocnull", "tab:realdocblock", "tab:realdocladder",
                   "73{,}304", "0.000546", "0.000743", "85{,}680", "0.000467", "0.000636",
                   "0.878", "0.837", "557", "7{,}070", "$104$ of $480$"):
        assert needle in tex, needle
    s4 = _moved("S4_open_domain_benchmark.tex")
    assert "realdoc\\_2b/" in s4 and "App.~\\ref{app:realdoc2b}" in s4
    assert "stopped at the $12$-hour batch limit with partial checkpoints" not in s4
    assert "realdoc\\_2b\\_incomplete" not in s4
    s5 = _moved("S5_evaluation_coverage.tex")
    assert "pre-registered $120$-document English Wikipedia stress test (App.~\\ref{app:realdoc2b})" in s5
    s6 = _moved("S6_lexical_audit.tex")
    assert "\\subsection{Pre-Registered Wikipedia Stress Test:" in s6
    assert "\\label{app:realdoc2b}" in s6 and "\\label{tab:realdocnull}" in s6
    for row in (
        "core6 & $3{,}989/7{,}385{,}840$ & $40/73{,}304$ & $0.000546$ $[0.000401,0.000743]$ & "
        "$40/85{,}680$ & $0.000467$ $[0.000343,0.000636]$ & $8/10$ \\\\",
        "2 & $0.8781$ $[0.8726,0.8834]$ & $12{,}434/14{,}160$ & $0.8145$ ($17{,}301/21{,}240$) & "
        "$0.8370$ & $0.0128$ & yes / yes \\\\",
        "cat4 & $0.539$ ($2{,}027/3{,}760$) & $0.422$ ($2{,}027/4{,}800$) & $0.673$ ($253/376$) & "
        "$0.527$ ($253/480$) \\\\",
    ):
        assert row in s6, row
    guide = _moved("guide.tex")
    for needle in ("\\@currentlabel{Z.12}\\label{app:realdoc2b}",
                   "\\@currentlabel{87}\\label{tab:realdocnull}",
                   "\\@currentlabel{88}\\label{tab:realdocblock}",
                   "\\@currentlabel{89}\\label{tab:realdocladder}",
                       "\\@currentlabel{90}\\label{tab:r24reliability}",
                       "\\@currentlabel{91}\\label{tab:r24human}",
                       "\\@currentlabel{92}\\label{tab:r24cost}",
                       "\\@currentlabel{Z.13}\\label{app:r24}", "Tables~1--92"):
        assert needle in guide, needle
    # the full source keeps the moved appendix copies in sync with main.tex
    if (PAPER / "main.tex").exists():
        for name, start in (
            ("S4_open_domain_benchmark.tex", "\\section{Open-Domain Benchmark"),
            ("S5_evaluation_coverage.tex", "\\section{Evaluation Coverage}"),
            ("S6_lexical_audit.tex", "\\section{Lexical-Overlap Audit"),
        ):
            lines = tex.split("\n")
            app_i = next(i for i, l in enumerate(lines) if l.strip() == "\\appendix")
            sec = [i for i in range(app_i + 1, len(lines))
                   if lines[i].startswith("\\section{") or lines[i].startswith("\\section*{")]
            k = next(i for i in sec if lines[i].startswith(start))
            e = next((j for j in sec if j > k), len(lines))
            blines = lines[k:e]
            if any(l.strip() == "\\end{document}" for l in blines):
                blines = blines[:next(i for i, l in enumerate(blines) if l.strip() == "\\end{document}")]
            block = "\n".join(blines).rstrip("\n")
            assert _moved(name).rstrip("\n") == block, name
