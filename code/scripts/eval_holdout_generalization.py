#!/usr/bin/env python3
"""Held-out, nested, and out-of-vocabulary generalization tests (W1/W2/Q3).

Review weaknesses W1/W2 object that the closed-domain headline (core6 document
attribution 0.90--1.00 on 4,800 NLLB translations) is measured on the same data
that chose the contract (core6) and the 8/16 document threshold, with a lexicon
that shares 99.6% of the corpus vocabulary.  This script answers that objection
with new, fully offline measurements (no model, no network; re-extraction from
the committed translations):

  1. ``nested_doc_cv``   -- 10-fold document cross-validation.  For every fold
     the contract and the document threshold are chosen ONLY on the 45
     development documents, by a pre-registered rule (maximize mean dev
     document attribution among contracts whose worst-condition reliability
     loss L_A(C) = -log2 TPR_A(C) stays inside the one-bit budget, Corollary 1;
     ties: higher H2(C), then the stricter threshold), and the chosen rule is
     scored on the 5 held-out documents.  We report the pooled held-out
     document attribution / sentence TPR and the in-sample oracle for contrast
     (selection optimism).
  2. ``nested_lolo``     -- leave-one-language-out nested selection: for each
     held-out condition the rule is fitted on the other five conditions and
     scored on the held-out language (50 documents).
  3. ``nested_fixed_core6_threshold`` -- contract fixed a priori to core6; only
     the document threshold (6/16 .. 10/16) is selected on dev folds, scored
     on held-out documents (tests the post-hoc 8/16 choice alone).
  4. ``vocab_holdout``   -- vocabulary-held-out (out-of-vocabulary) 2-fold
     cross-validation over the open-class entity inventory: agents and
     patients are split into disjoint vocabularies A/B; lexicon L_A is the
     frozen Stage-2 lexicon with every held-out (B) agent/patient entry
     DELETED, and vice versa.  Every translation is scored by a lexicon that
     does not know its agent/patient vocabulary (OOD) and, where possible, by
     one that does (ID).  Open-class overlap on the OOD subset is audited and
     reported (expected 0.000).
  5. ``vocab_coverage_curve`` -- exact combinatorial curve: mean sentence TPR
     of each contract as a function of the fraction of the entity vocabulary
     covered by the lexicon (all 2^4 x 2^4 = 256 subsets enumerated).
  6. ``open_domain_nested`` -- leave-one-document-out nested selection on the
     120-sentence open-domain benchmark (cached LLM extractions, 12 docs), the
     vocabulary-independent counterpart.

Everything is deterministic (seeded) and re-scored from committed files:
``paper/results/realmt_b2/*.jsonl`` and ``paper/results/open_domain/*.jsonl``.

Usage:
    python3 scripts/eval_holdout_generalization.py \
        --out ../paper/results/holdout_generalization
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint import multilingual as M  # noqa: E402
from truthprint.challenge import ext_invariants as ch_ext_invariants, sample_fact  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
CLOSED = RESULTS / "realmt_b2"
OPEN = RESULTS / "open_domain"
CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
_LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL_CONTRACTS = {
    "cat4": CAT4,
    "cat6": CAT6,
    "core6": CONTRACTS["core6"],
    "robust7": CONTRACTS["robust7"],
    "full9": CONTRACTS["full9"],
}
CONTRACT_ORDER = ("cat4", "cat6", "core6", "robust7", "full9")
THRESHOLDS = (0.375, 0.4375, 0.5, 0.5625, 0.625)  # 6/16 .. 10/16
OPEN_CONDS = ("clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar")
VOCOV_AGENTS = ["the developer", "the engineer", "the operator", "the analyst"]
VOCOV_PATIENTS = ["server error", "memory leak", "config drift", "cache miss"]
SEED = 20261224
BOOT = 2000
BUDGET = 1.0
DIGITS = 6


def q(x: float) -> float:
    return round(float(x), DIGITS)


def _read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def wilson(successes: int, n: int):
    from truthprint.stats import wilson_ci
    p, lo, hi = wilson_ci(successes, n)
    return [q(p), q(lo), q(hi)]


def cluster_boot_mean_by_doc(doc_values: dict, seed: int = SEED, resamples: int = BOOT):
    """95% percentile CI for a mean that is clustered by document.

    ``doc_values`` maps doc_id -> list of per-(doc, condition) values.  The
    resampling unit is the document (sentences within a document are not
    independent); every resample draws len(docs) documents with replacement.
    """
    docs = sorted(doc_values)
    flat_by_doc = [doc_values[d] for d in docs]
    if not flat_by_doc:
        return [0.0, 0.0, 0.0]
    point = sum(sum(v) for v in flat_by_doc) / sum(len(v) for v in flat_by_doc)
    rng = random.Random(seed)
    means = []
    nd = len(flat_by_doc)
    for _ in range(resamples):
        tot = 0.0
        cnt = 0
        for _ in range(nd):
            v = flat_by_doc[rng.randrange(nd)]
            tot += sum(v)
            cnt += len(v)
        means.append(tot / cnt)
    means.sort()
    lo = means[int(0.025 * resamples)]
    hi = means[min(resamples - 1, int(0.975 * resamples))]
    return [q(point), q(lo), q(hi)]


# --------------------------------------------------------------------------- #
# Closed-domain loading
# --------------------------------------------------------------------------- #
def load_closed():
    facts = {}
    docs = {}
    en_text = {}
    for row in _read_jsonl(CLOSED / "01_source_items.jsonl"):
        sids = []
        for f in row["facts"]:
            sid = f["sent_id"]
            facts[sid] = {k: f[k] for k in FIELDS}
            en_text[sid] = row["watermarked_text"][sid]
            sids.append(sid)
        docs[row["doc_id"]] = sids
    texts = defaultdict(dict)  # cond -> sid -> text
    for t in _read_jsonl(CLOSED / "02_transformations.jsonl"):
        tag = t["transform_id"].rsplit("-", 1)[1]
        if tag in _LANG and t["sent_id"] in facts:
            texts[tag][t["sent_id"]] = t["output_text"]
    return facts, docs, texts, en_text


def field_ok_for(facts, texts, extractor=None):
    """field_ok[cond][sid][field] -> bool."""
    ex = extractor or extract_invariants
    ok = {}
    for cond in CONDS:
        lang = _LANG[cond]
        ok[cond] = {}
        for sid, text in texts[cond].items():
            got = ex(text, lang)
            gold = facts[sid]
            ok[cond][sid] = {f: got.get(f) == gold[f] for f in FIELDS}
    return ok


def contract_ok(field_ok, fields):
    return {cond: {sid: all(d[f] for f in fields) for sid, d in field_ok[cond].items()}
            for cond in CONDS}


def doc_attribution(flags, docs, threshold):
    """per_doc[(doc_id, cond)] -> bool; flags[cond][sid] -> bool."""
    out = {}
    for cond in CONDS:
        if cond not in flags:
            continue
        for doc, sids in docs.items():
            vals = [flags[cond].get(s) for s in sids if s in flags[cond]]
            if not vals:
                continue
            out[(doc, cond)] = (sum(bool(v) for v in vals) / len(vals)) >= threshold
    return out


def h2_contract(facts, fields):
    counts = Counter(tuple(facts[s].get(x) for x in fields) for s in facts)
    n = len(facts)
    p = [c / n for c in counts.values()]
    f = sum(x * x for x in p)
    return {"distinct": len(counts), "collision_prob": q(f), "H2_bits": q(-math.log2(f))}


def contract_floors():
    """Contract floors on the paper's 800-fact generator sample (seed 7).

    Same sample and estimator as ``eval_contract_ablation.py``: H2 is the
    empirical collision entropy over the 800 sampled facts and the floor is
    the unbiased pairwise collision estimate (sum c^2 - N) / (N (N - 1)) --
    for core6 this is the paper's 7.29 bits / 5.15e-3.
    """
    rng = random.Random(7)
    gen = [ch_ext_invariants(sample_fact(rng)) for _ in range(800)]
    out = {}
    n = len(gen)
    for c in CONTRACT_ORDER:
        fields = ALL_CONTRACTS[c]
        counts = Counter(tuple(f[k] for k in fields) for f in gen)
        s2 = sum(v * v for v in counts.values())
        p = [v / n for v in counts.values()]
        out[c] = {"distinct": len(counts), "H2_bits": q(-math.log2(sum(x * x for x in p))),
                  "collision_prob": q((s2 - n) / (n * (n - 1))),
                  "empirical_collision_prob": q(sum(x * x for x in p))}
    return out


def sentence_tpr_by_cond(flags, conds=CONDS):
    out = {}
    for c in conds:
        vals = list(flags[c].values())
        out[c] = q(sum(vals) / len(vals)) if vals else 0.0
    return out


def loss_from_tpr(tpr):
    return q(-math.log2(tpr)) if tpr > 0 else float("inf")


def doc_null_bound(f: float, threshold: float, n: int = 16, tau: int = 32) -> float:
    """Analytic id-addressed document-null bound for a contract with floor f.

    In id-addressed verification the ledger entry is supplied out of band, so
    one unrelated sentence reproduces its tag with probability
    a = f + (1 - f) 2^-tau (Lemma 3 / Proposition 4); a document is attributed
    when at least ceil(threshold * n) of its n sentences do, so the
    per-document-pair bound is the binomial upper tail
    P[Bin(n, a) >= ceil(threshold n)].  (Under id-free search the applicable
    pair null is the Proposition 4 majority tail with q = 1-(1-f)^n, which is
    much larger; see ``eval_contract_roles.py``.)
    """
    p = f + (1.0 - f) * (2.0 ** -tau)
    k = int(math.ceil(threshold * n - 1e-9))
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


NULL_BOUND_MAX = 1e-9


def budget_metrics(flags, conds=CONDS):
    t = sentence_tpr_by_cond(flags, conds)
    mean_tpr = sum(t.values()) / len(t)
    return {
        "sentence_tpr": t,
        "mean_sentence_tpr": q(mean_tpr),
        "loss_mean": loss_from_tpr(mean_tpr),
        "loss_max": q(max(loss_from_tpr(v) for v in t.values())),
    }


def select_rule(dev_stats, contract_names=CONTRACT_ORDER, thresholds=THRESHOLDS):
    """Pre-registered selection rule on a development split.

    Admissible iff (i) L_max(C) <= 1 bit on dev (Corollary 1 one-bit budget)
    and (ii) the analytic id-addressed document-null bound P[Bin(16, a) >=
    ceil(16 t)] <= 1e-9 per document pair with a = f_C + (1-f_C)2^-32
    (Lemma 3 / Proposition 4 with the ledger entry supplied out of band).
    Objective: maximize mean dev document attribution; tie-break higher
    H2(C), then the stricter threshold.
    """
    best = None
    for c in contract_names:
        st = dev_stats[c]
        if st["loss_max"] > BUDGET:
            continue
        f_c = st.get("collision_prob") or (2.0 ** -st["H2_bits"])
        for t in thresholds:
            if doc_null_bound(f_c, t) > NULL_BOUND_MAX:
                continue
            da = st["doc_attribution"][str(t)]["pooled"] if str(t) in st["doc_attribution"] else st["doc_attribution"][t]["pooled"]
            key = (da, st["H2_bits"], t)
            if best is None or key > best[0]:
                best = (key, c, t, da)
    if best is None:
        return None
    return {"contract": best[1], "threshold": best[2], "dev_doc_attribution": best[3],
            "dev_loss_max": dev_stats[best[1]]["loss_max"], "H2_bits": dev_stats[best[1]]["H2_bits"],
            "doc_null_bound": doc_null_bound(dev_stats[best[1]].get("collision_prob") or
                                             2.0 ** -dev_stats[best[1]]["H2_bits"], best[2])}


def dev_stats_from(flags_by_contract, docs, fact_h2, contract_names=CONTRACT_ORDER, thresholds=THRESHOLDS, conds=CONDS):
    out = {}
    for c in contract_names:
        flags = flags_by_contract[c]
        bm = budget_metrics(flags, conds)
        da = {}
        for t in thresholds:
            da[str(t)] = {}
        for t in thresholds:
            per = doc_attribution(flags, docs, t)
            vals = [v for k, v in per.items() if k[1] in conds]
            da[str(t)] = {"pooled": q(sum(vals) / len(vals)) if vals else 0.0,
                          "per_condition": {cc: q(sum(v for (d, k), v in per.items() if k == cc) /
                                                  max(1, sum(1 for (d, k) in per if k == cc)))
                                            for cc in conds}}
        out[c] = {"fields": ALL_CONTRACTS[c], **bm, "H2_bits": q(fact_h2[c]["H2_bits"]),
                  "collision_prob": q(fact_h2[c]["collision_prob"]),
                  "doc_null_bound_by_threshold": {str(t): doc_null_bound(fact_h2[c]["collision_prob"], t)
                                                  for t in thresholds},
                  "doc_attribution": da}
    return out


# --------------------------------------------------------------------------- #
# Nested cross-validation
# --------------------------------------------------------------------------- #
def nested_doc_cv(facts, docs, flags_by_contract, fact_h2, n_folds=10):
    doc_ids = sorted(docs)
    folds = [doc_ids[k::n_folds] for k in range(n_folds)]
    rng_seed = SEED
    del rng_seed
    fold_rows = []
    held_flags = {c: {cond: {} for cond in CONDS} for c in CONTRACT_ORDER}
    held_docvals = defaultdict(list)  # doc -> list of 0/1 over its 6 conditions for the chosen contract
    held_docvals_by_contract = {c: defaultdict(list) for c in CONTRACT_ORDER}
    chosen_sent = defaultdict(list)  # contract -> flags of chosen contract over all test sentences
    for k, test_docs in enumerate(folds):
        test_set = set(test_docs)
        dev_docs = {d: s for d, s in docs.items() if d not in test_set}
        dev_conds = tuple(CONDS)
        dev_stats = {}
        # dev flags: restrict to dev docs' sentences
        dev_flags = {}
        for c in CONTRACT_ORDER:
            dev_flags[c] = {cond: {sid: v for sid, v in flags_by_contract[c][cond].items()
                                   if sid in set(sum(dev_docs.values(), []))}
                            for cond in dev_conds}
        dev_stats = dev_stats_from(dev_flags, dev_docs, fact_h2, contract_names=CONTRACT_ORDER,
                                   thresholds=THRESHOLDS, conds=dev_conds)
        sel = select_rule(dev_stats)
        # Evaluate the chosen (contract, threshold) on the held-out documents
        per = doc_attribution(flags_by_contract[sel["contract"]], {d: docs[d] for d in test_docs}, sel["threshold"])
        att = [1.0 if v else 0.0 for v in per.values()]
        tpr_vals = [flags_by_contract[sel["contract"]][cond][sid]
                    for d in test_docs for sid in docs[d] for cond in CONDS]
        fold_rows.append({
            "fold": k, "test_docs": test_docs, "chosen": sel,
            "heldout_doc_attribution": q(sum(att) / len(att)),
            "heldout_docs": len(att), "heldout_doc_hits": int(sum(att)),
            "heldout_sentence_tpr": q(sum(tpr_vals) / len(tpr_vals)),
        })
        for d in test_docs:
            for cond in CONDS:
                held_docvals[d].append(1.0 if per[(d, cond)] else 0.0)
        for c in CONTRACT_ORDER:
            p2 = doc_attribution(flags_by_contract[c], {d: docs[d] for d in test_docs}, 0.5)
            for (d, cond), v in p2.items():
                held_docvals_by_contract[c][d].append(1.0 if v else 0.0)
    # pooled held-out estimates for the selected rule
    all_att = [v for d in held_docvals for v in held_docvals[d]]
    pooled = q(sum(all_att) / len(all_att))
    ci = cluster_boot_mean_by_doc(held_docvals)
    # sentence-level held-out TPR of the chosen contract (pooled over folds)
    sel_contracts = Counter(r["chosen"]["contract"] for r in fold_rows)
    # pooled tpr: re-derive from per-fold chosen contract
    tot_ok, tot_n = 0, 0
    for r in fold_rows:
        for d in r["test_docs"]:
            for sid in docs[d]:
                for cond in CONDS:
                    tot_n += 1
                    tot_ok += 1 if flags_by_contract[r["chosen"]["contract"]][cond][sid] else 0
    # in-sample oracle: the same rule on the full data (what W2 calls post-hoc)
    full_stats = dev_stats_from(flags_by_contract, docs, fact_h2)
    oracle = select_rule(full_stats)
    oracle_per = doc_attribution(flags_by_contract[oracle["contract"]], docs, oracle["threshold"])
    oracle_att = sum(1 for v in oracle_per.values() if v) / len(oracle_per)
    # per-contract fixed-threshold held-out (doc-fold OOF; equals full-sample for fixed rules)
    fixed_rows = {}
    for c in CONTRACT_ORDER:
        per_c = doc_attribution(flags_by_contract[c], docs, 0.5)
        vals = list(per_c.values())
        fixed_rows[c] = {
            "threshold": 0.5, "doc_attribution_pooled": q(sum(1 for v in vals if v) / len(vals)),
            "doc_attribution_per_condition": {cond: q(sum(1 for (d, k), v in per_c.items() if k == cond and v) /
                                                      max(1, sum(1 for (d, k) in per_c if k == cond)))
                                              for cond in CONDS},
            "doc_attribution_min": q(min(sum(1 for (d, k), v in per_c.items() if k == cond and v) /
                                          max(1, sum(1 for (d, k) in per_c if k == cond)) for cond in CONDS)),
            "doc_attribution_max": q(max(sum(1 for (d, k), v in per_c.items() if k == cond and v) /
                                          max(1, sum(1 for (d, k) in per_c if k == cond)) for cond in CONDS)),
            "sentence_tpr_pooled": q(sum(sum(1 for v in flags_by_contract[c][cond].values() if v) for cond in CONDS) /
                                     sum(len(flags_by_contract[c][cond]) for cond in CONDS)),
            "loss_max": full_stats[c]["loss_max"],
            "doc_attribution": {"threshold": 0.5, "per_condition": {cond: q(sum(1 for (d, k), v in doc_attribution(flags_by_contract[c], docs, 0.5).items() if k == cond and v) /
                                                                         max(1, sum(1 for (d, k) in doc_attribution(flags_by_contract[c], docs, 0.5) if k == cond))) for cond in CONDS}},
        }
    return {
        "n_folds": n_folds,
        "rule": ("admissible: L_max(C) <= 1 bit on dev (Cor.1 budget) AND analytic id-addressed document-null "
                 "bound P[Bin(16,a)>=ceil(16t)] <= 1e-9 per pair with a=f_C+(1-f_C)2^-32 (Prop.4, entry supplied); "
                 "objective: maximize mean dev document attribution; tie-break higher H2(C), then "
                 "stricter threshold; lattice: contracts {cat4,cat6,core6,robust7,full9} x thresholds {6/16..10/16}; "
                 "the id-free majority tail (q=1-(1-f)^16) is reported separately in eval_contract_roles.py"),
        "folds": fold_rows,
        "selection_counts": dict(sel_contracts),
        "heldout_doc_attribution": {"pooled": pooled, "cluster_boot_ci": ci,
                                    "hits": int(sum(all_att)), "n_doc_condition_units": len(all_att)},
        "heldout_sentence_tpr_of_selected": {"pooled": q(tot_ok / tot_n), "n": tot_n,
                                             "wilson": wilson(tot_ok, tot_n)},
        "in_sample_oracle_same_rule": {"contract": oracle["contract"], "threshold": oracle["threshold"],
                                       "doc_attribution": q(oracle_att)},
        "selection_optimism": q(oracle_att - pooled),
        "fixed_contract_t0.5_in_sample": fixed_rows,
    }


# --------------------------------------------------------------------------- #
# Sensitivity of the nested-selection estimate to the fold assignment
# --------------------------------------------------------------------------- #
def _hits_table(flags_by_contract, docs, conds=CONDS):
    """hits[contract][doc_id][cond] = number of sentences of that document that pass."""
    out = {}
    for c in CONTRACT_ORDER:
        out[c] = {d: {cond: int(sum(1 for s in sids if flags_by_contract[c][cond].get(s) is True))
                      for cond in conds}
                  for d, sids in docs.items()}
    return out


def _select_from_hits(hits, dev_ids, docs, fact_h2):
    """Re-apply ``select_rule`` to a development split from precomputed hit counts.

    Same lattice, admissibility tests (L_max <= 1 bit; analytic id-addressed
    document-null bound <= 1e-9), objective, tie-breaks and rounding as
    ``dev_stats_from`` + ``select_rule``.  Used only by the fold-assignment
    sensitivity and leave-one-document-out repeats, and verified against
    ``nested_doc_cv`` on the paper's systematic split.
    """
    n_sent = sum(len(docs[d]) for d in dev_ids)  # sentences per condition in the dev split
    n_units = len(dev_ids) * len(CONDS)
    best = None
    for c in CONTRACT_ORDER:
        tpr = {cond: q(sum(hits[c][d][cond] for d in dev_ids) / n_sent) for cond in CONDS}
        loss_max = max(loss_from_tpr(v) for v in tpr.values())
        if loss_max > BUDGET:
            continue
        f_c = fact_h2[c]["collision_prob"] or (2.0 ** -fact_h2[c]["H2_bits"])
        for t in THRESHOLDS:
            if doc_null_bound(f_c, t) > NULL_BOUND_MAX:
                continue
            da = q(sum(1 for d in dev_ids for cond in CONDS
                       if hits[c][d][cond] / len(docs[d]) >= t) / n_units)
            key = (da, fact_h2[c]["H2_bits"], t)
            if best is None or key > best[0]:
                best = (key, c, t)
    if best is None:
        return None
    return {"contract": best[1], "threshold": best[2]}


def _percentile(sorted_vals, pct):
    """Linear-interpolation percentile of an already sorted list."""
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * pct / 100.0
    lo_i = int(math.floor(k))
    hi_i = min(lo_i + 1, len(sorted_vals) - 1)
    if lo_i == hi_i:
        return sorted_vals[lo_i]
    return sorted_vals[lo_i] + (sorted_vals[hi_i] - sorted_vals[lo_i]) * (k - lo_i)


def nested_doc_cv_split_sensitivity(facts, docs, flags_by_contract, fact_h2,
                                    n_splits=200, seed=20270101, n_folds=10):
    """How much does the held-out estimate depend on which documents share a fold?

    The paper's nested 10-fold split is one systematic assignment (documents k,
    k+10, ...).  This repeats the identical pre-registered rule on random
    partitions of the same 50 documents (offline; committed extractions only)
    and on a leave-one-document-out refit.  No new data, no new model call, no
    change to the rule.
    """
    doc_ids = sorted(docs)
    hits = _hits_table(flags_by_contract, docs)
    n_units = len(doc_ids) * len(CONDS)

    def run_partition(folds):
        selected = []
        attributed = 0
        for test_docs in folds:
            test_set = set(test_docs)
            dev_ids = [d for d in doc_ids if d not in test_set]
            sel = _select_from_hits(hits, dev_ids, docs, fact_h2)
            c, t = sel["contract"], sel["threshold"]
            selected.append(c)
            for d in test_docs:
                for cond in CONDS:
                    if hits[c][d][cond] / len(docs[d]) >= t:
                        attributed += 1
        return attributed, q(attributed / n_units), dict(Counter(selected))

    # Reference: the paper's systematic split must reproduce nested_doc_cv().
    ref_folds = [doc_ids[k::n_folds] for k in range(n_folds)]
    ref_hits, ref_pooled, ref_counts = run_partition(ref_folds)

    rng = random.Random(seed)
    pooled_values = []
    sel_total = Counter()
    all_cat4 = 0
    pattern_counts = Counter()
    for _ in range(n_splits):
        shuffled = doc_ids[:]
        rng.shuffle(shuffled)
        folds = [shuffled[i::n_folds] for i in range(n_folds)]
        _, p, counts = run_partition(folds)
        pooled_values.append(p)
        sel_total.update(counts)
        pattern_counts[",".join(f"{k}:{v}" for k, v in sorted(counts.items()))] += 1
        if set(counts) == {"cat4"}:
            all_cat4 += 1

    vals = sorted(pooled_values)
    mean = sum(vals) / len(vals)
    sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / (len(vals) - 1)) if len(vals) > 1 else 0.0
    return {
        "design": ("identical nested rule as nested_doc_cv, refitted on random %d-fold partitions of the "
                   "same 50 documents (%d splits, seed %d); plus leave-one-document-out. Offline, committed "
                   "extractions only; post-hoc sensitivity check, no new data.") % (n_folds, n_splits, seed),
        "n_splits": n_splits, "seed": seed, "n_folds": n_folds,
        "n_units_per_split": n_units,
        "reference_systematic_split": {"hits": ref_hits, "pooled": ref_pooled,
                                        "selection_counts": ref_counts},
        "random_splits": {
            "pooled_mean": q(mean), "pooled_sd": q(sd),
            "pooled_min": q(vals[0]), "pooled_p2_5": q(_percentile(vals, 2.5)),
            "pooled_p97_5": q(_percentile(vals, 97.5)), "pooled_max": q(vals[-1]),
            "splits_below_0.9933": int(sum(1 for v in vals if v < 0.993333)),
            "splits_below_0.99": int(sum(1 for v in vals if v < 0.99)),
            "splits_below_0.98": int(sum(1 for v in vals if v < 0.98)),
            "splits_all_cat4": all_cat4,
            "selection_pattern_counts": dict(pattern_counts),
            "fold_selection_counts_total": dict(sel_total),
            "fold_fits_total": n_splits * n_folds,
            "pooled_values": [q(v) for v in pooled_values],
        },
        "leave_one_document_out": nested_doc_cv_leave_one_document_out(
            facts, docs, flags_by_contract, fact_h2, hits=hits),
    }


def nested_doc_cv_leave_one_document_out(facts, docs, flags_by_contract, fact_h2, hits=None):
    """Leave-one-document-out refit of the identical nested rule (50 folds)."""
    doc_ids = sorted(docs)
    hits = hits or _hits_table(flags_by_contract, docs)
    n_units = len(doc_ids) * len(CONDS)
    selected = []
    attributed = 0
    rows = []
    for test_doc in doc_ids:
        dev_ids = [d for d in doc_ids if d != test_doc]
        sel = _select_from_hits(hits, dev_ids, docs, fact_h2)
        c, t = sel["contract"], sel["threshold"]
        a = sum(1 for cond in CONDS if hits[c][test_doc][cond] / len(docs[test_doc]) >= t)
        attributed += a
        selected.append(c)
        rows.append({"heldout_doc": test_doc, "chosen_contract": c, "threshold": t,
                     "attributed_units": a})
    return {"n_folds": len(doc_ids), "selection_counts": dict(Counter(selected)),
            "heldout_doc_attribution": {"pooled": q(attributed / n_units), "hits": attributed,
                                        "n": n_units},
            "rows": rows}


def nested_lolo(facts, docs, flags_by_contract, fact_h2):
    rows = []
    for held in CONDS:
        dev_conds = tuple(c for c in CONDS if c != held)
        dev_flags = {c: {cond: flags_by_contract[c][cond] for cond in dev_conds} for c in CONTRACT_ORDER}
        st = dev_stats_from(dev_flags, docs, fact_h2, conds=dev_conds)
        sel = select_rule(st)
        per = doc_attribution({held: flags_by_contract[sel["contract"]][held]}, docs, sel["threshold"])
        vals = [per[k2] for k2 in sorted(per)]
        tpr = q(sum(flags_by_contract[sel["contract"]][held].values()) / len(flags_by_contract[sel["contract"]][held]))
        rows.append({"held_out_condition": held, "chosen": sel,
                     "heldout_doc_attribution": q(sum(1 for v in vals if v) / len(vals)),
                     "heldout_docs": len(vals), "heldout_sentence_tpr": tpr})
    pooled = sum(r["heldout_doc_attribution"] for r in rows) / len(rows)
    return {"rows": rows,
            "selection_counts": dict(Counter(r["chosen"]["contract"] for r in rows)),
            "heldout_doc_attribution_mean_over_languages": q(pooled),
            "heldout_doc_attribution_min": q(min(r["heldout_doc_attribution"] for r in rows)),
            "heldout_doc_attribution_max": q(max(r["heldout_doc_attribution"] for r in rows))}


def nested_fixed_contract_threshold(facts, docs, flags_by_contract, fact_h2, contract="core6", n_folds=10):
    doc_ids = sorted(docs)
    folds = [doc_ids[k::n_folds] for k in range(n_folds)]
    rows = []
    held = defaultdict(list)
    for k, test_docs in enumerate(folds):
        test_set = set(test_docs)
        dev_docs = {d: s for d, s in docs.items() if d not in test_set}
        dev_flags = {contract: {cond: {sid: v for sid, v in flags_by_contract[contract][cond].items()
                                       if sid in set(sum(dev_docs.values(), []))} for cond in CONDS}}
        st = dev_stats_from(dev_flags, dev_docs, fact_h2, contract_names=(contract,))
        best = None
        f_c = fact_h2[contract]["collision_prob"]
        for t in THRESHOLDS:
            if doc_null_bound(f_c, t) > NULL_BOUND_MAX:
                continue
            da = st[contract]["doc_attribution"][str(t)]["pooled"]
            key = (da, t)
            if best is None or key > best[0]:
                best = (key, t, da)
        t = best[1]
        per = doc_attribution(flags_by_contract[contract], {d: docs[d] for d in test_docs}, t)
        att = [1.0 if v else 0.0 for v in per.values()]
        rows.append({"fold": k, "chosen_threshold": t, "dev_doc_attribution": best[2],
                     "heldout_doc_attribution": q(sum(att) / len(att))})
        for d in test_docs:
            for cond in CONDS:
                held[d].append(1.0 if per[(d, cond)] else 0.0)
    all_att = [v for d in held for v in held[d]]
    return {"contract": contract, "folds": rows,
            "threshold_counts": dict(Counter(r["chosen_threshold"] for r in rows)),
            "heldout_doc_attribution": {"pooled": q(sum(all_att) / len(all_att)),
                                        "cluster_boot_ci": cluster_boot_mean_by_doc(held),
                                        "hits": int(sum(all_att)), "n": len(all_att)}}


# --------------------------------------------------------------------------- #
# Vocabulary-held-out (out-of-vocabulary) cross-validation
# --------------------------------------------------------------------------- #
def restricted_extractor(vocab_agents, vocab_patients):
    """Return an extractor equal to Stage-2 with held-out entity entries deleted."""
    agents_tbl = {k: v for k, v in M._AGENT.items() if k in vocab_agents}
    patients_tbl = {k: v for k, v in M._PATIENT.items() if k in vocab_patients}

    def ex(text, lang):
        old_a, old_p = M._AGENT, M._PATIENT
        try:
            M._AGENT, M._PATIENT = agents_tbl, patients_tbl
            return M.extract_invariants(text, lang)
        finally:
            M._AGENT, M._PATIENT = old_a, old_p
    return ex


def vocab_holdout(facts, docs, texts):
    """2-fold vocabulary-held-out cross-validation over agents x patients."""
    vA = {"agents": VOCOV_AGENTS[:2], "patients": VOCOV_PATIENTS[:2]}
    vB = {"agents": VOCOV_AGENTS[2:], "patients": VOCOV_PATIENTS[2:]}
    full_ok = field_ok_for(facts, texts)
    del full_ok
    # restricted lexicons
    extA = restricted_extractor(vA["agents"], vA["patients"])
    extB = restricted_extractor(vB["agents"], vB["patients"])
    okA = field_ok_for(facts, texts, extractor=extA)
    okB = field_ok_for(facts, texts, extractor=extB)
    # assignment: ID (lexicon knows BOTH agent and patient) and OOD (lexicon lacks at least one)
    id_assign, ood_assign, ood_both = {}, {}, {}
    for sid in facts:
        a, p = facts[sid]["agent"], facts[sid]["patient"]
        inA = (a in vA["agents"]) and (p in vA["patients"])
        inB = (a in vB["agents"]) and (p in vB["patients"])
        if inA:
            id_assign[sid] = ("A", okA)
            ood_assign[sid] = ("B", okB)   # both held out for B
            ood_both[sid] = True
        elif inB:
            id_assign[sid] = ("B", okB)
            ood_assign[sid] = ("A", okA)
            ood_both[sid] = True
        elif a in vA["agents"] and p in vB["patients"]:
            ood_assign[sid] = ("A", okA)   # agent known, patient held out
            ood_both[sid] = False
        else:  # a in B agents, p in A patients
            ood_assign[sid] = ("B", okB)
            ood_both[sid] = False

    def subset_metrics(assign, sids_sel):
        per_field = {f: [] for f in FIELDS}
        per_contract = {c: [] for c in CONTRACT_ORDER}
        for cond in CONDS:
            for sid in sids_sel:
                ok = assign[sid][1][cond][sid]
                for f in FIELDS:
                    per_field[f].append(1.0 if ok[f] else 0.0)
                for c in CONTRACT_ORDER:
                    per_contract[c].append(1.0 if all(ok[f] for f in ALL_CONTRACTS[c]) else 0.0)
        return {
            "n_sentence_condition_items": len(per_field[FIELDS[0]]),
            "n_sentences": len(sids_sel),
            "field_recovery": {f: q(sum(v) / len(v)) for f, v in per_field.items()},
            "sentence_tpr": {c: q(sum(v) / len(v)) for c, v in per_contract.items()},
            "sentence_tpr_wilson": {c: wilson(int(sum(v)), len(v)) for c, v in per_contract.items()},
        }

    all_sids = sorted(facts)
    both = [s for s in all_sids if ood_both[s]]
    mixed = [s for s in all_sids if not ood_both[s]]
    id_sids = sorted(id_assign)
    res = {
        "vocab_folds": {"A": vA, "B": vB},
        "id": subset_metrics(id_assign, id_sids),
        "ood_any": subset_metrics(ood_assign, all_sids),
        "ood_both_entities": subset_metrics(ood_assign, both),
        "ood_one_entity": subset_metrics(ood_assign, mixed),
        "counts": {"id_sentences": len(id_sids), "ood_both_entities": len(both),
                   "ood_one_entity": len(mixed)},
    }
    # open-class overlap audit: fraction of OOD translations where the restricted
    # lexicon returns ANY open-class marker (agent/patient/predicate) at all
    # versus the gold value.
    def any_marker_rate(assign, sids_sel):
        n = 0
        hit = 0
        for cond in CONDS:
            for sid in sids_sel:
                ex = extA if assign[sid][0] == "A" else extB
                got = ex(texts[cond][sid], _LANG[cond])
                n += 1
                if got.get("agent") is not None or got.get("patient") is not None:
                    hit += 1
        return q(hit / n) if n else 0.0

    res["ood_entity_marker_rate"] = {"ood_both_entities": any_marker_rate(ood_assign, both),
                                     "ood_any": any_marker_rate(ood_assign, all_sids),
                                     "id": any_marker_rate(id_assign, id_sids)}
    # document attribution under the vocabulary-held-out lexicons: per lexicon
    # fold over all 50 docs x 6 conditions (a deployment has one fixed lexicon)
    doc_rows = {}
    for name, ok in (("A", okA), ("B", okB)):
        fl = contract_ok(ok, ALL_CONTRACTS["cat4"])
        fl_core = contract_ok(ok, ALL_CONTRACTS["core6"])
        per4 = doc_attribution(fl, docs, 0.5)
        per6 = doc_attribution(fl_core, docs, 0.5)
        doc_rows[name] = {
            "cat4_doc_attribution": q(sum(1 for v in per4.values() if v) / len(per4)),
            "core6_doc_attribution": q(sum(1 for v in per6.values() if v) / len(per6)),
        }
    res["per_lexicon_doc_attribution"] = doc_rows
    # per-condition field recovery on the OOD (both entities held out) subset
    per_cond = {}
    for cond in CONDS:
        vals = {f: [] for f in FIELDS}
        for sid in both:
            ok = ood_assign[sid][1][cond][sid]
            for f in FIELDS:
                vals[f].append(1.0 if ok[f] else 0.0)
        per_cond[cond] = {f: q(sum(v) / len(v)) for f, v in vals.items()}
    res["ood_both_field_recovery_by_condition"] = per_cond
    return res


def vocab_coverage_curve(facts, field_ok):
    """Exact mean sentence TPR per contract as a function of entity-vocab coverage.

    For every subset S_a of the 4 agents and S_p of the 4 patients (256
    subsets), a sentence authenticates under a contract iff its extractor fields
    match AND its gold agent/patient (if in the contract) lie in the covered
    vocabulary.  Assumes the restricted lexicon behaves as verified in
    ``vocab_holdout`` (a held-out value is an abstention => mismatch).
    """
    rows = []
    for k in range(0, 9):
        rows.append({"coverage_fraction": q(k / 8.0), "contracts": {}})
    for k in range(0, 9):
        acc = {c: [] for c in CONTRACT_ORDER}
        # enumerate subsets with |S_a| + |S_p| = k
        for ma in range(16):
            sa = {VOCOV_AGENTS[i] for i in range(4) if (ma >> i) & 1}
            for mp in range(16):
                sp = {VOCOV_PATIENTS[i] for i in range(4) if (mp >> i) & 1}
                if len(sa) + len(sp) != k:
                    continue
                for c in CONTRACT_ORDER:
                    fields = ALL_CONTRACTS[c]
                    tot = 0
                    n = 0
                    for cond in CONDS:
                        for sid, ok in field_ok[cond].items():
                            n += 1
                            f = facts[sid]
                            if not all(ok[x] for x in fields):
                                continue
                            if "agent" in fields and f["agent"] not in sa:
                                continue
                            if "patient" in fields and f["patient"] not in sp:
                                continue
                            tot += 1
                    acc[c].append(tot / n)
        rows[k]["contracts"] = {c: {"mean": q(sum(v) / len(v)), "min": q(min(v)), "max": q(max(v))}
                                for c, v in acc.items()}
    return rows


# --------------------------------------------------------------------------- #
# Open-domain leave-one-document-out nested selection (cached LLM extractions)
# --------------------------------------------------------------------------- #
def open_domain_nested():
    docs = sorted(_read_jsonl(OPEN / "01_documents.jsonl"), key=lambda r: r["sent_id"])
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}
    sid_to_doc = {r["sent_id"]: r["doc_id"] for r in docs}
    sids = [r["sent_id"] for r in docs]
    doc_ids = sorted(set(sid_to_doc.values()))
    pred = {}
    for line in (OPEN / "05_extractions.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("extractor") != "X1":
            continue
        pred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    flags = {}
    for name in CONTRACT_ORDER:
        fld = ALL_CONTRACTS[name]
        flags[name] = {c: {s: (pred.get((c, s)) is not None and
                               all(pred[(c, s)].get(f) == gold[s].get(f) for f in fld))
                           for s in sids} for c in OPEN_CONDS}
    # gold entropy
    h2 = {}
    for name in CONTRACT_ORDER:
        fld = ALL_CONTRACTS[name]
        counts = Counter(tuple(gold[s].get(f) for f in fld) for s in sids)
        p = [v / len(sids) for v in counts.values()]
        h2[name] = q(-math.log2(sum(x * x for x in p)))
    docs_of = {d: [s for s in sids if sid_to_doc[s] == d] for d in doc_ids}
    rows = []
    held = defaultdict(list)
    for k, dtest in enumerate(doc_ids):
        dev_sids = [s for s in sids if sid_to_doc[s] != dtest]
        dev_docs = {dd: docs_of[dd] for dd in doc_ids if dd != dtest}
        test_sids = docs_of[dtest]
        dev_flags = {c: {cond: {s: flags[c][cond][s] for s in dev_sids} for cond in OPEN_CONDS}
                     for c in CONTRACT_ORDER}
        st = {}
        for c in CONTRACT_ORDER:
            tpr = {cond: sum(dev_flags[c][cond].values()) / len(dev_sids) for cond in OPEN_CONDS}
            bm = {"sentence_tpr": {k2: q(v) for k2, v in tpr.items()},
                  "mean_sentence_tpr": q(sum(tpr.values()) / len(tpr)),
                  "loss_mean": loss_from_tpr(sum(tpr.values()) / len(tpr)),
                  "loss_max": q(max(loss_from_tpr(v) for v in tpr.values())),
                  "H2_bits": h2[c], "doc_attribution": {}}
            for t in THRESHOLDS:
                per = []
                for dd, ss in dev_docs.items():
                    for cond in OPEN_CONDS:
                        vals = [dev_flags[c][cond][s] for s in ss]
                        per.append(1.0 if (sum(vals) / len(vals)) >= t else 0.0)
                bm["doc_attribution"][str(t)] = {"pooled": q(sum(per) / len(per))}
            st[c] = bm
        sel = select_rule(st)
        # held-out document attribution across the 6 open conditions
        att = []
        for cond in OPEN_CONDS:
            vals = [flags[sel["contract"]][cond][s] for s in test_sids]
            att.append(1.0 if (sum(vals) / len(vals)) >= sel["threshold"] else 0.0)
            held[dtest].append(att[-1])
        tpr_vals = [flags[sel["contract"]][cond][s] for s in test_sids for cond in OPEN_CONDS]
        rows.append({"fold_doc": dtest, "chosen": sel,
                     "heldout_doc_attribution": q(sum(att) / len(att)),
                     "heldout_sentence_tpr": q(sum(tpr_vals) / len(tpr_vals))})
    allatt = [v for d in held for v in held[d]]
    return {"n_docs": len(doc_ids), "condition_set": list(OPEN_CONDS),
            "rule": "same pre-registered rule as nested_doc_cv; LOAO over 12 open-domain documents",
            "folds": rows,
            "selection_counts": dict(Counter(r["chosen"]["contract"] for r in rows)),
            "heldout_doc_attribution": {"pooled": q(sum(allatt) / len(allatt)),
                                        "hits": int(sum(allatt)), "n": len(allatt),
                                        "cluster_boot_ci": cluster_boot_mean_by_doc(held)}}


# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "holdout_generalization"))
    args = ap.parse_args()
    facts, docs, texts, en_text = load_closed()
    field_ok = field_ok_for(facts, texts)
    flags_by_contract = {c: contract_ok(field_ok, ALL_CONTRACTS[c]) for c in CONTRACT_ORDER}
    fact_h2 = contract_floors()
    corpus_gold_h2 = {c: h2_contract(facts, ALL_CONTRACTS[c]) for c in CONTRACT_ORDER}

    full_stats = dev_stats_from(flags_by_contract, docs, fact_h2)
    out = {
        "config": {"seed": SEED, "bootstrap_resamples": BOOT, "budget_bits": BUDGET,
                   "thresholds": list(THRESHOLDS), "conditions": list(CONDS),
                   "n_docs": len(docs), "n_sentences": len(facts),
                   "n_translations": sum(len(texts[c]) for c in CONDS),
                   "null_bound_max": NULL_BOUND_MAX,
                   "closed_run": "paper/results/realmt_b2",
                   "open_run": "paper/results/open_domain"},
        "contracts": {c: {"fields": ALL_CONTRACTS[c], **fact_h2[c],
                          "corpus_gold_H2_bits": corpus_gold_h2[c]["H2_bits"],
                          "corpus_gold_distinct": corpus_gold_h2[c]["distinct"]} for c in CONTRACT_ORDER},
        "in_sample": full_stats,
    }
    out["nested_doc_cv"] = nested_doc_cv(facts, docs, flags_by_contract, fact_h2)
    out["nested_doc_cv_split_sensitivity"] = nested_doc_cv_split_sensitivity(
        facts, docs, flags_by_contract, fact_h2)
    out["nested_lolo"] = nested_lolo(facts, docs, flags_by_contract, fact_h2)
    out["nested_fixed_core6_threshold"] = nested_fixed_contract_threshold(facts, docs, flags_by_contract, fact_h2)
    out["vocab_holdout"] = vocab_holdout(facts, docs, texts)
    out["vocab_coverage_curve"] = vocab_coverage_curve(facts, field_ok)
    out["open_domain_nested"] = open_domain_nested()

    outp = Path(args.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.with_suffix(".json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("contracts",)}, indent=1))
    print("nested_doc_cv heldout:", out["nested_doc_cv"]["heldout_doc_attribution"],
          out["nested_doc_cv"]["selection_counts"], "oracle", out["nested_doc_cv"]["in_sample_oracle_same_rule"],
          "optimism", out["nested_doc_cv"]["selection_optimism"])
    ss = out["nested_doc_cv_split_sensitivity"]
    print("split sensitivity:", ss["reference_systematic_split"]["hits"], ss["reference_systematic_split"]["pooled"],
          ss["random_splits"]["pooled_mean"], [ss["random_splits"][k] for k in
          ("pooled_min", "pooled_p2_5", "pooled_p97_5", "pooled_max")],
          "LODO", ss["leave_one_document_out"]["heldout_doc_attribution"],
          ss["leave_one_document_out"]["selection_counts"])
    print("nested_lolo:", out["nested_lolo"]["selection_counts"],
          out["nested_lolo"]["heldout_doc_attribution_mean_over_languages"],
          out["nested_lolo"]["heldout_doc_attribution_min"], out["nested_lolo"]["heldout_doc_attribution_max"])
    print("fixed core6 threshold:", out["nested_fixed_core6_threshold"]["threshold_counts"],
          out["nested_fixed_core6_threshold"]["heldout_doc_attribution"])
    vh = out["vocab_holdout"]
    print("vocab ID tpr:", vh["id"]["sentence_tpr"])
    print("vocab OOD any tpr:", vh["ood_any"]["sentence_tpr"])
    print("vocab OOD both tpr:", vh["ood_both_entities"]["sentence_tpr"])
    print("vocab OOD both field:", vh["ood_both_entities"]["field_recovery"])
    print("entity marker rate:", vh["ood_entity_marker_rate"])
    print("per-lexicon doc attribution:", vh["per_lexicon_doc_attribution"])
    print("open nested:", out["open_domain_nested"]["selection_counts"], out["open_domain_nested"]["heldout_doc_attribution"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
