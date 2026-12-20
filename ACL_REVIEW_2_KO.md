# Truthprint ACL Mock Review 2: Theory, Security, and Empirical Perspectives

## Overall Assessment

**Verdict: Reject (2/5), confidence 5/5.** More than the first review, this review
scrutinizes the logical link between claims and evidence rather than the appeal of the
idea. The typed invariant contract is a useful design principle and the MAC/ECC
combination is reasonable, but the current paper is closer to a system specification
and a proof of concept for the coding core than to an evaluation of a completed NLP
watermarking system. It lacks the key evidence required at ACL main conference: real
generation quality, multilingual parser accuracy, post-transformation detection, and
fair baseline comparisons.

## Scores and Rationale

| Evaluation axis | Score | Rationale |
|---|---:|---|
| Contribution | 3/5 | Field-level contract framing for meaning preservation is useful, but the NLP frontend is not implemented |
| Technical soundness | 2/5 | The conditional theorems are reasonable, but the key condition—validator soundness—is unverified |
| Novelty | 2.5/5 | System novelty from combining mutability typing, MAC, and ECC with existing semantic/structured watermarking; no new learning or decoding algorithm |
| Experiments | 1/5 | Synthetic erasure and closed templates alone cannot judge real MT/LLM robustness |
| Clarity | 4/5 | Limitation disclosure improved, but the body contains excessive roadmap and future experiments |
| Reproducibility | 4/5 (core only) | The coding and cryptographic layers reproduce, but the paper's central NLP claims are not reproducible yet |

## Strengths

1. **Treats failure as erasure.** The conservative design that does not force an
   uncertain carrier into a bit suits real provenance systems.
2. **Promising separation of authentication and statistical detection.** Verifying a
   MAC after payload recovery can make provenance claims clearer than a similarity score.
3. **Specific meaning-error types.** Treating negation, number, temporal scope,
   modality, attribution, and causal direction as separate fields well exposes the blind
   spots of generic embedding similarity.
4. **Reproducible core.** Canonicalization, keyed mapping, GF(2) erasure decoding, and
   truncated HMAC are provided as a runnable artifact.

## Major Criticisms

### 1. The theorem's strongest assumption is the research problem itself

Protected-field fidelity assumes a sound parser/validator. However, a sound frontend
that recovers negation, scope, and attribution identically after translation and
paraphrasing is exactly the NLP problem that must be solved. A proposition under this
assumption shows internal IR consistency, not factual preservation of natural-language
output.

**Required experiment:** Report per-field extraction precision/recall, pre/post
consistency, and human factual equivalence, and show fidelity–coverage curves by parser
confidence. Do not collapse the whole sentence into one accuracy; separate polarity,
number, time, attribution, and causality.

### 2. How the detector obtains the nonce is undefined

The reference API takes the nonce as detector input. In real text, the nonce must be
known first to invert the keyed carrier mapping, so a protocol is needed: out-of-band
lookup or candidate nonce search? As the number of candidate key–nonce pairs grows, tag
verification opportunities and system FPR also grow.

**Required fix:** Specify nonce discovery, key rotation, registry retention, and
collision/reuse policies, and evaluate latency and false-positive budget by candidate
count.

### 3. Forgery, replay, and splicing are mixed in the security game

Replaying a valid existing document is not MAC forgery. Splicing an authenticated
paragraph into another document also means different things for document-level and
paragraph-level provenance. The fresh-tuple condition in the theorem covers only
forgery, so deployment claims must not be read more broadly.

**Required fix:** Define separate games and metrics for (a) fresh-payload forgery,
(b) exact replay, (c) paragraph splicing, and (d) detector-oracle removal. Ablate
alternatives including paragraph ID and document root binding.

### 4. The tag bound is not end-to-end FPR

$2^{-\tau}$ is the probability that a single independent candidate passes the idealized
tag check. If the parser searches over multiple candidate payloads, nonces, and keys, a
union-bound trial count is needed. The statistical fallback is an entirely different
calibration problem. Re-adding a blind-guessing term to the MAC's EUF-CMA advantage may
double-count the same risk.

**Applied fix:** Revised the manuscript to separate the fresh-payload EUF-CMA reduction
from the ideal-PRF candidate bound, and to state that the guessing loss is already
included in the EUF-CMA advantage.

### 5. Novelty must be demonstrated through interaction, not components

Typed schema, MAC, ECC, and semantic carriers are each known ideas. Novelty must
therefore be shown as a new Pareto improvement created by the combination. That
interaction has not been verified on real text.

**Required ablations:** Compare full model, no validator, embedding-only validator, no
invariant binding, no ECC, no erasure abstention, and structure-only baseline under the
same generation budget and fixed FPR.

### 6. The diagnostic baseline table should be deleted or moved to the appendix

Setting token replacement parameters large and observing token proxies collapse is a
direct consequence of the channel definition. Even with a clear disclaimer, readers may
mistake the numbers for real baseline performance. In particular, only Truthprint
reports real-sentence BLEU while other methods' quality is unmeasured, so it is not fair
as a main result table.

**Recommendation:** Mention the simulator only as a one-sentence regression test in the
body and move the numeric table to the appendix/artifact. Use the freed space for a
claim–evidence table and real error cases.

## Minimum Requirements for ACL Submission

1. End-to-end results with two real LLMs, two MT systems, and at least three language pairs.
2. Official or author-validated baseline implementations under the same generation/quality budget.
3. Document-level held-out calibration and bootstrap confidence intervals for TPR at 0.1%/0.01% FPR.
4. A semantic-field challenge set and human-annotated frontend evaluation.
5. Experiments on replay, splicing, adaptive removal, and nonce search.
6. Full component ablations and capacity/abstention/length curves.

## Manuscript Changes Reflected

- Added a claim–evidence table distinguishing demonstrated, conditional, and not established.
- Fixed the EUF-CMA theorem's fresh-forgery formulation to avoid double-counting blind guessing.
- Separated the per-candidate tag bound from end-to-end FPR/calibration.
- Disclosed that the nonce is given to the reference API out-of-band, and added deployment
  requirements for nonce resolution, replay, and splicing.

These changes make the logical scope more accurate but create no new experimental
evidence. Therefore the current verdict stands.
