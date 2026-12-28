#!/usr/bin/env python3
"""Apply the frozen nested selection rule (committed 2026-12-24) to the
independent W4 template draw (doc ids D0000--D0049, ``paper/results/w4_kaggle_gpu``).

Offline and deterministic: no model, no network.  The W4 translations are
re-extracted with the frozen six-language Stage-2 lexicon through the same
functions as ``eval_holdout_generalization.py`` and
``eval_corpus_reconciliation.py``; the contract field lists, thresholds
(6/16..10/16), generator-sample collision floors, admissibility conditions
(L_max <= 1 bit and analytic id-addressed document-null bound <= 1e-9 per
pair), objective (maximum mean development document attribution) and
tie-break (higher H2, then stricter threshold) are the frozen ones.

Reported:
  1. selection_on_w4 -- what the frozen rule selects when W4 is treated as a
     fresh 50-document development corpus (contract, threshold, mean document
     attribution) and the full W4 attribution of that selection.
  2. frozen_primary_rule -- the rule selected on the primary realmt_b2 corpus
     (cat4 at 8/16) applied unchanged to W4 (document attribution pooled and
     per condition).
  3. all_contracts -- per-contract W4 sentence TPR (per condition), loss_max
     and document attribution at every threshold in the lattice.
  4. verification -- the 8/16 pooled document attribution reproduced from
     the committed corpus_reconciliation.json secondary_w4 numbers.

Limits: W4 is an independent draw from the same synthetic template generator
(not a new domain, not human-written text, same shared lexicon).  The W4 run
predates the rule (2026-12-19 vs rule commit 2026-12-24), so this is a frozen-
rule forward application, not a pre-registration of the W4 evaluation.

Usage:
    python3 scripts/eval_w4_frozen_rule.py --out ../paper/results/w4_frozen_rule
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_holdout_generalization as H  # noqa: E402
from truthprint.multilingual import FIELDS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
W4 = RESULTS / "w4_kaggle_gpu"
FROZEN_PRIMARY_RULE = {"contract": "cat4", "threshold": 0.5}  # 8/16 selected on realmt_b2


def load_w4():
    facts, docs = {}, {}
    for row in H._read_jsonl(W4 / "01_source_items.jsonl"):
        sids = []
        for f in row["facts"]:
            sid = f["sent_id"]
            facts[sid] = {k: f[k] for k in FIELDS}
            sids.append(sid)
        docs[row["doc_id"]] = sids
    texts = defaultdict(dict)
    for t in H._read_jsonl(W4 / "02_transformations.jsonl"):
        tag = t["transform_id"].rsplit("-", 1)[1]
        if tag in H._LANG and t["sent_id"] in facts:
            texts[tag][t["sent_id"]] = t["output_text"]
    return facts, docs, texts


def doc_attribution_pooled(flags, docs, threshold):
    per = H.doc_attribution(flags, docs, threshold)
    vals = list(per.values())
    by_cond = {}
    for cond in H.CONDS:
        cv = [v for (d, k), v in per.items() if k == cond]
        by_cond[cond] = {"hits": int(sum(cv)), "n": len(cv), "rate": H.q(sum(cv) / len(cv))}
    return {
        "hits": int(sum(vals)),
        "n": len(vals),
        "pooled": H.q(sum(vals) / len(vals)),
        "per_condition": by_cond,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "w4_frozen_rule"))
    args = ap.parse_args()

    facts, docs, texts = load_w4()
    field_ok = H.field_ok_for(facts, texts)
    flags = {c: H.contract_ok(field_ok, H.ALL_CONTRACTS[c]) for c in H.CONTRACT_ORDER}
    floors = H.contract_floors()  # frozen generator-sample floors (seed 7)
    stats = H.dev_stats_from(flags, docs, floors)

    selection = H.select_rule(stats)
    sel = None
    if selection is not None:
        c = selection["contract"]
        t = selection["threshold"]
        da = doc_attribution_pooled(flags[c], docs, t)
        sel = {**selection, "w4_doc_attribution": da}

    fc = FROZEN_PRIMARY_RULE["contract"]
    ft = FROZEN_PRIMARY_RULE["threshold"]
    frozen_primary = {
        "contract": fc,
        "threshold": ft,
        "w4_doc_attribution": doc_attribution_pooled(flags[fc], docs, ft),
        "w4_sentence_tpr": H.sentence_tpr_by_cond(flags[fc]),
    }

    # Verify our W4 re-extraction reproduces the committed secondary_w4 8/16
    # document attribution (corpus_reconciliation.json) for every contract.
    recon = json.loads((RESULTS / "corpus_reconciliation.json").read_text(encoding="utf-8"))
    sec = recon["secondary_w4"]["contracts"]
    max_diff = 0.0
    for c in H.CONTRACT_ORDER:
        for cond in H.CONDS:
            got = stats[c]["doc_attribution"]["0.5"]["per_condition"][cond]
            ref = sec[c]["conditions"][cond]["doc_attr"]
            max_diff = max(max_diff, abs(got - ref))
    verification = {
        "reference": "paper/results/corpus_reconciliation.json secondary_w4 (8/16)",
        "max_abs_diff_doc_attribution_8_16": H.q(max_diff),
        "matches": bool(max_diff < 1e-9),
    }

    out = {
        "config": {
            "run": "paper/results/w4_kaggle_gpu (doc ids D0000--D0049)",
            "n_docs": len(docs),
            "n_sentences": len(facts),
            "n_translations": sum(len(texts[c]) for c in H.CONDS),
            "thresholds": list(H.THRESHOLDS),
            "conditions": list(H.CONDS),
            "rule": ("admissible iff L_max(C) <= 1 bit on dev and analytic id-addressed "
                     "document-null bound P[Bin(16,a)>=ceil(16t)] <= 1e-9 per pair; objective: "
                     "maximize mean dev document attribution; tie-break higher H2(C), then "
                     "stricter threshold; lattice: 5 contracts x 6/16..10/16"),
            "caveat": ("W4 is an independent draw of the same synthetic template generator, "
                       "not a new domain; the W4 run (2026-12-19) predates the rule commit "
                       "(2026-12-24) and the primary corpus predates it (2026-11-02), so this "
                       "is a frozen-rule forward application, not a pre-registration."),
        },
        "contracts": {c: {"fields": H.ALL_CONTRACTS[c], **floors[c]} for c in H.CONTRACT_ORDER},
        "w4_stats": stats,
        "selection_on_w4": sel,
        "frozen_primary_rule": frozen_primary,
        "verification": verification,
    }

    outp = Path(args.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.with_suffix(".json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    md = [
        "# W4 independent draw: frozen nested selection rule applied",
        "",
        "Offline, deterministic re-scoring (`code/scripts/eval_w4_frozen_rule.py`); no model, no network.",
        "W4 = `paper/results/w4_kaggle_gpu/` (50 documents x 16 sentences x 6 conditions, doc ids D0000--D0049),",
        "an independent draw from the same synthetic template generator as the primary `realmt_b2` corpus.",
        "The rule is the nested selection rule committed 2026-12-24 (lattice 5 contracts x thresholds 6/16..10/16;",
        "admissible iff worst-condition loss L_max <= 1 bit and analytic id-addressed document-null bound <= 1e-9 per pair;",
        "maximize mean development document attribution; tie-break higher H2, then stricter threshold).",
        "",
        "## Selection on W4 (treating W4 as a fresh development corpus)",
        "",
        f"- Selected: **{sel['contract']} at {int(round(sel['threshold']*16))}/16** "
        f"(H2 = {sel['H2_bits']} bits, L_max = {sel['dev_loss_max']} bits, doc-null bound = {sel['doc_null_bound']:.2e})",
        f"- W4 document attribution of that rule: **{sel['w4_doc_attribution']['hits']}/"
        f"{sel['w4_doc_attribution']['n']} = {sel['w4_doc_attribution']['pooled']}** "
        f"(per condition: " + ", ".join(f"{k} {v['rate']}" for k, v in sel["w4_doc_attribution"]["per_condition"].items()) + ")",
        "",
        "## Frozen primary rule applied unchanged to W4",
        "",
        f"- Primary selection (realmt_b2): cat4 at 8/16",
        f"- W4 document attribution: **{frozen_primary['w4_doc_attribution']['hits']}/"
        f"{frozen_primary['w4_doc_attribution']['n']} = {frozen_primary['w4_doc_attribution']['pooled']}** "
        f"(per condition: " + ", ".join(f"{k} {v['rate']}" for k, v in frozen_primary["w4_doc_attribution"]["per_condition"].items()) + ")",
        "",
        "## W4 contract statistics (frozen floors; sentence TPR per condition; doc attribution by threshold)",
        "",
        "| Contract | TPR rt/ko/hi/zh/ar/de | L_max | doc 6/16 | 7/16 | 8/16 | 9/16 | 10/16 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in H.CONTRACT_ORDER:
        tpr = stats[c]["sentence_tpr"]
        da = stats[c]["doc_attribution"]
        md.append(f"| {c} | " + "/".join(str(tpr[k]) for k in ("rt", "ko", "hi", "zh", "ar", "de")) +
                  f" | {stats[c]['loss_max']} | " + " | ".join(str(da[str(t)]["pooled"]) for t in H.THRESHOLDS) + " |")
    md += [
        "",
        "## Verification",
        "",
        f"- Re-extraction reproduces `corpus_reconciliation.json` secondary_w4 at 8/16 for all 5 contracts: "
        f"max abs diff = {verification['max_abs_diff_doc_attribution_8_16']} (matches = {verification['matches']}).",
        "",
        "## Interpretation limits",
        "",
        "- W4 is an independent draw of the **same** synthetic template generator (same 4x4 entity inventory,",
        "  one predicate, same frozen lexicon): it is not a new domain and not human-written text.",
        "- The W4 run (2026-12-19) predates the rule commit (2026-12-24) and the primary corpus (2026-11-02),",
        "  so this is a forward application of a frozen rule, not a pre-registered evaluation.",
        "- The contract selected shifts from cat4 (8/16) on the primary draw to cat6 (7/16) on W4;",
        "  what is stable across the two draws is near-ceiling document attribution of a closed-categorical contract.",
        "",
    ]
    outp.with_suffix(".md").write_text("\n".join(md), encoding="utf-8")
    print(json.dumps({"selection": sel, "frozen_primary": frozen_primary, "verification": verification}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
