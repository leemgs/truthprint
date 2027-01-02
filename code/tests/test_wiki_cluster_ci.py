"""Wikipedia (realdoc_2b) document-cluster bootstrap of false-pair rates (2027-01-02).

Pins ``paper/results/wiki_cluster_ci.json`` and the sentence reporting it in
App. dependence.
"""
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
PAPER = RESULTS.parent


def _load():
    return json.loads((RESULTS / "wiki_cluster_ci.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_committed_counts_reproduced():
    d = _load()
    assert d["all_committed_counts_reproduced"] is True
    assert d["protocol"]["n_units"] == 616
    c = d["contracts"]
    assert c["cat4"]["standard"]["false_pairs"] == 57306
    assert c["cat6"]["standard"]["false_pairs"] == 48733
    assert c["core6"]["standard"]["false_pairs"] == 40
    assert c["robust7"]["standard"]["false_pairs"] == 40
    assert c["full9"]["standard"]["false_pairs"] == 14
    for name in ("core6", "robust7", "full9"):
        assert c[name]["distinct_value"]["false_pairs"] == 0
    assert c["cat4"]["distinct_value"]["false_pairs"] == 200
    assert c["cat6"]["distinct_value"]["false_pairs"] == 149


def test_cluster_intervals():
    c = _load()["contracts"]
    core = c["core6"]["standard"]
    assert abs(core["rate"] - 0.00054567) < 1e-8
    assert abs(core["cluster_boot_ci"][0] - 0.00013642) < 1e-7
    assert abs(core["cluster_boot_ci"][1] - 0.0010777) < 1e-7
    # clustering widens the interval relative to the Wilson interval
    assert core["cluster_boot_ci"][0] < core["wilson"][0]
    assert core["cluster_boot_ci"][1] > core["wilson"][1]
    assert core["units_with_any_false_pair"] == 7
    # the pre-registered zero-false bar still fails at the lower cluster bound
    assert core["cluster_boot_ci"][0] > 0.0
    assert c["core6"]["distinct_value"]["units_with_any_false_pair"] == 0
    assert c["core6"]["distinct_value"]["wilson"][1] < 5.5e-5
    cat4 = c["cat4"]["distinct_value"]
    assert abs(cat4["cluster_boot_ci"][0] - 0.00212812) < 1e-7
    assert abs(cat4["cluster_boot_ci"][1] - 0.00338317) < 1e-7


def test_paper_reports_the_cluster_interval():
    tex = _paper_tex()
    for s in ("$616$ present document$\\times$condition units are clustered",
              "cluster-bootstrap $[1.36\\times10^{-4},1.08\\times10^{-3}]$",
              "full9 $[2.7\\times10^{-5},4.0\\times10^{-4}]$",
              "cat4 $[2.13\\times10^{-3},3.38\\times10^{-3}]$"):
        assert s in tex, s
