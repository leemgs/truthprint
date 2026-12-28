# Floor refinements: field bits, tag length, plug-in bias, majority rule

Derived from committed result files only; no model is run. Every
quantity is a closed-form function of a measured value.

## Lemma 1: specificity bits per contract field (closed domain)

| Field | Measured bits (leave-one-out) | Theory `log2 |V_f|` |
|---|---:|---:|
| `agent` | 1.808 | 2.000 |
| `predicate` | 0.000 | 0.000 |
| `polarity` | 0.869 | 1.000 |
| `quantity` | 1.770 | 2.000 |
| `time_dir` | 0.881 | 1.000 |
| `attribution` | 1.394 | 1.585 |

Sum of measured bits 6.722 against a contract collision entropy of 7.289 bits: the additive (field-independent) model of Lemma 1 is off by 0.568 bits, i.e. the fields are close to but not exactly independent.

## Lemma 3: exact acceptance at tag length tau

`a(tau) = f + (1-f) * 2^-tau` (exact) against the `max(2^-tau, f)` form.

| Contract | f | tau | exact a(tau) | max-form floor | exact / max | exact / f |
|---|---:|---:|---:|---:|---:|---:|
| `core6` | 5.150e-03 | 8 | 9.0363e-03 | 5.1502e-03 | 1.755 | 1.755 |
| `core6` | 5.150e-03 | 12 | 5.3931e-03 | 5.1502e-03 | 1.047 | 1.047 |
| `core6` | 5.150e-03 | 16 | 5.1654e-03 | 5.1502e-03 | 1.003 | 1.003 |
| `core6` | 5.150e-03 | 24 | 5.1502e-03 | 5.1502e-03 | 1.000 | 1.000 |
| `core6` | 5.150e-03 | 32 | 5.1502e-03 | 5.1502e-03 | 1.000 | 1.000 |
| `core6` | 5.150e-03 | 48 | 5.1502e-03 | 5.1502e-03 | 1.000 | 1.000 |
| `core6` | 5.150e-03 | 64 | 5.1502e-03 | 5.1502e-03 | 1.000 | 1.000 |
| `full9` | 1.752e-04 | 8 | 4.0808e-03 | 3.9062e-03 | 1.045 | 23.290 |
| `full9` | 1.752e-04 | 12 | 4.1932e-04 | 2.4414e-04 | 1.718 | 2.393 |
| `full9` | 1.752e-04 | 16 | 1.9048e-04 | 1.7522e-04 | 1.087 | 1.087 |
| `full9` | 1.752e-04 | 24 | 1.7528e-04 | 1.7522e-04 | 1.000 | 1.000 |
| `full9` | 1.752e-04 | 32 | 1.7522e-04 | 1.7522e-04 | 1.000 | 1.000 |
| `full9` | 1.752e-04 | 48 | 1.7522e-04 | 1.7522e-04 | 1.000 | 1.000 |
| `full9` | 1.752e-04 | 64 | 1.7522e-04 | 1.7522e-04 | 1.000 | 1.000 |
| `robust7` | 1.727e-03 | 8 | 5.6267e-03 | 3.9062e-03 | 1.440 | 3.258 |
| `robust7` | 1.727e-03 | 12 | 1.9709e-03 | 1.7272e-03 | 1.141 | 1.141 |
| `robust7` | 1.727e-03 | 16 | 1.7424e-03 | 1.7272e-03 | 1.009 | 1.009 |
| `robust7` | 1.727e-03 | 24 | 1.7272e-03 | 1.7272e-03 | 1.000 | 1.000 |
| `robust7` | 1.727e-03 | 32 | 1.7272e-03 | 1.7272e-03 | 1.000 | 1.000 |
| `robust7` | 1.727e-03 | 48 | 1.7272e-03 | 1.7272e-03 | 1.000 | 1.000 |
| `robust7` | 1.727e-03 | 64 | 1.7272e-03 | 1.7272e-03 | 1.000 | 1.000 |

Above the crossover `tau >= log2(1/f)` the exact form is within a factor
two of the collision floor and, for `core6`, within 0.3% from `tau = 16`
on; below it the tag is the binding constraint and the `max` form
understates acceptance (it drops the `(1-f)` factor on the tag term).

## Lemma 2: plug-in bias on the open-domain specs

`n = 120` gold sentences.

