# Truthprint human-evaluation blind packet (TPH-001 … TPH-050)

This directory is the **pre-registered, blank** two-annotator blind packet for the
50-sentence open-domain verification set described in Appendix Y of the paper
(*Independent Human-Evaluation Protocol*).

**Status of this archival packet: blank (0 filled response cells).** Every
response column (`semantic_preservation`, `fluency`, `field_accuracy`, `acc_*`,
`notes`) is empty in all files here; the `annotator_id` cells of the A/B copies
are pre-filled labels (`Annotator_A`, `Annotator_B`), not responses. Two
independent non-author volunteers later returned completed copies of the frozen
TPH-001–050 packet after submission; those returns are preserved verbatim under
`paper/results/human_validation_tph/` (preservation 50/50; field-cell
inter-annotator agreement 449/450, κ = 0.908; App. Y / Sec. 8.5 of the paper).
The A1 labels in `paper/results/open_domain/human_verification_50_annotations.csv`
were produced by one LLM assistant (a commercial LLM), are an LLM evaluation and **never**
human annotation, and are never substituted for human validation.

## Files

| File | What it is | Rows × cols |
|---|---|---|
| `truthprint_human_validation_sheet.csv` | Master blind sheet | 50 × 27 |
| `annotator_A_sheet.csv` | Copy for annotator A (`annotator_id = Annotator_A`) | 50 × 27 |
| `annotator_B_sheet.csv` | Copy for annotator B (`annotator_id = Annotator_B`) | 50 × 27 |
| `truthprint_human_validation_kit.xlsx` | Spreadsheet kit (Instructions, Annotation_Annotator_A/B, Field_Guide; dropdown validation) | 4 sheets |
| `INSTRUCTIONS_1PAGE.md`, `INSTRUCTIONS_1PAGE.pdf` | One-page annotator instructions (written in Korean because the annotator pool is Korean-speaking); frozen archival files (Table 53) | 1 page |
| `INSTRUCTIONS_1PAGE_EN.md` | English convenience rendering of the one-page instructions for double-blind reviewers; added after the packet was frozen, not one of the six archival blind files (the Korean original governs) | 1 page |
| `build_blind_packet.py` | Cleaned public builder: regenerates the three CSV sheets byte-for-byte from committed repository data | — |
| `checksums.sha256` | SHA-256 of every file in this directory (`sha256sum -c checksums.sha256`) | 9 entries |

The sheet columns are exactly:

```
tph_id, target_language, source_sentence, translated_sentence,
ext_agent, ext_patient, ext_predicate, ext_polarity, ext_quantity, ext_time_dir,
ext_modality, ext_attribution, ext_causation,
semantic_preservation, fluency, field_accuracy,
acc_agent, acc_patient, acc_predicate, acc_polarity, acc_quantity, acc_time_dir,
acc_modality, acc_attribution, acc_causation,
annotator_id, notes
```

The blind sheet contains **no** gold value, automatic-match flag, A1 label,
topic, writer model, document id or condition. Those live in the committed key
`paper/results/open_domain/human_verification_50_key.csv` (the ODH-050 sheet) and
in the benchmark files under `paper/results/open_domain/`, from which the packet
is derived. Nothing was labelled, imputed or invented to produce this packet.

## How the packet is built (deterministic, no model, no network)

Source: `paper/results/open_domain/01_documents.jsonl` (120 sentences),
`03_translations.jsonl` (480 translations), `05_extractions.jsonl` (X1
extractions) and the committed stratified selection key
`human_verification_50_key.csv`.

* Selection: seed `20261220` — the paper's stratified 50-sentence sample
  (12 topics, writers W1 25 / W2 25, languages zh/ar/de/ko). The builder
  asserts that the reproduced selection equals the committed ODH-050 key.
* Packet: seed `20261222` — row re-shuffle and fresh blind ids `TPH-001` …
  `TPH-050`; strata zh 13, ar 13, de 12, ko 12; 40 sentences whose clean core6
  record is realized and 10 without.
* `ext_*` columns show the X1 extractor's nine fields in the lightly normalised
  form handed to annotators when the packet was frozen (lowercased/token-sorted
  entities, uppercased predicate tokens, integer quantity). The later full
  canonicaliser (`truthprint.open_domain.canonical_open_invariants`) adds verb
  stemming that would change 4 of the 450 `ext_*` cells; it is deliberately not
  applied so the sheets stay byte-identical to the frozen archival copies.

```bash
python3 human_eval_packet/build_blind_packet.py --check   # verify byte-identity of the 3 CSV sheets
(cd human_eval_packet && sha256sum -c checksums.sha256)  # verify all packet files
python3 code/scripts/human_eval_protocol.py              # blind-sheet schema + analytical design numbers (Table 52)
```

The three CSV sheets rebuilt by `build_blind_packet.py` are **byte-identical**
to the frozen archival copies distributed to annotators; their SHA-256 digests
(`514fabda…`, `9254295f…`, `e8b1793c…`) equal the digests listed in Table 53 of
the paper, as do the workbook (`cf05b7de…`) and the two instruction files
(`95044c34…`, `1169e442…`). The authors' local coordinator copies of `README.md`
and the original packet builder (which also wrote the withheld key folder) are
not committed byte-identically; this directory ships a cleaned public README and
builder instead, and `checksums.sha256` here therefore differs from the authors'
local archival manifest.

`INSTRUCTIONS_1PAGE_EN.md` is an English convenience rendering of the frozen
Korean one-page instructions for double-blind reviewers (the annotator
instructions were originally written in Korean for the annotator pool). It was
added to this directory after the packet was frozen for review; it is **not**
one of the six archival blind files whose digests appear in Table 53, and the
Korean `INSTRUCTIONS_1PAGE.md` / `INSTRUCTIONS_1PAGE.pdf` remain unchanged.
Its digest is included in this directory's `checksums.sha256` (9 entries:
the six archival blind files, the two cleaned public files, and this English
companion). No author identifier, key, gold value or response appears in it.

## Using the packet

Collect two independent annotators' sheets (rubric, blinding, adjudication and
agreement metrics are pre-registered in Appendix Y). If returned sheets are
added, record the true number of annotators and responses, retain
pre-adjudication labels, and never report generated or imputed labels as human
responses. The validator for returned sheets and the analytical precision/power
numbers are in `code/scripts/human_eval_protocol.py`; the scorer that compares
annotations with the gold records and the A1 reference labels is
`code/scripts/score_open_domain_human.py`.
