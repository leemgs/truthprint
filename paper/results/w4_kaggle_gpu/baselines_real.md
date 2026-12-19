# Real head-to-head baseline comparison on real MT (W4)

TPR at 1% FPR after real NLLB translation. Baselines calibrated per method on their null population; Truthprint shown at its own measured operating point (contract-collision floor, not a tunable threshold). This is the real-data replacement for the diagnostic simulator, which must not be used to rank methods.

| Method | clean | EN round-trip | EN->KO | EN->HI | EN->ZH | EN->AR | EN->DE |
|---|---|---|---|---|---|---|---|
| KGW | 1.000 | 0.260 | 0.060 | 0.060 | 0.000 | 0.000 | 0.020 |
| Truthprint (meaning-digest, core6) | --- | 0.791 | 0.748 | 0.955 | 0.615 | 0.541 | 0.826 |

_Implementations:_ **KGW**: self-contained KGW (Kirchenbauer 2023), gamma=0.25 delta=2.0, LLM=gpt2, NLLB=distilled-600M; **Truthprint (meaning-digest, core6)**: meaning-digest provenance; operating FP = contract-collision floor (~5e-3 core6), not a 1% threshold

Threshold-free metrics (ROC-AUC, PR-AUC), TPR at 5% FPR, a bootstrap of the 1% FPR threshold, a joint bootstrap CI that resamples both null and positive draws, fixed-z operating points and exact paired McNemar tests are written to `robustness.json` next to this file.
