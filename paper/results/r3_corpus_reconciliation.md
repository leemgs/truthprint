# R3 corpus reconciliation: primary realmt_b2 vs W4 run (identical evaluator)

Primary: realmt_b2 = main paper corpus (Secs. 8.1-8.4; seed 20260924, plural-fixed; doc ids D0001-D0050)
Secondary: w4_kaggle_gpu = W4 Kaggle GPU run same-run provenance for Table 6 (notebook generator random.Random(20); doc ids D0000-D0049; independent draw)
Evaluator: identical frozen Stage-2 six-language lexicon, identical contract field lists, identical >=8/16 document rule

## Corpus overlap (they are independent draws, not different pre-processing of one corpus)

* primary doc ids ['D0001', 'D0002', 'D0050'], secondary ['D0000', 'D0001', 'D0049']
* shared document fact sets: 0 / 50
* shared source sentences: 0 / 800
* shared translation outputs: 11 / 4,800

## Primary realmt_b2: committed re-score check = {'file': 'provenance_realmt.json', 'max_abs_diff': 0.0, 'matches': True}

| Contract | sentence TPR range | doc attribution range | mean sent TPR |
|---|---|---|---:|
| cat4 | 0.764--0.988 | 1.000--1.000 | 0.918 |
| cat6 | 0.507--0.877 | 0.680--1.000 | 0.678 |
| core6 | 0.619--0.901 | 0.900--1.000 | 0.740 |
| robust7 | 0.537--0.894 | 0.700--1.000 | 0.636 |
| full9 | 0.256--0.694 | 0.020--0.940 | 0.455 |

## W4 run: committed re-score check = {'file': 'w4_kaggle_gpu/provenance.json', 'max_abs_diff': 0.0, 'matches': True}

| Contract | sentence TPR range | doc attribution range | mean sent TPR |
|---|---|---|---:|
| cat4 | 0.696--0.998 | 0.960--1.000 | 0.903 |
| cat6 | 0.682--0.993 | 0.960--1.000 | 0.800 |
| core6 | 0.541--0.955 | 0.660--1.000 | 0.746 |
| robust7 | 0.531--0.954 | 0.660--1.000 | 0.666 |
| full9 | 0.217--0.789 | 0.020--1.000 | 0.551 |

## core6 per condition (identical evaluator)

| Condition | realmt_b2 sent | realmt_b2 doc | W4 sent | W4 doc | diff doc | Fisher p (doc) |
|---|---|---|---|---|---:|---:|
| rt | 0.720 | 0.980 | 0.791 | 1.000 | +0.020 | 1.0000 |
| ko | 0.684 | 0.940 | 0.748 | 1.000 | +0.060 | 0.2424 |
| hi | 0.901 | 1.000 | 0.955 | 1.000 | +0.000 | 1.0000 |
| zh | 0.666 | 0.940 | 0.615 | 0.880 | -0.060 | 0.4870 |
| ar | 0.619 | 0.900 | 0.541 | 0.660 | -0.240 | 0.0070 |
| de | 0.850 | 1.000 | 0.826 | 1.000 | +0.000 | 1.0000 |

Both tables are the same generator and evaluator but different random document draws: Table 6 is the W4 run (an independent draw, doc ids D0000-D0049), Sec. 8.3 is the primary realmt_b2 run (doc ids D0001-D0050). The difference is sampling variability of a single 50-document draw; the primary numbers are canonical.
