# Natural-text operating points: id-free ledger envelope N_max and open-domain document clusters

## Natural-text id-free ledger envelope (120 Wikipedia documents x 10 sentences, >=5/10 rule)

| Convention | Contract | false pairs | p_pair | Wilson upper | N_max 1% (point / upper) | N_max 5% (point / upper) |
|---|---|---|---|---|---|---|
| primary_exclude | cat4 | 57306/73304 | 0.781758 | 0.784733 | 0 / 0 | 0 / 0 |
| primary_exclude | cat6 | 48733/73304 | 0.664807 | 0.668215 | 0 / 0 | 0 / 0 |
| primary_exclude | core6 | 40/73304 | 0.000546 | 0.000743 | 18 / 13 | 93 / 69 |
| primary_exclude | robust7 | 40/73304 | 0.000546 | 0.000743 | 18 / 13 | 93 / 69 |
| primary_exclude | full9 | 14/73304 | 0.000191 | 0.000321 | 52 / 31 | 268 / 159 |
| sensitivity_nomatch | cat4 | 57306/85680 | 0.668838 | 0.671981 | 0 / 0 | 0 / 0 |
| sensitivity_nomatch | cat6 | 48733/85680 | 0.568779 | 0.572092 | 0 / 0 | 0 / 0 |
| sensitivity_nomatch | core6 | 40/85680 | 0.000467 | 0.000636 | 21 / 15 | 109 / 80 |
| sensitivity_nomatch | robust7 | 40/85680 | 0.000467 | 0.000636 | 21 / 15 | 109 / 80 |
| sensitivity_nomatch | full9 | 14/85680 | 0.000163 | 0.000274 | 61 / 36 | 314 / 187 |

Template reference (16-sentence docs, >=8/16 rule, Table 63): cat4 measured N_max 0/0; core6 analytic 894 / 4,566.

## Open-domain document attribution over 12 document clusters (X1, four translated languages)

| Contract | units hits/n | 48-unit Wilson | 12-doc hits/n | 12-doc Wilson | cluster bootstrap 95% CI | per-language |
|---|---|---|---|---|---|---|
| cat4 | 48/48 = 1.0 | [1.0, 0.9259, 1.0] | 12/12 | [1.0, 0.757506, 1.0] | [1.0, 1.0] | t1_ko 12/12, t1_zh 12/12, t1_de 12/12, t1_ar 12/12 |
| cat6 | 43/48 = 0.895833 | [0.895833, 0.778326, 0.954678] | 11/12 | [0.916667, 0.64612, 0.985135] | [0.708333, 1.0] | t1_ko 10/12, t1_zh 11/12, t1_de 11/12, t1_ar 11/12 |
| core6 | 12/48 = 0.25 | [0.25, 0.149206, 0.387844] | 6/12 | [0.5, 0.253782, 0.746218] | [0.083333, 0.458333] | t1_ko 3/12, t1_zh 2/12, t1_de 3/12, t1_ar 4/12 |

Cluster bootstrap: 2,000 resamples of the 12 documents with replacement (seed 20261228); each resampled document contributes its 4 language units. It is degenerate at [1.0, 1.0] for cat4 because all 48 document-language units attribute. The 12-document Wilson lower bound (0.758) is the honest small-cluster uncertainty.
