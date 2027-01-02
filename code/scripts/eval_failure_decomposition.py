#!/usr/bin/env python3
"""Failure-mechanism deep decomposition across the four committed corpora (offline).

Corpora (all committed, no model call, no network, no new data):
  * template   -- realmt_b2: 50 docs x 16 sentences x 6 NLLB conditions, Stage-2 lexicon
  * wikipedia  -- realdoc_2b: 120 docs x 10 sentences x 6 conditions, X1' (Qwen2.5-3B) extractions
  * open_domain-- open_domain: 12 docs x 10 sentences x 6 conditions, X1 (gemini-3.1-flash-lite)
  * neural     -- neural_closed_qwen3_06b: Qwen3-0.6B on all 4,800 template translations

Decomposition axes:
  1. Field-wise bottlenecks: per-field recovery (correct / abstention / misread),
     field-class recovery (closed-categorical / modal-relational / open-lexical), and
     **field rescue** -- replace one field's prediction with its gold value and measure
     the marginal gain in sentence TPR and document attribution.
  2. Extraction vs collision bottleneck: observed id-addressed document attribution,
     the i.i.d. binomial ceiling implied by the measured per-condition sentence TPR,
     and the measured id-free wrong-document pair rate (cross-document collisions).
     A corpus x contract is labelled extraction-bound or collision-bound.
  3. Failure anatomy: Wikipedia 40 core6 wrong pairs (the 7 query units behind them),
     repetition bins, sentence-length and document-length bins, and per-condition grids.
  4. Neural frontend (Qwen3-0.6B): per-field recovery, per-condition cat4 TPR/doc
     attribution, field rescue and cross-document collision.

Everything recomputes from committed files; key numbers are verified against the
committed result JSONs (raised as mismatches if they differ).

Usage: python3 scripts/eval_failure_decomposition.py [--out ../paper/results/failure_decomposition]
"""
from __future__ import annotations

import argparse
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

import eval_exhaustive_contract_search as X  # noqa: E402
import eval_holdout_generalization as H  # noqa: E402
from truthprint.multilingual import FIELDS as FIELDS9, extract_invariants  # noqa: E402
from truthprint.neural_parser import normalize_fields  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.provenance import contract_digest  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

RESULTS = ROOT / "paper" / "results"
CONDS_W = ["clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"]
TRANS_W = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ROBUST7 = CORE6 + ["modality"]
FULL9 = list(FIELDS9)
CLOSED5 = ["polarity", "quantity", "time_dir", "attribution", "causation"]
EXH6 = ["agent", "polarity", "quantity", "time_dir", "modality", "attribution"]
OPEN_CONDS = ["clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"]
CONTRACT_SETS = {"cat4": CAT4, "cat6": CAT6, "core6": CORE6, "robust7": ROBUST7,
                 "full9": FULL9, "exhaustive6": EXH6, "closed5": CLOSED5}


def q(x, nd=6):
    return round(float(x), nd)


def ci(k, n):
    if n == 0:
        return {"k": k, "n": n, "rate": None, "lo": None, "hi": None}
    p, lo, hi = wilson_ci(k, n)
    return {"k": int(k), "n": int(n), "rate": q(p), "lo": q(lo), "hi": q(hi)}


def binom_tail(p, n, k):
    if k <= 0:
        return 1.0
    return sum(math.comb(n, i) * (p ** i) * ((1 - p) ** (n - i)) for i in range(k, n + 1))


def read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def classes():
    return {
        "closed_categorical": CAT4,
        "modal_relational": ["modality", "causation"],
        "open_lexical": ["agent", "patient", "predicate"],
    }


def class_recovery(per_field):
    out = {}
    for cname, fs in classes().items():
        vals = [per_field[f]["rate"] for f in fs if f in per_field and per_field[f]["rate"] is not None]
        out[cname] = q(float(np.mean(vals)), 4) if vals else None
    return out


