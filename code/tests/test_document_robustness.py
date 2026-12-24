"""Committed document-robustness results agree with their inputs and the paper."""
from __future__ import annotations

import json
import math
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    return json.loads((RESULTS / "document_robustness.json").read_text(encoding="utf-8"))


def _tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_baseline_matches_committed_provenance_and_dependence_runs():
    res = _load()
    base = res["lexicon_dependence"]["baseline"]
    prov = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    dep = json.loads((RESULTS / "dependence_budget.json").read_text(encoding="utf-8"))
    core6 = prov["contracts"]["core6"]["conditions"]
    tpr = sum(core6[c]["sentence_tpr"][0] for c in core6) / len(core6)
    doc = sum(core6[c]["document_attribution"][0] for c in core6) / len(core6)
    assert math.isclose(base["core6"]["mean_sentence_tpr"], tpr, rel_tol=1e-9, abs_tol=2e-4)
    assert math.isclose(base["core6"]["mean_document_attribution"], doc, rel_tol=1e-9, abs_tol=2e-4)
    assert math.isclose(base["cat4"]["mean_sentence_tpr"], dep["closed_tier"]["contracts"]["cat4"]["mean_sentence_tpr"], abs_tol=1e-6)
    assert base["cat4"]["min_document_attribution"] == 1.0


def test_lexicon_dependence_curve_is_monotone_and_anchored():
    a = _load()["lexicon_dependence"]
    rows = a["coverage_decay"]
    assert [r["removed_fraction_per_language"] for r in rows] == [0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0]
    tprs = [r["core6_mean_sentence_tpr"] for r in rows]
    docs = [r["core6_doc_attribution_mean"] for r in rows]
    assert all(x >= y for x, y in zip(tprs, tprs[1:]))
    assert all(x >= y for x, y in zip(docs, docs[1:]))
    assert rows[0]["core6_mean_sentence_tpr"] < a["baseline"]["core6"]["mean_sentence_tpr"]
    assert rows[-1]["core6_mean_sentence_tpr"] == 0.0
    assert len(a["leave_one_value_out"]) == 9
    fix = [r for r in a["leave_one_value_out"] if r["field"] == "predicate"][0]
    assert fix["mean_sentence_tpr"] == 0.0


def test_dependence_block_model_is_validated_on_both_ledgers():
    b = _load()["dependence_validation"]
    gen = b["block_model_validation"]["generator_ledger"]
    rel = b["block_model_validation"]["released_ledger"]
    for s in ("1", "2", "4", "8", "16"):
        assert 0.95 <= gen[s]["ratio_mc_to_model"] <= 1.05, s
        assert 0.95 <= rel[s]["ratio_mc_to_model"] <= 1.25, s
        assert gen[s]["exact_model"] == b["block_model_exact"][s]
    rn = b["real_extractor_repeated_block"]
    assert rn["complete_records"] == 3731 and rn["n_translations"] == 4800
    assert rn["1"]["ratio_to_model"] > 4.0
    for s in ("1", "2", "4", "8", "16"):
        lo, hi = rn[s]["pair_false_attribution_wilson"]
        assert lo <= rn[s]["pair_false_attribution"] <= hi


def test_threshold_sweep_and_sentence_drop():
    b = _load()["dependence_validation"]
    by_t = {r["threshold"]: r for r in b["threshold_sweep"]}
    assert by_t[8]["mean_document_attribution"] == 0.96
    assert by_t[9]["min_document_attribution"] == 0.72
    assert by_t[9]["iid_null_pair"] < by_t[8]["iid_null_pair"] / 10
    keep = {(r["kept"], r["rule"]): r for r in b["sentence_drop"]}
    assert keep[(8, "fixed_8_of_16")]["mean_document_attribution"] < 0.2
    assert keep[(8, "relative_half")]["mean_document_attribution"] > 0.9
    assert keep[(8, "relative_half")]["iid_null_any_of_50"] > keep[(16, "relative_half")]["iid_null_any_of_50"]


def test_mixed_conditions_bootstrap_and_cache_audit():
    d = _load()
    mixed = d["mixed_condition"]["k_swapped"]
    assert mixed["0"]["mean_document_attribution"] == 0.96
    assert all(v["mean_document_attribution"] >= 0.95 for v in mixed.values())
    for cond, v in d["field_correlation_bootstrap"].items():
        assert abs(v["bootstrap_mean"] - v["product_of_rates_prediction"]) <= 0.03, cond
        lo, hi = v["bootstrap_ci95"]
        assert lo <= hi
    audit = d["hosted_cache_audit"]
    assert audit["response_metadata_fields_found"] == 0
    assert audit["response_id_or_timestamp_recorded"] is False


def test_paper_tables_quote_committed_values():
    tex = _tex()
    for label in ("tab:lexdecay", "tab:depvalid", "tab:threshold", "tab:sentencedrop", "app:robust"):
        assert "\\label{" + label + "}" in tex
    for s in ("0.623", "0.791", "0.467", "0.536", "0.275", "6.71\\times10^{-5}", "0.960", "0.938"):
        assert s in tex, s
    assert "App.~\\ref{app:robust}" in tex
