# Responsible NLP Research Checklist (ARR / ACL 2027)

Draft answers for the submission portal. Transcribe into START/OpenReview at
submission time; wording may need to match the venue's current form. Section and
table references are to the anonymous ACL build (`acl_main.tex` / `main.pdf`).
Items that depend on the portal form or on facts only the author can see are
marked **[AUTHOR TO CONFIRM ON OPENREVIEW]**.

**State of the current build (source and PDFs of 2026-12-31; appendix-integrated
build, both PDFs rebuilt with Tectonic 0.15.0).**
`paper/main.pdf` is **94
pages** (body ends on p.8 with the Conclusion; *Limitations* starts at the top
of p.9 and runs to p.10; *Ethical Considerations* and *Use of AI assistants*
p.10–11; References pp.11–13; Appendix Guide Tables G1–G2 and **all appendices
A–Z** printed directly in this single PDF, pp.13–94, with continuous Tables
1–97; abstract 167 words after the R3→R4 tightening, 190 after the R2→R3
first-sentence clarification, 181 after the earlier 12-30 rewrite, by the same
rendered-text count as `tools/check_submission.py`); title is unchanged *Truthprint:
Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance
Under Translation—A Closed-Domain Feasibility Study*. Tectonic/XeTeX line
breaking differs slightly from the earlier pdfTeX build, not the content.
Re-run `make check`/`make audit` (or the same gates under Tectonic) after any
edit. `paper/appendix_moved/appendix_moved.pdf` is a standalone **52-page**
supplementary copy of Apps. G, N, Q, T, U, Z (Tables 9–12, 21–23, 28–57,
70–97); those same appendices are now also printed in `paper/main.pdf`. Public data: `DATA_CARD.md`,
`data/MANIFEST_SHA256.csv` (**61 dataset files, 133,718 rows, 38,232,350 bytes**),
`data/dataset_audit.json` (hygiene 0 errors), `code/scripts/audit_datasets.py
--check`, and `human_eval_packet/` (six archival blind files; `checksums.sha256`
9 entries; `build_blind_packet.py --check`; English companion
`INSTRUCTIONS_1PAGE_EN.md`). **Independent human responses: two non-author
volunteers (Annotators A and B), collected after submission**, each returning
the frozen 50-sentence TPH-001–050 packet (preservation 50/50; field-cell
inter-annotator agreement 449/450, κ = 0.908; 607/650 response cells filled per
sheet; 1,214 filled cells total). The archival blind packet in
`human_eval_packet/` stays blank (0 filled cells). A1 is one blinded LLM
assistant (not human); a later Annotator C sheet is AI-assisted and explicitly
**not human** (not a third human rater). No hosted provider snapshot ID or
Hugging Face revision hash was recorded for the committed outputs. Licence
scope: `LICENSE.md` opens with a *Component License Scope* notice (also
`DATA_CARD.md` §7).

## A. For every submission

- **A1. Did you discuss the limitations of your work?** **Yes** — unnumbered
  *Limitations* section (after the Conclusion, p.8–10). It states the
  closed-domain, small-scale scope and the measured shared-vocabulary overlap
  (hand-built six-language lexicon, 396 surface markers; 1.000 of closed-domain
  sources and 0.996 of pooled NLLB translations carry an open-class marker vs.
  0.063 of open-domain text; Table 71; unseen-template exact 0/800, Table 67);
  imperfect multilingual parsing; the open-domain collapse of open lexemes
  (core6 paraphrase 0.042, full9 document attribution 0.062); low carrier
  capacity in constrained text; the fixed-lexicon adaptive-attack vulnerability
  and its open-vocabulary defense (supplementary measurement, Table 40); that
  the end-to-end FPR is a closed-domain template null over 3,835,200 semantic +
  3,819,470 tag trials (7,654,670) and the corrected fallback statistic `z_corr`
  is calibrated only on parsed template carrier observations (voice/time-
  position), not on natural carrier-bearing text; that official SemStamp was
  not run (isolated environment blocked, App. U.9) and official KGW failed its
  pre-registered clean sanity bar on the template (0.060 TPR@1%; 0.980→0.020
  only on Wikipedia), with our KGW/SemStamp-style arms being re-implementations
  at different operating points and no superiority claimed; that no hosted
  snapshot ID or Hugging Face revision was recorded (hosted outputs may drift);
  that the nested 298/300 = 0.993 is a post-hoc selection-stability check on the
  same 50 documents (rule commit 2026-12-24 after corpus 2026-11-02), not an
  independent blind generalization result, and W4 is a second draw from the
  same generator; that independent human validation is n = 50 at ceiling from
  two non-author volunteers (preservation 50/50; κ = 0.908, cell-level α =
  0.908, sentence-pooled α = 0.0428; design precision ±0.134 at n = 50,
  Table 68) with a third annotator pending; and that comparative robustness and
  deployment readiness at wide coverage are not established (App. Z.3).
