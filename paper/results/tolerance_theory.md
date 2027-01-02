# Tolerance-specificity duality and the diversity condition (R7, offline)

Deterministic recomputation from committed files only; no model, no network, no new data.

## 1. Proposition 8: Hamming-ball null F_d = Pr[dist_H(V,V') <= d]

| Dataset | Contract | m | F_0 | F_1 | F_2 | F_1/F_0 | product MAE (max) | monotone |
|---|---|---:|---:|---:|---:|---:|---:|:---:|
| template_gold | cat4 | 4 | 2.073e-02 | 1.668e-01 | 5.194e-01 | 8.0468 | 0.0008 | yes |
| template_gold | cat6 | 6 | 2.200e-03 | 2.762e-02 | 1.416e-01 | 12.5562 | 0.0006 | yes |
| template_gold | core6 | 6 | 5.344e-03 | 5.716e-02 | 2.553e-01 | 10.6961 | 0.0007 | yes |
| template_gold | robust7 | 7 | 1.665e-03 | 2.257e-02 | 1.238e-01 | 13.5583 | 0.0006 | yes |
| template_gold | full9 | 9 | 1.721e-04 | 2.478e-03 | 2.047e-02 | 14.4 | 0.0001 | yes |
| template_gold | closed5 | 5 | 6.793e-03 | 6.975e-02 | 2.839e-01 | 10.2681 | 0.0007 | yes |
| template_gold | exhaustive6 | 6 | 1.665e-03 | 2.257e-02 | 1.238e-01 | 13.5583 | 0.0006 | yes |
| template_generator | cat4 | 4 | 2.116e-02 | 1.680e-01 | 5.237e-01 | 7.941 | 0.0004 | yes |
| template_generator | cat6 | 6 | 2.300e-03 | 2.800e-02 | 1.418e-01 | 12.1769 | 0.0004 | yes |
| template_generator | core6 | 6 | 5.150e-03 | 5.769e-02 | 2.568e-01 | 11.2017 | 0.0002 | yes |
| template_generator | robust7 | 7 | 1.727e-03 | 2.280e-02 | 1.236e-01 | 13.1993 | 0.0007 | yes |
| template_generator | full9 | 9 | 1.752e-04 | 2.487e-03 | 2.047e-02 | 14.1964 | 0.0002 | yes |
| template_generator | closed5 | 5 | 6.984e-03 | 6.994e-02 | 2.861e-01 | 10.0143 | 0.0004 | yes |
| template_generator | exhaustive6 | 6 | 1.727e-03 | 2.280e-02 | 1.236e-01 | 13.1993 | 0.0007 | yes |
| open_gold | cat4 | 4 | 8.683e-03 | 1.140e-01 | 4.286e-01 | 13.129 | 0.0084 | yes |
| open_gold | cat6 | 6 | 3.221e-03 | 3.627e-02 | 1.455e-01 | 11.2609 | 0.0336 | yes |
| open_gold | core6 | 6 | 0.000e+00 | 5.602e-04 | 1.863e-02 | None | 0.0063 | yes |
| open_gold | robust7 | 7 | 0.000e+00 | 2.801e-04 | 9.244e-03 | None | 0.0044 | yes |
| open_gold | full9 | 9 | 0.000e+00 | 0.000e+00 | 2.801e-04 | None | 0.0002 | yes |
| open_gold | closed5 | 5 | 5.462e-03 | 6.022e-02 | 2.462e-01 | 11.0256 | 0.0210 | yes |
| open_gold | exhaustive6 | 6 | 1.401e-04 | 4.902e-03 | 6.261e-02 | 35.0 | 0.0178 | yes |
| wikipedia_clean | cat4 | 4 | 2.220e-01 | 6.677e-01 | 9.436e-01 | 3.0075 | 0.0023 | yes |
| wikipedia_clean | cat6 | 6 | 1.882e-01 | 5.810e-01 | 8.814e-01 | 3.0873 | 0.0114 | yes |
| wikipedia_clean | core6 | 6 | 5.977e-04 | 2.687e-02 | 2.502e-01 | 44.9558 | 0.0114 | yes |
| wikipedia_clean | robust7 | 7 | 5.977e-04 | 2.687e-02 | 2.496e-01 | 44.9512 | 0.0114 | yes |
| wikipedia_clean | full9 | 9 | 9.452e-05 | 2.364e-03 | 2.641e-02 | 25.0147 | 0.0120 | yes |
| wikipedia_clean | closed5 | 5 | 1.882e-01 | 5.817e-01 | 8.821e-01 | 3.0907 | 0.0111 | yes |
| wikipedia_clean | exhaustive6 | 6 | 2.288e-02 | 2.473e-01 | 6.781e-01 | 10.8058 | 0.0092 | yes |

