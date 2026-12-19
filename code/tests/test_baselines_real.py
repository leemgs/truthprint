"""Tests for the real head-to-head baseline scorer (W4).

Uses a synthetic fixture with a known structure -- a token-level method that
detects on clean text but collapses after translation, and a meaning-level
method that survives -- to check that the scorer computes TPR@FPR, thresholds,
and AUC correctly. It asserts the arithmetic, not the science.
"""
import json
import random

from scripts.eval_baselines_real import (score, merge_truthprint, robustness,
                                          _threshold_at_fpr, _auc, _pr_auc,
                                          _mcnemar_exact, Z_1PCT)


def _fixture(seed=0):
    rng = random.Random(seed)
    recs = []
    # null population (unwatermarked) ~ N(0,1)
    for i in range(200):
        for cond in ["clean", "ko"]:
            recs.append({"method": "KGW", "impl": "self-contained KGW",
                         "doc_id": f"N{i}", "condition": cond,
                         "watermarked": False, "score": rng.gauss(0, 1)})
            recs.append({"method": "SemStamp", "impl": "official",
                         "doc_id": f"N{i}", "condition": cond,
                         "watermarked": False, "score": rng.gauss(0, 1)})
    # KGW: strong on clean, collapses after translation
    for i in range(200):
        recs.append({"method": "KGW", "impl": "self-contained KGW",
                     "doc_id": f"W{i}", "condition": "clean",
                     "watermarked": True, "score": rng.gauss(6, 1)})
        recs.append({"method": "KGW", "impl": "self-contained KGW",
                     "doc_id": f"W{i}", "condition": "ko",
                     "watermarked": True, "score": rng.gauss(0.2, 1)})
        # SemStamp: survives translation
        recs.append({"method": "SemStamp", "impl": "official",
                     "doc_id": f"W{i}", "condition": "clean",
                     "watermarked": True, "score": rng.gauss(6, 1)})
        recs.append({"method": "SemStamp", "impl": "official",
                     "doc_id": f"W{i}", "condition": "ko",
                     "watermarked": True, "score": rng.gauss(5, 1)})
    return recs


def test_threshold_controls_fpr():
    null = [float(i) for i in range(100)]  # 0..99
    thr = _threshold_at_fpr(null, 0.01)
    fp = sum(1 for x in null if x > thr) / len(null)
    assert fp <= 0.01


def test_threshold_matches_bruteforce_scan():
    rng = random.Random(7)
    for n in (35, 350):
        null = [rng.gauss(0, 1) for _ in range(n)]
        s = sorted(null)
        for fpr in (0.0, 0.01, 0.05, 0.5):
            scan = float("inf")
            for cut in s + [float("inf")]:
                if sum(1 for x in s if x > cut) / n <= fpr:
                    scan = cut
                    break
            assert _threshold_at_fpr(null, fpr) == scan


def test_pr_auc_basic():
    assert _pr_auc([3, 4, 5], [0, 1, 2]) == 1.0
    assert _pr_auc([1], [2]) == 0.5
    assert 0.0 <= _pr_auc([0.1, 1.0], [0.5, 0.2]) <= 1.0
    # ties are grouped, so the order of equal scores cannot matter
    assert _pr_auc([1.0, 1.0], [1.0, 1.0]) == 0.5


def test_mcnemar_exact_known_values():
    a = [True] * 13 + [False] * 37
    b = [False] * 50
    assert _mcnemar_exact(a, b)["p_value"] == 2 / 2 ** 13
    a2 = [True] * 12 + [False] * 38
    b2 = [False] * 12 + [True] * 2 + [False] * 36
    assert abs(_mcnemar_exact(a2, b2)["p_value"] - 0.012939453125) < 1e-12
    assert _mcnemar_exact(a, a)["p_value"] == 1.0


def test_robustness_summary_structure():
    rng = random.Random(3)
    recs = []
    for i in range(50):
        for cond in ("clean", "rt", "ko"):
            mean = 6.0 if cond == "clean" else (1.5 if cond == "rt" else 0.1)
            recs.append({"method": "KGW", "impl": "x", "doc_id": f"D{i}",
                         "condition": cond, "watermarked": True,
                         "score": rng.gauss(mean, 1)})
            recs.append({"method": "KGW", "impl": "x", "doc_id": f"N{i}",
                         "condition": cond, "watermarked": False,
                         "score": rng.gauss(0, 1)})
    base = score(recs, fpr=0.01, resamples=40)
    rob = robustness(recs, fpr=0.01, resamples=40, seed=13)
    kgw = rob["methods"]["KGW"]
    assert kgw["threshold"] == base["methods"]["KGW"]["threshold"]
    assert kgw["n_null"] == base["methods"]["KGW"]["n_null"]
    ci = kgw["threshold_bootstrap"]["ci95"]
    assert ci[0] <= kgw["threshold"] <= ci[1]
    rt = kgw["conditions"]["rt"]
    jc = rt["tpr_at_1pct_fpr_joint_ci"]
    assert jc[0] == rt["tpr_at_1pct_fpr"][0] and jc[1] <= jc[0] <= jc[2]
    assert "pr_auc" in rt and "tpr_at_5pct_fpr" in rt
    z_hits = sum(r["score"] > Z_1PCT for r in recs
                 if r["condition"] == "rt" and r["watermarked"])
    assert rt["tpr_at_fixed_z_1pct"][0] == z_hits / 50
    assert "rt_vs_ko" in kgw["paired_mcnemar_doc_level"]
    assert "1.645" in kgw["threshold_sensitivity"]
    # deterministic given the seed
    assert json.dumps(robustness(recs, resamples=40, seed=13)) == json.dumps(rob)


def test_auc_monotone():
    assert _auc([3, 4, 5], [0, 1, 2]) == 1.0
    assert _auc([0, 1, 2], [0, 1, 2]) == 0.5


def test_token_method_collapses_semantic_survives():
    out = score(_fixture(), fpr=0.01)
    kgw = out["methods"]["KGW"]["conditions"]
    sem = out["methods"]["SemStamp"]["conditions"]
    # KGW: high TPR on clean, near-zero after translation.
    assert kgw["clean"]["tpr_at_fpr"][0] > 0.9
    assert kgw["ko"]["tpr_at_fpr"][0] < 0.2
    # SemStamp: retains detection after translation.
    assert sem["ko"]["tpr_at_fpr"][0] > 0.8
    # AUC sanity: KGW clean near 1, KGW translated near 0.5.
    assert kgw["clean"]["roc_auc"][0] > 0.98
    assert abs(kgw["ko"]["roc_auc"][0] - 0.5) < 0.1


def test_merge_truthprint(tmp_path):
    prov = {"contracts": {"core6": {"conditions": {
        "ko": {"sentence_tpr": [0.9675, 0.95, 0.98],
               "document_attribution": [1.0, 0.93, 1.0], "n_sent": 800},
    }}}}
    p = tmp_path / "prov.json"
    p.write_text(json.dumps(prov), encoding="utf-8")
    out = score(_fixture(), fpr=0.01)
    merge_truthprint(out, p, contract="core6")
    key = "Truthprint (meaning-digest, core6)"
    assert key in out["methods"]
    assert out["methods"][key]["conditions"]["ko"]["tpr_at_fpr"][0] == 0.9675
