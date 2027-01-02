# Selection-freedom and overfitting diagnostics for the exhaustive contract search (offline)

Post hoc; committed files only (`realmt_b2`, `w4_kaggle_gpu`, 800-fact generator sample seed 7); no model call, no new data.

## 1. Lattice census and effective degrees of freedom

```json
{
 "nominal_lattice": {
  "subsets": 511,
  "thresholds": 5,
  "nominal_contract_threshold_pairs": 2555
 },
 "admissible_subsets_Lmax_le_1bit": 207,
 "admissible_pairs_total": 401,
 "by_threshold": {
  "0.375": {
   "threshold_of_16": 6,
   "admissible_subsets": 31,
   "unique_hit_patterns_on_300_units": 16,
   "effective_rank_participation_ratio": 3.4363,
   "numerical_rank_1e-9": 14,
   "candidates_with_300_of_300_insample": 9,
   "candidates_with_ge_0.99_insample": 10,
   "max_insample_doc_attribution": 1.0
  },
  "0.4375": {
   "threshold_of_16": 7,
   "admissible_subsets": 52,
   "unique_hit_patterns_on_300_units": 34,
   "effective_rank_participation_ratio": 3.9005,
   "numerical_rank_1e-9": 24,
   "candidates_with_300_of_300_insample": 3,
   "candidates_with_ge_0.99_insample": 11,
   "max_insample_doc_attribution": 1.0
  },
  "0.5": {
   "threshold_of_16": 8,
   "admissible_subsets": 85,
   "unique_hit_patterns_on_300_units": 56,
   "effective_rank_participation_ratio": 4.4635,
   "numerical_rank_1e-9": 36,
   "candidates_with_300_of_300_insample": 7,
   "candidates_with_ge_0.99_insample": 11,
   "max_insample_doc_attribution": 1.0
  },
  "0.5625": {
   "threshold_of_16": 9,
   "admissible_subsets": 104,
   "unique_hit_patterns_on_300_units": 70,
   "effective_rank_participation_ratio": 4.2913,
   "numerical_rank_1e-9": 39,
   "candidates_with_300_of_300_insample": 4,
   "candidates_with_ge_0.99_insample": 10,
   "max_insample_doc_attribution": 1.0
  },
  "0.625": {
   "threshold_of_16": 10,
   "admissible_subsets": 129,
   "unique_hit_patterns_on_300_units": 105,
   "effective_rank_participation_ratio": 4.1488,
   "numerical_rank_1e-9": 48,
   "candidates_with_300_of_300_insample": 1,
   "candidates_with_ge_0.99_insample": 6,
   "max_insample_doc_attribution": 1.0
  }
 },
 "pooled_admissible_candidates": {
  "n": 401,
  "unique_hit_patterns_on_300_units": 274,
  "effective_rank_participation_ratio": 5.5431,
  "numerical_rank_1e-9": 116,
  "insample_attribution_eq_1.000": 24,
  "insample_attribution_ge_0.99": 48,
  "insample_attribution_ge_0.95": 135
 },
 "selected_six_field_contract_similarity": {
  "candidates_with_identical_300_unit_pattern": 24,
  "max_jaccard_any_admissible_candidate": 1.0,
  "median_jaccard": 0.9,
  "candidates_jaccard_ge_0.99": 37
 }
}
```

## 2. Permutation null of the full selection procedure

