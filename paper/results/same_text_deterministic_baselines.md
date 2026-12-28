# Deterministic robust-hash baselines on the same-text, same-generator runs

Local deterministic code (no model, no network) on the committed same-text runs (variant `none`, 800 sentences, 50 documents x 16; NLLB translations into ko/ar/de/zh/hi). Register = clean generated sentence; observe = its translation. Per-sentence threshold calibrated at 1% FPR on null sentence scores (300 x 16 draws per condition, same protocol as `eval_semantic_baselines.py`); a document is attributed when >= 50% of its 16 sentences verify (the paper's document rule). Wilson 95% CI.

## Qwen/Qwen2.5-7B-Instruct (`same_text_qwen7b`)

| Method | ko | ar | de | zh | hi |
|---|---|---|---|---|---|
| meaning-digest | 0.960 (sent 0.654, thr 0.000, nullFP 0/2450) | 0.860 (sent 0.588, thr 0.000, nullFP 0/2450) | 1.000 (sent 0.809, thr 0.000, nullFP 0/2450) | 0.960 (sent 0.649, thr 0.000, nullFP 0/2450) | 1.000 (sent 0.845, thr 0.000, nullFP 0/2450) |
| SimHash-token | 0.000 (sent 0.004, thr 0.625, nullFP 0/2450) | 0.000 (sent 0.003, thr 0.641, nullFP 0/2450) | 0.000 (sent 0.018, thr 0.625, nullFP 0/2450) | 0.000 (sent 0.009, thr 0.656, nullFP 0/2450) | 0.000 (sent 0.007, thr 0.625, nullFP 0/2450) |
| MinHash-char3 | 0.000 (sent 0.015, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.016, nullFP 0/2450) | 0.000 (sent 0.034, thr 0.141, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.016, nullFP 0/2450) |
| lexical-coverage | 0.000 (sent 0.036, thr 0.059, nullFP 0/2450) | 0.000 (sent 0.013, thr 0.091, nullFP 17/2450) | 0.020 (sent 0.175, thr 0.114, nullFP 15/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.014, thr 0.091, nullFP 30/2450) |
| exact-hash | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) |

Cells: document attribution (sentence TPR, sentence threshold, id-free null false document pairs / pairs); n_valid = 800 of 800.

Tamper rejection on 200 single-field challenge minimal pairs (pooled sentence 1% thresholds: meaning-digest 0.0, SimHash-token 0.64063, MinHash-char3 0.10938, lexical-coverage 0.09091, exact-hash 0.0):

| Method | tamper rejection [95% CI] |
|---|---|
| SimHash-token | 0.000 [0.000,0.019] |
| MinHash-char3 | 0.000 [0.000,0.019] |
| lexical-coverage | 0.000 [0.000,0.019] |
| exact-hash | 1.000 [0.981,1.000] |

## mistralai/Mistral-7B-Instruct-v0.3 (`same_text_mistral7b`)

| Method | ko | ar | de | zh | hi |
|---|---|---|---|---|---|
| meaning-digest | 0.640 (sent 0.504, thr 0.000, nullFP 0/2450) | 0.880 (sent 0.564, thr 0.000, nullFP 0/2450) | 1.000 (sent 0.715, thr 0.000, nullFP 0/2450) | 0.660 (sent 0.520, thr 0.000, nullFP 0/2450) | 0.800 (sent 0.576, thr 0.000, nullFP 0/2450) |
| SimHash-token | 0.000 (sent 0.003, thr 0.641, nullFP 0/2450) | 0.000 (sent 0.005, thr 0.656, nullFP 0/2450) | 0.000 (sent 0.011, thr 0.625, nullFP 2/2450) | 0.000 (sent 0.009, thr 0.641, nullFP 0/2450) | 0.000 (sent 0.007, thr 0.641, nullFP 0/2450) |
| MinHash-char3 | 0.000 (sent 0.001, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.059, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.049, thr 0.125, nullFP 1/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.095, thr 0.000, nullFP 0/2450) |
| lexical-coverage | 0.000 (sent 0.009, thr 0.000, nullFP 0/2450) | 0.020 (sent 0.125, thr 0.062, nullFP 13/2450) | 0.020 (sent 0.114, thr 0.083, nullFP 65/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.020 (sent 0.115, thr 0.067, nullFP 18/2450) |
| exact-hash | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) | 0.000 (sent 0.000, thr 0.000, nullFP 0/2450) |

Cells: document attribution (sentence TPR, sentence threshold, id-free null false document pairs / pairs); n_valid = 742 of 800.

Tamper rejection on 200 single-field challenge minimal pairs (pooled sentence 1% thresholds: meaning-digest 0.0, SimHash-token 0.64063, MinHash-char3 0.09375, lexical-coverage 0.07143, exact-hash 0.0):

| Method | tamper rejection [95% CI] |
|---|---|
| SimHash-token | 0.000 [0.000,0.019] |
| MinHash-char3 | 0.000 [0.000,0.019] |
| lexical-coverage | 0.000 [0.000,0.019] |
| exact-hash | 1.000 [0.981,1.000] |

Note: the tamper pairs are English challenge minimal pairs (the same-text run has no generated single-field edits), so tamper rejection is measured on template strings while translation survival is measured on LLM text.
