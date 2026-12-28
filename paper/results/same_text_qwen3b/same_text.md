# Same-text comparison: token watermarks vs Truthprint on one LLM's output

Generator `Qwen/Qwen2.5-3B-Instruct` (GPU) rewords the source facts of 50 committed documents (800 sentences) in three variants (unwatermarked, KGW, SynthID-Text); translator `facebook/nllb-200-distilled-600M`. Detection per 16-sentence document. Token watermarks: TPR above the maximum unwatermarked score (empirical FPR 0 over the null documents) and ROC-AUC; Truthprint: document attribution against the registered facts (>= 50% of sentences), id-free false attributions.

Truthprint validated realizations (Stage-2 reads back the core6 record within the try budget): 1.000 [0.995,1.000]

| Condition | KGW TPR (> max null) | KGW AUC | SynthID TPR (> max null) | SynthID AUC | Truthprint doc attribution | Truthprint sentence auth | Truthprint docs w/ false attribution |
|---|---|---|---|---|---|---|---|
| clean | 0.140 [0.070,0.262] | 0.745 | 0.020 [0.004,0.105] | 0.508 | 1.000 [0.929,1.000] | 1.000 [0.995,1.000] | 0.000 [0.000,0.071] |
| ko | 0.040 [0.011,0.135] | 0.532 | 0.000 [0.000,0.071] | 0.544 | 0.900 [0.786,0.957] | 0.631 [0.597,0.664] | 0.000 [0.000,0.071] |
| ar | 0.040 [0.011,0.135] | 0.551 | 0.000 [0.000,0.071] | 0.458 | 0.880 [0.762,0.944] | 0.588 [0.553,0.621] | 0.000 [0.000,0.071] |
| de | 0.000 [0.000,0.071] | 0.488 | 0.060 [0.021,0.162] | 0.510 | 1.000 [0.929,1.000] | 0.849 [0.822,0.872] | 0.000 [0.000,0.071] |
| zh | 0.040 [0.011,0.135] | 0.514 | 0.000 [0.000,0.071] | 0.527 | 0.960 [0.865,0.989] | 0.652 [0.619,0.685] | 0.000 [0.000,0.071] |
| hi | 0.020 [0.004,0.105] | 0.613 | 0.000 [0.000,0.071] | 0.486 | 1.000 [0.929,1.000] | 0.875 [0.850,0.896] | 0.000 [0.000,0.071] |
