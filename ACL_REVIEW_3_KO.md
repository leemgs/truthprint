# Truthprint ACL 2027 Mock Review 3 — Final Assessment from the ARR Review-Form Perspective

> This document is a third mock review written from the perspective of an ACL 2027 / ARR
> reviewer, targeting the repository's current `paper/acl_main.tex` (synchronized body of
> `paper/main.tex`), reference implementation (`paper/reference/`, `code/`), and
> reproduction scripts. Where the first two reviews ([`ACL_REVIEW_KO.md`](ACL_REVIEW_KO.md),
> [`ACL_REVIEW_2_KO.md`](ACL_REVIEW_2_KO.md)) focused on "empirical readiness" and
> "theory/security scope," this review re-judges the paper along the **ARR official review
> form axes (Soundness / Excitement / Reproducibility / Overall)** and specifically clarifies
> **"what the real identity of this paper is, and which track could accept it under that
> identity."** Final deadlines, page limits, and the Responsible NLP checklist should be
> reconfirmed in the official CFP at submission time.

---

## 0. One-Line Verdict (Meta-Review Summary)

**If the current manuscript is submitted to the ACL 2027 main track as a long paper: Weak
Reject (Overall 2.5/5, Confidence 4/5).** However, this does not mean "a bad paper" so much
as **"the track is mismatched."**

- The paper's actual contribution is not a *new empirical SOTA system* but **(a) a design
  frame—a typed invariant contract dedicated to watermarking—(b) reproducible verification
  of the contract's cryptographic and erasure-coding core, and (c) preregistration of a
  falsifiable evaluation protocol**.
- Under this identity, the paper is an **honest, well-crafted design + verified-core +
  protocol paper** with decent completeness. The problem is that the abstract, title, and
  tables still lead readers to expect a "translation- and paraphrase-robust system," and
  main-track reviewers demand end-to-end evidence for that expectation.
- **Path judgment:**
  - *With real multilingual end-to-end experiments attached* → could enter main-track borderline accept territory.
  - *Without experiments, in the current form* → **Findings of ACL** or **TrustNLP / watermarking
    workshops** are much more accurate tracks, where it is competitive for acceptance.

That is, what the author must choose in the rebuttal is not "adding more numbers" but either
**keeping the paper's contract intact and honestly aligning the track/framing, or filling in
real experiments**—one of the two.

---

## 1. Paper Summary (Reviewer's Summary)

The paper proposes *Truthprint*, a semantic IR dedicated to watermarking, aiming to carry
LLM-generated-text provenance in the **meaning layer** rather than the token surface. The
core idea is to lock the truth-conditional content of a sentence (entities, predicates,
semantic roles, polarity, quantity, time, attribution, etc.) into a **locked invariant**, and
use only meaning-preserving realization freedom (tense, clause packaging, discourse
connectives, word order, etc.) as **carriers** to embed payload symbols under a secret key.
The payload is authenticated as `p = m ∥ MAC_K(m ∥ n ∥ h_I)` and protected by a GF(2) erasure
code; detection runs as re-parse → invariant normalization → reverse keyed mapping (uncertain
carriers become erasures) → ECC decode → MAC verification.

Contributions are condensed into three: (1) a method as a field-level mutability contract;
(2) conditional analysis explicitly assuming validator soundness (protected-field fidelity,
EUF-CMA reduction for fresh-payload unforgeability, per-test tag acceptance probability
2^-τ); and (3) reproducible Stage-1 evidence (cryptographic/coding core P1–P4, closed-domain
language round trip L1–L3) and a falsifiable evaluation protocol. The paper explicitly
classifies multilingual translation/paraphrase robustness as **"Not established"** and
repeatedly states that the translation table is a **diagnostic simulation**, not real
translation.

