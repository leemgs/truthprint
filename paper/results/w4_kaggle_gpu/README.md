# W4 real-data head-to-head — Kaggle GPU T4 run (2026-12-19)

Raw output of the shipped notebook `handoff/Truthprint_W4_Baselines_Kaggle.ipynb`
(see `handoff/KAGGLE_W4_STEPS_KO.md`, schema in `handoff/W4_SCHEMA_KO.md`), run on
Kaggle with Accelerator **GPU T4 x2** and Internet **on**. Unlike the earlier GPU
run, this run saved its generations' translations, detector scores and provenance
so every row can be re-scored from the released files.

## Protocol (as shipped in the notebook, cells 1–6)

* Source corpus: `N_DOCS=50` documents x `SENTS=16` template facts, `random.Random(20)`
  (`01_source_items.jsonl`); one English realization per fact is the sentence text.
* KGW token watermark: self-contained green-list processor on GPT-2 (124M),
  `gamma=0.25`, `delta=2.0`, sampling `top_k=50`, `max_new_tokens=60`, prompt
  `"Write a short factual incident report.\n"`; for each document one watermarked
  and one unwatermarked (null) generation (cell 3, 101.9 s on T4).
* Translation: NLLB-200-distilled-600M (`facebook/nllb-200-distilled-600M`) into
  `rt` (EN->KO->EN), `ko`, `hi`, `zh`, `ar`, `de` (cell 4, 600.4 s on T4);
  `clean` is the untranslated generation.
* Detection: KGW z-score under the GPT-2 tokenizer (cell 5). Decision threshold
  calibrated at 1% FPR on the 350 unwatermarked scores (`threshold = 2.3635`).
* Truthprint provenance on the same source corpus: the 800 sentences are translated
  into the six conditions (4,800 texts, cell 6, 2,104.2 s on T4) and scored with
  `code/scripts/eval_provenance.py` (`provenance.json`: core6 / robust7 / full9).

Session length ~1 h 25 min on the T4 x2 accelerator (quota used ~4 h of 30 h).

## Files

| File | Rows | What |
|---|---|---|
| `01_source_items.jsonl` | 50 | Source facts (50 docs x 16 sentences) |
| `02_transformations.jsonl` | 4,800 | NLLB translations of the source sentences (6 conditions) |
| `05_baseline_outputs.jsonl` | 700 | KGW records: 50 docs x 7 conditions x watermarked? |
| `06_synthid_outputs.jsonl` | 700 | SynthID-Text arm via the `transformers` implementation (see note) |
| `05_baseline_outputs_all.jsonl` | 1,400 | `05` + `06` (what the notebook's last cell scored) |
| `provenance.json` | — | Meaning-digest provenance on the same corpus (core6/robust7/full9) |
| `baselines_real.json` / `.md` | — | `eval_baselines_real.py` scoring of `05_baseline_outputs.jsonl` + `provenance.json` |

## Re-score

```bash
cd code
python3 scripts/eval_baselines_real.py ../paper/results/w4_kaggle_gpu/05_baseline_outputs.jsonl \
    --truthprint ../paper/results/w4_kaggle_gpu/provenance.json --fpr 0.01 \
    --out ../paper/results/w4_kaggle_gpu
```

## Results

KGW TPR@1%FPR (Wilson 95% CI) and ROC-AUC (bootstrap 95% CI), 50 documents per
condition; Truthprint core6 sentence TPR and document attribution (Wilson CI) on
the same 50-document corpus (operating FP = contract-collision floor, ~5e-3 core6).

| Condition | KGW TPR [CI] | KGW AUC [CI] | TP sent. TPR [CI] | TP doc. attr. [CI] |
|---|---|---|---|---|
| clean | 1.000 [0.929,1.000] | 1.000 [1.000,1.000] | --- | --- |
| rt | 0.260 [0.159,0.396] | 0.836 [0.756,0.903] | 0.791 [0.762,0.818] | 1.000 [0.929,1.000] |
| ko | 0.060 [0.021,0.162] | 0.583 [0.468,0.684] | 0.748 [0.716,0.776] | 1.000 [0.929,1.000] |
| hi | 0.060 [0.021,0.162] | 0.415 [0.308,0.536] | 0.955 [0.938,0.967] | 1.000 [0.929,1.000] |
| zh | 0.000 [0.000,0.071] | 0.530 [0.424,0.644] | 0.615 [0.581,0.648] | 0.880 [0.762,0.944] |
| ar | 0.000 [0.000,0.071] | 0.433 [0.329,0.551] | 0.541 [0.507,0.576] | 0.660 [0.522,0.776] |
| de | 0.020 [0.004,0.105] | 0.459 [0.352,0.575] | 0.826 [0.798,0.851] | 1.000 [0.929,1.000] |

The seeded CPU re-run of the identical KGW protocol (`paper/results/kgw_gpt2/`,
`scripts/eval_kgw_gpt2.py`, 50 documents) gives clean 0.980 -> 0.020-0.300
translated (AUC 0.997 clean, 0.472-0.878 translated), consistent with this run.

## SynthID-Text / SIR note

The notebook's optional MarkLLM block did not install on Kaggle
(`pip install markllm` failed building Pillow from source; `ModuleNotFoundError`),
so MarkLLM SynthID/SIR were not run. As a recovery attempt, SynthID-Text was run
through the `transformers` 5.20.2 implementation
(`SynthIDTextWatermarkingConfig(keys=<30 keys>, ngram_len=5)`, tournament/g-value
logits processor) on the same GPT-2 protocol (same prompt, `top_k=50`, 60 tokens,
50 watermarked + 50 unwatermarked generations), translated by the same NLLB
system, and scored with the mean g-value (`06_synthid_outputs.jsonl`).

That arm shows **no g-value signal above chance**: mean g-value 0.499 (watermarked)
vs 0.501 (unwatermarked) on clean text, TPR@1%FPR 0.000 in every condition, ROC-AUC
0.415-0.583 (clean 0.449). A diagnostic with `top_k=0, temperature=0.7` (25 docs)
also showed no shift (watermarked 0.499 vs null 0.502; 8/25 wins), while
`debug_mode=True` confirmed the processor is applied (uniform-logit generation).
The same implementation did give a weak clean-text signal on Qwen2.5-0.5B
(`paper/results/same_text_nllb.json`, clean AUC 0.87), so the null on GPT-2 is
reported as an implementation/detector limitation, not as a SynthID robustness
result; this row is not used as a SynthID baseline in the paper.
