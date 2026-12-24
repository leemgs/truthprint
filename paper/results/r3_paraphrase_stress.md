# R3 out-of-lexicon paraphrase stress curve (deterministic English wording)

## Family A_open_lexemes

| p | cat4 sent / doc | core6 sent (nominal / field-product pred) / doc | full9 sent (nominal / field-product pred) / doc | agent | patient | predicate | time | attrib. | caus. |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|
| 0.00 | 1.000 / 1.000 | 1.000 (1.000 / 1.000) / 1.000 | 1.000 (1.000 / 1.000) / 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 0.25 | 1.000 / 1.000 | 0.540 (0.562 / 0.550) / 0.780 | 0.399 (0.422 / 0.407) / 0.260 | 0.749 | 0.739 | 0.735 | 1.000 | 1.000 | 1.000 |
| 0.50 | 1.000 / 1.000 | 0.220 (0.250 / 0.230) / 0.020 | 0.113 (0.125 / 0.110) / 0.000 | 0.474 | 0.480 | 0.485 | 1.000 | 1.000 | 1.000 |
| 0.75 | 1.000 / 1.000 | 0.056 (0.062 / 0.060) / 0.000 | 0.011 (0.016 / 0.016) / 0.000 | 0.236 | 0.271 | 0.255 | 1.000 | 1.000 | 1.000 |
| 1.00 | 1.000 / 1.000 | 0.000 (0.000 / 0.000) / 0.000 | 0.000 (0.000 / 0.000) / 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 1.000 | 1.000 |

## Family B_wider_wording

| p | cat4 sent / doc | core6 sent (nominal / field-product pred) / doc | full9 sent (nominal / field-product pred) / doc | agent | patient | predicate | time | attrib. | caus. |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|
| 0.00 | 1.000 / 1.000 | 1.000 (1.000 / 1.000) / 1.000 | 1.000 (1.000 / 1.000) / 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 0.25 | 0.651 / 0.860 | 0.347 (0.352 / 0.358) / 0.200 | 0.209 (0.219 / 0.216) / 0.000 | 0.749 | 0.739 | 0.735 | 0.760 | 0.855 | 0.819 |
| 0.50 | 0.357 / 0.200 | 0.070 (0.084 / 0.081) / 0.000 | 0.029 (0.028 / 0.026) / 0.000 | 0.474 | 0.480 | 0.485 | 0.522 | 0.676 | 0.667 |
| 0.75 | 0.149 / 0.000 | 0.004 (0.008 / 0.008) / 0.000 | 0.000 (0.001 / 0.001) / 0.000 | 0.236 | 0.271 | 0.255 | 0.275 | 0.506 | 0.507 |
| 1.00 | 0.000 / 0.000 | 0.000 (0.000 / 0.000) / 0.000 | 0.000 (0.000 / 0.000) / 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.336 | 0.323 |

Boundary prediction: r_f = 1 - p*s_f for each replaced field (s_f = share of sentences with an explicit phrase: 1 for agent/patient/predicate/time, 0.664 attribution, 0.6775 causation), 1 otherwise; contract TPR = product of r_f (Corollary 5). The field-product prediction multiplies the measured per-field recoveries of the same p. Family A replaces open lexemes only; family B adds time/attribution/causation wording. Frozen English Stage-2 lexicon; gold record = original canonical record. Deterministic wording, not NLLB or human paraphrase.
