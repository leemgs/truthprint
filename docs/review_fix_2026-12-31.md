# Truthprint — ACL 2027 mock-review round 4: fix / verification checklist (2026-12-31)

<!-- at-a-glance -->
> **What this page gives you:** the ACL 2027 mock-review round-4 checklist (2026-12-31) — every desk-reject item, weakness, question and suggestion with its status, the rebuilt artifacts, and the recommendation to replace the portal PDF.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Scope | text, documentation and build-hygiene fixes only — no new experiment or data | header |
| Title / Abstract | ✅ unchanged (byte-for-byte on page 1) | header |
| Desk-reject items (§1) | 9 → ✅ 6 verified · 🔧 1 fixed · ⏳ 2 portal-side (산출) | §1 |
| Weakness rows (§2) | 14 → ✅ 11 verified · 🔧 3 fixed (산출) | §2 |
| Suggestions (§4) | 9 → 🔧 4 fixed · ⏸️ 4 deferred · ✅ 1 verified (산출) | §4 |
| Tests | ✅ 343 passed · 3 skipped · 4 subtests passed | §5 |
| `check_refs.py` | ✅ 49 entries, 0 mismatches | §5 |
| `paper/main.pdf` | 94 pages · Tables 1–97 · Conclusion ends p.8 | Rebuilt artifacts, §5 |
| Recommendation | ✅ replace the OpenReview PDF | §7 |

```mermaid
xychart-beta
    title "Checklist rows by outcome (counts from sections 1, 2 and 4)"
    x-axis [ "verified", "fixed", "deferred", "portal-side" ]
    y-axis "Rows" 0 --> 20
    bar [18, 8, 4, 2]
```

*(산출: verified 6 + 11 + 1 = 18; fixed 1 + 3 + 4 = 8; deferred 4; portal-side 2 — counted from the status columns below.)*

**How each in-body edit was accepted or reverted** (as described in the §5 note on the 8-page boundary):

```mermaid
flowchart LR
    R["Mock review finding"] --> E["Edit main.tex<br/>mirror appendix_moved"]
    E --> G["Regenerate acl_main.tex"]
    G --> B["Tectonic rebuild"]
    B --> C{"Conclusion still ends p.8?"}
    C -- yes --> K["Keep: FIXED"]
    C -- no --> X["Revert: deferred"]
    K --> V["Verify: pytest, check_refs,<br/>anonymity, ink audit"]
```

> [!IMPORTANT]
> The mandatory fix (leftover meta-text "requested in Q2") only takes effect on the portal once the new `paper/main.pdf` is uploaded.

---

- **Submission**: OpenReview `#394`, *Truthprint: Contract-Collision Entropy Sets a Conditional
  Floor for Semantic Provenance Under Translation—A Closed-Domain Feasibility Study*
  (`leemgs/truthprint`).
- **Review addressed**: `reviews/acl-ijcai-2026-12-31/truthprint_acl2027_review.md`
  (mock review of commit `c5b1011c3b889ad89f4420e3eff9230a1b5fa2eb`, 94-page `paper/main.pdf`,
  SHA-256 `d66ceb81…3598`).
