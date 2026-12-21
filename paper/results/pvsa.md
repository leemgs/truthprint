# Publicly Verifiable Semantic Attestation (PVSA): evaluation

Scheme `truthprint-pvsa-v1`; Ed25519 key id `ed25519:0b2832118377c75e`; MAC tag 32 bits vs signature security level ~2^{-128}.

## 1. Public verification on the committed real-MT corpus

Sentence TPR / document attribution / tamper rejection / false positives under Merkle + Ed25519 verification (full-contract disclosure), compared with the committed MAC ledger (`provenance_realmt.json`).

### core6

| cond | sentence TPR | doc attribution | tamper rejection | false positive |
|---|---|---|---|---|
| ko | 0.684 | 0.940 | 1.000 | 0.007 |
| hi | 0.901 | 1.000 | 1.000 | 0.006 |
| zh | 0.666 | 0.940 | 1.000 | 0.005 |
| ar | 0.619 | 0.900 | 0.996 | 0.000 |
| de | 0.850 | 1.000 | 1.000 | 0.004 |
| rt | 0.720 | 0.980 | 0.998 | 0.003 |

### robust7

| cond | sentence TPR | doc attribution | tamper rejection | false positive |
|---|---|---|---|---|
| ko | 0.537 | 0.700 | 0.990 | 0.001 |
| hi | 0.894 | 1.000 | 0.998 | 0.004 |
| zh | 0.540 | 0.720 | 0.996 | 0.000 |
| ar | 0.616 | 0.900 | 0.994 | 0.001 |
| de | 0.660 | 0.940 | 0.991 | 0.004 |
| rt | 0.568 | 0.820 | 0.993 | 0.003 |

### full9

| cond | sentence TPR | doc attribution | tamper rejection | false positive |
|---|---|---|---|---|
| ko | 0.416 | 0.320 | 0.990 | 0.000 |
| hi | 0.694 | 0.940 | 0.999 | 0.000 |
| zh | 0.325 | 0.080 | 0.989 | 0.000 |
| ar | 0.256 | 0.020 | 0.995 | 0.000 |
| de | 0.659 | 0.940 | 0.996 | 0.000 |
| rt | 0.383 | 0.280 | 0.993 | 0.000 |

Verdict agreement MAC vs PVSA (a sentence/verdict pair agrees when both accept or both reject):

- own: 14400/14400 = 1.000000
- tamper: 14400/14400 = 1.000000
- fp: 14400/14400 = 1.000000

## 2. Selective disclosure (core6 record, cat4 tier revealed)

| cond | cat4 sentence TPR | cat4 document attribution |
|---|---|---|
| ko | 0.968 | 1.000 |
| hi | 0.966 | 1.000 |
| zh | 0.891 | 1.000 |
| ar | 0.764 | 1.000 |
| de | 0.988 | 1.000 |
| rt | 0.931 | 1.000 |

## 3. Security probes

9/9 tampering/forging probes rejected:
- altered_signature: rejected
- altered_root: rejected
- altered_doc_id: rejected
- altered_nonce: rejected
- wrong_key: rejected
- altered_salt: rejected
- altered_merkle_path: rejected
- altered_field_value: rejected
- ledger_reorder: rejected

## 4. Ledger chain (append-only hash chain over 150 signed records)

- chain valid: True; tamper detected: True; reorder detected: True
- head: `8dc07a95c45ab5f2ef2f3689f4f3ee94f3ec0cd71c9514dde112838e09039699`

## 5. Acceptance floors: MAC (tau = 32) vs PVSA (lambda = 128)

| contract | floor f | H2 bits | a_MAC(32) | a_PVSA(128) | crossover bits |
|---|---|---|---|---|---|
| closed_cat4 | 2.073e-02 | 5.59 | 2.073e-02 | 2.073e-02 | 5.59 |
| closed_core6 | 5.150e-03 | 7.29 | 5.150e-03 | 5.150e-03 | 7.60 |
| closed_robust7 | 1.727e-03 | 8.39 | 1.727e-03 | 1.727e-03 | 9.18 |
| closed_full9 | 1.752e-04 | 9.45 | 1.752e-04 | 1.752e-04 | 12.48 |
| open_cat4 | 8.604e-03 | 6.86 | 8.604e-03 | 8.604e-03 | 6.86 |
| open_cat6 | 1.227e-03 | 9.67 | 1.227e-03 | 1.227e-03 | 9.67 |
| open_core6 | 4.655e-06 | 17.71 | 4.655e-06 | 4.655e-06 | 17.71 |
| open_full9 | 5.622e-09 | 27.41 | 5.855e-09 | 5.622e-09 | 27.41 |

## 6. Record and evidence sizes (16 sentences, JSON)

| contract | leaves | depth | record bytes | full evidence bytes | cat4 evidence bytes | MAC tags (32-bit) |
|---|---|---|---|---|---|---|
| core6 | 96 | 6 | 404 | 57602 | 37764 | 64 |
| full9 | 144 | 7 | 404 | 92129 | 41292 | 64 |

## 7. Measured timings (this machine; not a deterministic gate)

- Python 3.12.16, Linux-6.12.123-guest-1.2-x86_64-with-glibc2.41
- HMAC-SHA256 32-bit tag: 1.19 us/op
- Merkle root, 96 leaves: 57.0 us
- PVSA attest 16 sentences (core6): 2.73 ms
- PVSA make_evidence full: 0.74 ms
- PVSA verify_document full (signature + 16 sentences x 6 fields): 3.57 ms
- check_sentence (6 fields, 7-deep paths): 36.8 us
- Ed25519 pure_python: sign 2.35 ms, verify 2.79 ms
- Ed25519 cryptography: sign 0.04 ms, verify 0.06 ms
