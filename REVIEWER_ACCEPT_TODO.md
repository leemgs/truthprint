# REVIEWER_ACCEPT_TODO — P0/P1/P2 for ACL/ARR Submission

> **Historical snapshot (2026-12-18/19 round).** The status values below (title, 46 pages, 196 tests,
> 48 references) are those of that round and are kept as a record. The current state is in
> `paper/ACL_SUBMISSION.md` and `docs/loop_20270101_iter5.md`; the paper title now reads
> *Truthprint: Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance Under Translation—A Closed-Domain Feasibility Study*.

> Target: `paper/main.tex` → `paper/acl_main.tex` (ACL 2027, ARR long paper, anonymous `[review]`).
> Baseline commit: the commit that added this file (see "Changes in this round" below).
> Principle: **Anything that could be recomputed or re-analyzed from data committed to this repository was reflected immediately in this round**, and
> **only items requiring new data, paid APIs, GPUs, or human annotation were left here.** No new numbers were fabricated.

---

## 0. Current Status Summary

| Item | Status (measured) |
|---|---|
| Main text 8 pages / total pages | 46 pages, A4, Times, no Type 3 fonts, metadata empty, abstract 190 words (`check_submission.py` passes) |
| Limitations / Ethics | Both exist; main text ends on page 8, Limitations starts at the top of page 9 |
| Anonymity | 0 author names, emails, affiliations, or personal URLs in `acl_main.tex`; PDF Author/Title empty; 0 identifying strings in the artifact zip |
| Overfull / undefined references | 0 Overfull hboxes, 0 `??`, 0 ink outside text blocks in `ink_audit` |
| References | 48 papers (2 RFCs added), 0 arXiv/Crossref/Anthology mismatches (`tools/check_refs.py`) |
| Tests | `pytest` 196 passed · 3 skipped; `truthprint selftest` passes |
| Title | **Truthprint: Meaning Entropy, Not Tag Length, Bounds Authenticated Semantic Provenance Under Translation** (changed 2026-12-18; the OpenReview title must be updated too) |
| Theory | Lemma 1–3, Corollary 1 (App. I), **Proposition 5** (public-verification floor invariance: semantic floor unchanged, tag term $2^{-\tau}\to2^{-\lambda}$, crossover moves to $\lambda$; App. R) and the contract-frontier knapsack (Sec. 7, App. R/S) with `paper/results/{pvsa,tradeoff,normalization}.md` (2026-12-21; derived + one protocol implementation, no new model calls) |

**Expected reviewer assessment (core experiments unchanged; narrative, theory–experiment link, and ablation analysis strengthened)**

| Axis | Expected | Rationale |
|---|---|---|
| Soundness | 3 / 4 | All numbers reproduce from committed raw data, and gates, derived re-analyses, and limitation disclosures are thorough. However, the data are closed-domain synthetic templates. |
| Excitement | 2 / 4 | The surviving mechanism is "information extraction + HMAC tag + ledger," which reads as a structured version of store-and-verify. The in-text watermark is a negative result. |
| Overall | 2.5–3 / 5 | Findings is possible; main track is difficult without P0. |

**Likely rejection reasons (most severe first)** — ① closed-domain synthetic data (extractor shares corpus lexicon) ② novelty (structured version of a store-and-retrieve defense) ③ baseline fairness (SynthID mean g-value judgment, only one 0.5B generator, SemStamp self-reimplementation) ④ reliance on resampling (single-sample advantage only in German) ⑤ lack of human evaluation, free editing, and large-scale attacks ⑥ formal analysis is textbook.

> **Reflected 2026-12-18(2)**: ① is **partially mitigated** by 120 LLM-generated open-domain sentences + independent LLM extractor + cross-validation with larger models (a human-annotated real corpus is still needed); single-generator dependence in ③ and the lack of LLM free edits/translation/paraphrase in ⑤ are **partially resolved** by measurements (human edits, human evaluation, and official baseline reproduction remain open). Details in rows M–Q below.

---

