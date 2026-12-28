# Truthprint 2B — real-document (English Wikipedia) document-level null and repeated-contract block stress

Result summary of the committed scoring file `realdoc_2b.json` (both missing-row conventions)
and `block_stress_construction.json` / `block_stress_model_validation.json`.
Every number below is reproduced by `code/scripts/eval_realdoc_2b.py` from `data/` and `runs/`.

## Run

- Corpus: 120 English Wikipedia articles x first 10 valid sentences = 1,200 human-written
  sentences (seed 20261225, CC BY-SA 4.0; provenance per article in `data/01_documents.jsonl`
  and `data/ATTRIBUTION.md`).
- Conditions: clean, paraphrase, t1_ko, t1_zh, t1_de, t1_ar (primary 4-condition subset:
  clean, para, t1_ko, t1_zh).
- Models (open weights, Apache-2.0; $0, Kaggle T4x2): extractor X1' = `Qwen/Qwen2.5-3B-Instruct`
  (all six conditions); paraphraser and translator T1' = `Qwen/Qwen2.5-7B-Instruct`;
  cross-extractor X2' = `Qwen/Qwen2.5-7B-Instruct` on a 24-document seeded subset x 4 conditions.
- Gold record of a sentence = canonical clean-text extraction record of X1'
  (**extracted-record gold, NOT human labels**). Clean-condition TPR and document attribution
  are 1.0 by construction and are not an accuracy claim.
- Protocol constants: 32-bit HMAC tag, document rule >= 5/10 sentences, block stress with
  s in {2,4,8}, m = 16/s blocks of 16 slots, D = 60 synthetic documents, >= 8/16 rule.
- Run: resumed over the 696 remaining extraction batches (2026-12-27 18:43:54 KST start,
  about 7 h 08 min); extraction file final size **7,070 rows**, 0 remaining batches
  (COVERAGE_OK). The first scoring pass aborted with a `KeyError` on rows missing because a
  whole-document translation had abstained; the completed extraction output was recovered and
  **only the offline scoring was re-run** (no re-extraction).

Coverage (records; raw_ok in parentheses):

| Extractor | clean | para | t1_ko | t1_zh | t1_de | t1_ar |
|---|---:|---:|---:|---:|---:|---:|
| X1' | 1,200 (1,200) | 1,200 (1,194) | 900 (900) | 1,010 (1,010) | 1,100 (1,100) | 750 (750) |
| X2' | 240 (240) | 240 (228) | 190 (190) | 240 (234) | -- | -- |

