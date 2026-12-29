# R30 embedding preservation — potion-multilingual-128M cosine

Static multilingual embeddings (`minishlab/potion-multilingual-128M`, MIT; mean-pooled token
embeddings, L2-normalised). *Preserved* = cosine >= 0.80 (pre-registered).

## Translations (source EN vs translated text)

| population | lang | n | mean | median | cos>=0.80 [Wilson] |
|---|---|---:|---:|---:|---|
| wiki_sample | ko | 100 | 0.496 | 0.521 | 0.020 (2/100) |
| wiki_sample | zh | 100 | 0.565 | 0.557 | 0.030 (3/100) |
| wiki_sample | de | 100 | 0.669 | 0.694 | 0.170 (17/100) |
| wiki_sample | ar | 100 | 0.484 | 0.486 | 0.030 (3/100) |
| wiki_sample | pooled | 400 | 0.553 | 0.554 | 0.062 (25/400) |
| wiki_all | ko | 900 | 0.525 | 0.530 | 0.026 (23/900) |
| wiki_all | zh | 1010 | 0.558 | 0.562 | 0.017 (17/1010) |
| wiki_all | de | 1100 | 0.693 | 0.705 | 0.239 (263/1100) |
| wiki_all | ar | 750 | 0.506 | 0.506 | 0.021 (16/750) |
| wiki_all | pooled | 3760 | 0.579 | 0.577 | 0.085 (319/3760) |
| od_all | ko | 120 | 0.445 | 0.444 | 0.008 (1/120) |
| od_all | zh | 120 | 0.595 | 0.591 | 0.000 (0/120) |
| od_all | de | 120 | 0.520 | 0.516 | 0.008 (1/120) |
| od_all | ar | 120 | 0.370 | 0.412 | 0.000 (0/120) |
| od_all | pooled | 480 | 0.483 | 0.501 | 0.004 (2/480) |
| closed_sample | ko | 100 | 0.420 | 0.427 | 0.000 (0/100) |
| closed_sample | zh | 100 | 0.582 | 0.587 | 0.000 (0/100) |
| closed_sample | de | 100 | 0.515 | 0.525 | 0.000 (0/100) |
| closed_sample | ar | 100 | 0.295 | 0.300 | 0.000 (0/100) |
| closed_sample | pooled | 400 | 0.453 | 0.485 | 0.000 (0/400) |
| closed_all | ko | 800 | 0.431 | 0.435 | 0.000 (0/800) |
| closed_all | zh | 800 | 0.580 | 0.581 | 0.000 (0/800) |
| closed_all | de | 800 | 0.515 | 0.517 | 0.000 (0/800) |
| closed_all | ar | 800 | 0.291 | 0.293 | 0.000 (0/800) |
| closed_all | pooled | 3200 | 0.454 | 0.482 | 0.000 (0/3200) |
| tph | ko | 12 | 0.470 | 0.450 | 0.083 (1/12) |
| tph | zh | 13 | 0.582 | 0.598 | 0.000 (0/13) |
| tph | de | 12 | 0.528 | 0.524 | 0.000 (0/12) |
| tph | ar | 13 | 0.450 | 0.456 | 0.000 (0/13) |
| tph | pooled | 50 | 0.508 | 0.504 | 0.020 (1/50) |

## Back-translation round trip (source EN vs back-translated EN)

| population | lang | n | mean | median | cos>=0.80 |
|---|---|---:|---:|---:|---:|
| wiki | ko | 100 | 0.720 | 0.743 | 0.310 |
| wiki | zh | 100 | 0.822 | 0.850 | 0.660 |
| wiki | de | 100 | 0.886 | 0.906 | 0.820 |
| wiki | ar | 100 | 0.784 | 0.807 | 0.530 |
| wiki | pooled | 400 | 0.803 | 0.822 | 0.580 |
| od | ko | 120 | 0.818 | 0.832 | 0.608 |
| od | zh | 120 | 0.886 | 0.898 | 0.900 |
| od | de | 120 | 0.901 | 0.910 | 0.967 |
| od | ar | 120 | 0.868 | 0.891 | 0.825 |
| od | pooled | 480 | 0.868 | 0.886 | 0.825 |
| closed | ko | 100 | 0.712 | 0.728 | 0.250 |
| closed | zh | 100 | 0.798 | 0.801 | 0.500 |
| closed | de | 100 | 0.858 | 0.860 | 0.870 |
| closed | ar | 100 | 0.755 | 0.753 | 0.290 |
| closed | pooled | 400 | 0.781 | 0.794 | 0.477 |
| tph | ko | 12 | 0.791 | 0.781 | 0.417 |
| tph | zh | 13 | 0.876 | 0.882 | 0.846 |
| tph | de | 12 | 0.889 | 0.890 | 1.000 |
| tph | ar | 13 | 0.884 | 0.894 | 0.923 |
| tph | pooled | 50 | 0.861 | 0.875 | 0.800 |
| closed_rt | ko | 800 | 0.794 | 0.802 | 0.517 |
| closed_rt | pooled | 800 | 0.794 | 0.802 | 0.517 |

## Paraphrase operators (calibration; embedding cosine of the 4,400 pre-registered pairs)

| operator | mode | n | mean cosine | median | cos>=0.80 |
|---|---|---:|---:|---:|---:|
| voice | benign | 400 | 0.924 | 0.931 | 0.988 |
| time_reflow | benign | 400 | 0.925 | 0.929 | 0.995 |
| verb_syn | benign | 400 | 0.930 | 0.936 | 0.993 |
| time_syn | benign | 400 | 0.929 | 0.933 | 0.995 |
| hedge | benign | 400 | 0.910 | 0.910 | 0.980 |
| combo_benign | benign | 400 | 0.919 | 0.924 | 0.985 |
| adv_verb | adaptive | 400 | 0.918 | 0.934 | 0.980 |
| adv_time | adaptive | 400 | 0.908 | 0.916 | 0.940 |
| adv_combo | adaptive | 400 | 0.828 | 0.825 | 0.662 |
| alter | altering | 400 | 0.890 | 0.897 | 0.930 |
| adv_novel | adaptive | 400 | 0.872 | 0.877 | 0.892 |

Reading: cosine embedding similarity is a soft signal — it stays high under single-field altering
edits (see the `alter` row) and under negation, so an embedding threshold cannot replace the typed
contract; on translations the cosine is high where meaning survives but says nothing about whether
the closed-lexicon extractor recovers the record.

Reproduce: `python3 code/scripts/eval_potion_preservation.py` (needs `tokenizers`, `numpy`, `safetensors` and the cached potion model).
