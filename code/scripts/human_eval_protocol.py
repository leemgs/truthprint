#!/usr/bin/env python3
"""Independent human-evaluation protocol for the frozen 50-sentence blind packet.

The Truthprint paper reports a blinded *LLM-assistant* reading (id A1) of a
stratified 50-sentence open-domain verification sheet.  This module supports the
separate, pre-registered *human* protocol (packet frozen, zero responses
collected):

  * exact blind-sheet schema contract (TPH-001 ... TPH-050) and a validator for
    returned sheets -- leak-free (no gold record, automatic-match flag, A1 label,
    topic, writer, document id or condition in the blind sheet);
  * purely analytical design computations for the precision/power numbers quoted
    in the appendix: Wilson 95% score half-widths, the large-sample delta-method
    standard error of Cohen's kappa for two binary raters, and the exact two-sided
    McNemar minimum detectable paired difference at 80% power.

No human response, annotation, simulated label or model output is created,
stored or read by this module: every number below is a closed-form or exact
binomial design quantity computed from the sample size alone.  The response
columns of the frozen template are empty by design.

Design summary (verified against the frozen packet):
  - n = 50, blind ids TPH-001..TPH-050 (row shuffle seed 20261222);
  - same sentence-and-language set as the committed 50-sentence sheet
    (selection seed 20261220);
  - languages: zh 13, ar 13, de 12, ko 12; writers W1 25 / W2 25;
  - 12 topics with 4-5 sentences each; 40 sentences with the clean core6 record
    realized and 10 without;
  - two independent annotator copies (annotator_A_sheet.csv,
    annotator_B_sheet.csv) with empty response columns;
  - responses: semantic_preservation in {0,1}; fluency 1-5; nine acc_<field>
    entries in {0,1}; field_accuracy 0-9 (sum of the nine when all filled);
    notes optional.  Blank answers are permitted when unsure and are reported
    as missing, never imputed.

Run ``python3 scripts/human_eval_protocol.py`` to print the analytical design
summary as JSON.
"""
from __future__ import annotations

import json
import math
import sys

Z_95 = 1.959963984540054

SAMPLE_SIZE = 50
BLIND_ID_PREFIX = "TPH"
BLIND_ID_FORMAT = "TPH-{i:03d}"
TARGET_LANGUAGES = ("ar", "zh", "de", "ko")
EXPECTED_LANGUAGE_COUNTS = {"zh": 13, "ar": 13, "de": 12, "ko": 12}
FIELDS = (
    "agent",
    "patient",
    "predicate",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation",
)
EXT_COLUMNS = tuple(f"ext_{f}" for f in FIELDS)
ACC_COLUMNS = tuple(f"acc_{f}" for f in FIELDS)
RESPONSE_COLUMNS = (
    "semantic_preservation",
    "fluency",
    "field_accuracy",
) + ACC_COLUMNS
# Exactly the 27 columns of the frozen blind template
# (truthprint_human_validation_sheet.csv / annotator_A|B_sheet.csv).
BLIND_COLUMNS = (
    "tph_id",
    "target_language",
    "source_sentence",
    "translated_sentence",
) + EXT_COLUMNS + RESPONSE_COLUMNS + ("annotator_id", "notes")

# Columns that must never appear in the blind sheet given to an annotator.
FORBIDDEN_BLIND_COLUMNS = frozenset(
    {
        "sent_id",
        "doc_id",
        "topic",
        "writer_role",
        "writer_model",
        "condition",
        "old_ODH_id",
        "translator_model",
        "extractor_model",
        "gold_agent",
        "gold_patient",
        "gold_predicate",
        "gold_polarity",
        "gold_quantity",
        "gold_time_dir",
        "gold_modality",
        "gold_attribution",
        "gold_causation",
        "auto_match_agent",
        "auto_match_patient",
        "auto_match_predicate",
        "auto_match_polarity",
        "auto_match_quantity",
        "auto_match_time_dir",
        "auto_match_modality",
        "auto_match_attribution",
        "auto_match_causation",
        "clean_core6_match",
        "trans_cat4_match",
        "trans_core6_match",
        "trans_full9_match",
    }
)

