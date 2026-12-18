# Contract-width ablation and fidelity/specificity frontier

Derived from the committed raw NLLB run (`paper/results/realmt_b2/`) and the closed-domain generator (800 facts, seed 7); no model is run. Sentence TPR and document attribution (majority of 16 sentences) are re-extracted with the Stage-2 lexicon; the floor is the unbiased pairwise contract-collision probability; the per-pair prediction is the collision model at 16 sentences (`eval_scale_model.py`).

## Frontier: coverage vs. specificity (mean over the six conditions)

| Contract | Fields | floor f | H2 (b) | mean TPR | doc attr. (range) | pred. FA/pair | ledger for 1 FA |
|---|---|---:|---:|---:|---:|---:|---:|
| `core6` | agent, predicate, polarity, quantity, time_dir, attribution | 5.15e-03 | 7.29 | 0.740 | 0.90–1.00 | 1.12e-05 | 89,021 |
| `core6_minus_polarity` | agent, predicate, quantity, time_dir, attribution | 1.04e-02 | 6.42 | 0.743 | 0.90–1.00 | 1.30e-03 | 768 |
| `core6_minus_quantity` | agent, predicate, polarity, time_dir, attribution | 2.06e-02 | 5.52 | 0.756 | 0.94–1.00 | 5.45e-02 | 18 |
| `core6_minus_time_dir` | agent, predicate, polarity, quantity, attribution | 1.05e-02 | 6.41 | 0.766 | 0.90–1.00 | 1.37e-03 | 728 |
| `core6_minus_attribution` | agent, predicate, polarity, quantity, time_dir | 1.56e-02 | 5.90 | 0.756 | 0.94–1.00 | 1.34e-02 | 75 |
| `core6_minus_predicate` | agent, polarity, quantity, time_dir, attribution | 5.15e-03 | 7.29 | 0.844 | 1.00–1.00 | 1.12e-05 | 89,021 |
| `core6_minus_agent` | predicate, polarity, quantity, time_dir, attribution | 2.12e-02 | 5.48 | 0.806 | 0.90–1.00 | 6.19e-02 | 16 |
| `core6_plus_patient` | agent, patient, predicate, polarity, quantity, time_dir, attribution | 1.33e-03 | 8.60 | 0.629 | 0.02–1.00 | 4.29e-10 | 2.330e+09 |
| `core6_plus_modality` | agent, predicate, polarity, quantity, time_dir, modality, attribution | 1.73e-03 | 8.39 | 0.636 | 0.70–1.00 | 3.24e-09 | 3.083e+08 |
| `core6_plus_causation` | agent, predicate, polarity, quantity, time_dir, attribution, causation | 1.70e-03 | 8.41 | 0.629 | 0.50–1.00 | 2.90e-09 | 3.450e+08 |
| `full9` | agent, patient, predicate, polarity, quantity, time_dir, modality, attribution, causation | 1.75e-04 | 9.45 | 0.455 | 0.02–0.94 | 0.00e+00 | 2.099e+16 |

## Per-condition sentence TPR and document attribution

`core6`

| | rt | ko | hi | zh | ar | de |
|---|---|---|---|---|---|---|
| sentence TPR | 0.720 | 0.684 | 0.901 | 0.666 | 0.619 | 0.850 |
| doc attribution | 0.98 | 0.94 | 1.00 | 0.94 | 0.90 | 1.00 |

`core6_minus_predicate`

| | rt | ko | hi | zh | ar | de |
|---|---|---|---|---|---|---|
| sentence TPR | 0.767 | 0.800 | 0.951 | 0.792 | 0.762 | 0.988 |
| doc attribution | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

`robust7`

| | rt | ko | hi | zh | ar | de |
|---|---|---|---|---|---|---|
| sentence TPR | 0.568 | 0.537 | 0.894 | 0.540 | 0.616 | 0.660 |
| doc attribution | 0.82 | 0.70 | 1.00 | 0.72 | 0.90 | 0.94 |

`core6_plus_patient`

| | rt | ko | hi | zh | ar | de |
|---|---|---|---|---|---|---|
| sentence TPR | 0.644 | 0.675 | 0.744 | 0.604 | 0.258 | 0.849 |
| doc attribution | 0.94 | 0.94 | 0.96 | 0.82 | 0.02 | 1.00 |

`full9`

| | rt | ko | hi | zh | ar | de |
|---|---|---|---|---|---|---|
| sentence TPR | 0.383 | 0.416 | 0.694 | 0.325 | 0.256 | 0.659 |
| doc attribution | 0.28 | 0.32 | 0.94 | 0.08 | 0.02 | 0.94 |

## Majority-boundary fragility (core6)

| Cond. | docs | attributed | exactly 8/16 | attribution if one more sentence fails |
|---|---:|---:|---:|---:|
| rt | 50 | 0.98 | 1 | 0.96 |
| ko | 50 | 0.94 | 0 | 0.94 |
| hi | 50 | 1.00 | 0 | 1.00 |
| zh | 50 | 0.94 | 2 | 0.90 |
| ar | 50 | 0.90 | 9 | 0.72 |
| de | 50 | 1.00 | 1 | 0.98 |

## Dependence diagnostics (core6)

Pooled pairwise error correlation: max |phi| = 0.099 (quantity~attribution). Per-condition max |phi|: rt 0.159, ko 0.152, hi 0.081, zh 0.145, ar 0.133, de 0.125.

Share of core6 sentence failures in which each field is wrong:

| Cond. | failures | polarity | quantity | time_dir | attribution | predicate | agent |
|---|---:|---:|---:|---:|---:|---:|---:|
| rt | 224 | 0.08 | 0.00 | 0.12 | 0.05 | 0.26 | 0.60 |
| ko | 253 | 0.03 | 0.08 | 0.00 | 0.00 | 0.46 | 0.56 |
| hi | 79 | 0.00 | 0.00 | 0.34 | 0.00 | 0.51 | 0.18 |
| zh | 267 | 0.00 | 0.01 | 0.31 | 0.00 | 0.45 | 0.31 |
| ar | 305 | 0.00 | 0.28 | 0.00 | 0.39 | 0.54 | 0.00 |
| de | 120 | 0.00 | 0.07 | 0.01 | 0.00 | 0.96 | 0.00 |

## Tag-length sensitivity: sentence-level floor max(2^-tau, f_C)

| Contract | tau=8 | tau=16 | tau=24 | tau=32 | tau=48 | tau=64 |
|---|---:|---:|---:|---:|---:|---:|
| `core6` | 5.15e-03 | 5.15e-03 | 5.15e-03 | 5.15e-03 | 5.15e-03 | 5.15e-03 |
| `robust7` | 3.91e-03 | 1.73e-03 | 1.73e-03 | 1.73e-03 | 1.73e-03 | 1.73e-03 |
| `full9` | 3.91e-03 | 1.75e-04 | 1.75e-04 | 1.75e-04 | 1.75e-04 | 1.75e-04 |
