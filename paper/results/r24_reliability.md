# R24 — Open-domain contract reliability audit (offline re-aggregation)
Recomputed from the committed Wikipedia rows (`paper/results/realdoc_2b/`); no model, no network. Gold = X1 clean extraction record (extracted-record gold, not human labels).
## 1. Extraction inventory and missingness
- Committed `05_extractions.jsonl` rows: **7,070** (X1' 6,160 + X2' 910) of 8,160 planned = **86.64%** coverage; 1,090 missing rows (13.36%).
- X1' translation abstentions: 104 / 480 document-language pairs (21.67%), 1,040 / 4,800 rows; X2' t1_ko: 5 / 48 docs.
| Extractor | Clean | Para | t1_ko | t1_zh | t1_de | t1_ar |
|---|---:|---:|---:|---:|---:|---:|
| X1 | 1,200 (100.0%) | 1,200 (100.0%) | 900 (75.0%) | 1,010 (84.2%) | 1,100 (91.7%) | 750 (62.5%) |
| X2 | 240 (100.0%) | 240 (100.0%) | 190 (79.2%) | 240 (100.0%) | — | — |

## 2. Open-domain contract reliability (Wikipedia, X1')
| Contract | Trans. sentence TPR (exclude) | Trans. doc attribution (exclude) | Trans. TPR (no-match) | Trans. doc (no-match) | Clean sentence TPR |
|---|---:|---:|---:|---:|---:|
| cat4 | 0.539 | 0.673 | 0.422 | 0.527 | 1.000 |
| cat6 | 0.464 | 0.516 | 0.364 | 0.404 | 1.000 |
| core6 | 0.032 | 0.000 | 0.025 | 0.000 | 1.000 |
| robust7 | 0.032 | 0.000 | 0.025 | 0.000 | 1.000 |
| full9 | 0.010 | 0.000 | 0.008 | 0.000 | 1.000 |

### Per-language stability (X1')
| Contract | ko | zh | de | ar | mean ± SD | retained (TPR) | doc min–max |
|---|---:|---:|---:|---:|---:|---:|---|
| cat4 | 0.511 | 0.570 | 0.542 | 0.527 | 0.537 ± 0.022 | 0.539 | 0.633–0.713 |
| core6 | 0.032 | 0.039 | 0.036 | 0.016 | 0.031 ± 0.009 | 0.032 | 0.000–0.000 |

### Per-field recovery (translated pooled, X1', exclude)
- agent: 0.303 (1141/3760)
- patient: 0.131 (493/3760)
- predicate: 0.139 (522/3760)
- polarity: 0.926 (3481/3760)
- quantity: 0.787 (2959/3760)
- time_dir: 0.751 (2822/3760)
- modality: 0.998 (3751/3760)
- attribution: 0.958 (3602/3760)
- causation: 0.839 (3153/3760)

## 3. X2' cross-extractor agreement (24-doc subset)
**clean, 190 strict sentences (exclude)** — cat4 exact 0.442, core6 exact 0.100, full9 exact 0.032; closed-field mean 0.828 vs open-field mean 0.400.
| Field | Agreement |
|---|---:|
| agent | 0.426 (81/190) |
| patient | 0.284 (54/190) |
| predicate | 0.489 (93/190) |
| polarity | 0.900 (171/190) |
| quantity | 0.721 (137/190) |
| time_dir | 0.705 (134/190) |
| modality | 0.995 (189/190) |
| attribution | 0.984 (187/190) |
| causation | 0.868 (165/190) |

**clean, all 240 sentences** — cat4 exact 0.446, core6 exact 0.096, full9 exact 0.033; closed-field mean 0.825 vs open-field mean 0.407.
| Field | Agreement |
|---|---:|
| agent | 0.458 (110/240) |
| patient | 0.296 (71/240) |
| predicate | 0.467 (112/240) |
| polarity | 0.900 (216/240) |
| quantity | 0.725 (174/240) |
| time_dir | 0.696 (167/240) |
| modality | 0.996 (239/240) |
| attribution | 0.979 (235/240) |
| causation | 0.854 (205/240) |

| Condition | n | cat4 exact | core6 exact | full9 exact | X1-X2 cat4 decision agreement | X1-X2 core6 decision agreement |
|---|---:|---:|---:|---:|---:|---:|
| clean | 190 | 0.442 | 0.100 | 0.032 | 0.442 | 0.100 |
| para | 190 | 0.479 | 0.105 | 0.063 | 0.668 | 0.968 |
| t1_ko | 190 | 0.495 | 0.058 | 0.037 | 0.647 | 0.953 |
| t1_zh | 190 | 0.400 | 0.026 | 0.011 | 0.653 | 0.963 |

## 4. Closed template vs open-domain vs Wikipedia reliability gap
| Regime (contract) | Trans. sentence TPR | Trans. doc attribution | Cross-extractor exact | Document-null false pairs |
|---|---:|---:|---:|---:|
| Closed template, cat4 (4,800 NLLB) | 0.918 | 0.993 | — | — |
| Closed template, core6 | 0.740 | 0.960 | — | — |
| Open-domain LLM, cat4 (120 sentences) | 0.758 | 1.000 | — | — |
| Open-domain LLM, core6 | 0.360 | 0.250 | — | — |
| Wikipedia human text, cat4 (1,200 sentences) | 0.539 | 0.673 | 0.442 | 57,306/73,304 |
| Wikipedia human text, core6 | 0.032 | 0.000 | 0.100 | 40/73,304 |

## 5. Verification against `realdoc_2b.json`
- **72 / 72** independent recomputation checks match the committed scoring file (`all_match_committed = True`).
