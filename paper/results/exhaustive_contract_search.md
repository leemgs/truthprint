# Exhaustive field-subset contract search and selective-disclosure frontier (offline)

Post hoc; committed files only (`realmt_b2` extractions, `edited_tamper` translations, 800-fact generator sample seed 7); no model call, no new data.

## Exhaustive contract search

- **named_lattice**: held-out 298/300 = 0.993333 (CI [0.993333, 0.983333, 1.0]); selections {'polarity,quantity,time_dir,attribution': 9, 'agent,predicate,polarity,quantity,time_dir,attribution': 1}
- **exhaustive_all_subsets**: held-out 300/300 = 1.0 (CI [1.0, 1.0, 1.0]); selections {'agent,polarity,quantity,time_dir,modality,attribution': 10}
- **exhaustive_with_predicate**: held-out 299/300 = 0.996667 (CI [0.996667, 0.99, 1.0]); selections {'agent,predicate,polarity,quantity,time_dir,attribution': 10}
- **exhaustive_without_predicate**: held-out 300/300 = 1.0 (CI [1.0, 1.0, 1.0]); selections {'agent,polarity,quantity,time_dir,modality,attribution': 10}

### Selected contract (exhaustive)

```json
{
 "fields": [
  "agent",
  "polarity",
  "quantity",
  "time_dir",
  "modality",
  "attribution"
 ],
 "n_fields": 6,
 "threshold_fraction": 0.375,
 "threshold_of_16": 6,
 "distinct_values_in_generator_sample": 436,
 "collision_probability_f_C": 0.00172716,
 "H2_deg_bits": 9.1774,
 "H2_hat_plugin_bits": 8.3929,
 "doc_null_bound_id_addressed": 2.0945e-13,
 "L_max_bits": 0.74,
 "mean_sentence_tpr": 0.721,
 "sentence_tpr_per_condition": {
  "rt": 0.59875,
  "ko": 0.63125,
  "hi": 0.94125,
  "zh": 0.635,
  "ar": 0.76,
  "de": 0.76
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
}
```

### Semantic checks of the selected contract

```json
{
 "selected_threshold": {
  "threshold_of_16": 6,
  "pairs": 14700,
  "id_free_sentence_rule_false_pairs": 0,
  "id_free_sentence_rule_rate": 0.0,
  "id_free_distinct_value_rule_false_pairs": 0,
  "id_free_distinct_value_rule_rate": 0.0
 },
 "half_sentences_8_of_16": {
  "threshold_of_16": 8,
  "pairs": 14700,
  "id_free_sentence_rule_false_pairs": 0,
  "id_free_sentence_rule_rate": 0.0,
  "id_free_distinct_value_rule_false_pairs": 0,
  "id_free_distinct_value_rule_rate": 0.0
 },
 "vocabulary_holdout": {
  "id": {
   "hits": 1699,
   "n": 2346,
   "rate": 0.724211
  },
  "ood_any": {
   "hits": 1762,
   "n": 4800,
   "rate": 0.367083
  },
  "ood_both_entities_held_out": {
   "hits": 0,
   "n": 2346,
   "rate": 0.0
  },
  "ood_one_entity_held_out": {
   "hits": 1762,
   "n": 2454,
   "rate": 0.718011
  },
  "doc_attribution_lexicon_A_selected_threshold": 0.54,
  "doc_attribution_lexicon_B_selected_threshold": 0.546667
 },
 "edited_tamper": {
  "selected_contract": {
   "in_contract_fields": [
    "agent",
    "attribution",
    "modality",
    "polarity",
    "quantity",
    "time_dir"
   ],
   "outside_contract_fields": [
    "causation",
    "patient"
   ],
   "false_accept_in_contract": 0.01,
   "reads_edit_in_contract": 0.719722,
   "accepted_outside_contract": 0.736667,
   "n_in_contract": 3600,
   "n_outside_contract": 1200,
   "per_field_accepted": {
    "agent": 0.0,
    "attribution": 0.011667,
    "causation": 0.758333,
    "modality": 0.038333,
    "patient": 0.715,
    "polarity": 0.008333,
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
```

### Fold-assignment sensitivity (exhaustive)

