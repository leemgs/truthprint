#!/usr/bin/env python3
"""Deterministic robust-hash baselines on the same-text, same-generator runs.

The paper's matched-FPR robust-hash family (SimHash / MinHash / exact hash) was
measured on the closed-domain template corpus (real NLLB) with a neural
sentence encoder.  The token-watermark controls (KGW / Unigram / SynthID-Text)
were measured on LLM-written text from Qwen2.5-0.5B/3B/7B and Mistral-7B
(``same_text_*``).  This script runs the robust-hash family, with local
deterministic code only (no model, no network), on the committed same-text
runs of the two 7B generators (Qwen2.5-7B-Instruct and
Mistral-7B-Instruct-v0.3), variant ``none`` (unwatermarked = the Truthprint
arm): register a fingerprint of each clean generated sentence, verify every
NLLB translation of it.

Methods (sentence score in [0,1]):
  * ``meaning-digest``    -- typed core6 contract: 1 iff the frozen Stage-2
                             extractor reads the gold core6 record (the paper's
                             same-text Truthprint protocol; reproduced here);
  * ``SimHash-token``     -- 64-bit SimHash over lowercase word unigrams +
                             bigrams, score = 1 - Hamming/64 (no embedding);
  * ``MinHash-char3``     -- 64-permutation MinHash over character 3-shingles
                             (``truthprint.robusthash.minhash_signature``),
                             score = signature agreement;
  * ``lexical-coverage``  -- directional source-token coverage
                             (``truthprint.retrieval.source_coverage``), the
                             deterministic NLI proxy;
  * ``exact-hash``        -- SHA-256 of the normalized surface
                             (``truthprint.robusthash.sha256_hex``).

Protocol (matched false-positive rate, per-sentence): each method's sentence
threshold is the 1% quantile of the null sentence scores (clean registration
of item b verified against a different item's translation; the same 300 x 16
draw protocol as ``eval_semantic_baselines.py``).  A document is attributed
when at least half of its 16 sentences verify -- the paper's document rule.
Reports sentence TPR, document attribution on the 50 real documents (Wilson
95% CI), and id-free document false attribution over all 50 x 49 document
pairs per condition.  Tamper rejection: 200 single-field meaning-altering edits
of challenge minimal pairs (English template strings; the same-text corpus has
no generated single-field edits) scored against the pooled sentence threshold.

Usage:
    python3 scripts/eval_same_text_deterministic_baselines.py \
        --results ../paper/results --out ../paper/results/same_text_deterministic_baselines
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402
from truthprint.retrieval import source_coverage  # noqa: E402
from truthprint.robusthash import (minhash_signature, minhash_similarity,  # noqa: E402
                                   sha256_hex)
from truthprint.stats import wilson_ci  # noqa: E402

CORE6 = CONTRACTS["core6"]
CONDS = ("ko", "ar", "de", "zh", "hi")
METHODS = ("meaning-digest", "SimHash-token", "MinHash-char3",
           "lexical-coverage", "exact-hash")
GENERATORS = (("qwen7b", "same_text_qwen7b", "Qwen/Qwen2.5-7B-Instruct"),
              ("mistral7b", "same_text_mistral7b", "mistralai/Mistral-7B-Instruct-v0.3"))


def _read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def record(inv: dict) -> tuple:
    return tuple(inv.get(f) for f in CORE6)


# --------------------------------------------------------------------------- #
# Deterministic fingerprints
# --------------------------------------------------------------------------- #
def token_simhash(text: str, bits: int = 64) -> int:
    """64-bit SimHash over lowercase word unigrams + bigrams (pure Python)."""
    toks = [t for t in "".join(c if c.isalnum() else " " for c in text.lower()).split() if t]
    feats = toks + [f"{a} {b}" for a, b in zip(toks, toks[1:])]
    v = [0] * bits
    for f in feats:
        h = int.from_bytes(hashlib.blake2b(f.encode("utf-8"), digest_size=8).digest(), "big")
        for i in range(bits):
            v[i] += 1 if (h >> i) & 1 else -1
    out = 0
    for i in range(bits):
        if v[i] >= 0:
            out |= (1 << i)
    return out


def hamming64(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def clean_features(text: str) -> dict:
    return {"sha": sha256_hex(text), "mh": minhash_signature(text),
            "sh": token_simhash(text), "text": text}


def sentence_scores(reg: dict, obs: dict, gold_rec: tuple, obs_rec: tuple) -> dict:
    return {
        "meaning-digest": float(obs_rec == gold_rec),
        "SimHash-token": 1.0 - hamming64(reg["sh"], obs["sh"]) / 64.0,
        "MinHash-char3": minhash_similarity(reg["mh"], obs["mh"]),
        "lexical-coverage": source_coverage(reg["text"], obs["text"]),
        "exact-hash": float(reg["sha"] == obs["sha"]),
    }


def threshold_at_fpr(null_scores: list[float], fpr: float) -> float:
    """Smallest threshold t such that P(null >= t) <= fpr."""
    xs = sorted(null_scores, reverse=True)
    n = len(xs)
    if n == 0:
        return 1.0
    k = int(fpr * n)
    if k <= 0:
        return xs[0] + 1e-9
    if k >= n:
        return 0.0
    return xs[k - 1] + 1e-12 if xs[k - 1] == xs[k] else (xs[k - 1] + xs[k]) / 2.0


def evaluate_run(results: Path, subdir: str, gen_name: str, docs: int = 300,
                 doc_len: int = 16, fpr: float = 0.01, seed: int = 20270101,
                 tamper_n: int = 200) -> dict:
    work = results / subdir
    gold = {}
    doc_sids = defaultdict(list)
    for r in _read_jsonl(results / "realmt_b2" / "01_source_items.jsonl"):
        for f in r["facts"]:
            gold[f["sent_id"]] = record({k: f[k] for k in CORE6})
            doc_sids[r["doc_id"]].append(f["sent_id"])
    gens = _read_jsonl(work / "generations.jsonl")
    trans = _read_jsonl(work / "translations.jsonl")
    clean_text = {g["sent_id"]: g["text"] for g in gens if g.get("variant") == "none"}
    valid = {g["sent_id"]: g.get("valid", True) for g in gens if g.get("variant") == "none"}
    obs_text = {(t["condition"], t["sent_id"]): t["text"] for t in trans
                if t.get("variant") == "none"}
    ids = sorted(sid for sid in clean_text if sid in gold)
    valid_ids = [sid for sid in ids if valid.get(sid, True)]
    feats = {sid: clean_features(clean_text[sid]) for sid in ids}
    obs_feats, obs_recs = {}, {}
    for cond in CONDS:
        for sid in ids:
            obs_feats[(cond, sid)] = clean_features(obs_text[(cond, sid)])
            obs_recs[(cond, sid)] = record(extract_invariants(obs_text[(cond, sid)], cond))

    docs_list = [sorted(s) for s in doc_sids.values()]
    out = {"generator": gen_name, "run": subdir, "docs": docs, "doc_len": doc_len,
           "fpr": fpr, "seed": seed, "n_items": len(ids),
           "n_valid": len(valid_ids), "n_docs": len(docs_list), "conditions": {}}
    null_sentence_pool = {m: [] for m in METHODS}

    for cond in CONDS:
        rng = random.Random(seed)
        null_scores = {m: [] for m in METHODS}
        cache: dict[tuple[str, str], dict] = {}
        for _ in range(docs):
            for _ in range(doc_len):
                b = rng.choice(valid_ids)
                other = rng.choice([x for x in valid_ids if x != b])
                key = (b, other)
                sc = cache.get(key)
                if sc is None:
                    sc = sentence_scores(feats[b], obs_feats[(cond, other)],
                                         gold[b], obs_recs[(cond, other)])
                    cache[key] = sc
                for m in METHODS:
                    null_scores[m].append(sc[m])
                    null_sentence_pool[m].append(sc[m])
        thr = {m: threshold_at_fpr(null_scores[m], fpr) for m in METHODS}
        own = {b: sentence_scores(feats[b], obs_feats[(cond, b)], gold[b],
                                  obs_recs[(cond, b)]) for b in valid_ids}
        # id-free document rule (the committed same-text Truthprint protocol):
        # a translated sentence verifies doc d if it verifies against >=1 of
        # d's 16 registered clean sentences; doc d is attributed when >= half
        # of the 16 query sentences verify.
        reg_docs = [[feats[j] for j in d] for d in docs_list]
        reg_gold = [[gold[j] for j in d] for d in docs_list]
        att = {m: 0 for m in METHODS}
        false_pairs = {m: 0 for m in METHODS}
        pairs = 0
        for i, d in enumerate(docs_list):
            o_fe = [obs_feats[(cond, j)] for j in d]
            o_rec = [obs_recs[(cond, j)] for j in d]
            for k, d2 in enumerate(docs_list):
                flags = {m: [False] * 16 for m in METHODS}
                cnt = {m: 0 for m in METHODS}
                for q in range(16):
                    if not valid.get(d[q], True):
                        continue
                    for r in range(16):
                        sc = sentence_scores(reg_docs[k][r], o_fe[q],
                                             reg_gold[k][r], o_rec[q])
                        for m in METHODS:
                            if not flags[m][q] and sc[m] >= thr[m]:
                                flags[m][q] = True
                                cnt[m] += 1
                for m in METHODS:
                    if cnt[m] >= 8:
                        if i == k:
                            att[m] += 1
                        else:
                            false_pairs[m] += 1
                if i != k:
                    pairs += 1
        cond_res = {}
        for m in METHODS:
            t = thr[m]
            sent_ok = sum(1 for b in valid_ids if own[b][m] >= t)
            p, lo, hi = wilson_ci(att[m], len(docs_list))
            cond_res[m] = {
                "sentence_threshold": round(t, 5),
                "sentence_tpr": round(sent_ok / len(ids), 4),
                "mean_pos": round(sum(own[b][m] for b in valid_ids) / len(valid_ids), 4),
                "mean_null": round(sum(null_scores[m]) / len(null_scores[m]), 4),
                "doc_attribution": [round(p, 4), round(lo, 4), round(hi, 4)],
                "doc_attributed": att[m],
                "null_doc_pairs": pairs,
                "null_doc_false_pairs": false_pairs[m],
            }
        out["conditions"][cond] = cond_res

    # pooled sentence-level thresholds (tamper rejection)
    sent_thr = {m: threshold_at_fpr(null_sentence_pool[m], fpr) for m in METHODS}
    out["pooled_sentence_thresholds_1pct"] = {m: round(v, 5) for m, v in sent_thr.items()}

    from truthprint import challenge as ch
    rng = random.Random(seed ^ 0x7A3)
    fields = list(ch.FIELDS)
    rej = {m: [0, 0] for m in METHODS if m != "meaning-digest"}
    made = 0
    while made < tamper_n:
        fact = ch.sample_fact(rng)
        vb, tb = rng.randint(0, 1), rng.randint(0, 1)
        base_text = ch.realize(fact, vb, tb)
        field = rng.choice(fields)
        t_fact = ch.altering_edit(fact, field, rng)
        t_text = ch.realize(t_fact, vb, tb)
        if t_text == base_text:
            continue
        made += 1
        reg = clean_features(base_text)
        t_feat = clean_features(t_text)
        sc = sentence_scores(reg, t_feat, (), ())
        for m in rej:
            rej[m][1] += 1
            rej[m][0] += int(sc[m] < sent_thr[m])
    out["tamper_rejection"] = {m: [round(x, 4) for x in wilson_ci(a, b)]
                               for m, (a, b) in rej.items()}
    out["tamper_n"] = made
    return out


def _ci(t) -> str:
    return f"{t[0]:.3f} [{t[1]:.3f},{t[2]:.3f}]"


def render(res: dict) -> str:
    L = ["# Deterministic robust-hash baselines on the same-text, same-generator runs",
         "",
         "Local deterministic code (no model, no network) on the committed same-text "
         "runs (variant `none`, 800 sentences, 50 documents x 16; NLLB translations "
         "into ko/ar/de/zh/hi). Register = clean generated sentence; observe = its "
         "translation. Per-sentence threshold calibrated at 1% FPR on null sentence "
         "scores (300 x 16 draws per condition, same protocol as "
         "`eval_semantic_baselines.py`); a document is attributed when >= 50% of its "
         "16 sentences verify (the paper's document rule). Wilson 95% CI.", ""]
    for key, r in res["generators"].items():
        L += [f"## {r['generator']} (`{r['run']}`)", "",
              "| Method | ko | ar | de | zh | hi |",
              "|---|---|---|---|---|---|"]
        for m in METHODS:
            cells = []
            for c in CONDS:
                d = r["conditions"][c][m]
                cells.append(f"{d['doc_attribution'][0]:.3f} (sent {d['sentence_tpr']:.3f}, "
                             f"thr {d['sentence_threshold']:.3f}, "
                             f"nullFP {d['null_doc_false_pairs']}/{d['null_doc_pairs']})")
            L.append(f"| {m} | " + " | ".join(cells) + " |")
        L += ["", "Cells: document attribution (sentence TPR, sentence threshold, "
                  "id-free null false document pairs / pairs); n_valid = " + str(r["n_valid"]) +
              " of " + str(r["n_items"]) + ".", "",
              "Tamper rejection on 200 single-field challenge minimal pairs "
              "(pooled sentence 1% thresholds: " +
              ", ".join(f"{m} {v}" for m, v in r["pooled_sentence_thresholds_1pct"].items()) +
              "):", "",
              "| Method | tamper rejection [95% CI] |", "|---|---|"]
        for m, v in r["tamper_rejection"].items():
            L.append(f"| {m} | {_ci(v)} |")
        L.append("")
    L += ["Note: the tamper pairs are English challenge minimal pairs (the same-text "
          "run has no generated single-field edits), so tamper rejection is measured "
          "on template strings while translation survival is measured on LLM text.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="../paper/results")
    ap.add_argument("--out", default=None)
    ap.add_argument("--docs", type=int, default=300)
    args = ap.parse_args()
    results = Path(args.results)
    res = {"config": {"docs": args.docs, "doc_len": 16, "fpr": 0.01, "seed": 20270101},
           "generators": {}}
    for key, subdir, gen in GENERATORS:
        res["generators"][key] = evaluate_run(results, subdir, gen, docs=args.docs)
    md = render(res)
    print(md)
    if args.out:
        Path(args.out + ".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        Path(args.out + ".md").write_text(md, encoding="utf-8")
        print(f"[written] {args.out}.json / .md", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
