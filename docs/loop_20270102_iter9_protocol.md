# Truthprint ACL 2027 — loop 2027-01-02 iteration 9 protocol (written before running)

<!-- at-a-glance -->
> **What this page gives you:** the pre-stated plan for iteration 9 (R7) — a tolerance–specificity duality and repetition/diversity theorem with numerical verification, a deterministic adversarial break-point suite on the committed translations, and a counterfactual likelihood-ratio verifier on the same typed fields.

## At a glance

| Item | Value | Source |
|---|---|---|
| Baseline | `main` @ `e011876` (2027-01-02 iter8, 100 pp., 385 tests, 78/78 claim audit) | intro |
| Scope | offline only; committed extractions/texts, no model call, no new data, no number in Limitations, no new numbered table | Design |
| Data | `realmt_b2` (50×16×6), `edited_tamper` (4,800), `realdoc_2b` (120×10, X1), `open_domain` (12×10×6, X1), `neural_closed_qwen3_06b` (4,800), `soft_contract.json` | Design |
| New analyses | 3 scripts: tolerance theory, adversarial stress, LR baseline | Design |
| Random seeds | `20270104` (null sampling for the LR threshold), deterministic otherwise | Design |

## Questions fixed before execution

1. **Tolerance–specificity duality (Proposition 8).** For a $d$-tolerant
   (Hamming-ball) acceptance rule on a contract with per-field collision
   probabilities $c_f$ and distortion recovery $r_f$: (i) is the unrelated-record
   null exactly $F_d=\Pr[\mathrm{dist}_H(V,V')\le d]$, with the closed form
   $F_d=f_{\mathcal C}\sum_{j\le d}\sum_{|S|=j}\prod_{f\in S}\rho_f$,
   $\rho_f=(1-c_f)/c_f$, under independent fields? (ii) does the same rule give
   $T_d=\Pr[\#\text{failures}\le d]$ under the benign channel, so that
   $(c_f,r_f)$ fix both sides? (iii) is $d=0$ the unique minimiser of the null
   and, under $c_f\le 1/2$ on entropy-carrying fields, $F_1\ge(1+k)f_{\mathcal C}$?
   Numerical checks: unbiased U-statistic $F_d$ on template gold (800),
   generator sample (seed 7), open-domain gold (120) and Wikipedia clean (1,200);
   the identity against the committed soft k-of-m frontier (same extraction
   sets, 30 cells); the distortion side on the four committed channel corpora.
2. **Repetition and the diversity condition (Proposition 9).** Is the
   distinct-value rule null exactly $B_d(q_D)=\Pr[\mathrm{Bin}(d,q_D)\ge t]$
   for independent block draws (bound of Proposition 7 attained), is the
   sentence rule null at least $B_d(q_D)$, and what is the minimal diversity
   $d_{\min}(\alpha)=\min\{d:\mathbb E_D[q_D^d]\le\alpha\}$ and minimal safe
   threshold $t_{\min}(d,\alpha)$ for a threshold on distinct matching values?
   Empirical diversity of template gold vs Wikipedia clean records.
3. **Adversarial break-point suite.** Deterministic rule-based text
   perturbations of the committed NLLB translations (purity-checked, re-extracted
   with the frozen lexicon): negation insertion / full flip, open-class OOV
   substitution (agent, patient, predicate, all), quantity drift, time-phrase
   deletion, cyclic $k$-splicing, truncation (fixed 8/16 vs relative
   $\lceil k/2\rceil$, plus id-free wrong-doc pair rate), sentence reversal
   (position-addressed vs unordered vs travelling ids), record-oracle query cost
   and modal-record stuffing against the distinct-value rule.
4. **Counterfactual likelihood-ratio (LR) verifier on the same fields.** Fit a
   field-independent oracle-channel LR statistic by document-fold cross-fitting,
   calibrate the sentence threshold on the wrong-entry null (sweep over 0.1–50%
   FPR), and compare with the exact ($d=0$) and $d=1$ Hamming-ball rules on
   sentence TPR/FPR, id-addressed document TPR, id-free wrong-document false
   pairs (14,700 / 792 / 73,304) and single-field edit false acceptance
   (template): is exactness Pareto-optimal, or is there headroom on the same
   extracted records?
5. **Verification.** Tests for the three scripts and results; claim audit
   extensions; `check_refs`; two byte-identical Tectonic builds; check_submission
   (body ≤ 8 pages, abstract ≤ 200 words, no `??`, no anonymity leak); standalone
   `appendix_moved.pdf` rebuild; anonymous artifact pytest.