```json
{
 "n_permutations": 200,
 "seed": 20270103,
 "runtime_s": 12.85,
 "observed_heldout_doc_attribution": 1.0,
 "null_A_wrong_document_correspondence": {
  "description": "within each of the 6 conditions query documents are paired with a random derangement of the 50 gold documents (sentence slot k vs slot k); the extraction-vs-wrong-gold field match is computed from committed texts and facts",
  "strict_rule_abstains_folds": 200,
  "strict_rule_heldout": {
   "mean": 0.0,
   "sd": 0.0,
   "min": 0.0,
   "p50": 0.0,
   "p95": 0.0,
   "p99": 0.0,
   "max": 0.0,
   "max_hits_of_300": 0,
   "note": "0/300 when the L_max<=1 bit reliability gate admits nothing; folds_abstained counts 10 per permutation"
  },
  "relaxed_rule_selection_511": {
   "mean": 0.0,
   "sd": 0.0,
   "min": 0.0,
   "p50": 0.0,
   "p95": 0.0,
   "p99": 0.0,
   "max": 0.0,
   "max_hits_of_300": 0,
   "permutation_pvalue_vs_300_of_300": 0.004975
  },
  "relaxed_rule_selection_named5": {
   "mean": 0.0,
   "sd": 0.0,
   "min": 0.0,
   "p50": 0.0,
   "p95": 0.0,
   "p99": 0.0,
   "max": 0.0,
   "max_hits_of_300": 0,
   "permutation_pvalue_vs_300_of_300": 0.004975
  },
  "hindsight_oracle_doc_null_admissible": {
   "mean": 0.0,
   "sd": 0.0,
   "min": 0.0,
   "p50": 0.0,
   "p95": 0.0,
   "p99": 0.0,
   "max": 0.0,
   "max_hits_of_300": 0,
   "permutation_pvalue_vs_300_of_300": 0.004975,
   "note": "max pooled doc attribution over all doc-null-admissible (subset, threshold) candidates on the same 300 units, in hindsight"
  },
  "fixed_six_field_contract_6_of_16": {
   "mean": 0.0,
   "sd": 0.0,
   "min": 0.0,
   "p50": 0.0,
   "p95": 0.0,
   "p99": 0.0,
   "max": 0.0,
   "max_hits_of_300": 0
  },
  "selection_counts_relaxed": {
   "agent,patient,polarity,quantity,time_dir,modality,attribution,causation": 2000
  }
 },
 "null_B_sentence_reshuffle_within_condition": {
  "description": "each document draws 16 of the 800 condition sentences without replacement: per-condition sentence mask marginals are preserved, document-level alignment is destroyed; the exact strict 10-fold nested selection rule is re-run",
  "procedure_511_subsets": {
   "mean": 0.996533,
   "sd": 0.003202,
   "min": 0.986667,
   "p50": 0.996667,
   "p95": 1.0,
   "p99": 1.0,
   "max": 1.0,
   "max_hits_of_300": 300,
   "permutation_pvalue_vs_300_of_300": 0.343284
  },
  "hindsight_oracle_admissible_candidates": {
   "mean": 0.999983,
   "sd": 0.000236,
   "min": 0.996667,
   "p50": 1.0,
   "p95": 1.0,
   "p99": 1.0,
   "max": 1.0,
   "max_hits_of_300": 300,
   "permutation_pvalue_vs_300_of_300": 0.995025
  },
  "fixed_six_field_contract_6_of_16": {
   "mean": 0.993967,
   "sd": 0.004166,
   "min": 0.98,
   "p50": 0.993333,
   "p95": 1.0,
   "p99": 1.0,
   "max": 1.0,
   "max_hits_of_300": 300
  },
  "selection_counts": {
   "agent,polarity,quantity,modality,attribution": 317,
   "agent,polarity,quantity,time_dir,modality,attribution": 367,
   "agent,polarity,quantity,time_dir,attribution": 1179,
   "agent,quantity,time_dir,modality,attribution": 80,
   "agent,polarity,quantity,attribution,causation": 2,
   "polarity,quantity,modality,attribution,causation": 35,
   "polarity,quantity,time_dir,attribution,causation": 16,
   "agent,polarity,quantity,time_dir,modality": 2,
   "agent,polarity,time_dir,attribution": 1,
   "agent,polarity,attribution": 1
  }
 }
}
```

## 3. 50/50 split-half selection

