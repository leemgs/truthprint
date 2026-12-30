# Open-domain 50-sentence verification sheet (A1 = LLM assistant, not a human rater)

- Key: `human_verification_50_key.csv` (50 items)
- Annotation files: `human_verification_50_annotations.csv`
- Annotated rows: 50 across 1 annotator(s)

## Annotator preservation and quality statistics (A1 = LLM assistant, not human)

| Annotator | n | Semantic preservation | Fluency (1-5, mean [95% CI]) | Field accuracy (0-9, mean) | All 9 correct |
|---|---|---|---|---|---|
| pooled | 50 | 0.880 [0.762,0.944] | 4.62 [4.46,4.76] | 8.84 (0.982 of 9) | 0.860 [0.738,0.930] |
| A1 | 50 | 0.880 [0.762,0.944] | 4.62 [4.46,4.76] | 8.84 (0.982 of 9) | 0.860 [0.738,0.930] |

Fluency is a 1-5 ordinal scale (5 = fully natural); field accuracy is the number of the nine extracted fields judged correct against the source sentence.

## Annotator vs. automatic agreement

Annotator `semantic_preservation` is compared with the automatic contract match of the extractor on the translation (cat4 = polarity, quantity, time, attribution; core6 adds predicate and agent; full9 adds patient, modality, causation).

| Annotator | Automatic criterion | n | Agreement | Cohen's kappa | Auto-positive rate |
|---|---|---|---|---|---|
| A1 | trans_cat4_match | 50 | 0.72 | 0.0741 | 0.76 |
| A1 | trans_core6_match | 50 | 0.42 | 0.0669 | 0.34 |
| A1 | trans_full9_match | 50 | 0.4 | 0.1007 | 0.28 |
| A1 | all9_correct_vs_trans_full9_match | 50 | 0.42 | 0.1191 | --- |

### Per-field annotator accuracy vs. automatic gold match

| Annotator | Field | n | Annotator accuracy | Auto gold match | Agreement | kappa |
|---|---|---|---|---|---|---|
| A1 | agent | 50 | 0.96 | 0.62 | 0.66 | 0.1273 |
| A1 | patient | 50 | 1.0 | 0.68 | 0.68 | 0.0 |
| A1 | predicate | 50 | 0.96 | 0.74 | 0.78 | 0.212 |
| A1 | polarity | 50 | 1.0 | 0.88 | 0.88 | 0.0 |
| A1 | quantity | 50 | 1.0 | 1.0 | 1.0 | 1.0 |
| A1 | time_dir | 50 | 1.0 | 0.92 | 0.92 | 0.0 |
| A1 | modality | 50 | 1.0 | 1.0 | 1.0 | 1.0 |
| A1 | attribution | 50 | 0.94 | 0.92 | 0.98 | 0.8466 |
| A1 | causation | 50 | 0.98 | 0.92 | 0.94 | 0.3802 |

## Preservation by stratum (A1)

### Target language

| Stratum | n | Semantic preservation | All-9 correct | Field accuracy mean/9 | Fluency mean |
|---|---|---|---|---|---|
| ar | 13 | 1.000 [0.772,1.000] | 1.000 [0.772,1.000] | 1.0 | 4.846 |
| de | 12 | 0.750 [0.468,0.911] | 0.917 [0.646,0.985] | 0.991 | 4.75 |
| ko | 12 | 0.833 [0.552,0.953] | 0.667 [0.391,0.862] | 0.963 | 4.25 |
| zh | 13 | 0.923 [0.667,0.986] | 0.846 [0.578,0.957] | 0.974 | 4.615 |

### Writer role

| Stratum | n | Semantic preservation | All-9 correct | Field accuracy mean/9 | Fluency mean |
|---|---|---|---|---|---|
| W1 | 25 | 0.840 [0.653,0.936] | 0.800 [0.609,0.911] | 0.973 | 4.68 |
| W2 | 25 | 0.920 [0.750,0.978] | 0.920 [0.750,0.978] | 0.991 | 4.56 |

### Topic

| Stratum | n | Semantic preservation | All-9 correct | Field accuracy mean/9 | Fluency mean |
|---|---|---|---|---|---|
| AI regulation | 4 | 1.000 [0.510,1.000] | 0.750 [0.301,0.954] | 0.972 | 4.25 |
| agriculture and food security | 4 | 1.000 [0.510,1.000] | 1.000 [0.510,1.000] | 1.0 | 4.75 |
| central banking and finance | 4 | 1.000 [0.510,1.000] | 1.000 [0.510,1.000] | 1.0 | 4.75 |
| climate adaptation | 4 | 1.000 [0.510,1.000] | 0.750 [0.301,0.954] | 0.972 | 4.5 |
| electricity grid and renewables | 5 | 0.800 [0.376,0.964] | 1.000 [0.566,1.000] | 1.0 | 4.6 |
| energy policy | 4 | 1.000 [0.510,1.000] | 0.750 [0.301,0.954] | 0.944 | 4.75 |
| ocean and fisheries | 4 | 1.000 [0.510,1.000] | 1.000 [0.510,1.000] | 1.0 | 4.5 |
| public health | 4 | 0.500 [0.150,0.850] | 0.750 [0.301,0.954] | 0.972 | 4.75 |
| semiconductor supply chains | 4 | 1.000 [0.510,1.000] | 0.500 [0.150,0.850] | 0.944 | 4.25 |
| space exploration | 5 | 1.000 [0.566,1.000] | 1.000 [0.566,1.000] | 1.0 | 4.8 |
| telecommunications | 4 | 0.750 [0.301,0.954] | 1.000 [0.510,1.000] | 1.0 | 4.75 |
| urban transit | 4 | 0.500 [0.150,0.850] | 0.750 [0.301,0.954] | 0.972 | 4.75 |

### Clean core6 realized

| Stratum | n | Semantic preservation | All-9 correct | Field accuracy mean/9 | Fluency mean |
|---|---|---|---|---|---|
| 0 | 10 | 0.800 [0.490,0.943] | 1.000 [0.723,1.000] | 1.0 | 4.4 |
| 1 | 40 | 0.900 [0.769,0.960] | 0.825 [0.680,0.912] | 0.978 | 4.675 |
