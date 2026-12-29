# TPH-001–050 independent human-validation returns (collected after submission)

This directory holds the **two returned independent human annotation sheets**
for the frozen blinded TPH-001–TPH-050 packet of Appendix Y. They were
returned after submission by two independent non-author volunteers
(`Annotator_A`, `Annotator_B`) who contributed their time voluntarily in-kind
and never received the sealed key directory (`KEY_DO_NOT_OPEN/`). No personal
identifiers are stored.

The original files are preserved **verbatim** (byte-identical to the uploads):

| File | Rows | SHA-256 |
|---|---:|---|
| `Annotator_A_completed-b76d239ddc5943b893483450f26c21e0.csv` | 50 | `7b5730d1564324ef73f25da2859513d381b314ee945275267a12bed5e9c76f6c` |
| `Annotator_B_completed-b581f43c4c7d46f4b66968acd1aafa93.csv` | 50 | `28be03553eb308c36fd24f4d91a0e39f3212c8f0206edbdc4ff24497bdcb7527` |

`KEY_DO_NOT_OPEN/KEY_TPH_blinded_mapping.csv` is the frozen packet key (gold
fields, automatic-match flags; never provided to the annotators), and
`KEY_DO_NOT_OPEN/A1_LLM_reference_labels.csv` holds the earlier **LLM-assistant**
reference labels (id A1; **not a human annotator**). The archival pre-registered
packet under repository `human_eval_packet/` remains blank (0 filled cells).

## Historical and corrected scoring outputs

- The three `scoring-20261228.*` files are retained as historical output; their chance-corrected score of 1 on constant marginals is superseded.
- `scoring-20261229-corrected.*` re-scores the exact same original returns and frozen key/A1. No raw label was changed. Degenerate chance-corrected agreement is null; observed agreement and paired counts are retained. Reproduce the corrected outputs as follows:

```bash
python3 code/scripts/score_tph_human.py \
  --kit-dir paper/results/human_validation_tph \
  --annotator-files \
    paper/results/human_validation_tph/Annotator_A_completed-b76d239ddc5943b893483450f26c21e0.csv \
    paper/results/human_validation_tph/Annotator_B_completed-b581f43c4c7d46f4b66968acd1aafa93.csv \
  --out /tmp/tph_scoring
```

Key results (see `scoring-20261229-corrected.json`; also Table 91 of the paper):

- Status `HUMAN_ANSWERS_PRESENT`; **2 human annotators**, **1,100 scoring cells**
  (550 per annotator), 0 missing cells; pre-registered adjudication rule not
  triggered (`adjudication_required = false`).
- `semantic_preservation`: 50/50 for both (raw 1.000, Cohen's κ and
  Krippendorff α undefined: both marginals contain only 1. This is a ceiling/prevalence effect.
- Pooled `acc_*` field-cell inter-annotator agreement (450 field-cells × 2
  raters): 449/450 raw agreement (99.78%), κ 0.908; cell-level Krippendorff
  α 0.9081 (= κ). The sentence-pooled multi-rater **Krippendorff α 0.0428**
  (`acc_pooled_krippendorff_alpha_nominal`) is not a rater-reliability estimate:
  it pools all nine fields of a sentence into one of 50 units (up to 18
  ratings per unit), so between-field heterogeneity enters the disagreement
  term; 444/450 (A) and 445/450 (B) cells are 1 (ceiling/base-rate skew).
  Per field: `acc_attribution` κ 0.0 (single 0 vs 1 cell); the other eight
  fields agree 50/50. κ is 1.0 on three nonconstant fields (patient, predicate, time_dir); undefined on the five constant fields (agent, polarity, quantity, modality, causation).
- `field_accuracy` (0–9): QWK 0.898, Pearson 0.9027, Spearman 0.9027,
  MAD 0.02; means A 8.88, B 8.90 (A: 9×44, 8×6; B: 9×45, 8×5).
- `fluency` (1–5): QWK 0.9634, Spearman 0.9591, raw 0.98; means A 4.62,
  B 4.64 (A: 5×32, 4×17, 3×1; B: 5×33, 4×16, 3×1).
- Exact disagreements in the returned originals: **TPH-002 fluency** (A=4,
  B=5) and **TPH-042 `acc_attribution`** (A=0, B=1; reported `field_accuracy`
  8 vs 9). TPH-001 and TPH-041 are identical between annotators.
- Notes: both annotators wrote notes on the **same seven rows** (TPH-004, 016,
  017, 032, 039, 042, 045), with different wording.
- Against LLM-assistant A1 (not human): semantic-preservation κ 0.0 (raw 0.88),
  pooled `acc` κ 0.2747 (A) / 0.1421 (B), `field_accuracy` QWK 0.2898 / 0.1791.
- Against declared-spec automatic X1 match: `field_accuracy` vs
  `trans_field_match_count` Pearson r 0.116 (A) / 0.0846 (B); mean human
  8.88/8.90 vs automatic 7.68.

## Ethics and scope

- Voluntary, unpaid in-kind contributions by two non-author volunteers; sealed
  key withheld during annotation and used only for scoring.
- n = 50 with ceiling preservation and severe class imbalance: a protocol check,
  not a powered confirmatory study; a third independent annotator and
  natural-language paraphrase variants remain future work.
- Raw returns and the scoring script are released verbatim; no simulated or
  imputed annotations exist anywhere in this directory.
