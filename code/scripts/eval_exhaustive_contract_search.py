#!/usr/bin/env python3
"""Exhaustive field-subset contract search and selective-disclosure floor frontier.

Two offline analyses on committed files only (no model call, no network, no new data):

1. **Exhaustive contract search (post hoc).**  The paper's nested-selection rule
   chooses among five named contracts {cat4, cat6, core6, robust7, full9} x
   thresholds {6/16..10/16}.  Here the identical rule, admissibility tests
   (L_max <= 1 bit on dev; analytic id-addressed document-null bound <= 1e-9),
   objective (maximise mean dev document attribution) and tie-breaks (higher
   H2, then stricter threshold) are re-run on the full lattice of all 511
   nonempty field subsets of the nine typed fields.  We also run two policy
   variants: subsets containing the predicate (retained by the paper for policy,
   zero entropy) and subsets without it.

   The named-contract restriction of this implementation is asserted to
   reproduce the committed `holdout_generalization.json` nested_doc_cv exactly
   (298/300 held-out; cat4 x 9 + core6 x 1 selections).

   For the selected contract we report: in-sample properties, the held-out
   result with a 50-document cluster bootstrap CI, fold-assignment sensitivity
   (leave-one-document-out and random 10-fold partitions), vocabulary-held-out
   recovery (the coverage boundary), id-free template pair nulls, and
   re-translated single-field edit rejection on the committed edited-tamper run.

2. **Selective-disclosure floor frontier (Proposition 5 quantification).**
   On the paper's 800-fact generator sample (seed 7, same as
   `eval_estimator_audit.py`), for all 511 nonempty field subsets S we report
   the bias-corrected collision floor f_S and H2(S) = -log2 f_S, verify that
   f_S is monotone under inclusion (f_S >= f_T whenever S subset T), and list
   the best k-field disclosure subset for k = 1..9.

Usage:
    python3 scripts/eval_exhaustive_contract_search.py \
        --out ../paper/results/exhaustive_contract_search
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import itertools
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import eval_holdout_generalization as H  # noqa: E402
import eval_edited_tamper as ET  # noqa: E402
from truthprint.challenge import ext_invariants as ch_ext, sample_fact  # noqa: E402
from truthprint.multilingual import extract_invariants  # noqa: E402
from truthprint.provenance import contract_digest  # noqa: E402

FIELDS = list(H.FIELDS)
NF = len(FIELDS)  # 9
CONDS = H.CONDS
THRESHOLDS = H.THRESHOLDS
SEED_RANDOM = 20270102
BOOT = 2000


def q(x, nd: int = 6):
    return round(float(x), nd)


def read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def f_of_fact(f: dict, fields: list[str]) -> float:
    n = len(f["_sample"])
    c = Counter(tuple(x[k] for k in fields) for x in f["_sample"])
    s2 = sum(v * v for v in c.values())
    return (s2 - n) / (n * (n - 1))


def doc_null_bound(f: float, frac: float, n: int = 16, tau: int = 32) -> float:
    p = f + (1.0 - f) * (2.0 ** -tau)
    k = int(math.ceil(frac * n - 1e-9))
    return sum(math.comb(n, i) * p ** i * ((1 - p) ** (n - i)) for i in range(k, n + 1))


class State:
    def __init__(self):
        facts, docs, texts, en = H.load_closed()
        self.facts, self.docs, self.texts = facts, docs, texts
        self.doc_ids = sorted(docs)
        self.field_ok = H.field_ok_for(facts, texts)
        # generator sample identical to eval_estimator_audit.py / contract_floors()
        rng = __import__("random").Random(7)
        self.gen = [ch_ext(sample_fact(rng)) for _ in range(800)]
        self.subsets = []
        for r in range(1, NF + 1):
            self.subsets += list(itertools.combinations(range(NF), r))
        self.sidx = {comb: i for i, comb in enumerate(self.subsets)}
        self.M = len(self.subsets)  # 511
        # field correctness masks per cond/sentence (9-bit int)
        self.masks = {}
        for cond in CONDS:
            self.masks[cond] = {}
            for sid, ok in self.field_ok[cond].items():
                m = 0
                for i, f in enumerate(FIELDS):
                    if ok[f]:
                        m |= 1 << i
                self.masks[cond][sid] = m
        # counts[unit, subset] = number of correct sentences when contract = subset
        D = len(self.doc_ids)
        self.D = D
        self.cnt = np.zeros((len(CONDS) * D, self.M), dtype=np.int16)
        for ci, cond in enumerate(CONDS):
            for di, d in enumerate(self.doc_ids):
                hist = Counter(self.masks[cond][s] for s in docs[d])
                row = self.cnt[ci * D + di]
                for si, comb in enumerate(self.subsets):
                    sm = sum(1 << j for j in comb)
                    row[si] = sum(c for m, c in hist.items() if (m & sm) == sm)
        # floors and entropies from the 800-fact generator sample
        self.f = np.zeros(self.M)        # bias-corrected pairwise collision probability f_C
        self.chat = np.zeros(self.M)     # plug-in collision mass sum_v p_hat(v)^2
        self.distinct = np.zeros(self.M, dtype=int)
        for si, comb in enumerate(self.subsets):
            vals = [tuple(x[FIELDS[j]] for j in comb) for x in self.gen]
            c = Counter(vals)
            s2 = sum(v * v for v in c.values())
            n = len(vals)
            self.f[si] = (s2 - n) / (n * (n - 1))
            self.chat[si] = s2 / (n * n)
            self.distinct[si] = len(c)
        self.h2 = -np.log2(self.f)       # bias-corrected H2_deg = -log2 f_C
        self.h2_hat = -np.log2(self.chat)  # plug-in H2_hat (the tie-break statistic of the committed rule)
        # in-sample per-condition sentence TPR and loss
        self.tpr_c = np.zeros((len(CONDS), self.M))
        for ci in range(len(CONDS)):
            self.tpr_c[ci] = self.cnt[ci * D:(ci + 1) * D].sum(axis=0) / (D * 16)
        with np.errstate(divide="ignore"):
            self.loss_c = -np.log2(self.tpr_c)
        self.loss_max = self.loss_c.max(axis=0)
        self.mean_tpr = self.tpr_c.mean(axis=0)
        self.hit = {}
        for frac in THRESHOLDS:
            k = int(math.ceil(frac * 16 - 1e-9))
            self.hit[frac] = (self.cnt >= k).astype(np.int16)
        self.admiss_th = {frac: np.array([doc_null_bound(float(self.f[si]), frac) <= H.NULL_BOUND_MAX
                                           for si in range(self.M)]) for frac in THRESHOLDS}
        self.cand_named = np.zeros(self.M, dtype=bool)
        for name in H.CONTRACT_ORDER:
            comb = tuple(sorted(FIELDS.index(x) for x in H.ALL_CONTRACTS[name]))
            self.cand_named[self.sidx[comb]] = True
        pred_i = FIELDS.index("predicate")
        self.cand_pred = np.array([pred_i in comb for comb in self.subsets])
        self.cand_all = np.ones(self.M, dtype=bool)

    def unit_rows(self, doc_idx) -> np.ndarray:
        """Global unit rows (cond*D + doc) for a set of document indices."""
        doc_idx = np.asarray(doc_idx)
        return np.concatenate([np.arange(ci * self.D, ci * self.D + self.D)[doc_idx]
                               for ci in range(len(CONDS))])

    def select(self, dev_doc_idx, cand_mask):
        """The paper's selection rule over an arbitrary candidate mask."""
        doc_idx = np.asarray(dev_doc_idx)
        # dev per-condition sentence TPR -> L_max <= BUDGET
        tpr_c = np.zeros((len(CONDS), self.M))
        for ci in range(len(CONDS)):
            tpr_c[ci] = self.cnt[np.arange(ci * self.D, ci * self.D + self.D)[doc_idx]].sum(axis=0) \
                / (len(doc_idx) * 16)
        with np.errstate(divide="ignore"):
            lm = (-np.log2(tpr_c)).max(axis=0)
        cand = np.where(cand_mask & (lm <= H.BUDGET))[0]
        if len(cand) == 0:
            return None
        rows = self.unit_rows(doc_idx)
        nunits = len(rows)
        best = None
        for frac in THRESHOLDS:
            ok = cand[self.admiss_th[frac][cand]]
            if len(ok) == 0:
                continue
            das = self.hit[frac][rows][:, ok].sum(axis=0) / nunits
            for j, si in enumerate(ok):
                key = (q(das[j]), q(self.h2_hat[si]), frac)
                if best is None or key > best[0]:
                    best = (key, int(si), frac, float(das[j]))
        return best

    def nested_cv(self, cand_mask, folds, label):
        sel = Counter()
        rows_out = []
        doc_vals = defaultdict(list)
        hits = tot = 0
        for fi, test in enumerate(folds):
            dev = np.array([i for i in range(self.D) if i not in set(int(x) for x in test)])
            key, si, frac, dev_da = self.select(dev, cand_mask)
            k = int(math.ceil(frac * 16 - 1e-9))
            urows = self.unit_rows(test)
            h = int((self.cnt[urows][:, si] >= k).sum())
            t = len(urows)
            hits += h
            tot += t
            sel[",".join(FIELDS[j] for j in self.subsets[si])] += 1
            rows_out.append({"fold": fi, "fields": [FIELDS[j] for j in self.subsets[si]],
                             "threshold_fraction": frac, "threshold_of_16": k,
                             "dev_doc_attribution": q(dev_da),
                             "heldout_hits": h, "heldout_n": t})
            for ci, cond in enumerate(CONDS):
                for ti, di in enumerate(test):
                    doc_vals[self.doc_ids[int(di)]].append(
                        1.0 if self.cnt[ci * self.D + int(di), si] >= k else 0.0)
        ci = H.cluster_boot_mean_by_doc(doc_vals)
        return {
            "label": label,
            "folds": rows_out,
            "selection_counts": dict(sel),
            "heldout_doc_attribution": {"hits": hits, "n": tot, "pooled": q(hits / tot),
                                        "cluster_boot_ci": ci},
        }

    def fold_sensitivity(self, cand_mask, n_random: int = 200):
        doc_idx = np.arange(self.D)
        # leave-one-document-out
        lodo_cnt = Counter()
        lodo_hits = 0
        lodo_tot = 0
        for test_i in range(self.D):
            dev = np.array([i for i in range(self.D) if i != test_i])
            key, si, frac, _ = self.select(dev, cand_mask)
            k = int(math.ceil(frac * 16 - 1e-9))
            lodo_cnt[",".join(FIELDS[j] for j in self.subsets[si])] += 1
            urows = self.unit_rows([test_i])
            lodo_hits += int((self.cnt[urows][:, si] >= k).sum())
            lodo_tot += len(urows)
        # random 10-fold partitions
        rng = __import__("random").Random(SEED_RANDOM)
        pooled = []
        all_same = 0
        sel_total = Counter()
        for _ in range(n_random):
            perm = list(doc_idx)
            rng.shuffle(perm)
            folds = [np.array(perm[k::10]) for k in range(10)]
            hits = tot = 0
            picks = []
            for test in folds:
                dev = np.array([i for i in range(self.D) if i not in set(int(x) for x in test)])
                key, si, frac, _ = self.select(dev, cand_mask)
                k = int(math.ceil(frac * 16 - 1e-9))
                urows = self.unit_rows(test)
                hits += int((self.cnt[urows][:, si] >= k).sum())
                tot += len(urows)
                picks.append((si, frac))
                sel_total[",".join(FIELDS[j] for j in self.subsets[si])] += 1
            pooled.append(hits / tot)
            if len({p[0] for p in picks}) == 1:
                all_same += 1
        pooled.sort()

        def pct(p):
            return pooled[min(len(pooled) - 1, int(p * len(pooled)))]

        return {
            "n_random_partitions": n_random,
            "seed": SEED_RANDOM,
            "random_partitions": {
                "mean": q(sum(pooled) / len(pooled)),
                "sd": q((sum((x - sum(pooled) / len(pooled)) ** 2 for x in pooled) / len(pooled)) ** 0.5),
                "min": q(pooled[0]), "p2.5": q(pct(0.025)), "p97.5": q(pct(0.975)),
                "max": q(pooled[-1]),
                "partitions_below_0.99": int(sum(1 for x in pooled if x < 0.99)),
                "partitions_all_folds_same_contract": all_same,
                "selection_counts_over_2000_fits": dict(sel_total),
            },
            "leave_one_document_out": {
                "heldout_hits": lodo_hits, "heldout_n": lodo_tot,
                "pooled": q(lodo_hits / lodo_tot),
                "selection_counts": dict(lodo_cnt),
            },
        }

    def contract_details(self, si: int, frac: float):
        k = int(math.ceil(frac * 16 - 1e-9))
        fields = [FIELDS[j] for j in self.subsets[si]]
        per_cond_tpr = {c: q(self.tpr_c[ci, si]) for ci, c in enumerate(CONDS)}
        per_cond_doc = {c: q(sum(1 for di in range(self.D)
                                 if self.cnt[ci * self.D + di, si] >= k) / self.D)
                        for ci, c in enumerate(CONDS)}
        return {
            "fields": fields,
            "n_fields": len(fields),
            "threshold_fraction": frac,
            "threshold_of_16": k,
            "distinct_values_in_generator_sample": int(self.distinct[si]),
            "collision_probability_f_C": q(self.f[si], 8),
            "H2_deg_bits": q(self.h2[si], 4),
            "H2_hat_plugin_bits": q(self.h2_hat[si], 4),
            "doc_null_bound_id_addressed": float(f"{doc_null_bound(float(self.f[si]), frac):.4e}"),
            "L_max_bits": q(self.loss_max[si], 4),
            "mean_sentence_tpr": q(self.mean_tpr[si], 4),
            "sentence_tpr_per_condition": per_cond_tpr,
            "doc_attribution_per_condition_insample": per_cond_doc,
            "doc_attribution_insample_pooled": q(sum(per_cond_doc.values()) / len(CONDS)),
        }


