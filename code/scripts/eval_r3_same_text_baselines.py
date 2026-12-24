#!/usr/bin/env python3
"""R3: same-text deterministic robust-hash baselines on the primary real-MT corpus.

The v2 blind review (W3) objects that the comparison baselines are own
re-implementations and that W4's KGW row is measured on GPT-2 free-form text
while Truthprint is measured on template facts.  The paper already has a
same-text, same-generator control on LLM-written text (Qwen2.5-7B and
Mistral-7B) and a deterministic robust-hash run on those same-text caches
(``eval_same_text_deterministic_baselines.py``).  This script closes the
remaining substrate gap on the *primary* 4,800-translation corpus itself:

  * register = the clean English template sentence of realmt_b2 (800 sentences
    in 50 documents of 16);
  * observe   = its own NLLB-200-distilled-600M translation in the same six
    conditions as Sec. 8.3 (rt, ko, hi, zh, ar, de);
  * matched 1% per-sentence FPR: each method's sentence threshold is the 1%
    quantile of null scores (registration of item b against a different item's
    translation; 300 x 16 draws per condition, the committed protocol);
  * document rule: >= 8/16 query sentences verify against at least one of the
    16 registered sentences of document d (id-free), so every method is scored
    on the same document rule as the meaning digest;
  * methods: meaning-digest (typed core6 contract through the frozen Stage-2
    lexicon == the Truthprint authentication), 64-bit token SimHash,
    64-permutation character-3 MinHash, directional lexical coverage, exact
    SHA-256.
  * tamper rejection: 200 English single-field challenge minimal pairs.

All local deterministic code (no model, no network) and identical to the
protocol of the committed same-text baseline script.  These are deterministic
stand-ins, not official systems.

Usage:
    python3 scripts/eval_r3_same_text_baselines.py --out ../paper/results/r3_same_text_baselines
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402
from truthprint.robusthash import minhash_signature, sha256_hex  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
CORE6 = CONTRACTS["core6"]
CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
METHODS = ("meaning-digest", "SimHash-token", "MinHash-char3",
           "lexical-coverage", "exact-hash")
_SEED = 20270101


def _q(x: float, nd: int = 5) -> float:
    return round(float(x), nd)


def _read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _tokens(text: str) -> list[str]:
    return [t for t in re.sub(r"[^0-9a-zA-Z\u00C0-\u024F\u0900-\u097F\uac00-\ud7a3]+", " ", text.lower()).split() if t]


def token_simhash(toks: list[str], bits: int = 64) -> int:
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


def _coverage(reg_toks: list[str], obs_set: set[str]) -> float:
    if not reg_toks:
        return 1.0
    return sum(1 for t in reg_toks if t in obs_set) / len(reg_toks)


class Feat:
    __slots__ = ("sha", "sh", "mh", "toks", "tset")

    def __init__(self, text: str):
        toks = _tokens(text)
        self.toks = toks
        self.tset = set(toks)
        self.sha = sha256_hex(text)
        self.sh = token_simhash(toks)
        self.mh = tuple(minhash_signature(text))


def sentence_scores(reg: Feat, obs: Feat, gold_rec: tuple, obs_rec: tuple) -> tuple:
    same_mh = sum(1 for a, b in zip(reg.mh, obs.mh) if a == b) / 64.0
    return (
        1.0 if obs_rec == gold_rec else 0.0,
        1.0 - bin(reg.sh ^ obs.sh).count("1") / 64.0,
        same_mh,
        _coverage(reg.toks, obs.tset),
        1.0 if reg.sha == obs.sha else 0.0,
    )


def threshold_at_fpr(null_scores: list[float], fpr: float) -> float:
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


def evaluate(folder: Path = RESULTS / "realmt_b2", docs: int = 300, doc_len: int = 16,
             fpr: float = 0.01, seed: int = _SEED, tamper_n: int = 200) -> dict:
    src = _read_jsonl(folder / "01_source_items.jsonl")
    gold, text_src, doc_sids = {}, {}, defaultdict(list)
    for r in src:
        for f in r["facts"]:
            sid = f["sent_id"]
            gold[sid] = tuple(f[k] for k in CORE6)
            text_src[sid] = r["watermarked_text"][sid]
            doc_sids[r["doc_id"]].append(sid)
    obs_text = {}
    for t in _read_jsonl(folder / "02_transformations.jsonl"):
        tid = t.get("transform_id", "")
        cond = tid.rsplit("-", 1)[-1]
        if cond in LANG and t["sent_id"] in gold:
            obs_text[(cond, t["sent_id"])] = t["output_text"]
    ids = sorted(text_src)
    docs_list = [sorted(s) for s in doc_sids.values()]
    # one feature dict per unique text
    text_cache: dict[str, Feat] = {}

    def feat(text: str) -> Feat:
        f = text_cache.get(text)
        if f is None:
            f = Feat(text)
            text_cache[text] = f
        return f

    src_feat = {sid: feat(text_src[sid]) for sid in ids}
    obs_feat = {(c, sid): feat(obs_text[(c, sid)]) for c in CONDS for sid in ids}
    obs_rec = {(c, sid): tuple(extract_invariants(obs_text[(c, sid)], LANG[c]).get(k) for k in CORE6)
               for c in CONDS for sid in ids}
    # sanity: the frozen extractor reads the clean English source itself
    src_rec_ok = sum(1 for sid in ids
                     if tuple(extract_invariants(text_src[sid], "en").get(k) for k in CORE6) == gold[sid])
    out = {"corpus": "realmt_b2", "docs": docs, "doc_len": doc_len, "fpr": fpr,
           "seed": seed, "n_items": len(ids), "n_docs": len(docs_list),
           "source_extraction_reproduces_gold": _q(src_rec_ok / len(ids), 4),
           "conditions": {}}
    pool = {m: [] for m in METHODS}
    for cond in CONDS:
        rng = random.Random(seed)
        null = {m: [] for m in METHODS}
        cache: dict[tuple[str, str], tuple] = {}
        for _ in range(docs):
            for _ in range(doc_len):
                b = rng.choice(ids)
                other = rng.choice([x for x in ids if x != b])
                key = (b, other)
                sc = cache.get(key)
                if sc is None:
                    sc = sentence_scores(src_feat[b], obs_feat[(cond, other)], gold[b], obs_rec[(cond, other)])
                    cache[key] = sc
                for mi, m in enumerate(METHODS):
                    null[m].append(sc[mi])
                    pool[m].append(sc[mi])
        thr = {m: threshold_at_fpr(null[m], fpr) for m in METHODS}
        own = []
        for b in ids:
            sc = sentence_scores(src_feat[b], obs_feat[(cond, b)], gold[b], obs_rec[(cond, b)])
            own.append(sc)
        # id-free document rule, same for every method
        att = {m: 0 for m in METHODS}
        fpair = {m: 0 for m in METHODS}
        pairs = 0
        reg_f = [[src_feat[r] for r in d] for d in docs_list]
        reg_g = [[gold[r] for r in d] for d in docs_list]
        ob_f = [[obs_feat[(cond, q)] for q in d] for d in docs_list]
        ob_r = [[obs_rec[(cond, q)] for q in d] for d in docs_list]
        for i in range(len(docs_list)):
            for k in range(len(docs_list)):
                cnt = [0] * len(METHODS)
                for q in range(16):
                    o_f = ob_f[i][q]
                    o_r = ob_r[i][q]
                    hit = [False] * len(METHODS)
                    for r in range(16):
                        sc = sentence_scores(reg_f[k][r], o_f, reg_g[k][r], o_r)
                        for mi in range(len(METHODS)):
                            if not hit[mi] and sc[mi] >= thr[METHODS[mi]]:
                                hit[mi] = True
                        if all(hit):
                            break
                    for mi in range(len(METHODS)):
                        if hit[mi]:
                            cnt[mi] += 1
                for mi, m in enumerate(METHODS):
                    if cnt[mi] >= 8:
                        if i == k:
                            att[m] += 1
                        else:
                            fpair[m] += 1
                if i != k:
                    pairs += 1
        cond_res = {}
        for mi, m in enumerate(METHODS):
            sent_ok = sum(1 for s in own if s[mi] >= thr[m])
            p, lo, hi = wilson_ci(att[m], len(docs_list))
            cond_res[m] = {
                "sentence_threshold": _q(thr[m]),
                "sentence_tpr": _q(sent_ok / len(ids), 4),
                "doc_attribution": [_q(p, 4), _q(lo, 4), _q(hi, 4)],
                "doc_attributed": att[m],
                "null_doc_pairs": pairs, "null_doc_false_pairs": fpair[m],
            }
        out["conditions"][cond] = cond_res

    sent_thr = {m: threshold_at_fpr(pool[m], fpr) for m in METHODS}
    out["pooled_sentence_thresholds_1pct"] = {m: _q(v) for m, v in sent_thr.items()}

    # tamper rejection on 200 English single-field challenge minimal pairs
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
        reg = Feat(base_text)
        tf = Feat(t_text)
        sc = sentence_scores(reg, tf, (), ())
        for mi, m in enumerate(METHODS):
            if m == "meaning-digest":
                continue
            rej[m][1] += 1
            rej[m][0] += int(sc[mi] < sent_thr[m])
    out["tamper_rejection"] = {m: [_q(x, 4) for x in wilson_ci(a, b)] for m, (a, b) in rej.items()}
    out["tamper_n"] = made
    return out


def run(out: Path | None = None) -> dict:
    res = evaluate()
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
        print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return res


def render_md(r: dict) -> str:
    L = ["# R3 same-text deterministic baselines on the primary real-MT corpus (realmt_b2)", "",
         "Register = clean English template sentence (800 sentences, 50 documents x 16); observe = its own NLLB translation in the six Sec. 8.3 conditions. "
         "Matched 1% per-sentence FPR on null sentence scores (300 x 16 draws per condition); document rule >= 8/16 id-free sentences; Wilson 95% CI. "
         f"Source extraction reproduces the gold core6 record on {r['source_extraction_reproduces_gold']:.3f} of the 800 sources.", "",
         "| Method | " + " | ".join(CONDS) + " |",
         "|---|" + "---|" * len(CONDS)]
    for m in METHODS:
        cells = []
        for c in CONDS:
            d = r["conditions"][c][m]
            cells.append(f"{d['doc_attribution'][0]:.2f} ({d['sentence_tpr']:.3f}; nullFP {d['null_doc_false_pairs']}/{d['null_doc_pairs']})")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L += ["", "Cells: document attribution (sentence TPR; id-free false document pairs / pairs). "
          "Thresholds per condition are in the JSON; pooled 1% sentence thresholds: " +
          ", ".join(f"{m} {v}" for m, v in r["pooled_sentence_thresholds_1pct"].items()) + ".", "",
          "Tamper rejection on 200 English single-field challenge minimal pairs:", "",
          "| Method | rejection [95% CI] |", "|---|---|"]
    for m, v in r["tamper_rejection"].items():
        L.append(f"| {m} | {v[0]:.3f} [{v[1]:.3f},{v[2]:.3f}] |")
    L += ["", "Note: deterministic robust-hash stand-ins (no embedding encoder); the meaning-digest row is the paper's Truthprint core6 authentication on the same texts. "
          "Official KGW/SemStamp implementations are not run; these rows support same-stack statements only.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--docs", type=int, default=300)
    args = ap.parse_args()
    out = Path(args.out) if args.out else None
    res = evaluate(docs=args.docs)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
        print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
