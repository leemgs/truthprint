"""`paper/results/frontier_analysis.json` must regenerate from the committed inputs.

The file holds the derived measurements behind the typed-predicate vs. metric
contrast: the (benign survival, tamper rejection) plane, Wilson 95% CI widths,
the open-domain failure dissection (realization drift vs. open-lexeme mismatch),
the open-domain predicate-edit score, and the specificity--tamper--recall
contract frontier.  No model is run; the test regenerates the file and checks
the numbers the paper quotes.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_frontier_analysis.py"
    spec = importlib.util.spec_from_file_location("frontier_analysis", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _inputs():
    def read(name: str) -> dict:
        return json.loads((RESULTS / name).read_text(encoding="utf-8"))

    def read_jsonl(name: str) -> list[dict]:
        return [json.loads(line) for line in
                (RESULTS / "open_domain" / name).read_text(encoding="utf-8").splitlines()
                if line.strip()]

    return (read("semantic_baselines_nllb800.json"),
            read("semantic_baselines_nllb800_paraphrase_encoder.json"),
            read("open_domain.json"),
            read("contract_ablation.json"),
            read_jsonl("01_documents.jsonl"),
            read_jsonl("05_extractions.jsonl"))


def test_frontier_analysis_matches_committed_result():
    mod = _load()
    regenerated = json.loads(json.dumps(mod.analyse(*_inputs()), sort_keys=True))
    committed = json.loads((RESULTS / "frontier_analysis.json").read_text(encoding="utf-8"))
    assert regenerated == committed


def test_pareto_plane_has_one_dominant_corner():
    result = json.loads((RESULTS / "frontier_analysis.json").read_text(encoding="utf-8"))
    static = result["pareto_plane"]["static_encoder"]["points"]
    para = result["pareto_plane"]["paraphrase_tuned_encoder"]["points"]
    # The typed contract is the only point in both corners.
    assert static["meaning-digest"]["translation_mean_tpr_at_1pct_fpr"] == 1.0
    assert static["meaning-digest"]["tamper_rejection"] == 1.0
    # Paraphrase-tuned SimHash matches translation survival and loses tamper rejection.
    assert para["SimHash-hash"]["translation_mean_tpr_at_1pct_fpr"] > 0.99
    assert para["SimHash-hash"]["tamper_rejection"] == 0.005
    # The exact hash keeps tamper rejection and survives no translation.
    assert static["exact-hash"]["tamper_rejection"] == 1.0
    assert static["exact-hash"]["translation_mean_tpr_at_1pct_fpr"] < 0.01


def test_clean_core6_failures_are_realization_drift():
    result = json.loads((RESULTS / "frontier_analysis.json").read_text(encoding="utf-8"))
    clean = result["open_domain_dissection"]["clean"]
    assert clean["n"] == 120 and clean["core6_pass"] == 92
    assert clean["core6_fail_sentences"] == 28
    # The extractor reads the two core6 open lexemes exactly on clean English.
    assert clean["agent_exact"] == 120 and clean["predicate_exact"] == 120
    assert clean["core6_fail_fields"] == {"polarity": 11, "quantity": 0, "time_dir": 19,
                                          "attribution": 1, "predicate": 0, "agent": 0}
    # Missing time expressions (17) and missing negation (11) dominate the drift.
    assert clean["mismatch_directions"]["time_dir"]["previous->none"] == 9
    assert clean["mismatch_directions"]["time_dir"]["following->none"] == 8
    assert clean["mismatch_directions"]["polarity"]["negative->positive"] == 11


def test_translation_failures_are_open_lexemes():
    result = json.loads((RESULTS / "frontier_analysis.json").read_text(encoding="utf-8"))
    by = result["open_domain_dissection"]["clean_realized_by_condition"]
    for cond in ("t1_ko", "t1_zh", "t1_de", "t1_ar"):
        row = by[cond]
        assert row["n"] == 92
        # cat4 survives; the failures are open-lexeme failures.
        assert row["cat4_pass"] >= 85
        assert row["fail_kind"]["open_only"] >= 34
        assert row["fail_kind"]["closed_only"] <= 2
        assert row["field_mismatches_in_fails"]["agent"] >= 34
    # Paraphrase fails on an open lexeme in every one of its failures.
    para = by["para"]
    assert para["core6_fails"] == 87
    assert para["fail_kind"]["open_only"] + para["fail_kind"]["both"] == 87
    assert para["field_mismatches_in_fails"]["predicate"] == 85


def test_predicate_edit_is_rejected_in_the_open_domain():
    result = json.loads((RESULTS / "frontier_analysis.json").read_text(encoding="utf-8"))
    ed = result["open_domain_edits"]
    assert ed["core6"]["predicate"]["n"] == 14
    assert ed["core6"]["predicate"]["false_accept"] == 0.0
    assert ed["core6"]["predicate"]["reads_edit"] == 0.857143
    assert ed["full9"]["predicate"]["false_accept"] == 0.0
    assert ed["core6"]["time_dir"]["false_accept"] == 0.384615


def test_contract_frontier_exchange_rates():
    result = json.loads((RESULTS / "frontier_analysis.json").read_text(encoding="utf-8"))
    cf = result["contract_frontier"]
    loo = cf["leave_one_out"]
    assert loo["agent"]["bits_bought"] > 1.8
    assert abs(loo["agent"]["loss_bits_spent"] - 0.122956213) < 1e-9
    assert loo["predicate"]["bits_bought"] == 0.0
    assert cf["add_one"]["modality"]["bits_bought"] > 1.0
    assert cf["full9_over_core6"]["bits_bought"] > 2.1
    assert abs(cf["full9_over_core6"]["loss_bits_spent"] - 0.7) < 1e-3


def test_ci_widths_are_recorded():
    result = json.loads((RESULTS / "frontier_analysis.json").read_text(encoding="utf-8"))
    widths = result["ci_widths"]["open_domain"]
    for cname in ("cat4", "cat6", "core6", "full9"):
        assert 0.05 < widths[cname]["translated"]["width"] < 0.10
    assert result["ci_widths"]["matched_fpr"]["meaning-digest"]["ko"]["width"] < 0.02
