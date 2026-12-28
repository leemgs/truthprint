#!/usr/bin/env python3
"""Analytic scaling of document-level false attribution (derived, no model run).

A verifier attributes a document when at least half of its sentences verify
(Sec. 5). Two questions follow for deployment, and neither is answered by the
binomial bound the paper reports from the *worst measured sentence false
positive*: (i) why is the measured per-pair false-attribution rate of the
id-free search eight orders of magnitude above that bound, and (ii) how does
the rate move with document length and ledger size?

Both are answered by the *contract-collision* model already used for the
per-sentence floor (``truthprint/semantic_fp.py``): two low-entropy generations
that share a contract collide before the keyed tag is tested, so a query
sentence matches an unrelated *document* when its contract equals the contract
of at least one of that document's sentences. With ``n`` sentences per document
and a per-sentence contract-collision floor ``f`` the per-sentence match
probability is ``q = 1 - (1 - f) ** n`` and the document rule is the binomial
tail ``P[Binom(n, q) >= n/2]``.

The script reports that prediction for ``n`` in {4, 8, 16, 32} and for the three
evaluated contracts, the same prediction from the enumerated uniform floor
``1/|C|``, the measured per-pair rates of the released id-free runs, and the
ledger size at which the expected number of false attributions per query
document reaches 0.01, 0.05 and 1. It also repeats the (already validated)
binomial prediction of *own* attribution from the measured sentence TPR at each
document length, so the coverage/specificity trade-off of a shorter document is
visible in one table.

Inputs are committed result files only; no translation, model or GPU is used.

Usage:
    python3 scripts/eval_scale_model.py
"""
from __future__ import annotations

import argparse
import json
from math import comb
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from truthprint.provenance import CONTRACTS  # noqa: E402
from truthprint.semantic_fp import space_size  # noqa: E402

DIGITS = 12
LENGTHS = (4, 8, 16, 32)
TARGETS = (0.01, 0.05, 1.0)


def quantize(value: float) -> float:
    return round(value, DIGITS)


def binom_tail(p: float, n: int) -> float:
    """P[Binom(n, p) >= ceil(n/2)] under the majority document rule."""
    k = (n + 1) // 2
    return quantize(sum(comb(n, i) * p**i * (1.0 - p) ** (n - i) for i in range(k, n + 1)))


def sentence_match_floor(floor: float, n: int) -> float:
    """P[a query sentence's contract equals >= 1 of the n contracts of a document]."""
    return quantize(1.0 - (1.0 - floor) ** n)


def analyse(provenance: dict, semantic_fp: dict, ledger_scale: dict) -> dict:
    floors = {name: blk["collision_prob"] for name, blk in semantic_fp["contracts"].items()}
    enumerated = {name: 1.0 / space_size(CONTRACTS[name]) for name in floors}

    model: dict = {"lengths": list(LENGTHS), "contracts": {}}
    for name, floor in floors.items():
        rows = {}
        for n in LENGTHS:
            q_meas = sentence_match_floor(floor, n)
            q_enum = sentence_match_floor(enumerated[name], n)
            rows[str(n)] = {
                "sentence_match_prob_measured_floor": q_meas,
                "sentence_match_prob_uniform_floor": quantize(q_enum),
                "false_attribution_per_pair_measured_floor": binom_tail(q_meas, n),
                "false_attribution_per_pair_uniform_floor": binom_tail(q_enum, n),
            }
        model["contracts"][name] = {
            "fields": CONTRACTS[name],
            "collision_floor": floor,
            "uniform_floor": quantize(enumerated[name]),
            "space_size": space_size(CONTRACTS[name]),
            "lengths": rows,
        }

    # Own-document attribution predicted from the measured sentence TPR (the
    # binomial rule validated at n = 16 in eval_doc_rule.py).
    coverage: dict = {}
    for name, blk in provenance["contracts"].items():
        conds = {}
        for cond, meas in sorted(blk["conditions"].items()):
            p = meas["sentence_tpr"][0]
            conds[cond] = {str(n): binom_tail(p, n) for n in LENGTHS}
        coverage[name] = conds
    model["own_attribution_predicted"] = coverage

    # Measured per-pair false attribution of the released id-free runs.
    measured = {}
    for contract, sizes in ledger_scale["contracts"].items():
        rows = {}
        for size, conds in sizes.items():
            pairs = sum(r["pairs"] for r in conds.values())
            false = sum(r["false_attributions"] for r in conds.values())
            rows[size] = {"false_attributions": false, "pairs": pairs,
                          "per_pair": quantize(false / pairs) if pairs else None}
        measured[contract] = rows
    model["measured_id_free"] = measured

    # Ledger size at which the expected false attributions per query document
    # reaches each target, at n = 16 (the evaluated setting).
    core16 = model["contracts"]["core6"]["lengths"]["16"]["false_attribution_per_pair_measured_floor"]
    core16_uniform = model["contracts"]["core6"]["lengths"]["16"]["false_attribution_per_pair_uniform_floor"]
    model["ledger_size_for_expected_false_attribution"] = {
        "sentences_per_document": 16,
        "measured_floor": {str(t): int(round(t / core16)) for t in TARGETS},
        "uniform_floor": {str(t): int(round(t / core16_uniform)) for t in TARGETS},
    }
    return model


