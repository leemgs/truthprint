# Truthprint ACL 2027 Mock Review 4 — Review Panel Simulation (accept/publish perspective)

> This is the fourth mock review, simulating an ACL 2027 review panel (3 reviewers + Area
> Chair). It reflects changes made after the first three reviews
> ([`ACL_REVIEW_KO.md`](ACL_REVIEW_KO.md), [`ACL_REVIEW_2_KO.md`](ACL_REVIEW_2_KO.md),
> [`ACL_REVIEW_3_KO.md`](ACL_REVIEW_3_KO.md)) — paraphrase/adaptive evaluation (RQ4/RQ7),
> extended-lexicon defense, ledger retrieval (+NLI) baseline, real LLM open-vocabulary
> neural defense, and abstract compression/honest positioning — against the **current
> `paper/acl_main.tex` (synchronized with `paper/main.tex`)**. Since the goal is
> **accept/publish** rather than "submission," it lists each reviewer's score together with
> **the levers that decide acceptance** in priority order. Final deadlines, page limits, and
> the Responsible NLP checklist must be reconfirmed in the official CFP at submission time.

---

## What Changed Since the Previous Review (ACL_REVIEW_3)

- **Filled the paraphrase ≠ translation axis with measurements.** Benign meaning-preserving
  paraphrase authentication TPR 1.000 (RQ4), and schema-aware adaptive attack ValidRemoval
  (Eq. validremoval) reported against an oracle (RQ7). (`paper/results/paraphrase.md`)
- **Quantitative answer to "why not just store and retrieve?" (W1).** Under the same ledger
  assumption and id-addressed verification, retrieval rejects 0.047 / retrieval+NLI (proxy)
  0.061 of tampers vs. typed meaning-digest 1.000; only an oracle NLI reaches 1.000, and it
  has no field localization or keyed tag. (`paper/results/retrieval.md`)
- **Completed adaptive-attack defense in three stages.** Closed lexicon (broken) → extended
  lexicon (defends seen, held-out broken) → **real open-vocabulary neural (Llama-3.3-70B)
  defends even held-out** (held-out novel ValidRemoval 1.000→0.100, CIs disjoint; benign and
  tamper 1.000). (`paper/results/neural_defense.md`)
- **Honest positioning.** Reframed the abstract (~470→~230 words), conclusion, and keywords
  as "ledger-based authenticated semantic provenance (not an in-text watermark)" and stated
  the contract-collision FP floor.

→ The previous panel's biggest deduction ("closed-lexicon toy; the core relies on
undemonstrated neural") is **substantially mitigated**.

---

## Reviewer 1 — Empirical NLP (values real-world validity)

Showing the mechanism with real LLM extraction (neural ①) is clear progress. However, that
measurement is **N=10, one model, one (closed) domain**, so it is a "proof of mechanism,"
not a "result." The surviving meaning-digest still lives only on template facts, and
paraphrase is rule-based (not a real paraphraser).

- **Soundness 3.5 / Excitement 3.0 / Reproducibility 4.5 / Overall 3.0 (upper Findings /
  lower main boundary) / Confidence 4**
- Acceptance condition: **scale up neural defense (N↑, multiple models, open domain)** and
  expand to real LLM outputs/paraphrasers.

## Reviewer 2 — Watermarking & Security (values threat model and positioning)

The retrieval baseline + neural defense have made the positioning argument solid, and the
honest abstract reframing reduced overclaiming concerns. The division of labor—the typed
contract provides **tamper localization + keyed tag** over similarity/retrieval, and the LLM
supplies open-vocab coverage—is persuasive. Remaining deduction: the operative FP floor is
contract collision (closed-domain 5.2×10⁻³), so the 2⁻ᵗᵃᵘ guarantee is decorative on
low-entropy text — contract-entropy measurements on open/short text are needed.

- **Soundness 3.5 / Excitement 3.5 / Reproducibility 4.5 / Overall 3.5 (lean accept) /
  Confidence 4**

## Reviewer 3 — Theory & Methodology (evaluates rigor and honesty)

Beyond claim–evidence discipline, conditional theorems, honest negatives, and CIs, the
narrative is now complete: "attack → fixed-lexicon defense → held-out exposes its limit →
open-vocab neural resolves it." The conceptual contribution (typed mutability contract) and
fourfold empirical work (C1–C3 / matched-FPR / retrieval / neural) are strong. Deductions:
the theoretical share of the failing realization-carrier is still somewhat large, and the
scale is small.

- **Soundness 4.0 / Excitement 3.5 / Reproducibility 4.5 / Overall 3.5 (accept-leaning) /
  Confidence 3**

## Area Chair — Meta-review & Decision

The three reviews converge: honesty, reproducibility, and conceptual novelty are at the
acceptance bar, and the neural ① measurement shifted "toy limitation" to "mechanism shown,
only scale remains." However, to clearly clear the main-track impact bar, that measurement
must be **scaled into a "result"** and one more real-data axis filled.

- **Decision: strong accept at Findings of ACL / true borderline on main track (can move up).**
  (Up from "Findings likely / main reject-leaning" previously.)

---

## Path to Accept — Updated Priorities (remaining levers)

| # | Action | Impact | Cost | Feasible in this environment? |
|---|---|---|---|---|
| ①′ | **Scale neural defense:** N=10→hundreds, multiple models (translator ≠ extractor), open domain | ★★★ | ★★ | ✗ (stalled by OpenRouter rate limits; needs stable GPU/API) |
| ② | **RQ4/RQ7 with a real LLM/DIPPER paraphraser** (replacing rule-based) | ★★ | ★★ | △ (generation needs API + semantic-preservation judgment needs human/oracle → combine with ⑤) |
| ③ | **real-MT provenance scale / narrower CIs** (more documents and languages) | ★★ | ★ | ✗ (NLLB outputs not in repo; author GPU/Kaggle needed first) |
| ④ | **Compress abstract + honest positioning** | ★★ | ★ | ✓ **Complete** (reflected at the time of this review) |
| ⑤ | **Human factual-equivalence annotation** (strengthens RQ1/ValidRemoval gold) | ★ | ★★ | ✗ (human annotators needed) |
| ⑥ | **Arabic weakness** mitigation/fairness analysis | ★ | ★★ | △ (lexicon code can improve, but re-measuring the improvement needs NLLB outputs) |

**Conclusion:** In the current state, **Findings is close to certain and main-track is an
upward-movable borderline.** To secure main acceptance, **①′ (scaling neural defense into a
result)** is most effective, supported by ② and ③. Most of these require **stable GPU/API,
NLLB outputs, and human annotation** first, so the path is to execute after securing author
resources. ④ is already reflected.

---

## Reproduction (numbers this review relies on)

```bash
cd code && pip install -e ".[dev]" && pytest -q          # 94 tests
truthprint selftest                                       # P1–P4, L1–L3
python3 scripts/eval_paraphrase.py                        # RQ4/RQ7 + extended-lexicon defense
python3 scripts/eval_retrieval.py                         # ledger retrieval(+NLI) baseline
python3 scripts/eval_neural_defense.py --use-cache        # open-vocab neural defense (no key needed)
```

Result files: `paper/results/{paraphrase,retrieval,neural_defense}.md` (+ `.json`),
`neural_defense_cache.jsonl` (cache for reproduction without a key).
