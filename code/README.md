# Truthprint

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

> This repository is shared in the spirit of *Hongik Ingan* ("benefit all
> humankind"): it is a reference implementation to help researchers reproduce,
> critique, and build on the idea. It is research-grade, not a turnkey
> production system.

[![ci](https://github.com/leemgs/truthprint/actions/workflows/ci.yml/badge.svg)](https://github.com/leemgs/truthprint/actions/workflows/ci.yml)
[![python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## Why this matters

The EU AI Act (Regulation (EU) 2024/1689), Article 50, requires providers of
generative systems to mark synthetic outputs — **text included** — in a
*machine-readable* format that is *detectable* as AI-generated, effective
August 2026. A mark that is machine-readable yet trivially erased by
translation or paraphrasing does not meet that intent. Truthprint targets
exactly this gap: a durable, authenticated provenance mark.

## Key properties

| Property | What it means | Where |
|---|---|---|
| Semantic fidelity by construction | Watermarking never alters locked meaning; carriers with no valid realization become erasures | `invariants`, `linguistic` |
| Unforgeability | Forging attribution reduces to forging the MAC (HMAC-SHA256) | `payload` |
| Bounded false positives | Cryptographic FP rate ≤ 2⁻ᵗᵃᵘ (0 observed over 20k trials at τ=32) | `payload`, `tests` |
| Erasure resilience | Full payload recovery up to a code-rate-dependent erasure cliff | `coding` |
| No global carrier rule | Keyed map is bound to (key, invariant digest, nonce) | `carriers` |

---

## Repository layout

```
truthprint/
├── truthprint/            # the package (standard-library only)
│   ├── invariants.py      # canonical invariant digest h_I, InvariantEq
│   ├── payload.py         # authenticated payload  p = m || HMAC_K(m||n||h_I)
│   ├── coding.py          # systematic GF(2) code + erasure decoding
│   ├── carriers.py        # secret-keyed, invariant-bound carrier map
│   ├── core.py            # Truthprint codec (encode / detect) over carriers
│   ├── linguistic.py      # closed-domain realize/parse on real sentences
│   ├── challenge.py       # 6-field challenge set + tamper/embedding ablation (C1–C3)
│   ├── multilingual.py    # Stage-2 EN/KO/HI invariant extractor (semantic frontend)
│   ├── multilingual_ext.py # extended-coverage frontend (adaptive-attack defense)
│   ├── provenance.py      # meaning-based provenance authentication (contracts)
│   ├── pvsa.py            # Publicly Verifiable Semantic Attestation (per-field Merkle + Ed25519)
│   ├── ed25519_ref.py     # stdlib RFC 8032 Ed25519 (checked against RFC vectors)
│   ├── tradeoff.py        # reliability-specificity frontier (knapsack, Pareto front, mutual information)
│   ├── canonical.py       # diagnostic canonicalizer (surface / canonical / extended levels)
│   ├── retrieval.py       # ledger retrieval(+NLI) baseline ("just store & retrieve")
│   ├── paraphrase.py      # paraphrase + schema-aware adaptive-attack transforms (RQ4/RQ7)
│   ├── stats.py           # bootstrap + Wilson confidence intervals
│   ├── baselines.py       # diagnostic method-inspired signal proxies
│   └── cli.py             # `truthprint {selftest,demo-core,demo-linguistic,repro-table,challenge,paraphrase}`
├── examples/              # minimal runnable examples
├── scripts/               # reproduce-table + eval_baselines + eval_challenge + eval_paraphrase + eval_retrieval + eval_neural_defense + eval_pvsa + eval_tradeoff + eval_normalization
├── tests/                 # pytest suite (also the reproducibility harness)
└── .github/workflows/     # CI running tests on Python 3.9/3.11/3.12
```

---

## Getting started

### Install

```bash
git clone https://github.com/leemgs/truthprint
cd truthprint/code
python -m pip install -e ".[dev]"     # editable install + pytest
```

The core has **no runtime dependencies** (Python ≥ 3.9, standard library only).
`pytest` is only needed to run the test suite.

### 60-second check

```bash
truthprint selftest          # runs both demos, prints PASS/FAIL
pytest -q                    # full test suite
python -m unittest discover -s tests -p test_cli.py # offline CLI tests
truthprint repro-table       # regenerate the erasure-cliff table
```

### Use the core codec (abstract carriers)

```python
from truthprint import Truthprint

tp = Truthprint(key=b"your-32-byte-secret-key-here-0123", msg_len=16, tag_bits=32)

invariants = {"events": [{"predicate": "FIX", "agent": "developer",
                          "patient": "server_error", "polarity": "positive"}]}
message = [1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 0, 1, 0, 1]   # 16 bits
nonce = tp.new_nonce()

options = tp.encode(invariants, message, nonce)               # realized carriers
mask = [i % 10 < 3 for i in range(tp.n_carriers)]             # ~30% erased
result = tp.detect(invariants, options, nonce, erasure_mask=mask)

print(result.attributed, result.message == message)           # True True
```

### Use the linguistic layer (real sentences)

```python
import random
from truthprint.linguistic import Fact, LinguisticCodec, invariant_preserving_transform

facts = [Fact("the developer", "the server error"),
         Fact("the auditor", "the data leak")] * 8            # 16 sentences
codec = LinguisticCodec(b"your-32-byte-secret-key-here-0123",
                        n_sentences=len(facts), msg_len=8, tag_bits=16)
msg, nonce = [random.randint(0, 1) for _ in range(8)], codec.core.new_nonce()

sentences = codec.encode(facts, msg, nonce)
rng = random.Random(0)
transformed, reliability = zip(*(invariant_preserving_transform(s, rng, 0.25)
                                 for s in sentences))
result = codec.detect(list(transformed), nonce, list(reliability))
print(result.attributed, result.message == msg)
```

> **Capacity guidance.** The payload has `msg_len + tag_bits` bits and the code
> rate is `(msg_len + tag_bits) / n_carriers`. Recovery is reliable only while
> the carrier erasure rate stays below `1 − rate`. Give yourself margin: pick a
> rate around 0.3–0.5 (e.g. `n_carriers ≥ 2 × (msg_len + tag_bits)`) so the
> watermark survives realistic paraphrase/translation erasures.

---

## How it works

### Architecture / operation flow

```mermaid
flowchart TB
  subgraph ENCODE["Encode (producer side, holds secret key K)"]
    direction LR
    X["content spec x"] --> IR["build semantic IR G"]
    IR --> INV["invariants I (LOCKED)"]
    IR --> CAR["carriers C (realization-only)"]
    INV --> HI["h_I = SHA-256(canonical(I))"]
    M["message m"] --> PAY["payload p = m || HMAC_K(m || n || h_I)"]
    HI --> PAY
    PAY --> ECC["ECC encode -> codeword c"]
    ECC --> MAP["keyed map: a*_j = pi_j XOR c_j"]
    CAR --> MAP
    MAP --> REAL["realize + validate against contract"]
    REAL --> Y["watermarked text y"]
  end

  Y --> ATT["transform A: translate / paraphrase / edit"]

  subgraph DETECT["Detect (verifier side, holds secret key K)"]
    direction RL
    ATT --> PARSE["parse y' -> invariants I'"]
    PARSE --> CANON["h_I' = SHA-256(canonical(I'))"]
    CANON --> INVERT["invert keyed map (uncertain -> erasure)"]
    INVERT --> DEC["ECC decode -> p_hat"]
    DEC --> VER["verify HMAC_K(p_hat, n, h_I')"]
    VER --> OUT["attributed? recovered message"]
  end
```

The invariant digest `h_I` binds the payload: if a transformation changes a
**locked** field (e.g. flips polarity), `h_I` changes and the MAC fails — no
false attribution. If it only changes **realization** (voice, word order,
language), the invariants and enough carriers survive, and the
error-correcting code recovers the payload.

### Data flow

```mermaid
flowchart LR
  A["source text / spec"] -->|extract| B["invariants I"]
  A -->|extract| C["carrier sites"]
  B --> D["h_I"]
  E["message m"] --> F["authenticated payload p"]
  D --> F
  F --> G["codeword c = ECC(p)"]
  C --> H["realized options a*"]
  G --> H
  H --> I["text y"]
  I -.->|"lossy transform (BEC): some carriers erased"| J["text y'"]
  J -->|parse| K["invariants I' + observed options"]
  K --> L["received symbols (with erasures)"]
  L --> M["p_hat = ECC.decode"]
  M --> N{"MAC verifies on (p_hat, n, h_I')?"}
  N -->|yes| O["ATTRIBUTED + message"]
  N -->|no| P["not attributed / statistical fallback z"]
```

### Encode & detect sequence

```mermaid
sequenceDiagram
    autonumber
    participant U as Producer
    participant E as Encoder (key K)
    participant T as Transform
    participant D as Detector (key K)
    U->>E: invariants I, message m, nonce n
    E->>E: h_I = digest(I)
    E->>E: p = m || MAC_K(m, n, h_I)
    E->>E: c = ECC(p)
    E->>E: options = keyedMap(c, K, h_I, n)
    E-->>T: watermarked text y
    T-->>D: transformed text y'
    D->>D: parse y' -> I'
    D->>D: h_I' = digest(I')
    D->>D: invert keyed map (erasures) -> received
    D->>D: p_hat = ECC.decode(received)
    D->>D: ok = verify MAC_K(p_hat, n, h_I')
    D-->>U: attributed = ok, message = p_hat[:len(m)]
```

---

## Reproducibility

Every claim in the paper's core is a runnable test.

| ID | Property | Test |
|---|---|---|
| P1 | Payload recovery under 30% carrier erasure | `tests/test_roundtrip.py::test_P1_recovery_under_erasure` |
| P2 | Invariant tamper breaks attribution | `test_P2_invariant_binding` |
| P3 | Cryptographic false positives = 0 / 5000 | `test_P3_cryptographic_false_positive_rate` |
| P4 | Keyed map is invariant/nonce-bound | `test_P4_no_global_rule_via_detect` |
| L1 | Invariant fidelity through benign rewrites | `test_L1_invariant_fidelity_and_L2_recovery` |
| L2 | Sentence-level recovery under erasure | `test_L1_invariant_fidelity_and_L2_recovery` |
| L3 | Negation tamper is rejected | `test_L3_tamper_detection` |

```bash
pytest -q                 # all properties
truthprint repro-table    # erasure-rate vs recovery-rate (confirms the cliff)
```

Expected `repro-table` shape (rate-1/2 code): full recovery to 42% erasure,
then a graceful transition (98% at 44%, 77% at 48%, 29% at 50%) and collapse at
`erasure ≈ 1 − rate = 0.5` — the recovery cliff.

---

## Diagnostic proxy simulation (paper Tables V & VI)

`truthprint/baselines.py` contains lightweight, method-inspired proxies for
selected signal-placement ideas. They are **not official implementations** of
KGW, DEW, SemStamp, or SWAN and do not include those systems' neural frontends.
The shared channel is parameterized directly by token replacement and semantic
carrier erasure, so its outputs are sanity checks for the simulator rather than
empirical translation results or method rankings.

```bash
python scripts/eval_baselines.py   # regenerate diagnostic simulator tables
pytest -q tests/test_baselines.py  # proxy regression checks
```

For publishable comparisons, use the official implementations with the same
model outputs, real transformations, held-out threshold calibration, quality
metrics, and uncertainty intervals. The present artifact does not supply that
evidence.

### Real semantic / robust-hashing baselines (ACL revision, optional extra)

The major-revision baselines run *in-repo* on the cached real LLM-MT
translations with a real multilingual sentence embedding. They need the optional
`baselines` extra (`pip install model2vec` or `pip install .[baselines]`); the
stdlib-only core, its tests, and CI do **not** require it and skip these cleanly.

```bash
pip install model2vec                              # optional embedding backend
# Matched-FPR head-to-head: meaning-digest vs SemStamp vs robust hashing (W2/W3/Task4)
python scripts/eval_semantic_baselines.py --out ../paper/results/semantic_baselines.md
# Translator-independent (separated) embedding frontend vs lexicon (W5/Task1)
python scripts/eval_separated_frontend.py  --out ../paper/results/separated_frontend.md
```

`SemStamp` is a faithful embedding-LSH region watermark; `SimHash`/`MinHash`/
`exact` are the robust-hashing family the meaning-digest scheme is positioned
against. Every method is calibrated at the same 1% FPR, and a single-field
tamper-rejection column shows why a typed contract separates from any
similarity/hash gate.

---

## Mapping to the paper

| Paper symbol | Meaning | Code |
|---|---|---|
| `h_I` | canonical invariant digest | `invariants.canonical_digest` |
| `p` | authenticated payload | `payload.authenticate_payload` |
| MAC verify | tag check | `payload.verify_payload` |
| `ECC` / decode | GF(2) code + erasure decode | `coding.GF2Code` |
| `pi_j`, `a*_j` | keyed offset / realized option | `carriers.keyed_bit`, `realize_option` |
| `D_K` | detector | `core.Truthprint.detect` |

Primitives are fixed and explicit: SHA-256 over canonical JSON for `h_I`,
HMAC-SHA256 truncated to τ bits for the tag, `a*_j = pi_j XOR c_j` for binary
carriers, and a systematic `[n, k]` GF(2) code with Gaussian-elimination
erasure decoding.

## Scope & limitations

- The linguistic layer is a **closed-domain, rule-based** Stage-1 demonstrator
  (two carriers: voice and time-position). It proves the pipeline round-trips
  on real strings; it is **not** a wide-coverage semantic parser. Extending
  `realize`/`parse` and adding a robust parser is the main open problem.
- Binary carriers only in this reference; higher-arity carriers are a natural
  extension of `carriers.py` and `coding.py`.
- Truthprint provides **authenticated attribution designed for transformation robustness**; it
  does **not** claim cryptographic *undetectability*.

## Contributing

Issues and PRs are welcome — especially wider-coverage parsers, new carrier
families, additional languages, and attack evaluations. Please run
`pytest -q` and `truthprint selftest` before submitting.

## License & citation

MIT licensed (see [LICENSE](LICENSE)). If you use this work, please cite the
accompanying paper (see [CITATION.cff](CITATION.cff)).
