# Cache schema audit — 50 committed JSONL response caches (W9)

- Files audited: **50** `*.jsonl` under `paper/results/` (133,168 rows total)
- Files with a per-row `model` field: **10 of 50** (the six the paper names plus the four 2B open-weight run files). Files with any identifier field (model/system/impl/extractor/translator/writer_model/writer): **19 of 50** (NLLB `system` on the translation caches, `impl` on baseline outputs, writer/extractor labels on the open-domain caches)
- Files carrying a response id / timestamp / revision or snapshot: (0/1/0 files; the one timestamp is the client-side UTC call time `ts` of the 2B raw-reply log, not a provider timestamp)
- Files whose rows do not share one key set: `same_text/generations.jsonl`, `same_text_mistral7b/generations.jsonl`, `same_text_qwen3b/generations.jsonl`, `same_text_qwen7b/generations.jsonl` (each is a generation cache whose `variant = none` rows add `valid`, `tries`, `first_text`; the token-watermark variant rows carry only the four common columns — documented structure, not a defect)
- Parse errors: none; NaN/Infinity lines: 0
- Regenerate: `python3 code/scripts/audit_cache_schemas.py` (deterministic; hashes and row counts are recomputed from the committed files).

| file | rows | bytes | sha256 (12) | cols | schema ok | model-id fields | provenance fields |
|---|---:|---:|---|---:|---|---|---|
| `edited_tamper/01_edited_items.jsonl` | 50 | 299609 | `0afeb2041ca0` | 5 | yes | — | — |
| `edited_tamper/02_transformations.jsonl` | 4800 | 1746489 | `e207cda083f8` | 9 | yes | system | — |
| `kgw_gpt2/05_baseline_outputs.jsonl` | 700 | 166073 | `86d7ca0e5bef` | 6 | yes | impl | — |
| `kgw_gpt2/generations.jsonl` | 100 | 30349 | `da86f3bbb8d5` | 3 | yes | — | — |
| `kgw_gpt2/translations.jsonl` | 600 | 218012 | `acec22903931` | 4 | yes | — | — |
| `llm_edited_tamper/generations.jsonl` | 800 | 118540 | `af99680287dd` | 3 | yes | — | — |
| `llm_edited_tamper/translations.jsonl` | 2400 | 402398 | `2befb83f395f` | 3 | yes | — | — |
| `neural_defense_cache.jsonl` | 300 | 114517 | `851260ce7b55` | 4 | yes | model | — |
| `neural_defense_cache_local.jsonl` | 600 | 237001 | `7390a33e5b7c` | 4 | yes | model | — |
| `neural_parser_llmmt_outputs.jsonl` | 96 | 60206 | `cd334e50afe4` | 7 | yes | — | — |
| `nllb_roundtrip_realdoc_outputs.jsonl` | 2130 | 861588 | `f91cb3becf59` | 6 | yes | — | — |
| `open_domain/00_specs.jsonl` | 12 | 30949 | `0867ff6d6ded` | 4 | yes | writer | — |
| `open_domain/01_documents.jsonl` | 120 | 59367 | `2df5a52d3ce6` | 7 | yes | writer_model | — |
| `open_domain/02_paraphrases.jsonl` | 120 | 25264 | `8058af4c0505` | 4 | yes | model | — |
| `open_domain/03_translations.jsonl` | 480 | 118993 | `74592ba437c8` | 6 | yes | model, translator | — |
| `open_domain/04_edits.jsonl` | 120 | 61275 | `ae6c5300ceb2` | 8 | yes | model | — |
| `open_domain/05_extractions.jsonl` | 888 | 427407 | `51d7b010e0ed` | 7 | yes | model, extractor | — |
| `realdoc_2b/data/01_documents.jsonl` | 120 | 52120 | `7d9564830138` | 12 | yes | — | — |
| `realdoc_2b/data/02_sentences.jsonl` | 1200 | 265095 | `87d4c5cb267a` | 5 | yes | — | — |
| `realdoc_2b/runs/03_paraphrases.jsonl` | 1200 | 311274 | `c1bc7c1353e1` | 6 | yes | model | — |
| `realdoc_2b/runs/04_translations.jsonl` | 4800 | 1249855 | `94b560eb9b3a` | 7 | yes | model, translator | — |
| `realdoc_2b/runs/05_extractions.jsonl` | 7070 | 3508263 | `9459fd35e99b` | 8 | yes | model, extractor | — |
| `realdoc_2b/runs/raw_responses.jsonl` | 1672 | 3307922 | `a14a71d8d68b` | 5 | yes | model | ts |
| `realmt_b2/01_source_items.jsonl` | 50 | 278901 | `1b2bd0cb22d0` | 4 | yes | — | — |
| `realmt_b2/02_transformations.jsonl` | 4800 | 1744459 | `c56e438021c6` | 9 | yes | system | — |
| `realmt_b2_legacy/01_source_items.jsonl` | 50 | 278748 | `d09f33b1fb22` | 4 | yes | — | — |
| `realmt_b2_legacy/02_transformations.jsonl` | 4800 | 1744164 | `c3c3fe9577c2` | 9 | yes | system | — |
| `same_text/first_translations.jsonl` | 621 | 103040 | `f5e52b022e02` | 3 | yes | — | — |
| `same_text/first_translations_extra.jsonl` | 414 | 82276 | `4b48c68b798e` | 3 | yes | — | — |
| `same_text/generations.jsonl` | 2400 | 520243 | `08191591da4c` | 7 | NO | — | — |
| `same_text/translations.jsonl` | 7200 | 1508934 | `f3fad6d35ec4` | 5 | yes | — | — |
| `same_text/translations_extra.jsonl` | 1600 | 318036 | `27a0b29282c6` | 3 | yes | — | — |
| `same_text_mistral7b/generations.jsonl` | 3200 | 669829 | `5950de411aa1` | 7 | NO | — | — |
| `same_text_mistral7b/translations.jsonl` | 16000 | 3583637 | `8f5a7d0c7dd5` | 5 | yes | — | — |
| `same_text_official_kgw/doc_scores.jsonl` | 600 | 133926 | `9eee87f9fee5` | 10 | yes | — | — |
| `same_text_official_kgw/generations.jsonl` | 1600 | 277074 | `63733c3f7fa2` | 4 | yes | — | — |
| `same_text_official_kgw/translations.jsonl` | 8000 | 1771974 | `458086b308cb` | 5 | yes | — | — |
| `same_text_official_kgw_delta4/doc_scores.jsonl` | 600 | 133977 | `734b441211e0` | 10 | yes | — | — |
| `same_text_official_kgw_delta4/generations.jsonl` | 1600 | 276863 | `b79c5e9db290` | 4 | yes | — | — |
| `same_text_official_kgw_delta4/translations.jsonl` | 8000 | 1770615 | `62496fc6f460` | 5 | yes | — | — |
| `same_text_qwen3b/first_translations.jsonl` | 5 | 1034 | `9be6ac6b63a7` | 3 | yes | — | — |
| `same_text_qwen3b/generations.jsonl` | 2400 | 527867 | `936d51342673` | 7 | NO | — | — |
| `same_text_qwen3b/translations.jsonl` | 12000 | 2649502 | `469f4811845b` | 5 | yes | — | — |
| `same_text_qwen7b/generations.jsonl` | 3200 | 658624 | `7f807270a439` | 7 | NO | — | — |
| `same_text_qwen7b/translations.jsonl` | 16000 | 3504397 | `862ba25f2639` | 5 | yes | — | — |
| `w4_kaggle_gpu/01_source_items.jsonl` | 50 | 186411 | `79b765657ee0` | 2 | yes | — | — |
| `w4_kaggle_gpu/02_transformations.jsonl` | 4800 | 1020500 | `c042f050d8fc` | 4 | yes | — | — |
| `w4_kaggle_gpu/05_baseline_outputs.jsonl` | 700 | 147112 | `00df177d8611` | 6 | yes | impl | — |
| `w4_kaggle_gpu/05_baseline_outputs_all.jsonl` | 1400 | 314218 | `7a1c9933bc18` | 6 | yes | impl | — |
| `w4_kaggle_gpu/06_synthid_outputs.jsonl` | 700 | 167106 | `ddbbb57395da` | 6 | yes | impl | — |

