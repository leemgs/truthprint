# ACL Review Response Summary (W1–W6)

This document records in one place **what was changed and how**, the **supporting numbers and locations**, and the **honest limitations** in response to the weaknesses W1–W6 (and C2) raised in ACL (main track) reviews.
All changes are already merged into `main`. The full code diff can be viewed at the compare link below.

- Repository: `leemgs/truthprint`
- Full change comparison (before the review started → current):
  https://github.com/leemgs/truthprint/compare/75f95ef...main

---

## Summary Table

| # | Review weakness | Response type | Evidence/numbers | Paper location |
|---|---|---|---|---|
| W1 | Abstract confused the realization-carrier and meaning-digest mechanisms | Manuscript revision | Explicitly separated the headline mechanism (carrier), which is a negative result under real MT (0/192), from the meaning-digest, which survives | Abstract |
| W2 | Meaning-level FP (contract collision) not measured | **Measured** | core6 collision floor $5.2\times10^{-3}$ (≈1/192), matching the reported FP and $2\times10^{7}$ times $2^{-32}$ | `sec:provenance`, Table 1, `paper/results/semantic_fp.md`, `truthprint.semantic_fp` |
| W3 | Verifier soundness (Assumption 1) was an unverified assumption | **Measurement stated explicitly** | Verifier false-accept rate: closed domain 0 (C1), real MT ≤0.01 (tamper rejection ≥0.99) | Paragraph right after Prop 1, Table 1 |
| W4 | No same-condition real-data comparison with official baselines | **Measured (Kaggle GPU)** | Real KGW token watermark: clean 0.960 → 0.000–0.380 after translation (collapse); meaning-digest survives at 0.502–0.980 | `sec:baselines`, Table `tab:baselines`, Table 1, Abstract, `paper/results/baselines_real.md` |
| W5 | Stage-2 uses only a lexicon (closed domain), not wide-coverage | **Measured pilot (LLM-MT)** | In the open domain, neural 0.614 > lexicon 0.481 (where the lexicon breaks); the closed domain is lexicon-favored | `sec:neural`, Table 1, `paper/results/neural_parser.md`, `truthprint.neural_parser` |
| W6 | Main text exceeds the ACL 8-page budget (too much implementation/roadmap) | Manuscript restructuring | Moved diagnostic simulation, reproducibility, architecture, roadmap, and evaluation protocol to Appendices A–E | Appendices A–E |
| C2 | Diagnostic simulation table risks misreading | Manuscript restructuring | Moved Tables 5/6 to Appendix A; main text keeps only a warning pointer not to use it for ranking | `app:diagnostic` |

---

## Details

### W1 — Separating mechanisms in the abstract
Rewrote the abstract to explicitly distinguish (i) the **realization-carrier**, which embeds the payload in realization freedom (real NLLB translation: surface parser 0/192 = an honest negative result), from (ii) the **meaning-digest**, which registers a keyed tag over the invariant digest (survives translation).

### W2 — Measuring meaning-level FP
Because a meaning-digest authenticates when a recovered contract regenerates the tag, different documents sharing a low-entropy contract collide before the cryptographic tag. Enumerated the closed-domain contract space to compute the collision floor: core6 = 192 values (7.6 bits) → $5.2\times10^{-3}$. This matches the reported FP 0.001–0.010 and shows that **contract entropy**, not $2^{-32}$, governs FP.
(`code/truthprint/semantic_fp.py`, `code/scripts/eval_semantic_fp.py`, tests included)

### W3 — Empirically stating verifier soundness
Measured the load-bearing assumption of Prop 1 (Assumption 1) as a **false-accept rate**: closed-domain tamper detection 1.000 (no false accepts, C1), decode-only ablation 0.000 (re-extraction supplies soundness, C2), and real MT tamper rejection ≥0.99. Wide-coverage soundness remains open, so Prop 1 is conditional.

### W4 — Real baseline head-to-head (Kaggle GPU)
Self-contained KGW (logit manipulation, gpt2) embedding → real NLLB-200-distilled-600M translation into six conditions → z-score detection (calibrated to 1% FPR). Compared with the meaning-digest of the same pipeline.
The token watermark is detected only on clean text (0.960) and collapses after translation (0.00–0.38); the meaning-digest survives (0.50–0.98). Real-data comparison replacing the diagnostic simulator (appendix).
(`code/scripts/eval_baselines_real.py`, `handoff/Truthprint_W4_Baselines_Kaggle.ipynb`)

### W5 — Wide-coverage neural parser pilot (real LLM-MT)
Ran a neural extractor with the same interface as the lexicon (`truthprint.neural_parser`) on a free hosted model: 16 sentences (10 closed + 6 open) under six real machine-translation conditions and re-parsed (96 sentences).
**In the open domain, neural 0.614 > lexicon 0.481** (where the lexicon breaks down); the closed template favors the lexicon (0.970 vs. 0.726). Honest limitations: small scale, the same single model performs both translation and extraction, German excluded due to translation-format failure, and LLM-MT rather than NLLB.
(`code/scripts/eval_neural_parser.py`, `handoff/Truthprint_W5_NeuralParser_Kaggle.ipynb`)

### W6 — Restructuring the main text into 8 pages
Moved implementation details and future work to the appendix: A (diagnostic simulation), B (reproducibility/notation), C (software architecture), D (prototype roadmap), E (extended evaluation protocol). Reduced the main text to 16 sections and retained the research questions and evaluation matrix. Because `pdflatex` is unavailable in this environment, **the author needs to run `make acl` locally to confirm the final length is within 8 pages**.

---

## Reproduction
```bash
cd code && pip install -e ".[dev]" && pytest -q            # 66 tests
python3 scripts/eval_semantic_fp.py --out ../paper/results # W2
python3 scripts/eval_challenge.py                          # C1–C3 (W3)
# W4/W5 need GPU or a free API — see the handoff notebooks
```

## Remaining extensions (optional, once credits/GPU are available)
- W4: Add official implementations of SynthID/SemStamp/SWAN (currently a single KGW baseline).
- W5: Scale up + separate translator from extractor (the current pilot uses one model), include German.
- Increase document count and languages to narrow document-level CIs.
