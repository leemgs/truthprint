# W4-B — independent open-weight extractor X5 on the Truthprint open-domain benchmark

- Model: `Qwen/Qwen2.5-7B-Instruct` (X5), frozen X1 prompt, batch 6, greedy, max_new_tokens 700
- Coverage X5 (raw_ok / n): {"clean": {"raw_ok": 120, "n": 120, "n_expected": 120}, "para": {"raw_ok": 120, "n": 120, "n_expected": 120}, "t1_ko": {"raw_ok": 120, "n": 120, "n_expected": 120}, "t1_zh": {"raw_ok": 120, "n": 120, "n_expected": 120}, "t1_de": {"raw_ok": 120, "n": 120, "n_expected": 120}, "t1_ar": {"raw_ok": 120, "n": 120, "n_expected": 120}, "edit": {"raw_ok": 120, "n": 120, "n_expected": 120}}

## X5 (open weights)

| Contract | Clean sent | Para sent | Trans sent (mean) | Trans doc attr (mean) | Clean all-9 exact |
|---|---|---|---|---|---|
| core6 | 0.675 | 0.025 | 0.081 | 0.000 | 0.525 |
| robust7 | 0.650 | 0.017 | 0.067 | 0.000 | 0.525 |
| full9 | 0.525 | 0.017 | 0.015 | 0.000 | 0.525 |
| cat4 | 0.683 | 0.575 | 0.542 | 0.750 | 0.525 |
| cat6 | 0.567 | 0.350 | 0.308 | 0.167 | 0.525 |

## X1 (gemini-3.1-flash-lite, committed)

| Contract | Clean sent | Para sent | Trans sent (mean) | Trans doc attr (mean) | Clean all-9 exact |
|---|---|---|---|---|---|
| core6 | 0.767 | 0.042 | 0.360 | 0.250 | 0.608 |
| robust7 | 0.758 | 0.033 | 0.348 | 0.229 | 0.608 |
| full9 | 0.608 | 0.017 | 0.202 | 0.062 | 0.608 |
| cat4 | 0.767 | 0.675 | 0.758 | 1.000 | 0.608 |
| cat6 | 0.658 | 0.500 | 0.642 | 0.896 | 0.608 |

## X5–X1 agreement (core6 record agreement per condition)

| Condition | agree | n | rate |
|---|---|---|---|
| clean | 90 | 120 | 0.750 |
| para | 63 | 120 | 0.525 |
| t1_ko | 17 | 120 | 0.142 |
| t1_zh | 19 | 120 | 0.158 |
| t1_de | 9 | 120 | 0.075 |
| t1_ar | 17 | 120 | 0.142 |
| edit | 75 | 120 | 0.625 |

Notes: gold is the declared open-domain specification (not human labels); authentication uses the same KEY/NONCE/tag_bits/contracts as eval_open_domain.py; document attribution = >= half (>= 5/10) of a document's sentences authenticate.
