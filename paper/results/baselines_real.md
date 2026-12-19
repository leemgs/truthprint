# Real head-to-head baseline comparison on real MT (W4)

Produced by the shipped W4 notebook `handoff/Truthprint_W4_Baselines_Kaggle.ipynb`
(Kaggle GPU T4, 2026-12-19; generations, translations, provenance and raw detector
scores under `paper/results/w4_kaggle_gpu/`) and scored with
`code/scripts/eval_baselines_real.py`. A self-contained KGW token watermark
(Kirchenbauer 2023) is embedded during generation via logit biasing on GPT-2
(`gamma=0.25`, `delta=2.0`, `top_k=50`, 60 new tokens, one watermarked and one
unwatermarked generation per document), the output is machine-translated by real
NLLB-200-distilled-600M into six conditions, and each method is detected on the
translated text. TPR is reported at a 1% FPR threshold calibrated per method on its
null (unwatermarked) population (350 scores; threshold 2.364). Truthprint's
meaning-digest scheme is shown at its own measured operating point
(contract-collision floor, not a tunable threshold); its rows are the committed
4,800-translation core6 run. This is the real-data replacement for the diagnostic
simulator, which must not be used to rank methods. The seeded CPU re-run
(`scripts/eval_kgw_gpt2.py`, `paper/results/kgw_gpt2/`) reproduces the KGW row.

| Method | clean | EN round-trip | EN->KO | EN->HI | EN->ZH | EN->AR | EN->DE |
|---|---|---|---|---|---|---|---|
| KGW, W4 GPU notebook run (50 docs) | 1.000 | 0.260 | 0.060 | 0.060 | 0.000 | 0.000 | 0.020 |
| KGW, CPU re-run (50 docs) | 0.980 | 0.300 | 0.020 | 0.020 | 0.020 | 0.040 | 0.040 |
| Truthprint (meaning-digest, core6): document attribution | --- | 0.980 | 0.940 | 1.000 | 0.940 | 0.900 | 1.000 |
| Truthprint (meaning-digest, core6): sentence TPR | --- | 0.720 | 0.684 | 0.901 | 0.666 | 0.619 | 0.850 |

W4 GPU run with CIs (Wilson 95% for TPR / Truthprint, bootstrap 95% for ROC-AUC):
the KGW row is TPR@1%FPR [CI] and ROC-AUC [CI] per condition; the Truthprint rows
are the same run's core6 provenance on the same 50-document / 800-sentence source
corpus (`paper/results/w4_kaggle_gpu/provenance.json`).

| Condition | KGW TPR@1%FPR [CI] | KGW ROC-AUC [CI] | TP sent. TPR [CI] | TP doc. attr. [CI] |
|---|---|---|---|---|
| clean | 1.000 [0.929,1.000] | 1.000 [1.000,1.000] | --- | --- |
| RT | 0.260 [0.159,0.396] | 0.836 [0.756,0.903] | 0.791 [0.762,0.818] | 1.000 [0.929,1.000] |
| KO | 0.060 [0.021,0.162] | 0.583 [0.468,0.684] | 0.748 [0.716,0.776] | 1.000 [0.929,1.000] |
| HI | 0.060 [0.021,0.162] | 0.415 [0.308,0.536] | 0.955 [0.938,0.967] | 1.000 [0.929,1.000] |
| ZH | 0.000 [0.000,0.071] | 0.530 [0.424,0.644] | 0.615 [0.581,0.648] | 0.880 [0.762,0.944] |
| AR | 0.000 [0.000,0.071] | 0.433 [0.329,0.551] | 0.541 [0.507,0.576] | 0.660 [0.522,0.776] |
| DE | 0.020 [0.004,0.105] | 0.459 [0.352,0.575] | 0.826 [0.798,0.851] | 1.000 [0.929,1.000] |

_Source text differs between rows:_ KGW is scored per generated document on gpt2
free-form generations (prompt `"Write a short factual incident report."`), while
the Truthprint rows are on template-fact sentences; both are translated by the
same NLLB system. The Truthprint rows were refreshed from `provenance_realmt.json`
(4,800-translation run); an earlier version of this table carried pre-B2 figures
(0.502-0.980) that the committed run does not reproduce. On the W4 run's own source
corpus (table above), Truthprint attributes 0.660-1.000 of translated documents
(sentence TPR 0.541-0.955), matching that range.

_Implementations:_ **KGW**: self-contained KGW (Kirchenbauer 2023), gamma=0.25
delta=2.0, LLM=gpt2, NLLB=distilled-600M (W4 notebook, Kaggle GPU T4); **KGW (CPU
re-run)**: same protocol re-run on CPU with per-document seeds
(`scripts/eval_kgw_gpt2.py`); **Truthprint (meaning-digest, core6)**: meaning-digest
provenance; operating FP = contract-collision floor (~5e-3 core6), not a 1%
threshold.

Finding: the token watermark detects on clean text (1.000; 0.980 CPU) but its
signal is destroyed by real translation (0.000-0.260; AUC 0.415-0.836, near chance
in KO/HI/ZH/AR/DE), while the meaning-digest scheme attributes translated
documents at 0.90-1.00 (sentence-level TPR 0.62-0.90) on the committed run and at
0.66-1.00 (0.54-0.96) on the W4 same-run corpus. This confirms with a real token
watermark and real MT what the paper's surface-carrier channel shows (1/4,800
translations read), and what He et al. (2024) reported for cross-lingual
token-watermark removal.

Run-to-run stability (`paper/results/w4_kaggle_gpu/robustness.json`): the KGW row
is one stochastic draw. The empirical 1% FPR threshold is the fourth-largest of
350 null scores (2.364; bootstrap 95% interval 2.09-3.04), so a joint bootstrap
that resamples null and positives gives an RT TPR@1%FPR 95% CI of 0.06-0.44
(Wilson at fixed threshold: 0.159-0.396). Threshold-free metrics: ROC-AUC
clean 1.000, RT 0.836 [0.756, 0.903], KO-DE 0.415-0.583; PR-AUC clean 1.000, RT
0.854 [0.787, 0.913], KO-DE 0.456-0.616. At 5% FPR the KGW TPR is clean 1.000,
RT 0.460 [0.330, 0.596], KO-DE 0.020-0.180. Fixed z = 2.326 reproduces the
empirical-threshold TPRs. Paired exact McNemar on the same 50 documents: RT vs.
KO/HI p = 0.013, vs. DE p = 0.002, vs. ZH/AR p < 0.001. Three runs of the
protocol gave RT TPR 0.260 (released GPU), 0.300 (released seeded CPU; threshold
2.829, ROC-AUC 0.878, PR-AUC 0.860, TPR@5%FPR 0.540) and 0.380 (earlier GPU run,
raw scores not saved), with clean 0.960-1.000 and direct translations
0.000-0.080. The revised notebook pins per-document seeds, saves the
generations, and logs git SHA and config hash.

Caveats: a single token baseline (KGW; a `transformers` SynthID-Text arm on the same
GPT-2 protocol shows no g-value signal above chance, TPR 0.000 / AUC 0.415-0.583,
and MarkLLM could not be installed on Kaggle, so SynthID/SIR remain not evaluated;
see `paper/results/w4_kaggle_gpu/README.md`), a small gpt2 generator, a
closed-domain source, and one MT system; Arabic is weakest for the meaning-digest
scheme on the W4 run too (document attribution 0.660, sentence TPR 0.541),
consistent with the extractor's Arabic entity variability reported in Stage-2.
