# Same-text gap diagnosis (Qwen/Qwen2.5-3B-Instruct)

Deterministic re-analysis of the committed run: no model, no network. Frozen lexicon = the primary Stage-2 extractor. `canonical` and `extended` are post-hoc diagnostic levels of `truthprint.canonical` (not held-out).

- sentences 800; accepted at draw 1: 799 (0.999); redrawn at draws 2-4: 1; no valid realization within 4 draws: 0; mean draws/sentence: 1.00
- first English sample of the 1 redrawn sentences fails read-back on: quantity 1, causation 1

## First-sample control (800 sentences, frozen lexicon)

| Cond | sentence auth | of English-valid (n=799) retained | majority-rule prediction |
|---|---|---|---|
| ko | 0.632 | 505/799 = 0.632 | 0.911 |
| ar | 0.588 | 470/799 = 0.588 | 0.833 |
| de | 0.849 | 678/799 = 0.849 | 1.000 |
| zh | 0.654 | 522/799 = 0.653 | 0.937 |
| hi | 0.875 | 699/799 = 0.875 | 1.000 |

## Post-translation sentence authentication on English-valid first samples

| Cond | frozen | canonical | extended |
|---|---|---|---|
| ko | 0.632 | 0.663 | 0.929 |
| ar | 0.588 | 0.626 | 0.686 |
| de | 0.849 | 0.895 | 0.984 |
| zh | 0.653 | 0.653 | 0.653 |
| hi | 0.875 | 0.875 | 0.875 |

Validated (resampled) text, frozen / canonical / extended:

- ko: 0.631 / 0.662 / 0.927
- ar: 0.588 / 0.625 / 0.685
- de: 0.849 / 0.895 / 0.984
- zh: 0.652 / 0.652 / 0.652
- hi: 0.875 / 0.875 / 0.875

## Field errors on English-valid first samples (frozen; abstain/misread)

- ko: polarity 0/17, quantity 0/35, time_dir 1/0, predicate 126/0, agent 152/0
- ar: polarity 0/56, quantity 0/101, attribution 0/119, predicate 124/0, agent 1/0
- de: polarity 0/3, quantity 0/41, attribution 0/1, predicate 76/0, agent 1/0
- zh: polarity 0/7, quantity 0/7, time_dir 102/0, attribution 0/3, predicate 92/0, agent 91/0
- hi: polarity 0/57, quantity 0/16, time_dir 5/1, attribution 0/4, predicate 19/0, agent 1/0

Remaining field errors at `extended`:

- ko: polarity 0/17, time_dir 1/0, predicate 40/0, agent 1/0
- ar: polarity 0/3, quantity 0/56, attribution 0/119, predicate 120/0, agent 1/0
- de: polarity 0/3, quantity 0/4, attribution 0/1, predicate 4/0, agent 1/0
- zh: polarity 0/7, quantity 0/7, time_dir 102/0, attribution 0/3, predicate 92/0, agent 91/0
- hi: polarity 0/57, quantity 0/16, time_dir 5/1, attribution 0/4, predicate 19/0, agent 1/0

## Template-corpus control (same probe, core6 sentence auth)

| Cond | frozen | canonical | extended |
|---|---|---|---|
| ko | 0.684 | 0.701 | 0.968 |
| ar | 0.619 | 0.664 | 0.664 |
| de | 0.850 | 0.855 | 0.994 |
| zh | 0.666 | 0.666 | 0.666 |
| hi | 0.901 | 0.901 | 0.901 |
