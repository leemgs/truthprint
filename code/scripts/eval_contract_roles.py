#!/usr/bin/env python3
"""Contract-role comparison: pre-registered headline (cat4) vs post-hoc core6 (W1).

The ACL review (W1) objects that the headline numbers of the closed-domain
evaluation (document attribution 0.90--1.00, edit rejection 0.998) are the
post-hoc core6 contract, while the pre-registered held-out rule selects cat4.
This script re-derives, from the committed raw run ``paper/results/realmt_b2``
(no model, no network; the frozen Stage-2 lexicon and the same >=8/16 document
rule as ``eval_holdout_generalization.py``), the direct cat4-vs-core6 summary
quoted in the body table:

  in_sample   pooled sentence TPR with Wilson 95% CI over the 4,800
              sentence-condition items; document attribution at 8/16 pooled
              over the 300 (document, condition) units with a document-cluster
              bootstrap 95% CI (2,000 resamples, seed 20261224); the
              per-condition min/max; mean sentence rate and the one-bit loss
              L = -log2 TPR.
  floor       unbiased pairwise collision probability f_C on the 800-fact
              generator sample (seed 7, same estimator as App. floor) and its
              bits H2_o = -log2 f_C, next to the plug-in H2.
  null        per-document-pair false-attribution probability at the 8/16 and
              6/16 thresholds under
                - id-addressed verification (the ledger entry is supplied):
                  P[Bin(16, a) >= ceil(16 t)], a = f + (1-f) 2^-32
                  (Lemma 3 / Proposition 4);
                - id-free search (entry not supplied):
                  P[Bin(16, q) >= ceil(16 t)], q = 1 - (1-f)^16
                  (Proposition 4 majority tail).
  nested      the pre-registered 10-fold document nested rule re-run through
              ``eval_holdout_generalization.nested_doc_cv`` (cat4 in 9/10
              folds, held-out 298/300) and core6 fixed a priori with a nested
              threshold (6/16 in 10/10 folds, held-out 299/300).
  vocab       entity-vocabulary held-out sentence TPR (both entities / >=1
              entity held out), re-scored through
              ``eval_holdout_generalization.vocab_holdout``.

Usage:
    python3 scripts/eval_contract_roles.py --out ../paper/results/contract_roles
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import eval_holdout_generalization as HG  # noqa: E402

ROLES = ("cat4", "core6", "full9")
SEED = 20261224
BOOT = 2000
TAU = 32
N = 16


def q(x: float) -> float:
    return round(float(x), 6)


def binom_tail(n: int, p: float, k: int) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def id_addressed_null(f: float, threshold: float, n: int = N, tau: int = TAU) -> float:
    """P[Bin(n, a) >= ceil(n t)] with a = f + (1-f) 2^-tau (entry supplied)."""
    a = f + (1.0 - f) * (2.0 ** -tau)
    k = int(math.ceil(threshold * n - 1e-9))
    return binom_tail(n, a, k)


def id_free_null(f: float, threshold: float, n: int = N) -> float:
    """P[Bin(n, q) >= ceil(n t)] with q = 1 - (1-f)^n (Proposition 4 tail)."""
    qq = 1.0 - (1.0 - f) ** n
    k = int(math.ceil(threshold * n - 1e-9))
    return binom_tail(n, qq, k)


def contract_metrics(flags, docs, fact_h2, conds=HG.CONDS):
    s_ok = sum(sum(1 for v in flags[cond].values() if v) for cond in conds)
    s_n = sum(len(flags[cond]) for cond in conds)
    per = HG.doc_attribution(flags, docs, 0.5)
    docvals = {}
    for (d, cond), v in per.items():
        if cond in conds:
            docvals.setdefault(d, []).append(1.0 if v else 0.0)
    flat = [v for vals in docvals.values() for v in vals]
    ci = HG.cluster_boot_mean_by_doc(docvals, seed=SEED, resamples=BOOT)
    per_cond = {cond: q(sum(1 for (d, k), v in per.items() if k == cond and v) /
                        max(1, sum(1 for (d, k) in per if k == cond))) for cond in conds}
    bm = HG.budget_metrics(flags, conds)
    f = fact_h2["collision_prob"]
    return {
        "sentence_tpr_pooled": q(s_ok / s_n),
        "sentence_tpr_wilson": HG.wilson(s_ok, s_n),
        "n_sentence_condition_items": s_n,
        "doc_attribution_pooled": q(sum(flat) / len(flat)),
        "doc_attribution_cluster_boot_ci": ci,
        "n_doc_condition_units": len(flat),
        "doc_attribution_per_condition": per_cond,
        "doc_attribution_min_condition": q(min(per_cond.values())),
        "doc_attribution_max_condition": q(max(per_cond.values())),
        "mean_sentence_tpr": bm["mean_sentence_tpr"],
        "loss_mean": bm["loss_mean"],
        "loss_max": bm["loss_max"],
        "floor": {
            "collision_prob": f,
            "H2_bits_plugin": fact_h2["H2_bits"],
            "H2_bits_unbiased": q(-math.log2(f)),
            "distinct": fact_h2["distinct"],
        },
        "doc_null_per_pair": {
            "id_addressed_8_16": id_addressed_null(f, 0.5),
            "id_free_8_16": id_free_null(f, 0.5),
            "id_addressed_6_16": id_addressed_null(f, 0.375),
            "id_free_6_16": id_free_null(f, 0.375),
            "id_addressed_9_16": id_addressed_null(f, 0.5625),
            "id_free_9_16": id_free_null(f, 0.5625),
        },
        "sentence_fpr_a_tau": q(f + (1.0 - f) * (2.0 ** -TAU)),
    }


def evaluate() -> dict:
    facts, docs, texts, _en = HG.load_closed()
    field_ok = HG.field_ok_for(facts, texts)
    flags = {c: HG.contract_ok(field_ok, HG.ALL_CONTRACTS[c]) for c in HG.CONTRACT_ORDER}
    fact_h2 = HG.contract_floors()

    out = {
        "config": {
            "run": "paper/results/realmt_b2",
            "seed": SEED,
            "bootstrap_resamples": BOOT,
            "tau": TAU,
            "doc_len": N,
            "doc_threshold": 0.5,
            "contracts": list(ROLES),
            "source": "code/scripts/eval_contract_roles.py (offline re-score; no model, no network)",
        },
        "contracts": {c: contract_metrics(flags[c], docs, fact_h2[c]) for c in ROLES},
    }

    nested = HG.nested_doc_cv(facts, docs, flags, fact_h2)
    fixed6 = HG.nested_fixed_contract_threshold(facts, docs, flags, fact_h2, contract="core6")
    lolo = HG.nested_lolo(facts, docs, flags, fact_h2)
    out["nested"] = {
        "selection_counts": nested["selection_counts"],
        "heldout_doc_attribution": nested["heldout_doc_attribution"],
        "heldout_sentence_tpr_of_selected": nested["heldout_sentence_tpr_of_selected"],
        "in_sample_oracle_same_rule": nested["in_sample_oracle_same_rule"],
        "selection_optimism": nested["selection_optimism"],
        "core6_fixed_a_priori": {
            "threshold_counts": fixed6["threshold_counts"],
            "heldout_doc_attribution": fixed6["heldout_doc_attribution"],
        },
        "leave_one_language_out": {
            "selection_counts": lolo["selection_counts"],
            "heldout_doc_attribution_mean_over_languages": lolo["heldout_doc_attribution_mean_over_languages"],
            "heldout_doc_attribution_min": lolo["heldout_doc_attribution_min"],
            "heldout_doc_attribution_max": lolo["heldout_doc_attribution_max"],
        },
    }

    vocab = HG.vocab_holdout(facts, docs, texts)
    out["vocab_holdout"] = {
        "id": {"sentence_tpr": vocab["id"]["sentence_tpr"],
               "sentence_tpr_wilson": vocab["id"]["sentence_tpr_wilson"]},
        "ood_both_entities": {"sentence_tpr": vocab["ood_both_entities"]["sentence_tpr"],
                              "sentence_tpr_wilson": vocab["ood_both_entities"]["sentence_tpr_wilson"]},
        "ood_any": {"sentence_tpr": vocab["ood_any"]["sentence_tpr"],
                    "sentence_tpr_wilson": vocab["ood_any"]["sentence_tpr_wilson"]},
        "ood_one_entity": {"sentence_tpr": vocab["ood_one_entity"]["sentence_tpr"],
                           "sentence_tpr_wilson": vocab["ood_one_entity"]["sentence_tpr_wilson"]}, 
    }
    return out


def _pct(x: float) -> str:
    return f"{100 * x:.3g}%"


def render(res: dict) -> str:
    c4, c6, f9 = (res["contracts"][c] for c in ROLES)

    def row(label, key, sub=None):
        vals = []
        for c in ROLES:
            v = res["contracts"][c][key]
            if sub is not None:
                v = v[sub]
            vals.append(v)
        return "| " + label + " | " + " | ".join(str(v) for v in vals) + " |"

    L = [
        "# Contract roles: pre-registered headline (cat4) vs post-hoc exploratory (core6)",
        "",
        "Offline re-score from `paper/results/realmt_b2` (4,800 NLLB translations, 50 docs x 16 "
        "sentences, six conditions; frozen Stage-2 lexicon; >=8/16 document rule); "
        f"seed {SEED}, {BOOT} document-cluster bootstrap resamples. No model, no network.",
        "",
        "## In-sample (all 4,800 translations)",
        "",
        "| quantity | cat4 (pre-registered) | core6 (post hoc) | full9 |",
        "|---|---:|---:|---:|",
        row("sentence TPR pooled", "sentence_tpr_pooled"),
        "| sentence TPR Wilson 95% CI | " + " | ".join(
            "[" + ", ".join(f"{x:.3f}" for x in res["contracts"][c]["sentence_tpr_wilson"][1:]) + "]"
            for c in ROLES) + " |",
        row("document attribution (8/16)", "doc_attribution_pooled"),
        "| doc cluster-bootstrap 95% CI | " + " | ".join(
            "[" + ", ".join(f"{x:.3f}" for x in res["contracts"][c]["doc_attribution_cluster_boot_ci"][1:]) + "]"
            for c in ROLES) + " |",
        row("doc attribution min condition", "doc_attribution_min_condition"),
        row("doc attribution max condition", "doc_attribution_max_condition"),
        row("mean sentence TPR", "mean_sentence_tpr"),
        row("loss mean (bits)", "loss_mean"),
        row("loss max (bits)", "loss_max"),
        "",
        "## Contract floor and per-pair document nulls",
        "",
        "| quantity | cat4 | core6 | full9 |",
        "|---|---:|---:|---:|",
        row("f_C (unbiased collision probability)", "floor", "collision_prob"),
        row("H2 plug-in (bits)", "floor", "H2_bits_plugin"),
        row("H2 unbiased = -log2 f_C (bits)", "floor", "H2_bits_unbiased"),
        row("id-addressed null / pair, 8/16", "doc_null_per_pair", "id_addressed_8_16"),
        row("id-free null / pair, 8/16", "doc_null_per_pair", "id_free_8_16"),
        row("id-addressed null / pair, 6/16", "doc_null_per_pair", "id_addressed_6_16"),
        row("id-free null / pair, 6/16", "doc_null_per_pair", "id_free_6_16"),
        "",
        "## Pre-registered nested selection (10 document folds)",
        "",
        f"- selections: {res['nested']['selection_counts']}",
        f"- held-out document attribution: {res['nested']['heldout_doc_attribution']['hits']}/"
        f"{res['nested']['heldout_doc_attribution']['n_doc_condition_units']} = "
        f"{res['nested']['heldout_doc_attribution']['pooled']:.4f}, cluster-bootstrap 95% CI "
        f"[{res['nested']['heldout_doc_attribution']['cluster_boot_ci'][1]:.4f}, "
        f"{res['nested']['heldout_doc_attribution']['cluster_boot_ci'][2]:.4f}]",
        f"- held-out sentence TPR of the selected contract: "
        f"{res['nested']['heldout_sentence_tpr_of_selected']['pooled']:.4f} (Wilson "
        f"[{res['nested']['heldout_sentence_tpr_of_selected']['wilson'][1]:.4f}, "
        f"{res['nested']['heldout_sentence_tpr_of_selected']['wilson'][2]:.4f}])",
        f"- in-sample oracle of the same rule: {res['nested']['in_sample_oracle_same_rule']}",
        f"- selection optimism: {res['nested']['selection_optimism']}",
        f"- core6 fixed a priori, threshold nested: thresholds "
        f"{res['nested']['core6_fixed_a_priori']['threshold_counts']}, held-out "
        f"{res['nested']['core6_fixed_a_priori']['heldout_doc_attribution']['hits']}/"
        f"{res['nested']['core6_fixed_a_priori']['heldout_doc_attribution']['n']} = "
        f"{res['nested']['core6_fixed_a_priori']['heldout_doc_attribution']['pooled']:.4f}, CI "
        f"[{res['nested']['core6_fixed_a_priori']['heldout_doc_attribution']['cluster_boot_ci'][1]:.4f}, "
        f"{res['nested']['core6_fixed_a_priori']['heldout_doc_attribution']['cluster_boot_ci'][2]:.4f}]",
        f"- leave-one-language-out: {res['nested']['leave_one_language_out']['selection_counts']}, "
        f"mean {res['nested']['leave_one_language_out']['heldout_doc_attribution_mean_over_languages']:.4f} "
        f"(min {res['nested']['leave_one_language_out']['heldout_doc_attribution_min']:.2f})",
        "",
        "## Entity-vocabulary held-out (sentence TPR; Wilson 95% CI)",
        "",
        "| subset | cat4 | core6 | full9 |",
        "|---|---:|---:|---:|",
    ]
    for subset, label in (("id", "in-vocabulary (ID)"), ("ood_both_entities", "OOD, both entities held out"),
                          ("ood_any", "OOD, at least one entity held out (pooled)"),
                          ("ood_one_entity", "OOD, exactly one entity held out (subgroup)")):
        cells = []
        for c in ROLES:
            v = res["vocab_holdout"][subset]["sentence_tpr"][c]
            lo, hi = res["vocab_holdout"][subset]["sentence_tpr_wilson"][c][1:]
            cells.append(f"{v:.4f} [{lo:.4f}, {hi:.4f}]")
        L.append(f"| {label} | " + " | ".join(cells) + " |")
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "paper" / "results" / "contract_roles"))
    args = ap.parse_args()
    res = evaluate()
    base = Path(args.out)
    base.parent.mkdir(parents=True, exist_ok=True)
    base.with_suffix(".json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    base.with_suffix(".md").write_text(render(res), encoding="utf-8")
    print(f"[written] {base.with_suffix('.json')} and .md")
    c4, c6 = res["contracts"]["cat4"], res["contracts"]["core6"]
    print(f"cat4: sent {c4['sentence_tpr_pooled']:.6f} {c4['sentence_tpr_wilson']} doc {c4['doc_attribution_pooled']:.6f} "
          f"{c4['doc_attribution_cluster_boot_ci']} f {c4['floor']['collision_prob']:.6f}")
    print(f"core6: sent {c6['sentence_tpr_pooled']:.6f} {c6['sentence_tpr_wilson']} doc {c6['doc_attribution_pooled']:.6f} "
          f"{c6['doc_attribution_cluster_boot_ci']} f {c6['floor']['collision_prob']:.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
