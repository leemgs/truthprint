# ARR resubmission response letter — author-fill template (updated 2026-12-31)

> **Status: author-fill template with the repository-verified parts filled in.**
> This file is the checklist and template for the **response to the previous
> ARR cycle's reviews**. No prior ARR review text is stored in this repository
> and **none is invented here**: every cell still marked **[AUTHOR TO FILL]**
> must be copied by the author from the actual OpenReview record of the
> previous cycle (and the portal-only items confirmed on OpenReview). The
> internal notes kept in this repository (`ACL_REVIEW*_KO.md`,
> `REVIEW_RESPONSE_KO.md`, `REVIEWER_ACCEPT_TODO.md`) are working notes, not
> the official prior reviews; do not paste them as reviewer comments.
>
> **What is filled here (2026-12-31 R3→R4 pass):** the verifiable, source-backed
> parts — the summary of changes in the current repository (section 1), the
> verified state of the current revision with commit/file locations (section 3),
> the honest answers grounded in the current text (section 4) and the
> repo-checkable portal checklist items (section 0). The remaining
> author-only slots are listed in section 5 (verbatim prior-review text,
> previous-cycle identifiers, portal choices). **Nothing here quotes, paraphrases
> or fabricates a prior official review.**
>
> **Section/citation locations below refer to the anonymous ACL build
> (`paper/acl_main.tex` → `paper/main.pdf`), not to the IEEE build.**

## 0. Portal checklist (resubmission)

Repository-checkable items (verified 2026-12-31):

- [x] Do not claim superiority over official SemStamp or official KGW; the
      current text (§8.7) states official SemStamp was not run and official
      KGW missed its clean template bar (0.060); our arms are
      re-implementations at other operating points (no superiority claimed).
