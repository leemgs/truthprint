# Truthprint ACL 2027 Mock Review 5 — Review Panel Simulation (accept/publish perspective)

> This is the fifth mock review, simulating an ACL 2027 review panel (3 reviewers + Area
> Chair). It reflects the **biggest change** since the previous four reviews
> ([`ACL_REVIEW_KO.md`](ACL_REVIEW_KO.md), [`ACL_REVIEW_2_KO.md`](ACL_REVIEW_2_KO.md),
> [`ACL_REVIEW_3_KO.md`](ACL_REVIEW_3_KO.md), [`ACL_REVIEW_4_KO.md`](ACL_REVIEW_4_KO.md)) —
> committing the actual **4,800-item NLLB-200 translation run (B2) to the repository** and
> replacing every number in §Stage-2/§Provenance with values **reproducible from that raw
> data without a GPU** — against the current `paper/acl_main.tex` (synchronized with
> `paper/main.tex`). Since the goal is **accept/publish** rather than "submission," each
> reviewer's score is listed with **the levers that decide acceptance** in priority order.
> Final deadlines, page limits, and the Responsible NLP checklist must be reconfirmed in the
> official CFP at submission time.

---

## What Changed Since the Previous Review (ACL_REVIEW_4)

- **The real-data axis moved from "undemonstrated → reproducible in-repo."** The previous
  panel's biggest remaining lever ③ (real-MT provenance scale / narrower CIs; NLLB outputs
  absent from repo) was resolved. Committed 50 source documents × 16 sentences = 800 items,
  **4,800 translations under six conditions (ko/hi/zh/ar/de + round-trip)**, as raw data in
  `paper/results/realmt_b2/`; every number in §Stage-2/§Provenance reproduces with the
  committed eval scripts **without keys or GPU**.
- **Honest downward correction.** Replacing previously unverifiable off-repo numbers with a
  reproducible real run **lowered some numbers**. Closed categoricals
  (polarity/quantity/time/attribution) remain **≥0.97**, while the lower values are the open
  entity/relational fields (patient 0.825, predicate/modality/causation ≈0.86). core6 document
  attribution is **1.000 for DE/HI** and **0.90–0.98** for the rest (AR lowest at 0.900),
  tamper rejection **≥0.996**, FP **0.000–0.007**.
- **Stated the fidelity/robustness trade-off as measured values.** Widening the contract to
  full9 increases meaning coverage but lowers TPR (AR 0.253) and collapses document
  attribution in the hardest conditions (AR 0.02, ZH 0.08, RT 0.24), while DE/HI stay at
  0.94 — presented as selectable operating points.
- **FP-floor prediction now closes with measurement.** The contract-collision floor (core6
  ≈1/192 = 5.2×10⁻³) prediction matches the measured FP range 0.000–0.007 in the same
  committed run.

→ The key lever the previous panel classified as "requires author resources (GPU/Kaggle)" is
**complete**, and reproducibility and real-data scale increased. At the same time, previously
hidden weaknesses (AR, full9) were **honestly exposed**.

---

## Reviewer 1 — Empirical NLP (values real-world validity)

The biggest progress is that real-MT results now go beyond "proof of mechanism" to
**reproducible results at the scale of 4,800 items**. Although the numbers dropped, replacing
unverified off-repo numbers with in-repo reproducible measurements **increases trust** (I see
such downward correction as a plus, not a minus). It is persuasive that closed categoricals
survive translation at ≥0.97. Remaining limitations: (i) the extractor was measured on
**one model and closed-domain template facts**, and (ii) the **Arabic and full9 operating
points are weak for real use** (AR full9 document attribution 0.02). The paraphrase axis is
still rule-based.

- **Soundness 4.0 / Excitement 3.0 / Reproducibility 5.0 / Overall 3.5 (main boundary) /
  Confidence 4**
- Acceptance condition: **scale up** neural extraction defense (multiple models, open
  domain, real generations) and improve or fairly analyze weak conditions such as AR.

## Reviewer 2 — Watermarking & Security (values threat model and positioning)

It is good that the predicted contract-collision FP floor (≈1/192) **closes with measured FP
(0.000–0.007) in the same committed run** — theory–measurement agreement makes the security
claim (2⁻ᵗᵃᵘ is decorative for low-entropy contracts) concrete. The division of labor holds:
typed contracts give tamper localization + keyed tags and the LLM supplies open-vocab
coverage. Stating the full9/core6 trade-off as **operating points** is also honest from a
threat-model perspective. Remaining deduction: contract-entropy measurement (deployment FP
floor) on open/short text is still unverified — the 4,800 closed-domain items remain an upper
estimate.

