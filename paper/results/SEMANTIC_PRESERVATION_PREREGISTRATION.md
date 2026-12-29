# R30 pre-registration — independent semantic-preservation checks and natural-text error decomposition

- Written **before any R30 result was computed**: 2026-12-29 ~15:20 KST.
- Baseline: the committed repository state at `main` `6d6574f`.
- Scope: `$0` only (local CPU, no paid API; **no K-EXAONE call**).
- All numbers in R30 result files come from these scripts run on the committed raw
  data; failures (download/model-load/memory errors, abstentions) are recorded in
  the result JSON instead of being dropped.

## 0. Sandbox resource facts that shaped the run (measured before the experiments)

The execution sandbox enforces **RLIMIT_FSIZE = 512 MiB per file**, **RLIMIT_DATA = 2 GiB**
and a 300 s CPU slice per process. Consequences, fixed here:

| model | licence | how it was obtained for R30 |
|---|---|---|
| `MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli` (English NLI) | MIT | already in local HF cache (368.9 MB safetensors, fp32) |
| `cross-encoder/nli-MiniLM2-L6-H768` (English NLI) | Apache-2.0 | already in local HF cache (328.5 MB safetensors, fp32) |
| `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` (multilingual NLI) | MIT | `model.safetensors` is 557,652,046 B (fp16) > 512 MiB cap -> fetched as **3 HTTP-range parts** (251,658,240 + 251,658,240 + 54,335,566 B, sha256 `65af59b1…72ed1e` of the concatenation) and each tensor copied weight-by-weight into a fp16 model; config/tokenizer from the same repo snapshot |
| `minishlab/potion-multilingual-128M` (static multilingual embedding, model2vec) | MIT | direct snapshot download (512,361,560 B < 512 MiB); loaded as fp32 (500,353 x 256) + its `tokenizer.json`, mean-pooled and L2-normalised |
| `facebook/nllb-200-distilled-600M` (CC-BY-NC-4.0) | CC-BY-NC-4.0 | **NOT runnable here**: the only weight file is a single 2,460,457,927 B `pytorch_model.bin` (region/full fetch failed with `OSError 27 File too large` at the 512 MiB cap) and cannot be held in the 2 GiB memory cap; quantized NLLB exports found on the Hub also have a single file > 512 MiB (`ct2-int8 model.bin` 622.6 MB; GGUF q4_k_m 789.3 MB). Recorded as a failed route; the **back-translation arm uses Opus-MT** (below) instead |
| `Helsinki-NLP/opus-mt-{ko,zh,de,ar}-en` (MarianMT, sentence-level MT) | Apache-2.0 (zh-en: Apache-2.0/CC-BY-4.0) | snapshot `pytorch_model.bin` 297.9-312.1 MB each; greedy decoding (`num_beams=1`, `max_new_tokens=120`) |

The NLLB unavailability is reported transparently in `nllb_roundtrip_realdoc.{json,md}`
(`nllb_attempt.status = "blocked_file_size_512MiB_and_2GiB_memory_cap"`); the measured
round-trip numbers are labelled as Opus-MT back-translation, not NLLB.

### Addendum A — inference precision modes (written before any NLI score was computed, ~15:35 KST)

The sandbox also caps CPU time at 300 CPU-s per process (measured: fp32
`DeBERTa-v3-base-mnli-fever-anli` 0.63 CPU-s per forward at 1 thread / 0.97 at 4
treads; fp16 `mDeBERTa-XNLI` 1.01 CPU-s per forward at 1 thread). Two precision
modes were fixed **before scoring** to fit this budget:

- `DeBERTa-v3-base-mnli-fever-anli` and `nli-MiniLM2-L6-H768`: loaded in fp32 from
the local cache and cast with `model.to(torch.bfloat16)` (CPU has `avx512_bf16`).
Sanity check on 6 probe pairs: bf16 vs fp32 max |prob diff| 0.0006 / 0.0001,
argmax agreement 6/6 each; throughput 0.27 / 0.057 CPU-s per forward.
- `mDeBERTa-v3-base-mnli-xnli`: the fp16 checkpoint is loaded weight-by-weight from
the 3 range parts and run in bfloat16 (same reason). Validation on 24 open-domain
translation pairs against the fp16 run: argmax agreement 24/24, mean |prob diff|
0.0051, max 0.183; sanity pairs identical decisions. (An int8 ONNX export,
`onnx/model_quantized.onnx`, was also tried and rejected as the primary: its
argmax disagreed with fp16 on 8/24 cross-lingual pairs.)
- The fp16 and bf16 probe values are recorded in the result JSONs under
`precision_notes`.

