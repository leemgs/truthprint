"""Failure-mechanism decomposition across the four committed corpora (2027-01-02, iteration 8).

Pins ``paper/results/failure_decomposition.json`` (offline, committed files
only) and the App. Z.15 paragraphs reporting it.
"""
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
PAPER = RESULTS.parent


def _load():
    return json.loads((RESULTS / "failure_decomposition.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_verification_reproduces_committed_numbers():
    d = _load()
    for sec in ("template", "wikipedia", "open_domain", "neural"):
        ver = d[sec]["verification"]
        assert len(ver) >= 4
        assert all(v["matches"] for v in ver.values()), sec


def test_field_class_and_rescue_numbers():
    d = _load()
    t = d["template"]
    assert t["field_class_recovery_pooled"]["closed_categorical"] > 0.97
    assert abs(t["contracts"]["core6@8/16"]["sentence_tpr_pooled"] - 0.74) < 1e-6
    assert abs(t["contracts"]["core6@8/16"]["field_rescue"]["predicate"]["sentence_tpr_gain"] - 0.103542) < 1e-5
    w = d["wikipedia"]
    tr = w["field_class_recovery"]["translated"]
    assert tr["closed_categorical"] > 0.85 and tr["modal_relational"] > 0.91 and tr["open_lexical"] < 0.20
    assert abs(w["field_class_recovery"]["translated"]["open_lexical"] - 0.1911) < 1e-3
    assert abs(w["field_rescue_translated"]["cat4"]["time_dir"]["doc_attribution_gain"] - 0.226064) < 1e-5
    assert abs(w["field_rescue_translated"]["core6"]["predicate"]["sentence_tpr_gain"] - 0.146543) < 1e-5
    n = d["neural"]
    assert abs(n["field_rescue"]["cat4"]["attribution"]["sentence_tpr_gain"] - 0.387917) < 1e-5
    assert abs(n["field_rescue"]["cat4"]["attribution"]["doc_attribution_gain"] - 0.676667) < 1e-5
    assert n["id_free_template_pairs"]["cat4@8/16"]["false_pairs"] == 2298
    assert n["id_free_template_pairs"]["core6@8/16"]["false_pairs"] == 120


def test_wikipedia_false_pair_anatomy():
    w = _load()["wikipedia"]
    an = w["false_pair_anatomy_core6"]
    assert an["n_query_units"] == 7
    units = an["units"]
    assert sorted(u["cond"] for u in units) == ["clean", "t1_ar", "t1_de", "t1_ko", "t1_zh", "t1_zh", "t1_zh"]
    assert sum(u["n_false_rdocs"] for u in units) == 40
    assert all(u["top_record"]["agent"] is None for u in units)
    assert sum(1 for u in units if u["top_record"]["predicate"] is None) == 3
    assert all(3 <= u["distinct_translated_core6"] <= 6 for u in units)
    assert w["contracts"]["core6"]["id_free_false_pairs"] == 40
    assert w["contracts"]["cat4"]["id_free_false_pairs"] == 57306
    rep = w["repetition"]
    assert rep["doc_distinct_clean_core6_summary"]["docs_repeat"] == 28
    assert rep["core6_false_pairs_by_query_bin"] == {"no_repeat_10_of_10": 21, "repeat_le_9_of_10": 19}
    assert abs(w["sentence_length_correlation"]["cat4_spearman"] + 0.0512) < 1e-3
    # bottleneck labels
    rows = {(r["corpus"], r["contract"]): r for r in _load()["bottleneck_summary"]["rows"]}
    assert "collision-bound" in rows[("template", "cat4@8/16")]["verdict"]
    assert "extraction-bound" in rows[("wikipedia_translated", "core6")]["verdict"]
    assert "extraction-bound" in rows[("neural_qwen3_0.6b", "cat4")]["verdict"]


def test_paper_reports_decomposition():
    tex = _paper_tex()
    for s in ("\\subsection{Failure-mechanism decomposition and numerical verification of the propositions}",
              "\\label{app:decomp}",
              "\\paragraph{Field-class bottlenecks and field rescue (post-hoc).}",
              "\\paragraph{Extraction versus collision bottleneck.}",
              "\\paragraph{Anatomy of the $40$ Wikipedia core6 false pairs.}",
              "$0.191$", "$+0.388$ TPR and $+0.677$ document",
              "seven query document$\\times$condition units", "RD042", "$5.25\\times$"):
        assert s in tex, s