FLUENCY_VALUES = (1, 2, 3, 4, 5)


# ---------------------------------------------------------------------------
# Blind-sheet schema and return-sheet validation (no data are stored here)
# ---------------------------------------------------------------------------

def validate_blind_template(rows: list[dict]) -> list[str]:
    """Validate the frozen blind template (list of dict rows).

    Returns a list of human-readable errors; an empty list means the sheet
    satisfies the frozen schema contract: 50 unique rows TPH-001..TPH-050, the
    27 expected columns, no leaked key/author-label columns, and empty response
    columns.
    """
    errors: list[str] = []
    if not rows:
        return ["empty sheet"]
    columns = tuple(rows[0].keys())
    if columns != BLIND_COLUMNS:
        missing = [c for c in BLIND_COLUMNS if c not in columns]
        extra = [c for c in columns if c not in BLIND_COLUMNS]
        errors.append(f"column mismatch: missing={missing} extra={extra}")
    leaked = sorted(set(columns) & FORBIDDEN_BLIND_COLUMNS)
    if leaked:
        errors.append(f"leaked key columns present: {leaked}")
    if len(rows) != SAMPLE_SIZE:
        errors.append(f"expected {SAMPLE_SIZE} rows, got {len(rows)}")
    expected_ids = [BLIND_ID_FORMAT.format(i=i) for i in range(1, len(rows) + 1)]
    ids = [str(r.get("tph_id", "")) for r in rows]
    if ids != expected_ids:
        errors.append("blind ids are not TPH-001..TPH-050 in order")
    for r in rows:
        rid = r.get("tph_id", "?")
        if r.get("target_language") not in TARGET_LANGUAGES:
            errors.append(f"{rid}: unexpected target_language {r.get('target_language')!r}")
        if not str(r.get("source_sentence", "")).strip():
            errors.append(f"{rid}: empty source_sentence")
        if not str(r.get("translated_sentence", "")).strip():
            errors.append(f"{rid}: empty translated_sentence")
        for c in RESPONSE_COLUMNS + ("notes",):
            if str(r.get(c, "") or "").strip():
                errors.append(f"{rid}: template response column {c!r} is not empty")
    counts = {}
    for r in rows:
        lang = r.get("target_language")
        counts[lang] = counts.get(lang, 0) + 1
    if counts != EXPECTED_LANGUAGE_COUNTS:
        errors.append(
            f"language strata {counts} != expected {EXPECTED_LANGUAGE_COUNTS}"
        )
    return errors