```json
{
 "n_random_partitions": 200,
 "seed": 20270102,
 "random_partitions": {
  "mean": 1.0,
  "sd": 0.0,
  "min": 1.0,
  "p2.5": 1.0,
  "p97.5": 1.0,
  "max": 1.0,
  "partitions_below_0.99": 0,
  "partitions_all_folds_same_contract": 200,
  "selection_counts_over_2000_fits": {
   "agent,polarity,quantity,time_dir,modality,attribution": 2000
  }
 },
 "leave_one_document_out": {
  "heldout_hits": 300,
  "heldout_n": 300,
  "pooled": 1.0,
  "selection_counts": {
   "agent,polarity,quantity,time_dir,modality,attribution": 50
  }
 }
}
```

## Selective-disclosure floor frontier

```json
{
 "n_subsets": 511,
 "n_fact_sample": 800,
 "seed": 7,
 "monotonicity_checks": 18660,
 "monotonicity_violations": 0,
 "best_subset_by_disclosed_field_count": {
  "1": {
   "fields": [
    "patient"
   ],
   "f_C": 0.24936796,
   "H2_deg_bits": 2.0037,
   "H2_hat_plugin_bits": 1.9982,
   "distinct": 4
  },
  "2": {
   "fields": [
    "agent",
    "patient"
   ],
   "f_C": 0.06182416,
   "H2_deg_bits": 4.0157,
   "H2_hat_plugin_bits": 3.9886,
   "distinct": 16
  },
  "3": {
   "fields": [
    "agent",
    "patient",
    "quantity"
   ],
   "f_C": 0.01524718,
   "H2_deg_bits": 6.0353,
   "H2_hat_plugin_bits": 5.9233,
   "distinct": 64
  },
  "4": {
   "fields": [
    "agent",
    "patient",
    "quantity",
    "modality"
   ],
   "f_C": 0.00511577,
   "H2_deg_bits": 7.6108,
   "H2_hat_plugin_bits": 7.2969,
   "distinct": 189
  },
  "5": {
   "fields": [
    "agent",
    "patient",
    "quantity",
    "modality",
    "attribution"
   ],
   "f_C": 0.0017209,
   "H2_deg_bits": 9.1826,
   "H2_hat_plugin_bits": 8.3959,
   "distinct": 438
  },
  "6": {
   "fields": [
    "agent",
    "patient",
    "quantity",
    "modality",
    "attribution",
    "causation"
   ],
   "f_C": 0.00057885,
   "H2_deg_bits": 10.7545,
   "H2_hat_plugin_bits": 9.0954,
   "distinct": 649
  },
  "7": {
   "fields": [
    "agent",
    "patient",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation"
   ],
   "f_C": 0.00029412,
   "H2_deg_bits": 11.7313,
   "H2_hat_plugin_bits": 9.3393,
   "distinct": 717
  },
  "8": {
   "fields": [
    "agent",
    "patient",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation"
   ],
   "f_C": 0.00017522,
   "H2_deg_bits": 12.4786,
   "H2_hat_plugin_bits": 9.4548,
   "distinct": 748
  },
  "9": {
   "fields": [
    "agent",
    "patient",
    "predicate",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation"
   ],
   "f_C": 0.00017522,
   "H2_deg_bits": 12.4786,
   "H2_hat_plugin_bits": 9.4548,
   "distinct": 748
  }
 },
 "named_contracts": {
  "cat4": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution"
   ],
   "f_C": 0.02116083,
   "H2_deg_bits": 5.5625,
   "H2_hat_plugin_bits": 5.4814,
   "distinct": 48
  },
  "cat6": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "modality",
    "causation"
   ],
   "f_C": 0.00229975,
   "H2_deg_bits": 8.7643,
   "H2_hat_plugin_bits": 8.1392,
   "distinct": 360
  },
  "core6": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "predicate",
    "agent"
   ],
   "f_C": 0.00515019,
   "H2_deg_bits": 7.6012,
   "H2_hat_plugin_bits": 7.2891,
   "distinct": 191
  },
  "robust7": {
   "fields": [
    "agent",
    "predicate",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution"
   ],
   "f_C": 0.00172716,
   "H2_deg_bits": 9.1774,
   "H2_hat_plugin_bits": 8.3929,
   "distinct": 436
  },
  "full9": {
   "fields": [
    "agent",
    "patient",
    "predicate",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation"
   ],
   "f_C": 0.00017522,
   "H2_deg_bits": 12.4786,
   "H2_hat_plugin_bits": 9.4548,
   "distinct": 748
  }
 },
 "full_disclosure_H2_deg_bits": 12.4786
}
```