**Verification result (run directly by the reviewer):** The reference implementation and the
paper's table numbers agree. `truthprint selftest` PASS, P1–P4 reproduce in
`truthprint_poc.py` (0 false positives in 20,000 docs, per-test bound 2.33×10⁻¹⁰), and Table
V/VI numbers reproduce in `eval_baselines.py`. Within the scope the paper claims to have
"measured," reproducibility is actually high.

---

## 2. Scores by ARR Axis

| ARR axis | Score | Rationale |
|---|---:|---|
| **Soundness** | 3.0/5 | The conditional theorems are mathematically sound and core verification reproduces. However, the central value proposition ("putting signal in the meaning layer makes it robust to translation and paraphrasing") is not yet **proven on a natural-language pipeline**, and the strongest assumption (validator/parser soundness) is equivalent to the open research problem. |
| **Excitement** | 3.5/5 | Explicating "what must never change" as typed predicates instead of embedding distance, and authenticating provenance with a MAC, is fresh to both NLP and security readers. However, excitement is offset by the lack of evidence that "this actually works." |
| **Reproducibility** | 4.0/5 (core only) | Fixed seeds, standard library only, CI, and CLI reproduction commands—the reviewer successfully reproduced it. However, what reproduces is the coding/cryptographic core, not the system performance promised by the title. |
| **Novelty** | 2.5/5 | The combination of typed mutability + MAC + ECC + erasure is valid system-level novelty, but each element is an existing construct, and the combination's new Pareto improvement has not been **demonstrated on real text**. |
| **Clarity** | 3.5/5 | Honesty devices—claim–evidence table, conditional theorem labels, diagnostic-simulation disclaimer—are excellent. However, the main text contains excessive roadmap, software skeleton, and future-tense methodology, crowding out core analysis/evidence. |
| **Overall** | **2.5/5** | Good idea + honest writing + reproducible core. But the lack of end-to-end evidence required by the main track is decisive. |

---

## 3. Summary of Strengths

1. **Accurate problem reframing.** The structural mismatch diagnosis—"provenance claims
   persistence of content identity, but carriers depend on language-specific lexical
   choices"—is compelling and fits He et al. (2024)'s cross-lingual erasure results.
2. **Conservative failure handling (erasure-first) is practically right.** Uncertain carriers
   are recorded as erasures rather than wrong bits, and the system abstains instead of
   attributing when capacity is insufficient. The safer direction required for provenance
   systems (no attribution rather than wrong attribution) is built into the design.
3. **Treats provenance as authentication, not statistical similarity.** Binding the payload
   to the invariant digest via `MAC_K(m ∥ n ∥ h_I)` makes "MAC verification" rather than
   "high embedding similarity" the attribution condition, making provenance claims far more
   defensible.
4. **Honesty infrastructure is exemplary.** The Claim–Evidence table separates Demonstrated /
   Conditional / Not established, and the diagnostic simulation is explicitly marked "do not
   use for ranking." This preempts overclaiming common in recent watermarking papers.
5. **Reproducibility is actually confirmed.** The reviewer reproduced P1–P4, L1–L3, and Table
   V/VI with standard Python alone, matching the manuscript. Artifact completeness is above
   average for the field.
6. **Mature threat model.** The Kerckhoffs assumption, separation of replay/splicing/nonce
   discovery/detector-oracle, and definition of ValidRemoval = (removal ∧ semantic
   preservation) earn trust from security reviewers.

---

## 4. Summary of Weaknesses (in order of blocking acceptance)

### W1. The central value proposition is unverified on natural language—and that verification is the paper's hard problem (fatal)
The protected-field fidelity theorem assumes a "sound parser/validator." But building a sound
frontend that accurately recovers negation scope, attribution, and quantity after translation
and paraphrasing is exactly the problem this paper claims to solve. Thus the current theorem
proves **IR internal consistency**, not factual preservation of natural-language output. A
main-track reviewer will read it as "moving the assumption into the success condition."
→ *Needed:* per-field extraction P/R, pre/post consistency, human factual equivalence, and
fidelity–coverage curves by parser confidence. Never collapse polarity/number/time/
attribution/causality into one accuracy.