def validate_return_sheet(rows: list[dict]) -> tuple[list[str], dict]:
    """Validate a returned (filled) annotator sheet and summarise completeness.

    Blank response cells are allowed (an annotator may leave an item blank when
    unsure) and are counted as missing; filled cells must satisfy the allowed
    value sets.  Returns ``(errors, summary)``.
    """
    errors: list[str] = []
    summary = {
        "n_rows": len(rows),
        "annotator_ids": sorted({str(r.get("annotator_id", "")).strip() for r in rows if str(r.get("annotator_id", "")).strip()}),
        "n_semantic_preservation_filled": 0,
        "n_fluency_filled": 0,
        "n_field_accuracy_filled": 0,
        "n_acc_filled_cells": 0,
        "n_all_nine_acc_filled": 0,
        "n_notes_filled": 0,
    }
    for r in rows:
        rid = r.get("tph_id", "?")
        sp = str(r.get("semantic_preservation", "") or "").strip()
        if sp:
            summary["n_semantic_preservation_filled"] += 1
            if sp not in {"0", "1"}:
                errors.append(f"{rid}: semantic_preservation={sp!r} not in 0/1")
        fl = str(r.get("fluency", "") or "").strip()
        if fl:
            summary["n_fluency_filled"] += 1
            if fl not in {str(v) for v in FLUENCY_VALUES}:
                errors.append(f"{rid}: fluency={fl!r} not in 1..5")
        acc_vals = []
        for c in ACC_COLUMNS:
            v = str(r.get(c, "") or "").strip()
            if v:
                summary["n_acc_filled_cells"] += 1
                acc_vals.append(v)
                if v not in {"0", "1"}:
                    errors.append(f"{rid}: {c}={v!r} not in 0/1")
        if len(acc_vals) == len(ACC_COLUMNS):
            summary["n_all_nine_acc_filled"] += 1
        fa = str(r.get("field_accuracy", "") or "").strip()
        if fa:
            summary["n_field_accuracy_filled"] += 1
            if fa not in {str(v) for v in range(0, len(FIELDS) + 1)}:
                errors.append(f"{rid}: field_accuracy={fa!r} not in 0..9")
            elif len(acc_vals) == len(ACC_COLUMNS) and all(v in {"0", "1"} for v in acc_vals):
                if int(fa) != sum(int(v) for v in acc_vals):
                    errors.append(
                        f"{rid}: field_accuracy={fa} != sum(acc_*)={sum(int(v) for v in acc_vals)}"
                    )
        if str(r.get("notes", "") or "").strip():
            summary["n_notes_filled"] += 1
    return errors, summary


# ---------------------------------------------------------------------------
# Analytical design quantities (deterministic, no observations)
# ---------------------------------------------------------------------------

