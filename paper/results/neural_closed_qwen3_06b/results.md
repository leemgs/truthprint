# Local open-weight neural frontend (Qwen3-0.6B) on all closed-domain NLLB translations

- Model: Qwen3-0.6B (GGUF Q4_K_M, unsloth/Qwen3-0.6B-GGUF, HF revision 50968a4468ef4233ed78cd7c3de230dd1d61a56b)
- Runner: llama.cpp b13869 llama-server, greedy (temperature 0), n_predict 90, context 768, 4 CPU threads
- Prompt: truthprint.neural_parser.build_prompt (frozen) + Qwen3 /no_think suffix
- Records: 4800 translations (all 4,800 realmt_b2 translations (50 docs x 6 conditions)); 300 complete 16-sentence document-condition units (50 documents x 6 conditions).
- Scope: this is a small local open-weight model, NOT the hosted X1 extractor; hosted X1 on the 4,800 translations remains unmeasured.

## Per-field recovery over all 4,800 translations (prediction == gold after canonical normalisation)

| Field | Rate | 95% Wilson CI | k / n |
|---|---|---|---|
| agent | 0.0369 | [0.0319, 0.0426] | 177/4800 |
| patient | 0.1302 | [0.1210, 0.1400] | 625/4800 |
| predicate | 0.5587 | [0.5447, 0.5727] | 2682/4800 |
| polarity | 0.7154 | [0.7025, 0.7280] | 3434/4800 |
| quantity | 0.8246 | [0.8136, 0.8351] | 3958/4800 |
| time_dir | 0.8452 | [0.8347, 0.8552] | 4057/4800 |
| modality | 0.3908 | [0.3771, 0.4047] | 1876/4800 |
| attribution | 0.3431 | [0.3298, 0.3567] | 1647/4800 |
| causation | 0.3415 | [0.3282, 0.3550] | 1639/4800 |
| **all 9 exact** | **0.0000** | [0.0000, 0.0008] | 0/4800 |

## Sentence authentication over all 4,800 translations (32-bit HMAC tag; own gold tag)

| Contract | TPR | 95% Wilson CI | k / n | RT | KO | HI | ZH | AR | DE |
|---|---|---|---|---|---|---|---|---|---|
| cat4 | 0.1869 | [0.1761, 0.1982] | 897/4800 | 0.333 | 0.131 | 0.195 | 0.212 | 0.050 | 0.200 |
| cat6 | 0.0285 | [0.0242, 0.0336] | 137/4800 | 0.059 | 0.021 | 0.039 | 0.015 | 0.005 | 0.033 |
| core6 | 0.0025 | [0.0014, 0.0044] | 12/4800 | 0.000 | 0.000 | 0.004 | 0.000 | 0.005 | 0.006 |
| robust7 | 0.0015 | [0.0007, 0.0030] | 7/4800 | 0.000 | 0.000 | 0.003 | 0.000 | 0.001 | 0.005 |
| full9 | 0.0000 | [0.0000, 0.0008] | 0/4800 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

## Document attribution (>= 8/16 sentences authenticate) over all 300 complete document-condition units

| Contract | doc attribution | 95% Wilson CI | k / n | RT | KO | HI | ZH | AR | DE |
|---|---|---|---|---|---|---|---|---|---|
| cat4 | 0.0200 | [0.0092, 0.0429] | 6/300 | 6/50 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 |
| cat6 | 0.0000 | [0.0000, 0.0126] | 0/300 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 |
| core6 | 0.0000 | [0.0000, 0.0126] | 0/300 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 |
| robust7 | 0.0000 | [0.0000, 0.0126] | 0/300 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 |
| full9 | 0.0000 | [0.0000, 0.0126] | 0/300 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 | 0/50 |

Result: the small local neural frontend recovers the closed categorical fields partially (polarity 0.715, quantity 0.825, time_dir 0.845) but agent (0.037), patient (0.130), predicate (0.559), modality (0.391), attribution (0.343) and causation (0.342) poorly, and no sentence out of 4,800 is exact on all nine fields; cat4 sentence authentication is 0.187 [0.176,0.198], core6 0.003, and document attribution is 6/300 for cat4 (all six in round-trip English) and 0/300 for cat6/core6/robust7/full9 (Wilson upper 0.013). This confirms the paper's inference that exact-record authentication is sensitive to any canonical disagreement, and it does not replace the hosted-parser run.
