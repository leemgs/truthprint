#!/usr/bin/env python3
"""Reliability-specificity trade-off of typed contracts (derived, no model).

Formalizes the contract frontier as a 0-1 knapsack over fields and evaluates
it on the committed closed-domain (4,800 real NLLB translations) and
open-domain (120 sentences x 4 translations) runs.

Coordinates for a contract C under transformation A:

    specificity   B(C) = H_2(C)  bits        (false-positive floor f_C = 2^-B)
    reliability   L_A(C) = -log2 s_A(C) bits (majority rule needs L <= 1)

Under field independence, B(C) = sum_f h_f and L_A(C) = sum_f l_f(A): every
contract is a subset of nine items and the frontier is the 0-1 knapsack
"maximize sum h_f subject to sum l_f <= budget".  The script

1. validates the additive model against the 12 measured closed contracts
   (H_2 and per-condition sentence TPR);
2. solves the knapsack for the mean-loss budget and the robust (worst-condition)
   budget on both domains, and measures the predicted optima directly on the
   committed extractions (no new run);
3. computes empirical mutual information I(C; C_hat), conditional entropy and
   preservation for each contract (translation channel view);
4. extracts the measured Pareto frontiers and their marginal exchange rates
   (bits bought per loss bit) and writes the pgfplots figure
   ``paper/results/tradeoff_frontier.tex``.

Usage:
    python3 scripts/eval_tradeoff.py [--out ../paper/results/tradeoff]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from truthprint import tradeoff as tr  # noqa: E402
from truthprint.challenge import ext_invariants, sample_fact  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402

CONDS = ["rt", "ko", "hi", "zh", "ar", "de"]
OPEN_TRANS = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
OPEN_FIELDS = ("agent", "patient", "predicate", "polarity", "quantity",
               "time_dir", "modality", "attribution", "causation")
CLOSED_CONTRACTS = ["core6", "robust7", "full9", "cat4", "cat6"]
OPEN_CONTRACT_FIELDS = {
    "cat4": ["polarity", "quantity", "time_dir", "attribution"],
    "cat6": ["polarity", "quantity", "time_dir", "attribution", "modality", "causation"],
    "core6": ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"],
    "robust7": ["agent", "predicate", "polarity", "quantity", "time_dir", "modality", "attribution"],
    "full9": list(OPEN_FIELDS),
}
DIGITS = 9


def q(x: float) -> float:
    if x == 0.0 or x != x:
        return x
    return round(x, DIGITS - 1 - int(math.floor(math.log10(abs(x)))))


def _load_script(name: str):
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


# --------------------------------------------------------------------------- #
# Closed domain
# --------------------------------------------------------------------------- #
def _closed_pack(folder: Path, results: Path) -> dict:
    abl_mod = _load_script("eval_contract_ablation")
    ok = abl_mod.extract_correctness(folder)
    docs = ok.pop("__docs__")
    ablation = json.loads((results / "contract_ablation.json").read_text(encoding="utf-8"))
    floor_refine = json.loads((results / "floor_refine.json").read_text(encoding="utf-8"))
    frontier = json.loads((results / "frontier_analysis.json").read_text(encoding="utf-8"))

    rng = random.Random(7)
    sample_facts = [ext_invariants(sample_fact(rng)) for _ in range(800)]

    # Per-field preservation rates (same booleans as the committed ablation).
    rate = {c: {f: sum(1 for d in ok[c].values() if d[f]) / len(ok[c]) for f in FIELDS}
            for c in CONDS}
    loss = {c: {f: (-math.log2(rate[c][f]) if rate[c][f] > 0 else float("inf"))
                for f in FIELDS} for c in CONDS}

    # Measured per-field specificity prices (core6 leave-one-out + add-one).
    field_bits = {}
    for f, row in floor_refine["field_bits"]["fields"].items():
        field_bits[f] = row["measured_bits"]
    for f, row in frontier["contract_frontier"]["add_one"].items():
        field_bits[f] = row["bits_bought"]
    field_bits.setdefault("predicate", 0.0)
    for f in FIELDS:
        field_bits.setdefault(f, 0.0)

    def measured_subset(fields: list[str]) -> dict:
        per = {}
        for c in CONDS:
            flags = {sid: all(d[f] for f in fields) for sid, d in ok[c].items()}
            n = len(flags)
            hits = sum(1 for v in flags.values() if v)
            doc_hits = 0
            doc_total = 0
            for doc, sids in docs.items():
                arr = [flags[s] for s in sids if s in flags]
                if not arr:
                    continue
                doc_total += 1
                if sum(arr) * 2 >= len(sids):
                    doc_hits += 1
            per[c] = {"sentence_tpr": q(hits / n),
                      "document_attribution": q(doc_hits / doc_total)}
        tprs = [per[c]["sentence_tpr"] for c in CONDS]
        losses = [-math.log2(t) if t > 0 else float("inf") for t in tprs]
        h2_meas = h2_facts(fields)
        return {
            "fields": fields,
            "per_condition": per,
            "mean_sentence_tpr": q(sum(tprs) / len(tprs)),
            "loss_mean": q(-math.log2(sum(tprs) / len(tprs))),
            "loss_max": q(max(losses)),
            "H2_measured": h2_meas["H2_bits"],
            "collision_prob_measured": h2_meas["collision_prob"],
            "doc_attribution_min": min(per[c]["document_attribution"] for c in CONDS),
        }

    def h2_facts(fields: list[str]) -> dict:
        counts = Counter(tuple(f.get(x) for x in fields) for f in sample_facts)
        n = len(sample_facts)
        p = [c / n for c in counts.values()]
        return {"H2_bits": q(-math.log2(sum(x * x for x in p))),
                "collision_prob": q(sum(x * x for x in p)),
                "distinct": len(counts)}

    # Validate additivity and the independence prediction on the 12 contracts.
    validation = []
    for name, blk in ablation["contracts"].items():
        fields = list(blk["fields"])
        pred_tpr = {}
        for c in CONDS:
            p = 1.0
            for f in fields:
                p *= rate[c][f]
            pred_tpr[c] = p
        measured_tpr = {c: blk["per_condition"][c]["sentence_tpr"] for c in CONDS}
        validation.append({
            "name": name,
            "fields": fields,
            "n_fields": len(fields),
            "H2_measured": blk["collision_entropy_bits"],
            "H2_additive_pred": q(sum(field_bits[f] for f in fields)),
            "H2_facts_recomputed": h2_facts(fields)["H2_bits"],
            "measured_tpr_mean": blk["mean_sentence_tpr"],
            "predicted_tpr_mean": q(sum(pred_tpr.values()) / len(pred_tpr)),
            "per_condition": {
                c: {"measured": measured_tpr[c], "predicted": q(pred_tpr[c]),
                    "abs_error": q(abs(measured_tpr[c] - pred_tpr[c]))}
                for c in CONDS},
        })
    h2_errs = [abs(v["H2_measured"] - v["H2_additive_pred"]) for v in validation]
    tpr_errs = [cell["abs_error"] for v in validation for cell in v["per_condition"].values()]
    independence = {
        "n_contracts": len(validation),
        "n_cells": len(tpr_errs),
        "H2_additive_mae_bits": q(sum(h2_errs) / len(h2_errs)),
        "H2_additive_max_error_bits": q(max(h2_errs)),
        "tpr_prediction_mae": q(sum(tpr_errs) / len(tpr_errs)),
        "tpr_prediction_max_error": q(max(tpr_errs)),
        "H2_recompute_matches_ablation_max_diff": q(max(
            abs(v["H2_measured"] - v["H2_facts_recomputed"]) for v in validation)),
    }

    # 0-1 knapsack optima over the nine fields.
    items_mean = [{"name": f, "bits": field_bits[f],
                   "loss": q(sum(loss[c][f] for c in CONDS) / len(CONDS))}
                  for f in FIELDS]
    mean_opt = tr.knapsack_exact(items_mean, 1.0)
    per_cond_opt = {}
    for c in CONDS:
        items_c = [{"name": f, "bits": field_bits[f], "loss": loss[c][f]} for f in FIELDS]
        per_cond_opt[c] = tr.knapsack_exact(items_c, 1.0)

    # robust optimum: max bits s.t. every condition's additive loss <= 1
    robust_opt = None
    for mask in range(1, 1 << len(FIELDS)):
        sub = [FIELDS[i] for i in range(len(FIELDS)) if mask >> i & 1]
        bits = sum(field_bits[f] for f in sub)
        worst = max(sum(loss[c][f] for f in sub) for c in CONDS)
        mean_l = sum(sum(loss[c][f] for f in sub) for c in CONDS) / len(CONDS)
        if worst <= 1.0 + 1e-12:
            cand = {"names": sub, "value": bits, "weight_max": worst, "weight_mean": mean_l}
            if (robust_opt is None or bits > robust_opt["value"] + 1e-12 or
                    (abs(bits - robust_opt["value"]) <= 1e-12 and worst < robust_opt["weight_max"] - 1e-12)):
                robust_opt = cand
    for opt in (mean_opt, robust_opt):
        if opt:
            fields = list(opt["names"])
            meas = measured_subset(fields)
            per_cond_l = [sum(loss[c][f] for f in fields) for c in CONDS]
            opt["predicted_bits"] = q(opt["value"])
            opt["predicted_loss_mean"] = q(sum(per_cond_l) / len(CONDS))
            opt["predicted_loss_max"] = q(max(per_cond_l))
            opt["measured"] = meas

    # Measured frontier points from the 12 committed contracts.
    points = []
    for name, blk in ablation["contracts"].items():
        mean_tpr = blk["mean_sentence_tpr"]
        losses = [-math.log2(blk["per_condition"][c]["sentence_tpr"]) for c in CONDS]
        points.append({
            "name": name, "domain": "closed", "fields": blk["fields"],
            "bits": blk["collision_entropy_bits"],
            "loss": q(-math.log2(mean_tpr)),
            "mean_sentence_tpr": mean_tpr,
            "loss_max_condition": q(max(losses)),
            "doc_attribution_min": blk["min_document_attribution"],
            "doc_attribution_max": blk["max_document_attribution"],
        })
    measured_feasible = [p for p in points if p["loss_max_condition"] <= 1.0]
    best_measured_feasible = max(measured_feasible, key=lambda x: (x["bits"], -x["loss"])) \
        if measured_feasible else None

    return {
        "field_bits_measured": {f: q(v) for f, v in field_bits.items()},
        "field_rates": {c: {f: q(rate[c][f]) for f in FIELDS} for c in CONDS},
        "field_loss": {c: {f: q(loss[c][f]) for f in FIELDS} for c in CONDS},
        "validation": validation,
        "independence_check": independence,
        "knapsack": {
            "budget_bits": 1.0,
            "mean_budget_optimum": mean_opt,
            "robust_optimum": robust_opt,
            "per_condition_optima": per_cond_opt,
            "measured_feasible_contracts": [p["name"] for p in measured_feasible],
            "best_measured_feasible": best_measured_feasible,
        },
        "points": points,
    }


# --------------------------------------------------------------------------- #
# Open domain
# --------------------------------------------------------------------------- #
def _open_pack(work: Path, results: Path) -> dict:
    specs = []
    for rec in _jsonl(work / "00_specs.jsonl"):
        specs.extend(rec["specs"])
    docs = _jsonl(work / "01_documents.jsonl")
    gold = {d["sent_id"]: canonical_open_invariants(d["gold"]) for d in docs}
    sid_doc = {d["sent_id"]: d["doc_id"] for d in docs}
    doc_sids = defaultdict(list)
    for sid, doc in sid_doc.items():
        doc_sids[doc].append(sid)
    pred = {}
    for r in _jsonl(work / "05_extractions.jsonl"):
        if r["extractor"] != "X1":
            continue
        pred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    od = json.loads((results / "open_domain.json").read_text(encoding="utf-8"))

    conds = ["clean", "para"] + OPEN_TRANS
    rate = {c: {} for c in conds}
    loss = {c: {} for c in conds}
    for c in conds:
        for f in OPEN_FIELDS:
            ok_n = sum(1 for sid in gold if pred[(c, sid)].get(f) == gold[sid].get(f))
            rate[c][f] = ok_n / len(gold)
            loss[c][f] = -math.log2(rate[c][f]) if rate[c][f] > 0 else float("inf")

    # Per-field plug-in collision entropy of the gold specs (same estimator as
    # open_domain.contract_collision_floor).
    def field_h2(values: list) -> tuple[float, float]:
        c = Counter(values)
        n = len(values)
        cp = sum((k / n) ** 2 for k in c.values())
        return -math.log2(cp), cp

    field_bits, field_cp, field_distinct = {}, {}, {}
    for f in OPEN_FIELDS:
        h, cp = field_h2([s[f] for s in specs])
        field_bits[f], field_cp[f] = h, cp
        field_distinct[f] = len(set(s[f] for s in specs))

    def contract_h2(fields: list[str]) -> tuple[float, float]:
        cp = 1.0
        for f in fields:
            cp *= field_cp[f]
        return -math.log2(cp), cp

    def measured_subset(fields: list[str], c: str) -> dict:
        flags = {sid: all(pred[(c, sid)].get(f) == gold[sid].get(f) for f in fields)
                 for sid in gold}
        n = len(flags)
        hits = sum(1 for v in flags.values() if v)
        doc_hits = sum(1 for sids in doc_sids.values() if sum(flags[s] for s in sids) * 2 >= len(sids))
        return {"sentence_tpr": q(hits / n), "document_attribution": q(doc_hits / len(doc_sids)),
                "n": n, "n_docs": len(doc_sids)}

    validation = []
    for name in ("cat4", "cat6", "core6", "robust7", "full9"):
        fields = OPEN_CONTRACT_FIELDS[name]
        h2, cp = contract_h2(fields)
        pred_t = {c: math.prod(rate[c][f] for f in fields) for c in OPEN_TRANS}
        measured_t = {}
        for c in OPEN_TRANS:
            measured_t[c] = sum(1 for sid in gold if all(
                pred[(c, sid)].get(f) == gold[sid].get(f) for f in fields)) / len(gold)
        predicted_pooled = sum(pred_t.values()) / len(pred_t)
        measured_pooled = sum(measured_t.values()) / len(measured_t)
        validation.append({
            "name": name, "fields": fields, "H2_additive": q(h2),
            "H2_table": od["contract_width"][name]["H2_bits"],
            "measured_translated": q(measured_pooled),
            "predicted_translated_independence": q(predicted_pooled),
            "abs_error_pooled": q(abs(measured_pooled - predicted_pooled)),
            "per_language": {c: {"measured": q(measured_t[c]), "predicted": q(pred_t[c])}
                             for c in OPEN_TRANS},
        })

    items_mean = [{"name": f, "bits": field_bits[f],
                   "loss": q(sum(loss[c][f] for c in OPEN_TRANS) / len(OPEN_TRANS))}
                  for f in OPEN_FIELDS]
    mean_opt = tr.knapsack_exact(items_mean, 1.0)
    per_lang_opt = {}
    for c in OPEN_TRANS:
        per_lang_opt[c] = tr.knapsack_exact(
            [{"name": f, "bits": field_bits[f], "loss": loss[c][f]} for f in OPEN_FIELDS], 1.0)
    robust_opt = None
    for mask in range(1, 1 << len(OPEN_FIELDS)):
        sub = [OPEN_FIELDS[i] for i in range(len(OPEN_FIELDS)) if mask >> i & 1]
        bits = sum(field_bits[f] for f in sub)
        worst = max(sum(loss[c][f] for f in sub) for c in OPEN_TRANS)
        mean_l = sum(sum(loss[c][f] for f in sub) for c in OPEN_TRANS) / len(OPEN_TRANS)
        if worst <= 1.0 + 1e-12:
            cand = {"names": sub, "value": bits, "weight_max": worst, "weight_mean": mean_l}
            if (robust_opt is None or bits > robust_opt["value"] + 1e-12 or
                    (abs(bits - robust_opt["value"]) <= 1e-12 and worst < robust_opt["weight_max"] - 1e-12)):
                robust_opt = cand

    def enrich(opt):
        fields = list(opt["names"])
        h2, cp = contract_h2(fields)
        opt["predicted_bits"] = q(opt["value"])
        opt["H2_plug_in"] = q(h2)
        per_lang_loss = {c: sum(loss[c][f] for f in fields) for c in OPEN_TRANS}
        opt["predicted_loss_mean"] = q(sum(per_lang_loss.values()) / len(OPEN_TRANS))
        opt["predicted_loss_max"] = q(max(per_lang_loss.values()))
        pooled = {c: measured_subset(fields, c) for c in OPEN_TRANS}
        clean = measured_subset(fields, "clean")
        para = measured_subset(fields, "para")
        opt["measured"] = {
            "clean": clean["sentence_tpr"], "para": para["sentence_tpr"],
            "translated_pooled": q(sum(v["sentence_tpr"] for v in pooled.values()) / len(pooled)),
            "document_attribution_pooled": q(
                sum(v["document_attribution"] for v in pooled.values()) / len(pooled)),
            "per_language": {c: v["sentence_tpr"] for c, v in pooled.items()},
        }
        return opt

    mean_opt = enrich(mean_opt)
    robust_opt = enrich(robust_opt)

    # Frontier points for the five measured open contracts.
    points = []
    for name in ("cat4", "cat6", "core6", "robust7", "full9"):
        fields = OPEN_CONTRACT_FIELDS[name]
        cw = od["contract_width"][name]
        tpr = cw["translated"][0]
        points.append({
            "name": name, "domain": "open", "fields": fields,
            "bits": cw["H2_bits"], "loss": q(-math.log2(tpr)),
            "mean_sentence_tpr": tpr,
            "loss_max_condition": q(max(-math.log2(x) for x in [tpr])),
            "doc_attribution_min": cw["translated_doc"][0],
            "doc_attribution_max": cw["translated_doc"][0],
            "clean_tpr": cw["clean"][0], "paraphrase_tpr": cw["para"][0],
        })
    feasible = [p for p in points if p["loss"] <= 1.0]
    best_feasible = max(feasible, key=lambda x: x["bits"]) if feasible else None
    return {
        "field_bits": {f: q(v) for f, v in field_bits.items()},
        "field_distinct": field_distinct,
        "field_rates": {c: {f: q(rate[c][f]) for f in OPEN_FIELDS} for c in conds},
        "field_loss": {c: {f: q(loss[c][f]) for f in OPEN_FIELDS} for c in conds},
        "validation": validation,
        "knapsack": {
            "budget_bits": 1.0,
            "mean_budget_optimum": mean_opt,
            "robust_optimum": robust_opt,
            "per_language_optima": per_lang_opt,
            "measured_feasible_contracts": [p["name"] for p in feasible],
            "best_measured_feasible": best_feasible,
        },
        "points": points,
    }


# --------------------------------------------------------------------------- #
# Empirical mutual information (translation channel view)
# --------------------------------------------------------------------------- #
def _mi_pack(folder: Path, work: Path, results: Path) -> dict:
    items = _jsonl(folder / "01_source_items.jsonl")
    gold = {}
    for r in items:
        for f in r["facts"]:
            gold[f["sent_id"]] = {k: f[k] for k in FIELDS}
    lang = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
    obs = {}
    for t in _jsonl(folder / "02_transformations.jsonl"):
        c = t["transform_id"].rsplit("-", 1)[1]
        if c in lang:
            obs[t["transform_id"]] = (t["sent_id"], c, extract_invariants(t["output_text"], lang[c]))
    contracts = {
        "core6": ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"],
        "robust7": ["agent", "predicate", "polarity", "quantity", "time_dir", "modality", "attribution"],
        "full9": list(FIELDS),
    }
    closed_rows = {}
    for name, fields in contracts.items():
        pairs = [(tuple(gold[sid][f] for f in fields), tuple(o[f] for f in fields))
                 for sid, _c, o in obs.values()]
        hx = tr.entropy_bits([a for a, _ in pairs])
        mi = tr.mutual_information_bits(pairs)
        h2, cp = tr.collision_entropy_bits([a for a, _ in pairs], unbiased=False), \
            tr.collision_probability([a for a, _ in pairs], unbiased=False)
        s = sum(1 for a, b in pairs if a == b) / len(pairs)
        closed_rows[name] = {
            "n": len(pairs), "fields": fields,
            "H_bits": q(hx), "H2_bits": q(h2), "collision_prob": q(cp),
            "I_bits": q(mi), "H_given_Y_bits": q(hx - mi),
            "I_over_H": q(mi / hx) if hx else None,
            "sentence_preservation": q(s),
            "loss_bits": q(-math.log2(s)) if s > 0 else None,
        }
    # Open domain pooled translations (X1).
    od_docs = _jsonl(work / "01_documents.jsonl")
    ogold = {d["sent_id"]: canonical_open_invariants(d["gold"]) for d in od_docs}
    opred = {}
    for r in _jsonl(work / "05_extractions.jsonl"):
        if r["extractor"] == "X1" and r["condition"] in OPEN_TRANS:
            opred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    od = json.loads((results / "open_domain.json").read_text(encoding="utf-8"))
    open_rows = {}
    for name in ("cat4", "cat6", "core6", "full9"):
        fields = OPEN_CONTRACT_FIELDS[name]
        pairs = [(tuple(ogold[sid][f] for f in fields), tuple(opred[(c, sid)][f] for f in fields))
                 for c in OPEN_TRANS for sid in ogold]
        hx = tr.entropy_bits([a for a, _ in pairs])
        mi = tr.mutual_information_bits(pairs)
        h2 = od["contract_width"][name]["H2_bits"]
        s = sum(1 for a, b in pairs if a == b) / len(pairs)
        open_rows[name] = {
            "n": len(pairs), "fields": fields,
            "H_bits": q(hx), "H2_bits": q(h2),
            "I_bits": q(mi), "H_given_Y_bits": q(hx - mi),
            "I_over_H": q(mi / hx) if hx else None,
            "sentence_preservation": q(s),
            "loss_bits": q(-math.log2(s)) if s > 0 else None,
        }
    return {"closed_translated_pooled": closed_rows, "open_translated_pooled": open_rows}


# --------------------------------------------------------------------------- #
# Figure
# --------------------------------------------------------------------------- #
def frontier_tex(closed_all: list[dict], open_all: list[dict],
                 closed_front: list[dict], open_front: list[dict]) -> str:
    """pgfplots figure written to paper/results/tradeoff_frontier.tex."""
    def coords(pts):
        return " ".join(f"({p['loss']:.4f},{p['bits']:.4f})" for p in pts)
    label_pts = {
        "closed:core6": ("core6", "north", 0, -4),
        "closed:full9": ("full9", "west", 4, 0),
        "open:cat6": ("cat6", "south", 0, 3),
        "open:core6": ("open core6", "west", 4, 0),
        "open:full9": ("open full9", "east", -4, 3),
    }
    all_pts = [("closed", p) for p in closed_all] + [("open", p) for p in open_all]
    nodes = []
    for dom, p in all_pts:
        key = f"{dom}:{p['name']}"
        if key in label_pts:
            txt, anchor, dx, dy = label_pts[key]
            nodes.append(
                f"\\node[font=\\tiny, anchor={anchor}, xshift={dx}pt, yshift={dy}pt] "
                f"at (axis cs:{p['loss']:.4f},{p['bits']:.4f}) {{{txt}}};")
    return "\n".join([
        "% Auto-generated by code/scripts/eval_tradeoff.py -- do not edit by hand.",
        "\\begin{tikzpicture}",
        "\\begin{axis}[",
        "  width=0.94\\linewidth, height=5.5cm,",
        "  xlabel={reliability loss $L=-\\log_2 s$ (bits)},",
        "  ylabel={specificity $B=H_2(\\mathcal{C})$ (bits)},",
        "  xmin=0, xmax=2.5, ymin=0, ymax=40, ytick={0,10,20,32},",
        "  tick label style={font=\\tiny}, label style={font=\\tiny},",
        "  grid=major, grid style={gray!22},",
        "]",
        f"\\addplot[only marks, mark=*, mark size=1.2pt, color=blue!55!black] coordinates {{{coords(closed_all)}}};",
        f"\\addplot[color=blue!65!black, thick, mark=*, mark size=1.5pt] coordinates {{{coords(closed_front)}}};",
        f"\\addplot[only marks, mark=square*, mark size=1.4pt, color=red!65!black] coordinates {{{coords(open_all)}}};",
        f"\\addplot[color=red!75!black, thick, mark=square*, mark size=1.7pt] coordinates {{{coords(open_front)}}};",
        "\\draw[dashed, thick, color=black!75] (axis cs:1,0) -- (axis cs:1,40);",
        "\\node[font=\\tiny, anchor=south west] at (axis cs:1.03,0.6) {budget $L=1$};",
        "\\draw[dashed, color=orange!85!black] (axis cs:0,32) -- (axis cs:2.5,32);",
        "\\node[font=\\tiny, anchor=south east, text=orange!70!black] at (axis cs:2.48,32.6) {MAC tag $\\tau=32$};",
        *nodes,
        "\\end{axis}",
        "\\end{tikzpicture}",
    ]) + "\n"


def frontier_body_tex(closed_all: list[dict], open_all: list[dict],
                      closed_front: list[dict], open_front: list[dict]) -> str:
    """Single-column body figure (Fig. 2), written to paper/results/tradeoff_frontier_body.tex.

    Same measured coordinates as the appendix figure ``tradeoff_frontier.tex``;
    this variant is sized for the body column and tags its series in-plot (a
    one-line key above the data, the budget and tag lines labelled directly).
    Both files are written from the same committed ``tradeoff.json`` quantities,
    so the two figures cannot drift apart.
    """
    def coords(pts):
        return " ".join(f"({p['loss']:.4f},{p['bits']:.4f})" for p in pts)
    label_pts = {
        "closed:full9": ("full9", "west", 4, 0),
        "open:cat6": ("cat6", "south", 0, 3),
        "open:core6": ("open core6", "west", 4, 0),
        "open:full9": ("open full9", "east", -4, 3),
    }
    nodes = []
    for dom, pts in (("closed", closed_all), ("open", open_all)):
        for p in pts:
            key = f"{dom}:{p['name']}"
            if key in label_pts:
                txt, anchor, dx, dy = label_pts[key]
                nodes.append(
                    f"\\node[font=\\tiny, anchor={anchor}, xshift={dx}pt, yshift={dy}pt] "
                    f"at (axis cs:{p['loss']:.4f},{p['bits']:.4f}) {{{txt}}};")
    return "\n".join([
        "% Auto-generated by code/scripts/eval_tradeoff.py -- do not edit by hand.",
        "% Body Figure 2: same measured coordinates as tradeoff_frontier.tex (appendix).",
        "\\begin{tikzpicture}",
        "\\begin{axis}[",
        "  width=0.95\\linewidth, height=3.0cm,",
        "  xlabel={reliability loss $L=-\\log_2 s$ (bits)},",
        "  ylabel={specificity $B=H_2(\\mathcal{C})$ (bits)},",
        "  xmin=0, xmax=2.5, ymin=0, ymax=40, ytick={0,10,20,32},",
        "  tick label style={font=\\scriptsize}, label style={font=\\scriptsize},",
        "  grid=major, grid style={gray!22},",
        "  clip=false,",
        "]",
        f"\\addplot[only marks, mark=*, mark size=1.3pt, color=blue!55!black] coordinates {{{coords(closed_all)}}};",
        f"\\addplot[only marks, mark=square*, mark size=1.5pt, color=red!65!black] coordinates {{{coords(open_all)}}};",
        f"\\addplot[color=blue!65!black, thick, mark=*, mark size=1.4pt] coordinates {{{coords(closed_front)}}};",
        f"\\addplot[color=red!75!black, thick, mark=square*, mark size=1.7pt] coordinates {{{coords(open_front)}}};",
        "\\node[font=\\tiny, anchor=south west, inner sep=0pt, text=black] at (axis cs:0.05,40.8) "
        "{\\textcolor{blue!65!black}{$\\bullet$} closed\\;\\; "
        "\\textcolor{red!75!black}{$\\blacksquare$} open\\;\\; "
        "line $=$ Pareto front};",
        "\\draw[dashed, thick, color=black!75] (axis cs:1,0) -- (axis cs:1,40);",
        "\\node[font=\\tiny, anchor=south west] at (axis cs:1.03,-2.0) {budget $L=1$};",
        "\\draw[dashed, color=orange!85!black] (axis cs:0,32) -- (axis cs:2.5,32);",
        "\\node[font=\\tiny, anchor=north east, text=orange!70!black] at (axis cs:0.92,31.4) {MAC tag $\\tau=32$};",
        *nodes,
        "\\draw[thin, black!55] (axis cs:0.71,5.9) -- (axis cs:0.50,7.12);",
        "\\node[font=\\tiny, anchor=west] at (axis cs:0.72,5.9) {core6};",
        "\\end{axis}",
        "\\end{tikzpicture}",
    ]) + "\n"


def evaluate(folder: Path, work: Path, results: Path) -> dict:
    closed = _closed_pack(folder, results)
    opened = _open_pack(work, results)
    mi = _mi_pack(folder, work, results)
    closed_front = tr.pareto_front(closed["points"])
    open_front = tr.pareto_front(opened["points"])
    # robust7 and core6_plus_modality are the same field set: keep one copy.
    seen = set()
    dedup = []
    for p in closed_front:
        key = (round(p["loss"], 6), round(p["bits"], 6))
        if key not in seen:
            seen.add(key)
            dedup.append(p)
    closed_front = dedup
    return {
        "frontier_figure": "tradeoff_frontier.tex",
        "closed": closed,
        "open": opened,
        "translation_channel_mi": mi,
        "frontiers": {
            "closed_definition": "x = -log2(mean sentence TPR over 6 conditions), y = H2(C) bits; measure: measured contract",
            "open_definition": "x = -log2(pooled translated sentence TPR over 4 languages), y = H2(C) bits",
            "closed": closed_front,
            "open": open_front,
            "closed_exchange_rates": tr.exchange_rates(closed_front),
            "open_exchange_rates": tr.exchange_rates(open_front),
        },
    }


def _pct(x: float) -> str:
    return f"{x:.3f}"


def render(res: dict) -> str:
    cl, op = res["closed"], res["open"]
    L = ["# Reliability-specificity trade-off of typed contracts (derived)", ""]
    L += ["## 1. Additive model check (closed domain, 12 measured contracts)", "",
          f"- H2 additive prediction MAE: {cl['independence_check']['H2_additive_mae_bits']:.3f} bits "
          f"(max {cl['independence_check']['H2_additive_max_error_bits']:.3f})",
          f"- sentence TPR prediction from per-field rates: MAE "
          f"{cl['independence_check']['tpr_prediction_mae']:.3f} over "
          f"{cl['independence_check']['n_cells']} cells (max "
          f"{cl['independence_check']['tpr_prediction_max_error']:.3f})", "",
          "Open domain (5 measured contracts): predicted vs measured pooled translation TPR:",
          "| contract | H2 | measured | independence prediction | abs error |", "|---|---|---|---|---|"]
    for v in op["validation"]:
        L.append(f"| {v['name']} | {v['H2_additive']:.2f} | {v['measured_translated']:.3f} | "
                 f"{v['predicted_translated_independence']:.3f} | {v['abs_error_pooled']:.3f} |")
    L += ["", "## 2. Knapsack optima (budget L <= 1 bit)", ""]
    for dom, pack in (("closed", cl), ("open", op)):
        K = pack["knapsack"]
        L.append(f"### {dom}")
        for key in ("mean_budget_optimum", "robust_optimum"):
            o = K[key]
            m = o.get("measured", {})
            L.append(f"- **{key}**: fields {o['names']}; predicted bits {o['predicted_bits']:.2f}; "
                     f"predicted loss mean {o['predicted_loss_mean']:.3f}"
                     + (f" / max {o['predicted_loss_max']:.3f}" if 'predicted_loss_max' in o else ""))
            if dom == "closed":
                L.append(f"  - measured: H2 {m['H2_measured']:.2f} bits, mean TPR {m['mean_sentence_tpr']:.3f}, "
                         f"doc attribution min {m['doc_attribution_min']:.3f}, "
                         f"loss mean {m['loss_mean']:.3f} / max {m['loss_max']:.3f}")
            else:
                L.append(f"  - measured: translated pooled TPR {m['translated_pooled']:.3f}, "
                         f"doc attribution pooled {m['document_attribution_pooled']:.3f}, "
                         f"clean {m['clean']:.3f}, para {m['para']:.3f}")
        bf = K["best_measured_feasible"]
        if bf:
            L.append(f"- best measured feasible contract: `{bf['name']}` "
                     f"(B={bf['bits']:.2f}, L={bf['loss']:.3f})")
        L.append("")
    L += ["## 3. Empirical translation-channel mutual information (pooled translations)", "",
          "| contract | H(C) | H2(C) | I(C; C_hat) | H(C|C_hat) | I/H | preservation s |", "|---|---|---|---|---|---|---|"]
    for dom, key in (("closed", "closed_translated_pooled"), ("open", "open_translated_pooled")):
        for name, r in res["translation_channel_mi"][key].items():
            L.append(f"| {dom}:{name} | {r['H_bits']:.3f} | {r['H2_bits']:.3f} | {r['I_bits']:.3f} | "
                     f"{r['H_given_Y_bits']:.3f} | {r['I_over_H']:.3f} | {r['sentence_preservation']:.3f} |")
    L += ["", "## 4. Measured Pareto fronts and exchange rates", ""]
    for dom in ("closed", "open"):
        L.append(f"### {dom} frontier")
        for p in res["frontiers"][dom]:
            L.append(f"- {p['name']}: B={p['bits']:.3f} bits, L={p['loss']:.3f}, "
                     f"TPR={p['mean_sentence_tpr']:.3f}")
        for e in res["frontiers"][f"{dom}_exchange_rates"]:
            rate = "n/a" if e["bits_per_loss_bit"] is None else f"{e['bits_per_loss_bit']:.1f}"
            L.append(f"  - {e['from']} -> {e['to']}: +{e['delta_bits']:.3f} bits for "
                     f"+{e['delta_loss_bits']:.3f} loss bits = {rate} bits/loss")
        L.append("")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=str(ROOT.parent / "paper" / "results" / "realmt_b2"))
    ap.add_argument("--work", default=str(ROOT.parent / "paper" / "results" / "open_domain"))
    ap.add_argument("--out", default=str(ROOT.parent / "paper" / "results" / "tradeoff"))
    args = ap.parse_args()
    folder = Path(args.folder)
    work = Path(args.work)
    results = folder.parent
    res = evaluate(folder, work, results)
    out = Path(args.out)
    out_tex = results / "tradeoff_frontier.tex"
    out_tex.write_text(frontier_tex(res["closed"]["points"], res["open"]["points"],
                                    res["frontiers"]["closed"], res["frontiers"]["open"]),
                       encoding="utf-8")
    body_tex = results / "tradeoff_frontier_body.tex"
    body_tex.write_text(frontier_body_tex(res["closed"]["points"], res["open"]["points"],
                                          res["frontiers"]["closed"], res["frontiers"]["open"]),
                        encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    out.with_suffix(".md").write_text(render(res), encoding="utf-8")
    print(render(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
