# Truthprint Open-Domain 50-Sentence Blind Verification — Annotator Instructions (1 page)

> **English convenience rendering.** This file is an English translation of the
> frozen Korean one-page instructions (`INSTRUCTIONS_1PAGE.md`, with its PDF
> rendering `INSTRUCTIONS_1PAGE.pdf`), provided so that double-blind reviewers
> can read them. The Korean files are among the six archival blind files whose
> SHA-256 digests are listed in Table 53 of the paper. This English companion
> was added after the packet was frozen (2026-12-22) and is **not** one of the
> six archival blind files; if the wording differs anywhere, the Korean
> original governs. Neither version contains any author identifier.

## 1. Purpose
• This packet pairs an English source sentence with its translation (one of ko/zh/de/ar) and asks a human to judge independently (a) whether the translation preserves the facts of the source, and (b) whether the nine contract fields (`ext_*`) extracted automatically from the translation match the meaning of the source.
• The results are used only as independent human-annotation evidence for the Truthprint (ACL ARR) paper. No answer is pre-filled; every annotation cell in the sheet is empty.

## 2. Blindness and independence (must be followed)
• The sheet contains no gold answer, automatic-match flag, other annotator's label, or LLM-assistant label. Do not open the `KEY_DO_NOT_OPEN` folder.
• Two or more annotators judge independently without consulting each other (no discussion of the same row). Each uses their own designated file (`Annotator_A` / `Annotator_B`).
• Do not use internet search, machine translation, or generative AI for the judgment. If you are unsure on your own judgment, leave the cell blank and write the reason in `notes`.
• The row order and the `TPH-001`…`TPH-050` IDs are random and unrelated to the source, paragraph, generator, or gold answer.

## 3. What to do on each row (all rows, 50 in total)
① `semantic_preservation` — compare `source_sentence` with `translated_sentence`: 1 if every fact of the source (agent, patient, action, polarity, quantity, time direction, modality, attribution/source, causation) is preserved in the translation; 0 if any one is changed, omitted, or added. Do not compare against the `ext_*` fields; compare the source and the translation only.
② `fluency` — integer 1–5. 1 = ungrammatical / incomprehensible, 2 = poor, 3 = errors but understandable, 4 = mostly natural, 5 = fully natural.
③ `acc_<field>` (nine fields: agent, patient, predicate, polarity, quantity, time_dir, modality, attribution, causation) — 1 if the corresponding `ext_<field>` value correctly captures the meaning of the source, otherwise 0. If all nine are filled, `field_accuracy` (0–9) may be left blank or counted and entered directly. Score against the meaning of the source, not the wording of the translation.
④ `notes` — briefly note the wrong field or phrase (e.g. "a modifier not in the source was added to patient").

## 4. Field definitions (meaning of `ext_*` values)
• agent: actor (English lowercase noun phrase, token-sorted) · patient: object acted on (English lowercase noun phrase, token-sorted) · predicate: action stem (uppercase lemma, e.g. REDUC/DELAY) · polarity: positive or negative · quantity: number of objects (integer) · time_dir: previous (past/earlier) · following (future/next) · none · modality: asserted (fact) · necessary (required) · possible (possible) · attribution: none · report (report/study) · vendor (company/industry) · causation: none · cause (cause) · purpose (purpose).

## 5. Return and time
• Each annotator checks `annotator_id` in their own file (`Annotator_A`/`Annotator_B`, `.xlsx` or `.csv`), saves it, and returns it to the coordinator. Expected time 45–60 minutes. Intermediate saves are recommended. Do not guess on rows you do not know; leave them blank.
