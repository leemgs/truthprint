"""R16: measured cat4 false-positive rates and id-free ledger-size curve (W4/Q2/Q1).

Pins ``paper/results/cat4_measured_fpr.json`` -- recomputed offline from the
committed real-MT run by ``scripts/eval_cat4_measured_fpr.py`` -- and the
closed-categorical numbers now quoted in the body (Table ``tab:holdout``,
Sec. 8.4, App. W) and the appendix ledger-size operating curve
(Table ``tab:ledgercurve``).
"""
import json
import math
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    return json.loads((RESULTS / "cat4_measured_fpr.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _binom_tail(n, p, k):
    return sum(math.comb(n, i) * p ** i * (1.0 - p) ** (n - i) for i in range(k, n + 1))


def test_cat4_sentence_level_id_addressed_measured():
    d = _load()
    c = d["completeness_decomposition"]
    s = d["sentence_level"]["policies"]
    # 4,800 translations x 799 unrelated gold entries
    assert c["trials"] == 4800 * 799 == 3_835_200
    assert c["hits_total"] == 77160
    assert abs(c["sentence_fpr"][0] - c["hits_total"] / c["trials"]) < 1e-6
    assert abs(c["sentence_fpr"][0] - 0.020119) < 1e-6
    assert c["sentence_fpr"][1] < c["sentence_fpr"][0] < c["sentence_fpr"][2]
    # analytic floor a(tau=32) ~ f_C of the 800-fact generator sample
    ea = json.loads((RESULTS / "estimator_audit.json").read_text(encoding="utf-8"))
    f_c = ea["contracts"]["cat4"]["f_C"]
    assert abs(c["nominal_f_C"] - f_c) < 1e-8
    assert abs(c["nominal_f_C"] - 0.02116083) < 1e-7
    assert abs(c["a_tau_32"] - (f_c + (1 - f_c) * 2.0 ** -32)) < 1e-9
    assert abs(c["ratio_measured_to_f_C"] - 0.9508) < 1e-3
    # completeness decomposition: 97.12% complete; no hit from an incomplete record
    assert c["complete_records"] + c["incomplete_records"] == 4800
    assert c["complete_share"] > 0.97 and c["incomplete_share"] < 0.03
    assert c["hits_incomplete"] == 0
    assert c["hits_complete"] == c["hits_total"]
    assert abs(c["fpr_conditional_complete"][0] - 0.020714) < 1e-6
    assert abs(c["ratio_conditional_complete_to_f_C"] - 0.9789) < 1e-3
    assert list(c["missing_field_combinations"].keys()) == ["time_dir"]
    # multi-candidate parser search stays close to the single parser (q <= 4 digests)
    assert s["single"]["sentence_fpr"][0] < s["all"]["sentence_fpr"][0]
    assert s["all"]["sentence_fpr"][0] < 0.0211
    assert d["candidate_set_sizes"]["all"]["max_q_record"] <= 12
    assert d["candidate_set_sizes"]["all"]["max_q_contract"] <= 4
    # query matches at least one unrelated ledger entry in 97.12% of translations
    assert s["single"]["queries_with_any_unrelated_match"][2] == 0.9712


def test_cat4_document_level_id_addressed_and_id_free():
    d = _load()
    pol = d["document_level"]["policies"]
    # 6 conditions x 50 query documents x 49 wrong documents
    assert d["document_level"]["doc_pairs"] == 14700
    for p in ("single", "ambig", "variants", "langs", "all"):
        ia, ifr = pol[p]["id_addressed"], pol[p]["id_free"]
        assert ia["doc_pairs"] == 14700 and ifr["doc_pairs"] == 14700
        assert ia["false_pairs"] == 0          # consistent with analytic 4.4e-10 per pair
        assert ia["query_docs_with_any_false_doc"] == 0
        assert ia["doc_fpr_per_pair"][2] < 3e-4
        assert ifr["false_pairs"] > 700        # id-free is NOT usable for cat4
        assert 0.04 < ifr["doc_fpr_per_pair"][0] < 0.07
    assert pol["single"]["id_free"]["false_pairs"] == 742
    assert pol["all"]["id_free"]["false_pairs"] == 850
    assert pol["single"]["id_free"]["query_docs_with_any_false_doc"] == 268
    an = d["analytic_benchmarks"]
    # analytic id-free pair null from f_C and from the measured sentence floor
    assert abs(an["id_free_pair_pred_from_nominal_f_C"] - 0.0619) < 5e-4
    assert abs(an["id_free_pair_pred_from_measured_sentence"] - 0.0490) < 5e-4
    assert an["id_addressed_doc_pair_pred"] < 1e-9
    # measured id-free per-pair rate sits between the two predictions
    meas = pol["single"]["id_free"]["false_pairs"] / 14700
    assert 0.045 < meas < 0.055


def test_id_free_ledger_size_operating_curve():
    d = _load()
    oc = d["operating_curve"]
    for c in ("cat4", "cat6", "core6", "robust7", "full9"):
        r = oc[c]
        p = r["pair_null_id_free_8_16"]
        # Proposition 4 majority tail: q = 1-(1-f)^16, P[Bin(16,q) >= 8]
        f = r["f_C"]
        qq = 1.0 - (1.0 - f) ** 16
        assert abs(p - _binom_tail(16, qq, 8)) < 1e-15 or abs(p - _binom_tail(16, qq, 8)) < 1e-12 * p
        for nn in (10, 100, 1000, 10000, 100000):
            assert abs(r["fwer_by_ledger_N"][str(nn)] - (1.0 - (1.0 - p) ** nn)) < 1e-9
        # N_max is the largest N whose family-wise rate stays within the budget
        for key, budget in (("1pct", 0.01), ("5pct", 0.05)):
            nmax = r["n_max_at_budget"][key]
            if nmax > 0:
                assert nmax == math.floor(math.log1p(-budget) / math.log1p(-p))
                assert -math.expm1(nmax * math.log1p(-p)) <= budget + 1e-12
                assert -math.expm1((nmax + 1) * math.log1p(-p)) > budget
    # cat4 offers no id-free point even at N = 1 (measured or analytic)
    assert oc["cat4"]["n_max_at_budget"]["1pct"] == 0
    assert oc["cat4"]["n_max_at_budget"]["5pct"] == 0
    assert oc["cat4_measured_single"]["n_max_at_budget"]["1pct"] == 0
    assert abs(oc["cat4_measured_single"]["pair_null_id_free_8_16"] - 742 / 14700) < 1e-6
    # core6 id-free limit at 1% / 5% budget
    assert oc["core6"]["n_max_at_budget"]["1pct"] == 894
    assert oc["core6"]["n_max_at_budget"]["5pct"] == 4566
    assert oc["cat6"]["pair_null_id_free_8_16"] < oc["core6"]["pair_null_id_free_8_16"]
    assert oc["robust7"]["pair_null_id_free_8_16"] < oc["cat6"]["pair_null_id_free_8_16"]
    assert oc["full9"]["pair_null_id_free_8_16"] < 1e-15


def test_paper_reports_measured_cat4_fpr_and_the_operating_curve():
    tex = _paper_tex()
    # Table 1: measured cat4 sentence FPR replaces the analytic-only "(pred.)" cell
    i = tex.index("\\label{tab:holdout}")
    table = tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]
    assert "0.0201 [0.0200,0.0203]" in table
    assert "0.0505^{\\dagger}" in table   # measured id-free pair null (742/14,700)
    assert "4.4{\\times}10^{-10}" in table
    cap = table[:table.index("\\label{tab:holdout}")]
    assert "measured on $3{,}835{,}200$ unrelated trials" in cap
    assert "FPR measured on $3{,}835{,}200$ unrelated trials" in cap
    assert "bias-corrected $f_{\\mathcal C}{=}5.15\\times10^{-3}$" in tex
    # body: measured cat4 sentence FPR and completeness decomposition
    for s in ("0.0201", "0.0207", "97.1", "0.0505", "742/14{,}700"):
        assert s in tex, s
    # ledger-size operating curve table exists with the five contracts and the budgets
    assert "\\label{tab:ledgercurve}" in tex
    k = tex.index("\\label{tab:ledgercurve}")
    cur = tex[tex.rindex("\\begin{table", 0, k):tex.index("\\end{table", k)]
    for s in ("cat4", "cat6", "core6", "robust7", "full9", "894 / 4,566", "6.19", "2.90"):
        assert s in cur, s
    # W1/Q2: uniform tau=32 policy and the id-addressed deployment scenario are stated
    assert "One tag length serves every contract" in tex
    # W3: the KGW contrast is scoped as cross-threat-model, never as superiority
    assert "no superiority over the official" in tex or "cross-threat-model" in tex