# =========================================================================== #
# 1. Template (realmt_b2) -- Stage-2 lexicon
# =========================================================================== #
def template_section(state: X.State) -> dict:
    conds = list(X.CONDS)
    obs = {}
    for cond in conds:
        lang = H._LANG[cond]
        obs[cond] = {sid: extract_invariants(text, lang) for sid, text in state.texts[cond].items()}
    field_ok = state.field_ok
    n_sent = len(state.facts)
    # per-field recovery with abstention / misread (pooled over 6 conditions)
    per_field = {}
    for f in FIELDS9:
        corr = abst = mis = 0
        by_cond = {}
        for cond in conds:
            c = a = m = 0
            for sid in obs[cond]:
                gold = state.facts[sid].get(f)
                got = obs[cond][sid].get(f)
                if got == gold:
                    c += 1
                elif got is None:
                    a += 1
                else:
                    m += 1
            by_cond[cond] = {"correct": ci(c, n_sent), "abstention": a, "misread": m,
                             "abstention_share_of_failures": q(a / (a + m)) if (a + m) else None}
            corr += c
            abst += a
            mis += m
        nn = n_sent * len(conds)
        per_field[f] = {**ci(corr, nn), "abstention": abst, "misread": mis,
                        "abstention_share_of_failures": q(abst / (abst + mis)) if (abst + mis) else None,
                        "by_condition": by_cond}

    def contract_report(name, fields, frac):
        flags = H.contract_ok(field_ok, fields)
        k = int(math.ceil(frac * 16 - 1e-9))
        tpr_c, hits_c, n_c = {}, {}, {}
        for cond in conds:
            sids = list(flags[cond])
            h = sum(1 for s in sids if flags[cond][s])
            tpr_c[cond] = h / len(sids)
            hits_c[cond] = ci(h, len(sids))
        per = H.doc_attribution(flags, state.docs, frac)
        doc_c = {}
        for cond in conds:
            vals = [v for (d, c), v in per.items() if c == cond]
            doc_c[cond] = ci(sum(vals), len(vals))
        tpr_pool = float(np.mean(list(tpr_c.values())))
        # i.i.d. binomial ceiling implied by per-condition sentence TPR
        ceil_pred = float(np.mean([binom_tail(tpr_c[c], 16, k) for c in conds]))
        doc_pool = float(np.mean([doc_c[c]["rate"] for c in conds]))
        # field rescue
        rescue = {}
        base_hits = sum(1 for cond in conds for s in flags[cond] if flags[cond][s])
        base_doc = sum(1 for v in per.values() if v)
        for f in fields:
            # rescue field f: the sentence passes iff all OTHER contract fields are correct
            others = [x for x in fields if x != f]
            fl2 = H.contract_ok(field_ok, others) if others else {c: {s: True for s in flags[c]} for c in conds}
            h2 = sum(1 for cond in conds for s in fl2[cond] if fl2[cond][s])
            per2 = H.doc_attribution(fl2, state.docs, frac)
            d2 = sum(1 for v in per2.values() if v)
            rescue[f] = {
                "sentence_tpr_gain": q((h2 - base_hits) / (n_sent * len(conds))),
                "doc_attribution_gain": q((d2 - base_doc) / (len(state.doc_ids) * len(conds))),
            }
        # id-free template false pairs (sentence-multiplicity and distinct-value rules)
        gold_dig = {sid: contract_digest(state.facts[sid], fields) for sid in state.facts}
        pred_dig = {cond: {sid: contract_digest(obs[cond][sid], fields) for sid in obs[cond]} for cond in conds}
        doc_gold_digs = {d: set(gold_dig[s] for s in state.docs[d]) for d in state.doc_ids}
        fp_std = fp_dv = pairs = 0
        for cond in conds:
            for qd in state.doc_ids:
                vals_doc = [pred_dig[cond][s] for s in state.docs[qd]]
                for rd in state.doc_ids:
                    if rd == qd:
                        continue
                    pairs += 1
                    vals = [v for v in vals_doc if v in doc_gold_digs[rd]]
                    if len(vals) >= k:
                        fp_std += 1
                    if len(set(vals)) >= k:
                        fp_dv += 1
        return {
            "fields": fields, "threshold_of_16": k,
            "sentence_tpr_pooled": q(tpr_pool), "sentence_tpr_by_condition": {c: q(tpr_c[c]) for c in conds},
            "sentence_tpr_ci": {c: hits_c[c] for c in conds},
            "doc_attribution_pooled": q(doc_pool), "doc_attribution_by_condition": doc_c,
            "extraction_ceiling_iid_doc": q(ceil_pred),
            "doc_gap_to_ceiling": q(ceil_pred - doc_pool),
            "field_rescue": rescue,
            "id_free_pairs": pairs, "id_free_false_pairs_sentence_rule": fp_std,
            "id_free_false_rate_sentence_rule": q(fp_std / pairs),
            "id_free_false_pairs_distinct_rule": fp_dv,
            "id_free_false_rate_distinct_rule": q(fp_dv / pairs),
            "abstention_share_of_sentence_failures": q(
                sum(a for a in [per_field[f]["abstention"] for f in fields]) /
                max(1, sum(per_field[f]["abstention"] + per_field[f]["misread"] for f in fields)), 4),
        }

    contracts = {
        "cat4@8/16": contract_report("cat4", CAT4, 0.5),
        "core6@8/16": contract_report("core6", CORE6, 0.5),
        "exhaustive6@6/16": contract_report("exhaustive6", EXH6, 0.375),
        "closed5@6/16": contract_report("closed5", CLOSED5, 0.375),
        "full9@8/16": contract_report("full9", FULL9, 0.5),
    }
    # verification against committed numbers
    ver = {
        "cat4_sentence_tpr_committed_0.918": {
            "computed": contracts["cat4@8/16"]["sentence_tpr_pooled"], "committed": 0.917917,
            "matches": abs(contracts["cat4@8/16"]["sentence_tpr_pooled"] - 0.918) < 0.001},
        "cat4_doc_committed_1.000": {
            "computed": contracts["cat4@8/16"]["doc_attribution_pooled"], "committed": 1.0,
            "matches": abs(contracts["cat4@8/16"]["doc_attribution_pooled"] - 1.0) < 0.0005},
        "core6_sentence_tpr_committed_0.740": {
            "computed": contracts["core6@8/16"]["sentence_tpr_pooled"], "committed": 0.74,
            "matches": abs(contracts["core6@8/16"]["sentence_tpr_pooled"] - 0.740) < 0.001},
        "core6_doc_committed_0.960": {
            "computed": contracts["core6@8/16"]["doc_attribution_pooled"], "committed": 0.96,
            "matches": abs(contracts["core6@8/16"]["doc_attribution_pooled"] - 0.960) < 0.001},
        "cat4_idfree_committed_742_of_14700": {
            "computed": contracts["cat4@8/16"]["id_free_false_pairs_sentence_rule"], "committed": 742,
            "matches": contracts["cat4@8/16"]["id_free_false_pairs_sentence_rule"] == 742},
        "core6_idfree_committed_0_of_14700": {
            "computed": contracts["core6@8/16"]["id_free_false_pairs_sentence_rule"], "committed": 0,
            "matches": contracts["core6@8/16"]["id_free_false_pairs_sentence_rule"] == 0},
    }
    # sentence length vs hit (template): no natural length variation needed; use token count
    lengths = {}
    for cond in conds:
        wc = []
        for sid, text in state.texts[cond].items():
            wc.append((len(text.split()), sid))
        lengths[cond] = wc
    return {
        "n_docs": len(state.docs), "n_sentences": n_sent, "conditions": conds,
        "per_field": per_field, "field_class_recovery_pooled": class_recovery(per_field),
        "contracts": contracts, "verification": ver,
        "abstention_share_by_field": {f: per_field[f]["abstention_share_of_failures"] for f in FIELDS9},
    }


