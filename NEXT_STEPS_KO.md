# Next Steps — Minimum Author Work + Research Ethics Checklist

> This document separates the work Claude **completed autonomously** from the minimum
> work that, by its nature, **only the author (a human) can do**, and from **research
> ethics items**. To keep the remaining work light, each item includes the command,
> location, and reason.

---

## A. Work Claude Has Already Completed Autonomously (measured and reproducible, merged to `main`)

| Result | Value (measured) | Location |
|---|---|---|
| Cryptographic and coding core P1–P4 | 0/20k false positives, per-test bound 2⁻³² | `paper/reference/`, `code/` |
| Field-level challenge ablation C1–C3 | typed tamper 1.000 / no-MAC 0.000 / embedding 0.012 (with CIs) | `paper/results/challenge_results.md` |
| real-MT pilot (surface carrier) | parser coverage **0/192** (an honest negative result) | `paper/results/realmt_pilot.md` |
| **Stage-2 multilingual invariant extractor (six languages complete)** | field recovery **0.90–1.00** on **960 real NLLB outputs** (EN-RT + KO/HI/ZH/AR/DE), with every field ≥0.90 | `paper/results/stage2_multilingual.md` |
| **Meaning-based provenance authentication (six languages)** | document attribution **1.000** in five of six conditions (AR 0.900), sentence TPR ≥0.93 in five languages (AR 0.656), tamper rejection ≥0.99, FPR ≤0.013 | `paper/results/provenance_realmt.md` |
| Review and manuscript honesty cleanup | six-language measurements reflected in the abstract, Claim–Evidence table, Stage-2/provenance section, and ethics section; ACL synchronized | `paper/main.tex`, `paper/acl_main.tex` |

Reproduce: `cd code && pip install -e ".[dev]" && pytest -q && truthprint selftest`.
New scripts: `scripts/eval_multilingual.py`, `scripts/eval_provenance.py`,
`scripts/eval_handoff.py --objective`.

---

## B. Minimum Work Only the Author Can Do (strengthening main-track competitiveness)

In priority order. Each item states **why it is needed and exactly what to do**.

### B1. Scale up the data for tighter CIs ⭐ (the only essential remaining task; highest impact)
- **Why:** With only 10 documents, the document-level attribution CI is still wide
  ([0.722, 1.000]). Increasing the number of documents **narrows the CI with the same
  pipeline** (no manipulation of numbers; just a larger sample).
- **How (easiest):** Open `handoff/Truthprint_B2_Multilingual_Kaggle.ipynb` on Kaggle
  (Settings → Internet: On, Accelerator: **GPU T4**), click **Run All**, download
  `b2_results.zip` from the last cell, and send it to me. The default `N_DOCS=50`.
  For copy/paste steps, see `handoff/KAGGLE_B2_STEPS_KO.md`.
- Once Claude receives it, we will re-measure with `eval_multilingual.py` /
  `eval_provenance.py` and update the CIs.

### B2. Expand the language axis (ZH/AR/DE) — ✅ Complete
- Built and measured lexicons for six languages (EN round-trip + KO/HI/ZH/AR/DE),
  including an honest diagnosis and report of the Arabic weakness (entity translation
  variance). **If you want to add more languages**, add their language codes to
  `TGT`/`NLLB` in notebook cell 3 and ask; I will write the corresponding lexicon.

### B3. Human factual-equivalence annotation (RQ1 / ValidRemoval)
- **Why:** Validate "meaning preservation" against human judgment (review W1).
  Automated judgment alone is not enough.
- **How:** Following the format in `handoff/samples/04_human_factuality.csv`, have two
  people fill `human_equivalent` (0/1) for benign/altering pairs. Claude will compute
  κ (agreement) and ValidRemoval.

### B4. Official baseline comparison (review W4) — ✅ Measured (Kaggle GPU)
- **Reflected:** A real KGW token watermark collapses under real NLLB translation
  (clean 0.960 → translated 0.000–0.380), while the Truthprint meaning-digest survives
  (0.502–0.980). Reflected in §Real Baseline Comparison (`sec:baselines`,
  Table `tab:baselines`), the Table 1 row, and the abstract. Result files:
  `paper/results/baselines_real.{md,json}`. The diagnostic simulator was demoted to an
  appendix.
- **Optional follow-up:** Add official implementations of SynthID/SemStamp/SWAN
  (currently a single KGW baseline).

### B4-old. (Reference) Official baseline comparison package
- **Why:** A comparison under identical conditions against SynthID/SemStamp, etc., is
  needed to make superiority claims. This is the main track's biggest hurdle.
- **Ready (Claude):** Notebook `handoff/Truthprint_W4_Baselines_Kaggle.ipynb`,
  schema `handoff/W4_SCHEMA_KO.md`, steps `handoff/KAGGLE_W4_STEPS_KO.md`,
  deterministic scorer `code/scripts/eval_baselines_real.py` (+ tests).
