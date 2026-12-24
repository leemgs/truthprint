"""Strengthening results (estimator audit, corpus reconciliation, same-text
baselines, MAC adversarial, open taxonomy, paraphrase stress).

Pins the committed JSONs of the strengthening work
(estimator_audit, corpus_reconciliation, same_text_baselines,
mac_adversarial, open_taxonomy, paraphrase_stress) and the paper
strings that quote them.
"""
import importlib.util
import json
import math
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _mod(name):
    path = Path(__file__).resolve().parents[1] / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_estimator_audit_separates_plugin_and_bias_corrected():
    d = _load("estimator_audit.json")
    c = d["contracts"]["core6"]
    # plug-in Rényi-2 (7.29 bits) vs bias-corrected floor (5.15e-3 -> 7.60 bits)
    assert abs(c["H2_hat"] - 7.289) < 1e-2
    assert abs(c["c_hat"] - 2 ** (-c["H2_hat"])) < 1e-5
    assert abs(c["f_C"] - 5.150e-3) < 1e-5
    assert abs(c["H2_deg"] - 7.601) < 1e-2
    assert abs(c["H2_deg"] - math.log2(1.0 / c["f_C"])) < 1e-5
    assert abs(c["identity_gap"] - (1 - c["f_C"]) / 800) < 1e-6
    chk = d["core6_identity_check"]
    assert chk["H2_deg_equals_crossover"] is True
    assert abs(chk["2^-H2_hat"] - 6.394e-3) < 1e-5
    assert c["ci"]["f_C_lo"] < c["f_C"] < c["ci"]["f_C_hi"]
    # generator replicates around the uniform 1/192 value
    g = d["generator_replicates"]["contracts"]["core6"]
    assert abs(g["f_C"]["mean"] - 1 / 192) < 2e-4
    # non-uniform probe: correction removes most of the plug-in bias
    rows = [r for r in d["nonuniform_probe"]["rows"] if r["K"] == 192 and r["n"] == 800]
    for r in rows:
        assert abs(r["corrected_rel_bias"]) < abs(r["plugin_rel_bias"])


def test_corpus_reconciliation_table6_vs_sec83():
    d = _load("corpus_reconciliation.json")
    assert d["primary"]["committed_check"]["matches"] is True
    assert d["secondary_w4"]["committed_check"]["matches"] is True
    assert d["overlap"]["shared_doc_fact_sets"] == 0
    assert d["overlap"]["shared_source_sentences"] == 0
    p = d["primary"]["contracts"]["core6"]
    s = d["secondary_w4"]["contracts"]["core6"]
    # primary realmt_b2: 0.90-1.00 doc, 0.619-0.901 sentence TPR
    assert abs(p["doc_attr_range"][0] - 0.90) < 1e-9
    assert abs(p["doc_attr_range"][1] - 1.00) < 1e-9
    assert abs(p["sentence_tpr_range"][0] - 0.61875) < 1e-6
    assert abs(p["sentence_tpr_range"][1] - 0.90125) < 1e-6
    # W4 independent draw: 0.660-1.000 doc, 0.541-0.955 sentence TPR
    assert abs(s["doc_attr_range"][0] - 0.66) < 1e-9
    assert abs(s["doc_attr_range"][1] - 1.00) < 1e-9
    assert abs(s["sentence_tpr_range"][0] - 0.54125) < 1e-6
    assert abs(s["sentence_tpr_range"][1] - 0.955) < 1e-6
    ar = d["comparison_secondary_minus_primary"]["core6"]["ar"]
    assert abs(ar["diff_doc"] - (-0.24)) < 1e-9
    assert ar["fisher_doc_p"] < 0.01


def test_same_text_deterministic_baselines_on_realmt_b2():
    d = _load("same_text_baselines.json")
    assert d["source_extraction_reproduces_gold"] == 1.0
    md = d["conditions"]
    for cond in ("rt", "ko", "hi", "zh", "ar", "de"):
        m = md[cond]["meaning-digest"]
        assert m["null_doc_false_pairs"] == 0
        assert 0.6 <= m["sentence_tpr"] <= 0.91
        # deterministic baselines do not survive translation at matched 1% FPR
        for base in ("SimHash-token", "MinHash-char3", "exact-hash"):
            assert md[cond][base]["doc_attribution"][0] <= 0.04
    # the zero-survival exact hash rejects tampering; fuzzy stands do not
    assert d["tamper_rejection"]["exact-hash"][0] == 1.0
    assert d["tamper_rejection"]["SimHash-token"][0] == 0.0


