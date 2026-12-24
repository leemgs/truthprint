# End-to-end false-positive calibration (measured on committed real data)

Offline, deterministic re-scoring of the committed real NLLB run (`paper/results/realmt_b2/`; 800 gold facts, 50 documents x 16 sentences, 4,800 translations in six conditions) with the repo's Stage-2 lexicon, canonicalizer, extended lexicon, keyed tags and `Truthprint` codec. No model, no network, no new label.

## A. Semantic floor under multi-candidate parser search (tau = 32, one key--nonce pair)

Candidate-record set size per translated sentence:

| Policy | mean q | max q | sentences with q > 1 |
|---|---:|---:|---:|
| single | 1.000 | 1 | 0/4800 |
| ambig | 1.022 | 2 | 105/4800 |
| variants | 1.083 | 3 | 391/4800 |
| langs | 2.197 | 3 | 4800/4800 |
| all | 2.300 | 5 | 4800/4800 |

### Contract `core6`

| Policy | sentence null trials | accepts | sentence FPR [95% CI] | queries matching any unrelated entry | doc pairs | doc pairs falsely attributed | doc FPR per pair [95% CI] |
|---|---:|---:|---|---|---:|---:|---|
| single | 3835200 | 15730 | 0.0041 [0.0040,0.0042] | 3666/4800 (0.7638) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| ambig | 3835200 | 15977 | 0.0042 [0.0041,0.0042] | 3670/4800 (0.7646) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| variants | 3835200 | 17454 | 0.0046 [0.0045,0.0046] | 3999/4800 (0.8331) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| langs | 3835200 | 15730 | 0.0041 [0.0040,0.0042] | 3666/4800 (0.7638) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| all | 3835200 | 17689 | 0.0046 [0.0045,0.0047] | 4002/4800 (0.8337) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |

### Contract `robust7`

| Policy | sentence null trials | accepts | sentence FPR [95% CI] | queries matching any unrelated entry | doc pairs | doc pairs falsely attributed | doc FPR per pair [95% CI] |
|---|---:|---:|---|---|---:|---:|---|
| single | 3835200 | 4921 | 0.0013 [0.0012,0.0013] | 2780/4800 (0.5792) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| ambig | 3835200 | 5016 | 0.0013 [0.0013,0.0013] | 2796/4800 (0.5825) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| variants | 3835200 | 5485 | 0.0014 [0.0014,0.0015] | 3039/4800 (0.6331) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| langs | 3835200 | 4921 | 0.0013 [0.0012,0.0013] | 2780/4800 (0.5792) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| all | 3835200 | 5575 | 0.0015 [0.0014,0.0015] | 3054/4800 (0.6362) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |

### Contract `full9`

| Policy | sentence null trials | accepts | sentence FPR [95% CI] | queries matching any unrelated entry | doc pairs | doc pairs falsely attributed | doc FPR per pair [95% CI] |
|---|---:|---:|---|---|---:|---:|---|
| single | 3835200 | 380 | 0.0001 [0.0001,0.0001] | 351/4800 (0.0731) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| ambig | 3835200 | 386 | 0.0001 [0.0001,0.0001] | 356/4800 (0.0742) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| variants | 3835200 | 439 | 0.0001 [0.0001,0.0001] | 399/4800 (0.0831) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| langs | 3835200 | 380 | 0.0001 [0.0001,0.0001] | 351/4800 (0.0731) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |
| all | 3835200 | 445 | 0.0001 [0.0001,0.0001] | 404/4800 (0.0842) | 14700 | 0 | 0.00e+00 [0.00e+00,2.61e-04] |

## B. Tag-guess scaling with Q tested key--nonce pairs (real HMAC-SHA256, core6)

Translation-weighted non-collision null trials: 3819470 (semantic-collision weighted trials 15730 excluded). The 4,800 translations collapse to 449 distinct extracted digests, so the independent unit is one Bernoulli comparison per distinct (digest, gold entry) pair: 358322 active non-collision pairs (793 distinct semantic-collision pairs excluded; multiplicity mean 10.66, max 50). Ledger registered under (K0, n0); 4 keys x 16 nonces = 64 pairs; nested Q levels. The same HMAC outputs are truncated to tau' bits so the 2^-tau law is measurable.

