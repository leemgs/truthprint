# Measured cat4 false-positive rates (R16, W4/Q2)

Offline, deterministic re-score of the committed real NLLB run (`paper/results/realmt_b2`; 800 gold facts, 50 documents x 16 sentences, 4,800 translations, six conditions) with the frozen Stage-2 lexicon, the shared candidate generator of `eval_e2e_fpr_calibration.py` and the 8/16 document rule. No model, no network, no new label.

## A. id-addressed sentence-level FPR (unrelated ledger entry supplied; 4,800 x 799 = 3,835,200 trials)

| Policy | mean q / max (cat4 digests) | accepts | sentence FPR [Wilson 95% CI] | any-query (matches >=1 unrelated entry) |
|---|---:|---:|---|---:|
| single | 1.000 / 1 | 77160 | 0.020119 [0.019979, 0.020260] | 0.9712 |
| ambig | 1.021 / 2 | 78720 | 0.020526 [0.020384, 0.020668] | 0.9712 |
| variants | 1.015 / 2 | 78303 | 0.020417 [0.020276, 0.020559] | 0.9712 |
| langs | 2.028 / 3 | 77160 | 0.020119 [0.019979, 0.020260] | 0.9712 |
| all | 2.062 / 4 | 79709 | 0.020784 [0.020641, 0.020927] | 0.9712 |

Analytic floor a(tau=32) = f_C + (1-f_C) 2^-32 = 2.1161e-02 with nominal f_C = 0.021161 (tag term (1-f)2^-32 = 2.280e-10); measured single-parser cat4 FPR = 0.020119, ratio to f_C = 0.9508 (4.9% below).

### Completeness decomposition (single parser)

| Quantity | Value |
|---|---:|
| trials | 3,835,200 |
| accepts (hits) | 77,160 |
| complete cat4 records | 4662 (0.9712) |
| incomplete records (a cat4 field None) | 138 (0.0288) |
| hits complete / incomplete | 77160 / 0 |
| FPR given complete record [Wilson 95% CI] | 0.020714 [0.020570, 0.020860] |
| released ledger c_hat / pairwise collision | 0.02195313 / 0.02072904 |
| measured / f_C; FPR|complete / f_C | 0.9508; 0.9789 |
| mixture prediction complete_share x f_C | 0.0205525 (measured / mixture 0.9789) |
| missing-field combinations | {"time_dir": 138} |

| Cond | translations | complete | incomplete | hits | sentence FPR | FPR given complete |
|---|---:|---:|---:|---:|---:|---:|
| ar | 800 | 800 | 0 | 13196 | 0.020645 | 0.020645 |
| de | 800 | 799 | 1 | 13216 | 0.020676 | 0.020702 |
| hi | 800 | 773 | 27 | 12815 | 0.020048 | 0.020749 |
| ko | 800 | 800 | 0 | 13249 | 0.020727 | 0.020727 |
| rt | 800 | 774 | 26 | 12844 | 0.020094 | 0.020769 |
| zh | 800 | 716 | 84 | 11840 | 0.018523 | 0.020696 |

## B/C. Document level (6 conditions x 50 query x 49 wrong = 14,700 document pairs, >=8/16 rule)

| Policy | id-addressed false pairs [CI] | id-free false pairs [CI] | id-free query docs with any false doc | id-free mean / max sentences matched per pair |
|---|---|---|---:|---:|
| single | 0/14700 [0.00e+00, 2.61e-04] | 742/14700 [0.0471, 0.0541] | 268/300 | 4.40 / 12 |
| ambig | 0/14700 [0.00e+00, 2.61e-04] | 810/14700 [0.0515, 0.0589] | 273/300 | 4.47 / 12 |
| variants | 0/14700 [0.00e+00, 2.61e-04] | 788/14700 [0.0501, 0.0574] | 271/300 | 4.46 / 12 |
| langs | 0/14700 [0.00e+00, 2.61e-04] | 742/14700 [0.0471, 0.0541] | 268/300 | 4.40 / 12 |
| all | 0/14700 [0.00e+00, 2.61e-04] | 850/14700 [0.0542, 0.0617] | 276/300 | 4.51 / 12 |

### id-free false pairs by condition (single parser)

| Cond | false pairs / 2,450 |
|---|---:|
| ar | 148 / 2,450 |
| de | 140 / 2,450 |
| hi | 120 / 2,450 |
| ko | 149 / 2,450 |
| rt | 110 / 2,450 |
| zh | 75 / 2,450 |

### Analytic benchmarks

| Quantity | Value |
|---|---:|
| a_tau_32_from_nominal_f_C | 0.0211608 |
| id_addressed_sentence_pred_from_nominal_f_C | 0.0211608 |
| id_addressed_doc_pair_pred | 4.44552e-10 |
| id_free_pair_pred_from_nominal_f_C | 0.0619019 |
| id_free_sentence_any_of_800_pred | 1 |
| id_addressed_doc_pair_pred_from_measured_sentence | 2.99078e-10 |
| id_free_pair_pred_from_measured_sentence | 0.0490274 |

## D. id-free ledger-size operating curve (>=8/16 document rule, 16-sentence documents)

Family-wise expected false-match rate 1-(1-p_pair)^N for a ledger of N documents and the largest N at a 1% / 5% budget.

| Contract (source) | sentence floor | p_pair id-free | N=10 | N=10^2 | N=10^3 | N=10^4 | N=10^5 | N_max @1% | N_max @5% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cat4 | 2.116e-02 | 6.190e-02 | 4.72e-01 | 9.98e-01 | 1.00e+00 | 1.00e+00 | 1.00e+00 | 0 | 0 |
| cat6 | 2.300e-03 | 2.903e-08 | 2.90e-07 | 2.90e-06 | 2.90e-05 | 2.90e-04 | 2.90e-03 | 346,226 | 1,767,016 |
| core6 | 5.150e-03 | 1.123e-05 | 1.12e-04 | 1.12e-03 | 1.12e-02 | 1.06e-01 | 6.75e-01 | 894 | 4,566 |
| robust7 | 1.727e-03 | 3.244e-09 | 3.24e-08 | 3.24e-07 | 3.24e-06 | 3.24e-05 | 3.24e-04 | 3,098,183 | 15,812,014 |
| full9 | 1.752e-04 | 4.764e-17 | 4.76e-16 | 4.76e-15 | 4.76e-14 | 4.76e-13 | 4.76e-12 | 210,957,256,341,684 | 1,076,649,856,328,347 |
| cat4_measured_single | 2.012e-02 | 5.048e-02 | 4.04e-01 | 9.94e-01 | 1.00e+00 | 1.00e+00 | 1.00e+00 | 0 | 0 |
| cat4_from_measured_sentence_fpr | 2.012e-02 | 4.903e-02 | 3.95e-01 | 9.93e-01 | 1.00e+00 | 1.00e+00 | 1.00e+00 | 0 | 1 |

Notes: cat4 rows: `cat4` is the analytic floor from the nominal f_C of the 800-fact generator sample; `cat4_measured_single` is the measured id-free document-pair rate at >=8/16 (single parser); `cat4_from_measured_sentence_fpr` applies the Proposition 4 tail to the measured cat4 sentence FPR. N_max = floor(ln(1-budget)/ln(1-p_pair)); 0 means no ledger of size >=1 meets the budget.

