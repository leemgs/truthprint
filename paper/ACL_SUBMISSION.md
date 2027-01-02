# ACL/ARR submission source

> **Venue decision (2026-10-19, final): ACL 2027.** This anonymous ACL build is the
> submission. `paper/nature/` holds a Nature-format version kept only as an archive;
> do not submit it anywhere while the ACL submission is under review (ARR forbids
> concurrent submission).

`acl_main.tex` is the **anonymous ACL/ARR long-paper submission** (anonymous,
line- and page-numbered `[review]` mode). The manuscript body has a single
source of truth in `main.tex`; the ACL source is generated from it.

## Build

```bash
make acl        # make_acl_source.py + pdflatex + bibtex + pdflatex until acl_main.aux stops changing -> main.pdf
```

The compiled PDF is written to `paper/main.pdf` (the `acl` target moves the
freshly built `acl_main.pdf` to `main.pdf`; no `acl_main.pdf` is left behind).
The IEEEtran journal preview is kept separately as `paper/ieee_main.pdf`
(`make ieee`).

`make acl` repeats `pdflatex` until `acl_main.aux` stops changing (at most
`ACL_MAXPASS=8` passes after `bibtex`; the reference build uses the TeX Live
2026 pdfTeX 1.40.29 toolchain, where `lineno`'s LaTeX column hook writes the
column switch before the column's lines; an older TeX Live 2025 format leaves
the switch one column late and draws right-column numbers inside the text). `acl.sty` loads `lineno` with
`[switch,mathlines]`, so which margin a line number goes to (column 1 left,
column 2 right) is looked up in the lineno table that the previous pass wrote
to `acl_main.aux`. A fixed 3-pass build stops one pass early: lineno warns
"Line number reference failed, re-run to get it right" and draws the
truthprint right-column numbers inside the text column. `make check` fails on
that warning.

After editing `main.tex`, regenerate and verify synchronization:

```bash
python3 make_acl_source.py          # regenerate acl_main.tex
python3 make_acl_source.py --check  # fail if acl_main.tex is stale
```

Pre-submission audits (run after `make acl`):

```bash
make check      # sync, anonymity, LaTeX warnings, and format gates (tools/check_submission.py:
                #   A4, fonts embedded, empty PDF metadata, abstract <= 200 words, body <= 8 pages, no "??")
make audit      # make check + page-by-page ink audit (tools/ink_audit.py)
make refs       # every references.bib entry vs arXiv / Crossref / ACL Anthology (network)
```

`make refs` checks 40 of the 49 entries automatically (arXiv, Crossref, ACL
Anthology); the nine without an arXiv id, DOI or Anthology record --- the EU AI
Act on EUR-Lex, the SynthID-Text GitHub repository, the Google SynthID page,
the USENIX Security 2025 multi-bit ECC watermark, PASA (PMLR), Pratihar &
Mukhopadhyay (PMLR), and the two IETF RFCs (8032 Ed25519, 6962 Certificate
Transparency), plus the C2PA specification --- are checked by opening their URLs.

## Anonymized supplementary artifact

```bash
cd paper && make artifact   # -> dist/truthprint-anonymous-artifact.zip
```

`tools/make_anonymous_artifact.py` never touches the repository. It copies an
allow-list of tracked files (code, `paper/results/`, `data/`,
`human_eval_packet/`, `DATA_CARD.md`, the ACL source and style
files, the three GPU notebooks behind paper results, schemas and samples) into
a fresh tree, drops `code/CITATION.cff`, Korean working notes and the generic
hand-off notebooks, replaces repository URLs with `<ANONYMIZED-REPOSITORY-URL>`,
renders the B2 notebook's instructions in English, and writes an anonymous
README and paper Makefile. It refuses to write the zip if any identifying string
(owner handle, name, e-mail, affiliation, local paths, assistant names) or
Korean prose survives, and `--self-test` builds the paper and runs the test
suite inside the artifact. Upload the zip as OpenReview supplementary material.
`paper/nature/`, the IEEE source, `docs/`, `patent/`, `ppt/` and the review notes
are never included.

## Submission compliance (desk-reject checklist)

- **Format:** official `acl.sty`, `\documentclass[11pt]{article}`, `[review]`
  mode (anonymous + line numbers + page numbers for reviewers).
- **Fonts:** the generated preamble loads the standard ACL font set (`times`-compatible
  `mathptmx` for text *and* math, `fontenc` T1, `latexsym`, Latin Modern Typewriter
  for monospace). Without it the paper is typeset in Computer Modern and the
  official checker (`pip install aclpubcheck`) reports "Wrong font ... main font
  is CMR10". `make check` now fails on a non-Times body font or any Type 3 font,
  and the official checker's page-size, page-count and font checks pass.
- **Page limit:** the main body (Introduction through Conclusion) fits in
  **8 pages**; References, the unnumbered *Limitations* and *Ethical
  Considerations* sections, and all appendices follow and do not count toward
  the limit. Verify after any edit with the body-length probe
  (last body section must end on page 8 or earlier).
- **Citation style:** official ACL author-year citations via `acl.sty` +
  `acl_natbib.bst` from `references.bib` (the IEEE build keeps its numeric
  manual bibliography).
- **Widths:** every table, figure, equation and listing fits its column or the
  text block — 0 overfull boxes, no "Float too large" warnings (`make check`
  fails on either), and a page-by-page ink audit finds nothing outside the
  160 mm text block, below the 272 mm text bottom, or crossing the column
  gutter. The appendix claim–evidence map is split into Tables 12–13 so that
  no float is taller than a page.
- **Abstract:** a single paragraph within the template's 200-word guidance
  (197 words in the current 2027-01-02 iter7 Tectonic 0.15.0 rebuild, measured from the PDF; 194 before iter7; 186 before the iter5 abstract re-wording; 167 after the R3→R4 tightening; 190 after the R2→R3 first-sentence clarification; 181 after the earlier 12-30 readability rewrite; 195 before that; `make check` fails above 200, so re-measure after any edit); paste the same text into the OpenReview abstract field.
- **Mandatory sections:** *Limitations* (unnumbered) and *Ethical
  Considerations* (unnumbered) are present, after the Conclusion.
- **Anonymity:** author is "Anonymous ACL submission"; no identifying strings
  (`make acl` includes a grep guard); the compiled PDF carries no author
  metadata. The only GitHub URL is a cited third-party reference (SynthID).
- **Responsible NLP checklist:** draft answers in
  [`RESPONSIBLE_NLP_CHECKLIST.md`](RESPONSIBLE_NLP_CHECKLIST.md); transcribe
  into the portal at submission time.

## 2027-01-02 iteration 9 / R7 (tolerance–specificity duality, diversity condition, adversarial stress suite, likelihood-ratio verifier; Tectonic 0.15.0 rebuild)