## 0.1 Response to Top-Tier Review Deductions (80/100, recommended) — 2026-12-19: 0 new experiments, derived from committed results

| # | Review deduction | Reflected | Evidence |
|---|---|---|---|
| R1 | Creativity 24/30 — "an application combining structured information extraction and HMAC" | Added **Proposition 1 (metric balls cannot cover both corners)** in §7.1: a radius-r rule that covers the translation trajectory accepts single-field edits inside it, while shrinking the radius kills survival. Reframed the problem in §1, §5, the contributions list, and §7.1 as the combination of **invariant-equivalence-class channel design (the contract is the channel alphabet and the tag separates within the class) + the information-theoretic entropy lower bound in Proposition 4**. Measured (survival, tamper rejection) plane: tuned SimHash (0.998, 0.005), exact hash (0.003, 1.000), typed (1.000, 1.000) (Table 13) | `paper/main.tex` §1, §5, §7.1, Prop 1, App. Q |
| R2 | Practicality 24/30 — high closed-domain share, open-domain paraphrase 0.042 | Added the **tiered contract** design implication in §8.4: four closed categories = **category tier** ($H_2$ 6.86 bits, $f$ 8.6e-3, translation 0.758, paraphrase 0.675, document attribution 1.000/1.000); three open lexemes = **entity tier** ($H_2$ 17.7/27.4 bits, $f$ 5.6e-9, translation 0.360/0.202, paraphrase 0.042/0.017). Explicitly stated that this is a design implication, not an end-to-end system evaluation | `paper/main.tex` §8.4 "A tiered contract" |
| R3 | Lack of statistical testing | `eval_paired_stats.py` → `paper/results/paired_stats.{json,md}`: 73 paired contrasts (7 families), exact two-sided McNemar (log space), document-cluster bootstrap 95% CIs (2,000 resamples, seed 20261219), discordant-pair OR, Cohen's h, Holm correction. One sentence in §8.3 + **Appendix T (Table 31)**. `tests/test_paired_stats.py` 8 tests (144 passed · 3 skipped) | `code/scripts/eval_paired_stats.py`, `code/tests/test_paired_stats.py`, App. T |
| R4 | SynthID comparison fairness (0.5B generator) | Limitations paragraph **"Scope of the token-watermark comparison"**: single 0.5B generator (CPU), SynthID judged by mean g-value rather than a learned/Bayesian detector, only Truthprint resamples up to 4 times (single-sample: 0.160/0.180/0.660, clear advantage only in German), KGW raw scores uncommitted. Explicitly stated that fair-comparison conditions (≥7B generator, official trained detector, equal resampling budget) have not been run | `paper/main.tex` Limitations |

Gate (measured): `make_acl_source.py --check` OK, `check_submission.py` **37 pages · A4 · Times · 0 Type 3 · main text ends on page 8 (Limitations at top of page 9) · 0 `??`**, 0 Overfull/Float/undefined, `ink_audit` 0, `check_refs` 46 papers with 0 mismatches, `pytest` 144 passed · 3 skipped, `aclpubcheck` 0 new issues other than the existing MARGIN.

---

## 1. Solved Immediately in This Round (2026-12-17) — Derived from Committed Results Without New Experiments

