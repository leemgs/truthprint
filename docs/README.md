# truthprint docs

> **What this folder is:** the project's English explainer homepage (`index.html`, GitHub Pages ready) plus the dated author-side records of the ACL 2027 review loop — a review-fix checklist, a reference audit, and six review → fix → rebuild iterations with their pre-stated protocols. Read it to see what was checked, what changed, and what is still open.

<p align="center">
  <img src="truthprint-logo.svg" alt="Truthprint logo" width="420">
</p>

## At a glance

| Item | Value | Source |
|---|---|---|
| Markdown records | **13** (1 review-fix · 1 reference audit · 6 iteration reports · 5 protocols) (산출) | file list below |
| Explainer homepage | 1 page (`index.html`) with 10 sections + logo (SVG) + overview figure (WebP) | `index.html` |
| Period covered | **2026-12-31 → 2027-01-01** | file names |
| Latest re-review | Soundness 3.0 · Excitement 2.5 · Overall 2.5 (Findings borderline) · Reproducibility 4.0 | [`loop_20270101_iter6.md`](loop_20270101_iter6.md) |
| Latest tests | ✅ 359 passed · 3 skipped · 4 subtests passed | [`loop_20270101_iter6.md`](loop_20270101_iter6.md) |
| Latest `paper/main.pdf` | 96 pages · 63.8 pt slack on p.8 | [`loop_20270101_iter6.md`](loop_20270101_iter6.md) |
| References | ✅ 49/49 verified real, 0 hallucinated, 0 retracted | [`reference_audit_2026-12-31.md`](reference_audit_2026-12-31.md) |

> [!NOTE]
> The iteration and protocol files are author-side working records; they are not part of the submission PDF. The `index.html` page, logo and overview image are the public explainer and are not edited by these records.

## Structure map

```mermaid
flowchart TD
    subgraph WEB["Explainer homepage"]
        H["index.html<br/>10 sections"] --> LOGO["truthprint-logo.svg"]
        H --> OV["truthprint-overview-ko.webp"]
    end
    subgraph R4["2026-12-31 - review round 4"]
        RF["review_fix_2026-12-31.md<br/>desk-reject + W1-W5 checklist"]
        RA["reference_audit_2026-12-31.md<br/>49 references verified"]
    end
    subgraph LOOP["2027-01-01 loop"]
        I1["iter1 - neural arm sample<br/>+ keyed baseline"] --> I2["iter2 - full 4,800<br/>neural arm"]
        I2 --> P3["iter3 protocol"] --> I3["iter3 - soft matching frontier"]
        I3 --> P4["iter4 protocol"] --> I4["iter4 - fold sensitivity"]
        I4 --> P5["iter5 protocol"] --> I5["iter5 - cross-draw transfer<br/>+ clarity"]
        I5 --> P6["iter6 protocol"] --> I6["iter6 - distinct-value rule"]
    end
    RF --> I1
    RA -.->|"49-entry check_refs baseline"| I1
```

**The loop each iteration follows** (as the iteration reports describe it):

```mermaid
flowchart LR
    A["Mock review / strict audit<br/>scores + weaknesses"] --> P["Protocol written<br/>before running"]
    P --> M["Offline measurement<br/>committed data only"]
    M --> E["Paper edits<br/>8-page body kept"]
    E --> B["Rebuild + verify<br/>pytest, check_refs, anonymity"]
    B --> RR["Honest re-review"]
    RR -->|"next iteration"| A
```

## Timeline

```mermaid
timeline
    title Review and fix rounds
    2026-12-31 : Review round 4 fix checklist : Reference audit, 49 references
    2027-01-01 : iter1 neural sample + keyed baseline : iter2 full neural arm : iter3 soft matching frontier : iter4 fold-assignment sensitivity : iter5 cross-draw transfer + clarity : iter6 distinct-value document rule
```

**Test suite and PDF size per round** (values stated in each record):

| Round | Tests passed | `main.pdf` pages | Record |
|---|---:|---:|---|
| review fix 2026-12-31 | 343 | 94 | [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md) |
| iter1 | 345 | 95 | [`loop_20270101_iter1.md`](loop_20270101_iter1.md) |
| iter2 | 345 | 95 | [`loop_20270101_iter2.md`](loop_20270101_iter2.md) |
| iter3 | 346 | 94 (pdflatex build) | [`loop_20270101_iter3.md`](loop_20270101_iter3.md) |
| iter4 | 350 | 96 | [`loop_20270101_iter4.md`](loop_20270101_iter4.md) |
| iter5 | 355 | 96 | [`loop_20270101_iter5.md`](loop_20270101_iter5.md) |
| iter6 | 359 | 96 | [`loop_20270101_iter6.md`](loop_20270101_iter6.md) |

