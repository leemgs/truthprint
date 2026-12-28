# Dependence, loss-budget, closed-tier and agreement decomposition

Recomputed from committed data only (no model, no API). `scripts/eval_dependence_and_budget.py`.

## A. Closed-domain closed-tier re-scoring (4,800 NLLB translations)

| Contract | Mean sent. TPR | Doc attr range | L=-log2 TPR | within 1 bit? | f | H2 |
|---|---|---|---|---|---|---|
| cat4 | 0.918 | 1.00--1.00 | 0.12 | yes | 2.12e-02 | 5.48 |
| cat6 | 0.678 | 0.68--1.00 | 0.56 | yes | 2.30e-03 | 8.14 |
| core6 | 0.740 | 0.90--1.00 | 0.43 | yes | 5.15e-03 | 7.29 |
| robust7 | 0.636 | 0.70--1.00 | 0.65 | yes | 1.73e-03 | 8.39 |
| full9 | 0.455 | 0.02--0.94 | 1.13 | no | 1.75e-04 | 9.45 |

### Per-condition cat4 / cat6 sentence TPR and document attribution

| Contract | rt | ko | hi | zh | ar | de |
|---|---|---|---|---|---|---|
| cat4 TPR | 0.931 | 0.968 | 0.966 | 0.891 | 0.764 | 0.988 |
| cat4 doc | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| cat6 TPR | 0.556 | 0.610 | 0.877 | 0.507 | 0.759 | 0.760 |
| cat6 doc | 0.76 | 0.90 | 1.00 | 0.68 | 1.00 | 0.98 |
| core6 TPR | 0.720 | 0.684 | 0.901 | 0.666 | 0.619 | 0.850 |
| core6 doc | 0.98 | 0.94 | 1.00 | 0.94 | 0.90 | 1.00 |

### Closed-domain per-field recovery and loss contribution (pooled 4,800)

| Field | rate | -log2 rate |
|---|---|---|
| agent | 0.922 | 0.12 |
| patient | 0.826 | 0.27 |
| predicate | 0.872 | 0.20 |
| polarity | 0.995 | 0.01 |
| quantity | 0.976 | 0.04 |
| time_dir | 0.971 | 0.04 |
| modality | 0.863 | 0.21 |
| attribution | 0.973 | 0.04 |
| causation | 0.853 | 0.23 |

Per-condition closed vs open loss sum:

| Contract | rt | ko | hi | zh | ar | de |
|---|---|---|---|---|---|---|
| cat4 closed / open | 0.10 / 0.00 | 0.05 / 0.00 | 0.05 / 0.00 | 0.17 / 0.00 | 0.39 / 0.00 | 0.02 / 0.00 |
| cat6 closed / open | 0.94 / 0.00 | 0.77 / 0.00 | 0.19 / 0.00 | 0.84 / 0.00 | 0.41 / 0.00 | 0.42 / 0.00 |
| core6 closed / open | 0.10 / 0.37 | 0.05 / 0.51 | 0.05 / 0.10 | 0.17 / 0.39 | 0.39 / 0.34 | 0.02 / 0.22 |
| full9 closed / open | 0.94 / 0.60 | 0.77 / 0.58 | 0.19 / 0.38 | 0.84 / 0.51 | 0.41 / 1.63 | 0.42 / 0.23 |

## B. Open-domain one-bit loss budget (extractor X1)

| Contract | Clean TPR (L) | Para TPR (L) | Transl. TPR (L) | Clean doc | Para doc | Transl. doc |
|---|---|---|---|---|---|---|
| cat4 | 0.767 (0.38) | 0.675 (0.57) | 0.758 (0.40) | 1.000 | 1.000 | 1.000 |
| cat6 | 0.658 (0.60) | 0.500 (1.00) | 0.642 (0.64) | 0.917 | 0.583 | 0.896 |
| core6 | 0.767 (0.38) | 0.042 (4.58) | 0.360 (1.47) | 1.000 | 0.000 | 0.250 |
| robust7 | 0.758 (0.40) | 0.033 (4.91) | 0.348 (1.52) | 1.000 | 0.000 | 0.229 |
| full9 | 0.608 (0.72) | 0.017 (5.91) | 0.202 (2.31) | 0.833 | 0.000 | 0.062 |

