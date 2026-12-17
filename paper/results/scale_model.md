# Analytic scaling of document-level false attribution

Derived from committed result files only (`semantic_fp.json`,
`provenance_realmt.json`, `ledger_scale.json`); no model is run.
Document rule = at least half of the document's sentences verify; a query
sentence matches an unrelated document when its contract equals at least one
of that document's sentence contracts (`q = 1 - (1 - f)^n`).

## Predicted false attributions per document pair

| Contract | floor f | |C| | n=4 | n=8 | n=16 | n=32 |
|---|---:|---:|---:|---:|---:|---:|
| `core6` | 5.15e-03 | 192 | 2.44e-03 | 1.65e-04 | 1.12e-05 | 4.29e-06 |
| `robust7` | 1.73e-03 | 576 | 2.82e-04 | 2.38e-06 | 3.24e-09 | 1.00e-12 |
| `full9` | 1.75e-04 | 6912 | 2.94e-06 | 2.68e-10 | 0.00e+00 | 0.00e+00 |

Same model with the enumerated uniform floor `1/|C|` instead of the
measured collision floor:

| Contract | |C| | n=4 | n=8 | n=16 | n=32 |
|---|---:|---:|---:|---:|---:|
| `core6` | 192 | 2.49e-03 | 1.72e-04 | 1.22e-05 | 4.93e-06 |
| `robust7` | 576 | 2.85e-04 | 2.43e-06 | 3.38e-09 | 1.00e-12 |
| `full9` | 6912 | 2.01e-06 | 1.25e-10 | 0.00e+00 | 0.00e+00 |

## Measured per-pair rate of the released id-free runs

| Contract | Ledger docs | False attributions | Pairs | Per pair |
|---|---:|---:|---:|---:|
| `core6` | 50 | 0 | 14,700 | 0.00e+00 |
| `core6` | 1,050 | 0 | 314,700 | 0.00e+00 |
| `core6` | 10,050 | 19 | 3,014,700 | 6.30e-06 |
| `core6` | 100,050 | 152 | 30,014,700 | 5.06e-06 |
| `full9` | 50 | 0 | 14,700 | 0.00e+00 |
| `full9` | 1,050 | 0 | 314,700 | 0.00e+00 |
| `full9` | 10,050 | 0 | 3,014,700 | 0.00e+00 |
| `full9` | 100,050 | 0 | 30,014,700 | 0.00e+00 |

## Predicted own-document attribution by document length

| Contract | Cond | n=4 | n=8 | n=16 | n=32 |
|---|---|---:|---:|---:|---:|
| `core6` | ar | 0.842 | 0.854 | 0.890 | 0.940 |
| `core6` | de | 0.988 | 0.997 | 1.000 | 1.000 |
| `core6` | hi | 0.996 | 1.000 | 1.000 | 1.000 |
| `core6` | ko | 0.903 | 0.928 | 0.964 | 0.991 |
| `core6` | rt | 0.931 | 0.956 | 0.984 | 0.998 |
| `core6` | zh | 0.889 | 0.912 | 0.950 | 0.983 |
| `robust7` | ar | 0.839 | 0.850 | 0.886 | 0.936 |
| `robust7` | de | 0.883 | 0.905 | 0.944 | 0.980 |
| `robust7` | hi | 0.996 | 0.999 | 1.000 | 1.000 |
| `robust7` | ko | 0.742 | 0.715 | 0.710 | 0.727 |
| `robust7` | rt | 0.781 | 0.772 | 0.788 | 0.829 |
| `robust7` | zh | 0.745 | 0.720 | 0.717 | 0.737 |
| `full9` | ar | 0.272 | 0.123 | 0.031 | 0.003 |
| `full9` | de | 0.882 | 0.904 | 0.942 | 0.979 |
| `full9` | hi | 0.911 | 0.937 | 0.971 | 0.993 |
| `full9` | ko | 0.553 | 0.444 | 0.331 | 0.216 |
| `full9` | rt | 0.494 | 0.366 | 0.236 | 0.119 |
| `full9` | zh | 0.393 | 0.242 | 0.112 | 0.030 |

## Ledger size at which the expected number of false attributions
per query document reaches a target (16-sentence documents)

| Target | Measured floor | Uniform floor |
|---|---:|---:|
| 0.01 | 890 | 822 |
| 0.05 | 4,451 | 4,110 |
| 1.0 | 89,021 | 82,192 |

At 16 sentences the model predicts 1.1e-05 false attributions per pair for
`core6`, against 5.1e-06 measured at 100,050 documents: the measured rate is
the contract-collision floor in action, and the binomial bound computed from
the worst measured sentence false positive (7.1e-14) is not operative because
collisions are correlated across the sentences of one document pair. Shorter
documents are less specific (n=4: 2.4e-03 per pair) and longer ones more
specific (n=32: 4.3e-06), which is the specificity side of the
length/coverage trade-off; the coverage side is the predicted own-document
attribution in the table above. All values are closed-domain predictions from
measured marginals, not new measurements.
