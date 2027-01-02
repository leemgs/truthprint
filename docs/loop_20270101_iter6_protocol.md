# Truthprint ACL 2027 — loop 2027-01-01 iteration 6: repetition-robust (distinct-contract) document rule

<!-- at-a-glance -->
> **What this page gives you:** the post-hoc analysis record for iteration 6 — the question, the three committed corpora, the standard vs. distinct-value rules, the reproduction checks, and the reporting rules.

## At a glance

| Corpus (committed) | Units | Wrong-document pairs | Threshold `t` |
|---|---:|---:|---:|
| `realmt_b2` closed-domain template | 300 | 14,700 | ≥ 8/16 |
| `open_domain` (12 docs × 10 sentences) | 72 | 792 | ≥ 5/10 |
| `realdoc_2b` Wikipedia stress test | 616 | 73,304 | ≥ 5/10 |

| Item | Value | Source (section below) |
|---|---|---|
| Status | 🔎 post hoc / exploratory — **not** pre-registered | intro |
| Motivation | Wikipedia cat4: 4.4 distinct records per 10 sentences; 77.5% of sentences repeat | Question |
| Rules compared | 2 (standard sentence count · distinct contract digests) | Rules |
| Reproduction targets | template cat4 742/14,700 and 300/300; core6 288/300; Wikipedia cat4 57,306, cat6 48,733, core6 40, robust7 40, full9 14 | Rules |
| Outputs | 3 files (script · result JSON/MD · tests) | Outputs |

```mermaid
flowchart TD
    I["Committed inputs only<br/>no model, no network"] --> STD["Standard rule<br/>matching sentences >= t"]
    I --> DV["Distinct-value rule<br/>distinct digests >= t"]
    STD --> CHK{"reproduces committed<br/>JSON counts exactly?"}
    CHK -- yes --> CMP["Compare both rules<br/>label post hoc"]
    DV --> CMP
    CMP --> REP["Keep pre-registered FAIL unchanged<br/>no new numbered table"]
```

---

**Post-hoc analysis record.** This file records the definitions and conventions
of the iter6 analysis. The analysis was exploratory (post hoc) and is labelled
as such in the paper; it is **not** a pre-registered test, and the
pre-registered Wikipedia sentence-rule result (FAIL) is unchanged.

## Question

Proposition 4 of the paper assumes independent query–ledger draws (A2) and the
document rule counts *sentences* that match. The Wikipedia stress test shows
that natural text repeats a contract value inside a document (cat4: 4.4
distinct records per 10 sentences; 77.5% of sentences repeat). What is the
effect of counting **distinct contract values** among the matching sentences
instead of matching sentences, at the same threshold?

## Committed inputs only (no model, no network, no new data)

1. `paper/results/realmt_b2` — closed-domain template (50 docs × 16 sentences,
   six conditions, frozen Stage-2 lexicon; 300 doc-condition units, 14,700
   wrong-document pairs; threshold ≥8/16).
2. `paper/results/open_domain` — 12 LLM-written docs × 10 sentences, X1
   readings, six conditions; 72 units, 792 wrong-document pairs; threshold
   ≥5/10.
3. `paper/results/realdoc_2b/runs/05_extractions.jsonl` — pre-registered
   Wikipedia stress test, X1' readings, six conditions, gold = clean-text
   extraction record; 616 present query-document-condition units, 73,304
   wrong-document pairs (exclude convention); threshold ≥5/10.

## Rules

- **Standard (committed):** a query document is attributed to a document iff at
  least `t` of its sentences match (authentication against the supplied gold
  entry for id-addressed; matching any gold sentence of the wrong document for
  id-free). `t` = 8 (template), 5 (open-domain, Wikipedia).
- **Distinct-value (new):** the same indicator, but counting the number of
  distinct contract digests (the digest of the contract projection) among the
  matching sentences; attribute iff that count ≥ `t`.
- Verification: the standard-rule counts must reproduce the committed JSONs
  exactly (template cat4 742/14,700 and 300/300; core6 288/300; Wikipedia
  cat4 57,306; cat6 48,733; core6 40; robust7 40; full9 14).

## Outputs

- `code/scripts/eval_distinct_value_rule.py`
- `paper/results/distinct_value_rule.json` / `.md`
- `code/tests/test_distinct_value_rule.py`

## Reporting rules

- Label the distinct-value rule as post hoc / exploratory everywhere.
- Do not replace or re-name the pre-registered sentence-rule result.
- No new numbered table (Tables 1–97 unchanged).
- Body edits must keep Conclusion on p.8 with ≥2 lines of slack and
  Limitations at the top of p.9.
