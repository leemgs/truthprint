# Where does the Stage-2 extractor fail: abstention or misread?

Derived from the committed raw run `paper/results/realmt_b2/` (4800 real NLLB translations of 800 source sentences) with the released closed-domain lexicon; no model or API call is involved. `abstain` = no marker found for the field (a coverage gap); `misread` = a wrong value was committed (an interpretation gap). Rates are per field over the 800 sentences of the condition; brackets are Wilson 95\% CIs.

## Per field and condition

| Cond | Field | Correct | Abstain | Misread |
|---|---|---|---|---|
| ar | agent | 0.999 | 0.001 [0.000,0.007] | 0.000 [0.000,0.005] |
| ar | patient | 0.407 | 0.593 [0.558,0.626] | 0.000 [0.000,0.005] |
| ar | predicate | 0.792 | 0.207 [0.181,0.237] | 0.000 [0.000,0.005] |
| ar | polarity | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| ar | quantity | 0.894 | 0.000 [0.000,0.005] | 0.106 [0.087,0.130] |
| ar | time_dir | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| ar | modality | 0.995 | 0.000 [0.000,0.005] | 0.005 [0.002,0.013] |
| ar | attribution | 0.851 | 0.000 [0.000,0.005] | 0.149 [0.126,0.175] |
| ar | causation | 0.996 | 0.000 [0.000,0.005] | 0.004 [0.001,0.011] |
| de | agent | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| de | patient | 0.999 | 0.001 [0.000,0.007] | 0.000 [0.000,0.005] |
| de | predicate | 0.856 | 0.144 [0.121,0.170] | 0.000 [0.000,0.005] |
| de | polarity | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| de | quantity | 0.989 | 0.000 [0.000,0.005] | 0.011 [0.006,0.021] |
| de | time_dir | 0.999 | 0.001 [0.000,0.007] | 0.000 [0.000,0.005] |
| de | modality | 0.760 | 0.000 [0.000,0.005] | 0.240 [0.212,0.271] |
| de | attribution | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| de | causation | 0.999 | 0.000 [0.000,0.005] | 0.001 [0.000,0.007] |
| hi | agent | 0.983 | 0.018 [0.010,0.029] | 0.000 [0.000,0.005] |
| hi | patient | 0.825 | 0.175 [0.150,0.203] | 0.000 [0.000,0.005] |
| hi | predicate | 0.950 | 0.050 [0.037,0.067] | 0.000 [0.000,0.005] |
| hi | polarity | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| hi | quantity | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| hi | time_dir | 0.966 | 0.034 [0.023,0.049] | 0.000 [0.000,0.005] |
| hi | modality | 0.990 | 0.000 [0.000,0.005] | 0.010 [0.005,0.020] |
| hi | attribution | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| hi | causation | 0.917 | 0.000 [0.000,0.005] | 0.083 [0.065,0.104] |
| ko | agent | 0.823 | 0.177 [0.153,0.205] | 0.000 [0.000,0.005] |
| ko | patient | 0.953 | 0.048 [0.035,0.065] | 0.000 [0.000,0.005] |
| ko | predicate | 0.855 | 0.145 [0.122,0.171] | 0.000 [0.000,0.005] |
| ko | polarity | 0.991 | 0.000 [0.000,0.005] | 0.009 [0.004,0.018] |
| ko | quantity | 0.976 | 0.000 [0.000,0.005] | 0.024 [0.015,0.037] |
| ko | time_dir | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| ko | modality | 0.820 | 0.000 [0.000,0.005] | 0.180 [0.155,0.208] |
| ko | attribution | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| ko | causation | 0.740 | 0.000 [0.000,0.005] | 0.260 [0.231,0.291] |
| rt | agent | 0.833 | 0.168 [0.143,0.195] | 0.000 [0.000,0.005] |
| rt | patient | 0.853 | 0.147 [0.125,0.174] | 0.000 [0.000,0.005] |
| rt | predicate | 0.927 | 0.072 [0.057,0.093] | 0.000 [0.000,0.005] |
| rt | polarity | 0.979 | 0.000 [0.000,0.005] | 0.021 [0.013,0.034] |
| rt | quantity | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| rt | time_dir | 0.968 | 0.033 [0.022,0.047] | 0.000 [0.000,0.005] |
| rt | modality | 0.797 | 0.000 [0.000,0.005] | 0.203 [0.176,0.232] |
| rt | attribution | 0.985 | 0.000 [0.000,0.005] | 0.015 [0.009,0.026] |
| rt | causation | 0.700 | 0.000 [0.000,0.005] | 0.300 [0.269,0.333] |
| zh | agent | 0.896 | 0.104 [0.084,0.127] | 0.000 [0.000,0.005] |
| zh | patient | 0.922 | 0.077 [0.061,0.098] | 0.000 [0.000,0.005] |
| zh | predicate | 0.849 | 0.151 [0.128,0.178] | 0.000 [0.000,0.005] |
| zh | polarity | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| zh | quantity | 0.996 | 0.000 [0.000,0.005] | 0.004 [0.001,0.011] |
| zh | time_dir | 0.895 | 0.105 [0.086,0.128] | 0.000 [0.000,0.005] |
| zh | modality | 0.815 | 0.000 [0.000,0.005] | 0.185 [0.160,0.213] |
| zh | attribution | 1.000 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| zh | causation | 0.766 | 0.000 [0.000,0.005] | 0.234 [0.206,0.264] |

## How many sentence failures are coverage-limited?

A sentence fails the core6 verdict when any of its six contract fields is not read correctly. `abstain only` means a wider lexicon or an open-vocabulary extractor could recover it; `any misread` means at least one field was read as a wrong value.

| Cond | core6 failures | abstain only | any misread | abstain-only share |
|---|---|---|---|---|
| ar | 305 | 116 | 189 | 0.380 |
| de | 120 | 111 | 9 | 0.925 |
| hi | 79 | 79 | 0 | 1.000 |
| ko | 253 | 227 | 26 | 0.897 |
| rt | 224 | 195 | 29 | 0.871 |
| zh | 267 | 264 | 3 | 0.989 |
| all | 1248 | 992 | 256 | 0.795 |

The last column of the next table is a hypothetical, not a measurement: the core6 sentence rate if every abstention were resolved correctly while misreads stayed as they are. It is the headroom that wider coverage can buy, and it is the ceiling that interpretation error leaves in place.

| Cond | Measured sentence rate | Oracle-coverage sentence rate |
|---|---|---|
| ar | 0.619 | 0.764 |
| de | 0.850 | 0.989 |
| hi | 0.901 | 1.000 |
| ko | 0.684 | 0.968 |
| rt | 0.720 | 0.964 |
| zh | 0.666 | 0.996 |

Both counts are properties of the released lexicon on the released translations, not of the contract: the digest only decides what it is given. The split therefore says which kind of frontend work moves the sentence rate.
