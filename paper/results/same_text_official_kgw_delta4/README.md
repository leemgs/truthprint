# Exploratory post-hoc official KGW arm at delta=4.0 (Addendum A)

Protocol: `paper/results/kgw_semstamp_official_r6_protocol.md` **Addendum A**
(committed as `ee9159c` before this run). Identical to the pre-registered
delta=2.0 arm (`paper/results/same_text_official_kgw/`) in everything except
**delta 2.0 -> 4.0**:

- official implementation `jwkirchenbauer/lm-watermarking` @
  `82922516930c02f8aa322765defdb5863d07a00e` (Apache-2.0), gamma=0.25,
  delta=4.0, seeding_scheme=`selfhash` (anchored_minhash_prf, h=4, key
  15485863), select_green_tokens=True, detector `normalizers=[]`,
  `ignore_repeated_ngrams=True`, z_threshold=4.0 (descriptive only);
- generator `Qwen/Qwen2.5-7B-Instruct` (fp16, 2x T4, batch 8), same 50x16
  rewrite sentences, seed 20261023, `torch.manual_seed(seed + i)` per batch and
  arm; arms `none` (unwatermarked null) and `kgw_official`; NLLB-200-distilled-600M
  translations into ko, ar, de, zh, hi; same document z-score, order-statistic
  thresholds on the 50 null documents and statistics.

Run: Kaggle notebook `truthprint-r6-kgw-delta4`
(`handoff/Truthprint_R6_OfficialKGW_Delta4_Kaggle.ipynb`), GPU T4 x2 with
Internet On; torch 2.11.0+cu130, transformers 5.20.2, git ee9159c (same runner
as the primary arm plus the `--delta` option; `run_meta.json`). Wall-clock:
generation 4,474 s, translation 363 s, scoring 16 s; about 1.4 h (2.9 GPU-h of
the weekly quota).

Files: `generations.jsonl` (1,600 = 800 x 2 arms), `translations.jsonl`
(8,000 = 1,600 x 5 languages), `doc_scores.jsonl` (600 = 6 conditions x 2
variants x 50 documents), `same_text_official_kgw_delta4.json/.md`,
`run_meta.json`, `README.md`.

Exploratory result (NOT the pre-registered endpoint; does not change the
pre-registered verdict of the delta=2.0 arm):
- clean document TPR@1%FPR **0.140** [0.070,0.262] (z mean 0.870 pos vs 0.236
  null; AUC 0.757; TPR@5% 0.360; max z 3.03; no document reaches z>4.0);
- translation document TPR@1%: ko 0.000, ar 0.080, de 0.020, zh 0.000,
  hi 0.060 (mean **0.032**); AUC 0.404-0.535 (at chance); z>4 0/50 everywhere;
- same two-part reading: clean sanity bar (>=0.80) still not met, so
  **SANITY_FAIL_CLEAN_BELOW_0.80** (exploratory); the translation numbers are
  again at chance.

Diagnostics (same data):
- the unwatermarked `none` arm reproduces the primary arm exactly (800/800
  sentence texts and 50/50 null z per condition are identical);
- raising delta 2.0 -> 4.0 moves the clean signal only modestly: mean green
  fraction 0.2726 -> 0.2786 (null 0.2577), mean z 0.683 -> 0.870, clean TPR@1%
  0.060 -> 0.140, AUC 0.707 -> 0.757; 653/800 `kgw_official` sentences are
  identical between the two deltas, and 486/800 pairs are byte-identical to the
  null arm (612/800 at delta=2.0); mean unique scored 4-grams 171.8 (clean).
- `code/scripts/diag_selfhash_delta.py --official-repo <checkout>` (CPU,
  synthetic V=2000, 300 steps, T=0.7) shows the processor is active and delta
  raises the green fraction on synthetic logits -- flat: 0.232 (delta 0) ->
  0.626 (2.0) -> 0.963 (4.0); moderate N(0,3): 0.219 -> 0.690 -> 0.946 --
  while one dominant logit (+10) pins it at 0.266 (delta 0 and 2.0) and 0.313
  (delta 4.0). The tiny clean effect on the rewrite sentences is therefore the
  low spike entropy of this templated text (official README: strength is
  proportional to spike entropy and exp(delta)), not an inactive processor.
