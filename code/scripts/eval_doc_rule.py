#!/usr/bin/env python3
"""Two derived checks on the released per-field and per-contract results.

Both use only committed result files (no model, no GPU, no new translations):

1. *Field-error independence.* For the core6 contract, multiply the six released
   per-field recovery rates of a condition and compare the product with the
   measured core6 sentence TPR. A product that matches the sentence rate means
   the field checks fail close to independently, so sentence TPR is predictable
   from the marginal field rates rather than from a hidden common failure mode.

2. *Document rule.* The verifier attributes a document when at least half of its
   16 sentences verify. With sentence verdicts that are independent (and every
   sentence read by the extractor), that rule is a binomial tail
   ``P[Binom(16, p) >= 8]`` in the sentence rate ``p``; this script compares the
   prediction with the measured document attribution for core6 and full9. It
   explains, for example, why full9 collapses on Arabic (0.031 predicted vs
   0.020 measured) although its sentence rate is 0.256.

Usage:
    python3 scripts/eval_doc_rule.py [--stage2 ../paper/results/stage2_multilingual.json]
                                     [--provenance ../paper/results/provenance_realmt.json]
                                     [--out ../paper/results/doc_rule_prediction]
"""
from __future__ import annotations

import argparse
import json
from math import comb
from pathlib import Path

SENTENCES_PER_DOC, MAJORITY = 16, 8
# Derived values are quantized so that the committed result file is byte-stable
# across platforms and Python versions (float pow() may differ in the last ULP).
DIGITS = 12


def quantize(value: float) -> float:
    return round(value, DIGITS)


def binom_tail(p: float, n: int = SENTENCES_PER_DOC, k: int = MAJORITY) -> float:
    """P[Binom(n, p) >= k]: the probability that >= half the sentences verify."""
    return quantize(sum(comb(n, i) * p**i * (1.0 - p) ** (n - i) for i in range(k, n + 1)))


def analyse(stage2: dict, provenance: dict) -> dict:
    contracts = provenance["contracts"]
    out: dict = {"sentences_per_document": SENTENCES_PER_DOC, "majority": MAJORITY,
                 "field_independence": {}, "document_rule": {}}
    for name, contract in contracts.items():
        fields = contract["fields"]
        rows = {}
        for cond, meas in sorted(contract["conditions"].items()):
            p = meas["sentence_tpr"][0]
            predicted = binom_tail(p)
            row = {
                "sentence_tpr": p,
                "predicted_document_attribution": [predicted, round(predicted, 3)],
                "measured_document_attribution": meas["document_attribution"],
                "difference": quantize(predicted - meas["document_attribution"][0]),
            }
            if cond in stage2["conditions"]:
                per_field = stage2["conditions"][cond]["per_field"]
                product = 1.0
                for f in fields:
                    product *= per_field[f][0]
                row["field_rate_product"] = quantize(product)
                row["field_product_minus_sentence_tpr"] = quantize(product - p)
            rows[cond] = row
        out["document_rule"][name] = {
            "fields": fields,
            "conditions": rows,
            "max_abs_difference": max(abs(r["difference"]) for r in rows.values()),
        }

    # core6 only: the product needs the six core6 fields, which are the ones the
    # sentence verdict tests.
    core = out["document_rule"]["core6"]["conditions"]
    prod = {c: r["field_rate_product"] for c, r in core.items() if "field_rate_product" in r}
    diffs = {c: r["field_product_minus_sentence_tpr"] for c, r in core.items()
             if "field_product_minus_sentence_tpr" in r}
    out["field_independence"] = {
        "contract": "core6",
        "product": prod,
        "difference": diffs,
        "max_abs_difference": max(abs(d) for d in diffs.values()),
    }
    return out


def to_markdown_table(result: dict) -> str:
    lines = ["# Are the document rule and the sentence rate predictable from marginal rates?",
             "",
             "Derived from committed result files only (`stage2_multilingual.json`,",
             "`provenance_realmt.json`); no model is run. Sentences per document "
             f"{result['sentences_per_document']}, document rule = majority "
             f"({result['majority']} of {result['sentences_per_document']}).",
             "",
             "## Document rule vs. its binomial prediction",
             "",
             "| Contract | Cond | Sentence TPR | Predicted doc. attribution | Measured | Difference |",
             "|---|---|---|---|---|---|"]
    for name, block in result["document_rule"].items():
        for cond, r in block["conditions"].items():
            lines.append(
                f"| {name} | {cond} | {r['sentence_tpr']:.3f} | "
                f"{r['predicted_document_attribution'][0]:.3f} | "
                f"{r['measured_document_attribution'][0]:.3f} | {r['difference']:+.3f} |")
        lines.append(f"| {name} | max abs. | | | | {block['max_abs_difference']:.3f} |")
    ind = result["field_independence"]
    lines += ["",
              "## core6 field-error independence",
              "",
              "| Cond | Product of six field rates | Measured sentence TPR | Difference |",
              "|---|---|---|---|"]
    for cond, prod in ind["product"].items():
        lines.append(f"| {cond} | {prod:.3f} | "
                     f"{result['document_rule']['core6']['conditions'][cond]['sentence_tpr']:.3f} | "
                     f"{ind['difference'][cond]:+.3f} |")
    lines.append(f"| max abs. | | | {ind['max_abs_difference']:.3f} |")
    lines += ["",
              "Sentence verdicts behave as approximately independent field checks and",
              "independent sentences; the document rule is therefore a binomial tail in the",
              "sentence rate, and widening the contract lowers it through the sentence rate,",
              "not through a changed document rule. Both checks are closed-domain,",
              "template-corpus analyses of already-published numbers.",
              ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    here = Path(__file__).resolve().parent.parent.parent / "paper" / "results"
    ap.add_argument("--stage2", default=str(here / "stage2_multilingual.json"))
    ap.add_argument("--provenance", default=str(here / "provenance_realmt.json"))
    ap.add_argument("--out", default=str(here / "doc_rule_prediction"))
    args = ap.parse_args()
    stage2 = json.loads(Path(args.stage2).read_text(encoding="utf-8"))
    prov = json.loads(Path(args.provenance).read_text(encoding="utf-8"))
    result = analyse(stage2, prov)
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n",
                                        encoding="utf-8")
    out.with_suffix(".md").write_text(to_markdown_table(result), encoding="utf-8")
    print(f"[written] {out.with_suffix('.json')}")
    print(f"[written] {out.with_suffix('.md')}")
    print(f"document rule max |prediction - measured|: "
          f"{ {k: round(v['max_abs_difference'], 3) for k, v in result['document_rule'].items()} }")
    print(f"core6 field-product max |difference|: {result['field_independence']['max_abs_difference']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
