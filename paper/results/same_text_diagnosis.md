# Same-text gap diagnosis (Qwen/Qwen2.5-0.5B-Instruct)

Deterministic re-analysis of the committed run: no model, no network. Frozen lexicon = the primary Stage-2 extractor. `canonical` and `extended` are post-hoc diagnostic levels of `truthprint.canonical` (not held-out).

- sentences 800; accepted at draw 1: 487 (0.609); redrawn at draws 2-4: 207; no valid realization within 4 draws: 106; mean draws/sentence: 1.80
- first English sample of the 207 redrawn sentences fails read-back on: patient 2, predicate 13, polarity 35, quantity 2, time_dir 175, modality 25, attribution 17, causation 17

## First-sample control (800 sentences, frozen lexicon)

| Cond | sentence auth | of English-valid (n=487) retained | majority-rule prediction |
|---|---|---|---|
| ko | 0.349 | 267/487 = 0.548 | 0.157 |
| ar | 0.351 | 269/487 = 0.552 | 0.162 |
| de | 0.516 | 401/487 = 0.823 | 0.648 |
| zh | 0.421 | 326/487 = 0.669 | 0.347 |
| hi | 0.453 | 351/487 = 0.721 | 0.445 |

## Post-translation sentence authentication on English-valid first samples

| Cond | frozen | canonical | extended |
|---|---|---|---|
| ko | 0.548 | 0.731 | 0.940 |
| ar | 0.552 | 0.637 | 0.667 |
| de | 0.823 | 0.850 | 0.971 |
| zh | 0.669 | 0.669 | 0.669 |
| hi | 0.721 | 0.721 | 0.721 |

Validated (resampled) text, frozen / canonical / extended:

- ko: 0.555 / 0.738 / 0.947
- ar: 0.542 / 0.622 / 0.660
- de: 0.826 / 0.850 / 0.963
- zh: 0.659 / 0.659 / 0.659
- hi: 0.705 / 0.705 / 0.705

## Field errors on English-valid first samples (frozen; abstain/misread)

- ko: polarity 0/11, quantity 0/131, time_dir 7/0, attribution 0/1, predicate 52/0, agent 75/0
- ar: polarity 0/27, quantity 0/97, time_dir 5/0, attribution 0/69, predicate 73/0, agent 3/0
- de: quantity 0/16, attribution 0/2, predicate 71/0, agent 1/0
- zh: polarity 0/16, quantity 0/3, time_dir 38/0, attribution 0/25, predicate 63/0, agent 28/0
- hi: polarity 0/36, quantity 0/98, time_dir 2/0, attribution 0/1, predicate 15/0, agent 4/0

Remaining field errors at `extended`:

- ko: polarity 0/11, time_dir 7/0, attribution 0/1, predicate 12/0, agent 3/0
- ar: polarity 0/4, quantity 0/41, time_dir 2/0, attribution 0/69, predicate 73/0, agent 3/0
- de: attribution 0/2, predicate 11/0, agent 1/0
- zh: polarity 0/16, quantity 0/3, time_dir 38/0, attribution 0/25, predicate 63/0, agent 28/0
- hi: polarity 0/36, quantity 0/95, time_dir 2/0, attribution 0/1, predicate 15/0, agent 4/0

## Template-corpus control (same probe, core6 sentence auth)

| Cond | frozen | canonical | extended |
|---|---|---|---|
| ko | 0.684 | 0.701 | 0.968 |
| ar | 0.619 | 0.664 | 0.664 |
| de | 0.850 | 0.855 | 0.994 |
| zh | 0.666 | 0.666 | 0.666 |
| hi | 0.901 | 0.901 | 0.901 |
