# Open-domain 50-sentence verification sheet (blinded annotations; returned labels are an LLM evaluation, NOT human annotation)

This folder contains a deterministic, stratified 50-sentence sample of the
120-sentence open-domain benchmark (`paper/results/open_domain/`) prepared for
human verification of the two things the automated benchmark cannot judge on
its own: whether a translation preserves the meaning of the English source
sentence, and whether the nine extracted fields correctly read that meaning.

## Files

| File | Purpose |
|---|---|
| `human_verification_50.csv` | **Blinded annotation sheet** handed to annotators (50 rows). |
| `human_verification_50_key.csv` | Blinding key (do **not** give this to annotators): `blinded_id` to `sent_id`/`doc_id`/topic/writer/target language, the gold nine-field record, and per-field automatic extractor matches. |
| `human_verification_50_meta.json` | Seed, stratum counts, and selection hash of the deterministic build. |
| `human_verification_50_annotations.csv` | Returned blinded annotations (50/50 rows, one annotator; the returned annotator handle is normalized to `A1` in this released copy). **LLM (Claude) evaluation, NOT human annotation**; human returns for the same sentences are under `paper/results/human_validation_tph/`. |
| `human_verification_50_scores.json` / `.md` | Scorer output on the returned annotations (stats, agreement, strata). |
| `scripts/make_open_domain_human_sheet.py` | Rebuilds the three files deterministically (`--check` verifies they are in sync). |
| `scripts/score_open_domain_human.py` | Scores filled annotation CSV(s): preservation, fluency, field accuracy, inter-annotator agreement, and annotator-vs-automatic agreement. |

## What is in the annotation sheet

Each row pairs one English source sentence with one translation from the
benchmark (Korean, Chinese, German, or Arabic), the nine fields extracted from
**that translation** by the main independent extractor (X1,
`gemini-3.1-flash-lite`), and empty annotation columns. Rows are shuffled and
identified only by `ODH-001` .. `ODH-050`; the original `sent_id`/`doc_id`,
topic, writer model, target language condition name, gold record, and automatic
match flags live only in the key file.

The nine fields and their canonical value forms (see
`code/truthprint/open_domain.py`, `build_batch_prompt`):

| Field | Meaning | Example values |
|---|---|---|
| `agent` | entity performing the main action (canonical lowercase noun phrase, tokens sorted) | `energy ministry` |
| `patient` | entity affected by the action (canonical lowercase noun phrase) | `coal subsidy` |
| `predicate` | main action as an uppercase base-form verb lemma (light stemming) | `REDUC`, `RESTRICT`, `APPROV` |
| `polarity` | `positive` if the event holds; `negative` if negated | `positive` / `negative` |
| `quantity` | integer count of patient entities | `1` .. `9` |
| `time_dir` | `previous` (before the reference time), `following`, or `none` | `previous` |
| `modality` | `asserted` (plain fact), `necessary` (must/should), `possible` (may/might/could) | `asserted` |
| `attribution` | `none`, `report` (report/study/researchers), or `vendor` (company/supplier/industry) | `none` |
| `causation` | `none`, `cause` (because/due to), or `purpose` (in order to/to prevent) | `cause` |

## How to annotate (one row per item, per annotator)

Fill these columns in a copy of `human_verification_50.csv`:

- `annotator_id` — your identifier (any short string; required so multiple
  annotators can be scored).
- `semantic_preservation` — `1` if the translated sentence preserves **every**
  fact of the English source sentence (agent, patient, action, polarity,
  quantity, time direction, modality, attribution/source, causation); `0` if
  any fact is changed, added, or dropped. Judge the translation against the
  source, not against the extracted fields.
- `fluency` — ordinal `1`–`5`: 1 = ungrammatical/incomprehensible, 2 = poor,
  3 = understandable with errors, 4 = natural with minor issues, 5 = fully
  natural in the target language.
- `field_accuracy` — integer `0`–`9`: how many of the nine extracted fields
  (`ext_*`) correctly reflect the meaning of the source sentence. If you also
  fill the per-field `acc_<field>` columns (`1` = correct, `0` = incorrect)
  the score script will derive `field_accuracy` when it is left blank.
