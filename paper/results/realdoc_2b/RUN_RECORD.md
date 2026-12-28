# RUN RECORD — Truthprint 2B (real-document Wikipedia stress test), R21

Protocol provenance, deviations, run history and reproduction. Result numbers: `realdoc_2b.md`
and `realdoc_2b.json`.

## 1. Pre-registration

- v1 protocol `realdoc_r6_2b_protocol.md` locked 2026-12-24 23:59 / 2026-12-25 00:06 KST:
  120 English Wikipedia articles x 10 sentences (seed 20261225, CC BY-SA 4.0), six text
  conditions (clean, paraphrase, t1_ko, t1_zh, t1_de, t1_ar), contracts cat4/cat6/core6/robust7/full9,
  32-bit HMAC tag, document rule >= 5/10, block stress s in {2,4,8} (D = 60 documents, 16 slots,
  >= 8/16), verdict rules H2B-a (core6, 6-condition: PASS iff 0 false pairs and Wilson upper
  < 5e-4), H2B-b (cat4 primary: break if observed >= 5e-3; consistent if within x2 of the
  design-matched prediction), H2B-c (contract ladder) and the conservative-threshold sweep.
- v2 addendum `realdoc_r6_2b_protocol_v2_zerocost_addendum.md` locked 2026-12-25 00:45 KST:
  supersedes only the model/execution section — $0 open-weight models, no paid API calls:
  X1' = Qwen/Qwen2.5-3B-Instruct, P' = Qwen/Qwen2.5-7B-Instruct (paraphrase),
  T1' = Qwen/Qwen2.5-7B-Instruct (translation), X2' = Qwen/Qwen2.5-7B-Instruct
  (24-document seeded subset, 4 conditions; Apache-2.0). Prompts, seeds, contracts and scoring
  are unchanged (committed open-domain prompts and parsers).
- Gold definition (honest label): the gold record of a sentence is the clean-text extraction
  record of X1' — an **extracted-record gold, NOT a human label**. Clean-condition TPR and
  document attribution are 1.0 by construction (self-consistency, not accuracy).

## 2. Run history (KST)

1. 2026-12-26 11:13 -> 23:13: first v2 attempt on Kaggle T4x2 stopped at the 12-hour batch
   limit with partial checkpoints: 03_paraphrases 1,200 rows, 04_translations 4,800 rows,
   05_extractions 2,706 rows (incomplete stage), raw_responses 946 rows. No score was computed
   from these partial files.
2. 2026-12-27 09:57 -> 10:11: a single-GPU continuation added 33 X1' t1_ko batches
   (+198 rows) -> 05_extractions 2,904 rows, raw_responses 979 rows.
3. 2026-12-27 18:43:54 start -> about 7 h 08 min: resumed the 696 remaining extraction batches
   (X1' 544 + X2' 152 = 4,166 sentences) without re-running the text stage -> **7,070
   extraction rows, 0 remaining batches (COVERAGE_OK)**.
4. 2026-12-28: the first scoring pass aborted with a `KeyError` because rows that are absent
   (whole-document translation abstentions) were not expected by the scoring code. The completed
   extraction output was recovered and **only the offline scoring was re-run** (no
   re-extraction); the missing-row handling was made explicit as two conventions:
   - `exclude` (primary): conditional on translation success (73,304 ordered wrong-document
     pairs, 616 present query-document-condition units x 119);
   - `no-match` (sensitivity): full denominator (85,680 pairs); a missing sentence never matches.
   Filling absent rows with all-`None` records is not no-match (it inflates the core6 false
   pairs from 40 to 557) and was not used.

## 3. Deviations (recorded at the time, carried here)

- Translator: the v2 addendum replaced NLLB-200-distilled-600M with the LLM translator T1'
  (`TRANS_PROMPT`, committed open-domain protocol) because the host had no GPU/sentencepiece;
  this was a pre-registered deviation in v1 as well (only the translator differs).
