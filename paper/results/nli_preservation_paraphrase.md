# R30 T2-1 — independent English NLI cross-check of rule paraphrase operators

Real bidirectional entailment models (DeBERTa-v3-MNLI-FEVER-ANLI and nli-MiniLM2-L6-H768,
bfloat16 CPU runs of the fp32 cached checkpoints) on the pre-registered sample:
400 sentence positions x 11 operators = 4,400 pairs (sample seed 20261229, corpus seed 20270201).
These scores are **not** the token-overlap "NLI proxy" of `eval_retrieval.py`.
A pair is *NLI-preserved* iff P(entail) >= 0.5 in both directions.

| operator | mode | DeBERTa preserved | MiniLM preserved | both models | Truthprint core6 auth |
|---|---|---:|---:|---:|---:|
| combo_benign | benign | 400/400 (1.000) | 400/400 (1.000) | 1.000 | 1.000 |
| hedge | benign | 398/400 (0.995) | 343/400 (0.858) | 0.855 | 1.000 |
| time_reflow | benign | 400/400 (1.000) | 400/400 (1.000) | 1.000 | 1.000 |
| time_syn | benign | 400/400 (1.000) | 400/400 (1.000) | 1.000 | 1.000 |
| verb_syn | benign | 400/400 (1.000) | 400/400 (1.000) | 1.000 | 1.000 |
| voice | benign | 400/400 (1.000) | 400/400 (1.000) | 1.000 | 1.000 |
| adv_combo | adaptive | 340/400 (0.850) | 340/400 (0.850) | 0.850 | 0.000 |
| adv_novel | adaptive | 385/400 (0.963) | 376/400 (0.940) | 0.907 | 0.000 |
| adv_time | adaptive | 399/400 (0.998) | 400/400 (1.000) | 0.998 | 0.000 |
| adv_verb | adaptive | 400/400 (1.000) | 400/400 (1.000) | 1.000 | 0.000 |
| alter | altering | 6/400 (0.015) | 85/400 (0.212) | 0.003 | 0.000 |

## Headline — altering edits that NLI fails to flag (pass rate)

- DeBERTa-v3-MNLI-FEVER-ANLI: **6/400 = 0.015** (Wilson [0.007, 0.032]) of single-field altering edits are called *preserved* by NLI.
- nli-MiniLM2-L6-H768: **85/400 = 0.212** (Wilson [0.175, 0.255]).
- Both models agree on passing 0.003 of altering edits.
- Truthprint closed-lexicon core6 authentication on the same altering edits: 0/400 = 0.000 (correctly rejected).

Reading: NLI confirms meaning preservation for benign/adaptive in- and out-of-lexicon paraphrases
and is a soft, complementary signal — it misses a non-trivial share of single-field semantic changes
(illustrated above), which is the gap a typed contract closes. The rule attacks remain deterministic
English wording, not human paraphrases.

## Per-direction entail rates (DeBERTa / MiniLM)

| operator | DeBERTa ref->var | DeBERTa var->ref | MiniLM ref->var | MiniLM var->ref |
|---|---:|---:|---:|---:|
| combo_benign | 1.000 | 1.000 | 1.000 | 1.000 |
| hedge | 0.995 | 1.000 | 0.858 | 1.000 |
| time_reflow | 1.000 | 1.000 | 1.000 | 1.000 |
| time_syn | 1.000 | 1.000 | 1.000 | 1.000 |
| verb_syn | 1.000 | 1.000 | 1.000 | 1.000 |
| voice | 1.000 | 1.000 | 1.000 | 1.000 |
| adv_combo | 0.850 | 1.000 | 0.850 | 0.975 |
| adv_novel | 0.963 | 0.995 | 0.953 | 0.965 |
| adv_time | 0.998 | 1.000 | 1.000 | 1.000 |
| adv_verb | 1.000 | 1.000 | 1.000 | 1.000 |
| alter | 0.177 | 0.223 | 0.380 | 0.417 |

## Joint reading: NLI (both models) x Truthprint closed-lexicon core6 authentication

| operator | NLI preserved & auth | NLI preserved, auth fails (meaning kept, closed lexicon misses) | NLI not preserved & auth | neither |
|---|---:|---:|---:|---:|
| combo_benign | 400 | 0 | 0 | 0 |
| hedge | 342 | 0 | 58 | 0 |
| time_reflow | 400 | 0 | 0 | 0 |
| time_syn | 400 | 0 | 0 | 0 |
| verb_syn | 400 | 0 | 0 | 0 |
| voice | 400 | 0 | 0 | 0 |
| adv_combo | 0 | 340 | 0 | 60 |
| adv_novel | 0 | 363 | 0 | 37 |
| adv_time | 0 | 399 | 0 | 1 |
| adv_verb | 0 | 400 | 0 | 0 |
| alter | 0 | 1 | 0 | 399 |

Reproduce: `python3 code/scripts/eval_nli_preservation_paraphrase.py --model deberta` (and `--model minilm`),
then `--finalize` (needs `torch`/`transformers` and the two cached NLI checkpoints; not part of CI).