# =========================================================================== #
# 2. Wikipedia (realdoc_2b) -- X1' (Qwen2.5-3B-Instruct)
# =========================================================================== #
def load_wiki():
    base = RESULTS / "realdoc_2b"
    sents = read_jsonl(base / "data" / "02_sentences.jsonl")
    sids = [r["sent_id"] for r in sents]
    doc_of = {r["sent_id"]: r["doc_id"] for r in sents}
    doc_ids = sorted(set(doc_of.values()))
    sents_of = defaultdict(list)
    text_of = {}
    for r in sents:
        sents_of[r["doc_id"]].append(r["sent_id"])
        text_of[r["sent_id"]] = r["text"]
    for d in sents_of:
        sents_of[d].sort(key=lambda x: int(x.rsplit("-s", 1)[1]))
    raw = {}
    for r in read_jsonl(base / "runs" / "05_extractions.jsonl"):
        if r["extractor"] != "X1":
            continue
        raw[(r["condition"], r["sent_id"])] = r.get("pred") or {}
    can = {k: canonical_open_invariants(v) for k, v in raw.items()}
    gold_raw = {s: raw[("clean", s)] for s in sids}
    gold_can = {s: can[("clean", s)] for s in sids}
    titles = {}
    for r in read_jsonl(base / "data" / "01_documents.jsonl"):
        titles[r["doc_id"]] = r.get("title") or r.get("doc_id")
    return sids, doc_of, doc_ids, sents_of, text_of, raw, can, gold_raw, gold_can, titles


