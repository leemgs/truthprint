# Official KGW arm on the same-text protocol: Qwen2.5-7B-Instruct (GPU T4 x2, R6 experiment 2A)

Pre-registered protocol: `paper/results/kgw_semstamp_official_r6_protocol.md`
(committed before measurement; Addendum A registers the exploratory delta=4.0
arm in `paper/results/same_text_official_kgw_delta4/`).

Official implementation: `jwkirchenbauer/lm-watermarking` @
`82922516930c02f8aa322765defdb5863d07a00e` (Apache-2.0),
`extended_watermark_processor.py` (`WatermarkLogitsProcessor` /
`WatermarkDetector`), gamma=0.25, **delta=2.0**, seeding_scheme=`selfhash`
(anchored_minhash_prf, h=4, hash key 15485863), select_green_tokens=True,
detector `normalizers=[]`, `ignore_repeated_ngrams=True`, z_threshold=4.0
(descriptive only). Not vendored: the kernel clones the official repo at that
commit (`run_meta.json` records the checkout SHA and file SHA-256).

Protocol identical to `eval_same_text_7b.py`: 50 committed `realmt_b2`
documents x 16 sentences = 800 source sentences, same rewrite prompt, generator
`Qwen/Qwen2.5-7B-Instruct` (fp16, 2x T4, batch 8), do_sample=True, top_k=0,
temperature=0.7, max_new_tokens=60, seed 20261023 with
`torch.manual_seed(seed + i)` before each arm per batch (official demo default
`--seed_separately=True`); two arms per sentence: `none` (unwatermarked,
tokenizer-matched null) and `kgw_official`; NLLB-200-distilled-600M
translations into ko, ar, de, zh, hi. Document = 16 sentences joined by a space,
tokenized by the generating tokenizer; the official detector z-score is the
statistic; the threshold is the `eval_same_text_7b.threshold_at_fpr` order
statistic on the 50 unwatermarked null documents of the same condition.

Run: Kaggle notebook `truthprint-r6-kgw` (`handoff/Truthprint_R6_OfficialKGW_Kaggle.ipynb`),
GPU T4 x2 with Internet On; torch 2.11.0+cu130, transformers 5.20.2,
git bb78368 (see `run_meta.json`). Wall-clock: generation 4,656 s (1,600
generations; the official self-salted processor dominates), translation 399 s
(8,000 rows), scoring 18 s; kernel total about 1.45 h of the weekly free GPU
quota.

Exploratory follow-up (Addendum A, delta=4.0): `paper/results/same_text_official_kgw_delta4/`
(same protocol, only delta raised to 4.0; clean TPR@1% 0.140, translation mean
0.032, still below the clean sanity bar).

Files:
- `generations.jsonl` — 1,600 rows (`none`, `kgw_official` x 800).
- `translations.jsonl` — 8,000 rows (2 variants x 800 x 5 languages).
- `same_text_official_kgw.json/.md` — scoring output and the pre-registered
  H2A-a verdict.
- `doc_scores.jsonl` — per document/arm/condition official detector output
  (z_score, num_tokens_scored, num_green_tokens, green_fraction, p_value,
  prediction_z4).
- `run_meta.json` — environment, official repo commit and file hashes.

Headline numbers (delta=2.0, pre-registered):
- **Verdict: `SANITY_FAIL_CLEAN_BELOW_0.80`** — clean document TPR@1%FPR
  = 0.060 [0.021,0.162] (z mean 0.683 pos vs 0.236 null; AUC 0.707; TPR@5%
  0.260; no document reaches the official fixed z>4.0), below the
  pre-registered sanity bar of 0.80. The translation-collapse PASS therefore
  is not awarded; translation numbers are descriptive.
- Translation conditions, document TPR@1%: ko 0.000, ar 0.060, de 0.020,
  zh 0.000, hi 0.000 (mean **0.016**); AUC 0.469–0.542 (at chance); TPR@5%
  0.000–0.080; z>4 0/50 everywhere.
- Diagnostics (same data): mean unique scored 4-grams per document 170 (clean,
  `ignore_repeated_ngrams=True`) — the templated sentences repeat 4-grams;
  612/800 sentence pairs (`none` vs `kgw_official`) are byte-identical because
  the 2.0 logit bias does not change the sampled token on the low-entropy
  template at temperature 0.7. Mean green fraction clean: 0.273 (pos) vs
  0.258 (null).
- The own-implementation KGW row of Table `tab:sametext7b` (clean TPR@1% 0.020,
  AUC 0.585) is a different stack and is not replaced by this run.

Reproduce scoring offline (needs torch + the official checkout; about 20 s on
GPU): `python3 code/scripts/eval_same_text_official_kgw.py paper/results/realmt_b2
--official-repo <lm-watermarking@8292251> --docs 50 --seed 20261023
--model Qwen/Qwen2.5-7B-Instruct --conds ko ar de zh hi
--work paper/results/same_text_official_kgw
--out paper/results/same_text_official_kgw/same_text_official_kgw --stage score`.
