# Truthprint ACL 2027 — loop 2027-01-02 iteration 8 protocol (written before running)

<!-- at-a-glance -->
> **What this page gives you:** the pre-stated plan for iteration 8 — selection-freedom diagnostics for the 511-subset search, a closed-class-only contract search, out-of-draw W4 application, a four-corpus failure-mechanism decomposition, and exact numerical verification of the propositions and lemmas.

## At a glance

| Item | Value | Source |
|---|---|---|
| Baseline | `main` @ `a8bd519` (2027-01-02, 97 pp., 368 tests, 64/64 claim audit) | intro |
| Scope | offline only; committed extractions, no model call, no new data | Design |
| Data | `realmt_b2` (50×16×6), `w4_kaggle_gpu` (same, second draw), `realdoc_2b` (120×10×6), `open_domain` (12×10×6), `neural_closed_qwen3_06b` (4,800), `edited_tamper` (4,800), 800-fact generator sample (seed 7) | Design |
| New analyses | 3 scripts: selection freedom, failure decomposition, theory checks | Design |
| New tooling | claim audit extended from 64 to new claims | Verification |
| Random seeds | `20270103` (permutation nulls, split-half), `7` (generator sample, reused) | Design |

## Questions fixed before execution

1. **Selection-freedom diagnostics on the 511-subset search.**
   (a) Lattice census: how many of the 511×5 = 2,555 contract–threshold pairs pass the
   paper's two admissibility tests; how many distinct hit patterns they produce on the
   300 document–condition units; what the effective rank (participation ratio of the
   hit-matrix spectrum) of the admissible candidate family is; how many candidates tie
   at 300/300 in-sample and what their Jaccard similarity to the selected contract is.
   (b) Two permutation nulls (200 draws, seed 20270103): Null A pairs each query
   document with a random derangement of the gold documents within each condition
   (wrong-document correspondence; strict rule, relaxed doc-null-only rule, and a
   hindsight oracle over all admissible candidates on the same 300 units); Null B
   reshuffles the 800 condition sentences across the 50 documents without replacement
   (preserves per-condition sentence marginals, destroys document-level alignment).
   (c) 50/50 split-half: 500 random 25/25 document splits (select on 25 documents,
   score the other 25: 150 held-out units), selection frequencies and optimism.
   (d) Rule-hyperparameter sensitivity: budget 0.5–2.0 bits × analytic document-null
   bound 1e-3–1e-12 (24 combinations); threshold-grid sensitivity (6–10, 5–10, 6–12,
   7–11, single 6/16, 8/16, 10/16).
   (e) Closed-class-only search: the same exhaustive rule over the 63 subsets of the
   six closed-class fields {polarity, quantity, time_dir, modality, attribution,
   causation}; report held-out attribution and the selected contract's honest costs
   (vocabulary holdout, in-contract edit false accept, id-free template false pairs).
   (f) Out-of-draw validation on W4: apply the primary-selected six-field contract to
   W4; re-run the exhaustive rule on W4 and transfer the W4-selected contract back to
   the primary draw. Same generator; not a new domain.
2. **Failure-mechanism decomposition across four corpora** (template, Wikipedia,
   open domain, Qwen3-0.6B neural frontend). Per-field and per-field-class recovery
   (closed-categorical / modal-relational / open-lexical), abstention vs misread;
   field rescue (replace one field's prediction with gold; marginal sentence-TPR and
   document-attribution gain); extraction-vs-collision bottleneck (observed id-addressed
   document attribution vs the i.i.d. binomial ceiling from measured sentence TPR, and
   measured id-free wrong-document pair rates); Wikipedia anatomy: the 7 query units
   behind the 40 core6 false pairs, repetition bins, sentence-length and document-length
   bins. Every key number is verified against committed result JSONs.
3. **Numerical verification of Propositions 1–5, 7 and Lemmas 1–3.** Floor bound
   max(2^-tau, f) ≤ a(tau) ≤ 2 max and crossover on all named contracts × tau grid;
   complete-record sentence-FPR check (read share × f_C vs measured); finite-n=16
   majority crossing s* and L*; field-product vs measured sentence TPR; binomial
   majority prediction vs document attribution; exact occupancy enumeration of the
   distinct-rule and sentence rule vs the intermediate and upper bounds (tightness);
   monotonicity B_d ≤ B_n; Prop 1 committed threshold inversion; Prop 5 monotonicity;
   assumption counterexamples (skew, repetition, tag truncation).
4. **Anonymous artifact test hygiene.** The two artifact tests that failed on the
   unshipped `paper/main.tex` (`test_r30_semantic_preservation`) and on a scrubbed
   packet README (`test_public_data` checksum) are fixed without weakening either
   check; artifact pytest must be fully green.
5. **Paper.** Body stays within 8 pages (Conclusion on p.8; Limitations top of p.9),
   abstract ≤ 200 words, 0 Overfull/undefined/`??`/anonymity leaks. New results go to
   App. Z.1 (selection freedom) and a new subsection App. Z.15 (failure decomposition
   and theory checks); one short body sentence in Sec. 8.4; no new numbered tables
   (Tables 1–97 unchanged).

Reporting: every new result is post hoc and exploratory on the same committed data; the
primary 298/300 and exhaustive 300/300 results are unchanged; no result is added to
Limitations.
