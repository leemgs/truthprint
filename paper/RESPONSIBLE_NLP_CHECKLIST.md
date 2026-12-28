# Responsible NLP Research Checklist (ARR / ACL 2027)

Draft answers for the submission portal. Transcribe into START/OpenReview at
submission time; wording may need to match the venue's current form. Section and
table references are to the anonymous ACL build (`acl_main.tex` / `acl_main.pdf`).

**State of the current build (2026-12-23, post-SBPA hardening).** `paper/acl_main.pdf` is **58 pages**:
the body ends on p.8 (Conclusion), *Limitations* starts on p.9, *Ethical
Considerations* and *Use of AI assistants* start on p.11; References and
appendices run to p.58 (Table 52 analytical power on p.57; Table 53 closed
checksums on p.58; Appendix Z lexical-overlap audit and Table 54 on p.45/p.58;
Appendix W deployment preconditions on p.42; Appendix Y independent
human-evaluation protocol on p.44–45). Public data: `DATA_CARD.md`,
`data/MANIFEST_SHA256.csv` (**43 dataset files, 94,876 rows, 24,228,963 bytes**),
`data/dataset_audit.json` (hygiene 0 errors), `code/scripts/audit_datasets.py
--check`, and `human_eval_packet/` (six archival blind files byte-identical to
Table 53; `checksums.sha256` 9 entries; `build_blind_packet.py --check`;
English companion `INSTRUCTIONS_1PAGE_EN.md`). Independent human responses:
**0** (the packet is blank and pre-registered; A1 is one LLM assistant, not a
human rater). No hosted provider snapshot ID or Hugging Face revision hash was
recorded for the committed outputs. Licence scope: `LICENSE.md` opens with a
*Component License Scope* notice (also `DATA_CARD.md` §7).

## A. For every submission

- **A1. Did you discuss the limitations of your work?** **Yes** — unnumbered
  *Limitations* section (after the Conclusion, p.9–10). It states the
  closed-domain, small-scale scope and the measured shared-vocabulary overlap
  (lexicon matches 1.000 of closed-domain sources on an open-class family vs
  0.063 open-class on open-domain text); imperfect multilingual parsing; the
  open-domain collapse of open lexemes (core6 paraphrase 0.042, full9 document
  attribution 0.062); low carrier capacity in constrained text; the fixed-lexicon
  adaptive-attack vulnerability and its open-vocabulary defense; that the
  end-to-end FPR is a closed-domain template null over 3,835,200 semantic +
  3,819,470 tag trials (7,654,670) and the corrected fallback statistic
  `z_corr` is calibrated only on parsed template carrier observations
  (voice/time-position), not on natural carrier-bearing text; that the
  shared-vocabulary overlap is audited (Table 54: 1.000 sources / 0.996 NLLB /
  0.000 unseen template / 0.063 open-domain open-class) and the two failure
  causes are separated (unseen 0/800 a dictionary/pattern ceiling; open-domain
  core6 paraphrase 0.042 / full9 document 0.062 the LLM extractor's
  canonicalization limit on substituted lexemes; §8.4); that official
  KGW/SemStamp same-text implementations are not run (tokenizer-matched
  per-model null calibration; original encoder and region threshold; own
  re-implementations only, no superiority claim); that no hosted
  snapshot ID or Hugging Face revision was recorded (hosted outputs may drift);
  that independent human validation is limited to $n{=}50$ at ceiling from two non-author volunteers (κ 0.908, α 0.043) with a third annotator pending; and that comparative
  robustness and deployment readiness at wide coverage are not established
  (App. W, "Remaining assumptions").
- **A2. Did you discuss any potential risks of your work?** **Yes** — unnumbered
  *Ethical Considerations* section (p.11): misuse of a provenance detector
  (false accusation, censorship, automated discipline), dual-use of public
  carrier families and over-detailed payloads, and mitigations (treat a positive
  as evidence about a participating keyed generator only, calibrated error rates,
  appeal path, no personal identifiers in payloads). The pre-registered blind
  packet holds no personal data and no responses.
- **A3. Do the abstract and introduction summarize the paper's claims?**
  **Yes** — the abstract and §1, with an explicit claim–evidence boundary
  (Appendix Table, "Claim–Evidence Boundary") separating demonstrated,
  conditional, and hypothesized claims.
- **A4. Did you use AI assistants (e.g., ChatGPT, Copilot) in your research
  and/or writing?** **Yes** — AI assistants (Claude) were used to prepare the code
  and the manuscript, including drafting and editing prose. The paper's
  *Ethical Considerations* carries a dedicated "Use of AI assistants" paragraph
  (p.11) that separates (i) research use of LLMs (generators, extractors,
  attacker, neural parsers, blinded evaluator A1, with verification status) from
  (ii) writing/editing assistance. All claims, experiments, and numbers were
  verified by the authors against the committed artifact; the authors take full
  responsibility for the content. Transcribe this answer into the venue's exact
  form wording at submission time.

