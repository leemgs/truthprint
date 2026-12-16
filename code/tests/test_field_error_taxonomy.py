"""The committed field-error taxonomy must reproduce from the released raw run.

`paper/results/field_error_taxonomy.json` is derived (lexicon only, no model) from
the committed NLLB run under `paper/results/realmt_b2/`. This test regenerates it
and requires exact agreement, so the committed file cannot drift from the run it
describes; it then checks that the numbers the paper quotes from it are present in
the manuscript. Values are quantized in the script, so the comparison is stable
across platforms and Python versions.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_field_errors.py"
    spec = importlib.util.spec_from_file_location("field_errors", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_taxonomy_matches_committed_result():
    mod = _load()
    regenerated = json.loads(json.dumps(mod.analyse(RESULTS / "realmt_b2")))
    committed = json.loads((RESULTS / "field_error_taxonomy.json").read_text(encoding="utf-8"))
    assert regenerated == committed


def test_taxonomy_matches_the_paper():
    result = json.loads((RESULTS / "field_error_taxonomy.json").read_text(encoding="utf-8"))
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    tex = src.read_text(encoding="utf-8")
    tex_norm = " ".join(tex.split())  # tables align cells with spaces

    # The split quoted in Sec. 8.2 and in the Limitations paragraph.
    summary = result["core6_summary"]
    assert summary["failed"] == 1248 and summary["abstain_only"] == 992
    assert summary["any_misread"] == 256
    assert "79.5\\%" in tex
    assert "1{,}248" in tex and "992" in tex and "256" in tex

    # Per-cell shares quoted in the appendix section.
    ar = result["conditions"]["ar"]["per_field"]
    de = result["conditions"]["de"]["per_field"]
    ko = result["conditions"]["ko"]["per_field"]
    assert f"{ar['patient']['abstain_rate'][0]:.3f}" == "0.593"
    assert f"{ar['predicate']['abstain_rate'][0]:.3f}" == "0.207"
    assert f"{de['modality']['misread_rate'][0]:.3f}" == "0.240"
    for cond, value in (("ko", "0.260"), ("rt", "0.300"), ("zh", "0.234")):
        assert f"{result['conditions'][cond]['per_field']['causation']['misread_rate'][0]:.3f}" == value
    for cell in ("0.593", "0.207", "0.240", "0.260", "0.300", "0.234"):
        assert cell in tex, cell

    # The per-field matrix table and the failure-split table quote these cells.
    for cond in ("rt", "ko", "hi", "zh", "ar", "de"):
        for field, rate in result["conditions"][cond]["per_field"].items():
            assert f"{rate['correct_rate']:.3f}" in tex, (cond, field)
        split = result["conditions"][cond]["core6"]
        row = (f"{cond.upper()} & {split['failed']} & {split['abstain_only']} & "
               f"{split['any_misread']} & {split['measured_sentence_rate']:.3f} & "
               f"{split['oracle_coverage_sentence_rate']:.3f}")
        if cond != "hi":
            assert " ".join(row.split()) in tex_norm, row

    # The measured sentence rates are the ones the attribution run reports.
    provenance = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    core6 = provenance["contracts"]["core6"]["conditions"]
    for cond in ("rt", "ko", "hi", "zh", "ar", "de"):
        measured = result["conditions"][cond]["core6"]["measured_sentence_rate"]
        assert abs(measured - core6[cond]["sentence_tpr"][0]) < 1e-9
