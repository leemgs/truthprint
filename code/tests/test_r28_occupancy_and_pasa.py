"""R28: three micro-fixes from the sixth blind review (no new experiment).

  * p.8 Sec. 8.6 now matches App. W: core6 id-free on the Wikipedia null is
    N_max = 18 at 1% at the point estimate and 13 at the Wilson upper (the
    old "N_max <= 13" text is gone);
  * Table 1 (p.7) and the body label the 1.1e-5 core6 id-free pair null as
    the historical plug-in binomial approximation (not an exact bound), and give the exact occupancy
    value 1.28e-5 (Table 64); both numbers are recomputed here from the
    committed result JSONs and from the closed-form formulas;
  * PASA (Ai & He 2026) is cited as the published ICML 2026/PMLR 306 paper
    (pp. 1271-1290) instead of the arXiv preprint.
No model, no network.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
RESULTS = PAPER / "results"


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _table_one(tex):
    i = tex.index("\\label{tab:holdout}")
    return tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]


def _binom_tail(q, n, thr):
    return sum(math.comb(n, k) * q ** k * (1 - q) ** (n - k) for k in range(thr, n + 1))


def _exact_occupancy(space=192, n=16, thr=8):
    """Exact occupancy enumeration for the i.i.d. (s=1) block null."""
    stir = [[0] * (n + 1) for _ in range(n + 1)]
    stir[0][0] = 1
    for a in range(1, n + 1):
        for k in range(1, a + 1):
            stir[a][k] = stir[a - 1][k - 1] + k * stir[a - 1][k]
    occ = {}
    for d in range(1, n + 1):
        falling = 1.0
        for j in range(d):
            falling *= (space - j)
        occ[d] = falling * stir[n][d] / (space ** n)
    assert abs(sum(occ.values()) - 1.0) < 1e-12
    return sum(pd * _binom_tail(d / space, n, thr) for d, pd in occ.items())


def test_p8_nmax_matches_appendix_w_point_and_wilson_upper():
    tex = _paper_tex()
    assert "$N_{\\max}\\le13$ at $1\\%$" not in tex
    assert ("core6 ($N_{\\max}{=}18$ at $1\\%$ (point estimate) / $13$ "
            "(Wilson upper) vs.\\ $894$ on the template; App.~\\ref{app:e2efpr})") in tex
    # App W numbers the body now quotes
    d = json.loads((RESULTS / "natural_text_operating_points.json").read_text(encoding="utf-8"))
    ex = d["natural_text_operating_point_q2"]["primary_exclude"]["contracts"]["core6"]
    assert (ex["nmax_1pct_point"], ex["nmax_1pct_wilson_hi"]) == (18, 13)
    assert ex["pairs"] == 73304 and ex["false_pairs"] == 40
    # the envelope formula reproduces both bounds
    p_point, p_hi = ex["false_pairs"] / ex["pairs"], ex["wilson_hi"]
    assert math.floor(math.log(0.99) / math.log(1 - p_point)) == 18
    assert math.floor(math.log(0.99) / math.log(1 - p_hi)) == 13


def test_table1_and_body_distinguish_analytic_from_exact_occupancy():
    tex = _paper_tex()
    table = _table_one(tex)
    cap = table[:table.index("\\label{tab:holdout}")]
    # the 1.1e-5 cell stays (pinned row), and the caption now explicitly names it a plug-in approximation
    assert "Null/pair id-free $8/16$ & $0.0505^{\\dagger}$ & $1.1{\\times}10^{-5}$" in table
    assert ("pair nulls are the analytic plug-in tail "
            "(exact occupancy $1.28\\times10^{-5}$, Table~\\ref{tab:blocknull})") in cap
    # body: p.5 and p.7 label 1.1e-5 as the analytic value
    assert ("the plug-in binomial tail predicts $1.1\\times10^{-5}$ false attributions per pair "
            "(exact occupancy $1.28\\times10^{-5}$; Table~\\ref{tab:blocknull})") in tex
    assert "$1.1\\times10^{-5}$ analytic per pair" in tex
    assert "The historical plug-in $B_n(1-(1-f)^n)$ is an approximation, not a bound" in tex
    assert "The exact complete-record, semantic-only id-free pair null is $\\mathbb E_D[B_n(q_D)]$" in tex
    assert "Averaging its binomial tail over $D$ preserves shared-ledger dependence" in tex
    # Table 64 keeps the exact occupancy enumeration caption
    assert "exact occupancy enumeration, no model" in tex
    # numbers from the committed results
    dep = json.loads((RESULTS / "dependence_budget.json").read_text(encoding="utf-8"))["dependence"]
    exact = dep["block_model"]["1"]["pair_false_attribution"]
    analytic = dep["iid_model"]["pair_false_attribution_predicted"]
    assert abs(exact - 1.2775013e-05) < 1e-12
    assert abs(analytic - 1.1233258e-05) < 1e-12
    assert f"{analytic:.1e}" == "1.1e-05" and f"{exact:.2e}" == "1.28e-05"
    # both formulas reproduce the committed values
    f = json.loads((RESULTS / "scale_model.json").read_text(encoding="utf-8"))[
        "contracts"]["core6"]["collision_floor"]
    assert abs(f - 5.150187735e-03) < 1e-12
    q = 1 - (1 - f) ** 16
    assert abs(_binom_tail(q, 16, 8) - analytic) < 1e-12
    assert abs(_exact_occupancy() - exact) < 1e-12


def test_pasa_cited_as_published_icml_2026_pmlr_306():
    bib = (PAPER / "references.bib").read_text(encoding="utf-8")
    i = bib.index("{ai2026pasa,")
    entry = bib[bib.rindex("@", 0, i):bib.index("}", bib.index("url=", i)) + 1]
    assert entry.startswith("@inproceedings{ai2026pasa,")
    assert "pages={1271--1290}" in entry
    assert "Proceedings of the 43rd International Conference on Machine Learning" in entry
    assert "https://proceedings.mlr.press/v306/ai26b.html" in entry
    assert "2605.10977" not in entry and "arXiv" not in entry
    # the supplement carries the same bibliography entry
    abib = (PAPER / "appendix_moved" / "references.bib").read_text(encoding="utf-8")
    j = abib.index("{ai2026pasa,")
    aentry = abib[abib.rindex("@", 0, j):abib.index("}", abib.index("url=", j)) + 1]
    assert aentry.startswith("@inproceedings{ai2026pasa,")
    assert "pages={1271--1290}" in aentry
    # the full (IEEE) manuscript's manual bibitem matches
    if (PAPER / "main.tex").exists():
        main = (PAPER / "main.tex").read_text(encoding="utf-8")
        assert ("in \\emph{Proc. ICML}, PMLR 306, pp.~1271--1290, 2026. "
                "\\url{https://proceedings.mlr.press/v306/ai26b.html}") in main
        assert "arXiv:2605.10977, 2026" not in main
