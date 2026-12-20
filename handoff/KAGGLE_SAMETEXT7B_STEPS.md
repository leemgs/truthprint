# Same-text ≥7B matched-FPR run — Kaggle / Colab procedure

> **Status (2026-12-20): executed** on Kaggle GPU T4 x2 (batch notebook
> `truthprint-sametext-7b`; git e78134b4; generation 1,353 s, translation
> 698 s, scoring 92 s). Committed results: `paper/results/same_text_qwen7b/`
> (see its `README.md`). Headline: validation 1.000 (800/800 at draw 1); at a
> matched 1% FPR KGW, Unigram and SynthID-Text reach TPR 0.000-0.040 in every
> condition; Truthprint document attribution 0.860-1.000 with 0/50 false
> attributions.

This run answers the remaining same-text fairness items: a **7B-class generator**,
the context-free **Unigram** watermark alongside KGW and open SynthID-Text, and
TPR at **matched 1% and 5% FPR** operating points.

## Procedure (about 30–60 minutes on Kaggle GPU T4 x2)

1. Kaggle → **New Notebook** (or Colab). In Settings:
   - **Internet: On**
   - **Accelerator: GPU T4 x2** (recommended; a single P100/T4 also works via
     automatic 8-bit quantization)
2. Import the notebook
   `handoff/Truthprint_SameText7B_Kaggle.ipynb` (File → Import Notebook → Link,
   or upload the file), or clone the repository in the first cell. Colab works
   without changes: the setup cell detects `/kaggle/working` vs `/content`.
3. Run all cells in order (**Run All**). The notebook clones
   `https://github.com/leemgs/truthprint`, installs `sentencepiece`, `sacremoses`,
   `accelerate`, `bitsandbytes`, and runs
   `code/scripts/eval_same_text_7b.py` in three resumable stages:
   `generate` → `translate` → `score`.
4. The last cell creates `sametext_7b_results.zip` in the output panel
   (`/kaggle/working/sametext_7b_results.zip` or `/content/...`). Download it
   and send it back.

## What the notebook runs

- **Generator:** `Qwen/Qwen2.5-7B-Instruct` by default (Apache-2.0, no token
  needed). For `meta-llama/Llama-3.1-8B-Instruct`, accept the HF license and
  put `HF_TOKEN` in Kaggle secrets, then set `MODEL` in Cell 2 (the notebook
  uses a separate `sametext_8b` folder for it).
- **Sources:** the committed 50 documents × 16 sentences of
  `paper/results/realmt_b2` (same sources, prompt and seed `20261023` as the
  0.5B and 3B runs).
- **Four arms per sentence:** `none` (unwatermarked; Truthprint registers the
  facts and accepts a sample only if Stage-2 reads back the core6 record within
  4 draws), `kgw` (γ=0.25, δ=2), `unigram` (fixed keyed 25% vocabulary subset,
  δ=2), and `synthid` (open `transformers` SynthID-Text, tournament sampling,
  mean g-value detector).
- **Translation:** NLLB-200-distilled-600M into ko, ar, de, zh, hi.
- **Scoring:** thresholds calibrated on the 50 unwatermarked null documents at
  matched 1% and 5% FPR (order statistics), TPR with Wilson 95% CIs, ROC-AUC,
  TPR above max null, joint bootstrap CIs; Truthprint document attribution,
  sentence authentication, and id-free false attributions.

## Outputs in the zip

| File | What |
|---|---|
| `generations.jsonl` | 4 variants × 800 sentences (text, validity, draws to acceptance) |
| `translations.jsonl` | 5 languages × 4 variants × 800 sentences |
| `same_text_7b.json` / `.md` | Matched-FPR token-watermark table, Truthprint table, protocol metadata |
| `run_meta.json` | Model, git SHA, GPU, quantization, library versions, protocol settings |

## Knobs and troubleshooting

- `BATCH_SIZE` (Cell 2): default 8; lower to 4 on a single 16 GB GPU.
- `QUANT` (Cell 2): `auto` → fp16 on 2×T4 or ≥24 GB, 8-bit on a single 16 GB
  GPU; set `4bit` if memory is still tight.
- `N_DOCS` (Cell 2): increase only if you need a finer 1% FPR order statistic
  (with 50 nulls the 1% threshold equals the maximum null score, the same
  order statistic as "TPR above max null"; the 5% threshold is the third-largest).
- `CONDS` (Cell 2): reduce e.g. `['ko','de']` for a faster pilot.
- If a cell is interrupted, rerunning it resumes from the cached
  `generations.jsonl` / `translations.jsonl`.
- Re-scoring needs no GPU: unzip the results and run
  `python3 code/scripts/eval_same_text_7b.py paper/results/realmt_b2 --docs 50 --conds ko ar de zh hi --model Qwen/Qwen2.5-7B-Instruct --work <unzipped dir> --out <prefix> --stage score`
  (needs the tokenizer/config, no model weights).