### Soft k-of-m frontier identity check (neural Qwen3-0.6B, Wikipedia X1)

- cells: 30; max |F_exact - committed sampled F| = 0.002869; max |TPR_exact - committed TPR| = 4.8e-07; F_d >= F_0 every cell: True
- neural_closed_qwen3_06b cat4: d=0: F=0.0198 (meas 0.0198, x1.0), TPR=0.1869, d=1: F=0.1592 (meas 0.1593, x8.0343), TPR=0.6790, d=2: F=0.5082 (meas 0.5088, x25.6406), TPR=0.8877
- neural_closed_qwen3_06b cat6: d=0: F=0.0019 (meas 0.0018, x1.0), TPR=0.0285, d=1: F=0.0264 (meas 0.0263, x13.7852), TPR=0.1900, d=2: F=0.1338 (meas 0.1344, x69.8123), TPR=0.5056
- neural_closed_qwen3_06b core6: d=0: F=0.0011 (meas 0.0010, x1.0), TPR=0.0025, d=1: F=0.0161 (meas 0.0160, x14.8726), TPR=0.1165, d=2: F=0.1097 (meas 0.1095, x101.4835), TPR=0.4256
- neural_closed_qwen3_06b robust7: d=0: F=0.0006 (meas 0.0006, x1.0), TPR=0.0015, d=1: F=0.0057 (meas 0.0054, x9.4841), TPR=0.0433, d=2: F=0.0461 (meas 0.0459, x77.0862), TPR=0.2373
- neural_closed_qwen3_06b full9: d=0: F=0.0000 (meas 0.0000, x1.0), TPR=0.0000, d=1: F=0.0006 (meas 0.0006, x141.375), TPR=0.0031, d=2: F=0.0050 (meas 0.0051, x1208.125), TPR=0.0315
- wikipedia_realdoc_x1 cat4: d=0: F=0.2174 (meas 0.2155, x1.0), TPR=0.5484, d=1: F=0.6611 (meas 0.6588, x3.0403), TPR=0.8972, d=2: F=0.9408 (meas 0.9406, x4.3268), TPR=0.9905
- wikipedia_realdoc_x1 cat6: d=0: F=0.1761 (meas 0.1746, x1.0), TPR=0.4780, d=1: F=0.5584 (meas 0.5555, x3.1705), TPR=0.8355, d=2: F=0.8646 (meas 0.8645, x4.9089), TPR=0.9728
- wikipedia_realdoc_x1 core6: d=0: F=0.0006 (meas 0.0004, x1.0), TPR=0.0288, d=1: F=0.0347 (meas 0.0342, x62.4689), TPR=0.2679, d=2: F=0.2683 (meas 0.2657, x483.4874), TPR=0.6897
- wikipedia_realdoc_x1 robust7: d=0: F=0.0006 (meas 0.0004, x1.0), TPR=0.0288, d=1: F=0.0346 (meas 0.0342, x62.4011), TPR=0.2677, d=2: F=0.2675 (meas 0.2649, x481.9939), TPR=0.6885
- wikipedia_realdoc_x1 full9: d=0: F=0.0002 (meas 0.0001, x1.0), TPR=0.0103, d=1: F=0.0061 (meas 0.0058, x40.0937), TPR=0.0827, d=2: F=0.0409 (meas 0.0405, x270.4654), TPR=0.2982

## 2. Channel distortion side T_d (four corpora)

### template_lexicon

| Contract | m | r_f | d=0 (T_0, F_0) | d=1 (T_1, F_1, inflation) | d=2 (T_2, F_2, inflation) |
|---|---:|---|---|---|---|
| cat4 | 4 | [0.995, 0.9758, 0.9712, 0.9727] | 0.9179, 0.0212 (x1.0) | 0.9969, 0.1642 (x7.7291) | 1.0000, 0.5135 (x24.1733) |
| cat6 | 6 | [0.995, 0.9758, 0.9712, 0.9727, 0.8629, 0.8531] | 0.6783, 0.0030 (x1.0) | 0.9565, 0.0279 (x9.3111) | 0.9960, 0.1386 (x46.3008) |
| core6 | 6 | [0.995, 0.9758, 0.9712, 0.9727, 0.8717, 0.9221] | 0.7400, 0.0050 (x1.0) | 0.9708, 0.0476 (x9.487) | 0.9977, 0.2198 (x43.7744) |
| robust7 | 7 | [0.9221, 0.8717, 0.995, 0.9758, 0.9712, 0.8629, 0.9727] | 0.6358, 0.0021 (x1.0) | 0.9415, 0.0191 (x9.1948) | 0.9944, 0.1046 (x50.3956) |
| full9 | 9 | [0.9221, 0.8265, 0.8717, 0.995, 0.9758, 0.9712, 0.8629, 0.9727, 0.8531] | 0.4554, 0.0007 (x1.0) | 0.8392, 0.0028 (x4.1956) | 0.9648, 0.0163 (x24.3585) |
### open_domain_x1

