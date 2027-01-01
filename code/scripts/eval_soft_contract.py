#!/usr/bin/env python3
"""Soft (partial-credit) contract matching on committed extractions.

Post-hoc exploratory analysis fixed in docs/loop_20270101_iter3_protocol.md
before execution. Exact contract matching accepts a sentence only when all m
contract fields agree; this script sweeps the relaxation "accept iff at least
k of m fields agree" (k = m, m-1, m-2) on two committed extraction sets and
reports the full (sentence TPR, unrelated-pair FPR, document TPR,
wrong-document false-pair rate) frontier. No new model calls, no new labels:
gold is the declared spec (neural closed-domain) or the clean-condition
extracted record (Wikipedia), exactly as in the paper. The full frontier is
reported; no threshold is selected on the evaluated split, and a split-half
check tests whether a 1% sentence-FPR budget transfers across document halves.

Usage:
    python3 scripts/eval_soft_contract.py --out ../paper/results
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.neural_parser import normalize_fields  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL = {"cat4": CAT4, "cat6": CAT6, "core6": CONTRACTS["core6"],
       "robust7": CONTRACTS["robust7"], "full9": CONTRACTS["full9"]}
SEED = 20270101
N_PAIR_SAMPLE = 200_000


def _match(a, b) -> bool:
    if a is None or b is None:
        return a == b
    return str(a).strip().lower() == str(b).strip().lower()


def agree(pred: dict, gold: dict, fields: list[str]) -> int:
    return sum(1 for f in fields if _match(pred.get(f), gold.get(f)))


def _ci(k: int, n: int):
    if n == 0:
        return [0.0, 0.0, 0.0]
    p, lo, hi = wilson_ci(k, n)
    return [round(p, 6), round(lo, 6), round(hi, 6)]


def frontier(units, doc_min_frac=0.5):
    """units: list of dicts with doc, gold(list per sent), pred(list per sent).

    Returns per contract/k: sentence TPR, sampled unrelated sentence FPR,
    document TPR, wrong-document false-pair rate (document rule applied to
    sentence agreements against every other document's gold, position-wise
    by sentence index within the document, truncated to the shorter length).
    """
    rng = random.Random(SEED)
    # flat sentence pool for unrelated sampling: (doc, pred, gold)
    pool = []
    for u in units:
        for g, p in zip(u["gold"], u["pred"]):
            pool.append((u["doc"], p, g))
    pairs = []
    while len(pairs) < N_PAIR_SAMPLE:
        i, j = rng.randrange(len(pool)), rng.randrange(len(pool))
        if pool[i][0] != pool[j][0]:
            pairs.append((pool[i][1], pool[j][2]))  # pred of i vs gold of j

    out = {}
    for cname, fields in ALL.items():
        m = len(fields)
        own = [agree(p, g, fields) for u in units for g, p in zip(u["gold"], u["pred"])]
        null = [agree(p, g, fields) for p, g in pairs]
        # document-level: own units and wrong-document pairs (id-free
        # any-record convention), via an agreement matrix over all records.
        doc_own = [[agree(p, g, fields) for g, p in zip(u["gold"], u["pred"])]
                   for u in units]
        preds = [p for u in units for p in u["pred"]]
        golds = [g for u in units for g in u["gold"]]
        unit_pred_idx, unit_gold_idx, off = [], [], 0
        for u in units:
            unit_pred_idx.append(list(range(off, off + len(u["pred"]))))
            unit_gold_idx.append(list(range(off, off + len(u["gold"]))))
            off += len(u["pred"])
        # encode field values as integer codes, agreement matrix in chunks
        import numpy as np
        def encode(records):
            cols = []
            for f in fields:
                vals = {}
                col = []
                for r in records:
                    v = str(r.get(f)).strip().lower()
                    col.append(vals.setdefault(v, len(vals)))
                cols.append(col)
            return np.array(cols, dtype=np.int32).T  # n x m
        # shared codebook: encode preds+golds together
        both = encode(preds + golds)
        P, G = both[:len(preds)], both[len(preds):]
        A = np.zeros((len(preds), len(golds)), dtype=np.int8)
        for s in range(0, len(preds), 512):
            A[s:s + 512] = (P[s:s + 512, None, :] == G[None, :, :]).sum(axis=2)
        doc_null, doc_null_idaddr = [], []
        for ai, a in enumerate(units):
            pa = unit_pred_idx[ai]
            for bi, b in enumerate(units):
                if a["doc"] == b["doc"]:
                    continue
                doc_null.append(A[np.ix_(pa, unit_gold_idx[bi])].max(axis=1).tolist())
                n = min(len(a["pred"]), len(b["gold"]))
                doc_null_idaddr.append(
                    A[pa[:n], unit_gold_idx[bi][:n]].tolist())
        rows = {}
        for k in (m, m - 1, m - 2):
            if k < 1:
                continue
            tpr_k = sum(1 for a in own if a >= k)
            fpr_k = sum(1 for a in null if a >= k)
            d_tpr = sum(1 for s in doc_own
                        if sum(1 for a in s if a >= k) >= doc_min_frac * len(s))
            d_fpr = sum(1 for s in doc_null
                        if sum(1 for a in s if a >= k) >= doc_min_frac * len(s))
            d_fpr_id = sum(1 for s in doc_null_idaddr
                           if sum(1 for a in s if a >= k) >= doc_min_frac * len(s))
            rows[f"k={k}"] = {
                "sentence_tpr": _ci(tpr_k, len(own)), "sentence_tpr_kn": [tpr_k, len(own)],
                "sentence_fpr_unrelated_sampled": _ci(fpr_k, len(null)),
                "sentence_fpr_kn": [fpr_k, len(null)],
                "doc_tpr": _ci(d_tpr, len(doc_own)), "doc_tpr_kn": [d_tpr, len(doc_own)],
                "doc_false_pair_rate": _ci(d_fpr, len(doc_null)),
                "doc_false_pair_kn": [d_fpr, len(doc_null)],
                "doc_false_accept_id_addressed_wrong_entry": _ci(d_fpr_id, len(doc_null_idaddr)),
                "doc_false_accept_id_addressed_kn": [d_fpr_id, len(doc_null_idaddr)],
                "usable_doc_tpr>=0.5_and_false_pair<=0.01": bool(
                    len(doc_own) and d_tpr / len(doc_own) >= 0.5
                    and len(doc_null) and d_fpr / len(doc_null) <= 0.01),
            }
        out[cname] = {"m_fields": m, "fields": fields, "thresholds": rows}
    return out


def split_half(units):
    """Does the loosest k meeting a 1% sentence-FPR budget on one document
    half also meet it on the other half? Both directions, per contract."""
    docs = sorted({u["doc"] for u in units})
    half = {d: i % 2 for i, d in enumerate(docs)}
    rng = random.Random(SEED + 1)
    pools = {0: [], 1: []}
    for u in units:
        for g, p in zip(u["gold"], u["pred"]):
            pools[half[u["doc"]]].append((u["doc"], p, g))
    res = {}
    for cname, fields in ALL.items():
        m = len(fields)
        fprs = {}
        for h in (0, 1):
            pool = pools[h]
            pairs = []
            while len(pairs) < 50_000:
                i, j = rng.randrange(len(pool)), rng.randrange(len(pool))
                if pool[i][0] != pool[j][0]:
                    pairs.append((pool[i][1], pool[j][2]))
            null = [agree(p, g, fields) for p, g in pairs]
            fprs[h] = {k: sum(1 for a in null if a >= k) / len(null)
                       for k in (m, m - 1, m - 2) if k >= 1}
        entry = {}
        for src, dst in ((0, 1), (1, 0)):
            ok = [k for k in sorted(fprs[src]) if fprs[src][k] <= 0.01]
            chosen = min(ok) if ok else None
            entry[f"half{src}->half{dst}"] = {
                "chosen_k_at_1pct_budget": chosen,
                "fpr_on_source_half": None if chosen is None else round(fprs[src][chosen], 6),
                "fpr_on_other_half": None if chosen is None else round(fprs[dst][chosen], 6),
                "budget_transfers": None if chosen is None else bool(fprs[dst][chosen] <= 0.01),
            }
        res[cname] = entry
    return res


def neural_units(path: Path):
    records = json.loads(path.read_text())
    by = defaultdict(list)
    for r in records:
        by[(r["doc_id"], r["condition"])].append(r)
    units = []
    for (doc, cond), rows in sorted(by.items()):
        rows.sort(key=lambda r: r["sent_id"])
        units.append({"doc": doc, "unit": f"{doc}-{cond}",
                      "gold": [normalize_fields(r["gold"]) for r in rows],
                      "pred": [normalize_fields(r["pred"]) for r in rows]})
    return units


def wiki_units(path: Path):
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r["extractor"] == "X1"]
    clean = {r["sent_id"]: r["pred"] for r in rows if r["condition"] == "clean"}
    by = defaultdict(list)
    for r in rows:
        if r["condition"] == "clean" or r["sent_id"] not in clean:
            continue
        doc = r["sent_id"].split("-")[0]
        by[(doc, r["condition"])].append(r)
    units = []
    for (doc, cond), rs in sorted(by.items()):
        rs.sort(key=lambda r: r["sent_id"])
        units.append({"doc": doc, "unit": f"{doc}-{cond}",
                      "gold": [clean[r["sent_id"]] for r in rs],
                      "pred": [r["pred"] for r in rs]})
    return units


def edited_tamper_soft(root: Path):
    """Soft false-accept on committed edited translations (frozen lexicon)."""
    from truthprint.multilingual import extract_invariants
    lang = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
    def read_jsonl(path):
        return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    orig, edited_field = {}, {}
    for r in read_jsonl(root / "paper/results/realmt_b2/01_source_items.jsonl"):
        for f in r["facts"]:
            orig[f["sent_id"]] = {k: v for k, v in f.items() if k != "sent_id"}
    for r in read_jsonl(root / "paper/results/edited_tamper/01_edited_items.jsonl"):
        edited_field.update(r.get("edited_field", {}))
    rows = []
    for tr in read_jsonl(root / "paper/results/edited_tamper/02_transformations.jsonl"):
        obs = extract_invariants(tr["output_text"],
                                 lang[tr["transform_id"].rsplit("-", 1)[1]])
        rows.append((tr["sent_id"], edited_field.get(tr["sent_id"]), obs))
    out = {}
    for cname, fields in ALL.items():
        m = len(fields)
        in_rows = [(sid, obs) for sid, ef, obs in rows if ef in fields]
        entry = {}
        for k in (m, m - 1, m - 2):
            if k < 1:
                continue
            acc = sum(1 for sid, obs in in_rows if agree(obs, orig[sid], fields) >= k)
            entry[f"k={k}"] = {"false_accept_in_contract_edit": _ci(acc, len(in_rows)),
                               "kn": [acc, len(in_rows)]}
        out[cname] = entry
    return {"n_translations": len(rows), "contracts": out}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../paper/results")
    args = ap.parse_args()
    root = Path(__file__).resolve().parent.parent.parent
    neural = neural_units(root / "paper/results/neural_closed_qwen3_06b/extractions.json")
    wiki = wiki_units(root / "paper/results/realdoc_2b/runs/05_extractions.jsonl")
    result = {
        "analysis": "soft (k-of-m field agreement) contract matching; post-hoc exploratory, "
                    "protocol docs/loop_20270101_iter3_protocol.md",
        "seed": SEED, "unrelated_pair_sample": N_PAIR_SAMPLE,
        "neural_closed_qwen3_06b": {
            "n_units": len(neural),
            "frontier": frontier(neural), "split_half_1pct": split_half(neural)},
        "wikipedia_realdoc_x1": {
            "n_units": len(wiki),
            "frontier": frontier(wiki), "split_half_1pct": split_half(wiki)},
        "lexicon_edited_tamper_soft": edited_tamper_soft(root),
    }
    out = Path(args.out)
    (out / "soft_contract.json").write_text(json.dumps(result, indent=1) + "\n")

    lines = ["# Soft (k-of-m) contract matching on committed extractions", "",
             "Post-hoc exploratory frontier (protocol: `docs/loop_20270101_iter3_protocol.md`).",
             "Exact matching is k=m. Sentence FPR is over a seeded sample of "
             f"{N_PAIR_SAMPLE:,} cross-document pred-vs-gold pairs (seed {SEED});",
             "document false-pair rate applies the majority rule under the paper id-free",
             "convention (a sentence matches a wrong entry if it agrees with any of its records).",
             "Usable = doc TPR >= 0.5 and false-pair rate <= 0.01.", ""]
    for corpus, label in (("neural_closed_qwen3_06b", "Neural closed-domain (Qwen3-0.6B, 4,800 translations, >=8/16)"),
                          ("wikipedia_realdoc_x1", "Wikipedia natural text (X1 Qwen2.5-3B, transformed vs clean-record gold, >=5/10)")):
        lines += [f"## {label}", "",
                  "| contract | k | sent TPR | sent FPR (unrelated) | doc TPR | doc false-pair (id-free) | doc false-accept (id-addressed wrong entry) | usable id-free |",
                  "|---|---|---|---|---|---|---|---|"]
        for cname, c in result[corpus]["frontier"].items():
            for k, r in c["thresholds"].items():
                lines.append(
                    f"| {cname} (m={c['m_fields']}) | {k} | {r['sentence_tpr'][0]:.4f} "
                    f"({r['sentence_tpr_kn'][0]}/{r['sentence_tpr_kn'][1]}) | "
                    f"{r['sentence_fpr_unrelated_sampled'][0]:.4f} | {r['doc_tpr'][0]:.4f} "
                    f"({r['doc_tpr_kn'][0]}/{r['doc_tpr_kn'][1]}) | "
                    f"{r['doc_false_pair_rate'][0]:.4f} "
                    f"({r['doc_false_pair_kn'][0]}/{r['doc_false_pair_kn'][1]}) | "
                    f"{r['doc_false_accept_id_addressed_wrong_entry'][0]:.4f} "
                    f"({r['doc_false_accept_id_addressed_kn'][0]}/{r['doc_false_accept_id_addressed_kn'][1]}) | "
                    f"{'YES' if r['usable_doc_tpr>=0.5_and_false_pair<=0.01'] else 'no'} |")
        lines += ["", "Split-half 1% sentence-FPR budget transfer:", ""]
        for cname, e in result[corpus]["split_half_1pct"].items():
            for direction, v in e.items():
                lines.append(f"- {cname} {direction}: chosen k={v['chosen_k_at_1pct_budget']}, "
                             f"FPR source={v['fpr_on_source_half']}, other={v['fpr_on_other_half']}, "
                             f"transfers={v['budget_transfers']}")
        lines.append("")
    lines += ["## Lexicon edited-tamper soft false-accept (in-contract single-field edits)", "",
              "| contract | k | false-accept |", "|---|---|---|"]
    for cname, entry in result["lexicon_edited_tamper_soft"]["contracts"].items():
        for k, r in entry.items():
            lines.append(f"| {cname} | {k} | {r['false_accept_in_contract_edit'][0]:.4f} "
                         f"({r['kn'][0]}/{r['kn'][1]}) |")
    lines.append("")
    lines.append("Reproduce: `python3 code/scripts/eval_soft_contract.py --out paper/results` "
                 "(standard library + repo package, offline).")
    (out / "soft_contract.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
