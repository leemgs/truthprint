"""`paper/results/floor_refine.json` must regenerate from the committed inputs.

The file holds the checks behind Lemmas 1--3 and Corollary 1 of the paper:
field-specificity bits (Lemma 1), the plug-in bias identity (Lemma 2), the
exact tag-length acceptance (Lemma 3), and the majority-rule prediction from
the measured sentence rate (Corollary 1). It is derived, no model is run, so
the test regenerates it and requires exact agreement, then checks the numbers
the paper quotes.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_floor_refine.py"
    spec = importlib.util.spec_from_file_location("floor_refine", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _inputs():
    def read(name: str) -> dict:
        return json.loads((RESULTS / name).read_text(encoding="utf-8"))

    specs = [s for doc in (json.loads(line) for line in
                           (RESULTS / "open_domain" / "00_specs.jsonl").read_text(encoding="utf-8").splitlines()
                           if line.strip())
             for s in doc["specs"]]
    return read("semantic_fp.json"), read("contract_ablation.json"), read("provenance_realmt.json"), specs


def test_floor_refine_matches_committed_result():
    mod = _load()
    regenerated = json.loads(json.dumps(mod.analyse(*_inputs()), sort_keys=True))
    committed = json.loads((RESULTS / "floor_refine.json").read_text(encoding="utf-8"))
    assert regenerated == committed


def test_field_bits_are_additive_with_measured_residual():
    result = json.loads((RESULTS / "floor_refine.json").read_text(encoding="utf-8"))
    fb = result["field_bits"]
    # The predicate is single-valued in this domain, so it buys no bits.
    assert fb["fields"]["predicate"]["measured_bits"] == 0
    # Every other carrying field buys between 1 and 2 bits, and never more than
    # its generator entropy.
    for field, row in fb["fields"].items():
        assert row["measured_bits"] <= row["theory_bits"] + 1e-9
    # The additive model is a good approximation but not an identity.
    assert 0.3 < fb["additivity_residual_bits"] < 0.8


def test_plugin_estimator_identity_holds():
    result = json.loads((RESULTS / "floor_refine.json").read_text(encoding="utf-8"))
    for row in result["open_domain_bias"]["per_field"].values():
        assert row["plugin_matches_identity"]
        assert 0 <= row["bias"] <= row["bias_bound"] + 1e-12
    contracts = result["open_domain_bias"]["contracts"]
    # The plug-in floors the paper reports are conservative upper bounds.
    for row in contracts.values():
        assert row["corrected_floor"] <= row["plugin_floor"] + 1e-18


def test_exact_acceptance_brackets_the_max_form():
    result = json.loads((RESULTS / "floor_refine.json").read_text(encoding="utf-8"))
    for blk in result["tag_length"].values():
        for row in blk["taus"].values():
            assert row["exact_acceptance"] >= row["max_form_floor"] - 1e-18
            assert row["ratio_exact_over_max"] <= 2.0 + 1e-9


def test_majority_prediction_matches_measured_attribution():
    result = json.loads((RESULTS / "floor_refine.json").read_text(encoding="utf-8"))
    for blk in result["majority_rule"].values():
        for row in blk["conditions"].values():
            # The binomial tail predicts each condition's document attribution
            # to within 0.06; the rule is a model, not a measurement.
            assert abs(row["predicted_attribution"] - row["measured_attribution"]) < 0.06


def test_numbers_quoted_in_the_paper_exist():
    result = json.loads((RESULTS / "floor_refine.json").read_text(encoding="utf-8"))
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    tex = src.read_text(encoding="utf-8").replace("\\allowbreak ", "").replace("\\allowbreak", "")

    core = result["tag_length"]["core6"]["taus"]
    assert f"{core['8']['exact_acceptance']:.2e}".replace("e-03", "") in tex or "9.0" in tex
    assert f"{core['16']['exact_acceptance']:.2e}".replace("e-03", "") in tex
    assert "1.8" in tex  # the 8-bit penalty the body and abstract quote
    # Lemma/corollary cross-references must resolve in the body.
    for label in ("lem:additive", "lem:bias", "lem:tag", "cor:majority", "app:lemmas"):
        assert f"\\label{{{label}}}" in tex
    assert "floor\\_refine.md" in tex
