# Same-text matched-FPR contrast on one >=7B generator

Generator `Qwen/Qwen2.5-7B-Instruct` rewords the source facts of 50 committed documents (800 sentences) in four variants (unwatermarked/Truthprint arm, KGW, Unigram, SynthID-Text); translator `facebook/nllb-200-distilled-600M`; five languages as in the 3B run. Token-watermark thresholds are calibrated on the 50 unwatermarked null documents at matched **1% and 5% FPR** (smallest t with P(null > t) <= FPR); TPR is reported with Wilson 95% CIs, together with ROC-AUC, TPR above max null, and a joint bootstrap 95% CI over threshold calibration and positives.

Truthprint validated realizations (Stage-2 reads back the core6 record within the try budget): 1.000 [0.995,1.000]

## Token watermarks at matched FPR (TPR [95% CI])

| Condition | KGW TPR@1% | KGW TPR@5% | KGW AUC | Unigram TPR@1% | Unigram TPR@5% | Unigram AUC | SynthID TPR@1% | SynthID TPR@5% | SynthID AUC |
|---|---|---|---|---|---|---|---|---|---|
| clean | 0.020 [0.004,0.105] | 0.040 [0.011,0.135] | 0.585 | 0.040 [0.011,0.135] | 0.060 [0.021,0.162] | 0.539 | 0.020 [0.004,0.105] | 0.060 [0.021,0.162] | 0.552 |
| ko | 0.000 [0.000,0.071] | 0.040 [0.011,0.135] | 0.480 | 0.000 [0.000,0.071] | 0.060 [0.021,0.162] | 0.523 | 0.020 [0.004,0.105] | 0.080 [0.032,0.188] | 0.620 |
| ar | 0.000 [0.000,0.071] | 0.040 [0.011,0.135] | 0.501 | 0.020 [0.004,0.105] | 0.040 [0.011,0.135] | 0.436 | 0.000 [0.000,0.071] | 0.080 [0.032,0.188] | 0.517 |
| de | 0.020 [0.004,0.105] | 0.060 [0.021,0.162] | 0.489 | 0.000 [0.000,0.071] | 0.060 [0.021,0.162] | 0.502 | 0.020 [0.004,0.105] | 0.040 [0.011,0.135] | 0.500 |
| zh | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] | 0.463 | 0.020 [0.004,0.105] | 0.040 [0.011,0.135] | 0.483 | 0.020 [0.004,0.105] | 0.060 [0.021,0.162] | 0.483 |
| hi | 0.020 [0.004,0.105] | 0.060 [0.021,0.162] | 0.487 | 0.020 [0.004,0.105] | 0.080 [0.032,0.188] | 0.462 | 0.020 [0.004,0.105] | 0.060 [0.021,0.162] | 0.483 |

Joint bootstrap 95% CIs (resampling the null pool and positives) per method and condition:

| Condition | Method | TPR@1% joint 95% CI | TPR@5% joint 95% CI | TPR above max null |
|---|---|---|---|---|
| clean | KGW | [0.000,0.100] | [0.000,0.240] | 0.020 [0.004,0.105] |
| clean | Unigram | [0.000,0.140] | [0.000,0.220] | 0.040 [0.011,0.135] |
| clean | SynthID-Text | [0.000,0.100] | [0.000,0.200] | 0.020 [0.004,0.105] |
| ko | KGW | [0.000,0.080] | [0.000,0.160] | 0.000 [0.000,0.071] |
| ko | Unigram | [0.000,0.120] | [0.000,0.180] | 0.000 [0.000,0.071] |
| ko | SynthID-Text | [0.000,0.160] | [0.000,0.280] | 0.020 [0.004,0.105] |
| ar | KGW | [0.000,0.080] | [0.000,0.140] | 0.000 [0.000,0.071] |
| ar | Unigram | [0.000,0.080] | [0.000,0.120] | 0.020 [0.004,0.105] |
| ar | SynthID-Text | [0.000,0.140] | [0.000,0.200] | 0.000 [0.000,0.071] |
| de | KGW | [0.000,0.100] | [0.000,0.180] | 0.020 [0.004,0.105] |
| de | Unigram | [0.000,0.120] | [0.000,0.200] | 0.000 [0.000,0.071] |
| de | SynthID-Text | [0.000,0.100] | [0.000,0.160] | 0.020 [0.004,0.105] |
| zh | KGW | [0.000,0.080] | [0.000,0.140] | 0.000 [0.000,0.071] |
| zh | Unigram | [0.000,0.080] | [0.000,0.180] | 0.020 [0.004,0.105] |
| zh | SynthID-Text | [0.000,0.120] | [0.000,0.180] | 0.020 [0.004,0.105] |
| hi | KGW | [0.000,0.100] | [0.000,0.200] | 0.020 [0.004,0.105] |
| hi | Unigram | [0.000,0.120] | [0.000,0.180] | 0.020 [0.004,0.105] |
| hi | SynthID-Text | [0.000,0.100] | [0.000,0.160] | 0.020 [0.004,0.105] |

## Truthprint on the same unwatermarked text (core6)

| Condition | Document attribution | Sentence authentication | Docs w/ false attribution |
|---|---|---|---|
| clean | 1.000 [0.929,1.000] | 1.000 [0.995,1.000] | 0.000 [0.000,0.071] |
| ko | 0.960 [0.865,0.989] | 0.654 [0.620,0.686] | 0.000 [0.000,0.071] |
| ar | 0.860 [0.738,0.930] | 0.588 [0.553,0.621] | 0.000 [0.000,0.071] |
| de | 1.000 [0.929,1.000] | 0.809 [0.780,0.835] | 0.000 [0.000,0.071] |
| zh | 0.960 [0.865,0.989] | 0.649 [0.615,0.681] | 0.000 [0.000,0.071] |
| hi | 1.000 [0.929,1.000] | 0.845 [0.818,0.868] | 0.000 [0.000,0.071] |

Notes: with 50 null documents the 1% FPR threshold is the maximum null score (the same order statistic as 'TPR above max null', empirical FPR 0/50) and the 5% FPR threshold is the third-largest null score; increase `--docs` for a finer 1% cut. SynthID-Text is the open `transformers` tournament-sampling implementation scored by the mean g-value (not a trained detector).
