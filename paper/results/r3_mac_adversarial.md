# R3 MAC-ledger adversarial simulation (realmt_b2, core6, tau=32)

## 1. Replay / swap (id-addressed)

| Condition | sentence swap accept [95% CI] | nonce-mismatch accept | genuine own replay |
|---|---|---|---|
| rt | 0.0037 [0.0013,0.0110] | 0.0000 | 0.7200 |
| ko | 0.0037 [0.0013,0.0110] | 0.0000 | 0.6837 |
| hi | 0.0037 [0.0013,0.0110] | 0.0000 | 0.9012 |
| zh | 0.0025 [0.0007,0.0091] | 0.0000 | 0.6663 |
| ar | 0.0037 [0.0013,0.0110] | 0.0000 | 0.6188 |
| de | 0.0100 [0.0051,0.0196] | 0.0000 | 0.8500 |

A sentence swap accepts iff the re-extracted core6 contract collides with the other entry's contract (expected f_C = 5.15e-3; plug-in c_hat = 6.39e-3). A tag bound to another nonce or id is rejected; replaying a genuine document's own entry is accepted by design (provenance, not freshness).

## 2. Id-free cross-document false attribution

| Condition | sentence matches any of 800 entries | false doc pairs / pairs |
|---|---|---|
| rt | 0.7462 [0.7150,0.7752] | 0/2450 |
| ko | 0.7037 [0.6712,0.7344] | 0/2450 |
| hi | 0.9012 [0.8786,0.9200] | 0/2450 |
| zh | 0.6663 [0.6328,0.6981] | 0/2450 |
| ar | 0.7825 [0.7526,0.8097] | 0/2450 |
| de | 0.8538 [0.8276,0.8765] | 0/2450 |

Pooled: 0 / 14700 document pairs.

## 3. Nonce reuse and linkability

* same (K, nonce), local sentence ids reused across documents: identical tags across docs = 0.0058 (95% CI 0.0048--0.0069) of pairs -- equal to the contract collision rate;
* fresh nonce per document: duplicate tags = 0 of 6000 pairs;

Birthday nonce-collision probability P ~ 1 - exp(-D(D-1)/2^{r+1}):

| nonce bits r | D=10^3 | D=10^5 | D=10^6 |
|---:|---:|---:|---:|
| 16 | 1.00e+00 | 1.00e+00 | 1.00e+00 |
| 32 | 1.16e-04 | 6.88e-01 | 1.00e+00 |
| 64 | 0.00e+00 | 2.71e-10 | 2.71e-08 |
| 128 | 0.00e+00 | 0.00e+00 | 0.00e+00 |

## 4. Key compromise

* with key K: forged tags accepted 1.000 (0.981--1.000, n=200); one key exposes 800 ledger entries;
* without key, random 32-bit tags accepted 0.000000 (0.000000--0.000019, n=200,000); bound 2^-32 = 2.33e-10.

## 5. Repeated-contract null and document-rule sensitivity

| s | blocks | needed | exact (uniform 192) | MC 1M/200k [95% CI] | empirical real ledger 100k [95% CI] |
|---:|---:|---:|---:|---|---|
| 1 | 16 | 8 | 1.28e-05 | 1.50e-05 [9.09e-06,2.47e-05] | 8.00e-05 [4.05e-05,1.58e-04] |
| 2 | 8 | 4 | 2.24e-03 | 2.34e-03 [2.14e-03,2.56e-03] | 5.12e-03 [4.70e-03,5.58e-03] |
| 4 | 4 | 2 | 3.46e-02 | 3.45e-02 [3.37e-02,3.53e-02] | 5.31e-02 [5.17e-02,5.45e-02] |
| 8 | 2 | 1 | 1.54e-01 | 1.55e-01 [1.53e-01,1.56e-01] | 1.90e-01 [1.87e-01,1.92e-01] |
| 16 | 1 | 1 | 8.02e-02 | 8.00e-02 [7.88e-02,8.12e-02] | 1.00e-01 [9.84e-02,1.02e-01] |

Splice measurement (50x49 ordered document pairs, >=8/16 rule):

| a sentences from doc A | case | share attributed to A | share attributed to B | share attributed to both |
|---:|---|---:|---:|---:|
| 8 | ideal (every supplied sentence verifies) | 1.000 | 1.000 | 1.000 |
| 8 | realized ko translations | 0.040 | 0.040 | 0.001 |
| 9 | ideal (every supplied sentence verifies) | 1.000 | 0.000 | 0.000 |
| 9 | realized ko translations | 0.240 | 0.000 | 0.000 |

## 6. Union bound over ledger size (s=1, id-free)

1 - (1 - B_C(16))^N for N = 50: 6.39e-04, 1050: 1.33e-02, 10050: 1.21e-01, 100050: 7.22e-01.
