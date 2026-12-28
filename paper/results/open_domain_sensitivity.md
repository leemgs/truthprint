# Open-domain sensitivity analyses (deterministic re-score of committed extractions)

No API call, no network: every number recomputes from `paper/results/open_domain/05_extractions.jsonl` and the gold specs by `scripts/eval_open_domain_sensitivity.py`.

## Leave-one-field-out contract ablation (main extractor X1)

| Variant | Fields | f | H2 (bits) | Clean | Para | Translated | Trans. doc attr. | id-free FP | Edit in-contract rej. |
|---|---|---|---|---|---|---|---|---|---|
| cat4 | 4 | 8.60e-03 | 6.86 | 0.767 | 0.675 | 0.758 | 1.000 | 817/85680 | 0.904 (n=52) |
| cat4-polarity | 3 | 1.72e-02 | 5.86 | 0.833 | 0.833 | 0.825 | 1.000 | 1697/85680 | 0.846 (n=39) |
| cat4-quantity | 3 | 7.48e-02 | 3.74 | 0.767 | 0.675 | 0.767 | 1.000 | 6923/85680 | 0.872 (n=39) |
| cat4-time_dir | 3 | 2.53e-02 | 5.30 | 0.900 | 0.792 | 0.881 | 1.000 | 2311/85680 | 1.000 (n=39) |
| cat4-attribution | 3 | 1.96e-02 | 5.68 | 0.775 | 0.692 | 0.775 | 1.000 | 1639/85680 | 0.872 (n=39) |
| cat6 | 6 | 1.23e-03 | 9.67 | 0.658 | 0.500 | 0.642 | 0.896 | 202/85680 | 0.923 (n=78) |
| cat6-modality | 5 | 3.23e-03 | 8.28 | 0.667 | 0.542 | 0.658 | 0.896 | 380/85680 | 0.938 (n=65) |
| cat6-causation | 5 | 3.27e-03 | 8.26 | 0.758 | 0.617 | 0.742 | 1.000 | 443/85680 | 0.892 (n=65) |
| core6 | 6 | 4.66e-06 | 17.71 | 0.767 | 0.042 | 0.360 | 0.250 | 0/85680 | 0.938 (n=80) |
| core6-polarity | 5 | 9.31e-06 | 16.71 | 0.833 | 0.042 | 0.385 | 0.333 | 0/85680 | 0.910 (n=67) |
| core6-quantity | 5 | 4.05e-05 | 14.59 | 0.767 | 0.042 | 0.362 | 0.250 | 0/85680 | 0.925 (n=67) |
| core6-time_dir | 5 | 1.37e-05 | 16.16 | 0.900 | 0.050 | 0.419 | 0.354 | 0/85680 | 1.000 (n=67) |
| core6-attribution | 5 | 1.06e-05 | 16.53 | 0.775 | 0.042 | 0.367 | 0.271 | 0/85680 | 0.925 (n=67) |
| core6-predicate | 5 | 8.84e-05 | 13.47 | 0.767 | 0.383 | 0.450 | 0.479 | 15/85680 | 0.924 (n=66) |
| core6-agent | 5 | 4.53e-04 | 11.11 | 0.767 | 0.058 | 0.613 | 0.854 | 28/85680 | 0.924 (n=66) |
| full9 | 9 | 5.62e-09 | 27.41 | 0.608 | 0.017 | 0.202 | 0.062 | 0/85680 | 0.950 (n=120) |
| full9-agent | 8 | 5.47e-07 | 20.80 | 0.608 | 0.017 | 0.319 | 0.167 | 0/85680 | 0.943 (n=106) |
| full9-patient | 8 | 6.64e-07 | 20.52 | 0.658 | 0.033 | 0.300 | 0.167 | 0/85680 | 0.943 (n=106) |
| full9-predicate | 8 | 1.07e-07 | 23.16 | 0.608 | 0.133 | 0.254 | 0.146 | 0/85680 | 0.943 (n=106) |
| full9-modality | 8 | 1.48e-08 | 26.01 | 0.617 | 0.017 | 0.215 | 0.062 | 0/85680 | 0.963 (n=107) |
| full9-causation | 8 | 1.50e-08 | 25.99 | 0.708 | 0.017 | 0.240 | 0.062 | 0/85680 | 0.935 (n=107) |
| full9-attribution | 8 | 1.28e-08 | 26.22 | 0.617 | 0.017 | 0.208 | 0.062 | 0/85680 | 0.944 (n=107) |
| full9-time_dir | 8 | 1.65e-08 | 25.85 | 0.733 | 0.025 | 0.231 | 0.062 | 0/85680 | 0.981 (n=107) |
| full9-quantity | 8 | 4.89e-08 | 24.29 | 0.608 | 0.017 | 0.202 | 0.062 | 0/85680 | 0.944 (n=107) |
| full9-polarity | 8 | 1.12e-08 | 26.41 | 0.667 | 0.017 | 0.219 | 0.083 | 0/85680 | 0.935 (n=107) |

