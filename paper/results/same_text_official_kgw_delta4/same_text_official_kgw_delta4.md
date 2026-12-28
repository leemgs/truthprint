# Official KGW arm on the same-text protocol (Qwen2.5-7B-Instruct)

Official implementation: `https://github.com/jwkirchenbauer/lm-watermarking` @ `82922516930c02f8aa322765defdb5863d07a00e` (Apache-2.0), `extended_watermark_processor.WatermarkLogitsProcessor` with seeding_scheme `selfhash` (anchored_minhash_prf, h=4, key=15485863), gamma=0.25, delta=4.0; `extended_watermark_processor.WatermarkDetector` with ignore_repeated_ngrams=True, normalizers=[].

Generator `Qwen/Qwen2.5-7B-Instruct` rewrites the facts of 50 committed documents (800 sentences) in two arms (unwatermarked `none` = tokenizer-matched null; `kgw_official`); translator `facebook/nllb-200-distilled-600M`; five languages as in the 7B run. Document-level z-score of the official detector on the 16 joined sentences; thresholds calibrated on the 50 unwatermarked documents of the same generator and condition at matched **1% and 5% FPR** (smallest t with P(null > t) <= FPR).

## Pre-registered H2A-a

- clean doc TPR@1% = **0.140** (sanity >= 0.80: False)
- mean translation doc TPR@1% = **0.032** (<= 0.20 PASS; > 0.50 NOT reproduced)
- verdict: **SANITY_FAIL_CLEAN_BELOW_0.80**

## Official KGW at matched FPR (document level, TPR [Wilson 95% CI])

| Condition | z mean pos | z mean null | TPR@1% | TPR@1% joint 95% CI | TPR@5% | AUC | TPR>max null | z>4 pos | z>4 null |
|---|---|---|---|---|---|---|---|---|---|
| clean | 0.870 | 0.236 | 0.140 [0.070,0.262] | [0.060,0.460] | 0.360 [0.241,0.499] | 0.757 | 0.140 [0.070,0.262] | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] |
| ko | -1.473 | -1.233 | 0.000 [0.000,0.071] | [0.000,0.000] | 0.000 [0.000,0.071] | 0.404 | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] |
| ar | -1.236 | -1.329 | 0.080 [0.032,0.188] | [0.000,0.160] | 0.080 [0.032,0.188] | 0.530 | 0.080 [0.032,0.188] | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] |
| de | 0.391 | 0.359 | 0.020 [0.004,0.105] | [0.000,0.140] | 0.060 [0.021,0.162] | 0.523 | 0.020 [0.004,0.105] | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] |
| zh | -0.170 | -0.241 | 0.000 [0.000,0.071] | [0.000,0.040] | 0.020 [0.004,0.105] | 0.535 | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] |
| hi | -0.509 | -0.441 | 0.060 [0.021,0.162] | [0.000,0.120] | 0.060 [0.021,0.162] | 0.471 | 0.060 [0.021,0.162] | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] |

Notes: with 50 null documents the 1% FPR threshold is the maximum null z-score (empirical FPR 0/50) and the 5% threshold is the third-largest null z-score. `z>4` is the official demo's fixed z_threshold=4.0 decision, reported descriptively. This is the official implementation on the paper's own same-text protocol; the own-implementation KGW rows of Table `tab:sametext7b` are a different stack and are not replaced by this run.
