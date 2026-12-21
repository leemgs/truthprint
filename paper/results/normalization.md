# Extractor error decomposition and vocabulary-independent normalization

## 1. Template corpus (4,800 NLLB translations, core6 sentence auth)

| cond | frozen | surface | canonical | extended |
|---|---|---|---|---|
| ko | 0.6837 | 0.6837 | 0.7013 | 0.9675 |
| hi | 0.9012 | 0.9012 | 0.9012 | 0.9012 |
| zh | 0.6663 | 0.6663 | 0.6663 | 0.6663 |
| ar | 0.6188 | 0.6212 | 0.6637 | 0.6637 |
| de | 0.8500 | 0.8550 | 0.8550 | 0.9938 |
| rt | 0.7200 | 0.7200 | 0.7200 | 0.7200 |

Sentence transitions (frozen-correct vs first level that fixes a frozen failure):
- correct_frozen: 3552
- fixed_at_canonical: 48
- fixed_at_extended: 324
- fixed_at_surface: 6
- still_wrong: 870

Frozen failures = 4800 - 3552 = 1248 = 6 surface + 48 canonical + 324 extended + 870 still wrong. Vocabulary-independent levels fix 54/1248 (4.3%); all levels fix 378/1248 (30.3%).

Field transitions (pooled, core6 fields):

| field | correct@frozen | fixed@surface | fixed@canonical | fixed@extended | still wrong |
|---|---|---|---|---|---|
| polarity | 4776 | 0 | 0 | 0 | 24 |
| quantity | 4684 | 10 | 60 | 0 | 46 |
| time_dir | 4662 | 0 | 0 | 0 | 138 |
| attribution | 4669 | 0 | 0 | 0 | 131 |
| predicate | 4184 | 2 | 0 | 207 | 407 |
| agent | 4426 | 0 | 0 | 141 | 233 |

## 2. 0.5B same-text first-sample (English-valid draws, n=487)

| cond | frozen | surface | canonical | extended | frozen matches committed |
|---|---|---|---|---|---|
| ko | 0.5483 | 0.5483 | 0.7310 | 0.9405 | True |
| ar | 0.5524 | 0.5544 | 0.6366 | 0.6674 | True |
| de | 0.8234 | 0.8501 | 0.8501 | 0.9713 | True |
| zh | 0.6694 | 0.6694 | 0.6694 | 0.6694 | True |
| hi | 0.7207 | 0.7207 | 0.7207 | 0.7207 | True |

## 3. 3B validated (n=800)

| cond | frozen | surface | canonical | extended | frozen matches committed |
|---|---|---|---|---|---|
| ko | 0.6312 | 0.6312 | 0.6625 | 0.9275 | True |
| ar | 0.5875 | 0.5925 | 0.6250 | 0.6850 | True |
| de | 0.8488 | 0.8950 | 0.8950 | 0.9838 | True |
| zh | 0.6525 | 0.6525 | 0.6525 | 0.6525 | True |
| hi | 0.8750 | 0.8750 | 0.8750 | 0.8750 | True |

## 3. 7B validated (n=800)

| cond | frozen | surface | canonical | extended | frozen matches committed |
|---|---|---|---|---|---|
| ko | 0.6538 | 0.6538 | 0.6763 | 0.9525 | True |
| ar | 0.5875 | 0.5875 | 0.6325 | 0.6325 | True |
| de | 0.8087 | 0.8250 | 0.8250 | 0.9938 | True |
| zh | 0.6488 | 0.6488 | 0.6488 | 0.6488 | True |
| hi | 0.8450 | 0.8450 | 0.8450 | 0.8450 | True |

## 4. Open-domain LLM extractor mismatch taxonomy (X1)

| cond | mismatches | abstain | misread | lexeme mismatch | shared token | disjoint | share shared |
|---|---|---|---|---|---|---|---|
| clean | 53 | 0 | 53 | 8 | 8 | 0 | 1.000 |
| para | 302 | 1 | 301 | 234 | 92 | 142 | 0.393 |
| t1_ko | 173 | 2 | 171 | 123 | 85 | 38 | 0.691 |
| t1_zh | 164 | 0 | 164 | 121 | 95 | 26 | 0.785 |
| t1_de | 178 | 1 | 177 | 123 | 87 | 36 | 0.707 |
| t1_ar | 156 | 1 | 155 | 108 | 83 | 25 | 0.769 |

Pooled lexeme mismatches: 717 (shared token 450, disjoint 267; share 0.627615063).

## 5. Held-out check: later translations of edited sentences (before the canonicalizer was designed)

| dataset | cond | n | frozen | surface | canonical | extended |
|---|---|---:|---|---|---|---|
| edited_tamper | ko | 800 | 0.6750 | 0.6750 | 0.6963 | 0.9675 |
| edited_tamper | hi | 800 | 0.9062 | 0.9062 | 0.9062 | 0.9062 |
| edited_tamper | zh | 800 | 0.6863 | 0.6863 | 0.6863 | 0.6863 |
| edited_tamper | ar | 800 | 0.6288 | 0.6325 | 0.6737 | 0.6737 |
| edited_tamper | de | 800 | 0.8600 | 0.8650 | 0.8650 | 0.9938 |
| edited_tamper | rt | 800 | 0.7137 | 0.7137 | 0.7137 | 0.7137 |
| llm_edited_tamper | ko | 800 | 0.3425 | 0.3425 | 0.4625 | 0.5825 |
| llm_edited_tamper | ar | 800 | 0.3600 | 0.3613 | 0.4050 | 0.4350 |
| llm_edited_tamper | de | 800 | 0.5363 | 0.5525 | 0.5525 | 0.6088 |
| same_text_mistral | ko | 742 | 0.5038 | 0.5038 | 0.6725 | 0.8400 |
| same_text_mistral | ar | 742 | 0.5637 | 0.5675 | 0.6388 | 0.7412 |
| same_text_mistral | de | 742 | 0.7150 | 0.7475 | 0.7475 | 0.8025 |
| same_text_mistral | zh | 742 | 0.5200 | 0.5200 | 0.5200 | 0.5200 |
| same_text_mistral | hi | 742 | 0.5763 | 0.5725 | 0.5725 | 0.5725 |

edited_tamper sentence transitions: correct_frozen=3576, fixed_at_canonical=50, fixed_at_extended=320, fixed_at_surface=7, still_wrong=847.

