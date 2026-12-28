# Truthprint W6 (official KGW on natural documents + official SemStamp) — run record and deviations (2026-12-26 KST)

Kernel: private Kaggle batch notebook (T4 x 2, Internet On).

## v1 (11:13-11:58 KST) — ERROR (bug); partial measurement survives in the log only

- Cells 1-4 ran normally and **W6-A arm A (delta=2.0, T=0.7) generation completed**: 50 docs x 2 arms
  (`none` / `kgw_official`) = 100 continuations, 2024 s (about 34 min).
- The following `score` step printed the arm A clean result and then stopped on the bug below:
  - log: `[score] clean: tpr@1%=0.98 [0.895, 0.9965] auc=0.9992 mean_pos=4.1762 mean_null=-0.7834`
    — the high-entropy natural-document arm A clears the clean sanity bar (TPR@1% >= 0.80).
  - `ZeroDivisionError: division by zero`: `eval_official_kgw_natural.py::summarize_verdict` evaluated
    `mean_tr = ... if len(per_cond) == len(conds) else None` with `conds = [c for c in args.conds if c in cond_list] = []`
    (the translation conditions did not exist yet), so the JSON/MD record was not written and the working folder was lost.
  - The v1 0.98 is a partial measurement in the log only; the official record is the v2 re-run.
- The log is kept outside the repository (run folder `truthprint-w6/w6-v1-ERROR.log`).

## v2 (re-pushed 11:59 KST) — one-line bug patch

- `eval_official_kgw_natural.py::summarize_verdict`:
  `mean_tr = round(sum(per_cond.values()) / len(per_cond), 4) if (len(conds) > 0 and len(per_cond) == len(conds)) else None`
  (when no translation condition exists yet: `translation_mean_tpr_at_1pct=None`, verdict
  `SANITY_PASS_TRANSLATION_NOT_SCORED`; verdict rule, prompts, seeds and scoring unchanged).
- Consequence for the protocol lock: the SHA-256 of `eval_official_kgw_natural.py` in the pre-registered
  W4/W6 lock file no longer matches this one-line patch; protocol document, data and thresholds are unchanged.
- v2 ran as version 2 of the same kernel (concurrently with the 2B v2 run). Arm A cleared the clean bar, so by
  the pre-registered ladder rule arms B and C were skipped and arm A was translated (NLLB, ko/ar/de/zh/hi) and
  scored; the SemStamp stage (isolated conda env) then reported `ENVIRONMENT_BLOCKED` (conda not found).
