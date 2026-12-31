# Truthprint — Data Card

**Dataset name:** Truthprint semantic-provenance benchmark and result corpora
**Version:** 1.5 (2026-12-29: explicitly registered the 50-row AI-assisted C reference, not a human return; version 1.4 (2026-12-29) added `nllb_roundtrip_realdoc` — back-translation round-trip outputs, 2,130 rows, one file; version 1.3 (2026-12-28) added the pre-registered Wikipedia stress test `realdoc_2b` — 120 documents x 10 sentences, Qwen2.5-3B/7B-Instruct open-weight runs — six files; version 1.2 (2026-12-25) added the two official-KGW same-text arms on Qwen2.5-7B-Instruct, `same_text_official_kgw` and `same_text_official_kgw_delta4`; per-file hashes in [`data/MANIFEST_SHA256.csv`](data/MANIFEST_SHA256.csv))
**Paper:** *Truthprint: Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance Under Translation—A Closed-Domain Feasibility Study* (anonymous ACL 2027 submission; source in `paper/`)
**Language of documentation:** English.

This card documents every committed dataset file of the Truthprint repository:
what was generated, how, from which model, with which splits and schemas, how
much of it shares vocabulary with the hand-built lexicon, and what the data may
and may not be used to claim. It is a Datasheet-style record of the **actual
committed files only**. The two reported independent human sheets A/B contain 100 annotated rows. A1 and the explicitly AI-assisted C sheet are separate non-human references; missing responses remain unfilled.

## 1. At a glance

| Quantity | Value | Where it is recorded |
|---|---|---|
| Dataset files (JSONL/CSV) | **61** | `data/MANIFEST_SHA256.csv` |
| Total rows across files | **133,718** | `data/dataset_audit.json` → `summary.total_rows` |
| Total bytes | 38,232,350 (≈38.2 MB) | `data/dataset_audit.json` → `summary.total_bytes` |
| JSONL parse errors / NaN / Infinity tokens / ragged CSV rows | **0 / 0 / 0** | `data/dataset_audit.json` → `hygiene` |
| Independent human responses collected | **100 annotated rows (2 independent non-author volunteers, TPH-001–050, 50 each)** | `paper/results/human_validation_tph/`; `data/dataset_audit.json` → `human_responses.summary` |
| Archival blind packet response cells | **0 filled cells** (pre-registration preserved blank) | `human_eval_packet/` |
| Blind packet archival files committed (TPH-001 … TPH-050) | 6 (+ English instruction companion, builder, README, checksums) | `human_eval_packet/` |
| Closed-domain synthetic template facts | 800 sentences (50 docs × 16) | `paper/results/realmt_b2/01_source_items.jsonl` |
| Real NLLB translations of the closed domain | 4,800 = 800 × 6 conditions | `paper/results/realmt_b2/02_transformations.jsonl` |
| Open-domain sentences | 120 (12 docs × 10) by 2 LLM writers | `paper/results/open_domain/01_documents.jsonl` |
| Same-text generator runs | 6 runs (4 own-stack generators + 2 official-KGW arms), 800 sentences each | `paper/results/same_text*` |
| Non-human reference labels (LLM A1) | 50 unique rows | `paper/results/open_domain/human_verification_50_annotations.csv` |
| Non-human reference labels (AI-assisted C, not a third human) | 50 rows (49 preservation, 47 field-total and 447 field-cell ratings filled) | `paper/results/human_validation_tph/Annotator_C_completed_AI-assisted.csv` |

All counts regenerate with:

```bash
cd code
python3 scripts/audit_datasets.py --check    # verifies manifest, hygiene, 2 returned human sheets + blank archival packet
python3 scripts/audit_datasets.py --write    # rewrites data/MANIFEST_SHA256.csv + data/dataset_audit.json
python3 scripts/audit_datasets.py --markdown # prints the lexical-overlap tables
```

## 2. Inventory

Corpus totals from `data/dataset_audit.json` (`summary.corpora`):