```json
{
 "n_splits": 500,
 "seed": 20270103,
 "split": "25 dev documents (150 units) / 25 held-out documents (150 units)",
 "heldout_doc_attribution": {
  "mean": 0.995933,
  "sd": 0.010247,
  "min": 0.966667,
  "p2.5": 0.966667,
  "p50": 1.0,
  "p97.5": 1.0,
  "max": 1.0,
  "mean_hits_of_150": 149.39,
  "splits_below_0.99": 69
 },
 "dev_in_sample_attribution": {
  "mean": 1.0,
  "min": 1.0
 },
 "selection_optimism_mean_dev_minus_heldout": 0.004067,
 "selection_counts": {
  "agent,polarity,quantity,time_dir,modality,attribution@6/16": 431,
  "agent,polarity,quantity,time_dir,modality,attribution@7/16": 40,
  "agent,polarity,quantity,time_dir,attribution,causation@6/16": 29
 },
 "heldout_by_selection": {
  "agent,polarity,quantity,time_dir,modality,attribution@6/16": {
   "n": 431,
   "mean": 1.0,
   "min": 1.0
  },
  "agent,polarity,quantity,time_dir,modality,attribution@7/16": {
   "n": 40,
   "mean": 0.973333,
   "min": 0.973333
  },
  "agent,polarity,quantity,time_dir,attribution,causation@6/16": {
   "n": 29,
   "mean": 0.966667,
   "min": 0.966667
  }
 }
}
```

## 4. Rule-hyperparameter sensitivity

```json
{
 "budget_0.5": {
  "null_bound_1e-03": {
   "heldout_hits": 299,
   "heldout_n": 300,
   "heldout": 0.996667,
   "selection": {
    "agent,polarity,quantity,time_dir,attribution": 10
   }
  },
  "null_bound_1e-06": {
   "heldout_hits": 299,
   "heldout_n": 300,
   "heldout": 0.996667,
   "selection": {
    "agent,polarity,quantity,time_dir,attribution": 10
   }
  },
  "null_bound_1e-09": {
   "heldout_hits": 299,
   "heldout_n": 300,
   "heldout": 0.996667,
   "selection": {
    "agent,polarity,quantity,time_dir,attribution": 10
   }
  },
  "null_bound_1e-12": {
   "heldout_hits": 299,
   "heldout_n": 300,
   "heldout": 0.996667,
   "selection": {
    "agent,polarity,quantity,time_dir,attribution": 10
   }
  }
 },
 "budget_0.75": {
  "null_bound_1e-03": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 8,
    "agent,polarity,quantity,modality,attribution": 2
   }
  },
  "null_bound_1e-06": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 8,
    "agent,polarity,quantity,modality,attribution": 2
   }
  },
  "null_bound_1e-09": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 8,
    "agent,polarity,quantity,modality,attribution": 2
   }
  },
  "null_bound_1e-12": {
   "heldout_hits": 299,
   "heldout_n": 300,
   "heldout": 0.996667,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 8,
    "agent,polarity,quantity,time_dir,attribution": 2
   }
  }
 },
 "budget_1.0": {
  "null_bound_1e-03": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-06": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-09": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-12": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  }
 },
 "budget_1.25": {
  "null_bound_1e-03": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-06": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-09": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-12": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  }
 },
 "budget_1.5": {
  "null_bound_1e-03": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-06": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-09": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-12": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  }
 },
 "budget_2.0": {
  "null_bound_1e-03": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-06": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-09": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  },
  "null_bound_1e-12": {
   "heldout_hits": 300,
   "heldout_n": 300,
   "heldout": 1.0,
   "selection": {
    "agent,polarity,quantity,time_dir,modality,attribution": 10
   }
  }
 }
}
```

## 4b. Threshold-grid sensitivity

