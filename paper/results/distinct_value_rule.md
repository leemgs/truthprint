# Repetition-robust (distinct-contract) document rule

Offline re-score of three committed corpora; no model, no network, no new data.
The committed rule counts matching *sentences*; the value-deduplicated rule counts
distinct contract digest *values* among the matching sentences (same thresholds).
The distinct-value rule is post hoc / exploratory and not pre-registered; the
pre-registered Wikipedia test (sentence rule) is unchanged and still fails.

Structural reading: under (A1)-(A3), if a document holds $d \le n$ distinct contract
values, counting distinct matching values replaces the binomial tail $B_n(q_D)$ by
$B_d(q_D) \le B_n(q_D)$ for the same $q_D$; repetition ($d < n$) is the gap between
the i.i.d. prediction and the observed sentence-rule null.

## Verification against committed results

| Check | Got | Reference | OK |
|---|---:|---:|---|
| `template_cat4_id_free_standard_742` | 742 | 742 | True |
| `template_cat4_doc_attribution_standard` | [300, 300] | 300 | True |
| `template_core6_doc_attribution_standard` | [288, 300] | 288 | True |
| `wikipedia_cat4_id_free_standard` | 57306 | 57306 | True |
| `wikipedia_cat6_id_free_standard` | 48733 | 48733 | True |
| `wikipedia_core6_id_free_standard` | 40 | 40 | True |
| `wikipedia_robust7_id_free_standard` | 40 | 40 | True |
| `wikipedia_full9_id_free_standard` | 14 | 14 | True |

## Template (realmt_b2; 4,800 NLLB translations; six conditions; 300 doc-condition units; 14,700 wrong-doc pairs)

| Contract | Rule | Doc attr (id-addr) | Id-free false pairs | Max sent. | Max distinct |
|---|---|---:|---:|---:|---:|
| cat4 | sentence (committed) | 1.000 (300/300) | 742/14700 = 0.050476 [0.047053, 0.054134] | 12 | 9 |
| cat4 | distinct value | 0.997 (299/300) | 75/14700 = 0.005102 [0.004073, 0.006390] | 12 | 9 |
| cat6 | sentence (committed) | 0.887 (266/300) | 0/14700 = 0.000000 [0.000000, 0.000261] | 0 | 0 |
| cat6 | distinct value | 0.883 (265/300) | 0/14700 = 0.000000 [0.000000, 0.000261] | 0 | 0 |
| core6 | sentence (committed) | 0.960 (288/300) | 0/14700 = 0.000000 [0.000000, 0.000261] | 0 | 0 |
| core6 | distinct value | 0.957 (287/300) | 0/14700 = 0.000000 [0.000000, 0.000261] | 0 | 0 |
| robust7 | sentence (committed) | 0.847 (254/300) | 0/14700 = 0.000000 [0.000000, 0.000261] | 0 | 0 |
| robust7 | distinct value | 0.837 (251/300) | 0/14700 = 0.000000 [0.000000, 0.000261] | 0 | 0 |
| full9 | sentence (committed) | 0.430 (129/300) | 0/14700 = 0.000000 [0.000000, 0.000261] | 0 | 0 |
| full9 | distinct value | 0.430 (129/300) | 0/14700 = 0.000000 [0.000000, 0.000261] | 0 | 0 |

## Open-domain (12 docs x 10 sentences, X1; 6 conditions; 72 units; 792 wrong-doc pairs)

| Contract | Rule | Doc attr (id-addr) | Id-free false pairs |
|---|---|---:|---:|
| cat4 | sentence (committed) | 1.000 (72/72) | 0/792 = 0.000000 |
| cat4 | distinct value | 1.000 (72/72) | 0/792 = 0.000000 |
| cat6 | sentence (committed) | 0.847 (61/72) | 0/792 = 0.000000 |
| cat6 | distinct value | 0.847 (61/72) | 0/792 = 0.000000 |
| core6 | sentence (committed) | 0.333 (24/72) | 0/792 = 0.000000 |
| core6 | distinct value | 0.333 (24/72) | 0/792 = 0.000000 |
| robust7 | sentence (committed) | 0.319 (23/72) | 0/792 = 0.000000 |
| robust7 | distinct value | 0.319 (23/72) | 0/792 = 0.000000 |
| full9 | sentence (committed) | 0.181 (13/72) | 0/792 = 0.000000 |
| full9 | distinct value | 0.181 (13/72) | 0/792 = 0.000000 |