- [x] Keep the response document free of author-identifying information
      (this file contains none; the anonymous PDF has "Anonymous ACL
      submission" and empty PDF metadata).
- [x] Point every answer to a concrete change and its exact location, or state
      explicitly that it is not addressed and why (section 3–4 below, plus
      section 1 locations).
- [x] Do not paste internal working notes as reviewer comments (no official
      review text exists in this repository).

Author-only items (confirm on OpenReview or copy from the previous cycle):

- [ ] **[AUTHOR TO FILL]** Previous ARR cycle / venue / submission number,
      title, OpenReview forum URL, and submitting account.
- [ ] **[AUTHOR TO FILL]** Exact portal field/label to mark the new submission
      as a **resubmission** of that previous submission.
- [ ] **[AUTHOR TO FILL]** Copy each prior reviewer's comments **verbatim**
      from OpenReview (reviewer IDs, scores, confidence, soundness/excitement)
      into the table in section 2. Do not paraphrase or fabricate reviewer text.
- [ ] **[AUTHOR TO FILL]** Whether a separate response PDF, the OpenReview
      text field, or both are required, and the exact deadline (confirm on the
      portal; the brief for this revision cites the ARR January 2027 deadline
      as 2027-01-04 AoE — verify).
- [ ] **[AUTHOR TO FILL]** Confirm the OpenReview title/abstract fields match
      the current PDF title (shortened on 2026-12-31, see section 1) and the
      current abstract (167 rendered words).

## 1. Summary of changes since the previous repository state (verified from commits)

Draft (adapt wording to the portal; every item below is present in the
committed source and was checked on 2026-12-31):

> Since the earlier repository state, the manuscript has been calibrated to the
> measured evidence without adding any new experiment: the headline 298/300 is
> stated as a post-hoc selection-stability check on the same 50 documents
> (not independent generalization); the title now reads *Truthprint:
> Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance
> Under Translation—A Closed-Domain Feasibility Study*; the abstract is 167
> rendered words; §8.4 reports the exact coverage curve over all 256
> entity-vocabulary subsets; §8.7 restricts the baseline comparison to edit
> rejection (official SemStamp not run; official KGW missed its clean template
> bar); §5 states what id-addressed verification adds over a stored-record
> comparison; the AI-annotator disclosure (Claude A1, Annotator C) and the two
> non-author human returns are separated; all 49 references were verified and
> metadata/DOIs corrected; and the Limitations/table layout was tightened. The
> remaining empirical gaps are acknowledged, not claimed fixed.

Verified change list with locations (all repo-verified; use only these):

1. **Claim calibration / title (commits 20ccb7e, 27e0489, 2026-12-31 pass).**
   Abstract, §1, §8.4 and Table 1: the nested 298/300 is a post-hoc
   selection-stability check on the same 50 documents, not independent
   generalization; core6 is post-hoc exploratory; the lexicon shares 99.6% of
   the translation vocabulary (1.000 sources) and matches 0/800 unseen
   templates; W4 is a second draw from the same generator, not a new domain;
   Proposition 4 (§7.2) is a conditional bound under (A1)–(A2); title now
   "Contract-Collision Entropy Sets a Conditional Floor …—A Closed-Domain
   Feasibility Study"; abstract 167 rendered words.
2. **Coverage curve (2026-12-31 pass, §8.4 "Vocabulary-held-out").** Exact
   over all 256 entity-vocabulary subsets: cat4 flat at 0.918; core6
   0.000/0.370/0.740 at coverage 0/0.5/1; full9 0.000/0.098/0.455.
3. **Id-addressed use case (20ccb7e, §5 "Where id-addressed applies").** The
   verifier holds the registered entry and the document id; over bare
   canonical-record field comparison this adds cryptographic commitment,
   tamper-evident ledger integrity and non-repudiation (semantic matches are
   the same, App. W); true source discovery has no usable id-free point.
4. **Baselines (20ccb7e, 2026-12-31 pass, §8.7).** Official SemStamp was not
   run (App. U.9); official KGW misses its 0.80 clean template bar (0.060)
   and collapses after translation (0.980→0.020); our KGW/SemStamp-style arms
   are re-implementations at different operating points and no superiority is
   claimed; comparative claim restricted to single-field edit rejection: typed
   contract rejects 0.998 of re-translated edits, seven similarity baselines
   accept 0.82–1.00, paraphrase-tuned SimHash rejects 0.005 (App. Z.1).
5. **Human validation and AI disclosure (20ccb7e, 098a44e, §8.5 and Ethical
   Considerations "Use of AI assistants").** The 50-sentence open-domain
   sheet (ODH-001–050) was scored by one blinded LLM assistant (Claude, id
   A1; LLM evaluation, never human annotation); a later Annotator C sheet is
   AI-assisted, not human; two independent non-author volunteers (A/B,
   unpaid in-kind) returned the frozen TPH-001–050 packet after submission
   with preservation 50/50 and field-cell inter-annotator agreement 449/450
   (κ = 0.908); gold remains declared specs; LLM-reworded edits are not
   human-checked; a model-to-role inset in §8 lists identifiers and marks
   that no provider snapshot ID or Hugging Face revision was recorded.
6. **Presentation and references (27e0489, 67dec1c, 2026-12-31 pass).**
   Abstract first sentence clarified; 13 bare moved-appendix table pointers
   removed; Limitations tightened; Table 1 caption shortened (12→9 rendered
   lines, body text retains the details); §4.2 Typed Mutability kept intact
   (Needspace); §2 states the C2PA/registry/signed-payload contrast inline
   (supplementary Table 39); all 49 references verified in
   `docs/reference_audit_2026-12-31.md` (commit 67dec1c; author/title/
   publisher/DOI/page fixes).

Not addressed — **do not claim otherwise in the response** (state as
limitations if asked):

- no independent domain/generator pre-frozen evaluation corpus;
- no extractor built independently of the corpus vocabulary;
- no official SemStamp run and no matched-FPR official baseline comparison;
- human validation is n=50 at ceiling, not a large human-annotated natural
  corpus;
- hosted API snapshot IDs / Hugging Face revision hashes were not recorded;
- the pre-registered Wikipedia null fails (core6 40/73,304) and natural
  repetition breaks the majority rule.

## 2. Point-by-point response table (template — prior text is author-only)

| # | Previous reviewer comment (verbatim from OpenReview) | Response | Change made and location |
|---|---|---|---|
| R1.1 | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL: Sec./Table/App./commit]** |
| R1.2 | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** |
| R2.1 | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** |
| R2.2 | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** |
| R3.1 | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** |
| R3.2 | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** |
| AC.1 | **[AUTHOR TO FILL: meta-review / area-chair point]** | **[AUTHOR TO FILL]** | **[AUTHOR TO FILL]** |

