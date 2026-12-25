#!/usr/bin/env python3
"""Decompose the gap between the measured id-addressed sentence FPR and f_C.

The measured id-addressed core6 sentence FPR on the committed real-MT run is
0.00410 [0.00404, 0.00417] (Table ``tab:e2ecandidates``), while the
bias-corrected contract-collision probability is f_C = 5.15e-3.  The measured
value is about 20% below f_C.  This script re-scores the committed raw run
``paper/results/realmt_b2`` offline (frozen Stage-2 lexicon, one parser, no
model, no network, no new label) to locate the difference:

  * a translation whose frozen extraction leaves at least one core6 field
    unread (``None``) produces no complete six-field record and therefore
    cannot collide with any complete gold entry;
  * conditional on the complete records, the hit rate against the 799
    unrelated gold entries per translation is compared with f_C.

Every number is recomputed from the committed corpus; nothing is simulated.
Usage:
    python3 scripts/eval_fpr_gap_decomposition.py \\
        --folder ../paper/results/realmt_b2 --out ../paper/results/fpr_gap_decomposition
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import eval_e2e_fpr_calibration as E2E  # noqa: E402
from truthprint.multilingual import extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS, contract_digest  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

CONTRACT = "core6"
CONDS = ("ar", "de", "hi", "ko", "rt", "zh")


def q(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def evaluate(folder: Path) -> dict:
    gold, docs, docs_of, trs = E2E.load_closed(folder)
    fields = CONTRACTS[CONTRACT]
    gdig = {sid: contract_digest(g, fields) for sid, g in gold.items()}
    n_gold = len(gold)
    gold_count = Counter(gdig.values())
    # plug-in collision mass and bias-corrected pairwise collision probability
    # of the released 800-entry gold ledger that the null trials draw their
    # unrelated entries from (187 distinct core6 digests; App. Z.8)
    c_hat = sum(c * c for c in gold_count.values()) / (n_gold * n_gold)
    f_ledger = (n_gold * c_hat - 1.0) / (n_gold - 1.0)
    # nominal f_C from the 800-fact generator sample (seed 7) and its interval,
    # as reported in App. Z.5 (estimator_audit.json)
    nom = {}
    est_path = folder.parent / "estimator_audit.json"
    if est_path.exists():
        ea = json.loads(est_path.read_text(encoding="utf-8"))
        row = ea.get("contracts", {}).get(CONTRACT, {})
        nom = {"f_C": row.get("f_C"), "ci": row.get("ci", {})}
    f_c = float(nom.get("f_C") or f_ledger)

    n = len(trs)
    trials = n * (n_gold - 1)
    hits = 0
    hits_complete = 0
    hits_incomplete = 0
    n_complete = 0
    n_incomplete = 0
    missing_records = Counter()
    cond = defaultdict(lambda: {"translations": 0, "complete": 0, "incomplete": 0,
                                "hits": 0, "hits_complete": 0})
    for t in trs:
        c = t["transform_id"].rsplit("-", 1)[-1]
        lang = E2E._LANG[c]
        rec = extract_invariants(t["output_text"], lang)
        missing = [f for f in fields if rec.get(f) is None]
        d = contract_digest(rec, fields)
        own = 1 if gdig[t["sent_id"]] == d else 0
        h = gold_count.get(d, 0) - own
        hits += h
        cond[c]["translations"] += 1
        cond[c]["hits"] += h
        if missing:
            n_incomplete += 1
            hits_incomplete += h
            cond[c]["incomplete"] += 1
            missing_records["+".join(missing)] += 1
        else:
            n_complete += 1
            hits_complete += h
            cond[c]["complete"] += 1
            cond[c]["hits_complete"] += h

    fp_all, lo_all, hi_all = wilson_ci(hits, trials)
    complete_trials = n_complete * (n_gold - 1)
    fp_comp, lo_comp, hi_comp = wilson_ci(hits_complete, complete_trials)
    if hits_incomplete:
        fp_inc, lo_inc, hi_inc = wilson_ci(hits_incomplete, n_incomplete * (n_gold - 1))
    else:
        fp_inc, lo_inc, hi_inc = 0.0, 0.0, wilson_ci(0, n_incomplete * (n_gold - 1))[2]
    complete_share = n_complete / n
    incomplete_share = n_incomplete / n
    # realised end-to-end rate predicted by the nominal collision probability
    # with the measured share of complete records
    mixture = complete_share * f_c
    by_cond = {}
    for c in CONDS:
        v = cond[c]
        f_all = v["hits"] / (v["translations"] * (n_gold - 1))
        f_comp = v["hits_complete"] / (v["complete"] * (n_gold - 1)) if v["complete"] else 0.0
        by_cond[c] = {
            "translations": v["translations"],
            "complete": v["complete"],
            "incomplete": v["incomplete"],
            "complete_share": q(v["complete"] / v["translations"]),
            "hits": v["hits"],
            "hits_complete": v["hits_complete"],
            "sentence_fpr": q(f_all),
            "sentence_fpr_conditional_complete": q(f_comp),
        }

    return {
        "config": {
            "folder": folder.name,
            "contract": CONTRACT,
            "fields": list(fields),
            "parser_policy": "single (frozen Stage-2 lexicon, known language)",
            "n_gold_entries": n_gold,
            "unrelated_entries_per_translation": n_gold - 1,
            "complete_definition": "all six core6 fields read (no None); otherwise incomplete",
            "offline": True,
            "note": "re-scored from committed raw JSONL; no model, no network, no new label",
        },
        "core6": {
            "n_translations": n,
            "trials": trials,
            "hits_total": hits,
            "sentence_fpr": [q(fp_all), q(lo_all), q(hi_all)],
            "complete_records": n_complete,
            "complete_share": q(complete_share),
            "incomplete_records": n_incomplete,
            "incomplete_share": q(incomplete_share),
            "hits_complete": hits_complete,
            "hits_incomplete": hits_incomplete,
            "complete_trials": complete_trials,
            "fpr_conditional_complete": [q(fp_comp), q(lo_comp), q(hi_comp)],
            "fpr_incomplete": [q(fp_inc), q(lo_inc), q(hi_inc)],
            "released_ledger_c_hat": q(c_hat, 8),
            "released_ledger_pairwise_collision": q(f_ledger, 8),
            "nominal_f_C": q(f_c, 8),
            "nominal_f_C_ci95": [q(nom.get("ci", {}).get("f_C_lo", 0.0), 8),
                                  q(nom.get("ci", {}).get("f_C_hi", 0.0), 8)],
            "ratio_measured_to_f_C": q(fp_all / f_c, 4),
            "gap_absolute": q(f_c - fp_all, 7),
            "gap_relative": q(1.0 - fp_all / f_c, 4),
            "ratio_measured_to_ledger_collision": q(fp_all / f_ledger, 4),
            "gap_relative_to_ledger_collision": q(1.0 - fp_all / f_ledger, 4),
            "ratio_conditional_complete_to_f_C": q(fp_comp / f_c, 4),
            "ratio_conditional_complete_to_ledger_collision": q(fp_comp / f_ledger, 4),
            "mixture_prediction_complete_share_times_f_C": q(mixture, 7),
            "ratio_measured_to_mixture": q(fp_all / mixture, 4),
            "by_condition": by_cond,
        },
        "missing_field_combinations": dict(missing_records.most_common()),
    }


def render_md(res: dict) -> str:
    c = res["core6"]
    L = ["# FPR gap decomposition: measured id-addressed sentence FPR vs f_C", "",
         "Re-scored offline from `paper/results/realmt_b2` (single frozen Stage-2 parser, core6;",
         "no model, no network, no new label).", "",
         "| Quantity | Value |", "|---|---:|",
         f"| translations | {c['n_translations']} |",
         f"| unrelated-entry trials | {c['trials']:,} |",
         f"| accepts (hits) | {c['hits_total']:,} |",
         f"| measured sentence FPR [Wilson 95% CI] | {c['sentence_fpr'][0]:.6f} [{c['sentence_fpr'][1]:.6f}, {c['sentence_fpr'][2]:.6f}] |",
         f"| complete core6 records | {c['complete_records']} ({c['complete_share']:.4f}) |",
         f"| incomplete records (a field unread) | {c['incomplete_records']} ({c['incomplete_share']:.4f}) |",
         f"| hits from complete / incomplete records | {c['hits_complete']} / {c['hits_incomplete']} |",
         f"| FPR given a complete record [Wilson 95% CI] | {c['fpr_conditional_complete'][0]:.6f} [{c['fpr_conditional_complete'][1]:.6f}, {c['fpr_conditional_complete'][2]:.6f}] |",
         f"| released ledger plug-in collision mass c_hat | {c['released_ledger_c_hat']:.8f} |",
         f"| released ledger pairwise collision probability | {c['released_ledger_pairwise_collision']:.8f} |",
         f"| nominal f_C (generator sample, App. Z.5) | {c['nominal_f_C']:.8f} (95% CI [{c['nominal_f_C_ci95'][0]:.8f}, {c['nominal_f_C_ci95'][1]:.8f}]) |",
         f"| measured / nominal f_C | {c['ratio_measured_to_f_C']:.4f} |",
         f"| gap (nominal f_C - measured) | {c['gap_absolute']:.7f} ({c['gap_relative']*100:.2f}% below f_C) |",
         f"| measured / released-ledger collision | {c['ratio_measured_to_ledger_collision']:.4f} ({c['gap_relative_to_ledger_collision']*100:.2f}% below) |",
         f"| FPR given complete / nominal f_C | {c['ratio_conditional_complete_to_f_C']:.4f} |",
         f"| FPR given complete / released-ledger collision | {c['ratio_conditional_complete_to_ledger_collision']:.4f} |",
         f"| mixture prediction: complete_share x f_C | {c['mixture_prediction_complete_share_times_f_C']:.7f} |",
         f"| measured / mixture | {c['ratio_measured_to_mixture']:.4f} |",
         "", "## By condition", "",
         "| Cond | translations | complete | incomplete | hits | sentence FPR | FPR given complete |",
         "|---|---:|---:|---:|---:|---:|---:|"]
    for cname, v in c["by_condition"].items():
        L.append(f"| {cname} | {v['translations']} | {v['complete']} | {v['incomplete']} | "
                 f"{v['hits']} | {v['sentence_fpr']:.6f} | {v['sentence_fpr_conditional_complete']:.6f} |")
    L += ["", "## Missing-field combinations (incomplete records)", "",
          "| Missing fields | Count |", "|---|---:|"]
    for k, v in res["missing_field_combinations"].items():
        L.append(f"| {k} | {v} |")
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="../paper/results/realmt_b2")
    ap.add_argument("--out", default="../paper/results/fpr_gap_decomposition")
    args = ap.parse_args()
    res = evaluate(Path(args.folder))
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    print(json.dumps(res["core6"], indent=2)[:1200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