| Contract | m | r_f | d=0 (T_0, F_0) | d=1 (T_1, F_1, inflation) | d=2 (T_2, F_2, inflation) |
|---|---:|---|---|---|---|
| cat4 | 4 | [0.8931, 0.9917, 0.8514, 0.9819] | 0.7458, 0.0157 (x1.0) | 0.9722, 0.1252 (x7.9904) | 1.0000, 0.4427 (x28.2518) |
| cat6 | 6 | [0.8931, 0.9917, 0.8514, 0.9819, 0.9722, 0.8806] | 0.6208, 0.0075 (x1.0) | 0.9514, 0.0390 (x5.1911) | 0.9986, 0.1457 (x19.4006) |
| core6 | 6 | [0.8931, 0.9917, 0.8514, 0.9819, 0.6889, 0.6736] | 0.3750, 0.0031 (x1.0) | 0.7597, 0.0068 (x2.1852) | 0.9500, 0.0237 (x7.5926) |
| robust7 | 7 | [0.6736, 0.6889, 0.8931, 0.9917, 0.8514, 0.9722, 0.9819] | 0.3639, 0.0030 (x1.0) | 0.7486, 0.0065 (x2.1336) | 0.9458, 0.0159 (x5.2595) |
| full9 | 9 | [0.6736, 0.6417, 0.6889, 0.8931, 0.9917, 0.8514, 0.9722, 0.9819, 0.8806] | 0.2389, 0.0020 (x1.0) | 0.5667, 0.0047 (x2.3721) | 0.8167, 0.0070 (x3.5058) |
### wikipedia_x1

| Contract | m | r_f | d=0 (T_0, F_0) | d=1 (T_1, F_1, inflation) | d=2 (T_2, F_2, inflation) |
|---|---:|---|---|---|---|
| cat4 | 4 | [0.9302, 0.7903, 0.7548, 0.9595] | 0.5484, 0.2174 (x1.0) | 0.8972, 0.6611 (x3.0403) | 0.9905, 0.9408 (x4.3268) |
| cat6 | 6 | [0.9302, 0.7903, 0.7548, 0.9595, 0.9962, 0.8498] | 0.4780, 0.1761 (x1.0) | 0.8355, 0.5584 (x3.1705) | 0.9728, 0.8646 (x4.9089) |
| core6 | 6 | [0.9302, 0.7903, 0.7548, 0.9595, 0.1185, 0.3532] | 0.0288, 0.0006 (x1.0) | 0.2679, 0.0347 (x62.4689) | 0.6897, 0.2683 (x483.4874) |
| robust7 | 7 | [0.3532, 0.1185, 0.9302, 0.7903, 0.7548, 0.9962, 0.9595] | 0.0288, 0.0006 (x1.0) | 0.2677, 0.0346 (x62.4011) | 0.6885, 0.2675 (x481.9939) |
| full9 | 9 | [0.3532, 0.1665, 0.1185, 0.9302, 0.7903, 0.7548, 0.9962, 0.9595, 0.8498] | 0.0103, 0.0002 (x1.0) | 0.0827, 0.0061 (x40.0937) | 0.2982, 0.0409 (x270.4654) |
### neural_qwen3_06b

| Contract | m | r_f | d=0 (T_0, F_0) | d=1 (T_1, F_1, inflation) | d=2 (T_2, F_2, inflation) |
|---|---:|---|---|---|---|
| cat4 | 4 | [0.7154, 0.8246, 0.8452, 0.3431] | 0.1869, 0.0198 (x1.0) | 0.6790, 0.1592 (x8.0343) | 0.8877, 0.5082 (x25.6406) |
| cat6 | 6 | [0.7154, 0.8246, 0.8452, 0.3431, 0.3908, 0.3415] | 0.0285, 0.0019 (x1.0) | 0.1900, 0.0264 (x13.7852) | 0.5056, 0.1338 (x69.8123) |
| core6 | 6 | [0.7154, 0.8246, 0.8452, 0.3431, 0.5587, 0.0369] | 0.0025, 0.0011 (x1.0) | 0.1165, 0.0161 (x14.8726) | 0.4256, 0.1097 (x101.4835) |
| robust7 | 7 | [0.0369, 0.5587, 0.7154, 0.8246, 0.8452, 0.3908, 0.3431] | 0.0015, 0.0006 (x1.0) | 0.0433, 0.0057 (x9.4841) | 0.2373, 0.0461 (x77.0862) |
| full9 | 9 | [0.0369, 0.1302, 0.5587, 0.7154, 0.8246, 0.8452, 0.3908, 0.3431, 0.3415] | 0.0000, 0.0000 (x1.0) | 0.0031, 0.0006 (x141.375) | 0.0315, 0.0050 (x1208.125) |

