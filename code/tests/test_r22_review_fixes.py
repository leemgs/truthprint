"""R22: review-394-truthprint-r21 fixes (2.c, W1-W6, 4.5 errata) and the
offline answers to review questions Q1-Q5.

Pins:
  * ``paper/results/w4_frozen_rule.{json,md}`` -- the frozen nested selection
    rule (2026-12-24) applied to the independent W4 template draw (Q1);
  * ``paper/results/natural_text_operating_points.{json,md}`` -- natural-text N_max
    from the Wikipedia null (Q2) and the open-domain 12-document cluster
    interval (Q4);
  * the manuscript text: abstract <=200 words by the gate, Wikipedia failure
    moved out of Limitations into Sec. 8, W1 precision wording, 4.9%/5.2%
    rounding note, contract-name mnemonic, one frontier figure, answers to
    Q1-Q5 in the appendices.
No model, no network.
"""
import json
import math
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
PAPER = RESULTS.parent
CODE = Path(__file__).resolve().parents[1]


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def test_w4_frozen_rule_committed_results():
    d = _load("w4_frozen_rule.json")
    assert d["config"]["n_docs"] == 50 and d["config"]["n_sentences"] == 800
    assert d["config"]["n_translations"] == 4800
    sel = d["selection_on_w4"]
    # on W4 the frozen rule selects cat6 at 7/16, 300/300 documents
    assert sel["contract"] == "cat6" and sel["threshold"] == 0.4375
    assert sel["H2_bits"] == 8.139236 and sel["dev_loss_max"] == 0.551099
    assert sel["w4_doc_attribution"]["hits"] == 300
    assert sel["w4_doc_attribution"]["n"] == 300
    assert sel["w4_doc_attribution"]["pooled"] == 1.0
    fp = d["frozen_primary_rule"]
    assert fp["contract"] == "cat4" and fp["threshold"] == 0.5
    assert fp["w4_doc_attribution"]["hits"] == 298
    assert fp["w4_doc_attribution"]["pooled"] == 0.993333
    assert fp["w4_doc_attribution"]["per_condition"]["ar"]["rate"] == 0.96
    for cond in ("rt", "ko", "hi", "zh", "de"):
        assert fp["w4_doc_attribution"]["per_condition"][cond]["rate"] == 1.0
    assert d["verification"]["matches"] is True
    assert d["verification"]["max_abs_diff_doc_attribution_8_16"] == 0.0


def test_w4_frozen_rule_recomputes_offline():
    sys.path.insert(0, str(CODE / "scripts"))
    import eval_holdout_generalization as H
    import eval_w4_frozen_rule as W
    facts, docs, texts = W.load_w4()
    flags = {c: H.contract_ok(H.field_ok_for(facts, texts), H.ALL_CONTRACTS[c])
             for c in H.CONTRACT_ORDER}
    stats = H.dev_stats_from(flags, docs, H.contract_floors())
    sel = H.select_rule(stats)
    d = _load("w4_frozen_rule.json")["selection_on_w4"]
    assert sel["contract"] == d["contract"] and sel["threshold"] == d["threshold"]
    assert abs(sel["dev_loss_max"] - d["dev_loss_max"]) < 1e-6


def test_natural_text_operating_points_and_open_domain():
    d = _load("natural_text_operating_points.json")
    nat = d["natural_text_operating_point_q2"]
    ex = nat["primary_exclude"]["contracts"]
    nm = nat["sensitivity_nomatch"]["contracts"]
    # cat4: no id-free point on natural text
    assert ex["cat4"]["false_pairs"] == 57306 and ex["cat4"]["pairs"] == 73304
    assert ex["cat4"]["nmax_1pct_wilson_hi"] == 0 and ex["cat4"]["nmax_5pct_wilson_hi"] == 0
    assert nm["cat4"]["nmax_1pct_wilson_hi"] == 0
    # core6: 40/73,304; Wilson upper 0.000743 -> N_max 13 / 69 (10-sentence docs)
    assert ex["core6"]["false_pairs"] == 40 and ex["core6"]["p_pair"] == 0.000546
    assert ex["core6"]["wilson_hi"] == 0.000743
    assert (ex["core6"]["nmax_1pct_wilson_hi"], ex["core6"]["nmax_5pct_wilson_hi"]) == (13, 69)
    assert (ex["core6"]["nmax_1pct_point"], ex["core6"]["nmax_5pct_point"]) == (18, 93)
    assert (nm["core6"]["nmax_1pct_wilson_hi"], nm["core6"]["nmax_5pct_wilson_hi"]) == (15, 80)
    # N_max follows the envelope formula
    p = ex["core6"]["wilson_hi"]
    assert ex["core6"]["nmax_1pct_wilson_hi"] == math.floor(math.log(0.99) / math.log(1 - p))
    od = d["open_domain_document_clusters_q4"]["cat4"]
    assert od["units_hits"] == 48 and od["units_n"] == 48
    assert od["docs_hits"] == 12 and od["docs_n"] == 12
    assert od["cluster_bootstrap_ci"] == [1.0, 1.0]
    assert abs(od["docs_wilson"][1] - 0.757506) < 1e-5
    assert od["per_language"]["t1_ko"]["hits"] == 12


