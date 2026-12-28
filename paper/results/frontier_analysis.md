# Typed predicate vs. metric proximity, the contract frontier, and the open-domain dissection

Derived from committed result files; no model run. `scripts/eval_frontier_analysis.py` regenerates this file and `frontier_analysis.json`.

## 1. The (benign survival, tamper rejection) plane

Mean translation TPR at the matched 1% FPR over the six conditions (rt, ko, hi, zh, ar, de) and single-field tamper rejection (n=200). SemStamp has no tamper row in the committed run.

| Encoder | Method | mean TPR@1%FPR | min | max | tamper rejection |
|---|---|---:|---:|---:|---:|
| static | `meaning-digest` | 1.000 | 1.000 | 1.000 | 1.000 |
| static | `SemStamp` | 0.079 | 0.020 | 0.300 | --- |
| static | `SimHash-hash` | 0.463 | 0.050 | 0.973 | 0.000 |
| static | `MinHash-hash` | 0.123 | 0.000 | 0.737 | 0.000 |
| static | `exact-hash` | 0.003 | 0.000 | 0.020 | 1.000 |
| paraphrase-tuned | `meaning-digest` | 1.000 | 1.000 | 1.000 | 1.000 |
| paraphrase-tuned | `SemStamp` | 0.093 | 0.030 | 0.213 | --- |
| paraphrase-tuned | `SimHash-hash` | 0.998 | 0.990 | 1.000 | 0.005 |
| paraphrase-tuned | `MinHash-hash` | 0.123 | 0.000 | 0.737 | 0.000 |
| paraphrase-tuned | `exact-hash` | 0.003 | 0.000 | 0.020 | 1.000 |

## 2. Wilson 95% CI widths

Open-domain contract width (pooled translation n=480; clean/para n=120):

| Contract | clean | para | translated | translated CI | width |
|---|---:|---:|---:|---|---:|
| `core6` | 0.767 (w 0.150) | 0.042 (w 0.076) | 0.360 | [0.319,0.404] | 0.086 |
| `robust7` | 0.758 (w 0.152) | 0.033 (w 0.070) | 0.348 | [0.307,0.392] | 0.085 |
| `full9` | 0.608 (w 0.172) | 0.017 (w 0.054) | 0.202 | [0.169,0.240] | 0.072 |
| `cat4` | 0.767 (w 0.150) | 0.675 (w 0.165) | 0.758 | [0.718,0.794] | 0.076 |
| `cat6` | 0.658 (w 0.167) | 0.500 (w 0.176) | 0.642 | [0.598,0.683] | 0.085 |

Matched-FPR meaning-digest CI width per condition: rt 0.0126, ko 0.0126, hi 0.0126, zh 0.0126, ar 0.0126, de 0.0126.

## 3. Open-domain failure dissection (extractor X1)

Clean English (n=120): core6 pass 92, cat4 pass 92, all-9 exact 73; sentences with any mismatch 47; core6 misses 28.

Field mismatches on clean English: agent 0, patient 8, predicate 0, polarity 11, quantity 0, time_dir 19, modality 1, attribution 1, causation 13.

Agent exact 120/120; predicate exact 120/120.

Core6-failure decomposition (clean): polarity 11, time_dir 19, attribution 1.

Mismatch directions on clean English:

- patient: reactor safety->protocol reactor safety x1, storage technology->project storage technology x1, advanced lithography machine->lithography machine x1, deep network space->deep network space station x1, load peak pricing->load peak pricing scheme x1, generative guidance tool->document generative guidance tool x1, chain cold warehouse->chain cold warehou x1, farming fish license->farming fish licen x1
- polarity: negative->positive x11
- time_dir: previous->none x9, following->none x8, none->previous x2
- modality: asserted->necessary x1
- attribution: vendor->none x1
- causation: none->purpose x10, none->cause x2, cause->none x1

Among the 92 clean-realized sentences (lexeme columns: sentences failing on that field):

| Condition | core6 pass | cat4 pass | fails | open only | both | closed only | agent | patient | predicate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| para | 5 | 79 | 87 | 54 | 33 | 0 | 41 | 56 | 85 |
| t1_ko | 40 | 85 | 52 | 41 | 10 | 1 | 39 | 20 | 20 |
| t1_zh | 40 | 91 | 52 | 44 | 8 | 0 | 41 | 17 | 15 |
| t1_de | 41 | 89 | 51 | 40 | 9 | 2 | 35 | 20 | 22 |
| t1_ar | 48 | 89 | 44 | 34 | 9 | 1 | 34 | 22 | 16 |

