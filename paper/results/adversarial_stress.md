# Adversarial stress suite (R7, offline)

Deterministic rule-based text perturbations on the committed NLLB translations re-extracted with the frozen Stage-2 lexicon; no model, no network, no new data.

## A1-A4 text attacks: break-point curves (pooled over 6 conditions, 300 doc units)

| Attack | eligible | Contract | baseline doc | baseline TPR | break k (doc<0.5) | phi |
|---|---:|---|---:|---:|---:|---:|
| negation_insert | 0.484 | cat4 | 1.000 | 0.918 | None | None |
| negation_insert | 0.484 | cat6 | 0.887 | 0.678 | 6 | 0.375 |
| negation_insert | 0.484 | core6 | 0.960 | 0.740 | 6 | 0.375 |
| negation_insert | 0.484 | robust7 | 0.847 | 0.636 | 4 | 0.25 |
| negation_insert | 0.484 | full9 | 0.430 | 0.455 | None | None |
| negation_insert | 0.484 | closed5 | 0.983 | 0.782 | 8 | 0.5 |
| negation_insert | 0.484 | exhaustive6 | 0.943 | 0.721 | 6 | 0.375 |
| negation_flip | 0.963 | cat4 | 1.000 | 0.918 | 9 | 0.5625 |
| negation_flip | 0.963 | cat6 | 0.887 | 0.678 | 6 | 0.375 |
| negation_flip | 0.963 | core6 | 0.960 | 0.740 | 6 | 0.375 |
| negation_flip | 0.963 | robust7 | 0.847 | 0.636 | 4 | 0.25 |
| negation_flip | 0.963 | full9 | 0.430 | 0.455 | None | None |
| negation_flip | 0.963 | closed5 | 0.983 | 0.782 | 7 | 0.4375 |
| negation_flip | 0.963 | exhaustive6 | 0.943 | 0.721 | 6 | 0.375 |
| agent_oov | 0.910 | cat4 | 1.000 | 0.918 | None | None |
| agent_oov | 0.910 | cat6 | 0.887 | 0.678 | None | None |
| agent_oov | 0.910 | core6 | 0.960 | 0.740 | 6 | 0.375 |
| agent_oov | 0.910 | robust7 | 0.847 | 0.636 | 4 | 0.25 |
| agent_oov | 0.910 | full9 | 0.430 | 0.455 | None | None |
| agent_oov | 0.910 | closed5 | 0.983 | 0.782 | None | None |
| agent_oov | 0.910 | exhaustive6 | 0.943 | 0.721 | 6 | 0.375 |
| patient_oov | 0.826 | cat4 | 1.000 | 0.918 | None | None |
| patient_oov | 0.826 | cat6 | 0.887 | 0.678 | None | None |
| patient_oov | 0.826 | core6 | 0.960 | 0.740 | None | None |
| patient_oov | 0.826 | robust7 | 0.847 | 0.636 | None | None |
| patient_oov | 0.826 | full9 | 0.430 | 0.455 | None | None |
| patient_oov | 0.826 | closed5 | 0.983 | 0.782 | None | None |
| patient_oov | 0.826 | exhaustive6 | 0.943 | 0.721 | None | None |
| predicate_oov | 0.825 | cat4 | 1.000 | 0.918 | None | None |
| predicate_oov | 0.825 | cat6 | 0.887 | 0.678 | None | None |
| predicate_oov | 0.825 | core6 | 0.960 | 0.740 | 6 | 0.375 |
| predicate_oov | 0.825 | robust7 | 0.847 | 0.636 | 4 | 0.25 |
| predicate_oov | 0.825 | full9 | 0.430 | 0.455 | None | None |
| predicate_oov | 0.825 | closed5 | 0.983 | 0.782 | None | None |
| predicate_oov | 0.825 | exhaustive6 | 0.943 | 0.721 | None | None |
| open_oov_all | 0.665 | cat4 | 1.000 | 0.918 | None | None |
| open_oov_all | 0.665 | cat6 | 0.887 | 0.678 | None | None |
| open_oov_all | 0.665 | core6 | 0.960 | 0.740 | 5 | 0.3125 |
| open_oov_all | 0.665 | robust7 | 0.847 | 0.636 | 4 | 0.25 |
| open_oov_all | 0.665 | full9 | 0.430 | 0.455 | None | None |
| open_oov_all | 0.665 | closed5 | 0.983 | 0.782 | None | None |
| open_oov_all | 0.665 | exhaustive6 | 0.943 | 0.721 | 6 | 0.375 |
| quantity_drift | 0.744 | cat4 | 1.000 | 0.918 | 9 | 0.5625 |
| quantity_drift | 0.744 | cat6 | 0.887 | 0.678 | 5 | 0.3125 |
| quantity_drift | 0.744 | core6 | 0.960 | 0.740 | 7 | 0.4375 |
| quantity_drift | 0.744 | robust7 | 0.847 | 0.636 | 4 | 0.25 |
| quantity_drift | 0.744 | full9 | 0.430 | 0.455 | None | None |
| quantity_drift | 0.744 | closed5 | 0.983 | 0.782 | 7 | 0.4375 |
| quantity_drift | 0.744 | exhaustive6 | 0.943 | 0.721 | 6 | 0.375 |
| time_drift | 0.971 | cat4 | 1.000 | 0.918 | 8 | 0.5 |
| time_drift | 0.971 | cat6 | 0.887 | 0.678 | 6 | 0.375 |
| time_drift | 0.971 | core6 | 0.960 | 0.740 | 6 | 0.375 |
| time_drift | 0.971 | robust7 | 0.847 | 0.636 | 4 | 0.25 |
| time_drift | 0.971 | full9 | 0.430 | 0.455 | None | None |
| time_drift | 0.971 | closed5 | 0.983 | 0.782 | 7 | 0.4375 |
| time_drift | 0.971 | exhaustive6 | 0.943 | 0.721 | 6 | 0.375 |

