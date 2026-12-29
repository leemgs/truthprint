# R30 T1-4 — document-threshold sweep (Wikipedia realdoc_2b, X1')

Re-score of the committed pre-registered Wikipedia test for document thresholds
t = 5..10 (document attributed iff >= t of its 10 sentences authenticate).
Offline; pre-registered in `SEMANTIC_PRESERVATION_PREREGISTRATION.md` §3. The t = 5 column reproduces
`realdoc_2b.json` (see the cross-check table at the end).

## False pairs vs. document TPR (primary exclude convention, 73,304 pairs)

| contract | t=5 false pairs (rate) | t=6 | t=7 | t=8 | t=9 | t=10 |
|---|---:|---:|---:|---:|---:|---:|
| cat4 | 57306 (0.781758) | 49117 (0.670045) | 39277 (0.535810) | 26689 (0.364087) | 14509 (0.197929) | 5833 (0.079573) |
| cat6 | 48733 (0.664807) | 39178 (0.534459) | 27367 (0.373336) | 16851 (0.229878) | 7581 (0.103419) | 2381 (0.032481) |
| core6 | 40 (0.000546) | 12 (0.000164) | 3 (0.000041) | 1 (0.000014) | 0 (0.000000) | 0 (0.000000) |
| robust7 | 40 (0.000546) | 12 (0.000164) | 3 (0.000041) | 1 (0.000014) | 0 (0.000000) | 0 (0.000000) |
| full9 | 14 (0.000191) | 8 (0.000109) | 1 (0.000014) | 1 (0.000014) | 0 (0.000000) | 0 (0.000000) |

## Document TPR of id-addressed verification by threshold

| contract | t | clean | para | translated pooled | t1_ko | t1_zh | t1_de | t1_ar |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cat4 | 5 | 1.000 | 0.733 | 0.673 (253/376) | 0.633 | 0.713 | 0.682 | 0.653 |
| cat4 | 6 | 1.000 | 0.558 | 0.479 (180/376) | 0.433 | 0.545 | 0.473 | 0.453 |
| cat4 | 7 | 1.000 | 0.350 | 0.298 (112/376) | 0.278 | 0.347 | 0.282 | 0.280 |
| cat4 | 8 | 1.000 | 0.225 | 0.189 (71/376) | 0.156 | 0.218 | 0.182 | 0.200 |
| cat4 | 9 | 1.000 | 0.125 | 0.066 (25/376) | 0.044 | 0.129 | 0.055 | 0.027 |
| cat4 | 10 | 1.000 | 0.033 | 0.019 (7/376) | 0.022 | 0.020 | 0.018 | 0.013 |
| cat6 | 5 | 1.000 | 0.633 | 0.516 (194/376) | 0.478 | 0.535 | 0.545 | 0.493 |
| core6 | 5 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| core6 | 6 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| core6 | 7 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| core6 | 8 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| core6 | 9 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| core6 | 10 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| robust7 | 5 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| full9 | 5 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| full9 | 6 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| full9 | 7 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| full9 | 8 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| full9 | 9 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |
| full9 | 10 | 1.000 | 0.000 | 0.000 (0/376) | 0.000 | 0.000 | 0.000 | 0.000 |

### All contracts, translated-pooled document TPR by threshold

| contract | t=5 | t=6 | t=7 | t=8 | t=9 | t=10 |
|---|---:|---:|---:|---:|---:|---:|
| cat4 | 0.673 | 0.479 | 0.298 | 0.189 | 0.066 | 0.019 |
| cat6 | 0.516 | 0.348 | 0.194 | 0.106 | 0.029 | 0.005 |
| core6 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| robust7 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| full9 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

### Sentence TPR (threshold-independent, for reference)

| contract | clean | para | translated pooled |
|---|---:|---:|---:|
| cat4 | 1.000 | 0.579 | 0.5391 |
| cat6 | 1.000 | 0.523 | 0.4641 |
| core6 | 1.000 | 0.021 | 0.0319 |
| robust7 | 1.000 | 0.021 | 0.0319 |
| full9 | 1.000 | 0.012 | 0.0101 |

## Reading (negative result, as pre-registered)

- core6 false pairs are concentrated at <= 8/10 matching sentences: raising t to 9 removes them (0/73,304), but core6 document TPR is 0.000 at every t because the sentence TPR itself is 0.032.
- cat4 has 57306/73,304 false pairs (id-free null 0.782): no t in 5..10 makes the id-free null usable, and raising t only destroys id-addressed TPR (0.673 -> 0.066 at t=9, 0.019 at t=10).
- Therefore no threshold choice yields both a zero-false id-free null and a usable document TPR on natural text.

## Cross-check of t = 5 against committed realdoc_2b.json

| contract | false pairs excl (got / committed) | false pairs nomatch (got / committed) | doc TPR pooled hits (got / committed) |
|---|---|---|---|
| cat4 | 57306 / 57306 | 57306 / 57306 | 253/376 / 253/376 |
| cat6 | 48733 / 48733 | 48733 / 48733 | 194/376 / 194/376 |
| core6 | 40 / 40 | 40 / 40 | 0/376 / 0/376 |
| robust7 | 40 / 40 | 40 / 40 | 0/376 / 0/376 |
| full9 | 14 / 14 | 14 / 14 | 0/376 / 0/376 |

Reproduce: `python3 code/scripts/eval_realdoc_2b_threshold_sweep.py` (standard library only, offline).
