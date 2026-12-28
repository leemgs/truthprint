# Meaning-preserving rule variants and local similarity baselines (W1/W3/W7)

800 English sources (`realmt_b2/01_source_items.jsonl`), frozen Stage-2 English lexicon; tamper = the 800 committed single-field edits (`edited_tamper/01_edited_items.jsonl`).

## Truthprint per-family authentication (auth rate; tamper = rejection on in-contract edits)

| family | cat4 | cat6 | core6 | robust7 | full9 |
|---|---:|---:|---:|---:|---:|
| benign_voice | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| benign_timepos | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| benign_verb | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| benign_time | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| benign_attr | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| benign_combo | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| ood_entity | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| ood_predicate | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| ood_time | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| ood_attr | 0.33625 | 0.33625 | 0.33625 | 0.33625 | 0.33625 |
| ood_open | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| ood_all | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| tamper | 0.5 | 0.25 | 0.375 | 0.25 | 0.0 |

Tamper rejection conditioned on the edited field lying in the contract: cat4 1.0 (n=400), cat6 1.0 (n=600), core6 1.0 (n=500), robust7 1.0 (n=600), full9 1.0 (n=800)

Tamper field recovery: agent 0.875, patient 0.875, predicate 1.0, polarity 0.875, quantity 0.875, time_dir 0.875, modality 0.875, attribution 0.875, causation 0.875

## Similarity baselines (benign_combo vs tamper)

| metric | AUC (combo vs tamper) | tamper accept @95% benign_combo | tamper accept @100% benign_combo | mean combo | mean tamper |
|---|---:|---:|---:|---:|---:|
| char3_cosine | 0.015 | 1.000 | 1.000 | 0.777 | 0.932 |
| tfidf_word_cosine | 0.694 | 0.821 | 0.907 | 0.940 | 0.900 |
| tfidf_char_cosine | 0.424 | 0.934 | 0.985 | 0.869 | 0.885 |
| bm25 | 0.309 | 0.993 | 1.000 | 8.683 | 9.968 |
| jaccard | 0.000 | 1.000 | 1.000 | 0.453 | 0.829 |
| lsa_cosine | 0.708 | 0.820 | 0.907 | 0.942 | 0.900 |
| edit_similarity | 0.000 | 1.000 | 1.000 | 0.471 | 0.932 |

### Per benign family (AUC vs tamper / tamper acceptance at 95% of that family)

| metric | benign_voice | benign_timepos | benign_verb | benign_time | benign_attr | benign_combo |
|---|---|---|---|---|---|---|
| char3_cosine | 0.449 / 0.974 | 0.784 / 0.407 | 0.632 / 0.767 | 0.625 / 0.856 | 0.734 / 0.961 | 0.015 / 1.000 |
| tfidf_word_cosine | 0.845 / 0.799 | 0.965 / 0.066 | 0.884 / 0.435 | 0.906 / 0.151 | 0.934 / 0.152 | 0.694 / 0.821 |
| tfidf_char_cosine | 0.743 / 0.853 | 0.748 / 0.660 | 0.859 / 0.152 | 0.841 / 0.289 | 0.914 / 0.290 | 0.424 / 0.934 |
| bm25 | 0.541 / 0.993 | 0.602 / 0.906 | 0.780 / 0.554 | 0.729 / 0.664 | 0.704 / 0.724 | 0.309 / 0.993 |
| jaccard | 0.467 / 1.000 | 0.194 / 0.951 | 0.654 / 0.613 | 0.630 / 0.915 | 0.699 / 0.988 | 0.000 / 1.000 |
| lsa_cosine | 0.846 / 0.799 | 0.967 / 0.068 | 0.921 / 0.142 | 0.907 / 0.151 | 0.942 / 0.141 | 0.708 / 0.820 |
| edit_similarity | 0.003 / 1.000 | 0.001 / 1.000 | 0.612 / 0.569 | 0.658 / 0.733 | 0.714 / 0.954 | 0.000 / 1.000 |

Example variants (sentence D0001-s1):

- `benign_voice`: According to the vendor, on the following day, the memory leak must not have been fixed by the developer because of the outage.
- `benign_timepos`: According to the vendor, the developer must not have fixed the memory leak because of the outage on the following day.
- `benign_verb`: According to the vendor, on the following day, the developer must not have addressed the memory leak because of the outage.
- `benign_time`: According to the vendor, on the next day, the developer must not have fixed the memory leak because of the outage.
- `benign_attr`: According to the vendor, on the following day, the developer must not have fixed the memory leak because of the outage.
- `benign_combo`: According to the vendor, the memory leak must not have been addressed by the developer because of the outage on the next day.
- `ood_entity`: According to the vendor, on the following day, the programmer must not have fixed the memory drain because of the outage.
- `ood_predicate`: According to the vendor, on the following day, the developer must not have taken care of the memory leak because of the outage.
- `ood_time`: According to the vendor, on a day from then, the developer must not have fixed the memory leak because of the outage.
- `ood_attr`: As the merchant put it, on the following day, the developer must not have fixed the memory leak because of the outage.
- `ood_open`: According to the vendor, on the following day, the programmer must not have taken care of the memory drain because of the outage.
- `ood_all`: As the merchant put it, on a day from then, the programmer must not have taken care of the memory drain thanks to the outage.
- `tamper`: According to the vendor, on the following day, the developer must have fixed the memory leak because of the outage.
