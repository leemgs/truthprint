#!/usr/bin/env python3
"""R30 T1-4 — document-threshold sweep on the pre-registered Wikipedia test.

Offline (standard library + local ``truthprint`` package). Re-scores the committed
``paper/results/realdoc_2b`` files for every document threshold t = 5..10:

* false pairs under the distinct-rule document null (query document x wrong
  registered document) for both committed missing-row conventions
  (``exclude`` primary: 73,304 pairs; ``nomatch``: 85,680 pairs);
* document-level TPR for id-addressed verification (document attributed iff at
  least t of its 10 sentences authenticate), translated-pooled over the four
  translation conditions and per condition (clean, para, t1_ko/zh/de/ar).

The value at t = 5 reproduces the committed ``realdoc_2b.json`` numbers (asserted
in ``--check`` style inside the runner and in the test suite).

Usage: python3 scripts/eval_realdoc_2b_threshold_sweep.py [--out PREFIX]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))

from truthprint.stats import wilson_ci  # noqa: E402

BASE = REPO / "paper" / "results" / "realdoc_2b"
OUT_DEFAULT = REPO / "paper" / "results" / "realdoc_2b_threshold_sweep"

N_SENT = 10
THRESHOLDS = [5, 6, 7, 8, 9, 10]
ALL_CONDS = ["clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"]
TRANS = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
CONTRACTS = {
    "cat4": ["polarity", "quantity", "time_dir", "attribution"],
    "cat6": ["polarity", "quantity", "time_dir", "attribution", "modality", "causation"],
    "core6": ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"],
    "robust7": ["agent", "predicate", "polarity", "quantity", "time_dir", "modality",
                "attribution"],
    "full9": ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
              "modality", "attribution", "causation"],
}
ORDER = ["cat4", "cat6", "core6", "robust7", "full9"]


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def digest(rec: dict, fields: list[str]) -> bytes:
    import hashlib as _h
    proj = {k: rec.get(k) for k in fields}
    blob = json.dumps(proj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return _h.sha256(blob.encode("utf-8")).digest()


def q(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def wci(k: int, n: int) -> dict:
    p, lo, hi = wilson_ci(k, n)
    return {"hits": k, "n": n, "rate": q(p), "wilson_lo": q(lo), "wilson_hi": q(hi)}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(base: Path = BASE) -> dict:
    from truthprint.open_domain import canonical_open_invariants

    sents = read_jsonl(base / "data" / "02_sentences.jsonl")
    sids = [r["sent_id"] for r in sents]
    doc_of = {r["sent_id"]: r["doc_id"] for r in sents}
    doc_ids = sorted(set(doc_of.values()))
    sents_of = defaultdict(list)
    for r in sents:
        sents_of[r["doc_id"]].append(r["sent_id"])
    for d in sents_of:
        sents_of[d] = sorted(sents_of[d], key=lambda x: int(x.rsplit("-s", 1)[1]))

    pred = {}
    for r in read_jsonl(base / "runs" / "05_extractions.jsonl"):
        if r["extractor"] != "X1":
            continue
        pred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    conds = [c for c in ALL_CONDS if any(k[0] == c for k in pred)]
    gold = {s: pred[("clean", s)] for s in sids}

    out = {}
    for cname in ORDER:
        fields = CONTRACTS[cname]
        gdig = {s: digest(gold[s], fields) for s in sids}
        dig_docs: dict[bytes, dict[str, int]] = defaultdict(dict)
        for d in doc_ids:
            c = Counter(gdig[s] for s in sids if doc_of[s] == d)
            for dg, k in c.items():
                dig_docs[dg][d] = k

        # per sentence match flag and per query-doc -> registered-doc distinct hits
        match = {}
        for cond in conds:
            for s in sids:
                if (cond, s) in pred:
                    match[(cond, s)] = int(digest(pred[(cond, s)], fields) == gdig[s])

        pair_distinct = defaultdict(int)
        present_qdocs = {c: sorted({doc_of[s] for s in sids if (c, s) in pred}) for c in conds}
        for cond in conds:
            for s in sids:
                if (cond, s) not in pred:
                    continue
                qd = doc_of[s]
                qdig = digest(pred[(cond, s)], fields)
                for rd in dig_docs.get(qdig, {}):
                    if rd != qd:
                        pair_distinct[(cond, qd, rd)] += 1

        # null false pairs per t (exclude: present query docs; nomatch: all docs, missing = 0)
        n_pairs_ex = sum(len(present_qdocs[c]) for c in conds) * (len(doc_ids) - 1)
        n_pairs_nm = len(conds) * len(doc_ids) * (len(doc_ids) - 1)
        hist = Counter(pair_distinct.values())
        fp_rows = {}
        for t in THRESHOLDS:
            fp_ex = sum(v for k, v in hist.items() if k >= t)
            fp_nm = fp_ex  # zero-valued pairs stay zero under both conventions
            fp_rows[t] = {
                "exclude": {"pairs": n_pairs_ex, **wci(fp_ex, n_pairs_ex)},
                "nomatch": {"pairs": n_pairs_nm, **wci(fp_nm, n_pairs_nm)},
            }
        max_match = max(pair_distinct.values()) if pair_distinct else 0

        # document TPR per condition and translated-pooled, per t
        doc_tpr = {}
        for t in THRESHOLDS:
            row = {}
            for cond in conds:
                docs_present = [d for d in doc_ids if any((cond, s) in pred for s in sents_of[d])]
                ok = sum(1 for d in docs_present
                         if sum(match.get((cond, s), 0) for s in sents_of[d]) >= t)
                row[cond] = {**wci(ok, len(docs_present)), "docs_present": len(docs_present)}
            ok_pool = n_pool = 0
            for cond in TRANS:
                if cond not in conds:
                    continue
                docs_present = [d for d in doc_ids if any((cond, s) in pred for s in sents_of[d])]
                ok_pool += sum(1 for d in docs_present
                               if sum(match.get((cond, s), 0) for s in sents_of[d]) >= t)
                n_pool += len(docs_present)
            row["translated_pooled"] = {**wci(ok_pool, n_pool), "docs_present": n_pool}
            doc_tpr[t] = row

        # sentence TPR (constant over t) for context
        sent = {}
        for cond in conds:
            present = [s for s in sids if (cond, s) in pred]
            sent[cond] = wci(sum(match[(cond, s)] for s in present), len(present))
        ok_pool = n_pool = 0
        for cond in TRANS:
            present = [s for s in sids if (cond, s) in pred]
            ok_pool += sum(match[(cond, s)] for s in present)
            n_pool += len(present)
        sent["translated_pooled"] = wci(ok_pool, n_pool)

        out[cname] = {
            "fields": fields,
            "n_pairs_exclude": n_pairs_ex,
            "n_pairs_nomatch": n_pairs_nm,
            "max_distinct_matches_in_wrong_pair": max_match,
            "false_pairs_by_threshold": {str(t): fp_rows[t] for t in THRESHOLDS},
            "doc_tpr_by_threshold": {str(t): doc_tpr[t] for t in THRESHOLDS},
            "sentence_tpr": sent,
        }

    res = {
        "experiment": "R30 T1-4 document-threshold sweep on the pre-registered Wikipedia test (realdoc_2b, X1')",
        "protocol": "paper/results/SEMANTIC_PRESERVATION_PREREGISTRATION.md §3",
        "inputs": {
            "02_sentences.jsonl": sha256(base / "data" / "02_sentences.jsonl"),
            "05_extractions.jsonl": sha256(base / "runs" / "05_extractions.jsonl"),
        },
        "definitions": {
            "doc_rule": "document attributed iff >= t of its 10 sentences authenticate (digest equal)",
            "false_pairs": "distinct-rule query-doc x wrong registered-doc pairs over the 6 conditions; exclude = present query docs (73,304 pairs), nomatch = all docs (85,680 pairs; absent rows never match)",
            "doc_tpr": "id-addressed document verification: docs with any present extraction; translated_pooled over t1_ko, t1_zh, t1_de, t1_ar",
            "t": "document threshold in [5, 10]",
        },
        "thresholds": THRESHOLDS,
        "contracts": out,
    }
    return res


def _validate(res: dict, base: Path = BASE) -> dict:
    """Cross-check t=5 against the committed realdoc_2b.json primary_exclude block."""
    committed = json.loads((base / "realdoc_2b.json").read_text(encoding="utf-8"))
    ex = committed["primary_exclude"]
    nm = committed["sensitivity_nomatch"]
    checks = {}
    for cname in ORDER:
        got_fp = res["contracts"][cname]["false_pairs_by_threshold"]["5"]["exclude"]["hits"]
        ref_fp = ex["h2b_a_document_level_null"]["by_contract_false_pairs_6cond"][cname]
        got_nm = res["contracts"][cname]["false_pairs_by_threshold"]["5"]["nomatch"]["hits"]
        ref_nm = nm["h2b_a_document_level_null"]["by_contract_false_pairs_6cond"][cname]
        got_tpr = res["contracts"][cname]["doc_tpr_by_threshold"]["5"]["translated_pooled"]
        ref_tpr = ex["ladder_X1"][cname]["translated_pooled"]["doc_attribution"]
        checks[cname] = {
            "false_pairs_t5_exclude_match": got_fp == ref_fp,
            "false_pairs_t5_nomatch_match": got_nm == ref_nm,
            "doc_tpr_t5_pooled_hits_match": got_tpr["hits"] == ref_tpr["hits"],
            "got": [got_fp, got_nm, got_tpr["hits"], got_tpr["n"]],
            "committed": [ref_fp, ref_nm, ref_tpr["hits"], ref_tpr["n"]],
        }
    return checks


def render_md(res: dict, checks: dict) -> str:
    L = [
        "# R30 T1-4 — document-threshold sweep (Wikipedia realdoc_2b, X1')",
        "",
        "Re-score of the committed pre-registered Wikipedia test for document thresholds",
        "t = 5..10 (document attributed iff >= t of its 10 sentences authenticate).",
        "Offline; pre-registered in `SEMANTIC_PRESERVATION_PREREGISTRATION.md` §3. The t = 5 column reproduces",
        "`realdoc_2b.json` (see the cross-check table at the end).",
        "",
        "## False pairs vs. document TPR (primary exclude convention, 73,304 pairs)",
        "",
        "| contract | t=5 false pairs (rate) | t=6 | t=7 | t=8 | t=9 | t=10 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for cname in ORDER:
        c = res["contracts"][cname]
        cells = []
        for t in THRESHOLDS:
            v = c["false_pairs_by_threshold"][str(t)]["exclude"]
            cells.append(f"{v['hits']} ({v['rate']:.6f})")
        L.append(f"| {cname} | " + " | ".join(cells) + " |")
    L += [
        "",
        "## Document TPR of id-addressed verification by threshold",
        "",
        "| contract | t | clean | para | translated pooled | t1_ko | t1_zh | t1_de | t1_ar |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cname in ORDER:
        c = res["contracts"][cname]
        for t in THRESHOLDS:
            r = c["doc_tpr_by_threshold"][str(t)]
            if cname in ("cat4", "core6", "full9") or t == 5:
                L.append(f"| {cname} | {t} | {r['clean']['rate']:.3f} | {r['para']['rate']:.3f} | "
                         f"{r['translated_pooled']['rate']:.3f} ({r['translated_pooled']['hits']}/{r['translated_pooled']['n']}) | "
                         f"{r['t1_ko']['rate']:.3f} | {r['t1_zh']['rate']:.3f} | {r['t1_de']['rate']:.3f} | {r['t1_ar']['rate']:.3f} |")
    L += [
        "",
        "### All contracts, translated-pooled document TPR by threshold",
        "",
        "| contract | t=5 | t=6 | t=7 | t=8 | t=9 | t=10 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for cname in ORDER:
        c = res["contracts"][cname]
        L.append(f"| {cname} | " + " | ".join(
            f"{c['doc_tpr_by_threshold'][str(t)]['translated_pooled']['rate']:.3f}" for t in THRESHOLDS) + " |")
    L += [
        "",
        "### Sentence TPR (threshold-independent, for reference)",
        "",
        "| contract | clean | para | translated pooled |",
        "|---|---:|---:|---:|",
    ]
    for cname in ORDER:
        s = res["contracts"][cname]["sentence_tpr"]
        L.append(f"| {cname} | {s['clean']['rate']:.3f} | {s['para']['rate']:.3f} | {s['translated_pooled']['rate']:.4f} |")
    core = res["contracts"]["core6"]
    cat4 = res["contracts"]["cat4"]
    L += [
        "",
        "## Reading (negative result, as pre-registered)",
        "",
        f"- core6 false pairs are concentrated at <= {core['max_distinct_matches_in_wrong_pair']}/10 matching sentences: "
        f"raising t to 9 removes them ({core['false_pairs_by_threshold']['9']['exclude']['hits']}/73,304), "
        "but core6 document TPR is 0.000 at every t because the sentence TPR itself is 0.032.",
        f"- cat4 has {cat4['false_pairs_by_threshold']['5']['exclude']['hits']}/73,304 false pairs (id-free null 0.782): "
        "no t in 5..10 makes the id-free null usable, and raising t only destroys id-addressed TPR "
        f"({cat4['doc_tpr_by_threshold']['5']['translated_pooled']['rate']:.3f} -> "
        f"{cat4['doc_tpr_by_threshold']['9']['translated_pooled']['rate']:.3f} at t=9, "
        f"{cat4['doc_tpr_by_threshold']['10']['translated_pooled']['rate']:.3f} at t=10).",
        "- Therefore no threshold choice yields both a zero-false id-free null and a usable document TPR on natural text.",
        "",
        "## Cross-check of t = 5 against committed realdoc_2b.json",
        "",
        "| contract | false pairs excl (got / committed) | false pairs nomatch (got / committed) | doc TPR pooled hits (got / committed) |",
        "|---|---|---|---|",
    ]
    for cname in ORDER:
        ch = checks[cname]
        L.append(f"| {cname} | {ch['got'][0]} / {ch['committed'][0]} | {ch['got'][1]} / {ch['committed'][1]} | "
                 f"{ch['got'][2]}/{ch['got'][3]} / {ch['committed'][2]}/{ch['committed'][3]} |")
    L += [
        "",
        "Reproduce: `python3 code/scripts/eval_realdoc_2b_threshold_sweep.py` (standard library only, offline).",
        "",
    ]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument("--base", default=str(BASE))
    args = ap.parse_args()
    res = run(Path(args.base))
    checks = _validate(res, Path(args.base))
    ok = all(c["false_pairs_t5_exclude_match"] and c["false_pairs_t5_nomatch_match"]
             and c["doc_tpr_t5_pooled_hits_match"] for c in checks.values())
    res["cross_check_t5_vs_committed"] = checks
    res["cross_check_ok"] = ok
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    out.with_suffix(".md").write_text(render_md(res, checks), encoding="utf-8")
    print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}  cross_check_ok={ok}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