## Wikipedia (realdoc_2b X1'; 6 conditions; 616 present units; 73,304 wrong-doc pairs)

| Contract | Rule | Doc attr all | Doc attr translated | Id-free false pairs (rate) | Wilson upper | Max sent. | Max distinct |
|---|---|---:|---:|---:|---:|---:|---:|
| cat4 | sentence (committed) | 0.748 | 0.673 (253/376) | 57306/73304 = 0.781758 | 0.784733 | 10 | 6 |
| cat4 | distinct value | 0.117 | 0.032 (12/376) | 200/73304 = 0.002728 | 0.003133 | 10 | 6 |
| cat6 | sentence (committed) | 0.633 | 0.516 (194/376) | 48733/73304 = 0.664807 | 0.668215 | 10 | 6 |
| cat6 | distinct value | 0.135 | 0.029 (11/376) | 149/73304 = 0.002033 | 0.002386 | 10 | 6 |
| core6 | sentence (committed) | 0.195 | 0.000 (0/376) | 40/73304 = 0.000546 | 0.000743 | 8 | 2 |
| core6 | distinct value | 0.195 | 0.000 (0/376) | 0/73304 = 0.000000 | 0.000052 | 0 | 0 |
| robust7 | sentence (committed) | 0.195 | 0.000 (0/376) | 40/73304 = 0.000546 | 0.000743 | 8 | 2 |
| robust7 | distinct value | 0.195 | 0.000 (0/376) | 0/73304 = 0.000000 | 0.000052 | 0 | 0 |
| full9 | sentence (committed) | 0.195 | 0.000 (0/376) | 14/73304 = 0.000191 | 0.000321 | 8 | 2 |
| full9 | distinct value | 0.195 | 0.000 (0/376) | 0/73304 = 0.000000 | 0.000052 | 0 | 0 |

### Wikipedia standard-rule false pairs: distinct-value multiplicity

- cat4: 57306 standard-rule false pairs, max matched sentences 10, max distinct values 6, histogram {'1': 8634, '2': 30034, '3': 15961, '4': 2477, '5': 190, '6': 10}
- cat6: 48733 standard-rule false pairs, max matched sentences 10, max distinct values 6, histogram {'1': 8826, '2': 25697, '3': 12208, '4': 1853, '5': 143, '6': 6}
- core6: 40 standard-rule false pairs, max matched sentences 8, max distinct values 2, histogram {'1': 34, '2': 6}
- robust7: 40 standard-rule false pairs, max matched sentences 8, max distinct values 2, histogram {'1': 34, '2': 6}
- full9: 14 standard-rule false pairs, max matched sentences 8, max distinct values 2, histogram {'1': 13, '2': 1}

### Distinct-value threshold sweep (Wikipedia, translated doc TPR / id-free false-pair rate)

| Contract | t=1 | t=2 | t=3 | t=4 | t=5 | t=6 | t=7 | t=8 | t=9 | t=10 |
|---|---|---|---|---|---|---|---|---|---|---|
| cat4 | 0.995 / 0.9849 | 0.870 / 0.7513 | 0.495 / 0.2659 | 0.152 / 0.0368 | 0.032 / 0.0027 | 0.000 / 0.0001 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 |
| cat6 | 0.981 / 0.9743 | 0.809 / 0.6836 | 0.447 / 0.2152 | 0.130 / 0.0280 | 0.029 / 0.0020 | 0.005 / 0.0001 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 |
| core6 | 0.226 / 0.0269 | 0.053 / 0.0013 | 0.013 / 0.0000 | 0.003 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 |
| robust7 | 0.226 / 0.0269 | 0.053 / 0.0013 | 0.013 / 0.0000 | 0.003 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 |
| full9 | 0.074 / 0.0058 | 0.011 / 0.0002 | 0.003 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 | 0.000 / 0.0000 |

## Usable id-free point check (translated doc TPR >= 0.5 AND false-pair rate <= 0.01)

