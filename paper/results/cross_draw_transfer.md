# Symmetric cross-draw transfer of the frozen nested selection rule

Offline, deterministic re-scoring (`code/scripts/eval_cross_draw_transfer.py`); no model, no network.
Two committed 50-document draws from the same synthetic template generator:
primary `paper/results/realmt_b2` and second draw `paper/results/w4_kaggle_gpu`.
The rule is the nested selection rule committed 2026-12-24 (same lattice, admissibility,
objective and tie-breaks as `eval_holdout_generalization.py` / `eval_w4_frozen_rule.py`).

## 2x2 table: rule selected on one draw, scored on its own and on the other draw

| Selected on | Rule | Own draw | Other draw |
|---|---|---|---|
| primary (`realmt_b2`) | cat4 at 8/16 | **300/300 = 1.0** | W4: **298/300 = 0.993333** (rt 50/50, ko 50/50, hi 50/50, zh 50/50, ar 48/50, de 50/50) |
| W4 (`w4_kaggle_gpu`) | cat6 at 7/16 | **300/300 = 1.0** | primary: **280/300 = 0.933333** (rt 43/50, ko 47/50, hi 50/50, zh 41/50, ar 50/50, de 49/50) |

## Reverse direction (new): W4 selection (cat6 at 7/16) applied to the primary draw

- W4 selection: cat6 at 7/16 (L_max = 0.551099 bits, H2 = 8.139236 bits, doc-null bound = 3.83e-15)
- Primary document attribution: **280/300 = 0.933333** (rt 43/50, ko 47/50, hi 50/50, zh 41/50, ar 50/50, de 49/50)
- Primary sentence TPR of cat6: rt 0.55625, ko 0.61, hi 0.8775, zh 0.5075, ar 0.75875, de 0.76

## Forward direction (already committed; re-derived here)

- Primary selection: cat4 at 8/16 (L_max = 0.388828 bits, H2 = 5.481364 bits, doc-null bound = 4.45e-10)
- W4 document attribution: **298/300 = 0.993333** (rt 50/50, ko 50/50, hi 50/50, zh 50/50, ar 48/50, de 50/50)

## Verification

- `primary_own_vs_holdout_generalization_in_sample`: recomputed 1.0 vs. committed 1.0 (abs diff 0.0).
- `forward_W4_vs_w4_frozen_rule`: recomputed 0.993333 vs. committed 0.993333 (abs diff 0.0).
- `W4_own_vs_w4_frozen_rule_selection_on_w4`: recomputed 1.0 vs. committed 1.0 (abs diff 0.0).
- `reverse_primary_vs_holdout_generalization_in_sample`: recomputed 0.933333 vs. committed 0.933333 (abs diff 0.0).

## Interpretation limits

- Both draws come from the **same** synthetic template generator (same 4x4 entity inventory,
  one predicate, same frozen lexicon): this is not a new domain and not human-written text.
- The contract selected is not stable across the two draws (cat4 at 8/16 on the primary draw,
  cat6 at 7/16 on W4); attribution of a closed-categorical contract is stable (0.933--1.000 in
  both directions). The reverse direction is lower (0.933; zh 41/50, ko 47/50, rt 43/50): it
  carries the six-field cat6 contract, whose sentence TPR on the primary draw is 0.508--0.878
  (mean 0.678) against 0.764--0.988 (mean 0.918) for cat4; the forward direction (0.993) is
  the frozen cat4 rule.
- The corpus (2026-11-02) and the W4 run (2026-12-19) both predate the rule commit (2026-12-24):
  a frozen-rule transfer check, not a pre-registered evaluation.