The 104 missing document-language translation pairs (t1_ko 30 docs, t1_zh 19, t1_de 10,
t1_ar 45; X2' t1_ko 5 docs) are whole-document translation abstentions whose extraction rows
are absent from `runs/05_extractions.jsonl`.

## Missing-row conventions (both reported)

- **exclude** (primary): conditional on translation success; absent documents are removed from
  the denominator.
- **no-match** (sensitivity): full denominator kept; a missing sentence can never match.
- Filling absent rows with all-`None` records is **not** the no-match convention (it inflates the
  core6 false pairs from 40 to 557) and is not used anywhere.

## H2B-a — document-level id-free null (confirmatory endpoint: core6, six conditions pooled)

- **exclude** (primary): 40 false pairs / 73,304 = **0.000546**, Wilson 95% [0.000401, 0.000743] — **FAIL**
- **no-match** (sensitivity): 40 false pairs / 85,680 = **0.000467**, Wilson 95% [0.000343, 0.000636] — **FAIL**
- Pre-registered PASS requires zero false pairs and Wilson upper bound < 5 x 10^-4; not met in
  either convention (any false pair is reported unchanged).
- False pairs by contract (6-condition; identical in both conventions):
  cat4 57,306 | cat6 48,733 | core6 40 | robust7 40 | full9 14
  (4-condition subset: cat4 39,945 | cat6 34,179 | core6 33 | robust7 33 | full9 10).
- core6 false pairs by condition: clean 1, para 0, t1_ko 5, t1_zh 27, t1_de 2, t1_ar 5;
  they fall on 7 of 616 query-document-condition units (exclude), max matched sentences 8/10.
- Hit-multiplicity sensitivity (literal hit count): 102/73,304 = 0.001391, max 22.
- i.i.d. binomial prediction from the measured sentence floor: 8.2e-5 expected false pairs.

## H2B-b — repeated-contract block stress (cat4 primary; identical in both conventions)

| s | observed 4-cond rate (Wilson 95%) | pairs | observed 6-cond | design-matched prediction | pre-registered open-floor occupancy | majority-rule break (>= 5e-3) | within x2 of design-matched |
|---:|---|---:|---:|---:|---:|---|---|
| 2 | 0.878107 [0.872616, 0.883394] | 12,434/14,160 | 0.814548 (17,301/21,240) | 0.837030 | 0.012823 | true | true |
| 4 | 0.602825 [0.594739, 0.610855] | 8,536/14,160 | 0.553955 (11,766/21,240) | 0.779256 | 0.083860 | true | true |
| 8 | 0.484393 [0.476167, 0.492627] | 6,859/14,160 | 0.428154 (9,094/21,240) | 0.698349 | 0.241529 | true | true |

Eligible cat4 values: 30 (s=2), 22 (s=4), 14 (s=8). The occupancy formula itself was checked
by Monte Carlo (`block_stress_model_validation.json`: seed 20261225, 300,000 trials; i.i.d.
simulation matches the exact prediction within 3 SE in 6 of 7 cases; the exception is cat6 s=4,
ratio 1.12, z = 3.11).

## H2B-c — contract ladder, X1' translated pooled (4 languages)

| Contract | sentence TPR exclude | sentence TPR no-match | doc attribution exclude | doc attribution no-match |
|---|---:|---:|---:|---:|
| cat4 | 0.539 (2,027/3,760) | 0.422 (2,027/4,800) | 0.673 (253/376) | 0.527 (253/480) |
| cat6 | 0.464 (1,745/3,760) | 0.364 (1,745/4,800) | 0.516 (194/376) | 0.404 (194/480) |
| core6 | 0.032 (120/3,760) | 0.025 (120/4,800) | 0.000 (0/376) | 0.000 (0/480) |
| robust7 | 0.032 (120/3,760) | 0.025 (120/4,800) | 0.000 (0/376) | 0.000 (0/480) |
| full9 | 0.010 (38/3,760) | 0.008 (38/4,800) | 0.000 (0/376) | 0.000 (0/480) |

Paraphrase (present in both conventions): cat4 0.579 / doc 0.733; core6 0.021 / 0.000;
full9 0.012 / 0.000. Clean is 1.000 by construction.

## X2' cross-extractor (24-document seeded subset; 4 conditions)

- core6 document-level null: **0/1,368** false pairs (exclude, 19 docs) and **0/2,208** (no-match,
  24 docs); max matched sentences 3/10; sentence null 0.001114 (exclude) / 0.000950 (no-match).
- cat4 null: 795/1,368 (exclude) / 1,316/2,208 (no-match); cat6: 721/1,368 / 1,187/2,208.
- ladder (exclude): core6 para 0.032/doc 0.000, t1_ko 0.063/0.000, t1_zh 0.068/0.000;
  cat4 para 0.621/doc 0.789, t1_ko 0.537/0.684, t1_zh 0.495/0.579.
- X1' vs X2' clean record agreement (exclude, 190 sentences): full9 exact 0.032 (6/190);
  per field agent 0.426, patient 0.284, predicate 0.489, polarity 0.900, quantity 0.721,
  time_dir 0.705, modality 0.995, attribution 0.984, causation 0.868.

## Files

- `realdoc_2b.json` — primary (`primary_exclude`) and sensitivity (`sensitivity_nomatch`) results.
- `block_stress_construction.json` — the 60-document stress constructions (identical in both conventions).
- `block_stress_model_validation.json` — Monte-Carlo check of the occupancy prediction.
- `runs/` — `03_paraphrases.jsonl`, `04_translations.jsonl`, `05_extractions.jsonl` (7,070 rows),
  `raw_responses.jsonl`, `x2_subset_docs.json`.
- `data/` — `01_documents.jsonl` (Wikipedia provenance), `02_sentences.jsonl` (1,200 sentences),
  `corpus_meta.json`, `ATTRIBUTION.md`.
- `reference/` — committed open-domain numbers used for the comparison columns.
- `RUN_RECORD.md` — protocol provenance, deviations, run history and reproduction commands.