- **Scope discipline**: text, documentation and build-hygiene fixes only. No new
  experiment, no new measurement, **no fabricated data, no fake human labels, no invented
  citations**. Every statement added below restates a fact already committed in the
  repository (git history, committed result JSON/MD, or the manuscript's own tables).
- **Title and Abstract** (the OpenReview `#394` title/abstract) are **unchanged** — verified
  byte-for-byte on the rendered page 1 text.
- **Author-only document**: this file is a checklist for the authors; it is not part of the
  submission PDF.

## Rebuilt artifacts (Tectonic 0.15.0)

| Artifact | Pages | Bytes | SHA-256 |
|---|---:|---:|---|
| `paper/main.pdf` (unified A–Z, Tables 1–97) | 94 | 729,044 | `4161320d5c0d0cb74ea6bc5a74e93f43a8f7dc3c4f8462743dd28729b96a9a3b` |
| `paper/appendix_moved/appendix_moved.pdf` (standalone copy, kept in sync) | 52 | 391,888 | `3f58e0353abc3e03b57dba8c71bf7a4ea087a681aa3842d006445e2e886c6403` |

Previous: `paper/main.pdf` 94 pages, 728,126 bytes, SHA-256 `d66ceb81…3598`;
`appendix_moved.pdf` 52 pages, 391,969 bytes, SHA-256 `fda161d3…dc2b`.

## 1. Desk-reject checklist (review §2)

| Item | Review verdict | Status after this pass | Evidence |
|---|---|---|---|
| a) Body length ≤ 8 pages | compliant (Conclusion p.8, Limitations p.9) | **verified** | Conclusion ends at p.8 line 680 (`…majority rule.`); Limitations heading is the first line of p.9 (line 681). |
| b) Anonymity / metadata | compliant | **verified** | PDF `/Title`, `/Author`, `/Subject` empty; text and raw bytes: 0 hits for `leemgs`, `Hyeonjun`, `SKKU`, `Sungkyunkwan`, `g.skku`, `/home`, `/Users`, `ORCID`, `acknowledg`, `http`; 47 unique link URIs, all bibliographic identifiers. |
| c) Limitations present, no new method/analysis/result inside | compliant | **verified** | Limitations text untouched; no new number/table/figure added there. Body edits below only restate numbers already in §8/App. O/P. |
| d) Appendix double-column, full-width float exceptions | compliant | **verified (unchanged)** | Structure unchanged; full-width float pages remain as before (allowed ACLPUB exception). |
| e) Responsible NLP Research checklist | portal-side | **not changed (author to confirm in OpenReview)** | `paper/RESPONSIBLE_NLP_CHECKLIST.md` exists; portal entries not accessible from this environment. |
| f) Ethics + generative-AI disclosure | compliant | **verified (unchanged)** | `Ethical Considerations` and `Use of AI assistants` sections untouched. |
| g) No hallucinated references / numbers | no suspicion | **verified** | `paper/tools/check_refs.py`: 49 entries, 0 mismatches; every `\cite` key is defined; core numbers unchanged. |
| h) No leftover prior-review meta-text | **one finding: “requested in Q2” (App. Z p.60)** | **FIXED** | Removed from `paper/main.tex` and the mirrored `paper/appendix_moved/S6_lexical_audit.tex`; `acl_main.tex` regenerated. New sentence: “the exact independent-parser attribution is not measured here.” Source sweep: no standalone `Q1`–`Q5`, `reviewer`, `rebuttal`, or `response to review`; the only `Q2` tokens left are the math term `Q2^{-τ}` (union bound) and `RQ2`. |
| i) Sustainable Reviewing Policy / ORCID / DBLP | portal-side | **not changed (author to confirm in OpenReview)** | — |

## 2. Weaknesses W1–W5 (review §4.3) — wording/check status

All items below are **verified present in the submitted text** (no new experiment is
possible without new data/human labelling, and none was invented). One wording gap
(lexicon commit date in the body) and two clarity fixes (§8.4 Arabic boundary; Table 18
pooled caption) were **FIXED**.

| Weakness / review concern | Where the paper states it | Status |
|---|---|---|
| **W1** — 298/300 is a post-hoc selection-stability check on the same 50 documents, not independent generalization | Abstract; §1 (“The primary 298/300 result is a post-hoc selection-stability check on seen data…”); §8.4; Table 1 caption; §9; Limitations | **verified** (wording already explicit; unchanged) |
| **W1** — spine lexicon 99.6% vocabulary overlap; 0/800 unseen template; one synthetic template | §8 Setup; §8.2; §8.4; §9; Limitations; App. Z (Table 71 lexical-overlap audit) | **verified** |
| **W1** — lexicon/corpus/rule commit chronology (09-26 → 11-02 → 12-24) | Table 17 (git record: lexicon `eeb718d` 2026-09-26, corpus `e04537f` 2026-11-02, rule `96f11bc` 2026-12-24) and App. O text; **now also stated in §8.4 (p.7)**: “the lexicon (2026-09-26) predates the corpus (App. O)” next to “The corpus (2026-11-02) predates the rule (2026-12-24)” | **FIXED (body wording)** |
| **W1** — contract/threshold chosen after seeing the corpus | §8.4 (“contract, threshold (8/16) and rule were chosen after seeing this corpus”); App. O (“Neither was fixed before we saw this corpus”) | **verified** |
| **W2** — id-addressed vs id-free scope; id-addressed reduces to canonical-record matching + commitment | §1; §5 (“Where id-addressed applies”); §8.3; §8.6; Table 1 (separate id-addressed/id-free blocks); App. W; §9 | **verified** (title/abstract scope kept) |
| **W2** — no usable id-free point on open text (cat4 pair null 0.0505; Wikipedia 40/73,304; core6 Nmax=18) | Abstract; §8.3; §8.6; Table 1; Table 2; App. W/Z.12 | **verified** |
| **W3** — gold is declared specs / clean-extraction by the same model; clean TPR 1.0 is by construction | §8 Setup; §8.5; Limitations; App. Z | **verified** |
| **W3** — human study n=50, ceiling, weak agreement with automatic matching (r=0.116/0.085; QWK 0.290/0.179) | §8.5; App. Y; Limitations | **verified** (numbers unchanged; AI-assisted C labelled “not human”) |
| **W3** — LLM-reworded edits not human-checked; single extractor/single attack LLM | §8.3; §8.5; Limitations | **verified** |
| **W4** — hosted model snapshots / HF revisions not recorded | §8.1 model-to-role inset (“no snapshot ID or Hugging Face revision was recorded”); App. G.5 (Tables 10–12, recording-status table); App. Z.14 (0/49 JSONL caches carry a response-id/revision field); Limitations | **verified** (no snapshot/revision exists in the committed logs to record; `paper/results/cache_schema_audit.json` reports `files_with_revision_or_snapshot: 0`) |
| **W4** — lexicon-commit timing cannot be shown from the anonymised artifact | Limitations; App. Z | **verified** (kept explicit; Table 17 adds commit hashes/dates) |
| **W4** — “requested in Q2” leftover | App. Z p.60 | **FIXED** (see §1-h) |
| **W4** — README test count 269 vs 343 passed | `README.md` | **FIXED** (see §4) |
| **W5** — theory is definitional/conditional; (A1)–(A3) break on natural text; 0.0041 < f_C because 22.3% unread | §7 (scoping sentence), §7.2 (“What ‘floor’ means”, conditional bound and dependence), §8.4; App. W | **verified** (unchanged) |