Add or remove rows to match the actual number of comments; keep the reviewer's
wording in the second column unchanged. For each row, the "change made and
location" cell can point to the verified change list in section 1 or to a
specific file/section (do not cite a commit that is not in the submitted
source).

## 3. Verified state of the current revision (2026-12-31, commit on `main` after 67dec1c)

The items below were checked directly in the repository on 2026-12-31. The
author may cite them in the response only for the commit that is actually
submitted (fill that commit SHA in section 5).

- **Anonymous PDFs rebuilt (Tectonic 0.15.0, same sources):**
  - `paper/main.pdf` — **45 pages**, **405,137 bytes**, SHA-256
    `c24e97f74407ee9b73297f96ffdd8ae6e5f25d3200c7241af3f38828fc2c2382`;
    abstract **167 rendered words**; **Conclusion ends on p.8**;
    ***Limitations* starts at the top of p.9** (p.9–10); *Ethical
    Considerations*/*Use of AI assistants* p.10–11; References p.11–13;
    Appendix Guide and kept appendices p.13–45; 0 `??`; 0 Overfull/undefined
    warnings; empty Title/Author metadata; anonymous header; Times
    (NimbusRomNo9L) body, all fonts embedded, no Type 3; ink audit: 0 pages
    outside the text block.
  - `paper/appendix_moved/appendix_moved.pdf` — **52 pages**, **391,893
    bytes**, SHA-256
    `e68b321304ea94bac7d9e025b8938be77fd38c14f517c0e9c3c268a94f343ec6`
    (cover title updated; `Sec. 8.7`/`Sec. 8.8` references resolve, no stale
    `Sec. 8.6`).
  - Page-count note: the mock-review pdfLaTeX (TeX Live 2023) build was 44
    pages with *Limitations* on p.8; the committed Tectonic 0.15.0 build is
    45 pages with *Limitations* at the top of p.9. The one-page difference is
    Tectonic/XeTeX line breaking, not added content. pdfLaTeX is not installed
    in the editing environment; the Tectonic build is the committed PDF.
- **Source sync and gates (2026-12-31):**
  `python3 paper/make_acl_source.py --check` → OK; `code` pytest suite →
  **343 passed, 3 skipped, 4 subtests passed**; `python3
  code/scripts/audit_datasets.py --check` → OK (61 manifest files verified;
  hygiene clean; independent human responses = 100 (2 returned TPH-001–050
  sheets); blind-packet filled cells = 0; AI-assisted C reference rows = 50
  (NOT human)); `python3 human_eval_packet/build_blind_packet.py --check` →
  byte-identical; `python3 paper/tools/check_refs.py` → **49 entries, 0
  mismatches** (online check).
- **Reference audit (commit 67dec1c, 2026-12-31):**
  `docs/reference_audit_2026-12-31.md` lists all 49 references with
  verification sources; author/title/publisher metadata fixed (e.g. SynthID
  authors, Ed25519 publisher RFC 8032/IRTF), verified DOIs/pages added.
- **Appendix Z.11 manifest numbers (verified):** `data/MANIFEST_SHA256.csv`
  (SHA-256 prefix `e1952a7d3ac11850`) indexes **61 dataset/annotation files,
  133,718 rows, 38,232,350 bytes**; `DATA_CARD.md` SHA-256 prefix
  `91f8977e14d21511`.
- **W4 wording unified:** everywhere a **second draw from the same template
  generator, not a new domain**.
- **Title change (2026-12-31 pass):** PDF title is now *Truthprint:
  Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance
  Under Translation—A Closed-Domain Feasibility Study* (previous: *Meaning
  Entropy, Not Tag Length, Bounds … A Closed-Domain Template Feasibility
  Study*). The author must update the OpenReview #394 title/abstract fields to
  match if the portal still carries the previous title.

## 4. Honest answers grounded in the current text (use only if asked)

- **298/300 is not independent generalization.** It is a post-hoc
  selection-stability check on the same 50 documents (corpus 2026-11-02, rule
  2026-12-24; Abstract, §1, §8.4, Table 1 caption; App. O, Z.1).
- **Extractor/gold circularity.** Hand-built six-language lexicon (396
  markers), 99.6% translation-vocabulary overlap (1.000 sources),
  declared-spec gold, unseen-template exact 0/800; exact coverage curve over
  the 256 entity-vocabulary subsets: cat4 flat 0.918, core6 0.000/0.370/0.740
  at coverage 0/0.5/1 (§8 Setup, §8.4; Table 71).
- **Id-free ceiling.** No tested id-free operating point for cat4 (pair null
  0.0505, single-parser policy); id-addressed verification reduces to
  canonical-record matching and adds commitment/ledger integrity/non-repudiation
  over a stored record (§5, §8.3; App. W).
- **Baselines.** Official SemStamp not run; official KGW misses its clean
  template bar (0.060; 0.980→0.020 on Wikipedia text only); arms are
  re-implementations at other operating points; no superiority claimed;
  comparison restricted to single-field edit rejection (typed rejects 0.998
  vs 0.82–1.00 accepted by seven similarity baselines; paraphrase-tuned
  SimHash rejects 0.005) (§8.7; App. U, Z.1).
- **Theory scope.** Propositions 1–5 and Lemma 3 are structural or
  definitional bounds, not deep theorems; Proposition 4 is a conditional bound
  under (A1)–(A2) (§7).
- **Human study.** Two non-author volunteers, n=50 at ceiling (preservation
  50/50, field-cell κ=0.908), weak auto-human agreement (r=0.116/0.085), a
  third annotator pending; A1 (Claude) is an LLM evaluation, not human;
  Annotator C is AI-assisted, not human (Limitations; §8.5; App. Y).
- **Natural-text failure.** Pre-registered Wikipedia stress test fails its
  zero-false criterion (core6 40/73,304) and natural repetition breaks the
  majority rule (cat4 stress 0.878 at s=2) (§8.6; App. Z.12).
- **Reproducibility gap.** Hosted API snapshot IDs and Hugging Face revision
  hashes were not recorded; all numbers are re-scored offline from committed
  cached files; re-querying a hosted API may differ (§8/AI disclosure, App. G).

## 5. Remaining author-only slots (everything still marked [AUTHOR TO FILL])

The repository cannot supply these; the human author must fill them from the
previous ARR cycle's official OpenReview record and the portal:

1. Previous cycle / venue / submission number / title / forum URL / account.
2. Portal field label for marking this as a resubmission.
3. Verbatim prior reviewer comments (and their scores/confidence) for every
   row of section 2; the meta-review / area-chair comments.
4. The exact response format requirement and deadline.
5. Portal confirmation that the OpenReview #394 title/abstract match the
   current PDF (title shortened 2026-12-31; abstract 167 words).
6. The exact commit SHA of the submitted source (the repository state on `main`
   after commit `67dec1c`; the 2026-12-31 R3→R4 pass commit is in `main`).
7. Any author-only fact not in the repository (for example, new results added
   after this template was written; none are claimed here).