- **Author task (GPU):** Notebook Settings (Internet On, GPU T4) → **Run All** →
  send `w4_results.zip`. The self-contained KGW implementation (real LLM + z-score)
  is a guaranteed baseline, so real token-level numbers come out even without MarkLLM.
  SynthID/SIR are optional MarkLLM blocks.
- **When Claude receives it:** Re-score with `eval_baselines_real.py` (fixing CIs), then
  add a real-data head-to-head table to §Experimental Methodology (the diagnostic
  simulation is already in the appendix).

### B5. (Optional) Expand to real LLM generations
- Current source texts are template facts. Replacing `01` with real LLM-generated
  sentences would improve external validity. However, that goes beyond the
  closed-domain parser, so a wide-coverage parser (item C below) must come first.

---

## C. What Claude Can Do Next (on request; some of it is possible without human data)
- **W5 neural/wide-coverage parser — ✅ Runnable package ready.** A drop-in neural
  parser replacing the lexicon (`code/truthprint/neural_parser.py`, same
  `extract(text,lang)->dict` interface), scorer `code/scripts/eval_neural_parser.py`
  (lexicon vs neural head-to-head + per-domain recovery, plus tests), notebook
  `handoff/Truthprint_W5_NeuralParser_Kaggle.ipynb`, schema/steps
  `handoff/W5_SCHEMA_KO.md` · `KAGGLE_W5_STEPS_KO.md`.
  - **Author task (no GPU needed):** Since parsing is structured extraction, cell 4
    uses a **free OpenAI-compatible API** (OpenRouter/Groq/Gemini) by default — add a
    free key and Run All to run it in the notebook or locally (`USE_API=False` selects
    a local model). Extracts nine fields from real-MT translations and open-domain
    sentences, with built-in open-domain gold (no human annotation needed). Deliver
    `w5_results.zip`.
    - Note (W4): watermark *embedding* (KGW/SynthID) requires logit manipulation and
      cannot be replaced with a chat API — it runs on a small local model (gpt2, a few
      minutes on CPU). Everything else (translation, detection, W5 extraction) can run
      via API/CPU.
  - **When Claude receives it:** Fix CIs, then add open-domain recovery to §Stage-2 and
    update the "wide-coverage parser is future work" sentence with measurements.
- **W6 manuscript restructuring — ✅ Complete:** Moved the diagnostic simulation table
  (Appendix A), Reproducibility/Notation (Appendix B), Software Architecture (C),
  Prototype Roadmap (D), and Extended Evaluation Protocol = baselines/languages/attacks/
  metrics (E) to the appendix. Reduced the main text to 16 sections (Intro–Conclusion),
  kept the RQs and evaluation matrix in the main text, and added a one-line appendix
  pointer. Cross-references, margin balance, and synchronization guards all pass. This
  environment has no `pdflatex`, so **the author should run `make acl` locally to confirm
  the final length is within 8 pages** (if over, compressing Related Work is the next
  candidate).

---

## D. Research Ethics — Items the Author Must Confirm and Sign (Claude Cannot Do on Their Behalf)

These require **authority, judgment, and identity**, so the author must handle them.

1. **ACL/ARR Responsible NLP Checklist**: The author checks it directly in the
   submission system. Limitations and Ethics sections already have drafts, but
   checklist answers are the author's responsibility.
2. **Data licenses and consent**: If using evaluation text (real LLM output, news,
   Wikipedia, etc.), secure the license/consent. The current pilot uses synthetic
   template facts, so this does not apply yet.
3. **Human-annotator compensation and documentation**: If human annotation is used in
   B3/B4, document compensation, guidelines, and whether IRB review applies.
4. **Dual-use statement**: Risks and mitigations for misuse of a provenance detector
   (false attribution, censorship, automated punishment). A draft is in the Ethics
   section — the author should finalize it for the deployment context.
5. **Key, nonce, and ledger governance**: Key rotation, access control, and audit
   policies for real deployment are the author's/institution's operational
   responsibility.
6. **Author identity, conflicts of interest, and funding**: Do not include them in the
   anonymous review copy, but the author fills them in for camera-ready. (`acl_main.tex`
   remains anonymous — `make check` blocks identity leaks.)
7. **AI-assistance disclosure**: Disclose AI (Claude) assistance in preparing the code
   and manuscript in accordance with the submission rules.

---

## E. One-Line Summary
- **Completed autonomously by Claude:** core verification + offline ablation + real-MT
  negative result + **positive Stage-2/provenance measurements in six languages**
  (including lexicon completion and bug fixes) + honest reflection in the manuscript
  (all on `main`).
- **Minimum author work:** (B1) Run the notebook with Run All to increase document count
  and tighten CIs — currently the **only essential** task. The remaining B3–B5 items are
  as capacity allows.
- **Ethics:** The seven items in D require the author's signature/judgment.