def wilson_interval(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """Wilson score 95% interval for k successes in n trials."""
    if n <= 0:
        return (0.0, 1.0)
    phat = k / n
    den = 1.0 + z * z / n
    centre = (phat + z * z / (2 * n)) / den
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def wilson_half_width(n: int, p: float, z: float = Z_95) -> float:
    """Half-width of the Wilson 95% interval at observed proportion p."""
    den = 1.0 + z * z / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den


def kappa_from_cells(cells: tuple[float, float, float, float]) -> float:
    """Cohen's kappa for a 2x2 table (p11, p10, p01, p00) of proportions."""
    p11, p10, p01, p00 = cells
    r1 = p11 + p10
    r0 = p01 + p00
    c1 = p11 + p01
    c0 = p10 + p00
    po = p11 + p00
    pe = r1 * c1 + r0 * c0
    return (po - pe) / (1 - pe)


def kappa_grad(cells: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    """Gradient of kappa w.r.t. the four cell proportions (delta method)."""
    p11, p10, p01, p00 = cells
    r1 = p11 + p10
    r0 = p01 + p00
    c1 = p11 + p01
    c0 = p10 + p00
    po = p11 + p00
    pe = r1 * c1 + r0 * c0
    n_den = 1 - pe
    dpo = (1.0, 0.0, 0.0, 1.0)
    dpe = (c1 + r1, c1 + r0, c0 + r1, c0 + r0)
    return tuple((n_den * dpo[i] - (1 - po) * dpe[i]) / (n_den * n_den) for i in range(4))


def kappa_symmetric_cells(prevalence: float, kappa: float) -> tuple[float, float, float, float]:
    """2x2 cell proportions for two binary raters with equal prevalence and kappa."""
    p = prevalence
    p11 = p * p + kappa * p * (1 - p)
    p10 = p * (1 - p) * (1 - kappa)
    p00 = (1 - p) ** 2 + kappa * p * (1 - p)
    return (p11, p10, p10, p00)


def kappa_se(n: int, prevalence: float, kappa: float) -> float:
    """Large-sample delta-method standard error of Cohen's kappa (2x2 table)."""
    cells = kappa_symmetric_cells(prevalence, kappa)
    g = kappa_grad(cells)
    var = 0.0
    for i in range(4):
        for j in range(4):
            cov = (cells[i] * (1.0 if i == j else 0.0) - cells[i] * cells[j]) / n
            var += g[i] * g[j] * cov
    return math.sqrt(var)


def _two_sided_exact_crit(m: int, alpha: float = 0.05) -> int:
    """Largest c with two-sided exact binomial tail <= alpha under p=0.5."""
    if m <= 0:
        return -1
    c = -1
    for k in range(0, m // 2 + 1):
        tail = 2.0 * sum(math.comb(m, j) for j in range(0, k + 1)) / (2 ** m)
        if tail <= alpha + 1e-15:
            c = k
        else:
            break
    return c


def _binom_pmf(k: int, n: int, p: float) -> float:
    return math.comb(n, k) * (p ** k) * ((1 - p) ** (n - k))


def mcnemar_exact_power(
    n: int,
    discordant_rate: float,
    delta: float,
    alpha: float = 0.05,
    _cache: dict | None = None,
) -> float:
    """Power of the exact two-sided McNemar test on n paired binary items.

    Each item is concordant with probability ``1 - discordant_rate`` and
    discordant otherwise; given discordant, the first rater is YES/second NO
    with probability ``(1 + delta) / 2``.  ``delta`` (0..1) is the net
    imbalance among discordant pairs; the implied paired accuracy (or rate)
    difference is ``discordant_rate * delta``.  No random draws are made: the
    power is summed exactly over the binomial discordant count.
    """
    if discordant_rate <= 0:
        return 0.0
    cache = _cache if _cache is not None else {}
    p_hi = (1.0 + delta) / 2.0
    power = 0.0
    for m in range(n + 1):
        pm = _binom_pmf(m, n, discordant_rate)
        if pm < 1e-14:
            continue
        if m not in cache:
            cache[m] = _two_sided_exact_crit(m, alpha)
        c = cache[m]
        if c < 0:
            continue
        prob = 0.0
        for k in range(0, c + 1):
            prob += _binom_pmf(k, m, p_hi)
        for k in range(m - c, m + 1):
            prob += _binom_pmf(k, m, p_hi)
        power += pm * prob
    return power


def mcnemar_min_detectable_delta(
    n: int,
    discordant_rate: float,
    alpha: float = 0.05,
    target_power: float = 0.80,
    step: float = 0.005,
) -> float | None:
    """Smallest discordant-pair imbalance delta with power >= target_power."""
    cache: dict = {}
    steps = int(round(1.0 / step))
    for i in range(0, steps + 1):
        delta = i * step
        if mcnemar_exact_power(n, discordant_rate, delta, alpha, cache) >= target_power:
            return round(delta, 3)
    return None


def design_summary() -> dict:
    """The analytical precision/power numbers quoted in the appendix."""
    n = SAMPLE_SIZE
    summary = {
        "sample_size": n,
        "z_95": Z_95,
        "wilson_half_width_by_p": {
            f"{p:.2f}": round(wilson_half_width(n, p), 3) for p in (0.5, 0.7, 0.85, 0.9)
        },
        "kappa_ci95_half_width": {
            f"prevalence_{p:.1f}": {
                f"kappa_{k:.1f}": round(Z_95 * kappa_se(n, p, k), 3)
                for k in (0.6, 0.7, 0.8, 0.9)
            }
            for p in (0.5, 0.7)
        },
        "mcnemar_exact_mde": {
            f"discordant_rate_{d:.1f}": {
                "delta": mcnemar_min_detectable_delta(n, d),
                "implied_rate_difference": (
                    None
                    if mcnemar_min_detectable_delta(n, d) is None
                    else round(d * mcnemar_min_detectable_delta(n, d), 3)
                ),
                "max_power_at_delta_1": round(mcnemar_exact_power(n, d, 1.0), 3),
            }
            for d in (0.1, 0.2, 0.3)
        },
    }
    return summary


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--validate":
        import csv

        path = argv[1]
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        errors = validate_blind_template(rows)
        print(json.dumps({"path": path, "rows": len(rows), "errors": errors}, ensure_ascii=False, indent=2))
        return 1 if errors else 0
    print(json.dumps(design_summary(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