## 3. Review §4.4 questions — status

The five author questions concern measurements that do not exist in the committed artifact
(independent neural parser on the 4,800 translations; human annotation of extractor output;
deployment null choice; fair keyed baseline; whether any null calibration restores natural-text
attribution). **No new measurement was fabricated.** The paper already answers them in
scoped form:

1. App. Z states the independent-parser attribution is **not measured** (now without the
   `Q2` artifact); the 96-record pilot and its inference are given.
2. §8.5 gives the human-vs-automatic agreement (r=0.116/0.085; QWK 0.290/0.179); “field
   accuracy 8.84/9” is explicitly labelled an LLM evaluation (A1), not human annotation.
3. §7.2 “What ‘floor’ means” distinguishes f_C (conditional on a complete record) from the
   measured unconditional rate; the 22.3% unread-field gap is in App. W.
4. §8.7 limits the comparative claim to edit rejection and keeps canonical equality as the
   direct comparator; App. W states the tag adds integrity, not semantic accuracy.
5. §8.6/App. W report the pre-registered Wikipedia failure and the envelope
   (cat4 Nmax=0; core6 Nmax=18) — deployment requires id-addressed verification or a
   calibrated document-level null. **Deferred (new research).**

## 4. Review §4.5 suggestions (comments, layout, typos)

| Suggestion | Status | Detail |
|---|---|---|
| **Required:** delete “requested in Q2”; sweep for other prior-round meta-text | **FIXED** | `paper/main.tex` (App. Z), mirrored `appendix_moved/S6_lexical_audit.tex`; `acl_main.tex` regenerated; sweep clean. |
| Compress Limitations (~1.8 pages) | **deferred (optional)** | No new results were added in Limitations; it is excluded from the 8-page limit. Keeping the explicit scope statements outweighs the cosmetic gain; no number/structure changed. |
| p.94 Table 97 alone with blank space | **deferred (cosmetic)** | Allowed full-width float exception; unchanged to avoid destabilising the validated A–Z pagination. |
| Clarify §8.4 “9/50 Arabic documents sit at 8/16 (one error: 0.90 → 0.72)” | **FIXED** | Now: “9/50 Arabic documents sit exactly at 8/16: one more error in all nine gives 0.90→0.72 (App. P).” (App. P already gave the full per-language boundary list.) |
| Table 18 caption: add pooled definition of full9 0.009 | **FIXED** | Caption now adds: “The pooled full9 false-accept rate quoted in Sec. 8.3 (0.009, n=4,800) is the rate over all eight edited fields (the eight rows, 600 edits each).” Checked against `paper/results/edited_tamper_eval.md` (full9 false accept 0.009 [0.007,0.013], n=4800). |
| Keep the realmt_b2 vs W4 run distinction visible | **verified** | §8 Setup “Run map: realmt_b2 primary; W4 a second draw from the same generator, not a new domain (Table 5)”; §8.4 W4 paragraph labels the W4 draw explicitly; Table 5 caption states the different run. Not duplicated inline in §8.3 to keep the p.8 boundary (see §5). |
| Bibliography: two uncited bib entries (`dabiriaghdam2025simmark`, `reimers2020multilingual`) | **deferred (optional)** | They are not printed in the ACL bibliography (47 cited keys, all defined). Removing them would invalidate the verified 49-entry audit record (`docs/reference_audit_2026-12-31.md`) and several count statements; left as-is for the author to decide. |
| README “269 passed” vs 343 passed | **FIXED** | `README.md`: `pytest -q` 343 passed, 3 skipped, 4 subtests passed; also synced `check_submission.py` 76→94 pages, rendered abstract 200→167 words, manifest file count 59/49→61 (two spots + one command comment), and stale table pointers (Table 54→71, 14→15, 53→69, 52→68). `paper/ACL_SUBMISSION.md`: `make refs` 42/48→40/49 and a new R4→R5 pass entry. |
| Define “floor” at first use (§1) | **deferred (abstract fixed)** | The Abstract must match OpenReview `#394` and is unchanged. An in-body §1 definition was drafted and built, but it pushed the Conclusion to p.9; it was reverted. §7.2 “What ‘floor’ means” remains the definition (already referenced from §8.4). |

