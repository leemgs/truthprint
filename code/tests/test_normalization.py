"""Extractor error decomposition and vocabulary-independent normalization:
committed results regenerate, levels are monotone, and frozen numbers match
the committed runs (no contradiction with the 3B/7B/NLLB results)."""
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
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_normalization.py"
    spec = importlib.util.spec_from_file_location("eval_normalization", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_normalization_committed_result_regenerates():
    mod = _mod()
    committed = json.loads((RESULTS / "normalization.json").read_text(encoding="utf-8"))
    regen = mod.evaluate(RESULTS / "realmt_b2", RESULTS)
    assert _close(regen, committed)


def test_levels_are_monotone_and_frozen_matches_committed_runs():
    res = json.loads((RESULTS / "normalization.json").read_text(encoding="utf-8"))
    levels = ["frozen", "surface", "canonical", "extended"]
    blocks = [
        res["template_nllb"]["conditions"],
        res["same_text_0.5b_first_sample"]["conditions"],
        res["same_text_3b_validated"]["conditions"],
        res["same_text_7b_validated"]["conditions"],
    ]
    for block in blocks:
        for cond, row in block.items():
            vals = [row[lvl] for lvl in levels]
            assert all(b >= a - 1e-9 for a, b in zip(vals, vals[1:])), (cond, vals)
            if "frozen_matches_committed" in row:
                assert row["frozen_matches_committed"] is True, cond
    # NLLB template: 4,800 - 3,552 = 1,248 frozen failures; vocabulary-independent levels
    # fix 54 of 1,248 (6 surface + 48 canonical); extended fixes 324 and 870 remain drift.
    st = res["template_nllb"]["sentence_transitions_total"]
    assert st["fixed_at_surface"] == 6 and st["fixed_at_canonical"] == 48
    assert st["fixed_at_extended"] == 324 and st["still_wrong"] == 870
    # 7B: surface normalization helps German and never hurts any language
    row7 = res["same_text_7b_validated"]["conditions"]
    assert row7["de"]["surface"] > row7["de"]["frozen"]
    assert row7["ko"]["canonical"] > row7["ko"]["frozen"]
    for cond in ("zh", "hi"):
        assert row7[cond]["canonical"] == row7[cond]["frozen"]


def test_heldout_edited_tamper_translations():
    """Held-out check: translations of edited sentences committed 2026-11-09,
    before the canonicalizer was designed; the same fixed rules must help."""
    res = json.loads((RESULTS / "normalization.json").read_text(encoding="utf-8"))
    ho = res["heldout_edited"]["edited_tamper"]
    st = ho["sentence_transitions_total"]
    assert st["correct_frozen"] == 3576
    assert st["fixed_at_surface"] == 7 and st["fixed_at_canonical"] == 50
    assert st["fixed_at_extended"] == 320 and st["still_wrong"] == 847
    assert 3576 + 7 + 50 + 320 + 847 == 4800
    for cond, row in ho["conditions"].items():
        assert row["n"] == 800
        assert row["surface"] >= row["frozen"] - 1e-9
        assert row["canonical"] >= row["surface"] - 1e-9
        assert row["extended"] >= row["canonical"] - 1e-9
    # the vocabulary-independent levels fix 57 of 1,224 frozen failures (4.7%)
    assert st["fixed_at_surface"] + st["fixed_at_canonical"] == 57
    llm = res["heldout_edited"]["llm_edited_tamper"]["conditions"]
    assert llm["ko"]["canonical"] > llm["ko"]["frozen"]
    assert llm["ar"]["canonical"] > llm["ar"]["frozen"]


def test_open_domain_residual_is_semantic_not_orthographic():
    res = json.loads((RESULTS / "normalization.json").read_text(encoding="utf-8"))
    tax = res["open_domain_taxonomy"]["lexeme_overlap_total"]
    assert tax["lexeme_mismatch"] == 717
    assert 0.55 < tax["lexeme_overlap_share"] < 0.70
    # the LLM extractor almost never abstains: failures are misreads
    for cond in ("clean", "para", "t1_ko", "t1_de"):
        row = res["open_domain_taxonomy"]["conditions"][cond]
        assert row["misread"] > 0.95 * row["field_mismatches"]


def test_mistral_same_text_heldout_normalization():
    """Held-out generator family: Mistral-7B same-text validated text (per-800 rates)."""
    res = json.loads((RESULTS / "normalization.json").read_text(encoding="utf-8"))
    sm = res["same_text_mistral_validated"]["conditions"]
    assert sm["ko"]["n"] == 742
    for cond in ("ko", "ar", "de", "zh", "hi"):
        row = sm[cond]
        assert row["frozen_matches_committed_800"] is True
        assert row["per800"]["canonical"] >= row["per800"]["frozen"] - 0.006
    assert sm["ko"]["per800"]["canonical"] == 0.6725
    assert sm["ar"]["per800"]["canonical"] == 0.63875
    assert sm["de"]["per800"]["surface"] == 0.7475
    assert sm["hi"]["per800"]["surface"] < sm["hi"]["per800"]["frozen"]
