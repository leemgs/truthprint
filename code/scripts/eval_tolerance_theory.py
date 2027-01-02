#!/usr/bin/env python3
"""Tolerance-specificity duality and the diversity condition (offline).

Offline, deterministic analyses on committed files only (no model, no network,
no new data).  The script states and numerically verifies two propositions that
link closed-class entropy, paraphrase/translation distortion, tolerance and
false-positive rate:

  Proposition 8 (tolerance-specificity duality for Hamming-ball rules).
    A d-tolerant verifier accepts a query record iff at most d of the m
    contract fields differ from the registered record.  Then
      (i)   the unrelated-record null is exactly F_d = Pr[dist_H(V,V') <= d];
            under independent fields F_d = f_C * sum_{j<=d} e_j(rho_1..rho_m)
            with f_C = prod c_f, c_f = sum_v p_f(v)^2 and rho_f = (1-c_f)/c_f;
            F_0 = f_C <= F_d, strictly increasing unless every c_f = 1;
      (ii)  under a benign channel that leaves field f correct with probability
            r_f (distortion delta_f = 1-r_f), the sentence TPR of the same rule
            is T_d = Pr[#mismatched fields <= d] = T_0 * sum_{j<=d} e_j(...),
            T_0 = prod r_f <= 2^{-L_A(C)};
      (iii) among Hamming-ball rules on the same C, d = 0 uniquely minimises the
            null (F_0 = f_C); if f_C > alpha no tolerance meets budget alpha.
    Corollary (no free tolerance): if every c_f <= 1/2 then F_1 >= (m+1) f_C;
    each tolerated field costs at least a factor m+1 of false positives.

  Proposition 9 (repetition and the diversity condition).
    Query document has n sentences with d distinct contract values and
    multiplicities m_1..m_d; ledger document has distinct-value set V_D with
    mass q_D.  Matching t distinct values (distinct-value rule) accepts iff
    K = # {j : v_j in V_D} >= t; for independent block draws K ~ Bin(d, q_D)
    exactly, so the null is B_d(q_D) and is 0 iff d < t (Prop. 7's bound is
    attained).  The sentence-counting rule accepts a superset of those events,
    so its null is at least B_d(q_D) with equality iff all m_j = 1.  A safe,
    informative distinct-value decision at budget alpha therefore needs a
    document diversity d >= t and B_d(q_D) <= alpha; the minimal diversity that
    admits any safe informative rule is d_min(alpha) = min{d : E_D[q_D^d] <= alpha}.

The empirical part checks, on every committed corpus (closed template 800 gold
facts and 800 generator facts, open-domain 120 gold records, Wikipedia 1,200
clean extracted records, and the four channel distributions: template lexicon
4,800 translations, open-domain X1, Wikipedia X1, local Qwen3-0.6B), that
  * the Hamming-ball identity reproduces the committed soft k-of-m frontier
    (sentence TPR and unrelated FPR) to sampling error,
  * F_d >= F_0 in every cell and the independence product tracks the exact
    curve on near-independent corpora,
  * the distortion-side product prediction tracks measured TPR_d,
  * the diversity tables and the committed distinct-value rule agree.

Usage:
    python3 scripts/eval_tolerance_theory.py [--out ../paper/results/tolerance_theory]
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import eval_soft_contract as S  # noqa: E402
from truthprint.challenge import ext_invariants as ch_ext, sample_fact  # noqa: E402
from truthprint.multilingual import FIELDS as FIELDS9  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

RESULTS = ROOT / "paper" / "results"

CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
ROBUST7 = ["agent", "predicate", "polarity", "quantity", "time_dir", "modality", "attribution"]
FULL9 = list(FIELDS9)
CLOSED5 = ["polarity", "quantity", "time_dir", "attribution", "causation"]
EXH6 = ["agent", "polarity", "quantity", "time_dir", "modality", "attribution"]
CONTRACTS = {"cat4": CAT4, "cat6": CAT6, "core6": CORE6, "robust7": ROBUST7,
             "full9": FULL9, "closed5": CLOSED5, "exhaustive6": EXH6}
ORDER = ["cat4", "cat6", "core6", "robust7", "full9", "closed5", "exhaustive6"]
SOFT_ORDER = ["cat4", "cat6", "core6", "robust7", "full9"]
DMAX = 2


def q(x, nd: int = 6):
    if x is None:
        return None
    return round(float(x), nd)


def load(name: str):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _key(v):
    if v is None:
        return None
    return str(v).strip().lower()


# --------------------------------------------------------------------------- #
# exact Hamming-distance distribution (weighted unique tuples)
# --------------------------------------------------------------------------- #
def _unique(records, fields):
    cnt = collections.Counter(tuple(_key(r.get(f)) for f in fields) for r in records)
    items = list(cnt.items())
    n = sum(cnt.values())
    vals = [v for v, _ in items]
    w = np.array([c / n for _, c in items], dtype=np.float64)
    return vals, w


def _codes(vals, fields, vocab):
    return np.array([[vocab[j][v[j]] for j in range(len(fields))] for v in vals], dtype=np.int32)


def _field_vocab(vals_a, vals_b, m):
    vocab = []
    for j in range(m):
        cm = {}
        for v in vals_a:
            cm.setdefault(v[j], len(cm))
        for v in vals_b:
            cm.setdefault(v[j], len(cm))
        vocab.append(cm)
    return vocab


def hamming_cdf(codes_a, w_a, codes_b, w_b, dmax=DMAX):
    """Pr[dist_H(A,B) <= d] for d = 0..dmax (A, B independent over their weights)."""
    m = codes_a.shape[1]
    out = np.zeros(dmax + 1, dtype=np.float64)
    chunk = 256
    for s in range(0, codes_a.shape[0], chunk):
        a = codes_a[s:s + chunk]
        eq = (a[:, None, :] == codes_b[None, :, :]).sum(axis=2)
        ham = m - eq
        w = w_a[s:s + chunk, None] * w_b[None, :]
        for d in range(dmax + 1):
            out[d] += w[ham == d].sum()
    return np.cumsum(out)


def within_cdf(records, fields, dmax=DMAX):
    """Unbiased U-statistic estimate of Pr[dist_H(V,V') <= d] over distinct
    record pairs (the diagonal is removed; for d=0 this equals the bias-corrected
    collision floor f_C of Lemma 2)."""
    vals, w = _unique(records, fields)
    vocab = _field_vocab(vals, vals, len(fields))
    codes = _codes(vals, fields, vocab)
    raw = hamming_cdf(codes, w, codes, w, dmax)  # plug-in (includes self pairs)
    n = len(records)
    out = (n * n * raw - n) / (n * (n - 1.0))
    return np.maximum(out, 0.0)


def cross_cdf(preds, golds, fields, dmax=DMAX):
    va, wa = _unique(preds, fields)
    vb, wb = _unique(golds, fields)
    vocab = _field_vocab(va, vb, len(fields))
    return hamming_cdf(_codes(va, fields, vocab), wa, _codes(vb, fields, vocab), wb, dmax)


def field_collision(records, fields):
    """Bias-corrected per-field collision probability c_f = (sum c^2 - n)/(n(n-1))."""
    cs = []
    n = len(records)
    for f in fields:
        cc = collections.Counter(_key(r.get(f)) for r in records)
        s2 = sum(v * v for v in cc.values())
        cs.append((s2 - n) / (n * (n - 1.0)))
    return cs


def poisson_binomial_cdf(cs, dmax=DMAX):
    """Pr[#mismatches <= d] for independent fields with match prob c_f."""
    m = len(cs)
    dp = [1.0] + [0.0] * m
    for c in cs:
        nd = [0.0] * (m + 1)
        for j in range(m + 1):
            if dp[j]:
                nd[j] += dp[j] * c          # match: j mismatches unchanged
                if j + 1 <= m:
                    nd[j + 1] += dp[j] * (1.0 - c)  # mismatch
        dp = nd
    return [sum(dp[:d + 1]) for d in range(dmax + 1)]


def inflation(cdf):
    return [q(cdf[d] / cdf[0], 4) if cdf[0] > 0 else None for d in range(len(cdf))]


# --------------------------------------------------------------------------- #
# data loaders
# --------------------------------------------------------------------------- #
def template_gold():
    facts = {}
    for row in read_jsonl(RESULTS / "realmt_b2" / "01_source_items.jsonl"):
        for f in row["facts"]:
            facts[f["sent_id"]] = {k: f[k] for k in FIELDS9}
    return list(facts.values())


def template_generated():
    rng = random.Random(7)
    return [ch_ext(sample_fact(rng)) for _ in range(800)]


def open_gold():
    return [r["gold"] for r in read_jsonl(RESULTS / "open_domain" / "01_documents.jsonl")]


def wiki_units_and_gold():
    rows = read_jsonl(RESULTS / "realdoc_2b" / "runs" / "05_extractions.jsonl")
    x1 = [r for r in rows if r["extractor"] == "X1"]
    clean = [r["pred"] for r in x1 if r["condition"] == "clean"]
    return clean


def template_lexicon_units():
    """Units and record lists for the frozen Stage-2 lexicon on realmt_b2."""
    import eval_exhaustive_contract_search as X
    st = X.State()
    units = []
    preds, golds = [], []
    for cond in X.CONDS:
        lang = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}[cond]
        for doc in sorted(st.docs):
            g_list, p_list = [], []
            for sid in st.docs[doc]:
                obs = X.extract_invariants(st.texts[cond][sid], lang)
                g = st.facts[sid]
                g_list.append(g)
                p_list.append(obs)
                preds.append(obs)
                golds.append(g)
            units.append({"doc": doc, "unit": f"{doc}-{cond}", "condition": cond,
                          "gold": g_list, "pred": p_list})
    return units, preds, golds


def open_domain_units():
    rows = read_jsonl(RESULTS / "open_domain" / "05_extractions.jsonl")
    gold = {r["sent_id"]: r["gold"] for r in read_jsonl(RESULTS / "open_domain" / "01_documents.jsonl")}
    x1 = [r for r in rows if r.get("extractor") == "X1"]
    by = collections.defaultdict(list)
    for r in x1:
        if r["condition"] not in ("clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"):
            continue
        doc = r["sent_id"].split("-")[0]
        by[(doc, r["condition"])].append(r)
    units = []
    preds, golds = [], []
    for (doc, cond), rs in sorted(by.items()):
        rs.sort(key=lambda r: r["sent_id"])
        g_list = [gold[r["sent_id"]] for r in rs]
        p_list = [r["pred"] for r in rs]
        units.append({"doc": doc, "unit": f"{doc}-{cond}", "condition": cond,
                      "gold": g_list, "pred": p_list})
        preds += p_list
        golds += g_list
    return units, preds, golds


# --------------------------------------------------------------------------- #
# A. Hamming-ball duality on record distributions
# --------------------------------------------------------------------------- #
def hamming_ball_duality():
    datasets = {
        "template_gold": template_gold(),
        "template_generator": template_generated(),
        "open_gold": open_gold(),
        "wikipedia_clean": wiki_units_and_gold(),
    }
    out = {}
    for dsname, recs in datasets.items():
        entry = {}
        for cname in ORDER:
            fields = CONTRACTS[cname]
            cdf = within_cdf(recs, fields)
            cs = field_collision(recs, fields)
            prod = poisson_binomial_cdf(cs)
            entry[cname] = {
                "m_fields": len(fields),
                "c_f": [q(c, 4) for c in cs],
                "f_C_product": q(math.prod(cs), 8),
                "F_exact": [q(x, 8) for x in cdf],
                "F_independence_product": [q(x, 8) for x in prod],
                "inflation_exact_F_d_over_F_0": inflation(cdf),
                "monotone_F0_le_F1_le_F2": bool(cdf[0] <= cdf[1] + 1e-15 and cdf[1] <= cdf[2] + 1e-15),
                "max_abs_gap_product_vs_exact": q(max(abs(cdf[d] - prod[d]) for d in range(DMAX + 1)), 6),
                "field_wise_c_le_half": bool(all(c <= 0.51 or c >= 0.99 for c in cs)),
                "rho_sum_independence": q(sum((1 - c) / c for c in cs if c < 0.99), 4),
                "corollary_condition_met_F1_ge_m_plus_1_F0": bool(
                    all(c <= 0.51 or c >= 0.99 for c in cs)
                    and cdf[1] >= (1 + sum(1 for c in cs if c < 0.99)) * cdf[0] - 1e-12),
                "independence_product_close": bool(
                    max(abs(cdf[d] - prod[d]) / max(cdf[d], 1e-12) for d in range(DMAX + 1)) <= 0.25),
            }
        out[dsname] = entry
    return out


# --------------------------------------------------------------------------- #
# B. Soft k-of-m frontier identity vs committed soft_contract.json
# --------------------------------------------------------------------------- #
def soft_frontier_identity():
    sc = load("soft_contract.json")
    arms = {
        "neural_closed_qwen3_06b": S.neural_units(RESULTS / "neural_closed_qwen3_06b" / "extractions.json"),
        "wikipedia_realdoc_x1": S.wiki_units(RESULTS / "realdoc_2b" / "runs" / "05_extractions.jsonl"),
    }
    out = {}
    max_fdiff = 0.0
    max_tdiff = 0.0
    all_F_monotone = True
    for arm, units in arms.items():
        entry = {}
        for cname in SOFT_ORDER:
            fields = S.ALL[cname]
            m = len(fields)
            preds = [p for u in units for p in u["pred"]]
            golds = [g for u in units for g in u["gold"]]
            cdf = cross_cdf(preds, golds, fields, DMAX)
            own = [S.agree(p, g, fields) for u in units for g, p in zip(u["gold"], u["pred"])]
            rows = {}
            for d in range(min(DMAX, m - 1) + 1):
                k = m - d
                if k < 1:
                    continue
                meas = sc[arm]["frontier"][cname]["thresholds"][f"k={k}"]
                t_exact = sum(1 for a in own if a >= k) / len(own)
                f_meas = meas["sentence_fpr_unrelated_sampled"][0]
                t_meas = meas["sentence_tpr"][0]
                fd = float(cdf[d])
                rows[str(d)] = {
                    "k_of_m": k,
                    "F_exact_recomputed": q(fd, 6),
                    "F_committed_sampled": q(f_meas, 6),
                    "F_abs_diff": q(abs(fd - f_meas), 6),
                    "TPR_exact_recomputed": q(t_exact, 6),
                    "TPR_committed": q(t_meas, 6),
                    "TPR_abs_diff": q(abs(t_exact - t_meas), 6),
                    "F_d_ge_F_0": bool(d == 0 or fd >= float(cdf[0]) - 1e-15),
                    "inflation_vs_d0": q(fd / float(cdf[0]), 4) if cdf[0] > 0 else None,
                }
                max_fdiff = max(max_fdiff, abs(fd - f_meas))
                max_tdiff = max(max_tdiff, abs(t_exact - t_meas))
                if d > 0 and fd < float(cdf[0]) - 1e-15:
                    all_F_monotone = False
            # identity holds when |F_exact - F_committed| <= 0.005 (200k-sample noise)
            entry[cname] = {"m_fields": m, "rows": rows,
                            "identity_within_sampling_error": all(
                                r["F_abs_diff"] <= 0.005 for r in rows.values()),
                            "tpr_reproduces_committed": all(
                                r["TPR_abs_diff"] <= 2e-6 for r in rows.values())}
        out[arm] = entry
    out["summary"] = {
        "cells_checked": 2 * 5 * 3,
        "max_abs_F_diff_vs_sampled": q(max_fdiff, 6),
        "max_abs_TPR_diff": q(max_tdiff, 8),
        "F_d_ge_F_0_every_cell": bool(all_F_monotone),
        "identity_tolerance": 0.005,
    }
    return out


# --------------------------------------------------------------------------- #
# C. distortion side: T_d from measured field recovery on four corpora
# --------------------------------------------------------------------------- #
def channel_tables():
    units_by_corpus = {}
    units_t, preds_t, golds_t = template_lexicon_units()
    units_by_corpus["template_lexicon"] = (units_t, preds_t, golds_t)
    units_o, preds_o, golds_o = open_domain_units()
    units_by_corpus["open_domain_x1"] = (units_o, preds_o, golds_o)
    wu = S.wiki_units(RESULTS / "realdoc_2b" / "runs" / "05_extractions.jsonl")
    units_by_corpus["wikipedia_x1"] = (wu,
                                       [p for u in wu for p in u["pred"]],
                                       [g for u in wu for g in u["gold"]])
    neu = S.neural_units(RESULTS / "neural_closed_qwen3_06b" / "extractions.json")
    units_by_corpus["neural_qwen3_06b"] = (neu,
                                           [p for u in neu for p in u["pred"]],
                                           [g for u in neu for g in u["gold"]])

    out = {}
    for corpus, (units, preds, golds) in units_by_corpus.items():
        entry = {}
        for cname in SOFT_ORDER:
            fields = S.ALL[cname]
            m = len(fields)
            r_f = []
            for f in fields:
                ok = sum(1 for u in units for g, p in zip(u["gold"], u["pred"])
                         if S._match(p.get(f), g.get(f)))
                n = sum(len(u["gold"]) for u in units)
                r_f.append(ok / n)
            cs = field_collision_cross(preds, golds, fields)
            # exact own-channel mismatch distribution (no independence assumption)
            own_hist = collections.Counter()
            for u in units:
                for g, p in zip(u["gold"], u["pred"]):
                    own_hist[sum(1 for f in fields if not S._match(p.get(f), g.get(f)))] += 1
            n = sum(own_hist.values())
            T_exact = [sum(own_hist[j] for j in range(0, d + 1)) / n for d in range(min(DMAX, m) + 1)]
            T_prod = poisson_binomial_cdf(r_f, min(DMAX, m))
            F_exact = cross_cdf(preds, golds, fields, DMAX)
            rows = {}
            for d in range(min(DMAX, m) + 1):
                rows[str(d)] = {
                    "k_of_m": m - d,
                    "T_d_exact_channel": q(T_exact[d], 6),
                    "T_d_independence_product": q(T_prod[d], 6),
                    "F_d_exact_unrelated": q(float(F_exact[d]), 6),
                    "inflation_F_d_over_F_0": q(float(F_exact[d]) / float(F_exact[0]), 4) if F_exact[0] > 0 else None,
                    "TPR_gain_over_d0": q(T_exact[d] - T_exact[0], 6),
                    "budget_met_sentence_FPR_le_1pct": bool(float(F_exact[d]) <= 0.01),
                }
            entry[cname] = {"m_fields": m, "r_f": [q(x, 4) for x in r_f],
                            "c_f_cross": [q(c, 4) for c in cs],
                            "rows": rows}
        out[corpus] = entry
    return out


def field_collision_cross(preds, golds, fields):
    cs = []
    for f in fields:
        cp = collections.Counter(_key(p.get(f)) for p in preds)
        cg = collections.Counter(_key(g.get(f)) for g in golds)
        npd = sum(cp.values())
        ng = sum(cg.values())
        cs.append(sum((cp[v] / npd) * (cg[v] / ng) for v in set(cp) & set(cg)))
    return cs


# --------------------------------------------------------------------------- #
# D. repetition and the diversity condition
# --------------------------------------------------------------------------- #
def binom_tail(p, n, k):
    if k <= 0:
        return 1.0
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return sum(math.comb(n, i) * (p ** i) * ((1 - p) ** (n - i)) for i in range(k, n + 1))


def occupancy(S=192, n=16):
    stir = [[0.0] * (n + 1) for _ in range(n + 1)]
    stir[0][0] = 1.0
    for i in range(1, n + 1):
        for k in range(1, i + 1):
            stir[i][k] = stir[i - 1][k - 1] + k * stir[i - 1][k]
    occ = {}
    for d in range(1, n + 1):
        fall = 1.0
        for j in range(d):
            fall *= (S - j)
        occ[d] = fall * stir[n][d] / (S ** n)
    return occ, stir


def repetition_diversity():
    S, n, t = 192, 16, 8
    occ, stir = occupancy(S, n)
    mean_D = sum(d * p for d, p in occ.items())
    qbar = mean_D / S
    # distinct-rule null averaged over ledger occupancy D, for query diversity d
    dist_table = {}
    for d in range(1, n + 1):
        exact = sum(occ[D] * binom_tail(D / S, d, t) for D in occ)
        worst = binom_tail(qbar, d, t)
        dist_table[str(d)] = {
            "null_exact_avg_over_D": float(f"{exact:.4e}"),
            "null_at_qbar": float(f"{worst:.4e}"),
            "zero_if_d_lt_t": bool(d < t and exact == 0.0),
            "informative_d_ge_t": bool(d >= t),
        }
    # sentence-rule exact block null for divisors s = n/d (from Prop. 7 model)
    sentence_table = {}
    for s in (1, 2, 4, 8, 16):
        m = n // s
        need = int(math.ceil(t / s))
        sent = sum(occ[D] * binom_tail(D / S, m, need) for D in occ)
        dist = sum(occ[D] * binom_tail(D / S, m, t) for D in occ)
        sentence_table[str(s)] = {
            "blocks_d": m, "blocks_needed_sentence": need,
            "sentence_rule_exact": float(f"{sent:.4e}"),
            "distinct_rule_exact": float(f"{dist:.4e}"),
            "sanwich_distinct_le_sentence": bool(dist <= sent + 1e-30),
        }
    # diversity condition: minimal informative threshold t_min(d, alpha) and
    # minimal diversity d_min(alpha) = min{d : E_D[q_D^d] <= alpha}
    alphas = [1e-3, 1e-5, 1e-9, 1e-11]
    d_min = {}
    for a in alphas:
        dm = None
        for d in range(1, n + 1):
            val = sum(occ[D] * (D / S) ** d for D in occ)  # B_d(t=d) = E[q_D^d]
            if val <= a:
                dm = d
                break
        d_min[f"{a:.0e}"] = {"d_min": dm,
                            "null_at_d_min": (float(f"{sum(occ[D] * (D / S) ** dm for D in occ):.3e}")
                                              if dm is not None else None)}
    tmin_by_d = {}
    for d in range(t, n + 1):
        row = {}
        for a in alphas:
            chosen = None
            for tt in range(1, d + 1):
                val = sum(occ[D] * binom_tail(D / S, d, tt) for D in occ)
                if val <= a:
                    chosen = tt
                    break
            row[f"{a:.0e}"] = chosen
        tmin_by_d[str(d)] = row

    # empirical diversity on committed corpora
    t_gold = template_gold()
    by_doc = collections.defaultdict(list)
    for row in read_jsonl(RESULTS / "realmt_b2" / "01_source_items.jsonl"):
        for f in row["facts"]:
            by_doc[row["doc_id"]].append({k: f[k] for k in FIELDS9})
    emp_template = {}
    for cname in ("cat4", "core6", "closed5", "exhaustive6"):
        fields = CONTRACTS[cname]
        dv = [len({tuple(_key(r.get(f)) for f in fields) for r in recs}) for recs in by_doc.values()]
        emp_template[cname] = {"mean_distinct_per_doc": q(sum(dv) / len(dv), 3),
                               "min": int(min(dv)), "max": int(max(dv)),
                               "docs_with_d_lt_8": int(sum(1 for x in dv if x < 8)),
                               "n_docs": len(dv)}
    # Wikipedia clean gold per document (X1)
    rows = read_jsonl(RESULTS / "realdoc_2b" / "runs" / "05_extractions.jsonl")
    wby = collections.defaultdict(list)
    for r in rows:
        if r["extractor"] == "X1" and r["condition"] == "clean":
            wby[r["sent_id"].split("-")[0]].append(r["pred"])
    emp_wiki = {}
    for cname in ("cat4", "cat6", "core6", "closed5"):
        fields = CONTRACTS[cname]
        dv = [len({tuple(_key(r.get(f)) for f in fields) for r in recs}) for recs in wby.values()]
        emp_wiki[cname] = {"mean_distinct_per_doc": q(sum(dv) / len(dv), 3),
                           "min": int(min(dv)), "max": int(max(dv)),
                           "docs_with_d_lt_5": int(sum(1 for x in dv if x < 5)),
                           "n_docs": len(dv)}
    dv_rule = load("distinct_value_rule.json")
    wiki_cat4 = dv_rule["results"]["wikipedia"]["cat4"]
    return {
        "model": "uniform 192-value contract space, n=16, threshold t=8, exact occupancy",
        "E_D_distinct_ledger": q(mean_D, 4), "q_bar_D_over_S": q(qbar, 6),
        "distinct_rule_null_by_query_diversity_d": dist_table,
        "sentence_vs_distinct_by_repeat_s": sentence_table,
        "diversity_condition": {
            "explanation": "minimal diversity d_min(alpha) such that a safe informative rule "
                           "(threshold t=d) exists: E_D[q_D^d] <= alpha",
            "d_min_by_alpha": d_min,
            "minimal_safe_threshold_t_min_by_d_and_alpha": tmin_by_d,
        },
        "empirical_diversity": {"template_gold": emp_template, "wikipedia_clean_gold": emp_wiki},
        "committed_wikipedia_cat4_distinct_rule_check": {
            "standard_doc_attr": wiki_cat4["standard"]["doc_attribution_pooled"],
            "distinct_doc_attr": wiki_cat4["distinct_value"]["doc_attribution_pooled"],
            "mechanism": "translated cat4 records collapse to d < t=5 distinct values "
                         "(distinct rule then cannot attribute)",
        },
    }


# --------------------------------------------------------------------------- #
# E. exactness corollary against the committed soft frontier
# --------------------------------------------------------------------------- #
def exactness_corollary():
    sc = load("soft_contract.json")
    out = {"sentence_budget_cells": {}, "edit_false_accept": {}, "summary": {}}
    n_usable = 0
    n_cells = 0
    F0_le_Fd = True
    only_d0_at_1pct = []
    for arm in ("neural_closed_qwen3_06b", "wikipedia_realdoc_x1"):
        fr = sc[arm]["frontier"]
        for cname in SOFT_ORDER:
            th = fr[cname]["thresholds"]
            m = fr[cname]["m_fields"]
            ds = sorted(int(k.split("=")[1]) for k in th)  # k values
            row = {}
            f0 = th[f"k={m}"]["sentence_fpr_unrelated_sampled"][0]
            for k in ds:
                r = th[f"k={k}"]
                d = m - k
                f = r["sentence_fpr_unrelated_sampled"][0]
                t = r["sentence_tpr"][0]
                row[f"d={d}"] = {"F": q(f, 6), "TPR": q(t, 6),
                                 "doc_TPR": q(r["doc_tpr"][0], 4),
                                 "doc_false_pair": q(r["doc_false_pair_rate"][0], 4),
                                 "usable": bool(r["usable_doc_tpr>=0.5_and_false_pair<=0.01"]),
                                 "F_le_1pct": bool(f <= 0.01)}
                n_cells += 1
                n_usable += int(bool(r["usable_doc_tpr>=0.5_and_false_pair<=0.01"]))
                if d > 0 and f < f0 - 1e-12:
                    F0_le_Fd = False
            ok_d = [d for d in range(len(ds)) if th[f"k={m-d}"]["sentence_fpr_unrelated_sampled"][0] <= 0.01] if m >= len(ds) else []
            only_d0_at_1pct.append({"arm": arm, "contract": cname,
                                    "d_values_with_F_le_1pct": ok_d,
                                    "n_d_values": len(ds)})
            out["sentence_budget_cells"][f"{arm}:{cname}"] = row
    # lexicon edited-tamper soft false accepts (commit values)
    et = sc["lexicon_edited_tamper_soft"]["contracts"]
    edit = {}
    for cname, rec in et.items():
        m = len({"cat4": CAT4, "cat6": CAT6, "core6": CORE6, "robust7": ROBUST7, "full9": FULL9}[cname])
        edit[cname] = {k: {"false_accept_in_contract_edit": v["false_accept_in_contract_edit"][0],
                           "kn": v["kn"]} for k, v in rec.items()}
    out["edit_false_accept"] = edit
    out["summary"] = {
        "cells": n_cells,
        "usable_cells_docTPR>=0.5_and_false_pair<=0.01": n_usable,
        "F_0_le_F_d_every_cell": bool(F0_le_Fd),
        "d_values_still_meeting_1pct_sentence_budget": only_d0_at_1pct,
    }
    return out


# --------------------------------------------------------------------------- #
def render_md(res: dict) -> str:
    L = []
    L.append("# Tolerance-specificity duality and the diversity condition (R7, offline)\n")
    L.append("Deterministic recomputation from committed files only; no model, no network, no new data.\n")
    L.append("## 1. Proposition 8: Hamming-ball null F_d = Pr[dist_H(V,V') <= d]\n")
    L.append("F_d is the unbiased U-statistic estimate over distinct record pairs (diagonal removed; "
             "F_0 = bias-corrected collision floor f_C); 'product' is the independent-field Poisson-binomial prediction.\n")
    L.append("| Dataset | Contract | m | F_0 | F_1 | F_2 | F_1/F_0 | product MAE (max) | monotone |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|:---:|")
    for ds, ent in res["hamming_ball_duality"].items():
        for cname in ORDER:
            r = ent[cname]
            F = r["F_exact"]
            L.append(f"| {ds} | {cname} | {r['m_fields']} | {F[0]:.3e} | {F[1]:.3e} | {F[2]:.3e} | "
                     f"{r['inflation_exact_F_d_over_F_0'][1]} | {r['max_abs_gap_product_vs_exact']:.4f} | "
                     f"{'yes' if r['monotone_F0_le_F1_le_F2'] else 'NO'} |")
    sm = res["soft_frontier_identity"]["summary"]
    L.append("\n### Soft k-of-m frontier identity check (neural Qwen3-0.6B, Wikipedia X1)\n")
    L.append(f"- cells: {sm['cells_checked']}; max |F_exact - committed sampled F| = {sm['max_abs_F_diff_vs_sampled']}; "
             f"max |TPR_exact - committed TPR| = {sm['max_abs_TPR_diff']}; F_d >= F_0 every cell: {sm['F_d_ge_F_0_every_cell']}")
    for arm in ("neural_closed_qwen3_06b", "wikipedia_realdoc_x1"):
        for cname in SOFT_ORDER:
            rows = res["soft_frontier_identity"][arm][cname]["rows"]
            cells = ", ".join(f"d={d}: F={r['F_exact_recomputed']:.4f} (meas {r['F_committed_sampled']:.4f}, "
                              f"x{r['inflation_vs_d0']}), TPR={r['TPR_exact_recomputed']:.4f}"
                              for d, r in rows.items())
            L.append(f"- {arm} {cname}: {cells}")
    L.append("\n## 2. Channel distortion side T_d (four corpora)\n")
    for corpus, ent in res["channel_tables"].items():
        L.append(f"### {corpus}\n")
        L.append("| Contract | m | r_f | d=0 (T_0, F_0) | d=1 (T_1, F_1, inflation) | d=2 (T_2, F_2, inflation) |")
        L.append("|---|---:|---|---|---|---|")
        for cname in SOFT_ORDER:
            r = ent[cname]
            rows = r["rows"]
            def cell(d):
                if str(d) not in rows:
                    return "--"
                x = rows[str(d)]
                return f"{x['T_d_exact_channel']:.4f}, {x['F_d_exact_unrelated']:.4f} (x{x['inflation_F_d_over_F_0']})"
            L.append(f"| {cname} | {r['m_fields']} | {r['r_f']} | {cell(0)} | {cell(1)} | {cell(2)} |")
    L.append("\n## 3. Proposition 9: repetition and the diversity condition\n")
    rd = res["repetition_diversity"]
    L.append(f"- model: {rd['model']}; E[D]={rd['E_D_distinct_ledger']}, qbar={rd['q_bar_D_over_S']}")
    L.append("\nDistinct-rule null by query diversity d (t=8):\n")
    L.append("| d | null (avg over D) | null at qbar | zero if d<t |")
    L.append("|---:|---:|---:|:---:|")
    for d, r in rd["distinct_rule_null_by_query_diversity_d"].items():
        L.append(f"| {d} | {r['null_exact_avg_over_D']:.3e} | {r['null_at_qbar']:.3e} | {r['zero_if_d_lt_t']} |")
    L.append("\nSentence vs distinct rule by repetition s (block model):\n")
    L.append("| s | blocks d | sentence-rule null | distinct-rule null |")
    L.append("|---:|---:|---:|---:|")
    for s, r in rd["sentence_vs_distinct_by_repeat_s"].items():
        L.append(f"| {s} | {r['blocks_d']} | {r['sentence_rule_exact']:.4e} | {r['distinct_rule_exact']:.4e} |")
    L.append("\nDiversity condition (minimal informative diversity d_min at budget alpha):\n")
    for a, r in rd["diversity_condition"]["d_min_by_alpha"].items():
        L.append(f"- alpha={a}: d_min={r['d_min']} (null {r['null_at_d_min']})")
    L.append("\nMinimal safe threshold t_min(d, alpha):\n")
    for d, row in rd["diversity_condition"]["minimal_safe_threshold_t_min_by_d_and_alpha"].items():
        L.append(f"- d={d}: {row}")
    L.append("\nEmpirical diversity:\n")
    L.append(f"- template gold: {rd['empirical_diversity']['template_gold']}")
    L.append(f"- wikipedia clean gold: {rd['empirical_diversity']['wikipedia_clean_gold']}")
    L.append(f"- committed Wikipedia cat4 check: {rd['committed_wikipedia_cat4_distinct_rule_check']}")
    L.append("\n## 4. Corollary (exactness is load-bearing) vs the committed soft frontier\n")
    cor = res["exactness_corollary"]
    L.append(f"- cells: {cor['summary']['cells']}; usable cells: {cor['summary']['usable_cells_docTPR>=0.5_and_false_pair<=0.01']}; "
             f"F_0<=F_d every cell: {cor['summary']['F_0_le_F_d_every_cell']}")
    L.append(f"- d values meeting 1% sentence FPR budget: {cor['summary']['d_values_still_meeting_1pct_sentence_budget']}")
    L.append(f"- lexicon edited-tamper soft false accepts: {cor['edit_false_accept']}")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "tolerance_theory"))
    args = ap.parse_args()
    out_stem = Path(args.out)
    res = {
        "hamming_ball_duality": hamming_ball_duality(),
        "soft_frontier_identity": soft_frontier_identity(),
        "channel_tables": channel_tables(),
        "repetition_diversity": repetition_diversity(),
        "exactness_corollary": exactness_corollary(),
    }
    out_stem.with_suffix(".json").write_text(json.dumps(res, indent=1, sort_keys=True), encoding="utf-8")
    out_stem.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    sm = res["soft_frontier_identity"]["summary"]
    print(json.dumps({"soft_identity": sm,
                      "corollary": res["exactness_corollary"]["summary"]["usable_cells_docTPR>=0.5_and_false_pair<=0.01"],
                      "out": str(out_stem)}, indent=1))
    # sanity assertions
    assert sm["F_d_ge_F_0_every_cell"]
    assert sm["max_abs_TPR_diff"] <= 2e-6
    assert sm["max_abs_F_diff_vs_sampled"] <= 0.005
    return 0


if __name__ == "__main__":
    sys.exit(main())