Full curves for the headline cells are in the JSON (`text_attacks[attack].contracts[c].curve`).

## A5 splicing (cyclic donor)

- cat4: k=8 attr_A=0.623333, attr_B=0.63, both=0.446667; ambiguity mean docs=1.2533, units with >=2 docs=0.4467
- core6: k=8 attr_A=0.186667, attr_B=0.143333, both=0.05; ambiguity mean docs=0.33, units with >=2 docs=0.05
- closed5: k=8 attr_A=0.29, attr_B=0.283333, both=0.18; ambiguity mean docs=0.5733, units with >=2 docs=0.18
- exhaustive6: k=8 attr_A=0.14, attr_B=0.166667, both=0.06; ambiguity mean docs=0.3067, units with >=2 docs=0.06

## A6 truncation and reordering

- cat4 fixed8 doc attr by k: 1:0.000, 2:0.000, 4:0.000, 6:0.000, 8:0.560, 10:0.923, 12:0.977, 16:1.000
- cat4 relative doc attr by k: 1:0.920, 2:0.990, 4:0.990, 6:0.997, 8:0.993, 10:0.993, 12:0.993, 16:1.000
- cat4 id-free distinct-rule false pair rate by k: 1:0.2799, 2:0.4692, 4:0.2888, 6:0.1799, 8:0.1052, 10:0.06122, 12:0.02843, 16:0.005102 (pairs 14700); min k at <=1%: 13, <=1e-4: None
- core6 fixed8 doc attr by k: 1:0.000, 2:0.000, 4:0.000, 6:0.000, 8:0.133, 10:0.487, 12:0.740, 16:0.960
- core6 relative doc attr by k: 1:0.767, 2:0.907, 4:0.927, 6:0.927, 8:0.933, 10:0.937, 12:0.943, 16:0.960
- core6 id-free distinct-rule false pair rate by k: 1:0.06088, 2:0.1161, 4:0.01932, 6:0.001565, 8:0.000204, 10:0.000136, 12:0, 16:0 (pairs 14700); min k at <=1%: 5, <=1e-4: 7
- closed5 fixed8 doc attr by k: 1:0.000, 2:0.000, 4:0.000, 6:0.000, 8:0.263, 10:0.587, 12:0.807, 16:0.983
- closed5 relative doc attr by k: 1:0.783, 2:0.950, 4:0.947, 6:0.960, 8:0.943, 10:0.973, 12:0.973, 16:0.983
- closed5 id-free distinct-rule false pair rate by k: 1:0.1035, 2:0.1902, 4:0.0483, 6:0.01313, 8:0.004422, 10:0.00102, 12:0.000136, 16:0 (pairs 14700); min k at <=1%: 5, <=1e-4: 11
- reorder cat4: position-addressed 0.0, unordered 1.0, id-travels 1.0
- reorder core6: position-addressed 0.0, unordered 0.966667, id-travels 0.96
- reorder closed5: position-addressed 0.0, unordered 0.983333, id-travels 0.983333

