#!/usr/bin/env python3
"""Dependence-aware null, one-bit loss budget, closed-tier decomposition and
kappa decomposition, recomputed from committed data only (no model, no API).

Motivation (review W1/W2/W4 and Q1/Q2/Q4):

  A. Closed-domain closed-tier re-scoring.  The 4,800 NLLB translations are
     re-scored with the closed categorical contracts cat4/cat6 (fields whose
     lexicon is small and closed-class) next to core6/robust7/full9, so the
     part of the headline carried by open-class entity fields (agent,
     predicate, patient) can be separated from the part carried by closed
     categoricals.  Same extractions, same ledger rule, no new measurement.

  B. One-bit loss budget.  L(C) = -log2(mean sentence TPR) is computed for
     every contract in the closed domain (Step A) and the open-domain
     benchmark (cached extractions); the per-field loss sum
     L_f = -log2(r_f) is split into closed categorical fields and open lexeme
     fields.  Corollary 1 of the paper predicts that the majority rule
     survives only while L < 1 bit.

  C. Dependence audit and correlated null.  Within-document repetition is
     measured on both committed gold corpora; a block model with block size
     s (a contract value repeated s times inside a query document, ledger
     documents i.i.d.) gives the per-pair false-attribution probability under
     violation of the i.i.d.-sentence assumption (A1).  A document-cluster
     bootstrap (300 condition x document clusters) gives a dependence-aware
     interval for the measured sentence FPR of App. W.

  D. Agreement decomposition.  The 50-sentence A1 LLM-assistant sheet is
     tabulated against the automatic contract matches (confusion counts,
     kappa, one-sided disagreements) to explain why kappa <= 0.10.

Usage:
    python3 scripts/eval_dependence_and_budget.py \
        --out ../paper/results/dependence_budget
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "code" / "scripts"))

from truthprint.challenge import ext_invariants, sample_fact  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS, contract_digest  # noqa: E402

RESULTS = ROOT / "paper" / "results"
DIGITS = 12
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
CLOSED_FIELDS = ["polarity", "quantity", "time_dir", "modality", "attribution", "causation"]
OPEN_FIELDS = ["agent", "patient", "predicate"]
CONTRACTS_EXT = {"cat4": CAT4, "cat6": CAT6, **CONTRACTS}
CONDITIONS = ("rt", "ko", "hi", "zh", "ar", "de")
_LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
N_FACTS, SEED, N_SENT, THRESHOLD = 800, 7, 16, 8
BOOT = 2000
MC_PAIRS = 1_000_000


def q(x: float) -> float:
    return round(float(x), DIGITS)


def load_e2e_module():
    path = ROOT / "code" / "scripts" / "eval_e2e_fpr_calibration.py"
    spec = importlib.util.spec_from_file_location("e2e_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def binom_tail(p: float, n: int, need: int) -> float:
    return sum(math.comb(n, k) * p ** k * (1.0 - p) ** (n - k) for k in range(need, n + 1))


# --------------------------------------------------------------------------- #
# A. closed-domain closed-tier re-scoring
# --------------------------------------------------------------------------- #
def closed_tier(folder: Path, facts: list[dict]) -> dict:
    ok, docs = {}, {}
    src: dict[str, dict] = {}
    for line in (folder / "01_source_items.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        docs[row["doc_id"]] = []
        for f in row["facts"]:
            src[f["sent_id"]] = f
            docs[row["doc_id"]].append(f["sent_id"])
    ok = defaultdict(dict)
    for line in (folder / "02_transformations.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        t = json.loads(line)
        tag = t["transform_id"].rsplit("-", 1)[1]
        lang = _LANG.get(tag)
        sid = t["sent_id"]
        if lang is None or sid not in src:
            continue
        got = extract_invariants(t.get("output_text", ""), lang)
        ok[tag][sid] = {f: got[f] == src[sid][f] for f in FIELDS}

    out = {"contracts": {}, "field_rates": {}}
    # pooled field rates across the 4,800 translations
    for f in FIELDS:
        h = n = 0
        for cond in CONDITIONS:
            for d in ok[cond].values():
                h += int(d[f]); n += 1
        out["field_rates"][f] = {"rate": q(h / n), "n": n,
                                 "loss_bits_per_field": q(-math.log2(h / n))}

    for name, fs in CONTRACTS_EXT.items():
        fs = [f for f in FIELDS if f in fs]
        per = {}
        for cond in CONDITIONS:
            flags = {sid: all(d[f] for f in fs) for sid, d in ok[cond].items()}
            hits = sum(flags.values()); n = len(flags)
            ks = [sum(1 for sid in docs[d] if flags.get(sid)) for d in sorted(docs)]
            attr = sum(1 for k in ks if k >= THRESHOLD) / len(ks)
            # per-field loss sum in this condition (closed vs open)
            fr = {}
            for f in FIELDS:
                r = sum(int(d[f]) for d in ok[cond].values()) / len(ok[cond])
                fr[f] = r
            l_closed = sum(-math.log2(fr[f]) for f in CLOSED_FIELDS if f in fs)
            l_open = sum(-math.log2(fr[f]) for f in OPEN_FIELDS if f in fs)
            per[cond] = {"sentence_tpr": q(hits / n), "n": n,
                         "document_attribution": q(attr), "n_doc": len(ks),
                         "loss_closed_bits": q(l_closed), "loss_open_bits": q(l_open)}
        tprs = [per[c]["sentence_tpr"] for c in CONDITIONS]
        mean_s = sum(tprs) / len(tprs)
        docs_a = [per[c]["document_attribution"] for c in CONDITIONS]
        digs = [contract_digest(f, fs).hex() for f in facts]
        cnt = Counter(digs); nf = len(digs)
        f_floor = sum(v * (v - 1) for v in cnt.values()) / (nf * (nf - 1))
        probs = [v / nf for v in cnt.values()]
        h2 = -math.log2(sum(p * p for p in probs))
        out["contracts"][name] = {
            "fields": fs,
            "per_condition": per,
            "mean_sentence_tpr": q(mean_s),
            "min_document_attribution": q(min(docs_a)),
            "max_document_attribution": q(max(docs_a)),
            "loss_bits": q(-math.log2(mean_s)),
            "within_budget": bool(mean_s > 0.5),
            "predicted_tail_from_mean_s": q(binom_tail(mean_s, N_SENT, THRESHOLD)),
            "collision_floor": q(f_floor),
            "collision_entropy_bits": q(h2),
            "distinct_values": len(cnt),
        }
    return out


# --------------------------------------------------------------------------- #
# B. open-domain loss budget
# --------------------------------------------------------------------------- #
def open_budget() -> dict:
    od = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))
    bc = od["by_condition"]["X1"]
    out = {"contracts": {}, "per_field": {}}
    for name in ("cat4", "cat6", "core6", "robust7", "full9"):
        conds = bc[name]
        clean = conds["clean"]["rate"][0]
        para = conds["para"]["rate"][0]
        trans_conds = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
        trans = sum(conds[c]["rate"][0] for c in trans_conds) / 4
        doc_trans = sum(conds[c]["doc_attribution"][0] for c in trans_conds) / 4
        doc_clean = conds["clean"]["doc_attribution"][0]
        doc_para = conds["para"]["doc_attribution"][0]
        out["contracts"][name] = {
            "clean_tpr": q(clean), "para_tpr": q(para), "trans_tpr": q(trans),
            "clean_doc": q(doc_clean), "para_doc": q(doc_para), "trans_doc": q(doc_trans),
            "loss_clean": q(-math.log2(clean)) if clean > 0 else None,
            "loss_para": q(-math.log2(para)) if para > 0 else None,
            "loss_trans": q(-math.log2(trans)) if trans > 0 else None,
            "within_budget_clean": bool(clean > 0.5),
            "within_budget_para": bool(para > 0.5),
            "within_budget_trans": bool(trans > 0.5),
        }
    # per-field rates by condition from cached extractions (extractor X1)
    docs = read_jsonl(RESULTS / "open_domain" / "01_documents.jsonl")
    gold = {r["sent_id"]: r["gold"] for r in docs}
    ex = [r for r in read_jsonl(RESULTS / "open_domain" / "05_extractions.jsonl")
          if r["extractor"] == "X1"]
    by = defaultdict(lambda: defaultdict(list))
    for r in ex:
        cond = r["condition"]
        g = gold[r["sent_id"]]
        for f in FIELDS:
            by[cond][f].append(r["pred"].get(f) == g.get(f))
    trans_conds = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
    for f in FIELDS:
        r_clean = float(np.mean(by["clean"][f]))
        r_para = float(np.mean(by["para"][f]))
        r_trans = float(np.mean([np.mean(by[c][f]) for c in trans_conds]))
        out["per_field"][f] = {
            "clean": q(r_clean), "para": q(r_para), "trans": q(r_trans),
            "loss_trans": q(-math.log2(r_trans)) if r_trans > 0 else None,
            "loss_para": q(-math.log2(r_para)) if r_para > 0 else None,
        }
    out["loss_split_trans"] = {
        "closed": q(sum(-math.log2(out["per_field"][f]["trans"]) for f in CLOSED_FIELDS)),
        "open": q(sum(-math.log2(out["per_field"][f]["trans"]) for f in OPEN_FIELDS)),
    }
    out["loss_split_para"] = {
        "closed": q(sum(-math.log2(out["per_field"][f]["para"]) for f in CLOSED_FIELDS)),
        "open": q(sum(-math.log2(out["per_field"][f]["para"]) for f in OPEN_FIELDS)),
    }
    return out


# --------------------------------------------------------------------------- #
# C. dependence audit, correlated null, cluster bootstrap
# --------------------------------------------------------------------------- #
def dependence_audit(folder: Path, facts: list[dict]) -> dict:
    out: dict = {}
    # within-document repetition in committed gold corpora
    src = read_jsonl(folder / "01_source_items.jsonl")
    core = CONTRACTS["core6"]
    rep = []
    for row in src:
        vals = [tuple(f[k] for k in core) for f in row["facts"]]
        c = Counter(vals)
        rep.append({"distinct_core6": len(c),
                    "repeated_sentences": sum(1 for v in vals if c[v] > 1),
                    "n": len(vals),
                    "distinct_agent": len({f["agent"] for f in row["facts"]}),
                    "distinct_predicate": len({f["predicate"] for f in row["facts"]})})
    out["closed_gold_within_doc"] = {
        "n_docs": len(rep),
        "distinct_core6_min": min(r["distinct_core6"] for r in rep),
        "distinct_core6_max": max(r["distinct_core6"] for r in rep),
        "distinct_core6_mean": q(np.mean([r["distinct_core6"] for r in rep])),
        "repeated_sentence_share": q(sum(r["repeated_sentences"] for r in rep) /
                                     sum(r["n"] for r in rep)),
        "distinct_agent_mean_of_16": q(np.mean([r["distinct_agent"] for r in rep])),
        "distinct_predicate": sorted({r["distinct_predicate"] for r in rep}),
    }
    docs = read_jsonl(RESULTS / "open_domain" / "01_documents.jsonl")
    by_doc = defaultdict(list)
    for r in docs:
        by_doc[r["doc_id"]].append(r["gold"])
    rep2 = []
    for d, gs in sorted(by_doc.items()):
        vals = [tuple(g[k] for k in core) for g in gs]
        c = Counter(vals)
        ag = [g["agent"] for g in gs]
        ca = Counter(ag)
        rep2.append({"distinct_core6": len(c),
                     "repeated_sentences": sum(1 for v in vals if c[v] > 1),
                     "n": len(vals),
                     "distinct_agent": len(ca),
                     "repeated_agent_sentences": sum(1 for v in ag if ca[v] > 1)})
    out["open_gold_within_doc"] = {
        "n_docs": len(rep2),
        "distinct_core6_min": min(r["distinct_core6"] for r in rep2),
        "distinct_core6_max": max(r["distinct_core6"] for r in rep2),
        "distinct_core6_mean": q(np.mean([r["distinct_core6"] for r in rep2])),
        "repeated_sentence_share": q(sum(r["repeated_sentences"] for r in rep2) /
                                     sum(r["n"] for r in rep2)),
        "distinct_agent_mean_of_10": q(np.mean([r["distinct_agent"] for r in rep2])),
        "repeated_agent_sentence_share": q(sum(r["repeated_agent_sentences"] for r in rep2) /
                                           sum(r["n"] for r in rep2)),
    }

    # empirical core6 distribution over the 800 sampled facts (same seed as floor)
    digs = [contract_digest(f, core).hex() for f in facts]
    cnt = Counter(digs)
    nf = len(digs)
    values = list(cnt)
    probs = np.array([cnt[v] / nf for v in values])
    f_floor = float(sum(v * (v - 1) for v in cnt.values()) / (nf * (nf - 1)))
    out["core6_floor"] = q(f_floor)
    q_iid = 1 - (1 - f_floor) ** N_SENT
    out["iid_model"] = {
        "q_per_sentence": q(q_iid),
        "pair_false_attribution_predicted": q(binom_tail(q_iid, N_SENT, THRESHOLD)),
        "measured_over_3e7_pairs": q(5.1e-6),
    }

    # correlated-null model under the uniform-contract distribution (the
    # generator draws core6 almost uniformly: 191 of 192 values observed over
    # 800 facts, measured collision 5.15e-3 vs uniform 5.21e-3).  Exact
    # occupancy enumeration: the ledger's 16 i.i.d. draws occupy D distinct
    # values; a query block value (uniform) is present with probability D/192,
    # so m independent query blocks match K ~ Binomial(m, D/192) blocks and
    # the document matches iff s*K >= 8.
    SPACE = 192
    # occupancy distribution P(D=d) for n=16 balls in 192 bins via Stirling numbers
    stir = [[0] * (N_SENT + 1) for _ in range(N_SENT + 1)]
    stir[0][0] = 1
    for n in range(1, N_SENT + 1):
        for k in range(1, n + 1):
            stir[n][k] = stir[n - 1][k - 1] + k * stir[n - 1][k]
    import math as _m
    fall = 1.0
    occ: dict[int, float] = {}
    for d in range(1, N_SENT + 1):
        falling = 1.0
        for j in range(d):
            falling *= (SPACE - j)
        occ[d] = falling * stir[N_SENT][d] / (SPACE ** N_SENT)
    assert abs(sum(occ.values()) - 1.0) < 1e-12
    blocks = {}
    for s in (1, 2, 4, 8, 16):
        m = N_SENT // s
        need = (THRESHOLD + s - 1) // s
        rate = 0.0
        for d, pd in occ.items():
            p_hit = d / SPACE
            tail = sum(_m.comb(m, k) * p_hit ** k * (1 - p_hit) ** (m - k)
                       for k in range(need, m + 1))
            rate += pd * tail
        blocks[str(s)] = {
            "block_size": s, "independent_blocks_per_doc": m,
            "blocks_needed": need,
            "pair_false_attribution": q(rate),
            "ratio_to_iid_model": q(rate / binom_tail(q_iid, N_SENT, THRESHOLD)),
        }
    out["block_model"] = blocks
    out["block_model_assumption"] = (
        "uniform core6 over 192 values (measured 191/192; f=5.15e-3 vs 1/192=5.21e-3); "
        "ledger documents i.i.d.; query document has m independent contract values, each "
        "repeated s times; exact occupancy enumeration of D distinct ledger values")
    out["both_docs_single_value"] = q(f_floor)
    return out


def cluster_bootstrap_fpr(folder: Path, policies=("single", "all"), contract="core6") -> dict:
    e2e = load_e2e_module()
    gold, docs, docs_of, trs = e2e.load_closed(folder)
    e2e.docs_of_map = docs_of
    fields = CONTRACTS[contract]
    gdig = {sid: contract_digest(g, fields) for sid, g in gold.items()}
    gold_count = Counter(gdig.values())
    cands = {}
    for t in trs:
        cond = t["transform_id"].rsplit("-", 1)[-1]
        lang = e2e._LANG[cond]
        cands[(t["transform_id"], t["doc_id"], t["sent_id"], cond)] = e2e.candidate_records(
            t["output_text"], lang)
    out = {"contract": contract, "policies": {}}
    for p in policies:
        per_cluster = []  # (hits, trials) per (cond, doc)
        cc = defaultdict(lambda: [0, 0])
        for (tid, doc, sid, cond), bypol in cands.items():
            digs = frozenset(contract_digest(r, fields) for r in bypol[p])
            h = sum(gold_count.get(d, 0) for d in digs)
            own = 1 if gdig[sid] in digs else 0
            h -= own
            cc[(cond, doc)][0] += h
            cc[(cond, doc)][1] += len(gold) - 1
        per_cluster = [tuple(cc[k]) for k in sorted(cc)]
        hits = sum(h for h, _ in per_cluster); trials = sum(t for _, t in per_cluster)
        rng = random.Random(20261223)
        rates = []
        for _ in range(BOOT):
            bh = bt = 0
            for _i in range(len(per_cluster)):
                h, t = per_cluster[rng.randrange(len(per_cluster))]
                bh += h; bt += t
            rates.append(bh / bt)
        rates.sort()
        lo = rates[int(0.025 * len(rates))]
        hi = rates[int(0.975 * len(rates))]
        # cluster (doc) level: pool over conditions per doc as an alternative clustering
        doc_clusters = defaultdict(lambda: [0, 0])
        for (cond, doc), (h, t) in cc.items():
            doc_clusters[doc][0] += h; doc_clusters[doc][1] += t
        dc = list(doc_clusters.values())
        rates2 = []
        for _ in range(BOOT):
            bh = bt = 0
            for _i in range(len(dc)):
                h, t = dc[rng.randrange(len(dc))]
                bh += h; bt += t
            rates2.append(bh / bt)
        rates2.sort()
        out["policies"][p] = {
            "n_clusters_cond_doc": len(per_cluster),
            "n_clusters_doc": len(dc),
            "sentence_trials": trials, "sentence_accepts": hits,
            "sentence_fpr": q(hits / trials),
            "cluster_bootstrap_ci_cond_doc": [q(lo), q(hi)],
            "cluster_bootstrap_ci_doc": [q(rates2[int(0.025 * len(rates2))]),
                                         q(rates2[int(0.975 * len(rates2))])],
            "n_boot": BOOT, "seed": 20261223,
        }
    return out


# --------------------------------------------------------------------------- #
# D. A1 vs automatic agreement decomposition
# --------------------------------------------------------------------------- #
def kappa_decomposition() -> dict:
    base = RESULTS / "open_domain"
    ann = list(csv.DictReader((base / "human_verification_50_annotations.csv").open(encoding="utf-8")))
    keys = {r["blinded_id"]: r for r in csv.DictReader((base / "human_verification_50_key.csv").open(encoding="utf-8"))}
    n = len(ann)

    def conv(r):
        return int(r["semantic_preservation"]), int(r.get("all9_correct", 1 if sum(int(r[f"acc_{x}"] or 0) for x in
                    ["agent", "patient", "predicate", "polarity", "quantity", "time_dir", "modality", "attribution", "causation"]) == 9 else 0))

    out = {"n": n, "a1_preserved": 0, "criteria": {}}
    a1 = [int(r["semantic_preservation"]) for r in ann]
    out["a1_preserved"] = sum(a1)
    acc_fields = ["agent", "patient", "predicate", "polarity", "quantity", "time_dir", "modality", "attribution", "causation"]
    all9 = [int(sum(int(r[f"acc_{x}"]) for x in acc_fields) == 9) for r in ann]

    def auto_bool(r, prefix):
        return int(all(int(r.get(f"auto_match_{f}") or 0) == 1 for f in prefix))

    criteria = {
        "cat4": ["polarity", "quantity", "time_dir", "attribution"],
        "core6": ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"],
        "full9": FIELDS,
    }
    for cname, fs in criteria.items():
        auto = [int(all((keys[r["blinded_id"]].get(f"auto_match_{f}") == "1") for f in fs)) for r in ann]
        both1 = sum(1 for a, b in zip(a1, auto) if a == 1 and b == 1)
        a1only = sum(1 for a, b in zip(a1, auto) if a == 1 and b == 0)
        autoonly = sum(1 for a, b in zip(a1, auto) if a == 0 and b == 1)
        both0 = sum(1 for a, b in zip(a1, auto) if a == 0 and b == 0)
        po = (both1 + both0) / n
        pa = sum(a1) / n; pb = sum(auto) / n
        pe = pa * pb + (1 - pa) * (1 - pb)
        k = (po - pe) / (1 - pe) if pe < 1 else float("nan")
        out["criteria"][cname] = {
            "auto_positive": sum(auto),
            "both_positive": both1,
            "a1_preserved_auto_fail": a1only,
            "a1_not_preserved_auto_pass": autoonly,
            "both_negative": both0,
            "raw_agreement": q(po), "kappa": q(k),
            "pos_agreement": q(both1 / max(1, sum(a1))),
            "a1_preserved_but_auto_fail_all9_correct": sum(
                1 for a, b, c in zip(a1, auto, all9) if a == 1 and b == 0 and c == 1),
            "positive_prevalence": q(pa), "auto_positive_rate": q(pb),
        }
    # auto full9 match vs A1 all-9 correct
    auto_full = [int(all((keys[r["blinded_id"]].get(f"auto_match_{f}") == "1") for f in FIELDS)) for r in ann]
    both1 = sum(1 for a, b in zip(all9, auto_full) if a == 1 and b == 1)
    out["all9_vs_auto_full9"] = {
        "a1_all9_correct": sum(all9), "auto_full9_positive": sum(auto_full),
        "both_positive": both1,
        "a1_all9_only": sum(1 for a, b in zip(all9, auto_full) if a == 1 and b == 0),
        "auto_only": sum(1 for a, b in zip(all9, auto_full) if a == 0 and b == 1),
        "agreement": q((both1 + sum(1 for a, b in zip(all9, auto_full) if a == 0 and b == 0)) / n),
    }
    return out


# --------------------------------------------------------------------------- #
def render_md(res: dict) -> str:
    L = ["# Dependence, loss-budget, closed-tier and agreement decomposition",
         "",
         "Recomputed from committed data only (no model, no API). "
         "`scripts/eval_dependence_and_budget.py`.", ""]
    a = res["closed_tier"]
    L += ["## A. Closed-domain closed-tier re-scoring (4,800 NLLB translations)", "",
          "| Contract | Mean sent. TPR | Doc attr range | L=-log2 TPR | within 1 bit? | f | H2 |",
          "|---|---|---|---|---|---|---|"]
    for name, c in a["contracts"].items():
        L.append(f"| {name} | {c['mean_sentence_tpr']:.3f} | {c['min_document_attribution']:.2f}--{c['max_document_attribution']:.2f} | "
                 f"{c['loss_bits']:.2f} | {'yes' if c['within_budget'] else 'no'} | {c['collision_floor']:.2e} | {c['collision_entropy_bits']:.2f} |")
    L += ["", "### Per-condition cat4 / cat6 sentence TPR and document attribution", "",
          "| Contract | " + " | ".join(CONDITIONS) + " |", "|---|" + "---|" * len(CONDITIONS)]
    for name in ("cat4", "cat6", "core6"):
        c = a["contracts"][name]
        L.append(f"| {name} TPR | " + " | ".join(f"{c['per_condition'][k]['sentence_tpr']:.3f}" for k in CONDITIONS) + " |")
        L.append(f"| {name} doc | " + " | ".join(f"{c['per_condition'][k]['document_attribution']:.2f}" for k in CONDITIONS) + " |")
    L += ["", "### Closed-domain per-field recovery and loss contribution (pooled 4,800)", "",
          "| Field | rate | -log2 rate |", "|---|---|---|"]
    for f, v in a["field_rates"].items():
        L.append(f"| {f} | {v['rate']:.3f} | {v['loss_bits_per_field']:.2f} |")
    L += ["", "Per-condition closed vs open loss sum:", "",
          "| Contract | " + " | ".join(CONDITIONS) + " |", "|---|" + "---|" * len(CONDITIONS)]
    for name in ("cat4", "cat6", "core6", "full9"):
        c = a["contracts"][name]["per_condition"]
        L.append(f"| {name} closed / open | " + " | ".join(f"{c[k]['loss_closed_bits']:.2f} / {c[k]['loss_open_bits']:.2f}" for k in CONDITIONS) + " |")

    b = res["open_budget"]
    L += ["", "## B. Open-domain one-bit loss budget (extractor X1)", "",
          "| Contract | Clean TPR (L) | Para TPR (L) | Transl. TPR (L) | Clean doc | Para doc | Transl. doc |",
          "|---|---|---|---|---|---|---|"]
    for name, c in b["contracts"].items():
        L.append(f"| {name} | {c['clean_tpr']:.3f} ({c['loss_clean']:.2f}) | {c['para_tpr']:.3f} ({c['loss_para']:.2f}) | "
                 f"{c['trans_tpr']:.3f} ({c['loss_trans']:.2f}) | {c['clean_doc']:.3f} | {c['para_doc']:.3f} | {c['trans_doc']:.3f} |")
    L += ["", "Per-field recovery and loss (translation vs paraphrase):", "",
          "| Field | clean | para | L_para | trans | L_trans |", "|---|---|---|---|---|---|"]
    for f, v in b["per_field"].items():
        L.append(f"| {f} | {v['clean']:.3f} | {v['para']:.3f} | {v['loss_para']:.2f} | {v['trans']:.3f} | {v['loss_trans']:.2f} |")
    L += ["", f"Loss split (translation): closed {b['loss_split_trans']['closed']:.2f} bits, open {b['loss_split_trans']['open']:.2f} bits.",
          f"Loss split (paraphrase): closed {b['loss_split_para']['closed']:.2f} bits, open {b['loss_split_para']['open']:.2f} bits.", ""]

    c = res["dependence"]
    L += ["## C. Within-document dependence and correlated null (core6, n=16)", "",
          f"Closed gold: docs {c['closed_gold_within_doc']}",
          f"Open gold: {c['open_gold_within_doc']}",
          f"Core6 measured floor f = {c['core6_floor']:.2e}; i.i.d. model q = {c['iid_model']['q_per_sentence']:.4f}, "
          f"pair false attribution predicted {c['iid_model']['pair_false_attribution_predicted']:.2e} vs measured {c['iid_model']['measured_over_3e7_pairs']:.1e}.", "",
          "| Block size s (repeated value) | independent blocks m | blocks needed | pair false attribution | ratio to i.i.d. |",
          "|---|---|---|---|---|"]
    for s, v in c["block_model"].items():
        L.append(f"| {s} | {v['independent_blocks_per_doc']} | {v['blocks_needed']} | {v['pair_false_attribution']:.2e} | {v['ratio_to_iid_model']:.1f}x |")
    L += ["", f"Both documents single repeated value: {c['both_docs_single_value']:.2e}.", ""]
    d = res["fpr_cluster_bootstrap"]
    L += ["### Document-cluster bootstrap of the measured sentence FPR (core6)", "",
          "| Policy | sentence FPR | cond x doc cluster CI | doc cluster CI |", "|---|---|---|---|"]
    for p, v in d["policies"].items():
        L.append(f"| {p} | {v['sentence_fpr']:.5f} | [{v['cluster_bootstrap_ci_cond_doc'][0]:.5f}, {v['cluster_bootstrap_ci_cond_doc'][1]:.5f}] | "
                 f"[{v['cluster_bootstrap_ci_doc'][0]:.5f}, {v['cluster_bootstrap_ci_doc'][1]:.5f}] |")
    k = res["kappa"]
    L += ["", "## D. A1 vs automatic contract match (n=50)", ""]
    for name, v in k["criteria"].items():
        L.append(f"- {name}: auto+ {v['auto_positive']}, both+ {v['both_positive']}, A1+ auto- {v['a1_preserved_auto_fail']} "
                 f"(of which A1 all-9 correct {v['a1_preserved_but_auto_fail_all9_correct']}), A1- auto+ {v['a1_not_preserved_auto_pass']}, "
                 f"both- {v['both_negative']}, agree {v['raw_agreement']:.2f}, kappa {v['kappa']:.3f}, pos. agreement {v['pos_agreement']:.2f}")
    L += ["", f"all-9 correct vs auto full9: {k['all9_vs_auto_full9']}", ""]
    return "\n".join(L)


def run(out_base: Path) -> dict:
    rng = random.Random(SEED)
    facts = [ext_invariants(sample_fact(rng)) for _ in range(N_FACTS)]
    res = {
        "closed_tier": closed_tier(RESULTS / "realmt_b2", facts),
        "open_budget": open_budget(),
        "dependence": dependence_audit(RESULTS / "realmt_b2", facts),
        "fpr_cluster_bootstrap": cluster_bootstrap_fpr(RESULTS / "realmt_b2"),
        "kappa": kappa_decomposition(),
    }
    out_base.parent.mkdir(parents=True, exist_ok=True)
    out_base.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    out_base.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "dependence_budget"))
    args = ap.parse_args()
    res = run(Path(args.out))
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
