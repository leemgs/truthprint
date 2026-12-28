"""Held-out / out-of-vocabulary / baseline results and the cache-schema audit.

Pins the committed JSONs of the 2026-12-24 novelty work
(``holdout_generalization.json``, ``paraphrase_baselines.json``,
``cluster_bootstrap.json``, ``cache_schema_audit.json``) and the body numbers
that quote them in the ACL source.
"""
import hashlib
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_holdout_nested_selection_and_oov_numbers():
    d = _load("holdout_generalization.json")
    n = d["nested_doc_cv"]
    h = n["heldout_doc_attribution"]
    assert h["hits"] == 298 and h["n_doc_condition_units"] == 300
    assert abs(h["pooled"] - h["hits"] / h["n_doc_condition_units"]) < 1e-6
    assert sum(n["selection_counts"].values()) == n["n_folds"] == 10
    assert n["selection_counts"].get("cat4", 0) == 9
    assert n["in_sample_oracle_same_rule"]["contract"] == "cat4"
    assert n["in_sample_oracle_same_rule"]["doc_attribution"] == 1.0
    assert abs(n["selection_optimism"] - 0.006667) < 1e-5
    lo = d["nested_lolo"]
    assert sum(lo["selection_counts"].values()) == 6
    assert lo["heldout_doc_attribution_min"] >= 0.98
    assert d["nested_fixed_core6_threshold"]["threshold_counts"] == {"0.375": 10}
    assert d["nested_fixed_core6_threshold"]["heldout_doc_attribution"]["hits"] == 299
    od = d["open_domain_nested"]
    assert od["selection_counts"] == {"cat4": 12}
    assert od["heldout_doc_attribution"]["hits"] == 71
    vh = d["vocab_holdout"]
    assert vh["id"]["sentence_tpr"]["cat4"] == vh["ood_both_entities"]["sentence_tpr"]["cat4"]
    assert vh["ood_both_entities"]["sentence_tpr"]["core6"] == 0.0
    assert vh["ood_both_entities"]["sentence_tpr"]["cat4"] > 0.9
    assert vh["ood_entity_marker_rate"]["ood_both_entities"] == 0.0
    assert vh["ood_both_entities"]["field_recovery"]["agent"] == 0.0
    assert vh["ood_both_entities"]["field_recovery"]["patient"] == 0.0
    # coverage curve: cat4 constant, core6 linear in coverage
    curve = d["vocab_coverage_curve"]
    cat4 = [r["contracts"]["cat4"]["mean"] for r in curve]
    assert max(cat4) - min(cat4) < 1e-9
    core = [r["contracts"]["core6"]["mean"] for r in curve]
    for r, v in zip(curve, core):
        assert abs(v - 0.74 * r["coverage_fraction"]) < 1e-3
    # contract floors reproduce the paper's core6 numbers
    assert abs(d["contracts"]["core6"]["H2_bits"] - 7.289122) < 1e-5
    assert abs(d["contracts"]["core6"]["collision_prob"] - 0.005150187735) < 1e-5

    tex = _paper_tex()
    for s in ("$298/300{=}0.993$", "AUROC is $0.000$--$0.708$", "$0.82$--$1.00$",
              "\\label{sec:holdout}", "\\label{tab:holdout}", "\\label{app:holdout}",
              "\\label{cor:boundary}", "\\label{fig:frontierbody}"):
        assert s in tex, s


def test_paraphrase_baselines_numbers():
    d = _load("paraphrase_baselines.json")
    tp = d["truthprint"]
    for fam in d["config"]["benign_families"]:
        assert all(v == 1.0 for v in tp[fam]["auth_rate"].values()), fam
    for c, v in tp["tamper"]["tamper_rejection"].items():
        assert v["rejection"] == 1.0 and v["n_edits_in_contract"] > 0, c
    assert tp["ood_entity"]["auth_rate"]["cat4"] == 1.0
    assert tp["ood_entity"]["auth_rate"]["core6"] == 0.0
    assert tp["ood_predicate"]["auth_rate"]["cat4"] == 1.0
    assert tp["ood_predicate"]["auth_rate"]["core6"] == 0.0
    assert tp["ood_time"]["auth_rate"]["cat4"] == 0.0
    assert abs(tp["ood_attr"]["auth_rate"]["cat4"] - 0.336) < 1e-3
    for m, row in d["baselines"].items():
        b = row["by_benign_family"]["benign_combo"]
        assert 0.0 <= b["auroc_vs_tamper"] <= 1.0
        assert 0.82 <= b["tamper_accept_at_95benign"] <= 1.0
    assert d["baselines"]["tfidf_word_cosine"]["by_benign_family"]["benign_combo"]["tamper_accept_at_95benign"] == 0.82125
    assert d["config"]["n"] == 800


def test_cluster_bootstrap_and_independent_document_recheck():
    d = _load("cluster_bootstrap.json")
    b = d["bootstrap"]
    assert b["document_attribution"]["core6"]["pooled"][0] == 0.96
    assert b["document_attribution"]["cat4"]["pooled"][0] == 1.0
    assert b["sentence_tpr"]["core6"]["pooled"] == 0.74
    assert b["sentence_tpr"]["core6"]["design_effect_var_ratio"] > 1.5
    assert b["paired_contrasts"]["core6_minus_robust7"]["sentence_tpr_delta"][0] == 0.104167
    m = d["matched_fpr_independent"]
    assert m["pooled"]["tp"] == 300 and m["pooled"]["n"] == 300
    assert m["pooled"]["null_fp"]["fp"] == 0 and m["pooled"]["null_fp"]["n"] == 300
    assert m["pooled_threshold_at_1pct"] == 0.0625
    for c, pc in m["per_condition"].items():
        assert pc["tpr_at_pooled_threshold"] == 1.0
        assert pc["null_fp_at_committed_threshold"]["fp"] == 0
    tex = _paper_tex()
    for s in ("$300/300$", "[0.987,1.000]", "threshold $0.0625$"):
        assert s in tex, s


def test_cache_schema_audit_matches_files():
    d = _load("cache_schema_audit.json")
    # R21: 43 + six realdoc_2b JSONL files (2B Wikipedia stress test)
    assert d["summary"]["files"] == 49 == d["config"]["n_jsonl_files"]
    assert d["summary"]["files_with_model_field"] == 10
    assert d["summary"]["files_with_any_identifier_field"] == 19
    assert d["summary"]["files_with_response_id"] == 0
    # the single timestamp is the client-side UTC call time `ts` of the 2B raw-reply log
    assert d["summary"]["files_with_timestamp"] == 1
    assert d["summary"]["files_with_provenance_field"] == 1
    assert d["summary"]["files_with_revision_or_snapshot"] == 0
    assert d["summary"]["parse_error_files"] == []
    files = sorted(RESULTS.rglob("*.jsonl"))
    assert len(files) == 49
    by_path = {r["path"]: r for r in d["files"]}
    for p in files:
        rel = p.relative_to(RESULTS).as_posix()
        assert rel in by_path, rel
        assert by_path[rel]["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
        assert by_path[rel]["rows"] == sum(1 for l in p.read_text(encoding="utf-8").splitlines() if l.strip())
    md = RESULTS.parent.parent / "CACHE_SCHEMA_AUDIT.md"
    assert md.exists() and "49" in md.read_text(encoding="utf-8")[:400]