- `notes` — optional free-form comments (e.g., the specific field or phrase
  that failed).

Leave a cell blank if you cannot judge it. Do not change the text/field columns.
Annotate the source and translation independently of the key file.

## Returned annotations

`human_verification_50_annotations.csv` is the returned blinded sheet (all 50
rows, one annotator, `annotator_id` normalized to `A1`). The annotator is an
LLM assistant (Claude), **not a human rater**: these labels are an LLM
evaluation, never human annotation, so no human inter-annotator kappa is
available (`inter_annotator_agreement` is empty). Genuine independent human
returns were collected after submission for the frozen TPH-001--050 packet over
the same 50 sentence--language pairs and are stored separately under
`paper/results/human_validation_tph/` (Annotators A/B; preservation 50/50,
field-cell agreement 449/450, kappa 0.908). The A1 labels are never pooled with
those human returns.

Rescore it with:

```bash
cd code
python3 scripts/score_open_domain_human.py \
    --sheet ../paper/results/open_domain/human_verification_50.csv \
    --key ../paper/results/open_domain/human_verification_50_key.csv \
    --annotations ../paper/results/open_domain/human_verification_50_annotations.csv \
    --out ../paper/results/open_domain/human_verification_50_scores
```

Measured results (`human_verification_50_scores.md`): semantic preservation
0.880 [Wilson 0.762, 0.944] (44/50), fluency 4.62 [bootstrap 4.46, 4.76],
field accuracy 8.84/9 (all nine correct 43/50 = 0.860 [0.738, 0.930]).
Agreement with the automatic contract match on the translation is weak
(cat4 0.72, kappa 0.074; core6 0.42, kappa 0.067; full9 0.40, kappa 0.101)
because the automatic match compares extraction with the declared gold spec,
whereas the annotator judges the sentence (extraction accuracy is 0.982 per
field).

## Scoring

```bash
cd code
python3 scripts/score_open_domain_human.py \
    --sheet ../paper/results/open_domain/human_verification_50.csv \
    --key ../paper/results/open_domain/human_verification_50_key.csv \
    --annotations ../path/annotator_A.csv ../path/annotator_B.csv \
    --out ../paper/results/open_domain/human_verification_50_scores
```

The scorer validates values, joins on `blinded_id`, and reports:

- per-annotator and pooled semantic-preservation rate (Wilson 95% CI),
  fluency mean (bootstrap 95% CI) and 1–5 distribution, field-accuracy
  mean/9, all-9-correct rate, and per-field accuracy;
- inter-annotator agreement (Cohen's kappa; quadratic-weighted kappa for
  fluency) across overlapping items;
- human-vs-automatic agreement: human `semantic_preservation` against the
  extractor's automatic contract matches (cat4 = polarity, quantity, time,
  attribution; core6 adds predicate and agent; full9 adds patient, modality,
  causation) and per-field human accuracy against automatic gold match;
- preservation statistics by target language, writer role, topic, and whether
  the clean source sentence realized its core6 record.

With no annotations filled, the script verifies the template and prints a
short notice. The JSON/Markdown outputs are deterministic.

## Selection and stratification

`make_open_domain_human_sheet.py` uses seed `20261220`:

- 12 topics: every topic contributes 4 sentences; one topic per writer role
  contributes 5 (25 sentences from writer W1 / `openai/gpt-oss-120b`, 25 from
  W2 / `meta-llama/llama-3.3-70b-instruct`);
- target language balanced within each writer (7/6/6/6 per writer; 13/13/12/12
  overall across ko/zh/de/ar);
- rows are shuffled before `ODH-###` ids are assigned, so ids carry no
  document or stratum order;
- regeneration is byte-identical; `--check` fails if the committed files are
  stale.

Rebuild:

```bash
cd code
python3 scripts/make_open_domain_human_sheet.py \
    --work ../paper/results/open_domain --out ../paper/results/open_domain
python3 scripts/make_open_domain_human_sheet.py \
    --work ../paper/results/open_domain --check
```