| Dataset id | Files | Rows | What it contains |
|---|---|---|---|
| `realmt_b2` | 2 | 4,850 | Closed-domain English source items (50 docs, 800 facts) + 4,800 NLLB translations (ko, hi, zh, ar, de, en round-trip) |
| `realmt_b2_legacy` | 2 | 4,850 | Pre-plural-fix copy of the same corpus (153 of 800 sources differ); kept only for the plural-artifact check |
| `edited_tamper` | 2 | 4,850 | 800 single-field edited sources + their 4,800 NLLB translations (3,000 in-contract edits = 5 fields × 600) |
| `llm_edited_tamper` | 2 | 3,200 | 800 LLM-reworded edited sentences (Qwen2.5-0.5B-Instruct) + 2,400 NLLB translations (ko, ar, de) |
| `w4_kaggle_gpu` | 5 | 7,650 | W4 run: 50-doc source corpus (800 facts), 4,800 NLLB translations, KGW (700) and SynthID-Text (700) detector scores |
| `kgw_gpt2` | 3 | 1,400 | Seeded CPU KGW-on-GPT-2 run: 100 generations (50 watermarked + 50 unwatermarked), 600 translations, 700 detector scores |
| `same_text` | 5 | 12,235 | Qwen2.5-0.5B-Instruct same-text run: 2,400 generations (none/kgw/synthid), 7,200 + 1,600 translations (ko, ar, de, zh, hi), 621 + 414 first-sample translations |
| `same_text_qwen3b` | 3 | 14,405 | Qwen2.5-3B-Instruct same-text run: 2,400 generations, 12,000 translations, 5 first-sample translations |
| `same_text_qwen7b` | 2 | 19,200 | Qwen2.5-7B-Instruct same-text run: 3,200 generations (none/kgw/unigram/synthid), 16,000 translations |
| `same_text_mistral7b` | 2 | 19,200 | Mistral-7B-Instruct-v0.3 same-text run: 3,200 generations, 16,000 translations |
| `same_text_official_kgw` | 3 | 10,200 | Official KGW (jwkirchenbauer/lm-watermarking @8292251, gamma 0.25, delta 2.0, selfhash) on the 7B same-text protocol: 1,600 generations (none, kgw_official), 8,000 translations, 600 official detector document scores |
| `same_text_official_kgw_delta4` | 3 | 10,200 | Exploratory post-hoc official KGW arm (delta 4.0; protocol Addendum A): 1,600 generations, 8,000 translations, 600 official detector document scores |
| `open_domain` | 9 | 1,890 | 12 specs, 120 sentences, 120 paraphrases, 480 translations (ko, zh, de, ar), 120 edits, 888 cached LLM extractions, ODH-050 sheet (blank) + key + A1 reference annotations |
| `neural_defense` | 2 | 900 | Cached neural-frontend extractions: GPT-4o-mini (240), Llama-3.3-70B (60), local Qwen2.5-1.5B (600) |
| `neural_parser` | 1 | 96 | LLM-assisted parser outputs: 60 template + 36 open-domain rows over 6 conditions |
| `realdoc_2b` | 6 | 16,062 | Pre-registered Wikipedia stress test (2B v2, open-weight, $0): 120 Wikipedia articles (metadata) + 1,200 human-written sentences + 1,200 paraphrases + 4,800 translations (ko, zh, de, ar) + 7,070 cached extractions (X1' 3B, X2' 7B; rows absent for 104 whole-document translation abstentions) + 1,672 raw replies |
| `nllb_roundtrip_realdoc` | 1 | 2,130 | R30 T1-3 back-translation round trips (source EN, translation, back-translated EN): Wikipedia 400 (100/lang), open-domain 480, closed template 400 (100/lang), TPH 50, and the committed 800 NLLB en->ko->en round trips; new back-translations are Opus-MT (`Helsinki-NLP/opus-mt-{ko,zh,de,ar}-en`), NLLB-200-distilled-600M itself could not be run in the sandbox |
| `human_eval_packet` | 3 | 150 | Blind TPH-050 sheet + annotator A/B copies (50 rows × 27 columns, response cells empty) |
| `human_validation_tph` | 5 | 250 | Returned human TPH-001–050 sheets A/B (50 rows each, originals preserved verbatim), sealed mapping key, A1 LLM-assistant reference labels, and explicitly non-human AI-assisted C reference (50 rows, missing fields unfilled) |

`data/MANIFEST_SHA256.csv` lists every one of these 61 files with path,
dataset, split, tier, format, row count, byte size, SHA-256, column list,
generator and a note. Rows are file rows (for nested JSONL, e.g. a document
object holding 16 facts, one row = one document).

## 3. Provenance and generation

### 3.1 Closed-domain synthetic templates (`realmt_b2`, `edited_tamper`, `w4_kaggle_gpu`)

* Facts are drawn from one closed domain (software incidents): 4 agents
  (`the developer`, `the engineer`, `the operator`, `the analyst`), 4 patients
  (`server error`, `memory leak`, `config drift`, `cache miss`), one predicate
  (`FIX`; `BREAK` tamper-only), and 2–4 values per closed categorical
  (polarity, quantity 1–5, time direction, modality, attribution, causation);
  192 distinct core6 records.
* Text is realized deterministically by code (`truthprint.challenge.realize`,
  `scripts/make_realmt.py`); no model writes the English source sentences.
