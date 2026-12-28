# Presentation Materials — Truthprint

This directory contains slide decks for presenting the Truthprint research to different
audiences.

## Files

| File | Language | Format | Audience |
|---|---|---|---|
| `truthprint_presentation_ko_20260723.pptx` | Korean | 12-slide deck | Team / internal sharing |
| `truthprint-poster-en-1page.pptx` | English | 1-page poster (40 × 30 in) | Conference / research venue |

---

## `truthprint_presentation_ko_20260723.pptx` — Korean-language presentation deck

**Purpose:** Internal sharing and team briefing on the Truthprint research idea.

### Slide outline

| # | Section | Key message |
|---|---|---|
| 1 | Title | AI-generated text provenance watermarking that cannot be erased by translation or paraphrasing |
| 2 | Why it matters | EU AI Act Article 50 regulation / model-collapse risk / limits of existing methods |
| 3 | Core idea | Carve the watermark into 'meaning (invariants)', not tokens |
| 4 | How it works | Five-step encoding + five-step detection pipeline |
| 5 | Why it is robust | Translation/paraphrase recovered by ECC; meaning damage blocked by MAC failure |
| 6 | Formal guarantees | Thm. 1 unforgeability, Thm. 2 false-positive bound 2⁻ᵗᵃᵘ, Prop. 2 erasure cliff |
| 7 | Implementation and verification | P1–P4 + L1–L3 properties, 18/18 tests pass, fine-grained erasure cliff (42%→100%, 50%→29%) + comparison with 4 baselines |
| 8 | Difference from existing methods | Measured translation robustness: token-level marks (SynthID/KGW, DEW-row token proxy) collapse at TPR 0.00–0.02 vs. meaning-layer methods (SemStamp·SWAN·Truthprint) survive; only Truthprint authenticates (MAC; the DEW row is a simulator proxy, not the published Dual-Embedding Watermarking) |
| 9 | Practicality | No LLM retraining needed, inline/asynchronous deployment, per-paragraph localization |
| 10 | Limitations and roadmap | Stage-1-limited parser / higher-arity carriers / multilingual interlingua extension |
| 11 | References | List of key references |
| 12 | Q&A | — |

---

## `truthprint-poster-en-1page.pptx` — English one-page research poster

**Purpose:** Designed for conference poster sessions (single 40 × 30 in slide,
three-column layout, navy + teal palette).

### Poster sections

| Column | Sections |
|---|---|
| Left | (1) Provenance is now a compliance property — (2) Core idea: lock meaning, carry signal in realization — (3) Worked example |
| Center | (4) Encoding & detection pipeline — (5) Formal guarantees — (6) Measured recovery cliff (fine resolution) |
| Right | (7) Verified implementation results — (8) Measured translation robustness vs. baselines — (9) Deployment path & open problems |

### Verified results shown

| Property | Result |
|---|---|
| P1 | Exact payload recovery + valid MAC with 28/96 carriers erased |
| P2 | Flipping a locked field (polarity) breaks attribution |
| P3 | 0 / 20,000 false positives at τ = 32 (bound 2.3 × 10⁻¹⁰) |
| P4 | Keyed map is invariant-bound: 43/96 options differ across documents |
| L1–L3 | Sentence-string round-trip: fidelity, recovery (19/64 erased), tamper detection |
| Tests | 18/18 unit tests pass |

### Measured translation robustness (poster section 8)

Under a shared Stage-1 channel (EN→KO, TPR @ 1% FPR), token-level marks collapse
while semantic-layer marks survive — reproduced from `code/scripts/eval_baselines.py`:

| Method | Signal layer | TPR |
|---|---|---|
| SynthID-Text/KGW | token identity | 0.02 |
| DEW-row proxy | edit-aligned token | 0.00 |
| SemStamp | sentence embedding | 0.99 |
| SWAN | AMR / meaning | 1.00 |
| **Truthprint** | **invariant + MAC** | **1.00** (only one that authenticates) |

---

## Relation to other materials

| Directory | Relation |
|---|---|
| [`paper/`](../paper/) | Full manuscript with formal proofs backing the poster's claims |
| [`code/`](../code/) | Reference implementation that produced the P1–P4 / L1–L3 numbers |
| [`docs/`](../docs/) | English-language public homepage built from this presentation content |
| [`patent/`](../patent/) | Patent application preparation materials |
