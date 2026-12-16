#!/usr/bin/env python3
"""Split Stage-2 field errors into *abstentions* and *misreads*.

The extractor returns ``None`` for a field whose surface marker it did not find
(an honest abstention) and a value otherwise. A field error is therefore one of
two very different things:

* an **abstention** --- the lexicon found no marker, i.e. the bottleneck is
  *coverage*; a wider lexicon or an open-vocabulary parser can recover the field
  and the sentence then verifies;
* a **misread** --- the lexicon committed to the wrong value, i.e. the bottleneck
  is *interpretation*; wider coverage does not by itself remove it, and under the
  typed contract a misread is what a tamper detector would also see.

This script recomputes both from the committed raw run only
(``paper/results/realmt_b2/``: 800 source gold sentences and their 4,800 real
NLLB translations) with the released closed-domain lexicon. No model, GPU, API
call or new translation is involved, and the extraction is deterministic, so the
committed output is reproducible on any machine.

It also reports, per condition and per contract (core6 / full9), how many
sentence failures are abstention-only (recoverable by coverage) versus involving
at least one misread.

Usage:
    python3 scripts/eval_field_errors.py [--run ../paper/results/realmt_b2]
                                         [--out ../paper/results/field_error_taxonomy]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import FIELDS, extract_invariants
from truthprint.stats import wilson_ci

_LANG_OF = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
FULL9 = list(FIELDS)
DIGITS = 6  # quoted precision is 3; six decimals absorb any last-ULP
            # platform difference so the committed file is byte-stable


def quantize(value: float) -> float:
    return round(value, DIGITS)


def _read_jsonl(path: Path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _classify(got, gold) -> str:
    if got == gold:
        return "correct"
    if got is None:
        return "abstain"
    return "misread"


def analyse(run: str) -> dict:
    base = Path(run)
    gold = {}
    for row in _read_jsonl(base / "01_source_items.jsonl"):
        for fact in row["facts"]:
            gold[fact["sent_id"]] = {k: fact[k] for k in FIELDS}

    counts = defaultdict(lambda: defaultdict(lambda: {"correct": 0, "abstain": 0, "misread": 0}))
    sent = defaultdict(lambda: {"failed": 0, "abstain_only": 0, "any_misread": 0,
                                "core6_failed": 0, "core6_abstain_only": 0,
                                "core6_any_misread": 0, "n": 0})
    for t in _read_jsonl(base / "02_transformations.jsonl"):
        tag = t["transform_id"].rsplit("-", 1)[1]
        lang = _LANG_OF.get(tag)
        target = gold.get(t["sent_id"])
        if lang is None or target is None:
            continue
        got = extract_invariants(t.get("output_text", ""), lang)
        kinds = {f: _classify(got[f], target[f]) for f in FIELDS}
        for f, kind in kinds.items():
            counts[tag][f][kind] += 1
        s = sent[tag]
        s["n"] += 1
        if any(k != "correct" for k in kinds.values()):
            s["failed"] += 1
            if any(k == "misread" for k in kinds.values()):
                s["any_misread"] += 1
            else:
                s["abstain_only"] += 1
        c6 = {f: kinds[f] for f in CORE6}
        if any(k != "correct" for k in c6.values()):
            s["core6_failed"] += 1
            if any(k == "misread" for k in c6.values()):
                s["core6_any_misread"] += 1
            else:
                s["core6_abstain_only"] += 1

    out = {"run": str(base.name), "sentences": len({k for k in gold}),
           "translations": sum(s["n"] for s in sent.values()),
           "fields": FIELDS, "conditions": {}}
    for tag in sorted(sent):
        s = sent[tag]
        n = s["n"]
        fields = {}
        for f in FIELDS:
            c = counts[tag][f]
            fields[f] = {
                "correct": c["correct"],
                "abstain": c["abstain"],
                "misread": c["misread"],
                "correct_rate": quantize(c["correct"] / n),
                "abstain_rate": [quantize(c["abstain"] / n), *[quantize(v) for v in wilson_ci(c["abstain"], n)[1:]]],
                "misread_rate": [quantize(c["misread"] / n), *[quantize(v) for v in wilson_ci(c["misread"], n)[1:]]],
            }
        out["conditions"][tag] = {
            "n": n,
            "per_field": fields,
            "sentences": {
                "failed": s["failed"],
                "abstain_only": s["abstain_only"],
                "any_misread": s["any_misread"],
                "abstain_only_share_of_failures": quantize(s["abstain_only"] / s["failed"]) if s["failed"] else None,
            },
            "core6": {
                "failed": s["core6_failed"],
                "abstain_only": s["core6_abstain_only"],
                "any_misread": s["core6_any_misread"],
                "abstain_only_share_of_failures": quantize(s["core6_abstain_only"] / s["core6_failed"]) if s["core6_failed"] else None,
                # Hypothetical, not measured: the sentence rate if every abstention
                # were resolved correctly and misreads were unchanged.
                "oracle_coverage_sentence_rate": quantize(1 - s["core6_any_misread"] / n),
                "measured_sentence_rate": quantize(1 - s["core6_failed"] / n),
            },
        }
    total_failed = sum(c["core6"]["failed"] for c in out["conditions"].values())
    total_abs = sum(c["core6"]["abstain_only"] for c in out["conditions"].values())
    out["core6_summary"] = {
        "failed": total_failed,
        "abstain_only": total_abs,
        "any_misread": sum(c["core6"]["any_misread"] for c in out["conditions"].values()),
        "abstain_only_share_of_failures": quantize(total_abs / total_failed) if total_failed else None,
    }
    return out


def to_markdown(result: dict) -> str:
    lines = ["# Where does the Stage-2 extractor fail: abstention or misread?", "",
             "Derived from the committed raw run "
             f"`paper/results/{result['run']}/` ({result['translations']} real NLLB "
             "translations of 800 source sentences) with the released closed-domain "
             "lexicon; no model or API call is involved. `abstain` = no marker found "
             "for the field (a coverage gap); `misread` = a wrong value was committed "
             "(an interpretation gap). Rates are per field over the 800 sentences of "
             "the condition; brackets are Wilson 95\\% CIs.", "",
             "## Per field and condition", "",
             "| Cond | Field | Correct | Abstain | Misread |", "|---|---|---|---|---|"]
    for cond, block in result["conditions"].items():
        for f in result["fields"]:
            row = block["per_field"][f]
            lines.append(f"| {cond} | {f} | {row['correct_rate']:.3f} | "
                         f"{row['abstain_rate'][0]:.3f} [{row['abstain_rate'][1]:.3f},{row['abstain_rate'][2]:.3f}] | "
                         f"{row['misread_rate'][0]:.3f} [{row['misread_rate'][1]:.3f},{row['misread_rate'][2]:.3f}] |")
    lines += ["", "## How many sentence failures are coverage-limited?", "",
              "A sentence fails the core6 verdict when any of its six contract fields is "
              "not read correctly. `abstain only` means a wider lexicon or an "
              "open-vocabulary extractor could recover it; `any misread` means at least "
              "one field was read as a wrong value.", "",
              "| Cond | core6 failures | abstain only | any misread | abstain-only share |",
              "|---|---|---|---|---|"]
    for cond, block in result["conditions"].items():
        c = block["core6"]
        share = "-" if c["abstain_only_share_of_failures"] is None else f"{c['abstain_only_share_of_failures']:.3f}"
        lines.append(f"| {cond} | {c['failed']} | {c['abstain_only']} | {c['any_misread']} | {share} |")
    s = result["core6_summary"]
    lines.append(f"| all | {s['failed']} | {s['abstain_only']} | {s['any_misread']} | "
                 f"{s['abstain_only_share_of_failures']:.3f} |")
    lines += ["", "The last column of the next table is a hypothetical, not a measurement: "
              "the core6 sentence rate if every abstention were resolved correctly "
              "while misreads stayed as they are. It is the headroom that wider "
              "coverage can buy, and it is the ceiling that interpretation error "
              "leaves in place.", "",
              "| Cond | Measured sentence rate | Oracle-coverage sentence rate |",
              "|---|---|---|"]
    for cond, block in result["conditions"].items():
        c = block["core6"]
        lines.append(f"| {cond} | {c['measured_sentence_rate']:.3f} | "
                     f"{c['oracle_coverage_sentence_rate']:.3f} |")
    lines += ["", "Both counts are properties of the released lexicon on the released "
              "translations, not of the contract: the digest only decides what it is "
              "given. The split therefore says which kind of frontend work moves the "
              "sentence rate.", ""]
    return "\n".join(lines)


def main() -> int:
    here = Path(__file__).resolve().parent.parent.parent / "paper" / "results"
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(here / "realmt_b2"))
    ap.add_argument("--out", default=str(here / "field_error_taxonomy"))
    args = ap.parse_args()
    result = analyse(args.run)
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n",
                                        encoding="utf-8")
    out.with_suffix(".md").write_text(to_markdown(result), encoding="utf-8")
    print(f"[written] {out.with_suffix('.json')}")
    print(f"[written] {out.with_suffix('.md')}")
    print("core6 sentence failures:", result["core6_summary"])
    for cond, block in result["conditions"].items():
        worst = sorted(block["per_field"].items(), key=lambda kv: kv[1]["correct_rate"])[:2]
        print(cond, "worst fields:", [(f, round(r["correct_rate"], 3),
                                       round(r["abstain_rate"][0], 3),
                                       round(r["misread_rate"][0], 3)) for f, r in worst])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
