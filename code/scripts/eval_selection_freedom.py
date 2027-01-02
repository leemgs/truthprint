#!/usr/bin/env python3
"""Selection-freedom and overfitting diagnostics for the exhaustive contract search.

Offline, deterministic analyses on committed files only (no model, no network, no
new data):

1. **Lattice census and effective degrees of freedom.**  How many contracts and
   (contract, threshold) pairs are in the search lattice, how many pass the
   paper's admissibility tests, how many distinct hit patterns they produce on
   the 300 held-out document-condition units, and the effective rank
   (participation ratio of the spectrum of the unit-by-candidate hit matrix) of
   the candidate family.  A large nominal lattice can have very few effective
   degrees of freedom; this quantifies selection freedom directly.
2. **Permutation null of the full selection procedure.**  Document labels are
   permuted within each condition (random derangements) so the query-gold
   correspondence carries no signal while the marginal field distributions are
   preserved; the paper's exact 10-fold nested selection rule over the 511-subset
   lattice is then re-run on every permutation.  We record (a) the held-out
   document attribution of the procedure, (b) the hindsight-oracle maximum over
   all admissible (contract, threshold) candidates on the same 300 units, and
   (c) a permutation p-value for the observed 300/300.  The named 5-contract
   lattice is run as a control.
3. **50/50 split-half selection.**  On 500 random splits of the 50 documents
   (25 development / 25 held-out), the same rule selects and is scored; this
   measures selection optimism at a larger holdout gap (150 held-out units).
4. **Rule-hyperparameter sensitivity.**  Budget 0.5--2.0 bits x analytic
   document-null bound 1e-3--1e-12: the nested held-out attribution and the
   selected contract are tabulated for every combination (does the conclusion
   depend on the hand-set admissibility knobs?).
5. **Out-of-draw validation (W4).**  The contract found on the primary draw is
   applied unchanged to the independent W4 draw of the same generator
   (50 documents x 16 sentences x 6 conditions); the exhaustive rule is also
   re-run on W4 and the W4-selected contract is applied back to the primary
   draw.  Same generator, not a new domain, but a genuine new document draw.

Usage:
    python3 scripts/eval_selection_freedom.py --out ../paper/results/selection_freedom
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import eval_exhaustive_contract_search as X  # noqa: E402
import eval_holdout_generalization as H  # noqa: E402
import eval_w4_frozen_rule as W4  # noqa: E402

FIELDS = list(X.FIELDS)
NF = len(FIELDS)
CONDS = X.CONDS
THRESHOLDS = X.THRESHOLDS
SEED_PERM = 20270103
SEED_SPLIT = 20270103
B_PERM = 200
R_SPLIT = 500
PRIMARY_CONTRACT = ["agent", "polarity", "quantity", "time_dir", "modality", "attribution"]
PRIMARY_THRESHOLD = 0.375  # 6/16
PRIMARY_FIELDS = {"agent", "patient", "predicate", "polarity", "quantity",
                  "time_dir", "modality", "attribution", "causation"}


def q(x, nd=6):
    return round(float(x), nd)


def bits_of(comb):
    m = 0
    for j in comb:
        m |= 1 << j
    return m


def superset_counts(masks_16: list[int], subset_bits: np.ndarray) -> np.ndarray:
    """For 16 sentence masks, return count of sentences whose mask contains each subset."""
    f = np.zeros(1 << NF, dtype=np.int32)
    for m in masks_16:
        f[m] += 1
    g = f.copy()
    for b in range(NF):
        bit = 1 << b
        for m in range(1 << NF):
            if not (m & bit):
                g[m] += g[m | bit]
    return g[subset_bits]


class Freedom:
    def __init__(self):
        self.state = X.State()
        self.cnt = self.state.cnt.astype(np.int32)
        self.D = self.state.D
        self.C = len(CONDS)
        self.doc_idx = np.arange(self.D)
        self.folds = [self.doc_idx[k::10] for k in range(10)]
        self.admiss_th = self.state.admiss_th
        self.h2_hat = self.state.h2_hat
        self.f = self.state.f
        self.subset_bits = np.array([bits_of(c) for c in self.state.subsets], dtype=np.int32)
        self.len_subset = np.array([len(c) for c in self.state.subsets])

    # -- vectorized version of State.select on an arbitrary count matrix ------ #
    def select_vec(self, M, dev_docs, cand_mask, admiss_th=None, budget=1.0):
        dev_docs = np.asarray(dev_docs)
        admiss_th = self.admiss_th if admiss_th is None else admiss_th
        lm = np.zeros(M.shape[1])
        for ci in range(self.C):
            rows = ci * self.D + dev_docs
            tpr = M[rows].sum(0) / (len(dev_docs) * 16.0)
            with np.errstate(divide="ignore", invalid="ignore"):
                l = np.where(tpr > 0, -np.log2(np.where(tpr > 0, tpr, 1.0)), np.inf)
            lm = np.maximum(lm, l)
        dev_rows = np.concatenate([ci * self.D + dev_docs for ci in range(self.C)])
        nunits = len(dev_rows)
        c = cand_mask & (lm <= budget)
        best = None
        for frac in THRESHOLDS:
            k = int(math.ceil(frac * 16 - 1e-9))
            ok = np.where(c & admiss_th[frac])[0]
            if len(ok) == 0:
                continue
            das = (M[np.ix_(dev_rows, ok)] >= k).sum(0) / nunits
            for j, si in enumerate(ok):
                key = (round(float(das[j]), 6), round(float(self.h2_hat[si]), 6), frac)
                if best is None or key > best[0]:
                    best = (key, int(si), frac, float(das[j]))
        return best

    def nested_cv(self, M, folds, cand_mask, admiss_th=None, budget=1.0):
        hits = tot = 0
        sel = Counter()
        picks = []
        for test in folds:
            test = np.asarray(test)
            dev = np.array([i for i in range(self.D) if i not in set(int(x) for x in test)])
            best = self.select_vec(M, dev, cand_mask, admiss_th=admiss_th, budget=budget)
            test_rows = np.concatenate([ci * self.D + test for ci in range(self.C)])
            if best is None:
                sel["ABSTAIN"] += 1
                picks.append((-1, -1))
            else:
                _, si, frac, _ = best
                k = int(math.ceil(frac * 16 - 1e-9))
                hits += int((M[np.ix_(test_rows, [si])][:, 0] >= k).sum())
                sel[",".join(FIELDS[j] for j in self.state.subsets[si])] += 1
                picks.append((si, frac))
            tot += len(test_rows)
        return hits, tot, dict(sel), picks

    def oracle_pooled(self, M, cand_mask, admiss_th=None, budget=1.0, docs=None):
        admiss_th = self.admiss_th if admiss_th is None else admiss_th
        docs = self.doc_idx if docs is None else np.asarray(docs)
        lm = np.zeros(M.shape[1])
        for ci in range(self.C):
            rows = ci * self.D + docs
            tpr = M[rows].sum(0) / (len(docs) * 16.0)
            with np.errstate(divide="ignore", invalid="ignore"):
                l = np.where(tpr > 0, -np.log2(np.where(tpr > 0, tpr, 1.0)), np.inf)
            lm = np.maximum(lm, l)
        rows = np.concatenate([ci * self.D + docs for ci in range(self.C)])
        c = cand_mask & (lm <= budget)
        best = (-1.0, None, None)
        for frac in THRESHOLDS:
            k = int(math.ceil(frac * 16 - 1e-9))
            ok = np.where(c & admiss_th[frac])[0]
            if len(ok) == 0:
                continue
            das = (M[np.ix_(rows, ok)] >= k).sum(0) / len(rows)
            j = int(np.argmax(das))
            if float(das[j]) > best[0]:
                best = (float(das[j]), int(ok[j]), frac)
        return best

    def derange(self, rng, n):
        while True:
            p = rng.permutation(n)
            if np.all(p != np.arange(n)):
                return p

    def permuted(self, rng):
        M = self.cnt.copy()
        for ci in range(self.C):
            p = self.derange(rng, self.D)
            rows = ci * self.D + np.arange(self.D)
            M[rows] = self.cnt[ci * self.D + p]
        return M

    # -- wrong-correspondence null: query sentence vs another document's gold -- #
    def build_wrong_matrix(self):
        """For every condition, an (800 x 800) 9-bit match mask: observed query
        sentence i vs gold sentence j (same slot pairing is applied later)."""
        self.wrong_mask = {}
        for cond in CONDS:
            sids = [sid for d in self.state.doc_ids for sid in self.state.docs[d]]
            assert len(sids) == self.D * 16
            lang = H._LANG[cond]
            obs = [X.extract_invariants(self.state.texts[cond][sid], lang) for sid in sids]
            obs_code = np.array([[json.dumps(o.get(f), sort_keys=True) for f in FIELDS] for o in obs])
            gold_code = np.array([[json.dumps(self.state.facts[sid].get(f), sort_keys=True) for f in FIELDS]
                                  for sid in sids])
            E = np.zeros((len(sids), len(sids)), dtype=np.int16)
            for fi in range(NF):
                E |= (obs_code[:, fi][:, None] == gold_code[:, fi][None, :]).astype(np.int16) << fi
            self.wrong_mask[cond] = E
        self.slot_k = np.tile(np.arange(16), self.D)
        self.doc_of_slot = np.repeat(np.arange(self.D), 16)

    def wrong_counts(self, pi_by_cond):
        M = np.zeros((self.C * self.D, len(self.state.subsets)), dtype=np.int32)
        for ci, cond in enumerate(CONDS):
            E = self.wrong_mask[cond]
            pi = pi_by_cond[ci]
            cols = pi[self.doc_of_slot] * 16 + self.slot_k
            masks = E[np.arange(self.D * 16), cols].reshape(self.D, 16)
            f = np.zeros((self.D, 1 << NF), dtype=np.int32)
            rows = np.repeat(np.arange(self.D), 16)
            np.add.at(f, (rows, masks.reshape(-1)), 1)
            for bit_i in range(NF):
                bit = 1 << bit_i
                idx0 = np.array([m for m in range(1 << NF) if not (m & bit)], dtype=np.int32)
                f[:, idx0] += f[:, idx0 | bit]
            M[ci * self.D:(ci + 1) * self.D] = f[:, self.subset_bits]
        return M


def census(fr: Freedom) -> dict:
    state = fr.state
    admiss_sub = state.loss_max <= H.BUDGET
    per_frac = {}
    total_pairs = 0
    for frac in THRESHOLDS:
        ok = admiss_sub & state.admiss_th[frac]
        k = int(math.ceil(frac * 16 - 1e-9))
        Hm = (fr.cnt[:, ok] >= k).astype(np.float64)
        patterns = len(set(map(bytes, Hm.astype(np.uint8).T)))
        if Hm.shape[1] > 1:
            Hc = Hm - Hm.mean(0)
            sv = np.linalg.svd(Hc, compute_uv=False)
            lam = sv ** 2
            pr = float(lam.sum() ** 2 / (lam ** 2).sum()) if (lam ** 2).sum() > 0 else 0.0
            rank = int((lam > 1e-9 * lam.max()).sum()) if lam.size and lam.max() > 0 else 0
        else:
            pr, rank = 1.0, 1
        da = Hm.sum(0) / 300.0
        per_frac[str(frac)] = {
            "threshold_of_16": k,
            "admissible_subsets": int(ok.sum()),
            "unique_hit_patterns_on_300_units": patterns,
            "effective_rank_participation_ratio": q(pr, 4),
            "numerical_rank_1e-9": rank,
            "candidates_with_300_of_300_insample": int((da >= 1.0).sum()),
            "candidates_with_ge_0.99_insample": int((da >= 0.99).sum()),
            "max_insample_doc_attribution": q(float(da.max())),
        }
        total_pairs += int(ok.sum())
    # pooled candidate matrix over all admissible (subset, threshold) pairs:
    cols = []
    all_da = []
    for frac in THRESHOLDS:
        ok = admiss_sub & state.admiss_th[frac]
        k = int(math.ceil(frac * 16 - 1e-9))
        Hm = (fr.cnt[:, ok] >= k).astype(np.float64)
        cols.append(Hm)
        all_da.append(Hm.sum(0) / 300.0)
    Hall = np.concatenate(cols, axis=1)
    all_da = np.concatenate(all_da)
    Hc = Hall - Hall.mean(0)
    sv = np.linalg.svd(Hc, compute_uv=False)
    lam = sv ** 2
    pr_all = float(lam.sum() ** 2 / (lam ** 2).sum())
    # correlation of the selected six-field contract (6/16) with every candidate
    sel_si = state.sidx[tuple(sorted(FIELDS.index(x) for x in PRIMARY_CONTRACT))]
    sel_vec = (fr.cnt[:, sel_si] >= 6).astype(np.float64)
    same_pattern = int(((Hall == sel_vec[:, None]).all(0)).sum())
    inter = (Hall.T @ sel_vec)
    union = Hall.sum(0) + sel_vec.sum() - inter + 1e-12
    jac = inter / union
    return {
        "nominal_lattice": {
            "subsets": 511, "thresholds": len(THRESHOLDS),
            "nominal_contract_threshold_pairs": 511 * len(THRESHOLDS),
        },
        "admissible_subsets_Lmax_le_1bit": int(admiss_sub.sum()),
        "admissible_pairs_total": total_pairs,
        "by_threshold": per_frac,
        "pooled_admissible_candidates": {
            "n": int(Hall.shape[1]),
            "unique_hit_patterns_on_300_units": len(set(map(bytes, Hall.astype(np.uint8).T))),
            "effective_rank_participation_ratio": q(pr_all, 4),
            "numerical_rank_1e-9": int((lam > 1e-9 * lam.max()).sum()),
            "insample_attribution_eq_1.000": int((all_da >= 1.0).sum()),
            "insample_attribution_ge_0.99": int((all_da >= 0.99).sum()),
            "insample_attribution_ge_0.95": int((all_da >= 0.95).sum()),
        },
        "selected_six_field_contract_similarity": {
            "candidates_with_identical_300_unit_pattern": same_pattern,
            "max_jaccard_any_admissible_candidate": q(float(jac.max()), 4),
            "median_jaccard": q(float(np.median(jac)), 4),
            "candidates_jaccard_ge_0.99": int((jac >= 0.99).sum()),
        },
    }


def _summ(a):
    a = np.asarray(a, dtype=float)
    return {"mean": q(a.mean()), "sd": q(a.std(ddof=1)), "min": q(a.min()),
            "p50": q(np.percentile(a, 50)), "p95": q(np.percentile(a, 95)),
            "p99": q(np.percentile(a, 99)), "max": q(a.max()),
            "max_hits_of_300": int(round(a.max() * 300))}


def _pval(a, obs=1.0):
    a = np.asarray(a, dtype=float)
    return q((1 + int((a >= obs - 1e-12).sum())) / (len(a) + 1), 6)


def permutation_null(fr: Freedom, b: int = B_PERM) -> dict:
    """Two nulls on the same 10-fold nested selection procedure.

    A. Wrong-document correspondence: within each condition the 50 query documents
       are paired with a random derangement of the 50 gold documents (sentence slot
       k with slot k); extraction accuracy against a wrong gold document is
       measured on committed texts/facts.  The strict rule (L_max <= 1 bit) is
       expected to abstain; a relaxed rule (analytic doc-null bound kept, L_max
       dropped) and a hindsight oracle over all doc-null-admissible candidates are
       also run.
    B. Sentence reshuffle within condition: each document draws 16 of the 800
       condition sentences without replacement, preserving the per-condition
       marginal distribution of sentence field-correctness masks but destroying
       document-level alignment.  The exact strict rule is re-run.
    """
    rng = np.random.default_rng(SEED_PERM)
    named = fr.state.cand_named
    allm = fr.state.cand_all
    sel_si = fr.state.sidx[tuple(sorted(FIELDS.index(x) for x in PRIMARY_CONTRACT))]
    fr.build_wrong_matrix()
    # doc-null admissibility only (used for the relaxed Null-A rule)
    docnull_only = {frac: fr.state.admiss_th[frac] for frac in THRESHOLDS}
    pooled = {}
    for cond in CONDS:
        arr = []
        for d in fr.state.doc_ids:
            for sid in fr.state.docs[d]:
                arr.append(fr.state.masks[cond][sid])
        pooled[cond] = np.array(arr, dtype=np.int32)
    out_a = {k: [] for k in ("proc_strict", "proc_relaxed", "proc_relaxed_named", "oracle", "fixed")}
    out_b = {k: [] for k in ("proc", "oracle", "fixed")}
    sel_a = Counter()
    sel_b = Counter()
    abstain_a = 0
    t0 = time.time()
    for it in range(b):
        # ---- Null A: wrong-document correspondence ------------------------ #
        pi = [fr.derange(rng, fr.D) for _ in range(fr.C)]
        M = fr.wrong_counts(pi)
        h, t, sel, _ = fr.nested_cv(M, fr.folds, allm)
        out_a["proc_strict"].append(h / t)
        abstain_a += sum(1 for k in sel if k == "ABSTAIN")
        h, t, sel, _ = fr.nested_cv(M, fr.folds, allm, admiss_th=docnull_only, budget=np.inf)
        out_a["proc_relaxed"].append(h / t)
        sel_a.update(sel)
        h, t, _, _ = fr.nested_cv(M, fr.folds, named, admiss_th=docnull_only, budget=np.inf)
        out_a["proc_relaxed_named"].append(h / t)
        od, _, _ = fr.oracle_pooled(M, allm, admiss_th=docnull_only, budget=np.inf)
        out_a["oracle"].append(od)
        out_a["fixed"].append(float((M[:, sel_si] >= 6).sum() / 300.0))
        # ---- Null B: sentence reshuffle within condition ----------------- #
        f = np.zeros((fr.C * fr.D, 1 << NF), dtype=np.int32)
        for ci, cond in enumerate(CONDS):
            arr = pooled[cond].copy()
            rng.shuffle(arr)
            seg = arr.reshape(fr.D, 16)
            for di in range(fr.D):
                np.add.at(f[ci * fr.D + di], seg[di], 1)
        for bit_i in range(NF):
            bit = 1 << bit_i
            idx0 = np.array([m for m in range(1 << NF) if not (m & bit)], dtype=np.int32)
            f[:, idx0] += f[:, idx0 | bit]
        Mb = f[:, fr.subset_bits]
        h, t, sel, _ = fr.nested_cv(Mb, fr.folds, allm)
        out_b["proc"].append(h / t)
        sel_b.update(sel)
        od, _, _ = fr.oracle_pooled(Mb, allm)
        out_b["oracle"].append(od)
        out_b["fixed"].append(float((Mb[:, sel_si] >= 6).sum() / 300.0))
    obs = 1.0
    res = {
        "n_permutations": b, "seed": SEED_PERM, "runtime_s": q(time.time() - t0, 2),
        "observed_heldout_doc_attribution": obs,
        "null_A_wrong_document_correspondence": {
            "description": ("within each of the 6 conditions query documents are paired with a random "
                            "derangement of the 50 gold documents (sentence slot k vs slot k); the "
                            "extraction-vs-wrong-gold field match is computed from committed texts and facts"),
            "strict_rule_abstains_folds": abstain_a,
            "strict_rule_heldout": {**_summ(out_a["proc_strict"]),
                                    "note": "0/300 when the L_max<=1 bit reliability gate admits nothing; folds_abstained counts 10 per permutation"},
            "relaxed_rule_selection_511": {**_summ(out_a["proc_relaxed"]), "permutation_pvalue_vs_300_of_300": _pval(out_a["proc_relaxed"])},
            "relaxed_rule_selection_named5": {**_summ(out_a["proc_relaxed_named"]),
                                               "permutation_pvalue_vs_300_of_300": _pval(out_a["proc_relaxed_named"])},
            "hindsight_oracle_doc_null_admissible": {
                **_summ(out_a["oracle"]), "permutation_pvalue_vs_300_of_300": _pval(out_a["oracle"]),
                "note": "max pooled doc attribution over all doc-null-admissible (subset, threshold) candidates on the same 300 units, in hindsight"},
            "fixed_six_field_contract_6_of_16": _summ(out_a["fixed"]),
            "selection_counts_relaxed": dict(sel_a),
        },
        "null_B_sentence_reshuffle_within_condition": {
            "description": ("each document draws 16 of the 800 condition sentences without replacement: "
                            "per-condition sentence mask marginals are preserved, document-level alignment "
                            "is destroyed; the exact strict 10-fold nested selection rule is re-run"),
            "procedure_511_subsets": {**_summ(out_b["proc"]), "permutation_pvalue_vs_300_of_300": _pval(out_b["proc"])},
            "hindsight_oracle_admissible_candidates": {**_summ(out_b["oracle"]),
                                                         "permutation_pvalue_vs_300_of_300": _pval(out_b["oracle"])},
            "fixed_six_field_contract_6_of_16": _summ(out_b["fixed"]),
            "selection_counts": dict(sel_b),
        },
    }
    return res


def closed_class_search(fr: Freedom) -> dict:
    """Exhaustive search restricted to the six closed-class fields (no agent/predicate/patient)."""
    state = fr.state
    closed = ["polarity", "quantity", "time_dir", "modality", "attribution", "causation"]
    mask = np.array([all(FIELDS[j] in closed for j in comb) for comb in state.subsets], dtype=bool)
    h, t, sel, picks = fr.nested_cv(fr.cnt, fr.folds, mask)
    si = picks[0][0]
    frac = picks[0][1]
    k = int(math.ceil(frac * 16 - 1e-9))
    da = (fr.cnt[:, si] >= k)
    per = {cond: q(float(da[ci * fr.D:(ci + 1) * fr.D].mean())) for ci, cond in enumerate(CONDS)}
    details = state.contract_details(si, frac)
    sem = X.semantic_checks(state, si, frac)
    return {
        "closed_class_fields": closed,
        "subsets_in_family": int(mask.sum()),
        "selection_counts": sel,
        "heldout_hits": h, "heldout_n": t, "heldout": q(h / t),
        "selected_fields": [FIELDS[j] for j in state.subsets[si]],
        "threshold_of_16": k,
        "per_condition_heldout": per,
        "details": details,
        "semantic_checks": sem,
    }


def threshold_grid_sensitivity(fr: Freedom) -> dict:
    """Vary the threshold grid of the exhaustive selection rule (same budget/bound)."""
    state = fr.state
    out = {}
    all_fracs = [i / 16.0 for i in range(5, 13)]
    grids = {
        "6_to_10_of_16_paper": [f for f in all_fracs if 6 <= round(f * 16) <= 10],
        "5_to_10_of_16": [f for f in all_fracs if 5 <= round(f * 16) <= 10],
        "6_to_12_of_16": [f for f in all_fracs if 6 <= round(f * 16) <= 12],
        "7_to_11_of_16": [f for f in all_fracs if 7 <= round(f * 16) <= 11],
        "single_6_of_16": [6 / 16.0],
        "single_8_of_16": [8 / 16.0],
        "single_10_of_16": [10 / 16.0],
    }
    for name, grid in grids.items():
        hits = tot = 0
        sel = Counter()
        for test in fr.folds:
            dev = np.array([i for i in range(fr.D) if i not in set(int(x) for x in test)])
            lm = np.zeros(len(state.subsets))
            for ci in range(fr.C):
                rows = ci * fr.D + dev
                tpr = fr.cnt[rows].sum(0) / (len(dev) * 16.0)
                with np.errstate(divide="ignore", invalid="ignore"):
                    l = np.where(tpr > 0, -np.log2(np.where(tpr > 0, tpr, 1.0)), np.inf)
                lm = np.maximum(lm, l)
            dev_rows = np.concatenate([ci * fr.D + dev for ci in range(fr.C)])
            best = None
            for frac in grid:
                k = int(math.ceil(frac * 16 - 1e-9))
                adm = np.array([X.doc_null_bound(float(fr.f[si]), frac) <= H.NULL_BOUND_MAX
                                for si in range(len(state.subsets))])
                ok = np.where((lm <= H.BUDGET) & adm)[0]
                if len(ok) == 0:
                    continue
                das = (fr.cnt[np.ix_(dev_rows, ok)] >= k).sum(0) / len(dev_rows)
                for j, si in enumerate(ok):
                    key = (round(float(das[j]), 6), round(float(fr.h2_hat[si]), 6), frac)
                    if best is None or key > best[0]:
                        best = (key, int(si), frac)
            test_rows = np.concatenate([ci * fr.D + np.asarray(test) for ci in range(fr.C)])
            if best is None:
                sel["ABSTAIN"] += 1
            else:
                _, si, frac = best
                k = int(math.ceil(frac * 16 - 1e-9))
                hits += int((fr.cnt[np.ix_(test_rows, [si])][:, 0] >= k).sum())
                sel[",".join(FIELDS[j] for j in state.subsets[si]) + f"@{k}/16"] += 1
            tot += len(test_rows)
        out[name] = {"thresholds_of_16": sorted(set(int(round(x * 16)) for x in grid)),
                     "heldout_hits": hits, "heldout_n": tot, "heldout": q(hits / tot),
                     "selection": dict(sel)}
    return out


def split_half(fr: Freedom, r: int = R_SPLIT) -> dict:
    rng = np.random.default_rng(SEED_SPLIT)
    allm = fr.state.cand_all
    hits, devs, picks = [], [], Counter()
    by_sel = {}
    for _ in range(r):
        perm = rng.permutation(fr.D)
        dev, test = perm[:25], perm[25:]
        best = fr.select_vec(fr.cnt, dev, allm)
        _, si, frac, dev_da = best
        k = int(math.ceil(frac * 16 - 1e-9))
        test_rows = np.concatenate([ci * fr.D + test for ci in range(fr.C)])
        h = int((fr.cnt[np.ix_(test_rows, [si])][:, 0] >= k).sum())
        hits.append(h / len(test_rows))
        devs.append(dev_da)
        name = ",".join(FIELDS[j] for j in fr.state.subsets[si]) + f"@{k}/16"
        picks[name] += 1
        by_sel.setdefault(name, []).append(h / len(test_rows))
    hits = np.array(hits)
    devs = np.array(devs)
    return {
        "n_splits": r, "seed": SEED_SPLIT, "split": "25 dev documents (150 units) / 25 held-out documents (150 units)",
        "heldout_doc_attribution": {
            "mean": q(hits.mean()), "sd": q(hits.std(ddof=1)), "min": q(hits.min()),
            "p2.5": q(np.percentile(hits, 2.5)), "p50": q(np.percentile(hits, 50)),
            "p97.5": q(np.percentile(hits, 97.5)), "max": q(hits.max()),
            "mean_hits_of_150": q(hits.mean() * 150, 2),
            "splits_below_0.99": int((hits < 0.99).sum()),
        },
        "dev_in_sample_attribution": {"mean": q(devs.mean()), "min": q(devs.min())},
        "selection_optimism_mean_dev_minus_heldout": q(float((devs - hits).mean())),
        "selection_counts": dict(picks.most_common(20)),
        "heldout_by_selection": {k: {"n": len(v), "mean": q(float(np.mean(v))), "min": q(float(np.min(v)))}
                                  for k, v in sorted(by_sel.items(), key=lambda kv: -len(kv[1]))[:10]},
    }


def rule_sensitivity(fr: Freedom, budgets=(0.5, 0.75, 1.0, 1.25, 1.5, 2.0),
                     bounds=(1e-3, 1e-6, 1e-9, 1e-12)) -> dict:
    allm = fr.state.cand_all
    out = {}
    for b in budgets:
        row = {}
        for nb in bounds:
            admiss = {}
            for frac in THRESHOLDS:
                admiss[frac] = np.array([X.doc_null_bound(float(fr.f[si]), frac) <= nb
                                         for si in range(len(fr.state.subsets))])
            h, t, sel, _ = fr.nested_cv(fr.cnt, fr.folds, allm, admiss_th=admiss, budget=b)
            row[f"null_bound_{nb:.0e}"] = {
                "heldout_hits": h, "heldout_n": t, "heldout": q(h / t),
                "selection": sel,
            }
        out[f"budget_{b}"] = row
    return out


def w4_cross_draw(fr: Freedom) -> dict:
    state = fr.state
    facts, docs, texts = W4.load_w4()
    field_ok = H.field_ok_for(facts, texts)
    doc_ids = sorted(docs)
    assert len(doc_ids) == fr.D
    cnt_w4 = np.zeros((fr.C * fr.D, len(state.subsets)), dtype=np.int32)
    for ci, cond in enumerate(CONDS):
        for di, d in enumerate(doc_ids):
            masks = []
            for sid in docs[d]:
                ok = field_ok[cond][sid]
                m = 0
                for j, f in enumerate(FIELDS):
                    if ok[f]:
                        m |= 1 << j
                masks.append(m)
            cnt_w4[ci * fr.D + di] = superset_counts(masks, fr.subset_bits)

    def doc_stats(M, si, frac):
        k = int(math.ceil(frac * 16 - 1e-9))
        hit = M[:, si] >= k
        per = {}
        for ci, cond in enumerate(CONDS):
            seg = hit[ci * fr.D:(ci + 1) * fr.D]
            per[cond] = {"hits": int(seg.sum()), "n": fr.D, "rate": q(float(seg.mean()))}
        tpr = {}
        for ci, cond in enumerate(CONDS):
            seg = M[ci * fr.D:(ci + 1) * fr.D, si] / 16.0
            tpr[cond] = q(float(seg.mean()), 4)
        return {"fields": [FIELDS[j] for j in state.subsets[si]], "threshold_of_16": k,
                "pooled_hits": int(hit.sum()), "pooled_n": len(hit), "pooled": q(float(hit.mean())),
                "per_condition": per, "sentence_tpr_per_condition": tpr,
                "mean_sentence_tpr": q(float(np.mean(list(tpr.values()))), 4)}

    # sanity: reproduce committed W4 frozen-primary-rule 8/16 cat4 attribution
    cat4_si = state.sidx[tuple(sorted(FIELDS.index(x) for x in H.ALL_CONTRACTS["cat4"]))]
    cat4_8 = doc_stats(cnt_w4, cat4_si, 0.5)
    committed_w4 = json.loads((H.RESULTS / "w4_frozen_rule.json").read_text(encoding="utf-8"))
    exp = committed_w4["frozen_primary_rule"]["w4_doc_attribution"]
    sanity = {"recomputed_cat4_8_of_16": cat4_8["pooled_hits"], "committed_cat4_8_of_16": exp["hits"],
              "matches": bool(cat4_8["pooled_hits"] == exp["hits"])}

    # apply the primary-selected six-field contract at 6/16 to W4
    sel_si = state.sidx[tuple(sorted(FIELDS.index(x) for x in PRIMARY_CONTRACT))]
    apply_primary_to_w4 = doc_stats(cnt_w4, sel_si, PRIMARY_THRESHOLD)
    core6_si = state.sidx[tuple(sorted(FIELDS.index(x) for x in H.ALL_CONTRACTS["core6"]))]
    apply_core6_6_to_w4 = doc_stats(cnt_w4, core6_si, PRIMARY_THRESHOLD)

    # run the exhaustive nested rule on W4 and transfer back to the primary draw
    h, t, sel, picks = fr.nested_cv(cnt_w4, fr.folds, state.cand_all)
    pick = Counter(tuple(p) for p in picks).most_common(1)[0][0]
    w4_si, w4_frac = int(pick[0]), float(pick[1])
    w4_selected_on_w4 = doc_stats(cnt_w4, w4_si, w4_frac)
    w4_selected_on_primary = doc_stats(fr.cnt, w4_si, w4_frac)

    # full-data selection on W4 (what the rule picks when W4 is the development corpus)
    best_w4 = fr.select_vec(cnt_w4, fr.doc_idx, state.cand_all)
    _, bsi, bfrac, bda = best_w4
    full_w4_selection = doc_stats(cnt_w4, bsi, bfrac)
    full_w4_selection["mean_dev_doc_attribution"] = q(bda)
    full_w4_selection["on_primary"] = doc_stats(fr.cnt, bsi, bfrac)

    return {
        "draw": "paper/results/w4_kaggle_gpu (doc ids D0000--D0049), same synthetic template generator",
        "caveat": ("W4 is a second draw from the same generator (not a new domain, shared lexicon); "
                   "the W4 run predates the rule, so this is an out-of-draw frozen-application check, "
                   "not a pre-registered new-domain test."),
        "sanity_reproduces_committed_w4": sanity,
        "primary_selected_contract_applied_to_w4": apply_primary_to_w4,
        "core6_6_of_16_applied_to_w4": apply_core6_6_to_w4,
        "exhaustive_nested_on_w4": {"heldout_hits": h, "heldout_n": t, "heldout": q(h / t),
                                    "selection": sel},
        "w4_selected_contract_on_w4": w4_selected_on_w4,
        "w4_selected_contract_transferred_to_primary": w4_selected_on_primary,
        "full_data_selection_on_w4": full_w4_selection,
    }


def render_md(res: dict) -> str:
    L = ["# Selection-freedom and overfitting diagnostics for the exhaustive contract search (offline)", ""]
    L.append("Post hoc; committed files only (`realmt_b2`, `w4_kaggle_gpu`, 800-fact generator sample seed 7); "
             "no model call, no new data.")
    L += ["", "## 1. Lattice census and effective degrees of freedom", "", "```json",
          json.dumps(res["lattice_census"], indent=1, ensure_ascii=False), "```"]
    L += ["", "## 2. Permutation null of the full selection procedure", "", "```json",
          json.dumps(res["permutation_null"], indent=1, ensure_ascii=False), "```"]
    L += ["", "## 3. 50/50 split-half selection", "", "```json",
          json.dumps(res["split_half"], indent=1, ensure_ascii=False), "```"]
    L += ["", "## 4. Rule-hyperparameter sensitivity", "", "```json",
          json.dumps(res["rule_sensitivity"], indent=1, ensure_ascii=False), "```"]
    L += ["", "## 4b. Threshold-grid sensitivity", "", "```json",
          json.dumps(res["threshold_grid_sensitivity"], indent=1, ensure_ascii=False), "```"]
    L += ["", "## 4c. Closed-class-only exhaustive search (63 subsets)", "", "```json",
          json.dumps(res["closed_class_search"], indent=1, ensure_ascii=False), "```"]
    L += ["", "## 5. Out-of-draw validation (W4)", "", "```json",
          json.dumps(res["w4_cross_draw"], indent=1, ensure_ascii=False), "```"]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(H.RESULTS / "selection_freedom"))
    ap.add_argument("--permutations", type=int, default=B_PERM)
    ap.add_argument("--splits", type=int, default=R_SPLIT)
    args = ap.parse_args()
    fr = Freedom()
    res = {
        "protocol": {
            "date": "2027-01-02", "post_hoc": True,
            "note": ("Selection-freedom diagnostics on the same 50 committed documents; no new data, "
                     "no model call, no pre-registration claim. The primary 298/300 and exhaustive "
                     "300/300 results are unchanged; these are uncertainty/overfitting diagnostics."),
            "seeds": {"permutation": SEED_PERM, "split_half": SEED_SPLIT},
        },
        "lattice_census": census(fr),
        "permutation_null": permutation_null(fr, args.permutations),
        "split_half": split_half(fr, args.splits),
        "rule_sensitivity": rule_sensitivity(fr),
        "threshold_grid_sensitivity": threshold_grid_sensitivity(fr),
        "closed_class_search": closed_class_search(fr),
        "w4_cross_draw": w4_cross_draw(fr),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    jp = out.with_suffix(".json")
    jp.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    jp.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    pn = res["permutation_null"]
    print("census: admiss pairs", res["lattice_census"]["admissible_pairs_total"],
          "| effective rank", res["lattice_census"]["pooled_admissible_candidates"]["effective_rank_participation_ratio"])
    na = pn["null_A_wrong_document_correspondence"]
    print("null A relaxed procedure mean", na["relaxed_rule_selection_511"]["mean"],
          "max", na["relaxed_rule_selection_511"]["max"],
          "oracle max", na["hindsight_oracle_doc_null_admissible"]["max"],
          "| abstain folds", na["strict_rule_abstains_folds"])
    nb = pn["null_B_sentence_reshuffle_within_condition"]
    print("null B procedure mean", nb["procedure_511_subsets"]["mean"],
          "max", nb["procedure_511_subsets"]["max"],
          "oracle max", nb["hindsight_oracle_admissible_candidates"]["max"])
    print("closed-class search:", res["closed_class_search"]["heldout_hits"], "/ 300",
          res["closed_class_search"]["selection_counts"])
    print("split-half: mean", res["split_half"]["heldout_doc_attribution"]["mean"],
          "min", res["split_half"]["heldout_doc_attribution"]["min"])
    print("W4: primary->W4", res["w4_cross_draw"]["primary_selected_contract_applied_to_w4"]["pooled_hits"], "/300",
          "| W4 nested", res["w4_cross_draw"]["exhaustive_nested_on_w4"]["heldout_hits"], "/300",
          "| W4 sel->primary", res["w4_cross_draw"]["w4_selected_contract_transferred_to_primary"]["pooled_hits"], "/300")
    print("wrote", jp, jp.with_suffix(".md"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