* Translations: `facebook/nllb-200-distilled-600M` (recorded as
  `HuggingFace/facebook/nllb-200-distilled-600M` in every transformation row;
  directions `en->ko/hi/zh/ar/de` and `en->ko->en`). 800 sentences × 6
  conditions = 4,800 outputs.
* `realmt_b2_legacy` is the pre-plural-fix copy (153 of 800 sources read
  `cache misss`); all paper numbers use `realmt_b2`.
* `edited_tamper`: one field per sentence is edited (`edited_field`), the
  sentence re-realized and re-translated (4,800 translations). The 3,000
  in-contract edits are the 5 core6-invariant fields × 600 sentences each;
  causation, modality and patient are outside the core6 contract by design.
* `llm_edited_tamper`: Qwen2.5-0.5B-Instruct rewords the 800 edited sentences
  (one sample each, `generations.jsonl`), translated into ko/ar/de (2,400).

### 3.2 Same-text runs (`same_text*`)

* Four generators reword the same 800 template facts (50 documents × 16) under
  a watermark arm, then each sentence is NLLB-translated into five languages
  (ko, ar, de, zh, hi; the 0.5B run stores ko/ar/de in `translations.jsonl` and
  zh/hi in `translations_extra.jsonl`).
* Qwen2.5-0.5B (CPU; 3 variants), Qwen2.5-3B-Instruct (GPU T4, 3 variants),
  Qwen2.5-7B-Instruct (2×T4, 4 variants incl. Unigram), Mistral-7B-Instruct-v0.3
  (2×T4, 4 variants; 742/800 sentences validated within four draws).
* Token-watermark arms are our own implementation (self-contained KGW /
  context-free Unigram) and the `transformers` SynthID-Text wrapper, **not**
  head-to-head runs with the official detectors.

### 3.3 Open-domain benchmark (`open_domain`)

* 12 briefing documents × 10 sentences (120) written from declared nine-field
  specs (12 × 10 specs; drafted with `gemini-3.5-flash-lite`).
* Writers: `openai/gpt-oss-120b` (60 sentences, W1) and
  `meta-llama/llama-3.3-70b-instruct` (60, W2).
* Attacks by `gemini-3.5-flash-lite`: 120 free paraphrases, 480 translations
  (ko, zh, de, ar), 120 free single-field edits covering all nine fields.
* Extractors: `gemini-3.1-flash-lite` (X1, 840 texts), `gemini-3.6-flash` (X2,
  24 texts on a six-sentence subset) and `nvidia/nemotron-3-ultra-550b-a55b:free`
  (X3, 24 texts). Extractions are cached in `05_extractions.jsonl`.
* **Gold records are declared specs, not human-validated annotations.**
  Realization drift means 28/120 clean sentences do not realize the clean core6
  spec (paper §8.4).

### 3.4 Verification sheets and blind packet

* `paper/results/open_domain/human_verification_50.csv` — ODH-001…ODH-050,
  blinded 50-row sheet, 27 columns, **annotation columns empty**.
* `human_verification_50_annotations.csv` — all 50 rows labelled by **one
  blinded LLM assistant (Claude; id normalised to `A1`), not a human rater**;
  these are an LLM evaluation, never human annotation; weak agreement with the
  automatic contract match (κ 0.07/0.07/0.10).
* `human_verification_50_key.csv` — blinding key with gold fields and automatic
  match flags; never handed to annotators.
* `human_eval_packet/` — the pre-registered **TPH-001…TPH-050** two-annotator
  blind packet (selection seed 20261220, row-shuffle seed 20261222) with the
  same 50 sentence–language pairs in a fresh order: 27 columns
  (`tph_id, target_language, source_sentence, translated_sentence, ext_* (9),
  semantic_preservation, fluency, field_accuracy, acc_* (9), annotator_id,
  notes`), no gold value, automatic-match flag, A1 label, topic, writer,
  document id or condition. The archival blind packet in `human_eval_packet/`
  remains empty (0 filled cells; pre-registration artifact). After submission,
  two independent non-author volunteers (Annotators A and B; voluntary in-kind
  contributions, never given the sealed key) returned completed copies:
  `paper/results/human_validation_tph/Annotator_A_completed-*.csv` (SHA-256
  `7b5730d1564324ef73f25da2859513d381b314ee945275267a12bed5e9c76f6c`) and
  `Annotator_B_completed-*.csv` (SHA-256
  `28be03553eb308c36fd24f4d91a0e39f3212c8f0206edbdc4ff24497bdcb7527`), 50/50
  rows each (1,100 scoring cells), plus the historical `scoring-20261228.json` and corrected `scoring-20261229-corrected.json` (constant-marginal κ/α undefined), the sealed key
  and A1 labels under `KEY_DO_NOT_OPEN/`, and the reproducer
  `code/scripts/score_tph_human.py`. The later `Annotator_C_completed_AI-assisted.csv` is preserved verbatim (SHA-256
  `8f33713999cb26ba4a42283e725b34cfaed35e1f79d4263a3ed2b91a5df90ebb`):
  a non-human reference with 50 rows and 49 preservation, 50 fluency, 47 field-total and
  447 field-cell ratings filled. The missing ratings are not imputed. It is not a third independent
  human, human adjudicator, or source of human accuracy claims. The six archival blind files are committed byte-identical
  (`checksums.sha256`, SHA-256 = paper Table 53), and
  `human_eval_packet/build_blind_packet.py --check` regenerates the three CSV
  sheets byte-for-byte from `paper/results/open_domain/`.
  `human_eval_packet/INSTRUCTIONS_1PAGE_EN.md` is an English convenience
  rendering of the frozen Korean one-page instructions for double-blind
  reviewers, added after the packet was frozen; it is not one of the six Table 53
  files, the Korean `INSTRUCTIONS_1PAGE.md`/`.pdf` remain unchanged, and its
  digest is recorded in `human_eval_packet/checksums.sha256` (9 entries).

