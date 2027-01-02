# Truthprint ACL 2027 — loop 2027-01-01 iteration 5: protocol (written before the edit round)

<!-- at-a-glance -->
> **What this page gives you:** the two kinds of work fixed in advance for iteration 5 — (A) one symmetric cross-draw diagnostic with its decision rules, and (B) wording-only clarity edits bounded by the 8-page rule.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Baseline | `main` @ `9173464` · Soundness 3.0 · Excitement 2.5 · Overall 2.5 | intro |
| Round type | targeted $0 round — no new model call, data, annotation, figure or table | intro |
| Work packages | 2 (A diagnostic · B clarity edits) | A, B |
| Rule lattice | 5 contracts × thresholds 6/16..10/16 | A |
| Admissibility | `L_max <= 1` bit on dev and document-null bound <= 1e-9 per pair | A |
| Editing constraints | 4 (page-8 rule · abstract ≤ 200 words · line-neutral · wording only) | B |
| Planned edits | 4 (abstract clause · nonce at Eq. 2 · Conclusion sentence · App. Z.1 paragraph) | B |

```mermaid
flowchart TD
    subgraph A["A - offline diagnostic"]
        A1["W4 selection cat6 at 7/16"] --> A2["apply unchanged<br/>to primary draw"]
        A2 --> A3["report both cells in 2x2<br/>whatever they are"]
        A3 --> A4{"reverse cell low?"}
        A4 -- yes --> A5["report as is, limit wording"]
        A4 -- no --> A6["report as frozen-rule transfer<br/>same generator only"]
    end
    subgraph B["B - clarity edits pp. 1-8"]
        B1["edit wording"] --> B2["rebuild"]
        B2 --> B3{"Conclusion still ends p.8<br/>abstract <= 200 words?"}
        B3 -- no --> B4["revert variant"]
        B3 -- yes --> B5["keep edit"]
    end
```

---

Baseline: `main` @ `9173464` (Round 2 final; strict audit of `8b92691` and the
re-review of `9173464`: Soundness 3.0, Excitement 2.5, Overall 2.5 (Findings
borderline), Confidence 4, Reproducibility 4.0; weaknesses W1–W7 / W8 closed).
Guideline: `prompt-ACL2027-review-20261224-v2`.

Round 5 is a **targeted $0 round** on clarity / narrative / remaining offline
checks. No new model call, no new data, no new human annotation, no new
figure or table. Two kinds of work were fixed in advance:

## A. One honest offline diagnostic on committed draws (no model, no new data)

Question: the committed cross-draw check is **one-directional**. The nested
rule selected on the primary draw (`cat4` at 8/16) was applied unchanged to the
second draw (W4, same template generator): 298/300 = 0.993. The symmetric cell
is missing: what does the rule selected on the W4 draw (`cat6` at 7/16) give
when applied unchanged to the primary draw?

- Inputs: committed `paper/results/realmt_b2` (primary, 50 docs x 16 sentences
  x 6 conditions) and `paper/results/w4_kaggle_gpu` (second draw), both
  re-extracted with the frozen six-language Stage-2 lexicon through the
  functions of `eval_holdout_generalization.py`.
- Rule (unchanged, committed 2026-12-24): lattice 5 contracts x thresholds
  6/16..10/16; admissible iff `L_max <= 1` bit on dev and the analytic
  id-addressed document-null bound <= 1e-9 per pair; objective maximum mean
  development document attribution; tie-break higher H2, then stricter
  threshold.
- Decision rules for what the result may be used for:
  - report both cells (own draw / other draw) in a 2x2 table, whatever they are;
  - the reverse cell must be recomputable and equal the committed in-sample
    lattice (`holdout_generalization.json` in_sample cat6 at 7/16);
  - no interpretation beyond "frozen-rule transfer between two draws of the
    same generator": both draws predate the rule and are not a new domain;
  - if the reverse cell is low, it is reported as is (it weakens "what
    transfers" wording; the wording is then limited to what the data show).

## B. Clarity edits on pages 1–8, bounded by the 8-page rule

Constraints fixed before editing:

1. Conclusion must end on p.8 and Limitations must start p.9 with **no new
   result inside Limitations** (Limitations text unchanged).
2. The abstract must stay <= 200 rendered words (`check_submission.py`) and
   must keep every phrase pinned by the test suite.
3. The body may not grow past the page-8 limit: edits were made line-neutral
   by trimming wording elsewhere in the same paragraph (the build was checked
   after each edit; a variant that spills is reverted, not accepted).
4. Edits allowed: re-wording only — no number, citation, claim scope or table
   is changed; all numbers in any new sentence must already exist in the
   committed results.

Planned edits (in priority order):

- Abstract: add the "why a typed predicate beats proximity detection" clause
  (edit rejection 0.998 vs similarity baselines 0.82–1.00, already in §8.7,
  §1.1 and the Conclusion), while keeping the pinned caveat strings; remove
  three ordinal markers ("First/Second/Third") and the redundant phrase
  "in contract space" to stay at the same line count.
- §5 (Eq. 2): define the nonce `n` at its first use (`n` was also used for
  sentence count in Proposition 4).
- Conclusion: one sentence stating what transfers across draws (the new
  symmetric diagnostic, App. Z.1), with the same line budget.
- Appendix Z.1 (+ mirror `appendix_moved/S6_lexical_audit.tex`): the symmetric
  cross-draw paragraph with the full 2x2 table and per-condition counts.
