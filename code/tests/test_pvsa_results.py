"""PVSA committed results regenerate and agree with the MAC ledger run."""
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
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_pvsa.py"
    spec = importlib.util.spec_from_file_location("eval_pvsa", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pvsa_committed_results_regenerate():
    mod = _mod()
    committed = json.loads((RESULTS / "pvsa.json").read_text(encoding="utf-8"))
    regen = mod.evaluate(RESULTS / "realmt_b2")
    assert _close(regen, committed["results"])
    regen_fl = mod.floors(RESULTS / "realmt_b2")
    assert _close(regen_fl, committed["floors"])


def test_pvsa_verdicts_match_mac_ledger_exactly():
    committed = json.loads((RESULTS / "pvsa.json").read_text(encoding="utf-8"))["results"]
    prov = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    for contract in ("core6", "robust7", "full9"):
        for cond, expected in prov["contracts"][contract]["conditions"].items():
            got = committed["contracts"][contract]["conditions"][cond]
            for key in ("sentence_tpr", "document_attribution",
                        "tamper_rejection", "false_positive"):
                assert _close(got[key], expected[key], 1e-9), (contract, cond, key)
    for role in ("own", "tamper", "fp"):
        row = committed["verdict_agreement_mac_vs_pvsa"][role]
        assert row["total"] == 14400 and row["agree"] == 14400 and row["rate"] == 1.0


def test_security_probes_ledger_and_selective_disclosure():
    committed = json.loads((RESULTS / "pvsa.json").read_text(encoding="utf-8"))["results"]
    probes = committed["security_probes"]
    assert probes["total"] == 9 and probes["rejected"] == 9
    ledger = committed["ledger"]
    assert ledger["records"] == 150
    assert ledger["chain_valid"] and ledger["tamper_detected"] and ledger["reorder_detected"]
    sel = committed["selective_disclosure"]
    assert sel["disclosed_fields"] == ["polarity", "quantity", "time_dir", "attribution"]
    assert all(v["document_attribution"][0] == 1.0 for v in sel["conditions"].values())
    assert sel["conditions"]["ko"]["sentence_tpr"][0] > 0.9


def test_floor_invariance_table():
    committed = json.loads((RESULTS / "pvsa.json").read_text(encoding="utf-8"))
    fl = committed["floors"]["floors"]
    # Public verification leaves the semantic floor unchanged while the
    # cryptographic term drops from 2^-32 to 2^-128.
    for name in ("closed_core6", "closed_full9", "open_core6", "open_full9"):
        row = fl[name]
        assert row["pvsa_lambda128_term"] == 2.0 ** -128
        assert row["acceptance_pvsa_lambda128"] - row["floor_f"] < 1e-30
        assert row["acceptance_mac_tau32"] >= row["floor_f"]
    assert abs(fl["open_full9"]["acceptance_mac_tau32"] - 5.855e-9) < 1e-12
    assert fl["open_full9"]["crossover_bits"] > 27.0
    sizes = committed["floors"]["sizes"]["core6"]
    assert sizes["n_leaves"] == 96 and sizes["merkle_depth_first_leaf"] == 6
    assert sizes["mac_tags_bytes_32bit"] == 64 and sizes["signature_bytes"] == 64
