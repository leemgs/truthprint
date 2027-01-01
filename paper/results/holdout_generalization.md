# Held-out, nested, and out-of-vocabulary generalization (W1/W2/Q3)

Offline re-extraction from `paper/results/realmt_b2` (800 facts, 4,800 NLLB translations, 50 docs x 16 sentences) and `paper/results/open_domain` (120 sentences, 12 docs). Seed 20261224; 2000 document-cluster bootstrap resamples.

## Contract floors (800-fact generator sample, seed 7; same estimator as contract_ablation)

| contract | fields | distinct | H2 (bits) | f (unbiased) |
|---|---|---:|---:|---:|
| cat4 | polarity+quantity+time_dir+attribution | 48 | 5.481364 | 0.021161 |
| cat6 | polarity+quantity+time_dir+attribution+modality+causation | 360 | 8.139236 | 0.0023 |
| core6 | polarity+quantity+time_dir+attribution+predicate+agent | 191 | 7.289122 | 0.00515 |
| robust7 | agent+predicate+polarity+quantity+time_dir+modality+attribution | 436 | 8.392895 | 0.001727 |
| full9 | agent+patient+predicate+polarity+quantity+time_dir+modality+attribution+causation | 748 | 9.454822 | 0.000175 |

## In-sample (all 4,800 translations, threshold 8/16)

| contract | mean sentence TPR | L_max | doc attribution @0.5 | doc @0.375 |
|---|---:|---:|---:|---:|
| cat4 | 0.917917 | 0.388828 | 1.0 | 1.0 |
| cat6 | 0.678333 | 0.97852 | 0.886667 | 0.966667 |
| core6 | 0.74 | 0.692571 | 0.96 | 0.996667 |
| robust7 | 0.635833 | 0.895663 | 0.846667 | 0.976667 |
| full9 | 0.455417 | 1.964376 | 0.43 | 0.656667 |

## Nested selection (pre-registered rule)

Rule: admissible: L_max(C) <= 1 bit on dev (Cor.1 budget) AND analytic id-addressed document-null bound P[Bin(16,a)>=ceil(16t)] <= 1e-9 per pair with a=f_C+(1-f_C)2^-32 (Prop.4, entry supplied); objective: maximize mean dev document attribution; tie-break higher H2(C), then stricter threshold; lattice: contracts {cat4,cat6,core6,robust7,full9} x thresholds {6/16..10/16}; the id-free majority tail (q=1-(1-f)^16) is reported separately in eval_contract_roles.py

- selections over 10 document folds: {'cat4': 9, 'core6': 1}
- held-out document attribution: **0.993333** (298/300), cluster-bootstrap 95% CI [0.993333, 0.983333, 1.0]
- held-out sentence TPR of the selected contract: 0.895208 Wilson [0.895208, 0.886225, 0.903559]
- in-sample oracle (same rule on all data): {'contract': 'cat4', 'threshold': 0.5, 'doc_attribution': 1.0}; selection optimism 0.006667

| fold | chosen contract | threshold | held-out doc attribution | held-out sentence TPR |
|---|---|---:|---:|---:|
| 0 | cat4 | 0.5 | 1.0 | 0.908333 |
| 1 | cat4 | 0.5 | 1.0 | 0.920833 |
| 2 | cat4 | 0.5 | 1.0 | 0.925 |
| 3 | cat4 | 0.5 | 1.0 | 0.90625 |
| 4 | cat4 | 0.5 | 1.0 | 0.9125 |
| 5 | cat4 | 0.5625 | 0.966667 | 0.910417 |
| 6 | core6 | 0.375 | 0.966667 | 0.697917 |
| 7 | cat4 | 0.5 | 1.0 | 0.93125 |
| 8 | cat4 | 0.5 | 1.0 | 0.914583 |
| 9 | cat4 | 0.5 | 1.0 | 0.925 |

### Sensitivity of the nested estimate to the fold assignment (2027-01-01)

