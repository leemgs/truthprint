# Local open-weight neural frontend (Qwen3-0.6B) on the closed-domain NLLB translations

- Model: Qwen3-0.6B (GGUF Q4_K_M, unsloth/Qwen3-0.6B-GGUF, HF revision 50968a4468ef4233ed78cd7c3de230dd1d61a56b)
- Runner: llama.cpp b13869 llama-server, greedy (temperature 0), n_predict 90, context 768, 4 CPU threads
- Prompt: truthprint.neural_parser.build_prompt (frozen) + Qwen3 /no_think suffix
- Sentence sample: 1200 seeded random translations (seed 20270101); document subset: 12 complete documents D0001--D0012 x 6 conditions = 72 complete 16-sentence document-condition units (contiguous id slice D0001--D0012 x 6 conditions, completed after sentence sample).
- Scope: this is a small local open-weight model, NOT the hosted X1 extractor; hosted X1 on the 4,800 translations remains unmeasured.

## Sentence sample: per-field recovery (prediction == gold after canonical normalisation)

| Field | Rate | 95% Wilson CI | k / n |
|---|---|---|---|
| agent | 0.0367 | [0.0274, 0.0489] | 44/1200 |
| patient | 0.1542 | [0.1348, 0.1757] | 185/1200 |
| predicate | 0.5692 | [0.5410, 0.5969] | 683/1200 |
| polarity | 0.7133 | [0.6871, 0.7382] | 856/1200 |
| quantity | 0.7992 | [0.7756, 0.8209] | 959/1200 |
| time_dir | 0.8392 | [0.8173, 0.8589] | 1007/1200 |
| modality | 0.3842 | [0.3571, 0.4120] | 461/1200 |
| attribution | 0.3475 | [0.3211, 0.3749] | 417/1200 |
| causation | 0.3033 | [0.2780, 0.3299] | 364/1200 |
| **all 9 exact** | **0.0000** | [0.0000, 0.0032] | 0/1200 |

## Sentence sample: id-addressed authentication (32-bit HMAC tag; own gold tag)

| Contract | TPR | 95% Wilson CI | k / n | RT | KO | HI | ZH | AR | DE |
|---|---|---|---|---|---|---|---|---|---|
| cat4 | 0.1775 | [0.1569, 0.2001] | 213/1200 | 0.364 | 0.163 | 0.171 | 0.186 | 0.019 | 0.180 |
| cat6 | 0.0242 | [0.0169, 0.0345] | 29/1200 | 0.037 | 0.035 | 0.028 | 0.021 | 0.000 | 0.025 |
| core6 | 0.0042 | [0.0018, 0.0097] | 5/1200 | 0.000 | 0.000 | 0.000 | 0.000 | 0.005 | 0.020 |
| robust7 | 0.0025 | [0.0009, 0.0073] | 3/1200 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.015 |
| full9 | 0.0000 | [0.0000, 0.0032] | 0/1200 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

## Document attribution (>= 8/16 sentences authenticate) on 72 complete document-condition units D0001--D0012

| Contract | doc attribution | 95% Wilson CI | k / n | RT | KO | HI | ZH | AR | DE |
|---|---|---|---|---|---|---|---|---|---|
| cat4 | 0.0000 | [0.0000, 0.0507] | 0/72 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |
| cat6 | 0.0000 | [0.0000, 0.0507] | 0/72 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |
| core6 | 0.0000 | [0.0000, 0.0507] | 0/72 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |
| robust7 | 0.0000 | [0.0000, 0.0507] | 0/72 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |
| full9 | 0.0000 | [0.0000, 0.0507] | 0/72 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |

Result: the small local neural frontend recovers the closed categorical fields partially (polarity 0.71, quantity 0.80, time_dir 0.84) but agent (0.04), patient (0.15), modality (0.38), attribution (0.35) and causation (0.30) poorly, and no sentence out of 1,200 is exact on all nine fields; cat4 sentence authentication is 0.178 and document attribution is 0/72 for every contract. This confirms the paper's inference that exact-record authentication is sensitive to any canonical disagreement, and it does not replace the hosted-parser run.
