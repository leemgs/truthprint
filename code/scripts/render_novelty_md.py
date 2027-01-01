#!/usr/bin/env python3
"""Render markdown summaries for the three 2026-12-24 novelty result files.

Reads ``paper/results/holdout_generalization.json``,
``paraphrase_baselines.json`` and ``cluster_bootstrap.json`` and writes the
matching ``.md`` next to each (repo convention: one json + one md per result).
Deterministic; no model.
"""
from __future__ import annotations

import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def load(name):
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def ci(c):
    return f"[{c[1]:.4f}, {c[2]:.4f}]"


def render_holdout(d):
    L = ["# Held-out, nested, and out-of-vocabulary generalization (W1/W2/Q3)", ""]
    L.append("Offline re-extraction from `paper/results/realmt_b2` (800 facts, 4,800 NLLB translations, "
             "50 docs x 16 sentences) and `paper/results/open_domain` (120 sentences, 12 docs). "
             f"Seed {d['config']['seed']}; {d['config']['bootstrap_resamples']} document-cluster bootstrap resamples.")
    L += ["", "## Contract floors (800-fact generator sample, seed 7; same estimator as contract_ablation)", "",
          "| contract | fields | distinct | H2 (bits) | f (unbiased) |", "|---|---|---:|---:|---:|"]
    for c in ("cat4", "cat6", "core6", "robust7", "full9"):
        x = d["contracts"][c]
        L.append(f"| {c} | {'+'.join(x['fields'])} | {x['distinct']} | {x['H2_bits']} | {x['collision_prob']} |")
    L += ["", "## In-sample (all 4,800 translations, threshold 8/16)", "",
          "| contract | mean sentence TPR | L_max | doc attribution @0.5 | doc @0.375 |", "|---|---:|---:|---:|---:|"]
    for c in ("cat4", "cat6", "core6", "robust7", "full9"):
        s = d["in_sample"][c]
        L.append(f"| {c} | {s['mean_sentence_tpr']} | {s['loss_max']} | "
                 f"{s['doc_attribution']['0.5']['pooled']} | {s['doc_attribution']['0.375']['pooled']} |")
    n = d["nested_doc_cv"]
    L += ["", "## Nested selection (pre-registered rule)", "",
          f"Rule: {n['rule']}", "",
          f"- selections over 10 document folds: {n['selection_counts']}",
          f"- held-out document attribution: **{n['heldout_doc_attribution']['pooled']}** "
          f"({n['heldout_doc_attribution']['hits']}/{n['heldout_doc_attribution']['n_doc_condition_units']}), "
          f"cluster-bootstrap 95% CI {n['heldout_doc_attribution']['cluster_boot_ci']}",
          f"- held-out sentence TPR of the selected contract: {n['heldout_sentence_tpr_of_selected']['pooled']} "
          f"Wilson {n['heldout_sentence_tpr_of_selected']['wilson']}",
          f"- in-sample oracle (same rule on all data): {n['in_sample_oracle_same_rule']}; "
          f"selection optimism {n['selection_optimism']}", "",
          "| fold | chosen contract | threshold | held-out doc attribution | held-out sentence TPR |", "|---|---|---:|---:|---:|"]
    for f in n["folds"]:
        L.append(f"| {f['fold']} | {f['chosen']['contract']} | {f['chosen']['threshold']} | "
                 f"{f['heldout_doc_attribution']} | {f['heldout_sentence_tpr']} |")
    ss = d.get("nested_doc_cv_split_sensitivity")
    if ss:
        ref, rs = ss["reference_systematic_split"], ss["random_splits"]
        lodo = ss["leave_one_document_out"]
        L += ["", "### Sensitivity of the nested estimate to the fold assignment (2027-01-01)", "",
              f"- design: {ss['design']}",
              f"- reference systematic split (the paper's): {ref['hits']}/{ss['n_units_per_split']} "
              f"({ref['pooled']}), selections {ref['selection_counts']}",
              f"- {ss['n_splits']} random 10-fold partitions: pooled held-out document attribution mean "
              f"{rs['pooled_mean']}, SD {rs['pooled_sd']}, range {rs['pooled_min']}--{rs['pooled_max']} "
              f"(p2.5 {rs['pooled_p2_5']}, p97.5 {rs['pooled_p97_5']}); splits below 0.9933: "
              f"{rs['splits_below_0.9933']}/{ss['n_splits']}; selection patterns over the 2,000 fold fits: "
              f"{rs['selection_pattern_counts']}",
              f"- leave-one-document-out ({lodo['n_folds']} folds): pooled held-out attribution "
              f"{lodo['heldout_doc_attribution']['pooled']} "
              f"({lodo['heldout_doc_attribution']['hits']}/{lodo['heldout_doc_attribution']['n']}), "
              f"selections {lodo['selection_counts']}"]
    lo = d["nested_lolo"]
    L += ["", "### Leave-one-language-out nested selection", "",
          f"- selections: {lo['selection_counts']}; held-out doc attribution mean {lo['heldout_doc_attribution_mean_over_languages']} "
          f"(min {lo['heldout_doc_attribution_min']}, max {lo['heldout_doc_attribution_max']})", "",
          "| held-out language | chosen | threshold | doc attribution | sentence TPR |", "|---|---|---:|---:|---:|"]
    for r in lo["rows"]:
        L.append(f"| {r['held_out_condition']} | {r['chosen']['contract']} | {r['chosen']['threshold']} | "
                 f"{r['heldout_doc_attribution']} | {r['heldout_sentence_tpr']} |")
    fx = d["nested_fixed_core6_threshold"]
    L += ["", "### core6 fixed a priori, threshold nested", "",
          f"- thresholds chosen: {fx['threshold_counts']}; held-out doc attribution "
          f"{fx['heldout_doc_attribution']['pooled']} ({fx['heldout_doc_attribution']['hits']}/{fx['heldout_doc_attribution']['n']}), "
          f"CI {fx['heldout_doc_attribution']['cluster_boot_ci']}"]
    vh = d["vocab_holdout"]
    L += ["", "## Vocabulary-held-out (out-of-vocabulary) 2-fold cross-validation", "",
          f"- vocab fold A: {vh['vocab_folds']['A']}",
          f"- vocab fold B: {vh['vocab_folds']['B']}",
          f"- sentence counts: {vh['counts']}",
          f"- entity-marker rate (agent or patient marker returned): {vh['ood_entity_marker_rate']}", "",
          "| subset | cat4 | cat6 | core6 | robust7 | full9 |", "|---|---:|---:|---:|---:|---:|"]
    for key, lab in (("id", "in-vocabulary (ID)"), ("ood_any", "OOD, any entity held out"),
                     ("ood_both_entities", "OOD, both entities held out"), ("ood_one_entity", "OOD, one entity held out")):
        t = vh[key]["sentence_tpr"]
        L.append(f"| {lab} | {t['cat4']} | {t['cat6']} | {t['core6']} | {t['robust7']} | {t['full9']} |")
    L += ["", "OOD (both entities held out) field recovery: " +
          ", ".join(f"{k} {v}" for k, v in vh["ood_both_entities"]["field_recovery"].items()),
          "", f"Per-lexicon document attribution (all 50 docs x 6 conditions): {vh['per_lexicon_doc_attribution']}", "",
          "### Vocabulary coverage curve (exact over all 256 entity-vocabulary subsets)", "",
          "| coverage | cat4 | cat6 | core6 | robust7 | full9 |", "|---:|---:|---:|---:|---:|---:|"]
    for row in d["vocab_coverage_curve"]:
        c = row["contracts"]
        L.append(f"| {row['coverage_fraction']} | {c['cat4']['mean']} | {c['cat6']['mean']} | "
                 f"{c['core6']['mean']} | {c['robust7']['mean']} | {c['full9']['mean']} |")
    od = d["open_domain_nested"]
    L += ["", "## Open-domain leave-one-document-out nested selection", "",
          f"- selections: {od['selection_counts']}; held-out doc attribution {od['heldout_doc_attribution']['pooled']} "
          f"({od['heldout_doc_attribution']['hits']}/{od['heldout_doc_attribution']['n']}), "
          f"CI {od['heldout_doc_attribution']['cluster_boot_ci']}"]
    return "\n".join(L) + "\n"