| # | Issue | Action | Evidence files |
|---|---|---|---|
| A | **One irreproducible number**: the body said id-free per-pair false attribution was "close to the independence prediction of 1.1×10⁻⁵," but no model produced that 1.1×10⁻⁵, and it seemed eight orders of magnitude off from the binomial upper bound 7.1×10⁻¹⁴ in the appendix | Committed the contract-collision model as an explicit script: `q = 1-(1-f)^n`, document rule = binomial tail. For n=16, predicted **1.1×10⁻⁵**, measured **5.1×10⁻⁶** (3.0×10⁷ pairs) → explicitly stated that the model **overpredicts** by about 2× (the safe direction) | `code/scripts/eval_scale_model.py`, `paper/results/scale_model.{json,md}`, appendix "Analytic scaling..." and Table `tab:scale` |
| B | The body promised an analysis of "when 2^-τ binds" in Appendix M (implementation), but that appendix had no such analysis (broken pointer) | Added a new appendix section actually describing the contract-collision floor and entropy crossover (|C|=192, H=7.42b, H₂=7.29b, per-pair collision 5.15×10⁻³ vs. uniform 5.21×10⁻³, V*=9.0×10⁷/3.0×10⁷/3.2×10³) | `paper/main.tex` `app:floor`; source numbers `paper/results/semantic_fp.md` |
| C | **Specificity scaling** with document length and ledger size was unreported | Prediction table for 4/8/16/32 sentences × 3 contracts + "ledger size at which one false attribution is expected" (890 / 4,450 / 89,000 documents) + reflected in H3 status | `tab:scale`, `app:scale`, `code/tests/test_scale_model.py` |
| D | §8.4 was **one number-packed paragraph** (reviewer readability complaint) | Split into three labeled paragraphs (Id-addressed attribution / Contract width / Id-free search), keeping 8 pages | `paper/main.tex` §8 |
| E | No report of **which protected field is weak** in tamper rejection (only aggregate 0.002) | Per-field false-accept table (core6: polarity 4/600, attribution 2/600, quantity 1/600, agent/time 0/600; out-of-contract patient/modality/causation 0.735–0.768; full9 0.000–0.045) | `tab:tamperfield`, `paper/results/edited_tamper_eval.md` |
| F | A derived script cited in the appendix was **missing from the artifact README command list** | Added `eval_doc_rule.py`, `eval_field_errors.py`, `eval_semantic_fp.py`, `eval_scale_model.py` | `tools/make_anonymous_artifact.py` |

### Additional Changes on 2026-12-18 — Reorganizing to ACL Best Paper Standards (no new experiments, derived from committed results)

| # | Issue | Action | Evidence files |
|---|---|---|---|
| G | **Missing first-page hook and core claim**: the title, abstract, and introduction explained the method but did not say "what is surprising" in one sentence | Changed the title to a claim ("Meaning Entropy, Not Tag Length, Bounds …"); rewrote the abstract as question → two-branch answer → law (contract entropy is the floor), 198 words, retaining honest negative results; added the paragraph \emph{What survives translation is not a watermark} and the information-theory → cryptography law sentence to the introduction; closed with the same message | `paper/main.tex`, `paper/make_acl_source.py` |
| H | **No theory–experiment link**: the contract-collision floor was only a number in the appendix with no theorem or proof in the body | Added Proposition 3 (contract-collision floor + entropy crossover) and a proof sketch in §5.2, linked to a measured verification paragraph (5.15e-3 vs. 2^-32, 1.1e-5 predicted vs. 5.1e-6 measured, invariant from τ=8→64) | `paper/main.tex` `prop:floor`, `app:floor`, `app:scale` |
| I | **No mechanism/ablation analysis**: only three contracts, with no "which field buys what" | New `eval_contract_ablation.py`: rescored six core6 leave-one-out variants + add-one (patient/modality/causation) + full9 on the same raw data → floor, H₂, TPR, attribution, ledger-scale table (Table `tab:ablation`), field-error correlations (max \|φ\|=0.099), majority-boundary fragility (9/50 Arabic documents exactly 8/16 → 0.90→0.72), τ sensitivity. Added "Which fields buy what" to §8.4 | `code/scripts/eval_contract_ablation.py`, `paper/results/contract_ablation.{json,md}`, `code/tests/test_contract_ablation.py`, `app:ablation` |
| J | **Opaque handling of unevaluated predicate tampering**: core6 has six fields but the tamper table has five rows (the template generates only one predicate) | Stated in §8.4 and the `tab:tamperfield` caption: "five editable fields; the template cannot generate predicate edits." Added the gap to P1 | `paper/main.tex` |
| K | **Fig. 1 did not state the result** | Added the annotation "1/4,800 survive real MT" on the in-text path and stated 0.90–1.00 attribution, 0.998 tamper rejection, and floor 5.2×10⁻³ (not 2⁻³²) in the caption | `paper/main.tex` Fig. 1 |
| L | **Build synchronization broken**: HEAD 3838d0f directly edited only `acl_main.tex`, leaving `make_acl_source.py --check` failing | Absorbed the sentence into the rewritten conclusion in `main.tex` and regenerated `acl_main.tex` from the source (synchronization OK) | `paper/make_acl_source.py --check` |

