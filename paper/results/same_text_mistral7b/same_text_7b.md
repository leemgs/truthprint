# Same-text matched-FPR contrast on one >=7B generator

Generator `mistralai/Mistral-7B-Instruct-v0.3` rewords the source facts of 50 committed documents (800 sentences) in four variants (unwatermarked/Truthprint arm, KGW, Unigram, SynthID-Text); translator `facebook/nllb-200-distilled-600M`; five languages as in the 3B run. Token-watermark thresholds are calibrated on the 50 unwatermarked null documents at matched **1% and 5% FPR** (smallest t with P(null > t) <= FPR); TPR is reported with Wilson 95% CIs, together with ROC-AUC, TPR above max null, and a joint bootstrap 95% CI over threshold calibration and positives.

Truthprint validated realizations (Stage-2 reads back the core6 record within the try budget): 0.927 [0.907,0.944]

## Token watermarks at matched FPR (TPR [95% CI])

| Condition | KGW TPR@1% | KGW TPR@5% | KGW AUC | Unigram TPR@1% | Unigram TPR@5% | Unigram AUC | SynthID TPR@1% | SynthID TPR@5% | SynthID AUC |
|---|---|---|---|---|---|---|---|---|---|
| clean | 0.620 [0.481,0.741] | 0.820 [0.692,0.902] | 0.960 | 0.660 [0.521,0.776] | 0.840 [0.715,0.917] | 0.937 | 0.460 [0.330,0.596] | 0.620 [0.481,0.741] | 0.925 |
| ko | 0.120 [0.056,0.238] | 0.140 [0.070,0.262] | 0.582 | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] | 0.438 | 0.000 [0.000,0.071] | 0.060 [0.021,0.162] | 0.522 |
| ar | 0.000 [0.000,0.071] | 0.040 [0.011,0.135] | 0.532 | 0.040 [0.011,0.135] | 0.140 [0.070,0.262] | 0.585 | 0.000 [0.000,0.071] | 0.020 [0.004,0.105] | 0.469 |
| de | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] | 0.478 | 0.020 [0.004,0.105] | 0.040 [0.011,0.135] | 0.410 | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] | 0.344 |
| zh | 0.020 [0.004,0.105] | 0.060 [0.021,0.162] | 0.447 | 0.040 [0.011,0.135] | 0.080 [0.032,0.188] | 0.505 | 0.020 [0.004,0.105] | 0.060 [0.021,0.162] | 0.524 |
| hi | 0.100 [0.043,0.214] | 0.160 [0.083,0.285] | 0.522 | 0.000 [0.000,0.071] | 0.060 [0.021,0.162] | 0.459 | 0.020 [0.004,0.105] | 0.080 [0.032,0.188] | 0.469 |

Joint bootstrap 95% CIs (resampling the null pool and positives) per method and condition:

| Condition | Method | TPR@1% joint 95% CI | TPR@5% joint 95% CI | TPR above max null |
|---|---|---|---|---|
| clean | KGW | [0.500,0.900] | [0.580,0.960] | 0.620 [0.481,0.741] |
| clean | Unigram | [0.540,0.880] | [0.600,0.940] | 0.660 [0.521,0.776] |
| clean | SynthID-Text | [0.340,0.760] | [0.440,0.860] | 0.460 [0.330,0.596] |
| ko | KGW | [0.040,0.240] | [0.060,0.280] | 0.120 [0.056,0.238] |
| ko | Unigram | [0.000,0.000] | [0.000,0.080] | 0.000 [0.000,0.071] |
| ko | SynthID-Text | [0.000,0.080] | [0.000,0.120] | 0.000 [0.000,0.071] |
| ar | KGW | [0.000,0.120] | [0.000,0.220] | 0.000 [0.000,0.071] |
| ar | Unigram | [0.000,0.200] | [0.020,0.260] | 0.040 [0.011,0.135] |
| ar | SynthID-Text | [0.000,0.100] | [0.000,0.220] | 0.000 [0.000,0.071] |
| de | KGW | [0.000,0.000] | [0.000,0.100] | 0.000 [0.000,0.071] |
| de | Unigram | [0.000,0.080] | [0.000,0.160] | 0.020 [0.004,0.105] |
| de | SynthID-Text | [0.000,0.000] | [0.000,0.140] | 0.000 [0.000,0.071] |
| zh | KGW | [0.000,0.100] | [0.000,0.160] | 0.020 [0.004,0.105] |
| zh | Unigram | [0.000,0.140] | [0.020,0.200] | 0.040 [0.011,0.135] |
| zh | SynthID-Text | [0.000,0.120] | [0.000,0.220] | 0.020 [0.004,0.105] |
| hi | KGW | [0.020,0.220] | [0.040,0.320] | 0.100 [0.043,0.214] |
| hi | Unigram | [0.000,0.120] | [0.000,0.160] | 0.000 [0.000,0.071] |
| hi | SynthID-Text | [0.000,0.120] | [0.000,0.160] | 0.020 [0.004,0.105] |

## Truthprint on the same unwatermarked text (core6)

| Condition | Document attribution | Sentence authentication | Docs w/ false attribution |
|---|---|---|---|
| clean | 1.000 [0.929,1.000] | 0.927 [0.907,0.944] | 0.000 [0.000,0.071] |
| ko | 0.640 [0.501,0.759] | 0.504 [0.469,0.538] | 0.000 [0.000,0.071] |
| ar | 0.880 [0.762,0.944] | 0.564 [0.529,0.598] | 0.000 [0.000,0.071] |
| de | 1.000 [0.929,1.000] | 0.715 [0.683,0.745] | 0.000 [0.000,0.071] |
| zh | 0.660 [0.521,0.776] | 0.520 [0.485,0.554] | 0.000 [0.000,0.071] |
| hi | 0.800 [0.670,0.888] | 0.576 [0.542,0.610] | 0.000 [0.000,0.071] |

Notes: with 50 null documents the 1% FPR threshold is the maximum null score (the same order statistic as 'TPR above max null', empirical FPR 0/50) and the 5% FPR threshold is the third-largest null score; increase `--docs` for a finer 1% cut. SynthID-Text is the open `transformers` tournament-sampling implementation scored by the mean g-value (not a trained detector).