def wiki_section() -> dict:
    sids, doc_of, doc_ids, sents_of, text_of, raw, can, gold_raw, gold_can, titles = load_wiki()

    def present(cond):
        return [s for s in sids if (cond, s) in can]

    # ---- per-field recovery + abstention/misread (core6 fields + all 9) ----- #
    def field_table(conds):
        out = {}
        for f in FIELDS9:
            corr = abst = mis = n = 0
            by_cond = {}
            for cond in conds:
                ps = present(cond)
                c = a = m = 0
                for s in ps:
                    pv = raw[(cond, s)].get(f)
                    gv = gold_can[s].get(f)
                    cv = can[(cond, s)].get(f)
                    if cv == gv:
                        c += 1
                    elif pv is None:
                        a += 1
                    else:
                        m += 1
                by_cond[cond] = {"correct": ci(c, len(ps)), "abstention": a, "misread": m}
                corr += c
                abst += a
                mis += m
                n += len(ps)
            out[f] = {**ci(corr, n), "abstention": abst, "misread": mis,
                      "abstention_share_of_failures": q(abst / (abst + mis)) if (abst + mis) else None,
                      "by_condition": by_cond}
        return out

    field_clean = field_table(["clean"])
    field_para = field_table(["para"])
    field_trans = field_table(TRANS_W)

    # ---- helper: contract hits / doc attribution / false pairs ------------ #
    def contract_eval(fields, conds):
        def hit(cond, s):
            pc = can[(cond, s)]
            return all(pc.get(f) == gold_can[s].get(f) for f in fields)
        per_cond = {}
        for cond in conds:
            ps = present(cond)
            m = {s: int(hit(cond, s)) for s in ps}
            h = sum(m.values())
            docs_present = [d for d in doc_ids if any(s in m for s in sents_of[d])]
            docs_ok = [d for d in docs_present if sum(m.get(s, 0) for s in sents_of[d]) >= 5]
            per_cond[cond] = {
                "sentence_tpr": ci(h, len(ps)),
                "doc_attribution": ci(len(docs_ok), len(docs_present)),
                "docs_present": len(docs_present),
                "hit_by_doc": {d: sum(m.get(s, 0) for s in sents_of[d]) for d in docs_present},
                "n_by_doc": {d: sum(1 for s in sents_of[d] if (cond, s) in can) for d in docs_present},
            }
        # pooled translated
        h = n = dok = dpres = 0
        for cond in [c for c in conds if c in TRANS_W]:
            ps = present(cond)
            h += sum(1 for s in ps if hit(cond, s))
            n += len(ps)
            docs_present = [d for d in doc_ids if any((cond, s) in can for s in sents_of[d])]
            dok += sum(1 for d in docs_present
                       if sum(1 for s in sents_of[d] if (cond, s) in can and hit(cond, s)) >= 5)
            dpres += len(docs_present)
        pooled = ({"sentence_tpr": ci(h, n), "doc_attribution": ci(dok, dpres)}
                  if any(c in TRANS_W for c in conds) else None)
        # i.i.d. ceiling from per-condition sentence TPR (10-sentence, >=5/10)
        trans_conds = [c for c in conds if c in TRANS_W]
        if trans_conds:
            ceil_pred = float(np.mean([binom_tail(per_cond[c]["sentence_tpr"]["rate"], 10, 5)
                                       for c in trans_conds]))
            obs_doc = pooled["doc_attribution"]["rate"]
        else:
            ceil_pred = q(np.mean([binom_tail(per_cond[c]["sentence_tpr"]["rate"], 10, 5) for c in conds]))
            obs_doc = q(np.mean([per_cond[c]["doc_attribution"]["rate"] for c in conds]))
        return {"per_condition": per_cond, "translated_pooled": pooled,
                "extraction_ceiling_iid_doc": q(ceil_pred),
                "observed_doc_rate": q(obs_doc),
                "doc_gap_to_ceiling": q(ceil_pred - obs_doc)}

    def false_pairs(fields, conds):
        gd = {s: contract_digest(gold_can[s], fields) for s in sids}
        dig_docs = defaultdict(dict)
        for d in doc_ids:
            c = Counter(gd[s] for s in sents_of[d])
            for dg, k in c.items():
                dig_docs[dg][d] = k
        pair_distinct = defaultdict(int)
        present_qdocs = {c: sorted({doc_of[s] for s in present(c)}) for c in conds}
        for cond in conds:
            for s in present(cond):
                qd = doc_of[s]
                qdig = contract_digest(can[(cond, s)], fields)
                for rd in dig_docs.get(qdig, {}):
                    if rd != qd:
                        pair_distinct[(cond, qd, rd)] += 1
        fp = []
        n_pairs = 0
        for cond in conds:
            for qd in present_qdocs[cond]:
                for rd in doc_ids:
                    if rd == qd:
                        continue
                    n_pairs += 1
                    v = pair_distinct.get((cond, qd, rd), 0)
                    if v >= 5:
                        fp.append({"cond": cond, "qdoc": qd, "rdoc": rd, "matched": v})
        return {"pairs": n_pairs, "false_pairs": len(fp), "rate": q(len(fp) / n_pairs) if n_pairs else None,
                "false_pairs_detail": fp}

    contracts = {}
    for cname in ["cat4", "cat6", "core6", "robust7", "full9"]:
        fields = CONTRACT_SETS[cname]
        ev = contract_eval(fields, CONDS_W)
        fp = false_pairs(fields, CONDS_W)
        contracts[cname] = {"fields": fields, **ev, "id_free": fp}

    # ---- field rescue on translated pool (cat4 and core6) ------------------ #
    def rescue(fields):
        base_tpr = base_doc = 0
        units = []
        for cond in TRANS_W:
            ps = present(cond)
            for s in ps:
                units.append((cond, s))
        def score(subfields):
            hits = {u: int(all(can[u].get(f) == gold_can[u[1]].get(f) for f in subfields)) for u in units}
            tpr = sum(hits.values()) / len(units)
            dok = dpres = 0
            for cond in TRANS_W:
                docs_present = [d for d in doc_ids if any((cond, s) in can for s in sents_of[d])]
                dpres += len(docs_present)
                dok += sum(1 for d in docs_present
                           if sum(hits.get((cond, s), 0) for s in sents_of[d] if (cond, s) in can) >= 5)
            return tpr, dok / dpres
        base_tpr, base_doc = score(fields)
        out = {"base_sentence_tpr": q(base_tpr), "base_doc_attribution": q(base_doc)}
        for f in fields:
            # rescue field f: treat it as always correct
            others = [x for x in fields if x != f]
            hits = {u: int(all(can[u].get(x) == gold_can[u[1]].get(x) for x in others)) for u in units}
            tpr = sum(hits.values()) / len(units)
            dok = dpres = 0
            for cond in TRANS_W:
                docs_present = [d for d in doc_ids if any((cond, s) in can for s in sents_of[d])]
                dpres += len(docs_present)
                dok += sum(1 for d in docs_present
                           if sum(hits.get((cond, s), 0) for s in sents_of[d] if (cond, s) in can) >= 5)
            out[f] = {"sentence_tpr_gain": q(tpr - base_tpr), "doc_attribution_gain": q(dok / dpres - base_doc)}
        return out

    rescue_out = {"cat4": rescue(CAT4), "core6": rescue(CORE6)}

    # ---- repetition structure & bins --------------------------------------- #
    gcore6 = {s: contract_digest(gold_can[s], CORE6) for s in sids}
    doc_distinct = {d: len(set(gcore6[s] for s in sents_of[d])) for d in doc_ids}
    doc_repeat_share = {d: 1 - doc_distinct[d] / len(sents_of[d]) for d in doc_ids}
    def hit_t(cname, cond, s):
        return all(can[(cond, s)].get(f) == gold_can[s].get(f) for f in CONTRACT_SETS[cname])
    # per-query-doc translated stats
    doc_rows = {}
    for d in doc_ids:
        row = {"distinct_clean_core6": doc_distinct[d], "repeat_share": q(doc_repeat_share[d])}
        for cname in ("cat4", "core6"):
            attr = tot = 0
            for cond in TRANS_W:
                if not any((cond, s) in can for s in sents_of[d]):
                    continue
                tot += 1
                h = sum(1 for s in sents_of[d] if (cond, s) in can and hit_t(cname, cond, s))
                attr += int(h >= 5)
            row[f"{cname}_translated_doc_attribution"] = q(attr / tot) if tot else None
        doc_rows[d] = row
    bins = {
        "no_repeat_10_of_10": [d for d in doc_ids if doc_distinct[d] == 10],
        "repeat_le_9_of_10": [d for d in doc_ids if doc_distinct[d] <= 9],
    }
    rep_bins = {}
    for bname, ds in bins.items():
        vals = {c: [doc_rows[d][f"{c}_translated_doc_attribution"] for d in ds
                    if doc_rows[d][f"{c}_translated_doc_attribution"] is not None]
                for c in ("cat4", "core6")}
        rep_bins[bname] = {"n_docs": len(ds),
                           "mean_distinct_clean_core6": q(np.mean([doc_distinct[d] for d in ds])),
                           "cat4_doc_attribution_mean": q(np.mean(vals["cat4"])) if vals["cat4"] else None,
                           "core6_doc_attribution_mean": q(np.mean(vals["core6"])) if vals["core6"] else None}
    # wrong pairs contributed by query doc repeat bin (core6)
    fp_core6 = contracts["core6"]["id_free"]["false_pairs_detail"]
    fp_by_bin = {bname: 0 for bname in bins}
    for f in fp_core6:
        d = f["qdoc"]
        for bname, ds in bins.items():
            if d in ds:
                fp_by_bin[bname] += 1

    # ---- anatomy of the 40 core6 false pairs ------------------------------- #
    units = defaultdict(list)
    for f in fp_core6:
        units[(f["cond"], f["qdoc"])].append(f)
    anatomy = []
    for (cond, qd), fs in sorted(units.items()):
        recs = [contract_digest(can[(cond, s)], CORE6) for s in sents_of[qd] if (cond, s) in can]
        cnt = Counter(recs)
        top_dig, top_n = cnt.most_common(1)[0]
        # describe the top record's non-null fields (compact)
        top_fields = None
        for s in sents_of[qd]:
            if (cond, s) in can and contract_digest(can[(cond, s)], CORE6) == top_dig:
                top_fields = {f: can[(cond, s)].get(f) for f in CORE6}
                break
        anatomy.append({
            "cond": cond, "qdoc": qd, "title": titles.get(qd),
            "n_false_rdocs": len(fs), "max_matched": max(f["matched"] for f in fs),
            "sentences_present": len(recs), "distinct_translated_core6": len(cnt),
            "top_record_share": q(top_n / len(recs)) if recs else None,
            "top_record": top_fields,
            "clean_distinct_core6": doc_distinct[qd],
            "translated_sentence_tpr": q(sum(1 for s in sents_of[qd] if (cond, s) in can
                                             and hit_t("core6", cond, s)) / max(1, len(recs))),
        })

    # ---- sentence length & document length bins ---------------------------- #
    words = {s: len(text_of[s].split()) for s in sids}
    sent_rows = []
    for cond in TRANS_W:
        for s in present(cond):
            sent_rows.append((words[s], int(hit_t("cat4", cond, s)), int(hit_t("core6", cond, s))))
    arr = np.array(sent_rows, dtype=float)
    w = arr[:, 0]
    order = np.argsort(w)
    chunks = np.array_split(order, 4)
    len_bins = []
    for i, ch in enumerate(chunks):
        len_bins.append({"bin": i + 1, "word_range": [int(w[ch].min()), int(w[ch].max())],
                         "n": len(ch),
                         "cat4_sentence_tpr": q(arr[ch, 1].mean()),
                         "core6_sentence_tpr": q(arr[ch, 2].mean())})
    # rank correlation (Spearman) sentence length vs hit
    def spearman(x, y):
        rx = np.argsort(np.argsort(x)).astype(float)
        ry = np.argsort(np.argsort(y)).astype(float)
        return float(np.corrcoef(rx, ry)[0, 1])
    len_corr = {"cat4_spearman": q(spearman(w, arr[:, 1]), 4),
                "core6_spearman": q(spearman(w, arr[:, 2]), 4)}
    # document length bins on translated cat4 doc attribution
    doc_words = {d: sum(words[s] for s in sents_of[d]) for d in doc_ids}
    dw = sorted(doc_ids, key=lambda d: doc_words[d])
    dl_bins = []
    for i, ch in enumerate(np.array_split(np.array(dw), 4)):
        vals = [doc_rows[d]["cat4_translated_doc_attribution"] for d in ch
                if doc_rows[d]["cat4_translated_doc_attribution"] is not None]
        cvals = [doc_rows[d]["core6_translated_doc_attribution"] for d in ch
                 if doc_rows[d]["core6_translated_doc_attribution"] is not None]
        dl_bins.append({"bin": i + 1, "n_docs": len(ch),
                        "word_range": [int(min(doc_words[d] for d in ch)), int(max(doc_words[d] for d in ch))],
                        "cat4_doc_attribution_mean": q(np.mean(vals)) if vals else None,
                        "core6_doc_attribution_mean": q(np.mean(cvals)) if cvals else None})

    # ---- verification against committed numbers ---------------------------- #
    committed = json.loads((RESULTS / "realdoc_2b" / "realdoc_2b.json").read_text(encoding="utf-8"))[
        "primary_exclude"]
    lad = committed["ladder_X1"]
    ver = {
        "cat4_translated_sentence_tpr_committed": {
            "computed": contracts["cat4"]["translated_pooled"]["sentence_tpr"]["rate"],
            "committed": lad["cat4"]["translated_pooled"]["sentence_tpr"]["rate"]},
        "cat4_translated_doc_committed": {
            "computed": contracts["cat4"]["translated_pooled"]["doc_attribution"]["rate"],
            "committed": lad["cat4"]["translated_pooled"]["doc_attribution"]["rate"]},
        "core6_translated_doc_committed": {
            "computed": contracts["core6"]["translated_pooled"]["doc_attribution"]["rate"],
            "committed": lad["core6"]["translated_pooled"]["doc_attribution"]["rate"]},
        "core6_false_pairs_committed_40": {
            "computed": contracts["core6"]["id_free"]["false_pairs"],
            "committed": committed["doc_null"]["core6"]["six_condition"]["doc_null_distinct_rule"]["false_pairs"]},
        "cat4_false_pairs_committed_57306": {
            "computed": contracts["cat4"]["id_free"]["false_pairs"],
            "committed": committed["doc_null"]["cat4"]["six_condition"]["doc_null_distinct_rule"]["false_pairs"]},
    }
    for k, v in ver.items():
        v["matches"] = bool(v["computed"] == v["committed"])

    return {
        "n_docs": len(doc_ids), "n_sentences": len(sids), "conditions": CONDS_W,
        "per_field_clean": field_clean, "per_field_para": field_para, "per_field_translated": field_trans,
        "field_class_recovery": {
            "clean": class_recovery({f: field_clean[f] for f in FIELDS9}),
            "para": class_recovery({f: field_para[f] for f in FIELDS9}),
            "translated": class_recovery({f: field_trans[f] for f in FIELDS9}),
        },
        "contracts": {k: {"fields": v["fields"],
                          "sentence_tpr_clean": v["per_condition"]["clean"]["sentence_tpr"],
                          "sentence_tpr_para": v["per_condition"]["para"]["sentence_tpr"],
                          "translated_pooled": v["translated_pooled"],
                          "translated_by_condition": {c: v["per_condition"][c]["sentence_tpr"] for c in TRANS_W},
                          "translated_doc_by_condition": {c: v["per_condition"][c]["doc_attribution"] for c in TRANS_W},
                          "extraction_ceiling_iid_doc": v["extraction_ceiling_iid_doc"],
                          "observed_doc_rate": v["observed_doc_rate"],
                          "doc_gap_to_ceiling": v["doc_gap_to_ceiling"],
                          "id_free_pairs": v["id_free"]["pairs"],
                          "id_free_false_pairs": v["id_free"]["false_pairs"],
                          "id_free_rate": v["id_free"]["rate"]}
                      for k, v in contracts.items()},
        "field_rescue_translated": rescue_out,
        "repetition": {"doc_distinct_clean_core6_summary": {
            "mean": q(np.mean(list(doc_distinct.values()))),
            "min": min(doc_distinct.values()), "max": max(doc_distinct.values()),
            "docs_repeat": int(sum(1 for d in doc_ids if doc_distinct[d] < 10))},
            "bins": rep_bins, "core6_false_pairs_by_query_bin": fp_by_bin},
        "false_pair_anatomy_core6": {"n_query_units": len(anatomy), "units": anatomy},
        "sentence_length_bins": len_bins, "sentence_length_correlation": len_corr,
        "document_length_bins": dl_bins,
        "verification": ver,
    }