### Additional Changes on 2026-12-18(2) — Open-Domain and Large-Model LLM API Measurements (addressing likely rejection reasons ①③⑤)

Added a new benchmark run with real APIs (Gemini 3.1/3.5/3.6 Flash; via OpenRouter: gpt-oss-120b, Llama-3.3-70B, Nemotron-3-Ultra-550B) and committed the raw data, cached extractions, scorer, and paper numbers. No new numbers were invented; all tables recompute offline from `paper/results/open_domain.json`.

| # | Issue (reviewer) | Action | Evidence files |
|---|---|---|---|
| M | **① Closed-domain synthetic templates, extractor shares corpus lexicon** | New open-domain natural-text benchmark: 12 topics × 10 sentences = **120 sentences**, with open-vocabulary agent/patient/predicate as free text (110/119/41 distinct values) and the same schema for six category fields. Authors are **two large generators** (`openai/gpt-oss-120b` 117B, `meta-llama/llama-3.3-70b-instruct` 70B). The extractor is a **separate LLM** that does not share the lexicon (`gemini-3.1-flash-lite`, 5-language input → normalized English values), cross-validated on a six-sentence subset with **`gemini-3.6-flash` (thinking)** and **`nvidia/nemotron-3-ultra-550b-a55b` (550B)**. Role separation: `gpt-oss-120b` (generation) vs. `gemini-3.5-flash-lite` (attack) vs. `gemini-3.1-flash-lite` (extraction). | `code/scripts/eval_open_domain.py`, `code/truthprint/open_domain.py`, `code/tests/test_open_domain.py`, `paper/results/open_domain/` |
| N | **⑤ No free editing/translation attacks** | The attack model (`gemini-3.5-flash-lite`) generated **free paraphrases**, **free translations into Korean/Chinese/German/Arabic**, and **free single-field edits across all nine fields** (13–14 edits per field; options were alternative categories or pools constructed by the benchmark itself). Edits are reported separately for in-contract and out-of-contract (in-contract false accept: core6 0.062, full9 0.050; out-of-contract accepted by design 0.750). Human edits, summarization, and splicing remain unevaluated. | `paper/results/open_domain/04_edits.jsonl`, `paper/results/open_domain.md` |
| O | **③ Dependence on a single 0.5B generator** | Replaced/cross-validated with 2 generators (117B, 70B) + 3 extractors (30B-class Flash-Lite, thinking Flash, 550B MoE) + 1 attacker (3.5 Flash-Lite). On the six-sentence subset all three extractors agreed: clean 0.833/0.833, Korean 0.500·0.333·0.500, free paraphrase 0.000, and in-contract edits rejected 3/3 (core6) · 6/6 (full9). | `paper/results/open_domain.md` (Cross-generator / Subset) |
| P | **Open-domain measurements of the entropy–collision–translation robustness theorem (Proposition 3)** | Four contract widths measured: cat4 (four closed categories) f=8.60e-3, H₂=6.86 bits; cat6 f=1.23e-3, 9.67 bits; core6 f=4.66e-6, 17.71 bits; full9 f=5.62e-9, 27.41 bits (contrast with closed-template core6 5.15e-3 · 7.29 bits). Id-free cross-sentence false matches: cat4 817/85,680 (9.54e-3), cat6 202/85,680 (2.36e-3), core6/full9 **0/85,680** — consistent with predicted f. full9 approaches the $2^{-32}$ boundary with $V^*{=}174$ per open field (measured effective vocabulary 97/118/19). | `paper/main.tex` §8.5, Table `tab:opendomain`, `app:opendomain`, `paper/results/open_domain.json` |
| Q | **Fragility of open-vocabulary lexemes (honest limitation)** | Under translation, closed categories (cat4) are robust at 0.758 (document attribution 1.000; 0.924–0.989 conditional on 92 clean-realized sentences), while exact open lexemes (agent/predicate) fall to core6 0.342–0.417, full9 0.158–0.267, and free-paraphrase core6 0.042 due to synonyms and translation spelling differences. Stated honestly as a limitation, and the current implementation's *realization drift* (clean core6 0.767) is disclosed too. | `paper/main.tex` §8.5, App. `app:opendomain`, Limitations |

