# Unseen-template stress check (same 800 gold facts, two deterministic realizations)

Offline, deterministic; no model, no network, no new labels.

## seen_template

| Level | agent | patient | predicate | polarity | quantity | time_dir | modality | attribution | causation | core6 exact | full9 exact |
|---|---|---|---|---|---|---|---|---|---|---|---|
| frozen | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 [0.995,1.000] | 1.000 [0.995,1.000] |
| surface | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 [0.995,1.000] | 1.000 [0.995,1.000] |
| canonical | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 [0.995,1.000] | 1.000 [0.995,1.000] |
| extended | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 [0.995,1.000] | 1.000 [0.995,1.000] |
| multilingual_ext | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 [0.995,1.000] | 1.000 [0.995,1.000] |

quantity recovery by time phrase (frozen lexicon): '24 hours hence' 1.000, '24 hours prior' 1.000, 'the day coming up' 1.000, 'the day gone by' 1.000, 'the day just past' 1.000, 'the day yet to come' 1.000

## unseen_template

| Level | agent | patient | predicate | polarity | quantity | time_dir | modality | attribution | causation | core6 exact | full9 exact |
|---|---|---|---|---|---|---|---|---|---|---|---|
| frozen | 0.000 | 0.000 | 0.000 | 1.000 | 0.795 | 0.000 | 0.330 | 0.336 | 0.323 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| surface | 0.000 | 0.000 | 0.000 | 1.000 | 0.795 | 0.000 | 0.330 | 0.336 | 0.323 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| canonical | 0.000 | 0.000 | 0.000 | 1.000 | 0.795 | 0.000 | 0.330 | 0.336 | 0.323 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| extended | 0.000 | 0.000 | 0.000 | 1.000 | 0.795 | 0.000 | 0.330 | 0.336 | 0.323 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |
| multilingual_ext | 0.000 | 0.000 | 0.000 | 1.000 | 0.795 | 0.000 | 0.330 | 1.000 | 0.323 | 0.000 [0.000,0.005] | 0.000 [0.000,0.005] |

quantity recovery by time phrase (frozen lexicon): '24 hours hence' 0.378, '24 hours prior' 0.429, 'the day coming up' 1.000, 'the day gone by' 1.000, 'the day just past' 1.000, 'the day yet to come' 1.000

Negation and numeric quantifiers are closed-class function words kept from the template; the unseen realization varies every open-class content word.