- **A2. Did you discuss any potential risks of your work?** **Yes** —
  unnumbered *Ethical Considerations* section (p.10–11): misuse of a provenance
  detector (false accusation, censorship, automated discipline), concrete
  false-positive exposure (2.01% sentence FPR for cat4; 742/14,700 = 5.05% of
  wrong document pairs falsely attributed when searched id-free), dual-use of
  public carrier families and over-detailed payloads, and mitigations (treat a
  positive as evidence about a participating keyed generator only, use
  independently calibrated error rates, preserve an appeal path, no personal
  identifiers in payloads, no adverse decision from a detector alone). Text is
  synthetic template facts, LLM-written open-domain text and public Wikipedia
  excerpts; no personal data and no human-subject experiment.
- **A3. Do the abstract and introduction summarize the paper's claims?**
  **Yes** — the abstract and §1, with an explicit claim–evidence boundary in
  the evaluation-coverage appendix (App. U) separating demonstrated,
  conditional, and hypothesized claims. The abstract is 167 words in the
  committed 2026-12-31 Tectonic build after the R3→R4 tightening (190 after the
  R2→R3 first-sentence clarification; 181 after the earlier 12-30 readability
  rewrite; 195 before that; gate: ≤ 200 in `tools/check_submission.py`).
- **A4. Did you use AI assistants (e.g., ChatGPT, Copilot) in your research
  and/or writing?** **Yes** — AI assistants were used to prepare the code and
  the manuscript, including drafting and editing prose. The paper's *Ethical
  Considerations* carries a dedicated "Use of AI assistants" paragraph (p.10–11)
  that separates (i) research use of LLMs (generators, extractors, attacker,
  neural frontends, blinded reference annotator A1 (Claude), AI-assisted Annotator C —
  all explicitly not human annotators) from (ii) writing/editing assistance.
  All claims, experiments, and numbers were verified by the author against the
  committed artifact; the author takes full responsibility for the content.
  **[AUTHOR TO CONFIRM ON OPENREVIEW]** Transcribe this answer into the venue's
  exact checklist wording at submission time.

## B. Scientific artifacts

- **B1. Did you cite the creators of artifacts you used?** **Yes** — NLLB-200
  (translation); KGW (token watermark on GPT-2 and Qwen2.5-0.5B-Instruct
  generations); SynthID-Text (`transformers` implementation); SemStamp (our
  SemStamp-style re-implementation); MinHash/SimHash (robust hashing); the
  retrieval defense of Krishna et al. (2023); the encoders
  `paraphrase-multilingual-MiniLM-L12-v2` (Reimers & Gurevych 2020) and
  `potion-multilingual-128M`; and the instruction LLMs of the neural frontend
  (GPT-4o-mini, Llama-3.3-70B). All are in the bibliography or the appendix
  "Models, Data, and Licenses" (App. G.4).
- **B2. Did you discuss the license / terms of use?** **Yes** — appendix
  "Models, Data, and Licenses" lists every model's license (NLLB-200
  CC-BY-NC-4.0; GPT-2 MIT; Qwen2.5-0.5B/3B/7B-Instruct, `transformers`, MiniLM
  encoder Apache-2.0; potion encoder MIT; GPT-4o-mini API terms; Llama 3.3
  Community License). **Component license scope** is stated at the top of
  repository-root `LICENSE.md` ("Component License Scope") and in `DATA_CARD.md`
  §7: `code/` (the `truthprint` package, `code/scripts/`, `code/tests/`) and
  `tools/` are MIT (`code/LICENSE`); original documentation, manuscript sources
  and project-authored benchmark/result data are Apache-2.0; NLLB-200-derived
  translations are CC-BY-NC-4.0 and not relicensed here; hosted-LLM outputs
  remain subject to their providers' terms.
- **B3. Did you discuss whether your use was consistent with intended use?**
  **Yes** — same appendix: every use is research evaluation within these terms,
  and because of the NLLB license the measured pipeline is not itself a
  deployable commercial system. `DATA_CARD.md` §8 lists intended and
  discouraged/prohibited uses of the released data.
