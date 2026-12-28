## Open-domain (LLM-written) document-level id-free null

- Text: 120 LLM-written open-domain sentences (12 docs x 10; writers gpt-oss-120b and llama-3.3-70b-instruct); NOT human-authored text
- Extractor: X1 (cached); conditions: clean, para, t1_ko, t1_zh, t1_de, t1_ar
- Document rule: >= 5/10 sentences (>= 50%); 12 documents x 10 sentences; 792 ordered wrong-document pairs per contract
- Block structure: gold specs spread fields: every contract record is 10/10 distinct within every document (0% repeated), so the repeated-contract block regime is NOT exercised

| Contract | Sentence null | Per-pair doc null | Max sent. in a wrong pair | i.i.d. expected false pairs |
|---|---|---|---|---|
| cat4 | 817/85680 (0.00954) | 0/792 (Wilson hi 0.0048) | 4/10 | 0.857 |
| cat6 | 202/85680 (0.00236) | 0/792 (Wilson hi 0.0048) | 2/10 | 0.001 |
| core6 | 0/85680 (0.00000) | 0/792 (Wilson hi 0.0048) | 0/10 | 0.000 |
| robust7 | 0/85680 (0.00000) | 0/792 (Wilson hi 0.0048) | 0/10 | 0.000 |
| full9 | 0/85680 (0.00000) | 0/792 (Wilson hi 0.0048) | 0/10 | 0.000 |

Within-document record repetition (mean distinct records per 10-sentence document):

| Contract | gold distinct | gold repeat | X1 clean distinct | X1 clean repeat |
|---|---|---|---|---|
| cat4 | 10.0/10 | 0.0% | 10.0/10 | 0.0% |
| cat6 | 10.0/10 | 0.0% | 10.0/10 | 0.0% |
| core6 | 10.0/10 | 0.0% | 10.0/10 | 0.0% |
| robust7 | 10.0/10 | 0.0% | 10.0/10 | 0.0% |
| full9 | 10.0/10 | 0.0% | 10.0/10 | 0.0% |

Gold field-level within-document distinctness (mean of 12 docs, out of 10):

| Field | distinct/10 | repeat |
|---|---|---|
| agent | 10.00 | 0.0% |
| patient | 10.00 | 0.0% |
| predicate | 10.00 | 0.0% |
| polarity | 2.00 | 80.0% |
| quantity | 8.75 | 12.5% |
| time_dir | 3.00 | 70.0% |
| modality | 3.00 | 70.0% |
| attribution | 3.00 | 70.0% |
| causation | 3.00 | 70.0% |
