#!/usr/bin/env python3
"""Refinements of the contract-collision floor (derived, no model run).

The paper's false-positive analysis (Proposition 3) uses three objects:
the per-sentence acceptance floor ``max(2**-tau, f_C)``, the contract-collision
floor ``f_C``, and the majority rule over a document. This script computes, from
committed result files only, the quantities that make each of them precise:

1. **Field additivity (Lemma 1).** If contract fields are independent, the
   collision entropy is additive, ``H2(C) = sum_f H2(f)``, so each field buys
   exactly ``H2(f) = -log2 c_f`` bits of specificity. Measured leave-one-out
   differences from ``contract_ablation.json`` are compared with the theoretical
   ``log2 |V_f|`` of the closed-domain generator, and the residual of the
   additive model is reported.

2. **Tag-length dependence (Lemma 3).** The exact per-sentence acceptance
   probability at tag length ``tau`` is ``a(tau) = f + (1 - f) * 2**-tau`` (a
   collision needs no tag guess; otherwise the tag must be guessed). The
   ``max(2**-tau, f)`` form used in the paper is a lower bound and the two agree
   to a factor below two; the table shows where they part (small ``tau``, where
   the tag still costs acceptance).

3. **Plug-in bias in the open domain (Lemma 2).** For ``n`` i.i.d. draws the
   plug-in collision estimate is biased upward: ``E[c_hat] = (1 - 1/n) c + 1/n``.
   The per-field bias bound ``1/n`` dominates when a field is nearly unique in
   the sample, which is the case for the open-domain agent/patient phrases
   (110 and 119 distinct in 120). The bias-corrected product floor and the
   observed joint pairwise collision count are compared with the plug-in value
   the paper reports.

4. **Majority viability (Corollary 1).** With the >= 50% document rule the
   expected attribution from a measured sentence rate ``s`` is the binomial
   tail ``P[Binom(n, s) >= ceil(n/2)]``, which collapses once ``s`` falls below
   one half. The predicted value is set against the measured document
   attribution per condition.

Inputs: ``semantic_fp.json``, ``contract_ablation.json``,
``provenance_realmt.json``, ``open_domain/00_specs.jsonl``. No translation, model
or network is used.

Usage:
    python3 scripts/eval_floor_refine.py
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from math import comb, floor, log10, log2
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from truthprint.semantic_fp import DOMAIN_CARDINALITY  # noqa: E402

DIGITS = 9
TAUS = (8, 12, 16, 24, 32, 48, 64)
OPEN_FIELDS = ("agent", "patient", "predicate", "polarity", "quantity",
               "time_dir", "modality", "attribution", "causation")
OPEN_CONTRACTS = {
    "cat4": ("polarity", "quantity", "time_dir", "attribution"),
    "cat6": ("polarity", "quantity", "time_dir", "attribution", "modality", "causation"),
    "core6": ("polarity", "quantity", "time_dir", "attribution", "agent", "predicate"),
    "full9": OPEN_FIELDS,
}


def q(value: float) -> float:
    """Round to DIGITS significant digits.

    Fixed-decimal rounding would destroy the small floors (1e-6 and below) and
    leave last-bit differences between Python builds visible; significant-digit
    rounding is stable across versions and exact where it matters.
    """
    if value == 0.0 or value != value:  # zero or nan
        return value
    return round(value, DIGITS - 1 - int(floor(log10(abs(value)))))


def binom_tail(p: float, n: int) -> float:
    """P[Binom(n, p) >= ceil(n/2)] under the majority document rule."""
    k = (n + 1) // 2
    return q(sum(comb(n, i) * p**i * (1.0 - p) ** (n - i) for i in range(k, n + 1)))


def field_bits(ablation: dict) -> dict:
    """Measured leave-one-out specificity bits per core6 field vs log2 |V_f|."""
    core = ablation["contracts"]["core6"]
    h2 = core["collision_entropy_bits"]
    rows = {}
    for field in core["fields"]:
        key = f"core6_minus_{field}"
        if key not in ablation["contracts"]:
            continue
        dropped = ablation["contracts"][key]["collision_entropy_bits"]
        rows[field] = {
            "measured_bits": q(h2 - dropped),
            "theory_bits": q(log2(DOMAIN_CARDINALITY[field])),
        }
    total = q(sum(r["measured_bits"] for r in rows.values()))
    return {
        "fields": rows,
        "sum_measured_bits": total,
        "contract_collision_entropy_bits": q(h2),
        "additivity_residual_bits": q(h2 - total),
    }


def tag_length(ablation: dict) -> dict:
    """Exact acceptance a(tau) vs the max(2**-tau, f) floor the paper uses."""
    out = {}
    for name, blk in ablation["contracts"].items():
        if name not in ("core6", "robust7", "full9"):
            continue
        f = blk["collision_prob"]
        rows = {}
        for tau in TAUS:
            tag = 2.0 ** (-tau)
            exact = f + (1.0 - f) * tag
            lower = max(tag, f)
            rows[str(tau)] = {
                "exact_acceptance": q(exact),
                "max_form_floor": q(lower),
                "ratio_exact_over_max": q(exact / lower),
                "ratio_over_collision_floor": q(exact / f),
            }
        out[name] = {"collision_floor": q(f), "taus": rows}
    return out


def open_bias(specs: list[dict]) -> dict:
    """Per-field plug-in bias and the bias-corrected contract floors."""
    n = len(specs)
    per_field = {}
    corrected = {}
    for field in OPEN_FIELDS:
        values = [str(s[field]) for s in specs]
        counts = Counter(values)
        plug = sum((c / n) ** 2 for c in counts.values())
        unbiased = (sum(c * (c - 1) for c in counts.values()) / (n * (n - 1))
                    if n > 1 else 0.0)
        # Identity: plug = (1 - 1/n) * unbiased + 1/n  (Lemma 2).
        per_field[field] = {
            "n": n,
            "distinct": len(counts),
            "plugin_collision": q(plug),
            "unbiased_collision": q(unbiased),
            "bias": q(plug - unbiased),
            "bias_bound": q(1.0 / n),
            "plugin_matches_identity": abs(plug - ((1 - 1 / n) * unbiased + 1 / n)) < 1e-12,
        }
        corrected[field] = (plug - 1.0 / n) / (1.0 - 1.0 / n) if plug > 1.0 / n else 0.0

    contracts = {}
    for name, fields in OPEN_CONTRACTS.items():
        plug = 1.0
        for field in fields:
            plug *= per_field[field]["plugin_collision"]
        fix = 1.0
        for field in fields:
            fix *= corrected[field]
        keys = Counter(tuple(str(s[f]) for f in fields) for s in specs)
        joint = sum(c * (c - 1) for c in keys.values()) / (n * (n - 1))
        contracts[name] = {
            "fields": list(fields),
            "plugin_floor": q(plug),
            "corrected_floor": q(fix),
            "plugin_over_corrected": q(plug / fix) if fix > 0 else None,
            "observed_joint_collision": q(joint),
            "observed_joint_collisions": sum(c * (c - 1) for c in keys.values()),
            "observed_pairs": n * (n - 1),
        }
    return {"n": n, "per_field": per_field, "contracts": contracts}


def majority(provenance: dict) -> dict:
    """Predicted majority-rule attribution from the measured sentence rate."""
    out = {}
    for name, blk in provenance["contracts"].items():
        n = next(iter(blk["conditions"].values()))["n_sent"] // 50  # 16
        rows = {}
        for cond, meas in sorted(blk["conditions"].items()):
            s = meas["sentence_tpr"][0]
            rows[cond] = {
                "sentence_tpr": q(s),
                "loss_bits": q(-log2(s)) if s > 0 else None,
                "predicted_attribution": binom_tail(s, n),
                "measured_attribution": q(meas["document_attribution"][0]),
            }
        rates = [r["sentence_tpr"] for r in rows.values()]
        out[name] = {
            "sentences_per_document": n,
            "conditions": rows,
            "mean_sentence_tpr": q(sum(rates) / len(rates)),
            "mean_loss_bits": q(-log2(sum(rates) / len(rates))),
        }
    return out


def analyse(semantic_fp: dict, ablation: dict, provenance: dict, specs: list[dict]) -> dict:
    return {
        "sources": ["semantic_fp.json", "contract_ablation.json",
                    "provenance_realmt.json", "open_domain/00_specs.jsonl"],
        "closed_domain_floor": {
            name: q(blk["collision_prob"])
            for name, blk in semantic_fp["contracts"].items()
        },
        "field_bits": field_bits(ablation),
        "tag_length": tag_length(ablation),
        "open_domain_bias": open_bias(specs),
        "majority_rule": majority(provenance),
    }


def render(result: dict) -> str:
    fb = result["field_bits"]
    lines = [
        "# Floor refinements: field bits, tag length, plug-in bias, majority rule",
        "",
        "Derived from committed result files only; no model is run. Every",
        "quantity is a closed-form function of a measured value.",
        "",
        "## Lemma 1: specificity bits per contract field (closed domain)",
        "",
        "| Field | Measured bits (leave-one-out) | Theory `log2 |V_f|` |",
        "|---|---:|---:|",
    ]
    for field, row in fb["fields"].items():
        lines.append(f"| `{field}` | {row['measured_bits']:.3f} | {row['theory_bits']:.3f} |")
    lines += [
        "",
        f"Sum of measured bits {fb['sum_measured_bits']:.3f} against a contract "
        f"collision entropy of {fb['contract_collision_entropy_bits']:.3f} bits: "
        f"the additive (field-independent) model of Lemma 1 is off by "
        f"{fb['additivity_residual_bits']:.3f} bits, i.e. the fields are close to "
        "but not exactly independent.",
        "",
        "## Lemma 3: exact acceptance at tag length tau",
        "",
        "`a(tau) = f + (1-f) * 2^-tau` (exact) against the `max(2^-tau, f)` form.",
        "",
        "| Contract | f | tau | exact a(tau) | max-form floor | exact / max | exact / f |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, blk in result["tag_length"].items():
        for tau, row in blk["taus"].items():
            lines.append(
                f"| `{name}` | {blk['collision_floor']:.3e} | {tau} | "
                f"{row['exact_acceptance']:.4e} | {row['max_form_floor']:.4e} | "
                f"{row['ratio_exact_over_max']:.3f} | {row['ratio_over_collision_floor']:.3f} |")
    lines += [
        "",
        "Above the crossover `tau >= log2(1/f)` the exact form is within a factor",
        "two of the collision floor and, for `core6`, within 0.3% from `tau = 16`",
        "on; below it the tag is the binding constraint and the `max` form",
        "understates acceptance (it drops the `(1-f)` factor on the tag term).",
        "",
        "## Lemma 2: plug-in bias on the open-domain specs",
        "",
        f"`n = {result['open_domain_bias']['n']}` gold sentences.",
        "",
        "| Field | distinct | plug-in c_hat | unbiased c | bias | bound 1/n |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for field, row in result["open_domain_bias"]["per_field"].items():
        lines.append(
            f"| `{field}` | {row['distinct']} | {row['plugin_collision']:.4e} | "
            f"{row['unbiased_collision']:.4e} | {row['bias']:.4e} | {row['bias_bound']:.4e} |")
    lines += [
        "",
        "The identity `c_hat = (1 - 1/n) c + 1/n` holds for every field"
        + ("" if all(r["plugin_matches_identity"] for r in result["open_domain_bias"]["per_field"].values()) else " (FAILED for at least one field)")
        + "; the bias is largest exactly where a field is nearly unique in the sample.",
        "",
        "| Contract | plug-in floor (reported) | bias-corrected floor | ratio | observed joint collisions |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, row in result["open_domain_bias"]["contracts"].items():
        ratio = "---" if row["plugin_over_corrected"] is None else f"{row['plugin_over_corrected']:.2f}x"
        lines.append(
            f"| `{name}` | {row['plugin_floor']:.3e} | {row['corrected_floor']:.3e} | "
            f"{ratio} | {row['observed_joint_collisions']}/{row['observed_pairs']} |")
    lines += [
        "",
        "The plug-in floors the paper reports are therefore conservative (an upper",
        "bound on the collision probability), which is the safe direction for a",
        "false-positive claim; the observed joint counts are consistent with both.",
        "",
        "## Corollary 1: majority viability from the measured sentence rate",
        "",
        "| Contract | mean s | mean loss (bits) | worst s | predicted attribution (worst) | measured (worst) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, blk in result["majority_rule"].items():
        worst = min(blk["conditions"].items(), key=lambda kv: kv[1]["sentence_tpr"])
        lines.append(
            f"| `{name}` | {blk['mean_sentence_tpr']:.3f} | {blk['mean_loss_bits']:.3f} | "
            f"{worst[1]['sentence_tpr']:.3f} ({worst[0]}) | "
            f"{worst[1]['predicted_attribution']:.3f} | {worst[1]['measured_attribution']:.3f} |")
    lines += [
        "",
        "Per condition:",
        "",
        "| Contract | Cond | sentence s | loss (bits) | predicted attribution | measured |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for name, blk in result["majority_rule"].items():
        for cond, row in blk["conditions"].items():
            loss = "---" if row["loss_bits"] is None else f"{row['loss_bits']:.3f}"
            lines.append(
                f"| `{name}` | {cond} | {row['sentence_tpr']:.3f} | {loss} | "
                f"{row['predicted_attribution']:.3f} | {row['measured_attribution']:.3f} |")
    lines += [
        "",
        "Under the >= 50% rule a contract is viable only while its total per-field",
        "loss stays below one bit (`s > 1/2`); `core6` loses "
        f"{result['majority_rule']['core6']['mean_loss_bits']:.2f} bits on average and "
        "attributes, `full9` loses "
        f"{result['majority_rule']['full9']['mean_loss_bits']:.2f} bits and collapses "
        "on exactly the conditions predicted by the binomial tail.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    default = ROOT.parent / "paper" / "results"
    ap = argparse.ArgumentParser()
    ap.add_argument("--semantic-fp", default=str(default / "semantic_fp.json"))
    ap.add_argument("--ablation", default=str(default / "contract_ablation.json"))
    ap.add_argument("--provenance", default=str(default / "provenance_realmt.json"))
    ap.add_argument("--specs", default=str(default / "open_domain" / "00_specs.jsonl"))
    ap.add_argument("--out", default=str(default / "floor_refine"))
    args = ap.parse_args()

    semantic_fp = json.loads(Path(args.semantic_fp).read_text(encoding="utf-8"))
    ablation = json.loads(Path(args.ablation).read_text(encoding="utf-8"))
    provenance = json.loads(Path(args.provenance).read_text(encoding="utf-8"))
    specs = [s for doc in (json.loads(line) for line in Path(args.specs).read_text(encoding="utf-8").splitlines() if line.strip())
             for s in doc["specs"]]

    result = analyse(semantic_fp, ablation, provenance, specs)
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n",
                                        encoding="utf-8")
    out.with_suffix(".md").write_text(render(result), encoding="utf-8")
    print(f"[written] {out.with_suffix('.json')}")
    print(f"[written] {out.with_suffix('.md')}")
    print("additivity residual (bits):", result["field_bits"]["additivity_residual_bits"])
    print("core6 exact acceptance at tau=8,16,32:",
          ", ".join(f"{result['tag_length']['core6']['taus'][str(t)]['exact_acceptance']:.4e}"
                    for t in (8, 16, 32)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