- **B4. Did you discuss steps for PII / offensive content?** **Yes** — the
  evaluation uses **synthetic template facts**, LLM-written open-domain
  benchmark text, and public Wikipedia excerpts (CC BY-SA 4.0): no personal
  data, no human subjects, no user content (stated in *Ethical
  Considerations*). Payloads are specified to exclude personal identifiers,
  prompts, and exact timestamps. The archival blind packet's response cells are
  empty (0 filled cells); the two returned human sheets (Annotators A/B) and the
  AI-assisted Annotator C sheet contain no personal demographics or author
  identifiers.
- **B5. Did you provide documentation of the artifacts?** **Yes** — the
  repository ships the code, seeded scripts, cached extractions, the full raw
  real-MT run under `paper/results/realmt_b2/` (and the pre-fix run under
  `realmt_b2_legacy/`); `DATA_CARD.md` documents provenance, splits, schemas,
  counts, recorded model identifiers, lexical-overlap audit, licenses,
  intended/prohibited uses and a Deployment Preconditions Checklist;
  `data/MANIFEST_SHA256.csv` indexes all **61 dataset files** with row counts,
  byte sizes, SHA-256, columns, split and generator; `data/dataset_audit.json`
  records hygiene (0 JSONL parse errors, 0 NaN/Infinity tokens, 0 ragged CSV
  rows) and the human-response status (archival packet 0 filled cells; two
  returned non-author human sheets A/B, 607/650 filled cells each; Annotator C
  AI-assisted, not human); `code/scripts/audit_datasets.py --check` verifies the
  manifest offline. `human_eval_packet/` ships the six archival blind files
  (`checksums.sha256`, 9 entries; `build_blind_packet.py --check` rebuilds the
  three CSV sheets byte-for-byte) plus an English convenience rendering of the
  Korean instructions (`INSTRUCTIONS_1PAGE_EN.md`, not one of the six archival
  files). Hosted-model identifiers are model-id strings only — **no hosted
  provider snapshot ID or Hugging Face revision hash is stored** (`DATA_CARD.md`
  §6). The appendix gives the reproducibility/notation map (App. G) and the
  "Evaluation Coverage" section (App. U).
- **B6. Did you report statistics about the data?** **Yes** — **61 committed
  dataset files, 133,718 rows, 38,232,350 bytes** (`data/MANIFEST_SHA256.csv`,
  `data/dataset_audit.json`): 50 source documents × 16 sentences = 800
  closed-domain items; 4,800 real NLLB translations across six conditions
  (ko/hi/zh/ar/de + round-trip); an edited-text tamper corpus (800 edited
  sources, 4,800 translations) and its LLM rewording (800 sentences, 2,400
  translations); same-text runs with four generators (Qwen2.5-0.5B/3B/7B,
  Mistral-7B) and the official KGW arm; open-domain benchmark (12 specs, 120
  sentences, 120 paraphrases, 480 translations, 120 edits, cached extractions);
  Wikipedia stress test (120 documents, 1,200 sentences, 4,800 translations,
  7,070 extraction rows); 50-sentence verification sheet and A1 LLM-assistant
  reference labels (50 rows, not human); archival blank TPH-001–TPH-050 packet
  plus two returned independent non-author human sheets (50 rows × 2) and the
  AI-assisted Annotator C sheet under `paper/results/human_validation_tph/`.
  The measured lexical-overlap audit is reported in `DATA_CARD.md` §5 and in
  the paper's Appendix Z / Table 71 and the §8 Setup paragraph (closed sources
  1.000 open-class / 6.53 families of 8; pooled NLLB translations 0.996 / 5.84;
  unseen-template stress 0.514 any-family with open-class 0.000 and exact
  0/800; open-domain pooled 0.063 open-class). Paraphrase/adaptive corpora
  sizes and seeds are stated per experiment.

## C. Computational experiments

- **C1. Did you report the number of parameters and compute budget?** **Partly.**
  The translation model is NLLB-200-distilled-600M (~600M params); the
  neural-frontend extractors are named instruction LLMs (GPT-4o-mini,
  Llama-3.3-70B) plus the open-domain extractors. The method's own
  cryptographic/coding core is parameter-free. Measured on four CPU threads:
  rebuilding the 4,800 NLLB outputs ~30 min; the edited-text tamper corpus ~22
  min; the same-text run ~2.3 h for 50 documents; scoring scripts minutes
  (appendix "Models, Data, and Licenses", App. G.4). The original NLLB/KGW
  Kaggle GPU runs and the API neural-parser runs did not record wall-clock
  time (the W4 GPU notebook timings are reported); state that if the form asks.
  **[AUTHOR TO CONFIRM ON OPENREVIEW]** Match the compute-budget wording to the
  portal's current question.