def render(result: dict) -> str:
    lines = ["# Analytic scaling of document-level false attribution",
             "",
             "Derived from committed result files only (`semantic_fp.json`,",
             "`provenance_realmt.json`, `ledger_scale.json`); no model is run.",
             "Document rule = at least half of the document's sentences verify; a query",
             "sentence matches an unrelated document when its contract equals at least one",
             "of that document's sentence contracts (`q = 1 - (1 - f)^n`).",
             "",
             "## Predicted false attributions per document pair",
             "",
             "| Contract | floor f | |C| | n=4 | n=8 | n=16 | n=32 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for name, blk in result["contracts"].items():
        row = [f"| `{name}` | {blk['collision_floor']:.2e} | {blk['space_size']} |"]
        for n in result["lengths"]:
            row.append(f" {blk['lengths'][str(n)]['false_attribution_per_pair_measured_floor']:.2e} |")
        lines.append("".join(row))
    lines += ["", "Same model with the enumerated uniform floor `1/|C|` instead of the",
              "measured collision floor:", "",
              "| Contract | |C| | n=4 | n=8 | n=16 | n=32 |",
              "|---|---:|---:|---:|---:|---:|"]
    for name, blk in result["contracts"].items():
        row = [f"| `{name}` | {blk['space_size']} |"]
        for n in result["lengths"]:
            row.append(f" {blk['lengths'][str(n)]['false_attribution_per_pair_uniform_floor']:.2e} |")
        lines.append("".join(row))

    lines += ["", "## Measured per-pair rate of the released id-free runs", "",
              "| Contract | Ledger docs | False attributions | Pairs | Per pair |",
              "|---|---:|---:|---:|---:|"]
    for contract, rows in result["measured_id_free"].items():
        for size, r in rows.items():
            lines.append(f"| `{contract}` | {int(size):,} | {r['false_attributions']} | "
                         f"{r['pairs']:,} | {r['per_pair']:.2e} |")

    lines += ["", "## Predicted own-document attribution by document length", "",
              "| Contract | Cond | n=4 | n=8 | n=16 | n=32 |",
              "|---|---|---:|---:|---:|---:|"]
    for name, conds in result["own_attribution_predicted"].items():
        for cond, row in conds.items():
            lines.append(f"| `{name}` | {cond} | " +
                         " | ".join(f"{row[str(n)]:.3f}" for n in result["lengths"]) + " |")

    sizes = result["ledger_size_for_expected_false_attribution"]
    lines += ["", "## Ledger size at which the expected number of false attributions",
              "per query document reaches a target (16-sentence documents)", "",
              "| Target | Measured floor | Uniform floor |", "|---|---:|---:|"]
    for t in TARGETS:
        lines.append(f"| {t} | {sizes['measured_floor'][str(t)]:,} | "
                     f"{sizes['uniform_floor'][str(t)]:,} |")
    lines += ["",
              "At 16 sentences the model predicts 1.1e-05 false attributions per pair for",
              "`core6`, against 5.1e-06 measured at 100,050 documents: the measured rate is",
              "the contract-collision floor in action, and the binomial bound computed from",
              "the worst measured sentence false positive (7.1e-14) is not operative because",
              "collisions are correlated across the sentences of one document pair. Shorter",
              "documents are less specific (n=4: 2.4e-03 per pair) and longer ones more",
              "specific (n=32: 4.3e-06), which is the specificity side of the",
              "length/coverage trade-off; the coverage side is the predicted own-document",
              "attribution in the table above. All values are closed-domain predictions from",
              "measured marginals, not new measurements.",
              ""]
    return "\n".join(lines)


def main() -> int:
    default = ROOT.parent / "paper" / "results"
    ap = argparse.ArgumentParser()
    ap.add_argument("--provenance", default=str(default / "provenance_realmt.json"))
    ap.add_argument("--semantic-fp", default=str(default / "semantic_fp.json"))
    ap.add_argument("--ledger-scale", default=str(default / "ledger_scale.json"))
    ap.add_argument("--out", default=str(default / "scale_model"))
    args = ap.parse_args()

    prov = json.loads(Path(args.provenance).read_text(encoding="utf-8"))
    fp = json.loads(Path(args.semantic_fp).read_text(encoding="utf-8"))
    scale = json.loads(Path(args.ledger_scale).read_text(encoding="utf-8"))
    result = analyse(prov, fp, scale)

    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n",
                                        encoding="utf-8")
    out.with_suffix(".md").write_text(render(result), encoding="utf-8")
    print(f"[written] {out.with_suffix('.json')}")
    print(f"[written] {out.with_suffix('.md')}")
    core = result["contracts"]["core6"]["lengths"]
    print("core6 per-pair false attribution: " +
          ", ".join(f"n={n}: {core[str(n)]['false_attribution_per_pair_measured_floor']:.2e}"
                    for n in LENGTHS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
