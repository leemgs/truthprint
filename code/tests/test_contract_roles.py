"""Contract roles (W1): nested-holdout headline cat4 vs post-hoc exploratory core6.

Pins ``paper/results/contract_roles.json`` -- recomputed offline from the
committed closed-domain run by ``scripts/eval_contract_roles.py`` -- and the
numbers quoted in the body contract-roles table (``tab:holdout``).
"""
import json
import math
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    return json.loads((RESULTS / "contract_roles.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_contract_roles_in_sample_and_floors():
    d = _load()
    hg = json.loads((RESULTS / "holdout_generalization.json").read_text(encoding="utf-8"))
    c4, c6 = d["contracts"]["cat4"], d["contracts"]["core6"]
    # in-sample pooled sentence TPR with Wilson CI (4,800 sentence-condition items)
    assert abs(c4["sentence_tpr_pooled"] - 4406 / 4800) < 1e-6
    assert abs(c6["sentence_tpr_pooled"] - 3552 / 4800) < 1e-6
    assert abs(c4["sentence_tpr_wilson"][1] - 0.909813) < 1e-5
    assert abs(c6["sentence_tpr_wilson"][2] - 0.752213) < 1e-5
    # document attribution at 8/16 with document-cluster bootstrap CI
    assert abs(c4["doc_attribution_pooled"] - 1.0) < 1e-9
    assert abs(c6["doc_attribution_pooled"] - 0.96) < 1e-9
    assert abs(c6["doc_attribution_cluster_boot_ci"][1] - 0.936667) < 1e-5
    assert abs(c6["doc_attribution_cluster_boot_ci"][2] - 0.98) < 1e-5
    assert c6["doc_attribution_min_condition"] == 0.9
    assert c6["doc_attribution_max_condition"] == 1.0
    # floors: unbiased collision probability f_C and its bits
    assert abs(c4["floor"]["collision_prob"] - hg["contracts"]["cat4"]["collision_prob"]) < 1e-9
    assert abs(c6["floor"]["collision_prob"] - 0.00515) < 1e-5
    assert abs(c4["floor"]["H2_bits_unbiased"] - 5.562448) < 1e-4
    assert abs(c6["floor"]["H2_bits_unbiased"] - 7.601212) < 1e-4
    assert abs(c6["floor"]["H2_bits_plugin"] - 7.289122) < 1e-5


def test_contract_roles_id_addressed_vs_id_free_nulls():
    d = _load()
    c4, c6 = d["contracts"]["cat4"], d["contracts"]["core6"]
    a4, a6 = c4["doc_null_per_pair"], c6["doc_null_per_pair"]
    # id-addressed (entry supplied out of band): P[Bin(16, a) >= 8], a = f + (1-f) 2^-32
    assert 4.4e-10 < a4["id_addressed_8_16"] < 4.5e-10
    assert 6.1e-15 < a6["id_addressed_8_16"] < 6.2e-15
    assert 1.42e-10 < a6["id_addressed_6_16"] < 1.44e-10
    # id-free search: Proposition 4 majority tail with q = 1-(1-f)^16
    assert abs(a4["id_free_8_16"] - 0.061904) < 1e-5
    assert abs(a6["id_free_8_16"] - 1.123e-5) < 1e-7
    assert abs(a6["id_free_6_16"] - 9.9e-4) < 5e-5
    # the id-free tail is the binomial majority rule with q = 1-(1-f)^16
    q = 1 - (1 - c6["floor"]["collision_prob"]) ** 16
    tail = sum(math.comb(16, k) * q ** k * (1 - q) ** (16 - k) for k in range(8, 17))
    assert abs(tail - a6["id_free_8_16"]) < 1e-9
    # id-free specificity must come from the higher-entropy contract
    assert a4["id_free_8_16"] > 1000 * a6["id_free_8_16"]


def test_contract_roles_nested_and_vocab_holdout():
    d = _load()
    n = d["nested"]
    assert n["selection_counts"] == {"cat4": 9, "core6": 1}
    assert n["heldout_doc_attribution"]["hits"] == 298
    assert n["heldout_doc_attribution"]["n_doc_condition_units"] == 300
    assert n["heldout_doc_attribution"]["pooled"] == 0.993333
    assert n["core6_fixed_a_priori"]["threshold_counts"] == {"0.375": 10}
    assert n["core6_fixed_a_priori"]["heldout_doc_attribution"]["hits"] == 299
    v = d["vocab_holdout"]
    assert v["ood_both_entities"]["sentence_tpr"]["cat4"] > 0.9
    assert v["ood_both_entities"]["sentence_tpr"]["core6"] == 0.0
    assert v["ood_any"]["sentence_tpr"]["core6"] < 0.4


def test_contract_roles_table_and_abstract_quote_the_roles():
    tex = _paper_tex()
    for s in (
        "\\label{tab:holdout}",
        "cat4 (nested) & core6 (post hoc)",
        "Nested held-out (doc) & \\multicolumn{2}{c}{0.993 [0.983,1.000]}",
        "core6 a priori $6/16$ (doc) & --- & 0.997 [0.990,1.000]",
        "In-sample $8/16$ (doc) & 1.000 [1.000,1.000] & 0.960 [0.937,0.980]",
        "Sentence TPR & 0.918 [0.910,0.925] & 0.740 [0.727,0.752]",
        "Null/pair id-addr. $8/16$ & $4.4{\\times}10^{-10}$ & $6.1{\\times}10^{-15}$",
        "Sentence FPR ($\\tau{=}32$) & 0.0201 [0.0200,0.0203] & 0.0041 [0.00404,0.00417]",
        "Null/pair id-free $8/16$ & $0.0505^{\\dagger}$ & $1.1{\\times}10^{-5}$",
        "Nested-holdout headline: cat4.",
        "Post-hoc exploratory: core6",
        # R4: the fold sentence moved out of the trimmed Table 1 caption; the
        # same counts remain in the Sec. 8.4 body (nested 9/10, 269/270,
        # remaining core6 fold 29/30 at 6/16, core6 a priori 6/16).
        "It selects cat4 in $9/10$ document folds ($269/270$)",
        "the remaining core6 fold: $29/30$ at $6/16$",
        "fixed a priori, the rule picks $6/16$ and holds $299/300{=}0.997$",
    ):
        assert s in tex, s


def test_contract_roles_single_core6_fold_and_cat4_fold_counts():
    # O3 (R15): the one fold that selects core6 and the pooled cat4-fold count
    d = _load()
    hg = json.loads((RESULTS / "holdout_generalization.json").read_text(encoding="utf-8"))
    folds = hg["nested_doc_cv"]["folds"]
    c4 = [f for f in folds if f["chosen"]["contract"] == "cat4"]
    c6 = [f for f in folds if f["chosen"]["contract"] == "core6"]
    assert len(c4) == 9 and len(c6) == 1
    assert sum(f["heldout_doc_hits"] for f in c4) == 269
    assert sum(f["heldout_docs"] for f in c4) == 270
    assert c6[0]["chosen"]["threshold"] == 0.375
    assert (c6[0]["heldout_doc_hits"], c6[0]["heldout_docs"]) == (29, 30)
    tex = _paper_tex()
    for s in ("$269/270$", "$29/30$ at $6/16$", "core6 a priori $6/16$ (doc) & --- & 0.997 [0.990,1.000]"):
        assert s in tex, s