def test_paper_r22_text_and_limits():
    tex = _paper_tex()
    # moved appendices are separate files in the anonymous artifact (slim ACL source)
    for f in sorted((PAPER / "appendix_moved").glob("S*.tex")):
        tex += "\n" + f.read_text(encoding="utf-8")
    ab = tex[tex.index("\\begin{abstract}"):tex.index("\\end{abstract}")]
    # W1 precision + W4 forward check + 2B failure in the abstract
    assert "selection-stability check on the same $50$ documents, not independent generalization" in ab
    assert "id-addressed" in ab
    assert "$40/73{,}304$" in ab
    assert "natural repetition breaks the majority rule" in ab
    assert "in-text payloads fail under real translation" in ab
    # Sec. 8 carries the Wikipedia stress test; Limitations no longer reports the numbers
    assert "\\subsection{Natural-text stress test: pre-registered Wikipedia document null}" in tex
    assert "\\label{sec:wikipedia}" in tex
    lim = tex[tex.index("\\section*{Limitations}"):tex.index("\\section*{Ethical Considerations}")]
    assert "40 of $73{,}304$" not in lim and "0.000546" not in lim
    assert "Sec.~\\ref{sec:wikipedia}" in lim
    # W1 wording and frozen-rule check in Sec. 8.4
    assert "The corpus (2026-11-02) predates the rule (2026-12-24)" in tex
    assert "Applying the same frozen rule to the W4 draw (a second draw from the same generator)" in tex
    assert "selects cat6 at $7/16$ and attributes $300/300{=}1.000$ documents" in tex
    # 4.5 rounding errata (4.9% unrounded vs 5.2% rounded)
    assert "4.9\\%$ below the unrounded bias-corrected floor $f_{\\mathcal C}{=}0.02116$ ($5.2\\%$ below the rounded $2.12\\times10^{-2}$" in tex
    measured = 77160 / 3835200
    assert round(100 * (1-measured/0.02116), 1) == 4.9
    assert round(100 * (1-0.0201/0.0212), 1) == 5.2
    assert "4.9\\%$ below $f_{\\mathcal C}$" not in tex
    # contract-name mnemonic at first appearance
    assert "cat4 = 4 closed categoricals (polarity, quantity, time, attribution)" in tex
    assert "core6 = cat4 $+$ predicate, agent" in tex
    # single frontier figure (Fig. 3 duplicate removed)
    assert "\\label{fig:tradeoff}" not in tex
    assert "\\label{fig:frontierbody}" in tex
    # 4.5 reporting details
    assert "five editable fields $\\times$ $100$ sentences $\\times$ six conditions; Table~\\ref{tab:tamperfield}" in tex
    assert "on the $3$B run our token watermarks fall to $\\le0.140$ (Table~\\ref{tab:sametext3b})" in tex
    assert "0.0505$ is the single-parser policy" in tex
    assert "a store-and-retrieve NLI proxy rejects only $0.061$ of edits" in tex
    # Q&A appendix answers
    for s in ("Frozen rule applied to the W4 draw (second draw from the same generator)",
              "Frozen rule on the W4 draw (second draw from the same generator)",
              "Natural-text operating point",
              "Collection plan and expected agreement",
              "Document-cluster interval and sample-size answer",
              "What the official KGW sanity failure means for the comparison",
              "True source discovery over unknown text has no usable id-free point in our evidence"):
        assert s in tex, s
    # Ethical Considerations: concrete false-positive exposure
    eth = tex[tex.index("\\section*{Ethical Considerations}"):]
    assert "2.01\\%$ sentence false-positive rate" in eth
    assert "$742/14{,}700{=}5.05\\%$" in eth
    # C2PA author rendering (no duplicated acronym) in references.bib when present
    bib = PAPER / "references.bib"
    if bib.exists():
        b = bib.read_text(encoding="utf-8")
        assert "Coalition for Content Provenance and Authenticity (C2PA)" not in b
