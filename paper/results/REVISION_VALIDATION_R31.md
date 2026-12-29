# Reviewer-driven corrections (R31; no new NLP or human data)

This revision retains committed experimental measurements and the two original
reported volunteer returns byte-for-byte. The third blind human response has
not been collected/verified in this revision. AI labels are not human labels.

- **Formal accuracy.** The exact semantic-only null in unrelated id-free
  ledger search is the expectation of a conditional binomial tail over the
  random occupied ledger set. The old plug-in formula is a historical
  approximation (not a certified bound). The pure-stdlib
  `code/scripts/eval_conditional_occupancy.py` independently enumerates
  tiny examples and computes the exact uniform-support occupancy recurrence;
  results are in `conditional_occupancy_analytic.txt`. These are
  synthetic/analytical checks, not additional real-MT evaluations.
- **Annotation reliability.** The frozen packet, source rows, original A/B
  returns, sealed key and separate A1 LLM reference are unchanged. Re-score
  using the command in `human_validation_tph/README.md`. The corrected
  outputs preserve legacy results, now represent undefined chance-corrected
  coefficients as null, and report paired confusion counts. The scorer rejects explicitly AI-labelled files or annotator identifiers; this is a guard, not independent proof of human provenance. There was a
  single field-cell disagreement and a single separate fluency disagreement.
- **Unfinished prospective tests (not evidence):** register a fresh, independently
  sampled target-domain structured factual corpus before seeing outputs; freeze
  extractor revisions, contract and threshold; independently sample ledger and
  query documents; cluster by document; compare canonical-record equality
  and authenticated verification at the same supplied-entry access, threshold
  and document-level FPR. Report abstentions as both excluded and non-match
  sensitivity, Wilson/cluster uncertainty, and vocabulary/field/language strata.
  Recruit qualified independent human raters; obtain consent for release,
  time/compensation information, and a new blinded set enriched with genuine
  factual errors and negatives. Keep human-vs-human, human-vs-AI and
  extracted-vs-declared-spec outcomes separate. No new responses or labels
  are asserted. Provider model snapshots for historical runs were not logged;
  immutable revision and response metadata must be recorded on future runs.

## Validation performed

- Deterministic occupancy check and annotation scorer synthetic self-test: PASS.
- 36 targeted tests (R24/R27/R30, human-evaluation protocol, open-domain
  annotation and R21 natural-document regressions): PASS.
- All 60 paths/hashes in the pre-existing data manifest matched; no data,
  cached model output, blind source or returned raw annotation was changed.
- ACL source synchronization and submission gates: PASS; 44 total pages,
  8-page body, 198-word abstract, A4, embedded Type 1 fonts, blank metadata
  and no unresolved cross-references. Supplement PDF rebuilt (52 pages),
  and the non-submission IEEE-format archival PDF rebuilt (123 pages).
- The supplementary ZIP and OpenReview records were not submitted or replaced.

PDF SHA-256:
- paper/acl_main.pdf: 73bbd65673b97a4d892a674162cb90baf60935d42adf510a1b65abca9a297121
- paper/appendix_moved/appendix_moved.pdf: e5239202473b5bd29617b752dbed8cbdf8146532a5d1335152b97c1cc46a9d8e
- paper/main.pdf: d5ca02c4ced60e0c1a49a1833f4e455d560a945d9aaa5f3b1fce3474a8149930