## B. Scientific artifacts

- **B1. Did you cite the creators of artifacts you used?** **Yes** — NLLB-200
  (translation); KGW (token watermark on GPT-2 and Qwen2.5-0.5B-Instruct
  generations); SynthID-Text (`transformers` implementation); SemStamp (our
  SemStamp-style re-implementation); MinHash/SimHash (robust hashing); the
  retrieval defense of Krishna et al. (2023); the encoders
  `paraphrase-multilingual-MiniLM-L12-v2` (Reimers & Gurevych 2020) and
  `potion-multilingual-128M`; and the instruction LLMs of the neural frontend
  (GPT-4o-mini, Llama-3.3-70B). All are in the bibliography or the appendix
  "Models, Data, and Licenses".
- **B2. Did you discuss the license / terms of use?** **Yes** — appendix
  "Models, Data, and Licenses" lists every model's license (NLLB-200
  CC-BY-NC-4.0; GPT-2 MIT; Qwen2.5-0.5B-Instruct, `transformers`, MiniLM
  encoder Apache-2.0; potion encoder MIT; GPT-4o-mini API terms; Llama 3.3
  Community License). **Component license scope** is now stated explicitly at
  the top of repository-root `LICENSE.md` ("Component License Scope") and in
  `DATA_CARD.md` §7: `code/` (the `truthprint` package, `code/scripts/`,
  `code/tests/`) and `tools/` are MIT (`code/LICENSE`, unchanged); original
  documentation, manuscript sources and project-authored benchmark/result data
  are Apache-2.0 (the license text in `LICENSE.md`); NLLB-200-derived
  translations are CC-BY-NC-4.0 and not relicensed here; hosted-LLM outputs
  remain subject to their providers' terms.
- **B3. Did you discuss whether your use was consistent with intended use?**
  **Yes** — same appendix: every use is research evaluation within these terms,
  and because of the NLLB license the measured pipeline is not a deployable
  commercial system. `DATA_CARD.md` §8 lists intended and discouraged/prohibited
  uses of the released data.
- **B4. Did you discuss steps for PII / offensive content?** **Yes** — the
  evaluation uses **synthetic template facts** and LLM-written open-domain
  benchmark text only: no personal data, no human subjects, no user content
  (stated in *Ethical Considerations*). Payloads are specified to exclude
  personal identifiers, prompts, and exact timestamps. The archival blind packet's
  response cells are empty (0 filled cells); the two returned human sheets contain
  no personal demographics or author identifiers.
- **B5. Did you provide documentation of the artifacts?** **Yes** — the
  repository ships the code, seeded scripts, cached extractions, the full raw
  real-MT run under `paper/results/realmt_b2/` (and the pre-fix run under
  `realmt_b2_legacy/`); `DATA_CARD.md` documents provenance, splits, schemas,
  counts, recorded model identifiers, lexical-overlap audit, licenses,
  intended/prohibited uses and a Deployment Preconditions Checklist;
  `data/MANIFEST_SHA256.csv` indexes all **59 dataset files** with row counts,
  byte sizes, SHA-256, columns, split and generator; `data/dataset_audit.json`
  records hygiene (0 JSONL parse errors, 0 NaN/Infinity tokens, 0 ragged CSV
  rows) and **0 independent human responses**; `code/scripts/audit_datasets.py
  --check` verifies the manifest offline. `human_eval_packet/` ships the six
  archival blind files byte-identical to Table 53 (`checksums.sha256`, 9
  entries; `build_blind_packet.py --check` rebuilds the three CSV sheets
  byte-for-byte) plus an English convenience rendering of the Korean
  instructions (`INSTRUCTIONS_1PAGE_EN.md`, not one of the six archival files).
  Hosted-model identifiers are model-id strings only — **no hosted provider
  snapshot ID or Hugging Face revision hash is stored** (`DATA_CARD.md` §6).
  The appendix gives the reproducibility/notation map and the "Evaluation
  Coverage" section.
