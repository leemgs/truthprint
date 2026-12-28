# Cluster-bootstrap re-tests and independent-document re-check (W6/W8)

50 documents x 16 sentences x 6 conditions; 2000 resamples; document-cluster bootstrap resamples the 50 documents (sentences within a document are not independent).

## Document attribution (8/16), document-cluster bootstrap 95% CI

| contract | pooled | per condition |
|---|---|---|
| cat4 | 1.0000 [1.0000, 1.0000] | rt 1.000 [1.000,1.000]; ko 1.000 [1.000,1.000]; hi 1.000 [1.000,1.000]; zh 1.000 [1.000,1.000]; ar 1.000 [1.000,1.000]; de 1.000 [1.000,1.000] |
| cat6 | 0.8867 [0.8467, 0.9233] | rt 0.760 [0.640,0.880]; ko 0.900 [0.800,0.980]; hi 1.000 [1.000,1.000]; zh 0.680 [0.540,0.800]; ar 1.000 [1.000,1.000]; de 0.980 [0.940,1.000] |
| core6 | 0.9600 [0.9367, 0.9800] | rt 0.980 [0.940,1.000]; ko 0.940 [0.860,1.000]; hi 1.000 [1.000,1.000]; zh 0.940 [0.860,1.000]; ar 0.900 [0.820,0.980]; de 1.000 [1.000,1.000] |
| robust7 | 0.8467 [0.8000, 0.8900] | rt 0.820 [0.700,0.920]; ko 0.700 [0.560,0.820]; hi 1.000 [1.000,1.000]; zh 0.720 [0.600,0.840]; ar 0.900 [0.820,0.980]; de 0.940 [0.860,1.000] |
| full9 | 0.4300 [0.3900, 0.4700] | rt 0.280 [0.160,0.420]; ko 0.320 [0.200,0.460]; hi 0.940 [0.860,1.000]; zh 0.080 [0.020,0.160]; ar 0.020 [0.000,0.060]; de 0.940 [0.860,1.000] |

## Sentence TPR: document-cluster vs i.i.d. bootstrap

| contract | TPR | Wilson | cluster bootstrap | i.i.d. bootstrap | design effect (var ratio) |
|---|---:|---|---|---|---:|
| cat4 | 0.917917 | [0.917917, 0.909813, 0.925352] | [0.917917, 0.911458, 0.925] | [0.917917, 0.910208, 0.925625] | 0.771553 |
| cat6 | 0.678333 | [0.678333, 0.664981, 0.691401] | [0.678333, 0.65875, 0.696875] | [0.678333, 0.664792, 0.691667] | 2.012439 |
| core6 | 0.74 | [0.74, 0.727403, 0.752213] | [0.74, 0.722708, 0.758125] | [0.74, 0.728333, 0.751667] | 2.303802 |
| robust7 | 0.635833 | [0.635833, 0.622117, 0.649333] | [0.635833, 0.617292, 0.653333] | [0.635833, 0.622292, 0.648958] | 1.826745 |
| full9 | 0.455417 | [0.455417, 0.441369, 0.469535] | [0.455417, 0.436875, 0.474167] | [0.455417, 0.44125, 0.468958] | 1.811428 |

## Paired contrasts (paired by document)

| contrast | doc-attribution delta | sentence-TPR delta |
|---|---|---|
| cat4_minus_core6 | [0.04, 0.016667, 0.066667] | [0.177917, 0.161458, 0.194167] |
| core6_minus_robust7 | [0.113333, 0.07, 0.156667] | [0.104167, 0.09, 0.11875] |
| core6_minus_full9 | [0.53, 0.49, 0.57] | [0.284583, 0.268125, 0.302917] |
| cat4_minus_full9 | [0.57, 0.53, 0.606667] | [0.4625, 0.443958, 0.481667] |

## Independent-document re-check of the typed digest at 1% null FPR

- 50 real documents per condition, no sentence reuse; 300 independent null documents (doc d vs doc d+1 registration)
- pooled threshold 0.0625; pooled TPR 1.0 (300/300), Wilson [1.0, 0.987357, 1.0]; null FP 0/300
- null score histogram: {'0.0': 273, '0.0625': 27}; share at one match 0.09 (expected from the floor 1-(1-f)^16 = 0.079295)

| condition | TPR | null FP | committed threshold | TPR at committed | null FP at committed | mean pos | mean null |
|---|---:|---|---:|---:|---|---:|---:|
| rt | 1.0 | 0/50 | 0.0625 | 1.0 | 0/50 | 0.72 | 0.005 |
| ko | 1.0 | 0/50 | 0.0625 | 1.0 | 0/50 | 0.68375 | 0.005 |
| hi | 1.0 | 0/50 | 0.0625 | 1.0 | 0/50 | 0.90125 | 0.00625 |
| zh | 1.0 | 0/50 | 0.0625 | 1.0 | 0/50 | 0.66625 | 0.00625 |
| ar | 1.0 | 0/50 | 0.0938 | 1.0 | 0/50 | 0.61875 | 0.005 |
| de | 1.0 | 0/50 | 0.0625 | 1.0 | 0/50 | 0.85 | 0.00625 |