## 4. Schemas

| File family | Fields |
|---|---|
| `realmt_b2/01_source_items.jsonl` | `doc_id, lang_src, facts[], watermarked_text{sent_id: sentence}`; each fact: `agent, patient, predicate, quantity, polarity, time_dir, modality, attribution, causation, sent_id` |
| `*/02_transformations.jsonl` | `transform_id, doc_id, sent_id, transform_type, direction, system, params, output_text, round_trip` |
| `edited_tamper/01_edited_items.jsonl` | as source items plus `edited_field{sent_id: field}` |
| `llm_edited_tamper/generations.jsonl` | `sent_id, doc_id, text` |
| `llm_edited_tamper/translations.jsonl` | `sent_id, condition (ko/ar/de), text` |
| `w4_kaggle_gpu/02_transformations.jsonl` | `transform_id, sent_id, doc_id, output_text` |
| `w4_kaggle_gpu/05_baseline_outputs*.jsonl` | `method, impl, doc_id, condition, watermarked, score` |
| `same_text*/generations.jsonl` | `sent_id, doc_id, variant, text, valid, tries, first_text` |
| `same_text*/translations*.jsonl` | `sent_id, doc_id, variant, condition, text` |
| `open_domain/00_specs.jsonl` | `doc_id, topic, writer, specs[]` (nine fields + `sent_id`) |
| `open_domain/01_documents.jsonl` | `doc_id, sent_id, writer_role, writer_model, topic, gold{9 fields}, text` |
| `open_domain/02_paraphrases.jsonl` | `doc_id, sent_id, model, text` |
| `open_domain/03_translations.jsonl` | `doc_id, sent_id, translator, model, lang, text` |
| `open_domain/04_edits.jsonl` | `doc_id, sent_id, model, field, old_value, new_value, text, gold_edited{9 fields}` |
| `open_domain/05_extractions.jsonl` | `extractor, model, condition, sent_id, text, raw_ok, pred{9 fields}` |
| `human_eval_packet/*.csv` | 27 columns listed in §3.4 |
| `human_verification_50*.csv` | `blinded_id, target_language, source_sentence, translated_sentence, ext_* (9), response columns, annotator_id, notes` (key adds `sent_id, doc_id, topic, writer_role, condition, translator_model, extractor_model, gold_* (9), auto_match_* (9), constraint flags`) |

## 5. Lexical-overlap audit (shared vocabulary, measured)

The closed-domain extractor is a hand-built six-language lexicon
(`truthprint.multilingual`: 49–86 surface markers per language, 396 in total).
This audit measures how often a sentence contains at least one lexicon marker
of each field family in its language, matched exactly as the extractor matches
(lower-cased for en/de, space-padded negation markers). It is lexical overlap,
**not** extraction accuracy. Regenerate: `python3 scripts/audit_datasets.py --markdown`.
The paper reports this audit in Appendix Z and Table 54 and interprets it in the
section 8.4 failure-mode paragraph (unseen 0/800 = dictionary/pattern ceiling;
open-domain core6 paraphrase 0.042, full9 document 0.062 = LLM extractor
canonicalization limit on substituted open lexemes).

Lexicon marker counts: en 69, ko 57, hi 49, zh 66, ar 86, de 69.