- **B6. Did you report statistics about the data?** **Yes** — **43 committed
  dataset files, 94,876 rows, 24,228,963 bytes** (`data/MANIFEST_SHA256.csv`,
  `data/dataset_audit.json`): 50 source documents × 16 sentences = 800
  closed-domain items; 4,800 real NLLB translations across six conditions
  (ko/hi/zh/ar/de + round-trip); an edited-text tamper corpus (800 edited
  sources, 4,800 translations) and its LLM rewording (800 sentences, 2,400
  translations); same-text runs with four generators (Qwen2.5-0.5B/3B/7B,
  Mistral-7B; 2,400–3,200 generations and up to 16,000 translations per run);
  open-domain benchmark (12 specs, 120 sentences, 120 paraphrases, 480
  translations, 120 edits, 888 cached extractions); 50-sentence verification
  sheet and A1 LLM-assistant reference labels (50 rows, not human); archival blank
  TPH-001–TPH-050 packet plus two returned independent human sheets (50 rows × 2;
  1,100 scoring cells) and sealed key/A1 reference labels under
  `paper/results/human_validation_tph/`.
  The measured lexical-overlap audit is reported in `DATA_CARD.md` §5 and in the
  paper's Appendix Z / Table 54 and §8.4 failure-mode paragraph (closed
  sources 1.000 any-family / 6.53 of 8 families; pooled NLLB translations 0.996
  open-class any / 5.84; unseen-template stress 0.514 with open-class 0.000;
  open-domain pooled 0.774 any-family but open-class 0.063 and time 0.000).
  Paraphrase/adaptive corpora sizes and seeds are stated per experiment.

## C. Computational experiments

