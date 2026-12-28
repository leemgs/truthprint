# Calibration bounds of the 50-null matched-FPR thresholds and a pooled-null sensitivity check

Offline re-score of the committed same-text outputs (`same_text/`, `same_text_qwen3b/`, `same_text_qwen7b/`; 50 documents x 16 sentences, tokenizer `Qwen/Qwen2.5-7B-Instruct`). No new generation, translation or API call. The committed 7B numbers are reproduced exactly by this scorer (`same_text_qwen7b/same_text_7b.json`: KGW clean mean null 1.0392, max null 3.3288; SynthID clean mean null 0.5042; Unigram clean max null -1.1008).

## 1. What a 50-null calibration can and cannot resolve

| cut | exceedances / n | empirical FPR | Clopper-Pearson 95% one-sided upper | CP 95% two-sided | exchangeability bound 1/(n+1) |
|---|---:|---:|---:|---|---:|
| 1% cut (max of 50 nulls) | 0/50 | 0.000 | 0.058 | [0.000,0.071] | 0.020 |
| 5% cut (third-largest null) | 2/50 | 0.040 | 0.121 | [0.005,0.137] | 0.020 |

The nominal 1% cut is the maximum of the 50 null scores: a fresh null document exceeds it with probability at most 1/51 = 0.020 (exchangeability), and the exact 95% upper bound on its true FPR is 0.058. The smallest non-zero FPR the 50-null sample can resolve is 1/51 = 0.020. The conclusion does not depend on resolving 1%: the token-watermark TPR is monotone non-increasing in the threshold, so the 5%-cut TPR (<= 0.080 in every condition and method, at an FPR whose 95% upper bound is 0.121) bounds the TPR at any cut whose true FPR is between the 1% and 5% operating points.

## 2. Pooled-null sensitivity check (7B positives scored against pooled nulls)

Unwatermarked documents of the committed Qwen2.5-0.5B, 3B, 7B and Mistral-7B runs are re-scored with the three detectors (each run with its own tokenizer) and pooled as a larger null sample; thresholds are recalibrated on the pooled nulls and the Qwen2.5-7B and Mistral-7B watermarked documents are then scored at that threshold. Pooling mixes generator distributions, so this is a sensitivity check only.

| condition | null pool (n) | method | 7B-only 1% cut TPR@1% | pooled 1% cut thr | pooled TPR@1% | pooled FPR@1% (CP95 upper) | pooled TPR@5% |
|---|---:|---|---:|---:|---:|---|---:|
| clean | 200 | KGW | 0.020 [0.004,0.105] | 3.060 | 0.020 [0.004,0.105] | 0.010 (0.031) | 0.040 |
| clean | 200 | Unigram | 0.040 [0.011,0.135] | 4.120 | 0.000 [0.000,0.071] | 0.010 (0.031) | 0.000 |
| clean | 150 | SynthID-Text | 0.000 [0.000,0.071] | 0.521 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.040 |
| ko | 200 | KGW | 0.000 [0.000,0.071] | 2.232 | 0.000 [0.000,0.071] | 0.010 (0.031) | 0.040 |
| ko | 200 | Unigram | 0.000 [0.000,0.071] | 1.566 | 0.000 [0.000,0.071] | 0.010 (0.031) | 0.060 |
| ko | 150 | SynthID-Text | 0.020 [0.004,0.105] | 0.513 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.020 |
| ar | 200 | KGW | 0.000 [0.000,0.071] | 1.922 | 0.000 [0.000,0.071] | 0.010 (0.031) | 0.020 |
| ar | 200 | Unigram | 0.020 [0.004,0.105] | 5.773 | 0.020 [0.004,0.105] | 0.010 (0.031) | 0.040 |
| ar | 150 | SynthID-Text | 0.040 [0.011,0.135] | 0.511 | 0.020 [0.004,0.105] | 0.007 (0.031) | 0.060 |
| de | 200 | KGW | 0.020 [0.004,0.105] | 4.047 | 0.020 [0.004,0.105] | 0.010 (0.031) | 0.080 |
| de | 200 | Unigram | 0.000 [0.000,0.071] | 7.240 | 0.060 [0.021,0.162] | 0.010 (0.031) | 0.160 |
| de | 150 | SynthID-Text | 0.000 [0.000,0.071] | 0.507 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.100 |
| zh | 150 | KGW | 0.000 [0.000,0.071] | 3.250 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.000 |
| zh | 150 | Unigram | 0.020 [0.004,0.105] | 0.670 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.000 |
| zh | 100 | SynthID-Text | 0.000 [0.000,0.071] | 0.510 | 0.000 [0.000,0.071] | 0.010 (0.047) | 0.000 |
| hi | 150 | KGW | 0.020 [0.004,0.105] | 1.986 | 0.040 [0.011,0.135] | 0.007 (0.031) | 0.200 |
| hi | 150 | Unigram | 0.020 [0.004,0.105] | -1.955 | 0.020 [0.004,0.105] | 0.007 (0.031) | 0.080 |
| hi | 100 | SynthID-Text | 0.000 [0.000,0.071] | 0.508 | 0.020 [0.004,0.105] | 0.010 (0.047) | 0.040 |

Pooled nulls (KGW/Unigram: n = 200 for clean/ko/ar/de and 150 for zh/hi; SynthID: 150 / 100 because Mistral SynthID is not reproducible on CPU): the largest Qwen2.5-7B TPR at the pooled 1% cut is 0.060 and at the pooled 5% cut 0.200; the 7B-only maxima are 0.040 and 0.080. Truthprint on the same text (core6 document attribution 0.860-1.000, 0/50 false attributions) is unchanged.

## 3. Per-condition 7B-only calibration (50 nulls)

