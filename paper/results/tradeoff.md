# Reliability-specificity trade-off of typed contracts (derived)

## 1. Additive model check (closed domain, 12 measured contracts)

- H2 additive prediction MAE: 0.587 bits (max 0.797)
- sentence TPR prediction from per-field rates: MAE 0.010 over 72 cells (max 0.066)

Open domain (5 measured contracts): predicted vs measured pooled translation TPR:
| contract | H2 | measured | independence prediction | abs error |
|---|---|---|---|---|
| cat4 | 6.86 | 0.758 | 0.752 | 0.007 |
| cat6 | 9.67 | 0.642 | 0.649 | 0.007 |
| core6 | 17.71 | 0.360 | 0.352 | 0.008 |
| robust7 | 19.11 | 0.348 | 0.344 | 0.004 |
| full9 | 27.41 | 0.202 | 0.192 | 0.010 |

## 2. Knapsack optima (budget L <= 1 bit)

### closed
- **mean_budget_optimum**: fields ['agent', 'patient', 'polarity', 'quantity', 'time_dir', 'attribution', 'causation']; predicted bits 9.15; predicted loss mean 0.827 / max 1.697
  - measured: H2 9.23 bits, mean TPR 0.599, doc attribution min 0.080, loss mean 0.738 / max 1.786
- **robust_optimum**: fields ['agent', 'polarity', 'quantity', 'time_dir', 'attribution', 'causation']; predicted bits 7.84; predicted loss mean 0.495 / max 0.880
  - measured: H2 8.41 bits, mean TPR 0.716, doc attribution min 0.680, loss mean 0.483 / max 0.923
- best measured feasible contract: `core6_plus_modality` (B=8.39, L=0.653)

### open
- **mean_budget_optimum**: fields ['patient', 'quantity', 'time_dir', 'modality', 'attribution']; predicted bits 14.14; predicted loss mean 0.967 / max 1.074
  - measured: translated pooled TPR 0.517, doc attribution pooled 0.646, clean 0.767, para 0.267
- **robust_optimum**: fields ['patient', 'polarity', 'quantity', 'modality', 'attribution']; predicted bits 13.58; predicted loss mean 0.875 / max 0.979
  - measured: translated pooled TPR 0.540, doc attribution pooled 0.708, clean 0.833, para 0.275
- best measured feasible contract: `cat6` (B=9.67, L=0.640)

## 3. Empirical translation-channel mutual information (pooled translations)

| contract | H(C) | H2(C) | I(C; C_hat) | H(C|C_hat) | I/H | preservation s |
|---|---|---|---|---|---|---|
| closed:core6 | 7.379 | 7.246 | 7.122 | 0.257 | 0.965 | 0.740 |
| closed:robust7 | 8.594 | 8.424 | 8.143 | 0.452 | 0.947 | 0.636 |
| closed:full9 | 9.513 | 9.458 | 9.376 | 0.137 | 0.986 | 0.455 |
| open:cat4 | 6.044 | 6.861 | 5.689 | 0.355 | 0.941 | 0.758 |
| open:cat6 | 6.565 | 9.671 | 6.412 | 0.153 | 0.977 | 0.642 |
| open:core6 | 6.907 | 17.713 | 6.907 | -0.000 | 1.000 | 0.360 |
| open:full9 | 6.907 | 27.406 | 6.907 | -0.000 | 1.000 | 0.202 |

## 4. Measured Pareto fronts and exchange rates

### closed frontier
- core6_minus_predicate: B=7.289 bits, L=0.245, TPR=0.844
- core6_plus_modality: B=8.393 bits, L=0.653, TPR=0.636
- core6_plus_causation: B=8.405 bits, L=0.669, TPR=0.629
- core6_plus_patient: B=8.599 bits, L=0.669, TPR=0.629
- full9: B=9.455 bits, L=1.135, TPR=0.455
  - core6_minus_predicate -> core6_plus_modality: +1.104 bits for +0.408 loss bits = 2.7 bits/loss
  - core6_plus_modality -> core6_plus_causation: +0.012 bits for +0.016 loss bits = 0.8 bits/loss
  - core6_plus_causation -> core6_plus_patient: +0.194 bits for +0.000 loss bits = 406.7 bits/loss
  - core6_plus_patient -> full9: +0.855 bits for +0.465 loss bits = 1.8 bits/loss

### open frontier
- cat4: B=6.861 bits, L=0.399, TPR=0.758
- cat6: B=9.671 bits, L=0.640, TPR=0.642
- core6: B=17.713 bits, L=1.472, TPR=0.360
- robust7: B=19.109 bits, L=1.523, TPR=0.348
- full9: B=27.406 bits, L=2.307, TPR=0.202
  - cat4 -> cat6: +2.810 bits for +0.241 loss bits = 11.7 bits/loss
  - cat6 -> core6: +8.042 bits for +0.832 loss bits = 9.7 bits/loss
  - core6 -> robust7: +1.396 bits for +0.051 loss bits = 27.4 bits/loss
  - robust7 -> full9: +8.298 bits for +0.784 loss bits = 10.6 bits/loss