## A7 attacks on the distinct-value rule

- record-oracle query cost (uniform 192): {'15': {'distinct_rule_t8_draws': 139.27, 'sentence_rule_s2_t8_draws_need4_distinct': 57.28, 'distinct_rule_t5_draws': 74.74, 'naive_t_over_qbar': 102.4}, '16': {'distinct_rule_t8_draws': 127.27, 'sentence_rule_s2_t8_draws_need4_distinct': 53.28, 'distinct_rule_t5_draws': 69.28, 'naive_t_over_qbar': 96.0}}
- modal stuffing Wikipedia cat4: {'top5': {'false_docs': 4, 'n_docs': 120, 'rate': 0.033333, 'ci': {'rate': 0.033333, 'lo': 0.013038, 'hi': 0.08258, 'k': 4, 'n': 120}}, 'top6': {'false_docs': 1, 'n_docs': 120, 'rate': 0.008333, 'ci': {'rate': 0.008333, 'lo': 0.001473, 'hi': 0.045696, 'k': 1, 'n': 120}}, 'top7': {'false_docs': 0, 'n_docs': 120, 'rate': 0.0, 'ci': {'rate': 0.0, 'lo': 0.0, 'hi': 0.031019, 'k': 0, 'n': 120}}, 'top8': {'false_docs': 0, 'n_docs': 120, 'rate': 0.0, 'ci': {'rate': 0.0, 'lo': 0.0, 'hi': 0.031019, 'k': 0, 'n': 120}}, 'random_doc_pair_distinct5': {'false_pairs': 34, 'pairs': 14280, 'rate': 0.002381}}
- modal stuffing Wikipedia core6: {'top5': {'false_docs': 0, 'n_docs': 120, 'rate': 0.0, 'ci': {'rate': 0.0, 'lo': 0.0, 'hi': 0.031019, 'k': 0, 'n': 120}}, 'top6': {'false_docs': 0, 'n_docs': 120, 'rate': 0.0, 'ci': {'rate': 0.0, 'lo': 0.0, 'hi': 0.031019, 'k': 0, 'n': 120}}, 'top7': {'false_docs': 0, 'n_docs': 120, 'rate': 0.0, 'ci': {'rate': 0.0, 'lo': 0.0, 'hi': 0.031019, 'k': 0, 'n': 120}}, 'top8': {'false_docs': 0, 'n_docs': 120, 'rate': 0.0, 'ci': {'rate': 0.0, 'lo': 0.0, 'hi': 0.031019, 'k': 0, 'n': 120}}, 'random_doc_pair_distinct5': {'false_pairs': 0, 'pairs': 14280, 'rate': 0.0}, 'template_top8_core6_docs_with_ge8': {'hits': 0, 'n_docs': 50}, 'template_top5_core6_docs_with_ge5': {'hits': 0, 'n_docs': 50}}