- **C2. Did you report the experimental setup and hyperparameters?** **Yes** —
  KGW γ=0.25, δ=2.0; contracts cat4/cat6/core6/robust7/full9; τ=32-bit tags;
  matched 1% FPR calibration; seeds fixed (including blind-packet selection
  seed 20261220 and row-shuffle seed 20261222); full protocol in App. B and
  App. U.
- **C3. Did you report descriptive statistics (e.g., CIs, multiple runs)?**
  **Yes** — Wilson 95% confidence intervals for sentence rates, 50-document
  cluster-bootstrap intervals for document attribution (stated in the §8 Setup,
  §8.4 and App. V/T), seeded determinism; the contract-collision
  false-positive floor is derived and matched to measured values; the
  majority-boundary fragility (9/50 Arabic documents exactly at 8/16) is
  stated in §8.4 and the n = 50 human-study precision (±0.134) in App. P/Y.
- **C4. Did you use existing packages, and report versions/settings?**
  **Yes** — NLLB-200-distilled-600M, Qwen2.5-0.5B/3B/7B-Instruct, model2vec and
  sentence-transformers encoders, OpenAI-compatible API backends; the CPU
  rebuilds used `torch` 2.14.1 and `transformers` 5.20.2 (stated in App. G).
  **[AUTHOR TO CONFIRM ON OPENREVIEW]** Confirm package-version wording matches
  the final run logs in the portal form.

## D. Human annotators / crowdsourcing

- **Two independent non-author human volunteers (not crowdsourced).** After
  submission, two independent non-author volunteers returned completed copies of
  the pre-registered blind packet TPH-001–TPH-050 (Annotators A and B; voluntary
  in-kind contributions; never given the sealed key). Both returned 50/50 rows
  (607/650 response cells filled each): semantic preservation 50/50 for both
  (ceiling; κ undefined), field-cell inter-annotator agreement 449/450
  (99.78%, κ = 0.908; cell-level Krippendorff α = 0.9081, while the reported
  sentence-pooled nine-field α = 0.0428 reflects between-field heterogeneity,
  not low rater reliability), field-score QWK 0.898, fluency QWK 0.9634; one
  field and one fluency rating disagree and notes overlap on 7 rows. Original
  returns, key, A1 labels and the scoring script are released under
  `paper/results/human_validation_tph/`; the archival packet in
  `human_eval_packet/` remains blank (0 filled cells).
- **Blinded LLM assistant (Claude; id A1)** scored the same 50-sentence sheet
  (preservation 0.880, field accuracy 8.84/9); that sheet
  (`human_verification_50_annotations.csv`) is an LLM evaluation, never human
  annotation; A1 is not human and is not pooled with the human returns. **Annotator C** is a later AI-assisted sheet (643 filled cells;
  preservation 38/49 = 0.776; every row's note begins "AI-assisted independent
  annotation (not human)"; fluency 4.30/5, field accuracy 8.70/9); it is
  reported only as an additional non-human reference, never as a human rater.
- n = 50 at ceiling is a protocol check, not a powered study; a third
  independent human annotator and natural-language variants remain future work.
  **[AUTHOR TO CONFIRM ON OPENREVIEW]** If the portal asks for compensation
  details, state the in-kind/unpaid status as disclosed in the paper.

## E. Notes for the author before submitting

1. A4 (AI-assistant disclosure) is answered Yes in this checklist and disclosed
   in the paper's *Ethical Considerations* ("Use of AI assistants", p.10–11);
   **[AUTHOR TO CONFIRM ON OPENREVIEW]** check the venue's exact wording and
   transcribe it.
2. B2/B3/C4 are answered in the appendix and `DATA_CARD.md` §7–§8;
   **[AUTHOR TO CONFIRM ON OPENREVIEW]** check the wording against the venue
   form.
3. C1: the CPU times are measured; the original Kaggle GPU and API runs were not
   timed, so answer "not recorded" for those if asked.
4. The *Limitations* section is present and unnumbered; the 8-page body excludes
   it, the references, and the appendices, per ACL policy. Committed build
   (45 pages, Tectonic; the earlier pdfTeX build was 44 pages): Conclusion ends
   p.8, *Limitations* starts at the top of p.9. Re-check after any edit with
   `cd paper && make acl && make check && make audit` (the 8-page body gate is
   enforced by `tools/check_submission.py`).
5. Before submitting, re-run the data checks on the commit being submitted:
   `cd code && python3 scripts/audit_datasets.py --check`; `cd human_eval_packet
   && sha256sum -c checksums.sha256` (9/9 OK); `python3
   human_eval_packet/build_blind_packet.py --check` (3 CSV byte-identical);
   `cd code && python3 -m pytest -q` (last local run 2026-12-31: 345 passed,
   3 skipped, 4 subtests passed). `python3 paper/make_acl_source.py --check`
   must exit 0.
6. The portal checklist is a separate form field, not part of the PDF; copy from
   this draft. **[AUTHOR TO CONFIRM ON OPENREVIEW]** Portal-only items that are
   not in the PDF and cannot be confirmed from the repository: the exact portal
   checklist wording/version, OpenReview profile (ORCID/DBLP) completeness,
   service-contributor / Sustainable Reviewing Policy entries, the anonymized
   artifact upload link, and any EAC/ethics flag (the paper assesses EAC as not
   needed: no personal data, no human-subject experiment; two non-author
   volunteers annotated anonymized synthetic sentences).
7. **ARR resubmission note:** the repository keeps earlier review-history files
   (`ACL_REVIEW*_KO.md`, `REVIEW_RESPONSE_KO.md`, `REVIEWER_ACCEPT_TODO.md`).
   If this submission is a resubmission of a previously reviewed ARR paper,
   upload the response table/letter and mark it as a resubmission on
   OpenReview. Start from the author-fill stub
   [`ARR_RESUBMISSION_RESPONSE_TEMPLATE.md`](ARR_RESUBMISSION_RESPONSE_TEMPLATE.md);
   its prior-review rows are marked `[AUTHOR TO FILL]` and must be copied
   verbatim from the previous cycle's OpenReview record (no prior review text
   is stored in this repository and none is invented there).
   **[AUTHOR TO CONFIRM ON OPENREVIEW]**

