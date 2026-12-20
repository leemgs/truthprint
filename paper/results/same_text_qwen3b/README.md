# Same-text scale-up: Qwen2.5-3B-Instruct (GPU T4)

Identical protocol to the committed Qwen2.5-0.5B same-text control
(`paper/results/same_text/`): the same 50 documents x 16 sentences of the
`realmt_b2` corpus, the same prompt, seed (20261023), sampling (top_k=0,
temperature 0.7, max_new_tokens 60), KGW (gamma 0.25, delta 2, key 15485863),
SynthID-Text (`transformers` tournament sampling, 5-gram, 30 keys, scored by the
mean g-value), 4-draw validation loop, and NLLB-200-distilled-600M translations.
The only change is the generator (`--model Qwen/Qwen2.5-3B-Instruct`) and five
target languages (ko, ar, de, zh, hi instead of ko, ar, de).

Run: Kaggle notebook `truthprint-sametext-3b`
(`handoff/Truthprint_SameText_Kaggle.ipynb`), GPU Tesla T4, torch 2.11.0+cu130,
transformers 5.20.2, git c8e012cc (see `run_meta.json`). Wall-clock: generation
766 s, translation 579 s, scoring ~100 s.

Files:
- `generations.jsonl` - 3 variants x 800 sentences (unwatermarked/Truthprint arm,
  KGW, SynthID-Text) with validity and draws to acceptance for the none arm.
- `translations.jsonl` - 5 translations x 3 variants x 800 sentences.
- `first_translations.jsonl` - first sample of the 1 sentence accepted at draw 2-4.
- `same_text.json/.md` - main scoring (TPR above max null = empirical FPR 0/50,
  ROC-AUC; Truthprint document attribution and sentence authentication).
  Re-scored on CPU from the raw files above with
  `python3 scripts/eval_same_text.py ../paper/results/realmt_b2 --docs 50 --tries 4 --seed 20261023 --model Qwen/Qwen2.5-3B-Instruct --conds ko ar de zh hi --work ../paper/results/same_text_qwen3b --out ../paper/results/same_text_qwen3b/same_text --stage score`.
  KGW and Truthprint scores are identical to the notebook's GPU self-score;
  SynthID-Text differs by a few documents at the chance level between the GPU
  self-score (clean TPR 0.080 [0.032,0.188], AUC 0.659; translated 0.020/0.000)
  and this CPU re-score (clean 0.020, AUC 0.508; translated 0.000-0.060), an
  effect of device floating-point ordering on mean g-values. Both are
  chance-level and the conclusion is unchanged.
- `same_text_noresample.json/.md` - Truthprint on the first sample only.
- `same_text_diagnosis.json/.md` - deterministic gap diagnosis
  (`scripts/eval_same_text_diagnosis.py`), identical on Kaggle and locally.

Headline numbers: validation accepts 1.000 of sentences (799/800 at draw 1,
mean 1.00 draws); KGW 0.140 clean -> 0.000-0.040 translated (AUC 0.488-0.613);
SynthID-Text 0.020-0.060 clean -> 0.000-0.060 (AUC 0.458-0.544); Truthprint
document attribution 1.000 clean and 0.880-1.000 translated (0/50 false
attributions), sentence authentication 0.588-0.875, and the same 0.880-1.000
on single first samples.
