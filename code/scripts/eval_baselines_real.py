#!/usr/bin/env python3
"""Score a real head-to-head baseline comparison on real-MT output (review W4).

The diagnostic simulator (``scripts/eval_baselines.py``, paper Appendix A) is
explicitly *not* a benchmark and must not rank methods. This scorer instead
consumes **real detector outputs** produced by official/self-contained baseline
implementations on the *same* watermark -> real-NLLB-translation pipeline used
for Truthprint, and builds an apples-to-apples comparison at a common operating
point.

It reads ``05_baseline_outputs.jsonl`` (schema in ``handoff/W4_SCHEMA_KO.md``),
one record per (method, unit, condition, watermarked?) with a detector
``score``. For each method it calibrates a decision threshold at a target FPR
on the null (``watermarked=false``) population, then reports, per condition:

  * TPR at the target FPR (Wilson 95% CI);
  * TPR at a secondary 5% FPR operating point (Wilson 95% CI);
  * ROC-AUC (Mann--Whitney; bootstrap 95% CI) and PR-AUC / average precision
    (bootstrap 95% CI) from watermarked-vs-null scores -- both threshold-free;
  * with ``robustness.json``, the threshold-free and calibration-aware view:
    a bootstrap of the empirical 1% FPR threshold (it is an order statistic of
    the null pool, so on N=350 nulls one draw can move it by a large step), a
    joint bootstrap CI that resamples *both* the null pool and the positives,
    TPR at fixed theoretical z thresholds (2.326 = one-sided 1% under N(0,1),
    1.645 = 5%), exact paired McNemar tests between conditions on the same
    documents, and a threshold-sensitivity grid.

If a Truthprint provenance results file is given (``--truthprint``), its
meaning-digest sentence-level TPR / document attribution are merged into the
same table so the token- and embedding-level baselines can be read next to the
meaning-layer method at their respective measured operating points.

Usage:
    python3 scripts/eval_baselines_real.py 05_baseline_outputs.jsonl \\
        [--truthprint paper/results/provenance_realmt.json] \\
        [--fpr 0.01] [--resamples 1000] [--seed 13] \\
        [--run-config run_config.json] [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.stats import wilson_ci

# Canonical condition order for the comparison table.
CONDITIONS = ["clean", "rt", "ko", "hi", "zh", "ar", "de"]
COND_LABEL = {"clean": "clean", "rt": "EN round-trip", "ko": "EN->KO",
              "hi": "EN->HI", "zh": "EN->ZH", "ar": "EN->AR", "de": "EN->DE"}
# One-sided Gaussian thresholds used as fixed, sample-independent operating
# points (Phi^{-1}(1 - fpr)); no scipy dependency.
Z_1PCT = 2.3263478740408408
Z_5PCT = 1.6448536269514722
SECONDARY_FPR = 0.05


def _read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip()]


def _threshold_at_fpr(null_scores: list[float], fpr: float) -> float:
    """Smallest threshold t such that P(null > t) <= fpr.

    With ``s`` the sorted null scores and ``k = floor(fpr * n)``, the decision
    ``score > t`` must leave at most ``k`` nulls above ``t``; the smallest such
    cut is the ``(k+1)``-th largest null score. Ties are handled because the
    comparison is strict: every null equal to the cut is not counted above it.
    """
    if not null_scores:
        return float("inf")
    s = sorted(null_scores)
    n = len(s)
    k = int(fpr * n)
    return s[n - k - 1] if k < n else s[0]


def _auc(pos: list[float], neg: list[float]) -> float:
    """Mann--Whitney U / |pos||neg| = P(pos > neg) with 0.5 ties."""
    if not pos or not neg:
        return float("nan")
    wins = 0.0
    for a in pos:
        for b in neg:
            if a > b:
                wins += 1.0
            elif a == b:
                wins += 0.5
    return wins / (len(pos) * len(neg))


def _pr_auc(pos: list[float], neg: list[float]) -> float:
    """Average precision (area under the precision-recall curve).

    Sums precision at each positive, weighting tied scores as one threshold so
    the value does not depend on the order of equal scores.
    """
    if not pos or not neg:
        return float("nan")
    pairs = sorted([(s, 1) for s in pos] + [(s, 0) for s in neg],
                   key=lambda t: -t[0])
    tp = fp = 0
    total = 0.0
    i, n = 0, len(pairs)
    while i < n:
        j = i
        while j < n and pairs[j][0] == pairs[i][0]:
            j += 1
        gpos = sum(p[1] for p in pairs[i:j])
        gneg = (j - i) - gpos
        tp += gpos
        fp += gneg
        total += gpos * (tp / (tp + fp))
        i = j
    return total / len(pos)


def _auc_bootstrap_ci(pos, neg, resamples=1000, seed=13):
    if not pos or not neg:
        return (float("nan"), float("nan"), float("nan"))
    rng = random.Random(seed)
    point = _auc(pos, neg)
    boot = []
    for _ in range(resamples):
        p = [pos[rng.randrange(len(pos))] for _ in pos]
        q = [neg[rng.randrange(len(neg))] for _ in neg]
        boot.append(_auc(p, q))
    boot.sort()
    lo = boot[int(0.025 * len(boot))]
    hi = boot[int(0.975 * len(boot)) - 1]
    return (point, lo, hi)


def _pr_auc_bootstrap_ci(pos, neg, resamples=1000, seed=13):
    if not pos or not neg:
        return (float("nan"), float("nan"), float("nan"))
    rng = random.Random(seed)
    point = _pr_auc(pos, neg)
    boot = []
    for _ in range(resamples):
        p = [pos[rng.randrange(len(pos))] for _ in pos]
        q = [neg[rng.randrange(len(neg))] for _ in neg]
        boot.append(_pr_auc(p, q))
    boot.sort()
    lo = boot[int(0.025 * len(boot))]
    hi = boot[int(0.975 * len(boot)) - 1]
    return (point, lo, hi)


def _threshold_bootstrap(null_scores, fpr=0.01, resamples=1000, seed=13):
    """Sampling distribution of the empirical threshold at a target FPR.

    Resamples the null pool with replacement; shows how far an order-statistic
    threshold can move between runs that draw a fresh null pool.
    """
    rng = random.Random(seed)
    n = len(null_scores)
    ths = []
    for _ in range(resamples):
        sample = [null_scores[rng.randrange(n)] for _ in range(n)]
        ths.append(_threshold_at_fpr(sample, fpr))
    ths.sort()
    return {"resamples": resamples, "seed": seed,
            "median": ths[len(ths) // 2],
            "ci95": [ths[int(0.025 * resamples)],
                     ths[int(0.975 * resamples) - 1]]}


def _joint_tpr_bootstrap(pos_by_cond, null_scores, fpr=0.01,
                         resamples=1000, seed=13):
    """Bootstrap CI for TPR@FPR that also resamples the threshold calibration.

    Each replicate resamples the pooled null scores (recomputing the threshold)
    and the positives of every condition. Unlike a Wilson interval on a fixed
    threshold, this includes the uncertainty of the empirical operating point.
    """
    rng = random.Random(seed)
    n_null = len(null_scores)
    conds = [c for c in CONDITIONS if c in pos_by_cond]
    boot = {c: [] for c in conds}
    for _ in range(resamples):
        sample = [null_scores[rng.randrange(n_null)] for _ in range(n_null)]
        thr = _threshold_at_fpr(sample, fpr)
        for c in conds:
            pos = pos_by_cond[c]
            ps = [pos[rng.randrange(len(pos))] for _ in pos]
            boot[c].append(sum(1 for x in ps if x > thr) / len(ps))
    return {c: sorted(boot[c]) for c in conds}


def _mcnemar_exact(a: list[bool], b: list[bool]) -> dict:
    """Exact two-sided McNemar test on paired binary outcomes."""
    a_only = sum(1 for x, y in zip(a, b) if x and not y)
    b_only = sum(1 for x, y in zip(a, b) if (not x) and y)
    n = a_only + b_only
    if n == 0:
        return {"a_only": 0, "b_only": 0, "n_discordant": 0, "p_value": 1.0}
    tail = sum(comb(n, k) for k in range(0, min(a_only, b_only) + 1))
    p = min(1.0, 2.0 * tail / (2 ** n))
    return {"a_only": a_only, "b_only": b_only, "n_discordant": n, "p_value": p}


def score(records: list[dict], fpr: float = 0.01, resamples: int = 1000,
          seed: int = 13) -> dict:
    by_method = defaultdict(list)
    for r in records:
        by_method[r["method"]].append(r)

    out = {"target_fpr": fpr, "methods": {}}
    for method, recs in by_method.items():
        null_scores = [float(r["score"]) for r in recs if not r["watermarked"]]
        thr = _threshold_at_fpr(null_scores, fpr)
        thr_sec = _threshold_at_fpr(null_scores, SECONDARY_FPR)
        conds = {}
        for cond in CONDITIONS:
            pos = [float(r["score"]) for r in recs
                   if r["watermarked"] and r.get("condition") == cond]
            neg = [float(r["score"]) for r in recs
                   if not r["watermarked"] and r.get("condition") == cond] or null_scores
            if not pos:
                continue
            tp = sum(1 for x in pos if x > thr)
            tpr = wilson_ci(tp, len(pos))
            auc = _auc_bootstrap_ci(pos, neg, resamples=resamples, seed=seed)
            pr_auc = _pr_auc_bootstrap_ci(pos, neg, resamples=resamples, seed=seed)
            tp5 = sum(1 for x in pos if x > thr_sec)
            tpr5 = wilson_ci(tp5, len(pos))
            conds[cond] = {"tpr_at_fpr": tpr, "n_pos": len(pos),
                           "roc_auc": auc, "pr_auc": pr_auc,
                           "tpr_at_5pct_fpr": tpr5}
        out["methods"][method] = {
            "impl": recs[0].get("impl", ""),
            "threshold": thr,
            "threshold_5pct_fpr": thr_sec,
            "n_null": len(null_scores),
            "conditions": conds,
        }
    return out


def robustness(records: list[dict], fpr: float = 0.01, resamples: int = 1000,
               seed: int = 13) -> dict:
    """Calibration-aware robustness summary for every method with null scores."""
    by_method = defaultdict(list)
    for r in records:
        by_method[r["method"]].append(r)

    out = {"target_fpr": fpr, "secondary_fpr": SECONDARY_FPR,
           "resamples": resamples, "seed": seed, "methods": {}}
    for method in sorted(by_method):
        recs = by_method[method]
        null_scores = [float(r["score"]) for r in recs if not r["watermarked"]]
        if not null_scores:
            continue
        thr = _threshold_at_fpr(null_scores, fpr)
        thr5 = _threshold_at_fpr(null_scores, SECONDARY_FPR)
        pos_by_cond, neg_by_cond, doc_scores = {}, {}, {}
        for cond in CONDITIONS:
            pos_recs = [r for r in recs if r["watermarked"]
                        and r.get("condition") == cond]
            if not pos_recs:
                continue
            pos_by_cond[cond] = [float(r["score"]) for r in pos_recs]
            neg_by_cond[cond] = [float(r["score"]) for r in recs
                                 if not r["watermarked"]
                                 and r.get("condition") == cond] or null_scores
            doc_scores[cond] = {r["doc_id"]: float(r["score"]) for r in pos_recs}

        joint = _joint_tpr_bootstrap(pos_by_cond, null_scores, fpr=fpr,
                                     resamples=resamples, seed=seed)
        conds = {}
        for cond, pos in pos_by_cond.items():
            neg = neg_by_cond[cond]
            jb = sorted(joint[cond])
            tpr = wilson_ci(sum(x > thr for x in pos), len(pos))
            conds[cond] = {
                "tpr_at_1pct_fpr": tpr,
                "tpr_at_1pct_fpr_joint_ci": [tpr[0],
                                             jb[int(0.025 * len(jb))],
                                             jb[int(0.975 * len(jb)) - 1]],
                "tpr_at_5pct_fpr": wilson_ci(sum(x > thr5 for x in pos), len(pos)),
                "tpr_at_fixed_z_1pct": wilson_ci(sum(x > Z_1PCT for x in pos), len(pos)),
                "tpr_at_fixed_z_5pct": wilson_ci(sum(x > Z_5PCT for x in pos), len(pos)),
                "roc_auc": _auc_bootstrap_ci(pos, neg, resamples=resamples, seed=seed),
                "pr_auc": _pr_auc_bootstrap_ci(pos, neg, resamples=resamples, seed=seed),
            }

        paired = {}
        if "rt" in doc_scores:
            rt = doc_scores["rt"]
            for cond in ("ko", "hi", "zh", "ar", "de"):
                if cond not in doc_scores:
                    continue
                shared = sorted(set(rt) & set(doc_scores[cond]))
                a = [rt[d] > thr for d in shared]
                b = [doc_scores[cond][d] > thr for d in shared]
                paired[f"rt_vs_{cond}"] = {"n_docs": len(shared),
                                           **_mcnemar_exact(a, b)}

        grid = [1.5, Z_5PCT, 1.9, 2.0, Z_1PCT, 2.5, 2.8, 3.0]
        sensitivity = {f"{t:.3f}": {c: sum(x > t for x in pos) / len(pos)
                                    for c, pos in pos_by_cond.items()}
                       for t in grid}

        out["methods"][method] = {
            "n_null": len(null_scores),
            "threshold": thr,
            "threshold_5pct_fpr": thr5,
            "threshold_bootstrap": _threshold_bootstrap(null_scores, fpr=fpr,
                                                         resamples=resamples, seed=seed),
            "conditions": conds,
            "paired_mcnemar_doc_level": paired,
            "threshold_sensitivity": sensitivity,
        }
    return out


def merge_truthprint(out: dict, prov_path: Path, contract: str = "core6") -> None:
    """Add Truthprint meaning-digest rows from a provenance results file."""
    prov = json.loads(prov_path.read_text(encoding="utf-8"))
    c = prov.get("contracts", {}).get(contract)
    if not c:
        return
    conds = {}
    for tag, cd in c.get("conditions", {}).items():
        # provenance uses 'rt' for round-trip; map straight through
        stpr = cd.get("sentence_tpr")
        doc = cd.get("document_attribution")
        if stpr is None:
            continue
        conds[tag] = {"tpr_at_fpr": stpr, "n_pos": cd.get("n_sent"),
                      "doc_attribution": doc, "roc_auc": None}
    out["methods"][f"Truthprint (meaning-digest, {contract})"] = {
        "impl": "meaning-digest provenance; operating FP = contract-collision "
                "floor (~5e-3 core6), not a 1% threshold",
        "threshold": None, "n_null": None, "conditions": conds,
        "note": "authentication (MAC-style), not a tunable score; shown at its "
                "own measured operating point",
    }


def _fmt_cell(cond_data: dict) -> str:
    t = cond_data.get("tpr_at_fpr")
    if not t:
        return "---"
    return f"{t[0]:.3f}"


def _fmt_md(out: dict) -> str:
    methods = list(out["methods"].keys())
    present = [c for c in CONDITIONS
               if any(c in out["methods"][m]["conditions"] for m in methods)]
    lines = [
        "# Real head-to-head baseline comparison on real MT (W4)",
        "",
        f"TPR at {out['target_fpr']*100:.0f}% FPR after real NLLB translation. "
        "Baselines calibrated per method on their null population; Truthprint "
        "shown at its own measured operating point (contract-collision floor, "
        "not a tunable threshold). This is the real-data replacement for the "
        "diagnostic simulator, which must not be used to rank methods.",
        "",
        "| Method | " + " | ".join(COND_LABEL[c] for c in present) + " |",
        "|---|" + "|".join("---" for _ in present) + "|",
    ]
    for m in methods:
        cells = []
        for c in present:
            cd = out["methods"][m]["conditions"].get(c)
            cells.append(_fmt_cell(cd) if cd else "---")
        lines.append(f"| {m} | " + " | ".join(cells) + " |")
    lines += ["", f"_Implementations:_ " + "; ".join(
        f"**{m}**: {out['methods'][m]['impl']}" for m in methods)]
    lines += ["",
              "Threshold-free metrics (ROC-AUC, PR-AUC), TPR at 5% FPR, a "
              "bootstrap of the 1% FPR threshold, a joint bootstrap CI that "
              "resamples both null and positive draws, fixed-z operating "
              "points and exact paired McNemar tests are written to "
              "`robustness.json` next to this file."]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("baseline_outputs", help="05_baseline_outputs.jsonl")
    ap.add_argument("--truthprint", default=None,
                    help="provenance results JSON to merge (optional)")
    ap.add_argument("--contract", default="core6")
    ap.add_argument("--fpr", type=float, default=0.01)
    ap.add_argument("--resamples", type=int, default=1000,
                    help="bootstrap resamples for CIs and robustness summaries")
    ap.add_argument("--seed", type=int, default=13,
                    help="RNG seed for the bootstrap (deterministic output)")
    ap.add_argument("--run-config", default=None,
                    help="run_config.json from the notebook (git SHA, config hash) "
                         "to embed in the output JSON")
    ap.add_argument("--no-robustness", action="store_true",
                    help="skip robustness.json")
    ap.add_argument("--out", default=None, help="output directory")
    args = ap.parse_args()

    records = _read_jsonl(Path(args.baseline_outputs))
    out = score(records, fpr=args.fpr, resamples=args.resamples, seed=args.seed)
    if args.run_config:
        out["run"] = json.loads(Path(args.run_config).read_text(encoding="utf-8"))
    if args.truthprint:
        merge_truthprint(out, Path(args.truthprint), contract=args.contract)
    rob = None if args.no_robustness else robustness(
        records, fpr=args.fpr, resamples=args.resamples, seed=args.seed)

    md = _fmt_md(out)
    print(md)
    if args.out:
        d = Path(args.out)
        d.mkdir(parents=True, exist_ok=True)
        (d / "baselines_real.json").write_text(json.dumps(out, indent=2),
                                               encoding="utf-8")
        (d / "baselines_real.md").write_text(md, encoding="utf-8")
        print(f"[wrote] {d/'baselines_real.json'} and {d/'baselines_real.md'}")
        if rob is not None:
            (d / "robustness.json").write_text(json.dumps(rob, indent=2),
                                               encoding="utf-8")
            print(f"[wrote] {d/'robustness.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
