#!/usr/bin/env python3
"""Offline operating points for the natural-text null and open-domain document clusters (no model, no network).

1. Natural-text id-free operating point.  From the committed Wikipedia
   stress-test document-level null (``paper/results/realdoc_2b/realdoc_2b.json``,
   120 documents x 10 sentences, >=5/10 rule), turn the per-pair null p_pair
   into the ledger-size envelope N_max = floor(ln(1-delta)/ln(1-p_pair)) for
   delta in {1%, 5%}, using both the observed rate and its Wilson 95% upper
   bound: cat4 and core6, under the primary ``exclude`` and sensitivity
   ``no-match`` conventions.

2. Open-domain document-cluster interval.  From the committed open-domain
   benchmark (``paper/results/open_domain/``: 12 documents x 10 sentences,
   4 translated languages, cached X1 extractions; same key/nonce/rule as
   ``eval_open_domain.py``), report cat4 translated document attribution over
   the 48 document-language units and 12 document clusters, a 2,000-resample
   document-cluster bootstrap (resampling the 12 documents), the 12-document
   and 48-unit Wilson 95% intervals.

Usage:
    python3 scripts/eval_natural_text_operating_points.py --out ../paper/results/natural_text_operating_points
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import eval_open_domain as OD  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.provenance import document_attribution  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
REALDOC = RESULTS / "realdoc_2b" / "realdoc_2b.json"
OPEN = RESULTS / "open_domain"
SEED = 20261228
BOOT = 2000


def q(x, nd=6):
    return round(float(x), nd)


def nmax(p, delta):
    if p <= 0:
        return None
    if p >= 1:
        return 0
    return int(math.floor(math.log(1.0 - delta) / math.log(1.0 - p)))


def natural_points(d):
    out = {}
    for mode in ("primary_exclude", "sensitivity_nomatch"):
        m = d[mode]["doc_null"]
        rows = {}
        for c in ("cat4", "cat6", "core6", "robust7", "full9"):
            rate = m[c]["six_condition"]["doc_null_distinct_rule"]["rate"]
            p, hi = rate["rate"], rate["wilson_hi"]
            rows[c] = {
                "pairs": rate["n"], "false_pairs": rate["hits"],
                "p_pair": p, "wilson_hi": hi,
                "nmax_1pct_point": nmax(p, 0.01), "nmax_5pct_point": nmax(p, 0.05),
                "nmax_1pct_wilson_hi": nmax(hi, 0.01), "nmax_5pct_wilson_hi": nmax(hi, 0.05),
            }
        out[mode] = {"document_rule": ">=5/10", "n_sentences_per_doc": 10,
                     "false_pairs_by_contract": d[mode]["h2b_a_document_level_null"]["by_contract_false_pairs_6cond"],
                     "contracts": rows}
    out["template_envelope_reference"] = {
        "rule": ">=8/16, 16-sentence documents (Table 63)",
        "cat4_measured": {"nmax_1pct": 0, "nmax_5pct": 0},
        "core6_analytic": {"nmax_1pct": 894, "nmax_5pct": 4566},
    }
    return out


def open_domain_cluster():
    docs = OD.read_jsonl(OPEN / "01_documents.jsonl")
    doc_ids = sorted({r["doc_id"] for r in docs})
    sid_to_doc = {r["sent_id"]: r["doc_id"] for r in docs}
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}
    exrecs = OD.read_jsonl(OPEN / "05_extractions.jsonl")
    pred = {}
    for r in exrecs:
        if r["extractor"] == "X1":
            pred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    conds = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]

    def doc_units(contract):
        """Return list of (doc_id, cond, attributed) over the 48 units."""
        units = []
        for cond in conds:
            flags = defaultdict(list)
            for sid, d in sid_to_doc.items():
                if (cond, sid) in pred:
                    ok = OD.authenticate(OD.KEY, pred[(cond, sid)], OD.NONCE, sid,
                                         OD.register_tag(OD.KEY, gold[sid], OD.NONCE, sid, contract, OD.TAG_BITS),
                                         contract, OD.TAG_BITS)
                    flags[d].append(bool(ok))
            for d in doc_ids:
                units.append((d, cond, document_attribution(flags[d], 0.5)))
        return units

    out = {}
    for contract in ("cat4", "cat6", "core6"):
        units = doc_units(contract)
        hits = sum(1 for _, _, v in units if v)
        n = len(units)
        per_lang = {}
        for cond in conds:
            v = [a for _, c, a in units if c == cond]
            per_lang[cond] = {"hits": int(sum(v)), "n": len(v), "rate": q(sum(v) / len(v))}
        doc_any = {d: any(a for dd, _, a in units if dd == d) for d in doc_ids}
        doc_hits = sum(doc_any.values())
        # document-cluster bootstrap: resample the 12 documents with replacement
        rng = random.Random(SEED)
        per_doc = {d: [1 if a else 0 for dd, _, a in units if dd == d] for d in doc_ids}
        draws = []
        for _ in range(BOOT):
            tot = cnt = 0
            for _ in doc_ids:
                arr = per_doc[doc_ids[rng.randrange(len(doc_ids))]]
                tot += sum(arr)
                cnt += len(arr)
            draws.append(tot / cnt)
        draws.sort()
        out[contract] = {
            "units_hits": hits, "units_n": n, "units_rate": q(hits / n),
            "units_wilson": [q(x) for x in wilson_ci(hits, n)],
            "docs_hits": doc_hits, "docs_n": len(doc_ids),
            "docs_wilson": [q(x) for x in wilson_ci(doc_hits, len(doc_ids))],
            "per_language": per_lang,
            "cluster_bootstrap_seed": SEED, "cluster_bootstrap_resamples": BOOT,
            "cluster_bootstrap_ci": [q(draws[int(0.025 * BOOT)]), q(draws[min(BOOT - 1, int(0.975 * BOOT))])],
            "cluster_bootstrap_note": ("resamples the 12 documents (each contributes its 4 language units); "
                                       "degenerate at 1.000 when every unit passes"),
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "natural_text_operating_points"))
    args = ap.parse_args()
    d = json.loads(REALDOC.read_text(encoding="utf-8"))
    out = {
        "natural_text_operating_point_q2": natural_points(d),
        "open_domain_document_clusters_q4": open_domain_cluster(),
        "note": ("All numbers are recomputed from committed result files; no model, no network. "
                 "N_max uses the ledger envelope formula floor(ln(1-delta)/ln(1-p_pair)) with the "
                 "Wikipedia 10-sentence >=5/10 document rule (not the template 16-sentence >=8/16 rule)."),
    }
    outp = Path(args.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.with_suffix(".json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    nat = out["natural_text_operating_point_q2"]
    od = out["open_domain_document_clusters_q4"]
    md = ["# Natural-text operating points: id-free ledger envelope N_max and open-domain document clusters", ""]
    md += ["## Natural-text id-free ledger envelope (120 Wikipedia documents x 10 sentences, >=5/10 rule)", ""]
    md += ["| Convention | Contract | false pairs | p_pair | Wilson upper | N_max 1% (point / upper) | N_max 5% (point / upper) |",
           "|---|---|---|---|---|---|---|"]
    for mode in ("primary_exclude", "sensitivity_nomatch"):
        for c in ("cat4", "cat6", "core6", "robust7", "full9"):
            r = nat[mode]["contracts"][c]
            md.append(f"| {mode} | {c} | {r['false_pairs']}/{r['pairs']} | {r['p_pair']} | {r['wilson_hi']} | "
                      f"{r['nmax_1pct_point']} / {r['nmax_1pct_wilson_hi']} | {r['nmax_5pct_point']} / {r['nmax_5pct_wilson_hi']} |")
    md += ["", "Template reference (16-sentence docs, >=8/16 rule, Table 63): cat4 measured N_max 0/0; core6 analytic 894 / 4,566.", ""]
    md += ["## Open-domain document attribution over 12 document clusters (X1, four translated languages)", ""]
    md += ["| Contract | units hits/n | 48-unit Wilson | 12-doc hits/n | 12-doc Wilson | cluster bootstrap 95% CI | per-language |",
           "|---|---|---|---|---|---|---|"]
    for c in ("cat4", "cat6", "core6"):
        r = od[c]
        md.append(f"| {c} | {r['units_hits']}/{r['units_n']} = {r['units_rate']} | {r['units_wilson']} | "
                  f"{r['docs_hits']}/{r['docs_n']} | {r['docs_wilson']} | {r['cluster_bootstrap_ci']} | "
                  + ", ".join(f"{k} {v['hits']}/{v['n']}" for k, v in r["per_language"].items()) + " |")
    md += ["", "Cluster bootstrap: 2,000 resamples of the 12 documents with replacement (seed 20261228); "
               "each resampled document contributes its 4 language units. It is degenerate at [1.0, 1.0] for cat4 "
               "because all 48 document-language units attribute. The 12-document Wilson lower bound (0.758) is the "
               "honest small-cluster uncertainty.", ""]
    outp.with_suffix(".md").write_text("\n".join(md), encoding="utf-8")
    print(json.dumps({"natural_cat4_core6": {m: {c: nat[m]["contracts"][c] for c in ("cat4", "core6")}
                                              for m in ("primary_exclude", "sensitivity_nomatch")},
                      "open_cat4": od["cat4"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