- **Proposition 8 (tolerance–specificity duality)** and **Corollary 3 (no free
  tolerance)** in new **App. Z.16**: a $d$-tolerant Hamming-ball rule has exact
  null $F_d=\Pr[\mathrm{dist}_H(V,V')\le d]$ and channel utility
  $T_d=\Pr[\#\text{failures}\le d]$, both fixed by the same $(c_f,r_f)$;
  $F_0=f_{\mathcal C}\le F_d$ and $F_1\ge(1+k)f_{\mathcal C}$ under
  $c_f\le1/2$ (measured $8.05\times$ cat4, $10.70\times$ core6, $14.40\times$
  full9 on template gold). The identity reproduces the committed soft k-of-m
  frontier on all 30 cells (TPR diff $4.8\times10^{-7}$; FPR diff ≤ 0.0029).
- **Proposition 9 (repetition and the diversity condition):** distinct-value
  null attains $B_d(q_D)$ (0 iff $d<t$; $1.81\times10^{-9}$ at $d{=}8$,
  $1.28\times10^{-5}$ at $d{=}16$) and the sentence rule's null is at least
  $B_d(q_D)$; minimal diversity $d_{\min}(\alpha)=3,5,9,11$ at
  $10^{-3..-11}$; template gold core6 15.28 distinct/doc vs Wikipedia clean
  cat4 4.425.
- **Adversarial break-point suite** (`scripts/eval_adversarial_stress.py`):
  negation flip breaks core6 at $k{=}6$, cat4 at $k{=}9$; open-class OOV leaves
  cat4/closed5 unchanged; splice both-attributed 44.7% (cat4); relative
  truncation id-free null 11.6% at $k{=}2$ (safe from $k{=}5$); reversal drops
  position-addressed attribution to 0.000; distinct-rule oracle cost 139.3
  draws and modal stuffing 4/120 vs 0.238% random.
- **Likelihood-ratio counterfactual verifier on the same fields**
  (`scripts/eval_lr_baseline.py`): template core6 at 1% FPR 0.984 TPR / doc
  1.000 / 10/14,700 false pairs / 10.6% edit FA; at 0.5% FPR 0.8415 / 1.000 /
  0 / 0.47% (exact 0.740/0.960/0/0.23%). No usable LR point on Wikipedia; LR
  collapses on open-lexical contracts. Qualifies the soft-frontier claim:
  "no usable point" is specific to Hamming-ball tolerance.
- **Tests / gates:** `pytest -q` **404 passed, 3 skipped, 4 subtests** (+19);
  `verify_claims.py` **89/89** (78 → 89); `make_acl_source.py --check` OK;
  `check_refs.py` 59 entries, 0 mismatches; `check_submission.py` → 102 pages,
  A4, Times, metadata empty, abstract 197 words, body ends by page 8, no `??`.
- **Rebuilt PDFs (Tectonic 0.15.0, `SOURCE_DATE_EPOCH=1798803289`, `-r 8`;
  two builds byte-identical).** `paper/main.pdf`: 102 pages, 793,752 bytes,
  SHA-256 `2d7676e5d81fe4753c06d91491eecf56b0507944231e13e63da280d377e5f044`;
  Conclusion ends p.8 right column y = 719.1 pt (bottom 775.5; **56.4 pt slack**);
  Limitations p.9; App. Z.16 pp.81–83 (Prop. 8, Cor. 3, Prop. 9); Appendix Guide
  pp.14–16 (Tables G1–G2 pp.15–16); Tables 1–97 through p.102; 0 Overfull /
  undefined / `??` / anonymity leaks. `appendix_moved.pdf`: 59 pages, 442,296
  bytes, SHA-256 `676cdec3a4f03825bbf33c2758b9bf4c31538db1d3f402050220084a84466ad1`
  (S6 mirrored, proposition counter set to 7 before S6). No new numbered table;
  Limitations untouched; body text unchanged.

## 2027-01-02 iteration 7 (offline exhaustive search, null bound, cluster CI, claim audit; Tectonic 0.15.0 rebuild)

- **Exhaustive field-subset search (post hoc).** Widening the nested-selection
  lattice from the five named contracts to all 511 nonempty field subsets under the
  identical rule (App. Z.1) selects, 10/10 folds, the six-field contract
  {agent, polarity, quantity, time_dir, modality, attribution} (robust7 without the
  zero-bit predicate) at 6/16: f=1.73e-3, H2_deg 9.18 bits (plug-in 8.39), L_max
  0.740, held-out **300/300 = 1.000** (200/200 random partitions; LODO 300/300).
  With the predicate required, core6 at 6/16 gives **299/300 = 0.997**. Honest
  costs: sentence TPR 0.721, edit false accept 0.010 (core6 0.002), vocabulary
  holdout 0.000. The named restriction reproduces the committed 298/300.
- **Proposition 7 (distinct-contract bound)** in App. dependence; **Wikipedia
  document-cluster bootstrap** (core6 40/73,304: Wilson [4.01e-4, 7.43e-4] → cluster
  [1.36e-4, 1.08e-3]; distinct-value 0/73,304); **selective-disclosure frontier**
  (0 monotonicity violations in 18,660 subset pairs; best 4-field 7.61 bits).
- **Claim audit tool** `paper/tools/verify_claims.py` (`make verify`): **64/64**
  headline claims in the ACL source checked against committed JSONs.
- **Tests / gates.** `pytest -q` → **368 passed, 3 skipped, 4 subtests passed**
  (9 new); `make_acl_source.py --check` OK; `check_refs.py` 59 entries, 0
  mismatches; `verify_claims.py` 64/64; `check_submission.py` → 97 pages, A4,
  fonts embedded (Times, no Type 3), metadata empty, abstract **197 words**, body
  ends by page 8, no `??`.
- **Rebuilt PDFs (Tectonic 0.15.0, SOURCE_DATE_EPOCH=1798803289; two builds
  byte-identical).** `paper/main.pdf`: **97 pages**, **756,372 bytes**, SHA-256
  `5ef3dd3692c5877358b0159c07a3e7bd9a2a094b236f3d22fd497da76529bc2f`; Conclusion
  ends p.8 at y = 719.1 pt (text bottom 775.5 pt; **56.4 pt ≈ 4.2 lines slack**);
  `Limitations` top of p.9 (y = 72.7 pt). 0 Overfull / Float too large /
  undefined / lineno warning. `paper/appendix_moved/appendix_moved.pdf` rebuilt
  (54 pages, 403,857 bytes, SHA-256
  `560271c2b4ea6fae482da61cef84517eb00e3fd3e6040d5112be352e65b341c8`; S6 mirror
  synced). No new numbered table (Tables 1–97); Limitations untouched.

## 2027-01-01 8-page repair pass (review of `4f49fd6`; Tectonic 0.15.0 rebuild)

- **Body fits 8 pages in every engine with slack.** Tectonic 0.15.0 rebuild:
  Conclusion ends on p.8 with ~2.3 lines to spare and *Limitations* starts at
  the top of p.9; pdflatex (TeX Live 2026) rebuild: Conclusion ends p.8 with
  ~3.4 lines to spare, *Limitations* p.9. Body prose was tightened without
  changing any reported number, and the abstract was trimmed to 186 rendered
  words (≤200).
- **Wording fix.** Abstract "id-free specificity (0.988)" corrected to
  "id-free false-pair rate (0.988)" (0.988 is a false-pair rate; specificity
  is 0.012). §8.8 now states in one sentence that the id-addressed wrong-entry
  rate (0.0012, position-aligned record) and the id-free false-pair rate
  (0.988, best match over all records of the other document) use different
  null definitions.
- **Traceability restored after the earlier compression.** §8.7 restores the
  paraphrase-tuned SimHash survival CI ($0.990$–$1.000$) and the "edit
  rejection, not survival" conclusion; Table 1 caption restores the
  `Table~\ref{tab:blocknull}` exact-occupancy pointer; Table 2 caption
  restores "zero discordant pairs"; the body restores a compact
  **Model-to-role inset** (scriptsize paragraph with every recorded model
  identifier and its role; full table in App. G).
- **Test suite green.** 12 stale string assertions updated to the final paper
  text with their intent preserved (no test deleted or weakened):
  `cd code && python3 -m pytest -q` → **346 passed, 3 skipped, 4 subtests
  passed**; `truthprint selftest` PASS; `make_acl_source.py --check` OK;
  `paper/tools/check_refs.py` 59 entries, 0 mismatches.
- **Rebuilt PDF (Tectonic 0.15.0).** `paper/main.pdf`: **96 pages**,
  **743,672 bytes**, SHA-256
  `d8723da4ab794c7aaeeb45b7354c82428aca7ab3dcbbf5252ada39339ebf63c3`.
  Verified: 0 Overfull / Float-too-large / undefined / multiply-defined /
  lineno warnings; 0 `??`; PDF Title/Author metadata empty; Times
  (NimbusRomNo9L) body, all fonts embedded, no Type 3; anonymity grep 0
  (leemgs, Hyeonjun, Geunsik, SKKU, Sungkyunkwan, g.skku, Independent
  researcher, github.com, @gmail, Acknowledg); producer `xdvipdfmx (0.1)`.
  (`pdfinfo`/`pdftotext`/`pdftoppm` were unavailable in the repair
  environment, so the submission-gate conditions were checked equivalently on
  the rendered PDF with PyMuPDF.)

## 2027-01-01 iter4 pass (fold-assignment sensitivity of the nested estimate)

Scope discipline: one new **offline** sensitivity measurement from committed
files (no new data, no model call, no change to the rule or to any earlier
number); one appendix sentence; 4 new tests.

- **Question** (protocol fixed before running, `docs/loop_20270101_iter4_protocol.md`):
  the nested 10-fold split of Sec. 8.4 is one systematic assignment
  (documents k, k+10, ...). Does the 298/300 estimate depend on it?
- **Result** (`paper/results/holdout_generalization.json`, key
  `nested_doc_cv_split_sensitivity`; `scripts/eval_holdout_generalization.py`):
  the identical rule refitted on 200 random 10-fold partitions of the same
  50 documents (seed 20270101) gives held-out document attribution mean
  0.993633 (SD 0.000957, range 0.993333–0.996667 = 298–299 of 300); the
  cat4×9 + core6×1 selection pattern recurred in 200/200 partitions; a
  leave-one-document-out refit (50 folds) gives 298/300 with cat4 in 49/50
  folds; the reference systematic split reproduces `nested_doc_cv` exactly.
- **Paper edit**: App. Z.1 (`\paragraph{Nested-selection rule.}`) in
  `main.tex` and the mirrored `appendix_moved/S6_lexical_audit.tex`; body
  untouched (a body sentence was tried and reverted: it pushed 3–5 lines of
  the Conclusion onto p.9). No new table, no Limitations change.
- **Tests**: `code/tests/test_fold_assignment_sensitivity.py` (4 tests);
  `pytest -q` 350 passed, 3 skipped, 4 subtests passed; `make_acl_source.py
  --check` OK. (A CI job running `make_acl_source.py --check` was proposed
  but the GitHub App lacks `workflows` permission to edit `ci.yml`; the
  check stays in `make check`.)
- **Rebuilt PDF (Tectonic 0.15.0)**: `paper/main.pdf` 96 pages, 744,337
  bytes, SHA-256
  `6af1f33f0d8f88f220d1f12cf5f49697a5a8fbdf89f0c6b58b0758ec92646715`;
  0 Overfull / Float-too-large / undefined / lineno warnings; abstract 186
  words; body ends p.8; Limitations p.9; anonymity grep 0.
  `paper/appendix_moved/appendix_moved.pdf` 53 pages, SHA-256
  `851aa8f6e6acdfd0de2b2f8485d6df3eb9c74dc31a9d7c6308041dbd87f54fe1`.

## 2027-01-01 iter5 pass (clarity/narrative + symmetric cross-draw transfer)

Scope discipline: one new **offline** diagnostic from committed draws (no new
data, no model call, no new table) and wording-only clarity edits on pp. 1–8
that keep the 8-page rule; Limitations unchanged.

- **New diagnostic — symmetric cross-draw transfer**
  (`scripts/eval_cross_draw_transfer.py`;
  `paper/results/cross_draw_transfer.{json,md}`): the committed check applied
  the primary selection (cat4, 8/16) to the W4 draw (298/300 = 0.993). The
  reverse cell is now measured: the selection made on W4 (cat6, 7/16; L_max
  0.551 bits, H2 8.14 bits) applied unchanged to the primary draw attributes
  280/300 = 0.933 (rt 43/50, ko 47/50, hi 50/50, zh 41/50, ar 50/50, de
  49/50; cat6 sentence TPR 0.508–0.878 vs cat4 0.764–0.988). Each draw's
  selection attributes 300/300 on its own draw. Verification: max abs diff 0
  vs `holdout_generalization.json` (in-sample lattice cat6 @ 7/16 = 0.933333)
  and vs `w4_frozen_rule.json` (forward 298/300). Same generator, both draws
  predate the rule: a frozen-rule transfer check, not a new domain.
- **Paper edits (wording only, line-neutral so Conclusion still ends p.8):**
  - Abstract: the "why a typed predicate beats proximity detection" clause
    ("A typed predicate needs no radius and rejects 0.998 of single-field
    edits similarity baselines accept (0.82–1.00)") added; three ordinal
    markers and "in contract space" removed to keep the same line count;
    194 rendered words (<=200); every test-pinned phrase kept.
  - §5 (Eq. 2): the nonce `n` is defined at first use ("and `n` is a nonce").
  - Conclusion: one sentence on what transfers across draws ("What transfers
    is attribution of a closed-categorical contract, not the selected one
    (0.933–0.993 both ways; App. Z.1).").
  - App. Z.1 (`\paragraph{Symmetric cross-draw transfer.}`) + verbatim mirror
    `appendix_moved/S6_lexical_audit.tex`: the 2x2 table and per-condition
    counts; the other W4 paragraph now points to the symmetric cell.
  - No new table (Tables 1–97), no number outside the new result files, no
    Limitations change.
- **Tests**: `code/tests/test_cross_draw_transfer.py` (5 tests). `pytest -q`
  355 passed, 3 skipped, 4 subtests passed.
- **Rebuilt PDFs (Tectonic 0.15.0, SOURCE_DATE_EPOCH fixed):** `paper/main.pdf`
  96 pages, 746,012 bytes, SHA-256
  `956c3fb9652289a94fdcbb8725fdebb4e19895c86a7ac7be93d35c73890d3ab4`;
  abstract 194 words; Conclusion ends p.8 (2.2 pt slack); Limitations p.9;
  0 Overfull / Float-too-large / undefined; anonymity grep 0;
  `paper/appendix_moved/appendix_moved.pdf` 54 pages, 401,455 bytes, SHA-256
  `95ad0fe378cc152f5498db2c6817eb4c8f1b34c135e456af88df3e77122d25c5`.

## 2027-01-01 iter6 pass (repetition-robust distinct-contract document rule + 8-page fit)

Scope discipline: one new **offline** re-score of committed extractions (no new
data, no model call, no new numbered table) plus body trims that keep the
Conclusion on p.8 with real slack; Limitations unchanged.

- **New measurement — repetition-robust (distinct-contract) document rule**
  (`code/scripts/eval_distinct_value_rule.py`;
  `paper/results/distinct_value_rule.{json,md}`; 4 tests in
  `code/tests/test_distinct_value_rule.py`). Proposition 4 assumes independent
  query–ledger draws and the committed rule counts matching *sentences*;
  natural text repeats a contract value inside a document. Counting **distinct
  contract values** among the matching sentences (same thresholds; post hoc,
  exploratory, not pre-registered) gives:
  - Template (`realmt_b2`; 14,700 wrong-doc pairs): id-addressed attribution
    essentially unchanged (cat4 299/300 = 0.997 vs 300/300; core6 287/300 =
    0.957 vs 288/300; full9 129/300 in both), while cat4 id-free false pairs
    fall 9.9× from 742/14,700 (5.05%) to 75/14,700 (0.51%); N_max at a 1%
    family-wise budget is still 1 (10 at 5% point estimate, 8 at the Wilson
    upper), so no deployable id-free ledger point is created; cat6/core6/
    robust7/full9 stay 0/14,700.
  - Open-domain (`open_domain`; 792 wrong-doc pairs): identical to the
    sentence rule (0/792 for every contract; cat4 72/72, core6 24/72).
  - Wikipedia (`realdoc_2b`, 73,304 pairs): all 40 core6, 40 robust7 and 14
    full9 sentence-rule false pairs match at most 2 distinct contract values
    (1 value for 34/34/13 pairs, 2 for 6/6/1); the distinct-value rule removes
    all of them (0/73,304, Wilson upper 5.2e-5) at unchanged clean TPR
    (120/120) and unchanged translated TPR (0.000 for core6). cat4 false pairs
    fall 57,306 (78.2%) → 200 (0.27%) while translated cat4 TPR falls 0.673 →
    0.032. The pre-registered sentence-rule test still FAILS (unchanged); no
    contract meets translated TPR ≥ 0.5 with false-pair rate ≤ 0.01 on
    Wikipedia under either rule. Reading: the Wikipedia null failure has two
    separable causes — repetition for wide contracts, extraction (sentence
    TPR 0.032) as the binding limit; for cat4 the i.i.d. prediction is already
    ≈1 and repetition is not its only cause.
  - Verification: all standard-rule counts reproduce the committed files
    exactly (template cat4 742 and 300/300, core6 288/300; Wikipedia cat4
    57,306, cat6 48,733, core6 40, robust7 40, full9 14).
- **Paper edits.** §8.6 reports the repetition result in one sentence (App. W.1
  reference); App. W.1 adds a `\paragraph{Repetition-robust
  (distinct-contract) document rule.}` with the three-corpus numbers and the
  `B_d ≤ B_n` reading. No new table (Tables 1–97 unchanged). Body prose was
  tightened to make room and restore real 8-page slack: two heavy citation
  lists in the Introduction and Related Work were compressed (citations kept),
  a redundant "W4 draws again from the same generator" clause in §1, the
  X5 sentence in §8.5 and a few words in §5/§8.4/§8.8 were trimmed (X5 and
   all numbers remain in Apps. T.1/T.2); the Annotator C sentence stays in the
  body.
- **Tests / gates.** `cd code && python3 -m pytest -q` → **359 passed, 3
  skipped, 4 subtests passed**; `truthprint selftest` PASS; `make_acl_source.py
  --check` OK; `paper/tools/check_refs.py` 59 entries, 0 mismatches;
  `tools/check_submission.py` (PyMuPDF-backed shims) → 96 pages, A4, fonts
  embedded (Times, no Type 3), metadata empty, abstract **194 words**, body
  ends by page 8, no `??`.
- **Rebuilt PDFs (Tectonic 0.15.0, SOURCE_DATE_EPOCH=1798803289).**
  `paper/main.pdf`: **96 pages**, **748,658 bytes**, SHA-256
  `a8a45f21bfbc6ce9ef3c07677efc93b749e07fbe033e43a960b57c6e72eca3a9`;
  Conclusion ends p.8 at y = 711.7 pt (text bottom 775.5 pt; **63.8 pt ≈ 5.7
  lines slack**); `Limitations` is the first line of p.9 (y = 72.7 pt).
  Tectonic log: 0 Overfull / 0 Float too large / 0 undefined (only the
  pre-existing token-not-allowed and inputenc warnings). Anonymity grep
  (leemgs, Geunsik, SKKU, Sungkyunkwan, g.skku, Hyeonjun, @gmail, ORCID,
  Samsung) = 0; PDF Title/Author metadata empty.
  `paper/appendix_moved/appendix_moved.pdf` is unchanged (54 pages, 401,455
  bytes, SHA-256 `95ad0fe378cc152f5498db2c6817eb4c8f1b34c135e456af88df3e77122d25c5`;
  rebuilt byte-identical; its S6 mirror is verbatim the main.tex App. Z block).

## 2026-12-30 hardening pass (W1–W7 / F1 audit)

- **Abstract** rewritten as a three-part narrative (problem → method → three
  findings) that defines cat4/core6 inline; 181 rendered words. Only essential
  numbers are kept; all other tables and appendix figures are unchanged.
- **Table 1 caption** trimmed to the table-reading essentials; the CI and
  boundary details it used to carry live in §8.4 (and App. P).
- **§4.2 Typed Mutability** is kept unbroken by `\Needspace`; it now fits in one
  column on p.3.
- **Model-to-role inset** added in the main text (§8, p.6): every hosted/local
  model identifier → role → snapshot/run status, explicitly noting that no
  hosted snapshot ID or Hugging Face revision was recorded. Claude is listed as
  the blinded 50-sentence sheet annotator (id A1; not human).
- **W1** every 298/300 mention is scoped as a post-hoc selection-stability check
  on seen data; **W2** "meaning survival" is framed as closed-lexicon matching
  (99.6% overlap, 0/800 unseen templates); **W3** the id-addressed use case and
  what Truthprint adds over bare canonical-record comparison (cryptographic
  commitment, tamper-evident ledger integrity, non-repudiation) are stated in
  §5 and the conclusion is scoped; **W4** Proposition 4 is described as a
  conditional bound under A1 that breaks under natural repetition; **W5**
  baseline operating points (official SemStamp not run; official KGW 0.060
  clean template bar; no superiority claimed) are kept in the body; **W7**
  open-domain gold is declared specs (not human) and LLM-reworded edits are
  noted as not human-checked.
- **F1 cross-audit of `truthprint-opendomain-human-50.csv`**: the file
  corresponds to `paper/results/open_domain/human_verification_50_annotations.csv`
  (blinded sheet `human_verification_50.csv`, ODH-001--050), filled by one LLM
  assistant (Claude; handle normalized to A1). The paper, appendix, Use of AI,
  Limitations, READMEs and scorer now state explicitly that this is an LLM
  (Claude) evaluation and never human annotation; the genuine independent human
  returns (Annotators A/B for the frozen TPH-001--050 packet,
  `paper/results/human_validation_tph/`) remain separate and unchanged.
- **Limitations** tightened; appendix-only analyses (`App. Z.4`, `Table 40`) are
  referenced only as scope caveats, not as new findings; body-only numbers in
  Limitations were removed so every numeric token also appears in the body.

### Rebuilt PDFs (2026-12-30 hardening pass; superseded by the R2→R3 build below)

- `paper/main.pdf`: 45 pages, 406,345 bytes, SHA-256
  `5b55358784860d87f0a50ea073c938f1f8ded5eb98968e1d33269fab380e1e29`.
- `paper/appendix_moved/appendix_moved.pdf`: 52 pages, 392,101 bytes, SHA-256
  `aee2fb29beeeae6477cab1da48be6b48bd513b804a14ca58444a49cc9d7fe90d`.
- Body ends on p.8; Limitations starts at the top of p.9; abstract 181 rendered
  words; 0 `??`; no Overfull/undefined warnings.

## 2026-12-30 R2→R3 pass (mock-review round 2: sentence hardening and pointer cleanup)

Scope: sentence-level hardening that needs no new experiment and introduces no
number not already in the committed results. R2's remaining open items
(independent domain/corpus, corpus-independent extractor, official SemStamp /
KGW at matched FPR, human-validated open-domain gold) are **not** claimed
fixed and no text was fabricated to mask them.

- **Abstract first sentence clarified** (R2 §4.5): "in-text payloads fail under
  real translation (only 1 of 4,800 translations keeps a parseable carrier)";
  cat4/core6 stay defined inline; 190 rendered words (≤ 200 gate).
- **W6 residual — bare moved-appendix table pointers removed.** 13 references
  to tables that exist only in `appendix_moved.pdf` were dropped or converted
  where the inline takeaway is already in prose: Table 71 ×4 (Intro, §8.2 and
  Limitations removed; the §8 Setup now points to the App. Z section instead),
  Table 43 ×3, Table 41, Table 40, Table 54, Table 80, Table 91, Table 33.
  Two moved-table mentions remain by design: the Related Work sentence now
  carries the inline takeaway first ("registry-, anchor- and signed-payload
  schemes … carry or recover a signal from text, and C2PA credentials attest
  asset origin, whereas Truthprint re-authenticates a typed record out of band
  (Table 39, supplementary appendix)"), and "not the ≥8/16 rule of Table 43"
  is kept verbatim because a test pins that sentence.
- **§8.3** repeated closing sentence tightened: "id-addressed verification adds
  integrity, not semantic accuracy (App. W)".
- **Limitations** human-return detail trimmed to a scope caveat that points to
  §8.5 and App. Y (the κ/α/QWK details stay in §8.5 and App. Y; no number was
  removed from the 8-page body), addressing R2 §4.6.
- **F1 human-vs-A1 audit (re-checked):** every mention of
  `human_verification_50_annotations.csv` in the manuscript, the moved appendix
  copies, `RESPONSIBLE_NLP_CHECKLIST.md`, `README.md` and `DATA_CARD.md` states
  that it holds the Claude (LLM; id A1) labels and is never human annotation;
  the only human returns are the two non-author volunteers' TPH-001–050
  sheets (preservation 50/50; field-cell κ = 0.908) under
  `paper/results/human_validation_tph/`.
- **Title:** R2 §4.5 again suggests a shorter title; **not changed** because
  OpenReview #394 already uses the registered title.
- **ARR resubmission response table (R2 Desk h) — still open by design:**
  `ARR_RESUBMISSION_RESPONSE_TEMPLATE.md` remains an empty author-fill stub
  (13 `[AUTHOR TO FILL]` placeholders; no prior review text is stored in this
  repository and none is invented here). Filling it requires the human
  author's copy of the previous ARR cycle's official OpenReview reviews, and
  whether the portal requires a response table for this submission cannot be
  determined from the repository. This is the human author's action before
  resubmission (`[AUTHOR TO CONFIRM ON OPENREVIEW]`).

### Rebuilt PDFs (2026-12-30 R2→R3 pass)

- `paper/main.pdf`: 45 pages, 404,928 bytes, SHA-256
  `2ae487761582499257b059a0346e20ccce7eae6011e66b36dae11106537bac4e`.
- `paper/appendix_moved/appendix_moved.pdf`: unchanged by this pass (52 pages,
  392,101 bytes, SHA-256
  `aee2fb29beeeae6477cab1da48be6b48bd513b804a14ca58444a49cc9d7fe90d`).
- Conclusion ends p.8; Limitations starts at the top of p.9; abstract 190
  rendered words; 0 `??`; 0 Overfull / undefined warnings; ink audit 0 pages
  outside the text block; `make_acl_source.py --check` OK;
  `audit_datasets.py --check` OK (61 files); `pytest -q` 343 passed, 3 skipped.

## 2026-12-31 R3→R4 pass (mock-review round 3: title/claim calibration, coverage curve, edit-rejection axis, layout, ARR stub factual fill)

Scope: strict ethical hardening that needs **no new experiment and no invented
result**. Every number below already existed in the committed results; the
remaining empirical gaps (independent domain/corpus, corpus-independent
extractor, official SemStamp/KGW at matched FPR, human-validated open-domain
gold) are not claimed fixed.

- **Title + W4 conditional claim (R3 W4 and §4.5 length comment).** Title is now
  *Truthprint: Contract-Collision Entropy Sets a Conditional Floor for Semantic
  Provenance Under Translation—A Closed-Domain Feasibility Study* (was *Meaning
  Entropy, Not Tag Length, Bounds Authenticated Semantic Provenance Under
  Translation—A Closed-Domain Template Feasibility Study*). The claim is stated
  as a conditional floor (already proved conditionally under (A1)–(A2) in §7);
  the running header in the IEEE build was shortened to match. **Portal action:
  update the OpenReview #394 title and abstract fields to match the PDF.**
- **Abstract tightened (R3 W6 residual).** 167 rendered words (≤ 200 gate);
  keeps cat4/core6 defined inline and every required honesty qualifier
  (post-hoc selection-stability check on the same 50 documents; not independent
  generalization; pair null 0.0505; complete-record floor; unseen-template
  exact 0/800; 40/73,304; natural repetition breaks the majority rule; 449/450
  field cells κ = 0.908; official SemStamp not run). The ceiling preservation
  50/50 remains in §8.5.
- **§2 Related Work C2PA/registry/signed-payload contrast (R3 §4.5).** The
  contrast is now stated inline (no in-text recovery; the protected contract
  itself is the payload) and points to supplementary Table 39 for the family
  comparison; the duplicate C2PA sentence in the next paragraph was removed.
- **Table 1 caption trimmed (R3 §4.5: caption > 10 lines).** The caption was
  reduced from 12 to 9 rendered lines; the fold sentence moved to the body
  (§8.4, same counts: 9/10 folds, 269/270, remaining core6 fold 29/30 at 6/16,
  core6 a priori 6/16); the single-parser-policy note moved to §8.3. All
  caption-pinned facts stay in the caption (exact occupancy 1.28e-5; 3,835,200
  trials; bias-corrected f_C; †14,700 pairs). `test_contract_roles.py` updated
  accordingly.
- **§4.2 Typed Mutability layout (R3 §4.5).** `\Needspace` raised to 11
  baselineskip so the paragraph stays in one column in both pdfTeX and Tectonic.
- **§8.4 coverage curve surfaced in the body (R3 W2).** Exact over all 256
  entity-vocabulary subsets: cat4 flat at 0.918; core6 0.000/0.370/0.740 at
  coverage 0/0.5/1; full9 0.000/0.098/0.455 (source
  `paper/results/holdout_generalization.md`; also App. Z.1).
- **§8.7 comparative claim restricted to edit rejection (R3 W5).** Typed
  contract rejects 0.998 of re-translated single-field edits, seven similarity
  baselines accept 0.82–1.00, paraphrase-tuned SimHash rejects 0.005 (App. Z.1);
  official SemStamp not run, official KGW 0.060 clean bar missed, arms are
  re-implementations at other operating points, no superiority claimed
  (unchanged).
- **Limitations and body budget.** To keep Conclusion on p.8 with Limitations
  at the top of p.9 a `\Needspace{7\baselineskip}` guards the Limitations
  heading; prose was tightened only where redundant (no number removed from
  the body).
- **ARR resubmission template (R3 Desk h).** The repository-verifiable parts
  of `ARR_RESUBMISSION_RESPONSE_TEMPLATE.md` are now filled (summary of
  changes with locations, verified state of the 2026-12-31 revision, honest
  answers, repo-checkable checklist items). All prior-review text and
  previous-cycle/portal identifiers remain explicitly **[AUTHOR TO FILL]**
  (section 5 of that file lists the remaining author-only slots); no official
  reviewer quote is invented or paraphrased.
- **Also carried from 2026-12-31 commit 67dec1c.** All 49 references verified
  (`docs/reference_audit_2026-12-31.md`, 0 mismatches via `tools/check_refs.py`);
  metadata/DOI/pages fixed.

### Rebuilt PDFs (2026-12-31 R3→R4 pass, Tectonic 0.15.0)

- `paper/main.pdf`: 45 pages, 405,137 bytes, SHA-256
  `c24e97f74407ee9b73297f96ffdd8ae6e5f25d3200c7241af3f38828fc2c2382`.
- `paper/appendix_moved/appendix_moved.pdf`: 52 pages, 391,893 bytes, SHA-256
  `e68b321304ea94bac7d9e025b8938be77fd38c14f517c0e9c3c268a94f343ec6`
  (cover title updated).
- Conclusion ends p.8; Limitations starts at the top of p.9; abstract 167
  rendered words; 0 `??`; 0 Overfull / undefined / lineno warnings; ink audit 0
  pages outside the text block; `make_acl_source.py --check` OK;
  `audit_datasets.py --check` OK (61 files); `build_blind_packet.py --check` OK;
  `pytest -q` 343 passed, 3 skipped, 4 subtests passed; `check_refs.py` 49
  entries, 0 mismatches. `pdflatex`/poppler are not installed in the editing
  environment, so the PyMuPDF replication of `check_submission.py`/`ink_audit.py`
  was used; the mock-review pdfLaTeX build was 44 pages (Conclusion p.8,
  Limitations starts p.8 bottom) vs the committed Tectonic 45-page build
  (Conclusion p.8, Limitations p.9 top) — the one-page difference is
  Tectonic/XeTeX line breaking.

## 2026-12-31 appendix integration pass (all appendices in the single PDF, Tables 1–97)

- **All appendices integrated.** Apps. G, N, Q, T, U, Z (previously compiled only
  in `appendix_moved/appendix_moved.pdf`) are now printed directly in
  `paper/main.pdf` after References, in their original A–Z letter order, with
  continuous table numbers Tables 1–97. No appendix section, `\label` or table
  number is duplicated; the label bridge and counter resets are removed from
  `make_acl_source.py` (the guide is now the only inserted appendix front
  matter). Title and abstract are **unchanged** from the R3→R4 pass.
- **Table range updated from the old 92-table claim to Tables 1–97.** The p.13 “Table numbering and appendix
  guide” paragraph, the Appendix Guide (Tables G1–G2), the standalone
  `appendix_moved.tex` cover, `appendix_moved/README.md` and `manifest.json`
  now state the unified range; the wording that said Apps. G, N, Q, T, U, Z
  “appear only in the supplementary archive” is gone (the guide states all
  appendices are printed directly in this PDF, while code/data/reference
  artifacts remain in the anonymous supplementary software ZIP).
- **LaTeX float registers.** `\extrafloats{256}` added to the ACL preamble so
  the full appendix's 98 table floats compile without “Too many unprocessed
  floats”.
- **Rebuilt PDFs (Tectonic 0.15.0).**
  - `paper/main.pdf`: **94 pages**, **728,126 bytes**, SHA-256
    `d66ceb81318e683d50ee48fab838f762caba5c72300bf46794e5b3e57a233598`.
  - `paper/appendix_moved/appendix_moved.pdf`: **52 pages**, **391,969 bytes**,
    SHA-256
    `fda161d393d83e7c5ece6d8fe159ab86828b243a970d39ca832daa8fa02ddc2b`.
  - Verified: Conclusion ends p.8; Limitations starts at the top of p.9;
    tables 1–97 all present with max 97; 0 `??`; 0 Overfull / undefined /
    multiply-defined / Float-too-large / lineno warnings; PDF Title/Author
    metadata empty; Times (NimbusRomNo9L) body, all fonts embedded, no Type 3;
    abstract 167 words unchanged; title unchanged; `make_acl_source.py --check`
    OK; `pytest -q` 343 passed, 3 skipped, 4 subtests passed.

## 2026-12-31 R4→R5 pass (mock-review round 4: leftover-text hygiene, wording, docs counts)

- **Leftover meta-text removed.** `requested in Q2` (App. Z, `main.tex` and the
  mirrored `appendix_moved/S6_lexical_audit.tex`) is deleted: the sentence now
  reads “the exact independent-parser attribution is not measured here”.
  Source sweep: no other prior-round meta-text (standalone `Q1`–`Q5`,
  `reviewer`, `rebuttal`, `response to review`); the only `Q2` tokens left are
  the math term `Q2^{-τ}` and `RQ2`.
- **Lexicon corpus/rule dates made explicit in §8.4** (p.7): the sentence now
  states that the lexicon (2026-09-26) predates the corpus (2026-11-02), which
  predates the rule (2026-12-24) (App. O; Table 17).
- **Arabic boundary sentence clarified in §8.4** (p.7): “9/50 Arabic documents
  sit exactly at 8/16: one more error in all nine gives 0.90→0.72” (App. P).
- **Table 18 caption (p.32)**: adds the pooled definition of the full9
  false-accept rate quoted in §8.3 (0.009, n=4,800 = the eight edited-field
  rows, 600 edits each).
- **Docs counts synced** (`README.md`): pytest 269→343 passed (3 skipped,
  4 subtests), check_submission page count 76→94, rendered abstract 200→167
  words, manifest file count 59/49→61, table pointers 54→71, 14→15, 53→69,
  52→68; `ACL_SUBMISSION.md` `make refs` count 42/48→40/49.
- **Rebuilt PDFs (Tectonic 0.15.0).**
  - `paper/main.pdf`: **94 pages**, **729,044 bytes**, SHA-256
    `4161320d5c0d0cb74ea6bc5a74e93f43a8f7dc3c4f8462743dd28729b96a9a3b`.
  - `paper/appendix_moved/appendix_moved.pdf`: **52 pages**, **391,888 bytes**,
    SHA-256
    `3f58e0353abc3e03b57dba8c71bf7a4ea087a681aa3842d006445e2e886c6403`.
  - Verified: Conclusion ends p.8 (line 680); Limitations starts at the top of
    p.9; Tables 1–97 all present, max 97; 0 `??`; 0 Overfull / undefined /
    multiply-defined / Float-too-large / lineno warnings; PDF Title/Author
    metadata empty; Times (NimbusRomNo9L) body, no Type 3; abstract 167
    rendered words and title **unchanged**; `make_acl_source.py --check` OK;
    `pytest -q` 343 passed, 3 skipped, 4 subtests passed;
    `audit_datasets.py --check` OK (61 files); `check_refs.py` 49 entries,
    0 mismatches. Full checklist: `docs/review_fix_2026-12-31.md`.

## What moved to the appendix to meet the 8-page limit

Content was relocated (not deleted; recoverable in git): the reference
implementation and closed-domain round-trip/ablation, the experimental
methodology and research questions, falsifiable hypotheses, deployment
considerations, formal-analysis supporting detail, the carrier-capacity /
minimum-length analysis of the in-text channel, the encoding/detection
pseudocode and the IR JSON example, the worked example, and the
claim–evidence / positioning / extended result tables. The matched-FPR table moved
to the appendix (Table 22) and the body reports its numbers in prose, keeping
the open-domain table (Table 1). Appendix I, *Floor Refinements*, carries
Lemmas 1–3 and Corollary 1 with their checks. The 8-page body keeps
the core method (typed invariant contract and the ledger-based provenance it
authenticates), a one-paragraph summary of the in-text carrier path (its full
construction is in the appendix), the formal statements, and the headline
real-MT evidence (Stage-2 recovery, provenance authentication with edited-text
tampering, matched-FPR and same-text baselines, paraphrase/adaptive defense).

## Reproducibility

All Truthprint real-MT numbers reproduce in-repo with no GPU from the committed
raw run under `paper/results/realmt_b2/` via `scripts/eval_multilingual.py`,
`scripts/eval_provenance.py`, `scripts/eval_ledger_search.py` and
`scripts/eval_ledger_scale.py`; `scripts/eval_doc_rule.py` re-derives the
field-rate and majority-rule predictions of `paper/results/doc_rule_prediction.*`
from two committed result files without running a model; and
`scripts/eval_field_errors.py` re-derives the abstention/misread taxonomy of
`paper/results/field_error_taxonomy.*` from the committed raw run with the lexicon
only (no model, no new translation); `scripts/eval_semantic_fp.py` measures the
per-sentence contract-collision floor and the entropy crossover of
`paper/results/semantic_fp.*`, and `scripts/eval_scale_model.py` turns that floor
into the document-level predictions of `paper/results/scale_model.*` (false
attribution per pair at 4/8/16/32 sentences, the ledger size at which an expected
false attribution appears, and own attribution by length);
`scripts/eval_contract_ablation.py` re-scores the same raw run over the
leave-one-out and add-one contracts around core6 and reports the contract-width
ablation, field-error dependence and majority-boundary fragility of
`paper/results/contract_ablation.*`; `scripts/eval_floor_refine.py` derives, from
`semantic_fp.json`, `contract_ablation.json`, `provenance_realmt.json` and the
committed open-domain specs, the field-specificity bits, plug-in bias,
exact tag-length acceptance and majority-rule predictions of
`paper/results/floor_refine.*` (Lemmas 1–3 and Corollary 1 of Appendix I); `scripts/eval_frontier_analysis.py` derives, from the matched-FPR baselines, the committed open-domain extractions and `contract_ablation.json`, the survival/tamper plane, Wilson CI widths, open-domain failure dissection and contract frontier of `paper/results/frontier_analysis.*` (Appendix Q, Tables 13–15); `scripts/eval_paired_stats.py` recomputes, from the same committed run and open-domain cache, the paired exact McNemar tests, document-cluster bootstrap CIs, discordant odds ratios and Holm-adjusted p-values of `paper/results/paired_stats.*` (Appendix T, Table 31); the open-domain benchmark
(`paper/results/open_domain/`: 120 LLM-written sentences, attacks, and cached
extractions) is re-scored offline by
`scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain`
to reproduce the body open-domain table (`tab:opendomain`) and Appendix `app:opendomain`; the
edited-text tamper runs
(`paper/results/edited_tamper/`, `llm_edited_tamper/`) and the same-text run
(`paper/results/same_text/` for Qwen2.5-0.5B, `paper/results/same_text_qwen3b/` for the
Qwen2.5-3B GPU scale-up) are committed with their scoring scripts;
`scripts/eval_same_text_diagnosis.py` deterministically decomposes the same-text
gap (realization drift vs translation loss vs lexicon normalisation) and
`scripts/eval_open_domain_sensitivity.py` re-scores the committed open-domain
extractions (leave-one-field-out ablation, abstention/misread taxonomy, subset
vs. full-$120$ comparison, extractor agreement). The NLLB
corpus itself can be rebuilt on CPU (`scripts/make_realmt.py`, about 30 min).
Other evaluations ship seeded, cached scripts (see the artifact README). The KGW baseline
row is the W4 notebook run on a Kaggle GPU T4
(`handoff/Truthprint_W4_Baselines_Kaggle.ipynb`); its translations, provenance and 700 raw
detector scores are committed under `paper/results/w4_kaggle_gpu/` and re-score to
Table `tab:w4real` with `scripts/eval_baselines_real.py` (which also regenerates
`robustness.json`: threshold-free ROC-AUC/PR-AUC, TPR at 5% FPR, bootstrap of the
empirical threshold, joint bootstrap CI and exact paired McNemar tests). The W4 run
preceded seed pinning; the revised notebook fixes per-document seeds, saves the
generations and logs the git SHA and config hash. A seeded CPU re-run
(`scripts/eval_kgw_gpt2.py`, `paper/results/kgw_gpt2/`) reproduces the row. A
`transformers` SynthID-Text arm on the same GPT-2 protocol shows no mean g-value signal
above chance; MarkLLM SynthID/SIR were not run.

## Data card and dataset audit

`DATA_CARD.md` documents every committed dataset (provenance, schemas, counts,
licences, recorded model identifiers, lexical-overlap audit, intended and
prohibited uses, and a deployment preconditions checklist: nonce resolution,
replay registry, corpus-specific `f_C`, hosted snapshot pinning, human
adjudication); `data/MANIFEST_SHA256.csv` indexes all 61 dataset files (133,718
rows, 38,232,350 bytes; rows, bytes, SHA-256, columns, split, generator) and
`data/dataset_audit.json` records hygiene (0 JSONL parse errors, 0
NaN/Infinity tokens, 0 ragged CSV rows) and the human-response status: the
archival `human_eval_packet/` blind sheets stay blank (0 filled cells), two
independent non-author volunteers (Annotators A/B) returned the frozen
TPH-001–050 packet after submission (607/650 response cells filled each), and
Annotator C is an AI-assisted reference (not human). The lexical-overlap audit
is printed in the paper's Appendix Z / Table 71 (in this single PDF); the §8 Setup and §8.4 separate the
dictionary-scope unseen ceiling (0/800, Table 67) from the LLM open-lexeme
canonicalization limit (core6 paraphrase 0.042, full9 document 0.062), and all
generalization, human-label, official-baseline and `z_corr` claims are scoped to
what was measured (`main.pdf` in the current 2027-01-02 iter9/R7 Tectonic 0.15.0
build: 102 pages, 793,752 bytes, SHA-256
`2d7676e5d81fe4753c06d91491eecf56b0507944231e13e63da280d377e5f044`, abstract 197 words, body ends on p.8 with
the Conclusion (56.4 pt of slack in the Tectonic rebuild), *Limitations*
starts at the top of p.9 and ends before the bibliography on p.11; line
numbers in the outer margins; all appendices A–Z are printed directly in this
single PDF, with the Appendix Guide on pp.14–16 (Tables G1–G2 pp.15–16) and
continuous Tables 1–97 through p.102 (App. Z.16 pp.81–83);
`appendix_moved/appendix_moved.pdf` is a 59-page standalone
supplementary copy of Apps. G, N, Q, T, U, Z with the main-paper references
resolved). Tectonic/XeTeX line breaking differs slightly from the
earlier pdfTeX build, not the content. Rebuild and re-verify after any edit
(`cd paper && make acl && make check && make audit` with pdflatex; or Tectonic
0.15.0 on `acl_main.tex` and on `appendix_moved/appendix_moved.tex`).
Regenerate or verify with `python3 code/scripts/audit_datasets.py
--write|--check`.
The pre-registered blind packet in `human_eval_packet/` (six blind files,
`checksums.sha256`, `build_blind_packet.py`, and an English convenience
rendering of the Korean one-page instructions, `INSTRUCTIONS_1PAGE_EN.md`, that
is not one of the six archival files) rebuilds its three CSV sheets
byte-for-byte with `python3 human_eval_packet/build_blind_packet.py --check`;
its six SHA-256 digests are those of Table 69 of the ACL build. The
repository-root `LICENSE.md` opens with a Component License Scope notice (code
MIT; original docs/manuscript/data Apache-2.0; NLLB-derived text CC-BY-NC-4.0;
hosted-LLM outputs under provider terms).

## ARR resubmission / response-letter requirement

This repository contains earlier ACL/ARR review history and response notes
(`ACL_REVIEW_KO.md`, `ACL_REVIEW_2_KO.md` … `ACL_REVIEW_7_KO.md`,
`REVIEW_RESPONSE_KO.md`, `REVIEWER_ACCEPT_TODO.md`). ARR requires a
resubmission to be marked as such on OpenReview and to include the **response
to the previous cycle's reviews** (a point-by-point response table/letter with
the changes made and their locations). Before resubmitting:

- start from the author-fill stub
  [`ARR_RESUBMISSION_RESPONSE_TEMPLATE.md`](ARR_RESUBMISSION_RESPONSE_TEMPLATE.md):
  it is a checklist and empty response-table template only---every prior-review
  item is marked `[AUTHOR TO FILL]` and must be copied verbatim from the
  previous ARR cycle's OpenReview record (no prior review text is stored in
  this repository and none is invented there);
- build the response table from `REVIEW_RESPONSE_KO.md` / the latest review
  file and update its numbers to the current sources;
- check every item is answered with a concrete change or an explicit
  limitation (do not claim superiority over official SemStamp/KGW; the paper
  now states official SemStamp was not run and official KGW missed its clean
  template bar);
- upload the response as the ARR resubmission response field/document and mark
  the submission as a resubmission in the portal;
- keep the anonymized main PDF and supplementary appendix unchanged by the
  response letter (no author-identifying information in the response document
  itself unless the venue explicitly allows it).

**[AUTHOR TO CONFIRM ON OPENREVIEW]** The portal's exact resubmission fields,
deadlines and whether a separate response PDF is required.

## Camera-ready

Restore author metadata and acknowledgments only in the camera-ready
(`[final]` mode); do not add them to the anonymous submission.