# =========================================================================== #
# 3. Open domain (open_domain) -- X1 gemini-3.1-flash-lite
# =========================================================================== #
def open_domain_section() -> dict:
    base = RESULTS / "open_domain"
    docs = read_jsonl(base / "01_documents.jsonl")
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}
    doc_of = {r["sent_id"]: r["doc_id"] for r in docs}
    text_of = {r["sent_id"]: r["text"] for r in docs}
    doc_ids = sorted(set(doc_of.values()))
    sents_of = defaultdict(list)
    for r in docs:
        sents_of[r["doc_id"]].append(r["sent_id"])
    for d in sents_of:
        sents_of[d].sort(key=lambda x: int(x.rsplit("-s", 1)[1]))
    pred = {}
    for r in read_jsonl(base / "05_extractions.jsonl"):
        if r["extractor"] != "X1":
            continue
        pred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    sids = [r["sent_id"] for r in docs]
    conds = [c for c in OPEN_CONDS if any((c, s) in pred for s in sids)]
    trans = [c for c in conds if c.startswith("t1_")]

    def hit(fields, cond, s):
        p = pred[(cond, s)]
        return all(p.get(f) == gold[s].get(f) for f in fields)

    # field recovery pooled over non-edit conditions
    per_field = {}
    for f in FIELDS9:
        by = {}
        h = n = 0
        for cond in conds:
            ps = [s for s in sids if (cond, s) in pred]
            hh = sum(1 for s in ps if pred[(cond, s)].get(f) == gold[s].get(f))
            by[cond] = ci(hh, len(ps))
            h += hh
            n += len(ps)
        per_field[f] = {**ci(h, n), "by_condition": by}

    contracts = {}
    for cname in ["cat4", "cat6", "core6", "robust7", "full9"]:
        fields = CONTRACT_SETS[cname]
        per_cond = {}
        for cond in conds:
            ps = [s for s in sids if (cond, s) in pred]
            m = {s: int(hit(fields, cond, s)) for s in ps}
            docs_present = [d for d in doc_ids if any(s in m for s in sents_of[d])]
            docs_ok = sum(1 for d in docs_present
                          if sum(m.get(s, 0) for s in sents_of[d]) >= 5)
            per_cond[cond] = {"sentence_tpr": ci(sum(m.values()), len(ps)),
                              "doc_attribution": ci(docs_ok, len(docs_present))}
        # pooled over text conditions and over translated conditions
        def pooled(cs):
            h = n = dok = dp = 0
            for cond in cs:
                ps = [s for s in sids if (cond, s) in pred]
                m = {s: int(hit(fields, cond, s)) for s in ps}
                h += sum(m.values())
                n += len(ps)
                docs_present = [d for d in doc_ids if any(s in m for s in sents_of[d])]
                dok += sum(1 for d in docs_present if sum(m.get(s, 0) for s in sents_of[d]) >= 5)
                dp += len(docs_present)
            return {"sentence_tpr": ci(h, n), "doc_attribution": ci(dok, dp)}
        contracts[cname] = {"fields": fields, "by_condition": per_cond,
                            "pooled_text": pooled(conds), "pooled_translated": pooled(trans),
                            "clean_doc_attribution": per_cond.get("clean", {}).get("doc_attribution"),
                            "para_doc_attribution": per_cond.get("para", {}).get("doc_attribution")}

    # field rescue on core6 across pooled text conditions
    def rescue(fields):
        units = [(cond, s) for cond in conds for s in sids if (cond, s) in pred]
        def score(sub):
            m = {u: int(all(pred[u].get(f) == gold[u[1]].get(f) for f in sub)) for u in units}
            tpr = sum(m.values()) / len(units)
            dok = dp = 0
            for cond in conds:
                docs_present = [d for d in doc_ids if any((cond, s) in m for s in sents_of[d])]
                dp += len(docs_present)
                dok += sum(1 for d in docs_present
                           if sum(m.get((cond, s), 0) for s in sents_of[d]) >= 5)
            return tpr, dok / dp
        bt, bd = score(fields)
        out = {"base_sentence_tpr": q(bt), "base_doc_attribution": q(bd)}
        for f in fields:
            others = [x for x in fields if x != f]
            t, d = score(others)
            out[f] = {"sentence_tpr_gain": q(t - bt), "doc_attribution_gain": q(d - bd)}
        return out
    rescue_out = {"cat4": rescue(CAT4), "core6": rescue(CORE6)}

    # id-free document null (>=5/10 sentence rule) per contract
    def doc_null(fields):
        gd = {s: contract_digest(gold[s], fields) for s in sids}
        dig_docs = defaultdict(set)
        for d in doc_ids:
            for s in sents_of[d]:
                dig_docs[gd[s]].add(d)
        pair = defaultdict(int)
        for cond in conds:
            for s in sids:
                if (cond, s) not in pred:
                    continue
                qd = doc_of[s]
                qd_dig = contract_digest(pred[(cond, s)], fields)
                for rd in dig_docs.get(qd_dig, ()):
                    if rd != qd:
                        pair[(cond, qd, rd)] += 1
        pairs = fp = 0
        for cond in conds:
            for qd in doc_ids:
                for rd in doc_ids:
                    if rd == qd:
                        continue
                    pairs += 1
                    if pair.get((cond, qd, rd), 0) >= 5:
                        fp += 1
        return {"pairs": pairs, "false_pairs": fp}

    dn = {c: doc_null(CONTRACT_SETS[c]) for c in ("cat4", "cat6", "core6", "robust7", "full9")}

    # sentence length bins
    words = {s: len(text_of[s].split()) for s in sids}
    rows = []
    for cond in conds:
        for s in sids:
            if (cond, s) in pred:
                rows.append((words[s], int(hit(CAT4, cond, s)), int(hit(CORE6, cond, s))))
    arr = np.array(rows, dtype=float)
    chunks = np.array_split(np.argsort(arr[:, 0]), 4)
    len_bins = [{"bin": i + 1, "word_range": [int(arr[ch, 0].min()), int(arr[ch, 0].max())],
                 "n": len(ch), "cat4_sentence_tpr": q(arr[ch, 1].mean()),
                 "core6_sentence_tpr": q(arr[ch, 2].mean())} for i, ch in enumerate(chunks)]
    doc_words = {d: sum(words[s] for s in sents_of[d]) for d in doc_ids}
    dl = []
    for i, ch in enumerate(np.array_split(np.array(sorted(doc_ids, key=lambda d: doc_words[d])), 3)):
        dl.append({"bin": i + 1, "n_docs": len(ch),
                   "word_range": [int(min(doc_words[d] for d in ch)), int(max(doc_words[d] for d in ch))]})

    committed = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))
    ver = {
        "cat4_clean_sentence_tpr": {"computed": contracts["cat4"]["by_condition"]["clean"]["sentence_tpr"]["rate"],
                                    "committed": committed["by_condition"]["X1"]["cat4"]["clean"]["rate"][0]},
        "cat4_clean_doc": {"computed": contracts["cat4"]["by_condition"]["clean"]["doc_attribution"]["rate"],
                           "committed": committed["by_condition"]["X1"]["cat4"]["clean"]["doc_attribution"][0]},
        "core6_para_sentence_tpr": {"computed": contracts["core6"]["by_condition"]["para"]["sentence_tpr"]["rate"],
                                    "committed": committed["by_condition"]["X1"]["core6"]["para"]["rate"][0]},
        "cat4_idfree_0_of_792": {"computed": dn["cat4"]["false_pairs"], "committed": 0},
    }
    for v in ver.values():
        v["matches"] = bool(abs(v["computed"] - v["committed"]) < 1e-5)
    return {"n_docs": len(doc_ids), "n_sentences": len(sids), "conditions": conds,
            "per_field": per_field, "field_class_recovery": class_recovery(per_field),
            "contracts": contracts, "field_rescue": rescue_out,
            "id_free_doc_null": dn, "sentence_length_bins": len_bins,
            "document_length_bins": dl, "verification": ver}