## 5. Verification log (final artifacts)

| Check | Result |
|---|---|
| `cd code && python3 -m pytest -q` | **343 passed, 3 skipped, 4 subtests passed** |
| `python3 paper/make_acl_source.py --check` | **OK** (acl_main.tex in sync with main.tex) |
| `python3 paper/tools/check_refs.py` | **49 entries, 0 mismatches** |
| `python3 code/scripts/audit_datasets.py --check` | **OK: 61 manifest files verified**; hygiene clean; independent human responses = 100 (2 returned TPH-001..050 sheets); blind-packet filled cells = 0; AI-assisted C reference rows = 50 (NOT human) |
| `paper/main.pdf` structure | 94 pages; **Tables 1–97 all present**, max 97; 0 `??` |
| Body limit | **Conclusion ends p.8 (line 680)**; **Limitations starts at top of p.9 (line 681)** |
| LaTeX log (Tectonic) | **0 Overfull**, 0 undefined, 0 multiply-defined, 0 Float-too-large, 0 lineno warnings |
| PDF gates (PyMuPDF replication of `check_submission.py`, no poppler in env) | A4 595.28×841.89; `/Title` `/Author` `/Subject` empty; Times (NimbusRomNo9L) body; 0 Type 3; all fonts embedded; abstract 167 rendered words (unchanged); `??` 0 |
| Title / Abstract | **identical** rendered text to the previous commit's `main.pdf` (page 1 title and abstract byte-equal) |
| Ink audit (PyMuPDF raster replication of `tools/ink_audit.py`, 100 dpi) | **94 pages, 0 outside the text block** |
| `human_eval_packet/build_blind_packet.py --check` | OK (3 blind sheets byte-identical) |
| Anonymity scan | 0 hits (`leemgs`, `Hyeonjun`, `SKKU`, `Sungkyunkwan`, `g.skku`, `/home`, `/Users`, `ORCID`, `acknowledg`, `http`) |

Note on the 8-page boundary: the two wording fixes in §8.4 and the lexicon-date clause add
about 1.5 lines to the body. Two optional in-body additions (a §1 “floor” parenthetical and an
inline “primary run realmt_b2” tag in §8.3) were **tested and reverted** after the build
showed they pushed the Conclusion to p.9. The final build has Conclusion ending on p.8 and
Limitations at the top of p.9.

## 6. Files changed in this pass

- `paper/main.tex` — App. Z “requested in Q2” deletion; §8.4 lexicon-date clause;
  §8.4 Arabic-boundary clarification; Table 18 caption pooled definition.
- `paper/acl_main.tex` — regenerated (`make_acl_source.py`).
- `paper/appendix_moved/S6_lexical_audit.tex` — mirrored App. Z sentence (kept verbatim-synced
  with `main.tex`).
- `paper/main.pdf` — rebuilt (94 pages, 729,044 bytes, SHA-256 `4161320d…9a3b`).
- `paper/appendix_moved/appendix_moved.pdf` — rebuilt (52 pages, 391,888 bytes,
  SHA-256 `3f58e035…c6403`).
- `README.md` — verification counts and stale table/table-count pointers.
- `paper/ACL_SUBMISSION.md` — `make refs` count corrected; R4→R5 pass entry.
- `docs/review_fix_2026-12-31.md` — this checklist.

## 7. OpenReview `#394` recommendation

**Yes — replace the OpenReview PDF with the new `paper/main.pdf`.** The mandatory review
fix (`requested in Q2`, a leftover prior-round meta-text that ARR's checklist flags) is a
PDF-text change and only takes effect on the portal when the new PDF is uploaded. The title
and abstract text are unchanged, so the OpenReview record title/abstract do not need editing;
the portal-side items (Responsible NLP checklist, resubmission response form, reviewing-service
designation) remain for the authors.
