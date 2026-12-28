"""Diagnostic canonicalizer and same-text failure-decomposition checks."""
import json
from pathlib import Path

def _close(a, b, tol=1e-9):
    """Recursive comparison tolerant to cross-platform 1-ULP float differences."""
    import math
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return False
        return all(_close(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)
    return a == b

from truthprint.canonical import extract_invariants_canonical
from truthprint.multilingual import extract_invariants
from truthprint.provenance import CONTRACTS

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
CORE6 = CONTRACTS["core6"]


def _rec(inv):
    return tuple(inv.get(f) for f in CORE6)


def test_canonical_is_a_diagnostic_layer_and_does_not_alter_han_languages():
    # on the committed template translations, the canonical level leaves the
    # unmodified languages (Hindi, Chinese) bit-identical to the frozen lexicon
    gold = {}
    for r in [json.loads(l) for l in (RESULTS / "realmt_b2" / "01_source_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]:
        for f in r["facts"]:
            gold[f["sent_id"]] = {k: v for k, v in f.items() if k != "sent_id"}
    rows = [json.loads(l) for l in (RESULTS / "realmt_b2" / "02_transformations.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for cond in ("hi", "zh"):
        sub = [r for r in rows if r["transform_type"] == "translation" and r["transform_id"].endswith("-" + cond)
               and r["sent_id"] in gold]
        assert sub
        assert all(extract_invariants(r["output_text"], cond) ==
                   extract_invariants_canonical(r["output_text"], cond, "canonical") for r in sub)
        assert all(extract_invariants(r["output_text"], cond) ==
                   extract_invariants_canonical(r["output_text"], cond, "extended") for r in sub)


def test_extended_coverage_recovers_korean_and_german_template_fields():
    gold = {}
    for r in [json.loads(l) for l in (RESULTS / "realmt_b2" / "01_source_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]:
        for f in r["facts"]:
            gold[f["sent_id"]] = {k: v for k, v in f.items() if k != "sent_id"}
    rows = [json.loads(l) for l in (RESULTS / "realmt_b2" / "02_transformations.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for cond in ("ko", "de"):
        sub = [r for r in rows if r["transform_type"] == "translation" and r["transform_id"].endswith("-" + cond)
               and r["sent_id"] in gold]
        frozen = sum(_rec(extract_invariants(r["output_text"], cond)) == _rec(gold[r["sent_id"]]) for r in sub)
        ext = sum(_rec(extract_invariants_canonical(r["output_text"], cond, "extended")) == _rec(gold[r["sent_id"]])
                  for r in sub)
        assert ext > frozen, (cond, frozen, ext)
    # the German numeral bug fixed by boundary matching: "ein Ausfall" is not quantity 1
    de = "Der Betreiber muss drei Serverfehler behoben haben, um zu verhindern, dass am Vortag ein Ausfall auftritt."
    assert extract_invariants(de, "de")["quantity"] == 1  # frozen: article homograph
    assert extract_invariants_canonical(de, "de", "canonical")["quantity"] == 3


def test_same_text_diagnosis_matches_committed_result():
    import importlib.util
    root = RESULTS.parent.parent / "code" / "scripts" / "eval_same_text_diagnosis.py"
    spec = importlib.util.spec_from_file_location("diag", root)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res = json.loads(json.dumps(mod.evaluate(RESULTS / "realmt_b2", RESULTS / "same_text")))
    committed = json.loads((RESULTS / "same_text_diagnosis.json").read_text(encoding="utf-8"))
    for key in ("realization", "conditions", "template_control"):
        assert _close(res[key], committed[key]), key
    r = committed["realization"]
    assert r["accepted_draw1"] == 487 and r["redrawn_draw2_4"] == 207 and r["no_valid_within_tries"] == 106
    # the first-sample decomposition must agree with the committed first-sample control
    nr = json.loads((RESULTS / "same_text_noresample.json").read_text(encoding="utf-8"))
    for cond in ("ko", "ar", "de"):
        assert abs(committed["conditions"][cond]["first_sample_frozen"]["sentence_auth_all"]
                   - nr["conditions"][cond]["sentence_authentication"][0]) < 1e-9
        assert committed["conditions"][cond]["levels"]["extended"]["sentence_auth_en_valid"] >= \
            committed["conditions"][cond]["levels"]["frozen"]["sentence_auth_en_valid"]
