# Open-domain natural-text evaluation with independent LLM extractors

120 open-domain sentences in 12 briefing documents, written by two large generators (`openai/gpt-oss-120b`, writer-117B; `meta-llama/llama-3.3-70b-instruct`, writer-70B) from open-vocabulary specs. Attacks: free LLM paraphrase (`gemini-3.5-flash-lite`), free LLM translation (`gemini-3.5-flash-lite` into ko/zh/de/ar), and free LLM single-field edits spanning all nine fields (`gemini-3.5-flash-lite`). Independent LLM extractors (`gemini-3.1-flash-lite`, `gemini-3.6-flash`; `nvidia/nemotron-3-ultra-550b-a55b:free` on a subset) share no lexicon with the corpus. Contract core6/full9, 32-bit HMAC tag, id-addressed sentence TPR and >=50% document attribution (Wilson 95% CI).

## Sentence TPR and document attribution (contract core6)

| Extractor | Clean | Para | KO | ZH | DE | AR | Edit | Doc attr. (clean) | Doc attr. (translated) |
|---|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 0.767 | 0.042 | 0.342 | 0.342 | 0.342 | 0.417 | 0.292 | 1.000 | 0.167-0.333 |
| gemini-3.6-flash | 0.833 | 0.000 | 0.333 | - | - | - | 0.500 | 1.000 | 0.000-0.000 |
| nvidia/nemotron-3-ultra-550b-a55b:free | 0.833 | 0.000 | 0.500 | - | - | - | 0.333 | 1.000 | 0.500-0.500 |

## Sentence TPR and document attribution (contract full9)

| Extractor | Clean | Para | KO | ZH | DE | AR | Edit | Doc attr. (clean) |
|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 0.608 | 0.017 | 0.217 | 0.158 | 0.167 | 0.267 | 0.050 | 0.833 |
| gemini-3.6-flash | 0.833 | 0.000 | 0.167 | - | - | - | 0.000 | 1.000 |
| nvidia/nemotron-3-ultra-550b-a55b:free | 0.833 | 0.000 | 0.333 | - | - | - | 0.000 | 1.000 |

## Contract-width summary (main extractor, open domain)

| Contract | Fields | Clean | Para | Translated (pooled) | Translated doc attr. | f | H2 (bits) |
|---|---|---|---|---|---|---|---|
| cat4 | 4 | 0.767 | 0.675 | 0.758 [0.718,0.794] | 1.000 | 8.60e-03 | 6.86 |
| cat6 | 6 | 0.658 | 0.500 | 0.642 [0.598,0.683] | 0.896 | 1.23e-03 | 9.67 |
| core6 | 6 | 0.767 | 0.042 | 0.360 [0.319,0.404] | 0.250 | 4.66e-06 | 17.71 |
| full9 | 9 | 0.608 | 0.017 | 0.202 [0.169,0.240] | 0.062 | 5.62e-09 | 27.41 |

## Conditional on clean core6 realization (92/120 sentences)

| Contract | Clean | Para | KO | ZH | DE | AR |
|---|---|---|---|---|---|---|
| cat4 | 1.000 | 0.859 | 0.924 | 0.989 | 0.967 | 0.967 |
| core6 | 1.000 | 0.054 | 0.435 | 0.435 | 0.446 | 0.522 |
| full9 | 0.793 | 0.022 | 0.272 | 0.196 | 0.217 | 0.326 |

## Free single-field edit (tamper) read-back

| Extractor | Contract | In-contract n | False accept | Tamper rejection | Reads edit | Outside-contract accepted (by design) |
|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | core6 | 80 | 0.062 [0.027,0.138] | 0.938 | 0.675 | 0.750 (n=40) |
| gemini-3.1-flash-lite | full9 | 120 | 0.050 [0.023,0.105] | 0.950 | 0.533 | 0.000 (n=0) |
| gemini-3.6-flash | core6 | 3 | 0.000 [0.000,0.561] | 1.000 | 1.000 | 1.000 (n=3) |
| gemini-3.6-flash | full9 | 6 | 0.000 [0.000,0.390] | 1.000 | 1.000 | 0.000 (n=0) |
| nvidia/nemotron-3-ultra-550b-a55b:free | core6 | 3 | 0.000 [0.000,0.561] | 1.000 | 1.000 | 0.667 (n=3) |
| nvidia/nemotron-3-ultra-550b-a55b:free | full9 | 6 | 0.000 [0.000,0.390] | 1.000 | 0.833 | 0.000 (n=0) |

## Field recovery (non-edit conditions pooled)

| Field | gemini-3.1-flash-lite | gemini-3.6-flash | nvidia/nemotron-3-ultra-550b-a55b:free |
|---|---|---|---|
| agent | 0.674 | 0.722 | 0.778 |
| patient | 0.642 | 0.722 | 0.667 |
| predicate | 0.689 | 0.556 | 0.611 |
| polarity | 0.893 | 0.944 | 0.944 |
| quantity | 0.992 | 1.000 | 1.000 |
| time_dir | 0.851 | 0.944 | 0.889 |
| modality | 0.972 | 0.944 | 0.944 |
| attribution | 0.982 | 1.000 | 1.000 |
| causation | 0.881 | 1.000 | 1.000 |

