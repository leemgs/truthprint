# QUICKSTART — Step-by-Step Copy/Paste Guide

> **🚀 If the terminal feels like a hassle, just run cells in a browser notebook (Kaggle and Colab both supported):**
> - **Colab:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/leemgs/truthprint/blob/main/handoff/Truthprint_Handoff_Colab.ipynb)
> - **Kaggle:** New Notebook → File → Import Notebook → paste into Link
>   `https://raw.githubusercontent.com/leemgs/truthprint/main/handoff/Truthprint_Handoff_Kaggle.ipynb`
>   and set **Settings → Internet → On**.
>
> The notebook handles cloning, installation, translation (free Google Translate), annotation drafts,
> validation, and zip download just by running cells, and detects the environment automatically.
> Below is the same procedure for a local terminal.

You only need to **run these yourself**. Copy each block directly into your terminal.
(macOS/Linux. On Windows PowerShell, replace `python3` with `python`.)

---

## STEP 0 — Get the repository + prepare Python

```bash
git clone https://github.com/leemgs/truthprint
cd truthprint
python3 -m venv .venv && source .venv/bin/activate
python3 -m pip install --upgrade pip
cd code && python3 -m pip install -e ".[dev]" && cd ..
```

---

## STEP 1 — Confirm what I built actually runs (optional but recommended)

```bash
cd code
truthprint selftest          # P1–P4, L1–L3 => SELFTEST: PASS
truthprint challenge         # per-field typed=1.000 / no_mac=0.000 / embed≈0.01
pytest -q                    # full test suite passes
python scripts/eval_challenge.py   # regenerate paper/results/challenge_results.md
cd ..
```

---

## STEP 2 — Create a working folder (copy the examples)

```bash
cp -r handoff/samples my_handoff_data
ls my_handoff_data
```

Now fill the files inside `my_handoff_data/` with **real data**.
Leave `01_source_items.jsonl` and `split.json` as they are (provided by me).

---

## STEP 3 — Extract the list of source sentences to translate

Running the following saves the English sentences to translate into `to_translate.csv`.

```bash
python3 - <<'PY'
import json, csv
rows = []
with open("my_handoff_data/01_source_items.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        for sid, text in r["watermarked_text"].items():
            rows.append((r["doc_id"], sid, text))
with open("my_handoff_data/to_translate.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["doc_id","sent_id","source_text"]); w.writerows(rows)
print(f"{len(rows)} sentences -> my_handoff_data/to_translate.csv")
for _, sid, t in rows: print(" ", sid, "|", t)
PY
```

---

## STEP 4 — Transform with a real translator/paraphraser  ⭐ your core task

- Translate/paraphrase/summarize the `source_text` in `to_translate.csv` with a **real system**
  (Google/DeepL/NLLB/GPT/Claude, etc.).
- Fill the results into `my_handoff_data/02_transformations.jsonl`.
  Use the example file's format, but **always change** these two:
  - `output_text` → the actual transformed result
  - `system` → the actual system name + version (no `REPLACE...` placeholder may remain)
- Minimum language pairs: EN→KO, EN→HI, KO→EN. Also round-trip / paraphrase / summary if possible.

Format reminder (one JSON per line):

```json
{"transform_id":"D0001-s1-ko","doc_id":"D0001","sent_id":"D0001-s1","transform_type":"translation","direction":"en->ko","system":"DeepL-2026.09","params":{},"output_text":"<actual translation>","round_trip":false}
```

---

## STEP 5 — Human annotation of transformed sentences  ⭐ your core task

- For each `transform_id`, read the transformed sentence and fill
  `my_handoff_data/03_annotations.jsonl`.
- Fill: `invariants_observed` (6 fields + agent/patient/predicate/quantity),
  `carriers_observed` (voice active/passive, time_position front/end, reliable true/false),
  `invariant_preserved` (whether meaning was preserved). Field definitions are in
  `handoff/schemas/SCHEMA_KO.md`.
- If possible, use two annotators (different `annotator_id`).

Format reminder:

```json
{"transform_id":"D0001-s1-ko","annotator_id":"A1","invariants_observed":{"agent":"the developer","patient":"server error","predicate":"FIX","quantity":1,"polarity":"positive","time_dir":"previous","modality":"asserted","attribution":"none","causation":"none"},"carriers_observed":[{"carrier":"voice","value":"active","reliable":true},{"carrier":"time_position","value":"end","reliable":false}],"invariant_preserved":true,"notes":""}
```

---

## STEP 6 — (Recommended) Human meaning-equivalence judgment / (Optional) baseline outputs

```bash
# 04_human_factuality.csv : fill human_equivalent(1/0) for benign/altering pairs
# 05_baseline_outputs.jsonl : official baseline detector scores such as SynthID/SemStamp (if available)
```

Both just follow the example formats. If difficult, you can skip STEP 6.

---

## STEP 7 — Check the format with the validator (repeat until 0 errors)

```bash
python3 handoff/validate_handoff.py my_handoff_data
```

- When `RESULT: READY` appears, you are done.
- If `PLACEHOLDER` warnings remain, `output_text`/`system` in STEP 4 were not changed yet.
- If `[ERROR]` appears, fix that line and run again.

---

## STEP 8 — Send it to me

Once validation says `READY`, tell me in this session:

```
Filled my_handoff_data and validate says READY. Please run the real experiments and fill the paper tables.
```

- Commit and push the folder (e.g., `git checkout -b data/handoff && cp -r my_handoff_data handoff/real_data && git add -A && git commit -m "add real handoff data" && git push -u origin data/handoff`),
  or attach the files.
- Then I will: run detection on the real transformations → held-out calibration → TPR@{1, 0.1, 0.01}%FPR +
  bootstrap 95% CI → per-field metrics/ValidRemoval/ablation → fair baseline comparison →
  reflect **measured numbers** in `paper/main.tex` tables/body (+ ACL synchronization).

---

## Common Sticking Points

- If `pip install` is slow, retry (network). `-e "code/[dev]"` is run from the repository root.
- JSONL is **one JSON per line**. Do not join with commas or wrap in an array.
- Never change `nonce_hex`/`key_id`/`message_bits` (changing them breaks detection).
- Starting small is fine: 5–10 documents per language pair as a pilot → confirm the pipeline, then scale up.
- If **`TooManyRequests` (429)** keeps appearing in notebook STEP 4 (especially on Kaggle), the data-center IP
  is blocked by Google's free endpoint. STEP 4 already falls back **MyMemory → Google**, but if both are
  blocked, run **STEP 4B (local NLLB)** — it downloads the model and translates **offline**, independent of IP blocks.
