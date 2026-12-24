# R3 same-text deterministic baselines on the primary real-MT corpus (realmt_b2)

Register = clean English template sentence (800 sentences, 50 documents x 16); observe = its own NLLB translation in the six Sec. 8.3 conditions. Matched 1% per-sentence FPR on null sentence scores (300 x 16 draws per condition); document rule >= 8/16 id-free sentences; Wilson 95% CI. Source extraction reproduces the gold core6 record on 1.000 of the 800 sources.

| Method | rt | ko | hi | zh | ar | de |
|---|---|---|---|---|---|---|
| meaning-digest | 1.00 (0.720; nullFP 0/2450) | 0.96 (0.684; nullFP 0/2450) | 1.00 (0.901; nullFP 0/2450) | 0.94 (0.666; nullFP 0/2450) | 0.90 (0.619; nullFP 0/2450) | 1.00 (0.850; nullFP 0/2450) |
| SimHash-token | 0.00 (0.065; nullFP 0/2450) | 0.00 (0.007; nullFP 1/2450) | 0.00 (0.010; nullFP 0/2450) | 0.04 (0.026; nullFP 145/2450) | 0.00 (0.011; nullFP 0/2450) | 0.00 (0.015; nullFP 0/2450) |
| MinHash-char3 | 0.00 (0.210; nullFP 0/2450) | 0.00 (0.013; nullFP 0/2450) | 0.00 (0.000; nullFP 0/2450) | 0.00 (0.000; nullFP 0/2450) | 0.00 (0.000; nullFP 0/2450) | 0.00 (0.025; nullFP 0/2450) |
| lexical-coverage | 0.00 (0.146; nullFP 0/2450) | 0.00 (0.030; nullFP 0/2450) | 0.00 (0.013; nullFP 8/2450) | 0.00 (0.011; nullFP 6/2450) | 0.00 (0.011; nullFP 0/2450) | 0.00 (0.163; nullFP 6/2450) |
| exact-hash | 0.00 (0.001; nullFP 0/2450) | 0.00 (0.000; nullFP 0/2450) | 0.00 (0.000; nullFP 0/2450) | 0.00 (0.000; nullFP 0/2450) | 0.00 (0.000; nullFP 0/2450) | 0.00 (0.000; nullFP 0/2450) |

Cells: document attribution (sentence TPR; id-free false document pairs / pairs). Thresholds per condition are in the JSON; pooled 1% sentence thresholds: meaning-digest 0.0, SimHash-token 0.73438, MinHash-char3 0.34375, lexical-coverage 0.57143, exact-hash 0.0.

Tamper rejection on 200 English single-field challenge minimal pairs:

| Method | rejection [95% CI] |
|---|---|
| SimHash-token | 0.000 [0.000,0.019] |
| MinHash-char3 | 0.000 [0.000,0.019] |
| lexical-coverage | 0.000 [0.000,0.019] |
| exact-hash | 1.000 [0.981,1.000] |

Note: deterministic robust-hash stand-ins (no embedding encoder); the meaning-digest row is the paper's Truthprint core6 authentication on the same texts. Official KGW/SemStamp implementations are not run; these rows support same-stack statements only.