```json
{
 "6_to_10_of_16_paper": {
  "thresholds_of_16": [
   6,
   7,
   8,
   9,
   10
  ],
  "heldout_hits": 300,
  "heldout_n": 300,
  "heldout": 1.0,
  "selection": {
   "agent,polarity,quantity,time_dir,modality,attribution@6/16": 10
  }
 },
 "5_to_10_of_16": {
  "thresholds_of_16": [
   5,
   6,
   7,
   8,
   9,
   10
  ],
  "heldout_hits": 300,
  "heldout_n": 300,
  "heldout": 1.0,
  "selection": {
   "agent,polarity,quantity,time_dir,modality,attribution@6/16": 10
  }
 },
 "6_to_12_of_16": {
  "thresholds_of_16": [
   6,
   7,
   8,
   9,
   10,
   11,
   12
  ],
  "heldout_hits": 300,
  "heldout_n": 300,
  "heldout": 1.0,
  "selection": {
   "agent,polarity,quantity,time_dir,modality,attribution@6/16": 10
  }
 },
 "7_to_11_of_16": {
  "thresholds_of_16": [
   7,
   8,
   9,
   10,
   11
  ],
  "heldout_hits": 299,
  "heldout_n": 300,
  "heldout": 0.996667,
  "selection": {
   "agent,polarity,quantity,time_dir,attribution@8/16": 9,
   "agent,polarity,quantity,time_dir,attribution@9/16": 1
  }
 },
 "single_6_of_16": {
  "thresholds_of_16": [
   6
  ],
  "heldout_hits": 300,
  "heldout_n": 300,
  "heldout": 1.0,
  "selection": {
   "agent,polarity,quantity,time_dir,modality,attribution@6/16": 10
  }
 },
 "single_8_of_16": {
  "thresholds_of_16": [
   8
  ],
  "heldout_hits": 300,
  "heldout_n": 300,
  "heldout": 1.0,
  "selection": {
   "agent,polarity,quantity,time_dir,attribution@8/16": 10
  }
 },
 "single_10_of_16": {
  "thresholds_of_16": [
   10
  ],
  "heldout_hits": 299,
  "heldout_n": 300,
  "heldout": 0.996667,
  "selection": {
   "agent,polarity,attribution@10/16": 9,
   "agent,polarity,quantity@10/16": 1
  }
 }
}
```

## 4c. Closed-class-only exhaustive search (63 subsets)

```json
{
 "closed_class_fields": [
  "polarity",
  "quantity",
  "time_dir",
  "modality",
  "attribution",
  "causation"
 ],
 "subsets_in_family": 63,
 "selection_counts": {
  "polarity,quantity,time_dir,attribution,causation": 10
 },
 "heldout_hits": 300,
 "heldout_n": 300,
 "heldout": 1.0,
 "selected_fields": [
  "polarity",
  "quantity",
  "time_dir",
  "attribution",
  "causation"
 ],
 "threshold_of_16": 6,
 "per_condition_heldout": {
  "rt": 1.0,
  "ko": 1.0,
  "hi": 1.0,
  "zh": 1.0,
  "ar": 1.0,
  "de": 1.0
 },
 "details": {
  "fields": [
   "polarity",
   "quantity",
   "time_dir",
   "attribution",
   "causation"
  ],
  "n_fields": 5,
  "threshold_fraction": 0.375,
  "threshold_of_16": 6,
  "distinct_values_in_generator_sample": 144,
  "collision_probability_f_C": 0.00698373,
  "H2_deg_bits": 7.1618,
  "H2_hat_plugin_bits": 6.9258,
  "doc_null_bound_id_addressed": 8.7496e-10,
  "L_max_bits": 0.5886,
  "mean_sentence_tpr": 0.7825,
  "sentence_tpr_per_condition": {
   "rt": 0.67625,
   "ko": 0.71625,
   "hi": 0.8875,
   "zh": 0.665,
   "ar": 0.7625,
   "de": 0.9875
  },
  "doc_attribution_per_condition_insample": {
   "rt": 1.0,
   "ko": 1.0,
   "hi": 1.0,
   "zh": 1.0,
   "ar": 1.0,
   "de": 1.0
  },
  "doc_attribution_insample_pooled": 1.0
 },
 "semantic_checks": {
  "selected_threshold": {
   "threshold_of_16": 6,
   "pairs": 14700,
   "id_free_sentence_rule_false_pairs": 90,
   "id_free_sentence_rule_rate": 0.006122,
   "id_free_distinct_value_rule_false_pairs": 24,
   "id_free_distinct_value_rule_rate": 0.001633
  },
  "half_sentences_8_of_16": {
   "threshold_of_16": 8,
   "pairs": 14700,
   "id_free_sentence_rule_false_pairs": 9,
   "id_free_sentence_rule_rate": 0.000612,
   "id_free_distinct_value_rule_false_pairs": 0,
   "id_free_distinct_value_rule_rate": 0.0
  },
  "vocabulary_holdout": {
   "id": {
    "hits": 1827,
    "n": 2346,
    "rate": 0.778772
   },
   "ood_any": {
    "hits": 3756,
    "n": 4800,
    "rate": 0.7825
   },
   "ood_both_entities_held_out": {
    "hits": 1827,
    "n": 2346,
    "rate": 0.778772
   },
   "ood_one_entity_held_out": {
    "hits": 1929,
    "n": 2454,
    "rate": 0.786064
   },
   "doc_attribution_lexicon_A_selected_threshold": 1.0,
   "doc_attribution_lexicon_B_selected_threshold": 1.0
  },
  "edited_tamper": {
   "selected_contract": {
    "in_contract_fields": [
     "attribution",
     "causation",
     "polarity",
     "quantity",
     "time_dir"
    ],
    "outside_contract_fields": [
     "agent",
     "modality",
     "patient"
    ],
    "false_accept_in_contract": 0.023667,
    "reads_edit_in_contract": 0.786,
    "accepted_outside_contract": 0.775,
    "n_in_contract": 3000,
    "n_outside_contract": 1800,
    "per_field_accepted": {
     "agent": 0.766667,
     "attribution": 0.011667,
     "causation": 0.1,
     "modality": 0.748333,
     "patient": 0.81,
     "polarity": 0.005,
     "quantity": 0.001667,
     "time_dir": 0.0
    }
   },
   "core6_control_recomputed": {
    "false_accept_in_contract": 0.002333,
    "accepted_outside_contract": 0.750556,
    "committed_false_accept_in_contract": 0.002333,
    "committed_accepted_outside_contract": 0.750556
   },
   "control_matches_committed": true
  }
 }
}
```