**Reproduction (offline, no key needed)**: `cd code && python3 scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain` → recomputes `paper/results/open_domain.{json,md}` and the numbers in Table `tab:opendomain`. To regenerate via API use `--stage specs|write|attack|extract` (keys are injected only through environment variables and never stored).

---

## 2. P0 — Without These, Reasons ①②③④ Remain (author must run)

| # | Item | Why P0 | Completion criteria | What is ready / needed |
|---|---|---|---|---|
| P0-1 🔬 | **Open-domain real-text end-to-end** | Core of rejection reasons ①②. The only open-sentence evidence so far is a 16-sentence pilot → **partially resolved in the 2026-12-18(2) round with 120 LLM-generated open-domain sentences + an independent LLM extractor + large-model cross-validation** (rows M/O/P/Q). Remaining: **200+ real licensed sentences annotated on nine fields by humans** and human quality/meaning-preservation evaluation | Notebook `handoff/Truthprint_W5_NeuralParser_Kaggle.ipynb` (API/CPU), schema `handoff/W5_SCHEMA_KO.md`, annotation CSV format `handoff/samples/04_human_factuality.csv`; new benchmark `eval_open_domain.py` |
| P0-2 🔬 | **Fairness of the same-text comparison** | Rejection reasons ③④. SynthID currently uses mean g-value judgment (clean TPR 0.200), and the only generator is Qwen2.5-0.5B | (i) Re-run the same protocol on a 7B-class generator, (ii) use a **learned/Bayesian SynthID-Text detector** to bring clean TPR to a normal level (≥0.9), (iii) give token watermarks the same resampling budget or report single-sample as the main result | Notebook `handoff/Truthprint_W4_Baselines_Kaggle.ipynb` + `handoff/KAGGLE_W4_STEPS_KO.md`, scorer `code/scripts/eval_baselines_real.py`. Needed: **GPU (T4/A100)** |
| P0-3 🔬 | **Human free-edit tampering** | Every round noted the limitation "template re-realization or small-LLM rewriting" → **LLM free edits (all nine fields; in-contract rejection core6 0.938 / full9 0.950) were measured in the 2026-12-18(2) round** (row N). What remains is **human** edits | 200+ sentences freely rewritten by two humans to change one fact → report core6/full9 false accept after translation (compare with current 0.002/0.011) | The script `code/scripts/eval_llm_edited_tamper.py --stage score` scores files in the same format directly. Needed: **200 human-edited sentences** |

---

## 3. P1 — Substantially Increases the Chance of Acceptance (experiments)