### W2. The key table (translation robustness) is derived simulation, not measurement (fatal)
The EN→KO/HI numbers in the transformed-channel table are **formula-derived** after setting
`τ_tok` and `ε_inv` first. Even though the paper states this honestly, placing the table in
the main-result position creates a high risk that reviewers/readers misread it as real
performance. "Tokens collapse, semantics survive" is a direct consequence of the channel
definition, not an experimental discovery.
→ *Recommendation:* Move the numeric table to the **appendix/artifact** and leave only a
one-sentence pointer in the body calling it a "simulator regression test." Use the freed
space for claim–evidence and real error cases.

### W3. No fair end-to-end baseline comparison (fatal)
Baselines are signal-placement proxies rather than the original papers' actual
generators/detectors, and only Truthprint reports real sentences and BLEU. Placing different
abstractions in one table cannot support superiority claims. Grouping KGW and SynthID into
one category also blurs attribution.
→ *Needed:* Run via public toolkits such as MarkLLM or official implementations with the
same LLM, prompt, length, and decoding budget; compare against SemStamp/SIR/SWAN/DEW on real
attack outputs; apply the same quality/latency metrics to all methods.

### W4. Novelty reads as a list of components rather than interaction (major)
Typed schema, MAC, ECC, and semantic carriers are each known ideas. For acceptance, the
"new property created by the combination" must be shown with minimal pairs. There are no real
results showing a phenomenon where SWAN/embedding fails and Truthprint succeeds.
→ *Needed:* Challenge sets for negation/number/temporal/modality/attribution/causal, plus
ablations (full / no-validator / embedding-only validator / no-MAC-binding / no-ECC /
structure-only) under the same FPR and generation budget.

### W5. System-level FPR and nonce resolution protocol (major)
2^-τ is only the tag-pass probability for an idealized single candidate; if the parser
searches multiple payloads, nonces, and keys, a union-bound trial count is needed. The paper
separates this in the text, but **actual latency and FPR budget by the number of candidate
key–nonce pairs** are unmeasured. The assumption that the nonce is out-of-band also lacks a
quantitative evaluation of deployment realism (registry / time-bucket search).
→ *Needed:* Nonce discovery cost, key rotation/retention, and system FPR curves versus
candidate count.

### W6. ACL format and page budget mismatch (format, but substantive)
The current body includes broad background, a Prototype Roadmap, a detailed software
skeleton, and future-tense Experimental Methodology, and is likely to greatly exceed the ACL
8-page body budget.
→ *Recommendation:* Move roadmap, architecture, data-model listing, and diagnostic
simulation table to the appendix, and reorganize the body as (problem → contract → encoder/
detector → conditional analysis → available Stage-1 evidence → real experiments). Use the
freed space for measured results.

### W7. "language-neutral / translation-robust" vocabulary still over-sets expectations (moderate)
The title was softened to "Designing …" and the body disclaimer is thorough, but
"translation robustness" and "language-neutral" wording in the abstract, keywords, and table
captions still pull reviewer expectations toward measured results.
→ *Recommendation:* Consistently limit these to *design objective / intended interface* in
the abstract, and state once more within the abstract that "the current frontend is
closed-domain English templates."

---

## 5. Comments, Suggestions, Questions (to the Authors)

- **Q1 (track choice):** Please clarify in the rebuttal whether the authors intend (a) to add
  end-to-end experiments and pursue main-track SOTA, or (b) to keep the current
  design+verification+protocol identity and target Findings/workshops. The two paths require
  different documents.
- **Q2:** L2 says 19/64 carriers were erased; was this erasure rate *measured* on real
  rewrites or injected? If measured, disclose the rewrite rule set and its representativeness.
- **Q3:** If `InvariantEq` is decided symbolically on hard fields, can you quantify the
  effect of misclassification on soft invariants (emphasis, pragmatic implicature) on fidelity
  and capacity?
