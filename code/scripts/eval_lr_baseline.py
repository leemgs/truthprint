#!/usr/bin/env python3
"""Counterfactual Bayes-optimal (likelihood-ratio) verifier on the same typed fields (offline).

Second algorithmic paradigm / counterfactual baseline for R7.  The paper's
verifier accepts when the re-extracted record equals the registered record on
every contract field (exact typed digest).  Here we ask: *given the same
extracted typed records*, how well can a decision rule on those fields do?
We fit an oracle-channel, field-independent likelihood-ratio (LR) verifier

    log LR(obs; gold) = sum_f log P_f(obs_f | gold_f) / P0_f(obs_f),

with per-field channel P_f estimated by document-fold cross-fitting from the
committed (observed, gold) pairs and P0_f the induced unrelated-record
marginal.  The LR statistic is the Neyman-Pearson optimal statistic under the
independent-field channel model; its sentence threshold is calibrated on the
wrong-entry null at a 1% sentence false-positive rate.  The document rule is
the paper's own: at least half the sentences accepted (16 -> 8, 10 -> 5).

Three corpora (all committed, no model, no network, no new data):
  * template   realmt_b2 50 docs x 16 x 6 NLLB conditions, frozen lexicon;
  * open-domain open_domain 12 docs x 10 x 6 conditions (X1 readings; gold =
               declared spec; includes paraphrase);
  * wikipedia  realdoc_2b 120 docs x 10 (X1 readings; gold = clean-condition
               extracted record; includes paraphrase and 4 translations).

Against exact (d=0) and one-field-tolerant (d=1) Hamming-ball rules on the
same fields, the script reports sentence TPR/FPR, id-addressed document TPR,
id-free wrong-document false-pair rate (14,700 / 792 / 73,304 pairs), and, on
the template corpus, single-field edit false acceptance (committed
edited_tamper run).

Usage:
    python3 scripts/eval_lr_baseline.py [--out ../paper/results/lr_baseline]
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

import eval_holdout_generalization as H  # noqa: E402
from truthprint.multilingual import FIELDS as FIELDS9, extract_invariants  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

RESULTS = ROOT / "paper" / "results"
CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
LANG = {"rt": "en", "ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de"}
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
ROBUST7 = ["agent", "predicate", "polarity", "quantity", "time_dir", "modality", "attribution"]
FULL9 = list(FIELDS9)
CLOSED5 = ["polarity", "quantity", "time_dir", "attribution", "causation"]
CONTRACTS = {"cat4": CAT4, "core6": CORE6, "closed5": CLOSED5, "robust7": ROBUST7, "full9": FULL9}
ORDER = ["cat4", "core6", "closed5", "robust7", "full9"]
OPEN_CONDS = ("clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar")
WIKI_CONDS = ("clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar")
FPR_TARGETS = (0.001, 0.005, 0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.50)
ALPHA = 0.05
SEED_NULL = 20270104
N_NULL_SAMPLE = 200_000


def q(x, nd: int = 6):
    if x is None:
        return None
    return round(float(x), nd)


def wci(k, n):
    p, lo, hi = wilson_ci(k, n)
    return {"k": int(k), "n": int(n), "rate": q(p), "lo": q(lo), "hi": q(hi)}


def key(v):
    if v is None:
        return None
    return str(v).strip().lower()


def read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


# --------------------------------------------------------------------------- #
# field-independent channel tables
# --------------------------------------------------------------------------- #
class LRField:
    def __init__(self, pairs, alpha=ALPHA):
        vocab = sorted({v for o, g in pairs for v in (o, g)}, key=lambda x: (x is None, str(x)))
        vocab = ["__OOV__"] + vocab
        self.vocab = {v: i for i, v in enumerate(vocab)}
        self.idx_map = np.zeros(len(vocab), dtype=np.int32)
        V = len(vocab)
        counts = collections.defaultdict(collections.Counter)
        for o, g in pairs:
            counts[g][o] += 1
        gp = collections.Counter(g for o, g in pairs)
        n = len(pairs)
        L = np.zeros((V, V), dtype=np.float64)
        p0 = np.zeros(V, dtype=np.float64)
        for g, c in gp.items():
            gi = self.vocab[g]
            tot = sum(counts[g].values()) + alpha * V
            for o, oi in self.vocab.items():
                L[gi, oi] = (counts[g].get(o, 0) + alpha) / tot
            p0 += (c / n) * L[gi]
        with np.errstate(divide="ignore", invalid="ignore"):
            Lr = np.log(L / p0[None, :])
        Lr[~np.isfinite(Lr)] = -50.0
        self.log_table = Lr

    def indices(self, values):
        return np.array([self.vocab.get(v, 0) for v in values], dtype=np.int32)


def fit_lr(pairs_by_field):
    return {f: LRField(p) for f, p in pairs_by_field.items()}


def fit_pairs(obs_records, gold_records, fields):
    return {f: [(key(o.get(f)), key(g.get(f))) for o, g in zip(obs_records, gold_records)]
            for f in fields}


def score_matrix(models, fields, obs_records, gold_records):
    """Return [n_obs, n_gold] summed log LR."""
    n_o, n_g = len(obs_records), len(gold_records)
    S = np.zeros((n_o, n_g), dtype=np.float64)
    for f in fields:
        m = models[f]
        gi = m.indices([key(r.get(f)) for r in gold_records])
        oi = m.indices([key(r.get(f)) for r in obs_records])
        S += m.log_table[gi[None, :], oi[:, None]]
    return S


def score_aligned(models, fields, obs_records, gold_records):
    out = np.zeros(len(obs_records), dtype=np.float64)
    for f in fields:
        m = models[f]
        gi = m.indices([key(r.get(f)) for r in gold_records])
        oi = m.indices([key(r.get(f)) for r in obs_records])
        out += m.log_table[gi, oi]
    return out


def mismatch_matrix(fields, obs_records, gold_records):
    """Return [n_obs, n_gold] count of differing fields."""
    n_o, n_g = len(obs_records), len(gold_records)
    H = np.zeros((n_o, n_g), dtype=np.int16)
    for f in fields:
        ov = [key(r.get(f)) for r in obs_records]
        gv = [key(r.get(f)) for r in gold_records]
        vocab = {}
        oi = np.array([vocab.setdefault(v, len(vocab)) for v in ov], dtype=np.int32)
        gi = np.array([vocab.setdefault(v, len(vocab)) for v in gv], dtype=np.int32)
        H += (oi[:, None] != gi[None, :]).astype(np.int16)
    return H


# --------------------------------------------------------------------------- #
# generic id-free doc pair scoring from a sentence acceptance matrix
# --------------------------------------------------------------------------- #
def idfree_doc_pairs(accept, unit_rows, doc_of_row, n_docs, thresh):
    """accept: bool [n_rows, n_gold]; unit_rows: dict (unit) -> list of row idx
    (already grouped per query doc); gold rows grouped by ledger doc.

    Returns (false_pairs, pairs).
    """
    fp = 0
    pairs = 0
    for unit, rows in unit_rows.items():
        qdoc = doc_of_row[rows[0]]
        acc = accept[rows]  # [10 or 16, n_gold]
        # for each ledger doc: sentence accepted if any of its gold records accepted
        cols_by_doc = []
        for d in range(n_docs):
            seg = acc[:, d]
            cols_by_doc.append(seg.any(axis=1))
        # acc is already grouped by ledger doc columns? caller passes grouped matrix
        raise RuntimeError("unused")
    return fp, pairs


# --------------------------------------------------------------------------- #
# template corpus
# --------------------------------------------------------------------------- #
def eval_template():
    facts, docs, texts, en = H.load_closed()
    doc_ids = sorted(docs)
    doc_idx = {d: i for i, d in enumerate(doc_ids)}
    obs = {c: {sid: extract_invariants(t, LANG[c]) for sid, t in texts[c].items()} for c in CONDS}
    folds = [doc_ids[i::5] for i in range(5)]
    fold_of = {d: fi for fi, fold in enumerate(folds) for d in fold}
    # per condition row/gold arrays: 800 rows ordered (doc, pos)
    gold_flat = [facts[docs[d][pos]] for d in doc_ids for pos in range(16)]
    gold_pos_index = np.array([[doc_idx[d] * 16 + pos for pos in range(16)] for d in doc_ids])  # [50,16]
    # edited tamper
    orig = {}
    for r in read_jsonl(RESULTS / "realmt_b2" / "01_source_items.jsonl"):
        for f in r["facts"]:
            orig[f["sent_id"]] = {k: f[k] for k in FIELDS9}
    edited_field = {}
    for r in read_jsonl(RESULTS / "edited_tamper" / "01_edited_items.jsonl"):
        edited_field.update(r.get("edited_field", {}))
    ed_rows = []
    for tr in read_jsonl(RESULTS / "edited_tamper" / "02_transformations.jsonl"):
        cond = tr["transform_id"].rsplit("-", 1)[1]
        ed_rows.append((tr["sent_id"], edited_field.get(tr["sent_id"]),
                        extract_invariants(tr["output_text"], LANG[cond])))
    doc_of_sid = {s: d for d, ss in docs.items() for s in ss}

    out = {}
    for cname in ORDER:
        fields = CONTRACTS[cname]
        # per-condition obs/gold indices
        obs_c = {c: [obs[c][docs[d][pos]] for d in doc_ids for pos in range(16)] for c in CONDS}
        # cross-fitted LR matrices [800 obs, 800 gold] per condition
        SLR = {}
        fold_models = {}
        for c in CONDS:
            SLR[c] = np.zeros((800, 800), dtype=np.float64)
        for fi, fold in enumerate(folds):
            train = [d for d in doc_ids if d not in fold]
            pairs = fit_pairs([obs[c][s] for c in CONDS for d in train for s in docs[d]],
                              [facts[s] for c in CONDS for d in train for s in docs[d]], fields)
            models = fit_lr(pairs)
            fold_models[fi] = models
            row_idx = [doc_idx[d] * 16 + pos for d in fold for pos in range(16)]
            for c in CONDS:
                S = score_matrix(models, fields, [obs_c[c][r] for r in row_idx], gold_flat)
                SLR[c][row_idx, :] = S
        # wrong-entry null sentence scores (same position, wrong doc): 4800 x 49
        null_scores = []
        for c in CONDS:
            for di in range(50):
                rows = gold_pos_index[di]
                for pos in range(16):
                    r = rows[pos]
                    vals = SLR[c][r, gold_pos_index[:, pos]]
                    null_scores.append(np.delete(vals, di))
        null_scores = np.concatenate(null_scores)  # 235,200
        thr = float(np.quantile(null_scores, 0.99))

        def metrics(accept_by_c):
            # accept_by_c[c]: bool [800, 800] obs-row vs gold-row
            # own sentence TPR
            own_ok = []
            unit_hits = 0
            for c in CONDS:
                A = accept_by_c[c]
                diag = np.array([A[gold_pos_index[di, pos], gold_pos_index[di, pos]]
                                 for di in range(50) for pos in range(16)], dtype=bool)
                own_ok.append(diag)
                for di in range(50):
                    if diag[di * 16:(di + 1) * 16].sum() >= 8:
                        unit_hits += 1
            tpr = float(np.concatenate(own_ok).mean())
            doc_tpr = unit_hits / 300
            # id-free wrong-doc pairs (sentence accepted if any of ledger doc's 16 gold records accepted)
            fp = pairs = 0
            for c in CONDS:
                A = accept_by_c[c]  # [800, 800] rows (doc,pos) vs gold (doc,pos)
                for di in range(50):
                    rows = gold_pos_index[di]
                    acc_rows = A[rows]  # [16, 800]
                    acc3 = acc_rows.reshape(16, 50, 16).any(axis=2)  # [16, 50]
                    accepted = acc3.sum(axis=0) >= 8
                    n_wrong = 49
                    pairs += n_wrong
                    fp += int(accepted.sum()) - int(accepted[di])
            return {"sentence_tpr": q(tpr), "doc_tpr_idaddressed": q(doc_tpr),
                    "idfree_false_pairs": int(fp), "idfree_pairs": int(pairs),
                    "idfree_false_pair_rate": q(fp / pairs), "idfree_false_pair_ci": wci(fp, pairs)}

        acc_exact = {c: mismatch_matrix(fields, obs_c[c], gold_flat) == 0 for c in CONDS}
        acc_d1 = {c: mismatch_matrix(fields, obs_c[c], gold_flat) <= 1 for c in CONDS}
        acc_lr = {c: SLR[c] >= thr for c in CONDS}
        m_lr = metrics(acc_lr)
        m_0 = metrics(acc_exact)
        m_1 = metrics(acc_d1)
        # sentence FPR on wrong-entry null for exact and d1 (exact counts)
        rng = random.Random(SEED_NULL)
        null0 = null1 = nulln = 0
        for _ in range(60_000):
            c = CONDS[rng.randrange(6)]
            di = rng.randrange(50)
            pos = rng.randrange(16)
            dd = rng.randrange(50)
            if dd == di:
                continue
            r = gold_pos_index[di, pos]
            g = gold_pos_index[dd, pos]
            h = int(acc_exact[c][r, g])  # exact count from mismatch
            null0 += h
            null1 += int((~acc_exact[c][r, g]) and acc_d1[c][r, g])
            nulln += 1
        # edit false accept
        ed = {"lr": 0, "exact_d0": 0, "hamming_d1": 0, "n": 0}
        ed_lr_scores = []
        for sid, field, o in ed_rows:
            if field not in fields:
                continue
            fi = fold_of[doc_of_sid[sid]]
            s_lr = float(score_aligned(fold_models[fi], fields, [o], [orig[sid]])[0])
            ed_lr_scores.append(s_lr)
            h = sum(1 for f in fields if key(o.get(f)) != key(orig[sid].get(f)))
            ed["lr"] += int(s_lr >= thr)
            ed["exact_d0"] += int(h == 0)
            ed["hamming_d1"] += int(h <= 1)
            ed["n"] += 1
        ed_lr_scores = np.array(ed_lr_scores) if ed_lr_scores else None
        m_lr["sentence_fpr"] = q(float((null_scores >= thr).mean()))
        m_lr["sentence_logLR_threshold"] = q(thr, 4)
        m_lr["edit_false_accept"] = q(ed["lr"] / ed["n"]) if ed["n"] else None
        m_0["sentence_fpr_sampled"] = q(null0 / nulln)
        m_0["edit_false_accept"] = q(ed["exact_d0"] / ed["n"]) if ed["n"] else None
        m_1["sentence_fpr_sampled"] = q(null1 / nulln)
        m_1["edit_false_accept"] = q(ed["hamming_d1"] / ed["n"]) if ed["n"] else None
        for m in (m_lr, m_0, m_1):
            m["usable_docTPR>=0.5_and_idfree_falsepair<=0.01"] = bool(
                m["doc_tpr_idaddressed"] >= 0.5 and m["idfree_false_pair_rate"] <= 0.01)
        sweep = []
        for ft in FPR_TARGETS:
            t_s = float(np.quantile(null_scores, 1 - ft))
            mm = metrics({c: SLR[c] >= t_s for c in CONDS})
            mm.update({"target_sentence_fpr": ft, "threshold": q(t_s, 4),
                       "sentence_fpr_empirical": q(float((null_scores >= t_s).mean())),
                       "edit_false_accept": (q(float((ed_lr_scores >= t_s).mean()))
                                             if ed_lr_scores is not None else None),
                       "usable_docTPR>=0.5_and_idfree_falsepair<=0.01": bool(
                           mm["doc_tpr_idaddressed"] >= 0.5 and mm["idfree_false_pair_rate"] <= 0.01)})
            sweep.append(mm)
        out[cname] = {"m_fields": len(fields), "lr": m_lr, "exact_d0": m_0,
                      "hamming_d1": m_1, "lr_sweep": sweep}
    return out


# --------------------------------------------------------------------------- #
# open-domain corpus (X1 readings, gold = declared spec)
# --------------------------------------------------------------------------- #
def eval_open_domain():
    gold_rows = read_jsonl(RESULTS / "open_domain" / "01_documents.jsonl")
    gold_by_sid = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in gold_rows}
    sids = sorted(gold_by_sid)
    doc_of_sid = {s: s.split("-")[0] for s in sids}
    doc_ids = sorted(set(doc_of_sid.values()))
    doc_idx = {d: i for i, d in enumerate(doc_ids)}
    gold_flat = [gold_by_sid[s] for s in sids]  # 120, ordered by sid (doc, pos)
    gold_pos_index = np.array([[doc_idx[d] * 10 + pos for pos in range(10)] for d in doc_ids])  # [12,10]
    rows = []
    for r in read_jsonl(RESULTS / "open_domain" / "05_extractions.jsonl"):
        if r.get("extractor") != "X1" or r["condition"] not in OPEN_CONDS:
            continue
        rows.append((r["condition"], r["sent_id"], canonical_open_invariants(r["pred"])))
    obs_c = {c: [] for c in OPEN_CONDS}
    sids_c = {c: [] for c in OPEN_CONDS}
    for c, s, p in rows:
        obs_c[c].append(p)
        sids_c[c].append(s)
    folds = [doc_ids[i::4] for i in range(4)]
    fold_of = {d: fi for fi, fold in enumerate(folds) for d in fold}
    out = {}
    for cname in ORDER:
        fields = CONTRACTS[cname]
        SLR = {c: np.zeros((len(obs_c[c]), 120), dtype=np.float64) for c in OPEN_CONDS}
        fold_models = {}
        for fi, fold in enumerate(folds):
            train = [d for d in doc_ids if d not in fold]
            train_set = set(train)
            o_tr = [p for c in OPEN_CONDS for i, p in enumerate(obs_c[c]) if doc_of_sid[sids_c[c][i]] in train_set]
            g_tr = [gold_by_sid[s] for c in OPEN_CONDS for i, s in enumerate(sids_c[c]) if doc_of_sid[s] in train_set]
            models = fit_lr(fit_pairs(o_tr, g_tr, fields))
            fold_models[fi] = models
            for c in OPEN_CONDS:
                idx = [i for i, s in enumerate(sids_c[c]) if doc_of_sid[s] in fold]
                if not idx:
                    continue
                S = score_matrix(models, fields, [obs_c[c][i] for i in idx], gold_flat)
                SLR[c][idx, :] = S
        # null sample: random wrong-doc gold pairs from SLR
        rng = random.Random(SEED_NULL)
        nulls = []
        all_c = list(OPEN_CONDS)
        for _ in range(N_NULL_SAMPLE):
            c = all_c[rng.randrange(len(all_c))]
            i = rng.randrange(len(obs_c[c]))
            qdoc = doc_of_sid[sids_c[c][i]]
            di = rng.randrange(len(doc_ids))
            if doc_ids[di] == qdoc:
                continue
            pos = rng.randrange(10)
            nulls.append(SLR[c][i, gold_pos_index[di, pos]])
        thr = float(np.quantile(np.array(nulls), 0.99))
        own_idx = {c: np.array([sids.index(s) for s in sids_c[c]]) for c in OPEN_CONDS}

        def metrics(accept_by_c):
            own_ok = []
            unit_hits = unit_n = 0
            for c in OPEN_CONDS:
                A = accept_by_c[c]
                accept_own = A[np.arange(len(sids_c[c])), own_idx[c]]
                own_ok.append(accept_own)
                # per-doc unit (10 sentences if present)
                for di, d in enumerate(doc_ids):
                    loc = [i for i, s in enumerate(sids_c[c]) if doc_of_sid[s] == d]
                    if not loc:
                        continue
                    unit_n += 1
                    unit_hits += int(accept_own[loc].sum() >= 5)
            tp = float(np.concatenate(own_ok).mean())
            fp = pairs = 0
            for c in OPEN_CONDS:
                A = accept_by_c[c]
                for di, d in enumerate(doc_ids):
                    loc = [i for i, s in enumerate(sids_c[c]) if doc_of_sid[s] == d]
                    if not loc:
                        continue
                    A_loc = A[loc]  # [10, 120]
                    acc3 = A_loc.reshape(len(loc), 12, 10).any(axis=2)
                    accepted = acc3.sum(axis=0) >= 5
                    pairs += 11
                    fp += int(accepted.sum()) - int(accepted[di])
            return {"sentence_tpr": q(tp), "doc_tpr_idaddressed": q(unit_hits / unit_n),
                    "doc_units": unit_n, "idfree_false_pairs": int(fp), "idfree_pairs": int(pairs),
                    "idfree_false_pair_rate": q(fp / pairs) if pairs else None,
                    "idfree_false_pair_ci": wci(fp, pairs) if pairs else None}

        H_exact = {c: mismatch_matrix(fields, obs_c[c], gold_flat) == 0 for c in OPEN_CONDS}
        H_d1 = {c: mismatch_matrix(fields, obs_c[c], gold_flat) <= 1 for c in OPEN_CONDS}
        acc_lr = {c: SLR[c] >= thr for c in OPEN_CONDS}
        m_lr = metrics(acc_lr)
        m_0 = metrics(H_exact)
        m_1 = metrics(H_d1)
        m_lr["sentence_fpr_sample"] = q(float((np.array(nulls) >= thr).mean()))
        m_lr["sentence_logLR_threshold"] = q(thr, 4)
        for m in (m_lr, m_0, m_1):
            m["usable_docTPR>=0.5_and_idfree_falsepair<=0.01"] = bool(
                m["doc_tpr_idaddressed"] >= 0.5 and m["idfree_false_pair_rate"] is not None
                and m["idfree_false_pair_rate"] <= 0.01)
        # per-condition sentence TPR
        for m, acc in ((m_lr, acc_lr), (m_0, H_exact), (m_1, H_d1)):
            per = {}
            for c in OPEN_CONDS:
                a = acc[c][np.arange(len(sids_c[c])), own_idx[c]]
                per[c] = q(float(a.mean()))
            m["sentence_tpr_by_condition"] = per
        nulls_arr = np.array(nulls)
        sweep = []
        for ft in FPR_TARGETS:
            t_s = float(np.quantile(nulls_arr, 1 - ft))
            mm = metrics({c: SLR[c] >= t_s for c in OPEN_CONDS})
            mm.update({"target_sentence_fpr": ft, "threshold": q(t_s, 4),
                       "sentence_fpr_empirical": q(float((nulls_arr >= t_s).mean())),
                       "usable_docTPR>=0.5_and_idfree_falsepair<=0.01": bool(
                           mm["doc_tpr_idaddressed"] >= 0.5 and mm["idfree_false_pair_rate"] is not None
                           and mm["idfree_false_pair_rate"] <= 0.01)})
            sweep.append(mm)
        out[cname] = {"m_fields": len(fields), "lr": m_lr, "exact_d0": m_0,
                      "hamming_d1": m_1, "lr_sweep": sweep}
    return out


# --------------------------------------------------------------------------- #
# Wikipedia corpus (X1 readings; gold = clean-condition extracted record)
# --------------------------------------------------------------------------- #
def eval_wikipedia():
    rows_all = read_jsonl(RESULTS / "realdoc_2b" / "runs" / "05_extractions.jsonl")
    x1 = [r for r in rows_all if r["extractor"] == "X1"]
    clean = {r["sent_id"]: canonical_open_invariants(r["pred"]) for r in x1 if r["condition"] == "clean"}
    sids_gold = sorted(clean)
    doc_of_sid = {s: s.split("-")[0] for s in sids_gold}
    doc_ids = sorted(set(doc_of_sid.values()))
    doc_idx = {d: i for i, d in enumerate(doc_ids)}
    gold_flat = [clean[s] for s in sids_gold]  # 1200
    gold_index = {s: i for i, s in enumerate(sids_gold)}
    # rows per condition (only present rows with clean gold)
    obs_c = {c: [] for c in WIKI_CONDS}
    sids_c = {c: [] for c in WIKI_CONDS}
    for r in x1:
        c = r["condition"]
        if c in WIKI_CONDS and r["sent_id"] in clean:
            obs_c[c].append(canonical_open_invariants(r["pred"]))
            sids_c[c].append(r["sent_id"])
    folds = [doc_ids[i::10] for i in range(10)]
    fold_of = {d: fi for fi, fold in enumerate(folds) for d in fold}
    out = {}
    for cname in ("cat4", "core6", "closed5", "full9"):
        fields = CONTRACTS[cname]
        SLR = {c: np.zeros((len(obs_c[c]), 1200), dtype=np.float64) for c in WIKI_CONDS}
        fold_models = {}
        for fi, fold in enumerate(folds):
            fset = set(fold)
            o_tr = [p for c in WIKI_CONDS for i, p in enumerate(obs_c[c]) if doc_of_sid[sids_c[c][i]] not in fset]
            g_tr = [clean[s] for c in WIKI_CONDS for i, s in enumerate(sids_c[c]) if doc_of_sid[s] not in fset]
            models = fit_lr(fit_pairs(o_tr, g_tr, fields))
            fold_models[fi] = models
            for c in WIKI_CONDS:
                idx = [i for i, s in enumerate(sids_c[c]) if doc_of_sid[s] in fset]
                if not idx:
                    continue
                S = score_matrix(models, fields, [obs_c[c][i] for i in idx], gold_flat)
                SLR[c][idx, :] = S
        # null sample
        rng = random.Random(SEED_NULL)
        all_c = list(WIKI_CONDS)
        nulls = []
        for _ in range(N_NULL_SAMPLE):
            c = all_c[rng.randrange(len(all_c))]
            if not obs_c[c]:
                continue
            i = rng.randrange(len(obs_c[c]))
            qdoc = doc_of_sid[sids_c[c][i]]
            gi = rng.randrange(1200)
            if doc_of_sid[sids_gold[gi]] == qdoc:
                continue
            nulls.append(SLR[c][i, gi])
        nulls = np.array(nulls)
        thr = float(np.quantile(nulls, 0.99))

        def metrics(accept_by_c):
            own_ok = []
            unit_hits = unit_n = 0
            for c in WIKI_CONDS:
                A = accept_by_c[c]
                own_g = np.array([gold_index[s] for s in sids_c[c]])
                acc_own = A[np.arange(len(sids_c[c])), own_g]
                own_ok.append(acc_own)
                by_doc = collections.defaultdict(list)
                for i, s in enumerate(sids_c[c]):
                    by_doc[doc_of_sid[s]].append(i)
                for d, loc in by_doc.items():
                    unit_n += 1
                    unit_hits += int(acc_own[loc].sum() >= 5)
            tp = float(np.concatenate(own_ok).mean())
            fp = pairs = 0
            for c in WIKI_CONDS:
                A = accept_by_c[c]
                by_doc = collections.defaultdict(list)
                for i, s in enumerate(sids_c[c]):
                    by_doc[doc_of_sid[s]].append(i)
                for d, loc in by_doc.items():
                    A_loc = A[loc]  # [10, 1200], gold columns grouped by doc (10 each)
                    acc_docs = A_loc.reshape(len(loc), 120, 10).any(axis=2)  # [10, 120]
                    accepted = acc_docs.sum(axis=0) >= 5
                    pairs += 119
                    fp += int(accepted.sum()) - int(accepted[doc_idx[d]])
            return {"sentence_tpr": q(tp), "doc_tpr_idaddressed": q(unit_hits / unit_n),
                    "doc_units": unit_n, "idfree_false_pairs": int(fp), "idfree_pairs": int(pairs),
                    "idfree_false_pair_rate": q(fp / pairs) if pairs else None,
                    "idfree_false_pair_ci": wci(fp, pairs) if pairs else None}

        # exact/d1 mismatch matrices per condition: [n_obs_c, 1200]
        H = {}
        for c in WIKI_CONDS:
            H[c] = mismatch_matrix(fields, obs_c[c], gold_flat)
        acc_lr = {c: SLR[c] >= thr for c in WIKI_CONDS}
        acc_0 = {c: H[c] == 0 for c in WIKI_CONDS}
        acc_1 = {c: H[c] <= 1 for c in WIKI_CONDS}
        m_lr = metrics(acc_lr)
        m_0 = metrics(acc_0)
        m_1 = metrics(acc_1)
        m_lr["sentence_fpr_sample"] = q(float((nulls >= thr).mean()))
        m_lr["sentence_logLR_threshold"] = q(thr, 4)
        for m in (m_lr, m_0, m_1):
            m["usable_docTPR>=0.5_and_idfree_falsepair<=0.01"] = bool(
                m["doc_tpr_idaddressed"] >= 0.5 and m["idfree_false_pair_rate"] is not None
                and m["idfree_false_pair_rate"] <= 0.01)
            per = {}
            for c in WIKI_CONDS:
                acc = m is m_lr and acc_lr or (m is m_0 and acc_0 or acc_1)
                own_g = np.array([gold_index[s] for s in sids_c[c]])
                per[c] = q(float(acc[c][np.arange(len(sids_c[c])), own_g].mean()))
            m["sentence_tpr_by_condition"] = per
        sweep = []
        for ft in FPR_TARGETS:
            t_s = float(np.quantile(nulls, 1 - ft))
            mm = metrics({c: SLR[c] >= t_s for c in WIKI_CONDS})
            mm.update({"target_sentence_fpr": ft, "threshold": q(t_s, 4),
                       "sentence_fpr_empirical": q(float((nulls >= t_s).mean())),
                       "usable_docTPR>=0.5_and_idfree_falsepair<=0.01": bool(
                           mm["doc_tpr_idaddressed"] >= 0.5 and mm["idfree_false_pair_rate"] is not None
                           and mm["idfree_false_pair_rate"] <= 0.01)})
            sweep.append(mm)
        out[cname] = {"m_fields": len(fields), "lr": m_lr, "exact_d0": m_0,
                      "hamming_d1": m_1, "lr_sweep": sweep}
    return out


# --------------------------------------------------------------------------- #
def render_md(res: dict) -> str:
    L = ["# Counterfactual verifier on the same typed fields: exact vs Hamming-ball vs LR (R7, offline)\n",
         "Field-independent oracle-channel LR verifier cross-fitted by document fold; sentence "
         "threshold calibrated on the wrong-entry null at 1% sentence FPR; document rule = at least "
         "half the sentences accepted. No model, no network, no new data.\n"]
    for corpus, title in (("template", "Template realmt_b2 (50 docs x 16 x 6 conditions)"),
                          ("open_domain", "Open-domain X1 (12 docs x 10 x 6 conditions, gold = spec)"),
                          ("wikipedia", "Wikipedia X1 (120 docs x 10, gold = clean record)")):
        L.append(f"\n## {title}\n")
        L.append("| Contract | Rule | Sent TPR | Sent FPR | Doc TPR | id-free false pairs | rate | edit FA | usable |")
        L.append("|---|---|---:|---:|---:|---:|---:|---:|:---:|")
        for cname, ent in res[corpus].items():
            for rname, label in (("lr", "LR oracle-channel"), ("exact_d0", "exact d=0"), ("hamming_d1", "Hamming d=1")):
                m = ent[rname]
                fpr = m.get("sentence_fpr", m.get("sentence_fpr_sampled", m.get("sentence_fpr_sample")))
                ed = m.get("edit_false_accept")
                L.append(f"| {cname} | {label} | {m['sentence_tpr']:.4f} | {fpr} | "
                         f"{m['doc_tpr_idaddressed']:.4f} | {m['idfree_false_pairs']}/{m['idfree_pairs']} | "
                         f"{m['idfree_false_pair_rate']} | {ed if ed is not None else '--'} | "
                         f"{'yes' if m['usable_docTPR>=0.5_and_idfree_falsepair<=0.01'] else 'no'} |")
        for cname, ent in res[corpus].items():
            L.append(f"- {cname} LR sentence TPR by condition: {ent['lr'].get('sentence_tpr_by_condition')}")
        L.append(f"\n### LR threshold sweep (Pareto points), {corpus}\n")
        L.append("| Contract | target FPR | thr | sent TPR | doc TPR | id-free false pairs | rate | edit FA | usable |")
        L.append("|---|---:|---:|---:|---:|---:|---:|---:|:---:|")
        for cname, ent in res[corpus].items():
            for m in ent.get("lr_sweep", []):
                L.append(f"| {cname} | {m['target_sentence_fpr']} | {m['threshold']} | {m['sentence_tpr']:.4f} | "
                         f"{m['doc_tpr_idaddressed']:.4f} | {m['idfree_false_pairs']}/{m['idfree_pairs']} | "
                         f"{m['idfree_false_pair_rate']} | {m.get('edit_false_accept', '--')} | "
                         f"{'yes' if m['usable_docTPR>=0.5_and_idfree_falsepair<=0.01'] else 'no'} |")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "lr_baseline"))
    args = ap.parse_args()
    res = {"template": eval_template(),
           "open_domain": eval_open_domain(),
           "wikipedia": eval_wikipedia()}
    out_stem = Path(args.out)
    out_stem.with_suffix(".json").write_text(json.dumps(res, indent=1, sort_keys=True), encoding="utf-8")
    out_stem.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    # sanity checks against committed numbers
    t = res["template"]
    assert abs(t["cat4"]["exact_d0"]["doc_tpr_idaddressed"] - 1.0) < 1e-9
    assert abs(t["core6"]["exact_d0"]["doc_tpr_idaddressed"] - 0.96) < 1e-9
    assert abs(t["closed5"]["exact_d0"]["doc_tpr_idaddressed"] - 0.983333) < 1e-5
    assert t["core6"]["exact_d0"]["idfree_false_pairs"] == 0
    assert t["cat4"]["exact_d0"]["idfree_false_pairs"] == 742
    w = res["wikipedia"]
    assert w["core6"]["exact_d0"]["idfree_false_pairs"] == 40
    assert w["core6"]["exact_d0"]["idfree_pairs"] == 73304
    o = res["open_domain"]
    assert o["cat4"]["exact_d0"]["doc_tpr_idaddressed"] == 1.0
    assert abs(o["core6"]["exact_d0"]["doc_tpr_idaddressed"] - 1 / 3) < 1e-6
    print(json.dumps({"template": {c: {"lr_tpr_1pct": res["template"][c]["lr"]["sentence_tpr"],
                                     "lr_doc": res["template"][c]["lr"]["doc_tpr_idaddressed"],
                                     "lr_edit": res["template"][c]["lr"]["edit_false_accept"],
                                     "exact_edit": res["template"][c]["exact_d0"]["edit_false_accept"]}
                                 for c in ORDER},
                      "wiki_exact": {c: res["wikipedia"][c]["exact_d0"]["idfree_false_pairs"] for c in res["wikipedia"]},
                      "out": str(out_stem)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