- design: identical nested rule as nested_doc_cv, refitted on random 10-fold partitions of the same 50 documents (200 splits, seed 20270101); plus leave-one-document-out. Offline, committed extractions only; post-hoc sensitivity check, no new data.
- reference systematic split (the paper's): 298/300 (0.993333), selections {'cat4': 9, 'core6': 1}
- 200 random 10-fold partitions: pooled held-out document attribution mean 0.993633, SD 0.000957, range 0.993333--0.996667 (p2.5 0.993333, p97.5 0.996667); splits below 0.9933: 0/200; selection patterns over the 2,000 fold fits: {'cat4:9,core6:1': 200}
- leave-one-document-out (50 folds): pooled held-out attribution 0.993333 (298/300), selections {'cat4': 49, 'core6': 1}

### Leave-one-language-out nested selection

- selections: {'cat4': 5, 'core6': 1}; held-out doc attribution mean 0.996667 (min 0.98, max 1.0)

| held-out language | chosen | threshold | doc attribution | sentence TPR |
|---|---|---:|---:|---:|
| rt | cat4 | 0.5 | 1.0 | 0.93125 |
| ko | cat4 | 0.5 | 1.0 | 0.9675 |
| hi | cat4 | 0.5 | 1.0 | 0.96625 |
| zh | cat4 | 0.5 | 1.0 | 0.89125 |
| ar | core6 | 0.375 | 0.98 | 0.61875 |
| de | cat4 | 0.5 | 1.0 | 0.9875 |

### core6 fixed a priori, threshold nested

- thresholds chosen: {'0.375': 10}; held-out doc attribution 0.996667 (299/300), CI [0.996667, 0.99, 1.0]

## Vocabulary-held-out (out-of-vocabulary) 2-fold cross-validation

- vocab fold A: {'agents': ['the developer', 'the engineer'], 'patients': ['server error', 'memory leak']}
- vocab fold B: {'agents': ['the operator', 'the analyst'], 'patients': ['config drift', 'cache miss']}
- sentence counts: {'id_sentences': 391, 'ood_both_entities': 391, 'ood_one_entity': 409}
- entity-marker rate (agent or patient marker returned): {'ood_both_entities': 0.0, 'ood_any': 0.470208, 'id': 0.985081}

| subset | cat4 | cat6 | core6 | robust7 | full9 |
|---|---:|---:|---:|---:|---:|
| in-vocabulary (ID) | 0.919864 | 0.676044 | 0.72549 | 0.621057 | 0.431373 |
| OOD, any entity held out | 0.917917 | 0.678333 | 0.385417 | 0.332292 | 0.0 |
| OOD, both entities held out | 0.919864 | 0.676044 | 0.0 | 0.0 | 0.0 |
| OOD, one entity held out | 0.916055 | 0.680522 | 0.753871 | 0.649959 | 0.0 |

OOD (both entities held out) field recovery: agent 0.0, patient 0.0, predicate 0.853367, polarity 0.993606, quantity 0.979113, time_dir 0.972293, modality 0.859335, attribution 0.970588, causation 0.845695

Per-lexicon document attribution (all 50 docs x 6 conditions): {'A': {'cat4_doc_attribution': 1.0, 'core6_doc_attribution': 0.273333}, 'B': {'cat4_doc_attribution': 1.0, 'core6_doc_attribution': 0.206667}}

### Vocabulary coverage curve (exact over all 256 entity-vocabulary subsets)

| coverage | cat4 | cat6 | core6 | robust7 | full9 |
|---:|---:|---:|---:|---:|---:|
| 0.0 | 0.917917 | 0.678333 | 0.0 | 0.0 | 0.0 |
| 0.125 | 0.917917 | 0.678333 | 0.0925 | 0.079479 | 0.0 |
| 0.25 | 0.917917 | 0.678333 | 0.185 | 0.158958 | 0.016265 |
| 0.375 | 0.917917 | 0.678333 | 0.2775 | 0.238438 | 0.048795 |
| 0.5 | 0.917917 | 0.678333 | 0.37 | 0.317917 | 0.097589 |
| 0.625 | 0.917917 | 0.678333 | 0.4625 | 0.397396 | 0.162649 |
| 0.75 | 0.917917 | 0.678333 | 0.555 | 0.476875 | 0.243973 |
| 0.875 | 0.917917 | 0.678333 | 0.6475 | 0.556354 | 0.341562 |
| 1.0 | 0.917917 | 0.678333 | 0.74 | 0.635833 | 0.455417 |

## Open-domain leave-one-document-out nested selection

- selections: {'cat4': 12}; held-out doc attribution 0.986111 (71/72), CI [0.986111, 0.958333, 1.0]
