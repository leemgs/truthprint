# Soft (k-of-m) contract matching on committed extractions

Post-hoc exploratory frontier (protocol: `docs/loop_20270101_iter3_protocol.md`).
Exact matching is k=m. Sentence FPR is over a seeded sample of 200,000 cross-document pred-vs-gold pairs (seed 20270101);
document false-pair rate applies the majority rule under the paper id-free
convention (a sentence matches a wrong entry if it agrees with any of its records).
Usable = doc TPR >= 0.5 and false-pair rate <= 0.01.

## Neural closed-domain (Qwen3-0.6B, 4,800 translations, >=8/16)

| contract | k | sent TPR | sent FPR (unrelated) | doc TPR | doc false-pair (id-free) | doc false-accept (id-addressed wrong entry) | usable id-free |
|---|---|---|---|---|---|---|---|
| cat4 (m=4) | k=4 | 0.1869 (897/4800) | 0.0198 | 0.0200 (6/300) | 0.1563 (13788/88200) | 0.0000 (0/88200) | no |
| cat4 (m=4) | k=3 | 0.6790 (3259/4800) | 0.1593 | 0.8233 (247/300) | 0.9877 (87114/88200) | 0.0012 (108/88200) | no |
| cat4 (m=4) | k=2 | 0.8877 (4261/4800) | 0.5088 | 0.9867 (296/300) | 1.0000 (88200/88200) | 0.6246 (55092/88200) | no |
| cat6 (m=6) | k=6 | 0.0285 (137/4800) | 0.0018 | 0.0000 (0/300) | 0.0055 (486/88200) | 0.0000 (0/88200) | no |
| cat6 (m=6) | k=5 | 0.1900 (912/4800) | 0.0263 | 0.0100 (3/300) | 0.3120 (27516/88200) | 0.0000 (0/88200) | no |
| cat6 (m=6) | k=4 | 0.5056 (2427/4800) | 0.1344 | 0.6267 (188/300) | 0.9839 (86778/88200) | 0.0003 (24/88200) | no |
| core6 (m=6) | k=6 | 0.0025 (12/4800) | 0.0010 | 0.0000 (0/300) | 0.0082 (720/88200) | 0.0000 (0/88200) | no |
| core6 (m=6) | k=5 | 0.1165 (559/4800) | 0.0160 | 0.0033 (1/300) | 0.1248 (11010/88200) | 0.0000 (0/88200) | no |
| core6 (m=6) | k=4 | 0.4256 (2043/4800) | 0.1095 | 0.3667 (110/300) | 0.7822 (68994/88200) | 0.0001 (12/88200) | no |
| robust7 (m=7) | k=7 | 0.0015 (7/4800) | 0.0006 | 0.0000 (0/300) | 0.0045 (396/88200) | 0.0000 (0/88200) | no |
| robust7 (m=7) | k=6 | 0.0433 (208/4800) | 0.0054 | 0.0000 (0/300) | 0.0341 (3012/88200) | 0.0000 (0/88200) | no |
| robust7 (m=7) | k=5 | 0.2373 (1139/4800) | 0.0459 | 0.0833 (25/300) | 0.4848 (42756/88200) | 0.0000 (0/88200) | no |
| full9 (m=9) | k=9 | 0.0000 (0/4800) | 0.0000 | 0.0000 (0/300) | 0.0000 (0/88200) | 0.0000 (0/88200) | no |
| full9 (m=9) | k=8 | 0.0031 (15/4800) | 0.0006 | 0.0000 (0/300) | 0.0062 (546/88200) | 0.0000 (0/88200) | no |
| full9 (m=9) | k=7 | 0.0315 (151/4800) | 0.0051 | 0.0000 (0/300) | 0.0425 (3750/88200) | 0.0000 (0/88200) | no |

Split-half 1% sentence-FPR budget transfer:

- cat4 half0->half1: chosen k=None, FPR source=None, other=None, transfers=None
- cat4 half1->half0: chosen k=None, FPR source=None, other=None, transfers=None
- cat6 half0->half1: chosen k=6, FPR source=0.00124, other=0.00236, transfers=True
- cat6 half1->half0: chosen k=6, FPR source=0.00236, other=0.00124, transfers=True
- core6 half0->half1: chosen k=6, FPR source=0.00068, other=0.00186, transfers=True
- core6 half1->half0: chosen k=6, FPR source=0.00186, other=0.00068, transfers=True
- robust7 half0->half1: chosen k=6, FPR source=0.0049, other=0.00654, transfers=True
- robust7 half1->half0: chosen k=6, FPR source=0.00654, other=0.0049, transfers=True
- full9 half0->half1: chosen k=7, FPR source=0.00394, other=0.00644, transfers=True
- full9 half1->half0: chosen k=7, FPR source=0.00644, other=0.00394, transfers=True

## Wikipedia natural text (X1 Qwen2.5-3B, transformed vs clean-record gold, >=5/10)

