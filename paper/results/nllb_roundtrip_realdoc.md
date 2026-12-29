# R30 T1-3 — back-translation round trip (Opus-MT; NLLB blocked in the sandbox)

**Model note.** `facebook/nllb-200-distilled-600M` (CC-BY-NC-4.0) could not be run here:
its only weight file is a single 2,460,457,927 B `pytorch_model.bin` above the sandbox's
512 MiB per-file cap (direct fetch: `OSError 27 File too large`) and above the 2 GiB memory
cap; quantized exports checked also ship one >512 MiB file. The round trip below is therefore
**Opus-MT** (`Helsinki-NLP/opus-mt-{ko,zh,de,ar}-en`, MarianMT, greedy decoding, Apache-2.0)
back-translation to English, scored against the source with English NLI (DeBERTa-v3-MNLI-FEVER-ANLI
and nli-MiniLM2-L6-H768, bfloat16 CPU runs) and, where available, potion cosine.

| population | lang | n | DeBERTa preserved | MiniLM preserved | potion cos mean |
|---|---|---:|---:|---:|---:|
| wiki | ko | 100 | 0.280 (28/100) | 0.310 | 0.7196 |
| wiki | zh | 100 | 0.620 (62/100) | 0.530 | 0.8218 |
| wiki | de | 100 | 0.710 (71/100) | 0.710 | 0.8856 |
| wiki | ar | 100 | 0.410 (41/100) | 0.430 | 0.7836 |
| wiki | pooled | 400 | 0.505 (202/400) | 0.495 | 0.8027 |
| od | ko | 120 | 0.642 (77/120) | 0.617 | 0.8175 |
| od | zh | 120 | 0.817 (98/120) | 0.800 | 0.8865 |
| od | de | 120 | 0.850 (102/120) | 0.850 | 0.9006 |
| od | ar | 120 | 0.700 (84/120) | 0.700 | 0.8681 |
| od | pooled | 480 | 0.752 (361/480) | 0.742 | 0.8682 |
| closed | ko | 100 | 0.430 (43/100) | 0.440 | 0.712 |
| closed | zh | 100 | 0.620 (62/100) | 0.590 | 0.798 |
| closed | de | 100 | 0.580 (58/100) | 0.980 | 0.8584 |
| closed | ar | 100 | 0.640 (64/100) | 0.830 | 0.7546 |
| closed | pooled | 400 | 0.568 (227/400) | 0.710 | 0.7808 |
| tph | ko | 12 | 0.333 (4/12) | 0.583 | 0.7906 |
| tph | zh | 13 | 0.769 (10/13) | 0.615 | 0.8762 |
| tph | de | 12 | 0.833 (10/12) | 0.667 | 0.8886 |
| tph | ar | 13 | 0.769 (10/13) | 0.692 | 0.8837 |
| tph | pooled | 50 | 0.680 (34/50) | 0.640 | 0.8606 |
| closed_rt | ko | 800 | 0.443 (354/800) | 0.479 | 0.7937 |
| closed_rt | pooled | 800 | 0.443 (354/800) | 0.479 | 0.7937 |

## Closed-domain lexicon recovery (source record vs direct translation and back-translation)

n = 400 (100 per language, closed template, frozen Stage-2 lexicon).

| read-back | core6 match | cat4 match |
|---|---:|---:|
| direct translation (target language) | 0.660 (264/400) | 0.895 |
| back-translated English | 0.590 (236/400) | 0.760 |

Full back-translation outputs: `nllb_roundtrip_realdoc_outputs.jsonl` (2130 rows, includes the 800 existing NLLB en->ko->en round trips).

Reading: English NLI preservation of the round trip is reported per population and language;
the back-translated closed-domain sentences lose open-vocabulary lexemes exactly like the direct
translations (core6 match is low, cat4 categoricals survive), which separates meaning drift from
extractor coverage. The wiki/od samples are the pre-registered representative subsets (100/lang and
all 120x4) rather than the full 3,760/480 populations, because of the 4-CPU budget.

Reproduce: `python3 code/scripts/eval_backtranslation_roundtrip.py --stage mt|nli|finalize`.