def test_mac_adversarial_simulation_numbers():
    d = _load("mac_adversarial.json")
    for cond, row in d["replay_swap"].items():
        assert row["nonce_mismatch_accept"][0] == 0.0
        assert row["sent_swap_accept"][0] < 0.02
    assert d["idfree_cross_document"]["pooled_false_pairs"] == 0
    assert d["idfree_cross_document"]["pooled_pairs"] == 14700
    assert d["nonce"]["fresh_nonce_per_doc_duplicate_tags"] == 0
    nre = d["nonce"]["reuse_same_k_n_same_local_id_tag_collision_share"][0]
    assert 0.004 <= nre <= 0.008
    assert d["key_compromise"]["forged_accept_with_key"][0] == 1.0
    assert d["key_compromise"]["random_tag_accept_without_key"][0] == 0.0
    rc = d["repeated_contract"]
    assert abs(rc["exact_uniform"]["1"]["pair_false_attribution"] - 1.28e-5) < 1e-7
    assert abs(rc["exact_uniform"]["16"]["pair_false_attribution"] - 8.02e-2) < 1e-3
    assert rc["splice_document_rule_ideal"]["8"]["share_both"] == 1.0
    assert rc["splice_document_rule_ideal"]["9"]["share_a"] == 1.0
    assert rc["splice_document_rule_ideal"]["9"]["share_b"] == 0.0
    # module-level exact model reproduces the committed dependence_budget values
    mod = _mod("eval_mac_adversarial")
    exact = mod.occupancy_enumeration()
    for s in ("1", "2", "4", "8", "16"):
        assert abs(exact[s]["pair_false_attribution"]
                   - rc["exact_uniform"][s]["pair_false_attribution"]) < 1e-12


def test_open_domain_document_taxonomy_matches_table_3():
    d = _load("open_taxonomy.json")
    sl = d["sentence_level"]
    assert abs(sl["core6"]["para"]["rate"][0] - 0.042) < 1e-3
    assert abs(sl["core6"]["clean"]["rate"][0] - 0.767) < 1e-3
    dl = d["document_level"]
    assert abs(dl["core6"]["trans_pooled"]["rate"][0] - 0.250) < 1e-3
    assert abs(dl["full9"]["trans_pooled"]["rate"][0] - 0.062) < 1e-3
    assert dl["full9"]["trans_pooled"]["attributed"] == 3
    assert dl["cat4"]["trans_pooled"]["attributed"] == 48
    assert d["full9_attributed_units"] == ["ko:OD07", "ar:OD05", "ar:OD07"]
    # document-level failure taxonomy: open lexeme majority dominates core6
    ft = d["failure_taxonomy"]["core6"]["para"]
    assert ft["failed_units"] == 12
    assert ft["majority_cause_counts"].get("open_only", 0) >= 10


def test_paraphrase_stress_curve_follows_field_product_boundary():
    d = _load("paraphrase_stress.json")
    a = d["families"]["A_open_lexemes"]
    b = d["families"]["B_wider_wording"]
    # open-lexeme perturbation: cat4 stays perfect, core6/full9 collapse
    assert a["0.0"]["sentence_tpr"]["cat4"] == 1.0
    assert a["0.25"]["sentence_tpr"]["cat4"] == 1.0
    assert a["1.0"]["sentence_tpr"]["core6"] == 0.0
    assert a["1.0"]["sentence_tpr"]["full9"] == 0.0
    assert a["0.25"]["sentence_tpr"]["core6"] < a["0.0"]["sentence_tpr"]["core6"]
    # wider wording perturb breaks the closed tier too
    assert b["1.0"]["sentence_tpr"]["cat4"] == 0.0
    # measured TPR matches the product-of-recovery boundary prediction closely
    for fam in (a, b):
        for p in ("0.25", "0.5", "0.75"):
            c = fam[p]
            for contract in ("core6", "full9"):
                meas = c["sentence_tpr"][contract]
                pred = c["predicted_tpr_field_product"][contract]
                assert abs(meas - pred) <= 0.02 + 0.02 * pred, (p, contract, meas, pred)


def test_paper_quotes_strengthening_numbers_and_estimator_separation():
    tex = _paper_tex()
    # estimator separation picked up in the body
    assert "bias-corrected" in tex
    assert "plug-in" in tex.lower()
    for s in ("f_{\\mathcal C}{=}5.15\\times10^{-3}", "7.60"):
        assert s in tex, s
    # Table 6 footnote / results map and new appendix results are referenced
    for s in ("tab:resultsmap", "tab:fprsummary", "app:estimator",
              "app:recon", "app:stb", "app:mac", "app:opentaxonomy",
              "app:stress", "app:artifact"):
        assert s in tex, s
