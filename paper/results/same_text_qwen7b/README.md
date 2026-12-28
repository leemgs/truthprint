# Same-text matched-FPR contrast on a 7B generator: Qwen2.5-7B-Instruct (GPU T4 x2)

Same protocol as the committed Qwen2.5-0.5B and 3B same-text controls
(`paper/results/same_text/`, `paper/results/same_text_qwen3b/`): the same 50
documents x 16 sentences of the `realmt_b2` corpus, the same prompt, seed
(20261023), sampling (top_k=0, temperature 0.7, max_new_tokens 60),
KGW (gamma 0.25, delta 2, key 15485863), SynthID-Text (`transformers`
tournament sampling, 5-gram, 30 keys, scored by the mean g-value), 4-draw
validation loop, and NLLB-200-distilled-600M translations into ko, ar, de, zh,
hi. New in this run (`code/scripts/eval_same_text_7b.py`): a >=7B generator, a
fourth, context-free **Unigram** watermark arm (fixed keyed 25% of the
vocabulary, delta 2, key 32452843), and TPR reported at **matched 1% and 5%
FPR** operating points, with thresholds calibrated on the 50 unwatermarked null
documents (order statistic; with 50 nulls the 1% cut is the maximum null score
and the 5% cut is the third-largest), Wilson 95% CIs, ROC-AUC, and a joint
bootstrap 95% CI over threshold calibration and positives.

Run: Kaggle notebook `truthprint-sametext-7b`
(`handoff/Truthprint_SameText7B_Kaggle.ipynb`, batch run on GPU T4 x2 with
Internet On), torch 2.11.0+cu130, transformers 5.20.2, git e78134b4 (see
`run_meta.json`; `quant: auto` selected fp16 across the two T4s). Wall-clock:
generation 1,353 s, translation 698 s, scoring 92 s (about 36 min; 2,173 s in
the stage runner).

Files:
- `generations.jsonl` - 4 variants x 800 sentences (unwatermarked/Truthprint
  arm `none`, `kgw`, `unigram`, `synthid`) with validity and draws to
  acceptance for the `none` arm (800/800 valid at draw 1).
- `translations.jsonl` - 5 languages x 4 variants x 800 sentences (16,000).
- `same_text_7b.json/.md` - main scoring, re-scored on CPU from the raw files
  above with
  `python3 code/scripts/eval_same_text_7b.py paper/results/realmt_b2 --docs 50 --tries 4 --seed 20261023 --model Qwen/Qwen2.5-7B-Instruct --conds ko ar de zh hi --work paper/results/same_text_qwen7b --out paper/results/same_text_qwen7b/same_text_7b --stage score`.
- `paper/results/matched_fpr_calibration.{json,md}` - derived calibration bounds for the 50-null thresholds
  (Clopper-Pearson 95% one-sided upper bound 5.8% at the 1% cut; exchangeability bound 1/51) and a
  pooled-null sensitivity check (unwatermarked documents of the 0.5B/3B/7B runs re-scored and pooled:
  150 nulls for clean/ko/ar/de, 100 for zh/hi; largest token-watermark TPR at the pooled 1% cut 0.040),
  from `code/scripts/eval_matched_fpr_calibration.py` (offline re-score; no model call).
- `same_text_7b_gpu_selfscore.json/.md` - the notebook's GPU self-score on the
  same outputs. KGW, Unigram and Truthprint scores are identical to the CPU
  re-score; SynthID-Text differs by a few documents at the chance level (mean
  g-values near 0.50; GPU self-score clean TPR@1% 0.020 [0.004,0.105], AUC
  0.552, translated 0.000-0.020, AUC 0.483-0.620; CPU re-score clean 0.000
  [0.000,0.071], AUC 0.494, translated 0.000-0.040, AUC 0.483-0.495), an
  effect of device floating-point ordering. Both are chance-level and the
  conclusion is unchanged.

Headline numbers (CPU re-score):
- Validation accepts 1.000 [0.995,1.000] of sentences (800/800 at draw 1, mean
  1.00 draws).
- Token watermarks at matched 1% FPR: KGW 0.020 [0.004,0.105] clean ->
  0.000-0.020 translated (AUC 0.585 -> 0.463-0.501); Unigram 0.040
  [0.011,0.135] clean -> 0.000-0.020 translated (AUC 0.539 -> 0.436-0.523);
  SynthID-Text 0.000 [0.000,0.071] clean -> 0.000-0.040 translated (AUC 0.494
  -> 0.483-0.495). Joint bootstrap 95% CI upper bounds at 1% FPR: KGW <= 0.10,
  Unigram <= 0.14, SynthID-Text <= 0.12.
- Token watermarks at matched 5% FPR: 0.040-0.060 clean and 0.000-0.080
  translated for all three methods (joint bootstrap 95% CI upper bounds
  <= 0.24 in clean, <= 0.20 translated).
- Truthprint (core6): document attribution 1.000 [0.929,1.000] clean and
  0.860-1.000 translated (KO 0.960, AR 0.860, DE 1.000, ZH 0.960, HI 1.000),
  0/50 false attributions in every condition; sentence authentication 1.000
  [0.995,1.000] clean and 0.588-0.845 translated (KO 0.654, AR 0.588, DE
  0.809, ZH 0.649, HI 0.845).