- **Soundness 3.5 / Excitement 3.5 / Reproducibility 5.0 / Overall 3.5 (lean accept) /
  Confidence 4**

## Reviewer 3 — Theory & Methodology (evaluates rigor and honesty)

Beyond claim–evidence discipline, conditional theorems, and honest negatives, **committing
raw data and correcting numbers downward** this round is a level of honesty rare in this
field. Every §Stage-2/§Provenance number reproduces without a GPU, the FP-floor
prediction ↔ measurement closes in the same run, and the fidelity/robustness trade-off is
presented as a measured curve. The conceptual contribution (typed mutability contract) and
multiple empirical pillars (C1–C3 / matched-FPR / retrieval / neural / real-MT) are strong.
Deduction: the theoretical share of the failing realization-carrier and the number of
documents (50) and extractor diversity are still small.

- **Soundness 4.0 / Excitement 3.5 / Reproducibility 5.0 / Overall 4.0 (accept) /
  Confidence 4**

## Area Chair — Meta-review & Decision

The three reviews converge: honesty, reproducibility, and conceptual novelty are clearly at
the acceptance bar, and this B2 commit moved **the real-data axis from "waiting for author
resources" to "fully reproducible in-repo."** Honest downward correction and raw-data release
raise trust, while the trade-off and FP-floor agreement make the security claim concrete. To
clearly exceed the main-track impact bar, the remaining levers are **scaling neural extraction
defense (①′)** and **extractor/domain diversity** — both broaden generalization more than
they change the result.

- **Decision: definite accept at Findings of ACL / main-track borderline → lean accept (up).**
  (Up from "strong accept at Findings / true borderline on main" previously.)

---

## Path to Accept — Updated Priorities (remaining levers)

| # | Action | Impact | Cost | Feasible in this environment? |
|---|---|---|---|---|
| ①′ | **Scale neural extraction defense:** N↑, multiple models (translator ≠ extractor), open domain | ★★★ | ★★ | ✗ (needs stable GPU/API; stalled by OpenRouter rate limits) |
| ② | **RQ4/RQ7 with real LLM/DIPPER paraphrasers** (replacing rule-based) | ★★ | ★★ | △ (generation via API, semantic-preservation judgment needs human/oracle → combine with ⑤) |
| ③ | **real-MT provenance scale / CIs / in-repo reproduction** | ★★ | ★ | ✓ **Complete** (reflected at the time of this review, `realmt_b2/` committed) |
| ④ | **Compress abstract + honest positioning** | ★★ | ★ | ✓ **Complete** (reflected in Review 4) |
| ⑤ | **Human factual-equivalence annotation** (strengthens RQ1/ValidRemoval gold) | ★ | ★★ | ✗ (human annotators needed) |
| ⑥ | **Arabic/full9 weakness** mitigation/fairness analysis | ★★ | ★★ | △ (extractor code can improve; re-measuring improvement needs regenerating translation outputs) |
| ⑦ | **More documents ↑ · extractor diversity** (generalization breadth) | ★★ | ★★ | △ (additional translation runs needed) |

**Conclusion:** With this B2 integration, **Findings is effectively certain** and
**main-track moved from borderline to lean accept**. To lock in main acceptance, the most
effective remaining lever is **①′ (neural scaling)**, supported by ⑥ and ⑦ (AR/full9 weakness
mitigation and generalization breadth). Most require **stable GPU/API, additional translation
runs, and human annotation** first, so the path is to execute after securing author
resources. ③ and ④ are already reflected.

---

## Reproduction (numbers this review relies on)

```bash
cd code && pip install -e ".[dev]" && pytest -q          # 97 tests
python3 -m truthprint.cli selftest                        # P1–P4, L1–L3
python3 scripts/eval_multilingual.py                      # §Stage-2: reproduces from realmt_b2/
python3 scripts/eval_provenance.py                        # §Provenance: reproduces from realmt_b2/
python3 scripts/eval_paraphrase.py                        # RQ4/RQ7 + extended-lexicon defense
python3 scripts/eval_retrieval.py                         # ledger retrieval(+NLI) baseline
python3 scripts/eval_neural_defense.py --use-cache        # open-vocab neural defense (no key needed)
python3 scripts/eval_semantic_fp.py                       # contract-collision FP floor + crossover
```

Raw data (committed): `paper/results/realmt_b2/{01_source_items,02_transformations}.jsonl`
(800 items / 4,800 translations). Regenerated results:
`paper/results/{stage2_multilingual,provenance_realmt}.{md,json}`.
Other result files: `paper/results/{paraphrase,retrieval,neural_defense,semantic_fp}.md`
(+ `.json`), `neural_defense_cache.jsonl` (cache for reproduction without keys).
