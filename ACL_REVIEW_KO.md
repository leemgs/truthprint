# Truthprint Pre-Submission Mock Review for ACL

## One-Line Verdict

**If submitted as-is: Reject (roughly 2/5, confidence 4/5).** The problem framing and
structured invariant contract are interesting, but judged as an empirical ACL paper,
the core claim has not yet been validated by real multilingual generation, translation,
and paraphrase experiments. Current results are simulations of the coding layer and
closed-domain template experiments, which are insufficient to support the paper's own
claim of being "translation- and paraphrase-robust."

> This assessment is an internal mock review of the repository's current `paper/main.tex`,
> implementation, and reproduction scripts. The official ARR/ACL deadline, page limits,
> and checklist for a specific year must be reconfirmed in the official CFP at submission
> time.

## Expected Scorecard

| Item | Expected score | Assessment |
|---|---:|---|
| Originality / novelty | 3/5 | The combination of a typed invariant contract and an authenticated payload is a clear differentiator, but compared with semantic/AMR watermarking, new learning or inference algorithms are still weak |
| Technical soundness | 2/5 | The cryptographic and erasure-coding core is sound, but "semantic fidelity by construction" assumes a complete parser/validator and bypasses real NLP errors |
| Empirical soundness | 1–2/5 | The lack of results from real MT/LLMs/semantic parsers is the key weakness |
| Importance | 3–4/5 | Provenance after translation and paraphrasing is an important and timely problem |
| Excitement | 3/5 | Explicitly locking negation/quantity/attribution is interesting to NLP readers |
| Clarity | 3/5 | The problem and pipeline are clear, but the scope is broad and roadmap/plans are mixed in as if they were results |
| Reproducibility | 4/5 (Stage-1 only) | Code and fixed seeds exist and tests pass, but what reproduces is not final system performance |
| Overall | 2/5 | The idea is promising, but the end-to-end evidence required for ACL acceptance is missing |

## Strengths

1. **The problem is important and clear.** Reframing token-level watermark fragility
   under surface transformations as a separation between "invariant meaning" and
   "allowed realization choices" is good framing.
2. **The paper states its differentiation fairly accurately.** Defining admissibility
   with field-level typed predicates instead of embedding distance, and combining it
   with a MAC over the invariant digest, is sharper than claiming merely "better
   semantic similarity."
3. **Conservative failure handling is good.** Treating uncertain carriers as erasures
   rather than wrong bits, and abstaining when capacity is insufficient, matches real
   provenance system requirements.
4. **Some claims are reproducible.** Canonical digests, HMAC, keyed mapping, and GF(2)
   erasure decoding are implemented and unit-tested.
5. **Limitations are not hidden.** The paper states that Stage-1 is closed-domain and
   acknowledges wide-coverage semantic parsing as an open problem.

## Fatal Weaknesses (blocking acceptance)

### 1. The core result is a parameterized synthetic channel, not real translation

The EN→KO/HI numbers in the translation table are not carrier survival rates measured
on real translator outputs. `tau_tok` and `epsilon_inv` are set in advance and each
method's survival probability is **derived** by a method-specific formula. Therefore the
conclusion "token methods collapse, semantic methods survive" is a consequence of
assumptions put into the simulator rather than an experimental finding. In particular,
numbers such as SWAN 1.000 and Truthprint 0.972–1.000 do not reflect real parser errors,
naturalness, generation failures, or sentence alignment failures. Reviewers are likely
to see this as circular evaluation or a toy simulation.

**Required fix:** Use at least two real MT systems across at least three language pairs,
and run end-to-end from source generation through translation, re-parsing, and detection.
For each language pair, report real carrier survival, payload recovery, TPR at fixed FPR,
abstention, and semantic errors together.

### 2. The semantic frontend, the core of the proposed system, does not exist

The current linguistic layer is a rule-based closed-domain demo that handles two
carriers (active/passive voice, time-phrase position) and template factual sentences.
But the paper's broader claims depend on wide invariants—entities, semantic roles,
quantification, tense, modality, causality, attribution—and multilingual normalization.
If the real parser is wrong, two things happen:

- Meaning changed but is read as the same invariant → false attribution.
- Meaning preserved but read as a different invariant → MAC failure.

