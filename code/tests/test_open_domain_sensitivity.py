"""Open-domain sensitivity re-score must reproduce the committed result."""
import importlib.util
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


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


def _load():
    root = RESULTS.parent.parent / "code" / "scripts" / "eval_open_domain_sensitivity.py"
    spec = importlib.util.spec_from_file_location("ods", root)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_open_domain_sensitivity_matches_committed_result_and_main_score():
    mod = _load()
    res = json.loads(json.dumps(mod.evaluate(RESULTS / "open_domain")))
    committed = json.loads((RESULTS / "open_domain_sensitivity.json").read_text(encoding="utf-8"))
    assert _close(res, committed)
    # the four named contracts must reproduce open_domain.json's contract_width rows
    od = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))["contract_width"]
    for c in ("cat4", "cat6", "core6", "full9"):
        a = committed["ablation"][c]
        assert abs(a["collision_floor"] - od[c]["collision_floor"]) < 1e-15
        assert abs(a["H2_bits"] - od[c]["H2_bits"]) < 1e-9
        assert abs(a["translated"][0] - od[c]["translated"][0]) < 1e-6
        assert abs(a["clean"][0] - od[c]["clean"][0]) < 1e-6
        assert abs(a["para"][0] - od[c]["para"][0]) < 1e-6
        assert abs(a["translated_doc"] - od[c]["translated_doc"][0]) < 2e-6
    # dropping an open field must raise the floor (specificity) and never lower it
    for base, dropped in (("core6", "agent"), ("core6", "predicate"), ("full9", "patient")):
        assert committed["ablation"][f"{base}-{dropped}"]["collision_floor"] > \
            committed["ablation"][base]["collision_floor"]
    # the named contracts reproduce the measured id-free false matches exactly
    od_fp = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))["false_positive"]["X1"]
    for c in ("cat4", "cat6", "core6", "full9"):
        assert committed["ablation"][c]["id_free_fp"]["count"] == od_fp[c]["count"]
        assert committed["ablation"][c]["id_free_fp"]["n"] == od_fp[c]["n"]
    # subset extractors are reported on exactly 24 texts each
    for pair in ("X1-X2", "X1-X3", "X2-X3"):
        assert committed["extractor_agreement"][pair]["core6_verdict_agreement"]["n"] == 24

