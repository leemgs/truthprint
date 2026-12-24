# R6 experiment 2A — official KGW (and, if feasible, official SemStamp) same-text arm: pre-registered protocol

- **Registered**: 2026-12-25 (Asia/Seoul). Committed to the repository `main` branch
  **before** any measurement of this arm was collected; the commit history (this
  protocol + runner + tests, then the results commit) is the registration
  record. Frozen files and their SHA-256 are listed in §7.
- **Reviewer requirement addressed**: R4 W5/Q4 — "Baselines are all own
  re-implementations; no official head-to-head … Fix: run at least one official
  implementation on the same text" and "Did you attempt one official KGW
  (tokenizer-matched null) or official SemStamp (encoder/region threshold)
  head-to-head?". The paper currently states (App. `app:baselinefidelity`) that
  official KGW/SemStamp implementations on the same text are untested because
  official KGW needs the official keyed hash and green-list fraction, the
  official sampling settings and a per-model tokenizer-matched null calibration
  of the detector threshold.
- **Ethics / honesty rules**: no fabricated value; every number comes from the
  official implementation's own output on the committed 50-document corpus;
  negative or partial results are reported as measured; the own-implementation
  tables of the paper (`tab:sametext7b` etc.) are not altered or replaced by
  this run. No paid API, no OpenReview access. Kaggle free quota only (2× Tesla
  T4, remaining weekly quota was 9.13 h at registration). Temporary Kaggle token
  `pickle-truthprint-r6-2a-20261224` is captured into vault `KAGGLE_API_TOKEN`,
  used only for this run, expired and deleted at the end;
  `pickle-vigil-2nd-family-20261221` and `KAGGLE_AUTH_CODE` are never touched.

## 1. Official implementation (frozen)

- Repository: `https://github.com/jwkirchenbauer/lm-watermarking` (Apache-2.0),
  pinned commit **`82922516930c02f8aa322765defdb5863d07a00e`** (2025-09-17).