| corpus | lang | n | agent | patient | pred. | neg. | time | modal. | attrib. | caus. | open-class any | any family | mean families |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| closed_en_source | en | 800 | 1.000 | 1.000 | 1.000 | 0.514 | 1.000 | 0.670 | 0.664 | 0.677 | 1.000 | 1.000 | 6.53 |
| closed_nllb_ko | ko | 800 | 0.823 | 0.953 | 0.855 | 0.520 | 1.000 | 0.526 | 0.664 | 0.439 | 0.988 | 1.000 | 5.78 |
| closed_nllb_hi | hi | 800 | 0.983 | 0.825 | 0.950 | 0.514 | 0.966 | 0.670 | 0.664 | 0.595 | 1.000 | 1.000 | 6.17 |
| closed_nllb_zh | zh | 800 | 0.896 | 0.922 | 0.849 | 0.514 | 0.895 | 0.490 | 0.664 | 0.444 | 0.999 | 1.000 | 5.67 |
| closed_nllb_ar | ar | 800 | 0.999 | 0.407 | 0.792 | 0.514 | 1.000 | 0.665 | 0.515 | 0.674 | 1.000 | 1.000 | 5.57 |
| closed_nllb_de | de | 800 | 1.000 | 0.999 | 0.856 | 0.514 | 0.999 | 0.438 | 0.664 | 0.676 | 1.000 | 1.000 | 6.14 |
| closed_nllb_en_roundtrip | en | 800 | 0.833 | 0.853 | 0.927 | 0.505 | 0.968 | 0.574 | 0.649 | 0.383 | 0.988 | 1.000 | 5.69 |
| **closed_nllb_pooled** | 6 cond. | 4800 | 0.922 | 0.827 | 0.872 | 0.513 | 0.971 | 0.560 | 0.636 | 0.535 | 0.996 | 1.000 | 5.84 |
| **unseen_template_stress_en** | en | 800 | 0.000 | 0.000 | 0.000 | 0.514 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.514 | 0.51 |
| open_domain_en_clean | en | 120 | 0.050 | 0.000 | 0.008 | 0.400 | 0.000 | 0.500 | 0.050 | 0.458 | 0.058 | 0.800 | 1.47 |
| open_domain_en_paraphrase | en | 120 | 0.033 | 0.000 | 0.008 | 0.108 | 0.000 | 0.258 | 0.058 | 0.200 | 0.042 | 0.525 | 0.67 |
| open_domain_en_edit | en | 120 | 0.042 | 0.000 | 0.017 | 0.400 | 0.000 | 0.517 | 0.075 | 0.492 | 0.058 | 0.842 | 1.54 |
| open_domain_transl_ko | ko | 120 | 0.033 | 0.000 | 0.008 | 0.433 | 0.000 | 0.367 | 0.342 | 0.567 | 0.042 | 0.883 | 1.75 |
| open_domain_transl_zh | zh | 120 | 0.050 | 0.000 | 0.017 | 0.417 | 0.000 | 0.375 | 0.375 | 0.417 | 0.067 | 0.833 | 1.65 |
| open_domain_transl_de | de | 120 | 0.050 | 0.000 | 0.000 | 0.375 | 0.000 | 0.325 | 0.367 | 0.358 | 0.050 | 0.808 | 1.48 |
| open_domain_transl_ar | ar | 120 | 0.050 | 0.000 | 0.075 | 0.233 | 0.000 | 0.350 | 0.292 | 0.433 | 0.125 | 0.725 | 1.43 |
| **open_domain_pooled_840** | pooled | 840 | 0.044 | 0.000 | 0.019 | 0.338 | 0.000 | 0.385 | 0.223 | 0.418 | 0.063 | 0.774 | 1.43 |
| seen_template_control_en | en | 800 | 1.000 | 1.000 | 1.000 | 0.514 | 1.000 | 0.670 | 0.664 | 0.677 | 1.000 | 1.000 | 6.53 |

Reading of the table (honest limits of the closed-domain results):

* Closed-domain sources match the lexicon on **all** open-class families
  (agent, patient, predicate 1.000) and on 6.53 of 8 families per sentence on
  average; the six-language NLLB translations still match 5.84/8. This is the
  shared-vocabulary dependence the paper declares in §8.1 and Limitations.
* On the **unseen-template stress** wording (same 800 facts, every open-class
  content word replaced out-of-inventory) all open-class families hit 0.000;
  the only surviving family is negation (0.514 — the stress keeps closed-class
  negation/number function words). The stress therefore measures the lexicon's
  coverage ceiling, not a defense.
* On the **open-domain** 840 texts the closed-domain lexicon matches open-class
  families on 6.3% of texts (0.0% patient; the few agent/predicate hits are
  incidental words such as "operator" or "fix"), and time 0.0%; what still
  matches is closed-class English function vocabulary (negation 0.338,
  causation 0.418, modality 0.385). The open-domain benchmark is read by
  independent LLM extractors, not by this lexicon.

