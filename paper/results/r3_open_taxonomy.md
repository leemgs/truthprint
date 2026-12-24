# R3 open-domain document-level failure taxonomy (X1, 120 sentences, 12 docs x 10)

| Contract | clean sent/doc | para sent/doc | transl. sent | transl. doc | full9-like units |
|---|---|---|---|---|---|
| cat4 | 0.767 / 1.000 | 0.675 / 1.000 | 0.758 | 1.000 (48/48) | 12/12 clean, 12/12 para |
| cat6 | 0.658 / 0.917 | 0.500 / 0.583 | 0.642 | 0.896 (43/48) | 11/12 clean, 7/12 para |
| core6 | 0.767 / 1.000 | 0.042 / 0.000 | 0.360 | 0.250 (12/48) | 12/12 clean, 0/12 para |
| robust7 | 0.758 / 1.000 | 0.033 / 0.000 | 0.348 | 0.229 (11/48) | 12/12 clean, 0/12 para |
| full9 | 0.608 / 0.833 | 0.017 / 0.000 | 0.202 | 0.062 (3/48) | 10/12 clean, 0/12 para |

## Per-language document attribution

| Contract | clean | para | ko | zh | de | ar | trans pooled |
|---|---|---|---|---|---|---|---|
| cat4 | 1.000 (12/12) | 1.000 (12/12) | 1.000 (12/12) | 1.000 (12/12) | 1.000 (12/12) | 1.000 (12/12) | 1.000 (48/48) |
| cat6 | 0.917 (11/12) | 0.583 (7/12) | 0.833 (10/12) | 0.917 (11/12) | 0.917 (11/12) | 0.917 (11/12) | 0.896 (43/48) |
| core6 | 1.000 (12/12) | 0.000 (0/12) | 0.250 (3/12) | 0.167 (2/12) | 0.250 (3/12) | 0.333 (4/12) | 0.250 (12/48) |
| robust7 | 1.000 (12/12) | 0.000 (0/12) | 0.250 (3/12) | 0.167 (2/12) | 0.167 (2/12) | 0.333 (4/12) | 0.229 (11/48) |
| full9 | 0.833 (10/12) | 0.000 (0/12) | 0.083 (1/12) | 0.000 (0/12) | 0.000 (0/12) | 0.167 (2/12) | 0.062 (3/48) |

## Document-level failure taxonomy (majority cause among the failing sentences of a non-attributed unit)

| Contract | condition | failed units | open_only | closed_only | both | abstention | top mismatched fields |
|---|---|---:|---:|---:|---:|---:|---|
| cat4 | clean | 0 | 0 | 0 | 0 | 0 |  |
| cat4 | para | 0 | 0 | 0 | 0 | 0 |  |
| cat4 | ko | 0 | 0 | 0 | 0 | 0 |  |
| cat4 | zh | 0 | 0 | 0 | 0 | 0 |  |
| cat4 | de | 0 | 0 | 0 | 0 | 0 |  |
| cat4 | ar | 0 | 0 | 0 | 0 | 0 |  |
| core6 | clean | 0 | 0 | 0 | 0 | 0 |  |
| core6 | para | 12 | 11 | 0 | 1 | 0 | predicate 112, agent 48, polarity 22, time_dir 17 |
| core6 | ko | 9 | 8 | 0 | 1 | 0 | agent 44, predicate 25, time_dir 17, polarity 9 |
| core6 | zh | 10 | 10 | 0 | 0 | 0 | agent 45, predicate 22, time_dir 15, polarity 11 |
| core6 | de | 9 | 8 | 0 | 1 | 0 | agent 36, predicate 28, time_dir 15, polarity 10 |
| core6 | ar | 8 | 7 | 0 | 1 | 0 | agent 30, predicate 20, time_dir 12, polarity 9 |
| full9 | clean | 2 | 0 | 2 | 0 | 0 | causation 7, polarity 2, time_dir 2, patient 1 |
| full9 | para | 12 | 5 | 0 | 7 | 0 | predicate 112, patient 74, agent 48, polarity 22 |
| full9 | ko | 11 | 8 | 1 | 2 | 0 | agent 48, patient 39, predicate 28, time_dir 19 |
| full9 | zh | 12 | 10 | 0 | 2 | 0 | agent 52, patient 45, predicate 24, time_dir 17 |
| full9 | de | 12 | 10 | 1 | 1 | 0 | patient 45, agent 45, predicate 33, time_dir 18 |
| full9 | ar | 10 | 7 | 0 | 3 | 0 | patient 40, agent 36, predicate 23, time_dir 15 |

## Binomial majority prediction vs measured document attribution

| Contract | cond | sentence TPR | P[Bin(10,p)>=5] | measured doc attr |
|---|---|---:|---:|---:|
| cat4 | clean | 0.767 | 0.986 | 1.000 |
| cat4 | para | 0.675 | 0.932 | 1.000 |
| cat4 | trans_pooled | 0.758 | 0.983 | 1.000 |
| cat6 | clean | 0.658 | 0.915 | 0.917 |
| cat6 | para | 0.500 | 0.623 | 0.583 |
| cat6 | trans_pooled | 0.642 | 0.895 | 0.896 |
| core6 | clean | 0.767 | 0.986 | 1.000 |
| core6 | para | 0.042 | 0.000 | 0.000 |
| core6 | trans_pooled | 0.360 | 0.272 | 0.250 |
| robust7 | clean | 0.758 | 0.983 | 1.000 |
| robust7 | para | 0.033 | 0.000 | 0.000 |
| robust7 | trans_pooled | 0.348 | 0.244 | 0.229 |
| full9 | clean | 0.608 | 0.847 | 0.833 |
| full9 | para | 0.017 | 0.000 | 0.000 |
| full9 | trans_pooled | 0.202 | 0.034 | 0.062 |

Full9 attributed document-language units (of 48): ['ko:OD07', 'ar:OD05', 'ar:OD07'].