The assumption in the current theorems that `InvariantEq` and the validator are
complete does not solve this problem; it moves it into the success condition. Thus
"semantic fidelity by construction" is true as a **conditional proposition inside the
IR**, but is not a guarantee for real natural-language systems.

**Required fix:** Implement a real multilingual parser/SRL/AMR/LLM structured extraction
and measure per-invariant-field precision/recall and pre/post-transformation consistency
on a human-annotated gold set. The theorem names and abstract should also state the
condition "assuming sound invariant validation."

### 3. Baseline comparisons are not fair end-to-end comparisons

The baselines are not the original papers' actual generators/detectors but "faithful
reductions of detection statistics and signal placement." At the same time, only
Truthprint uses real template sentences and BLEU-1, while baseline quality is not
measured. Placing different levels of abstraction in one table cannot support claims of
superiority. SynthID-Text and KGW are different methods yet grouped in one row, making
attribution unclear.

**Required fix:** Run each baseline with its public official implementation or a widely
used toolkit on the same LLM, prompt, length, and decoding budget. Separate SynthID and
KGW. Compare against the closest semantic baselines such as SemStamp, SemaMark/SIR, and
SWAN on real attack outputs, and apply the same quality and latency metrics to all
methods.

### 4. The center of novelty still resembles a "design document"

Typed mutability, MAC, ECC, and erasure handling are individually reasonable, but each
component is known. Acceptance needs evidence that the combination creates a new system
property. Currently there is an explanation that each field is typed by mutability
compared with SWAN, but there are no real minimal-pair results showing where SWAN or
embedding methods fail and Truthprint succeeds.

**Required fix:** Build challenge sets for negation, number, temporal scope, modality,
attribution, and causal direction, and run these ablations:

- full Truthprint
- remove invariant validation
- remove MAC binding
- remove ECC/erasure
- embedding-only admissibility
- structure-only or AMR baseline

Show from these results how each component contributes to fidelity, robustness, and
forgery resistance.

### 5. ACL format is prepared, but submission readiness is not finished

The repository now has `paper/acl_main.tex` using the `acl` review option with author
information removed, and regeneration/synchronization checks from the canonical
manuscript are possible. However, the current length, broad background, roadmap, and
software architecture are likely to crowd out core experiments within the ACL body
budget. Page limits, limitations/ethics/responsible NLP checklist, and artifact
information for the actual submission year must also be confirmed.

**Required fix:** Keep the format checks on the anonymous ACL source but shorten the
background. Move "Prototype Roadmap," future-tense "Experimental Methodology," and the
detailed software skeleton to the appendix, and use the freed space for real experiments
and error analysis.

## Risk by Claim

| Current claim | Risk | Recommended phrasing / evidence |
|---|---|---|
| "language-independent IR" | High | Quantitative verification of the same predicate/role inventory in at least three typologically diverse languages |
| "translation-robust" | Very high | Limit to "designed for" until end-to-end detection results on real MT and round-trip/two-hop outputs exist |
| "paraphrase-robust" | Very high | Results across multiple LLMs/attack strengths and detector-guided adaptive attacks are needed |
| "semantic fidelity by construction" | High | Include the parser/validator soundness condition in the theorem and report human factuality alongside |
| "FPR bounded by 2^-tau" | Medium | Clearly separate MAC verification conditional FPR from the full pipeline's statistical FPR |
| "unforgeability" | Medium | State the nonce/key lifecycle, replay, splicing, and chosen-message/detection-oracle model, and add attack experiments |
| EU AI Act compliance framing | Medium–high | Limit to motivation so it does not read as a compliance guarantee; phrase legal interpretation cautiously |

## Minimum Experiment Package to Increase ACL Acceptability

### Data and generation

- Three or more domains (news / wiki-style factual explanation / technical documents),
  with enough documents per domain.
- EN, KO, HI as the minimum axes, plus ZH/AR if possible.
- Generate source texts with the same one or two public LLMs, fixing prompts and
  decoding conditions.
- Report capacity/abstention curves across document-length bins.

### Transformations and attacks

- Two real MT systems, round-trip, pivot translation.
- Two LLM paraphrasers × three strength levels.
- Summarization at 25/50/75% compression ratios.
- Sentence deletion/insertion/splicing and detector-guided adaptive rewriting.
- Attack success must include semantic preservation in addition to watermark removal;
  evaluate `ValidRemoval = removal AND semantic preservation`.

