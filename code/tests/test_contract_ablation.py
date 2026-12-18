"""The contract-width ablation must reproduce from the committed result files.

`paper/results/contract_ablation.json` is derived (no model, no translation)
from the committed NLLB run ``paper/results/realmt_b2/`` and the closed-domain
fact generator (800 facts, seed 7). This test regenerates it and requires exact
agreement (the script quantizes floats), checks the internal claims it makes
about the named contracts against ``provenance_realmt.json``, and checks the
numbers the paper quotes from it.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_contract_ablation.py"
    spec = importlib.util.spec_from_file_location("contract_ablation", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _committed() -> dict:
    return json.loads((RESULTS / "contract_ablation.json").read_text(encoding="utf-8"))


def _paper_tex() -> str:
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    tex = src.read_text(encoding="utf-8")
    return tex.replace("\\allowbreak ", "").replace("\\allowbreak", "")


def test_ablation_matches_committed_result():
    mod = _load()
    regenerated = json.loads(json.dumps(mod.analyse()))
    assert regenerated == _committed()


def test_named_contracts_match_the_provenance_run():
    prov = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    res = _committed()
    for name in ("core6", "robust7", "full9"):
        row = res["contracts"][name]
        for cond, measured in prov["contracts"][name]["conditions"].items():
            assert abs(row["per_condition"][cond]["sentence_tpr"] - measured["sentence_tpr"][0]) < 1e-3
            assert abs(row["per_condition"][cond]["document_attribution"]
                       - measured["document_attribution"][0]) < 1e-3


def test_ablation_findings_are_internally_consistent():
    res = _committed()
    c = res["contracts"]
    # predicate is single-valued in this domain: no floor gain, large recall gain
    assert c["core6_minus_predicate"]["collision_prob"] == c["core6"]["collision_prob"]
    assert c["core6_minus_predicate"]["mean_sentence_tpr"] > c["core6"]["mean_sentence_tpr"] + 0.09
    assert c["core6_minus_predicate"]["min_document_attribution"] == 1.0
    # every other leave-one-out raises the floor and gains at most 0.07 mean TPR
    for f in ("polarity", "quantity", "time_dir", "attribution", "agent"):
        row = c[f"core6_minus_{f}"]
        assert row["collision_prob"] > c["core6"]["collision_prob"] * 1.9
        assert row["mean_sentence_tpr"] - c["core6"]["mean_sentence_tpr"] <= 0.07
    # adding modality is exactly robust7
    assert c["core6_plus_modality"]["fields"] == c["robust7"]["fields"]
    assert c["core6_plus_modality"]["mean_sentence_tpr"] == c["robust7"]["mean_sentence_tpr"]
    # field dependence stays weak, and the boundary fragility is where the paper says
    dep = res["dependence"]
    assert dep["pooled_max_abs_phi"] < 0.10
    assert all(dep["per_condition"][k]["max_abs_phi"] < 0.20 for k in res["conditions"])
    core = c["core6"]["per_condition"]
    assert core["ar"]["docs_at_boundary"] == 9
    assert core["ar"]["attribution_after_one_more_sentence_error"] < core["ar"]["document_attribution"] - 0.15


def test_ablation_numbers_and_pointers_in_the_paper():
    res = _committed()
    c = res["contracts"]
    tex = _paper_tex()
    assert "app:ablation" in tex and "tab:ablation" in tex
    assert "contract\\_ablation.md" in tex and "eval\\_contract\\_ablation.py" in tex
    # body paragraph (mean TPR 0.740 -> 0.844; 3.0--3.9x for 0.10--0.11 TPR)
    assert f"${c['core6']['mean_sentence_tpr']:.3f}\\!\\to\\!{c['core6_minus_predicate']['mean_sentence_tpr']:.3f}$" in tex
    assert "$3.0$--$3.9\\times$" in tex and "$0.10$--$0.11$" in tex
    # appendix table cells
    for name in ("core6", "core6_minus_predicate", "robust7", "full9"):
        row = c[name]
        assert f"{row['mean_sentence_tpr']:.3f}" in tex
        mant, exp = f"{row['collision_prob']:.2e}".split("e")
        assert f"${mant}\\times10^{{{int(exp)}}}$" in tex
    # appendix prose
    assert f"$|\\phi|{{=}}{res['dependence']['pooled_max_abs_phi']:.3f}$" in tex
    assert "nine of the $50$ Arabic documents sit exactly at $8$ of $16$" in tex
    p = c["core6"]["per_condition"]["ar"]
    assert f"$0.90$ to ${p['attribution_after_one_more_sentence_error']:.2f}$" in tex