## Id-free cross-sentence false authentications

| Extractor | Contract | Count / trials | Rate (95% upper) |
|---|---|---|---|
| gemini-3.1-flash-lite | cat4 | 817/85680 | 9.54e-03 [8.91e-03,1.02e-02] |
| gemini-3.1-flash-lite | cat6 | 202/85680 | 2.36e-03 [2.05e-03,2.70e-03] |
| gemini-3.1-flash-lite | core6 | 0/85680 | 0.00e+00 [0.00e+00,4.50e-05] |
| gemini-3.1-flash-lite | full9 | 0/85680 | 0.00e+00 [0.00e+00,4.50e-05] |
| gemini-3.6-flash | cat4 | 16/2142 | 7.47e-03 [4.60e-03,1.21e-02] |
| gemini-3.6-flash | cat6 | 4/2142 | 1.87e-03 [7.26e-04,4.79e-03] |
| gemini-3.6-flash | core6 | 0/2142 | 0.00e+00 [0.00e+00,1.79e-03] |
| gemini-3.6-flash | full9 | 0/2142 | 0.00e+00 [0.00e+00,1.79e-03] |
| nvidia/nemotron-3-ultra-550b-a55b:free | cat4 | 16/2142 | 7.47e-03 [4.60e-03,1.21e-02] |
| nvidia/nemotron-3-ultra-550b-a55b:free | cat6 | 3/2142 | 1.40e-03 [4.76e-04,4.11e-03] |
| nvidia/nemotron-3-ultra-550b-a55b:free | core6 | 0/2142 | 0.00e+00 [0.00e+00,1.79e-03] |
| nvidia/nemotron-3-ultra-550b-a55b:free | full9 | 0/2142 | 0.00e+00 [0.00e+00,1.79e-03] |

## Contract entropy and collision floor on the open-domain specs

Distinct gold phrases: 110 agents, 119 patients, 41 predicates.

| Contract | Collision floor f | H2 (bits) | Entropy H (bits) | Gold pairwise collisions |
|---|---|---|---|---|
| cat4 | 8.604e-03 | 6.86 | 7.09 | 62/7140 |
| cat6 | 1.227e-03 | 9.67 | 10.07 | 23/7140 |
| core6 | 4.655e-06 | 17.71 | 18.50 | 0/7140 |
| full9 | 5.622e-09 | 27.41 | 28.38 | 0/7140 |

Crossover to the 2^-32 tag bound (Prop. 3): core6 V*=6079.1 per open field (measured effective vocab: agent 97.3, predicate 19.0); full9 V*=174.0 per open field (agent 97.3, patient 118.0, predicate 19.0).

Per-field collision probability and entropy (gold specs):

| Field | Distinct | H (bits) | H2 (bits) | Collision prob |
|---|---|---|---|---|
| agent | 110 | 6.72 | 6.60 | 0.0103 |
| patient | 119 | 6.89 | 6.88 | 0.0085 |
| predicate | 41 | 4.70 | 4.25 | 0.0526 |
| polarity | 2 | 1.00 | 1.00 | 0.5001 |
| quantity | 9 | 3.15 | 3.12 | 0.1150 |
| time_dir | 3 | 1.57 | 1.56 | 0.3400 |
| modality | 3 | 1.49 | 1.40 | 0.3800 |
| attribution | 3 | 1.37 | 1.18 | 0.4400 |
| causation | 3 | 1.50 | 1.41 | 0.3751 |

## Cross-generator breakdown (core6 sentence TPR by writer role)

| Extractor | Writer | Clean | Para | KO | ZH | DE | AR |
|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | W1 (openai/gpt-oss-120b) | 0.833 | 0.017 | 0.367 | 0.383 | 0.383 | 0.417 |
| gemini-3.1-flash-lite | W2 (meta-llama/llama-3.3-70b-instruct) | 0.700 | 0.067 | 0.317 | 0.300 | 0.300 | 0.417 |
| gemini-3.6-flash | W1 (openai/gpt-oss-120b) | 1.000 | 0.000 | 0.333 | - | - | - |
| gemini-3.6-flash | W2 (meta-llama/llama-3.3-70b-instruct) | 0.667 | 0.000 | 0.333 | - | - | - |
| nvidia/nemotron-3-ultra-550b-a55b:free | W1 (openai/gpt-oss-120b) | 1.000 | 0.000 | 0.667 | - | - | - |
| nvidia/nemotron-3-ultra-550b-a55b:free | W2 (meta-llama/llama-3.3-70b-instruct) | 0.667 | 0.000 | 0.333 | - | - | - |

## Extraction parse coverage

- gemini-3.1-flash-lite: 840/840 batches parsed
- gemini-3.6-flash: 24/24 batches parsed
- nvidia/nemotron-3-ultra-550b-a55b:free: 24/24 batches parsed