Per-field recovery and loss (translation vs paraphrase):

| Field | clean | para | L_para | trans | L_trans |
|---|---|---|---|---|---|
| agent | 1.000 | 0.600 | 0.74 | 0.610 | 0.71 |
| patient | 0.933 | 0.383 | 1.38 | 0.633 | 0.66 |
| predicate | 1.000 | 0.067 | 3.91 | 0.767 | 0.38 |
| polarity | 0.908 | 0.817 | 0.29 | 0.908 | 0.14 |
| quantity | 1.000 | 0.992 | 0.01 | 0.990 | 0.02 |
| time_dir | 0.842 | 0.858 | 0.22 | 0.852 | 0.23 |
| modality | 0.992 | 0.933 | 0.10 | 0.977 | 0.03 |
| attribution | 0.992 | 0.975 | 0.04 | 0.981 | 0.03 |
| causation | 0.892 | 0.858 | 0.22 | 0.883 | 0.18 |

Loss split (translation): closed 0.62 bits, open 1.75 bits.
Loss split (paraphrase): closed 0.88 bits, open 6.03 bits.

## C. Within-document dependence and correlated null (core6, n=16)

Closed gold: docs {'n_docs': 50, 'distinct_core6_min': 13, 'distinct_core6_max': 16, 'distinct_core6_mean': 15.28, 'repeated_sentence_share': 0.0875, 'distinct_agent_mean_of_16': 3.94, 'distinct_predicate': [1]}
Open gold: {'n_docs': 12, 'distinct_core6_min': 10, 'distinct_core6_max': 10, 'distinct_core6_mean': 10.0, 'repeated_sentence_share': 0.0, 'distinct_agent_mean_of_10': 10.0, 'repeated_agent_sentence_share': 0.0}
Core6 measured floor f = 5.15e-03; i.i.d. model q = 0.0793, pair false attribution predicted 1.12e-05 vs measured 5.1e-06.

| Block size s (repeated value) | independent blocks m | blocks needed | pair false attribution | ratio to i.i.d. |
|---|---|---|---|---|
| 1 | 16 | 8 | 1.28e-05 | 1.1x |
| 2 | 8 | 4 | 2.24e-03 | 199.8x |
| 4 | 4 | 2 | 3.46e-02 | 3081.6x |
| 8 | 2 | 1 | 1.54e-01 | 13697.9x |
| 16 | 1 | 1 | 8.02e-02 | 7135.6x |

Both documents single repeated value: 5.15e-03.

### Document-cluster bootstrap of the measured sentence FPR (core6)

| Policy | sentence FPR | cond x doc cluster CI | doc cluster CI |
|---|---|---|---|
| single | 0.00410 | [0.00400, 0.00420] | [0.00395, 0.00425] |
| all | 0.00461 | [0.00450, 0.00472] | [0.00446, 0.00476] |

## D. A1 vs automatic contract match (n=50)

- cat4: auto+ 38, both+ 34, A1+ auto- 10 (of which A1 all-9 correct 7), A1- auto+ 4, both- 2, agree 0.72, kappa 0.074, pos. agreement 0.77
- core6: auto+ 17, both+ 16, A1+ auto- 28 (of which A1 all-9 correct 23), A1- auto+ 1, both- 5, agree 0.42, kappa 0.067, pos. agreement 0.36
- full9: auto+ 14, both+ 14, A1+ auto- 30 (of which A1 all-9 correct 25), A1- auto+ 0, both- 6, agree 0.40, kappa 0.101, pos. agreement 0.32

all-9 correct vs auto full9: {'a1_all9_correct': 43, 'auto_full9_positive': 14, 'both_positive': 14, 'a1_all9_only': 29, 'auto_only': 0, 'agreement': 0.42}