## 5. Out-of-draw validation (W4)

```json
{
 "draw": "paper/results/w4_kaggle_gpu (doc ids D0000--D0049), same synthetic template generator",
 "caveat": "W4 is a second draw from the same generator (not a new domain, shared lexicon); the W4 run predates the rule, so this is an out-of-draw frozen-application check, not a pre-registered new-domain test.",
 "sanity_reproduces_committed_w4": {
  "recomputed_cat4_8_of_16": 298,
  "committed_cat4_8_of_16": 298,
  "matches": true
 },
 "primary_selected_contract_applied_to_w4": {
  "fields": [
   "agent",
   "polarity",
   "quantity",
   "time_dir",
   "modality",
   "attribution"
  ],
  "threshold_of_16": 6,
  "pooled_hits": 298,
  "pooled_n": 300,
  "pooled": 0.993333,
  "per_condition": {
   "rt": {
    "hits": 49,
    "n": 50,
    "rate": 0.98
   },
   "ko": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "hi": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "zh": {
    "hits": 49,
    "n": 50,
    "rate": 0.98
   },
   "ar": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "de": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   }
  },
  "sentence_tpr_per_condition": {
   "rt": 0.6637,
   "ko": 0.6975,
   "hi": 0.9938,
   "zh": 0.6375,
   "ar": 0.6813,
   "de": 0.83
  },
  "mean_sentence_tpr": 0.7506
 },
 "core6_6_of_16_applied_to_w4": {
  "fields": [
   "agent",
   "predicate",
   "polarity",
   "quantity",
   "time_dir",
   "attribution"
  ],
  "threshold_of_16": 6,
  "pooled_hits": 296,
  "pooled_n": 300,
  "pooled": 0.986667,
  "per_condition": {
   "rt": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "ko": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "hi": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "zh": {
    "hits": 49,
    "n": 50,
    "rate": 0.98
   },
   "ar": {
    "hits": 47,
    "n": 50,
    "rate": 0.94
   },
   "de": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   }
  },
  "sentence_tpr_per_condition": {
   "rt": 0.7913,
   "ko": 0.7475,
   "hi": 0.955,
   "zh": 0.615,
   "ar": 0.5413,
   "de": 0.8263
  },
  "mean_sentence_tpr": 0.7461
 },
 "exhaustive_nested_on_w4": {
  "heldout_hits": 300,
  "heldout_n": 300,
  "heldout": 1.0,
  "selection": {
   "agent,polarity,quantity,time_dir,attribution,causation": 10
  }
 },
 "w4_selected_contract_on_w4": {
  "fields": [
   "agent",
   "polarity",
   "quantity",
   "time_dir",
   "attribution",
   "causation"
  ],
  "threshold_of_16": 7,
  "pooled_hits": 300,
  "pooled_n": 300,
  "pooled": 1.0,
  "per_condition": {
   "rt": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "ko": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "hi": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "zh": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "ar": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "de": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   }
  },
  "sentence_tpr_per_condition": {
   "rt": 0.7987,
   "ko": 0.81,
   "hi": 0.9962,
   "zh": 0.7475,
   "ar": 0.69,
   "de": 0.985
  },
  "mean_sentence_tpr": 0.8379
 },
 "w4_selected_contract_transferred_to_primary": {
  "fields": [
   "agent",
   "polarity",
   "quantity",
   "time_dir",
   "attribution",
   "causation"
  ],
  "threshold_of_16": 7,
  "pooled_hits": 283,
  "pooled_n": 300,
  "pooled": 0.943333,
  "per_condition": {
   "rt": {
    "hits": 40,
    "n": 50,
    "rate": 0.8
   },
   "ko": {
    "hits": 45,
    "n": 50,
    "rate": 0.9
   },
   "hi": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "zh": {
    "hits": 48,
    "n": 50,
    "rate": 0.96
   },
   "ar": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "de": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   }
  },
  "sentence_tpr_per_condition": {
   "rt": 0.5275,
   "ko": 0.5625,
   "hi": 0.8725,
   "zh": 0.5825,
   "ar": 0.7612,
   "de": 0.9875
  },
  "mean_sentence_tpr": 0.7156
 },
 "full_data_selection_on_w4": {
  "fields": [
   "agent",
   "polarity",
   "quantity",
   "time_dir",
   "attribution",
   "causation"
  ],
  "threshold_of_16": 7,
  "pooled_hits": 300,
  "pooled_n": 300,
  "pooled": 1.0,
  "per_condition": {
   "rt": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "ko": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "hi": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "zh": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "ar": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   },
   "de": {
    "hits": 50,
    "n": 50,
    "rate": 1.0
   }
  },
  "sentence_tpr_per_condition": {
   "rt": 0.7987,
   "ko": 0.81,
   "hi": 0.9962,
   "zh": 0.7475,
   "ar": 0.69,
   "de": 0.985
  },
  "mean_sentence_tpr": 0.8379,
  "mean_dev_doc_attribution": 1.0,
  "on_primary": {
   "fields": [
    "agent",
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "causation"
   ],
   "threshold_of_16": 7,
   "pooled_hits": 283,
   "pooled_n": 300,
   "pooled": 0.943333,
   "per_condition": {
    "rt": {
     "hits": 40,
     "n": 50,
     "rate": 0.8
    },
    "ko": {
     "hits": 45,
     "n": 50,
     "rate": 0.9
    },
    "hi": {
     "hits": 50,
     "n": 50,
     "rate": 1.0
    },
    "zh": {
     "hits": 48,
     "n": 50,
     "rate": 0.96
    },
    "ar": {
     "hits": 50,
     "n": 50,
     "rate": 1.0
    },
    "de": {
     "hits": 50,
     "n": 50,
     "rate": 1.0
    }
   },
   "sentence_tpr_per_condition": {
    "rt": 0.5275,
    "ko": 0.5625,
    "hi": 0.8725,
    "zh": 0.5825,
    "ar": 0.7612,
    "de": 0.9875
   },
   "mean_sentence_tpr": 0.7156
  }
 }
}
```