## 3. Proposition 9: repetition and the diversity condition

- model: uniform 192-value contract space, n=16, threshold t=8, exact occupancy; E[D]=15.3899, qbar=0.080156

Distinct-rule null by query diversity d (t=8):

| d | null (avg over D) | null at qbar | zero if d<t |
|---:|---:|---:|:---:|
| 1 | 0.000e+00 | 0.000e+00 | True |
| 2 | 0.000e+00 | 0.000e+00 | True |
| 3 | 0.000e+00 | 0.000e+00 | True |
| 4 | 0.000e+00 | 0.000e+00 | True |
| 5 | 0.000e+00 | 0.000e+00 | True |
| 6 | 0.000e+00 | 0.000e+00 | True |
| 7 | 0.000e+00 | 0.000e+00 | True |
| 8 | 1.806e-09 | 1.704e-09 | False |
| 9 | 1.507e-08 | 1.424e-08 | False |
| 10 | 6.993e-08 | 6.615e-08 | False |
| 11 | 2.379e-07 | 2.253e-07 | False |
| 12 | 6.622e-07 | 6.279e-07 | False |
| 13 | 1.598e-06 | 1.517e-06 | False |
| 14 | 3.460e-06 | 3.288e-06 | False |
| 15 | 6.881e-06 | 6.546e-06 | False |
| 16 | 1.278e-05 | 1.217e-05 | False |

Sentence vs distinct rule by repetition s (block model):

| s | blocks d | sentence-rule null | distinct-rule null |
|---:|---:|---:|---:|
| 1 | 16 | 1.2775e-05 | 1.2775e-05 |
| 2 | 8 | 2.2442e-03 | 1.8055e-09 |
| 4 | 4 | 3.4617e-02 | 0.0000e+00 |
| 8 | 2 | 1.5387e-01 | 0.0000e+00 |
| 16 | 1 | 8.0156e-02 | 0.0000e+00 |

Diversity condition (minimal informative diversity d_min at budget alpha):

- alpha=1e-03: d_min=3 (null 0.0005185)
- alpha=1e-05: d_min=5 (null 3.382e-06)
- alpha=1e-09: d_min=9 (null 1.469e-10)
- alpha=1e-11: d_min=11 (null 9.772e-13)

Minimal safe threshold t_min(d, alpha):

- d=8: {'1e-03': 5, '1e-05': 6, '1e-09': None, '1e-11': None}
- d=9: {'1e-03': 5, '1e-05': 7, '1e-09': 9, '1e-11': None}
- d=10: {'1e-03': 5, '1e-05': 7, '1e-09': 10, '1e-11': None}
- d=11: {'1e-03': 6, '1e-05': 7, '1e-09': 10, '1e-11': 11}
- d=12: {'1e-03': 6, '1e-05': 8, '1e-09': 10, '1e-11': 12}
- d=13: {'1e-03': 6, '1e-05': 8, '1e-09': 11, '1e-11': 12}
- d=14: {'1e-03': 6, '1e-05': 8, '1e-09': 11, '1e-11': 12}
- d=15: {'1e-03': 6, '1e-05': 8, '1e-09': 11, '1e-11': 13}
- d=16: {'1e-03': 7, '1e-05': 9, '1e-09': 12, '1e-11': 13}

Empirical diversity:

