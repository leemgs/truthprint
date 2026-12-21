# Calibration bounds of the 50-null matched-FPR thresholds and a pooled-null sensitivity check

Offline re-score of the committed same-text outputs (`same_text/`, `same_text_qwen3b/`, `same_text_qwen7b/`; 50 documents x 16 sentences, tokenizer `Qwen/Qwen2.5-7B-Instruct`). No new generation, translation or API call. The committed 7B numbers are reproduced exactly by this scorer (`same_text_qwen7b/same_text_7b.json`: KGW clean mean null 1.0392, max null 3.3288; SynthID clean mean null 0.5042; Unigram clean max null -1.1008).

## 1. What a 50-null calibration can and cannot resolve

| cut | exceedances / n | empirical FPR | Clopper-Pearson 95% one-sided upper | CP 95% two-sided | exchangeability bound 1/(n+1) |
|---|---:|---:|---:|---|---:|
| 1% cut (max of 50 nulls) | 0/50 | 0.000 | 0.058 | [0.000,0.071] | 0.020 |
| 5% cut (third-largest null) | 2/50 | 0.040 | 0.121 | [0.005,0.137] | 0.020 |

The nominal 1% cut is the maximum of the 50 null scores: a fresh null document exceeds it with probability at most 1/51 = 0.020 (exchangeability), and the exact 95% upper bound on its true FPR is 0.058. The smallest non-zero FPR the 50-null sample can resolve is 1/51 = 0.020. The conclusion does not depend on resolving 1%: the token-watermark TPR is monotone non-increasing in the threshold, so the 5%-cut TPR (<= 0.080 in every condition and method, at an FPR whose 95% upper bound is 0.121) bounds the TPR at any cut whose true FPR is between the 1% and 5% operating points.

## 2. Pooled-null sensitivity check (7B positives scored against pooled nulls)

Unwatermarked documents of the committed Qwen2.5-0.5B, 3B and 7B runs are re-scored with the three detectors and pooled as a larger null sample; thresholds are recalibrated on the pooled nulls and the 7B watermarked documents are then scored at that threshold. Pooling mixes three generator distributions, so this is a sensitivity check only.

| condition | null pool (n) | method | 7B-only 1% cut TPR@1% | pooled 1% cut thr | pooled TPR@1% | pooled FPR@1% (CP95 upper) | pooled TPR@5% |
|---|---:|---|---:|---:|---:|---|---:|
| clean | 150 | KGW | 0.020 [0.004,0.105] | 3.329 | 0.020 [0.004,0.105] | 0.007 (0.031) | 0.080 |
| clean | 150 | Unigram | 0.040 [0.011,0.135] | -0.442 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.000 |
| clean | 150 | SynthID-Text | 0.000 [0.000,0.071] | 0.521 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.040 |
| ko | 150 | KGW | 0.000 [0.000,0.071] | 2.262 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.040 |
| ko | 150 | Unigram | 0.000 [0.000,0.071] | 1.600 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.040 |
| ko | 150 | SynthID-Text | 0.020 [0.004,0.105] | 0.513 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.020 |
| ar | 150 | KGW | 0.000 [0.000,0.071] | 2.298 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.000 |
| ar | 150 | Unigram | 0.020 [0.004,0.105] | 5.912 | 0.020 [0.004,0.105] | 0.007 (0.031) | 0.040 |
| ar | 150 | SynthID-Text | 0.040 [0.011,0.135] | 0.511 | 0.020 [0.004,0.105] | 0.007 (0.031) | 0.060 |
| de | 150 | KGW | 0.020 [0.004,0.105] | 4.281 | 0.020 [0.004,0.105] | 0.007 (0.031) | 0.060 |
| de | 150 | Unigram | 0.000 [0.000,0.071] | 7.432 | 0.020 [0.004,0.105] | 0.007 (0.031) | 0.140 |
| de | 150 | SynthID-Text | 0.000 [0.000,0.071] | 0.507 | 0.000 [0.000,0.071] | 0.007 (0.031) | 0.100 |
| zh | 100 | KGW | 0.000 [0.000,0.071] | 0.492 | 0.000 [0.000,0.071] | 0.010 (0.047) | 0.080 |
| zh | 100 | Unigram | 0.020 [0.004,0.105] | -2.509 | 0.020 [0.004,0.105] | 0.010 (0.047) | 0.040 |
| zh | 100 | SynthID-Text | 0.000 [0.000,0.071] | 0.510 | 0.000 [0.000,0.071] | 0.010 (0.047) | 0.000 |
| hi | 100 | KGW | 0.020 [0.004,0.105] | 1.986 | 0.040 [0.011,0.135] | 0.010 (0.047) | 0.080 |
| hi | 100 | Unigram | 0.020 [0.004,0.105] | -1.955 | 0.020 [0.004,0.105] | 0.010 (0.047) | 0.060 |
| hi | 100 | SynthID-Text | 0.000 [0.000,0.071] | 0.508 | 0.020 [0.004,0.105] | 0.010 (0.047) | 0.040 |

Pooled nulls (n = 150 for clean/ko/ar/de, 100 for zh/hi): the largest TPR at the pooled 1% cut is 0.040 and at the pooled 5% cut 0.140; the 7B-only maxima are 0.040 and 0.080. Truthprint on the same text (core6 document attribution 0.860-1.000, 0/50 false attributions) is unchanged.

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