| # | Item | Current value | Target |
|---|---|---|---|
| P1-1 🔬 | Scale up neural defense | GPT-4o-mini N=40, Llama-3.3-70B N=10, local 1.5B N=100 (failed) → **open-domain measurement with 117B/70B generators + 3 large extractors (Flash-Lite, 3.6 Flash, 550B MoE) cross-validation (partial: one extractor on the full set, two on a six-sentence subset)** | N ≥ 200, at least two seeds, 7B+ models, add **DIPPER-style paraphrasers** and detector-targeted adversarial paraphrasing (`code/scripts/eval_neural_defense.py`, cache re-scoring supported) |
| P1-2 🔬 | Human quality and meaning-preservation evaluation | GPT-2 perplexity proxy only | 100 sentences each from validated, source, KGW, SynthID on a 3-point scale (fluency, meaning preservation), CrowdFlower or in-house two annotators + κ |
| P1-3 🔬 | High-entropy ledger scale | Up to 10⁵ with the template generator | Id-free false attribution on real-text ledgers of 10³–10⁵. Currently the model (appendix `app:scale`) predicts the first false attribution at 890 documents |
| P1-4 🔬 | Latency and cost | Not measured (RQ5 covers perplexity only) | Measured per-sentence latency for one Stage-2 extraction + one HMAC (single core, hardware stated), and measured throughput of the O(N) MAC ledger lookup |
| P1-5 🔬 | Official baseline implementations | SemStamp self-reimplemented, KGW self-implemented | Reproduce at least one of SemStamp/SIR/SWAN with MarkLLM (`pan2024markllm`) or the authors' public implementation |
| P1-6 🔬 | Summarization attack (H5) | Not evaluated | 200 news sentences → surviving sentence rate and document attribution after 3-sentence summarization (collapse expected; an honest negative result is also valuable) |
| P1-7 🔬 | Short documents (H3) | Measured only on 16-sentence documents | Measure own-attribution and false attribution on 1–4-sentence documents (the appendix currently gives a model prediction of 2.4×10⁻³/pair) |
| P1-8 🔬 | Document splicing | Mentioned only | 100-document experiment checking whether per-sentence verdicts expose spliced sentences from two sources |
| P1-9 🔬 | Predicate tampering (predicate is a core6 protected field but absent from the measured tamper set) | The template generates only predicate FIX, so it cannot be edited; current core6 tamper rejection covers only five fields | Re-translate single-field predicate edits on text with other predicate values (or open domain) and measure rejection |

---

## 4. P2 — Writing and Form (with incoming results)

| # | Item | Note |
|---|---|---|
| P2-1 ✍️ | When P0-1 results arrive, push the in-text carrier and Prop. 2 further into the appendix and place open-domain results there | To preserve 8 pages. Currently 0 lines of slack |
| P2-2 ✍️ | Shorten the diagnostic simulation (App. G) among 26 appendix pages | Reviewers noted "the appendix is long." First deletion candidate once P0 results arrive |
| P2-3 ✍️ | State CI widths in the Table 1 (matched-FPR) caption | Values exist in `paper/results/semantic_baselines_nllb800.json` (95% lower bound of 1.000 is 0.987). Add one line if space permits |
| P2-4 ✍️ | Reframe formal analyses (Prop. 1–2) not as "standard reductions" but in relation to the **contract-collision floor** | Appendix `app:floor` already does half of this |

---

## 5. Author Checks Just Before Submission (⚙️/✍️; cannot be done on the author's behalf)

1. **OpenReview title and abstract**: Enter them **character-for-character identical** to the PDF (title: "Truthprint: Meaning Entropy, Not Tag Length, Bounds Authenticated Semantic Provenance Under Translation" — changed 2026-12-18, so update the OpenReview title too).
2. **Responsible NLP Checklist A4**: Since AI assistants were used to prepare code and manuscript, disclose that truthfully.
3. **Upload anonymized artifact**: `cd paper && python3 ../tools/make_anonymous_artifact.py` → `dist/truthprint-anonymous-artifact.zip` (verified: 0 identifying strings, 174+ files). `--self-test` requires local `make` and `pdflatex`.
4. **Repository visibility**: Searching for "Truthprint" reveals the GitHub repository. Decide whether to make it private during review.
5. **Re-run `aclpubcheck`**: `pip install aclpubcheck && aclpubcheck paper/main.pdf` (fonts, page count, paper size). Font/Type3/page gates also pass this round.
6. **ARR policy**: Check the preprint and concurrent-submission policies; do not submit the archived `paper/nature/` manuscript.
7. **Final local build**: `cd paper && make acl && make check && make audit && make refs` (this environment lacks `make`/poppler, so equivalent commands were run instead).

---

## 6. Reproduction Commands (added this round)