- template gold: {'cat4': {'mean_distinct_per_doc': 13.72, 'min': 11, 'max': 16, 'docs_with_d_lt_8': 0, 'n_docs': 50}, 'core6': {'mean_distinct_per_doc': 15.28, 'min': 13, 'max': 16, 'docs_with_d_lt_8': 0, 'n_docs': 50}, 'closed5': {'mean_distinct_per_doc': 15.18, 'min': 13, 'max': 16, 'docs_with_d_lt_8': 0, 'n_docs': 50}, 'exhaustive6': {'mean_distinct_per_doc': 15.84, 'min': 15, 'max': 16, 'docs_with_d_lt_8': 0, 'n_docs': 50}}
- wikipedia clean gold: {'cat4': {'mean_distinct_per_doc': 4.425, 'min': 1, 'max': 8, 'docs_with_d_lt_5': 62, 'n_docs': 120}, 'cat6': {'mean_distinct_per_doc': 4.933, 'min': 1, 'max': 9, 'docs_with_d_lt_5': 51, 'n_docs': 120}, 'core6': {'mean_distinct_per_doc': 9.6, 'min': 6, 'max': 10, 'docs_with_d_lt_5': 0, 'n_docs': 120}, 'closed5': {'mean_distinct_per_doc': 4.925, 'min': 1, 'max': 9, 'docs_with_d_lt_5': 51, 'n_docs': 120}}
- committed Wikipedia cat4 check: {'standard_doc_attr': 0.748377, 'distinct_doc_attr': 0.116883, 'mechanism': 'translated cat4 records collapse to d < t=5 distinct values (distinct rule then cannot attribute)'}

## 4. Corollary (exactness is load-bearing) vs the committed soft frontier

- cells: 30; usable cells: 0; F_0<=F_d every cell: True
- d values meeting 1% sentence FPR budget: [{'arm': 'neural_closed_qwen3_06b', 'contract': 'cat4', 'd_values_with_F_le_1pct': [], 'n_d_values': 3}, {'arm': 'neural_closed_qwen3_06b', 'contract': 'cat6', 'd_values_with_F_le_1pct': [0], 'n_d_values': 3}, {'arm': 'neural_closed_qwen3_06b', 'contract': 'core6', 'd_values_with_F_le_1pct': [0], 'n_d_values': 3}, {'arm': 'neural_closed_qwen3_06b', 'contract': 'robust7', 'd_values_with_F_le_1pct': [0, 1], 'n_d_values': 3}, {'arm': 'neural_closed_qwen3_06b', 'contract': 'full9', 'd_values_with_F_le_1pct': [0, 1, 2], 'n_d_values': 3}, {'arm': 'wikipedia_realdoc_x1', 'contract': 'cat4', 'd_values_with_F_le_1pct': [], 'n_d_values': 3}, {'arm': 'wikipedia_realdoc_x1', 'contract': 'cat6', 'd_values_with_F_le_1pct': [], 'n_d_values': 3}, {'arm': 'wikipedia_realdoc_x1', 'contract': 'core6', 'd_values_with_F_le_1pct': [0], 'n_d_values': 3}, {'arm': 'wikipedia_realdoc_x1', 'contract': 'robust7', 'd_values_with_F_le_1pct': [0], 'n_d_values': 3}, {'arm': 'wikipedia_realdoc_x1', 'contract': 'full9', 'd_values_with_F_le_1pct': [0, 1], 'n_d_values': 3}]
- lexicon edited-tamper soft false accepts: {'cat4': {'k=4': {'false_accept_in_contract_edit': 0.005417, 'kn': [13, 2400]}, 'k=3': {'false_accept_in_contract_edit': 0.940417, 'kn': [2257, 2400]}, 'k=2': {'false_accept_in_contract_edit': 0.999583, 'kn': [2399, 2400]}}, 'cat6': {'k=6': {'false_accept_in_contract_edit': 0.021111, 'kn': [76, 3600]}, 'k=5': {'false_accept_in_contract_edit': 0.733056, 'kn': [2639, 3600]}, 'k=4': {'false_accept_in_contract_edit': 0.968889, 'kn': [3488, 3600]}}, 'core6': {'k=6': {'false_accept_in_contract_edit': 0.002333, 'kn': [7, 3000]}, 'k=5': {'false_accept_in_contract_edit': 0.769667, 'kn': [2309, 3000]}, 'k=4': {'false_accept_in_contract_edit': 0.979667, 'kn': [2939, 3000]}}, 'robust7': {'k=7': {'false_accept_in_contract_edit': 0.0075, 'kn': [27, 3600]}, 'k=6': {'false_accept_in_contract_edit': 0.674167, 'kn': [2427, 3600]}, 'k=5': {'false_accept_in_contract_edit': 0.955278, 'kn': [3439, 3600]}}, 'full9': {'k=9': {'false_accept_in_contract_edit': 0.009375, 'kn': [45, 4800]}, 'k=8': {'false_accept_in_contract_edit': 0.508958, 'kn': [2443, 4800]}, 'k=7': {'false_accept_in_contract_edit': 0.870208, 'kn': [4177, 4800]}}}