### Metrics

- TPR at 1%, 0.1%, 0.01% FPR with bootstrap 95% CIs.
- Authenticated full/partial payload recovery, BER, abstention rate.
- Per-field invariant precision/recall/consistency and human factual equivalence.
- Human fluency/preference evaluation; use LLM-as-judge only as a secondary metric.
- Latency, candidate rejection rate, carriers/sentence, minimum reliable length.
- Pareto curves by attack strength and semantic drift.

### Statistical design

- Document-level splits and paired bootstrap or permutation tests.
- Completely separate threshold calibration and final test sets.
- Multiple seeds, report mean ± CI; for 0/20,000 do not report only "0"—report the
  binomial confidence upper bound.
- Match the same false-positive operating point and text length across baselines.

## Recommended Paper Restructuring

1. **Introduction:** Problem, one-sentence core idea, condensed to three contributions.
2. **Related Work:** Only four groups—token, semantic, structured, cryptographic.
3. **Method:** IR contract, encoder, detector, explicit assumptions.
4. **Analysis:** Briefly state conditional fidelity, authentication, and capacity.
5. **Experimental Setup:** Real models, data, languages, attacks, baselines, statistics.
6. **Results:** Main robustness table, semantic fidelity, ablations, adaptive attacks.
7. **Error Analysis:** Parser failures, carrier shortages, per-language failure types.
8. **Limitations & Ethics:** Risks of false-positive use, access control, privacy, false accusations.

## Sharper Example Contribution Statements

The previous seven contribution bullets were too many and mixed design, plans, and
implementation. The manuscript condensed them into three categories (method,
conditional analysis, Stage-1 evidence/protocol).

1. **Method:** "We formulate semantic watermark carriers as key-dependent
   realization choices constrained by a typed, field-level invariant contract."
2. **Guarantee:** "Conditioned on sound invariant extraction and validation,
   encoding preserves protected fields; invariant-bound authentication separates
   provenance verification from statistical detectability."
3. **Evidence:** "Across real multilingual translation and paraphrase pipelines,
   we evaluate robustness, semantic fidelity, capacity, and adaptive removal against
   token-, embedding-, and AMR-based baselines."

The third sentence can be used only after those experiments are actually performed.

## Recommended Decision

- **Submit immediately at the current deadline:** Not recommended. Even if format
  issues are fixed, rejection is likely because core experimental validation is absent.
- **Limited improvement in 4–8 weeks:** Possible as a workshop/demo/system
  demonstration, but main-track ACL competitiveness remains low.
- **Submit after an end-to-end multilingual frontend + real baseline experiments:**
  Recommended. In that case, even with novelty around 3/5, the combination of
  importance, empirical soundness, and reproducibility could aim for borderline accept
  or better.

## Final Priorities

1. Implement a real multilingual end-to-end system.
2. Fair comparison with real official baselines.
3. Semantic-field challenge set and ablations.
4. Adaptive attacks, replay/splicing, parser error analysis.
5. Scope reduction and ACL format/anonymization.

The most important message is simple. **The manuscript's strength is a good idea and a
clear system contract; its greatest flaw is the lack of evidence that the contract holds
in real natural-language pipelines.** For ACL acceptance, real end-to-end evidence comes
before more explanation.

## Changes Applied to the Manuscript in Response to This Review

- Prepared an anonymous manuscript in ACL review format and a synchronization check
  against the canonical source.
- Limited translation/paraphrase robustness throughout the abstract and body to a
  design objective to be validated later, rather than an empirical result.
- Condensed contributions into three items separating the proposed method, conditional
  analysis, and Stage-1 evidence actually obtained.
- Removed wording suggesting the cryptographic tag bound guarantees the system FPR of
  the statistical fallback detector, and stated that held-out calibration is separately
  required.
- Limited the EU AI Act to research motivation rather than a compliance guarantee or
  legal interpretation.
- Marked the synthetic baseline table as a diagnostic simulation and noted it must not
  be cited as performance comparison with real models or official baselines.

These edits reduce overclaiming and submission-format risk but do not resolve the core
empirical gaps in items 1–4 above. Therefore the current mock verdict remains Reject,
and the score should not be raised through wording changes alone without real
multilingual end-to-end experiments.