```bash
cd code && pip install -e ".[dev]" && pytest -q          # 123 passed, 3 skipped
python3 scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain   # recompute open-domain tables/numbers offline
python3 scripts/eval_scale_model.py                       # paper/results/scale_model.{json,md}
python3 scripts/eval_contract_ablation.py                 # paper/results/contract_ablation.{json,md}
python3 scripts/eval_semantic_fp.py                       # paper/results/semantic_fp.{json,md}
python3 scripts/eval_doc_rule.py                          # paper/results/doc_rule_prediction.{json,md}
python3 scripts/eval_field_errors.py ../paper/results/realmt_b2
cd ../paper && make acl
python3 tools/check_submission.py main.pdf && python3 tools/ink_audit.py main.pdf
```

---

## 7. This Round (2026-12-20): same-text 3B Scale-Up + Open-Domain Sensitivity

| Item | Result |
|---|---|
| same-text 3B | `Qwen/Qwen2.5-3B-Instruct` (Kaggle T4, same protocol/seed, 50×16 documents, five languages ko/ar/de/zh/hi): validation acceptance 1.000 (799/800 on the first draw), translated KGW TPR 0.000–0.040 (AUC 0.488–0.613), SynthID-Text at the same level (0.000–0.060, AUC 0.458–0.544), Truthprint document attribution 0.880–1.000 (same for validated and single sample; 0/50 false attributions), sentence authentication 0.588–0.875. `paper/results/same_text_qwen3b/` |
| 0.5B diagnosis | First sample failed read-back on 313/800 (small-generator drift); lexicon normalization probes (canonical/extended) raised KO 0.548→0.731→0.940, AR 0.552→0.637→0.667, DE 0.823→0.850→0.971, ZH/HI unchanged. At 3B the same normalization gives KO 0.632→0.929, AR 0.588→0.686, DE 0.849→0.984. `paper/results/same_text_diagnosis.*` (five languages) |
| open-domain sensitivity | 25 leave-one-field-out variants, abstention/misread decomposition (clean 28/120 misread, 0 abstention; translated 306/480), six-sentence subset vs. full 120 comparison, agreement among three extractors 0.963–0.972. `paper/results/open_domain_sensitivity.*` |
| Build | `acl_main.pdf` 40 pages, main text ends on page 8, 0 Overfull/undefined, `check_submission.py` passes, 158 tests passed · 3 skipped |

**Remaining external/human work (not possible in this round):** ① human paraphrase and quality evaluation (IRB/annotation), ② same-text evaluation of official SynthID detectors and learned baselines such as SWAN and SemStamp (requires paid APIs or large GPUs), ③ generators of 7B or larger and human gold verification in the open domain.

---

## 8. This Round (2026-12-21): Creativity 24/30 → Public Verification, Contract Frontier, and Extractor Decomposition

