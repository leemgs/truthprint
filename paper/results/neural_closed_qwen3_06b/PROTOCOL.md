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

* **Sentence sample**: seeded random sample of 1,200 of the 4,800 `realmt_b2`
  translations (Python `random.Random(20270101).shuffle`, first 1,200), ~200 per
  condition (RT 187, KO 202, HI 211, ZH 194, AR 206, DE 200), marked
  `in_random_sample: true` in `extractions.json`.
* **Document subset**: all 16 sentences x 6 conditions of the first 12 source
  documents `D0001`--`D0012` (72 complete 16-sentence document-condition units;
  a contiguous id slice completed after the sentence sample, **not** a random
  document sample). 2,072 unique sentence extractions in total.

## Scoring (offline, deterministic)

`code/scripts/eval_neural_closed_parser.py` re-scores `extractions.json` with the
same protocol as `eval_provenance.py`: key `truthprint-challenge-key-01234567`,
nonce `prov-nonce-01`, 32-bit truncated HMAC tag over `contract_digest(fields)` +
nonce + `sent_id`, contracts `cat4`/`cat6`/`core6`/`robust7`/`full9`, sentence
authentication against the sentence's own gold tag, and the `>= 8/16` document
rule for document attribution. Wilson 95% CIs.

## Results (see `results.md` / `results.json`)

* Field recovery on the 1,200-sentence sample: agent 0.037, patient 0.154,
  predicate 0.569, polarity 0.713, quantity 0.799, time_dir 0.839,
  modality 0.384, attribution 0.348, causation 0.303; all-9 exact **0/1,200**.
* Sentence TPR: cat4 **0.178** [0.157, 0.200], cat6 0.024, core6 0.004,
  robust7 0.003, full9 0.000.
* Document attribution (72 complete units, D0001--D0012 x 6): **0/72** for every
  contract (Wilson upper 0.0507).

## Scope and honesty notes

* This is a **small local model** (0.6B, 4-bit) and is **not** the hosted X1
  extractor; hosted X1 on the 4,800 translations remains unmeasured (no API key
  was available, and no hosted call was made).
* The document subset is a contiguous id slice, not a random document sample;
  the upper CI bound 0.0507 on 0/72 is compatible with the `cat4` sentence TPR
  of 0.178 (the probability that a 16-sentence document reaches 8/16 at an
  independent per-sentence rate of 0.178 is about 0.002).
* Nothing in the committed corpus, extraction reference, or earlier results was
  modified. The extraction cache is stored as `extractions.json` (not `.jsonl`)
  so the documented JSONL dataset manifest pattern is unchanged; its SHA-256 is
  `e35bc63acba284e72c6b862e8490f5a20252e3fdcc0626e6ee65d4577da6378e`.
