# W5 Neural Parser — Data Schema

Output schema for main-track review W5 ("a wide-coverage parser, not a lexicon").
The notebook `Truthprint_W5_NeuralParser_Kaggle.ipynb` produces the following, and
`code/scripts/eval_neural_parser.py` scores it.

## `neural_parser_outputs.jsonl`
One line = one (sentence, condition) record.

| Field | Type | Meaning |
|---|---|---|
| `sent_id` | str | Sentence identifier |
| `lang` | str | `en`\|`ko`\|`hi`\|`zh`\|`ar`\|`de` (language passed to the parser) |
| `condition` | str | `clean`\|`rt`\|`ko`\|`hi`\|`zh`\|`ar`\|`de` |
| `domain` | str | `template` (closed vocabulary) \| `open` (open domain, out-of-vocabulary) |
| `text` | str | (Translated) sentence text |
| `gold` | dict | Gold values for the nine invariant fields (agent, patient, predicate, polarity, quantity, time_dir, modality, attribution, causation) |
| `pred` | dict | The nine fields extracted by the neural model (JSON) |

## Using the scorer
```bash
python3 code/scripts/eval_neural_parser.py neural_parser_outputs.jsonl --out paper/results
```
Output `neural_parser.{json,md}`:
- **Per-field recovery** (pred==gold, Wilson CI) and all-exact,
- **Per-domain** (template vs. open) recovery,
- **lexicon vs. neural head-to-head** — the scorer runs the repository's lexicon extractor
  (`multilingual.extract_invariants`) on the same `text` to compare both frontends on the same input.

## Key: why this closes W5
- The lexicon extractor is strong in the closed domain but abstains/misreads on open-domain vocabulary
  ("central bank", "RAISE", etc.).
- The neural parser (instruct LLM → nine-field JSON, `truthprint.neural_parser`) has the **same drop-in
  interface** (`extract(text,lang)->dict`), so provenance/authentication code can be swapped without changes.
- The decisive result is the `open` domain rows: where the lexicon breaks down, the neural parser holding
  up measures the wide-coverage parser that the paper left as "future work."

## Honesty notes
- Open-domain gold is a small hardcoded set in the notebook (six sentences). To scale up, ask me to add sentences/gold.
  Large-scale real evaluation should use human annotation (with κ; NEXT_STEPS B3).
- `pred` is the model output normalized by `neural_parser.parse_response`; fields that fail parsing are
  honestly left as `None` (not guessed).