# =========================================================================== #
# 4. Neural frontend Qwen3-0.6B on all 4,800 template translations
# =========================================================================== #
def neural_section() -> dict:
    base = RESULTS / "neural_closed_qwen3_06b"
    recs = json.loads((base / "extractions.json").read_text(encoding="utf-8"))
    conds = ["rt", "ko", "hi", "zh", "ar", "de"]

    def match(a, b):
        if a is None or b is None:
            return a == b
        return str(a).strip().lower() == str(b).strip().lower()

    # canonicalize once
    for r in recs:
        r["_p"] = normalize_fields(r["pred"])
        r["_g"] = normalize_fields(r["gold"])
    n = len(recs)
    per_field = {}
    for f in FIELDS9:
        by = {}
        tot = 0
        for c in conds:
            rs = [r for r in recs if r["condition"] == c]
            k = sum(match(r["_p"][f], r["_g"][f]) for r in rs)
            by[c] = ci(k, len(rs))
            tot += k
        per_field[f] = {**ci(tot, n), "by_condition": by}

    def hit(r, fields):
        return all(match(r["_p"][f], r["_g"][f]) for f in fields)

    contracts = {}
    for cname in ["cat4", "cat6", "core6", "robust7", "full9"]:
        fields = CONTRACT_SETS[cname]
        by_cond = {}
        tot_k = 0
        doc_k = 0
        for c in conds:
            rs = [r for r in recs if r["condition"] == c]
            k = sum(hit(r, fields) for r in rs)
            by_cond[c] = ci(k, len(rs))
            tot_k += k
            # document attribution >= 8/16 (committed rule) per doc-condition
            units = defaultdict(list)
            for r in rs:
                units[r["doc_id"]].append(hit(r, fields))
            dok = sum(1 for v in units.values() if len(v) == 16 and sum(v) >= 8)
            doc_k += dok
            by_cond[c]["doc_attribution"] = ci(dok, len([v for v in units.values() if len(v) == 16]))
        contracts[cname] = {"fields": fields, "sentence_tpr_pooled": ci(tot_k, n),
                            "doc_attribution_pooled": ci(doc_k, 300), "by_condition": by_cond}

    # field rescue for cat4 (sentence TPR + doc attribution)
    def rescue(fields):
        def score(sub):
            hits = {i: int(hit(r, sub)) for i, r in enumerate(recs)}
            tpr = sum(hits.values()) / n
            units = defaultdict(list)
            for i, r in enumerate(recs):
                units[(r["doc_id"], r["condition"])].append(hits[i])
            dok = sum(1 for v in units.values() if len(v) == 16 and sum(v) >= 8)
            return tpr, dok / 300
        bt, bd = score(fields)
        out = {"base_sentence_tpr": q(bt), "base_doc_attribution": q(bd)}
        for f in fields:
            others = [x for x in fields if x != f]
            # field rescue: field f counted as matching
            hits = {}
            for i, r in enumerate(recs):
                hits[i] = int(all((True if x == f else match(r["_p"][x], r["_g"][x])) for x in fields))
            tpr = sum(hits.values()) / n
            units = defaultdict(list)
            for i, r in enumerate(recs):
                units[(r["doc_id"], r["condition"])].append(hits[i])
            dok = sum(1 for v in units.values() if len(v) == 16 and sum(v) >= 8)
            out[f] = {"sentence_tpr_gain": q(tpr - bt), "doc_attribution_gain": q(dok / 300 - bd)}
        return out

    rescue_out = {"cat4": rescue(CAT4), "core6": rescue(CORE6)}

    # cross-document collision (id-free wrong-document pairs) for cat4 & core6
    def idfree(fields, frac):
        k = int(math.ceil(frac * 16 - 1e-9))
        gold_dig = defaultdict(set)
        for r in recs:
            gold_dig[contract_digest({f: r["_g"][f] for f in fields}, fields)].add(r["doc_id"])
        pair = defaultdict(int)
        docs = sorted({r["doc_id"] for r in recs})
        for r in recs:
            qd = r["doc_id"]
            dg = contract_digest({f: r["_p"][f] for f in fields}, fields)
            for rd in gold_dig.get(dg, ()):
                if rd != qd:
                    pair[(r["condition"], qd, rd)] += 1
        pairs = fp = 0
        for c in conds:
            for qd in docs:
                for rd in docs:
                    if rd == qd:
                        continue
                    pairs += 1
                    if pair.get((c, qd, rd), 0) >= k:
                        fp += 1
        return {"threshold_of_16": k, "pairs": pairs, "false_pairs": fp,
                "rate": q(fp / pairs) if pairs else None}

    # polarity / attribution confusion summary (cat4 fields)
    conf = {}
    for f in ["polarity", "time_dir", "attribution"]:
        cm = Counter((str(r["_g"][f]), str(r["_p"][f])) for r in recs)
        conf[f] = {"top_pairs_gold_pred": [[g, p, c] for (g, p), c in cm.most_common(8)]}

    committed = json.loads((base / "results.json").read_text(encoding="utf-8"))
    ver = {
        "cat4_sentence_k_committed_897": {"computed": contracts["cat4"]["sentence_tpr_pooled"]["k"],
                                          "committed": committed["sentence"]["authentication"]["cat4"]["k"]},
        "cat4_doc_k_committed_6": {"computed": contracts["cat4"]["doc_attribution_pooled"]["k"],
                                   "committed": committed["document"]["attribution"]["cat4"]["k"]},
        "field_polarity_committed_3434": {"computed": per_field["polarity"]["k"],
                                          "committed": committed["sentence"]["field_recovery"]["polarity"]["k"]},
        "field_agent_committed_177": {"computed": per_field["agent"]["k"],
                                      "committed": committed["sentence"]["field_recovery"]["agent"]["k"]},
    }
    for v in ver.values():
        v["matches"] = bool(v["computed"] == v["committed"])
    return {"model": "Qwen3-0.6B (local, GGUF Q4_K_M)", "n_records": n, "conditions": conds,
            "per_field": per_field, "field_class_recovery": class_recovery(per_field),
            "contracts": contracts, "field_rescue": rescue_out,
            "id_free_template_pairs": {"cat4@8/16": idfree(CAT4, 0.5), "core6@8/16": idfree(CORE6, 0.5)},
            "confusions": conf, "verification": ver}