## 6. Models, versions and snapshots

Recorded identifiers only (from `data/dataset_audit.json` → `models`). **No hosted
provider snapshot ID or hash is stored anywhere in the repository**: hosted
models are identified by the model-id string the client sent/recorded, and may
drift since collection. Public Hugging Face weights are identified by model id;
only three same-text runs store a run-time `git_sha` (repository commit, not a
model revision).

| Corpus | Role | Model identifier | Evidence in repository | Immutable snapshot recorded |
|---|---|---|---|---|
| `realmt_b2`, `edited_tamper`, `w4_kaggle_gpu`, `kgw_gpt2`, `same_text*` | translator | `facebook/nllb-200-distilled-600M` | `system` field of every transformation row; `run_meta.json` | No (model id only) |
| closed-domain sources | sentence generator | deterministic renderer (no model) | `truthprint.challenge.realize`, `scripts/make_realmt.py` | n/a (code, seeded) |
| `llm_edited_tamper` | reworder | `Qwen/Qwen2.5-0.5B-Instruct` | `scripts/eval_llm_edited_tamper.py` (`GEN_MODEL`) | No |
| `same_text` | generator | `Qwen/Qwen2.5-0.5B-Instruct` | `scripts/eval_same_text.py` | No |
| `same_text_qwen3b` | generator | `Qwen/Qwen2.5-3B-Instruct` | `run_meta.json` (git_sha `c8e012c`, transformers 5.20.2, torch 2.11.0+cu130, T4, seed 20261023) | No (repo commit + env recorded) |
| `same_text_qwen7b` | generator | `Qwen/Qwen2.5-7B-Instruct` | `run_meta.json` (git_sha `e78134b`, transformers 5.20.2, 2×T4) | No |
| `same_text_mistral7b` | generator | `mistralai/Mistral-7B-Instruct-v0.3` | `run_meta.json` (git_sha `22b7142`, transformers 5.20.2, 2×T4) | No |
| `same_text_official_kgw` | generator + official watermark | `Qwen/Qwen2.5-7B-Instruct` + `jwkirchenbauer/lm-watermarking` @ `8292251` (delta 2.0) | `run_meta.json` (git_sha `bb78368`, official commit + file hashes, torch 2.11.0+cu130, transformers 5.20.2, 2×T4) | No (official repo commit + file SHA-256 recorded) |
| `same_text_official_kgw_delta4` | generator + official watermark | `Qwen/Qwen2.5-7B-Instruct` + `jwkirchenbauer/lm-watermarking` @ `8292251` (delta 4.0) | `run_meta.json` (git_sha `ee9159c`, official commit + file hashes, torch 2.11.0+cu130, transformers 5.20.2, 2×T4) | No (official repo commit + file SHA-256 recorded) |
| `kgw_gpt2`, `w4_kaggle_gpu` | token-watermark generator | `gpt2` (124M) + self-contained KGW; `transformers` SynthID-Text | `scripts/eval_kgw_gpt2.py`; `impl` field of score rows | No |
| `open_domain` specs, paraphrase, translation, edit | drafter / attacker | `gemini-3.5-flash-lite` (hosted API) | `model` field of rows | No (hosted; may drift) |
| `open_domain` documents | writers | `openai/gpt-oss-120b` (60), `meta-llama/llama-3.3-70b-instruct` (60) | `writer_model` field | No (hosted/router) |
| `open_domain` extractions | extractor X1 (840), X2 (24), X3 (24) | `gemini-3.1-flash-lite`; `gemini-3.6-flash`; `nvidia/nemotron-3-ultra-550b-a55b:free` | `model` field | No (hosted; may drift) |
| `neural_defense` | neural frontends | `openai/gpt-4o-mini\|prov-schema-v1` (240), `meta-llama/llama-3.3-70b-instruct\|prov-schema-v1` (60), `local:Qwen/Qwen2.5-1.5B-Instruct\|prov-schema-v1` (600) | `model` field | No |

## 7. Licences (component scope — stated in `LICENSE.md`)

* **`code/` (MIT).** `code/LICENSE`, `code/pyproject.toml` (`license = {text = "MIT"}`),
  README badge `license-MIT` → `code/LICENSE`, `code/CITATION.cff` (`license: MIT`).
  The Python package `truthprint`, its scripts (`code/scripts/`), its tests
  (`code/tests/`) and the artifact builder in `tools/` are MIT licensed.
