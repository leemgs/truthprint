<p align="center">
  <img src="assets/truthprint-logo.png" alt="Truthprint logo" width="900">
</p>

# Truthprint

> **Submission venue: ACL 2027** (final decision, 2026-10-19). The submission is the
> anonymous ACL build [`paper/main.pdf`](paper/main.pdf) (`make acl`). The Nature-format
> manuscript in [`paper/nature/`](paper/nature/) is an archive and must **not** be
> submitted in parallel (ARR forbids concurrent submission).

**Invariant-constrained semantic provenance watermarking for LLM-generated text.**

Truthprint carries a watermark in the *meaning* of text rather than in its
tokens. It locks the truth-conditional content of a passage (entities,
predicates, roles, polarity, quantities, time, attribution) into a typed
**invariant contract**, then encodes an **authenticated, error-corrected
payload** using only the realization freedom that does *not* change that
contract. Because the signal lives above the token surface, it is designed to
survive meaning-preserving transformations such as **paraphrasing and
translation** — where token-level watermarks degrade — while remaining
**machine-readable and unforgeable**.

[![ci](https://github.com/leemgs/truthprint/actions/workflows/ci.yml/badge.svg)](https://github.com/leemgs/truthprint/actions/workflows/ci.yml)
[![python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT-green.svg)](code/LICENSE)

> Shared in the spirit of *Hongik Ingan* ("benefit all humankind"): a reference
> implementation to help researchers reproduce, critique, and build on the idea.
> It is research-grade, not a turnkey production system.

---

## Why this matters

The EU AI Act (Regulation (EU) 2024/1689), Article 50, requires providers of
generative systems to mark synthetic outputs — **text included** — in a
*machine-readable* format that is *detectable* as AI-generated, effective
August 2026. A mark that is machine-readable yet trivially erased by
translation or paraphrasing does not meet that intent. Truthprint targets
exactly this gap: a durable, authenticated provenance mark.

## Repository layout

The mock reviews provide complementary ACL perspectives:
[`ACL_REVIEW_KO.md`](ACL_REVIEW_KO.md) focuses on empirical readiness,
[`ACL_REVIEW_2_KO.md`](ACL_REVIEW_2_KO.md) audits theoretical scope, security
games, nonce resolution, and novelty,
[`ACL_REVIEW_3_KO.md`](ACL_REVIEW_3_KO.md) re-judges the paper along the ARR
review-form axes (Soundness / Excitement / Reproducibility / Overall), reports a
reviewer reproduction of the artifact, and locates the honest track (main-track
with real experiments vs. Findings/workshop for the current design-and-core
contribution), and [`ACL_REVIEW_4_KO.md`](ACL_REVIEW_4_KO.md) simulates a full
review panel (3 reviewers + Area Chair) on the current paper and prioritizes the
remaining levers for an accept/publish outcome.

This repository bundles the reference implementation, the paper, and
supporting materials.

```
truthprint/
├── assets/            # project logo and shared images
├── code/              # reference implementation (Python, standard-library only) + tests
├── data/              # dataset manifest (SHA-256) and the reproducible dataset audit
├── docs/              # English-language explainer homepage (GitHub Pages ready)
├── handoff/           # data handoff kit: what to collect for the real end-to-end eval
├── human_eval_packet/ # pre-registered blind packet (TPH-001..050; archival blank; returns in paper/results/human_validation_tph/)
├── paper/             # IEEEtran LaTeX source, references, and compiled PDF
├── patent/            # patent presentation materials
├── ppt/               # project presentation slides
└── DATA_CARD.md       # datasheet-style card for every committed dataset
```

| Directory | Contents | Start here |
|---|---|---|
| [`code/`](code/) | The `truthprint` package, CLI, examples, tests, and CI. No runtime dependencies. | [`code/README.md`](code/README.md) |
| [`data/`](data/) | Machine-readable dataset manifest `MANIFEST_SHA256.csv` (61 files: rows, bytes, SHA-256, schema, split, generator) and `dataset_audit.json` (hygiene, human-response count, lexical-overlap audit, model inventory). | [`DATA_CARD.md`](DATA_CARD.md) |
| [`human_eval_packet/`](human_eval_packet/) | Pre-registered two-annotator blind packet `TPH-001`–`TPH-050` (archival blank sheets, 0 filled cells), its `checksums.sha256` and the deterministic `build_blind_packet.py`; the two returned independent human sheets are under `paper/results/human_validation_tph/`. | [`human_eval_packet/README.md`](human_eval_packet/README.md) |
| [`docs/`](docs/) | English-language explainer homepage — an English-language explainer of the research idea, built from the project slides. Enable GitHub Pages on `/docs` to publish it. | [`docs/index.html`](docs/index.html) |
| [`paper/`](paper/) | *Truthprint: Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance Under Translation—A Closed-Domain Feasibility Study* — LaTeX source (`main.tex`), `references.bib`, and ACL submission source (`acl_main.tex`). | [`paper/README.md`](paper/README.md) |
| [`handoff/`](handoff/) | Data handoff kit — example sample files, a field schema, and a validator describing exactly what real MT/paraphrase outputs and human annotations to collect for the real multilingual end-to-end evaluation. | [`handoff/README_KO.md`](handoff/README_KO.md) |
| [`patent/`](patent/) | Patent presentation deck. | — |
| [`ppt/`](ppt/) | Project presentation slides. | — |
| [`DATA_CARD.md`](DATA_CARD.md) | Data card for all committed datasets: provenance, schemas, counts, lexical-overlap audit, licences, model snapshots, intended/prohibited uses. | [`DATA_CARD.md`](DATA_CARD.md) |

---

## Getting started

The core is pure Python (≥ 3.9, standard library only). `pytest` is only needed
to run the test suite.

```bash
git clone https://github.com/leemgs/truthprint
cd truthprint/code
python -m pip install -e ".[dev]"     # editable install + pytest
```

### 60-second check

```bash
truthprint selftest              # runs both demos, prints PASS/FAIL
pytest -q                        # full test suite
python -m unittest discover -s tests -p test_cli.py # offline CLI tests
truthprint repro-table           # regenerate the erasure-cliff table
truthprint challenge             # field-level tamper vs. embedding ablation (C1–C3)
truthprint paraphrase            # paraphrase (RQ4) + adaptive-attack (RQ7) robustness
python scripts/eval_baselines.py # regenerate the baseline comparison (paper Tables V/VI)
python scripts/eval_challenge.py # regenerate the field-level challenge results
python scripts/eval_paraphrase.py # regenerate the paraphrase/adaptive-attack table
python scripts/eval_retrieval.py # regenerate the ledger retrieval(+NLI) baseline
python scripts/eval_neural_defense.py --use-cache # score the neural adaptive-defense from cache (no key)
python3 scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain # open-domain benchmark from committed cache (no key)
python3 scripts/eval_pvsa.py    # public verification: MAC-ledger equivalence, selective disclosure, forgery probes
python3 scripts/eval_tradeoff.py     # contract knapsack frontier and translation-channel MI (Figure 2)
python3 scripts/eval_normalization.py # extractor error decomposition across the four normalization levels
python3 scripts/audit_datasets.py --check    # verify the 61-file dataset manifest, hygiene, 2 returned human sheets and the blank archival packet
```

### Build the paper and run the submission checks

```bash
cd paper
make                         # = make acl: regenerates acl_main.tex and builds the anonymous ACL PDF at main.pdf
make acl                     # regenerates acl_main.tex and builds the anonymous ACL PDF (main.pdf)
make ieee                    # pdflatex twice (-jobname=ieee_main) -> ieee_main.pdf (IEEEtran build)
python3 make_acl_source.py --check          # fails if acl_main.tex is stale
python3 tools/check_submission.py main.pdf  # A4, fonts, empty metadata, abstract, body <= 8 pages, no '??'
python3 tools/ink_audit.py main.pdf     # page-by-page ink audit (0 outside the text block)
```

`make check` bundles `make_acl_source.py --check`, the anonymity grep, the
LaTeX-warning check and `tools/check_submission.py`; `make audit` adds
`tools/ink_audit.py`. On the committed ACL build the official `aclpubcheck -p
long` in review mode reports only the expected margin errors from line numbers
(0 other categories); on a `[final]` build of the same sources it reports **All
Clear**. The anonymized supplementary artifact is built with
`python3 tools/make_anonymous_artifact.py` (never modifies the repository).

**Latest verification:** `pytest -q` 404 passed, 3 skipped, 4 subtests passed (the same in the
built anonymized artifact); `truthprint
selftest` PASS; `make_acl_source.py --check` OK; `paper/tools/verify_claims.py` 89/89;
Tectonic 0.15.0 rebuild (2027-01-02 iter9/R7: tolerance–specificity duality and diversity
condition (Prop. 8–9, App. Z.16), adversarial break-point suite, likelihood-ratio
counterfactual verifier): 102 pages, A4, Times, 0 Type 3, metadata empty, abstract 197
words, Conclusion ends on page 8 with 56.4 pt to spare, Limitations starts
on page 9, no `??`, all fonts embedded; `ink_audit.py` 0
outside the text block; `aclpubcheck -p long`
on the review build reports only the expected line-number margin category, and
on a `[final]` build of the same sources **All Clear**; `audit_datasets.py
--check` verifies all 61 manifest files (100 reported human rows from A/B; C AI reference excluded);
`human_eval_packet/build_blind_packet.py --check` reproduces the three blind
CSV sheets byte-for-byte and `sha256sum -c human_eval_packet/checksums.sha256`
passes. The paper's Appendix Z / Table 71 prints the offline lexical-overlap
audit (1.000 sources / 0.996 NLLB / 0.000 unseen template / 0.063 open-domain
open-class overlap) and scopes all generalization, human-label, official-baseline
and `z_corr` claims to what was measured.

See [`code/README.md`](code/README.md) for the API, worked examples, and the
architecture diagrams; see [`paper/README.md`](paper/README.md) for the paper's
formal analysis and reproducibility notes.

---

## Datasets and the data card

Every committed dataset is documented in [`DATA_CARD.md`](DATA_CARD.md)
(provenance, splits, schemas, lexical-overlap audit, licences, model
snapshots, intended and prohibited uses) and indexed file by file in
[`data/MANIFEST_SHA256.csv`](data/MANIFEST_SHA256.csv) (61 files, row count,
bytes, SHA-256, columns, split, tier, generator). Both files and
`data/dataset_audit.json` are regenerated deterministically by
`code/scripts/audit_datasets.py` from committed files only.

| Corpus (`paper/results/…`) | Rows | Content |
|---|---:|---|
| `realmt_b2/` | 800 facts + 4,800 | Closed-domain synthetic templates (50 docs × 16) and real NLLB-200-distilled-600M translations (ko, hi, zh, ar, de, en round-trip) |
| `edited_tamper/` + `llm_edited_tamper/` | 800 + 4,800 + 800 + 2,400 | Single-field edited sources, their NLLB translations, LLM-reworded edits (Qwen2.5-0.5B) and ko/ar/de translations |
| `same_text/`, `same_text_qwen3b/`, `same_text_qwen7b/`, `same_text_mistral7b/` | 2,400–16,000 each | Same-text generator runs (0.5B/3B/7B Qwen2.5, Mistral-7B) with token-watermark arms and 5-language NLLB translations |
| `same_text_official_kgw/`, `same_text_official_kgw_delta4/` | 10,200 each | Official KGW (`jwkirchenbauer/lm-watermarking` @ `8292251`, gamma 0.25, selfhash) on the Qwen2.5-7B same-text protocol at delta=2.0 (pre-registered, R6 2A) and delta=4.0 (exploratory Addendum A): 1,600 generations, 8,000 translations, 600 official detector document scores each |
| `open_domain/` | 120 + 480 + 120 + 120 + 888 | Open-domain sentences (2 LLM writers), paraphrases, 4-language translations, edits, cached LLM extractions, ODH-050 verification sheet/key/A1 reference labels |
| `w4_kaggle_gpu/`, `kgw_gpt2/`, `neural_defense*`, `neural_parser_*` | 96–7,650 | Baseline generations/translations/scores and cached neural parser extractions |
| [`human_eval_packet/`](human_eval_packet/) | 50 × 3 sheets | Pre-registered blind packet `TPH-001`–`TPH-050`: 27 columns, archival response cells empty (0 filled cells; manifest dataset `human_eval_packet`) |
| [`paper/results/human_validation_tph/`](paper/results/human_validation_tph/) | 50 × 2 human returns + 50 AI-assisted reference rows | Human sheets A/B (100 rows, 1,100 scoring cells, originals preserved verbatim), sealed key, A1 LLM reference and separately labelled non-human C AI-assisted reference, scoring output and reproducer (`manifest dataset human_validation_tph`) |

**Data hygiene, measured** (`data/dataset_audit.json`): 0 JSONL parse
errors, 0 NaN/Infinity tokens, 0 ragged CSV rows, **100 annotated rows from two
independent non-author human volunteers** (TPH-001–TPH-050; 50 rows each,
1,100 scoring cells, original returns preserved verbatim). The archival blind
packet in `human_eval_packet/` remains blank (0 filled cells); the LLM-assistant
reference sheet `human_verification_50_annotations.csv` (id `A1`) and C
AI-assisted reference (50 rows, 49 preservation and 447 field-cell ratings
filled) are not human raters.

**Lexical overlap with the closed-domain lexicon, measured** (fraction of
sentences with ≥1 lexicon marker of any field family; full per-family table in
`DATA_CARD.md` §5): closed-domain English sources 1.000 and closed-domain NLLB
translations 1.000 (mean 6.53 and 5.84 of 8 families per sentence);
unseen-template stress wording **0.514** — only closed-class negation words,
all open-class families 0.000; open-domain 840 texts **0.774** any family but
only **0.063** on the open-class families (agent/patient/predicate) and 0.000
on time. The positive closed-domain numbers therefore depend on the shared
vocabulary, as the paper states.

```python
import json
def load_jsonl(path):
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
sources = load_jsonl("paper/results/realmt_b2/01_source_items.jsonl")      # 50 docs, 800 facts, 800 EN sentences
nllb = load_jsonl("paper/results/realmt_b2/02_transformations.jsonl")      # 4,800 outputs, 6 conditions
open_docs = load_jsonl("paper/results/open_domain/01_documents.jsonl")     # 120 open-domain sentences
extractions = load_jsonl("paper/results/open_domain/05_extractions.jsonl") # 888 cached LLM extractions
```

(More loader variants, including Hugging Face `datasets`, are in
`DATA_CARD.md` §10.) Verify the release with
`python3 code/scripts/audit_datasets.py --check`,
`python3 human_eval_packet/build_blind_packet.py --check` and
`(cd human_eval_packet && sha256sum -c checksums.sha256)`.

---

## Key properties

| Property | What it means |
|---|---|
| Semantic fidelity by construction | Watermarking never alters locked meaning; carriers with no valid realization become erasures |
| Unforgeability | Forging attribution reduces to forging the MAC (HMAC-SHA256) |
| Bounded false positives | Cryptographic FP rate ≤ 2⁻ᵗᵃᵘ (0 observed over 20k trials at τ=32); the meaning-digest's operative floor is the *contract-collision* probability (contract entropy), not 2⁻ᵗᵃᵘ |
| Translation-robust authentication | Meaning-digest re-verifies a keyed tag over the invariant contract; survives real NLLB MT where the surface parser reads 1/4,800 outputs |
| Public verifiability | Per-field salted Merkle commitments + one Ed25519 signature per document (`pvsa`, `ed25519_ref`); any public key verifies and fields can be selectively disclosed; semantic floor unchanged, tag term 2⁻¹²⁸ (Prop. 5) |
| Tamper rejection | A single-field change to a contract field breaks verification; similarity / robust-hash / store-and-retrieve baselines do not reject it (naming *which* field changed would need per-field tags or a stored record; not evaluated) |
| Honest adaptive-attack accounting | Closed-lexicon removal is reported and localized; an extended-coverage frontend defends it (ValidRemoval 1.000→0.000) without weakening tamper rejection |
| Erasure resilience | Full payload recovery to 42% carrier erasure, collapsing at the rate-½ cliff (≈50%) |
| No global carrier rule | Keyed map is bound to (key, invariant digest, nonce) |

## Evaluation highlights (measured, reproducible)

Two provenance mechanisms share the IR; we report them **honestly and separately**.
Every number below regenerates from a fixed seed (see `paper/results/`).

- **Surface realization-carrier — negative result under real MT.** The Stage‑1
  surface parser reads all 800 English source sentences but only **1/4,800** of
  their NLLB‑200 translations: translation
  rewrites the carriers. (`paper/results/realmt_surface_b2.md`)
- **Meaning-digest — survives real translation.** A keyed tag over the typed
  invariant contract, re‑verified after transformation by a Stage‑2 multilingual
  extractor. On **4,800 real NLLB translations across six languages** (the full
  run is committed in‑repo under `paper/results/realmt_b2/`, so every number
  below reproduces from the raw data with no GPU): the Stage‑2 extractor recovers
  the invariant fields at **0.407–1.000** over the 54 field×condition cells
  (Table 15: the four closed categorical fields — polarity, quantity, time,
  attribution — at **0.851–1.000**; modality and causation at **0.700–0.999**;
  the open entity/relational fields agent/patient/predicate at
  **0.407–1.000**, with patient 0.407 Arabic and 0.825 Hindi; field means over
  conditions 0.827–0.995), core6 document‑level attribution is **1.000 for German/Hindi**
  and **0.90–0.98** for the rest (Arabic weakest). Re‑translating **edited
  source text** (one field changed per sentence) through the same NLLB system,
  core6 falsely accepts **0.002** of in‑contract edits (n = 3,000) and accepts
  edits outside the contract by design (`paper/results/edited_tamper_eval.md`). When the edited sentence is first reworded by a small LLM, the false accept rises to
  **0.011** after translation (`paper/results/llm_edited_tamper_eval.md`). Two
  derived checks on the same released rates (`paper/results/doc_rule_prediction.md`,
  `code/scripts/eval_doc_rule.py`) show that the six core6 field rates multiply to
  the measured sentence TPR within **0.02**, and that the binomial majority rule
  reproduces the measured document attribution from the sentence rate alone
  (within **0.03** for core6, **0.05** for full9). A third derived analysis splits
  every field error into an **abstention** (coverage) or a **misread**
  (interpretation) from the same raw run: **79.5%** of the 1,248 core6 sentence
  failures are abstention-only, Arabic loses entities by abstaining (patient
  **0.593**) while German and Korean lose modality/causation by misreading
  (**0.240**/**0.260**), and the misread fields are the ones whose edits the full9
  contract fails to reject (`paper/results/field_error_taxonomy.md`,
  `code/scripts/eval_field_errors.py`). A fourth derived analysis turns the
  measured **contract-collision floor** (5.15e-3 per sentence for core6, i.e.
  1/192) into a document-level prediction: **1.1e-5** false attributions per
  document pair at 16 sentences against **5.1e-6** measured over the 3.0e7 pairs
  of the 100,050-document run, rising to **2.4e-3** for four-sentence documents,
  with the first expected false attribution at ~890 registered documents
  (`paper/results/scale_model.md`, `code/scripts/eval_scale_model.py`; the floor
  itself in `paper/results/semantic_fp.md`). A contract-width ablation on the same
  run (`paper/results/contract_ablation.md`, `code/scripts/eval_contract_ablation.py`)
  prices each field: dropping any of the five entropy-carrying core6 fields raises
  the floor 2.0–4.1× for at most 0.07 mean sentence TPR, while the single-valued
  predicate contributes 0 bits (removing it lifts mean TPR 0.740→0.844 at the same
  floor); each added closed field lowers the floor only 3.0–3.9×, and only the two
  entity fields reach the entropy crossover to the cryptographic 2⁻ᵗᵃᵘ regime.
  (`paper/results/provenance_realmt.md`, `paper/results/stage2_multilingual.md`,
  `paper/results/realmt_b2/`)
- **Paired significance tests and effect sizes.** On the same committed runs (`paper/results/paired_stats.md`, `code/scripts/eval_paired_stats.py`), 73 paired contrasts carry exact two-sided McNemar p-values, document-cluster bootstrap 95% CIs, discordant odds ratios, Cohen's h and Holm adjustment: the contract-width ordering is significant at the sentence level (core6 vs robust7 Δ = +0.104; core6 vs full9 +0.285; p < 10⁻¹⁵⁰) and the document level (pooled 0.96 vs 0.43; p < 10⁻⁴⁷), the closed-domain language gap is significant (HI vs AR +0.282, p = 2.1×10⁻³⁷), open-domain cat4 beats core6 under translation (+0.398, p = 6.4×10⁻⁵⁸) and paraphrase (+0.633), and widening core6 to full9 changes nothing on the 80 shared edits (p = 1.0). The body adds a tiered contract (robust cat4 category tier + specific open-lexeme entity tier) and a formal metric-ball limitation proposition (Appendix T, Table 31).
- **Public verification, contract frontier, and extractor decomposition (2026-12-21).** `truthprint/pvsa.py` generalizes the MAC ledger to **Publicly Verifiable Semantic Attestation**: per-field 128-bit-salted commitments in a Merkle tree, one Ed25519 signature per document (stdlib RFC 8032 reference in `ed25519_ref.py`, checked against the RFC 8032 test vectors), public-key verification and selective disclosure. On the committed 4,800 NLLB translations it reproduces the MAC ledger verdicts exactly (14,400/14,400 agree for own, tamper and false-positive tests across core6/robust7/full9; 9/9 forgery probes rejected; the 150-record hash-chained ledger detects tamper and reorder); revealing only cat4 from core6 records keeps document attribution 1.000 in all six languages while hiding agent and predicate. Proposition 5 proves the semantic floor is unchanged and the 2⁻ᵗᵃᵘ tag term becomes 2⁻¹²⁸ (`paper/results/pvsa.md`). The contract frontier is formalized as a 0–1 knapsack inside the one-bit majority budget: the field-independence model predicts measured sentence TPR with MAE 0.010 (closed) and 0.004–0.010 (open), and the robust open-domain optimum {patient, polarity, quantity, modality, attribution} reaches 13.58 bits (translated TPR 0.540, document attribution 0.708) against cat6's 9.67 bits (0.642, 0.896) (`paper/results/tradeoff.md`, Figure 2). Extractor error decomposition across four vocabulary-independent levels (frozen → surface → canonical → extended; `canonical.py`, `eval_normalization.py`) shows the surface and canonical levels fix 54 of the 1,248 frozen NLLB failures (6 + 48; 4,800 − 3,552 = 1,248 = 6 + 48 + 324 + 870), extended fixes 324 more (378 in total), and no level lowers any 3B/7B language; open-domain mismatches are 99.5% misreads and 62.8% of open-lexeme errors share a token (`paper/results/normalization.md`). PVSA operational-cost probes (`scripts/eval_pvsa_ops.py`, `paper/results/pvsa_ops.md`): a compact binary encoding of the 16-sentence core6 evidence cuts the JSON proof from 57.9 KB to 22.8 KB (2.54x), 8.5 KB with zlib-9 (6.78x), and a salt-only minimal full-disclosure proof needs 1.8 KB (32x) while verifying against the signed root (latency unchanged, ~3 ms/doc); one batch Ed25519 signature over 100 document roots replaces 100 signatures (40.1 KB -> 34.1 KB records, -15.0%); and all 100 splicing/cross-document sentence-mixing probes (cross-doc evidence, relabelling, sentence substitution, path-side flip, path swap, value swap, salt substitution, sentence swap, ledger replay) are rejected.
- **Real baseline comparison.** A **KGW** token watermark on GPT‑2 generations
  collapses under the same real NLLB translator (clean 1.00 → **0.00–0.26**
  translated on the W4 Kaggle GPU T4 run; 0.98 → 0.02–0.30 on the seeded CPU re-run),
  while meaning‑digest document attribution on the template corpus
  stays at **0.90–1.00** (sentence TPR 0.62–0.90; 0.66–1.00 / 0.54–0.96 on the W4
  run's own 50‑document corpus). Run‑to‑run stability is reported in
  `paper/results/w4_kaggle_gpu/robustness.json`: the 1% FPR threshold is the
  fourth‑largest of 350 nulls (bootstrap 95% interval 2.09–3.04), so the RT
  TPR@1%FPR is noisy (joint bootstrap CI 0.06–0.44; three protocol runs gave
  0.26, 0.30, 0.38), while threshold‑free metrics are stable (RT ROC‑AUC 0.836,
  PR‑AUC 0.854; TPR@5%FPR 0.460; direct translations KO–DE stay 0.020–0.180).
  The W4 notebook now pins per‑document seeds, saves the generations, and logs
  git SHA + config hash. The source texts differ, so this
  shows token‑signal removal rather than a controlled head‑to‑head. At a matched 1%
  FPR on the 800‑sentence NLLB corpus, a SemStamp‑style re‑implementation degrades
  cross‑lingually (0.02–0.30), SimHash survives only with a paraphrase‑tuned
  encoder, and only the typed digest also rejects single‑field tampers. On the
  same LLM text (Qwen2.5‑0.5B), KGW and SynthID‑Text fall to 0.00–0.14 after
  translation; Truthprint attributes 0.58–0.96 with its validation resampling but
  only 0.16–0.66 on a single sample (50 documents) (`paper/results/same_text_noresample.md`).
  Scaling the same protocol 6× to **Qwen2.5‑3B‑Instruct** (GPU T4; 50 documents,
  five languages ko/ar/de/zh/hi; `paper/results/same_text_qwen3b/`, notebook
  `handoff/Truthprint_SameText_Kaggle.ipynb`) validation accepts 1.000 of sentences
  (799/800 at draw 1), KGW/SynthID‑Text stay at chance after translation
  (TPR 0.000–0.060; AUC 0.458–0.613), and Truthprint attributes 0.880–1.000 of
  documents on both validated and single first samples (0/50 false attributions;
  sentence auth 0.588–0.875). The deterministic gap diagnosis
  (`paper/results/same_text_diagnosis.md`, now covering the 0.5B run in all five
  languages) shows the 0.5B single-sample loss is realization drift (first sample
  fails read-back on 313/800 sentences) plus frozen-lexicon normalisation gaps:
  a post-hoc canonical/extended probe raises 0.5B KO 0.548→0.731→0.940 and AR
  0.552→0.637→0.667 (DE 0.823→0.850→0.971; ZH/HI unchanged), and at 3B KO
  0.632→0.663→0.929, AR 0.588→0.626→0.686, DE 0.849→0.895→0.984; by a GPT‑2
  perplexity proxy the validated text is no less fluent than the unwatermarked
  first sample (87.3 vs 95.6; `paper/results/same_text_quality.md`).
  The >=7B fair-comparison run (`code/scripts/eval_same_text_7b.py`,
  `handoff/Truthprint_SameText7B_Kaggle.ipynb`) was executed on Kaggle GPU
  T4 x2 (`truthprint-sametext-7b`, batch, fp16, torch 2.11.0, transformers
  5.20.2; 1,353 s generation, 698 s translation, 92 s scoring) with
  `Qwen/Qwen2.5-7B-Instruct`, four arms (`none`, KGW, context-free Unigram,
  SynthID-Text), NLLB translation into ko/ar/de/zh/hi, and matched 1% and 5%
  FPR thresholds calibrated on the 50 unwatermarked null documents
  (`paper/results/same_text_qwen7b/`): validation accepts 1.000 of sentences
  (800/800 at draw 1); at a matched 1% FPR all three token watermarks stay at
  chance in every condition (clean TPR 0.000-0.040, translated 0.000-0.040;
  ROC-AUC 0.436-0.585; joint bootstrap CI upper bounds <= 0.14) and at 5% FPR
  TPR stays <= 0.080; Truthprint attributes 0.860-1.000 of translated
  documents (0/50 false attributions; sentence authentication 0.588-0.845).
  The same protocol was repeated with a second generator family,
  `mistralai/Mistral-7B-Instruct-v0.3` (Apache-2.0, ungated; Kaggle
  `truthprint-sametext-mistral-7b`; `paper/results/same_text_mistral7b/`):
  validation accepts 742/800 sentences within four draws (0.927); on clean
  text the three token watermarks are detectable at 1% FPR (KGW 0.620,
  Unigram 0.660, SynthID-Text 0.460; AUC 0.925-0.960), translation still
  collapses them (translated TPR@1% 0.000-0.120), and Truthprint attributes
  0.640-1.000 of translated documents (0/50 false attributions; sentence
  authentication 0.504-0.715). The calibration re-score now pools four
  generator runs (150-200 null documents) and the fixed canonicalizer is
  also evaluated on the held-out edited-tamper translations
  (`paper/results/edited_tamper/`, committed before the canonicalizer):
  57 of 1,224 frozen failures fixed (4.7%) and 377/1,224 (30.8%) in total.
- **Open-domain natural text with independent LLM extractors.** A 120-sentence benchmark over twelve news/technology/policy topics, written by two large generators (`openai/gpt-oss-120b` 117B, `meta-llama/llama-3.3-70b-instruct` 70B) from open-vocabulary specs, attacked by a separate LLM with free paraphrase, free translation (ko/zh/de/ar) and free single-field edits over all nine fields, and read by an independent instruction-LLM extractor (`gemini-3.1-flash-lite`; two further models on a six-sentence subset). Closed categorical fields authenticate translated sentences at 0.758 (document attribution 1.000); adding the open fields raises collision entropy from 6.86 to 17.71 (core6) and 27.41 bits (full9), lowering the contract-collision floor from 8.60e-3 to 4.66e-6 and 5.62e-9, and measured id-free false matches track it (817/85,680 for cat4, 202/85,680 for cat6, 0/85,680 for core6/full9). Free single-field edits are rejected at 0.938 (core6) / 0.950 (full9); exact open lexemes remain fragile under paraphrase and translation (core6 paraphrase TPR 0.042, translation 0.342–0.417). (`paper/results/open_domain.md`, `code/scripts/eval_open_domain.py`). A deterministic re-score of the committed extractions
  (`paper/results/open_domain_sensitivity.md`, `code/scripts/eval_open_domain_sensitivity.py`)
  prices each field (removing time direction or quantity raises the cat4 contract-collision
  floor 3–8.7×; removing agent/predicate from core6 leaves 28/15 of 85,680 false matches
  and drops translated sentence auth to 0.613/0.450), shows 28/120 clean sentences misread
  (0 abstentions) vs 306/480 translated sentences (305 with a misread), and shows the
  six-sentence subset is slightly easier (full9 0.833/0.000/0.500/0.000 vs
  0.608/0.017/0.217/0.050 on full120) while the three extractors agree on 0.963–0.972
  of shared fields. A deterministic stratified 50-sentence verification
  sheet is prepared for independent semantic-preservation, fluency, and
  field-accuracy annotation: `paper/results/open_domain/human_verification_50.csv`
  (blinded, 50 rows), `human_verification_50_key.csv` (key), scoring
  `code/scripts/score_open_domain_human.py`, and instructions
  `paper/results/open_domain/HUMAN_VERIFICATION_README.md`. One blinded
  annotator (an LLM assistant, Claude, whose returned identifier is normalized
  to `A1`) labeled all 50 rows (`human_verification_50_annotations.csv`) — an
  LLM evaluation, never human annotation —
  `human_verification_50_scores.json`/`.md`): semantic preservation 0.880
  [Wilson 0.762, 0.944], fluency 4.62/5 [4.46, 4.76], field accuracy 8.84/9
  (all nine correct 0.860 [0.738, 0.930]). Agreement with the automatic
  contract match is weak because that criterion compares extraction with the
  declared gold spec rather than the sentence (cat4 kappa 0.07, core6 0.07,
  full9 0.10). The frozen two-annotator blind packet over the same 50
  sentence–language pairs (`TPH-001`–`TPH-050`, row-shuffle seed 20261222) was
  returned after submission by two independent non-author volunteers
  (`paper/results/human_validation_tph/`): semantic preservation 50/50
  (ceiling; kappa undefined), field-cell inter-annotator agreement 449/450 (99.78%,
  kappa 0.908; cell-level Krippendorff alpha 0.908, while the sentence-pooled
  alpha 0.043 mixes nine fields), field-score QWK 0.898,
  fluency QWK 0.9634, one differing field-cell and one fluency rating, notes on the same 7 rows.
  The AI-assisted C reference reports 38/49 preservation and 432/447 positively rated field cells,
  and is never counted as human validation. A third independent human remains future work. The archival blank packet
  is **committed in [`human_eval_packet/`](human_eval_packet/)**: the six blind
  files with their `checksums.sha256` and a deterministic
  `build_blind_packet.py` that rebuilds the three CSV sheets byte-for-byte from
  the committed benchmark (SHA-256 = Table 69 of the ACL build), plus an English
  convenience rendering of the one-page instructions
  (`INSTRUCTIONS_1PAGE_EN.md`; not one of the six archival files); its schema/return-sheet validator and the analytical
  precision/power numbers quoted in the appendix human-protocol section
  (Appendix Y, Table 68 of the ACL build) are in
  `code/scripts/human_eval_protocol.py`, with unit tests in
  `code/tests/test_human_eval_protocol.py`.
- **Id‑free ledger search.** With no document id, sentence‑level search is not
  specific (a core6 sentence matches a wrong ledger entry 66–89% of the time), but
  the ≥50% document rule attributes translated documents at 0.90–1.00 (corpus re-translated after a generator plural fix; unchanged, see `paper/results/plural_artifact.md`) with 0/2,450
  false document attributions per condition against a 50‑document ledger
  (`paper/results/ledger_search.md`). Growing the ledger to 100,050 documents
  (distractors from the corpus generator) gives core6 1–6 / 3–61 false
  attributions per condition at 10,050 / 100,050 documents and full9 none
  (`paper/results/ledger_scale.md`).
  (`paper/results/baselines_real.md`, `paper/results/w4_kaggle_gpu/`, `paper/results/semantic_baselines.md`)
- **Paraphrase & adaptive attack (RQ4/RQ7).** Benign meaning‑preserving paraphrase
  authenticates (TPR **1.000**); a schema‑aware adaptive attacker that swaps
  out‑of‑lexicon synonyms removes the mark under the closed lexicon (ValidRemoval
  **1.000**) — an honest negative localized to lexicon coverage (polarity and agent
  still survive). (`paper/results/paraphrase.md`)
- **Extended-lexicon defense.** A broader‑coverage frontend drives adaptive
  ValidRemoval **1.000 → 0.000** while keeping benign auth and tamper rejection at
  **1.000** (coverage widened, not tolerance); a held‑out out‑of‑inventory attack
  still evades any *fixed* lexicon → the general answer is the open‑vocabulary
  neural frontend. (`paper/results/paraphrase.md`)
- **Open-vocabulary neural frontend closes the held-out gap (two models).** Real
  instruction LLMs (GPT‑4o‑mini $N{=}40$ and Llama‑3.3‑70B $N{=}10$ via an
  OpenAI‑compatible API, schema‑guided) drive the **held‑out novel** adaptive
  ValidRemoval from **1.000** (both fixed lexicons) to **0.050 / 0.100** (CIs
  disjoint from the lexicons’) at benign/tamper **1.000** — they read the
  invariants from out‑of‑inventory synonyms a fixed lexicon cannot. Neural
  extractions are cached, so scoring reproduces with no key.
  (`paper/results/neural_defense.md`, `paper/results/neural_defense_gpt4omini.md`).
  A local CPU negative control (Qwen2.5‑1.5B, `eval_neural_defense.py --local`, `paper/results/neural_defense_local_qwen15b.md`) does **not** defend: benign TPR 0.200, held‑out ValidRemoval 0.810 — the defense depends on extractor capability.
- **“Why not just store & retrieve?”** Under the *same* ledger, retrieval and a
  cheap NLI proxy reject **≤ 0.06** of single‑field tampers at matched benign
  acceptance (≤ 0.20 with a real encoder); only a *perfect (unrealizable)* NLI matches the typed contract’s
  **1.000** tamper rejection, and it needs a semantic model where the typed
  digest needs none. (`paper/results/retrieval.md`)

> All positive results are **closed‑domain and small‑scale**. Wide‑coverage neural
> parsing, broader official baselines (SynthID, SWAN), open‑vocabulary adaptive
> robustness, and human evaluation remain future work.

## Diagnostic Stage-1 simulation (appendix — superseded by the real-MT results above)

In a shared closed-domain diagnostic simulation (`code/scripts/eval_baselines.py`,
paper Appendix A), method-inspired proxies respond to stipulated channel parameters. The outputs validate simulator behavior; they are not real translation results or method rankings. The `DEW` row is a token-level edit-alignment proxy, not the published DEW (Schäfer et al., Findings of EMNLP 2026), which is Dual-Embedding Watermarking, a context- and token-embedding method:

| Method | Signal layer | Clean-text TPR | Translation TPR (EN→KO) |
|---|---|---|---|
| KGW proxy | token identity | 1.00 | **0.02** |
| DEW-row proxy | edit-aligned token | 1.00 | **0.00** |
| SemStamp | sentence embedding | 1.00 | 0.99 |
| SWAN | AMR / meaning | 1.00 | 1.00 |
| **Truthprint** | **invariant + MAC** | **1.00** | **1.00** (simulated channel; authenticates) |

> Diagnostic simulation, not a neural or translation benchmark: each baseline is a
> method-inspired proxy evaluated on the same simulated channel. End-to-end
> evaluation with official implementations and real transformations is future work.

## Scope & limitations

- The linguistic layer is a **closed-domain, rule-based** Stage-1 demonstrator.
  It proves the pipeline round-trips on real strings; it is **not** a
  wide-coverage semantic parser.
- All positive translation/paraphrase results use a **closed-domain, lexicon-based
  Stage-2 extractor**. A schema-aware adaptive attacker with out-of-lexicon
  synonyms defeats any *fixed* lexicon (an extended lexicon only widens coverage),
  so **open-vocabulary neural parsing is required** for general adaptive robustness.
- The meaning-digest's false-positive floor is the **contract-collision
  probability** (governed by contract entropy on the deployment text), not the
  2⁻ᵗᵃᵘ cryptographic bound; estimate it per corpus before deployment.
- Binary carriers only in this reference; higher-arity carriers are a natural
  extension.
- Truthprint provides **authenticated attribution designed for transformation robustness**; it
  does **not** claim cryptographic *undetectability*.

## Contributing

Issues and PRs are welcome — especially wider-coverage parsers, new carrier
families, additional languages, and attack evaluations. Please run
`pytest -q` and `truthprint selftest` (from `code/`) before submitting.

## License & citation

The repository records a component license scope at the top of
[`LICENSE.md`](LICENSE.md) (*Component License Scope*) and in §7 of
[`DATA_CARD.md`](DATA_CARD.md):

- **`code/` and `tools/` — MIT.** The `truthprint` package, `code/scripts/`,
  `code/tests/` and the artifact builder in `tools/` are MIT licensed (see
  [`code/LICENSE`](code/LICENSE) and `code/pyproject.toml`).
- **Original documentation, manuscript and project-authored data — Apache-2.0.**
  The manuscript sources under `paper/`, `DATA_CARD.md`, `README.md`, the
  `human_eval_packet/` documentation and blank sheets, and the project-authored
  benchmark/result data are Apache-2.0 (the license text in
  [`LICENSE.md`](LICENSE.md)), unless a file says otherwise.
- **NLLB-200-derived translations — CC-BY-NC-4.0.** Translations produced by
  NLLB-200-distilled-600M follow its CC-BY-NC-4.0 terms (non-commercial research
  use) and are not relicensed here.
- **Hosted LLM outputs — provider terms.** Text from hosted models (open-domain
  documents, paraphrases, translations, edits, cached extractions) remains
  subject to the respective provider's terms.

See §7 of [`DATA_CARD.md`](DATA_CARD.md) for the per-model licences. If
you use this work, please cite the accompanying paper (see
[`code/CITATION.cff`](code/CITATION.cff)).