## Key-set groups of the four generation caches

- `same_text/generations.jsonl`
  - 1600 rows, 4 keys, extra: —, variants: kgw, synthid
  - 800 rows, 7 keys, extra: first_text, tries, valid, variants: none
- `same_text_mistral7b/generations.jsonl`
  - 2400 rows, 4 keys, extra: —, variants: kgw, synthid, unigram
  - 800 rows, 7 keys, extra: first_text, tries, valid, variants: none
- `same_text_qwen3b/generations.jsonl`
  - 1600 rows, 4 keys, extra: —, variants: kgw, synthid
  - 800 rows, 7 keys, extra: first_text, tries, valid, variants: none
- `same_text_qwen7b/generations.jsonl`
  - 2400 rows, 4 keys, extra: —, variants: kgw, synthid, unigram
  - 800 rows, 7 keys, extra: first_text, tries, valid, variants: none

## Columns per file

- `edited_tamper/01_edited_items.jsonl`: `doc_id`, `lang_src`, `facts`, `edited_field`, `watermarked_text`
- `edited_tamper/02_transformations.jsonl`: `transform_id`, `doc_id`, `sent_id`, `transform_type`, `direction`, `system`, `params`, `output_text`, `round_trip`
- `kgw_gpt2/05_baseline_outputs.jsonl`: `method`, `impl`, `doc_id`, `condition`, `watermarked`, `score`
- `kgw_gpt2/generations.jsonl`: `doc_id`, `watermarked`, `text`
- `kgw_gpt2/translations.jsonl`: `doc_id`, `watermarked`, `condition`, `text`
- `llm_edited_tamper/generations.jsonl`: `sent_id`, `doc_id`, `text`
- `llm_edited_tamper/translations.jsonl`: `sent_id`, `condition`, `text`
- `neural_defense_cache.jsonl`: `model`, `lang`, `text`, `fields`
- `neural_defense_cache_local.jsonl`: `model`, `lang`, `text`, `fields`
- `neural_parser_llmmt_outputs.jsonl`: `sent_id`, `lang`, `condition`, `domain`, `text`, `gold`, `pred`
- `nllb_roundtrip_realdoc_outputs.jsonl`: `dataset`, `lang`, `item_id`, `source`, `translation`, `back_translation`
- `open_domain/00_specs.jsonl`: `doc_id`, `topic`, `writer`, `specs`
- `open_domain/01_documents.jsonl`: `doc_id`, `sent_id`, `writer_role`, `writer_model`, `topic`, `gold`, `text`
- `open_domain/02_paraphrases.jsonl`: `doc_id`, `sent_id`, `model`, `text`
- `open_domain/03_translations.jsonl`: `doc_id`, `sent_id`, `translator`, `model`, `lang`, `text`
- `open_domain/04_edits.jsonl`: `doc_id`, `sent_id`, `model`, `field`, `old_value`, `new_value`, `text`, `gold_edited`
- `open_domain/05_extractions.jsonl`: `extractor`, `model`, `condition`, `sent_id`, `text`, `raw_ok`, `pred`
- `realdoc_2b/data/01_documents.jsonl`: `doc_id`, `title`, `pageid`, `revid`, `rev_timestamp`, `url`, `title_url`, `license`, `source`, `fetched_at`, `n_sentences`, `n_valid_sentences_in_article`
- `realdoc_2b/data/02_sentences.jsonl`: `doc_id`, `sent_id`, `sentence_idx`, `lang`, `text`
- `realdoc_2b/runs/03_paraphrases.jsonl`: `doc_id`, `sent_id`, `lang`, `text`, `model`, `raw_ok`
- `realdoc_2b/runs/04_translations.jsonl`: `doc_id`, `sent_id`, `lang`, `translator`, `text`, `model`, `raw_ok`
- `realdoc_2b/runs/05_extractions.jsonl`: `extractor`, `model`, `condition`, `sent_id`, `lang`, `text`, `raw_ok`, `pred`
- `realdoc_2b/runs/raw_responses.jsonl`: `ts`, `task`, `key`, `model`, `content`
- `realmt_b2/01_source_items.jsonl`: `doc_id`, `lang_src`, `facts`, `watermarked_text`
- `realmt_b2/02_transformations.jsonl`: `transform_id`, `doc_id`, `sent_id`, `transform_type`, `direction`, `system`, `params`, `output_text`, `round_trip`
- `realmt_b2_legacy/01_source_items.jsonl`: `doc_id`, `lang_src`, `facts`, `watermarked_text`
- `realmt_b2_legacy/02_transformations.jsonl`: `transform_id`, `doc_id`, `sent_id`, `transform_type`, `direction`, `system`, `params`, `output_text`, `round_trip`
- `same_text/first_translations.jsonl`: `sent_id`, `condition`, `text`
- `same_text/first_translations_extra.jsonl`: `condition`, `sent_id`, `text`
- `same_text/generations.jsonl`: `sent_id`, `doc_id`, `variant`, `text`, `valid`, `tries`, `first_text`
- `same_text/translations.jsonl`: `sent_id`, `doc_id`, `variant`, `condition`, `text`
- `same_text/translations_extra.jsonl`: `condition`, `sent_id`, `text`
- `same_text_mistral7b/generations.jsonl`: `sent_id`, `doc_id`, `variant`, `text`, `valid`, `tries`, `first_text`
- `same_text_mistral7b/translations.jsonl`: `sent_id`, `doc_id`, `variant`, `condition`, `text`
- `same_text_official_kgw/doc_scores.jsonl`: `condition`, `variant`, `doc_id`, `n_chars`, `z_score`, `num_tokens_scored`, `num_green_tokens`, `green_fraction`, `p_value`, `prediction_z4`
- `same_text_official_kgw/generations.jsonl`: `sent_id`, `doc_id`, `variant`, `text`
- `same_text_official_kgw/translations.jsonl`: `sent_id`, `doc_id`, `variant`, `condition`, `text`
- `same_text_official_kgw_delta4/doc_scores.jsonl`: `condition`, `variant`, `doc_id`, `n_chars`, `z_score`, `num_tokens_scored`, `num_green_tokens`, `green_fraction`, `p_value`, `prediction_z4`
- `same_text_official_kgw_delta4/generations.jsonl`: `sent_id`, `doc_id`, `variant`, `text`
- `same_text_official_kgw_delta4/translations.jsonl`: `sent_id`, `doc_id`, `variant`, `condition`, `text`
- `same_text_qwen3b/first_translations.jsonl`: `sent_id`, `condition`, `text`
- `same_text_qwen3b/generations.jsonl`: `sent_id`, `doc_id`, `variant`, `text`, `valid`, `tries`, `first_text`
- `same_text_qwen3b/translations.jsonl`: `sent_id`, `doc_id`, `variant`, `condition`, `text`
- `same_text_qwen7b/generations.jsonl`: `sent_id`, `doc_id`, `variant`, `text`, `valid`, `tries`, `first_text`
- `same_text_qwen7b/translations.jsonl`: `sent_id`, `doc_id`, `variant`, `condition`, `text`
- `w4_kaggle_gpu/01_source_items.jsonl`: `doc_id`, `facts`
- `w4_kaggle_gpu/02_transformations.jsonl`: `transform_id`, `sent_id`, `doc_id`, `output_text`
- `w4_kaggle_gpu/05_baseline_outputs.jsonl`: `method`, `impl`, `doc_id`, `condition`, `watermarked`, `score`
- `w4_kaggle_gpu/05_baseline_outputs_all.jsonl`: `method`, `impl`, `doc_id`, `condition`, `watermarked`, `score`
- `w4_kaggle_gpu/06_synthid_outputs.jsonl`: `method`, `impl`, `doc_id`, `condition`, `watermarked`, `score`