def render_md(res: dict) -> str:
    L = ["# Failure-mechanism decomposition across the four committed corpora (offline)", ""]
    L.append("All numbers recomputed from committed files (`realmt_b2`, `realdoc_2b`, `open_domain`, "
             "`neural_closed_qwen3_06b`); no model call, no new data.")
    L += ["", "## 0. Extraction vs collision bottleneck summary", "", "```json",
          json.dumps(res["bottleneck_summary"], indent=1, ensure_ascii=False), "```"]
    for key, title in (("template", "1. Template (realmt_b2, Stage-2 lexicon)"),
                       ("wikipedia", "2. Wikipedia (realdoc_2b, X1' Qwen2.5-3B)"),
                       ("open_domain", "3. Open domain (X1 gemini-3.1-flash-lite)"),
                       ("neural", "4. Neural frontend (Qwen3-0.6B, 4,800 translations)")):
        L += ["", f"## {title}", "", "```json", json.dumps(res[key], indent=1, ensure_ascii=False), "```"]
    return "\n".join(L) + "\n"


def bottleneck_summary(res: dict) -> dict:
    rows = []
    # template
    for cname, c in res["template"]["contracts"].items():
        rows.append({
            "corpus": "template", "contract": cname,
            "sentence_tpr": c["sentence_tpr_pooled"],
            "doc_attribution_id_addressed": c["doc_attribution_pooled"],
            "extraction_ceiling_iid": c["extraction_ceiling_iid_doc"],
            "gap_to_ceiling": c["doc_gap_to_ceiling"],
            "id_free_false_pair_rate": c["id_free_false_rate_sentence_rule"],
            "id_free_false_pair_rate_distinct": c["id_free_false_rate_distinct_rule"],
        })
    # wikipedia
    for cname in ("cat4", "cat6", "core6", "robust7", "full9"):
        c = res["wikipedia"]["contracts"][cname]
        rows.append({
            "corpus": "wikipedia_translated", "contract": cname,
            "sentence_tpr": c["translated_pooled"]["sentence_tpr"]["rate"],
            "doc_attribution_id_addressed": c["translated_pooled"]["doc_attribution"]["rate"],
            "extraction_ceiling_iid": c["extraction_ceiling_iid_doc"],
            "gap_to_ceiling": c["doc_gap_to_ceiling"],
            "id_free_false_pair_rate": c["id_free_rate"],
        })
    # open domain (pooled text)
    for cname in ("cat4", "cat6", "core6", "robust7", "full9"):
        c = res["open_domain"]["contracts"][cname]
        rows.append({
            "corpus": "open_domain_pooled_text", "contract": cname,
            "sentence_tpr": c["pooled_text"]["sentence_tpr"]["rate"],
            "doc_attribution_id_addressed": c["pooled_text"]["doc_attribution"]["rate"],
            "id_free_false_pair_rate": res["open_domain"]["id_free_doc_null"][cname]["false_pairs"],
        })
    # neural
    for cname in ("cat4", "cat6", "core6", "robust7", "full9"):
        c = res["neural"]["contracts"][cname]
        rows.append({
            "corpus": "neural_qwen3_0.6b", "contract": cname,
            "sentence_tpr": c["sentence_tpr_pooled"]["rate"],
            "doc_attribution_id_addressed": c["doc_attribution_pooled"]["rate"],
        })
    # label
    for r in rows:
        doc = r.get("doc_attribution_id_addressed")
        fp = r.get("id_free_false_pair_rate")
        if doc is not None and doc < 0.5:
            verdict = "extraction-bound (id-addressed doc attribution < 0.5)"
        elif fp is not None and fp > 0.01:
            verdict = "collision-bound id-free (false-pair rate > 1%); extraction high"
        elif fp is not None:
            verdict = "neither: extraction high and id-free false rate <= 1%"
        else:
            verdict = "extraction-bound" if (doc is not None and doc < 0.5) else "extraction high; id-free not measured"
        r["verdict"] = verdict
    return {"rows": rows}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "failure_decomposition"))
    args = ap.parse_args()
    res = {
        "protocol": {
            "date": "2027-01-02", "post_hoc": True,
            "note": ("Failure-mechanism decomposition of committed extraction outputs across the four "
                     "corpora; no model call, no new data. Field rescue replaces one field's prediction "
                     "with the gold value and recomputes sentence TPR and document attribution."),
        },
        "template": template_section(X.State()),
        "wikipedia": wiki_section(),
        "open_domain": open_domain_section(),
        "neural": neural_section(),
    }
    res["bottleneck_summary"] = bottleneck_summary(res)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    jp = out.with_suffix(".json")
    jp.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    jp.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    print("wrote", jp, jp.with_suffix(".md"))
    # echo verification flags
    for sec in ("template", "wikipedia", "open_domain", "neural"):
        ver = res[sec].get("verification", {})
        bad = [k for k, v in ver.items() if isinstance(v, dict) and v.get("matches") is False]
        print(sec, "verification checks:", len(ver), "mismatches:", bad)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