- Files used (SHA-256 frozen in §7): `extended_watermark_processor.py`
  (the repository's "extended", recommended processor + `WatermarkDetector`),
  `alternative_prf_schemes.py`, `normalizers.py`, `LICENSE.md`.
- Generation: `extended_watermark_processor.WatermarkLogitsProcessor` with
  `vocab = list(tokenizer.get_vocab().values())` (exactly as the official
  `demo_watermark.py` call), **gamma = 0.25, delta = 2.0, seeding_scheme =
  "selfhash"** (= `ff-anchored_minhash_prf-4-True-15485863`: h = 4, self-salted,
  hash key 15485863), **select_green_tokens = True**. The processor is passed
  to Hugging Face `generate` through `LogitsProcessorList([processor])`.
- Detection: `extended_watermark_processor.WatermarkDetector` with the same
  gamma / delta / seeding_scheme / select_green_tokens, **normalizers = []**
  (the official demo default `--normalizers ""`), **ignore_repeated_ngrams =
  True** (the protocol's `--ignore-repeated-ngrams=True`), z_threshold = 4.0
  (recorded descriptively only; the primary threshold is calibrated below).
  The statistic is the detector's own document `z_score`
  (`_compute_z_score(green_count, T)` with T = number of unique scored n-grams).
- The official code is not vendored; `code/scripts/eval_same_text_official_kgw.py`
  imports it from the checkout given by `--official-repo` and records the
  checkout's `git rev-parse HEAD` and the file hashes in `run_meta.json`.
  On the Kaggle kernel the checkout is `git clone` of the repository and
  `git checkout 82922516930c02f8aa322765defdb5863d07a00e` (raising if the
  commit is not HEAD). `homoglyphs` and `scipy` are installed for the official
  module imports; no model or library version is otherwise changed.

## 2. Text protocol (identical to `eval_same_text_7b.py`)

- Sources: the first 50 documents × 16 sentences = **800 sentences** of
  `paper/results/realmt_b2/01_source_items.jsonl` (SHA-256 in §7), read by the
  same `eval_same_text_7b._read_sources`.
- Rewrite prompt: `eval_same_text.PROMPT` (unchanged).
- Generator: **`Qwen/Qwen2.5-7B-Instruct`**, chat template via
  `tokenizer.apply_chat_template(..., add_generation_prompt=True,
  return_tensors="pt", padding=True, return_dict=True)`, fp16 across 2× Tesla T4
  (`--quant auto` → `none` = fp16 when ≥2 GPUs), batch size **8**.
- Sampling: `do_sample=True, top_k=0, temperature=0.7, max_new_tokens=60`
  (identical to the 7B run); the decoded text is the first line, stripped.
- Seeding: for batch `i` (0, 8, …, 792) `torch.manual_seed(20261023 + i)` is set
  **before each arm's `generate` call** (the official demo's default
  `--seed_separately=True`: the same seed precedes the unwatermarked and the
  watermarked call), so the two arms of a batch start from the same random
  stream.
- Two arms per sentence (**800 generations each**):
  - `none`: unwatermarked sample — the tokenizer-matched null for threshold
    calibration;
  - `kgw_official`: sample with the official `WatermarkLogitsProcessor`.
- Translation: `eval_same_text_7b.translate` (NLLB-200-distilled-600M, same
  `NLLB` codes, batch size 16, max_length 160) translates all **1,600**
  generations into **ko, ar, de, zh, hi** = 8,000 translations. Conditions:
  `clean` (the English generation) + 5 translation conditions.
- Document: the 16 sentence texts of a document joined by a single space;
  tokenized by the generating tokenizer (`add_special_tokens=False`, the
  official `detect()` call path). 50 documents per arm and condition.

## 3. Primary endpoint and verdict (H2A-a, pre-registered)

For every condition c ∈ {clean, ko, ar, de, zh, hi}:

- positive scores: 50 document z-scores of the `kgw_official` arm;
- null scores: 50 document z-scores of the `none` arm (same generator,
  tokenizer, condition — tokenizer-matched null calibration);
- threshold at FPR α: the same order statistic as `eval_same_text_7b`
  (`threshold_at_fpr`: smallest t with P(null > t) ≤ α; with 50 nulls α=1% is
  the maximum null z-score, empirical FPR 0/50, and α=5% is the third-largest
  null z-score);
- **TPR@1%FPR** = fraction of the 50 positive documents with z > threshold,
  Wilson 95% CI; also reported: TPR@5%, joint bootstrap 95% CI (1,000 resamples
  of nulls and positives, seed 13), ROC-AUC, TPR above max null, mean/median z,
  fraction z > 4.0 (official fixed threshold, descriptive).

**Verdict (fixed before measurement)**:

| Condition | Verdict label |
|---|---|
| clean TPR@1% < 0.80 | `SANITY_FAIL_CLEAN_BELOW_0.80` — watermark sanity failed; translation numbers descriptive only |
| clean TPR@1% ≥ 0.80 **and** mean over the 5 translation conditions of TPR@1% ≤ 0.20 | `PASS_TRANSLATION_COLLAPSE_REPRODUCED` — "token watermarks die under translation" reproduced with the official implementation |
| clean ≥ 0.80 and 0.20 < mean ≤ 0.50 | `PARTIAL_0.20_TO_0.50` — report the measured per-condition rates and CIs without a collapse claim |
| clean ≥ 0.80 and mean > 0.50 | `NOT_REPRODUCED_MEAN_ABOVE_0.50` — the claim is weakened and the paper text must say so |

All 6 conditions are reported whether or not the verdict passes. Sample size is
not increased (same 50 committed documents) so the run is directly comparable
to Tables `tab:sametext7b` / `tab:sametext_mistral`.

## 4. SemStamp official arm (stretch, H2A-b) — pre-registered criterion and blocking rule

- If the remaining weekly GPU quota and session runtime allow cleanly after the
  KGW arm, attempt the official SemStamp implementation
  (`abehou/SemStamp`, commit `97db73d11fd80f376a02b0a604d500627622f7e6`;
  fallback `THU-BPM/MarkLLM` PyPI `markllm`), same 50-document corpus and
  translation conditions. Pre-registered criterion H2A-b: mean translation
  document TPR@1% ≤ 0.50 (with a null-calibrated threshold) supports "semantic
  watermarks also weaken under translation"; > 0.50 would require revising the
  comparison claim.
- If it cannot be completed cleanly inside the session, it is **not** run and
  the paper reports the exact environment barrier with numbers (e.g. pinned
  dependency versions, missing submodule, GPU/seed coupling, rejection-sampling
  runtime in the official `sampling.py`), as R4 explicitly allows ("if blocked,
  what environment barrier"). Custom code is never substituted and called
  official.

## 5. Analysis and reporting plan (fixed)

- Script: `code/scripts/eval_same_text_official_kgw.py` (`--stage generate |
  translate | score | all`), writing to `paper/results/same_text_official_kgw/`:
  `generations.jsonl`, `translations.jsonl`, `same_text_official_kgw.json`,
  `same_text_official_kgw.md`, `doc_scores.jsonl`, `run_meta.json`, README.md.
- Single look: all 800 generations, 8,000 translations and 6×100 document
  detections are scored once; no prompt/threshold change after seeing results.
- Paper integration: a new appendix subsection + table "Official KGW arm on
  the same-text protocol" (per-condition document z means, TPR@1%/5% with
  Wilson CI, AUC, joint CI, z>4) and one concise body sentence replacing the
  "official KGW … remain untested" wording where the KGW half is now measured
  (the SemStamp half keeps its status as measured/blocked). Existing
  same-stack tables keep their numbers unchanged.
- Deviations from this protocol (quota, runtime, errors) are listed in the
  results README and in the final report.

## 6. Cost

Kaggle T4×2 free quota only; expected ≈ 15–40 min generation (official
self-salted processor), ≈ 7 min translation (8,000), ≈ 5–15 min detection;
budget cap for the KGW kernel **≤ 3.5 GPU-hours** of the 9.13 h remaining.

## 7. Frozen files (SHA-256)

| File | SHA-256 |
|---|---|
| `code/scripts/eval_same_text_official_kgw.py` | `f685d8310ad6545016f9b7bec035a5feb6a24c53779ebdc7cc5e513679910082` |
| `code/tests/test_eval_same_text_official_kgw.py` | `a3f5940d999bc5b7ee04b8b4ebb5682ced7a50081528eaf6909312068b476b38` |
| `paper/results/realmt_b2/01_source_items.jsonl` (sources) | `1b2bd0cb22d00577792cfd00fefa499d06608e733b7ec3821eebda38c877a41b` |
| `code/scripts/eval_same_text_7b.py` (protocol reused: threshold, matched-FPR, translate) | `458f575c7f8d8c17cffdac3912d83435b460e927c0054c14bcb10aa26feeb56d` |
| `code/scripts/eval_same_text.py` (prompt, sources reader, roc_auc) | `281fe3e8b63c8c6bc69c3c3d5472d080611b23cb722349242bdd637e9ece4389` |
| official `extended_watermark_processor.py` @ `8292251` | `a07b845b5f483c4e12123f6b51dcb2f327b5c01e6a30899febd4fc71fd6b30bc` |
| official `alternative_prf_schemes.py` @ `8292251` | `f330a63b6994821e5dd2ae454d5dc5a473cb6fa912b2a2ffbe92253ad7355554` |
| official `normalizers.py` @ `8292251` | `ce1c25759f777fdb32a34f8feeba40266762bbe805dbdbbdbc0cb12fc68ae6ff` |

---

## Addendum A — exploratory delta=4.0 arm (registered 2026-12-25, after the pre-registered arm)

The pre-registered arm above (delta=2.0) was executed and scored once:
clean document TPR@1%FPR = 0.060 (AUC 0.707), mean translation TPR@1% = 0.016
(AUC 0.469–0.542), verdict `SANITY_FAIL_CLEAN_BELOW_0.80`. The official README
(`jwkirchenbauer/lm-watermarking`) notes that "models that are overconfident,
such as instruction-tuned models, may benefit from choosing a larger delta
value" and that a moderate delta in [0.5, 2.0] is the general default.

Before running it, we register one **exploratory, post-hoc** arm that changes
**only delta 2.0 → 4.0** (all other settings identical to §1–§2: official
commit `8292251`, gamma=0.25, seeding_scheme=selfhash, h=4, select_green_tokens
True, ignore_repeated_ngrams=True, normalizers=[], z_threshold=4.0; same 50×16
sources, prompt, sampling, seed and per-batch seeding).

- Runner: `code/scripts/eval_same_text_official_kgw.py` v2 adds `--delta`
  (default 2.0, the pre-registered value, unchanged; SHA-256
  `4be1bde58a80c5d24426425d036a9cf256b5510d225e06bd7d7ba66d7c076e3d`).
- Data: 800 `kgw_official` generations at delta=4.0 and a fresh 800 `none`
  null arm generated in the same session with the same seeding (the null does
  not depend on delta); NLLB-200-distilled-600M translations into ko, ar, de,
  zh, hi (4,000 new translations); results in a separate directory
  `paper/results/same_text_official_kgw_delta4/`.
- Analysis: identical to §3 (official detector document z, order-statistic
  threshold on the 50 null documents, TPR@1%/5% with Wilson 95% CI, joint
  bootstrap CI, ROC-AUC, z>4). Reported **only as exploratory**; it does not
  change the pre-registered verdict of §3.
- Exploratory reading: whether the same two-part criterion (clean TPR@1% ≥ 0.80
  and mean translation TPR@1% ≤ 0.20; > 0.50 non-reproduction) holds when the
  official delta is raised for the overconfident instruction-tuned generator.
  Also recorded: text-change rate relative to the `none` arm (identical sentence
  pairs) and the mean unique scored 4-grams per document.