- `dtype fp16` (Tesla T4 has no bf16 kernels); `max_new_tokens` 2,500 (X1') / 3,500 (X2');
  extraction and translation greedy, paraphrase temperature 0.6 / top_p 0.95, seed 20261225;
  up to 3 retries on an unparsable reply with the identical prompt, then a recorded abstention.
- Resume bookkeeping only: the resumed run cuts batches over the full aligned sentence list
  (same prompts byte-for-byte), skips rows already recorded (raw_ok true or false), appends only
  missing rows of a partial batch and fsyncs every append; prompts, seeds, decoding, batch size
  and the scoring code are unchanged.
- **Model-label caveat in the result JSON**: the `config` block of `realdoc_2b.json` retains the
  pre-registered v1 hosted-model labels (`x1_model`, `x2_model`, `p_t1_model`) and the v1
  translator note; these fields are stale. The actual models are the Qwen2.5 models listed in
  section 1 and are recorded per row in the `model` field of `runs/*.jsonl`.
- Sentence-level abstentions stored as present rows: 6 X1' paraphrase sentences (one batch;
  two documents), 12 X2' paraphrase sentences and 6 X2' t1_zh sentences have `raw_ok=false`
  and an all-`None` predicted record; they are scored as present records in both conventions.

## 4. Reproduce the scoring offline (standard library; numpy only for one Monte-Carlo column)

```
cd code
python3 scripts/eval_realdoc_2b.py --missing exclude
python3 scripts/eval_realdoc_2b.py --missing nomatch
# -> ../paper/results/realdoc_2b/verify/verify_<missing>.json
#    ../paper/results/realdoc_2b/verify/block_stress_construction_<missing>.json
```

`verify_exclude.json` equals the `primary_exclude` object of `realdoc_2b.json`.
`verify_nomatch.json` equals the `sensitivity_nomatch` object. Both block-stress construction
files equal `block_stress_construction.json` (the construction uses the clean gold records and
is identical under both conventions). `code/scripts/eval_realdoc_2b.py` is the delivered
scoring file (delivered name `eval_missing_modes.py`) with package imports, default paths, the
lazy numpy import and the construction output location adapted for the repository.

## 5. Integrity (SHA-256 of the delivered files as received)

- `realdoc_2b.json` — `967cd052eafd81cd43142da059330fec6d9c615ea07de531d6e5603d614a02d7`
- `block_stress_construction.json` — `373a466e84186ffdc71480a90c684629f900d5b7a1b5a7dbc0b1343d65bf422f`
- `block_stress_model_validation.json` — `3c866a1770bb98f6ccca450f5457fc9034bde06f8bfc36474a62e53255b4662c`
- delivered result mail bundle (md/json/zip/construction/validation) — runs zip
  `4600a909236a898007081554b746fe1dbc41734db611417376054f5d4b32e17f`, summary md
  `6e39ea5192cad28fd378fb812bdeb915f81f493ee11849773feeaa94c1b40acf`
- `runs/03_paraphrases.jsonl` — `c1bc7c1353e10337aa8476e094dc330f0aff48d854cb50ac800163d7ee36608a`
- `runs/04_translations.jsonl` — `94b560eb9b3a0d81a0e5ce8c8b82f771004c6410050741acf65727ee206ac67e`
- `runs/05_extractions.jsonl` — `9459fd35e99b36a7053d0b533c0e6df6d5aa11af1527628b9d235ad3db89cd8e`
- `runs/raw_responses.jsonl` — `a14a71d8d68ba66a5c8a58efec67b20f77a2decabe2d0c1dd1f56f9fea70aef3`
- `runs/x2_subset_docs.json` — `d529924641269f4312c47f5f1792144ae4691346e6cd96ea3dc6be356cef5bb8`

The runs contain no account identifiers, paths or tokens; text fields are the public Wikipedia
sentences (CC BY-SA 4.0) and model outputs. Data licence: English Wikipedia text under
CC BY-SA 4.0 (per-article titles, revision ids and oldid URLs in `data/01_documents.jsonl` and
`data/ATTRIBUTION.md`).