| tau' | Q | obs distinct | exp distinct | obs/exp | z | p_lower | p_upper | p_two | FPR (distinct) | predicted FPR |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 1 | 1402 | 1399.7 | 1.002 | 0.06 | 0.532 | 0.479 | 0.947 | 3.913e-03 | 3.906e-03 |
| 8 | 4 | 5584 | 5566.1 | 1.003 | 0.24 | 0.599 | 0.406 | 0.808 | 1.558e-02 | 1.553e-02 |
| 8 | 16 | 21810 | 21750.8 | 1.003 | 0.41 | 0.662 | 0.34 | 0.677 | 6.087e-02 | 6.070e-02 |
| 8 | 64 | 79826 | 79397.1 | 1.005 | 1.73 | 0.958 | 0.0425 | 0.0848 | 2.228e-01 | 2.216e-01 |
| 16 | 1 | 2 | 5.5 | 0.366 | -1.48 | 0.0904 | 0.973 | 0.193 | 5.582e-06 | 1.526e-05 |
| 16 | 4 | 15 | 21.9 | 0.686 | -1.47 | 0.0808 | 0.95 | 0.163 | 4.186e-05 | 6.103e-05 |
| 16 | 16 | 86 | 87.5 | 0.983 | -0.16 | 0.466 | 0.577 | 0.957 | 2.400e-04 | 2.441e-04 |
| 16 | 64 | 363 | 349.8 | 1.038 | 0.71 | 0.77 | 0.246 | 0.47 | 1.013e-03 | 9.761e-04 |
| 24 | 1 | 0 | 0.0 | 0.000 | -0.15 | 0.979 | 1 | 1 | 0.000e+00 | 5.960e-08 |
| 24 | 4 | 0 | 0.1 | 0.000 | -0.29 | 0.918 | 1 | 1 | 0.000e+00 | 2.384e-07 |
| 24 | 16 | 0 | 0.3 | 0.000 | -0.58 | 0.711 | 1 | 1 | 0.000e+00 | 9.537e-07 |
| 24 | 64 | 0 | 1.4 | 0.000 | -1.17 | 0.255 | 1 | 0.652 | 0.000e+00 | 3.815e-06 |
| 32 | 1 | 0 | 0.0 | 0.000 | -0.01 | 1 | 1 | 1 | 0.000e+00 | 2.328e-10 |
| 32 | 4 | 0 | 0.0 | 0.000 | -0.02 | 1 | 1 | 1 | 0.000e+00 | 9.313e-10 |
| 32 | 16 | 0 | 0.0 | 0.000 | -0.04 | 0.999 | 1 | 1 | 0.000e+00 | 3.725e-09 |
| 32 | 64 | 0 | 0.0 | 0.000 | -0.07 | 0.995 | 1 | 1 | 0.000e+00 | 1.490e-08 |

Translation-weighted counts (not independent; variance sum w^2 q(1-q)):

| tau' | Q | observed | expected | obs/exp | z (cluster-robust) |
|---:|---:|---:|---:|---:|---:|
| 8 | 1 | 14847 | 14919.8 | 0.995 | -0.13 |
| 8 | 4 | 60428 | 59330.4 | 1.018 | 1.00 |
| 8 | 16 | 236220 | 231849.1 | 1.019 | 2.06 |
| 8 | 64 | 854690 | 846319.7 | 1.010 | 2.27 |
| 16 | 1 | 9 | 58.3 | 0.154 | -1.42 |
| 16 | 4 | 185 | 233.1 | 0.794 | -0.69 |
| 16 | 16 | 901 | 932.4 | 0.966 | -0.23 |
| 16 | 64 | 3993 | 3728.2 | 1.071 | 0.96 |
| 24 | 1 | 0 | 0.2 | 0.000 | -0.11 |
| 24 | 4 | 0 | 0.9 | 0.000 | -0.21 |
| 24 | 16 | 0 | 3.6 | 0.000 | -0.42 |
| 24 | 64 | 0 | 14.6 | 0.000 | -0.84 |
| 32 | 1 | 0 | 0.0 | 0.000 | -0.01 |
| 32 | 4 | 0 | 0.0 | 0.000 | -0.01 |
| 32 | 16 | 0 | 0.0 | 0.000 | -0.03 |
| 32 | 64 | 0 | 0.1 | 0.000 | -0.05 |

At tau = 32 no accidental tag match occurred in 358322 distinct non-collision comparisons (3819470 translation-weighted trials) for Q up to 64 (predicted 1.49e-08 per comparison); the exact one-sided 95% upper bound for 0 events is 8.36e-06 per comparison (the translation-weighted bound 7.84e-07 would assume independent repeats that do not hold).

## C. Fallback score calibration (in-text carrier path, real parsed carrier observations)

Carrier bits parsed from 800 real clean template sentences (voice-passive share 0.0, time-end share 0.0); null documents of 48 sentences = 96 carriers, code [96,48] (k = 48), 2000 seeded documents per condition; random key/nonce that never chose the carriers.

| Condition | decoded | mean reliable n | H0 z model (mean, sd) | measured z (mean, sd) | z: min / q01 / q99 | z >= 2.326 (nominal 1% cut) | corrected z (mean, sd) | corrected z q99 | corrected z >= 2.326 |
|---|---:|---:|---|---|---|---|---|---|---|
| no_erasure | 1.0000 | 96.0 | (4.90, 0.71) | (4.871, 0.727) | 2.45 / 3.27 / 6.53 | 1.0000 | (-0.040, 1.027) | 2.309 | 0.0085 |
| erasure_25pct | 1.0000 | 72.1 | (5.65, 0.58) | (5.659, 0.601) | 3.22 / 4.20 / 6.95 | 1.0000 | (-0.002, 1.004) | 2.200 | 0.0085 |

The nominal model `z ~ N(0,1)` does not hold once the ECC decoder has fitted k of the n reliable carrier equations: k matches are guaranteed and only the remaining n-k rows are free, so the null mean of z is k/sqrt(n) and its sd is sqrt(1-k/n). The k-adjusted residual statistic (n-k degrees of freedom) restores the nominal N(0,1) null.