| Field | distinct | plug-in c_hat | unbiased c | bias | bound 1/n |
|---|---:|---:|---:|---:|---:|
| `agent` | 110 | 1.0278e-02 | 1.9608e-03 | 8.3170e-03 | 8.3333e-03 |
| `patient` | 119 | 8.4722e-03 | 1.4006e-04 | 8.3322e-03 | 8.3333e-03 |
| `predicate` | 41 | 5.2639e-02 | 4.4678e-02 | 7.9610e-03 | 8.3333e-03 |
| `polarity` | 2 | 5.0014e-01 | 4.9594e-01 | 4.2005e-03 | 8.3333e-03 |
| `quantity` | 9 | 1.1500e-01 | 1.0756e-01 | 7.4370e-03 | 8.3333e-03 |
| `time_dir` | 3 | 3.4000e-01 | 3.3445e-01 | 5.5462e-03 | 8.3333e-03 |
| `modality` | 3 | 3.8000e-01 | 3.7479e-01 | 5.2101e-03 | 8.3333e-03 |
| `attribution` | 3 | 4.4000e-01 | 4.3529e-01 | 4.7059e-03 | 8.3333e-03 |
| `causation` | 3 | 3.7514e-01 | 3.6989e-01 | 5.2509e-03 | 8.3333e-03 |

The identity `c_hat = (1 - 1/n) c + 1/n` holds for every field; the bias is largest exactly where a field is nearly unique in the sample.

| Contract | plug-in floor (reported) | bias-corrected floor | ratio | observed joint collisions |
|---|---:|---:|---:|---:|
| `cat4` | 8.604e-03 | 7.766e-03 | 1.11x | 124/14280 |
| `cat6` | 1.227e-03 | 1.077e-03 | 1.14x | 46/14280 |
| `core6` | 4.655e-06 | 6.803e-07 | 6.84x | 0/14280 |
| `full9` | 5.622e-09 | 1.321e-11 | 425.61x | 0/14280 |

The plug-in floors the paper reports are therefore conservative (an upper
bound on the collision probability), which is the safe direction for a
false-positive claim; the observed joint counts are consistent with both.

## Corollary 1: majority viability from the measured sentence rate

| Contract | mean s | mean loss (bits) | worst s | predicted attribution (worst) | measured (worst) |
|---|---:|---:|---:|---:|---:|
| `core6` | 0.740 | 0.434 | 0.619 (ar) | 0.890 | 0.900 |
| `robust7` | 0.636 | 0.653 | 0.537 (ko) | 0.710 | 0.700 |
| `full9` | 0.455 | 1.135 | 0.256 (ar) | 0.031 | 0.020 |

Per condition:

| Contract | Cond | sentence s | loss (bits) | predicted attribution | measured |
|---|---|---:|---:|---:|---:|
| `core6` | ar | 0.619 | 0.693 | 0.890 | 0.900 |
| `core6` | de | 0.850 | 0.234 | 1.000 | 1.000 |
| `core6` | hi | 0.901 | 0.150 | 1.000 | 1.000 |
| `core6` | ko | 0.684 | 0.548 | 0.964 | 0.940 |
| `core6` | rt | 0.720 | 0.474 | 0.984 | 0.980 |
| `core6` | zh | 0.666 | 0.586 | 0.950 | 0.940 |
| `robust7` | ar | 0.616 | 0.698 | 0.886 | 0.900 |
| `robust7` | de | 0.660 | 0.599 | 0.944 | 0.940 |
| `robust7` | hi | 0.894 | 0.162 | 1.000 | 1.000 |
| `robust7` | ko | 0.537 | 0.896 | 0.710 | 0.700 |
| `robust7` | rt | 0.568 | 0.817 | 0.788 | 0.820 |
| `robust7` | zh | 0.540 | 0.889 | 0.717 | 0.720 |
| `full9` | ar | 0.256 | 1.964 | 0.031 | 0.020 |
| `full9` | de | 0.659 | 0.602 | 0.942 | 0.940 |
| `full9` | hi | 0.694 | 0.528 | 0.971 | 0.940 |
| `full9` | ko | 0.416 | 1.264 | 0.331 | 0.320 |
| `full9` | rt | 0.383 | 1.386 | 0.236 | 0.280 |
| `full9` | zh | 0.325 | 1.621 | 0.112 | 0.080 |

Under the >= 50% rule a contract is viable only while its total per-field
loss stays below one bit (`s > 1/2`); `core6` loses 0.43 bits on average and attributes, `full9` loses 1.13 bits and collapses on exactly the conditions predicted by the binomial tail.