- **Q4:** Can you present at least one minimal pair against SWAN (AMR carrier) on real
  sentences? Give a concrete X for "mutability typing catches X that SWAN misses."
- **Suggestion:** Put the claim–evidence table near the front (right after the Introduction)
  and cross-link every theorem/table caption to a row of that table to greatly reduce
  misreading risk.
- **Suggestion:** If the diagnostic simulation table remains, start its caption with "This
  is a simulator regression test, not a method comparison" to block misreading at first glance.
- **Minor:** `selftest` CLI uses 5,000 docs (bound 6.0×10⁻⁴), while `truthprint_poc.py` uses
  20,000 docs (bound 1.5×10⁻⁴). A footnote explaining the difference between the body number
  (20,000) and the CLI default would avoid confusing reproducers.

---

## 6. Reproducibility (Summary of Reviewer Run Log)

| Item | Result |
|---|---|
| `truthprint selftest` | PASS (P1–P4, L1–L3) |
| `paper/reference/truthprint_poc.py` | Reproduces P1–P4: 0 false positives in 20k docs, per-test bound 2.33×10⁻¹⁰ |
| `code/scripts/eval_baselines.py` | Reproduces Table V/VI numbers |
| Reference implementation ↔ paper tables | **Match** |

→ Reproducibility within the scope the paper explicitly claims to have "measured" is
excellent. This alone cannot justify acceptance, but it strongly supports honesty and could
qualify for an artifact badge at camera-ready.

## 7. Ethical Concerns

No explicit concerns (synthetic templates; no personal data, human subjects, or model
inference). The Ethics section already addresses false-positive misuse, false accusation,
dual use, and excluding personal data from the payload. Citing the EU AI Act only as
motivation, not as a compliance guarantee, is also appropriate.

---

## 8. Minimum Experiment Package Toward Acceptance (main-track path)

1. End-to-end generation→translation/paraphrase→re-parsing→detection with two real LLMs +
   two MT systems + at least three language pairs (EN/KO/HI axes, plus ZH/AR if possible).
2. Official/validated baseline implementations under the same generation/quality budget;
   separate KGW and SynthID.
3. Document-level held-out calibration, TPR@{1, 0.1, 0.01}%FPR + bootstrap 95% CIs.
4. Per-field challenge set + human factual-equivalence frontend evaluation.
5. Replay/splicing/adaptive removal/nonce-search experiments and system FPR/latency curves.
6. Full-component ablations and capacity/abstention/length curves.

## 9. Minimum Edits to Improve Acceptance Chances Without New Experiments (Findings/workshop path)

- Move the diagnostic simulation table to the appendix; keep one pointer sentence in the body.
- Move roadmap and software skeleton to the appendix; reorganize the body to fit the 8-page budget.
- Consistently limit robustness/language-neutral vocabulary in the abstract, keywords, and
  captions to design objectives.
- Move the claim–evidence table near the front and cross-reference it from all sections.
- Adjust the title subtitle closer to "a design and verified coding core with a falsifiable
  evaluation protocol" to fix the identity on the first line.

---

## 10. Final Recommendation

- **ACL 2027 main, long paper, current state:** Reject / Weak Reject. The reason is not
  quality but **the evidence–claim gap and track mismatch**.
- **Findings of ACL or TrustNLP/watermarking workshop, current state + §9 edits:** Acceptable.
  An honest design frame + reproducible core + preregistered protocol match those tracks'
  values.
- **ACL 2027 main + §8 experiments:** Can enter Borderline Accept or above. Even with
  novelty around 2.5/5, the combination of importance, empirical soundness, and
  reproducibility secures competitiveness.

The key message is the same as the previous two reviews, one step further: **this paper's
flaw is not "too little explanation" but "too little evidence," and at the same time
"misplaced identity."** If the authors fill in real experiments (→ main) or honestly
reposition the identity (→ Findings/workshop), acceptance is realistic on both paths. Trying
to raise the main-track score by polishing wording alone is not advised.