| Item | Result |
|---|---|
| Creativity diagnosis | Review saw "an application combining structured information extraction + HMAC": the MAC + central ledger is closed (no third-party verification), and the tail risk was tied to a 32-bit tag. This round generalizes the mechanism to a **public-key, selectively disclosing attestation protocol**, formalizes the **contract frontier** as a knapsack under the one-bit majority budget, and decomposes extractor errors to test vocabulary-independent normalization. No new model/API calls; all measurements re-score committed data or run the new stdlib protocol. |
| Publicly Verifiable Semantic Attestation (`code/truthprint/pvsa.py`, `ed25519_ref.py`) | Per-field 128-bit-salted commitments in a Merkle tree + one Ed25519 signature per document (stdlib RFC 8032 reference checked against RFC 8032 test vectors; optional `cryptography` backend gives identical signatures), append-only hash-chain ledger, selective disclosure by field subset. On all 4,800 NLLB translations PVSA reproduces the committed MAC ledger verdicts exactly: **14,400/14,400 agree** in each of own, tamper and false-positive tests across core6/robust7/full9 (max absolute difference 0); **9/9** forgery/tamper probes rejected; the 150-record signed ledger detects a modified entry and a swapped pair. Selective disclosure of only cat4 from core6 records keeps **document attribution 1.000 in all six languages** while hiding agent and predicate (cat4 sentence TPR 0.968/0.966/0.891/0.764/0.988/0.931 for ko/hi/zh/ar/de/rt). Sizes/timings: 404 B record + 57.6 KB JSON full core6 evidence vs 64 B MAC tags (20.2 KB binary); verify 3.57 ms pure Python (0.06 ms/signature with library backend), sign 2.35 ms pure Python. `paper/results/pvsa.{json,md}`, tests `test_ed25519.py`, `test_pvsa.py`, `test_pvsa_results.py` |
| Proposition 5 (App. R) | In public mode the per-sentence acceptance is `a_pub(S) = f_S + (1−f_S)·ε(λ)`, `f_S ≥ f_C`; for `S = C` the floor equals Prop. 4's `f_C`, the `2^-τ` term is replaced by `ε(λ) ≈ 2^-128`, and the crossover moves from `τ` to `λ`; selective disclosure trades specificity for privacy. Proof sketch via Merkle collision/EUF-CMA; floor table (closed core6 5.15e-3, open full9 5.62e-9; MAC vs PVSA acceptance and crossover) included. |
| Contract frontier (`code/truthprint/tradeoff.py`, `eval_tradeoff.py`) | Formalizes specificity `B(C)=H2(C)` vs reliability loss `L_A(C)=−log2 s_A(C)`; under field independence both add and the majority budget `max_A L ≤ 1` makes the frontier a 0–1 knapsack. Validation: closed 12 contracts TPR prediction MAE **0.010** (72 cells), open 5 contracts error **0.004–0.010**; H2 additivity MAE 0.587 bits (finite-sample residual). Closed robust optimum = {agent, polarity, quantity, time, attribution, causation}: measured **8.41 bits**, Lmax 0.923, doc attribution ≥0.68; open robust optimum = {patient, polarity, quantity, modality, attribution}: **13.58 bits**, translated TPR **0.540**, doc attribution **0.708** (clean 0.833) vs best measured feasible cat6 9.67 bits (0.642, 0.896). Open-frontier exchange rate ≈10–12 bits/loss bit; closed core6 I/H = 0.965, robust7 0.947, full9 0.986. Figure 2 (`paper/results/tradeoff_frontier.tex`) + Table 19. `paper/results/tradeoff.{json,md}`, tests `test_tradeoff.py` |
| Extractor decomposition (`canonical.py` surface level, `eval_normalization.py`) | Four cumulative levels (frozen / surface / canonical / extended). Template NLLB: 3,552/4,800 frozen-correct, **54** fixed by vocabulary-independent levels (6 surface, 48 canonical), 324 by extended dictionary, 870 residual drift; 0.5B first-sample KO 0.548→0.731→0.940, DE 0.823→0.850→0.971; 3B DE 0.849→0.895 (surface), KO 0.631→0.663 (canonical), AR 0.588→0.625; 7B DE 0.809→0.825, KO 0.654→0.676, AR 0.588→0.633; **no language decreases** and frozen reproduces committed runs. Open-domain X1: 1,026 mismatches, only 5 abstentions; 717 open-lexeme mismatches, 450 (62.8%) share a token, 267 disjoint → semantic/glossary gap, not orthographic. Also fixed an English numeral fallback bug (`"a "`) exposed by the round-trip condition. `paper/results/normalization.{json,md}`, Table 35, tests `test_normalization.py` |
| Gate (measured) | `make_acl_source.py --check` OK; anonymity grep 0; `check_submission.py`: **46 pages, A4, Times, 0 Type 3, metadata empty, abstract 190 words, body ends by page 8 (Limitations at top of page 9), 0 `??`**; 0 Overfull/Float/undefined; `ink_audit` 0 outside text blocks; `check_refs.py` 48 entries with 0 mismatches (2 new RFC refs); `pytest` **196 passed · 3 skipped**; `truthprint selftest` PASS; `aclpubcheck -p long` only the existing `Error (Margin)` category (review line numbers), 0 other categories. |
