"""R15 errata (#394; R14 review O1-O6): text-only checks, no new measurement.

Pins the R15 edits against the committed result files: the honest nested-holdout
wording (O1), the condition-range vs mean wording (O2), the separated core6
a-priori row (O3), the paraphrase-tuned SimHash survival and the 1/16 document
threshold stated in Sec. 8.6 (O4, O5), and the unified scientific notation of
the ablation Ledger column plus the Table 40 caption wording (O6).
"""
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _abstract(tex):
    i = tex.index("\\begin{abstract}")
    j = tex.index("\\end{abstract}")
    return tex[i:j]


def test_o1_no_pre_registration_overclaim_for_the_nested_rule():
    tex = _paper_tex()
    for old in ("pre-registered and held out", "pre-registered nested held-out",
                "pre-registered rule", "pre-registered cat4 contract",
                "pre-registered held-out rule", "Pre-registered headline",
                "pre-registered id-free"):
        assert old not in tex, old
    ab = _abstract(tex)
    assert "post-hoc selection-stability check on the same $50$ documents" in ab
    assert "not independent generalization" in ab
    assert "id-free cat4 has no usable point" in ab
    assert "pair null $0.0505$" in ab
    assert "Nested-holdout headline: cat4." in tex
    assert "selection-stability check on seen data" in tex
    assert "not an independent corpus" in tex
    assert "Ten document folds choose contract and threshold" in tex
    assert "over the same $50$ committed documents" in tex
    # the one fold that selects core6 is reported, not hidden
    assert "remaining core6 fold: $29/30$ at $6/16$" in tex


def test_o2_abstract_separates_condition_range_from_mean():
    tex = _paper_tex()
    ab = _abstract(tex)
    assert "attributes $0.90$--$1.00$ documents in-sample" in ab
    assert "$298/300$ ($0.993$) id-addressed attribution ($9/10$ cat4 folds)" in ab
    # the mean is the committed in-sample pooled attribution of core6 at 8/16
    roles = json.loads((RESULTS / "contract_roles.json").read_text(encoding="utf-8"))
    c6 = roles["contracts"]["core6"]
    assert abs(c6["doc_attribution_pooled"] - 0.96) < 1e-9
    assert c6["doc_attribution_min_condition"] == 0.9
    assert c6["doc_attribution_max_condition"] == 1.0


def test_o3_core6_a_priori_row_is_separated_from_the_nested_rule():
    tex = _paper_tex()
    i = tex.index("\\label{tab:holdout}")
    table = tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]
    assert "Nested held-out (doc) & \\multicolumn{2}{c}{0.993 [0.983,1.000]}" in table
    assert "core6 a priori $6/16$ (doc) & --- & 0.997 [0.990,1.000]" in table
    assert "\\multicolumn{2}{c}{core6 a priori" not in table
    assert "cat4 (nested) & core6 (post hoc)" in table
    # fold counts reproduce from the committed nested result
    hg = json.loads((RESULTS / "holdout_generalization.json").read_text(encoding="utf-8"))
    folds = hg["nested_doc_cv"]["folds"]
    c4 = [f for f in folds if f["chosen"]["contract"] == "cat4"]
    c6 = [f for f in folds if f["chosen"]["contract"] == "core6"]
    assert (sum(f["heldout_doc_hits"] for f in c4), sum(f["heldout_docs"] for f in c4)) == (269, 270)
    assert (c6[0]["heldout_doc_hits"], c6[0]["heldout_docs"]) == (29, 30)
    assert c6[0]["chosen"]["threshold"] == 0.375  # 6/16


def test_o4_o5_sec86_states_tuned_simhash_survival_and_the_1_16_threshold():
    tex = _paper_tex()
    i = tex.index("\\label{sec:matched}")
    j = tex.index("\\subsection{Paraphrase and adaptive-attack robustness}", i)
    sec = tex[i:j]
    assert "paraphrase-tuned SimHash matches that translation survival ($0.998$, $0.990$--$1.000$" in sec
    assert "yet rejects only $0.005$ of edits" in sec
    assert "so the difference is typed edit rejection, not survival" in sec
    assert "At $1\\%$ null-calibrated threshold the typed digest identifies every translated document ($1.000$) against $0.020$--$0.300$ (SemStamp-style arm)" in sec
    # the tuned SimHash numbers are the committed per-condition survival rates
    p = json.loads((RESULTS / "semantic_baselines_nllb800_paraphrase_encoder.json").read_text(encoding="utf-8"))
    rates = [p["conditions"][c]["SimHash-hash"]["tpr_at_fpr"] for c in ("rt", "ko", "hi", "zh", "ar", "de")]
    assert abs(sum(rates) / len(rates) - 0.998) < 0.0005
    assert min(rates) == 0.99 and max(rates) == 1.0
    # tamper rejection (1/200 = 0.005) is the tuned-encoder tamper probe
    assert abs(p["tamper_rejection"]["SimHash-hash"][0] - 0.005) < 1e-9
    base = json.loads((RESULTS / "semantic_baselines_nllb800.json").read_text(encoding="utf-8"))
    assert abs(base["tamper_rejection"]["SimHash-hash"][0] - 0.0) < 1e-9  # static encoder
    # the typed digest threshold in Table 40 is 0.0625 (exact 1/16) in five of six conditions
    typed = [base["conditions"][c]["meaning-digest"]["threshold"] for c in ("rt", "ko", "hi", "zh", "ar", "de")]
    assert typed == [0.0625, 0.0625, 0.0625, 0.0625, 0.0938, 0.0625]


def test_o6_ablation_ledger_column_is_unified_and_table40_caption_is_clear():
    tex = _paper_tex()
    i = tex.index("\\label{tab:ablation}")
    table = tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]
    assert "89k" not in table
    assert "three significant figures" in table
    res = json.loads((RESULTS / "contract_ablation.json").read_text(encoding="utf-8"))["contracts"]
    mapping = (("core6", "core6"), ("core6_minus_polarity", "core6_minus_polarity"),
               ("core6_minus_quantity", "core6_minus_quantity"), ("core6_minus_time_dir", "core6_minus_time_dir"),
               ("core6_minus_attribution", "core6_minus_attribution"),
               ("core6_minus_predicate", "core6_minus_predicate"), ("core6_minus_agent", "core6_minus_agent"),
               ("robust7", "core6_plus_modality"), ("core6_plus_patient", "core6_plus_patient"),
               ("core6_plus_causation", "core6_plus_causation"), ("full9", "full9"))
    for table_key, json_key in mapping:
        stay = f"{res[json_key]['ledger_docs_for_one_false_attribution_n16']:.2e}"
        mant, exp = stay.split("e")
        assert f"${mant}\\times10^{{{int(exp)}}}$" in table, (table_key, stay)
    # Table 40 caption: the AR 0.094 threshold is stated as a threshold, not as an FPR
    assert "the $0.094$ figure is that AR threshold, not an FPR" not in tex
    j = tex.index("\\label{tab:matched}")
    cap = tex[tex.rindex("\\caption{", 0, j):j]
    assert "whose threshold is $0.0938$ ($\\ge2/16$ sentences; the $0.094$ is that threshold, not an FPR)" in cap
