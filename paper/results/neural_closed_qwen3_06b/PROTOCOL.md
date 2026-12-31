# Protocol: local open-weight neural frontend (Qwen3-0.6B) on the closed-domain corpus

Date: 2027-01-01 (KST). Add-on measurement answering the reviewer question "what does an
independent open-weight neural parser recover on the closed-domain NLLB translations?"
No hosted API was used; no existing result was changed.

## Model and runner

| Item | Value |
|---|---|
| Model | `unsloth/Qwen3-0.6B-GGUF`, file `Qwen3-0.6B-Q4_K_M.gguf` (396,705,472 bytes) |
| Hugging Face repository commit | `50968a4468ef4233ed78cd7c3de230dd1d61a56b` (last modified 2025-06-23) |
| Model file SHA-256 | `ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a` |
| Runner | llama.cpp release `b13869` (`llama-server`), CPU 4 threads, `-c 768`, `-np 1` |
| Decoding | greedy (`temperature 0`, `top_k 1`), `n_predict 90`, stops `<|im_end|>`, `<|endoftext|>` |
| Prompt | frozen `truthprint.neural_parser.build_prompt(text, lang)` (the 96-record pilot prompt), wrapped in the Qwen3 chat template with a `/no_think` suffix on the user turn |
| Parsing / normalisation | `truthprint.neural_parser.parse_response` + `normalize_fields` (no gold is shown to the model) |
| Hardware | 4 CPU cores, no GPU; ~1.2-1.5 s per sentence (server restarted every 25 requests to bound memory) |

## Records run

* **All 4,800 `realmt_b2` translations** (50 documents x 6 conditions: RT, KO, HI,
  ZH, AR, DE; 800 per condition), giving **300 complete 16-sentence
  document-condition units**.
* Run order: a seeded random 1,200-sentence sample (Python
  `random.Random(20270101).shuffle`) plus all complete units of D0001--D0012 was
  run first (iter1), then the remaining 2,728 sentences completed the full
  4,800 in iter2; the `in_random_sample` flag in `extractions.json` marks the
  first 1,200. Each record carries `gold`, `raw`, `pred`, `sec`.

## Scoring (offline, deterministic)

`code/scripts/eval_neural_closed_parser.py` re-scores `extractions.json` with the
same protocol as `eval_provenance.py`: key `truthprint-challenge-key-01234567`,
nonce `prov-nonce-01`, 32-bit truncated HMAC tag over `contract_digest(fields)` +
nonce + `sent_id`, contracts `cat4`/`cat6`/`core6`/`robust7`/`full9`, sentence
authentication against the sentence's own gold tag, and the `>= 8/16` document
rule for document attribution. Wilson 95% CIs.

## Results (see `results.md` / `results.json`)

* Field recovery over all 4,800 translations: agent 0.037, patient 0.130,
  predicate 0.559, polarity 0.715, quantity 0.825, time_dir 0.845,
  modality 0.391, attribution 0.343, causation 0.342; all-9 exact **0/4,800**.
* Sentence TPR: cat4 **0.187** [0.176, 0.198], cat6 0.029, core6 0.003,
  robust7 0.002, full9 0.000.
* Document attribution (300 complete units): cat4 **6/300** [0.009, 0.043]
  (all six in round-trip English; 0/50 in each of ko/hi/zh/ar/de); cat6,
  core6, robust7 and full9 **0/300** (Wilson upper 0.013).

## Scope and honesty notes

* This is a **small local model** (0.6B, 4-bit) and is **not** the hosted X1
  extractor; hosted X1 on the 4,800 translations remains unmeasured (no API key
  was available, and no hosted call was made).
* Nothing in the committed corpus, extraction reference, or earlier results was
  modified. The extraction cache is stored as `extractions.json` (not `.jsonl`)
  so the documented JSONL dataset manifest pattern is unchanged; its SHA-256 is
  `ee2a4d0336ad1699ff504308531dd01a7d8192a0969b42b8b0aad8d1a28e5be6`
  (4,728,378 bytes).
