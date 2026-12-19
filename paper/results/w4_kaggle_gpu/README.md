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
* Stochasticity: this run was produced before the notebook pinned seeds, so the 100
  GPT-2 generations and the 350-score null pool are one draw. The revised notebook
  (`SEED = 20261220`, per-document seeds) now pins them, writes the generations to
  `03_generations.jsonl` and the git SHA + config hash to `run_config.json`; this
  run's generations were not saved, only their translated scores.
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
| `robustness.json` | — | calibration-aware robustness summary (see below) |

## Re-score

```bash
cd code
python3 scripts/eval_baselines_real.py ../paper/results/w4_kaggle_gpu/05_baseline_outputs.jsonl \
    --truthprint ../paper/results/w4_kaggle_gpu/provenance.json --fpr 0.01 \
    --out ../paper/results/w4_kaggle_gpu
```

## Run-to-run stability (`robustness.json`)

`eval_baselines_real.py` now also writes `robustness.json` next to the table.
Recomputed from the released raw scores (1000 bootstrap resamples, seed 13):

* **Empirical 1% FPR threshold is an order statistic.** With 350 pooled null
  scores the cutoff is the fourth-largest null score (`2.3635`); resampling the
  null pool gives a bootstrap 95% interval `[2.088, 3.037]` (median `2.364`).
* **Joint bootstrap CI.** Resampling both the null pool (recomputing the
  threshold) and the positives gives the RT TPR@1%FPR 95% CI `[0.06, 0.44]`
  (Wilson CI at the fixed threshold: `[0.159, 0.396]`).
* **Threshold-free metrics.** ROC-AUC: clean 1.000, RT 0.836 [0.756, 0.903],
  KO–DE 0.415–0.583. PR-AUC: clean 1.000, RT 0.854 [0.787, 0.913], KO–DE
  0.456–0.616.
* **Secondary operating point (5% FPR, threshold 1.687).** TPR: clean 1.000,
  RT 0.460 [0.330, 0.596], KO 0.140, HI 0.180, ZH 0.040, AR 0.020, DE 0.100.
* **Fixed theoretical thresholds.** One-sided z = 2.326 (1% under N(0,1)) gives
  exactly the empirical-threshold TPRs (clean 1.000, RT 0.260, KO/HI 0.060,
  ZH/AR 0.000, DE 0.020); z = 1.645 (5%) gives RT 0.460 and KO–DE 0.020–0.180.
* **Threshold sensitivity.** Moving the cutoff from 2.36 to 1.90 raises RT TPR
  from 0.260 to 0.420 but leaves KO–DE at 0.020–0.120; at 1.5 RT is 0.520.
* **Paired exact McNemar (same 50 documents, empirical threshold).** RT vs. KO/HI
  p = 0.013 (12 vs. 2 discordant), vs. DE p = 0.002 (13 vs. 1), vs. ZH/AR
  p < 0.001 (13 vs. 0).
* **Seeded CPU re-run** (`paper/results/kgw_gpt2/robustness.json`): threshold
  2.829 [2.487, 3.184], RT TPR@1%FPR 0.300 (joint CI [0.14, 0.42]), TPR@5%FPR
  0.540, ROC-AUC 0.878, PR-AUC 0.860, direct translations TPR@5%FPR 0.02–0.10.
* **Earlier GPU run** recorded in `kgw_gpt2/kgw_summary.json` (raw scores not
  saved): clean 0.960, RT 0.380, KO/HI 0.040, ZH 0.020, AR 0.000, DE 0.080.

The three protocol runs (RT 0.260, 0.300, 0.380) show that the collapse after
real translation is invariant while the exact RT TPR@1%FPR value is a noisy
sample (50 documents → 0.02 TPR steps; unseeded GPT-2 sampling; order-statistic
threshold). A rerun of the notebook before the seed revision therefore redraws
both the positives and the null pool and is expected to produce a somewhat
different KGW row while the deterministic Truthprint core6 row (0.541–0.955)
reproduces exactly. Compare reruns at the same threshold rule and report AUC,
PR-AUC and the 5% FPR operating point alongside any single 1% FPR number.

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
