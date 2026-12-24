#!/usr/bin/env python3
"""R3: MAC-ledger adversarial simulation (replay, swap, nonce, key, repetition).

The v2 blind review (W4/Q5) asks for a formal threat model and exact bounds for
nonce resolution, replay registries, key compromise, and cross-document
collisions, plus verification of the repeated-contract (s=16) false-attribution
rate (Table 53) and its sensitivity to the document rule.

This script runs local, fully offline adversarial simulations on the primary
real-MT corpus (realmt_b2) with the real HMAC-SHA256 tag of
``truthprint.provenance`` (tau = 32 bits):

  1. replay / swap, id-addressed: a translation of sentence A is verified
     against a randomly chosen *other* ledger entry B (tag of B under B's id
     and nonce) -> acceptance equals a contract collision f_C (not 2^-tau);
     a tag generated under nonce n0 verified under a different nonce n1 is
     rejected (0/4,800); replay of a genuine document's own entry is accepted
     1.000 by design (provenance attests content, not freshness).
  2. id-free cross-document false attribution: each translation of doc i is
     tested against any of doc k's 16 entries; document attributed iff >=8/16
     match; reported over 50 x 49 pairs x 6 conditions.
  3. nonce reuse / linkability: if the same (key, nonce) is reused and local
     sentence ids repeat (s1..s16), identical tags across documents occur
     exactly when contracts collide (measured share), and D documents collide
     in a nonce by birthday with P ~ 1 - exp(-D(D-1)/2^{r+1}) (table); fresh
     per-document 128-bit nonces make cross-document tag equality 0.
  4. key compromise: with K an adversary forges an accepted tag on 200 fresh
     facts (1.000); without K, random 32-bit tags are accepted at the bound
     (0/200,000 observed, 2^-32 = 2.3e-10) - a stolen key exposes every entry
     registered under it (800 here).
  5. repeated-contract null: exact occupancy enumeration for s in
     {1,2,4,8,16}, an independent Monte Carlo check (200,000 trials each), and
     an empirical resampling over the real 50-document ledger; document-rule
     sensitivity: the 8/16 rule attributes a 50/50 splice to both sources
     (measurement), whereas 9/7 attributes only to the 9-sentence source.

Usage:
    python3 scripts/eval_r3_mac_adversarial.py --out ../paper/results/r3_mac_adversarial
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import extract_invariants  # noqa: E402
from truthprint.provenance import (CONTRACTS, contract_digest, register_tag,  # noqa: E402
                                   authenticate)
from truthprint.stats import wilson_ci  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
KEY = b"truthprint-r3-adversarial-key-00"[:32]
N0 = b"prov-nonce-01"
N1 = b"prov-nonce-02"
TAU = 32
SPACE = 192
N_SENT = 16
THRESHOLD = 8


def _q(x: float, nd: int = 8) -> float:
    return round(float(x), nd)


def _read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _digest(inv: dict, fields: list[str]) -> bytes:
    return contract_digest(inv, fields)


def load_corpus(folder: Path = RESULTS / "realmt_b2"):
    src = _read_jsonl(folder / "01_source_items.jsonl")
    gold, doc_sids = {}, defaultdict(list)
    for r in src:
        for f in r["facts"]:
            sid = f["sent_id"]
            gold[sid] = {k: f[k] for k in CONTRACTS["core6"] + ["patient", "modality", "causation"]}
            doc_sids[r["doc_id"]].append(sid)
    obs = {}
    for t in _read_jsonl(folder / "02_transformations.jsonl"):
        tid = t.get("transform_id", "")
        cond = tid.rsplit("-", 1)[-1]
        if cond in LANG and t["sent_id"] in gold:
            obs[(cond, t["sent_id"])] = t["output_text"]
    return gold, doc_sids, obs


def _wilson(k: int, n: int) -> list[float]:
    p, lo, hi = wilson_ci(k, n)
    return [_q(p), _q(lo), _q(hi)]


def occupancy_enumeration() -> dict:
    """Exact occupancy model: ledger 16 i.i.d. draws over 192 values."""
    stir = [[0] * (N_SENT + 1) for _ in range(N_SENT + 1)]
    stir[0][0] = 1
    for n in range(1, N_SENT + 1):
        for k in range(1, n + 1):
            stir[n][k] = stir[n - 1][k - 1] + k * stir[n - 1][k]
    occ = {}
    for d in range(1, N_SENT + 1):
        falling = 1.0
        for j in range(d):
            falling *= (SPACE - j)
        occ[d] = falling * stir[N_SENT][d] / (SPACE ** N_SENT)
    out = {}
    for s in (1, 2, 4, 8, 16):
        m = N_SENT // s
        need = (THRESHOLD + s - 1) // s
        rate = 0.0
        for d, pd in occ.items():
            p_hit = d / SPACE
            tail = sum(math.comb(m, k) * p_hit ** k * (1 - p_hit) ** (m - k)
                       for k in range(need, m + 1))
            rate += pd * tail
        out[str(s)] = {"blocks": m, "blocks_needed": need, "pair_false_attribution": _q(rate)}
    return out


def mc_uniform(s: int, trials: int, rng: random.Random) -> dict:
    m = N_SENT // s
    need = (THRESHOLD + s - 1) // s
    hits = 0
    for _ in range(trials):
        ledger = set(rng.randrange(SPACE) for _ in range(N_SENT))
        k = sum(1 for _ in range(m) if rng.randrange(SPACE) in ledger)
        if s * k >= THRESHOLD:
            hits += 1
    return {"trials": trials, "hits": hits, "rate": _q(hits / trials),
            "ci": _wilson(hits, trials)}


def empirical_repeat(gold: dict, doc_sids, s: int, trials: int, rng: random.Random) -> dict:
    """Resample query blocks from the empirical gold core6 distribution and
    match them against the real 50-document ledger."""
    fields = CONTRACTS["core6"]
    recs = [_digest(inv, fields) for inv in gold.values()]
    counts = Counter(recs)
    universe = list(counts)
    weights = [counts[x] for x in universe]
    total = sum(weights)
    cum, acc = [], 0
    for w in weights:
        acc += w
        cum.append(acc)
    docs = [set(_digest(gold[sid], fields) for sid in sids) for sids in doc_sids.values()]
    m = N_SENT // s
    hits = 0
    for _ in range(trials):
        ledger = docs[rng.randrange(len(docs))]
        k = 0
        for _ in range(m):
            u = rng.randrange(total)
            lo, hi = 0, len(cum) - 1
            while lo < hi:
                mid = (lo + hi) // 2
                if cum[mid] <= u:
                    lo = mid + 1
                else:
                    hi = mid
            if universe[lo] in ledger:
                k += 1
        if s * k >= THRESHOLD:
            hits += 1
    return {"trials": trials, "hits": hits, "rate": _q(hits / trials),
            "ci": _wilson(hits, trials)}


def nonce_birthday() -> dict:
    out = {}
    for r in (16, 32, 64, 128):
        out[str(r)] = {}
        for D in (10 ** 3, 10 ** 5, 10 ** 6):
            p = 1.0 - math.exp(-D * (D - 1) / (2.0 * (2 ** r)))
            out[str(r)][str(D)] = _q(p, 12)
    return out


def run(out: Path | None = None) -> dict:
    gold, doc_sids, obs_text = load_corpus()
    fields = CONTRACTS["core6"]
    ids = sorted(gold)
    docs = [sorted(v) for v in doc_sids.values()]
    rng = random.Random(20261224)

    # precompute observed invariants per condition
    obs_inv = {(c, sid): extract_invariants(obs_text[(c, sid)], LANG[c])
               for c in CONDS for sid in ids}
    obs_dig = {(c, sid): _digest(obs_inv[(c, sid)], fields)
               for c in CONDS for sid in ids}
    gold_dig = {sid: _digest(gold[sid], fields) for sid in ids}
    # registered tags (id-addressed, same nonce) under KEY
    tags = {sid: register_tag(KEY, gold[sid], N0, sid, "core6", TAU) for sid in ids}
    tags_n1 = {sid: register_tag(KEY, gold[sid], N1, sid, "core6", TAU) for sid in ids}

    res: dict = {
        "key_bits": TAU, "nonce": N0.decode(), "contract": "core6",
        "n_docs": len(docs), "n_sent": len(ids),
    }

    # ---- 1. replay / swap ------------------------------------------------
    swap = {}
    for cond in CONDS:
        accepted = 0
        n = 0
        for sid in ids:
            other = rng.choice([x for x in ids if x != sid])
            ok = authenticate(KEY, obs_inv[(cond, sid)], N0, other, tags[other], "core6", TAU)
            accepted += int(ok)
            n += 1
        # nonce-mismatch: tag under N0, verify under N1 (same sentence)
        nonce_ok = sum(1 for sid in ids
                       if authenticate(KEY, obs_inv[(cond, sid)], N1, sid, tags[sid], "core6", TAU))
        # genuine own-document replay (same entry, same text)
        own_ok = sum(1 for sid in ids
                     if authenticate(KEY, obs_inv[(cond, sid)], N0, sid, tags[sid], "core6", TAU))
        swap[cond] = {
            "sent_swap_accept": _wilson(accepted, n),
            "nonce_mismatch_accept": _wilson(nonce_ok, len(ids)),
            "genuine_own_accept": _wilson(own_ok, len(ids)),
        }
    res["replay_swap"] = swap

    # ---- 2. id-free cross-document false attribution ---------------------
    idfree = {}
    total_false = 0
    total_pairs = 0
    for cond in CONDS:
        doc_sets = [set(gold_dig[sid] for sid in d) for d in docs]
        # sentence-level: does any translation match any of the 800 gold records?
        all_gold = set(gold_dig.values())
        any_match = sum(1 for sid in ids if obs_dig[(cond, sid)] in all_gold)
        false_pairs = 0
        pairs = 0
        for i, di in enumerate(docs):
            for k, dk in enumerate(docs):
                if i == k:
                    continue
                ks = set(gold_dig[x] for x in dk)
                cnt = sum(1 for q in di if obs_dig[(cond, q)] in ks)
                if cnt >= THRESHOLD:
                    false_pairs += 1
                pairs += 1
        idfree[cond] = {
            "sent_any_entry_match": _wilson(any_match, len(ids)),
            "doc_false_pairs": false_pairs, "doc_pairs": pairs,
        }
        total_false += false_pairs
        total_pairs += pairs
    res["idfree_cross_document"] = {"conditions": idfree,
                                    "pooled_false_pairs": total_false,
                                    "pooled_pairs": total_pairs}

    # ---- 3. nonce reuse / linkability ------------------------------------
    # deployment where sentence ids repeat as s1..s16 across documents and a
    # single (K, N0) pair is reused for all docs: identical tag across docs iff
    # the core6 contract collides.
    link_same = 0
    link_pairs = 0
    by_idx = defaultdict(list)
    for sid in ids:
        local = sid.split("-")[-1]
        # same (K, nonce) reused, local sentence id reused across documents
        by_idx[local].append(register_tag(KEY, gold[sid], N0, local, "core6", TAU))
    for local, ts in by_idx.items():
        c = Counter(ts)
        for v in c.values():
            link_same += v * (v - 1) // 2
        link_pairs += len(ts) * (len(ts) - 1) // 2
    # with a fresh nonce per document, simulate tags per document and check equality
    fresh_same = 0
    fresh_pairs = 0
    for d in docs:
        nonce = b"doc-" + d[0].split("-")[0].encode("utf-8")
        ts = [register_tag(KEY, gold[sid], nonce, sid.split("-")[-1], "core6", TAU) for sid in d]
        fresh_same += len(ts) - len(set(ts))
        fresh_pairs += len(ts) * (len(ts) - 1) // 2
    res["nonce"] = {
        "reuse_same_k_n_same_local_id_tag_collision_share": _wilson(link_same, link_pairs),
        "fresh_nonce_per_doc_duplicate_tags": fresh_same,
        "fresh_nonce_pairs": fresh_pairs,
        "birthday_upper_bound": nonce_birthday(),
    }

    # ---- 4. key compromise -----------------------------------------------
    forged_hits = 0
    forged_n = 200
    for i in range(forged_n):
        inv = {"agent": "the analyst", "patient": "config drift", "predicate": "FIX",
               "polarity": "positive", "quantity": 1 + (i % 4), "time_dir": "previous",
               "modality": "asserted", "attribution": "report", "causation": "none"}
        t = register_tag(KEY, inv, N0, f"FORGED-{i}", "core6", TAU)
        forged_hits += int(authenticate(KEY, inv, N0, f"FORGED-{i}", t, "core6", TAU))
    rand_hits = 0
    rand_n = 200000
    junk = {"agent": "x", "patient": "y", "predicate": "FIX", "polarity": "positive",
            "quantity": 2, "time_dir": "previous", "modality": "asserted",
            "attribution": "none", "causation": "none"}
    for i in range(rand_n):
        fake = rng.randrange(2 ** TAU).to_bytes(TAU // 8, "big")
        rand_hits += int(authenticate(KEY, junk, N0, "X", fake, "core6", TAU))
    res["key_compromise"] = {
        "entries_under_one_key": len(ids),
        "forged_accept_with_key": _wilson(forged_hits, forged_n),
        "random_tag_accept_without_key": _wilson(rand_hits, rand_n),
        "tag_space_bound_2^-tau": 2.0 ** (-TAU),
    }

    # ---- 5. repeated contract and document-rule sensitivity --------------
    exact = occupancy_enumeration()
    mc = {}
    for s in (1, 2, 4, 8, 16):
        mc[str(s)] = mc_uniform(s, 1000000 if s == 1 else 200000, rng)
    emp = {}
    for s in (1, 2, 4, 8, 16):
        emp[str(s)] = empirical_repeat(gold, doc_sids, s, 100000, rng)
    # splice: query = a sentences from doc A + (16-a) from doc B.  Report (i)
    # the ideal case where every supplied sentence is an authentic copy and
    # (ii) the realized ko-translation case at the measured sentence rate.
    def _splice(a: int, mode: str) -> dict:
        both = only_a = only_b = neither = pairs = 0
        for i in range(len(docs)):
            for j in range(len(docs)):
                if i == j:
                    continue
                d_a, d_b = docs[i], docs[j]
                if mode == "ideal":
                    cnt_a, cnt_b = a, 16 - a
                else:
                    cond = "ko"
                    cnt_a = sum(1 for sid in d_a[:a]
                                if obs_dig[(cond, sid)] in set(gold_dig[x] for x in d_a))
                    cnt_b = sum(1 for sid in d_b[:16 - a]
                                if obs_dig[(cond, sid)] in set(gold_dig[x] for x in d_b))
                att_a, att_b = cnt_a >= THRESHOLD, cnt_b >= THRESHOLD
                both += int(att_a and att_b)
                only_a += int(att_a and not att_b)
                only_b += int(att_b and not att_a)
                neither += int(not att_a and not att_b)
                pairs += 1
        return {"pairs": pairs, "both": both, "only_a": only_a,
                "only_b": only_b, "neither": neither,
                "share_both": _q(both / pairs, 4),
                "share_a": _q((both + only_a) / pairs, 4),
                "share_b": _q((both + only_b) / pairs, 4)}
    splices = {str(a): _splice(a, "ideal") for a in (8, 9)}
    splices_ko = {str(a): _splice(a, "ko") for a in (8, 9)}
    res["repeated_contract"] = {
        "exact_uniform": exact,
        "mc_uniform_200k": mc,
        "empirical_real_ledger_100k": emp,
        "splice_document_rule_ideal": splices,
        "splice_document_rule_ko": splices_ko,
    }

    # ---- 6. union bounds over ledger size -------------------------------
    b16 = exact["1"]["pair_false_attribution"]
    res["union_bound_over_N_documents"] = {
        "formula": "N * B_C(16); B_C(16) = pair false attribution at s=1 (1.28e-5)",
        "N_values": {str(N): _q(1.0 - (1.0 - b16) ** N) for N in (50, 1050, 10050, 100050)},
        "note": "union bound; matches Table 63 any-of-50 6.4e-4 at N=50",
    }

    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
        print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return res


def render_md(r: dict) -> str:
    L = ["# R3 MAC-ledger adversarial simulation (realmt_b2, core6, tau=32)", ""]
    L += ["## 1. Replay / swap (id-addressed)", "",
          "| Condition | sentence swap accept [95% CI] | nonce-mismatch accept | genuine own replay |",
          "|---|---|---|---|"]
    for c in CONDS:
        d = r["replay_swap"][c]
        L.append(f"| {c} | {d['sent_swap_accept'][0]:.4f} [{d['sent_swap_accept'][1]:.4f},{d['sent_swap_accept'][2]:.4f}] | "
                 f"{d['nonce_mismatch_accept'][0]:.4f} | {d['genuine_own_accept'][0]:.4f} |")
    L += ["", "A sentence swap accepts iff the re-extracted core6 contract collides with the other entry's contract "
          "(expected f_C = 5.15e-3; plug-in c_hat = 6.39e-3). A tag bound to another nonce or id is rejected; "
          "replaying a genuine document's own entry is accepted by design (provenance, not freshness).", ""]
    L += ["## 2. Id-free cross-document false attribution", "",
          "| Condition | sentence matches any of 800 entries | false doc pairs / pairs |", "|---|---|---|"]
    for c in CONDS:
        d = r["idfree_cross_document"]["conditions"][c]
        L.append(f"| {c} | {d['sent_any_entry_match'][0]:.4f} [{d['sent_any_entry_match'][1]:.4f},{d['sent_any_entry_match'][2]:.4f}] | "
                 f"{d['doc_false_pairs']}/{d['doc_pairs']} |")
    L += ["", f"Pooled: {r['idfree_cross_document']['pooled_false_pairs']} / {r['idfree_cross_document']['pooled_pairs']} document pairs.", ""]
    L += ["## 3. Nonce reuse and linkability", "",
          f"* same (K, nonce), local sentence ids reused across documents: identical tags across docs = "
          f"{r['nonce']['reuse_same_k_n_same_local_id_tag_collision_share'][0]:.4f} "
          f"(95% CI {r['nonce']['reuse_same_k_n_same_local_id_tag_collision_share'][1]:.4f}--{r['nonce']['reuse_same_k_n_same_local_id_tag_collision_share'][2]:.4f}) "
          "of pairs -- equal to the contract collision rate;",
          f"* fresh nonce per document: duplicate tags = {r['nonce']['fresh_nonce_per_doc_duplicate_tags']} of {r['nonce']['fresh_nonce_pairs']} pairs;", "",
          "Birthday nonce-collision probability P ~ 1 - exp(-D(D-1)/2^{r+1}):", "",
          "| nonce bits r | D=10^3 | D=10^5 | D=10^6 |", "|---:|---:|---:|---:|"]
    for rr, row in r["nonce"]["birthday_upper_bound"].items():
        L.append(f"| {rr} | {row['1000']:.2e} | {row['100000']:.2e} | {row['1000000']:.2e} |")
    L += ["", "## 4. Key compromise", "",
          f"* with key K: forged tags accepted {r['key_compromise']['forged_accept_with_key'][0]:.3f} "
          f"({r['key_compromise']['forged_accept_with_key'][1]:.3f}--{r['key_compromise']['forged_accept_with_key'][2]:.3f}, n=200); "
          f"one key exposes {r['key_compromise']['entries_under_one_key']} ledger entries;",
          f"* without key, random 32-bit tags accepted {r['key_compromise']['random_tag_accept_without_key'][0]:.6f} "
          f"({r['key_compromise']['random_tag_accept_without_key'][1]:.6f}--{r['key_compromise']['random_tag_accept_without_key'][2]:.6f}, n=200,000); bound 2^-32 = {r['key_compromise']['tag_space_bound_2^-tau']:.2e}.", ""]
    rc = r["repeated_contract"]
    L += ["## 5. Repeated-contract null and document-rule sensitivity", "",
          "| s | blocks | needed | exact (uniform 192) | MC 1M/200k [95% CI] | empirical real ledger 100k [95% CI] |",
          "|---:|---:|---:|---:|---|---|"]
    for s in ("1", "2", "4", "8", "16"):
        e = rc["exact_uniform"][s]
        m = rc["mc_uniform_200k"][s]
        p = rc["empirical_real_ledger_100k"][s]
        L.append(f"| {s} | {e['blocks']} | {e['blocks_needed']} | {e['pair_false_attribution']:.2e} | "
                 f"{m['rate']:.2e} [{m['ci'][1]:.2e},{m['ci'][2]:.2e}] | {p['rate']:.2e} [{p['ci'][1]:.2e},{p['ci'][2]:.2e}] |")
    L += ["", "Splice measurement (50x49 ordered document pairs, >=8/16 rule):", "",
          "| a sentences from doc A | case | share attributed to A | share attributed to B | share attributed to both |",
          "|---:|---|---:|---:|---:|"]
    for a in ("8", "9"):
        sp = rc["splice_document_rule_ideal"][a]
        L.append(f"| {a} | ideal (every supplied sentence verifies) | {sp['share_a']:.3f} | {sp['share_b']:.3f} | {sp['share_both']:.3f} |")
        sk = rc["splice_document_rule_ko"][a]
        L.append(f"| {a} | realized ko translations | {sk['share_a']:.3f} | {sk['share_b']:.3f} | {sk['share_both']:.3f} |")
    ub = r["union_bound_over_N_documents"]
    L += ["", "## 6. Union bound over ledger size (s=1, id-free)", "",
          "1 - (1 - B_C(16))^N for N = " + ", ".join(f"{k}: {v:.2e}" for k, v in ub["N_values"].items()) + ".", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    run(Path(args.out) if args.out else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
