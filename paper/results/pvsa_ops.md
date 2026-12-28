# PVSA operational costs: compact evidence, batch signing, splicing probes

## 1. Evidence size and verification latency (16 sentences, core6)

| encoding | bytes | reduction vs JSON | verify ok | verify ms/doc |
|---|---:|---:|---|---:|
| JSON evidence (baseline) | 57945 | 1.00x | True | 3.265 |
| packed binary (`pack_evidence`) | 22806 | 2.54x | True | 3.298 |
| packed binary + zlib-9 | 8548 | 6.78x | True | - |
| minimal full disclosure (salts only) | 1811 | 32.00x | True | 2.929 |

cat4 selective disclosure: JSON 38009 B -> binary 14950 B -> zlib 6241 B (6.09x). Record JSON size: 400 B.

## 2. Batch signing (one Ed25519 signature over 100 document roots)

- batch valid: True; reorder rejected: True; root tamper rejected: True
- individual signatures: 6400 B; batch record: 8278 B (82.8 B/doc)
- records with 100 signatures: 40100 B; records without + batch record: 34078 B; saved 6022 B (15.02%)

## 3. Splicing / cross-document sentence-mixing probes

| attack | rejected | rejected/total |
|---|---|---:|
| cross_document_evidence | True | 1/1 |
| cross_document_relabelled | True | 1/1 |
| sentence_substitution | True | 16/16 |
| path_side_flip | True | 16/16 |
| merkle_path_swap | True | 16/16 |
| value_swap | True | 16/16 |
| minimal_salt_substitution | True | 16/16 |
| minimal_sentence_swap | True | 16/16 |
| ledger_reorder_replay | True | 2/2 |

Total rejected: 100/100; all rejected: True; ledger chain valid: True.
