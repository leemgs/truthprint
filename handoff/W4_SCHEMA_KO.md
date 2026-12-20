# W4 Baseline Comparison — Data Schema

Output schema for main-track review W4 ("same-condition real-data comparison with official baselines").
The notebook `Truthprint_W4_Baselines_Kaggle.ipynb` produces the files below, and
`code/scripts/eval_baselines_real.py` scores them.

## `05_baseline_outputs.jsonl`

One line = one (method, document, condition, watermarked?) record. Required fields:

| Field | Type | Meaning |
|---|---|---|
| `method` | str | Detector name (e.g., `KGW`, `SynthID`, `SIR`, `SemStamp`) |
| `impl` | str | Exact implementation/model/hyperparameters (for reproduction). E.g., `MarkLLM SynthID, LLM=gpt2` |
| `doc_id` | str | Document identifier (same as Truthprint sources) |
| `condition` | str | `clean` \| `rt` (round-trip) \| `ko` \| `hi` \| `zh` \| `ar` \| `de` |
| `watermarked` | bool | `true` = positive (watermarked), `false` = null (unwatermarked) — **required for FPR calibration** |
| `score` | float | Detector score (higher = more watermarked; z-score, etc.) |
| `payload_ok` | bool/null | (Optional) Whether the payload is exactly recovered for multi-bit methods; `null` if absent |

### Core rules (scientific honesty)
1. **Same pipeline:** Every method watermarks the **same source content**, goes through the **same real NLLB
   translation** (six conditions), and is judged by **its own detector**. This is the apples-to-apples condition.
2. **Nulls required:** Each method must include `watermarked=false` records (scores of unwatermarked generations).
   The scorer calibrates the 1% FPR threshold from this distribution.
3. **Condition codes** must be one of the seven above, matching the Truthprint language axis.

## Using the scorer
```bash
python3 code/scripts/eval_baselines_real.py 05_baseline_outputs.jsonl \
    --truthprint paper/results/provenance_realmt.json --fpr 0.01 --out paper/results
```
Output: `baselines_real.{json,md}` — method×condition TPR@1%FPR (Wilson CI) + ROC-AUC (bootstrap CI),
merged into the same table with Truthprint meaning-based provenance numbers.

## Minimum vs. recommended
- **Minimum (guaranteed):** one self-contained KGW implementation (real LLM + real z-score) — gives real
  token-level baseline numbers without MarkLLM. Measures the "collapse after translation" predicted by He et al. (2024).
- **Recommended:** add SynthID and SIR via MarkLLM (optional block in notebook Cell 5). APIs may vary by version,
  so it is wrapped in try/except; KGW results survive failure.
- **Optional:** add SemStamp/SWAN, etc., in the same schema if official repos are available.
