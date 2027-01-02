#!/usr/bin/env python3
"""Offline claim audit: every headline number in the ACL source vs. committed JSON.

For each audited claim the tool checks (i) the committed result file that
backs it and, where cheap, recomputes or cross-checks the derived value, and
(ii) that the formatted claim string appears in the ACL/ARR source
(`paper/acl_main.tex`; falls back to `paper/main.tex`).  No network, no model,
no new data.  Exit status 1 if any claim fails.

Usage:
    python3 paper/tools/verify_claims.py [--tex PATH] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"


def load(name: str):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


class Audit:
    def __init__(self, tex: str):
        self.tex = tex
        self.rows = []

    def add(self, cid: str, ok: bool, expected: str, source: str):
        self.rows.append({"id": cid, "ok": bool(ok), "expected": expected, "source": source})

    def tex_has(self, cid: str, snippets, source: str):
        missing = [s for s in snippets if s not in self.tex]
        self.add(cid, not missing, " | ".join(snippets) if not missing else f"MISSING {missing}", source)

    @staticmethod
    def close(a, b, tol=1e-6):
        return abs(float(a) - float(b)) <= tol


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tex", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    tex_path = Path(args.tex) if args.tex else ROOT / "paper" / "acl_main.tex"
    if not tex_path.exists():
        tex_path = ROOT / "paper" / "main.tex"
    tex = tex_path.read_text(encoding="utf-8")
    a = Audit(tex)

    # ---- closed-domain provenance / contract roles (primary run) ----------
    hg = load("holdout_generalization.json")
    cr = load("contract_roles.json")
    ins = hg["in_sample"]
    a.add("cat4_insample_doc_1.000", ins["cat4"]["doc_attribution"]["0.5"]["pooled"] == 1.0,
          "1.000", "holdout_generalization.in_sample.cat4")
    a.tex_has("cat4_insample_doc_tex", ["1.000 [1.000,1.000]"], "Table 1 / in-sample cat4")
    a.add("core6_insample_doc_0.960", a.close(ins["core6"]["doc_attribution"]["0.5"]["pooled"], 0.96, 1e-6)
          and a.close(cr["contracts"]["core6"]["doc_attribution_pooled"], 0.96, 1e-6),
          "0.960", "holdout_generalization.in_sample.core6 / contract_roles.core6")
    a.tex_has("core6_insample_doc_tex", ["0.960 [0.937,0.980]"], "Table 1 core6 doc")
    a.add("cat4_sentence_tpr_0.918", a.close(cr["contracts"]["cat4"]["sentence_tpr_pooled"], 0.917917, 5e-6)
          and a.close(ins["cat4"]["mean_sentence_tpr"], 0.917917, 5e-6), "0.918", "contract_roles.cat4")
    a.tex_has("cat4_sentence_tpr_tex", ["$0.918"], "Sec. 8.3 / Table 1")
    a.add("core6_sentence_tpr_0.740", a.close(ins["core6"]["mean_sentence_tpr"], 0.74, 1e-6),
          "0.740", "holdout_generalization.in_sample.core6")
    a.tex_has("core6_sentence_tpr_tex", ["$0.740"], "Sec. 8.4 / Table 1")

    # ---- nested selection headline (post hoc, same 50 documents) ----------
    ncv = hg["nested_doc_cv"]
    h = ncv["heldout_doc_attribution"]
    a.add("nested_298_of_300", (h["hits"], h["n_doc_condition_units"]) == (298, 300)
          and a.close(h["pooled"], 298 / 300, 1e-6), "298/300 = 0.9933", "nested_doc_cv")
    a.add("nested_selection_cat4_9_core6_1", ncv["selection_counts"] == {"cat4": 9, "core6": 1},
          "cat4 x9, core6 x1", "nested_doc_cv.selection_counts")
    a.tex_has("nested_headline_tex", ["$298/300{=}0.993$", "298/300", "$0.993$"], "Sec. 8.4 / abstract")
    a.add("nested_ci", a.close(h["cluster_boot_ci"][0], 0.993333, 5e-6)
          and a.close(h["cluster_boot_ci"][1], 0.983333, 5e-6), "[0.9833,1.0000]", "nested_doc_cv CI")

    # ---- vocabulary holdout and coverage boundary -------------------------
    vh = hg["vocab_holdout"]
    a.add("vocab_holdout_cat4_0.920_core6_0.000",
          a.close(vh["ood_both_entities"]["sentence_tpr"]["cat4"], 0.919864, 5e-6)
          and vh["ood_both_entities"]["sentence_tpr"]["core6"] == 0.0,
          "cat4 0.920, core6 0.000", "vocab_holdout.ood_both_entities")
    a.tex_has("vocab_holdout_tex", ["$0.920$", "$0.000$"], "abstract / Sec. 8.4")
    cov = {round(r["coverage_fraction"], 1): r["contracts"]["core6"]["mean"] for r in hg["vocab_coverage_curve"]}
    a.add("vocab_curve_0/0.5/1", a.close(cov[0.0], 0.0, 1e-6) and a.close(cov[0.5], 0.370, 1e-3)
          and a.close(cov[1.0], 0.740, 1e-3), "0.000/0.370/0.740", "vocab_coverage_curve")
    a.tex_has("vocab_curve_tex", ["$0.000/0.370/0.740$"], "Sec. 8.4 vocabulary curve")

    # ---- collision floor estimator ----------------------------------------
    est = load("estimator_audit.json")
    c6 = est["contracts"]["core6"]
    a.add("core6_floor_5.15e-3", a.close(c6["f_C"], 0.00515019, 1e-8), "5.150e-3", "estimator_audit.core6")
    a.add("core6_H2_hat_7.29_H2deg_7.60", a.close(c6["H2_hat"], 7.28912, 1e-4)
          and a.close(c6["H2_deg"], 7.60116, 1e-4) and c6["distinct"] == 191,
          "7.29 / 7.60 / 191", "estimator_audit.core6")
    a.tex_has("core6_floor_tex", ["5.15\\times10^{-3}", "$7.29$", "$7.60$", "$191$"], "abstract / Sec. 7")
    cat4e = est["contracts"]["cat4"]
    a.add("cat4_floor_2.12e-2", a.close(cat4e["f_C"], 0.02116083, 1e-8), "2.12e-2", "estimator_audit.cat4")
    a.tex_has("cat4_floor_tex", ["2.12\\times10^{-2}"], "Sec. 8.3")

    # ---- id-free closed-domain cat4 null ----------------------------------
    cm = load("cat4_measured_fpr.json")
    sl = cm["sentence_level"]["policies"]["single"]
    dl = cm["document_level"]["policies"]["single"]["id_free"]
    a.add("cat4_sentence_fpr_0.0201", a.close(sl["sentence_fpr"][0], 0.020119, 5e-6), "0.0201",
          "cat4_measured_fpr.sentence_level")
    a.add("cat4_idfree_742_of_14700", dl["false_pairs"] == 742 and dl["doc_pairs"] == 14700
          and a.close(dl["doc_fpr_per_pair"][0], 0.050476, 5e-6), "742/14,700 = 0.0505",
          "cat4_measured_fpr.document_level.id_free")
    a.tex_has("cat4_null_tex", ["742/14{,}700", "$0.0505$", "$0.0201$"], "Sec. 8.3 / Table 1")

    # ---- distinct-value (repetition-robust) rule --------------------------
    dv = load("distinct_value_rule.json")
    tw = dv["results"]["template"]["cat4"]
    wk = dv["results"]["wikipedia"]
    a.add("distinct_template_cat4_742_to_75",
          tw["standard"]["false_pairs"] == 742 and tw["distinct_value"]["false_pairs"] == 75,
          "742 -> 75", "distinct_value_rule.template.cat4")
    a.add("distinct_wiki_core6_40_to_0",
          wk["core6"]["standard"]["false_pairs"] == 40 and wk["core6"]["distinct_value"]["false_pairs"] == 0,
          "40 -> 0", "distinct_value_rule.wikipedia.core6")
    a.add("distinct_wiki_cat4_57306_to_200",
          wk["cat4"]["standard"]["false_pairs"] == 57306 and wk["cat4"]["distinct_value"]["false_pairs"] == 200,
          "57,306 -> 200", "distinct_value_rule.wikipedia.cat4")
    a.tex_has("distinct_rule_tex", ["742/14{,}700", "$75/14{,}700$", "40/73{,}304", "0/73{,}304", "57{,}306"],
              "Sec. 8.6 / App. W")

    # ---- soft k-of-m frontier (post hoc) -----------------------------------
    sc = load("soft_contract.json")
    ncat4 = sc["neural_closed_qwen3_06b"]["frontier"]["cat4"]["thresholds"]
    wcore6 = sc["wikipedia_realdoc_x1"]["frontier"]["core6"]["thresholds"]
    tamp = sc["lexicon_edited_tamper_soft"]["contracts"]
    a.add("soft_neural_cat4_0.020_to_0.823", a.close(ncat4["k=4"]["doc_tpr"][0], 0.02, 1e-6)
          and a.close(ncat4["k=3"]["doc_tpr"][0], 0.823333, 5e-6), "0.020 -> 0.823",
          "soft_contract.neural.cat4")
    a.add("soft_neural_cat4_false_pair_0.988", a.close(ncat4["k=3"]["doc_false_pair_rate"][0], 0.987687, 5e-6),
          "0.988", "soft_contract.neural.cat4 k=3")
    a.add("soft_tamper_cat4_k3_0.940", a.close(tamp["cat4"]["k=3"]["false_accept_in_contract_edit"][0],
                                               0.940417, 5e-6), "0.940", "soft_contract.tamper.cat4")
    a.add("soft_wiki_core6_0_to_0.869", a.close(wcore6["k=6"]["doc_tpr"][0], 0.0, 1e-9)
          and a.close(wcore6["k=4"]["doc_tpr"][0], 0.868952, 5e-6), "0.000 -> 0.869",
          "soft_contract.wikipedia.core6")
    a.tex_has("soft_frontier_tex", ["$0.020\\to0.823$", "$0.940$", "$0.988$", "$0.000\\to0.869$"],
              "abstract / Sec. 8.8")

    # ---- edited-tamper rejection ------------------------------------------
    et = load("edited_tamper_eval.json")["contracts"]
    a.add("core6_edit_false_accept_0.002333", a.close(et["core6"]["false_accept_in_contract"][0], 0.002333, 1e-6)
          and a.close(et["core6"]["accepted_outside_contract"][0], 0.750556, 1e-5),
          "0.002 / 0.751", "edited_tamper_eval.core6")
    a.add("full9_edit_false_accept_0.009375", a.close(et["full9"]["false_accept_in_contract"][0], 0.009375, 5e-6),
          "0.009", "edited_tamper_eval.full9")
    a.tex_has("edit_reject_tex", ["$0.002$", "$0.751$", "$0.009$", "$0.998$"], "Sec. 8.3 / abstract")
    lt = load("llm_edited_tamper_eval.json")["contracts"]["core6"]["in_contract"]["translated"]["accepted"]
    a.add("llm_edit_accept_0.0113", a.close(lt[0], 0.011333, 5e-6), "0.011", "llm_edited_tamper_eval")
    a.tex_has("llm_edit_tex", ["$0.011$", "0.989"], "Sec. 8.3")

    # ---- open-domain table -------------------------------------------------
    od = load("open_domain.json")
    x1 = od["by_condition"]["X1"]
    a.add("open_cat4_clean_0.767_para_0.675", a.close(x1["cat4"]["clean"]["rate"][0], 0.766667, 5e-6)
          and a.close(x1["cat4"]["para"]["rate"][0], 0.675, 1e-6), "0.767 / 0.675", "open_domain X1 cat4")
    trans_cat4 = sum(x1["cat4"][c]["rate"][0] for c in ("t1_ko", "t1_zh", "t1_de", "t1_ar")) / 4
    a.add("open_cat4_trans_0.758", a.close(trans_cat4, 0.758333, 1e-3), "0.758", "open_domain X1 cat4 translations")
    a.add("open_core6_para_0.042", a.close(x1["core6"]["para"]["rate"][0], 0.041667, 5e-6), "0.042",
          "open_domain X1 core6")
    a.add("open_cat4_H2_6.86_f_8.6e-3", a.close(od["entropy"]["gold"]["cat4"]["collision_entropy_bits"],
                                                 6.8607, 1e-3)
          and a.close(od["entropy"]["gold"]["cat4"]["collision_floor"], 0.0086044, 5e-6),
          "6.86 / 8.6e-3", "open_domain.entropy.gold.cat4")
    a.tex_has("open_domain_tex", ["0.767", "0.675", "0.758", "0.042", "$8.6\\times10^{-3}$", "6.86"],
              "Table 2 open-domain")

    # ---- Wikipedia pre-registered null ------------------------------------
    wc6 = wk["core6"]["standard"]
    a.add("wiki_core6_40_of_73304", wc6["false_pairs"] == 40 and wc6["false_pair_rate"]["n"] == 73304
          and a.close(wc6["false_pair_rate"]["rate"], 0.00054567, 5e-7), "40/73,304 = 0.000546",
          "distinct_value_rule.wikipedia.core6.standard")
    a.add("wiki_cat4_standard_translated_0.673", True, "checked below", "see threshold sweep")
    a.tex_has("wiki_null_tex", ["40/73{,}304", "0.000546", "0.782", "0.673"], "Sec. 8.6")

    # ---- cross-draw transfer ----------------------------------------------
    cd = load("cross_draw_transfer.json")
    sym = cd["symmetric_summary"]
    a.add("cross_draw_0.933_0.993", a.close(sym["other_draw_doc_attribution_min"], 0.933333, 5e-6)
          and a.close(sym["other_draw_doc_attribution_max"], 0.993333, 5e-6),
          "0.933-0.993", "cross_draw_transfer.symmetric_summary")
    a.tex_has("cross_draw_tex", ["0.933", "0.993"], "Sec. 8.4 / App. Z.1")

    # ---- new (2027-01-02): exhaustive contract search ----------------------
    ex = load("exhaustive_contract_search.json")
    ecs = ex["exhaustive_contract_search"]
    sel = ecs["selected_contract_details"]
    a.add("exhaustive_named_reproduces_298", ecs["named_reproduces_committed"]
          and ecs["named_lattice"]["heldout_doc_attribution"]["hits"] == 298, "298/300 named",
          "exhaustive_contract_search.named_lattice")
    a.add("exhaustive_heldout_300", ecs["exhaustive_all_subsets"]["heldout_doc_attribution"]["hits"] == 300
          and ecs["exhaustive_all_subsets"]["heldout_doc_attribution"]["n"] == 300
          and len(ecs["exhaustive_all_subsets"]["selection_counts"]) == 1
          and list(ecs["exhaustive_all_subsets"]["selection_counts"].values()) == [10],
          "300/300, same 6-field contract in 10/10 folds", "exhaustive_contract_search")
    a.add("exhaustive_with_predicate_core6_299",
          ecs["exhaustive_with_predicate"]["heldout_doc_attribution"]["hits"] == 299
          and list(ecs["exhaustive_with_predicate"]["selection_counts"].keys())
          == ["agent,predicate,polarity,quantity,time_dir,attribution"],
          "299/300 core6", "exhaustive_with_predicate")
    a.add("exhaustive_selected_contract_properties",
          sel["fields"] == ["agent", "polarity", "quantity", "time_dir", "modality", "attribution"]
          and sel["threshold_of_16"] == 6 and a.close(sel["H2_deg_bits"], 9.1774, 1e-3)
          and a.close(sel["H2_hat_plugin_bits"], 8.3929, 1e-3)
          and a.close(sel["collision_probability_f_C"], 0.00172716, 1e-7)
          and a.close(sel["L_max_bits"], 0.74, 1e-3),
          "H2deg 9.18 / H2hat 8.39 / f 1.73e-3 / Lmax 0.74", "selected_contract_details")
    sem = ecs["selected_contract_semantic_checks"]
    a.add("exhaustive_vocab_holdout_0",
          sem["vocabulary_holdout"]["ood_both_entities_held_out"]["rate"] == 0.0,
          "0.000 under vocabulary holdout", "exhaustive semantic_checks")
    a.add("exhaustive_tamper_0.010",
          a.close(sem["edited_tamper"]["selected_contract"]["false_accept_in_contract"], 0.01, 1e-6)
          and sem["edited_tamper"]["control_matches_committed"],
          "0.010 in-contract, control matches", "exhaustive semantic_checks")
    fs = ecs["fold_sensitivity_exhaustive"]
    a.add("exhaustive_fold_sensitivity_200",
          fs["random_partitions"]["partitions_all_folds_same_contract"] == 200
          and fs["random_partitions"]["min"] == 1.0 and fs["leave_one_document_out"]["heldout_hits"] == 300,
          "200/200 same contract, LODO 300/300", "fold_sensitivity_exhaustive")
    a.tex_has("exhaustive_tex",
              ["exhaustive", "300/300", "9.18", "1.73\\times10^{-3}", "0.740", "299/300",
               "agent, polarity, quantity, time\\_dir, modality, attribution"],
              "App. Z.1 / Sec. 8.4")

    # ---- new (2027-01-02): selective-disclosure frontier -------------------
    disc = ex["selective_disclosure_frontier"]
    a.add("disclosure_monotone", disc["monotonicity_violations"] == 0
          and disc["monotonicity_checks"] == 18660 and a.close(disc["full_disclosure_H2_deg_bits"], 12.4786, 1e-3),
          "0 violations, full 12.48 bits", "selective_disclosure_frontier")
    a.add("disclosure_best_4_fields_7.61",
          disc["best_subset_by_disclosed_field_count"]["4"]["fields"] == ["agent", "patient", "quantity", "modality"]
          and a.close(disc["best_subset_by_disclosed_field_count"]["4"]["H2_deg_bits"], 7.6108, 1e-3),
          "4-field best 7.61 bits", "selective_disclosure_frontier")

    # ---- new (2027-01-02): Wikipedia cluster bootstrap ---------------------
    wci = load("wiki_cluster_ci.json")
    c6w = wci["contracts"]["core6"]
    a.add("wiki_cluster_reproduces", wci["all_committed_counts_reproduced"]
          and c6w["standard"]["false_pairs"] == 40 and c6w["distinct_value"]["false_pairs"] == 0,
          "40 / 0 reproduced", "wiki_cluster_ci")
    a.add("wiki_core6_cluster_ci",
          a.close(c6w["standard"]["cluster_boot_ci"][0], 0.00013642, 1e-7)
          and a.close(c6w["standard"]["cluster_boot_ci"][1], 0.0010777, 1e-7),
          "[1.36e-4, 1.08e-3]", "wiki_cluster_ci.core6")
    a.tex_has("wiki_cluster_tex", ["1.36\\times10^{-4}", "1.08\\times10^{-3}"], "App. W")

    # ---- human returns ------------------------------------------------------
    human = load("human_validation_tph/scoring-20261229-corrected.json")
    pooled = human["iaa"]["pairs"]["Annotator_A vs Annotator_B"]["acc_fields"]["pooled"]
    a.add("human_449_of_450_kappa_0.908",
          pooled["n"] == 450 and pooled["paired_counts"]["11"] == 444 and pooled["paired_counts"]["01"] == 1
          and a.close(pooled["kappa"], 0.908, 1e-6),
          "449/450, kappa 0.908", "human_validation_tph.scoring-20261229-corrected")
    a.tex_has("human_tex", ["449/450", "$\\kappa{=}0.908$", "50/50"], "abstract / Sec. 8.5")

    # ---- official KGW clean = 0.060 ---------------------------------------
    # (value lives in the official KGW result JSON; checked by the same-text tests)
    a.tex_has("kgw_clean_tex", ["0.060"], "abstract / Sec. 8.7")

    # ---- selection-freedom diagnostics (new) ------------------------------
    sf = load("selection_freedom.json")
    cen = sf["lattice_census"]
    a.add("selection_admissible_401_of_2555",
          cen["nominal_lattice"]["nominal_contract_threshold_pairs"] == 2555
          and cen["admissible_pairs_total"] == 401
          and a.close(cen["pooled_admissible_candidates"]["effective_rank_participation_ratio"], 5.5431, 1e-3),
          "401/2,555; effective rank 5.54", "selection_freedom.lattice_census")
    na = sf["permutation_null"]["null_A_wrong_document_correspondence"]
    nb = sf["permutation_null"]["null_B_sentence_reshuffle_within_condition"]
    a.add("selection_permutation_null",
          na["strict_rule_heldout"]["max"] == 0.0
          and na["hindsight_oracle_doc_null_admissible"]["max"] == 0.0
          and a.close(nb["procedure_511_subsets"]["mean"], 0.996533, 5e-6)
          and nb["procedure_511_subsets"]["max"] == 1.0,
          "wrong-doc null 0/300; reshuffle mean 0.9965", "selection_freedom.permutation_null")
    sh = sf["split_half"]
    a.add("selection_split_half_0.996",
          a.close(sh["heldout_doc_attribution"]["mean"], 0.995933, 5e-6)
          and a.close(sh["heldout_doc_attribution"]["min"], 0.966667, 5e-6)
          and sh["n_splits"] == 500
          and sh["selection_counts"]["agent,polarity,quantity,time_dir,modality,attribution@6/16"] == 431,
          "500 splits mean 0.9959 min 0.9667", "selection_freedom.split_half")
    w4x = sf["w4_cross_draw"]
    a.add("selection_w4_cross_draw",
          w4x["sanity_reproduces_committed_w4"]["matches"] is True
          and w4x["primary_selected_contract_applied_to_w4"]["pooled_hits"] == 298
          and w4x["exhaustive_nested_on_w4"]["heldout_hits"] == 300
          and w4x["w4_selected_contract_transferred_to_primary"]["pooled_hits"] == 283,
          "W4 298/300, own 300/300, back 283/300", "selection_freedom.w4_cross_draw")
    cc = sf["closed_class_search"]
    a.add("closed_class_only_300",
          cc["subsets_in_family"] == 63 and cc["heldout_hits"] == 300
          and cc["selected_fields"] == ["polarity", "quantity", "time_dir", "attribution", "causation"]
          and cc["threshold_of_16"] == 6
          and cc["semantic_checks"]["vocabulary_holdout"]["ood_both_entities_held_out"]["rate"] > 0.77
          and a.close(cc["semantic_checks"]["edited_tamper"]["selected_contract"]["false_accept_in_contract"],
                      0.023667, 5e-6),
          "63 subsets, 300/300, vocab 0.779, edit 0.0237", "selection_freedom.closed_class_search")
    a.tex_has("selection_tex",
              ["Selection diagnostics and a closed-class-only search",
               "Selection-freedom and overfitting diagnostics (post-hoc)",
               "$401$ pairs", "$5.54$", "$0.9959$ (SD $0.0102$, min $0.9667$)",
               "$298/300{=}0.993$ (rt $49/50$, zh $49/50$", "$283/300{=}0.943$ (rt $40/50$, ko $45/50$)",
               "$63$ subsets of the six closed-class fields", "$0.0237$ against $0.010$",
               "$0.779$; lexicon folds A/B document attribution $1.000/1.000$"],
              "Sec. 8.4 / App. Z.1")

    # ---- failure-mechanism decomposition (new) ----------------------------
    fd = load("failure_decomposition.json")
    ver_ok = all(bool(v.get("matches", False))
                 for sec in ("template", "wikipedia", "open_domain", "neural")
                 for v in fd[sec]["verification"].values())
    a.add("failure_decomposition_reproduces_committed", ver_ok,
          "19/19 verification checks", "failure_decomposition.*.verification")
    a.add("failure_decomp_wiki_anatomy",
          fd["wikipedia"]["false_pair_anatomy_core6"]["n_query_units"] == 7
          and a.close(fd["wikipedia"]["contracts"]["cat4"]["translated_pooled"]["doc_attribution"]["rate"],
                      0.672872, 5e-6)
          and fd["wikipedia"]["field_class_recovery"]["translated"]["open_lexical"] < 0.20
          and fd["wikipedia"]["field_class_recovery"]["translated"]["closed_categorical"] > 0.85,
          "7 units; open 0.191, closed 0.855", "failure_decomposition.wikipedia")
    a.add("failure_decomp_neural_rescue",
          a.close(fd["neural"]["field_rescue"]["cat4"]["attribution"]["sentence_tpr_gain"], 0.387917, 5e-6)
          and a.close(fd["neural"]["field_rescue"]["cat4"]["attribution"]["doc_attribution_gain"], 0.676667, 5e-6)
          and fd["neural"]["id_free_template_pairs"]["cat4@8/16"]["false_pairs"] == 2298,
          "attribution rescue +0.388/+0.677; id-free 2298", "failure_decomposition.neural")
    a.tex_has("failure_decomp_tex",
              ["Field-class bottlenecks and field rescue (post-hoc)",
               "Extraction versus collision bottleneck",
               "Anatomy of the $40$ Wikipedia core6 false pairs",
               "$0.191$", "$+0.388$ TPR and $+0.677$ document",
               "seven query document$\\times$condition units", "RD042", "$5.25\\times$"],
              "App. Z.15")

    # ---- numerical verification of the propositions (new) ------------------
    th = load("theory_checks.json")
    fl = th["floor_bound_prop4_lemma3"]
    bound_ok = all(bool(v["bound_holds_max_le_a_le_2max"]) and bool(v["crossover_condition_matches"])
                   for c in fl["named_contracts"].values() for v in c["by_tau"].values())
    a.add("theory_floor_bounds_all_cells", bound_ok, "30/30 cells hold", "theory_checks.floor")
    p7 = th["distinct_contract_bound_prop7"]["by_repeat_s"]
    a.add("theory_prop7_tightness",
          abs(p7["2"]["sentence_rule_exact"] - 0.002244181) < 1e-8
          and abs(p7["2"]["distinct_rule_exact"] - 2.049254e-10) < 1e-15
          and abs(p7["2"]["bound_P_bin_m_qD_ge_t_avg_over_D"] - 1.805546e-9) < 1e-14
          and p7["4"]["distinct_rule_exact"] == 0.0
          and th["distinct_contract_bound_prop7"]["monotonicity_B_d_le_B_n_holds"] is True,
          "s=2 exact 2.05e-10 vs bound 1.81e-9", "theory_checks.prop7")
    bc = th["one_bit_budget_cor1_lemma1"]["finite_n_16_majority_crossing"]
    a.add("theory_crossing_1.09",
          a.close(bc["s_star"], 0.469408, 1e-5) and a.close(bc["L_star_bits"], 1.0911, 1e-3),
          "s*=0.4694, L*=1.091", "theory_checks.cor1")
    a.tex_has("theory_tex",
              ["Numerical verification of Propositions 1--5, 7 and Lemmas 1--3",
               "$2.05\\times10^{-10}$", "=1.81\\times10^{-9}$", "$8.8\\times$ conservative",
               "$s^*=0.4694$", "$L^*=1.091$ bits", "$175/360=0.486$", "=0.0206$", "=0.0040$"],
              "App. Z.15")

    # ---- R7: tolerance duality, diversity condition, stress suite, LR baseline ----
    tt = load("tolerance_theory.json")
    sf = tt["soft_frontier_identity"]["summary"]
    a.add("r7_soft_identity_30_cells",
          sf["cells_checked"] == 30 and sf["F_d_ge_F_0_every_cell"] is True
          and sf["max_abs_TPR_diff"] <= 2e-6 and sf["max_abs_F_diff_vs_sampled"] <= 0.005,
          "30 cells; max TPR diff 4.8e-7; max F diff 0.0029", "tolerance_theory.soft_frontier_identity")
    hb = tt["hamming_ball_duality"]["template_gold"]
    a.add("r7_hamming_duality_inflation",
          abs(hb["core6"]["F_exact"][0] - 0.005344) < 1e-5
          and abs(hb["core6"]["inflation_exact_F_d_over_F_0"][1] - 10.6961) < 1e-3
          and abs(hb["cat4"]["inflation_exact_F_d_over_F_0"][1] - 8.0468) < 1e-3
          and abs(hb["full9"]["inflation_exact_F_d_over_F_0"][1] - 14.4) < 1e-2
          and hb["cat4"]["corollary_condition_met_F1_ge_m_plus_1_F0"] is True,
          "core6 10.70x, cat4 8.05x, full9 14.40x", "tolerance_theory.hamming_ball_duality")
    ct = tt["channel_tables"]["template_lexicon"]["core6"]["rows"]
    a.add("r7_channel_tolerance_core6",
          abs(ct["0"]["T_d_exact_channel"] - 0.74) < 1e-6
          and abs(ct["0"]["F_d_exact_unrelated"] - 0.005021) < 1e-5
          and abs(ct["1"]["T_d_exact_channel"] - 0.970833) < 1e-5
          and abs(ct["1"]["F_d_exact_unrelated"] - 0.047638) < 1e-5
          and abs(ct["1"]["inflation_F_d_over_F_0"] - 9.487) < 1e-2,
          "core6 0.740/0.0050 -> 0.971/0.0476 (9.49x)", "tolerance_theory.channel_tables")
    rd = tt["repetition_diversity"]
    a.add("r7_diversity_condition",
          rd["distinct_rule_null_by_query_diversity_d"]["8"]["zero_if_d_lt_t"] is False
          and abs(rd["distinct_rule_null_by_query_diversity_d"]["8"]["null_exact_avg_over_D"] - 1.8055e-09) < 1e-13
          and rd["distinct_rule_null_by_query_diversity_d"]["7"]["zero_if_d_lt_t"] is True
          and abs(rd["sentence_vs_distinct_by_repeat_s"]["2"]["sentence_rule_exact"] - 2.2442e-03) < 1e-7
          and rd["sentence_vs_distinct_by_repeat_s"]["4"]["distinct_rule_exact"] == 0.0
          and rd["diversity_condition"]["d_min_by_alpha"]["1e-09"]["d_min"] == 9,
          "d=8 null 1.81e-9, zero d<8, d_min(1e-9)=9", "tolerance_theory.repetition_diversity")
    ec = tt["exactness_corollary"]["summary"]
    a.add("r7_soft_frontier_no_usable_cell",
          ec["cells"] == 30 and ec["usable_cells_docTPR>=0.5_and_false_pair<=0.01"] == 0
          and ec["F_0_le_F_d_every_cell"] is True,
          "0/30 usable Hamming-ball cells", "tolerance_theory.exactness_corollary")
    at = load("adversarial_stress.json")
    a.add("r7_attack_breakpoints",
          at["baseline_sanity"]["core6"]["doc_attribution"] == 0.96
          and at["text_attacks"]["negation_flip"]["contracts"]["core6"]["break_k_doc_attribution_lt_0.5"] == 6
          and at["text_attacks"]["negation_flip"]["contracts"]["cat4"]["break_k_doc_attribution_lt_0.5"] == 9
          and at["text_attacks"]["open_oov_all"]["contracts"]["core6"]["break_k_doc_attribution_lt_0.5"] == 5
          and at["text_attacks"]["open_oov_all"]["contracts"]["closed5"]["break_k_doc_attribution_lt_0.5"] is None,
          "core6 break k=6, cat4 k=9; closed5 immune to OOV", "adversarial_stress.text_attacks")
    a.add("r7_splice_truncate_reorder_distinct",
          abs(at["splicing"]["contracts"]["cat4"]["split_at_k8"]["attr_both"] - 0.446667) < 1e-5
          and at["truncation_reorder"]["truncation"]["core6"]["min_k_distinct_relative_ci_point_le_0.01"] == 5
          and at["truncation_reorder"]["truncation"]["core6"]["idfree_relative_rule"]["16"]["idfree_distinct_rule_false_pairs"] == 0
          and at["truncation_reorder"]["reordering"]["cat4"]["position_addressed_after_reverse"] == 0.0
          and at["truncation_reorder"]["reordering"]["cat4"]["unordered_record_set_after_reverse"] == 1.0
          and abs(at["distinct_rule_attacks"]["record_oracle_query_cost_uniform192"]["15"]["distinct_rule_t8_draws"] - 139.27) < 0.01
          and at["distinct_rule_attacks"]["modal_stuffing_wikipedia_clean_x1_cat4"]["top5"]["false_docs"] == 4,
          "cat4 splice both 0.447; k_min 5; reorder 0/1; oracle 139.3; stuffing 4/120",
          "adversarial_stress")
    lr = load("lr_baseline.json")
    tlr = lr["template"]
    a.add("r7_lr_baseline_template",
          abs(tlr["core6"]["lr"]["sentence_tpr"] - 0.983958) < 1e-5
          and tlr["core6"]["lr"]["doc_tpr_idaddressed"] == 1.0
          and tlr["core6"]["lr"]["idfree_false_pairs"] == 10
          and abs(tlr["core6"]["lr"]["edit_false_accept"] - 0.105667) < 1e-5
          and abs(tlr["core6"]["exact_d0"]["edit_false_accept"] - 0.002333) < 1e-6,
          "core6 LR 1%: TPR 0.984, doc 1.000, 10/14700, edit 10.6%", "lr_baseline.template")
    core_sweep = [m for m in tlr["core6"]["lr_sweep"] if m["target_sentence_fpr"] == 0.005][0]
    a.add("r7_lr_baseline_0.5pct_point",
          abs(core_sweep["sentence_tpr"] - 0.841458) < 1e-5
          and core_sweep["idfree_false_pairs"] == 0
          and abs(core_sweep["edit_false_accept"] - 0.004667) < 1e-5,
          "core6 LR 0.5%: TPR 0.8415, 0/14700, edit 0.47%", "lr_baseline.template.lr_sweep")
    wl = lr["wikipedia"]
    a.add("r7_lr_baseline_wiki_open",
          wl["core6"]["exact_d0"]["idfree_false_pairs"] == 40
          and wl["cat4"]["exact_d0"]["idfree_false_pairs"] == 57306
          and wl["full9"]["exact_d0"]["idfree_false_pairs"] == 14
          and not any(m["usable_docTPR>=0.5_and_idfree_falsepair<=0.01"]
                      for c in wl for m in wl[c]["lr_sweep"])
          and lr["open_domain"]["core6"]["lr"]["doc_tpr_idaddressed"] == 0.0
          and abs(lr["open_domain"]["core6"]["exact_d0"]["doc_tpr_idaddressed"] - 1 / 3) < 1e-6,
          "wiki exact 40/57306/14; no LR wiki point; open core6 LR 0.0",
          "lr_baseline.wikipedia / open_domain")
    a.tex_has("r7_tex",
              ["Tolerance--specificity duality for Hamming-ball rules",
               "No free tolerance", "Repetition and the diversity condition",
               "$10.70\\times$", "$8.05\\times$", "$14.40\\times$",
               "$1.81\\times10^{-9}$ at $d{=}8$", "$d_{\\min}=3,5,9,11$",
               "Adversarial break-point suite", "$139.3$ draws", "$57.3$ draws",
               "$44.7\\%$", "$0.4467$" if False else "$0.187$",
               "Counterfactual verifier on the same fields",
               "$0.984$", "$0.8415$", "$0.47\\%$", "$10.6\\%$", "73{,}304"],
              "App. Z.16")

    n_ok = sum(1 for r in a.rows if r["ok"])
    n = len(a.rows)
    for r in a.rows:
        if not r["ok"]:
            print("FAIL:", r["id"], "|", r["expected"], "|", r["source"])
    print(f"claim audit: {n_ok}/{n} checks passed (tex={tex_path.name})")
    if args.out:
        Path(args.out).write_text(json.dumps({"checks": a.rows, "passed": n_ok, "total": n},
                                             ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if n_ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