## 1. Definitions fixed in advance

- **NLI preservation**: for a pair (source, variant) the variant is *NLI-preserved* iff
  `P(entail | source -> variant) >= 0.5` **and** `P(entail | variant -> source) >= 0.5`
  (both directions, max_length 128, batch 8). Per-direction entail rates are also reported.
  Entailment index is read from each model's own `id2label`.
- **Embedding preservation (potion)**: cosine(source, variant) >= 0.80, computed on
  L2-normalised mean-pooled token embeddings. Mean/median cosines and calibration on
  altering pairs and negation pairs are reported.
- Rates carry Wilson 95% intervals; numbers rounded to 4-6 decimals.

## 2. T1-1 — natural-text error taxonomy (`paper/results/realdoc_2b_taxonomy.{json,md}`)

- Input: `paper/results/realdoc_2b/runs/05_extractions.jsonl` (all 7,070 rows, no sampling).
- Gold = clean-condition X1 record (as committed; extracted-record gold, not human labels).
- `complete-clean` set = the 1,200 clean sentences whose clean X1 core6 fields are all non-null
  (the 816 sentences of the audit probe).
- For each core6 field and each condition (clean, para, t1_ko, t1_zh, t1_de, t1_ar, translated-pooled)
  on the clean-complete sentences: `match` / `abstention` (pred field None, gold non-None) /
  `misread` (pred non-None and different) counts + match rate with Wilson CI.
- Separately: on the full translation pool (exclude convention, present rows), split reported
  core6 matches into (i) all six fields non-null in gold and equal ("clean-complete match")
  and (ii) matches where gold has >= 1 None field ("None-match").
- Sentence-level: share of translated sentences with any abstention, any misread, misread-only,
  neither; per condition.
- Same field decomposition for cat4 is reported (appendix table).

## 3. T1-4 — document threshold sweep (`paper/results/realdoc_2b_threshold_sweep.{json,md}`)

- Input: same realdoc_2b files; contracts cat4, cat6, core6, robust7, full9; thresholds t = 5..10
  (document attributed iff >= t of its 10 sentences authenticate).
- False pairs: distinct-rule query-document x wrong registered-document pairs under both
  committed missing-row conventions (`exclude`: 73,304 pairs; `nomatch`: 85,680 pairs); false
  pairs at each t, pooled over the 6 conditions.
- Document TPR (id-addressed verification): translated-pooled over the 4 translation conditions
  (present docs, exclude), plus per condition (clean, para, t1_ko, t1_zh, t1_de, t1_ar).
- Prediction before running: raising t to remove the core6 false pairs (max 8/10 -> t=9) costs
  cat4 document TPR; core6 doc TPR stays ~0. No result is withheld if it differs.

## 4. T2-1 — English paraphrase / attack NLI cross-check (`paper/results/nli_preservation_paraphrase.{json,md}`)

- Corpus: identical to committed `eval_paraphrase.py` (200 docs x 16 sentences, seed 20270201):
  reference = `challenge.realize(f, vbit, tbit)`, variants = `paraphrase.paraphrase_variants`
  for the 10 operators (`voice, time_reflow, verb_syn, time_syn, hedge, combo_benign, adv_verb,
  adv_time, adv_combo, alter`) + `novel_adaptive_variant` (`adv_novel`) = 11 operators,
  3,200 pairs each (35,200 total).
- Pre-registered sample: `idx = sorted(random.Random(20261229).sample(range(3200), 400))`,
  identical sentence positions for every operator -> **400 pairs x 11 = 4,400 pairs**.
- Models: `DeBERTa-v3-base-mnli-fever-anli` and `nli-MiniLM2-L6-H768`.
- Primary outputs per operator: both-direction entail rate (NLI-preserved), per-direction rates,
  and for `alter` the *pass rate* = share of single-field semantic changes that NLI calls
  preserved. Secondary: closed-lexicon core6 match (Truthprint authentication) of the same
  sampled variant texts vs the gold record, and its rate inside / outside the NLI-preserved subset.
- Prediction before running: benign ~high, adaptive high, alter pass rate low but non-zero
  (~15% single-field edits are not caught by NLI in the 40-fact probe).