## F. Record of the 2026-12-29 consistency pass (review 098a44e → current)

This pass added scoping/calibration text only; no new experiment, no invented
label, and no new measurement was introduced. All numbers cite already-committed
results.

1. **§8 cross-reference bridge (desk-reject/consistency).** The label bridge in
   `paper/appendix_moved/appendix_moved.tex` was one step stale for the moved
   appendices: `sec:baselines` 8.6→8.7, `sec:matched` 8.6→8.7, `sec:paraphrase`
   8.7→8.8, `sec:retrieval` 8.6→8.7. Every `Sec. 8.*` reference in the
   supplementary appendix now resolves to the same subsection number as in the
   main PDF (Sec. 8.7 baseline comparison, Sec. 8.8 paraphrase).
2. **Checklist refreshed.** This file was rewritten from the stale 58-page /
   zero-human-response state to the current 44-page ACL build and the two
   returned non-author human sheets (TPH-001–050, preservation 50/50).
3. **Limitations pointers.** The open-vocabulary neural-frontend statement is
   now labelled a supplementary measurement (Table 40; App. U); the
   cloud-pricing statement is labelled a price assumption (App. Z.13); the
   appendix-only "independent checks" summary moved to App. Z.14 with a pointer
   from Sec. 8.6; W4 is described as a second draw from the same generator.
4. **Headline framing.** Abstract, §1 and §8.4 state that the nested 298/300
   is a post-hoc selection-stability check on the same 50 documents (corpus
   2026-11-02; rule 2026-12-24), not independent blind generalization, and
   that W4 is a second draw from the same generator; the Table 1 caption
   repeats that the nested 298/300 is post-hoc on the same 50 documents, not
   blind generalization.
5. **Extractor/gold circularity.** The §8 Setup now states the hand-built
   six-language lexicon (396 markers), declared-spec gold, 99.6% vocabulary
   overlap and unseen-template exact 0/800 (Table 71); §8.5 keeps the ceiling
   human check and weak automatic agreement (r = 0.116/0.085).
6. **Id-free ceiling / id-addressed equality.** Abstract, §1, §8.3 and §8.4
   state that id-free collision rates preclude deployment without the entry,
   and that id-addressed verification reduces to canonical-record matching
   (the tag adds integrity, not semantic accuracy; App. W); §5 states what it
   adds over a bare record comparison (commitment, ledger integrity,
   non-repudiation).
7. **Baseline honesty.** §8.7 states that official SemStamp was not run,
   official KGW failed its clean template bar (0.060; 0.980→0.020 on Wikipedia
   only), our arms are re-implementations at different operating points, and no
   superiority is claimed.
