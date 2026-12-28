# W6-A — Official KGW on high-entropy natural documents (arm A)

Official `jwkirchenbauer/lm-watermarking` @ `82922516930c02f8aa322765defdb5863d07a00e` (Apache-2.0), gamma=0.25, **delta=2.0**, seeding_scheme=selfhash (anchored_minhash_prf h=4, key=15485863), ignore_repeated_ngrams=True, normalizers=[].

Generator `Qwen/Qwen2.5-7B-Instruct` (temperature 0.7, max_new_tokens 256), 50 Wikipedia continuations (RD001-RD050); translator `facebook/nllb-200-distilled-600M`.

- **Verdict: `PASS_TRANSLATION_COLLAPSE_REPRODUCED`**
- clean doc TPR@1% = **0.980** (sanity >= 0.80)
- mean translation doc TPR@1% = **0.02**
- identical clean docs none vs kgw: 0/50

| Condition | z mean pos | z mean null | TPR@1% [Wilson 95% CI] | TPR@5% | AUC | TPR>max null | z>4 pos | unique 4-grams pos |
|---|---|---|---|---|---|---|---|---|
| clean | 4.176 | -0.783 | 0.980 [0.895,0.997] | 1.000 [0.929,1.000] | 0.999 | 0.980 [0.895,0.997] | 0.560 [0.423,0.688] | 148.08 |
| ko | 0.599 | 0.381 | 0.040 [0.011,0.135] | 0.100 [0.043,0.214] | 0.561 | 0.040 [0.011,0.135] | 0.000 [0.000,0.071] | 245.6 |
| ar | -0.566 | -0.566 | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] | 0.513 | 0.000 [0.000,0.071] | 0.000 [0.000,0.071] | 237.68 |
| de | -0.139 | -0.250 | 0.020 [0.004,0.105] | 0.040 [0.011,0.135] | 0.511 | 0.020 [0.004,0.105] | 0.000 [0.000,0.071] | 250.3 |
| zh | -0.110 | -0.061 | 0.020 [0.004,0.105] | 0.020 [0.004,0.105] | 0.487 | 0.020 [0.004,0.105] | 0.000 [0.000,0.071] | 127.98 |
| hi | -1.391 | -1.238 | 0.020 [0.004,0.105] | 0.040 [0.011,0.135] | 0.450 | 0.020 [0.004,0.105] | 0.000 [0.000,0.071] | 642.48 |

Notes: 1% FPR threshold = max of the 50 unwatermarked null z-scores (order statistic); 5% = third-largest null. z>4 is the official demo fixed threshold (descriptive). Numbers are measured once; no tuning after seeing results.
