# Truthprint ACL 2027 — loop 2027-01-01 iteration 4 protocol (written before running)

<!-- at-a-glance -->
> **What this page gives you:** the plan fixed before iteration 4 — the strict baseline audit with weaknesses W1–W8, and the three-arm design used to test fold-assignment sensitivity of the 298/300 nested estimate.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Baseline audit (main @ 8b92691) | Soundness 3.0 · Excitement 2.5 · Overall 2.5 · Confidence 4 · Reproducibility 4.0 | Baseline strict audit |
| Desk-reject issues in PDF text | ✅ none (8-page body, Limitations p.9, abstract 186 words) | Baseline strict audit |
| Weaknesses listed | 8 (W1–W8); W8 is this iteration's target | Baseline strict audit |
| Data | committed `realmt_b2`: 50 documents × 16 sentences × 6 conditions | Pre-registered analysis |
| Design arms | 3 (reference split · R = 200 random partitions · LODO) | Design |
| Random seed | `random.Random(20270101)` | Design |

| Weakness | Short form (from the audit) |
|---|---|
| W1 | headline 298/300 is post-hoc selection stability on one synthetic template |
| W2 | no usable id-free operating point on natural text |
| W3 | human evidence n=50 with ceiling preservation; A1 and Annotator C are LLMs |
| W4 | official SemStamp never run; official KGW misses its 0.80 clean bar |
| W5 | theory is definitional/accounting identities |
| W6 | mechanism is id-addressed; decision-equivalent to keyed canonical-record baseline |
| W7 | hosted-model snapshots / HF revisions unrecorded |
| W8 | nested 10-fold split is a single systematic assignment — **this iteration** |

```mermaid
flowchart TD
    D["Committed realmt_b2<br/>frozen lexicon, contracts, floors"] --> A1["1 - Reference systematic fold<br/>must reproduce 298/300"]
    D --> A2["2 - 200 random 10-fold partitions<br/>45 dev / 5 held-out each"]
    D --> A3["3 - LODO<br/>49 dev / 1 held-out, 50 folds"]
    A2 --> S["Report mean, SD, min, percentiles, max<br/>selection frequencies over 2,000 fits"]
    A3 --> L["Report selections and<br/>pooled attribution"]
```

---

## Baseline strict audit of main @ 8b92691 (guideline prompt-ACL2027-review-20261224-v2)

- Soundness 3.0 · Excitement 2.5 · Overall 2.5 (Findings borderline) · Confidence 4 ·
  Reproducibility 4.0. No desk-reject issue in the PDF text (8-page body ends p.8,
  Limitations at top of p.9, anonymous ACL source, metadata empty, abstract 186 words,
  no `??`). The official `aclpubcheck` reports only [review]-template artifacts (gray
  line numbers and dark-blue citation links in the outer margins) plus one page-limit
  false alarm caused by a pdfplumber parse skip of p.9.
- W1 (core): the headline 298/300 is post-hoc selection stability on the same 50
  documents of one synthetic template (declared-spec gold, hand-built lexicon sharing
  99.6% of corpus vocabulary, 0/800 unseen-template exact).
- W2: no usable id-free operating point on natural text (cat4 pair null 0.0505 closed,
  0.782 Wikipedia; pre-registered Wikipedia null fails 40/73,304; core6 N_max 18/13).
- W3: human evidence is n=50 with ceiling preservation (50/50) and no third human
  rater; open-domain gold is declared spec / extracted record; A1 and Annotator C are
  LLMs, not humans.
- W4: official SemStamp was never run; the official KGW arm misses its 0.80 clean bar
  (0.060); same-text comparators are the authors' own re-implementations.
- W5: theory is definitional/accounting identities; the floor is conditional on complete
  extraction and breaks under natural repetition.
- W6: the evaluated mechanism is id-addressed (entry supplied); decision-equivalent to
  a keyed canonical-record baseline (0/48,000 disagreements).
- W7: hosted-model snapshots/HF revisions are unrecorded; the open-domain extractor is
  a hosted API.
- W8: the nested 10-fold split is a single systematic assignment (documents k, k+10,
  ...); the sensitivity of the 298/300 estimate to that arbitrary fold assignment is
  not reported.

## Pre-registered analysis for this iteration (fixed before execution)

Question: how sensitive is the nested-selection held-out estimate (298/300 = 0.9933,
Sec. 8.4) to the arbitrary assignment of the 50 documents to folds, and does a
leave-one-document-out refit give the same estimate?

Data: committed `paper/results/realmt_b2` (50 documents x 16 sentences x 6 conditions),
frozen Stage-2 lexicon, contracts, floors (`contract_floors()`, seed 7), lattice and
selection rule exactly as `eval_holdout_generalization.nested_doc_cv` — no new model
calls, no new data, no parameter change.

Design:
1. Reference systematic fold (the paper's split: documents k, k+10, ...): must
   reproduce 298/300 and the selection counts cat4 9 / core6 1.
2. Random 10-fold partitions: R = 200 independent random partitions of the 50 document
   ids into 10 folds of 5 (`random.Random(20270101)`). For every partition the
   identical rule is fitted on the 45 development documents and scored on the 5 held-out
   documents (300 held-out document-condition units pooled over folds). Report: mean,
   SD, min, 2.5th and 97.5th percentile, max of the pooled held-out document
   attribution; number of partitions below 0.99; total selection frequency of cat4 and
   core6 over the 2,000 fold fits; share of partitions whose 10 folds all select cat4.
3. Leave-one-document-out (LODO): 50 folds; the rule is fitted on 49 documents and
   scored on the held-out document (6 document-condition units); pool 300 units.
   Report selections and pooled attribution.

Reporting: this is a sensitivity check of an existing post-hoc selection procedure on
the same 50 documents; no new data, no pre-registration claim, no p-value. Every number
is recomputed from committed files; any instability is reported as found.
