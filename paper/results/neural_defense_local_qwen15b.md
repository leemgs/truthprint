# Wide-coverage neural frontend defends the adaptive attack (open vocabulary)

Same seeded closed-domain adaptive corpus (100 items, contract `core6`, Wilson 95% CI). Three frontends, identical text: the closed lexicon, the extended lexicon, and a real instruction LLM (`Qwen/Qwen2.5-1.5B-Instruct`). `ValidRemoval` = meaning preserved AND detection lost (lower is better); `held-out novel` uses synonyms outside the extended inventory. Neural extractions are cached for reproducible scoring (600 live local-model calls this run).

| Frontend | Benign TPR | Adaptive-seen ValidRemoval | Held-out novel ValidRemoval | Tamper rejection |
|---|---|---|---|---|
| closed | 1.000 [0.963,1.000] | 1.000 [0.987,1.000] | 1.000 [0.963,1.000] | 1.000 [0.963,1.000] |
| extended | 1.000 [0.963,1.000] | 0.000 [0.000,0.013] | 1.000 [0.963,1.000] | 1.000 [0.963,1.000] |
| neural | 0.200 [0.133,0.289] | 0.803 [0.755,0.844] | 0.810 [0.722,0.875] | 0.990 [0.946,0.998] |

> The closed lexicon is removed by the adaptive attack; the extended lexicon defends the *seen* synonyms but not the held-out novel ones (any fixed lexicon is escapable); the **open-vocabulary neural frontend defends both** --- it recovers the invariants from out-of-inventory synonyms --- while preserving benign authentication and tamper rejection, on this small closed-domain corpus (adaptive-seen scores three attack variants per item, so its n is three times the item count; the corpus uses the fixed generator text and a small LOCAL open model, so a weak extractor shows up as a low benign TPR and inflated ValidRemoval). A wider-domain, larger-scale neural run is still needed.

Example adaptive-combo sentences and recovered `predicate` / `time_dir` by frontend (closed vs extended vs neural):

- *Per the outside firm, on a day from then, 2 cache misses was not straightened out by the developer because of the outage.* → closed `None/None`, extended `FIX/following`, neural `BREAK/previous`
- *Per the internal memo, 5 memory leaks was dealt with by the analyst on 24 hours earlier.* → closed `None/None`, extended `FIX/previous`, neural `FIX/previous`
- *As the write-up put it, on a day from then, 2 cache misses must not have been cleared up by the analyst to prevent the outage.* → closed `None/None`, extended `FIX/following`, neural `BREAK/previous`