8. **Statistics and theory framing.** §7 states that Propositions 1–5 and
   Lemma 3 are structural or definitional bounds, not deep theorems; §8.4
   states the cluster-bootstrap/Wilson basis (300 units not independent) and
   the Arabic 9/50 boundary cases; App. P/Y carry the n = 50 ±0.134 precision.
9. **ACL_SUBMISSION.md** now carries an explicit ARR resubmission /
   response-letter requirement.

**Verification after the pass (2026-12-29):** `python3 make_acl_source.py
--check` OK; `code` test suite: 345 passed, 3 skipped; no raw data/CSV/JSON or
hash manifest files modified. `pdflatex` was not available in the editing
environment at that time; the recompile was completed on 2026-12-30 (Section G).

## G. Record of the 2026-12-30 recompile and consistency pass

1. **Appendix Z.11 manifest metadata corrected.** `main.tex` (and its verbatim
   copy `appendix_moved/S6_lexical_audit.tex`) previously said the manifest
   indexed 43 files (24.2 MB) with stale SHA-256 prefixes. It now matches the
   verified files: `data/MANIFEST_SHA256.csv` (prefix `e1952a7d3ac11850`):
   61 dataset/annotation files, 133,718 rows, 38,232,350 bytes;
   `DATA_CARD.md` prefix `91f8977e14d21511`. Verified with
   `python3 code/scripts/audit_datasets.py --check` and direct SHA-256/sum
   computation over the CSV (the eight result-file prefixes in Z.11 already
   matched).
2. **W4 wording unified.** Appendix occurrences of "independent draw"
   (App. O `app:rule` and App. Z `app:holdout`/`app:recon`, in both `main.tex`
   and `S6_lexical_audit.tex`) now read "second draw from the same
   generator" / "same template generator", matching the main body and Table 1
   caption; the test assertions that pinned the old wording were updated.
3. **PDFs rebuilt with Tectonic 0.15.0.** `paper/main.pdf`: 45 pages, 405,460
   bytes, SHA-256 `fde0c3401509997aa2ebc10cfe55bc74465bea06cf689d70695e1e9cd48a1b9b`.
   `paper/appendix_moved/appendix_moved.pdf`: 52 pages, 392,063 bytes, SHA-256
   `14d9b14b0573199076d4fcfe366bee81374991988982eaaf756b1c572cec93c5`.
   `paper/ieee_main.pdf` untouched (backup only).
4. **Gates verified on the rebuilt PDFs (PyMuPDF replication of
   `tools/check_submission.py` + `tools/ink_audit.py`; poppler/pdflatex are not
   installed in this environment):** A4; all fonts embedded, no Type 3, Times
   (NimbusRomNo9L) body font; empty Title/Author metadata; abstract 181 words
   (≤ 200; now 190 after the R2→R3 pass, Section H); Conclusion ends p.8 and *Limitations* starts at the top of p.9
   (8-page body gate); no `??`; anonymous header "Anonymous ACL submission" and
   no author identifiers in either PDF; `appendix_moved.pdf` has zero
   `Sec. 8.6`/`Section 8.6` references and its `Sec. 8.7`/`Sec. 8.8` references
   resolve; ink audit: 0 pages outside the text block in both PDFs; logs have
   no Overfull boxes, no "Float too large", no undefined references, no lineno
   warnings. `check_submission.py` now tolerates the 0.01-pt A4 width rounding
   of Tectonic/xdvipdfmx (595.28 vs 595.276 pt).
5. **ARR resubmission stub added:**
   `paper/ARR_RESUBMISSION_RESPONSE_TEMPLATE.md` (checklist + empty response
   table; every prior-review entry marked `[AUTHOR TO FILL]`; no invented
   review text), linked from `ACL_SUBMISSION.md` and item E7 above.

## Verification after the 2026-12-30 hardening pass (W1–W7 / F1)

- `python3 paper/make_acl_source.py --check` → SYNC_OK (`main.tex` ↔ `acl_main.tex`).
- `python3 -m pytest -q` in `code/` → 345 passed, 3 skipped, 4 subtests passed.
- `python3 code/scripts/audit_datasets.py --check` → 61 manifest files verified;
  independent human responses = 100 (2 returned TPH-001–050 sheets); blind-packet
  filled cells = 0; AI-assisted C reference rows = 50 (NOT human).
- `python3 human_eval_packet/build_blind_packet.py --check` → byte-for-byte
  reproduction (README checksum line updated in `checksums.sha256`; the six
  archival blind files and their Table 53 digests are unchanged).
