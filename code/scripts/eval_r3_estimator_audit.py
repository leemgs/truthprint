#!/usr/bin/env python3
"""R3 audit: separate the plug-in Rényi-2 entropy from the bias-corrected floor.

The v2 blind review (W6/Q4) objects that the abstract and Sec. 7.2 pair a
"7.29-bit contract" with a "$5.15\\times10^{-3}$ floor", although
2^{-7.29} = 6.39e-3, while Table 21 lists a crossover of 7.60 bits for the same
floor.  The two numbers are two estimators of the same collision probability:

  * plug-in collision mass  c_hat = sum_v p_hat(v)^2          (biased upward by
    (1-c)/n; for the 800-fact generator sample 1/800 = 1.25e-3), whose Rényi-2
    entropy is  H2_hat = -log2(c_hat) = 7.29 bits;
  * bias-corrected (unbiased U-statistic) collision probability
    f_C = (n c_hat - 1)/(n - 1) = sum_v c_v(c_v-1)/(n(n-1)) = 5.15e-3, whose
    bits  H2_deg = -log2(f_C) = 7.60 bits are the entropy crossover tau* of
    Table 21 (the tag binds only once tau < -log2 f_C).

This script (fully offline, no model, no network):

  1. recomputes both estimators for the five named contracts on the 800-fact
     generator sample (seed 7, identical to ``eval_semantic_fp.py``) and checks
     the finite-sample identity c_hat - f_C = (1 - f_C)/n;
  2. gives document/fact bootstrap 95% CIs for c_hat, f_C, H2_hat, H2_deg and
     the crossover tau* = log2(1/f_C);
  3. simulates non-uniform contract distributions (Dirichlet weights over
     K in {48, 192} values, concentration alpha in {1.0, 0.3, 0.1}, n in
     {120, 800}) to state the applicability condition of the bias correction
     (when it is stable, when it can go non-positive, and the residual bias).

Usage:
    python3 scripts/eval_r3_estimator_audit.py --out ../paper/results/r3_estimator_audit
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.challenge import ext_invariants, sample_fact  # noqa: E402
from truthprint.provenance import CONTRACTS, contract_digest  # noqa: E402

CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL = {"cat4": CAT4, "cat6": CAT6, "core6": CONTRACTS["core6"],
       "robust7": CONTRACTS["robust7"], "full9": CONTRACTS["full9"]}
ORDER = ("cat4", "cat6", "core6", "robust7", "full9")


def _q(x: float, nd: int = 8) -> float:
    return round(float(x), nd)


def _digests(facts: list[dict], fields: list[str]) -> list[bytes]:
    return [contract_digest(inv, fields) for inv in facts]


def _estimators(digs: list[bytes]) -> dict:
    n = len(digs)
    c = Counter(digs)
    s2 = sum(v * v for v in c.values())
    chat = s2 / (n * n)                       # plug-in collision mass
    f = (s2 - n) / (n * (n - 1))              # unbiased pairwise collision
    return {"n": n, "distinct": len(c), "c_hat": chat, "f_C": f,
            "H2_hat": -math.log2(chat) if chat > 0 else float("inf"),
            "H2_deg": -math.log2(f) if f > 0 else float("inf"),
            "crossover_tau_star": math.log2(1.0 / f) if f > 0 else float("inf")}


def _pct(xs: list[float], p: float) -> float:
    s = sorted(xs)
    if not s:
        return float("nan")
    k = (len(s) - 1) * p
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    if lo == hi:
        return s[lo]
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def analytic_ci(digs: list[bytes]) -> dict:
    """U-statistic (order 2) variance of the unbiased collision estimator.

    Var(U) = 4(n-2)/(n(n-1)) * zeta1 + 2/(n(n-1)) * zeta2 with
    zeta1 = Var(p(X)) = sum_x p_x (p_x - c)^2 and zeta2 = c(1-c).  A naive
    bootstrap over individual facts is biased upward for this estimator
    (resampling creates artificial duplicates); it is therefore not used.
    """
    n = len(digs)
    c = Counter(digs)
    e = _estimators(digs)
    chat = e["c_hat"]
    zeta1 = sum((v / n) * (v / n - chat) ** 2 for v in c.values())
    zeta2 = e["f_C"] * (1.0 - e["f_C"])
    var_f = 4.0 * (n - 2) / (n * (n - 1)) * zeta1 + 2.0 / (n * (n - 1)) * zeta2
    se = math.sqrt(max(var_f, 0.0))
    lo, hi = max(e["f_C"] - 1.96 * se, 1e-12), e["f_C"] + 1.96 * se
    return {
        "f_C_se": _q(se), "f_C_lo": _q(lo), "f_C_hi": _q(hi),
        "H2_deg_lo": _q(-math.log2(hi)), "H2_deg_hi": _q(-math.log2(lo)),
        "crossover_lo": _q(-math.log2(hi)), "crossover_hi": _q(-math.log2(lo)),
        "note": "95% normal interval from the order-2 U-statistic SE; delta-method transform for -log2(f_C).",
    }


def generator_replicates(reps: int = 200, n: int = 800, seed0: int = 1000) -> dict:
    """Independent 800-fact draws from the deterministic corpus generator."""
    vals = {name: {k: [] for k in ("c_hat", "f_C", "H2_hat", "H2_deg")} for name in ORDER}
    for b in range(reps):
        rng = random.Random(seed0 + b)
        facts = [ext_invariants(sample_fact(rng)) for _ in range(n)]
        for name in ORDER:
            e = _estimators(_digests(facts, ALL[name]))
            for k in vals[name]:
                vals[name][k].append(e[k])
    out = {}
    for name in ORDER:
        out[name] = {}
        for k, v in vals[name].items():
            out[name][k] = {"mean": _q(sum(v) / len(v)), "lo": _q(_pct(v, 0.025)),
                            "hi": _q(_pct(v, 0.975))}
    return {"reps": reps, "n": n, "seed0": seed0, "contracts": out}


def _std(xs: list[float]) -> float:
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1))


def dirichlet_probe(reps: int = 300, seed: int = 7) -> dict:
    """Non-uniform contract distributions: bias of the plug-in and corrected
    estimators, and stability of the correction (n c_hat > 1)."""
    rng = random.Random(seed)
    rows = []
    for K in (48, 192):
        for alpha in (1.0, 0.3, 0.1):
            for n in (120, 800):
                # Dirichlet(alpha,...,alpha) weights via normalized gammas.
                true_c, true_h2 = [], []
                chat_vals, f_vals, nonpos = [], [], 0
                reps_k = reps if K == 48 else max(60, reps // 4)
                for _ in range(reps_k):
                    g = [rng.gammavariate(alpha, 1.0) for _ in range(K)]
                    tot = sum(g)
                    p = [x / tot for x in g]
                    c_true = sum(x * x for x in p)
                    # draw n i.i.d. values from p
                    cum, acc = [], 0.0
                    for x in p:
                        acc += x
                        cum.append(acc)
                    cnt = [0] * K
                    for _ in range(n):
                        u = rng.random()
                        lo, hi = 0, K - 1
                        while lo < hi:
                            mid = (lo + hi) // 2
                            if cum[mid] < u:
                                lo = mid + 1
                            else:
                                hi = mid
                        cnt[lo] += 1
                    s2 = sum(v * v for v in cnt)
                    chat = s2 / (n * n)
                    f = (s2 - n) / (n * (n - 1))
                    true_c.append(c_true)
                    chat_vals.append(chat)
                    f_vals.append(f)
                    if f <= 0:
                        nonpos += 1
                mt = sum(true_c) / len(true_c)
                rows.append({
                    "K": K, "alpha": alpha, "n": n, "reps": reps_k,
                    "true_c_mean": _q(mt),
                    "true_H2_mean": _q(sum(-math.log2(x) for x in true_c) / len(true_c)),
                    "plugin_mean": _q(sum(chat_vals) / len(chat_vals)),
                    "plugin_rel_bias": _q((sum(chat_vals) / len(chat_vals) - mt) / mt, 4),
                    "corrected_mean": _q(sum(f_vals) / len(f_vals)),
                    "corrected_rel_bias": _q((sum(f_vals) / len(f_vals) - mt) / mt, 4),
                    "corrected_nonpositive_share": _q(nonpos / reps_k, 4),
                    "typical_bias_1_over_n": _q(1.0 / n),
                })
    return {"rows": rows,
            "note": ("Dirichlet(alpha,...,alpha) weights over K contract values; "
                     "gamma draws are normalized. The correction is unbiased in "
                     "expectation but can be non-positive when f_C <= 1/n (share "
                     "reported), which is the applicability boundary of Lemma bias.")}


def run(out: Path | None = None) -> dict:
    n_facts, seed = 800, 7
    rng = random.Random(seed)
    facts = [ext_invariants(sample_fact(rng)) for _ in range(n_facts)]
    contracts = {}
    for name in ORDER:
        digs = _digests(facts, ALL[name])
        e = _estimators(digs)
        e["identity_gap"] = _q(e["c_hat"] - e["f_C"])
        e["identity_expected"] = _q((1.0 - e["f_C"]) / n_facts)
        # closed form: -log2(c_hat) equals H2_hat; 2^-H2_hat == c_hat
        e["two_pow_minus_H2_hat"] = _q(2.0 ** (-e["H2_hat"]))
        e["two_pow_minus_H2_deg"] = _q(2.0 ** (-e["H2_deg"]))
        contracts[name] = {k: (_q(v) if isinstance(v, float) else v) for k, v in e.items()}
        contracts[name]["ci"] = analytic_ci(digs)
    # explicit check of the 7.29 / 7.60 / 5.15e-3 / 6.39e-3 identity for core6
    c6 = contracts["core6"]
    res = {
        "n_facts": n_facts, "seed": seed,
        "definitions": {
            "c_hat": "plug-in collision mass sum_v p_hat(v)^2 (biased upward)",
            "H2_hat": "-log2(c_hat): plug-in Renyi-2 entropy in bits (7.29 for core6)",
            "f_C": "unbiased pairwise collision probability (n c_hat - 1)/(n - 1) = sum c(c-1)/(n(n-1)); the floor used in Proposition 4",
            "H2_deg": "-log2(f_C): bias-corrected collision entropy in bits = entropy crossover for a tag",
            "crossover_tau_star": "log2(1/f_C): tag length below which the 2^-tau term exceeds f_C",
            "identity": "c_hat - f_C = (1 - f_C)/n (so at n=800 the gap is about 1/800 = 1.25e-3)",
        },
        "core6_identity_check": {
            "H2_hat_bits": c6["H2_hat"], "c_hat": c6["c_hat"],
            "2^-H2_hat": c6["two_pow_minus_H2_hat"],
            "f_C": c6["f_C"], "H2_deg_bits": c6["H2_deg"],
            "2^-H2_deg": c6["two_pow_minus_H2_deg"],
            "crossover_tau_star_bits": c6["crossover_tau_star"],
            "H2_deg_equals_crossover": abs(c6["H2_deg"] - c6["crossover_tau_star"]) < 1e-9,
        },
        "contracts": contracts,
        "generator_replicates": generator_replicates(),
        "nonuniform_probe": dirichlet_probe(),
    }
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        (out.with_suffix(".json")).write_text(json.dumps(res, indent=2), encoding="utf-8")
        (out.with_suffix(".md")).write_text(render_md(res), encoding="utf-8")
        print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return res


def render_md(r: dict) -> str:
    L = ["# R3 estimator audit: plug-in Rényi-2 vs bias-corrected collision floor", "",
         f"800-fact generator sample (seed {r['seed']}); offline re-score.", "",
         "| Contract | distinct | c_hat (plug-in) | H2_hat bits | f_C (unbiased) | H2_deg bits | crossover tau* | c_hat - f_C | (1-f_C)/n |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name in ORDER:
        c = r["contracts"][name]
        L.append(f"| {name} | {c['distinct']} | {c['c_hat']:.3e} | {c['H2_hat']:.3f} | "
                 f"{c['f_C']:.3e} | {c['H2_deg']:.3f} | {c['crossover_tau_star']:.3f} | "
                 f"{c['identity_gap']:.3e} | {c['identity_expected']:.3e} |")
    L += ["", "## 95% CI on the observed sample (order-2 U-statistic SE; no naive bootstrap)", "",
          "| Contract | SE(f_C) | f_C [lo, hi] | H2_deg = tau* [lo, hi] |",
          "|---|---:|---|---|"]
    for name in ORDER:
        ci = r["contracts"][name]["ci"]
        L.append(f"| {name} | {ci['f_C_se']:.3e} | {ci['f_C_lo']:.3e}--{ci['f_C_hi']:.3e} | "
                 f"{ci['H2_deg_lo']:.2f}--{ci['H2_deg_hi']:.2f} |")
    g = r["generator_replicates"]
    L += ["", f"## Independent generator replicates ({g['reps']} draws of n={g['n']} facts)", "",
          "| Contract | c_hat mean [lo, hi] | f_C mean [lo, hi] | H2_hat mean | H2_deg mean |",
          "|---|---|---|---:|---:|"]
    for name in ORDER:
        c = g["contracts"][name]
        L.append(f"| {name} | {c['c_hat']['mean']:.3e} [{c['c_hat']['lo']:.3e}, {c['c_hat']['hi']:.3e}] | "
                 f"{c['f_C']['mean']:.3e} [{c['f_C']['lo']:.3e}, {c['f_C']['hi']:.3e}] | "
                 f"{c['H2_hat']['mean']:.3f} | {c['H2_deg']['mean']:.3f} |")
    c = r["core6_identity_check"]
    L += ["", "## Core6 identity check", "",
          f"* plug-in: c_hat = {c['c_hat']:.4e}, H2_hat = -log2(c_hat) = {c['H2_hat_bits']:.3f} bits, 2^-H2_hat = {c['2^-H2_hat']:.4e}",
          f"* unbiased: f_C = {c['f_C']:.4e}, H2_deg = -log2(f_C) = {c['H2_deg_bits']:.3f} bits = crossover tau* = {c['crossover_tau_star_bits']:.3f} bits",
          f"* so '5.15e-3 for a 7.29-bit contract' mixed the bias-corrected floor with the plug-in entropy; the consistent pairing is "
          f"f_C = 5.15e-3 <-> 7.60 bits (crossover), and c_hat = 6.39e-3 <-> 7.29 bits (plug-in).", ""]
    L += ["## Non-uniform contract distributions (Dirichlet probe)", "",
          "| K | alpha | n | true c | plug-in rel. bias | corrected rel. bias | non-positive share |",
          "|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["nonuniform_probe"]["rows"]:
        L.append(f"| {row['K']} | {row['alpha']} | {row['n']} | {row['true_c_mean']:.4f} | "
                 f"{row['plugin_rel_bias']:+.3f} | {row['corrected_rel_bias']:+.3f} | "
                 f"{row['corrected_nonpositive_share']:.3f} |")
    L += ["", r["nonuniform_probe"]["note"], ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out) if args.out else None
    run(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
