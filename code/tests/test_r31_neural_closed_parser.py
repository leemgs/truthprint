"""Tests for the add-on 2027-01-01 measurements (local neural frontend, fair keyed baseline)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
REPO = CODE.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "scripts"))

import eval_keyed_record_baseline as kb  # noqa: E402
import eval_neural_closed_parser as ncp  # noqa: E402

RES = REPO / "paper/results"


def test_local_neural_frontend_scores_match_committed_results():
    recs = json.loads((RES / "neural_closed_qwen3_06b/extractions.json").read_text(encoding="utf-8"))
    res = ncp.score(recs)
    stored = json.loads((RES / "neural_closed_qwen3_06b/results.json").read_text(encoding="utf-8"))
    assert res == stored
    assert res["sentence"]["n"] == 4800
    assert res["document"]["complete_units"] == 300
    assert res["sentence"]["all_exact"]["k"] == 0
    assert res["document"]["attribution"]["cat4"]["k"] == 6
    assert res["document"]["attribution"]["core6"]["k"] == 0
    assert abs(res["sentence"]["authentication"]["cat4"]["rate_ci"][0] - 0.1869) < 1e-4
    assert abs(res["sentence"]["field_recovery"]["polarity"]["rate_ci"][0] - 0.7154) < 1e-4


def test_fair_keyed_baseline_is_decision_equivalent():
    d = json.loads((RES / "keyed_record_baseline.json").read_text(encoding="utf-8"))
    assert d["summary"]["disagreements"] == 0
    assert d["summary"]["decision_pairs"] == 48000
    assert d["summary"]["agreement"] == 1.0
    c = d["closed_domain_authentication"]["contracts"]
    assert c["cat4"]["tt_rate"] == c["cat4"]["kre_rate"] and abs(c["cat4"]["tt_rate"] - 0.9179) < 1e-4
    assert c["core6"]["tt_rate"] == c["core6"]["kre_rate"] and abs(c["core6"]["tt_rate"] - 0.74) < 1e-6
    e = d["edited_tamper_false_accept"]["contracts"]
    assert e["core6"]["in_contract"]["tt_accept"] == e["core6"]["in_contract"]["kre_accept"] == 7
    assert abs(e["full9"]["tt_accept_rate"] - 0.009375) < 1e-6
    assert d["closed_domain_authentication"]["surface_exact_baseline"]["k"] == 1


def test_soft_contract_frontier_no_usable_point():
    d = json.loads((RES / "soft_contract.json").read_text(encoding="utf-8"))
    for corpus in ("neural_closed_qwen3_06b", "wikipedia_realdoc_x1"):
        for c in d[corpus]["frontier"].values():
            for r in c["thresholds"].values():
                assert r["usable_doc_tpr>=0.5_and_false_pair<=0.01"] is False
    neural_cat4 = d["neural_closed_qwen3_06b"]["frontier"]["cat4"]["thresholds"]
    assert neural_cat4["k=4"]["sentence_tpr_kn"] == [897, 4800]
    assert neural_cat4["k=3"]["doc_tpr_kn"] == [247, 300]
    assert neural_cat4["k=3"]["doc_false_pair_kn"][0] == 87114
    wiki_cat4 = d["wikipedia_realdoc_x1"]["frontier"]["cat4"]["thresholds"]["k=4"]
    assert abs(wiki_cat4["doc_false_pair_rate"][0] - 0.7822) < 1e-3
    edited = d["lexicon_edited_tamper_soft"]["contracts"]
    assert edited["cat4"]["k=3"]["kn"] == [2257, 2400]
    assert edited["core6"]["k=5"]["kn"] == [2309, 3000]
