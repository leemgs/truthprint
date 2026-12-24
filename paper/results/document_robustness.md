# Document-level robustness: lexicon dependence, dependence validation, thresholds, sentence loss, mixed conditions

Recomputed from committed data only (no model, no API): `scripts/eval_document_robustness.py`.

## A. Lexicon-dependence curve (core6, 4,800 NLLB translations)

Open-class lexicon markers: 141 ({'en': 18, 'ko': 19, 'hi': 17, 'zh': 24, 'ar': 39, 'de': 24}). Baseline: cat4 sentence TPR 0.918, doc 1.00--1.00; core6 sentence TPR 0.740, doc 0.90--1.00.

| Removed per language | core6 sent. TPR | core6 doc mean | core6 doc min cond. | TPR / baseline | full9 doc mean |
|---|---|---|---|---|---|
| 10% | 0.623 | 0.791 | 0.675 | 0.841 | 0.280 |
| 20% | 0.467 | 0.536 | 0.332 | 0.631 | 0.120 |
| 30% | 0.417 | 0.456 | 0.310 | 0.564 | 0.066 |
| 40% | 0.275 | 0.246 | 0.160 | 0.372 | 0.012 |
| 50% | 0.212 | 0.147 | 0.045 | 0.287 | 0.001 |
| 75% | 0.057 | 0.012 | 0.000 | 0.077 | 0.000 |
| 100% | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

Leave-one-value-out (all languages):

| Field | Value | Contract | removed | sent. TPR | d TPR | doc attr | d doc |
|---|---|---|---:|---:|---:|---:|---:|
| agent | the developer | core6 | 9 | 0.553 | -0.187 | 0.707 | -0.253 |
| agent | the engineer | core6 | 7 | 0.548 | -0.192 | 0.690 | -0.270 |
| agent | the operator | core6 | 12 | 0.568 | -0.172 | 0.757 | -0.203 |
| agent | the analyst | core6 | 8 | 0.551 | -0.189 | 0.707 | -0.253 |
| patient | server error | full9 | 17 | 0.285 | -0.170 | 0.187 | -0.243 |
| patient | memory leak | full9 | 15 | 0.363 | -0.093 | 0.280 | -0.150 |
| patient | config drift | full9 | 19 | 0.372 | -0.083 | 0.280 | -0.150 |
| patient | cache miss | full9 | 13 | 0.346 | -0.109 | 0.230 | -0.200 |
| predicate | FIX | core6 | 41 | 0.000 | -0.740 | 0.000 | -0.960 |

Single-marker lexicon (one marker per field-value-language, 87 removed): core6 sent. TPR 0.515, doc 0.613 (min 0.000).

## B. Dependence validation, threshold sweep, sentence-drop robustness

Generator ledger: {'distinct_values': 191, 'n_docs': 50, 'n_records': 800}; released ledger: {'distinct_values': 187, 'n_docs': 50, 'n_records': 800}.

### Block-null Monte Carlo vs exact model (per-pair false attribution)

| s | exact model | gen. ledger MC | ratio | released ledger MC | ratio |
|---|---:|---:|---:|---:|---:|
| 1 | 1.28e-05 | 1.26e-05 | 0.99 | 1.51e-05 | 1.18 |
| 2 | 2.24e-03 | 2.25e-03 | 1.00 | 2.41e-03 | 1.07 |
| 4 | 3.46e-02 | 3.46e-02 | 1.00 | 3.58e-02 | 1.03 |
| 8 | 1.54e-01 | 1.54e-01 | 1.00 | 1.57e-01 | 1.02 |
| 16 | 8.02e-02 | 8.01e-02 | 1.00 | 8.16e-02 | 1.02 |

Real-extractor repeated-block null (complete extracted records 3731/4800 = 0.777; 0.998 of complete records lie in the released 187-value space; emitted records: 187 distinct, cross-collision with gold 0.00647 vs gold floor 0.00534, weighted presence 4.90/50 vs uniform 4.09/50):

| s | pair false attribution [Wilson] | exact model | ratio |
|---|---:|---:|---:|
| 1 | 6.71e-05 [6.22e-05, 7.24e-05] | 1.28e-05 | 5.25 |
| 2 | 4.99e-03 [4.93e-03, 5.05e-03] | 2.24e-03 | 2.22 |
| 4 | 5.08e-02 [5.06e-02, 5.10e-02] | 3.46e-02 | 1.47 |
| 8 | 1.86e-01 [1.86e-01, 1.87e-01] | 1.54e-01 | 1.21 |
| 16 | 9.82e-02 [9.79e-02, 9.85e-02] | 8.02e-02 | 1.23 |

