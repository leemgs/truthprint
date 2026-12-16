# Are the document rule and the sentence rate predictable from marginal rates?

Derived from committed result files only (`stage2_multilingual.json`,
`provenance_realmt.json`); no model is run. Sentences per document 16, document rule = majority (8 of 16).

## Document rule vs. its binomial prediction

| Contract | Cond | Sentence TPR | Predicted doc. attribution | Measured | Difference |
|---|---|---|---|---|---|
| core6 | ar | 0.619 | 0.890 | 0.900 | -0.010 |
| core6 | de | 0.850 | 1.000 | 1.000 | -0.000 |
| core6 | hi | 0.901 | 1.000 | 1.000 | -0.000 |
| core6 | ko | 0.684 | 0.964 | 0.940 | +0.024 |
| core6 | rt | 0.720 | 0.984 | 0.980 | +0.004 |
| core6 | zh | 0.666 | 0.950 | 0.940 | +0.010 |
| core6 | max abs. | | | | 0.024 |
| robust7 | ar | 0.616 | 0.886 | 0.900 | -0.014 |
| robust7 | de | 0.660 | 0.944 | 0.940 | +0.004 |
| robust7 | hi | 0.894 | 1.000 | 1.000 | -0.000 |
| robust7 | ko | 0.537 | 0.710 | 0.700 | +0.010 |
| robust7 | rt | 0.568 | 0.788 | 0.820 | -0.032 |
| robust7 | zh | 0.540 | 0.717 | 0.720 | -0.003 |
| robust7 | max abs. | | | | 0.032 |
| full9 | ar | 0.256 | 0.031 | 0.020 | +0.011 |
| full9 | de | 0.659 | 0.942 | 0.940 | +0.002 |
| full9 | hi | 0.694 | 0.971 | 0.940 | +0.031 |
| full9 | ko | 0.416 | 0.331 | 0.320 | +0.011 |
| full9 | rt | 0.383 | 0.236 | 0.280 | -0.044 |
| full9 | zh | 0.325 | 0.112 | 0.080 | +0.032 |
| full9 | max abs. | | | | 0.044 |

## core6 field-error independence

| Cond | Product of six field rates | Measured sentence TPR | Difference |
|---|---|---|---|
| ar | 0.602 | 0.619 | -0.017 |
| de | 0.846 | 0.850 | -0.004 |
| hi | 0.902 | 0.901 | +0.001 |
| ko | 0.681 | 0.684 | -0.003 |
| rt | 0.720 | 0.720 | +0.000 |
| zh | 0.678 | 0.666 | +0.012 |
| max abs. | | | 0.017 |

Sentence verdicts behave as approximately independent field checks and
independent sentences; the document rule is therefore a binomial tail in the
sentence rate, and widening the contract lowers it through the sentence rate,
not through a changed document rule. Both checks are closed-domain,
template-corpus analyses of already-published numbers.
