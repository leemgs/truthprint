# Contract roles: pre-registered headline (cat4) vs post-hoc exploratory (core6)

Offline re-score from `paper/results/realmt_b2` (4,800 NLLB translations, 50 docs x 16 sentences, six conditions; frozen Stage-2 lexicon; >=8/16 document rule); seed 20261224, 2000 document-cluster bootstrap resamples. No model, no network.

## In-sample (all 4,800 translations)

| quantity | cat4 (pre-registered) | core6 (post hoc) | full9 |
|---|---:|---:|---:|
| sentence TPR pooled | 0.917917 | 0.74 | 0.455417 |
| sentence TPR Wilson 95% CI | [0.910, 0.925] | [0.727, 0.752] | [0.441, 0.470] |
| document attribution (8/16) | 1.0 | 0.96 | 0.43 |
| doc cluster-bootstrap 95% CI | [1.000, 1.000] | [0.937, 0.980] | [0.390, 0.470] |
| doc attribution min condition | 1.0 | 0.9 | 0.02 |
| doc attribution max condition | 1.0 | 1.0 | 0.94 |
| mean sentence TPR | 0.917917 | 0.74 | 0.455417 |
| loss mean (bits) | 0.123565 | 0.434403 | 1.134741 |
| loss max (bits) | 0.388828 | 0.692571 | 1.964376 |

## Contract floor and per-pair document nulls

| quantity | cat4 | core6 | full9 |
|---|---:|---:|---:|
| f_C (unbiased collision probability) | 0.021161 | 0.00515 | 0.000175 |
| H2 plug-in (bits) | 5.481364 | 7.289122 | 9.454822 |
| H2 unbiased = -log2 f_C (bits) | 5.562448 | 7.601212 | 12.480357 |
| id-addressed null / pair, 8/16 | 4.4458005676431474e-10 | 6.1390109686147754e-15 | 1.1306991446698872e-26 |
| id-free null / pair, 8/16 | 0.06190420519721672 | 1.1230344620678964e-05 | 4.716693824618185e-17 |
| id-addressed null / pair, 6/16 | 5.989436241715269e-07 | 1.4294275212237562e-10 | 2.2967003710424117e-19 |
| id-free null / pair, 6/16 | 0.3070285987717149 | 0.000989651430278696 | 3.73794745381639e-12 |

## Pre-registered nested selection (10 document folds)

- selections: {'cat4': 9, 'core6': 1}
- held-out document attribution: 298/300 = 0.9933, cluster-bootstrap 95% CI [0.9833, 1.0000]
- held-out sentence TPR of the selected contract: 0.8952 (Wilson [0.8862, 0.9036])
- in-sample oracle of the same rule: {'contract': 'cat4', 'threshold': 0.5, 'doc_attribution': 1.0}
- selection optimism: 0.006667
- core6 fixed a priori, threshold nested: thresholds {0.375: 10}, held-out 299/300 = 0.9967, CI [0.9900, 1.0000]
- leave-one-language-out: {'cat4': 5, 'core6': 1}, mean 0.9967 (min 0.98)

## Entity-vocabulary held-out (sentence TPR; Wilson 95% CI)

| subset | cat4 | core6 | full9 |
|---|---:|---:|---:|
| in-vocabulary (ID) | 0.9199 [0.9082, 0.9302] | 0.7255 [0.7071, 0.7432] | 0.4314 [0.4115, 0.4515] |
| OOD, both entities held out | 0.9199 [0.9082, 0.9302] | 0.0000 [0.0000, 0.0016] | 0.0000 [0.0000, 0.0016] |
| OOD, at least one entity held out (pooled) | 0.9179 [0.9098, 0.9254] | 0.3854 [0.3717, 0.3993] | 0.0000 [0.0000, 0.0008] |
| OOD, exactly one entity held out (subgroup) | 0.9161 [0.9044, 0.9264] | 0.7539 [0.7364, 0.7705] | 0.0000 [0.0000, 0.0016] |
