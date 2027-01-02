# Truthprint ACL 2027 — loop 2027-01-02 iteration 7 protocol (written before running)

<!-- at-a-glance -->
> **What this page gives you:** the pre-stated plan for iteration 7 — exhaustive field-subset contract search, the distinct-contract null proposition, the Wikipedia document-cluster bootstrap, the selective-disclosure frontier, and the offline claim audit.

## At a glance

| Item | Value | Source |
|---|---|---|
| Baseline | `main` @ `63136f6` (2027-01-02, 96 pp., 359 tests) | intro |
| Scope | offline only; committed extractions, no model call, no new data | Design |
| Data | `paper/results/realmt_b2` (50 docs × 16 × 6), `edited_tamper` (4,800), `open_domain`, `realdoc_2b` (120 docs × 10 × 6), 800-fact generator sample (seed 7) | Design |
| New analyses | 4 (exhaustive search; distinct-contract proposition; Wikipedia cluster bootstrap; disclosure frontier) | Design |
| New tooling | `paper/tools/verify_claims.py` (claim-to-artifact audit), `Makefile verify` | Verification |
| Random seed | `20270102` (cluster bootstrap and random 10-fold partitions) | Design |

## Questions fixed before execution

1. **Exhaustive contract search (post hoc).** The nested-selection rule
   (`eval_holdout_generalization.py`) searches five named contracts
   {cat4, cat6, core6, robust7, full9} × thresholds {6/16..10/16}. Does widening the
   lattice to all 511 nonempty field subsets under the identical rule (same
   admissibility: dev L_max ≤ 1 bit and analytic id-addressed document-null bound
   ≤ 1e-9; same objective: maximise mean dev document attribution; same tie-breaks:
   higher plug-in H2, then stricter threshold) select a different contract? Report:
   the selection frequencies, held-out pooled document attribution with a
   50-document cluster bootstrap CI, leave-one-document-out and 200 random 10-fold
   partitions (seed 20270102), and two policy variants (subsets with / without the
   predicate). For the selected contract also report the honest costs: in-sample
   sentence TPR, re-translated single-field edit false accept on `edited_tamper`,
   vocabulary-held-out recovery (restricted lexicons A/B), and id-free template
   false pairs at 6/16 and 8/16. The named-contract restriction of the same code must
   reproduce the committed 298/300 and cat4×9+core6×1.
2. **Distinct-contract rule bound.** Write the proposition behind the
   distinct-value rule in the block model of Table `tab:blocknull` (query = d blocks
   of s repeated independent draws; ledger distinct mass q_D): the sentence rule
   attributes iff sK ≥ t, the distinct-value rule only if K ≥ t, so its null is at
   most P[Bin(d,q_D) ≥ t] ≤ B_16(q_D), zero for d < t. Check the numeric values at
   s=2 and the subset relation of committed false pairs.
3. **Wikipedia cluster bootstrap.** The 73,304 wrong-document pairs share 616
   present document×condition units. Resample those units (2,000 draws, seed
   20270102) for the standard and distinct-value rules of all five contracts;
   standard-rule counts must match the committed JSONs exactly.
4. **Selective-disclosure frontier.** On the 800-fact generator sample (seed 7),
   compute the bias-corrected floor f_S for all 511 nonempty subsets S, verify
   monotonicity f_S ≥ f_T for S ⊂ T, and list the best k-field projection for
   k=1..9 (quantifies Proposition 5).
5. **Offline claim audit.** One script (`paper/tools/verify_claims.py`) that checks
   the headline numbers in the ACL source against the committed JSONs (and derived
   relations where cheap); exit non-zero on any mismatch. `make verify` regenerates
   `paper/results/claim_audit_20270102.json`.

Reporting: every result is post hoc and exploratory on the same committed data; the
pre-registered 298/300 named-lattice result is unchanged; no result is added to
Limitations.