## 5. T2-2/T2-3 + T4-4 — multilingual NLI / embedding on translations (`paper/results/nli_preservation_translations.{json,md}`)

Pairs = (English source sentence, translated sentence) from three committed sources:

| source | population | R30 sample |
|---|---|---|
| Wikipedia `realdoc_2b` (`02_sentences.jsonl`, `04_translations.jsonl`, non-null translations) | 4 languages x <= 1,200 | **100 per language** = 400: `random.Random(20261229).sample(sorted(sent_ids_with_translation), 100)` |
| Open-domain (`open_domain/01_documents.jsonl`, `03_translations.jsonl`) | 4 x 120 = 480 | **all 480** |
| Closed domain `realmt_b2` (`01_source_items.jsonl`, `02_transformations.jsonl` en->{ko,zh,de,ar}) | 4 x 800 = 3,200 | **100 per language** = 400, seed 20261229 |
| TPH-001..050 (`paper/results/human_validation_tph/KEY_DO_NOT_OPEN` is not needed; sources+translations from `open_domain` + `human_verification_50_key.csv` ids) | 50 (zh 13, ko 12, de 12, ar 13) | **all 50** |

- de/zh/ar pairs: `mDeBERTa-v3-base-mnli-xnli` both-direction entail (>=0.5).
- ko pairs: mDeBERTa-XNLI is not Korean-trained -> **Opus-MT ko->en back-translation -> English NLI**
  (`DeBERTa-v3-base-mnli-fever-anli`, both directions) is the ko preservation signal; potion cosine
  is reported for all four languages including ko.
- potion: cosine >= 0.80 (all four languages, all pairs of the four sources).
- Joint reading vs Truthprint: for the Wikipedia sample and the open-domain set, the committed
  core6/cat4 sentence match (from `05_extractions.jsonl`, X1, same sent_ids) is tabulated inside /
  outside the NLI-preserved subset ("meaning preserved but the closed/core extractor fails").
- TPH-50: per-item NLI/cosine next to the human labels (A 50/50 preserved) and the one blinded
  LLM assistant A1's 6 misses (A1 file in `KEY_DO_NOT_OPEN/A1_LLM_reference_labels.csv`), reported
  descriptively (n=50 ceiling; no inferential claim).

## 6. T1-3 — back-translation round trip (`paper/results/nllb_roundtrip_realdoc.{json,md}`)

- Back-translation model: Opus-MT `{ko,zh,de,ar}-en` (see §0), greedy, raw outputs saved in the JSON.
- Populations (round trip = source EN -> translation -> back-translated EN; compared with source EN):
  1. Open-domain 480 (all four languages, all 120 sentences);
  2. Wikipedia 100 per language = 400 (same sampled sent_ids as §5);
  3. Closed-domain `realmt_b2` 100 per language = 400 (same sample as §5, back-translated to English);
  4. Closed-domain committed NLLB round trip `en->ko->en` (800 rows, `02_transformations.jsonl`
     `roundtrip_translation`) — scored as an existing NLLB round-trip reference.
- Metrics per source/language: English NLI both-direction entail (DeBERTa-fever-anli primary,
  MiniLM sensitivity), potion cosine (roundtrip EN vs source EN), and the difference vs the
  direct translation's preservation rate from §5 (McNemar-style counts of pairs preserved/lost).
- Also reported: extraction recovery on the back-translated text is **not** run for Wikipedia
  (no new extractor call budget); closed-domain lexicon recovery is reported where the frozen
  Stage-2 English lexicon applies (`truthprint.multilingual.extract_invariants`, deterministic).

## 7. T4 — third annotator sheet (`downloads/2026-12-29-truthprint-annotator-c-sheet.csv`)

- Byte copy of `human_eval_packet/annotator_A_sheet.csv` with only `annotator_id` changed to
  `Annotator_C`; all response columns stay empty; no key, no gold, no previous answers.
- Checked: 50 rows, 0 filled response cells, no answer/key column, sha256 recorded.

## 8. Reporting rules

- Every table reports sample sizes and Wilson CIs where rates are given.
- No number enters the manuscript that is not produced by the scripts in `code/scripts/` and
  stored in `paper/results/`.
- `Limitations` may cite only numbers that also appear in body pages 1-8 (R29 rule); appendix-only
  numbers stay in the appendix.
