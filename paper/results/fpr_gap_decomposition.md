# FPR gap decomposition: measured id-addressed sentence FPR vs f_C

Re-scored offline from `paper/results/realmt_b2` (single frozen Stage-2 parser, core6;
no model, no network, no new label).

| Quantity | Value |
|---|---:|
| translations | 4800 |
| unrelated-entry trials | 3,835,200 |
| accepts (hits) | 15,730 |
| measured sentence FPR [Wilson 95% CI] | 0.004101 [0.004038, 0.004166] |
| complete core6 records | 3731 (0.7773) |
| incomplete records (a field unread) | 1069 (0.2227) |
| hits from complete / incomplete records | 15730 / 0 |
| FPR given a complete record [Wilson 95% CI] | 0.005277 [0.005195, 0.005360] |
| released ledger plug-in collision mass c_hat | 0.00658750 |
| released ledger pairwise collision probability | 0.00534418 |
| nominal f_C (generator sample, App. Z.5) | 0.00515019 (95% CI [0.00470848, 0.00559189]) |
| measured / nominal f_C | 0.7964 |
| gap (nominal f_C - measured) | 0.0010487 (20.36% below f_C) |
| measured / released-ledger collision | 0.7675 (23.25% below) |
| FPR given complete / nominal f_C | 1.0246 |
| FPR given complete / released-ledger collision | 0.9874 |
| mixture prediction: complete_share x f_C | 0.0040032 |
| measured / mixture | 1.0246 |

## By condition

| Cond | translations | complete | incomplete | hits | sentence FPR | FPR given complete |
|---|---:|---:|---:|---:|---:|---:|
| ar | 800 | 633 | 167 | 2665 | 0.004169 | 0.005269 |
| de | 800 | 684 | 116 | 2925 | 0.004576 | 0.005352 |
| hi | 800 | 721 | 79 | 3075 | 0.004811 | 0.005338 |
| ko | 800 | 563 | 237 | 2326 | 0.003639 | 0.005171 |
| rt | 800 | 597 | 203 | 2466 | 0.003858 | 0.005170 |
| zh | 800 | 533 | 267 | 2273 | 0.003556 | 0.005337 |

## Missing-field combinations (incomplete records)

| Missing fields | Count |
|---|---:|
| predicate | 562 |
| agent | 321 |
| time_dir | 127 |
| predicate+agent | 48 |
| time_dir+predicate | 6 |
| time_dir+agent | 5 |