def render_paraphrase(d):
    L = ["# Meaning-preserving rule variants and local similarity baselines (W1/W3/W7)", "",
         f"800 English sources (`realmt_b2/01_source_items.jsonl`), frozen Stage-2 English lexicon; "
         f"tamper = the 800 committed single-field edits (`edited_tamper/01_edited_items.jsonl`).", "",
         "## Truthprint per-family authentication (auth rate; tamper = rejection on in-contract edits)", "",
         "| family | cat4 | cat6 | core6 | robust7 | full9 |", "|---|---:|---:|---:|---:|---:|"]
    for fam, r in d["truthprint"].items():
        a = r["auth_rate"]
        L.append(f"| {fam} | {a['cat4']} | {a['cat6']} | {a['core6']} | {a['robust7']} | {a['full9']} |")
    t = d["truthprint"]["tamper"]
    L += ["", "Tamper rejection conditioned on the edited field lying in the contract: "
          + ", ".join(f"{k} {v['rejection']} (n={v['n_edits_in_contract']})" for k, v in t["tamper_rejection"].items()),
          "", "Tamper field recovery: " + ", ".join(f"{k} {v}" for k, v in t["field_recovery"].items()),
          "", "## Similarity baselines (benign_combo vs tamper)", "",
          "| metric | AUC (combo vs tamper) | tamper accept @95% benign_combo | tamper accept @100% benign_combo | mean combo | mean tamper |",
          "|---|---:|---:|---:|---:|---:|"]
    for m, row in d["baselines"].items():
        b = row["by_benign_family"]["benign_combo"]
        L.append(f"| {m} | {b['auroc_vs_tamper']:.3f} | {b['tamper_accept_at_95benign']:.3f} | "
                 f"{b['tamper_accept_at_100benign']:.3f} | {b['benign_mean']:.3f} | {row['tamper_scores']['mean']:.3f} |")
    L += ["", "### Per benign family (AUC vs tamper / tamper acceptance at 95% of that family)", "",
          "| metric | " + " | ".join(d["config"]["benign_families"]) + " |",
          "|---|" + "---|" * len(d["config"]["benign_families"])]
    for m, row in d["baselines"].items():
        cells = []
        for fam in d["config"]["benign_families"]:
            b = row["by_benign_family"][fam]
            cells.append(f"{b['auroc_vs_tamper']:.3f} / {b['tamper_accept_at_95benign']:.3f}")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L += ["", "Example variants (sentence D0001-s1):", ""]
    for fam, ex in d["examples"].items():
        L.append(f"- `{fam}`: {ex['variant']}")
    return "\n".join(L) + "\n"