def semantic_checks(state: State, si: int, frac: float):
    """Id-free template nulls, vocabulary holdout, and edited-tamper rejection."""
    fields = [FIELDS[j] for j in state.subsets[si]]
    k = int(math.ceil(frac * 16 - 1e-9))
    # --- predicted records (one extraction pass) --------------------------
    pred = {c: {} for c in CONDS}
    for c in CONDS:
        lang = H._LANG[c]
        for sid, text in state.texts[c].items():
            pred[c][sid] = extract_invariants(text, lang)
    gold_dig = {sid: contract_digest(state.facts[sid], fields) for sid in state.facts}
    pred_dig = {c: {sid: contract_digest(rec, fields) for sid, rec in pred[c].items()} for c in CONDS}
    dig_docs = {d: set(gold_dig[s] for s in state.docs[d]) for d in state.doc_ids}
    out = {}
    for label, t in (("selected_threshold", k), ("half_sentences_8_of_16", 8)):
        fp_std = fp_dv = 0
        pairs = 0
        for c in CONDS:
            for qd in state.doc_ids:
                for rd in state.doc_ids:
                    if rd == qd:
                        continue
                    pairs += 1
                    vals = [pred_dig[c][s] for s in state.docs[qd]
                            if s in pred_dig[c] and pred_dig[c][s] in dig_docs[rd]]
                    if len(vals) >= t:
                        fp_std += 1
                    if len(set(vals)) >= t:
                        fp_dv += 1
        out[label] = {
            "threshold_of_16": t, "pairs": pairs,
            "id_free_sentence_rule_false_pairs": fp_std,
            "id_free_sentence_rule_rate": q(fp_std / pairs),
            "id_free_distinct_value_rule_false_pairs": fp_dv,
            "id_free_distinct_value_rule_rate": q(fp_dv / pairs),
        }
    # --- vocabulary holdout (restricted lexicons A/B) ---------------------
    vA = {"agents": H.VOCOV_AGENTS[:2], "patients": H.VOCOV_PATIENTS[:2]}
    vB = {"agents": H.VOCOV_AGENTS[2:], "patients": H.VOCOV_PATIENTS[2:]}
    extA = H.restricted_extractor(vA["agents"], vA["patients"])
    extB = H.restricted_extractor(vB["agents"], vB["patients"])
    okA = H.field_ok_for(state.facts, state.texts, extractor=extA)
    okB = H.field_ok_for(state.facts, state.texts, extractor=extB)
    id_assign, ood_assign, ood_both = {}, {}, {}
    for sid in state.facts:
        a, p = state.facts[sid]["agent"], state.facts[sid]["patient"]
        inA = (a in vA["agents"]) and (p in vA["patients"])
        inB = (a in vB["agents"]) and (p in vB["patients"])
        if inA:
            id_assign[sid] = ("A", okA); ood_assign[sid] = ("B", okB); ood_both[sid] = True
        elif inB:
            id_assign[sid] = ("B", okB); ood_assign[sid] = ("A", okA); ood_both[sid] = True
        elif a in vA["agents"] and p in vB["patients"]:
            ood_assign[sid] = ("A", okA); ood_both[sid] = False
        else:
            ood_assign[sid] = ("B", okB); ood_both[sid] = False

    def tpr(assign, sids):
        tot = n = 0
        for c in CONDS:
            for sid in sids:
                ok = assign[sid][1][c][sid]
                tot += all(ok[f] for f in fields)
                n += 1
        return {"hits": tot, "n": n, "rate": q(tot / n)}

    both = [s for s in state.facts if ood_both[s]]
    one = [s for s in state.facts if not ood_both[s]]
    vocab = {
        "id": tpr(id_assign, sorted(id_assign)),
        "ood_any": tpr(ood_assign, sorted(state.facts)),
        "ood_both_entities_held_out": tpr(ood_assign, both),
        "ood_one_entity_held_out": tpr(ood_assign, one),
    }
    for nm, ok in (("A", okA), ("B", okB)):
        flags = H.contract_ok(ok, fields)
        per = H.doc_attribution(flags, state.docs, frac)
        vocab[f"doc_attribution_lexicon_{nm}_selected_threshold"] = q(
            sum(1 for v in per.values() if v) / len(per))
    out["vocabulary_holdout"] = vocab
    # --- re-translated single-field edit rejection ------------------------
    orig, _ = ET._gold(Path(H.RESULTS) / "realmt_b2", "01_source_items.jsonl")
    new, field_of = ET._gold(Path(H.RESULTS) / "edited_tamper", "01_edited_items.jsonl")
    tf = ET._read_jsonl(Path(H.RESULTS) / "edited_tamper" / "02_transformations.jsonl")
    ref = ET.REFERENCE_KEY
    nonce = ET.NONCE
    tb = ET.TAG_BITS

    def _tag(key, inv, sid, contract_fields):
        d = contract_digest(inv, contract_fields)
        full = hmac.new(key, d + nonce + sid.encode("utf-8"), hashlib.sha256).digest()
        return full[:(tb + 7) // 8]

    reg_sel = {sid: _tag(ref, g, sid, fields) for sid, g in orig.items()}
    # core6 control on the same extracted observations (must reproduce the committed 0.002 / 0.751)
    from truthprint.provenance import register_tag, authenticate
    reg_core = {sid: register_tag(ref, g, nonce, sid, "core6", tb) for sid, g in orig.items()}
    acc = defaultdict(lambda: [0, 0, 0])
    acc_core = defaultdict(lambda: [0, 0, 0])
    for t in tf:
        cond = t["transform_id"].rsplit("-", 1)[1]
        sid = t["sent_id"]
        obs = extract_invariants(t["output_text"], H._LANG[cond])
        ok_sel = hmac.compare_digest(_tag(ref, obs, sid, fields), reg_sel[sid])
        ok_core = authenticate(ref, obs, nonce, sid, reg_core[sid], "core6", tb)
        reads = all(obs.get(f) == new[sid].get(f) for f in fields)
        fld = field_of[sid]
        acc[fld][0] += ok_sel
        acc[fld][1] += reads
        acc[fld][2] += 1
        acc_core[fld][0] += ok_core
        acc_core[fld][2] += 1

    def summarize(acc_map, contract_fields):
        inside = [f for f in sorted(acc_map) if f in contract_fields]
        outside = [f for f in sorted(acc_map) if f not in contract_fields]
        ti = [sum(acc_map[f][i] for f in inside) for i in range(3)]
        to = [sum(acc_map[f][i] for f in outside) for i in range(3)]
        return {
            "in_contract_fields": inside, "outside_contract_fields": outside,
            "false_accept_in_contract": q(ti[0] / ti[2]) if ti[2] else None,
            "reads_edit_in_contract": q(ti[1] / ti[2]) if ti[2] else None,
            "accepted_outside_contract": q(to[0] / to[2]) if to[2] else None,
            "n_in_contract": ti[2], "n_outside_contract": to[2],
            "per_field_accepted": {f: q(acc_map[f][0] / acc_map[f][2]) for f in sorted(acc_map)},
        }

    comp = summarize(acc, fields)
    core = summarize(acc_core, [f for f in H.ALL_CONTRACTS["core6"] if f in sorted(acc_core)])
    committed = json.loads((Path(H.RESULTS) / "edited_tamper_eval.json").read_text(encoding="utf-8"))
    chk = committed["contracts"]["core6"]
    out["edited_tamper"] = {
        "selected_contract": comp,
        "core6_control_recomputed": {"false_accept_in_contract": core["false_accept_in_contract"],
                                     "accepted_outside_contract": core["accepted_outside_contract"],
                                     "committed_false_accept_in_contract": q(chk["false_accept_in_contract"][0]),
                                     "committed_accepted_outside_contract": q(chk["accepted_outside_contract"][0])},
        "control_matches_committed": (abs(core["false_accept_in_contract"] - chk["false_accept_in_contract"][0]) < 1e-6
                                      and abs(core["accepted_outside_contract"] - chk["accepted_outside_contract"][0]) < 1e-6),
    }
    return out


def disclosure_frontier(state: State):
    """Selective-disclosure floor frontier on the 512-signature family."""
    # monotonicity: for all S subset T, f_S >= f_T
    viol = 0
    pairs = 0
    for a in range(state.M):
        comb_a = set(state.subsets[a])
        for b in range(state.M):
            if a == b or not comb_a.issubset(set(state.subsets[b])):
                continue
            pairs += 1
            if state.f[a] + 1e-15 < state.f[b]:
                viol += 1
    best_by_k = {}
    for k in range(1, NF + 1):
        idxs = [i for i, comb in enumerate(state.subsets) if len(comb) == k]
        bi = max(idxs, key=lambda i: state.f[i] ** -1)
        best_by_k[str(k)] = {
            "fields": [FIELDS[j] for j in state.subsets[bi]],
            "f_C": q(state.f[bi], 8), "H2_deg_bits": q(state.h2[bi], 4),
            "H2_hat_plugin_bits": q(state.h2_hat[bi], 4),
            "distinct": int(state.distinct[bi]),
        }
    named = {}
    for name, fields in H.ALL_CONTRACTS.items():
        comb = tuple(sorted(FIELDS.index(x) for x in fields))
        si = state.sidx[comb]
        named[name] = {"fields": fields, "f_C": q(state.f[si], 8),
                       "H2_deg_bits": q(state.h2[si], 4),
                       "H2_hat_plugin_bits": q(state.h2_hat[si], 4),
                       "distinct": int(state.distinct[si])}
    return {
        "n_subsets": state.M, "n_fact_sample": 800, "seed": 7,
        "monotonicity_checks": pairs, "monotonicity_violations": viol,
        "best_subset_by_disclosed_field_count": best_by_k,
        "named_contracts": named,
        "full_disclosure_H2_deg_bits": q(state.h2[state.sidx[tuple(range(NF))]], 4),
    }


def render_md(res: dict) -> str:
    L = ["# Exhaustive field-subset contract search and selective-disclosure frontier (offline)", ""]
    L.append("Post hoc; committed files only (`realmt_b2` extractions, `edited_tamper` translations, "
             "800-fact generator sample seed 7); no model call, no new data.")
    L += ["", "## Exhaustive contract search", ""]
    ex = res["exhaustive_contract_search"]
    for key in ("named_lattice", "exhaustive_all_subsets", "exhaustive_with_predicate",
                "exhaustive_without_predicate"):
        r = ex[key]
        L.append(f"- **{key}**: held-out {r['heldout_doc_attribution']['hits']}/"
                 f"{r['heldout_doc_attribution']['n']} = {r['heldout_doc_attribution']['pooled']} "
                 f"(CI {r['heldout_doc_attribution']['cluster_boot_ci']}); selections {r['selection_counts']}")
    L += ["", "### Selected contract (exhaustive)", ""]
    L.append("```json")
    L.append(json.dumps(ex["selected_contract_details"], indent=1, ensure_ascii=False))
    L.append("```")
    L += ["", "### Semantic checks of the selected contract", "", "```json",
          json.dumps(ex["selected_contract_semantic_checks"], indent=1, ensure_ascii=False), "```"]
    L += ["", "### Fold-assignment sensitivity (exhaustive)", "", "```json",
          json.dumps(ex["fold_sensitivity_exhaustive"], indent=1, ensure_ascii=False), "```"]
    L += ["", "## Selective-disclosure floor frontier", "", "```json",
          json.dumps(res["selective_disclosure_frontier"], indent=1, ensure_ascii=False), "```"]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(H.RESULTS) / "exhaustive_contract_search"))
    ap.add_argument("--random-partitions", type=int, default=200)
    args = ap.parse_args()
    state = State()
    doc_idx = np.arange(state.D)
    folds = [doc_idx[k::10] for k in range(10)]

    named = state.nested_cv(state.cand_named, folds, "named_5_contracts")
    exh = state.nested_cv(state.cand_all, folds, "exhaustive_all_subsets")
    with_pred = state.nested_cv(state.cand_pred, folds, "exhaustive_with_predicate")
    without_pred = state.nested_cv(~state.cand_pred, folds, "exhaustive_without_predicate")

    # named lattice must reproduce the committed nested_doc_cv
    committed = json.loads((Path(H.RESULTS) / "holdout_generalization.json").read_text(encoding="utf-8"))
    ncv = committed["nested_doc_cv"]
    exp_hits = ncv["heldout_doc_attribution"]["hits"]
    exp_n = ncv["heldout_doc_attribution"]["n_doc_condition_units"]
    named_ok = (named["heldout_doc_attribution"]["hits"] == exp_hits
                and named["heldout_doc_attribution"]["n"] == exp_n)

    # details + semantic checks for the exhaustive-selected contract and the with-predicate one
    sel_fold = exh["folds"][0]
    sel_si = state.sidx[tuple(sorted(FIELDS.index(x) for x in sel_fold["fields"]))]
    sel_frac = sel_fold["threshold_fraction"]
    sel_details = state.contract_details(sel_si, sel_frac)
    sel_sem = semantic_checks(state, sel_si, sel_frac)
    pred_fold = with_pred["folds"][0]
    pred_si = state.sidx[tuple(sorted(FIELDS.index(x) for x in pred_fold["fields"]))]
    pred_details = state.contract_details(pred_si, pred_fold["threshold_fraction"])

    fold_sens = state.fold_sensitivity(state.cand_all, n_random=args.random_partitions)
    disc = disclosure_frontier(state)

    res = {
        "protocol": {
            "date": "2027-01-02",
            "post_hoc": True,
            "note": ("Exploratory post-hoc analyses on the same 50 committed documents and the 800-fact "
                     "generator sample; no new data, no model call, no pre-registration claim. The "
                     "pre-registered 298/300 named-lattice result is unchanged."),
            "rule": ("identical to holdout_generalization.nested_doc_cv: admissible iff L_max(C) <= 1 bit "
                     "on dev and analytic id-addressed document-null bound P[Bin(16,a)>=ceil(16t)] <= 1e-9 "
                     "per pair with a = f_C + (1-f_C) 2^-32; objective maximize mean dev document "
                     "attribution; tie-break higher H2(C), then stricter threshold; thresholds 6/16..10/16; "
                     "lattice widened from the 5 named contracts to all 511 nonempty field subsets."),
        },
        "exhaustive_contract_search": {
            "named_lattice": named,
            "named_reproduces_committed": named_ok,
            "committed_nested_heldout": {"hits": exp_hits, "n": exp_n},
            "exhaustive_all_subsets": exh,
            "exhaustive_with_predicate": with_pred,
            "exhaustive_without_predicate": without_pred,
            "selected_contract_details": sel_details,
            "selected_contract_semantic_checks": sel_sem,
            "with_predicate_selected_details": pred_details,
            "fold_sensitivity_exhaustive": fold_sens,
        },
        "selective_disclosure_frontier": disc,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    stem = out.name if out.suffix == "" else out.stem
    json_path = out.with_suffix(".json") if out.suffix == "" else out
    (json_path).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md_path = json_path.with_suffix(".md")
    md_path.write_text(render_md(res), encoding="utf-8")
    print("named reproduces committed:", named_ok,
          "| named", named["heldout_doc_attribution"]["hits"], "/", named["heldout_doc_attribution"]["n"],
          "| exhaustive", exh["heldout_doc_attribution"]["hits"], "/", exh["heldout_doc_attribution"]["n"])
    print("selected:", sel_details["fields"], "threshold", sel_details["threshold_of_16"],
          "H2deg", sel_details["H2_deg_bits"], "H2hat", sel_details["H2_hat_plugin_bits"],
          "f", sel_details["collision_probability_f_C"], "Lmax", sel_details["L_max_bits"])
    print("wrote", json_path, md_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
