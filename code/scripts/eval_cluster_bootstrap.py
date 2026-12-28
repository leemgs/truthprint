#!/usr/bin/env python3
"""Cluster-bootstrap re-tests and independent-document re-check (W6/W8).

Review W6 objects that (i) the matched-FPR comparison calibrated its threshold
and its TPR on 300 *bootstrap* documents that reuse the same 800 sentences
(not independent), and that the statistics elsewhere do not separate the
within-document dependence from i.i.d. resampling.  This script adds, fully
offline and from committed data only:

  1. ``bootstrap`` -- for the closed-domain contracts (cat4, cat6, core6,
     robust7, full9): per-condition and pooled document attribution at the 8/16
     rule with a **document-cluster bootstrap** 95% percentile CI (2,000
     resamples of the 50 documents), paired cluster-bootstrap CIs for the
     contract contrasts (cat4-core6, core6-robust7, core6-full9), and -- for
     sentence TPR -- the i.i.d. sentence bootstrap vs the document-cluster
     bootstrap (design effect).
  2. ``matched_fpr_independent`` -- an independent-document re-check of the
     typed (meaning-digest) arm of the matched-1%-FPR comparison: each of the
     50 real documents is used once (no sentence reuse), positives verify each
     translated sentence against its own registration, nulls verify document d
     against document (d+1)'s registrations.  Threshold at <=1% null (pooled
     over the 6 conditions = 300 independent null documents), TPR on the 50
     real documents with a document-cluster bootstrap CI, and the achieved
     null FPR at the committed thresholds of
     ``semantic_baselines_nllb800.json``.  The embedding-based arms
     (SemStamp/SimHash/MinHash) cannot be re-run without the optional
     ``model2vec`` backend; only the meaning-digest arm is re-checked here.

Usage:
    python3 scripts/eval_cluster_bootstrap.py --out ../paper/results/cluster_bootstrap
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint import multilingual as M  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
CLOSED = RESULTS / "realmt_b2"
SEM_BASE = RESULTS / "semantic_baselines_nllb800.json"
CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
_LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL_CONTRACTS = {"cat4": CAT4, "cat6": CAT6, "core6": CONTRACTS["core6"],
                 "robust7": CONTRACTS["robust7"], "full9": CONTRACTS["full9"]}
CONTRACT_ORDER = ("cat4", "cat6", "core6", "robust7", "full9")
SEED = 20261224
BOOT = 2000
DIGITS = 6
THRESHOLD = 0.5


def q(x: float) -> float:
    return round(float(x), DIGITS)


def _read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def wilson(successes: int, n: int):
    from truthprint.stats import wilson_ci
    p, lo, hi = wilson_ci(successes, n)
    return [q(p), q(lo), q(hi)]


def load_closed():
    facts, docs = {}, {}
    for row in _read_jsonl(CLOSED / "01_source_items.jsonl"):
        sids = []
        for f in row["facts"]:
            facts[f["sent_id"]] = {k: f[k] for k in FIELDS}
            sids.append(f["sent_id"])
        docs[row["doc_id"]] = sids
    texts = defaultdict(dict)
    for t in _read_jsonl(CLOSED / "02_transformations.jsonl"):
        tag = t["transform_id"].rsplit("-", 1)[1]
        if tag in _LANG and t["sent_id"] in facts:
            texts[tag][t["sent_id"]] = t["output_text"]
    ok, ext = {}, {}
    for cond in CONDS:
        lang = _LANG[cond]
        ok[cond], ext[cond] = {}, {}
        for sid, txt in texts[cond].items():
            got = extract_invariants(txt, lang)
            ext[cond][sid] = got
            ok[cond][sid] = {f: got.get(f) == facts[sid][f] for f in FIELDS}
    return facts, docs, texts, ok, ext


def flags_for(ok, fields):
    return {cond: {sid: all(d[f] for f in fields) for sid, d in ok[cond].items()} for cond in CONDS}


def doc_flags(flags, docs, threshold=THRESHOLD):
    out = {}
    for cond in CONDS:
        for doc, sids in docs.items():
            vals = [flags[cond][s] for s in sids]
            out[(doc, cond)] = (sum(vals) / len(vals)) >= threshold
    return out


def cluster_boot(values_by_doc, seed=SEED, resamples=BOOT):
    """values_by_doc: dict doc -> list of numbers; resample docs with replacement."""
    docs = sorted(values_by_doc)
    arr = [values_by_doc[d] for d in docs]
    nd = len(arr)
    point = sum(sum(v) for v in arr) / sum(len(v) for v in arr)
    rng = random.Random(seed)
    means = []
    for _ in range(resamples):
        tot = 0.0
        cnt = 0
        for _ in range(nd):
            v = arr[rng.randrange(nd)]
            tot += sum(v)
            cnt += len(v)
        means.append(tot / cnt)
    means.sort()
    return [q(point), q(means[int(0.025 * resamples)]), q(means[min(resamples - 1, int(0.975 * resamples))])]


def iid_boot(values, seed=SEED, resamples=BOOT):
    n = len(values)
    point = sum(values) / n
    rng = random.Random(seed)
    means = [sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples)]
    means.sort()
    return [q(point), q(means[int(0.025 * resamples)]), q(means[min(resamples - 1, int(0.975 * resamples))])]


def run_bootstrap(facts, docs, ok):
    out = {"document_attribution": {}, "sentence_tpr": {}, "paired_contrasts": {}}
    flags = {c: flags_for(ok, ALL_CONTRACTS[c]) for c in CONTRACT_ORDER}
    for c in CONTRACT_ORDER:
        per = doc_flags(flags[c], docs)
        by_doc = defaultdict(list)
        for (d, cond), v in per.items():
            by_doc[d].append(1.0 if v else 0.0)
        pooled = cluster_boot(by_doc, seed=SEED)
        cond_out = {}
        for cond in CONDS:
            by_doc_c = defaultdict(list)
            for (d, k), v in per.items():
                if k == cond:
                    by_doc_c[d].append(1.0 if v else 0.0)
            cond_out[cond] = cluster_boot(by_doc_c, seed=SEED)
        out["document_attribution"][c] = {"threshold": THRESHOLD, "pooled": pooled,
                                          "per_condition": cond_out}
        # sentence TPR: cluster vs i.i.d.
        sflat = [1.0 if flags[c][cond][sid] else 0.0 for cond in CONDS for sid in flags[c][cond]]
        n_ok = int(sum(sflat))
        by_doc_s = defaultdict(list)
        for cond in CONDS:
            for d, sids in docs.items():
                by_doc_s[d].extend(1.0 if flags[c][cond][sid] else 0.0 for sid in sids)
        cb = cluster_boot(by_doc_s, seed=SEED)
        ib = iid_boot(sflat, seed=SEED)
        se_cb = (cb[2] - cb[1]) / (2 * 1.959963985)
        se_ib = (ib[2] - ib[1]) / (2 * 1.959963985)
        out["sentence_tpr"][c] = {
            "pooled": q(n_ok / len(sflat)), "n": len(sflat), "wilson": wilson(n_ok, len(sflat)),
            "cluster_bootstrap_ci": cb, "iid_bootstrap_ci": ib,
            "design_effect_var_ratio": q((se_cb / se_ib) ** 2) if se_ib > 0 else None,
        }
    # paired contrasts (paired by document): document attribution difference and
    # sentence TPR difference with a document-cluster bootstrap
    for a, b in (("cat4", "core6"), ("core6", "robust7"), ("core6", "full9"), ("cat4", "full9")):
        pa, pb = doc_flags(flags[a], docs), doc_flags(flags[b], docs)
        by_doc_d = defaultdict(list)
        for k in pa:
            by_doc_d[k[0]].append((1.0 if pa[k] else 0.0) - (1.0 if pb[k] else 0.0))
        docs_sorted = sorted(by_doc_d)
        arr = [by_doc_d[d] for d in docs_sorted]
        point = sum(sum(v) for v in arr) / sum(len(v) for v in arr)
        rng = random.Random(SEED + 17)
        means = []
        nd = len(arr)
        for _ in range(BOOT):
            tot, cnt = 0.0, 0
            for _ in range(nd):
                v = arr[rng.randrange(nd)]
                tot += sum(v)
                cnt += len(v)
            means.append(tot / cnt)
        means.sort()
        # sentence-level paired difference, cluster bootstrap over docs
        by_doc_s = defaultdict(list)
        for cond in CONDS:
            for d, sids in docs.items():
                by_doc_s[d].extend((1.0 if flags[a][cond][sid] else 0.0) -
                                   (1.0 if flags[b][cond][sid] else 0.0) for sid in sids)
        arr_s = [by_doc_s[d] for d in sorted(by_doc_s)]
        point_s = sum(sum(v) for v in arr_s) / sum(len(v) for v in arr_s)
        means_s = []
        for _ in range(BOOT):
            tot, cnt = 0.0, 0
            for _ in range(nd):
                v = arr_s[rng.randrange(nd)]
                tot += sum(v)
                cnt += len(v)
            means_s.append(tot / cnt)
        means_s.sort()
        out["paired_contrasts"][f"{a}_minus_{b}"] = {
            "doc_attribution_delta": [q(point), q(means[int(0.025 * BOOT)]), q(means[int(0.975 * BOOT)])],
            "sentence_tpr_delta": [q(point_s), q(means_s[int(0.025 * BOOT)]), q(means_s[int(0.975 * BOOT)])],
        }
    return out


def run_matched_fpr_independent(facts, docs, ok, ext):
    """Independent-document re-check of the typed (meaning-digest) arm."""
    core = CONTRACTS["core6"]
    flags = flags_for(ok, core)
    doc_ids = sorted(docs)
    # committed thresholds of the 300-bootstrap-doc calibration
    sem = json.loads(SEM_BASE.read_text(encoding="utf-8"))
    committed_thr = {c: sem["conditions"][c]["meaning-digest"]["threshold"] for c in CONDS if c in sem["conditions"]}
    pos_scores = {c: {} for c in CONDS}
    null_scores = {c: {} for c in CONDS}
    for i, d in enumerate(doc_ids):
        d2 = doc_ids[(i + 1) % len(doc_ids)]
        for cond in CONDS:
            sids = docs[d]
            sids2 = docs[d2]
            pos_scores[cond][d] = sum(1 for s in sids if flags[cond][s]) / len(sids)
            # null: document d's translated sentences vs the next document's registration
            p = 0
            for s, s2 in zip(sids, sids2):
                # a sentence authenticates against the other registration if its
                # re-extracted core6 record equals the other sentence's gold
                if all(ext[cond][s].get(f) == facts[s2][f] for f in core):
                    p += 1
            null_scores[cond][d] = p / len(sids)
    all_null = [v for c in CONDS for v in null_scores[c].values()]
    # threshold at <= 1% over the pooled 300 independent null documents, same
    # convention as eval_semantic_baselines.threshold_at_fpr: allow up to
    # k = int(0.01 * n) null docs at or above the cut; when that rank is tied
    # the cut sits just above the tied value (so a tied null score does not read
    # as a false positive).
    k = int(0.01 * len(all_null))
    xs = sorted(all_null, reverse=True)
    if k <= 0:
        thr_pooled = xs[0] + 1e-9
    elif xs[k - 1] == xs[k]:
        thr_pooled = xs[k - 1] + 1e-12
    else:
        thr_pooled = (xs[k - 1] + xs[k]) / 2.0
    res = {"null_docs_total": len(all_null),
           "null_score_histogram": {str(round(v, 4)): all_null.count(v) for v in sorted(set(all_null))},
           "pooled_threshold_at_1pct": q(thr_pooled),
           "pooled_threshold_raw": thr_pooled,
           "null_share_at_one_match": q(sum(1 for v in all_null if v >= 0.0625) / len(all_null)),
           "expected_doc_any_match_from_floor": q(1.0 - (1.0 - 0.005150187735) ** 16),
           "per_condition": {}, "pooled": {}}
    for cond in CONDS:
        nulls = list(null_scores[cond].values())
        poss = [pos_scores[cond][d] for d in doc_ids]
        tp = sum(1 for v in poss if v >= thr_pooled)
        fp_pooled_thr = sum(1 for v in nulls if v >= thr_pooled)
        thr_c = committed_thr.get(cond)
        thr_c_eff = (thr_c + 1e-12) if thr_c is not None and thr_c in (0.0625, 0.0938, 0.125) else thr_c
        tp_c = sum(1 for v in poss if v >= thr_c_eff) if thr_c is not None else None
        fp_c = sum(1 for v in nulls if v >= thr_c_eff) if thr_c is not None else None
        by_doc = {d: [1.0 if pos_scores[cond][d] >= thr_pooled else 0.0] for d in doc_ids}
        res["per_condition"][cond] = {
            "n_docs": len(doc_ids),
            "tpr_at_pooled_threshold": q(tp / len(doc_ids)), "tp": tp,
            "wilson": wilson(tp, len(doc_ids)),
            "cluster_boot_ci": cluster_boot(by_doc, seed=SEED + 3),
            "null_fp_at_pooled_threshold": {"fp": fp_pooled_thr, "n": len(nulls)},
            "committed_threshold": thr_c,
            "tpr_at_committed_threshold": q(tp_c / len(doc_ids)) if tp_c is not None else None,
            "null_fp_at_committed_threshold": {"fp": fp_c, "n": len(nulls)} if fp_c is not None else None,
            "mean_pos_score": q(sum(poss) / len(poss)), "mean_null_score": q(sum(nulls) / len(nulls)),
        }
    # pooled over conditions (300 positive doc-conditions, 300 null doc-conditions)
    all_pos = [(cond, d, pos_scores[cond][d]) for cond in CONDS for d in doc_ids]
    tp = sum(1 for c, d, v in all_pos if v >= thr_pooled)
    by_doc = defaultdict(list)
    for c, d, v in all_pos:
        by_doc[d].append(1.0 if v >= thr_pooled else 0.0)
    res["pooled"] = {
        "tpr_at_pooled_threshold": q(tp / len(all_pos)), "tp": tp, "n": len(all_pos),
        "wilson": wilson(tp, len(all_pos)),
        "cluster_boot_ci": cluster_boot(by_doc, seed=SEED + 5),
        "null_fp": {"fp": sum(1 for v in all_null if v >= thr_pooled), "n": len(all_null)},
    }
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "cluster_bootstrap"))
    args = ap.parse_args()
    facts, docs, texts, ok, ext = load_closed()
    out = {
        "config": {"seed": SEED, "bootstrap_resamples": BOOT, "threshold": THRESHOLD,
                   "conditions": list(CONDS), "n_docs": len(docs), "n_sentences": len(facts),
                   "closed_run": "paper/results/realmt_b2",
                   "note": ("document-cluster bootstrap resamples the 50 documents (sentences within "
                            "a document are not independent); i.i.d. bootstrap resamples the 4,800 "
                            "sentence-condition items directly")},
        "bootstrap": run_bootstrap(facts, docs, ok),
        "matched_fpr_independent": run_matched_fpr_independent(facts, docs, ok, ext),
    }
    outp = Path(args.out)
    outp.with_suffix(".json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    b = out["bootstrap"]
    for c in CONTRACT_ORDER:
        da = b["document_attribution"][c]
        print(f"{c:7s} doc pooled {da['pooled']} | sent TPR {b['sentence_tpr'][c]['pooled']} "
              f"cluster {b['sentence_tpr'][c]['cluster_bootstrap_ci']} iid {b['sentence_tpr'][c]['iid_bootstrap_ci']} "
              f"D={b['sentence_tpr'][c]['design_effect_var_ratio']}")
    for k, v in b["paired_contrasts"].items():
        print("contrast", k, v)
    m = out["matched_fpr_independent"]
    print("matched independent pooled:", m["pooled"], "thr", m["pooled_threshold_at_1pct"])
    for c in CONDS:
        pc = m["per_condition"][c]
        print(c, pc["tpr_at_pooled_threshold"], pc["tpr_at_committed_threshold"], pc["null_fp_at_committed_threshold"], pc["committed_threshold"], "boot", pc["cluster_boot_ci"])
    print("null hist:", m["null_score_histogram"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
