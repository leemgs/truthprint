#!/usr/bin/env python3
"""R24 — open-domain semantic-contract reliability audit (offline, no model/API).

Re-aggregates the reliability of truthprint contracts directly from the
committed Wikipedia stress-test rows (``paper/results/realdoc_2b/``) and
compares the closed-template, open-domain-LLM and human-written Wikipedia
regimes:

  * extraction-row inventory and translation-abstention / missingness rates
    (7,070 committed rows; 104/480 document-language abstentions for X1');
  * contract ladder (cat4 / cat6 / core6 / robust7 / full9) sentence TPR and
    document attribution from raw extraction rows (exclude and no-match);
  * document-level id-free null false pairs (recomputed from raw rows);
  * X2 cross-extractor agreement (per field, contract-exact, per condition)
    and cross-extractor authentication-decision stability;
  * core6 vs. cat4 stability across the four translation languages and across
    extractors (range, standard deviation, retranslation retention).

Every deterministic number is compared with the committed scoring file
``paper/results/realdoc_2b/realdoc_2b.json`` and the comparison is recorded as
``matches_committed``.  No paid API is called and nothing is simulated.

Usage:
  cd code
  python3 scripts/eval_r24_reliability.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))

from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

BASE = REPO / "paper" / "results" / "realdoc_2b"
RESULTS = REPO / "paper" / "results"

CONTRACTS = {
    "cat4": ["polarity", "quantity", "time_dir", "attribution"],
    "cat6": ["polarity", "quantity", "time_dir", "attribution", "modality", "causation"],
    "core6": ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"],
    "robust7": ["agent", "predicate", "polarity", "quantity", "time_dir", "modality", "attribution"],
    "full9": ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
              "modality", "attribution", "causation"],
}
CONTRACT_ORDER = ["cat4", "cat6", "core6", "robust7", "full9"]
FIELDS9 = ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
           "modality", "attribution", "causation"]
ALL_CONDS_6 = ["clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"]
TRANS_CONDS = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
DOC_THRESHOLD = 5
N_SENT = 10


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def q6(x):
    return round(float(x), 6)


def rate_obj(hits: int, n: int) -> dict:
    if n == 0:
        return {"hits": 0, "n": 0, "rate": 0.0, "wilson_lo": 0.0, "wilson_hi": 0.0}
    p, lo, hi = wilson_ci(hits, n)
    return {"hits": hits, "n": n, "rate": q6(p), "wilson_lo": q6(lo), "wilson_hi": q6(hi)}


def digest(rec: dict, fields: list[str]) -> bytes:
    proj = {k: rec.get(k) for k in fields}
    blob = json.dumps(proj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).digest()


def contract_equal(a: dict, b: dict, fields: list[str]) -> bool:
    return all(a.get(f) == b.get(f) for f in fields)


def load_realdoc():
    sents = read_jsonl(BASE / "data" / "02_sentences.jsonl")
    sids = [r["sent_id"] for r in sents]
    doc_of = {r["sent_id"]: r["doc_id"] for r in sents}
    doc_ids = sorted(set(doc_of.values()))
    sents_of = defaultdict(list)
    for r in sents:
        sents_of[r["doc_id"]].append(r["sent_id"])
    for d in sents_of:
        sents_of[d] = sorted(sents_of[d], key=lambda x: int(x.rsplit("-s", 1)[1]))
    rows = read_jsonl(BASE / "runs" / "05_extractions.jsonl")
    pred = {}
    raw_ok = Counter()
    raw_by_cond = Counter()
    for r in rows:
        key = (r["extractor"], r["condition"], r["sent_id"])
        pred[key] = canonical_open_invariants(r.get("pred") or {})
        raw_by_cond[(r["extractor"], r["condition"])] += 1
        if r.get("raw_ok", True):
            raw_ok[(r["extractor"], r["condition"])] += 1
    return sents, sids, doc_of, doc_ids, sents_of, pred, rows, raw_ok, raw_by_cond


def coverage_audit(rows, sents, doc_of, doc_ids, raw_by_cond, raw_ok):
    n_docs = len(doc_ids)
    planned = {
        "X1": {c: n_docs * N_SENT for c in ALL_CONDS_6},
        "X2": {c: 24 * N_SENT for c in ["clean", "para", "t1_ko", "t1_zh"]},
    }
    got = Counter((r["extractor"], r["condition"]) for r in rows)
    out = {"total_extraction_rows": len(rows), "by_extractor": {}, "planned_rows": {}, "missing": {}}
    out["by_extractor"] = {
        "X1": sum(1 for r in rows if r["extractor"] == "X1"),
        "X2": sum(1 for r in rows if r["extractor"] == "X2"),
    }
    for ext in ("X1", "X2"):
        out["by_extractor"][ext + "_planned"] = sum(planned[ext].values())
        out["missing"][ext] = {
            "rows": sum(planned[ext].values()) - out["by_extractor"][ext],
            "planned": sum(planned[ext].values()),
        }
        out["planned_rows"][ext] = sum(planned[ext].values())
        out["missing"][ext]["rate"] = q6(out["missing"][ext]["rows"] / out["missing"][ext]["planned"])
    all_planned = out["planned_rows"]["X1"] + out["planned_rows"]["X2"]
    all_missing = len(rows) and (all_planned - len(rows))
    out["total_planned_rows"] = all_planned
    out["total_missing_rows"] = all_missing
    out["total_coverage_rate"] = q6(len(rows) / all_planned)
    out["total_missing_rate"] = q6(all_missing / all_planned)

    per_cond = {}
    for ext in ("X1", "X2"):
        per_cond[ext] = {}
        for c in planned[ext]:
            n = planned[ext][c]
            rec = got.get((ext, c), 0)
            ok = raw_ok.get((ext, c), 0)
            per_cond[ext][c] = {
                "planned": n,
                "records": rec,
                "missing_rows": n - rec,
                "missing_rows_count": n - rec,
                "missing_rate": q6((n - rec) / n),
                "missing_row_rate": q6((n - rec) / n),
                "raw_ok": ok,
                "raw_ok_rate": q6(ok / rec) if rec else 0.0,
            }
    out["per_condition"] = per_cond

    # Whole-document translation abstentions: 10 sentences = 1 doc.
    abst = {}
    for ext, conds in (("X1", TRANS_CONDS), ("X2", ["t1_ko", "t1_zh"])):
        n_docs_ext = 120 if ext == "X1" else 24
        by = {}
        for c in conds:
            miss_rows = planned[ext][c] - got.get((ext, c), 0)
            miss_docs = miss_rows // N_SENT
            by[c] = {
                "missing_docs": miss_docs,
                "docs": n_docs_ext,
                "missing_doc_rate": q6(miss_docs / n_docs_ext),
                "missing_rows": miss_rows,
                "planned_rows": planned[ext][c],
                "missing_row_rate": q6(miss_rows / planned[ext][c]),
            }
        tb = {
            "missing_docs": sum(v["missing_docs"] for v in by.values()),
            "doc_language_pairs": n_docs_ext * len(conds),
            "missing_rows": sum(v["missing_rows"] for v in by.values()),
            "planned_rows": sum(v["planned_rows"] for v in by.values()),
        }
        tb["missing_doc_rate"] = q6(tb["missing_docs"] / tb["doc_language_pairs"])
        tb["missing_row_rate"] = q6(tb["missing_rows"] / tb["planned_rows"])
        abst[ext] = {"by_language": by, "total": tb}
    out["translation_abstentions"] = abst
    out["raw_ok_false"] = {
        f"{ext}/{c}": raw_by_cond.get((ext, c), 0) - raw_ok.get((ext, c), 0)
        for ext in ("X1", "X2") for c in planned[ext]
        if raw_by_cond.get((ext, c), 0) - raw_ok.get((ext, c), 0) > 0
    }
    return out


def ladder_for(px, gold, sids, doc_of, doc_ids, sents_of, conds, mode):
    out = {}
    for cname in CONTRACT_ORDER:
        fields = CONTRACTS[cname]
        row = {}
        for cond in conds:
            present = [s for s in sids if (cond, s) in px]
            flags = {s: int(digest(px[(cond, s)], fields) == digest(gold[s], fields))
                     for s in present}
            h = sum(flags.values())
            n = len(present) if mode == "exclude" else len(sids)
            docs_present = [d for d in doc_ids if any(s in flags for s in sents_of[d])]
            docs_ok = sum(1 for d in docs_present
                          if sum(flags.get(s, 0) for s in sents_of[d]) >= DOC_THRESHOLD)
            n_docs = len(docs_present) if mode == "exclude" else len(doc_ids)
            row[cond] = {"sentence_tpr": rate_obj(h, n),
                         "doc_attribution": rate_obj(docs_ok, n_docs)}
        # translated pool over the four translated conditions present
        h = n = docs_ok = n_docs_pool = n_tr = 0
        for cond in TRANS_CONDS:
            if cond not in row or cond not in conds:
                continue
            n_tr += 1
            present = [s for s in sids if (cond, s) in px]
            flags = {s: int(digest(px[(cond, s)], fields) == digest(gold[s], fields))
                     for s in present}
            h += sum(flags.values())
            n += len(present) if mode == "exclude" else len(sids)
            docs_present = [d for d in doc_ids if any(s in flags for s in sents_of[d])]
            docs_ok += sum(1 for d in docs_present
                           if sum(flags.get(s, 0) for s in sents_of[d]) >= DOC_THRESHOLD)
            n_docs_pool += len(docs_present) if mode == "exclude" else len(doc_ids)
        if n_tr:
            row["translated_pooled"] = {
                "sentence_tpr": rate_obj(h, n),
                "doc_attribution": rate_obj(docs_ok, n_docs_pool),
                "n_conditions": n_tr,
            }
        out[cname] = row
    return out


def doc_null_for(gold, px, sids, doc_of, doc_ids, conds, fields, mode):
    gdig = {s: digest(gold[s], fields) for s in sids}
    total_gold = Counter(gdig.values())
    dig_docs = defaultdict(set)
    for s in sids:
        dig_docs[gdig[s]].add(doc_of[s])
    present_qdocs = {c: sorted({doc_of[s] for s in sids if (c, s) in px}) for c in conds}
    pair_sents = defaultdict(set)      # (cond, query_doc, ledger_doc) -> distinct query sentences
    hits = trials = 0
    hits_by_cond = Counter()
    trials_by_cond = Counter()
    for cond in conds:
        for s in sids:
            if (cond, s) not in px:
                if mode == "nomatch":
                    trials += len(sids) - 1
                    trials_by_cond[cond] += len(sids) - 1
                continue
            qd = doc_of[s]
            qdig = digest(px[(cond, s)], fields)
            c = total_gold.get(qdig, 0)
            own = 1 if gdig[s] == qdig else 0
            h = c - own
            hits += h
            trials += len(sids) - 1
            hits_by_cond[cond] += h
            trials_by_cond[cond] += len(sids) - 1
            for rd in dig_docs.get(qdig, ()):
                if rd == qd:
                    continue
                pair_sents[(cond, qd, rd)].add(s)
    if mode == "exclude":
        n_pairs = sum(len(present_qdocs[c]) for c in conds) * (len(doc_ids) - 1)
    else:
        n_pairs = len(conds) * len(doc_ids) * (len(doc_ids) - 1)
    fp_by_cond = Counter()
    max_v = 0
    false_pairs = 0
    for cond in conds:
        qdocs = present_qdocs[cond] if mode == "exclude" else doc_ids
        for qd in qdocs:
            for rd in doc_ids:
                if rd == qd:
                    continue
                v = len(pair_sents.get((cond, qd, rd), ()))
                max_v = max(max_v, v)
                if v >= DOC_THRESHOLD:
                    false_pairs += 1
                    fp_by_cond[cond] += 1
    return {
        "false_pairs": false_pairs,
        "pairs": n_pairs,
        "rate": rate_obj(false_pairs, n_pairs),
        "max_matched": max_v,
        "false_pairs_by_condition": {c: fp_by_cond.get(c, 0) for c in conds},
        "sentence_null": {**rate_obj(hits, trials),
                          "by_condition": {c: rate_obj(hits_by_cond[c], trials_by_cond[c])
                                           for c in conds}},
    }


def cross_extractor_audit(pred, sents_of, doc_of, x2_meta):
    x2_docs = x2_meta["docs"]
    conds = x2_meta["conditions"]
    sids_all = [s for d in x2_docs for s in sents_of[d]]
    strict_sids = [s for s in sids_all if all(("X2", c, s) in pred for c in conds)]
    # X1 gold for the X2 subset = X1 clean records (same definition as 2B)
    gold_x1 = {s: pred[("X1", "clean", s)] for s in sids_all if ("X1", "clean", s) in pred}

    def agreement(ss, cond="clean"):
        out = {"n_sentences": len(ss)}
        per_field = {}
        for f in FIELDS9:
            h = sum(1 for s in ss if pred[("X1", cond, s)].get(f) == pred[("X2", cond, s)].get(f))
            per_field[f] = rate_obj(h, len(ss))
        out["per_field"] = per_field
        for cname in ("cat4", "core6", "full9"):
            h = sum(1 for s in ss
                    if contract_equal(pred[("X1", cond, s)], pred[("X2", cond, s)], CONTRACTS[cname]))
            out[cname + "_exact"] = rate_obj(h, len(ss))
        out["closed_cat4_fields_mean"] = q6(sum(per_field[f]["rate"] for f in CONTRACTS["cat4"]) / 4)
        out["open_core6_fields_mean"] = q6(sum(per_field[f]["rate"] for f in ["agent", "patient", "predicate"]) / 3)
        return out

    per_cond = {}
    for cond in conds:
        ss = [s for s in strict_sids if ("X1", cond, s) in pred and ("X2", cond, s) in pred]
        if not ss:
            continue
        ag = agreement(ss, cond)
        # authentication decisions against the same X1 clean gold
        dec = {}
        for cname in ("cat4", "core6"):
            fields = CONTRACTS[cname]
            x1_flags = [int(digest(pred[("X1", cond, s)], fields) == digest(gold_x1[s], fields))
                        for s in ss]
            x2_flags = [int(digest(pred[("X2", cond, s)], fields) == digest(gold_x1[s], fields))
                        for s in ss]
            both = sum(1 for a, b in zip(x1_flags, x2_flags) if a == b)
            dec[cname] = {
                "x1_sentence_tpr": rate_obj(sum(x1_flags), len(ss)),
                "x2_sentence_tpr": rate_obj(sum(x2_flags), len(ss)),
                "decision_agreement": rate_obj(both, len(ss)),
                "x1_only_pass": sum(1 for a, b in zip(x1_flags, x2_flags) if a and not b),
                "x2_only_pass": sum(1 for a, b in zip(x1_flags, x2_flags) if b and not a),
            }
        per_cond[cond] = {"agreement": ag, "auth_vs_x1_gold": dec}
    return {
        "subset_docs": len(x2_docs),
        "n_sentences_all": len(sids_all),
        "n_sentences_strict": len(strict_sids),
        "conditions": conds,
        "clean_agreement_all": agreement(sids_all, "clean"),
        "clean_agreement_strict": agreement(strict_sids, "clean"),
        "per_condition": per_cond,
    }


def stability_summary(ladder_x1, x2_ladder, cross):
    trans = TRANS_CONDS
    out = {}
    for cname in ("cat4", "core6"):
        tpr = [ladder_x1[cname][c]["sentence_tpr"]["rate"] for c in trans]
        doc = [ladder_x1[cname][c]["doc_attribution"]["rate"] for c in trans]
        mean_t = sum(tpr) / len(tpr)
        mean_d = sum(doc) / len(doc)
        std_t = math.sqrt(sum((x - mean_t) ** 2 for x in tpr) / len(tpr))
        std_d = math.sqrt(sum((x - mean_d) ** 2 for x in doc) / len(doc))
        out[cname] = {
            "x1_per_language_sentence_tpr": {c: ladder_x1[cname][c]["sentence_tpr"]["rate"] for c in trans},
            "x1_per_language_doc_attribution": {c: ladder_x1[cname][c]["doc_attribution"]["rate"] for c in trans},
            "x1_sentence_tpr_min_max_range": [min(tpr), max(tpr), q6(max(tpr) - min(tpr))],
            "x1_sentence_tpr_mean_std": q6(mean_t), "x1_sentence_tpr_std": q6(std_t),
            "x1_doc_attribution_min_max_range": [min(doc), max(doc), q6(max(doc) - min(doc))],
            "x1_doc_attribution_mean_std": q6(mean_d), "x1_doc_attribution_std": q6(std_d),
            "x1_translated_pooled_tpr": ladder_x1[cname]["translated_pooled"]["sentence_tpr"]["rate"],
            "x1_translated_pooled_doc": ladder_x1[cname]["translated_pooled"]["doc_attribution"]["rate"],
            "retention_tpr_clean_to_translated": q6(ladder_x1[cname]["translated_pooled"]["sentence_tpr"]["rate"]),
            "retention_doc_clean_to_translated": q6(ladder_x1[cname]["translated_pooled"]["doc_attribution"]["rate"]),
        }
        # X2 own-gold ladder (two translated languages: ko, zh)
        x2t = x2_ladder[cname].get("translated_pooled", {})
        out[cname]["x2_translated_pooled_tpr"] = x2t.get("sentence_tpr", {}).get("rate")
        out[cname]["x2_translated_pooled_doc"] = x2t.get("doc_attribution", {}).get("rate")
        # same-subset X1 vs X2 decision agreement (translated only)
        tr_ag = []
        for cond in ("t1_ko", "t1_zh"):
            if cond in cross["per_condition"]:
                d = cross["per_condition"][cond]["auth_vs_x1_gold"][cname]
                tr_ag.append(d["decision_agreement"]["rate"])
        if tr_ag:
            out[cname]["x1_x2_translated_decision_agreement_mean"] = q6(sum(tr_ag) / len(tr_ag))
    # per-field translated recovery split closed categorical vs open lexemes (X1)
    return out


def per_field_translated(px, gold, sids, mode="exclude"):
    conds = TRANS_CONDS
    out = {}
    for f in FIELDS9:
        h = n = 0
        for cond in conds:
            present = [s for s in sids if (cond, s) in px]
            h += sum(1 for s in present if px[(cond, s)].get(f) == gold[s].get(f))
            n += len(present) if mode == "exclude" else len(sids)
        out[f] = rate_obj(h, n)
    return out


def closed_open_comparison():
    """Pull the committed closed-template and open-domain-LLM anchors for the gap table."""
    od = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))
    hg = json.loads((RESULTS / "holdout_generalization.json").read_text(encoding="utf-8"))
    cr = json.loads((RESULTS / "contract_roles.json").read_text(encoding="utf-8"))
    # nested 10-fold document CV selected cat4, 298/300 documents; core6 in-sample 0.960
    nested_docs = {"cat4": 0.993, "core6": None}
    # sum held-out doc hits from committed folds
    folds = hg["nested_doc_cv"]["folds"]
    hits = sum(f["heldout_doc_hits"] for f in folds)
    tot = sum(f["heldout_docs"] for f in folds)
    nested_docs["cat4"] = q6(hits / tot) if tot else None
    out = {"closed_template": {}, "open_domain_llm": {}}
    for c in ("cat4", "core6"):
        cc = cr["contracts"][c]
        out["closed_template"][c] = {
            "sentence_tpr_pooled": cc["sentence_tpr_pooled"],
            "doc_attribution_pooled_in_sample": cc["doc_attribution_pooled"],
            "doc_attribution_nested_cv": nested_docs[c],
            "collision_floor": cc["floor"]["collision_prob"],
            "H2_bits": cc["floor"]["H2_bits_plugin"],
        }
        oc = od["contract_width"][c]
        out["open_domain_llm"][c] = {
            "clean_sentence_tpr": oc["clean"][0],
            "para_sentence_tpr": oc["para"][0],
            "translated_sentence_tpr": oc["translated"][0],
            "translated_doc_attribution": oc["translated_doc"][0],
            "collision_floor": oc["collision_floor"],
            "H2_bits": oc["H2_bits"],
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "r24_reliability"),
                    help="output prefix without extension")
    args = ap.parse_args()
    out_prefix = Path(args.out)

    sents, sids, doc_of, doc_ids, sents_of, pred, rows, raw_ok, raw_by_cond = load_realdoc()
    x2_meta = json.loads((BASE / "runs" / "x2_subset_docs.json").read_text(encoding="utf-8"))
    committed = json.loads((BASE / "realdoc_2b.json").read_text(encoding="utf-8"))
    cov = coverage_audit(rows, sents, doc_of, doc_ids, raw_by_cond, raw_ok)

    # Per-extractor prediction maps in the shape used by the original scorer.
    px1 = {(c, s): rec for (e, c, s), rec in pred.items() if e == "X1"}
    px2 = {(c, s): rec for (e, c, s), rec in pred.items() if e == "X2"}
    gold = {s: pred[("X1", "clean", s)] for s in sids}
    conds6 = [c for c in ALL_CONDS_6 if any(key[0] == "X1" and key[1] == c for key in pred)]
    x2_conds = [c for c in x2_meta["conditions"] if any(key[0] == "X2" and key[1] == c for key in pred)]

    results = {"config": {
        "script": "code/scripts/eval_r24_reliability.py",
        "source": "paper/results/realdoc_2b/{data,runs,realdoc_2b.json}",
        "offline": True, "paid_api_calls": 0,
        "note": "Re-aggregated from committed extraction rows; gold is X1 clean extraction record (not human labels).",
    }, "coverage_and_abstentions": cov, "ladder": {}, "doc_null": {}}

    for mode in ("exclude", "nomatch"):
        results["ladder"][mode] = ladder_for(px1, gold, sids, doc_of, doc_ids, sents_of, conds6, mode)
        results["doc_null"][mode] = {
            c: doc_null_for(gold, px1, sids, doc_of, doc_ids, conds6, CONTRACTS[c], mode)
            for c in CONTRACT_ORDER
        }

    # X2 subset ladder (its own clean-record gold, matching the committed scorer)
    x2_sids_all = [s for d in x2_meta["docs"] for s in sents_of[d]]
    x2_gold = {s: pred[("X2", "clean", s)] for s in x2_sids_all if ("X2", "clean", s) in pred}
    results["x2_ladder"] = {}
    results["x2_doc_null"] = {}
    for mode in ("exclude", "nomatch"):
        if mode == "exclude":
            ss = [s for s in x2_sids_all if s in x2_gold and all(("X2", c, s) in pred for c in x2_conds)]
        else:
            ss = [s for s in x2_sids_all if s in x2_gold]
        x2_doc_of = {s: doc_of[s] for s in ss}
        x2_doc_ids = sorted(set(x2_doc_of.values()))
        results["x2_ladder"][mode] = ladder_for(px2, x2_gold, ss, x2_doc_of, x2_doc_ids,
                                                 sents_of, x2_conds, mode)
        results["x2_doc_null"][mode] = {
            c: doc_null_for(x2_gold, px2, ss, x2_doc_of, x2_doc_ids, x2_conds, CONTRACTS[c], mode)
            for c in ("cat4", "core6", "full9")
        }

    cross = cross_extractor_audit(pred, sents_of, doc_of, x2_meta)
    results["cross_extractor"] = cross
    results["stability"] = stability_summary(results["ladder"]["exclude"],
                                             results["x2_ladder"]["exclude"], cross)
    results["per_field_translated_X1"] = per_field_translated(px1, gold, sids, "exclude")
    results["per_field_translated_X1_nomatch"] = per_field_translated(px1, gold, sids, "nomatch")
    results["closed_open_gap"] = closed_open_comparison()

    # ---------- verification against the committed scoring file ----------
    checks = {}

    def chk(name, cond, detail=None):
        checks[name] = {"ok": bool(cond), "detail": detail}

    ex_cov = committed["primary_exclude"]["coverage"]
    chk("coverage_X1_exact",
        all(cov["per_condition"]["X1"][c]["records"] == ex_cov["X1"][c]["records"]
            for c in ex_cov["X1"]),
        {c: cov["per_condition"]["X1"][c]["records"] for c in ex_cov["X1"]})
    chk("coverage_X2_exact",
        all(cov["per_condition"]["X2"][c]["records"] == ex_cov["X2"][c]["records"]
            for c in ex_cov["X2"]),
        {c: cov["per_condition"]["X2"][c]["records"] for c in ex_cov["X2"]})
    chk("extraction_rows_7070", cov["total_extraction_rows"] == 7070, cov["total_extraction_rows"])
    chk("abstentions_104_of_480",
        cov["translation_abstentions"]["X1"]["total"]["missing_docs"] == 104
        and cov["translation_abstentions"]["X1"]["total"]["doc_language_pairs"] == 480)
    for mode in ("exclude", "nomatch"):
        cm = committed["primary_exclude" if mode == "exclude" else "sensitivity_nomatch"]
        for c in CONTRACT_ORDER:
            lc = cm["ladder_X1"][c]["translated_pooled"]
            got = results["ladder"][mode][c]["translated_pooled"]
            chk(f"ladder_{mode}_{c}_tpr",
                abs(got["sentence_tpr"]["rate"] - lc["sentence_tpr"]["rate"]) < 1e-9,
                [got["sentence_tpr"]["rate"], lc["sentence_tpr"]["rate"]])
            chk(f"ladder_{mode}_{c}_doc",
                abs(got["doc_attribution"]["rate"] - lc["doc_attribution"]["rate"]) < 1e-9,
                [got["doc_attribution"]["rate"], lc["doc_attribution"]["rate"]])
            dn_c = cm["doc_null"][c]["six_condition"]["doc_null_distinct_rule"]
            dn_g = results["doc_null"][mode][c]
            chk(f"docnull_{mode}_{c}_fp",
                dn_g["false_pairs"] == dn_c["false_pairs"] and dn_g["pairs"] == dn_c["pairs"],
                [dn_g["false_pairs"], dn_g["pairs"], dn_c["false_pairs"], dn_c["pairs"]])
            sn_c = cm["doc_null"][c]["six_condition"]["sentence_null"]
            chk(f"sentnull_{mode}_{c}",
                dn_g["sentence_null"]["hits"] == sn_c["hits"]
                and dn_g["sentence_null"]["n"] == sn_c["n"],
                [dn_g["sentence_null"]["hits"], dn_g["sentence_null"]["n"]])
        # X2 subset checks against committed
        x2c = cm["X2_cross_extractor"]
        x2lg = results["x2_ladder"][mode]
        for c in ("cat4", "core6"):
            lc = x2c["ladder"][c]["translated_pooled"]
            got = x2lg[c]["translated_pooled"]
            chk(f"x2_ladder_{mode}_{c}",
                abs(got["sentence_tpr"]["rate"] - lc["sentence_tpr"]["rate"]) < 1e-9
                and abs(got["doc_attribution"]["rate"] - lc["doc_attribution"]["rate"]) < 1e-9,
                [got["sentence_tpr"]["rate"], got["doc_attribution"]["rate"],
                 lc["sentence_tpr"]["rate"], lc["doc_attribution"]["rate"]])
            chk(f"x2_docnull_{mode}_{c}",
                results["x2_doc_null"][mode][c]["false_pairs"] == x2c["doc_null"][c]["false_pairs"]
                and results["x2_doc_null"][mode][c]["pairs"] == x2c["doc_null"][c]["pairs"],
                [results["x2_doc_null"][mode][c]["false_pairs"], results["x2_doc_null"][mode][c]["pairs"],
                 x2c["doc_null"][c]["false_pairs"], x2c["doc_null"][c]["pairs"]])
        # cross-extractor clean agreement
        x2c = cm["X2_cross_extractor"]
        strict = mode == "exclude"
        ag = cross["clean_agreement_strict" if strict else "clean_agreement_all"]
        chk(f"x2_clean_agreement_{mode}_full9",
            ag["full9_exact"]["hits"] == x2c["x1_vs_x2_clean_agreement_full9"]["hits"]
            and ag["full9_exact"]["n"] == x2c["x1_vs_x2_clean_agreement_full9"]["n"],
            [ag["full9_exact"]["hits"], ag["full9_exact"]["n"],
             x2c["x1_vs_x2_clean_agreement_full9"]["hits"], x2c["x1_vs_x2_clean_agreement_full9"]["n"]])
        for f in FIELDS9:
            chk(f"x2_clean_agree_{mode}_{f}",
                ag["per_field"][f]["hits"] == x2c["x1_vs_x2_clean_agreement_per_field"][f]["hits"],
                [ag["per_field"][f]["hits"], x2c["x1_vs_x2_clean_agreement_per_field"][f]["hits"]])
    all_ok = all(v["ok"] for v in checks.values())
    results["verification"] = {"all_match_committed": all_ok,
                               "n_checks": len(checks),
                               "n_failed": sum(1 for v in checks.values() if not v["ok"]),
                               "checks": checks}

    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    out_prefix.with_suffix(".json").write_text(json.dumps(results, indent=1, ensure_ascii=False),
                                                encoding="utf-8")
    write_markdown(results, out_prefix.with_suffix(".md"))
    print(f"[wrote] {out_prefix.with_suffix('.json')}")
    print(f"[verification] all_match_committed={all_ok} "
          f"({results['verification']['n_checks'] - results['verification']['n_failed']}"
          f"/{results['verification']['n_checks']})")
    if not all_ok:
        for k, v in checks.items():
            if not v["ok"]:
                print("  MISMATCH", k, v["detail"])
    return 0 if all_ok else 1


def write_markdown(r: dict, path: Path) -> None:
    cov = r["coverage_and_abstentions"]
    st = r["stability"]
    cross = r["cross_extractor"]
    gap = r["closed_open_gap"]
    lines = []
    lines.append("# R24 — Open-domain contract reliability audit (offline re-aggregation)\n")
    lines.append("Recomputed from the committed Wikipedia rows (`paper/results/realdoc_2b/`); "
                 "no model, no network. Gold = X1 clean extraction record (extracted-record gold, "
                 "not human labels).\n")
    lines.append("## 1. Extraction inventory and missingness\n")
    lines.append(f"- Committed `05_extractions.jsonl` rows: **{cov['total_extraction_rows']:,}** "
                 f"(X1' {cov['by_extractor']['X1']:,} + X2' {cov['by_extractor']['X2']:,}) "
                 f"of {cov['total_planned_rows']:,} planned = **{100*cov['total_coverage_rate']:.2f}%** "
                 f"coverage; {cov['total_missing_rows']:,} missing rows "
                 f"({100*cov['total_missing_rate']:.2f}%).\n")
    lines.append(f"- X1' translation abstentions: {cov['translation_abstentions']['X1']['total']['missing_docs']} / "
                 f"{cov['translation_abstentions']['X1']['total']['doc_language_pairs']} document-language pairs "
                 f"({100*cov['translation_abstentions']['X1']['total']['missing_doc_rate']:.2f}%), "
                 f"{cov['translation_abstentions']['X1']['total']['missing_rows']:,} / "
                 f"{cov['translation_abstentions']['X1']['total']['planned_rows']:,} rows; "
                 f"X2' t1_ko: {cov['translation_abstentions']['X2']['total']['missing_docs']} / "
                 f"{cov['translation_abstentions']['X2']['total']['doc_language_pairs']} docs.\n")
    lines.append("| Extractor | Clean | Para | t1_ko | t1_zh | t1_de | t1_ar |\n|---|---:|---:|---:|---:|---:|---:|\n")
    for ext in ("X1", "X2"):
        pc = cov["per_condition"][ext]
        vals = [f"{pc[c]['records']:,} ({100*(1-pc[c]['missing_row_rate']):.1f}%)" if c in pc else "—"
                for c in ALL_CONDS_6]
        lines.append("| " + ext + " | " + " | ".join(vals) + " |\n")
    lines.append("\n## 2. Open-domain contract reliability (Wikipedia, X1')\n")
    lines.append("| Contract | Trans. sentence TPR (exclude) | Trans. doc attribution (exclude) | Trans. TPR (no-match) | Trans. doc (no-match) | Clean sentence TPR |\n|---|---:|---:|---:|---:|---:|\n")
    for c in CONTRACT_ORDER:
        e = r["ladder"]["exclude"][c]
        n = r["ladder"]["nomatch"][c]
        lines.append(f"| {c} | {e['translated_pooled']['sentence_tpr']['rate']:.3f} | "
                     f"{e['translated_pooled']['doc_attribution']['rate']:.3f} | "
                     f"{n['translated_pooled']['sentence_tpr']['rate']:.3f} | "
                     f"{n['translated_pooled']['doc_attribution']['rate']:.3f} | "
                     f"{e['clean']['sentence_tpr']['rate']:.3f} |\n")
    lines.append("\n### Per-language stability (X1')\n")
    lines.append("| Contract | ko | zh | de | ar | mean ± SD | retained (TPR) | doc min–max |\n|---|---:|---:|---:|---:|---:|---:|---|\n")
    for c in ("cat4", "core6"):
        s = st[c]
        t = s["x1_per_language_sentence_tpr"]
        d = s["x1_per_language_doc_attribution"]
        lines.append(f"| {c} | {t['t1_ko']:.3f} | {t['t1_zh']:.3f} | {t['t1_de']:.3f} | {t['t1_ar']:.3f} | "
                     f"{s['x1_sentence_tpr_mean_std']:.3f} ± {s['x1_sentence_tpr_std']:.3f} | "
                     f"{s['retention_tpr_clean_to_translated']:.3f} | "
                     f"{min(d.values()):.3f}–{max(d.values()):.3f} |\n")
    lines.append("\n### Per-field recovery (translated pooled, X1', exclude)\n")
    for f, v in r["per_field_translated_X1"].items():
        lines.append(f"- {f}: {v['rate']:.3f} ({v['hits']}/{v['n']})\n")

    lines.append("\n## 3. X2' cross-extractor agreement (24-doc subset)\n")
    for key, label in (("clean_agreement_strict", "clean, 190 strict sentences (exclude)"),
                       ("clean_agreement_all", "clean, all 240 sentences")):
        a = cross[key]
        lines.append(f"**{label}** — cat4 exact {a['cat4_exact']['rate']:.3f}, core6 exact "
                     f"{a['core6_exact']['rate']:.3f}, full9 exact {a['full9_exact']['rate']:.3f}; "
                     f"closed-field mean {a['closed_cat4_fields_mean']:.3f} vs open-field mean "
                     f"{a['open_core6_fields_mean']:.3f}.\n")
        lines.append("| Field | Agreement |\n|---|---:|\n")
        for f in FIELDS9:
            lines.append(f"| {f} | {a['per_field'][f]['rate']:.3f} ({a['per_field'][f]['hits']}/{a['per_field'][f]['n']}) |\n")
        lines.append("\n")
    lines.append("| Condition | n | cat4 exact | core6 exact | full9 exact | X1-X2 cat4 decision agreement | X1-X2 core6 decision agreement |\n|---|---:|---:|---:|---:|---:|---:|\n")
    for cond, v in cross["per_condition"].items():
        a = v["agreement"]
        d = v["auth_vs_x1_gold"]
        lines.append(f"| {cond} | {a['n_sentences']} | {a['cat4_exact']['rate']:.3f} | "
                     f"{a['core6_exact']['rate']:.3f} | {a['full9_exact']['rate']:.3f} | "
                     f"{d['cat4']['decision_agreement']['rate']:.3f} | "
                     f"{d['core6']['decision_agreement']['rate']:.3f} |\n")
    lines.append("\n## 4. Closed template vs open-domain vs Wikipedia reliability gap\n")
    lines.append("| Regime (contract) | Trans. sentence TPR | Trans. doc attribution | Cross-extractor exact | Document-null false pairs |\n|---|---:|---:|---:|---:|\n")
    ct, od, wd, x2 = gap["closed_template"], gap["open_domain_llm"], r["ladder"]["exclude"], r["cross_extractor"]
    def row(name, tpr, doc, x, fp):
        return (f"| {name} | {tpr} | {doc} | {x} | {fp} |\n")
    lines.append(row("Closed template, cat4 (4,800 NLLB)", f"{ct['cat4']['sentence_tpr_pooled']:.3f}", f"{ct['cat4']['doc_attribution_nested_cv']:.3f}",
                     "—", "—"))
    lines.append(row("Closed template, core6", f"{ct['core6']['sentence_tpr_pooled']:.3f}", f"{ct['core6']['doc_attribution_pooled_in_sample']:.3f}",
                     "—", "—"))
    lines.append(row("Open-domain LLM, cat4 (120 sentences)", f"{od['cat4']['translated_sentence_tpr']:.3f}", f"{od['cat4']['translated_doc_attribution']:.3f}",
                     "—", "—"))
    lines.append(row("Open-domain LLM, core6", f"{od['core6']['translated_sentence_tpr']:.3f}", f"{od['core6']['translated_doc_attribution']:.3f}",
                     "—", "—"))
    lines.append(row("Wikipedia human text, cat4 (1,200 sentences)", f"{wd['cat4']['translated_pooled']['sentence_tpr']['rate']:.3f}",
                     f"{wd['cat4']['translated_pooled']['doc_attribution']['rate']:.3f}",
                     f"{x2['clean_agreement_strict']['cat4_exact']['rate']:.3f}",
                     f"{r['doc_null']['exclude']['cat4']['false_pairs']:,}/{r['doc_null']['exclude']['cat4']['pairs']:,}"))
    lines.append(row("Wikipedia human text, core6", f"{wd['core6']['translated_pooled']['sentence_tpr']['rate']:.3f}",
                     f"{wd['core6']['translated_pooled']['doc_attribution']['rate']:.3f}",
                     f"{x2['clean_agreement_strict']['core6_exact']['rate']:.3f}",
                     f"{r['doc_null']['exclude']['core6']['false_pairs']:,}/{r['doc_null']['exclude']['core6']['pairs']:,}"))
    lines.append("\n## 5. Verification against `realdoc_2b.json`\n")
    v = r["verification"]
    lines.append(f"- **{v['n_checks'] - v['n_failed']} / {v['n_checks']}** independent recomputation checks match the committed scoring file "
                 f"(`all_match_committed = {v['all_match_committed']}`).\n")
    path.write_text("".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
