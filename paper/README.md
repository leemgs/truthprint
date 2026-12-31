# Paper — Truthprint

**Truthprint: Contract-Collision Entropy Sets a Conditional Floor for Semantic Provenance Under Translation—A Closed-Domain Feasibility Study**

The ACL/ARR submission is the anonymous `acl_main.tex` build (see `ACL_SUBMISSION.md`),
built to `main.pdf`; the IEEE journal build (`main.tex`, `\documentclass[journal]{IEEEtran}`)
is derived from the same body and built to `ieee_main.pdf`.

---

## Files

| File | Description |
|---|---|
| `main.tex` | Complete manuscript source |
| `IEEEtran.cls` | Local IEEEtran class file for reproducible compilation |
| `references.bib` | BibTeX database (kept in sync with the inline `thebibliography`) |
| `main.pdf` | Anonymous ACL/ARR submission PDF (built by `make acl` / `make` from `acl_main.tex`) |
| `ieee_main.pdf` | IEEEtran journal build of `main.tex` (`make ieee`) |
| `Makefile` | Build and cleanup commands |
| `reference/truthprint_poc.py` | Self-contained Python reference core (stdlib only) |
| `reference/truthprint_linguistic_demo.py` | Linguistic layer end-to-end demo |

---

## Build the paper

```bash
make          # = make acl: anonymous ACL/ARR submission -> main.pdf
make ieee     # IEEEtran journal build -> ieee_main.pdf
```

`make acl` regenerates `acl_main.tex` from `main.tex` with `make_acl_source.py`,
compiles it with `pdflatex` + `bibtex` + `pdflatex` until `acl_main.aux` stops
changing, and moves the resulting `acl_main.pdf` to `main.pdf`. `make ieee`
runs `pdflatex` twice on `main.tex` with `-jobname=ieee_main` (output
`ieee_main.pdf`).

Two passes are required for cross-references and the bibliography.

Run `make check` before submission to verify that the generated ACL source is
synchronized and does not contain the journal author's identifying metadata.

---

## Run the reference implementation

Both scripts use only the Python standard library.

### Core properties (P1–P4)

```bash
python3 reference/truthprint_poc.py
```

Verifies four properties of the language-independent coding/crypto layer:

| ID | Property |
|---|---|
| P1 | Full payload recovery with 28/96 (~29%) carriers erased |
| P2 | Invariant binding — altering a locked field fails the MAC |
| P3 | 0 authenticated accepts in 20,000 trials; 95% zero-count upper bound ≈ 1.5×10⁻⁴ (distinct from the ideal-PRF tag bound) |
| P4 | Keyed carrier map is invariant-bound (43/96 options differ across documents) |

### Linguistic layer (L1–L3)

```bash
python3 reference/truthprint_linguistic_demo.py
```

Exercises the closed-domain Stage-1 linguistic pipeline on real sentence strings
(voice and time-position carriers):

| ID | Property |
|---|---|
| L1 | Invariant fidelity through benign rewrites |
| L2 | Payload recovery under carrier erasure (19/64 erased) |
| L3 | Tamper detection under negation |

Both scripts exit non-zero on failure and double as regression tests.

---

## Paper structure

| Section | Content |
|---|---|
| Introduction | Motivation (EU AI Act Art. 50), problem statement, contributions |
| Background | Semantic IR, token-level and embedding-based watermarks, cryptographic watermarks |
| Method | Invariant contract, authenticated payload, ECC encoding, keyed carrier map |
| Formal Analysis | Conditional fidelity, fresh-payload unforgeability, ideal-PRF tag acceptance, and finite-code erasure condition |
| Implementation | Packaged CLI, erasure-cliff table (measured), P1–P4 and L1–L3 |
| Deployment | Inline vs. asynchronous, graceful degradation, per-paragraph localization |
| Evaluation matrix | Research questions mapped to decisive comparisons and outcome measures |
| Limitations | Stage-1 parser scope, binary carriers, undetectability not claimed |
| Future work | Wide-coverage frontend, higher-arity carriers, multilingual interlingua |

---

## Reproducibility

The "Reproducibility and Notation" section pins every primitive:

| Primitive | Specification | Code identifier |
|---|---|---|
| Invariant digest `h_I` | SHA-256 over canonical JSON | `invariants.canonical_digest` |
| Authenticated payload `p` | HMAC-SHA256 truncated to τ bits | `payload.authenticate_payload` |
| Keyed carrier map | `a*_j = π_j ⊕ c_j` | `carriers.keyed_bit` |
| ECC | Systematic `[n, k]` GF(2) + erasure decode | `coding.GF2Code` |

All randomness is seeded; every reported number reproduces from the scripts above.
Environment: Python 3 (standard library only) and TeX Live with `pdflatex`.

The packaged CLI (see [`code/`](../code/)) provides equivalent commands:

```bash
truthprint selftest        # P1–P4 and L1–L3
truthprint repro-table     # erasure-cliff table
```

---

## References

The bibliography contains 46 verified references with clickable URLs
(`\hypersetup{colorlinks,urlcolor=blue}`). Notable citations:

- **SynthID-Text** (Nature 634) — state-of-the-art token-level watermark
- **Shumailov et al.** (Nature 631) — model collapse from unattributed synthetic data
- **EU AI Act** (Regulation (EU) 2024/1689), Article 50 — regulatory context
- **2025–2026 semantic and cross-lingual work** — DEW (Findings EMNLP 2026),
  SWAN (ACL 2026), PMark (ICLR 2026), HSPMark (Findings EMNLP 2026), STEAM and
  the cross-lingual benchmark (Findings EMNLP 2026/2025), DHMark and SemTrace
  (arXiv 2026), DAWA (NeurIPS 2025), distributional information embedding
  (APWDSIT 2025), optimal multi-bit schemes (arXiv 2026), Catch-22 (ICML 2026)

---

## Research integrity note

The repository reports no neural-scale or real-translation benchmark. P1--P4,
L1--L3, and the erasure-cliff table are measured properties of the coding core
and closed-domain English template. Tables V and VI are explicitly labeled
**diagnostic simulations** driven by stipulated surface-replacement and
semantic-erasure parameters. Their method-inspired proxies are not official
baseline implementations and their outputs must not be cited as empirical
translation performance.

The anonymous ACL-format source and the outstanding evidence checklist are in
`acl_main.tex` and `ACL_SUBMISSION.md`.

---

## Author metadata

The journal source identifies the author as an independent researcher. The ACL source is generated anonymously from the same manuscript body with `make_acl_source.py`.