| contract | k | sent TPR | sent FPR (unrelated) | doc TPR | doc false-pair (id-free) | doc false-accept (id-addressed wrong entry) | usable id-free |
|---|---|---|---|---|---|---|---|
| cat4 (m=4) | k=4 | 0.5484 (2720/4960) | 0.2155 | 0.6875 (341/496) | 0.7822 (190773/243878) | 0.0998 (24335/243878) | no |
| cat4 (m=4) | k=3 | 0.8972 (4450/4960) | 0.6588 | 0.9980 (495/496) | 0.9965 (243016/243878) | 0.8700 (212169/243878) | no |
| cat4 (m=4) | k=2 | 0.9905 (4913/4960) | 0.9406 | 1.0000 (496/496) | 1.0000 (243878/243878) | 0.9994 (243731/243878) | no |
| cat6 (m=6) | k=6 | 0.4780 (2371/4960) | 0.1746 | 0.5444 (270/496) | 0.6571 (160246/243878) | 0.0592 (14447/243878) | no |
| cat6 (m=6) | k=5 | 0.8355 (4144/4960) | 0.5555 | 0.9778 (485/496) | 0.9820 (239485/243878) | 0.7261 (177076/243878) | no |
| cat6 (m=6) | k=4 | 0.9728 (4825/4960) | 0.8645 | 1.0000 (496/496) | 0.9997 (243799/243878) | 0.9860 (240454/243878) | no |
| core6 (m=6) | k=6 | 0.0288 (143/4960) | 0.0004 | 0.0000 (0/496) | 0.0007 (166/243878) | 0.0000 (0/243878) | no |
| core6 (m=6) | k=5 | 0.2679 (1329/4960) | 0.0342 | 0.1915 (95/496) | 0.1092 (26637/243878) | 0.0066 (1609/243878) | no |
| core6 (m=6) | k=4 | 0.6897 (3421/4960) | 0.2657 | 0.8690 (431/496) | 0.8426 (205487/243878) | 0.1815 (44273/243878) | no |
| robust7 (m=7) | k=7 | 0.0288 (143/4960) | 0.0004 | 0.0000 (0/496) | 0.0007 (166/243878) | 0.0000 (0/243878) | no |
| robust7 (m=7) | k=6 | 0.2677 (1328/4960) | 0.0342 | 0.1915 (95/496) | 0.1092 (26628/243878) | 0.0065 (1596/243878) | no |
| robust7 (m=7) | k=5 | 0.6885 (3415/4960) | 0.2649 | 0.8690 (431/496) | 0.8417 (205266/243878) | 0.1804 (43991/243878) | no |
| full9 (m=9) | k=9 | 0.0103 (51/4960) | 0.0001 | 0.0000 (0/496) | 0.0003 (62/243878) | 0.0000 (0/243878) | no |
| full9 (m=9) | k=8 | 0.0827 (410/4960) | 0.0058 | 0.0141 (7/496) | 0.0170 (4143/243878) | 0.0007 (177/243878) | no |
| full9 (m=9) | k=7 | 0.2982 (1479/4960) | 0.0405 | 0.2379 (118/496) | 0.1272 (31031/243878) | 0.0136 (3327/243878) | no |

Split-half 1% sentence-FPR budget transfer:

- cat4 half0->half1: chosen k=None, FPR source=None, other=None, transfers=None
- cat4 half1->half0: chosen k=None, FPR source=None, other=None, transfers=None
- cat6 half0->half1: chosen k=None, FPR source=None, other=None, transfers=None
- cat6 half1->half0: chosen k=None, FPR source=None, other=None, transfers=None
- core6 half0->half1: chosen k=6, FPR source=0.00064, other=0.00054, transfers=True
- core6 half1->half0: chosen k=6, FPR source=0.00054, other=0.00064, transfers=True
- robust7 half0->half1: chosen k=7, FPR source=0.00054, other=0.00044, transfers=True
- robust7 half1->half0: chosen k=7, FPR source=0.00044, other=0.00054, transfers=True
- full9 half0->half1: chosen k=8, FPR source=0.00974, other=0.0029, transfers=True
- full9 half1->half0: chosen k=8, FPR source=0.0029, other=0.00974, transfers=True

## Lexicon edited-tamper soft false-accept (in-contract single-field edits)

| contract | k | false-accept |
|---|---|---|
| cat4 | k=4 | 0.0054 (13/2400) |
| cat4 | k=3 | 0.9404 (2257/2400) |
| cat4 | k=2 | 0.9996 (2399/2400) |
| cat6 | k=6 | 0.0211 (76/3600) |
| cat6 | k=5 | 0.7331 (2639/3600) |
| cat6 | k=4 | 0.9689 (3488/3600) |
| core6 | k=6 | 0.0023 (7/3000) |
| core6 | k=5 | 0.7697 (2309/3000) |
| core6 | k=4 | 0.9797 (2939/3000) |
| robust7 | k=7 | 0.0075 (27/3600) |
| robust7 | k=6 | 0.6742 (2427/3600) |
| robust7 | k=5 | 0.9553 (3439/3600) |
| full9 | k=9 | 0.0094 (45/4800) |
| full9 | k=8 | 0.5090 (2443/4800) |
| full9 | k=7 | 0.8702 (4177/4800) |

Reproduce: `python3 code/scripts/eval_soft_contract.py --out paper/results` (standard library + repo package, offline).