## Field error decomposition, X1 (correct / abstain / misread)

**clean**

| Field | correct | abstain | misread |
|---|---|---|---|
| agent | 120 | 0 | 0 |
| patient | 112 | 0 | 8 |
| predicate | 120 | 0 | 0 |
| polarity | 109 | 0 | 11 |
| quantity | 120 | 0 | 0 |
| time_dir | 101 | 0 | 19 |
| modality | 119 | 0 | 1 |
| attribution | 119 | 0 | 1 |
| causation | 107 | 0 | 13 |

**para**

| Field | correct | abstain | misread |
|---|---|---|---|
| agent | 72 | 0 | 48 |
| patient | 46 | 0 | 74 |
| predicate | 8 | 0 | 112 |
| polarity | 98 | 0 | 22 |
| quantity | 119 | 1 | 0 |
| time_dir | 103 | 0 | 17 |
| modality | 112 | 0 | 8 |
| attribution | 117 | 0 | 3 |
| causation | 103 | 0 | 17 |

**translated**

| Field | correct | abstain | misread |
|---|---|---|---|
| agent | 293 | 0 | 187 |
| patient | 304 | 0 | 176 |
| predicate | 368 | 0 | 112 |
| polarity | 436 | 0 | 44 |
| quantity | 475 | 4 | 1 |
| time_dir | 409 | 0 | 71 |
| modality | 469 | 0 | 11 |
| attribution | 471 | 0 | 9 |
| causation | 424 | 0 | 56 |

**edit**

| Field | correct | abstain | misread |
|---|---|---|---|
| agent | 106 | 0 | 14 |
| patient | 98 | 0 | 22 |
| predicate | 106 | 0 | 14 |
| polarity | 95 | 0 | 25 |
| quantity | 106 | 1 | 13 |
| time_dir | 96 | 0 | 24 |
| modality | 109 | 0 | 11 |
| attribution | 103 | 0 | 17 |
| causation | 95 | 0 | 25 |

Core6 sentence failures, X1:

- clean: correct 92, any_misread 28
- para: any_misread 115, correct 5
- translated: correct 173, any_misread 306, abstention_only 1
- edit: any_misread 84, correct 35, abstention_only 1

## Six-sentence subset vs full 120 (main extractor)

| Contract | Scope | Clean | Para | KO | Edit |
|---|---|---|---|---|---|
| cat4 | full120 | 0.767 (n=120) | 0.675 (n=120) | 0.725 (n=120) | 0.475 (n=120) |
| cat4 | subset6 | 0.833 (n=6) | 0.833 (n=6) | 1.000 (n=6) | 0.667 (n=6) |
| core6 | full120 | 0.767 (n=120) | 0.042 (n=120) | 0.342 (n=120) | 0.292 (n=120) |
| core6 | subset6 | 0.833 (n=6) | 0.000 (n=6) | 0.500 (n=6) | 0.333 (n=6) |
| full9 | full120 | 0.608 (n=120) | 0.017 (n=120) | 0.217 (n=120) | 0.050 (n=120) |
| full9 | subset6 | 0.833 (n=6) | 0.000 (n=6) | 0.500 (n=6) | 0.000 (n=6) |

## Extractor agreement on the shared 24 texts

| Pair | Field agreement (mean over 9 fields) | core6 sentence-verdict agreement |
|---|---|---|
| X1-X2 | 0.963 | 0.833 (20/24) |
| X1-X3 | 0.972 | 0.917 (22/24) |
| X2-X3 | 0.972 | 0.917 (22/24) |

Subset power illustration: 5/6 has Wilson 95% CI [0.436, 0.970] vs 100/120 [0.757, 0.889].
