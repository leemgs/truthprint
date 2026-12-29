"""R24: open-domain reliability audit, local cost benchmark, and TPH-001..050 human returns.

Pins the committed R24 files:
  * ``paper/results/r24_reliability.{json,md}`` — independent re-aggregation of
    the 7,070 committed Wikipedia extraction rows (72/72 checks match
    ``realdoc_2b.json``);
  * ``paper/results/r24_cost_benchmark.{json,md}`` — local CPU latency/storage
    benchmark at 1K/10K/100K ledger records and measured GPU extraction
    throughput from the committed realdoc_2b run record;
  * ``paper/results/human_validation_tph/`` — the two returned independent
    human sheets (originals, hashes), official scoring-20261229-corrected.json, key and
    A1 reference labels; the reproducer reproduces the official scoring.
No model, no network.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
CODE = Path(__file__).resolve().parents[1]
PAPER = RESULTS.parent
HUM = RESULTS / "human_validation_tph"


def _load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def test_r24_reliability_reaggregation_and_committed_match():
    d = _load("r24_reliability.json")
    v = d["verification"]
    assert v["all_match_committed"] is True
    assert v["n_checks"] == 72 and v["n_failed"] == 0
    cov = d["coverage_and_abstentions"]
    assert cov["total_extraction_rows"] == 7070
    assert cov["total_planned_rows"] == 8160
    assert cov["total_missing_rows"] == 1090
    assert cov["by_extractor"]["X1"] == 6160 and cov["by_extractor"]["X2"] == 910
    abst = cov["translation_abstentions"]["X1"]["total"]
    assert (abst["missing_docs"], abst["doc_language_pairs"]) == (104, 480)
    assert cov["translation_abstentions"]["X1"]["by_language"]["t1_ko"]["missing_docs"] == 30
    assert cov["translation_abstentions"]["X1"]["by_language"]["t1_zh"]["missing_docs"] == 19
    assert cov["translation_abstentions"]["X1"]["by_language"]["t1_de"]["missing_docs"] == 10
    assert cov["translation_abstentions"]["X1"]["by_language"]["t1_ar"]["missing_docs"] == 45
    assert cov["translation_abstentions"]["X2"]["by_language"]["t1_ko"]["missing_docs"] == 5
    ex = d["ladder"]["exclude"]
    assert ex["cat4"]["translated_pooled"]["sentence_tpr"]["rate"] == 0.539096
    assert ex["cat4"]["translated_pooled"]["doc_attribution"]["rate"] == 0.672872
    assert ex["core6"]["translated_pooled"]["sentence_tpr"]["rate"] == 0.031915
    assert ex["core6"]["translated_pooled"]["doc_attribution"]["rate"] == 0.0
    assert d["doc_null"]["exclude"]["cat4"]["false_pairs"] == 57306
    assert d["doc_null"]["exclude"]["core6"]["false_pairs"] == 40
    assert d["x2_doc_null"]["exclude"]["core6"]["false_pairs"] == 0
    assert d["x2_doc_null"]["exclude"]["core6"]["pairs"] == 1368


def test_r24_cross_extractor_and_stability():
    d = _load("r24_reliability.json")
    ag = d["cross_extractor"]["clean_agreement_strict"]
    assert ag["n_sentences"] == 190
    assert ag["cat4_exact"]["hits"] == 84
    assert ag["core6_exact"]["hits"] == 19
    assert ag["full9_exact"]["hits"] == 6
    assert round(ag["cat4_exact"]["rate"], 3) == 0.442
    assert round(ag["core6_exact"]["rate"], 3) == 0.100
    assert round(ag["closed_cat4_fields_mean"], 3) == 0.828
    assert round(ag["open_core6_fields_mean"], 3) == 0.400
    assert ag["per_field"]["agent"]["hits"] == 81
    assert ag["per_field"]["patient"]["hits"] == 54
    assert ag["per_field"]["predicate"]["hits"] == 93
    st = d["stability"]
    c4 = st["cat4"]
    assert c4["x1_per_language_sentence_tpr"] == {
        "t1_ko": 0.511111, "t1_zh": 0.570297, "t1_de": 0.541818, "t1_ar": 0.526667}
    assert c4["x1_sentence_tpr_std"] == 0.02184
    assert c4["x1_doc_attribution_min_max_range"][:2] == [0.633333, 0.712871]
    c6 = st["core6"]
    assert c6["x1_sentence_tpr_min_max_range"][:2] == [0.016, 0.038614]
    assert c6["x1_doc_attribution_mean_std"] == 0.0
    # closed template vs open-domain LLM vs Wikipedia anchors
    gap = d["closed_open_gap"]
    assert gap["closed_template"]["cat4"]["doc_attribution_nested_cv"] == 0.993333
    assert gap["closed_template"]["core6"]["doc_attribution_pooled_in_sample"] == 0.96
    assert round(gap["open_domain_llm"]["cat4"]["translated_doc_attribution"], 3) == 1.0
    assert round(gap["open_domain_llm"]["core6"]["translated_doc_attribution"], 3) == 0.25


def test_r24_reliability_recomputes_offline(tmp_path):
    out = tmp_path / "rel"
    r = subprocess.run([sys.executable, str(CODE / "scripts" / "eval_r24_reliability.py"),
                        "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "all_match_committed=True (72/72)" in r.stdout
    d = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert d["verification"]["all_match_committed"] is True


def test_r24_cost_benchmark_results():
    d = _load("r24_cost_benchmark.json")
    assert set(d["by_ledger_size"]) == {"1000", "10000", "100000"}
    for n in ("1000", "10000", "100000"):
        e = d["by_ledger_size"][n]
        assert e["records"] == int(n) and e["documents"] == int(n) // 10
        assert e["index_unique_digests"] == int(n) and e["index_max_bucket"] == 1
        for key in ("typed_predicate_verify_mac_id_addressed", "digest_index_lookup_id_free",
                    "normalize_digest"):
            s = e[key]
            assert 0 < s["p50_ms_per_doc"] <= s["p95_ms_per_doc"] <= s["p99_ms_per_doc"]
            assert s["p99_ms_per_doc"] < 1.0  # sub-millisecond verification path
            assert s["n_samples"] == 1000
        st = e["storage"]
        assert st["full_record_json_bytes_per_record"] == 151.0
        assert st["tag_only_json_bytes_per_record"] == 75.0
        assert 40 < st["full_record_zlib9_ledger_bytes_per_record"] < 60
        assert 5 < st["tag_only_zlib9_ledger_bytes_per_record"] < 15
        c = e["correctness"]
        assert c["mac_doc_attribution_rate"] == 1.0
        assert c["idfree_own_doc_attributed_rate"] == 1.0
        assert c["single_sentence_tamper_rejected_rate"] == 1.0
    gpu = d["gpu_extraction_throughput"]
    assert gpu["duration_s"] == 25680 and gpu["sentences"] == 4166 and gpu["batches"] == 696
    assert gpu["sec_per_doc"] == 61.64 and gpu["docs_per_h"] == 58.4
    assert gpu["gpu_sec_per_doc"] == 123.28
    assert gpu["single_gpu_continuation"]["sec_per_doc"] == 42.42
    assert gpu["file_total_extraction_rows"] == 7070
    cc = d["cloud_cost_reference"]
    assert "ASSUMPTION" in cc["label"] and "NOT a measured bill" in cc["label"]
    assert cc["assumed_usd_per_t4_gpu_hour"] == 0.5
    assert cc["measured_gpu_hours_per_doc"] == 0.03424
    assert d["summary"]["extraction_over_verify_ratio_at_p50"] > 100000


def test_r24_cost_benchmark_smoke(tmp_path):
    out = tmp_path / "cost"
    r = subprocess.run([sys.executable, str(CODE / "scripts" / "eval_r24_cost_benchmark.py"),
                        "--out", str(out), "--sizes", "1000", "--samples", "50"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    d = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    e = d["by_ledger_size"]["1000"]
    assert e["storage"]["full_record_json_bytes_per_record"] == 151.0
    assert e["correctness"]["mac_doc_attribution_rate"] == 1.0


# --------------------------------------------------------------------------- #
# TPH-001..050 returned independent human annotations
# --------------------------------------------------------------------------- #
HUM_A = HUM / "Annotator_A_completed-b76d239ddc5943b893483450f26c21e0.csv"
HUM_B = HUM / "Annotator_B_completed-b581f43c4c7d46f4b66968acd1aafa93.csv"
SHA_A = "7b5730d1564324ef73f25da2859513d381b314ee945275267a12bed5e9c76f6c"
SHA_B = "28be03553eb308c36fd24f4d91a0e39f3212c8f0206edbdc4ff24497bdcb7527"


def _rows(path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def test_human_validation_originals_preserved_verbatim():
    assert hashlib.sha256(HUM_A.read_bytes()).hexdigest() == SHA_A
    assert hashlib.sha256(HUM_B.read_bytes()).hexdigest() == SHA_B
    a, b = _rows(HUM_A), _rows(HUM_B)
    assert len(a) == len(b) == 50
    assert [r["tph_id"] for r in a] == [f"TPH-{i:03d}" for i in range(1, 51)]
    assert all(r["annotator_id"] == "Annotator_A" for r in a)
    assert all(r["annotator_id"] == "Annotator_B" for r in b)
    assert all(r["semantic_preservation"] == "1" for r in a + b)
    # exact disagreement cells in the returned originals: TPH-002 fluency, TPH-042 acc_attribution
    A = {r["tph_id"]: r for r in a}
    B = {r["tph_id"]: r for r in b}
    assert A["TPH-002"]["fluency"] == "4" and B["TPH-002"]["fluency"] == "5"
    assert A["TPH-042"]["acc_attribution"] == "0" and B["TPH-042"]["acc_attribution"] == "1"
    assert A["TPH-042"]["field_accuracy"] == "8" and B["TPH-042"]["field_accuracy"] == "9"
    assert A["TPH-001"]["fluency"] == B["TPH-001"]["fluency"] == "5"
    assert A["TPH-041"]["acc_attribution"] == B["TPH-041"]["acc_attribution"] == "1"
    # seven notes, same seven items for both annotators
    notes_a = {r["tph_id"] for r in a if r["notes"].strip()}
    notes_b = {r["tph_id"] for r in b if r["notes"].strip()}
    assert notes_a == notes_b and len(notes_a) == 7
    assert notes_a == {"TPH-004", "TPH-016", "TPH-017", "TPH-032", "TPH-039", "TPH-042", "TPH-045"}


def test_human_validation_scoring_official_values_and_reproduction(tmp_path):
    official = json.loads((HUM / "scoring-20261229-corrected.json").read_text(encoding="utf-8"))
    assert official["status"] == "HUMAN_ANSWERS_PRESENT"
    assert official["human_answers"] is True
    assert official["n_human_annotators_with_data"] == 2
    assert official["human_annotation_cells_total"] == 1100
    pair = official["iaa"]["pairs"]["Annotator_A vs Annotator_B"]
    assert pair["semantic_preservation"]["kappa"] is None
    assert pair["semantic_preservation"]["raw_agreement"] == 1.0
    assert pair["semantic_preservation"]["paired_counts"] == {"00": 0, "01": 0, "10": 0, "11": 50}
    assert pair["acc_fields"]["pooled"]["kappa"] == 0.908
    assert pair["acc_fields"]["pooled"]["raw_agreement"] == 0.9978
    assert pair["acc_fields"]["pooled"]["n"] == 450
    assert pair["field_accuracy"]["quadratic_weighted_kappa"] == 0.898
    assert pair["field_accuracy"]["pearson"] == 0.9027
    assert pair["field_accuracy"]["spearman"] == 0.9027
    assert pair["field_accuracy"]["mean_abs_diff"] == 0.02
    assert pair["fluency"]["quadratic_weighted_kappa"] == 0.9634
    assert pair["fluency"]["spearman"] == 0.9591
    assert official["iaa"]["multi_rater"]["semantic_preservation"]["krippendorff_alpha_nominal"] is None
    assert official["iaa"]["multi_rater"]["acc_pooled_krippendorff_alpha_nominal"] == 0.0428
    assert official["adjudication"]["adjudication_required"] is False
    pa = official["iaa"]["per_annotator"]["Annotator_A"]
    pb = official["iaa"]["per_annotator"]["Annotator_B"]
    assert (pa["field_accuracy_mean"], pb["field_accuracy_mean"]) == (8.88, 8.9)
    assert (pa["fluency_mean"], pb["fluency_mean"]) == (4.62, 4.64)
    hg = official["human_vs_gold_auto_match"]
    assert hg["Annotator_A"]["field_accuracy_vs_trans_field_match_count"]["pearson"] == 0.116
    assert hg["Annotator_B"]["field_accuracy_vs_trans_field_match_count"]["pearson"] == 0.0846
    a1 = official["human_vs_LLM_assistant_A1"]
    assert a1["source_of_labels"] == "LLM assistant A1 (NOT a human annotator)"
    assert a1["Annotator_A"]["semantic_preservation"]["kappa"] == 0.0
    assert a1["Annotator_A"]["acc_fields_pooled"]["kappa"] == 0.2747
    assert a1["Annotator_A"]["field_accuracy"]["quadratic_weighted_kappa"] == 0.2898
    assert a1["Annotator_B"]["acc_fields_pooled"]["kappa"] == 0.1421
    assert a1["Annotator_B"]["field_accuracy"]["quadratic_weighted_kappa"] == 0.1791
    # reproduce the official scoring from the preserved originals + key/A1 files
    out = tmp_path / "score"
    r = subprocess.run([
        sys.executable, str(CODE / "scripts" / "score_tph_human.py"),
        "--kit-dir", str(HUM), "--annotator-files", str(HUM_A), str(HUM_B),
        "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    repro = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    official_cmp = dict(official)
    repro_cmp = dict(repro)
    official_cmp.pop("kit_dir")
    repro_cmp.pop("kit_dir")

    def _close(a, b, path=""):
        if isinstance(a, dict) and isinstance(b, dict):
            assert a.keys() == b.keys(), (path, a.keys() ^ b.keys())
            for k in a:
                _close(a[k], b[k], f"{path}.{k}")
        elif isinstance(a, list) and isinstance(b, list):
            assert len(a) == len(b), (path, len(a), len(b))
            for i, (x, y) in enumerate(zip(a, b)):
                _close(x, y, f"{path}[{i}]")
        elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
            assert math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12), (path, a, b)
        else:
            assert a == b, (path, a, b)

    # Python 3.11 vs 3.12 can differ by 1 ULP in float accumulation order; all
    # counts, labels and statistics are identical.
    _close(repro_cmp, official_cmp)
