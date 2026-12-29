# R30 T2-2/T2-3 — independent multilingual NLI / embedding preservation on translations

Real entailment models on (English source, translated sentence): `mDeBERTa-v3-base-mnli-xnli`
(bfloat16 run of the fp16 checkpoint loaded from 3 range parts) for de/zh/ar; Korean is not in
XNLI, so ko is scored with English NLI on the Opus-MT ko->en back-translation (Opus-MT because
NLLB-200-distilled-600M could not run here; see `nllb_roundtrip_realdoc.md`). Embedding cosines are
potion-multilingual-128M (`potion_preservation.json`). *Preserved* = NLI both-direction P(entail) >= 0.5.

| population | lang | n | NLI preserved [Wilson] | potion cos mean | potion cos>=0.80 |
|---|---|---:|---|---:|---|
| wiki | ko | 100 | 0.280 (28/100) [ko back-translation EN NLI] | 0.4964 | 0.02 |
| wiki | zh | 100 | 0.940 (94/100) | 0.5652 | 0.03 |
| wiki | de | 100 | 0.930 (93/100) | 0.6687 | 0.17 |
| wiki | ar | 100 | 0.890 (89/100) | 0.4839 | 0.03 |
| wiki | pooled | 400 | 0.760 (304/400, combined: de/zh/ar mDeBERTa + ko back-translation EN) | 0.5535 | 0.0625 |
| od | ko | 120 | 0.642 (77/120) [ko back-translation EN NLI] | 0.4452 | 0.008333 |
| od | zh | 120 | 0.992 (119/120) | 0.5953 | 0.0 |
| od | de | 120 | 0.992 (119/120) | 0.5205 | 0.008333 |
| od | ar | 120 | 0.867 (104/120) | 0.3705 | 0.0 |
| od | pooled | 480 | 0.873 (419/480, combined: de/zh/ar mDeBERTa + ko back-translation EN) | 0.4829 | 0.004167 |
| closed | ko | 100 | 0.430 (43/100) [ko back-translation EN NLI] | 0.4202 | 0.0 |
| closed | zh | 100 | 0.690 (69/100) | 0.5819 | 0.0 |
| closed | de | 100 | 0.990 (99/100) | 0.515 | 0.0 |
| closed | ar | 100 | 0.920 (92/100) | 0.2954 | 0.0 |
| closed | pooled | 400 | 0.757 (303/400, combined: de/zh/ar mDeBERTa + ko back-translation EN) | 0.4531 | 0.0 |
| tph | ko | 12 | 0.333 (4/12) [ko back-translation EN NLI] | 0.4705 | 0.083333 |
| tph | zh | 13 | 1.000 (13/13) | 0.5824 | 0.0 |
| tph | de | 12 | 1.000 (12/12) | 0.5276 | 0.0 |
| tph | ar | 13 | 0.769 (10/13) | 0.4498 | 0.0 |
| tph | pooled | 50 | 0.780 (39/50, combined: de/zh/ar mDeBERTa + ko back-translation EN) | 0.5079 | 0.02 |

## Joint reading vs the committed Truthprint extraction on the same sentences

| population | n | Truthprint core6 match | Truthprint cat4 match | NLI preserved & core6 match | NLI preserved, core6 fails | NLI not preserved & core6 match | neither |
|---|---:|---:|---:|---:|---:|---:|---:|
| wiki | 400 | 0.025 | 0.550 | 9 | 295 | 1 | 95 |
| od | 480 | 0.448 | 0.950 | 196 | 223 | 19 | 42 |

## TPH-001..050 calibration (descriptive; human A/B = 50/50 preserved, ceiling)

- NLI preserved: 39/50 = 0.780
- Of A1's 6 semantic-preservation misses (LLM assistant, not a human), NLI preserved 6; of A1's 44 hits, NLI preserved 33.

Reading: NLI preservation is high on translations where meaning survives (the exact rate is above);
the joint table separates 'meaning preserved but the closed/extracted-record extractor fails'
from 'meaning not preserved' — the former dominates Wikipedia and open-domain core6 on natural text,
confirming that natural-text core6 failure is mostly an extractor/lexeme issue, not translation drift.
potion cosine is a soft, language-dependent signal: absolute cross-lingual cosines are far below the
same-language 0.80 calibration (paraphrase: benign 0.91-0.93, **altering edits 0.89**), so an embedding
threshold cannot replace the typed contract.

Reproduce: `python3 code/scripts/eval_nli_preservation_translations.py --stage mdeberta` then `--finalize`.
