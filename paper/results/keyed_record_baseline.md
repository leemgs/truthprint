# Fair keyed baseline: canonical-record equality + MAC vs. the Truthprint contract tag

Re-scored offline from the committed JSONL (`code/scripts/eval_keyed_record_baseline.py`).
Key/nonce/32-bit tag and contracts are identical to `eval_provenance.py`.

## Closed-domain authentication (own gold tag, 4,800 translations)

| Contract | Truthprint TPR | canonical-record+MAC TPR | agreement |
|---|---|---|---|
| cat4 | 0.9179 | 0.9179 | 1.0000 (4800/4800) |
| cat6 | 0.6783 | 0.6783 | 1.0000 (4800/4800) |
| core6 | 0.7400 | 0.7400 | 1.0000 (4800/4800) |
| robust7 | 0.6358 | 0.6358 | 1.0000 (4800/4800) |
| full9 | 0.4554 | 0.4554 | 1.0000 (4800/4800) |

Surface exact-string baseline (translation equals source text): 1/4800 = 0.0000.

## Edited-tamper corpus (4,800 translations, registered against the original record)

| Contract | Truthprint in-contract accept | canonical-record+MAC in-contract accept | agreement | all-field accept |
|---|---|---|---|---|
| cat4 | 0.0054 (13/2400) | 0.0054 (13/2400) | 1.0000 (2400/2400) | 0.4640 |
| cat6 | 0.0211 (76/3600) | 0.0211 (76/3600) | 1.0000 (3600/3600) | 0.1862 |
| core6 | 0.0023 (7/3000) | 0.0023 (7/3000) | 1.0000 (3000/3000) | 0.2829 |
| robust7 | 0.0075 (27/3600) | 0.0075 (27/3600) | 1.0000 (3600/3600) | 0.1698 |
| full9 | 0.0094 (45/4800) | 0.0094 (45/4800) | 1.0000 (4800/4800) | 0.0094 |

**Decision pairs compared: 48000; disagreements: 0; agreement: 1.000000. The fair keyed baseline (same key, same extractor output, canonical-record equality + MAC) is decision-equivalent to Truthprint on every committed trial; the measured margin is 0.000. The MAC adds authentication/integrity of the stored record, not semantic discrimination; the contribution is the typed contract, the cross-lingual canonicalisation/re-extraction and the contract-entropy floor, not an advantage over canonical-record comparison.