- **C1. Did you report the number of parameters and compute budget?**
  **Partly.** The translation model is NLLB-200-distilled-600M (~600M params);
  the neural-frontend extractors are named instruction LLMs (GPT-4o-mini,
  Llama-3.3-70B). The method's own cryptographic/coding core is parameter-free;
  end-to-end latency is explicitly stated as unmeasured (Appendix, Complexity).
  No model is trained. Measured on four CPU threads: rebuilding the 4,800 NLLB
  outputs ~30 min; the edited-text tamper corpus ~22 min; the same-text run
  ~1.5 h for 30 documents (55 min generation, 36 min translation) plus ~48 min
  to extend it to 50; the LLM-reworded tamper run ~20 min for 30 documents plus
  ~9 min to extend it to 50; scoring scripts minutes (appendix "Models, Data, and
  Licenses"). The original NLLB/KGW Kaggle GPU runs and the API neural-parser
  runs did not record wall-clock time; state that if the form asks.
- **C2. Did you report the experimental setup and hyperparameters?** **Yes** —
  KGW γ=0.25, δ=2.0; contracts core6/robust7/full9; τ=32-bit tags; matched 1%
  FPR calibration; seeds fixed (including blind-packet selection seed 20261220
  and row-shuffle seed 20261222); full protocol in Appendix (Extended Evaluation
  Protocol).
- **C3. Did you report descriptive statistics (e.g., CIs, multiple runs)?**
  **Yes** — Wilson 95% confidence intervals throughout; seeded determinism; the
  contract-collision false-positive floor is derived and matched to measured
  values.
- **C4. Did you use existing packages, and report versions/settings?**
  **Yes** — NLLB-200-distilled-600M, Qwen2.5-0.5B-Instruct, model2vec and
  sentence-transformers encoders, OpenAI-compatible API backends; the CPU
  rebuilds used `torch` 2.14.1 and `transformers` 5.20.2 (stated in the
  appendix).

## D. Human annotators / crowdsourcing

- **Two independent non-author human volunteers (not crowdsourced).** After
  submission, two independent non-author volunteers returned completed copies of
  the pre-registered blind packet TPH-001–TPH-050 (Annotators A and B; voluntary
  in-kind contributions; never given the sealed key). Both returned 50/50 rows
  (1,100 scoring cells; 550 each): semantic preservation 50/50 (raw 1.000,
  κ 1.000, α 1.000; ceiling), field-cell inter-annotator agreement 449/450
  (99.78%, κ 0.908; cell-level Krippendorff α 0.908, while the reported
  sentence-pooled α 0.0428 puts all nine fields into one of 50 units and
  reflects between-field heterogeneity, not low rater reliability), field-score
  QWK 0.898 (means 8.88/8.90), fluency QWK 0.9634; two disagreeing cells (TPH-002
  fluency, TPH-042 attribution) and notes on the same 7 rows. Original returns,
  key, A1 labels and the scoring script are released verbatim under
  `paper/results/human_validation_tph/`; the archival packet in
  `human_eval_packet/` remains blank (0 filled cells). A1 is one blinded LLM
  assistant, not a human rater. n = 50 at ceiling is a protocol check, not a
  powered study; a third independent annotator and natural-language variants
  remain future work.

## E. Notes for the author before submitting

1. A4 (AI-assistant disclosure) is answered Yes in this checklist and disclosed in
   the paper's *Ethical Considerations* ("Use of AI assistants", p.11); check the
   venue's exact wording and transcribe it.
2. B2/B3/C4 are answered in the appendix and `DATA_CARD.md` §7–§8; check the
   wording against the venue form.
3. C1: the CPU times are measured; the original Kaggle GPU and API runs were not
   timed, so answer "not recorded" for those if asked.
4. The *Limitations* section is present and unnumbered; the 8-page body excludes
   it, the references, and the appendices, per ACL policy. Current build: 58
   pages, Conclusion ends p.8, Limitations starts p.9.
5. Before submitting, re-run the data checks on the commit being submitted:
   `cd code && python3 scripts/audit_datasets.py --check`; `cd human_eval_packet
   && sha256sum -c checksums.sha256` (9/9 OK); `python3
   human_eval_packet/build_blind_packet.py --check` (3 CSV byte-identical);
   `cd code && pytest -q` (239 passed, 3 skipped). The six Table 53 digests are
   unchanged.
6. The portal checklist is a separate form field, not part of the PDF; copy from
   this draft.

## F. Response to the 2026-12-23 SBPA review (70/100 → hardening pass)

All four deductions were addressed by scoping text, tables and captions to the
evidence actually measured; no new experiment, no invented label and no new
number was added (the only new numbers are the already-committed offline audit
figures from `data/dataset_audit.json`, now printed in Table 54).

1. **Shared-vocabulary closed-domain templates (99.6% overlap).** §8.4 now has a
   *Failure modes and their cause* paragraph tied to Table 54 and the summary
   table caption; Appendix Z (p.45) and Table 54 (p.58) print the offline
   lexical-overlap audit (396 markers; 1.000 sources / 0.996 NLLB / 0.000 unseen
   template / 0.063 open-domain open-class any; families 6.53/5.84/0.51/1.43).
   The unseen-template 0/800 is attributed to dictionary/pattern scope (only
   closed-class negation 0.514 survives); the open-domain collapse (core6
   paraphrase 0.042, full9 document 0.062) to the independent LLM extractor's
   canonicalization limit on substituted open lexemes (all 115/120 paraphrase
   core6 failures; 87/87 after conditioning; 5 of 1,026 mismatches are
   abstentions). Abstract, introduction, contributions, §8 setup, §8.3, §8.4,
   conclusion and Limitations now say “typed contract re-extraction validated
   under shared-vocabulary closed-domain templates” wherever a generalization
   could be read; a claims-table row states the scope explicitly.
2. **Independent human labels (collected after submission, n = 50).** Abstract,
   §8.5 *Blinded verification and human returns*, conclusion, Limitations,
   Table claims part 1 (*Independent human validation*), Table claims part 2
   (FPR row) and Appendix Y *Status* use one consistent boundary: gold records
   are declared specs (not human annotations); A1 is one blinded LLM assistant
   (not human; κ ≤ 0.10 vs. automatic match); two independent non-author human
   volunteers returned the frozen TPH-001–050 packet after submission
   (preservation 50/50, field-cell inter-annotator agreement 449/450; κ 0.908,
   cell-level Krippendorff α 0.908, sentence-pooled α 0.043; two cell
   disagreements; notes on 7 rows; Appendix Y,
   Table 91); the archival pre-registered packet stays blank (0 filled cells,
   `audit_datasets.py --check`) and a third independent annotator remains future
   work.
3. **No official KGW/SemStamp same-text comparison.** §2 (related work), §8.5,
   App. protocol (*Not evaluated*), the captions of Table 32 (positioning), Table 34 (matched FPR) and Table 36 (token vs meaning digest), and Limitations now state the reason: official KGW needs
   tokenizer-matched per-model null calibration and official SemStamp the
   original encoder and region threshold; our arms are own re-implementations,
   so they support same-text statements within our implementation stack only,
   not superiority over the official systems.
4. **`z_corr` covers the parsed template carrier only.** Abstract, §7
   (Proposition 2 paragraph), §8.2 conclusion, Limitations *Calibration scope*,
   App. W (A/B/C and *Remaining assumptions*) and the claims tables all state
   the same scope: the 3,835,200 semantic + 3,819,470 tag trials
   (7,654,670) are a closed-domain template null, and `z_corr` is calibrated
   only on parsed template carrier observations (voice/time-position,
   96 carriers per 48-sentence document), not on natural carrier-bearing text.

**Build verification after the pass:** `make_acl_source.py --check` OK;
`check_submission.py`: 58 pages, A4, Times, 0 Type 3, metadata empty, abstract
199 words, body ends p.8, no `??`; 0 Overfull, 0 “Float too large”, 0
undefined references/citations; `aclpubcheck -p long` on a `[final]` build of
the same sources **All Clear** (review build reports only the expected
line-number margin category); `audit_datasets.py --check` OK (43 files,
independent human responses 0, blind-packet filled cells 0);
`sha256sum -c human_eval_packet/checksums.sha256` 9/9 OK;
`build_blind_packet.py --check` OK; `pytest -q` 239 passed, 3 skipped. The six
archival Table 53 digests and the packet files are unchanged (Table 54 is the
new audit table appended after Table 53).
