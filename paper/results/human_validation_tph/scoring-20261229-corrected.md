# Truthprint TPH-001..050 human-validation scoring report

- Status: **HUMAN_ANSWERS_PRESENT**
- human annotation cells: 1100
- human annotators with data: 2

## Inter-annotator agreement (human, independent)

### Annotator_A vs Annotator_B
- semantic_preservation: kappa=None (not_estimable), raw=1.0, n=50
- pooled acc_<field>: kappa=0.908 (almost_perfect), raw=0.9978, n=450
- field_accuracy: QWK=0.898, Pearson=0.9027, Spearman=0.9027, MAD=0.02, n=50
- fluency: QWK=0.9634, Spearman=0.9591, n=50

## Multi-rater

- semantic_preservation: Krippendorff alpha=None, Fleiss kappa=None
- pooled acc (sentence-level pooling of all nine fields, 50 units of up to 18 ratings): Krippendorff alpha=0.0428
- pooled acc (field-cell level, 450 units x 2 annotators): Krippendorff alpha=0.9081

## Adjudication: required=False


## Human vs declared-spec automatic flags (auto_match_*, X1 vs gold)

- Annotator_A: pooled acc-vs-auto_match kappa=None, raw=None, field_accuracy vs trans_field_match_count Pearson=0.116
- Annotator_B: pooled acc-vs-auto_match kappa=None, raw=None, field_accuracy vs trans_field_match_count Pearson=0.0846

## Human vs LLM assistant A1 (NOT a human annotator)

- Annotator_A: semantic_preservation kappa=0.0, pooled acc kappa=0.2747, field_accuracy QWK=0.2898
- Annotator_B: semantic_preservation kappa=0.0, pooled acc kappa=0.1421, field_accuracy QWK=0.1791

## Honesty

No annotation value is created by this script. Empty cells stay empty; A1 (LLM assistant) is never counted as a human annotator.
