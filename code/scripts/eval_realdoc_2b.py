#!/usr/bin/env python3
"""Truthprint 2B — offline scoring of the real-document (Wikipedia) experiment.

Protocol: realdoc_r6_2b_protocol.md §4.  No API call, no network: everything
is recomputed from saved files
  paper/results/realdoc_2b/data/02_sentences.jsonl
  paper/results/realdoc_2b/runs/03_paraphrases.jsonl  runs/04_translations.jsonl
  paper/results/realdoc_2b/runs/05_extractions.jsonl  runs/x2_subset_docs.json
  paper/results/realdoc_2b/reference/open_domain.json (committed open-domain
  numbers, for the comparison columns only)

This is the R21 repository copy of the delivered scorer ``eval_missing_modes.py``
(same scoring code).  Only packaging differs: package imports
(``truthprint.open_domain`` / ``truthprint.stats``), the default paths, a lazy
numpy import (used only by the Monte-Carlo design-matched prediction) and the
output location of ``block_stress_construction_<missing>.json``.

Two missing-row conventions for the document–language translation abstentions:
  --missing exclude  primary, conditional on translation success
  --missing nomatch  sensitivity, full denominator, a missing sentence never matches

Usage:
  cd code
  python3 scripts/eval_realdoc_2b.py --missing exclude
  python3 scripts/eval_realdoc_2b.py --missing nomatch
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))

from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

BASE = REPO / "paper" / "results" / "realdoc_2b"

# --- protocol constants (realdoc_r6_2b_protocol.md §3) --------------------- #
KEY = b"truthprint-realdoc-2b-key-0123456"[:32]
NONCE = b"realdoc-2b-nonce-01"
TAG_BITS = 32
SEED = 20261225
N_SENT = 10
DOC_THRESHOLD = 5                 # >= 5/10 sentences
BLOCK_N = 16
BLOCK_THRESHOLD = 8               # >= 8/16 slots
BLOCK_S = [2, 4, 8]
BLOCK_DOCS = 60
PRIMARY_CONDS_4 = ["clean", "para", "t1_ko", "t1_zh"]
ALL_CONDS_6 = ["clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"]
TRANS_CONDS = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]

CONTRACTS = {
    "cat4": ["polarity", "quantity", "time_dir", "attribution"],
    "cat6": ["polarity", "quantity", "time_dir", "attribution", "modality", "causation"],
    "core6": ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"],
    "robust7": ["agent", "predicate", "polarity", "quantity", "time_dir", "modality",
                "attribution"],
    "full9": ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
              "modality", "attribution", "causation"],
}
CONTRACT_ORDER = ["cat4", "cat6", "core6", "robust7", "full9"]
FIELDS9 = ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
           "modality", "attribution", "causation"]
# open-domain collision floors (committed open_domain.json, gold specs, n=120)
MISSING_MODE = "nomatch"  # set by --missing in main()
OPEN_FLOORS = {
    "cat4": 0.008604389444444444, "cat6": 0.0012265796163873457,
    "robust7": 1.7689257024764198e-06, "core6": 4.655067638095842e-06,
    "full9": 5.622105857968519e-09,
}


def read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def q6(x):
    return round(float(x), 6)


def wci(k, n):
    p, lo, hi = wilson_ci(k, n)
    return {"hits": k, "n": n, "rate": q6(p), "wilson_lo": q6(lo), "wilson_hi": q6(hi)}


# --- contract digest / tag (identical construction to provenance.py) ------ #
def digest(rec: dict, fields: list[str]) -> bytes:
    proj = {k: rec.get(k) for k in fields}
    blob = json.dumps(proj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).digest()


def make_tag(dig: bytes, sid: str) -> bytes:
    return hmac.new(KEY, dig + NONCE + sid.encode("utf-8"), hashlib.sha256).digest()[:4]


def authenticate(rec: dict, fields: list[str], sid: str, tag: bytes) -> bool:
    return hmac.compare_digest(make_tag(digest(rec, fields), sid), tag)


# --- binomial helpers ----------------------------------------------------- #
def binom_tail(p: float, n: int, need: int) -> float:
    if need <= 0:
        return 1.0
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(need, n + 1))


def occupancy_pred(f: float, s: int, n: int = BLOCK_N, thresh: int = BLOCK_THRESHOLD) -> float:
    """Exact occupancy block model of eval_dependence_and_budget.py with S = 1/f.

    Ledger document: n i.i.d. draws from a space of size S = 1/f; query
    document: m = n/s independent values each repeated s times; attributed
    iff s*K >= thresh, K ~ Binomial(m, D/S) with D the ledger's distinct
    values (Stirling occupancy distribution).
    """
    if f <= 0:
        return 0.0
    S = 1.0 / f
    m = n // s
    need = (thresh + s - 1) // s
    stir = [[0.0] * (n + 1) for _ in range(n + 1)]
    stir[0][0] = 1.0
    for i in range(1, n + 1):
        for k in range(1, i + 1):
            stir[i][k] = stir[i - 1][k - 1] + k * stir[i - 1][k]
    tot = 0.0
    for d in range(1, n + 1):
        falling = 1.0
        for j in range(d):
            falling *= (S - j)
        if falling <= 0:
            continue
        occ = falling * stir[n][d] / (S ** n)
        p = d / S
        tot += occ * binom_tail(p, m, need)
    return tot


# --------------------------------------------------------------------------- #
# loading
# --------------------------------------------------------------------------- #
def load_all():
    sents = read_jsonl(BASE / "data" / "02_sentences.jsonl")
    sids = [r["sent_id"] for r in sents]
    doc_of = {r["sent_id"]: r["doc_id"] for r in sents}
    doc_ids = sorted(set(doc_of.values()))
    sents_of = defaultdict(list)
    for r in sents:
        sents_of[r["doc_id"]].append(r["sent_id"])
    for d in sents_of:
        sents_of[d] = sorted(sents_of[d], key=lambda x: int(x.rsplit("-s", 1)[1]))

    pred = {}
    raw_ok = Counter()
    for r in read_jsonl(BASE / "runs" / "05_extractions.jsonl"):
        rec = canonical_open_invariants(r.get("pred") or {})
        pred[(r["extractor"], r["condition"], r["sent_id"])] = rec
        raw_ok[r["extractor"]] += 0
        if r.get("raw_ok", True):
            raw_ok[r["extractor"]] += 1
    return sents, sids, doc_of, doc_ids, sents_of, pred, raw_ok


# --------------------------------------------------------------------------- #
# 1. document-level id-free null (H2B-a)
# --------------------------------------------------------------------------- #
def contract_null_stats(gold, pred, sids, doc_of, doc_ids, conds, fields):
    gdig = {s: digest(gold[s], fields) for s in sids}
    total_gold = Counter(gdig.values())
    dig_docs: dict[bytes, dict[str, int]] = defaultdict(dict)
    for d in doc_ids:
        c = Counter(gdig[s] for s in sids if doc_of[s] == d)
        for dg, k in c.items():
            dig_docs[dg][d] = k
    pair_distinct = defaultdict(int)  # (cond, qd, rd) -> distinct query sentences
    pair_hits = defaultdict(int)      # (cond, qd, rd) -> multiplicity (open-domain script)
    hits = trials = 0
    hits_by_cond = Counter()
    trials_by_cond = Counter()
    present_qdocs = {c: sorted({doc_of[qs] for qs in sids if (c, qs) in pred})
                     for c in conds}
    for cond in conds:
        for qs in sids:
            qd = doc_of[qs]
            if (cond, qs) not in pred:
                if MISSING_MODE == "nomatch":
                    # denominator kept, missing sentence can never match
                    trials += len(sids) - 1
                    trials_by_cond[cond] += len(sids) - 1
                continue
            qdig = digest(pred[(cond, qs)], fields)
            c = total_gold.get(qdig, 0)
            own = 1 if gdig[qs] == qdig else 0
            h = c - own
            hits += h
            trials += len(sids) - 1
            hits_by_cond[cond] += h
            trials_by_cond[cond] += len(sids) - 1
            for rd, cnt in dig_docs.get(qdig, {}).items():
                if rd == qd:
                    continue
                pair_hits[(cond, qd, rd)] += cnt
                pair_distinct[(cond, qd, rd)] += 1
    if MISSING_MODE == "exclude":
        n_pairs = sum(len(present_qdocs[c]) for c in conds) * (len(doc_ids) - 1)
    else:
        n_pairs = len(conds) * len(doc_ids) * (len(doc_ids) - 1)

    def summarize(pair_map):
        fp = []
        max_v = 0
        hist = Counter()
        for cond in conds:
            qdocs = present_qdocs[cond] if MISSING_MODE == "exclude" else doc_ids
            for qd in qdocs:
                for rd in doc_ids:
                    if rd == qd:
                        continue
                    v = pair_map.get((cond, qd, rd), 0)
                    max_v = max(max_v, v)
                    hist[min(v, DOC_THRESHOLD)] += 1
                    if v >= DOC_THRESHOLD:
                        fp.append({"cond": cond, "qdoc": qd, "rdoc": rd, "matched": v})
        return fp, max_v, hist

    fp_d, max_d, hist_d = summarize(pair_distinct)
    fp_h, max_h, hist_h = summarize(pair_hits)
    by_cond_false = Counter(f["cond"] for f in fp_d)
    qdocs_any = {(f["cond"], f["qdoc"]) for f in fp_d}
    srate = wci(hits, trials)
    f = hits / trials if trials else 0.0
    q10 = 1.0 - (1.0 - f) ** N_SENT if trials else 0.0
    p_pair = binom_tail(q10, N_SENT, DOC_THRESHOLD)
    return {
        "fields": fields,
        "sentence_null": {**srate,
                          "by_condition": {c: wci(hits_by_cond[c], trials_by_cond[c])
                                           for c in conds}},
        "doc_null_distinct_rule": {
            "pairs": n_pairs, "false_pairs": len(fp_d),
            "rate": wci(len(fp_d), n_pairs),
            "max_query_sentences_matched_in_wrong_pair": max_d,
            "histogram_distinct_matches_0_to_5": {str(k): hist_d.get(k, 0)
                                                  for k in range(DOC_THRESHOLD + 1)},
            "false_pairs_by_condition": {c: by_cond_false.get(c, 0) for c in conds},
            "query_docs_with_any_false_doc": [len(qdocs_any),
                                              (sum(len(present_qdocs[c]) for c in conds)
                                               if MISSING_MODE == "exclude"
                                               else len(conds) * len(doc_ids))],
            "false_pairs_detail": fp_d[:200],
        },
        "doc_null_hit_multiplicity_sensitivity": {
            "pairs": n_pairs, "false_pairs": len(fp_h),
            "rate": wci(len(fp_h), n_pairs),
            "max_hits_in_wrong_pair": max_h,
            "false_pairs_detail": fp_h[:100],
        },
        "iid_prediction_from_sentence_floor": {
            "sentence_floor": q6(f),
            "q_any_of_10": q6(q10),
            "p_pair": p_pair,
            "expected_false_pairs": q6(p_pair * n_pairs),
            "p_at_least_one_false_pair": q6(1 - (1 - p_pair) ** n_pairs) if p_pair < 1 else 1.0,
        },
    }


# --------------------------------------------------------------------------- #
# 2. repetition structure of natural text
# --------------------------------------------------------------------------- #
def repetition_stats(gold, sids, doc_of, doc_ids, fields, rng_seed=SEED):
    vals = {s: digest(gold[s], fields) for s in sids}
    N = len(sids)
    cnt = Counter(vals.values())
    plug = sum((c / N) ** 2 for c in cnt.values())
    unbi = sum(c * (c - 1) for c in cnt.values()) / (N * (N - 1))
    per_doc = {d: Counter(vals[s] for s in sids if doc_of[s] == d) for d in doc_ids}
    ordered_cross = 0
    for v, c in cnt.items():
        sq = sum(per_doc[d].get(v, 0) ** 2 for d in doc_ids)
        ordered_cross += c * c - sq
    cross_pairs = len(doc_ids) * (len(doc_ids) - 1) * N_SENT * N_SENT
    f_cross = ordered_cross / cross_pairs if cross_pairs else 0.0

    distincts, repeats_share, extra_share, maxblocks = [], [], [], []
    block_size_counter = Counter()
    docs_repeat = 0
    for d in doc_ids:
        c = per_doc[d]
        n = sum(c.values())
        distincts.append(len(c))
        maxblocks.append(max(c.values()))
        block_size_counter.update(k for k in c.values() if k >= 2)
        rep_sent = sum(1 for s in sids if doc_of[s] == d and c[vals[s]] > 1)
        repeats_share.append(rep_sent / n)
        extra_share.append((n - len(c)) / n)
        if len(c) < n:
            docs_repeat += 1
    mean_distinct = sum(distincts) / len(distincts)
    # seeded 16-sentence natural-document simulation from the empirical distribution
    rng = random.Random(rng_seed)
    items = list(cnt.keys())
    weights = [cnt[v] for v in items]
    sim_distinct, sim_repeat, sim_maxblock = [], [], []
    for _ in range(1000):
        draw = rng.choices(items, weights=weights, k=16)
        c = Counter(draw)
        sim_distinct.append(len(c))
        sim_maxblock.append(max(c.values()))
        sim_repeat.append(sum(1 for s in draw if c[s] > 1) / 16)
    return {
        "n_sentences": N,
        "n_distinct_values": len(cnt),
        "plug_in_collision_floor": plug,
        "unbiased_pair_collision": unbi,
        "cross_doc_collision_rate": f_cross,
        "within_doc": {
            "mean_distinct_per_10": q6(mean_distinct),
            "min_distinct_per_10": min(distincts),
            "max_distinct_per_10": max(distincts),
            "repeat_sentence_share": q6(sum(repeats_share) / len(repeats_share)),
            "extra_repeat_share_n_minus_distinct": q6(sum(extra_share) / len(extra_share)),
            "mean_max_block": q6(sum(maxblocks) / len(maxblocks)),
            "docs_with_any_repeat": docs_repeat,
            "docs_with_any_repeat_share": q6(docs_repeat / len(doc_ids)),
            "block_size_histogram_ge2": dict(sorted(block_size_counter.items())),
            "mean_s_bar_10_over_distinct": q6(N_SENT / mean_distinct) if mean_distinct else None,
            "share_docs_max_block_ge": {str(k): q6(sum(1 for m in maxblocks if m >= k) / len(maxblocks))
                                        for k in (2, 3, 4, 5, 8)},
        },
        "simulated_16_sentence_doc": {
            "mean_distinct": q6(sum(sim_distinct) / len(sim_distinct)),
            "repeat_sentence_share": q6(sum(sim_repeat) / len(sim_repeat)),
            "mean_max_block": q6(sum(sim_maxblock) / len(sim_maxblock)),
            "share_docs_with_any_repeat": q6(sum(1 for x in sim_distinct if x < 16) / len(sim_distinct)),
            "n_sim": 1000, "seed": rng_seed,
        },
    }


# --------------------------------------------------------------------------- #
# 3. repeated-contract block stress (H2B-b)
# --------------------------------------------------------------------------- #
def weighted_sample_wo_repl(rng, items, weights, k):
    items = list(items)
    w = list(weights)
    out = []
    for _ in range(k):
        tot = sum(w)
        r = rng.random() * tot
        acc = 0.0
        idx = len(w) - 1
        for i, wi in enumerate(w):
            acc += wi
            if r <= acc:
                idx = i
                break
        out.append(items.pop(idx))
        w.pop(idx)
    return out


def build_block_docs(gold, sids, fields, s, rng):
    groups = defaultdict(list)
    for sid in sids:
        groups[digest(gold[sid], fields)].append(sid)
    eligible = sorted(v for v, g in groups.items() if len(g) >= s)
    m = BLOCK_N // s
    meta = {"s": s, "m": m, "n_eligible_values": len(eligible),
            "constructible": len(eligible) >= m}
    if not meta["constructible"]:
        return None, meta
    weights = [len(groups[v]) for v in eligible]
    docs = []
    for d in range(1, BLOCK_DOCS + 1):
        pick = weighted_sample_wo_repl(rng, eligible, weights, m)
        slots = []
        for b, v in enumerate(pick, 1):
            srcs = rng.sample(sorted(groups[v]), s)
            for k, sid in enumerate(srcs, 1):
                slots.append({"slot_id": f"RS{s}-D{d:02d}-B{b}-{k}",
                              "block": b, "value": v.hex(), "src": sid})
        docs.append({"doc": d, "slots": slots})
    meta["n_docs"] = len(docs)
    meta["slots_per_doc"] = BLOCK_N
    return docs, meta


def score_block_docs(docs, pred, sids, conds, fields):
    ledger_sets = []
    for doc in docs:
        ledger_sets.append(set(bytes.fromhex(sl["value"]) for sl in doc["slots"]))
    res = {}
    for cond in conds:
        qdigs = []
        for doc in docs:
            qdigs.append([digest(pred[(cond, sl["src"])], fields) for sl in doc["slots"]
                          if (cond, sl["src"]) in pred])
        false_pairs = 0
        pair_count = 0
        max_matched = 0
        hist = Counter()
        for qi, qd in enumerate(qdigs):
            for ri, rset in enumerate(ledger_sets):
                if ri == qi:
                    continue
                pair_count += 1
                matched = sum(1 for dg in qd if dg in rset)
                max_matched = max(max_matched, matched)
                hist[min(matched, BLOCK_THRESHOLD)] += 1
                if matched >= BLOCK_THRESHOLD:
                    false_pairs += 1
        res[cond] = {"pairs": pair_count, "false_pairs": false_pairs,
                     "rate": wci(false_pairs, pair_count),
                     "max_matched_slots": max_matched,
                     "histogram_matched_0_to_8": {str(k): hist.get(k, 0) for k in range(BLOCK_THRESHOLD + 1)}}
    return res


def pool_block_cond(res_by_cond, conds):
    pairs = sum(res_by_cond[c]["pairs"] for c in conds)
    fp = sum(res_by_cond[c]["false_pairs"] for c in conds)
    return {"pairs": pairs, "false_pairs": fp, "rate": wci(fp, pairs),
            "by_condition_false_pairs": {c: res_by_cond[c]["false_pairs"] for c in conds}}


def design_matched_prediction(gold, sids, fields, s, n_r=20000, n_q=2000, seed=SEED + 1):
    """Monte-Carlo expectation under the stress construction's own draws.

    Needs numpy; without it the prediction is returned as None and the JSON
    records ``design_matched_prediction: null`` (every observed rate is still
    computed with the standard library only).
    """
    try:
        import numpy as np
    except ImportError:  # optional dependency, used only for this Monte-Carlo cell
        return None
    groups = defaultdict(list)
    for sid in sids:
        groups[digest(gold[sid], fields)].append(sid)
    eligible = sorted(v for v, g in groups.items() if len(g) >= s)
    m = BLOCK_N // s
    if len(eligible) < m:
        return None
    w = np.array([len(groups[v]) for v in eligible], dtype=float)
    p = w / w.sum()
    V = len(eligible)
    rs = np.random.default_rng(seed)
    inc = np.zeros(V, dtype=float)
    for _ in range(n_r):
        pick = rs.choice(V, size=m, replace=False, p=p)
        inc[pick] += 1.0
    pi = inc / n_r
    need = (BLOCK_THRESHOLD + s - 1) // s
    # average Poisson-binomial tail over n_q query draws
    tot = 0.0
    for _ in range(n_q):
        pick = rs.choice(V, size=m, replace=False, p=p)
        # DP for P(K >= need), K = sum Bernoulli(pi[pick])
        dp = np.zeros(m + 1)
        dp[0] = 1.0
        for idx in pick:
            pv = pi[idx]
            ndp = np.zeros(m + 1)
            ndp[0] = dp[0] * (1 - pv)
            for k in range(1, m + 1):
                ndp[k] = dp[k] * (1 - pv) + dp[k - 1] * pv
            dp = ndp
        tot += dp[need:].sum()
    return {"p": float(tot / n_q), "n_r": n_r, "n_q": n_q, "seed": seed}


# --------------------------------------------------------------------------- #
# 4. contract ladder + per-field recovery (H2B-c)
# --------------------------------------------------------------------------- #
def ladder_for_extractor(pred, gold, sids, doc_of, doc_ids, sents_of, conds, fields_by_contract):
    out = {}
    for cname, fields in fields_by_contract.items():
        row = {}
        for cond in conds:
            present = [s for s in sids if (cond, s) in pred]
            m = {s: int(digest(pred[(cond, s)], fields) == digest(gold[s], fields))
                 for s in present}
            h = sum(m.values())
            n = len(present) if MISSING_MODE == "exclude" else len(sids)
            docs_present = [d for d in doc_ids
                            if any(s in m for s in sents_of[d])]
            docs_ok = sum(1 for d in docs_present
                          if sum(m.get(s, 0) for s in sents_of[d]) >= DOC_THRESHOLD)
            n_docs = len(docs_present) if MISSING_MODE == "exclude" else len(doc_ids)
            row[cond] = {"sentence_tpr": wci(h, n),
                         "doc_attribution": wci(docs_ok, n_docs)}
        # translated pooled (over the translated conditions actually present)
        h = n = 0
        docs_ok = 0
        n_docs_pool = 0
        n_tr = 0
        for cond in TRANS_CONDS:
            if cond not in row:
                continue
            n_tr += 1
            present = [s for s in sids if (cond, s) in pred]
            m = {s: int(digest(pred[(cond, s)], fields) == digest(gold[s], fields))
                 for s in present}
            h += sum(m.values())
            n += len(present) if MISSING_MODE == "exclude" else len(sids)
            docs_present = [d for d in doc_ids
                            if any(s in m for s in sents_of[d])]
            docs_ok += sum(1 for d in docs_present
                           if sum(m.get(s, 0) for s in sents_of[d]) >= DOC_THRESHOLD)
            n_docs_pool += (len(docs_present) if MISSING_MODE == "exclude"
                            else len(doc_ids))
        if n_tr:
            row["translated_pooled"] = {"sentence_tpr": wci(h, n),
                                        "doc_attribution": wci(docs_ok, n_docs_pool),
                                        "n_conditions": n_tr}
        out[cname] = row
    return out


def per_field_recovery(pred, gold, sids, conds):
    out = {}
    for cond in conds:
        out[cond] = {}
        present = [s for s in sids if (cond, s) in pred]
        for f in FIELDS9:
            h = sum(1 for s in present if pred[(cond, s)].get(f) == gold[s].get(f))
            n = len(present) if MISSING_MODE == "exclude" else len(sids)
            out[cond][f] = wci(h, n)
    # translated pooled over present translated conditions
    pooled = {}
    tr_conds = [c for c in conds if c in TRANS_CONDS]
    for f in FIELDS9:
        h = n = 0
        for cond in tr_conds:
            present = [s for s in sids if (cond, s) in pred]
            for s in present:
                h += int(pred[(cond, s)].get(f) == gold[s].get(f))
            n += len(present) if MISSING_MODE == "exclude" else len(sids)
        if n:
            pooled[f] = wci(h, n)
    out["translated_pooled"] = pooled
    return out


# --------------------------------------------------------------------------- #
# 5. conservative rule (Q3)
# --------------------------------------------------------------------------- #
def conservative_rule(repetition, thresholds=range(5, 17)):
    out = {}
    for cname in CONTRACT_ORDER:
        rep = repetition[cname]
        f = rep["unbiased_pair_collision"]
        mean_dist = rep["within_doc"]["mean_distinct_per_10"]
        s_bar = N_SENT / mean_dist if mean_dist else 1.0
        s_eff = max(1, int(round(s_bar)))
        rows = {}
        for r in thresholds:
            if s_eff <= 1:
                rate = binom_tail(1 - (1 - f) ** N_SENT, N_SENT, r)
            else:
                # occupancy model: need blocks such that s_eff*K >= r
                need = math.ceil(r / s_eff)
                rate = occupancy_pred(f, s_eff, n=BLOCK_N, thresh=need * s_eff)
                # occupancy_pred attributes iff s*K >= thresh; set thresh = r
                rate = occupancy_pred(f, s_eff, n=BLOCK_N, thresh=r)
            rows[str(r)] = rate
        def min_r(target):
            for r in thresholds:
                if rows[str(r)] <= target:
                    return r
            return None
        out[cname] = {
            "f_unbiased": f, "mean_distinct_per_10": mean_dist,
            "s_bar": q6(s_bar), "s_eff": s_eff,
            "false_attr_by_threshold_r_of_16": {k: float(f"{v:.3e}") for k, v in rows.items()},
            "min_r_at_most_1e-3": min_r(1e-3),
            "min_r_at_most_1e-4": min_r(1e-4),
        }
    return out


# --------------------------------------------------------------------------- #
def main() -> int:
    global BASE
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None,
                    help="output prefix (.json); default <base>/verify/verify_<missing>")
    ap.add_argument("--base", default=str(BASE), help="experiment base directory (data/, runs/, reference/)")
    ap.add_argument("--missing", choices=["nomatch", "exclude"], default="nomatch",
                    help="translation-abstention missing rows: nomatch = full denominator, "
                         "never matches; exclude = present rows/docs only")
    args = ap.parse_args()
    global MISSING_MODE
    MISSING_MODE = args.missing
    BASE = Path(args.base)
    out_base = Path(args.out) if args.out else (BASE / "verify" / f"verify_{MISSING_MODE}")
    out_base.parent.mkdir(parents=True, exist_ok=True)

    (sents, sids, doc_of, doc_ids, sents_of, pred, raw_ok) = load_all()
    X1_conds_done = sorted({c for (e, c, s) in pred if e == "X1"})
    X2_conds_done = sorted({c for (e, c, s) in pred if e == "X2"})
    conds6 = [c for c in ALL_CONDS_6 if c in X1_conds_done]
    conds4 = [c for c in PRIMARY_CONDS_4 if c in X1_conds_done]
    print("X1 conditions:", conds6, "X2 conditions:", X2_conds_done, flush=True)

    gold = {s: pred[("X1", "clean", s)] for s in sids}
    # extractor-specific views keyed by (condition, sent_id)
    px1 = {(c, s): rec for (e, c, s), rec in pred.items() if e == "X1"}
    px2 = {(c, s): rec for (e, c, s), rec in pred.items() if e == "X2"}
    n_ok = Counter()
    for (e, c, s) in pred:
        n_ok[(e, c)] += 0

    # ---- coverage ----
    cov = {}
    for ext, conds in (("X1", conds6), ("X2", X2_conds_done)):
        cov[ext] = {}
        for c in conds:
            got = [pred[(ext, c, s)] for s in sids if (ext, c, s) in pred]
            cov[ext][c] = {"records": len(got)}
    # raw_ok coverage from file
    raw_cov = Counter()
    for r in read_jsonl(BASE / "runs" / "05_extractions.jsonl"):
        raw_cov[(r["extractor"], r["condition"])] += int(bool(r.get("raw_ok", True)))
    for ext in cov:
        for c in cov[ext]:
            cov[ext][c]["raw_ok"] = raw_cov.get((ext, c), 0)

    # ---- 1. doc-level null (all 5 contracts) ----
    print("[eval] doc null ...", flush=True)
    doc_null = {}
    for cname in CONTRACT_ORDER:
        fields = CONTRACTS[cname]
        six = contract_null_stats(gold, px1, sids, doc_of, doc_ids, conds6, fields)
        four = contract_null_stats(gold, px1, sids, doc_of, doc_ids, conds4, fields)
        doc_null[cname] = {
            "fields": fields,
            "six_condition": six,
            "four_condition": {
                "pairs": four["doc_null_distinct_rule"]["pairs"],
                "false_pairs": four["doc_null_distinct_rule"]["false_pairs"],
                "rate": four["doc_null_distinct_rule"]["rate"],
                "max_query_sentences_matched_in_wrong_pair":
                    four["doc_null_distinct_rule"]["max_query_sentences_matched_in_wrong_pair"],
                "sentence_null": four["sentence_null"],
                "iid_prediction_from_sentence_floor":
                    four["iid_prediction_from_sentence_floor"],
            },
        }

    # H2B-a verdict (primary: core6, 6-condition pooled)
    core6_six = doc_null["core6"]["six_condition"]["doc_null_distinct_rule"]
    upper = core6_six["rate"]["wilson_hi"]
    h2b_a = {
        "primary_contract": "core6", "n_pairs": core6_six["pairs"],
        "false_pairs": core6_six["false_pairs"],
        "rate": core6_six["rate"],
        "wilson_upper": upper,
        "pass_zero_false_and_wilson_upper_lt_5e-4": bool(
            core6_six["false_pairs"] == 0 and upper < 5e-4),
        "by_contract_false_pairs_6cond": {c: doc_null[c]["six_condition"]["doc_null_distinct_rule"]["false_pairs"]
                                           for c in CONTRACT_ORDER},
        "by_contract_false_pairs_4cond": {c: doc_null[c]["four_condition"]["false_pairs"]
                                           for c in CONTRACT_ORDER},
    }

    # ---- 2. repetition ----
    print("[eval] repetition ...", flush=True)
    repetition = {c: repetition_stats(gold, sids, doc_of, doc_ids, CONTRACTS[c])
                  for c in CONTRACT_ORDER}

    # ---- 3. block stress ----
    print("[eval] block stress ...", flush=True)
    block_rng = random.Random(SEED)
    block_stress = {}
    block_construction = {}
    for cname in CONTRACT_ORDER:
        fields = CONTRACTS[cname]
        block_stress[cname] = {}
        block_construction[cname] = {}
        for s in BLOCK_S:
            docs, meta = build_block_docs(gold, sids, fields, s, block_rng)
            if docs is None:
                block_stress[cname][str(s)] = {"meta": meta, "constructible": False}
                continue
            block_construction[cname][str(s)] = {
                "meta": meta,
                "docs": [{"doc": d["doc"], "slots": [{"slot_id": sl["slot_id"],
                                                       "block": sl["block"],
                                                       "value": sl["value"],
                                                       "src": sl["src"]}
                                                      for sl in d["slots"]]}
                         for d in docs],
            }
            res_by_cond = score_block_docs(docs, px1, sids, conds6, fields)
            pooled4 = pool_block_cond(res_by_cond, conds4)
            pooled6 = pool_block_cond(res_by_cond, conds6)
            # HMAC spot check: verify digest-set membership == authenticate()
            spot_ok = 0
            spot_n = 0
            doc0 = docs[0]
            tags0 = [make_tag(bytes.fromhex(sl["value"]), sl["slot_id"])
                     for sl in doc0["slots"]]
            for sl in docs[1]["slots"][:16]:
                rec = pred[("X1", "clean", sl["src"])]
                for t_sl, tg in zip(doc0["slots"], tags0):
                    spot_n += 1
                    a = authenticate(rec, fields, t_sl["slot_id"], tg)
                    b = digest(rec, fields).hex() == t_sl["value"]
                    assert a == b
                    spot_ok += int(a)
            preds = {}
            for tag, f in (("open_domain_floor", OPEN_FLOORS[cname]),
                           ("natural_unbiased_floor", repetition[cname]["unbiased_pair_collision"]),
                           ("natural_cross_doc_floor", repetition[cname]["cross_doc_collision_rate"])):
                preds[tag] = {"f": f, "occupancy_rate": occupancy_pred(f, s) if f > 0 else 0.0}
            dm = design_matched_prediction(gold, sids, fields, s)
            block_stress[cname][str(s)] = {
                "meta": meta,
                "constructible": True,
                "by_condition": res_by_cond,
                "pooled_4cond": pooled4,
                "pooled_6cond": pooled6,
                "predictions": preds,
                "design_matched_prediction": dm,
                "hmac_auth_equivalence_checks": {"n": spot_n, "auth_true": spot_ok},
            }

    # H2B-b verdict (cat4, s=2, 4-condition primary)
    v = {}
    for s in BLOCK_S:
        e = block_stress["cat4"].get(str(s), {})
        if not e.get("constructible"):
            v[str(s)] = {"constructible": False}
            continue
        p4 = e["pooled_4cond"]
        p6 = e["pooled_6cond"]
        dm = e["design_matched_prediction"]["p"] if e.get("design_matched_prediction") else None
        occ_open = e["predictions"]["open_domain_floor"]["occupancy_rate"]
        obs = p4["rate"]["rate"]
        v[str(s)] = {
            "observed_4cond_rate": obs, "observed_4cond_wilson": p4["rate"],
            "observed_4cond_false_pairs": p4["false_pairs"], "observed_4cond_pairs": p4["pairs"],
            "observed_6cond_rate": p6["rate"]["rate"],
            "observed_6cond_false_pairs": p6["false_pairs"], "observed_6cond_pairs": p6["pairs"],
            "prereg_occupancy_prediction_open_floor": occ_open,
            "design_matched_prediction": dm,
            "consistent_within_factor2_of_design_matched": (
                dm is not None and dm > 0 and 0.5 <= obs / dm <= 2.0),
            "ge_5e-3_majority_rule_break": bool(obs >= 5e-3),
        }
    h2b_b = {"cat4_block_stress_verdict": v}

    # ---- 4. ladder ----
    print("[eval] ladder ...", flush=True)
    ladder_x1 = ladder_for_extractor(px1, gold, sids, doc_of, doc_ids, sents_of,
                                     conds6, CONTRACTS)
    per_field_x1 = per_field_recovery(px1, gold, sids, conds6)

    # X2 subset ladder + cross-extractor agreement
    x2_info = {}
    x2_file = BASE / "runs" / "x2_subset_docs.json"
    if x2_file.exists() and X2_conds_done:
        x2_meta = json.loads(x2_file.read_text(encoding="utf-8"))
        x2_docs = x2_meta["docs"]
        x2_sids = [s for d in x2_docs for s in sents_of[d]]
        x2_gold = {s: pred[("X2", "clean", s)] for s in x2_sids
                   if ("X2", "clean", s) in pred}
        if MISSING_MODE == "exclude":
            x2_sids = [s for s in x2_sids if s in x2_gold and
                       all(("X2", c, s) in pred for c in x2_meta["conditions"])]
            x2_docs = sorted({doc_of[s] for s in x2_sids})
        else:
            x2_sids = [s for s in x2_sids if s in x2_gold]
        x2_conds = [c for c in x2_meta["conditions"] if c in X2_conds_done]
        x2_doc_of = {s: doc_of[s] for s in x2_sids}
        x2_ladder = ladder_for_extractor(px2, x2_gold, x2_sids, x2_doc_of, x2_docs,
                                         sents_of, x2_conds, CONTRACTS)
        # X2 doc-level null on its own clean-record gold (4 conditions, 24 docs)
        x2_doc_null = {c: contract_null_stats(x2_gold, px2, x2_sids, x2_doc_of, x2_docs,
                                              x2_conds, CONTRACTS[c])
                       for c in CONTRACT_ORDER}
        # X1 vs X2 clean-record agreement on the same 240 sentences
        agree = {}
        for f in FIELDS9:
            h = sum(1 for s in x2_sids if gold[s].get(f) == x2_gold[s].get(f))
            agree[f] = wci(h, len(x2_sids))
        agree_full9 = wci(sum(1 for s in x2_sids
                              if all(gold[s].get(f) == x2_gold[s].get(f) for f in FIELDS9)),
                          len(x2_sids))
        x2_info = {
            "subset_docs": x2_docs, "n_sentences": len(x2_sids), "conditions": x2_conds,
            "ladder": x2_ladder,
            "doc_null": {c: {"false_pairs": x2_doc_null[c]["doc_null_distinct_rule"]["false_pairs"],
                             "pairs": x2_doc_null[c]["doc_null_distinct_rule"]["pairs"],
                             "max_matched": x2_doc_null[c]["doc_null_distinct_rule"]["max_query_sentences_matched_in_wrong_pair"],
                             "sentence_null": x2_doc_null[c]["sentence_null"]}
                         for c in CONTRACT_ORDER},
            "x1_vs_x2_clean_agreement_per_field": agree,
            "x1_vs_x2_clean_agreement_full9": agree_full9,
        }

    # ---- 5. conservative rule ----
    rule = conservative_rule(repetition)

    # ---- reference open-domain numbers ----
    ref = {}
    od_path = BASE / "reference" / "open_domain.json"
    if od_path.exists():
        od = json.loads(od_path.read_text(encoding="utf-8"))
        for cname in CONTRACT_ORDER:
            ref[cname] = {
                "clean": od["contract_width"][cname]["clean"][0],
                "para": od["contract_width"][cname]["para"][0],
                "translated_pooled": od["contract_width"][cname]["translated"][0],
                "translated_doc": od["contract_width"][cname]["translated_doc"][0],
                "collision_floor": od["contract_width"][cname]["collision_floor"],
            }

    res = {
        "config": {
            "experiment": "Truthprint 2B — real-document (English Wikipedia) document-level null "
                          "and repeated-contract block stress",
            "protocol": "realdoc_r6_2b_protocol.md",
            "seed": SEED, "key_hex_sha256": hashlib.sha256(KEY).hexdigest()[:16],
            "nonce": NONCE.decode(), "tag_bits": TAG_BITS,
            "n_docs": len(doc_ids), "n_sentences": len(sids),
            "sentences_per_doc": N_SENT, "doc_threshold": DOC_THRESHOLD,
            "block_n": BLOCK_N, "block_threshold": BLOCK_THRESHOLD,
            "block_s": BLOCK_S, "block_docs": BLOCK_DOCS,
            "conditions": conds6, "conditions_primary4": conds4,
            "contracts": CONTRACTS,
            "gold_definition": "clean-text X1 extraction record (extracted-record gold, NOT human labels); "
                               "clean-condition TPR/doc attribution = 1.0 by construction",
            "x1_model": "google/gemini-3.1-flash-lite",
            "x2_model": "google/gemini-3.6-flash",
            "p_t1_model": "google/gemini-3.5-flash-lite",
            "translator_deviation": "LLM T1 (gemini-3.5-flash-lite, TRANS_PROMPT) instead of NLLB-200-distilled-600M "
                                    "(host CPU-only, no sentencepiece) — see DEVIATIONS.md",
            "open_domain_floors": OPEN_FLOORS,
            "missing_mode": MISSING_MODE,
            "missing_note": "rows absent from 05_extractions.jsonl are translation "
                            "abstentions (whole documents); nomatch keeps full denominators "
                            "and never matches, exclude uses present rows/docs only",
        },
        "coverage": cov,
        "h2b_a_document_level_null": h2b_a,
        "doc_null": doc_null,
        "repetition": repetition,
        "h2b_b_block_stress": {"verdict_cat4": h2b_b, "results": block_stress},
        "ladder_X1": ladder_x1,
        "per_field_X1": per_field_x1,
        "X2_cross_extractor": x2_info,
        "conservative_rule": rule,
        "open_domain_reference": ref,
    }
    out_base.with_suffix(".json").write_text(json.dumps(res, indent=1, ensure_ascii=False),
                                             encoding="utf-8")
    (out_base.parent / f"block_stress_construction_{MISSING_MODE}.json").write_text(
        json.dumps(block_construction, ensure_ascii=False), encoding="utf-8")
    print(f"[wrote] {out_base.with_suffix('.json')} (+ block_stress_construction_{MISSING_MODE}.json)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