def render_bootstrap(d):
    b = d["bootstrap"]
    L = ["# Cluster-bootstrap re-tests and independent-document re-check (W6/W8)", "",
         f"50 documents x 16 sentences x 6 conditions; {d['config']['bootstrap_resamples']} resamples; "
         "document-cluster bootstrap resamples the 50 documents (sentences within a document are not independent).", "",
         "## Document attribution (8/16), document-cluster bootstrap 95% CI", "",
         "| contract | pooled | per condition |", "|---|---|---|"]
    for c, x in b["document_attribution"].items():
        pc = "; ".join(f"{k} {v[0]:.3f} [{v[1]:.3f},{v[2]:.3f}]" for k, v in x["per_condition"].items())
        L.append(f"| {c} | {x['pooled'][0]:.4f} [{x['pooled'][1]:.4f}, {x['pooled'][2]:.4f}] | {pc} |")
    L += ["", "## Sentence TPR: document-cluster vs i.i.d. bootstrap", "",
          "| contract | TPR | Wilson | cluster bootstrap | i.i.d. bootstrap | design effect (var ratio) |",
          "|---|---:|---|---|---|---:|"]
    for c, x in b["sentence_tpr"].items():
        L.append(f"| {c} | {x['pooled']} | {x['wilson']} | {x['cluster_bootstrap_ci']} | "
                 f"{x['iid_bootstrap_ci']} | {x['design_effect_var_ratio']} |")
    L += ["", "## Paired contrasts (paired by document)", "", "| contrast | doc-attribution delta | sentence-TPR delta |", "|---|---|---|"]
    for k, v in b["paired_contrasts"].items():
        L.append(f"| {k} | {v['doc_attribution_delta']} | {v['sentence_tpr_delta']} |")
    m = d["matched_fpr_independent"]
    L += ["", "## Independent-document re-check of the typed digest at 1% null FPR", "",
          f"- 50 real documents per condition, no sentence reuse; 300 independent null documents (doc d vs doc d+1 registration)",
          f"- pooled threshold {m['pooled_threshold_at_1pct']}; pooled TPR {m['pooled']['tpr_at_pooled_threshold']} "
          f"({m['pooled']['tp']}/{m['pooled']['n']}), Wilson {m['pooled']['wilson']}; null FP "
          f"{m['pooled']['null_fp']['fp']}/{m['pooled']['null_fp']['n']}",
          f"- null score histogram: {m['null_score_histogram']}; share at one match {m['null_share_at_one_match']} "
          f"(expected from the floor 1-(1-f)^16 = {m['expected_doc_any_match_from_floor']})", "",
          "| condition | TPR | null FP | committed threshold | TPR at committed | null FP at committed | mean pos | mean null |",
          "|---|---:|---|---:|---:|---|---:|---:|"]
    for c, pc in m["per_condition"].items():
        L.append(f"| {c} | {pc['tpr_at_pooled_threshold']} | {pc['null_fp_at_pooled_threshold']['fp']}/{pc['null_fp_at_pooled_threshold']['n']} | "
                 f"{pc['committed_threshold']} | {pc['tpr_at_committed_threshold']} | "
                 f"{pc['null_fp_at_committed_threshold']['fp']}/{pc['null_fp_at_committed_threshold']['n']} | "
                 f"{pc['mean_pos_score']} | {pc['mean_null_score']} |")
    return "\n".join(L) + "\n"


def main() -> int:
    (RESULTS / "holdout_generalization.md").write_text(render_holdout(load("holdout_generalization")), encoding="utf-8")
    (RESULTS / "paraphrase_baselines.md").write_text(render_paraphrase(load("paraphrase_baselines")), encoding="utf-8")
    (RESULTS / "cluster_bootstrap.md").write_text(render_bootstrap(load("cluster_bootstrap")), encoding="utf-8")
    print("wrote 3 md files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