- wikipedia: meeting entries = none
- template: meeting entries = ['cat4:distinct_value', 'cat6:standard', 'cat6:distinct_value', 'core6:standard', 'core6:distinct_value', 'robust7:standard', 'robust7:distinct_value']
- open_domain: meeting entries = ['cat4:standard', 'cat4:distinct_value', 'cat6:standard', 'cat6:distinct_value']

## Ledger-size envelope from the value-deduplicated pair rate (family-wise budget)

| Corpus | Contract | p_pair standard | p_pair distinct | N_max 1% (point) | N_max 5% (point) | N_max 1% (Wilson upper) | N_max 5% (Wilson upper) |
|---|---|---:|---:|---:|---:|---:|---:|
| template | cat4 | 0.050476 | 0.005102 | 1 | 10 | 1 | 8 |
| template | cat6 | 0.000000 | 0.000000 | unbounded (0 obs.) | unbounded (0 obs.) | 38 | 196 |
| template | core6 | 0.000000 | 0.000000 | unbounded (0 obs.) | unbounded (0 obs.) | 38 | 196 |
| template | robust7 | 0.000000 | 0.000000 | unbounded (0 obs.) | unbounded (0 obs.) | 38 | 196 |
| template | full9 | 0.000000 | 0.000000 | unbounded (0 obs.) | unbounded (0 obs.) | 38 | 196 |
| wikipedia | cat4 | 0.781758 | 0.002728 | 3 | 18 | 3 | 16 |
| wikipedia | cat6 | 0.664807 | 0.002033 | 4 | 25 | 4 | 21 |
| wikipedia | core6 | 0.000546 | 0.000000 | unbounded (0 obs.) | unbounded (0 obs.) | 191 | 978 |
| wikipedia | robust7 | 0.000546 | 0.000000 | unbounded (0 obs.) | unbounded (0 obs.) | 191 | 978 |
| wikipedia | full9 | 0.000191 | 0.000000 | unbounded (0 obs.) | unbounded (0 obs.) | 191 | 978 |

Reading:
- Template: the distinct-value rule leaves id-addressed attribution essentially unchanged (cat4 299/300, core6 287/300, full9 129/300) and cuts the cat4 id-free false-pair rate from 5.05% (742/14,700) to 0.51% (75/14,700), a 9.9x reduction. It brings cat4 under the per-pair 1% criterion (translated doc TPR 0.996) but the family-wise ledger envelope is still N_max=1 at a 1% budget (10 at 5%, 8 at the Wilson upper): no deployable id-free ledger point is created. cat6/core6/robust7/full9 are unchanged on the template (0/14,700 false pairs).
- Open-domain (LLM-written, 12 docs): the rule is identical to the sentence rule (0/792 false pairs for all contracts; doc attribution unchanged at cat4 1.000, core6 0.333); gold records are 10/10 distinct.
- Wikipedia: the 40 core6 / 40 robust7 / 14 full9 standard false pairs all have at most 2 distinct contract values (histogram: 1 value 34/34/13 pairs, 2 values 6/6/1), i.e. they are pure repetition (5-8 matching sentences of one or two repeated values). The distinct-value rule removes all of them (0/73,304; Wilson upper 5.2e-5), meeting the pre-registered numerical zero-false bar post hoc (not as the pre-registered test) at unchanged clean doc TPR (120/120) and unchanged translated TPR (0.000 for core6). cat4 false pairs fall from 57,306 (78.2%) to 200 (0.27%) while cat4 translated doc TPR falls from 0.673 to 0.032. No contract meets translated doc TPR >= 0.5 with false-pair rate <= 0.01 under either rule on Wikipedia.
- Therefore the Wikipedia failure has two distinguishable causes: for wide contracts (core6/robust7/full9) the null failure is repetition-driven and a value-deduplicated rule removes it at no TPR cost, but translated TPR is 0.000 because sentence extraction (sentence TPR 0.032) is the binding limit; for cat4, repetition is not the only cause (i.i.d. prediction is already ~1.0) and the extractor's cat4 recovery (0.539 sentence / 0.673 document) is lost under the deduplicated rule because cat4 values repeat within natural documents (4.4 distinct records per 10 sentences).
