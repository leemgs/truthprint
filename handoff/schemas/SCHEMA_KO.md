# Handoff File Schema (Field Definitions)

`handoff/validate_handoff.py` checks against this definition. Follow enum values exactly.

## Common enums (invariant fields)
- `polarity`: `positive` | `negative`
- `time_dir`: `previous` | `following` (before/after the reference day)
- `modality`: `asserted` | `necessary` | `possible`
- `attribution`: `none` | `report` | `vendor`
- `causation`: `none` | `cause` | `purpose`
- `quantity`: integer (e.g., 1, 2, 3, 5)
- `agent`, `patient`, `predicate`: strings (predicate is currently `FIX` in the closed domain)

## 01_source_items.jsonl  *(provided by Claude — you use it as the source texts to translate)*
| Field | Type | Description |
|---|---|---|
| `doc_id` | str | Document ID |
| `split` | str | `test` \| `calibration` |
| `lang_src` | str | Source language (e.g., `en`) |
| `domain` | str | Domain (e.g., `news`) |
| `scheme`,`key_id` | str | Watermark scheme/key ID (**do not change**) |
| `nonce_hex` | str(hex) | Document nonce (**do not change**) |
| `message_bits` | str | Embedded message bit string (**do not change**) |
| `code` | obj | `{n,k,msg_len,tag_bits}` |
| `facts` | list | Per-sentence invariants (+ `sent_id`) |
| `watermarked_text` | obj | `{sent_id: English source}` — **translate/transform this** |

## 02_transformations.jsonl  *(written by you — required)*
| Field | Type | Description |
|---|---|---|
| `transform_id` | str | Unique ID per transformation |
| `doc_id`,`sent_id` | str | Point to an item in 01 |
| `transform_type` | enum | `translation` \| `roundtrip_translation` \| `paraphrase` \| `summarization` \| `adaptive_paraphrase` \| `splice` \| `noop` |
| `direction` | str | E.g., `en->ko`, `en->ko->en` |
| `system` | str | **Actual system name + version used** (no `REPLACE...`) |
| `params` | obj | Temperature/strength/compression ratio, etc. |
| `output_text` | str | **Actual transformed sentence** |
| `round_trip` | bool | Whether round-trip |

## 03_annotations.jsonl  *(written by you — required, the paper's frontend)*
| Field | Type | Description |
|---|---|---|
| `transform_id` | str | Point to an item in 02 |
| `annotator_id` | str | Annotator (two or more recommended) |
| `invariants_observed` | obj | Six invariant fields read by a human from the transformed text (+ agent/patient/predicate/quantity) |
| `carriers_observed` | list | `[{carrier, value, reliable}]` |
| `carrier` | enum | `voice` \| `time_position` |
| `value` | enum | voice: `active`\|`passive`; time_position: `front`\|`end` |
| `reliable` | bool | Whether the observation is reliable (false → treated as erasure in detection) |
| `invariant_preserved` | bool | Whether the transformation preserved meaning (invariants) |
| `notes` | str | Free-form notes |

## 04_human_factuality.csv  *(written by you — recommended)*
Header: `pair_id,doc_id,sent_id,transform_id,kind,field_if_altering,human_equivalent,annotator_id,notes`
- `kind`: `benign` | `altering`
- `field_if_altering`: changed field name when altering (e.g., `polarity`)
- `human_equivalent`: `1` (same meaning) | `0` (different)

## 05_baseline_outputs.jsonl  *(written by you — optional)*
| Field | Type | Description |
|---|---|---|
| `method` | str | E.g., `SynthID-Text`, `SemStamp`, `SWAN`, `DEW` |
| `doc_id` | str | Document in 01 |
| `condition` | str | `clean`, `en->ko`, etc. |
| `score` | number | Detection score |
| `decision` | str | `watermarked` \| `not_watermarked` |
| `fpr_operating_point` | number | FPR for the threshold (e.g., 0.01) |
| `impl` | str | Official implementation/commit used |

## split.json
`{"calibration": [doc_id...], "test": [doc_id...]}` — the two groups must not overlap.