- Rebuilt with Tectonic 0.15.0:
  `paper/main.pdf`: 45 pages, 406,345 bytes, SHA-256
  `5b55358784860d87f0a50ea073c938f1f8ded5eb98968e1d33269fab380e1e29`.
  `paper/appendix_moved/appendix_moved.pdf`: 52 pages, 392,101 bytes, SHA-256
  `aee2fb29beeeae6477cab1da48be6b48bd513b804a14ca58444a49cc9d7fe90d`.
- Gates verified on the rebuilt PDFs (PyMuPDF replication; poppler/pdflatex
  absent): A4; fonts embedded, Times body (NimbusRomNo9L); empty Title/Author
  metadata; abstract 181 rendered words (≤ 200); Conclusion ends on p.8 and
  Limitations starts at the top of p.9; 0 `??`; anonymous; logs free of
  Overfull boxes, undefined references and lineno warnings.
- Main-text additions kept within the 8-page body by tightening prose and the
  Table 1 caption, moving the tag-length note (`Why τ=32`) to App. I, moving
  the supplementary rule-variant sentence to App. Z.1 and a compact
  model-to-role inset in §8 (p.6); no data file in `data/MANIFEST_SHA256.csv`
  was touched.

## H. Record of the 2026-12-30 R2→R3 pass (mock-review round 2)

Sentence-level hardening only; no new experiment, no invented number, no
fabricated human evaluation or prior ARR review text. Full change list:
`ACL_SUBMISSION.md` ("2026-12-30 R2→R3 pass").

