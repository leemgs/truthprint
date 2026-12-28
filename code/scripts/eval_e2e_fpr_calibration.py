#!/usr/bin/env python3
"""End-to-end false-positive calibration of meaning-digest provenance.

The paper's Proposition on fresh-input acceptance bounds one candidate tag
check (``2^-tau`` per key--nonce pair, ``Q 2^-tau`` over ``Q`` tested pairs).
It is *not* an end-to-end false-positive rate: a deployed verifier also

  (1) runs a **parser search** over a text, yielding ``q >= 1`` candidate
      invariant records (ambiguity ties, extractor variants, language
      variants, ...);
  (2) tests **several key--nonce pairs** ``Q`` (key ring x bounded
      nonce/time-bucket search);
  (3) for the in-text carrier path, reports a statistical **fallback score**
      ``z = (k - 0.5 n) / sqrt(0.25 n)`` when the MAC does not verify.

This script measures all three pieces on the committed **real** data, offline
and deterministically (no model, no network, no API):

  A. Semantic floor under multi-candidate parser search on the 4,800 real
     NLLB translations (``paper/results/realmt_b2``) against the 800 released
     gold ledger entries.  Null trial = (translated sentence, unrelated gold
     entry), all 800 x 799 pairs per condition, for five candidate-parser
     policies: the reference single parser, field-ambiguity enumeration, the
     canonicalization/extended extractor variants, all-six-language search,
     and their union.  Reports sentence-level FPR (Wilson CI), the fraction of
     queries matching any unrelated entry, and document-level id-free false
     attribution under the >=50% document rule.

  B. Tag-guess scaling with the number of tested key--nonce pairs Q on the
     real core6 digests: registered tags are real HMAC-SHA256 outputs under
     the reference pair (K0, n0); the verifier tests Q = 1/4/16/64 pairs
     (4 keys x 16 nonces).  Because 2^-32 is unresolvable with ~4M trials,
     the same HMAC outputs are also truncated to 8/16/24 bits (``tau'``) to
     verify the 2^-tau law empirically; at tau = 32 the measurement reports
     zero accidental tag matches with an exact one-sided upper bound.

  C. Fallback-score calibration: the real ``Truthprint`` codec
     (code [96, 48], msg_len 16, tag_bits 32) run on carrier observations
     parsed from the 800 real clean template sentences under H0 (a random key
     and nonce; no carrier was chosen with the key).  Reports the null
     distribution of ``z`` and of the k-adjusted residual statistic
     ``z_corr = (matches - k - (n-k)/2) / sqrt((n-k)/4)``.

Outputs ``<out>.json`` / ``<out>.md``.  Every number is recomputed from the
committed corpus; no measurement comes from a simulated or fabricated label.

Usage:
    python3 scripts/eval_e2e_fpr_calibration.py \
        --folder ../paper/results/realmt_b2 --out ../paper/results/e2e_fpr_calibration
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import itertools
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import truthprint.multilingual as ml  # noqa: E402
from truthprint.multilingual import extract_invariants, FIELDS, LANGS  # noqa: E402
from truthprint.canonical import extract_invariants_canonical  # noqa: E402
from truthprint.multilingual_ext import extract_invariants as extract_ext  # noqa: E402
from truthprint.provenance import CONTRACTS, contract_digest  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

REFERENCE_KEY = b"truthprint-challenge-key-01234567"[:32]
REFERENCE_NONCE = b"prov-nonce-01"
_LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
CONDS = ("ar", "de", "hi", "ko", "rt", "zh")
POLICIES = ("single", "ambig", "variants", "langs", "all")
TAU_BITS = (8, 16, 24, 32)
Q_LEVELS = (1, 4, 16, 64)
N_KEYS, N_NONCES = 4, 16


# --------------------------------------------------------------------------- #
# Candidate parser search
# --------------------------------------------------------------------------- #
def _matched_values(text_norm: str, table: dict, lang: str) -> list:
    """All field values whose lexicon markers occur in ``text_norm``."""
    return [value for value, langmap in table.items()
            if any(m in text_norm for m in langmap.get(lang, []))]


def ambiguous_candidates(text: str, lang: str) -> list[dict]:
    """Every field assignment consistent with the frozen lexicon's markers.

    ``extract_invariants`` commits to the first matching lexicon marker per
    field.  A multi-candidate parser instead returns each tied value, so a
    field with two markers (e.g. two time phrases) yields two candidate
    records.  The frozen record itself is always one of the candidates.
    """
    norm = text.lower() if lang in ("en", "de") else text
    padded = f" {norm} "
    per: dict[str, list] = {}
    per["agent"] = _matched_values(norm, ml._AGENT, lang) or [None]
    per["patient"] = _matched_values(norm, ml._PATIENT, lang) or [None]
    per["predicate"] = ["FIX"] if any(m in norm for m in ml._FIX.get(lang, [])) else [None]
    per["polarity"] = ["negative"] if any(m in padded for m in ml._NEG.get(lang, [])) else ["positive"]
    qtext = norm
    for tv in ml._TIME.values():
        for tm in tv.get(lang, []):
            qtext = qtext.replace(tm, " ")
    digits = qtext.translate(ml._ARABIC_DIGITS)
    qs = [int(m.group()) for m in re.finditer(r"\d+", digits)]
    if not qs:
        qs = sorted({v for w, v in ml._NUMWORD.get(lang, {}).items() if w in qtext})
    per["quantity"] = qs or [1]
    per["time_dir"] = _matched_values(norm, ml._TIME, lang) or [None]
    poss = any(m in norm for m in ml._MOD_POSSIBLE.get(lang, []))
    nec = any(m in norm for m in ml._MOD_NECESSARY.get(lang, []))
    per["modality"] = (["possible"] if poss else []) + (["necessary"] if nec else []) or ["asserted"]
    per["attribution"] = _matched_values(norm, ml._ATTR, lang) or ["none"]
    per["causation"] = _matched_values(norm, ml._CAUSE, lang) or ["none"]
    keys = ["agent", "patient", "predicate", "polarity", "quantity",
            "time_dir", "modality", "attribution", "causation"]
    cands = []
    for combo in itertools.product(*[per[k] for k in keys]):
        cands.append(dict(zip(keys, combo)))
        if len(cands) >= 16:
            break
    return cands


def candidate_records(text: str, lang: str) -> dict[str, list[dict]]:
    """Candidate invariant records per parser-search policy.

    * ``single``   -- frozen Stage-2 lexicon, known language (q = 1; the
                      reference setting of ``eval_provenance.py``).
    * ``ambig``    -- ``single`` + field-ambiguity candidates.
    * ``variants`` -- ``single`` + canonicalizer (surface / canonical /
                      extended) and the extended-coverage lexicon.
    * ``langs``    -- frozen lexicon tried under all six language settings.
    * ``all``      -- union of all of the above.
    """
    base = extract_invariants(text, lang)
    amb = ambiguous_candidates(text, lang)
    vars_ = [extract_invariants_canonical(text, lang, lv)
             for lv in ("surface", "canonical", "extended")]
    vars_.append(extract_ext(text, lang))
    langs = [extract_invariants(text, ll) for ll in LANGS]
    return {
        "single": [base],
        "ambig": [base] + amb,
        "variants": [base] + vars_,
        "langs": langs,
        "all": [base] + amb + vars_ + langs,
    }


def _read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def load_closed(folder: Path):
    gold: dict[str, dict] = {}
    docs: dict[str, list[str]] = defaultdict(list)
    docs_of: dict[str, str] = {}
    for r in _read_jsonl(folder / "01_source_items.jsonl"):
        for f in r["facts"]:
            gold[f["sent_id"]] = {k: f[k] for k in FIELDS}
            docs[r["doc_id"]].append(f["sent_id"])
            docs_of[f["sent_id"]] = r["doc_id"]
    trs = _read_jsonl(folder / "02_transformations.jsonl")
    return gold, docs, docs_of, trs


# --------------------------------------------------------------------------- #
# A. Semantic floor under multi-candidate parser search
# --------------------------------------------------------------------------- #
def semantic_floor(gold: dict, docs: dict, trs: list[dict]) -> dict:
    """Null FPR for every (contract, parser policy).

    A null trial is a (translated sentence, registered gold entry) pair whose
    sentences differ: 4,800 x 799 = 3,835,200 trials per contract.  A trial
    accepts iff any candidate record's contract digest equals the entry's gold
    digest (the contract collision, Proposition ``prop:floor``) -- at tau = 32
    the tag term is <= Q 2^-32 and is measured separately in Part B.
    """
    out: dict = {}
    # pre-compute candidate records once per translation
    cands = {}
    for t in trs:
        cond = t["transform_id"].rsplit("-", 1)[-1]
        lang = _LANG[cond]
        cands[(t["transform_id"], t["doc_id"], t["sent_id"])] = candidate_records(
            t["output_text"], lang)
    # candidate-record set sizes (policy q)
    qstats = {}
    for p in POLICIES:
        sizes = []
        for (tid, doc, sid), bypol in cands.items():
            recs = {tuple(r.get(k) for k in FIELDS) for r in bypol[p]}
            sizes.append(len(recs))
        qstats[p] = {"mean_q": round(sum(sizes) / len(sizes), 4),
                     "max_q": max(sizes),
                     "texts_with_q_gt_1": sum(1 for s in sizes if s > 1),
                     "n_texts": len(sizes)}
    out["candidate_set_sizes"] = qstats

    for cname in ("core6", "robust7", "full9"):
        fields = CONTRACTS[cname]
        gdig = {sid: contract_digest(g, fields) for sid, g in gold.items()}
        n_gold = len(gold)
        gold_count = Counter(gdig.values())
        dig_docs = defaultdict(set)
        for sid, d in gdig.items():
            dig_docs[d].add(docs_of_map[sid])
        res = {"fields": fields, "n_gold": n_gold,
               "trials_total": len(trs) * (n_gold - 1), "policies": {}}
        for p in POLICIES:
            hits = 0
            query_any = 0
            nq = 0
            per_cond = defaultdict(lambda: [0, 0])
            # document-level id-free (>= 50% document rule, unordered)
            doc_hits = defaultdict(int)  # (cond, qdoc) -> {rdoc: count} flattened below
            by_doc_cond = defaultdict(lambda: defaultdict(int))
            for (tid, doc, sid), bypol in cands.items():
                cond = tid.rsplit("-", 1)[-1]
                digs = frozenset(contract_digest(r, fields) for r in bypol[p])
                h = sum(gold_count.get(d, 0) for d in digs)
                own = 1 if gdig[sid] in digs else 0
                h -= own
                hits += h
                query_any += (h > 0)
                nq += 1
                per_cond[cond][0] += h
                per_cond[cond][1] += n_gold - 1
                hit_docs = set()
                for d in digs:
                    hit_docs |= dig_docs.get(d, set())
                for rd in hit_docs:
                    by_doc_cond[(cond, doc)][rd] += 1
            pairs = 0
            fa_pairs = 0
            any_false = 0
            n_qdoc = 0
            for cond in CONDS:
                for qdoc in docs:
                    pairs += len(docs) - 1
                    got = {rd for rd, c in by_doc_cond[(cond, qdoc)].items()
                           if rd != qdoc and c >= 8}
                    fa_pairs += len(got)
                    any_false += bool(got)
                    n_qdoc += 1
            fp, lo, hi = wilson_ci(hits, nq * (n_gold - 1))
            res["policies"][p] = {
                "sentence_null_trials": nq * (n_gold - 1),
                "sentence_null_accepts": hits,
                "sentence_fpr": [round(fp, 6), round(lo, 6), round(hi, 6)],
                "queries_with_any_unrelated_match": [query_any, nq, round(query_any / nq, 4)],
                "doc_pairs": pairs,
                "doc_false_pairs": fa_pairs,
                "doc_fpr_per_pair": [round(x, 7) for x in wilson_ci(fa_pairs, pairs)],
                "query_docs_with_any_false_doc": [any_false, n_qdoc, round(any_false / n_qdoc, 4)],
                "sentence_fpr_by_condition": {
                    c: round(per_cond[c][0] / per_cond[c][1], 6) for c in CONDS},
            }
        out[cname] = res
    return out


# --------------------------------------------------------------------------- #
# B. Tested key--nonce pairs and tag truncation on real HMACs
# --------------------------------------------------------------------------- #
def _keys_and_nonces():
    keys = [REFERENCE_KEY] + [hashlib.sha256(f"truthprint-e2e-key-{j}".encode()).digest()
                              for j in range(1, N_KEYS)]
    nonces = [REFERENCE_NONCE] + [f"prov-nonce-{j:02d}".encode()
                                  for j in range(2, N_NONCES + 1)]
    return keys, nonces


def _binom_logpmf(k: int, n: int, p: float) -> float:
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
            + k * math.log(p) + (n - k) * math.log1p(-p))


def _binom_exact_tests(n: int, k: int, p: float) -> tuple[float, float, float]:
    """Exact binomial tails for K ~ Binomial(n, p) observed at k.

    Returns (p_lower = P(K <= k), p_upper = P(K >= k), p_two_sided), where the
    two-sided value sums every outcome no more likely than k (the standard
    exact-test convention; matches scipy.stats.binomtest to <1e-9).  The sum
    runs outward from the mode so no probability underflows.
    """
    if p <= 0.0:
        return (1.0 if k >= 0 else 0.0, 1.0 if k <= 0 else 0.0, 1.0)
    if p >= 1.0:
        return (1.0 if k >= n else 0.0, 1.0 if k <= n else 0.0, 1.0)
    mode = min(n, max(0, int(math.floor((n + 1) * p))))
    sd = math.sqrt(max(n * p * (1.0 - p), 1e-12))
    span = int(math.ceil(12.0 * sd + 40))
    lo = min(max(0, mode - span), max(0, k - span))
    hi = max(min(n, mode + span), min(n, k + span))
    l0 = _binom_logpmf(mode, n, p)
    pm = {j: math.exp(_binom_logpmf(j, n, p) - l0) for j in range(lo, hi + 1)}
    tot = sum(pm.values())
    p_lower = sum(v for j, v in pm.items() if j <= k) / tot
    p_upper = sum(v for j, v in pm.items() if j >= k) / tot
    pk = pm.get(k, 0.0)
    p_two = sum(v for v in pm.values() if v <= pk * (1.0 + 1e-7)) / tot
    return (min(1.0, p_lower), min(1.0, p_upper), min(1.0, p_two))


def tag_guess_scaling(gold: dict, trs: list[dict]) -> dict:
    """Null tag-accept rate over Q tested key--nonce pairs, tau' in 8..32.

    Registered ledger: 800 gold core6 records under the reference pair
    (K0, n0), tag = HMAC-SHA256(K0, digest || n0 || sent_id).  Query: the
    4,800 single-parser extracted records of the translations.  Trials with a
    digest equal to the entry's own gold digest are *semantic collisions*
    (Part A) and are excluded here.

    The 4,800 translations collapse to a few hundred distinct extracted
    digests, so the same HMAC comparison repeats across translations.  A
    translation-weighted count (sum of multiplicities ww, 3,819,470) is
    therefore NOT an independent trial count: its variance is
    sum(ww^2) q(1-q).  We report both: the weighted counts (keys ``observed``,
    ``expected``, ``z``) and the independent unit -- one Bernoulli trial per
    distinct (digest, gold entry) comparison (keys ``observed_distinct``,
    ``expected_distinct``, ``z_distinct``, exact binomial p-values).
    """
    fields = CONTRACTS["core6"]
    gdig = {sid: contract_digest(g, fields) for sid, g in gold.items()}
    sids = sorted(gold)
    nd = Counter()
    n_e_d = defaultdict(Counter)
    for t in trs:
        lang = _LANG[t["transform_id"].rsplit("-", 1)[-1]]
        d = contract_digest(extract_invariants(t["output_text"], lang), fields)
        nd[d] += 1
        n_e_d[t["sent_id"]][d] += 1

    keys, nonces = _keys_and_nonces()
    pair_idx = [(ki, ni) for ki in range(N_KEYS) for ni in range(N_NONCES)]
    qsets = {
        "1": [0],
        "4": list(range(4)),                      # K0 x nonces 0..3
        "16": [ki * N_NONCES + ni for ki in range(4) for ni in range(4)],
        "64": list(range(len(pair_idx))),            # 4 keys x 16 nonces
    }
    taus = list(TAU_BITS)
    nbytes = {t: t // 8 for t in taus}
    reg = {s: hmac.digest(keys[0], gdig[s] + nonces[0] + s.encode(), "sha256")
           for s in sids}

    obs = {t: {q: 0 for q in qsets} for t in taus}
    obs_d = {t: {q: 0 for q in qsets} for t in taus}
    trials = 0
    sum_w2 = 0
    active_pairs = 0
    semantic_distinct = 0
    max_w = 0
    for d, w in nd.items():
        for s in sids:
            ww = w - n_e_d[s].get(d, 0)
            if ww <= 0:
                continue
            if d == gdig[s]:
                semantic_distinct += 1
                continue
            trials += ww
            sum_w2 += ww * ww
            active_pairs += 1
            max_w = max(max_w, ww)
            r = reg[s]
            mask = {t: 0 for t in taus}
            for pi, (ki, ni) in enumerate(pair_idx):
                c = hmac.digest(keys[ki], d + nonces[ni] + s.encode(), "sha256")
                for t in taus:
                    if c[:nbytes[t]] == r[:nbytes[t]]:
                        mask[t] |= (1 << pi)
            for t in taus:
                m = mask[t]
                for q, qidx in qsets.items():
                    if any(m & (1 << pi) for pi in qidx):
                        obs[t][q] += ww
                        obs_d[t][q] += 1

    rows = {}
    for t in taus:
        rows[str(t)] = {}
        for q in qsets:
            Q = int(q)
            p_one = 2.0 ** (-t)
            q_any = 1.0 - (1.0 - p_one) ** Q
            exp = trials * q_any
            var = sum_w2 * q_any * (1.0 - q_any)
            sd = math.sqrt(var) if var > 0 else 0.0
            o = obs[t][q]
            exp_d = active_pairs * q_any
            var_d = active_pairs * q_any * (1.0 - q_any)
            sd_d = math.sqrt(var_d) if var_d > 0 else 0.0
            o_d = obs_d[t][q]
            p_low, p_up, p_two = _binom_exact_tests(active_pairs, o_d, q_any)
            rows[str(t)][q] = {
                "observed": o, "expected": round(exp, 3),
                "ratio": round(o / exp, 4) if exp > 0 else None,
                "z": round((o - exp) / sd, 2) if sd > 0 else None,
                "fpr": o / trials,
                "observed_distinct": o_d,
                "expected_distinct": round(exp_d, 4),
                "ratio_distinct": round(o_d / exp_d, 4) if exp_d > 0 else None,
                "z_distinct": round((o_d - exp_d) / sd_d, 2) if sd_d > 0 else None,
                "fpr_distinct": o_d / active_pairs,
                "p_lower_distinct": p_low,
                "p_upper_distinct": p_up,
                "p_two_sided_distinct": p_two,
                "predicted_fpr": q_any,
            }
    # exact one-sided 95% upper bound for 0 observed events (Clopper-Pearson)
    ub_zero = 1.0 - 0.05 ** (1.0 / trials)
    ub_zero_distinct = 1.0 - 0.05 ** (1.0 / active_pairs)
    return {"contract": "core6", "tag_bits": 32, "keys": N_KEYS, "nonces": N_NONCES,
            "tag_guess_trials": trials, "sum_w2": sum_w2,
            "distinct_extracted_digests": len(nd),
            "active_distinct_pairs": active_pairs,
            "semantic_collision_distinct_pairs": semantic_distinct,
            "weighted_mean_multiplicity": round(trials / active_pairs, 2) if active_pairs else None,
            "weighted_max_multiplicity": max_w,
            "semantic_collision_trials_excluded": len(trs) * (len(gold) - 1) - trials,
            "rows": rows,
            "tau32_zero_upper_bound_95": ub_zero,
            "tau32_zero_upper_bound_95_distinct": ub_zero_distinct,
            "predicted_tau32_q64": 64 * 2.0 ** -32}
    fields = CONTRACTS["core6"]
    gdig = {sid: contract_digest(g, fields) for sid, g in gold.items()}
    sids = sorted(gold)
    nd = Counter()
    n_e_d = defaultdict(Counter)
    for t in trs:
        lang = _LANG[t["transform_id"].rsplit("-", 1)[-1]]
        d = contract_digest(extract_invariants(t["output_text"], lang), fields)
        nd[d] += 1
        n_e_d[t["sent_id"]][d] += 1

    keys, nonces = _keys_and_nonces()
    pairs = [(ki, ni) for ki in range(N_KEYS) for ni in range(N_NONCES)]
    qsets = {
        "1": [0],
        "4": list(range(4)),                      # K0 x nonces 0..3
        "16": [ki * N_NONCES + ni for ki in range(4) for ni in range(4)],
        "64": list(range(len(pairs))),            # 4 keys x 16 nonces
    }
    taus = list(TAU_BITS)
    nbytes = {t: t // 8 for t in taus}
    reg = {s: hmac.digest(keys[0], gdig[s] + nonces[0] + s.encode(), "sha256")
           for s in sids}

    obs = {t: {q: 0 for q in qsets} for t in taus}
    trials = 0
    sum_w2 = 0
    for d, w in nd.items():
        for s in sids:
            ww = w - n_e_d[s].get(d, 0)
            if d == gdig[s] or ww <= 0:
                continue
            trials += ww
            sum_w2 += ww * ww
            r = reg[s]
            mask = {t: 0 for t in taus}
            for pi, (ki, ni) in enumerate(pairs):
                c = hmac.digest(keys[ki], d + nonces[ni] + s.encode(), "sha256")
                for t in taus:
                    if c[:nbytes[t]] == r[:nbytes[t]]:
                        mask[t] |= (1 << pi)
            for t in taus:
                m = mask[t]
                for q, qidx in qsets.items():
                    if any(m & (1 << pi) for pi in qidx):
                        obs[t][q] += ww

    rows = {}
    for t in taus:
        rows[str(t)] = {}
        for q in qsets:
            Q = int(q)
            p_one = 2.0 ** (-t)
            q_any = 1.0 - (1.0 - p_one) ** Q
            exp = trials * q_any
            var = sum_w2 * q_any * (1.0 - q_any)
            sd = math.sqrt(var) if var > 0 else 0.0
            o = obs[t][q]
            rows[str(t)][q] = {
                "observed": o, "expected": round(exp, 3),
                "ratio": round(o / exp, 4) if exp > 0 else None,
                "z": round((o - exp) / sd, 2) if sd > 0 else None,
                "fpr": o / trials,
                "predicted_fpr": q_any,
            }
    # exact one-sided 95% upper bound for 0 observed events (Clopper-Pearson)
    ub_zero = 1.0 - 0.05 ** (1.0 / trials)
    return {"contract": "core6", "tag_bits": 32, "keys": N_KEYS, "nonces": N_NONCES,
            "tag_guess_trials": trials, "sum_w2": sum_w2,
            "semantic_collision_trials_excluded": len(trs) * (len(gold) - 1) - trials,
            "rows": rows,
            "tau32_zero_upper_bound_95": ub_zero,
            "predicted_tau32_q64": 64 * 2.0 ** -32}


# --------------------------------------------------------------------------- #
# C. Fallback score calibration (in-text carrier path)
# --------------------------------------------------------------------------- #
def fallback_calibration(folder: Path, n_docs: int = 2000,
                         doc_len: int = 48, seed: int = 20261222) -> dict:
    """Null distribution of the Eq. (zscore) fallback on real carrier observations.

    Carrier bits are parsed (``truthprint.challenge.parse``) from the 800 real
    clean template sentences of ``realmt_b2`` (voice bit, time-position bit).
    A null document draws 48 sentences (96 binary carriers) with replacement
    and is scored by the real ``Truthprint`` codec (msg_len 16, tag_bits 32,
    code [96, 48]) with a key and nonce that never chose its carriers.
    """
    from truthprint import challenge as ch
    from truthprint.core import Truthprint

    src = _read_jsonl(folder / "01_source_items.jsonl")
    sents = []
    for d in src:
        for _sid, text in sorted(d["watermarked_text"].items()):
            fact, opts = ch.parse(text)
            sents.append((fact, opts[0][0], opts[1][0]))
    voice = [s[1] for s in sents]
    tpos = [s[2] for s in sents]

    k_bits = 16 + 32                      # msg_len + tag_bits
    n_carriers = 2 * doc_len              # 96
    key = b"truthprint-e2e-fallback-key-0123"[:32]
    tp = Truthprint(key, msg_len=16, tag_bits=32, code_n=n_carriers,
                    code_seed=0xC0FFEE)
    rng = random.Random(seed)
    out = {"doc_len_sentences": doc_len, "n_carriers": n_carriers,
           "k_bits": k_bits, "n_docs": n_docs,
           "source_sentences": len(sents),
           "carrier_bits": {"voice_passive_share": round(sum(voice) / len(voice), 4),
                            "time_end_share": round(sum(tpos) / len(tpos), 4)},
           "conditions": {}}
    for label, erase_prob in (("no_erasure", 0.0), ("erasure_25pct", 0.25)):
        zs, corr, nrels = [], [], []
        decoded = attributed = 0
        for _ in range(n_docs):
            idx = [rng.randrange(len(sents)) for _ in range(doc_len)]
            facts = [sents[i][0] for i in idx]
            opts = []
            for i in idx:
                opts += [sents[i][1], sents[i][2]]
            nonce = bytes(rng.randrange(256) for _ in range(12))
            mask = None
            if erase_prob > 0:
                mask = [rng.random() < erase_prob for _ in range(n_carriers)]
            res = tp.detect(ch.doc_invariants(facts), opts, nonce, erasure_mask=mask)
            decoded += res.decoded
            attributed += res.attributed
            n = res.reliable_carriers
            nrels.append(n)
            if res.decoded:
                zs.append(res.z_score)
                matches = res.z_score * math.sqrt(0.25 * n) + 0.5 * n
                if n > k_bits:
                    corr.append((matches - k_bits - 0.5 * (n - k_bits))
                                / math.sqrt(0.25 * (n - k_bits)))
                else:
                    corr.append(0.0)
            else:
                zs.append(0.0)
                corr.append(0.0)

        def _stats(v):
            s = sorted(v)
            m = sum(s) / len(s)
            sd = math.sqrt(sum((x - m) ** 2 for x in s) / len(s))
            q = lambda f: s[min(len(s) - 1, int(f * (len(s) - 1)))]  # noqa: E731
            return {"mean": round(m, 4), "sd": round(sd, 4),
                    "min": round(s[0], 4), "q01": round(q(0.01), 4),
                    "q99": round(q(0.99), 4), "max": round(s[-1], 4),
                    "frac_at_or_above_2.326": round(
                        sum(1 for x in s if x >= 2.326) / len(s), 4)}

        nrel_mean = sum(nrels) / len(nrels)
        out["conditions"][label] = {
            "erase_prob": erase_prob,
            "decoded_frac": round(decoded / n_docs, 4),
            "attributed_frac": round(attributed / n_docs, 4),
            "mean_reliable_carriers": round(nrel_mean, 2),
            "z_nominal_h0": {"mean": round(k_bits / math.sqrt(nrel_mean), 4),
                             "sd": round(math.sqrt(max(0.0, 1 - k_bits / nrel_mean)), 4)},
            "z_measured": _stats(zs),
            "z_corrected_measured": _stats(corr),
        }
    return out


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #
def _ci(t) -> str:
    return f"{t[0]:.4f} [{t[1]:.4f},{t[2]:.4f}]"


def _render_rows(res: dict) -> str:
    """Clean Markdown tables (kept separate from :func:`render` for clarity)."""
    L = ["# End-to-end false-positive calibration (measured on committed real data)",
         "",
         "Offline, deterministic re-scoring of the committed real NLLB run "
         "(`paper/results/realmt_b2/`; 800 gold facts, 50 documents x 16 sentences, "
         "4,800 translations in six conditions) with the repo's Stage-2 lexicon, "
         "canonicalizer, extended lexicon, keyed tags and `Truthprint` codec. "
         "No model, no network, no new label.", ""]
    sf = res["semantic_floor"]
    L += ["## A. Semantic floor under multi-candidate parser search (tau = 32, one key--nonce pair)",
          "", "Candidate-record set size per translated sentence:", "",
          "| Policy | mean q | max q | sentences with q > 1 |",
          "|---|---:|---:|---:|"]
    for p, v in sf["candidate_set_sizes"].items():
        L.append(f"| {p} | {v['mean_q']:.3f} | {v['max_q']} | {v['texts_with_q_gt_1']}/{v['n_texts']} |")
    L.append("")
    for cname in ("core6", "robust7", "full9"):
        c = sf[cname]
        L += [f"### Contract `{cname}`", "",
              "| Policy | sentence null trials | accepts | sentence FPR [95% CI] | queries matching any unrelated entry "
              "| doc pairs | doc pairs falsely attributed | doc FPR per pair [95% CI] |",
              "|---|---:|---:|---|---|---:|---:|---|"]
        for p in POLICIES:
            v = c["policies"][p]
            qm = v["queries_with_any_unrelated_match"]
            L.append(f"| {p} | {v['sentence_null_trials']} | {v['sentence_null_accepts']} | "
                     f"{_ci(v['sentence_fpr'])} | {qm[0]}/{qm[1]} ({qm[2]:.4f}) | "
                     f"{v['doc_pairs']} | {v['doc_false_pairs']} | "
                     f"{v['doc_fpr_per_pair'][0]:.2e} "
                     f"[{v['doc_fpr_per_pair'][1]:.2e},{v['doc_fpr_per_pair'][2]:.2e}] |")
        L.append("")
    tg = res["tag_guess_scaling"]
    L += ["## B. Tag-guess scaling with Q tested key--nonce pairs (real HMAC-SHA256, core6)",
          "",
          f"Translation-weighted non-collision null trials: {tg['tag_guess_trials']} "
          f"(semantic-collision weighted trials {tg['semantic_collision_trials_excluded']} excluded). "
          f"The 4,800 translations collapse to {tg['distinct_extracted_digests']} distinct extracted "
          f"digests, so the independent unit is one Bernoulli comparison per distinct "
          f"(digest, gold entry) pair: {tg['active_distinct_pairs']} active non-collision pairs "
          f"({tg['semantic_collision_distinct_pairs']} distinct semantic-collision pairs excluded; "
          f"multiplicity mean {tg['weighted_mean_multiplicity']}, max {tg['weighted_max_multiplicity']}). "
          f"Ledger registered under (K0, n0); {tg['keys']} keys x {tg['nonces']} nonces = 64 pairs; "
          "nested Q levels. The same HMAC outputs are truncated to tau' bits so the 2^-tau law is measurable.",
          "",
          "| tau' | Q | obs distinct | exp distinct | obs/exp | z | p_lower | p_upper | p_two | FPR (distinct) | predicted FPR |",
          "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for t in ("8", "16", "24", "32"):
        for q in ("1", "4", "16", "64"):
            r = tg["rows"][t][q]
            ratio = "--" if r["ratio_distinct"] is None else f"{r['ratio_distinct']:.3f}"
            zs = "--" if r["z_distinct"] is None else f"{r['z_distinct']:.2f}"
            L.append(f"| {t} | {q} | {r['observed_distinct']} | {r['expected_distinct']:.1f} | {ratio} | "
                     f"{zs} | {r['p_lower_distinct']:.3g} | {r['p_upper_distinct']:.3g} | "
                     f"{r['p_two_sided_distinct']:.3g} | {r['fpr_distinct']:.3e} | "
                     f"{r['predicted_fpr']:.3e} |")
    L += ["",
          "Translation-weighted counts (not independent; variance sum w^2 q(1-q)):",
          "",
          "| tau' | Q | observed | expected | obs/exp | z (cluster-robust) |",
          "|---:|---:|---:|---:|---:|---:|"]
    for t in ("8", "16", "24", "32"):
        for q in ("1", "4", "16", "64"):
            r = tg["rows"][t][q]
            ratio = "--" if r["ratio"] is None else f"{r['ratio']:.3f}"
            zs = "--" if r["z"] is None else f"{r['z']:.2f}"
            L.append(f"| {t} | {q} | {r['observed']} | {r['expected']:.1f} | {ratio} | {zs} |")
    L += ["",
          f"At tau = 32 no accidental tag match occurred in {tg['active_distinct_pairs']} distinct "
          f"non-collision comparisons ({tg['tag_guess_trials']} translation-weighted trials) "
          f"for Q up to 64 (predicted {tg['predicted_tau32_q64']:.2e} per comparison); the exact "
          f"one-sided 95% upper bound for 0 events is {tg['tau32_zero_upper_bound_95_distinct']:.2e} "
          f"per comparison (the translation-weighted bound {tg['tau32_zero_upper_bound_95']:.2e} "
          f"would assume independent repeats that do not hold).", ""]
    fb = res["fallback_calibration"]
    L += ["## C. Fallback score calibration (in-text carrier path, real parsed carrier observations)",
          "",
          f"Carrier bits parsed from {fb['source_sentences']} real clean template sentences "
          f"(voice-passive share {fb['carrier_bits']['voice_passive_share']}, time-end share "
          f"{fb['carrier_bits']['time_end_share']}); null documents of {fb['doc_len_sentences']} "
          f"sentences = {fb['n_carriers']} carriers, code [96,48] (k = {fb['k_bits']}), "
          f"{fb['n_docs']} seeded documents per condition; random key/nonce that never chose the carriers.", "",
          "| Condition | decoded | mean reliable n | H0 z model (mean, sd) | measured z (mean, sd) | z: min / q01 / q99 | z >= 2.326 (nominal 1% cut) | corrected z (mean, sd) | corrected z q99 | corrected z >= 2.326 |",
          "|---|---:|---:|---|---|---|---|---|---|---|"]
    for label, c in fb["conditions"].items():
        z = c["z_measured"]
        zc = c["z_corrected_measured"]
        L.append(f"| {label} | {c['decoded_frac']:.4f} | {c['mean_reliable_carriers']:.1f} | "
                 f"({c['z_nominal_h0']['mean']:.2f}, {c['z_nominal_h0']['sd']:.2f}) | "
                 f"({z['mean']:.3f}, {z['sd']:.3f}) | {z['min']:.2f} / {z['q01']:.2f} / {z['q99']:.2f} | "
                 f"{z['frac_at_or_above_2.326']:.4f} | ({zc['mean']:.3f}, {zc['sd']:.3f}) | "
                 f"{zc['q99']:.3f} | {zc['frac_at_or_above_2.326']:.4f} |")
    L += ["",
          "The nominal model `z ~ N(0,1)` does not hold once the ECC decoder has fitted k of the n "
          "reliable carrier equations: k matches are guaranteed and only the remaining n-k rows are "
          "free, so the null mean of z is k/sqrt(n) and its sd is sqrt(1-k/n). The k-adjusted "
          "residual statistic (n-k degrees of freedom) restores the nominal N(0,1) null.", ""]
    return "\n".join(L)


def run(folder: Path) -> dict:
    global docs_of_map
    gold, docs, docs_of_map, trs = load_closed(folder)
    return {
        "config": {"folder": str(folder.name), "contracts": list(CONTRACTS),
                   "policies": list(POLICIES), "tau_bits": list(TAU_BITS),
                   "q_levels": list(Q_LEVELS), "n_keys": N_KEYS, "n_nonces": N_NONCES},
        "semantic_floor": semantic_floor(gold, docs, trs),
        "tag_guess_scaling": tag_guess_scaling(gold, trs),
        "fallback_calibration": fallback_calibration(folder),
    }


docs_of_map: dict[str, str] = {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="../paper/results/realmt_b2")
    ap.add_argument("--out", default=None,
                    help="write <out>.json and <out>.md")
    args = ap.parse_args()
    res = run(Path(args.folder))
    md = _render_rows(res)
    print(md)
    if args.out:
        Path(args.out + ".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        Path(args.out + ".md").write_text(md, encoding="utf-8")
        print(f"[written] {args.out}.json / .md", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
