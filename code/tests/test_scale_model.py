"""The committed scale model must reproduce from the released result files.

`paper/results/scale_model.json` is derived (no model, no translation) from
`semantic_fp.json`, `provenance_realmt.json` and `ledger_scale.json`. This test
regenerates it and requires exact agreement, then checks the numbers the paper
quotes from it. Values are quantized in the script, so the comparison is stable
across platforms and Python versions.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_scale_model.py"
    spec = importlib.util.spec_from_file_location("scale_model", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _inputs() -> tuple[dict, dict, dict]:
    def read(name: str) -> dict:
        return json.loads((RESULTS / name).read_text(encoding="utf-8"))
    return read("provenance_realmt.json"), read("semantic_fp.json"), read("ledger_scale.json")


def test_scale_model_matches_committed_result():
    mod = _load()
    regenerated = json.loads(json.dumps(mod.analyse(*_inputs())))
    committed = json.loads((RESULTS / "scale_model.json").read_text(encoding="utf-8"))
    assert regenerated == committed


def test_predictions_are_consistent_with_the_measured_id_free_runs():
    result = json.loads((RESULTS / "scale_model.json").read_text(encoding="utf-8"))
    core = result["contracts"]["core6"]["lengths"]
    # The model must land within a factor of three of what the released
    # 100,050-document run measured; otherwise the paper's claim that the
    # measured rate "is the contract-collision floor in action" is wrong.
    predicted = core["16"]["false_attribution_per_pair_measured_floor"]
    measured = result["measured_id_free"]["core6"]["100050"]["per_pair"]
    assert 1.0 / 3.0 < measured / predicted < 3.0
    # Specificity must improve with document length and degrade sharply below
    # the evaluated 16 sentences.
    values = [core[str(n)]["false_attribution_per_pair_measured_floor"] for n in (4, 8, 16, 32)]
    assert values == sorted(values, reverse=True)
    # full9 must be orders of magnitude more specific at the same length.
    full9 = result["contracts"]["full9"]["lengths"]["16"]["false_attribution_per_pair_measured_floor"]
    assert full9 < core["16"]["false_attribution_per_pair_measured_floor"] / 1000


def test_model_matches_the_paper():
    result = json.loads((RESULTS / "scale_model.json").read_text(encoding="utf-8"))
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    # Drop hyphenation hints so path names can be matched as written.
    tex = src.read_text(encoding="utf-8").replace("\\allowbreak ", "").replace("\\allowbreak", "")

    core = result["contracts"]["core6"]["lengths"]

    def sci(value: float) -> str:
        mantissa, exponent = f"{value:.1e}".split("e")
        return f"{mantissa}\\times10^{{{int(exponent)}}}"

    assert sci(core["16"]["false_attribution_per_pair_measured_floor"]) in tex
    assert sci(core["4"]["false_attribution_per_pair_measured_floor"]) in tex
    assert sci(result["measured_id_free"]["core6"]["100050"]["per_pair"]) in tex
    # The script name may be hyphen-split with \allowbreak; the stem must be there.
    assert "scale\\_model.py" in tex
    assert "\\ref{app:scale}" in tex
    assert "\\ref{tab:scale}" in tex
    assert "semantic\\_fp.md" in tex
