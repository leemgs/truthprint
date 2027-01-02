# Truthprint --- appendix_moved (supplementary copies of Apps. G, N, Q, T, U, Z)

All appendices (A--Z) are now printed directly in the single ACL PDF
`paper/main.pdf`, with the same appendix letters and continuous table numbers as the
full-length appendix (Tables 1--97). The files here remain as the source copies of
Apps. G, N, Q, T, U, Z and as the standalone compiled supplement `appendix_moved.pdf`
(59 pp.; sections G, N, Q, T, U, Z; Tables 9--12, 21--23, 28--57 and 70--97; add-on Qwen3-0.6B and keyed-baseline rows/notes from 2027-01-01; R7 App. Z.16 with Propositions 8--9 and Corollary 3 from 2027-01-02).

| App. | File | Contents | Tables |
|---|---|---|---|
| G | `S1_reproducibility_and_notation.tex` | Primitive instantiation (SHA-256 digest, HMAC tag, keyed carrier map, [96,48] GF(2) code, detector decision); notation-to-code map; pinned environment and model inventory; run-status and response-cache record; generator plural fix. | 9--12 |
| N | `S2_practical_software_architecture.tex` | Prototype module layout plus an illustrative Python core data model and keyed-mapping skeleton (no measurements). | -- |
| Q | `S3_typed_predicate_and_contract_frontier.tex` | Derived comparison (no new run) of metric proximity with the typed predicate: acceptance geometry, the contract frontier priced in specificity and robustness bits, and the open-domain failure dissection by field class. | 21--23 |
| T | `S4_open_domain_benchmark.tex` | 120-sentence open-domain benchmark: corpus, attack families and extractors; full result tables, including the independent open-weight extractor X5 (W4-B), contract entropy and the blinded 50-sentence verification sheet. | 28--36 |
| U | `S5_evaluation_coverage.tex` | Baselines, languages/domains, attacks and metrics; claim--evidence maps; positioning; same-stack baseline fidelity and comparator roles; official KGW arms (same-text, post-hoc delta=4.0, W6-A Wikipedia text) and the blocked official SemStamp record; full matched-FPR, same-text and paraphrase tables. | 37--57 |
| Z | `S6_lexical_audit.tex` | Offline lexical-overlap audit; held-out/out-of-vocabulary protocol; scope clarifications; lexicon-dependence, dependence-validation, threshold and sentence-drop sweeps; estimator audit; primary-vs-W4 reconciliation; deterministic robust-hash baselines; MAC-ledger bounds; open-domain failure taxonomy; out-of-lexicon stress curves; artifact manifest and reproduction commands; pre-registered Wikipedia stress test: document-level null, block stress and contract ladder (Tables 87--89); open-domain reliability audit, TPH-001--050 human-validation returns and local verification-cost benchmark (Tables 90--92); independent semantic-preservation checks, natural-text error taxonomy, threshold sweep and back-translation round trip (Tables 93--97); tolerance--specificity duality and diversity-condition propositions (Prop. 8--9, Cor. 3) with numerical verification, adversarial break-point suite and likelihood-ratio counterfactual verifier (no numbered tables). | 70--97 |

## Files

- `S1_*.tex` ... `S6_*.tex` --- the appendix section copies (verbatim; one file per appendix, in sync with `paper/main.tex`).
- `appendix_moved.tex` --- master file that inputs them with counters restored (same letters/numbers) for the standalone supplement.
- `appendix_moved.pdf` --- compiled standalone supplementary appendix.
- `guide.tex` --- the unified Appendix Guide printed in the ACL PDF (`paper/main.pdf`), listing all appendices A--Z in Tables G1--G2.
- `manifest.json` --- the moved-section record and counter resets for the standalone supplement (no longer used to drop sections from the ACL build).
- `acl.sty`, `acl_natbib.bst`, `references.bib` --- copies so this folder builds on its own.

## Rebuild

```
cd paper/appendix_moved
pdflatex appendix_moved && bibtex appendix_moved && pdflatex appendix_moved && pdflatex appendix_moved
```
