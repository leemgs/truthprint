# R30 T1-1 — natural-text error taxonomy (Wikipedia realdoc_2b, X1')

Offline decomposition of the pre-registered Wikipedia test (`realdoc_2b`) into
**match / abstention / misread** for the six core6 fields, computed from the committed
`runs/05_extractions.jsonl` (7,070 rows; no new model call). Pre-registered in
`SEMANTIC_PRESERVATION_PREREGISTRATION.md` §2. Gold = clean-condition X1' record (extracted-record gold,
not human labels).

## Gold records and the None-match share

- 1,200 clean sentences; **816 (68.0%) have all six core6 fields** non-null in the raw clean extraction; 384 are clean-extraction abstentions (agent 297, quantity 140, predicate 10) .
- Reported translated-pool core6 matches: **120/3760 = 0.0319** (Wilson [0.02676, 0.03803]).
- Of those 120 matches, **67 (55.8%) are matches on a gold record that has at least one None core6 field** (None==None / default matches; `agent:66, quantity:9, predicate:5`).
- Restricting to the clean-complete set: **53/2542 = 0.0209** (Wilson [0.01598, 0.02717]).

| Condition | present rows | core6 matches | rate [Wilson] | clean-complete rows | clean-complete matches | rate [Wilson] | gold-None matches |
|---|---:|---:|---|---:|---:|---|---:|
| clean | 1200 | 1200 | 1.0000 [0.9968, 1.0000] | 816 | 816 | 1.0000 [0.9953, 1.0000] | 384 |
| para | 1200 | 25 | 0.0208 [0.0142, 0.0306] | 816 | 16 | 0.0196 [0.0121, 0.0316] | 9 |
| t1_ko | 900 | 29 | 0.0322 [0.0225, 0.0459] | 601 | 12 | 0.0200 [0.0115, 0.0346] | 17 |
| t1_zh | 1010 | 39 | 0.0386 [0.0284, 0.0524] | 680 | 9 | 0.0132 [0.0070, 0.0250] | 30 |
| t1_de | 1100 | 40 | 0.0364 [0.0268, 0.0491] | 756 | 22 | 0.0291 [0.0193, 0.0437] | 18 |
| t1_ar | 750 | 12 | 0.0160 [0.0092, 0.0278] | 505 | 10 | 0.0198 [0.0108, 0.0361] | 2 |

## core6 field decomposition — translated pool, clean-complete sentences (n = 2542)

| core6 field | match | abstention | misread | match rate [Wilson] | strict raw match (sensitivity) |
|---|---:|---:|---:|---|---:|
| attribution | 2419 | 0 | 123 | 0.9516 [0.9426, 0.9593] | 2419 (0.9516) |
| polarity | 2354 | 0 | 188 | 0.9260 [0.9152, 0.9356] | 2354 (0.9260) |
| quantity | 2138 | 183 | 221 | 0.8411 [0.8263, 0.8548] | 2138 (0.8411) |
| time_dir | 1882 | 0 | 660 | 0.7404 [0.7230, 0.7570] | 1882 (0.7404) |
| agent | 407 | 1157 | 978 | 0.1601 [0.1464, 0.1749] | 407 (0.1601) |
| predicate | 350 | 559 | 1633 | 0.1377 [0.1248, 0.1516] | 348 (0.1369) |

Reading: the closed-domain profile is dominated by abstention (79.5% of residual core6 errors);
on natural text the dominant failure is **misreading** the open-vocabulary `agent` / `predicate` fields
(plus a large `agent` abstention), so the natural-text failure shares its root with lexical coverage.

### Paraphrase condition (clean-complete, n=816)

| core6 field | match | abstention | misread | match rate |
|---|---:|---:|---:|---:|
| polarity | 778 | 1 | 37 | 0.9534 |
| quantity | 692 | 49 | 75 | 0.8480 |
| time_dir | 618 | 1 | 197 | 0.7574 |
| attribution | 784 | 1 | 31 | 0.9608 |
| predicate | 47 | 4 | 765 | 0.0576 |
| agent | 378 | 76 | 362 | 0.4632 |

### cat4 field decomposition — translated pool, clean-complete (n=2542)

| cat4 field | match | abstention | misread | match rate |
|---|---:|---:|---:|---:|
| polarity | 2354 | 0 | 188 | 0.9260 |
| quantity | 2138 | 183 | 221 | 0.8411 |
| time_dir | 1882 | 0 | 660 | 0.7404 |
| attribution | 2419 | 0 | 123 | 0.9516 |

## Sentence-level flags (core6, present rows per condition)

| condition | rows | any abstention | any misread | misread only | abstention only | neither |
|---|---:|---:|---:|---:|---:|---:|
| clean | 1200 | 0 (0.000) | 0 (0.000) | 0 (0.000) | 0 (0.000) | 1200 (1.000) |
| para | 1200 | 144 (0.120) | 1167 (0.973) | 1033 (0.861) | 10 (0.008) | 23 (0.019) |
| t1_ko | 900 | 474 (0.527) | 742 (0.824) | 397 (0.441) | 129 (0.143) | 29 (0.032) |
| t1_zh | 1010 | 667 (0.660) | 703 (0.696) | 304 (0.301) | 268 (0.265) | 39 (0.039) |
| t1_de | 1100 | 192 (0.175) | 1033 (0.939) | 868 (0.789) | 27 (0.025) | 40 (0.036) |
| t1_ar | 750 | 339 (0.452) | 620 (0.827) | 399 (0.532) | 118 (0.157) | 12 (0.016) |

Complete-clean translated rows (n = 15252): any abstention 1304, any misread 2086, both 901, misread-only 1185, abstention-only 403, fully matching 1591.

Fairness note: a reported core6 TPR of 0.032 mixes two things — 67 of the 120 matches come from
gold records whose clean extraction itself abstained (None==None / default), while only 53 of 2,542
translated rows on the clean-complete subset match (0.0209). Both denominators are reported above
and in the appendix; no result above changes the pre-registered H2B-a verdict (FAIL).

Reproduce: `python3 code/scripts/eval_realdoc_2b_taxonomy.py` (standard library only, offline).