| condition | method | AUC | 1% cut thr | TPR@1% | FPR@1% | 5% cut thr | TPR@5% | FPR@5% |
|---|---|---:|---:|---|---:|---:|---|---:|
| clean | KGW | 0.585 | 3.329 | 0.020 [0.004,0.105] | 0.000 | 2.438 | 0.040 | 0.040 |
| clean | Unigram | 0.539 | -1.101 | 0.040 [0.011,0.135] | 0.000 | -1.246 | 0.060 | 0.040 |
| clean | SynthID-Text | 0.494 | 0.521 | 0.000 [0.000,0.071] | 0.000 | 0.517 | 0.020 | 0.040 |
| ko | KGW | 0.480 | 1.979 | 0.000 [0.000,0.071] | 0.000 | 1.110 | 0.040 | 0.040 |
| ko | Unigram | 0.523 | 1.566 | 0.000 [0.000,0.071] | 0.000 | 1.109 | 0.060 | 0.040 |
| ko | SynthID-Text | 0.483 | 0.511 | 0.020 [0.004,0.105] | 0.000 | 0.508 | 0.020 | 0.040 |
| ar | KGW | 0.501 | 1.499 | 0.000 [0.000,0.071] | 0.000 | 1.068 | 0.040 | 0.040 |
| ar | Unigram | 0.436 | 6.165 | 0.020 [0.004,0.105] | 0.000 | 5.280 | 0.040 | 0.040 |
| ar | SynthID-Text | 0.495 | 0.509 | 0.040 [0.011,0.135] | 0.000 | 0.507 | 0.060 | 0.040 |
| de | KGW | 0.489 | 4.281 | 0.020 [0.004,0.105] | 0.000 | 3.819 | 0.060 | 0.040 |
| de | Unigram | 0.502 | 7.559 | 0.000 [0.000,0.071] | 0.000 | 7.131 | 0.060 | 0.040 |
| de | SynthID-Text | 0.483 | 0.509 | 0.000 [0.000,0.071] | 0.000 | 0.505 | 0.020 | 0.040 |
| zh | KGW | 0.463 | 0.668 | 0.000 [0.000,0.071] | 0.000 | 0.433 | 0.000 | 0.040 |
| zh | Unigram | 0.483 | -2.319 | 0.020 [0.004,0.105] | 0.000 | -2.581 | 0.040 | 0.040 |
| zh | SynthID-Text | 0.487 | 0.507 | 0.000 [0.000,0.071] | 0.000 | 0.505 | 0.080 | 0.040 |
| hi | KGW | 0.487 | 2.324 | 0.020 [0.004,0.105] | 0.000 | 1.693 | 0.060 | 0.040 |
| hi | Unigram | 0.462 | -1.955 | 0.020 [0.004,0.105] | 0.000 | -2.324 | 0.080 | 0.040 |
| hi | SynthID-Text | 0.484 | 0.509 | 0.000 [0.000,0.071] | 0.000 | 0.506 | 0.040 | 0.040 |

## 4. Second 7B family: Mistral-7B-Instruct-v0.3 (own tokenizer, 50 nulls; and pooled-null positives)

| condition | method | AUC | 1% cut thr | Mistral TPR@1% | 5% cut thr | Mistral TPR@5% | pooled-null TPR@1% (Mistral pos.) | pooled-null TPR@5% (Mistral pos.) |
|---|---|---:|---:|---|---:|---|---:|---:|
| clean | KGW | 0.960 | 3.060 | 0.620 [0.481,0.741] | 2.665 | 0.820 | 0.620 | 0.920 |
| clean | Unigram | 0.937 | 4.543 | 0.660 [0.521,0.776] | 4.120 | 0.840 | 0.840 | 0.920 |
| ko | KGW | 0.582 | -0.760 | 0.120 [0.056,0.238] | -0.869 | 0.140 | 0.000 | 0.000 |
| ko | Unigram | 0.438 | -3.266 | 0.000 [0.000,0.071] | -3.547 | 0.000 | 0.000 | 0.000 |
| ar | KGW | 0.532 | -0.628 | 0.000 [0.000,0.071] | -0.750 | 0.040 | 0.000 | 0.000 |
| ar | Unigram | 0.585 | -3.642 | 0.040 [0.011,0.135] | -4.049 | 0.140 | 0.000 | 0.000 |
| de | KGW | 0.478 | 2.926 | 0.000 [0.000,0.071] | 2.232 | 0.000 | 0.000 | 0.000 |
| de | Unigram | 0.410 | -4.206 | 0.020 [0.004,0.105] | -4.498 | 0.040 | 0.000 | 0.000 |
| zh | KGW | 0.447 | 3.574 | 0.020 [0.004,0.105] | 2.592 | 0.060 | 0.020 | 0.100 |
| zh | Unigram | 0.505 | 0.934 | 0.040 [0.011,0.135] | 0.576 | 0.080 | 0.080 | 0.160 |
| hi | KGW | 0.522 | 1.144 | 0.100 [0.043,0.214] | 0.841 | 0.160 | 0.020 | 0.080 |
| hi | Unigram | 0.459 | -3.584 | 0.000 [0.000,0.071] | -4.027 | 0.060 | 0.000 | 0.000 |

Mistral-7B-only maxima: TPR@1% 0.660 (clean text only), TPR@5% 0.840; all translated conditions stay at or below 0.120 at the 1% cut.
SynthID-Text is excluded from the Mistral re-score: its sampling table is drawn on the generating device (CUDA) and a CPU re-score does not reproduce it (it flips the g-values to an independent table). The committed GPU-scored Mistral SynthID numbers are in `same_text_mistral7b/same_text_7b.json` (clean: AUC 0.925, TPR@1% 0.460; translated: TPR@1% <= 0.040, AUC 0.344-0.597).