```mermaid
xychart-beta
    title "pytest passed per round"
    x-axis [ "fix 12-31", "iter1", "iter2", "iter3", "iter4", "iter5", "iter6" ]
    y-axis "Tests passed" 330 --> 365
    bar [343, 345, 345, 346, 350, 355, 359]
```

## Document catalog

| Document | What it holds (1 line) | Date | Read when |
|---|---|---|---|
| [`index.html`](index.html) | English explainer homepage: why it matters, core idea, how it works, robustness, formal guarantees, implementation, comparison, deployment, limits | — | you want the idea in 5 minutes |
| [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md) | Mock-review round-4 checklist: desk-reject items, W1–W5, questions, suggestions, rebuild log | 2026-12-31 | you need the status of each review point |
| [`reference_audit_2026-12-31.md`](reference_audit_2026-12-31.md) | Live verification of all 49 references; 20 entries corrected with evidence | 2026-12-31 | you check citations or the bibliography |
| [`loop_20270101_iter1.md`](loop_20270101_iter1.md) | Local Qwen3-0.6B arm on a 1,200 sample + keyed baseline (0/48,000 disagreements) | 2027-01-01 | you ask "does an independent parser work?" |
| [`loop_20270101_iter2.md`](loop_20270101_iter2.md) | Neural arm on all 4,800 translations: cat4 document attribution 6/300 | 2027-01-01 | you need the full neural-arm numbers |
| [`loop_20270101_iter3_protocol.md`](loop_20270101_iter3_protocol.md) | Pre-stated soft-matching analysis and success criterion | 2027-01-01 | you audit iter3's design |
| [`loop_20270101_iter3.md`](loop_20270101_iter3.md) | Soft k-of-m frontier: no usable operating point; exactness is load-bearing | 2027-01-01 | you ask "why not relax exact matching?" |
| [`loop_20270101_iter4_protocol.md`](loop_20270101_iter4_protocol.md) | Strict audit W1–W8 and three-arm fold-sensitivity design | 2027-01-01 | you audit iter4's design |
| [`loop_20270101_iter4.md`](loop_20270101_iter4.md) | 298/300 is stable over 200 random partitions and LODO | 2027-01-01 | you question the headline's fold assignment |
| [`loop_20270101_iter5_protocol.md`](loop_20270101_iter5_protocol.md) | $0 round plan: symmetric cross-draw diagnostic + line-neutral clarity edits | 2027-01-01 | you audit iter5's design |
| [`loop_20270101_iter5.md`](loop_20270101_iter5.md) | Reverse cross-draw cell 280/300; abstract/nonce/Conclusion wording | 2027-01-01 | you ask "what transfers across draws?" |
| [`loop_20270101_iter6_protocol.md`](loop_20270101_iter6_protocol.md) | Post-hoc definitions for the distinct-value document rule | 2027-01-01 | you audit iter6's design |
| [`loop_20270101_iter6.md`](loop_20270101_iter6.md) | Repetition explains the Wikipedia wide-contract null failure (40 → 0) | 2027-01-01 | you need the latest state |

## Where to start

1. **New to the project** → open [`index.html`](index.html) (or the overview figure below), then the root `README.md`.
2. **Checking review status** → [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md), then the *Re-review* section of the latest iteration [`loop_20270101_iter6.md`](loop_20270101_iter6.md).
3. **Checking citations** → [`reference_audit_2026-12-31.md`](reference_audit_2026-12-31.md) §1 summary and §5 open decisions.
4. **Following the evidence** → read iterations 1 → 6 in order; for iterations 3–6 read the `_protocol` file first, since it was written before the run.
5. **Looking for what is still open** → the *Remaining gaps* / *Re-review* sections: each names the external resources (human annotators, human-authored parallel corpus, hosted frontier extractor, official SemStamp) still needed.

## Overview figure

<p align="center">
  <img src="truthprint-overview-ko.webp" alt="Truthprint overview figure (Korean)" width="900">
</p>