1. **Abstract first sentence clarified** ("only 1 of 4,800 translations keeps a
   parseable carrier"); cat4/core6 stay defined inline; 190 rendered words
   (≤ 200).
2. **W6 residual — bare moved-appendix table pointers removed.** 13 references
   to tables printed only in `appendix_moved.pdf` were dropped or converted
   where the inline takeaway is already in prose (Table 71 ×4, Table 43 ×3,
   Table 41, Table 40, Table 54, Table 80, Table 91, Table 33); the §8 Setup
   now points to App. Z instead of Table 71. The Related Work sentence now
   gives the inline positioning takeaway first (registry-/anchor-/signed-
   payload schemes and C2PA vs. out-of-band typed-record re-authentication,
   with the Table 39 pointer marked "supplementary appendix"); the pinned
   sentence "not the ≥8/16 rule of Table 43" is unchanged.
3. **§8.3** repeated sentence tightened ("id-addressed verification adds
   integrity, not semantic accuracy (App. W)").
4. **Limitations** human-return detail trimmed to a scope caveat pointing to
   §8.5 and App. Y; the κ/α/QWK details remain in §8.5 and App. Y and every
   number stays in the 8-page body.
5. **F1 human-vs-A1 audit re-checked:** every mention of
   `human_verification_50_annotations.csv` (manuscript, moved appendix copies,
   this checklist, `README.md`, `DATA_CARD.md`) states it is the Claude (LLM;
   id A1) sheet, never human annotation; the only human returns are Annotators
   A/B for TPH-001–050 (preservation 50/50; field-cell κ = 0.908).
6. **Title unchanged** (R2 §4.5 title-length suggestion logged in
   `ACL_SUBMISSION.md` only; OpenReview #394 already uses the title).
7. **ARR resubmission response table (R2 Desk h) remains the author's action:**
   `ARR_RESUBMISSION_RESPONSE_TEMPLATE.md` is still an empty author-fill stub
   (13 `[AUTHOR TO FILL]` placeholders) because it needs the human author's
   previous-cycle official OpenReview review text; nothing was invented.

**Verification after the R2→R3 pass:**

- `python3 paper/make_acl_source.py --check` → OK (`main.tex` ↔ `acl_main.tex`).
- `python3 code/scripts/audit_datasets.py --check` → 61 manifest files verified;
  independent human responses = 100 (2 returned TPH-001–050 sheets);
  blind-packet filled cells = 0; AI-assisted C reference rows = 50 (NOT human).
- `python3 human_eval_packet/build_blind_packet.py --check` → OK.
- `python3 -m pytest -q` in `code/` → 345 passed, 3 skipped, 4 subtests passed.
- Rebuilt with Tectonic 0.15.0: `paper/main.pdf`: 45 pages, 404,928 bytes,
  SHA-256 `2ae487761582499257b059a0346e20ccce7eae6011e66b36dae11106537bac4e`.
  `paper/appendix_moved/appendix_moved.pdf` unchanged (52 pages, 392,101 bytes,
  SHA-256 `aee2fb29beeeae6477cab1da48be6b48bd513b804a14ca58444a49cc9d7fe90d`).
- Gates verified on the rebuilt PDF (PyMuPDF replication; poppler/pdflatex
  absent): A4; fonts embedded, Times body (NimbusRomNo9L); empty Title/Author
  metadata; abstract 190 rendered words (≤ 200); Conclusion ends on p.8 and
  Limitations starts at the top of p.9; 0 `??`; anonymous; log free of Overfull
  boxes and undefined references; ink audit 0 pages outside the text block.

## I. Record of the 2026-12-31 R3→R4 pass (mock-review round 3)

Strict ethical hardening only: no new experiment, no invented number, no
fabricated human evaluation or prior ARR review text. Full change list:
`ACL_SUBMISSION.md` ("2026-12-31 R3→R4 pass").

1. **Title + W4 conditional claim.** Title is now *Truthprint:
   Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance
   Under Translation—A Closed-Domain Feasibility Study*; it is shorter, states
   one claim and lowers it to a conditional floor (matching §7 (A1)–(A2)).
   OpenReview #394 title/abstract fields must be updated by the author to
   match the PDF (portal-only action; logged in the ARR template §5).
2. **Abstract tightened.** 167 rendered words; keeps cat4/core6 inline and the
   post-hoc-selection wording, 298/300 (0.993), pair null 0.0505,
   complete-record floor, 0/800, 40/73,304, natural-repetition caveat, 449/450
   field cells (κ = 0.908); official KGW 0.060 / SemStamp not run / no
   superiority sentence kept. Ceiling preservation 50/50 stays in §8.5.
3. **Table 1 caption trimmed** from 12 to 9 rendered lines; the fold sentence
   moved to the §8.4 body; the single-parser-policy note moved to §8.3; all
   caption-pinned facts (1.28e-5 exact occupancy; 3,835,200 trials;
   bias-corrected f_C; †14,700 pairs) remain. `test_contract_roles.py` updated.
4. **§4.2 Typed Mutability** guarded with `\Needspace{11\baselineskip}`.
5. **§2 Related Work** states the C2PA/registry/signed-payload contrast inline
   (no in-text recovery) and points to supplementary Table 39; duplicate
   sentence removed.
6. **§8.4 coverage curve in the body**: exact over all 256 entity-vocabulary
   subsets — cat4 flat 0.918; core6 0.000/0.370/0.740 at coverage 0/0.5/1;
   full9 0.000/0.098/0.455 (existing `holdout_generalization.md`, no new run).
7. **§8.7 claim limited to edit rejection**: typed rejects 0.998 of
   re-translated edits; seven similarity baselines accept 0.82–1.00;
   paraphrase-tuned SimHash rejects 0.005; official SemStamp not run and
   official KGW 0.060 clean bar missed (unchanged).
8. **ARR resubmission template factual fill:** summary of verified changes with
   locations, verified 2026-12-31 revision state, honest answers, repo-checkable
   checklist items filled; all prior-review text / previous-cycle / portal
   identifiers remain **[AUTHOR TO FILL]** and are listed in section 5 of that
   file. Nothing was invented.
9. **Reference audit (commit 67dec1c)** carried: 49 entries, 0 mismatches.

**Verification after the R3→R4 pass (2026-12-31):**

- `python3 paper/make_acl_source.py --check` → OK.
- `python3 -m pytest -q` in `code/` → 345 passed, 3 skipped, 4 subtests passed.
- `python3 code/scripts/audit_datasets.py --check` → OK (61 manifest files; 2
  returned human TPH-001–050 sheets; blind-packet 0 filled; AI-assisted C 50,
  not human).
- `python3 human_eval_packet/build_blind_packet.py --check` → byte-identical.
- `python3 paper/tools/check_refs.py` → 49 entries, 0 mismatches.
- Rebuilt with Tectonic 0.15.0: `paper/main.pdf` 45 pages, 405,137 bytes,
  SHA-256 `c24e97f74407ee9b73297f96ffdd8ae6e5f25d3200c7241af3f38828fc2c2382`;
  `paper/appendix_moved/appendix_moved.pdf` 52 pages, 391,893 bytes, SHA-256
  `e68b321304ea94bac7d9e025b8938be77fd38c14f517c0e9c3c268a94f343ec6`.
- Gates (PyMuPDF replication; pdflatex/poppler absent): A4; fonts embedded,
  Times body; empty Title/Author metadata; abstract 167 rendered words;
  Conclusion ends p.8; *Limitations* heading is the first line of p.9; 0 `??`;
  0 Overfull/undefined/lineno warnings; anonymous; ink audit 0 pages outside
  the text block.