* **Original documentation, manuscript and project-authored data (Apache-2.0).**
  The repository-root `LICENSE.md` is the **Apache License 2.0** (added in commit
  `c5e0dcb`) and now opens with a **Component License Scope** notice that states
  the boundaries explicitly: the manuscript sources (`paper/`), this card,
  `README.md`, the `human_eval_packet/` documentation and blank sheets, and the
  project-authored benchmark and result data are Apache-2.0 unless a file says
  otherwise. This notice resolves the earlier ambiguity (a root licence with no
  scope note next to the MIT `code/LICENSE`); neither licence text was modified
  and `code/LICENSE` is unchanged.
* **NLLB-200-derived translations (CC-BY-NC-4.0).** The 4,800 + 4,800 + 4,800 + 2,400 + 600 NLLB translations
  are outputs of NLLB-200-distilled-600M, distributed under **CC-BY-NC-4.0**
  (non-commercial research use); they are not relicensed by this repository,
  and the paper states that the measured pipeline is therefore not a deployable
  commercial system (App. R, "Models, Data, and Licenses").
* **Hosted LLM outputs (provider terms).** Open-domain documents, paraphrases,
  translations, edits, cached extractions and cached neural-frontend outputs
  come from hosted models under their own terms (Google API terms, Llama 3.3
  Community License, and the respective open-model licences) and are not
  relicensed here.

## 8. Intended and discouraged uses

**Intended.** Reproducing and auditing every closed-domain number of the paper
without a GPU (lexicon extraction, ledger verification, id-free search, the
end-to-end FPR calibration, the same-text re-scoring, the contract-ablation and
paired-test analyses); reuse of the 800-fact template generator, the 120-sentence
open-domain benchmark and the blind TPH-050 packet for new provenance,
watermark-robustness or extraction studies; comparing typed-record attestation
against other provenance schemes on the same inputs.

**Discouraged / prohibited.** (i) Treating closed-domain rates (0.90–1.00
attribution, 0.998 tamper rejection, 0.0041–0.0046 FPR) as open-domain or
deployment accuracy — the extractor shares the corpus vocabulary (§5) and the
FPR is a closed-domain null. (ii) Presenting A1's LLM-assistant labels as human
annotations or reporting inter-annotator agreement from them — there are the returned human sheets
contain 100 rows from two named-independently coded volunteers. (iii) Filling in, simulating or imputing response cells of the
archival blind packet and reporting them as collected annotations. (iv) Claiming official
KGW/SemStamp comparisons: token-watermark arms are our own re-implementation /
`transformers` wrapper. (v) Using NLLB-derived text commercially (CC-BY-NC-4.0).
(vi) Using Truthprint corpus artefacts to accuse authors or make automated
disciplinary decisions (see Ethical Considerations of the paper).

## 9. Known biases and limitations of the data

* **Shared vocabulary by construction.** The closed-domain lexicon matches
  100% of sources on all open-class families and 99.6% of NLLB translations on
  at least one open-class family; unseen wording drops every open-class hit to
  0.000 (§5). The lexicon was committed before the NLLB outputs were added and
  never changed, but this cannot be shown inside an anonymized artifact.
* **One domain, one predicate.** 800 facts over 4 agents × 4 patients × 1
  predicate; 192 core6 values. There is no separate development split.
* **Open-domain text is LLM-written from LLM-drafted specs.** Gold records are
  declared specs, not human-validated; 28/120 clean sentences drift from their
  spec.
* **Single attack and extractor models in the full open-domain grid.** One
  extractor (X1) runs all 840 texts; X2/X3 run 24 texts on a six-sentence
  subset; one LLM produces all attacks.
* **Hosted-API drift.** Identifiers are model-id strings only (§6). Re-running
  open-domain generation/extraction may not reproduce the cached outputs.
* **LLM-assistant reference labels are not human labels.** One blinded LLM
  assistant (Claude; A1) scored the 50-sentence verification sheet; this is an
  LLM evaluation, never human annotation; agreement with the automatic contract
  match is weak (κ ≤ 0.10).
* **Human validation is collected but small and at ceiling.** Two independent
  non-author volunteers returned TPH-001…TPH-050 after submission (preservation
  50/50, field-cell inter-annotator agreement 449/450, κ=0.908; cell-level
  Krippendorff α=0.908, while the reported sentence-pooled α=0.043 mixes the
  nine fields into one unit; two cell disagreements; notes overlap on 7 rows).
  The pre-registered design precision (Wilson half-width 0.134 at n=50, p=0.5;
  McNemar minimum detectable imbalance 17.6 points at 20% discordance) makes
  this a protocol check, not a powered study; a third independent annotator and
  natural-language variants remain future work.

## 10. Loading and reuse