### Document-attribution threshold sweep (core6)

| threshold t | mean attribution | min cond. | per condition (ko/hi/zh/ar/de/rt) | i.i.d. null per pair | any-of-50 |
|---:|---:|---:|---|---:|---:|
| 5 | 0.997 | 0.98 | 1.00/1.00/1.00/0.98/1.00/1.00 | 6.91e-03 | 2.93e-01 |
| 6 | 0.997 | 0.98 | 1.00/1.00/1.00/0.98/1.00/1.00 | 1.07e-03 | 5.23e-02 |
| 7 | 0.983 | 0.94 | 0.98/1.00/0.98/0.94/1.00/1.00 | 1.31e-04 | 6.55e-03 |
| 8 | 0.960 | 0.90 | 0.94/1.00/0.94/0.90/1.00/0.98 | 1.28e-05 | 6.39e-04 |
| 9 | 0.917 | 0.72 | 0.94/1.00/0.90/0.72/0.98/0.96 | 9.88e-07 | 4.94e-05 |
| 10 | 0.810 | 0.54 | 0.76/1.00/0.70/0.54/0.98/0.88 | 6.04e-08 | 3.02e-06 |
| 11 | 0.707 | 0.44 | 0.60/1.00/0.50/0.44/0.94/0.76 | 2.89e-09 | 1.45e-07 |
| 12 | 0.563 | 0.24 | 0.40/0.98/0.34/0.24/0.86/0.56 | 1.06e-10 | 5.31e-09 |

### Sentence-drop robustness (random removal of d sentences, 200 draws)

| dropped | kept | rule | mean attribution | min cond. | i.i.d. null per pair | any-of-50 |
|---:|---:|---|---:|---:|---:|---:|
| 0 | 16 | fixed_8_of_16 | 0.960 | 0.90 | 1.28e-05 | 6.39e-04 |
| 0 | 16 | relative_half | 0.960 | 0.90 | 1.28e-05 | 6.39e-04 |
| 1 | 15 | fixed_8_of_16 | 0.938 | 0.81 | 6.88e-06 | 3.44e-04 |
| 1 | 15 | relative_half | 0.938 | 0.81 | 6.88e-06 | 3.44e-04 |
| 2 | 14 | fixed_8_of_16 | 0.895 | 0.70 | 3.46e-06 | 1.73e-04 |
| 2 | 14 | relative_half | 0.957 | 0.87 | 4.56e-05 | 2.28e-03 |
| 4 | 12 | fixed_8_of_16 | 0.753 | 0.50 | 6.62e-07 | 3.31e-05 |
| 4 | 12 | relative_half | 0.950 | 0.85 | 1.65e-04 | 8.19e-03 |
| 6 | 10 | fixed_8_of_16 | 0.503 | 0.23 | 6.99e-08 | 3.50e-06 |
| 6 | 10 | relative_half | 0.944 | 0.84 | 6.02e-04 | 2.97e-02 |
| 8 | 8 | fixed_8_of_16 | 0.161 | 0.02 | 1.81e-09 | 9.03e-08 |
| 8 | 8 | relative_half | 0.938 | 0.84 | 2.24e-03 | 1.06e-01 |

## C. Mixed-condition documents (k sentences from a second language translation)

| k swapped | mean doc attr | min pair | max pair |
|---:|---:|---:|---:|
| 0 | 0.960 | 0.900 | 1.000 |
| 4 | 0.971 | 0.898 | 1.000 |
| 8 | 0.975 | 0.898 | 1.000 |
| 12 | 0.975 | 0.902 | 1.000 |
| 16 | 0.960 | 0.900 | 1.000 |

## D. Field-correlation-aware document bootstrap (5,000 resamples of 16-sentence documents)

| cond | measured doc attr | max abs phi | bootstrap mean | bootstrap 95% CI | product-of-rates prediction |
|---|---:|---:|---:|---|---:|
| ko | 0.940 | 0.152 | 0.963 | [0.900, 1.000] | 0.962 |
| hi | 1.000 | 0.081 | 1.000 | [1.000, 1.000] | 1.000 |
| zh | 0.940 | 0.145 | 0.950 | [0.880, 1.000] | 0.960 |
| ar | 0.900 | 0.133 | 0.890 | [0.800, 0.960] | 0.862 |
| de | 1.000 | 0.125 | 1.000 | [1.000, 1.000] | 1.000 |
| rt | 0.980 | 0.159 | 0.984 | [0.940, 1.000] | 0.984 |

## E. Hosted cache metadata audit

37 JSONL files scanned; 6 carry a `model` field; response-metadata fields found: 0 (`response_id_or_timestamp_recorded = False`).
