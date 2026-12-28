"""Reliability-specificity trade-off: committed results regenerate and the
knapsack/independence claims hold on the committed runs."""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _close(a, b, tol=1e-9):
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_close(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    return a == b


def _mod():
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_tradeoff.py"
    spec = importlib.util.spec_from_file_location("eval_tradeoff", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_tradeoff_committed_result_regenerates():
    mod = _mod()
    committed = json.loads((RESULTS / "tradeoff.json").read_text(encoding="utf-8"))
    regen = mod.evaluate(RESULTS / "realmt_b2", RESULTS / "open_domain", RESULTS)
    assert _close(regen, committed)
    tex = (RESULTS / "tradeoff_frontier.tex").read_text(encoding="utf-8")
    assert tex == mod.frontier_tex(committed["closed"]["points"],
                                   committed["open"]["points"],
                                   committed["frontiers"]["closed"],
                                   committed["frontiers"]["open"])
    body = (RESULTS / "tradeoff_frontier_body.tex").read_text(encoding="utf-8")
    assert body.strip(), "body Figure 2 must not be empty"
    assert body == mod.frontier_body_tex(committed["closed"]["points"],
                                         committed["open"]["points"],
                                         committed["frontiers"]["closed"],
                                         committed["frontiers"]["open"])
    # both figures are drawn from the same measured coordinates
    for p in committed["frontiers"]["closed"] + committed["frontiers"]["open"]:
        assert f"({p['loss']:.4f},{p['bits']:.4f})" in body


def test_independence_model_validated_on_both_domains():
    res = json.loads((RESULTS / "tradeoff.json").read_text(encoding="utf-8"))
    chk = res["closed"]["independence_check"]
    assert chk["n_contracts"] == 12
    assert chk["tpr_prediction_mae"] < 0.02
    assert chk["tpr_prediction_max_error"] < 0.08
    assert chk["H2_recompute_matches_ablation_max_diff"] < 1e-6
    for row in res["open"]["validation"]:
        assert row["abs_error_pooled"] < 0.02, row["name"]
        assert abs(row["H2_additive"] - row["H2_table"]) < 1e-6


def test_knapsack_optima_and_measured_feasibility():
    res = json.loads((RESULTS / "tradeoff.json").read_text(encoding="utf-8"))
    ck = res["closed"]["knapsack"]
    # mean-budget optimum ignores language heterogeneity and collapses in AR
    assert "patient" in ck["mean_budget_optimum"]["names"]
    assert ck["mean_budget_optimum"]["measured"]["doc_attribution_min"] < 0.2
    # robust optimum stays within budget on every condition
    rob = ck["robust_optimum"]
    assert rob["measured"]["loss_max"] <= 1.0
    assert rob["measured"]["doc_attribution_min"] >= 0.5
    assert ck["best_measured_feasible"]["name"] == "core6_plus_modality"
    ok = res["open"]["knapsack"]
    assert ok["best_measured_feasible"]["name"] == "cat6"
    assert ok["robust_optimum"]["measured"]["translated_pooled"] > 0.5
    assert ok["robust_optimum"]["measured"]["document_attribution_pooled"] > 0.5


def test_open_frontier_tradeoff_points():
    res = json.loads((RESULTS / "tradeoff.json").read_text(encoding="utf-8"))
    front = {p["name"]: p for p in res["frontiers"]["open"]}
    assert set(front) == {"cat4", "cat6", "core6", "robust7", "full9"}
    assert abs(front["cat4"]["bits"] - 6.86) < 0.01
    assert abs(front["cat4"]["loss"] - 0.399) < 0.002
    assert abs(front["full9"]["bits"] - 27.41) < 0.01
    assert abs(front["full9"]["loss"] - 2.307) < 0.002
    rates = res["frontiers"]["open_exchange_rates"]
    assert 8.0 < rates[0]["bits_per_loss_bit"] < 15.0
    # channel mutual information: closed core6 keeps 96.5% of H(C)
    mi = res["translation_channel_mi"]["closed_translated_pooled"]["core6"]
    assert 0.94 < mi["I_over_H"] < 0.99

def test_frontier_figures_show_tag_line_inside_axis():
    # The MAC tag line (tau=32) must sit strictly inside the plotted y range,
    # with an explicit tick at 32, in both the appendix and the body figure.
    for name in ("tradeoff_frontier.tex", "tradeoff_frontier_body.tex"):
        tex = (RESULTS / name).read_text(encoding="utf-8")
        assert "ymin=0, ymax=40, ytick={0,10,20,32}" in tex, name
        assert "(axis cs:0,32) -- (axis cs:2.5,32)" in tex, name
    body = (RESULTS / "tradeoff_frontier_body.tex").read_text(encoding="utf-8")
    # The body figure labels core6 away from the open cat6 marker (leader line).
    assert "anchor=south west, inner sep=0pt" in body
    assert "{core6}" in body and "anchor=west] at (axis cs:0.72,5.9) {core6}" in body