```python
import json

def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]

sources  = load_jsonl("paper/results/realmt_b2/01_source_items.jsonl")   # 50 docs, 800 facts
nllb     = load_jsonl("paper/results/realmt_b2/02_transformations.jsonl")  # 4,800 outputs
open_docs = load_jsonl("paper/results/open_domain/01_documents.jsonl")   # 120 sentences
extractions = load_jsonl("paper/results/open_domain/05_extractions.jsonl")  # 888 cached

# The 800 closed-domain English source sentences:
en_sources = {sid: text for doc in sources for sid, text in doc["watermarked_text"].items()}
# The six NLLB conditions of one sentence:
d1 = [r for r in nllb if r["sent_id"] == "D0001-s1"]
```

With Hugging Face `datasets` (the corpus is not published on the Hub; point at a
local clone or any mirror):

```python
from datasets import load_dataset

realmt = load_dataset("json", data_files={
    "source": "paper/results/realmt_b2/01_source_items.jsonl",
    "nllb": "paper/results/realmt_b2/02_transformations.jsonl",
})
open_domain = load_dataset("json", data_files={
    "specs": "paper/results/open_domain/00_specs.jsonl",
    "documents": "paper/results/open_domain/01_documents.jsonl",
    "paraphrases": "paper/results/open_domain/02_paraphrases.jsonl",
    "translations": "paper/results/open_domain/03_translations.jsonl",
    "edits": "paper/results/open_domain/04_edits.jsonl",
    "extractions": "paper/results/open_domain/05_extractions.jsonl",
})
```

Verify the release:

```bash
cd code && pytest -q tests/test_public_data.py tests/test_human_eval_protocol.py
python3 scripts/audit_datasets.py --check
(cd ../human_eval_packet && sha256sum -c checksums.sha256)
python3 ../human_eval_packet/build_blind_packet.py --check
```

## 11. What this card does not claim

* It does not claim a third independent human response exists: only the two reported human returns A/B comprise the 100 human-annotated rows. A1 and AI-assisted C are non-human references.
* It does not claim provider-level model reproducibility: no hosted snapshot
  ID or HF revision hash was recorded at collection time.
* It does not relicense model-derived text: `LICENSE.md` records the component
  scope (§7), while NLLB-derived translations remain CC-BY-NC-4.0 and hosted-LLM
  outputs remain under their providers' terms.
* It does not add any new experiment or number to the paper: every figure above
  comes from the committed files and is reproducible offline from the commands
  listed in §1 and §10.

## 12. Deployment preconditions checklist

These items are **assumptions, not results** of the paper. Each is a
precondition for any deployment or human-accuracy claim; none is established by
the committed experiments (paper App. W, "Remaining assumptions"; App. Y).

| # | Precondition | Requirement | State in this repository |
|---|---|---|---|
| 1 | **Nonce resolution** | Resolve a text to its `(key, nonce)` record without identifier collision; a bounded time-bucket search sets the number Q of tested key–nonce pairs (the tag term of the FPR bound is Q·2^−τ). | Not measured; deployment assumption (App. W). |
| 2 | **Replay registry** | Record issued `(key, nonce, contract)` entries and reject replayed tags; a ledger record must not be accepted twice. | Not implemented in this reference; deployment assumption (App. W). |
| 3 | **Corpus-specific `f_C`** | Re-estimate the contract-collision floor `f_C` for the deployment contract and text; `5.15×10^−3` (core6, collision entropy 7.29 bits) is this closed-domain 192-value contract's measured floor, not an open-domain accuracy. The end-to-end sentence bound is `q·f_C + Q·2^−τ`, with `q` from parser search. | Measured only for this benchmark (App. W; §5 lexical-overlap audit). |
| 4 | **Hosted model snapshot pinning** | Future runs must pin hosted models to immutable snapshot / revision IDs (or Hugging Face commit hashes) and log them with every output row. | **No hosted provider snapshot ID or HF revision hash was recorded** for the committed outputs (§6); identifiers are model-id strings only and may drift on re-query. |
| 5 | **Human adjudication** | Any human accuracy, agreement or inter-annotator κ claim requires returned sheets from independent annotators under the pre-registered protocol (App. Y, TPH-001–TPH-050); the A1 sheet is one LLM assistant, not a human rater. | **Two independent non-author volunteers returned TPH-001–TPH-050** (100 rows; preservation 50/50, field-cell inter-annotator agreement 449/450; κ=0.908, cell-level α=0.908, sentence-pooled α=0.043; §3.4; App. Y); the archival packet stays blank; n=50 at ceiling. |
| 6 | **In-text fallback statistic** | Calibrate the `k`-adjusted residual `z_corr` (or its empirical null) on the deployment's own carrier observations before using the fallback path. | Calibrated only on parsed template carrier observations (App. W-C); real carrier-bearing text not evaluated. |
