#!/usr/bin/env python3
"""W5 — Truthprint TPH-001..TPH-050 human-validation kit: distribution check +
automatic scoring + inter-annotator agreement (IAA).

The R7 review (W5) says: human responses are 0, IAA is absent, and the only
blinded reading is one LLM assistant (A1, kappa<=0.10).  This script does NOT
create, fill or invent any annotation.  It reads whatever real annotator
responses exist (CSV or XLSX copies of `annotator_A_sheet.csv` /
`annotator_B_sheet.csv`, with the annotation columns filled by humans) and
computes, against the blind-packet key (`KEY_DO_NOT_OPEN/KEY_TPH_blinded_mapping.csv`,
read only here):

  * completeness / validity of each returned sheet (filled rows, invalid cells);
  * inter-annotator agreement between independent human annotators:
      - semantic_preservation (0/1): Cohen's kappa (pairwise), Fleiss' kappa
        (>=3 annotators), Krippendorff's alpha (nominal);
      - acc_<field> (9 binary fields, per field and pooled 50x9): Cohen's kappa,
        Krippendorff's alpha (nominal);
      - field_accuracy (0..9): quadratic weighted kappa, Pearson r, Spearman
        rho, exact-agreement rate, mean absolute difference;
      - fluency (1..5): quadratic weighted kappa, Spearman rho, exact agreement;
  * agreement of each human annotator with the declared-spec automatic flags
    (auto_match_<field> = whether X1's ext_<field> equals gold_<field>) and
    the annotator's field_accuracy vs trans_field_match_count;
  * optional comparison with the LLM-assistant reference labels
    (`A1_LLM_reference_labels.csv`) — always labelled "LLM assistant A1
    (not a human annotator)";
  * pre-registered IAA decision rule:
      kappa >= 0.80 almost perfect | 0.61-0.80 substantial | 0.41-0.60 moderate
      | < 0.41 weak.  A consensus label is reported only for items where all
      annotators agree; ties stay unresolved (never broken by inventing a
      value), and if semantic_preservation kappa < 0.61 or pooled acc kappa
      < 0.61 the report flags "adjudication required" before any consensus
      figure is used in the paper.

Honesty rules enforced in code:
  - if no annotator file is supplied, or all supplied files have zero filled
    annotation cells, the output states `human_answers = 0` and
    `status = NO_HUMAN_RESPONSES` (this is the current state of the kit);
  - `--self-test` runs ONLY synthetic fixtures in a temp directory and prints
    `ALL_SYNTHETIC`; its numbers are never written next to real results.

Usage
-----
    python3 score_tph_human.py --kit-dir /workspace/downloads/truthprint-human-eval \
        --annotator-files annotator_A_filled.csv annotator_B_filled.csv \
        --out tph-HUMAN-SCORING
    python3 score_tph_human.py --kit-dir ... --self-test
    python3 score_tph_human.py --kit-dir ... --check-kit     # integrity + blanks only
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import statistics
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

FIELDS = ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
          "modality", "attribution", "causation"]
ACC_COLS = [f"acc_{f}" for f in FIELDS]
EXT_COLS = [f"ext_{f}" for f in FIELDS]
RESPONSE_COLS = ["semantic_preservation", "fluency"] + ACC_COLS
KAPPA_BANDS = [(0.80, "almost_perfect"), (0.61, "substantial"), (0.41, "moderate"),
               (float("-inf"), "weak")]
IAA_ADJUDICATION_THRESHOLD = 0.61


# --------------------------------------------------------------------------- #
# statistics (stdlib only; validated against sklearn/scipy in --self-test)
# --------------------------------------------------------------------------- #
def cohen_kappa(a: list, b: list, labels: list | None = None) -> float | None:
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    n = len(pairs)
    if n == 0:
        return None
    labs = labels or sorted(set(x for x, _ in pairs) | set(y for _, y in pairs))
    k = len(labs)
    if k < 2:
        return None
    idx = {v: i for i, v in enumerate(labs)}
    cm = [[0] * k for _ in range(k)]
    for x, y in pairs:
        cm[idx[x]][idx[y]] += 1
    po = sum(cm[i][i] for i in range(k)) / n
    row = [sum(cm[i]) / n for i in range(k)]
    col = [sum(cm[i][j] for i in range(k)) / n for j in range(k)]
    pe = sum(row[i] * col[i] for i in range(k))
    if abs(1.0 - pe) < 1e-15:
        return None  # chance agreement is 1: undefined, even with perfect raw agreement
    return (po - pe) / (1.0 - pe)


def quadratic_weighted_kappa(a: list, b: list, lo: int, hi: int) -> float | None:
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    n = len(pairs)
    if n == 0:
        return None
    labs = list(range(lo, hi + 1))
    k = len(labs)
    idx = {v: i for i, v in enumerate(labs)}
    cm = [[0] * k for _ in range(k)]
    for x, y in pairs:
        if x not in idx or y not in idx:
            return None
        cm[idx[x]][idx[y]] += 1
    row = [sum(cm[i]) for i in range(k)]
    col = [sum(cm[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / ((k - 1) ** 2)
            num += w * cm[i][j]
            den += w * row[i] * col[j] / n
    if den == 0:
        return None  # expected disagreement is zero
    return 1.0 - num / den


def fleiss_kappa(ratings: list[list]) -> float | None:
    """ratings: list (items) of lists of available ratings (>=2 per item)."""
    rows = [r for r in ratings if len(r) >= 2]
    if not rows:
        return None
    cats = sorted({v for r in rows for v in r})
    if len(cats) < 2:
        return None
    P = []
    for r in rows:
        n = len(r)
        c = Counter(r)
        P.append((sum(c[k] * (c[k] - 1) for k in c)) / (n * (n - 1)))
    pbar = sum(P) / len(P)
    pcols = {k: sum(r.count(k) for r in rows) / sum(len(r) for r in rows) for k in cats}
    pe = sum(p * p for p in pcols.values())
    if abs(1.0 - pe) < 1e-15:
        return None
    return (pbar - pe) / (1.0 - pe)


def krippendorff_alpha_nominal(ratings: list[list]) -> float | None:
    """Nominal Krippendorff alpha with missing values (items with >=2 ratings)."""
    rows = [r for r in ratings if len(r) >= 2]
    if not rows:
        return None
    total_vals = sum(len(r) for r in rows)
    Do_num = 0.0
    for r in rows:
        m = len(r)
        c = Counter(r)
        # ordered pairs with different values = m*(m-1) - sum c*(c-1)
        diff = m * (m - 1) - sum(v * (v - 1) for v in c.values())
        Do_num += diff / (m - 1)
    Do = Do_num / total_vals
    co = Counter(v for r in rows for v in r)
    n = total_vals
    De = (n * n - sum(v * v for v in co.values())) / (n * (n - 1))
    if De == 0:
        return None  # expected disagreement is zero
    return 1.0 - Do / De


def pearson(a: list, b: list) -> float | None:
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(pairs) < 2:
        return None
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in pairs) / math.sqrt(sxx * syy)


def _ranks(xs: list) -> list[float]:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(a: list, b: list) -> float | None:
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(pairs) < 2:
        return None
    return pearson(_ranks([p[0] for p in pairs]), _ranks([p[1] for p in pairs]))


def band(kappa: float | None) -> str:
    if kappa is None:
        return "not_estimable"
    for lo, name in KAPPA_BANDS:
        if kappa >= lo:
            return name
    return "weak"


# --------------------------------------------------------------------------- #
# sheet reading
# --------------------------------------------------------------------------- #
def _open_sheet(path: Path) -> list[dict]:
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook  # noqa: PLC0415
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"openpyxl required to read {path}: {exc}") from exc
        wb = load_workbook(path, data_only=True)
        # prefer sheets named *Annotation* / *annotation*
        names = wb.sheetnames
        target = None
        for nm in names:
            if "annotation" in nm.lower() and "annotator" in nm.lower():
                target = nm
                break
        if target is None:
            for nm in names:
                if "annotation" in nm.lower():
                    target = nm
                    break
        if target is None:
            raise RuntimeError(f"{path}: no Annotation sheet found among {names}")
        ws = wb[target]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        header = [str(h).strip() if h is not None else "" for h in rows[0]]
        out = []
        for r in rows[1:]:
            if r is None or all(v is None for v in r):
                continue
            out.append({header[i]: ("" if r[i] is None else str(r[i]).strip())
                        for i in range(min(len(header), len(r)))})
        return out
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(fh)]


def parse_annotator_sheet(path: Path) -> dict:
    # Explicitly AI-labelled sheets are not human evidence. This guard does
    # not prove human provenance; the coordinator must verify it independently.
    if re.search(r"(?:^|[_-])(?:AI|LLM|A1)(?:[_\-.]|$)", path.name, re.I):
        raise ValueError("AI-labelled sheet cannot be counted as a human return")
    rows = _open_sheet(path)
    if any(re.search(r"(?:^|[_ -])(?:AI|LLM|A1)(?:[_ -]|$)", r.get("annotator_id", ""), re.I)
           or re.search(r"\b(?:AI|LLM)\b", r.get("source_of_labels", ""), re.I)
           for r in rows):
        raise ValueError("AI-labelled annotator cannot be counted as a human return")
    responses = {}
    issues = []
    annotator_ids = Counter()
    for r in rows:
        tid = (r.get("tph_id") or "").strip()
        if not tid:
            continue
        if r.get("annotator_id"):
            annotator_ids[r["annotator_id"].strip()] += 1
        rec = {}
        for c in ["semantic_preservation", "fluency"] + ACC_COLS:
            raw = (r.get(c) or "").strip()
            if raw == "":
                rec[c] = None
                continue
            try:
                val = int(float(raw)) if c != "fluency" else int(float(raw))
            except ValueError:
                issues.append({"tph_id": tid, "column": c, "value": raw, "issue": "non_numeric"})
                rec[c] = None
                continue
            if c == "semantic_preservation" and val not in (0, 1):
                issues.append({"tph_id": tid, "column": c, "value": raw, "issue": "not_in_0_1"})
            elif c == "fluency" and val not in (1, 2, 3, 4, 5):
                issues.append({"tph_id": tid, "column": c, "value": raw, "issue": "not_in_1_5"})
            elif c.startswith("acc_") and val not in (0, 1):
                issues.append({"tph_id": tid, "column": c, "value": raw, "issue": "not_in_0_1"})
            rec[c] = val
        # field_accuracy consistency: if provided must equal sum of the 9 acc values
        fa_raw = (r.get("field_accuracy") or "").strip()
        acc_vals = [rec[c] for c in ACC_COLS]
        if all(v is not None for v in acc_vals):
            rec["field_accuracy_derived"] = sum(acc_vals)
            if fa_raw not in ("", None):
                try:
                    fa = int(float(fa_raw))
                    rec["field_accuracy_reported"] = fa
                    if fa != rec["field_accuracy_derived"]:
                        issues.append({"tph_id": tid, "column": "field_accuracy", "value": fa_raw,
                                       "issue": f"does_not_equal_sum_of_acc({rec['field_accuracy_derived']})"})
                except ValueError:
                    issues.append({"tph_id": tid, "column": "field_accuracy", "value": fa_raw,
                                   "issue": "non_numeric"})
        else:
            rec["field_accuracy_derived"] = None
        filled = sum(1 for c in RESPONSE_COLS if rec.get(c) is not None)
        rec["n_filled_cells"] = filled
        rec["tph_id"] = tid
        rec["notes"] = (r.get("notes") or "").strip()
        responses[tid] = rec
    name = path.name
    aid = ",".join(sorted(annotator_ids)) if annotator_ids else path.stem
    filled_rows = sum(1 for rec in responses.values() if rec["n_filled_cells"] > 0)
    return {"file": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "annotator_id_declared": aid, "n_rows": len(responses),
            "rows_with_any_annotation": filled_rows,
            "total_annotation_cells_filled": sum(r["n_filled_cells"] for r in responses.values()),
            "issues": issues, "responses": responses}


def load_key(kit_dir: Path) -> dict:
    key_path = kit_dir / "KEY_DO_NOT_OPEN" / "KEY_TPH_blinded_mapping.csv"
    rows = _open_sheet(key_path)
    out = {}
    for r in rows:
        tid = r["tph_id"].strip()
        out[tid] = r
    return out


def load_a1(kit_dir: Path) -> dict:
    p = kit_dir / "KEY_DO_NOT_OPEN" / "A1_LLM_reference_labels.csv"
    if not p.exists():
        return {}
    return {r["tph_id"].strip(): r for r in _open_sheet(p)}


def check_kit(kit_dir: Path) -> dict:
    """Integrity + blank-state check of the blind packet (no annotation)."""
    import subprocess  # noqa: PLC0415
    res = {"kit_dir": str(kit_dir), "files": {}, "checksums": None, "blank_check": {}}
    checks = subprocess.run(["sha256sum", "-c", "checksums.sha256"], cwd=kit_dir,
                            capture_output=True, text=True)
    res["checksums"] = {"rc": checks.returncode, "stdout": checks.stdout.strip().splitlines(),
                        "stderr": checks.stderr.strip()[-500:]}
    for f in ("annotator_A_sheet.csv", "annotator_B_sheet.csv", "truthprint_human_validation_sheet.csv"):
        p = kit_dir / f
        if p.exists():
            parsed = parse_annotator_sheet(p)
            res["blank_check"][f] = {"rows": parsed["n_rows"],
                                     "rows_with_any_annotation": parsed["rows_with_any_annotation"]}
    key_path = kit_dir / "KEY_DO_NOT_OPEN" / "KEY_TPH_blinded_mapping.csv"
    if key_path.exists():
        res["files"]["key_rows"] = len(load_key(kit_dir))
    res["human_answers_present"] = any(v["rows_with_any_annotation"] > 0
                                       for v in res["blank_check"].values())
    return res


# --------------------------------------------------------------------------- #
# IAA and agreement computation
# --------------------------------------------------------------------------- #
def pairwise_agreement(annotators: dict[str, dict], ids: list[str]) -> dict:
    names = sorted(annotators)
    out = {"pairs": {}, "per_annotator": {}}

    def get_value(a, tid, col):
        rec = annotators[a]["responses"].get(tid)
        return None if rec is None else rec.get(col)

    # per-annotator summary
    for a in names:
        resp = annotators[a]["responses"]
        n_items = sum(1 for tid in ids if resp.get(tid, {}).get("n_filled_cells", 0) > 0)
        out["per_annotator"][a] = {
            "annotator_id_declared": annotators[a]["annotator_id_declared"],
            "file": annotators[a]["file"],
            "items_with_any_annotation": n_items,
            "semantic_preservation_n": sum(1 for tid in ids if get_value(a, tid, "semantic_preservation") is not None),
            "semantic_preservation_mean": _mean_opt([get_value(a, tid, "semantic_preservation") for tid in ids]),
            "fluency_mean": _mean_opt([get_value(a, tid, "fluency") for tid in ids]),
            "field_accuracy_mean": _mean_opt([get_value(a, tid, "field_accuracy_derived") for tid in ids]),
            "acc_mean_over_sentences": _mean_opt([
                (sum(v for v in [get_value(a, tid, c) for c in ACC_COLS] if v is not None) /
                 max(1, sum(1 for c in ACC_COLS if get_value(a, tid, c) is not None)))
                for tid in ids if get_value(a, tid, "acc_agent") is not None]),
        }

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            pair = {"n_overlap": sum(1 for tid in ids
                                     if annotators[a]["responses"].get(tid, {}).get("n_filled_cells", 0) > 0
                                     and annotators[b]["responses"].get(tid, {}).get("n_filled_cells", 0) > 0)}
            sp_a = [get_value(a, t, "semantic_preservation") for t in ids]
            sp_b = [get_value(b, t, "semantic_preservation") for t in ids]
            k_sp = cohen_kappa(sp_a, sp_b, [0, 1])
            pair["semantic_preservation"] = {"kappa": _r(k_sp), "band": band(k_sp),
                                             "raw_agreement": _raw_agree(sp_a, sp_b),
                                             "n": _nboth(sp_a, sp_b), "paired_counts": _binary_marginals(sp_a, sp_b)}
            fl_a = [get_value(a, t, "fluency") for t in ids]
            fl_b = [get_value(b, t, "fluency") for t in ids]
            qwk_fl = quadratic_weighted_kappa(fl_a, fl_b, 1, 5)
            pair["fluency"] = {"quadratic_weighted_kappa": _r(qwk_fl), "band": band(qwk_fl),
                               "spearman": _r(spearman(fl_a, fl_b)),
                               "raw_agreement": _raw_agree(fl_a, fl_b), "n": _nboth(fl_a, fl_b)}
            fa_a = [get_value(a, t, "field_accuracy_derived") for t in ids]
            fa_b = [get_value(b, t, "field_accuracy_derived") for t in ids]
            qwk_fa = quadratic_weighted_kappa(fa_a, fa_b, 0, 9)
            mad = _mean_abs_diff(fa_a, fa_b)
            pair["field_accuracy"] = {"quadratic_weighted_kappa": _r(qwk_fa), "band": band(qwk_fa),
                                      "pearson": _r(pearson(fa_a, fa_b)),
                                      "spearman": _r(spearman(fa_a, fa_b)),
                                      "raw_agreement": _raw_agree(fa_a, fa_b),
                                      "mean_abs_diff": _r(mad), "n": _nboth(fa_a, fa_b)}
            per_field = {}
            pooled_a, pooled_b = [], []
            for c in ACC_COLS:
                va = [get_value(a, t, c) for t in ids]
                vb = [get_value(b, t, c) for t in ids]
                k = cohen_kappa(va, vb, [0, 1])
                per_field[c] = {"kappa": _r(k), "band": band(k),
                                "raw_agreement": _raw_agree(va, vb), "n": _nboth(va, vb), "paired_counts": _binary_marginals(va, vb)}
                pooled_a.extend(va)
                pooled_b.extend(vb)
            k_pool = cohen_kappa(pooled_a, pooled_b, [0, 1])
            pair["acc_fields"] = {"per_field": per_field,
                                  "pooled": {"kappa": _r(k_pool), "band": band(k_pool),
                                             "raw_agreement": _raw_agree(pooled_a, pooled_b),
                                             "n": _nboth(pooled_a, pooled_b), "paired_counts": _binary_marginals(pooled_a, pooled_b)}}
            out["pairs"][f"{a} vs {b}"] = pair

    # multi-rater statistics (>=2 annotators with data)
    if len(names) >= 2:
        sp_mat = [[v for v in [get_value(a, t, "semantic_preservation") for a in names] if v is not None]
                  for t in ids]
        out["multi_rater"] = {
            "semantic_preservation": {
                "krippendorff_alpha_nominal": _r(krippendorff_alpha_nominal(sp_mat)),
                "fleiss_kappa": _r(fleiss_kappa(sp_mat)) if len(names) >= 3 else None,
                "n_items_with_ge2": sum(1 for r in sp_mat if len(r) >= 2)},
        }
        for c in ACC_COLS:
            mat = [[v for v in [get_value(a, t, c) for a in names] if v is not None] for t in ids]
            out["multi_rater"].setdefault("acc_fields", {})[c] = {
                "krippendorff_alpha_nominal": _r(krippendorff_alpha_nominal(mat)),
                "n_items_with_ge2": sum(1 for r in mat if len(r) >= 2)}
        # Sentence-level pooling (key kept unchanged since the 2026-12-28
        # scoring): one unit per sentence holding every annotator's ratings on
        # all nine fields (up to 2 x 9 ratings), so between-field heterogeneity
        # enters the disagreement term.  This is not a per-cell rater
        # reliability estimate.
        pooled_mat = [[v for v in [get_value(a, t, c) for a in names for c in ACC_COLS] if v is not None]
                      for t in ids]
        out["multi_rater"]["acc_pooled_krippendorff_alpha_nominal"] = _r(
            krippendorff_alpha_nominal(pooled_mat))
        # Field-cell level: one unit per (item, field) cell rated by every
        # annotator (450 units x 2 raters on the returned packet).  This is the
        # unit that matches pooled Cohen's kappa (acc_fields.pooled.kappa).
        cell_mat = [[v for v in [get_value(a, t, c) for a in names] if v is not None]
                    for c in ACC_COLS for t in ids]
        out["multi_rater"]["acc_pooled_cell_level_krippendorff_alpha_nominal"] = _r(
            krippendorff_alpha_nominal(cell_mat))

    # consensus (only unanimous binary items; ties unresolved)
    consensus = {}
    if len(names) >= 2:
        for col, nvals in [("semantic_preservation", (0, 1))] + [(c, (0, 1)) for c in ACC_COLS]:
            lab = {}
            for t in ids:
                vals = [get_value(a, t, col) for a in names]
                vals = [v for v in vals if v is not None]
                if len(vals) < 2:
                    continue
                if len(set(vals)) == 1:
                    lab[t] = vals[0]
            consensus[col] = {"n_unanimous": len(lab), "n_pairs_with_ge2": sum(
                1 for t in ids if len([get_value(a, t, col) for a in names]) >= 2
                and sum(1 for a in names if get_value(a, t, col) is not None) >= 2)}
            if col == "semantic_preservation":
                consensus[col]["unanimous_rate"] = (_r(len(lab) / max(1, consensus[col]["n_pairs_with_ge2"]))
                                                    if consensus[col]["n_pairs_with_ge2"] else None)
        out["consensus_unanimous_only"] = consensus
    return out


def human_vs_gold(annotators: dict[str, dict], ids: list[str], key: dict) -> dict:
    out = {}
    for a in sorted(annotators):
        resp = annotators[a]["responses"]

        def g(t, col):
            rec = resp.get(t)
            return None if rec is None else rec.get(col)

        res = {"acc_vs_auto_match": {}, "field_accuracy_vs_trans_field_match_count": {}}
        pooled_h, pooled_g = [], []
        for c in ACC_COLS:
            hv = [g(t, c) for t in ids]
            gv = [int(key[t][f"auto_match_{c}"]) if key.get(t, {}).get(f"auto_match_{c}", "") != "" else None
                  for t in ids]
            k = cohen_kappa(hv, gv, [0, 1])
            res["acc_vs_auto_match"][c] = {"kappa": _r(k), "band": band(k),
                                           "raw_agreement": _raw_agree(hv, gv), "n": _nboth(hv, gv)}
            pooled_h.extend(hv)
            pooled_g.extend(gv)
        kp = cohen_kappa(pooled_h, pooled_g, [0, 1])
        res["acc_vs_auto_match"]["pooled"] = {"kappa": _r(kp), "band": band(kp),
                                              "raw_agreement": _raw_agree(pooled_h, pooled_g),
                                              "n": _nboth(pooled_h, pooled_g)}
        hv = [g(t, "field_accuracy_derived") for t in ids]
        gv = []
        for t in ids:
            v = key.get(t, {}).get("trans_field_match_count", "")
            gv.append(int(float(v)) if v not in ("", None) else None)
        res["field_accuracy_vs_trans_field_match_count"] = {
            "pearson": _r(pearson(hv, gv)), "spearman": _r(spearman(hv, gv)),
            "mean_human": _r(_mean_opt(hv)), "mean_auto": _r(_mean_opt(gv)),
            "mean_abs_diff": _r(_mean_abs_diff(hv, gv)), "n": _nboth(hv, gv)}
        out[a] = res
    return out


def human_vs_a1(annotators: dict[str, dict], ids: list[str], a1: dict) -> dict:
    if not a1:
        return {}
    out = {"source_of_labels": "LLM assistant A1 (NOT a human annotator)"}
    for a in sorted(annotators):
        resp = annotators[a]["responses"]

        def g(t, col):
            rec = resp.get(t)
            return None if rec is None else rec.get(col)

        res = {}
        hv = [g(t, "semantic_preservation") for t in ids]
        av = [int(a1[t]["semantic_preservation"]) if t in a1 and a1[t].get("semantic_preservation", "") != "" else None
              for t in ids]
        k = cohen_kappa(hv, av, [0, 1])
        res["semantic_preservation"] = {"kappa": _r(k), "band": band(k),
                                        "raw_agreement": _raw_agree(hv, av), "n": _nboth(hv, av)}
        ph, pa = [], []
        for c in ACC_COLS:
            c_h = [g(t, c) for t in ids]
            c_a = [int(a1[t][c]) if t in a1 and a1[t].get(c, "") != "" else None for t in ids]
            ph.extend(c_h); pa.extend(c_a)
        kp = cohen_kappa(ph, pa, [0, 1])
        res["acc_fields_pooled"] = {"kappa": _r(kp), "band": band(kp),
                                    "raw_agreement": _raw_agree(ph, pa), "n": _nboth(ph, pa)}
        fh = [g(t, "field_accuracy_derived") for t in ids]
        fa = [int(a1[t]["field_accuracy"]) if t in a1 and a1[t].get("field_accuracy", "") != "" else None
              for t in ids]
        res["field_accuracy"] = {"quadratic_weighted_kappa": _r(quadratic_weighted_kappa(fh, fa, 0, 9)),
                                 "spearman": _r(spearman(fh, fa)),
                                 "raw_agreement": _raw_agree(fh, fa), "n": _nboth(fh, fa)}
        out[a] = res
    return out


# --------------------------------------------------------------------------- #
def _r(x):
    return None if x is None else round(float(x), 4)


def _mean_opt(xs):
    v = [x for x in xs if x is not None]
    return sum(v) / len(v) if v else None


def _nboth(a, b):
    return sum(1 for x, y in zip(a, b) if x is not None and y is not None)


def _raw_agree(a, b):
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if not pairs:
        return None
    return round(sum(1 for x, y in pairs if x == y) / len(pairs), 4)


def _binary_marginals(a, b):
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    return {"00": pairs.count((0, 0)), "01": pairs.count((0, 1)),
            "10": pairs.count((1, 0)), "11": pairs.count((1, 1))}


def _mean_abs_diff(a, b):
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if not pairs:
        return None
    return sum(abs(x - y) for x, y in pairs) / len(pairs)


def adjudication_flag(agreement: dict) -> dict:
    flags = []
    if "pairs" in agreement and agreement["pairs"]:
        for pname, p in agreement["pairs"].items():
            sp = p["semantic_preservation"]["kappa"]
            acc = p["acc_fields"]["pooled"]["kappa"]
            if sp is not None and sp < IAA_ADJUDICATION_THRESHOLD:
                flags.append(f"{pname}: semantic_preservation kappa={sp} < {IAA_ADJUDICATION_THRESHOLD} -> adjudication required")
            if acc is not None and acc < IAA_ADJUDICATION_THRESHOLD:
                flags.append(f"{pname}: pooled acc kappa={acc} < {IAA_ADJUDICATION_THRESHOLD} -> adjudication required")
    return {"adjudication_required": bool(flags), "flags": flags,
            "rule": f"kappa < {IAA_ADJUDICATION_THRESHOLD} on semantic_preservation or pooled acc_<field> flags adjudication before any consensus figure is used"}


def score(kit_dir: Path, annotator_files: list[Path], include_a1: bool = True) -> dict:
    key = load_key(kit_dir)
    ids = sorted(key)
    annotators = {}
    for p in annotator_files:
        parsed = parse_annotator_sheet(p)
        name = parsed["annotator_id_declared"] or p.stem
        base = name.split(",")[0]
        k = base if base not in annotators else f"{base}__{p.stem}"
        annotators[k] = parsed
    total_human_cells = sum(a["total_annotation_cells_filled"] for a in annotators.values())
    filled_ann = {k: v for k, v in annotators.items() if v["total_annotation_cells_filled"] > 0}
    result = {
        "kit_dir": str(kit_dir), "n_items_in_key": len(key),
        "annotator_files": [{"name": a["annotator_id_declared"], "file": a["file"],
                             "sha256": a["sha256"], "rows": a["n_rows"],
                             "rows_with_any_annotation": a["rows_with_any_annotation"],
                             "annotation_cells_filled": a["total_annotation_cells_filled"],
                             "issues": a["issues"]} for a in annotators.values()],
        "human_annotation_cells_total": total_human_cells,
        "human_answers": total_human_cells > 0,
        "n_human_annotators_with_data": len(filled_ann),
        "status": "HUMAN_ANSWERS_PRESENT" if total_human_cells > 0 else "NO_HUMAN_RESPONSES",
        "honesty_note": "No annotation value is created by this script. Empty cells stay empty; "
                        "A1 (LLM assistant) is never counted as a human annotator.",
    }
    if len(filled_ann) >= 2:
        agr = pairwise_agreement(filled_ann, ids)
        result["iaa"] = agr
        result["adjudication"] = adjudication_flag(agr)
        result["human_vs_gold_auto_match"] = human_vs_gold(filled_ann, ids, key)
        if include_a1:
            result["human_vs_LLM_assistant_A1"] = human_vs_a1(filled_ann, ids, load_a1(kit_dir))
    elif len(filled_ann) == 1:
        only = filled_ann[sorted(filled_ann)[0]]
        result["note_single_annotator"] = ("Only one annotator has responses; IAA (which needs >=2 "
                                           "independent annotators) is not estimable.")
        result["human_vs_gold_auto_match"] = human_vs_gold(filled_ann, ids, key)
    return result


def render_md(res: dict) -> str:
    lines = ["# Truthprint TPH-001..050 human-validation scoring report", "",
             f"- Status: **{res['status']}**", f"- human annotation cells: {res['human_annotation_cells_total']}",
             f"- human annotators with data: {res['n_human_annotators_with_data']}", ""]
    if res["status"] == "NO_HUMAN_RESPONSES":
        lines += ["No human response exists yet in the supplied sheet(s). The blind packet is intact "
                  "and empty; IAA and human-vs-gold agreement are **not estimable**.", ""]
    if "iaa" in res:
        lines += ["## Inter-annotator agreement (human, independent)", ""]
        for pname, p in res["iaa"]["pairs"].items():
            lines += [f"### {pname}",
                      f"- semantic_preservation: kappa={p['semantic_preservation']['kappa']} "
                      f"({p['semantic_preservation']['band']}), raw={p['semantic_preservation']['raw_agreement']}, "
                      f"n={p['semantic_preservation']['n']}",
                      f"- pooled acc_<field>: kappa={p['acc_fields']['pooled']['kappa']} "
                      f"({p['acc_fields']['pooled']['band']}), raw={p['acc_fields']['pooled']['raw_agreement']}, "
                      f"n={p['acc_fields']['pooled']['n']}",
                      f"- field_accuracy: QWK={p['field_accuracy']['quadratic_weighted_kappa']}, "
                      f"Pearson={p['field_accuracy']['pearson']}, Spearman={p['field_accuracy']['spearman']}, "
                      f"MAD={p['field_accuracy']['mean_abs_diff']}, n={p['field_accuracy']['n']}",
                      f"- fluency: QWK={p['fluency']['quadratic_weighted_kappa']}, "
                      f"Spearman={p['fluency']['spearman']}, n={p['fluency']['n']}", ""]
        mr = res["iaa"].get("multi_rater", {})
        lines += ["## Multi-rater", "",
                  f"- semantic_preservation: Krippendorff alpha={mr.get('semantic_preservation', {}).get('krippendorff_alpha_nominal')}, "
                  f"Fleiss kappa={mr.get('semantic_preservation', {}).get('fleiss_kappa')}",
                  f"- pooled acc (sentence-level pooling of all nine fields, 50 units of up to 18 ratings): "
                  f"Krippendorff alpha={mr.get('acc_pooled_krippendorff_alpha_nominal')}",
                  f"- pooled acc (field-cell level, 450 units x 2 annotators): "
                  f"Krippendorff alpha={mr.get('acc_pooled_cell_level_krippendorff_alpha_nominal')}", ""]
        adj = res.get("adjudication", {})
        lines += [f"## Adjudication: required={adj.get('adjudication_required')}", ""]
        for f in adj.get("flags", []):
            lines.append(f"- {f}")
        lines.append("")
    if "human_vs_gold_auto_match" in res:
        lines += ["## Human vs declared-spec automatic flags (auto_match_*, X1 vs gold)", ""]
        for a, v in res["human_vs_gold_auto_match"].items():
            lines.append(f"- {a}: pooled acc-vs-auto_match kappa={v['acc_vs_auto_match']['pooled']['kappa']}, "
                         f"raw={v['acc_vs_auto_match']['pooled']['raw_agreement']}, "
                         f"field_accuracy vs trans_field_match_count Pearson={v['field_accuracy_vs_trans_field_match_count']['pearson']}")
        lines.append("")
    if "human_vs_LLM_assistant_A1" in res:
        lines += ["## Human vs LLM assistant A1 (NOT a human annotator)", ""]
        for a, v in res["human_vs_LLM_assistant_A1"].items():
            if a == "source_of_labels":
                continue
            lines.append(f"- {a}: semantic_preservation kappa={v['semantic_preservation']['kappa']}, "
                         f"pooled acc kappa={v['acc_fields_pooled']['kappa']}, "
                         f"field_accuracy QWK={v['field_accuracy']['quadratic_weighted_kappa']}")
        lines.append("")
    lines += ["## Honesty", "", res["honesty_note"], ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# self-test (synthetic fixtures only)
# --------------------------------------------------------------------------- #
def _make_synthetic_sheet(path: Path, rows: list[dict], annotator: str) -> None:
    cols = ["tph_id", "target_language", "source_sentence", "translated_sentence"] + EXT_COLS + \
           ["semantic_preservation", "fluency", "field_accuracy"] + ACC_COLS + ["annotator_id", "notes"]
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            row = {c: "" for c in cols}
            row["tph_id"] = r["tph_id"]
            row["target_language"] = "ko"
            row["annotator_id"] = annotator
            for c in RESPONSE_COLS + ["field_accuracy"]:
                if c in r:
                    row[c] = r[c]
            w.writerow(row)


def self_test(kit_dir: Path) -> None:
    # 1) statistics against known values
    A = [0, 0, 0, 1, 1, 1, 0, 1]
    B = [0, 0, 1, 1, 1, 1, 0, 0]
    assert abs(cohen_kappa(A, B, [0, 1]) - 0.5) < 1e-12
    assert cohen_kappa([1]*50, [1]*50, [0, 1]) is None
    assert quadratic_weighted_kappa([4]*5, [4]*5, 1, 5) is None
    assert krippendorff_alpha_nominal([[1, 1]]*50) is None
    assert fleiss_kappa([[1, 1, 1]]*50) is None
    assert _binary_marginals([0, 1, 1], [1, 1, 0]) == {"00": 0, "01": 1, "10": 1, "11": 1}
    assert abs(quadratic_weighted_kappa([1, 2, 3, 4, 5], [1, 2, 4, 4, 5], 1, 5) - 0.9523809523809523) < 1e-9
    assert abs(spearman([1, 2, 3, 4, 5], [1, 2, 4, 4, 5]) - 0.9746794344808964) < 1e-9
    assert abs(pearson([1, 2, 3, 4, 5], [1, 2, 4, 4, 5]) - 0.9622504486493764) < 1e-9
    # Krippendorff alpha hand example: 5 units x 2 coders -> alpha = 0.64
    alpha = krippendorff_alpha_nominal([[0, 0], [0, 0], [1, 1], [1, 1], [0, 1]])
    assert abs(alpha - 0.64) < 1e-12, alpha
    assert krippendorff_alpha_nominal([[1, 1], [0, 0], [1, 1]]) == 1.0
    # 2) blank template files -> NO_HUMAN_RESPONSES (this is the real kit state)
    if (kit_dir / "annotator_A_sheet.csv").exists():
        res = score(kit_dir, [kit_dir / "annotator_A_sheet.csv", kit_dir / "annotator_B_sheet.csv"])
        assert res["status"] == "NO_HUMAN_RESPONSES", res["status"]
        assert res["human_annotation_cells_total"] == 0
    # 3) synthetic fixtures in a temp dir (never written to the deliverable results)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        rng = random.Random(7)
        rows_a, rows_b = [], []
        for i in range(1, 13):
            tid = f"TPH-{i:03d}"
            sp = 1 if i % 3 else 0
            acc_a = [1] * 9 if sp else [1, 1, 1, 1, 0, 1, 1, 1, 0]
            acc_b = list(acc_a)
            if i in (4, 9):
                acc_b[2] = 1 - acc_b[2]
            fl = 2 + (i % 4)
            rows_a.append({"tph_id": tid, "semantic_preservation": sp, "fluency": fl,
                           "field_accuracy": sum(acc_a), **{f"acc_{f}": acc_a[k] for k, f in enumerate(FIELDS)}})
            rows_b.append({"tph_id": tid, "semantic_preservation": (sp if i not in (5,) else 1 - sp),
                           "fluency": min(5, fl + (1 if i in (2, 8) else 0)),
                           "field_accuracy": sum(acc_b), **{f"acc_{f}": acc_b[k] for k, f in enumerate(FIELDS)}})
        pa, pb = td / "synth_A.csv", td / "synth_B.csv"
        _make_synthetic_sheet(pa, rows_a, "SynA")
        _make_synthetic_sheet(pb, rows_b, "SynB")
        # minimal synthetic key + a1
        keydir = td / "KEY_DO_NOT_OPEN"
        keydir.mkdir()
        kcols = ["tph_id"] + [f"gold_{f}" for f in FIELDS] + [f"auto_match_{f}" for f in FIELDS] + \
                ["clean_core6_match", "trans_cat4_match", "trans_core6_match", "trans_full9_match",
                 "trans_field_match_count"]
        with (keydir / "KEY_TPH_blinded_mapping.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=kcols); w.writeheader()
            for i in range(1, 13):
                r = {c: "" for c in kcols}
                r["tph_id"] = f"TPH-{i:03d}"
                for k, f in enumerate(FIELDS):
                    r[f"auto_match_{f}"] = rows_a[i - 1][f"acc_{f}"]
                r["trans_field_match_count"] = rows_a[i - 1]["field_accuracy"]
                w.writerow(r)
        with (keydir / "A1_LLM_reference_labels.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["tph_id", "source_of_labels", "semantic_preservation",
                                               "fluency", "field_accuracy"] + ACC_COLS); w.writeheader()
            for i in range(1, 13):
                w.writerow({"tph_id": f"TPH-{i:03d}",
                            "source_of_labels": "LLM assistant A1 (NOT a human annotator)",
                            "semantic_preservation": rows_a[i - 1]["semantic_preservation"],
                            "fluency": rows_a[i - 1]["fluency"],
                            "field_accuracy": rows_a[i - 1]["field_accuracy"],
                            **{f"acc_{f}": rows_a[i - 1][f"acc_{f}"] for f in FIELDS}})
        ai = td / "synth_completed_AI.csv"
        ai.write_bytes(pa.read_bytes())
        try:
            score(td, [pa, ai])
        except ValueError as e:
            assert "AI-labelled" in str(e)
        else:
            raise AssertionError("AI-labelled response must be rejected")
        res = score(td, [pa, pb])
        assert res["status"] == "HUMAN_ANSWERS_PRESENT"
        assert res["n_human_annotators_with_data"] == 2
        pair = res["iaa"]["pairs"]["SynA vs SynB"]
        assert pair["semantic_preservation"]["n"] == 12
        assert pair["acc_fields"]["pooled"]["n"] == 108
        assert 0.5 < pair["semantic_preservation"]["kappa"] < 1.0, pair["semantic_preservation"]
        assert pair["field_accuracy"]["mean_abs_diff"] == round(2 / 12, 4)
        assert "human_vs_LLM_assistant_A1" in res and "SynA" in res["human_vs_LLM_assistant_A1"]
        assert res["iaa"]["multi_rater"]["semantic_preservation"]["krippendorff_alpha_nominal"] is not None
        assert res["adjudication"]["adjudication_required"] in (True, False)
        # a third annotator is handled as well
        pc = td / "synth_C.csv"
        _make_synthetic_sheet(pc, rows_a, "SynC")
        res3 = score(td, [pa, pb, pc])
        assert res3["n_human_annotators_with_data"] == 3
        assert "pairs" in res3["iaa"] and len(res3["iaa"]["pairs"]) == 3
        assert res3["iaa"]["multi_rater"]["semantic_preservation"]["fleiss_kappa"] is not None
    print("SELF_TEST_OK (SYNTHETIC fixtures only; no real human label was created or used)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kit-dir", type=Path, default=Path("/workspace/downloads/truthprint-human-eval"))
    ap.add_argument("--annotator-files", nargs="*", type=Path, default=[])
    ap.add_argument("--out", default=None, help="output prefix (.json/.md)")
    ap.add_argument("--check-kit", action="store_true")
    ap.add_argument("--no-a1", action="store_true", help="skip LLM-assistant A1 comparison")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(args.kit_dir)
        return 0
    if args.check_kit:
        res = check_kit(args.kit_dir)
        print(json.dumps(res, indent=1, ensure_ascii=False))
        if args.out:
            Path(args.out).with_suffix(".json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
        return 0 if res["checksums"]["rc"] == 0 and not res["human_answers_present"] else 1
    res = score(args.kit_dir, args.annotator_files, include_a1=not args.no_a1)
    print(render_md(res))
    if args.out:
        prefix = Path(args.out)
        prefix.with_suffix(".json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
        prefix.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
        print(f"wrote {prefix}.json / .md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
