# ARR resubmission response letter — author-fill template

> **Status: template stub, created 2026-12-30.** This is a checklist and empty
> template for the **response to the previous ARR cycle's reviews**. No prior
> ARR review text is stored in this repository and **none is invented here**:
> every placeholder marked **[AUTHOR TO FILL]** must be copied by the author
> from the actual OpenReview record of the previous cycle. The internal notes
> kept in this repository (`ACL_REVIEW*_KO.md`, `REVIEW_RESPONSE_KO.md`,
> `REVIEWER_ACCEPT_TODO.md`) are working notes, not the official prior reviews;
> do not paste them as reviewer comments.

## 0. Portal checklist (resubmission)

- [ ] **[AUTHOR TO FILL]** Previous ARR cycle / venue / submission number,
      title, OpenReview forum URL, and submitting account.
- [ ] On OpenReview mark the new submission as a **resubmission** of that
      previous submission (exact portal field/label: **[AUTHOR TO FILL]**).
- [ ] **[AUTHOR TO FILL]** Copy each prior reviewer's comments **verbatim**
      from OpenReview (reviewer IDs, scores, confidence, soundness/excitement)
      into the table in section 2. Do not paraphrase or fabricate reviewer text.
- [ ] For each point give either (a) the concrete change and its exact location
      in the current manuscript/artifact, or (b) an explicit statement that it
      is not addressed and why (limitation acknowledged).
- [ ] Do not claim superiority over official SemStamp or official KGW; the
      current text states official SemStamp was not run and official KGW missed
      its clean template bar (see section 3).
- [ ] Keep the response document itself free of author-identifying information
      if the venue requires anonymity.
- [ ] **[AUTHOR TO CONFIRM ON OPENREVIEW]** Whether a separate response PDF,
      the OpenReview text field, or both are required, and the exact deadline.
      (The brief for this revision cites the ARR January 2027 deadline as
      2027-01-04 AoE; confirm on the portal.)

## 1. Summary of changes (author to complete)

**[AUTHOR TO FILL]** Two to four sentences stating what changed since the
previous submission, keyed to the point-by-point table below. List only changes
that are actually present in the submitted source and artifact.

## 2. Point-by-point response table (template)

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
wording in the second column unchanged.

## 3. Verified state of the current revision (2026-12-30)

The items below were checked directly in the repository on 2026-12-30. The
author may cite them in the response only for the commit that is actually
submitted.

- **Anonymous-artifact appendix numbers corrected (App. Z.11).** The appendix
  now reports the verified manifest: `data/MANIFEST_SHA256.csv` (SHA-256 prefix
  `e1952a7d3ac11850`) indexes **61 dataset/annotation files, 133,718 rows,
  38,232,350 bytes**; `DATA_CARD.md` has SHA-256 prefix `91f8977e14d21511`.
  Verified locally with `python3 code/scripts/audit_datasets.py --check`
  (`OK: 61 manifest files verified; hygiene clean; independent human
  responses = 100 (2 returned TPH-001..050 sheets); blind-packet filled
  cells = 0; AI-assisted C reference rows = 50 (NOT human)`).
- **W4 wording unified.** The W4 run is described everywhere as a **second draw
  from the same template generator, not a new domain**; the earlier
  "independent draw" label in the appendices (App. O `app:rule`; App. Z
  `app:holdout`/`app:recon`) was removed.
- **PDFs rebuilt** from the current anonymous sources with Tectonic 0.15.0:
  `paper/main.pdf` is **45 pages** (Conclusion ends on p.8; *Limitations*
  starts at the top of p.9 and runs to p.10; *Ethical Considerations* p.10–11;
  References p.11–13; Appendix Guide and kept appendices p.13–45) with a
  195-word abstract and no unresolved references; the supplementary
  `paper/appendix_moved/appendix_moved.pdf` is **52 pages** with `Sec. 8.7` /
  `Sec. 8.8` cross-references resolved (no stale `Sec. 8.6`).
  `python3 paper/make_acl_source.py --check` exits 0.
  (The earlier pdfTeX build was 44 pages with Limitations on p.8; the one-page
  difference is Tectonic/XeTeX line breaking, not added content.)
- **What is still NOT addressed — do not claim otherwise in the response:**
  no independent, lexicon-non-sharing corpus experiment; official SemStamp was
  not run; official KGW missed its clean template bar (0.060 TPR@1%; 0.980→0.020
  on Wikipedia only); our baselines are re-implementations at different
  operating points (no superiority claimed); human validation is n=50 at
  ceiling; hosted API snapshot IDs / Hugging Face revisions were not recorded.
  All of these remain stated in the paper's Limitations and §8.

## 4. Honest answers grounded in the current text (use only if asked)

- **298/300 is not independent generalization.** It is a post-hoc
  selection-stability check on the same 50 documents (corpus 2026-11-02, rule
  2026-12-24; Abstract, §1, §8.4, Table 1 caption; App. O, Z.1).
- **Extractor/gold circularity.** Hand-built six-language lexicon (396
  markers), 99.6% translation-vocabulary overlap, declared-spec gold,
  unseen-template exact 0/800 (§8 Setup; Table 71).
- **Id-free ceiling.** No tested id-free operating point for cat4; id-addressed
  verification reduces to canonical-record matching (Abstract, §1, §8.3).
- **Theory scope.** Propositions 1–5 and Lemma 3 are structural or definitional
  bounds, not deep theorems (§7).
- **Human study.** Two non-author volunteers, n=50 at ceiling, weak
  auto-human agreement (r=0.116/0.085), third annotator pending (Limitations;
  App. Y).
- **Natural-text failure.** The pre-registered Wikipedia stress test fails its
  zero-false criterion (core6 40/73,304) and natural repetition breaks the
  majority rule (cat4 stress 0.878 at s=2) (§8.6; App. Z.12).

**[AUTHOR TO FILL]** Add any response that depends on facts only the author
holds (previous cycle ID, exact prior reviewer wording, portal choices, and any
new results added after this stub was written).
