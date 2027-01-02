# Truthprint ACL 2027 — loop 2027-01-01 iteration 3 protocol (written before running)

<!-- at-a-glance -->
> **What this page gives you:** the pre-stated plan for iteration 3 — the mock-review weaknesses it targets, what was ethically doable offline, the exact soft-matching analysis, its success criterion, and the one documented amendment.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Review baseline | main @ e173dab · Soundness 3.0 · Excitement 2.5 · Overall 2.5 · Confidence 4 · Reproducibility 4.0 | Mock review |
| Weaknesses listed | 5 (W1–W5) | Mock review |
| Corpora | 2 (neural closed-domain 4,800 · Wikipedia X1) — committed extractions only | Pre-registered analysis |
| Contracts | 5 (cat4, cat6, core6, robust7, full9) | Pre-registered analysis |
| Acceptance levels | k = m (exact), m-1, m-2 | Pre-registered analysis |
| Null sample (neural) | 200,000 cross-document pairs, seed 20270101 | Pre-registered analysis |
| Success criterion | document TPR ≥ 0.5 **and** wrong-document false-pair ≤ 0.01 | Pre-registered analysis |
| Amendments | 1 (document false-pair convention + 2 added quantities) | Amendment |

| Weakness | Doable offline now? |
|---|---|
| W2 partial-credit analysis with split calibration | ✅ yes |
| Move W1 / W4 decisive numbers into the body | ✅ yes |
| Bibliography cleanup | ✅ yes |
| Human gold / annotation | ❌ needs annotators |
| Hosted frontier parser | ❌ no API key |
| Human-authored parallel corpus | ❌ needs new data |

```mermaid
flowchart TD
    C["Committed extractions<br/>neural 4,800 + Wikipedia X1"] --> S["Agreement count a = 0..m<br/>per contract"]
    S --> K{"accept iff a >= k<br/>k = m, m-1, m-2"}
    K --> T["Sentence TPR + Wilson CI"]
    K --> F["Unrelated-pair FPR"]
    K --> D["Document attribution<br/>8/16 neural, 5/10 Wikipedia"]
    T --> U{"doc TPR >= 0.5 and<br/>false-pair <= 0.01?"}
    F --> U
    D --> U
    U -- yes --> OK["Usable soft operating point"]
    U -- no --> NEG["Report as negative result<br/>with full frontier"]
    K --> H["Split-half check<br/>by document id parity"]
```

> [!NOTE]
> k is swept, not selected on the test split, and the whole analysis is labelled post-hoc exploratory; no threshold is claimed pre-registered.

---

## Mock review of main @ e173dab (guideline prompt-ACL2027-review-20261224-v2)

- Soundness 3.0, Excitement 2.5, Overall 2.5 (Findings borderline), Confidence 4,
  Reproducibility 4.0. No desk-reject issue found in the PDF text (8-page body,
  Limitations present, anonymous ACL source; checklist/portal items unverifiable
  from the repo).
- W1 (core): headline is post-hoc, single synthetic template, lexicon shares
  99.6% vocabulary, unseen-template 0/800; the independent local neural frontend
  (Qwen3-0.6B, all 4,800) recovers cat4 sentence TPR only 0.187 and document
  attribution 6/300, core6 0/300 — and this decisive result sits only in the
  appendix, not the body.
- W2: no usable id-free operating point (cat4 pair null 0.0505 closed, 0.782
  Wikipedia; core6 Wikipedia document TPR 0.000, pre-registered test fails
  40/73,304). Exact-match brittleness is measured everywhere but no calibrated
  relaxation is evaluated: the paper never asks whether partial (k-of-m field)
  contract agreement recovers an operating point, nor at what false-pair cost.
- W3: gold = declared spec / extracted record; human evidence n=50, ceiling,
  weak agreement with automatic match (r=0.116/0.085). Annotator C is
  AI-assisted, non-human (correctly labelled).
- W4: fair keyed canonical-record baseline is decision-equivalent (0/48,000
  disagreements) but also appendix-only; two uncited bibliography entries
  remain; hosted snapshots unrecorded (stated).
- W5: theory is accounting identities (stated); floor conditional on complete
  extraction; dependence breaks majority rule (measured).

Ethically doable now (offline, committed data only): W2 partial-credit
analysis with split calibration; move W1/W4 decisive numbers into the body;
bibliography cleanup. Not doable: human gold/annotation (needs annotators),
hosted frontier parser (no API key), human-authored parallel corpus.

## Pre-registered analysis for this iteration (fixed before execution)

Question: does soft (partial) contract matching — accept a sentence when at
least k of the m contract fields agree — recover a usable operating point
where exact matching fails, and at what unrelated-pair false rate?

Corpora (committed extractions only, no new model calls):
1. Neural closed-domain: `paper/results/neural_closed_qwen3_06b/extractions.json`
   (4,800 translations, gold vs Qwen3-0.6B pred).
2. Wikipedia natural text: `paper/results/realdoc_2b/runs/05_extractions.jsonl`
   X1 rows; gold = clean-condition extraction of the same sentence
   (extracted-record gold, as in the paper); conditions para + t1_* pooled
   as "transformed", clean of other documents as unrelated null.

Contracts: cat4, cat6, core6, robust7, full9 (field sets as in the paper).
Scores: agreement count a in 0..m; accept iff a >= k, k = m (exact), m-1, m-2.
Metrics per (corpus, contract, k):
- sentence TPR (own gold) with Wilson 95% CI;
- sentence unrelated FPR: agreement of a transformed/clean pred against gold
  records of other documents (all cross-document pairs for Wikipedia clean
  records; seeded sample of 200,000 cross-document pairs, seed 20270101, for
  the neural corpus);
- document attribution: >=8/16 (neural, 300 units) and >=5/10 (Wikipedia
  transformed documents; false pairs over wrong-document pairs using the
  same sentence-score matrix convention as the threshold sweep).
Calibration honesty: k is swept, not selected on the test split; we report
the full (TPR, FPR) frontier and label the analysis post-hoc exploratory.
No threshold is claimed pre-registered. Split-half check: documents split by
id parity; report whether the k that meets a 1% sentence-FPR budget on one
half also meets it on the other half (both directions).
Edit rejection under soft matching is reported only if committed edited
extractions with gold/pred pairs exist; otherwise stated as not measured.

Success criterion stated in advance: a soft operating point counts as
"usable" only if document TPR >= 0.5 and wrong-document false-pair rate
<= 0.01 simultaneously on the same corpus/contract/k. Anything else is
reported as a negative result with the frontier numbers.

Amendment (before reporting, after first run): document false-pair uses the
paper's id-free any-record convention (position-wise pairing understated it;
the corrected Wikipedia cat4 exact rate 0.782 reproduces the paper). Two
deployment-relevant quantities are added: (i) id-addressed wrong-entry
document false-accept (supplied entry, position-wise), since the paper's
scoped claim is id-addressed; (ii) soft false-accept on the committed
lexicon edited-tamper corpus (re-extracted offline with the frozen Stage-2
lexicon), because k=m-1 tolerates exactly one changed field by construction
and edit rejection is the typed contract's claimed advantage.
