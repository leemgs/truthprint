# W4 independent draw: frozen nested selection rule applied

Offline, deterministic re-scoring (`code/scripts/eval_w4_frozen_rule.py`); no model, no network.
W4 = `paper/results/w4_kaggle_gpu/` (50 documents x 16 sentences x 6 conditions, doc ids D0000--D0049),
an independent draw from the same synthetic template generator as the primary `realmt_b2` corpus.
The rule is the nested selection rule committed 2026-12-24 (lattice 5 contracts x thresholds 6/16..10/16;
admissible iff worst-condition loss L_max <= 1 bit and analytic id-addressed document-null bound <= 1e-9 per pair;
maximize mean development document attribution; tie-break higher H2, then stricter threshold).

## Selection on W4 (treating W4 as a fresh development corpus)

- Selected: **cat6 at 7/16** (H2 = 8.139236 bits, L_max = 0.551099 bits, doc-null bound = 3.83e-15)
- W4 document attribution of that rule: **300/300 = 1.0** (per condition: rt 1.0, ko 1.0, hi 1.0, zh 1.0, ar 1.0, de 1.0)

## Frozen primary rule applied unchanged to W4

- Primary selection (realmt_b2): cat4 at 8/16
- W4 document attribution: **298/300 = 0.993333** (per condition: rt 1.0, ko 1.0, hi 1.0, zh 1.0, ar 0.96, de 1.0)

## W4 contract statistics (frozen floors; sentence TPR per condition; doc attribution by threshold)

| Contract | TPR rt/ko/hi/zh/ar/de | L_max | doc 6/16 | 7/16 | 8/16 | 9/16 | 10/16 |
|---|---|---|---|---|---|---|---|
| cat4 | 0.965/0.945/0.9975/0.82/0.69625/0.99375 | 0.522323 | 1.0 | 1.0 | 0.993333 | 0.99 | 0.98 |
| cat6 | 0.775/0.8275/0.9925/0.68875/0.6825/0.83375 | 0.551099 | 1.0 | 1.0 | 0.986667 | 0.976667 | 0.92 |
| core6 | 0.79125/0.7475/0.955/0.615/0.54125/0.82625 | 0.885633 | 0.986667 | 0.973333 | 0.923333 | 0.88 | 0.8 |
| robust7 | 0.64/0.64/0.95375/0.53125/0.53625/0.6975 | 0.912537 | 0.973333 | 0.943333 | 0.876667 | 0.763333 | 0.63 |
| full9 | 0.52625/0.6175/0.78875/0.46125/0.2175/0.69375 | 2.200913 | 0.816667 | 0.766667 | 0.676667 | 0.573333 | 0.456667 |

## Verification

- Re-extraction reproduces `corpus_reconciliation.json` secondary_w4 at 8/16 for all 5 contracts: max abs diff = 0.0 (matches = True).

## Interpretation limits

- W4 is an independent draw of the **same** synthetic template generator (same 4x4 entity inventory,
  one predicate, same frozen lexicon): it is not a new domain and not human-written text.
- The W4 run (2026-12-19) predates the rule commit (2026-12-24) and the primary corpus (2026-11-02),
  so this is a forward application of a frozen rule, not a pre-registered evaluation.
- The contract selected shifts from cat4 (8/16) on the primary draw to cat6 (7/16) on W4;
  what is stable across the two draws is near-ceiling document attribution of a closed-categorical contract.
