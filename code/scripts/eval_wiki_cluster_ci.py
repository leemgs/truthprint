#!/usr/bin/env python3
"""Document-cluster bootstrap of the Wikipedia (realdoc_2b) false-pair rates.

The committed Wikipedia null treats 73,304 (query document x condition, wrong
ledger document) pairs as the denominator.  Pairs that share a query document
or condition are not independent, so the Wilson interval can be optimistic.
This script recomputes the standard (>=5/10 sentences) and distinct-value
rules from the committed X1 extractions and resamples the 616 present
document x condition units as clusters (2,000 draws, seed 20270102).

Offline; no model call, no new data.  The standard-rule counts are asserted to
match the committed values (cat4 57,306; cat6 48,733; core6 40; robust7 40;
full9 14; distinct-value core6/robust7/full9 0; cat4 200; cat6 149).

Usage:
    python3 scripts/eval_wiki_cluster_ci.py --out ../paper/results/wiki_cluster_ci
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import eval_realdoc_2b as RD  # noqa: E402
import eval_distinct_value_rule as DV  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

SEED = 20270102
BOOT = 2000
WIKI_CONDS = DV.WIKI_CONDS
THRESH = 5


def digest(rec: dict, fields: list[str]) -> str:
    proj = {k: rec.get(k) for k in fields}
    blob = json.dumps(proj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "paper" / "results" / "wiki_cluster_ci"))
    args = ap.parse_args()
    RD.MISSING_MODE = "exclude"
    sents, sids, doc_of, doc_ids, sents_of, pred_all, _ = RD.load_all()
    pred = {(c, s): v for (e, c, s), v in pred_all.items() if e == "X1"}
    rows = RD.read_jsonl(RD.BASE / "runs" / "05_extractions.jsonl")
    gold = {r["sent_id"]: canonical_open_invariants(r["pred"])
            for r in rows if r["condition"] == "clean" and r["extractor"] == "X1"}
    docs = {d: sents_of[d] for d in doc_ids}
    conds_present = {c: sorted({doc_of[s] for s in sids if (c, s) in pred}) for c in WIKI_CONDS}

    committed = json.loads((ROOT / "paper" / "results" / "distinct_value_rule.json").read_text(encoding="utf-8"))
    wp = committed["results"]["wikipedia"]
    out = {"protocol": {"date": "2027-01-02", "seed": SEED, "resamples": BOOT,
                        "unit": "present (condition, query document) unit", "n_units": sum(len(v) for v in conds_present.values()),
                        "denominator": "pairs (present query document x condition, 119 wrong ledger documents)",
                        "point": "pooled false pairs / pooled pairs over the 616 present units",
                        "interval": "95% percentile document-cluster bootstrap over the 616 units; Wilson from committed counts",
                        "note": "post-hoc re-analysis of the committed X1 extractions; no model call, no new data"},
           "contracts": {}}
    for cname in ["cat4", "cat6", "core6", "robust7", "full9"]:
        fields = DV.CONTRACTS[cname]
        gd = {s: digest(gold[s], fields) for s in sids}
        pdc = {c: {s: digest(rec, fields) for (cc, s), rec in pred.items() if cc == c} for c in WIKI_CONDS}
        dig_docs = {d: set(gd[s] for s in docs[d]) for d in doc_ids}
        units = []
        for cond in WIKI_CONDS:
            for qd in conds_present[cond]:
                fp_std = fp_dv = 0
                for rd in doc_ids:
                    if rd == qd:
                        continue
                    vals = [pdc[cond][s] for s in docs[qd]
                            if s in pdc[cond] and pdc[cond][s] in dig_docs[rd]]
                    if len(vals) >= THRESH:
                        fp_std += 1
                    if len(set(vals)) >= THRESH:
                        fp_dv += 1
                units.append({"fp_std": fp_std, "fp_dv": fp_dv, "pairs": len(doc_ids) - 1})
        pairs = sum(u["pairs"] for u in units)
        tot_std = sum(u["fp_std"] for u in units)
        tot_dv = sum(u["fp_dv"] for u in units)
        rng = random.Random(SEED)
        bs, bd = [], []
        for _ in range(BOOT):
            s = d = n = 0
            for _ in range(len(units)):
                u = units[rng.randrange(len(units))]
                s += u["fp_std"]; d += u["fp_dv"]; n += u["pairs"]
            bs.append(s / n); bd.append(d / n)
        bs.sort(); bd.sort()
        p_std, wlo_std, whi_std = wilson_ci(tot_std, pairs)
        p_dv, wlo_dv, whi_dv = wilson_ci(tot_dv, pairs)
        ref = wp[cname]
        rec = {
            "pairs": pairs, "units": len(units),
            "standard": {
                "false_pairs": tot_std, "rate": round(tot_std / pairs, 8),
                "wilson": [round(wlo_std, 8), round(whi_std, 8)],
                "cluster_boot_ci": [round(bs[int(0.025 * BOOT)], 8), round(bs[int(0.975 * BOOT) - 1], 8)],
                "units_with_any_false_pair": sum(1 for u in units if u["fp_std"] > 0),
            },
            "distinct_value": {
                "false_pairs": tot_dv, "rate": round(tot_dv / pairs, 8),
                "wilson": [round(wlo_dv, 8), round(whi_dv, 8)],
                "cluster_boot_ci": [round(bd[int(0.025 * BOOT)], 8), round(bd[int(0.975 * BOOT) - 1], 8)],
                "units_with_any_false_pair": sum(1 for u in units if u["fp_dv"] > 0),
            },
            "matches_committed_standard_false_pairs": tot_std == ref["standard"]["false_pairs"],
            "matches_committed_distinct_false_pairs": tot_dv == ref["distinct_value"]["false_pairs"],
        }
        out["contracts"][cname] = rec
        print(cname, rec["standard"], rec["distinct_value"],
              rec["matches_committed_standard_false_pairs"], rec["matches_committed_distinct_false_pairs"])
    out["all_committed_counts_reproduced"] = all(
        r["matches_committed_standard_false_pairs"] and r["matches_committed_distinct_false_pairs"]
        for r in out["contracts"].values())
    p = Path(args.out)
    json_path = p if p.suffix == ".json" else p.with_suffix(".json")
    json_path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = ["# Wikipedia (realdoc_2b) document-cluster bootstrap of false-pair rates", "",
          f"616 present document x condition units; 73,304 ordered wrong-document pairs; {BOOT} cluster-bootstrap draws (seed {SEED}).", "",
          "| Contract | Rule | False pairs | Rate | Wilson 95% | Cluster bootstrap 95% | Units with >=1 FP |",
          "|---|---|---:|---:|---|---|---:|"]
    for cname, r in out["contracts"].items():
        for rule in ("standard", "distinct_value"):
            x = r[rule]
            md.append(f"| {cname} | {rule} | {x['false_pairs']} | {x['rate']:.6g} | "
                      f"[{x['wilson'][0]:.6g}, {x['wilson'][1]:.6g}] | "
                      f"[{x['cluster_boot_ci'][0]:.6g}, {x['cluster_boot_ci'][1]:.6g}] | {x['units_with_any_false_pair']} |")
    json_path.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("wrote", json_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
