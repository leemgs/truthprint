# W5 Neural Parser — Kaggle/Colab Copy-and-Paste Procedure

Main track W5: replace the lexicon with a **wide-coverage neural parser** and compare it
head-to-head with the lexicon on the same real-MT translations and open-domain sentences.
Run in the author's environment; it needs a GPU. No human annotation is needed (six
open-domain gold sentences are built in).

## Procedure (about 10–20 minutes, GPU T4)
1. Kaggle → New Notebook (or Colab). Settings:
   - **Internet: On**
   - **Accelerator: GPU T4**
2. Upload `handoff/Truthprint_W5_NeuralParser_Kaggle.ipynb`, or clone in the first cell:
   ```python
   !git clone --depth 1 https://github.com/leemgs/truthprint /kaggle/working/truthprint
   ```
   Open the notebook and click **Run All**.
3. The last cell creates `w5_results.zip`. Download it and send it to me.

## Zip contents
- `neural_parser_outputs.jsonl` — per-sentence gold + neural predictions.
- `neural_parser.md` / `.json` — per-field and per-domain recovery + lexicon vs. neural comparison table.

## When I receive the zip
- Re-score with `eval_neural_parser.py` (fixing CIs), then add the **neural parser's
  open-domain recovery** to the paper's §Stage-2 section and replace the sentence
  "wide-coverage parser is future work" with measured results.

## Running via a free API (no GPU needed, recommended)
Cell 4 uses a **free OpenAI-compatible API** by default (parsing is structured extraction,
so substituting a hosted model preserves validity). Obtain a key from one of the free providers:
- OpenRouter: `BASE=https://openrouter.ai/api/v1`, `MODEL=meta-llama/llama-3.3-70b-instruct:free`
- Groq: `BASE=https://api.groq.com/openai/v1`, `MODEL=llama-3.3-70b-versatile`
- Gemini (OpenAI-compatible): `BASE=https://generativelanguage.googleapis.com/v1beta/openai`, `MODEL=gemini-2.0-flash`

Configure in either way:
```python
import os
os.environ['TRUTHPRINT_API_KEY']='<your free key>'
os.environ['TRUTHPRINT_API_BASE']='https://openrouter.ai/api/v1'
os.environ['TRUTHPRINT_API_MODEL']='meta-llama/llama-3.3-70b-instruct:free'
```
Or edit `API_KEY/BASE/MODEL` directly at the top of Cell 4. This path runs **without a GPU**
in the notebook or locally (NLLB-600M is small enough for a few minutes on CPU). To use a
local model, set `USE_API=False` in Cell 4 (GPU recommended then).

## Knobs
- Change the free API model: `TRUTHPRINT_API_MODEL` (or Cell 4 `MODEL`). Instruct models recommended.
- Local mode (`USE_API=False`) `LLM_ID`: default `Qwen/Qwen2.5-1.5B-Instruct`, changeable.
- Number of open-domain sentences (Cell 2 `OPEN`): increasing it narrows open-domain CIs. Ask me to add more sentences/gold.
- Adjust the closed vs. open ratio with Cell 2's `template`/`open` mix.

## Why this closes W5
- The paper's Stage-2 is a **lexicon**, limited to a closed domain (review W5).
- This procedure runs a **neural parser** with the same drop-in interface on a real LLM and
  measures recovery in the open domain where the lexicon breaks down — provenance/authentication code stays unchanged; only the frontend is swapped (`truthprint.neural_parser.NeuralInvariantExtractor`).
