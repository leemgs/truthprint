# W4 Baseline Comparison — Kaggle/Colab Copy-and-Paste Procedure

The biggest main-track hurdle (W4): **a head-to-head comparison that runs official/real
baselines through the same real-MT pipeline**. It needs a GPU, so it is run in the
author's environment. No human annotation is needed.

## Procedure (about 10–20 minutes, GPU T4)
1. Kaggle → **New Notebook** (or Colab). In Settings:
   - **Internet: On**
   - **Accelerator: GPU T4**
2. Upload this repository's `handoff/Truthprint_W4_Baselines_Kaggle.ipynb`, or clone in
   the first cell:
   ```python
   !git clone --depth 1 https://github.com/leemgs/truthprint /kaggle/working/truthprint
   ```
   Then open the notebook file and click **Run All**.
3. The last cell creates `w4_results.zip`. Download it and send it to me.

## What is inside the zip
- `05_baseline_outputs.jsonl` — actual detector scores (KGW guaranteed, SynthID/SIR if possible).
- `baselines_real.md` / `.json` — scored head-to-head comparison table (TPR@1%FPR + AUC).
- `provenance.json` — Truthprint meaning-based provenance measurements on the same sources.

## When I receive the zip
- I will re-score with `eval_baselines_real.py` to finalize the CIs, and
- add a **real-data comparison table** to §Experimental Methodology in the paper
  (replacing the diagnostic simulation). By then Tables 5/6 diagnostic simulation have
  already moved to the appendix, so only this measured comparison remains in the body.

## Knobs
- `N_DOCS` (Cell 2): number of documents. More narrows CIs (50 recommended; fast on GPU).
- `MODEL_ID` (Cell 3): default `gpt2`. For more fluent text, switch to an instruct model
  (e.g., `Qwen/Qwen2.5-0.5B-Instruct`). The watermark-survival conclusion is independent of the model.
- MarkLLM (Cell 5): installation/API may vary by version. If it fails, KGW results are preserved.
  If you really need SynthID/SIR, send me the failure message — I will adapt the calls to that version.

## Why this closes W4
- The paper's diagnostic simulation (Appendix A) was a **proxy** explicitly marked "do not use for ranking."
- This procedure is **real LLM generation → real KGW watermark → real NLLB translation → real z-score detection**, measuring that the token-level signal collapses under translation and comparing side by side against Truthprint meaning-based provenance survival **at the same operating point** — the apples-to-apples real-data comparison reviewers ask for.