Open-domain free single-field edits (predicate is editable here, unlike the template):

| Edited field | core6 false accept (n) | core6 reads | full9 false accept (n) | full9 reads |
|---|---:|---:|---:|---:|
| agent | 0.000 (14) | 0.714 | 0.000 (14) | 0.571 |
| attribution | 0.000 (13) | 0.462 | 0.000 (13) | 0.154 |
| causation | 0.692 (13) | 0.692 | 0.000 (13) | 0.615 |
| modality | 0.615 (13) | 0.615 | 0.154 (13) | 0.385 |
| patient | 0.929 (14) | 0.929 | 0.000 (14) | 0.714 |
| polarity | 0.000 (13) | 1.000 | 0.000 (13) | 0.769 |
| predicate | 0.000 (14) | 0.857 | 0.000 (14) | 0.714 |
| quantity | 0.000 (13) | 0.538 | 0.000 (13) | 0.538 |
| time_dir | 0.385 (13) | 0.462 | 0.308 (13) | 0.308 |

## 4. The contract frontier (closed domain, 800 facts)

Specificity bits bought against robustness bits spent (`-log2` sentence-rate loss, Corollary 1's currency).

| Contract | fields | H2 | floor | mean TPR | doc attr. | dBits | dLoss |
|---|---:|---:|---:|---:|---|---:|---:|
| `core6` | 6 | 7.289 | 5.150e-03 | 0.740 | 0.90-1.00 | +0.000 | +0.000 |
| `core6_minus_agent` | 5 | 5.481 | 2.116e-02 | 0.806 | 0.90-1.00 | -1.808 | -0.123 |
| `core6_minus_attribution` | 5 | 5.895 | 1.557e-02 | 0.756 | 0.94-1.00 | -1.394 | -0.031 |
| `core6_minus_polarity` | 5 | 6.420 | 1.044e-02 | 0.743 | 0.90-1.00 | -0.869 | -0.005 |
| `core6_minus_predicate` | 5 | 7.289 | 5.150e-03 | 0.844 | 1.00-1.00 | +0.000 | -0.189 |
| `core6_minus_quantity` | 5 | 5.519 | 2.058e-02 | 0.756 | 0.94-1.00 | -1.770 | -0.031 |
| `core6_minus_time_dir` | 5 | 6.409 | 1.054e-02 | 0.766 | 0.90-1.00 | -0.881 | -0.051 |
| `core6_plus_causation` | 7 | 8.405 | 1.702e-03 | 0.629 | 0.50-1.00 | +1.116 | +0.235 |
| `core6_plus_modality` | 7 | 8.393 | 1.727e-03 | 0.636 | 0.70-1.00 | +1.104 | +0.219 |
| `core6_plus_patient` | 7 | 8.599 | 1.330e-03 | 0.629 | 0.02-1.00 | +1.310 | +0.235 |
| `full9` | 9 | 9.455 | 1.752e-04 | 0.455 | 0.02-0.94 | +2.166 | +0.700 |
| `robust7` | 7 | 8.393 | 1.727e-03 | 0.636 | 0.70-1.00 | +1.104 | +0.219 |

Leave-one-out exchange rate (what each core6 field buys for what it costs):

| Field | bits bought | TPR without | loss bits spent | bits per loss bit |
|---|---:|---:|---:|---:|
| agent | 1.808 | 0.806 | 0.123 | 14.7 |
| predicate | 0.000 | 0.844 | 0.189 | 0.0 |
| polarity | 0.869 | 0.743 | 0.005 | 165.0 |
| quantity | 1.770 | 0.756 | 0.031 | 57.2 |
| time_dir | 0.881 | 0.766 | 0.051 | 17.4 |
| attribution | 1.394 | 0.756 | 0.031 | 44.5 |

Add-one exchange rate:

| Field | bits bought | TPR with | loss bits spent | bits per loss bit |
|---|---:|---:|---:|---:|
| modality | 1.104 | 0.636 | 0.219 | 5.0 |
| patient | 1.310 | 0.629 | 0.235 | 5.6 |
| causation | 1.116 | 0.629 | 0.235 | 4.8 |

full9 over core6: 2.166 bits bought for 0.700 loss bits (3.1 bits per loss bit).
