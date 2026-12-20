# Same-text control, Truthprint on its first sample only

800 sentences; the 1 accepted at draw 2-4 are scored on their stored first sample, translated with the same NLLB settings. Same budget as the token watermarks (one sample). Wilson 95% CI.

| Condition | Document attribution | Sentence authentication | Docs w/ false attribution |
|---|---|---|---|
| clean | 1.000 [0.929,1.000] | 0.999 [0.993,1.000] | 0.000 [0.000,0.071] |
| ko | 0.900 [0.786,0.957] | 0.632 [0.599,0.665] | 0.000 [0.000,0.071] |
| ar | 0.880 [0.762,0.944] | 0.588 [0.553,0.621] | 0.000 [0.000,0.071] |
| de | 1.000 [0.929,1.000] | 0.849 [0.822,0.872] | 0.000 [0.000,0.071] |
| zh | 0.960 [0.865,0.989] | 0.654 [0.620,0.686] | 0.000 [0.000,0.071] |
| hi | 1.000 [0.929,1.000] | 0.875 [0.850,0.896] | 0.000 [0.000,0.071] |
