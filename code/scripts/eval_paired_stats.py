#!/usr/bin/env python3
"""Paired significance tests and effect sizes on the committed runs (derived).

Every number is recomputed from files already in the repository -- the raw NLLB
run under ``paper/results/realmt_b2/`` (4,800 translations, six conditions) and
the open-domain benchmark under ``paper/results/open_domain/`` (120 sentences,
extractor X1) -- so no model is run and no new measurement is made.

The paper reports rates with Wilson confidence intervals, but a reviewer also
asks whether the *differences* between contracts, languages and conditions are
significant when the same items are compared.  This script answers that with:

  * the exact two-sided McNemar test on paired binary outcomes (discordant
    pairs ``b01``/``b10``; the p-value is the exact binomial tail, computed in
    log space so extreme values are not lost to underflow);
  * the paired risk difference ``delta = rate1 - rate2`` with a 95% percentile
    interval from a document-cluster bootstrap (documents are the resampling
    unit because sentences within a document are not independent);
  * the discordant-pair odds ratio (``b10 / b01``) and Cohen's h as effect
    sizes; and
  * Holm-Bonferroni adjustment within each family of contrasts.

Families:

  closed_sentence_contracts   core6 / robust7 / full9 on the same 4,800 items
  closed_sentence_languages   all 15 condition pairs under core6 (n=800 each)
  closed_document_contracts   core6 vs full9 document attribution (50 docs)
  open_sentence_contracts     cat4 / cat6 / core6 / full9 x {clean, para,
                              pooled translations}
  open_sentence_trans_vs_para same sentences, each translation vs paraphrase
  open_document_contracts     document attribution, cat4 vs core6 and
                              core6 vs full9 (12 docs per condition)
  open_edits_shared           false-accept rate on the shared 80 edits

Inputs (committed): ``paper/results/realmt_b2/01_source_items.jsonl``,
``02_transformations.jsonl``, ``paper/results/open_domain/01_documents.jsonl``,
``04_edits.jsonl``, ``05_extractions.jsonl``.

Usage:
    python3 scripts/eval_paired_stats.py
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from math import asin, exp, floor, lgamma, log, log10, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))

from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402

RESULTS = ROOT / "paper" / "results"
CLOSED_FOLDER = RESULTS / "realmt_b2"
OPEN_FOLDER = RESULTS / "open_domain"
DIGITS = 6
SEED = 20261219
BOOTSTRAP = 2000

CLOSED_CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
CLOSED_EXTRA = {
    "cat4": ["polarity", "quantity", "time_dir", "attribution"],
    "cat6": ["polarity", "quantity", "time_dir", "attribution", "modality", "causation"],
}
OPEN_CONDS = ("clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar")
OPEN_TRANS = OPEN_CONDS[2:]
OPEN_CONTRACTS = ("cat4", "cat6", "core6", "robust7", "full9")
OPEN_PAIRS = (("cat4", "cat6"), ("cat4", "core6"), ("cat4", "full9"),
              ("cat6", "core6"), ("cat6", "full9"), ("core6", "full9"))
OPEN_MAIN = ("cat4", "cat6", "core6", "full9")
_LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}


def q(value: float, digits: int = DIGITS) -> float:
    """Round to ``digits`` significant digits (stable across Python builds)."""
    if value == 0.0 or value != value:
        return value
    return round(value, digits - 1 - int(floor(log10(abs(value)))))


def qr(value: float, digits: int = 6) -> float:
    """Round a rate-like number to a fixed decimal place."""
    return round(float(value), digits)


# --------------------------------------------------------------------------- #
# Paired tests
# --------------------------------------------------------------------------- #
def mcnemar_exact(b01: int, b10: int) -> float:
    """Natural-log of the exact two-sided McNemar p-value (<= 0).

    p = 2 * sum_{i=0}^{min(b01,b10)} C(n, i) / 2^n, computed with lgamma so
    large discordant counts do not underflow to zero.
    """
    n = b01 + b10
    if n == 0:
        return 0.0
    k = min(b01, b10)
    logs = [lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) for i in range(k + 1)]
    m = max(logs)
    log_sum = m + log(sum(exp(x - m) for x in logs))
    log_p = log(2.0) + log_sum - n * log(2.0)
    return min(0.0, log_p)


def p_display(neg_log10: float) -> str:
    if neg_log10 <= 0.0:
        return "1.0"
    if neg_log10 >= 300.0:
        return "<1e-300"
    value = 10.0 ** (-neg_log10)
    mant, exp_part = f"{value:.1e}".split("e")
    return f"{mant}e{int(exp_part)}"


def holm(entries: list[dict]) -> None:
    """Add Holm-Bonferroni adjusted p-values (in log10 space) in place."""
    m = len(entries)
    order = sorted(range(m), key=lambda i: entries[i]["neg_log10_p"], reverse=True)
    running = float("-inf")
    for rank, idx in enumerate(order):
        e = entries[idx]
        # log10 p; larger is smaller p.  Holm exponent: p_(i) * (m - i).
        adj = -(e["neg_log10_p"]) + log10(m - rank)
        # running maximum of adjusted log10 p (less significant), then cap at 1.
        running = max(running, adj)
        e["neg_log10_p_holm"] = q(-running) if running < 0 else 0.0
        e["p_holm"] = p_display(e["neg_log10_p_holm"])
        e["significant_holm_0.05"] = bool(running < log10(0.05))


def cluster_delta_ci(clusters: list[tuple[int, int, int]], seed: int) -> tuple[float, float, float]:
    """Paired risk difference (arm1 - arm2) with a cluster-bootstrap 95% CI.

    ``clusters`` holds (sum_arm1, sum_arm2, n_pairs) per resampling cluster.
    """
    total = sum(n for _, _, n in clusters)
    point = sum(a - b for a, b, _ in clusters) / total if total else 0.0
    rng = random.Random(seed)
    m = len(clusters)
    deltas = []
    for _ in range(BOOTSTRAP):
        da = db = dn = 0
        for _ in range(m):
            a, b, n = clusters[rng.randrange(m)]
            da += a
            db += b
            dn += n
        if dn:
            deltas.append((da - db) / dn)
    deltas.sort()
    lo = deltas[int(0.025 * (len(deltas) - 1))]
    hi = deltas[int(0.975 * (len(deltas) - 1))]
    return point, lo, hi


def paired_entry(label: str, arm1: str, arm2: str, level: str, pool: str,
                 a: dict, b: dict, clusters: list[tuple[int, int, int]],
                 seed: int) -> dict:
    keys = sorted(set(a) & set(b))
    n = len(keys)
    a1 = sum(1 for k in keys if a[k])
    a2 = sum(1 for k in keys if b[k])
    b01 = sum(1 for k in keys if (not a[k]) and b[k])
    b10 = sum(1 for k in keys if a[k] and (not b[k]))
    log_p = mcnemar_exact(b01, b10)
    neg_log10 = -log_p / math.log(10.0)
    r1, r2 = a1 / n, a2 / n
    delta, lo, hi = cluster_delta_ci(clusters, seed)
    if b01 and b10:
        or_value: object = q(b10 / b01, 4)
    elif b10 and not b01:
        or_value = "inf"
    elif b01 and not b10:
        or_value = 0.0
    else:
        or_value = None
    h = 2.0 * asin(sqrt(r1)) - 2.0 * asin(sqrt(r2))
    return {
        "contrast": label,
        "level": level,
        "pool": pool,
        "arm1": arm1,
        "arm2": arm2,
        "n_pairs": n,
        "rate1": qr(r1),
        "rate2": qr(r2),
        "delta": qr(delta),
        "delta_ci95": [qr(lo), qr(hi)],
        "discordant_01": b01,
        "discordant_10": b10,
        "discordant_odds_ratio": or_value,
        "cohens_h": q(h, 4),
        "neg_log10_p": q(neg_log10),
        "p_exact": p_display(q(neg_log10)),
    }


# --------------------------------------------------------------------------- #
# Closed-domain loaders
# --------------------------------------------------------------------------- #
def load_closed(folder: Path):
    """Return per-condition truthprint outcomes for core6/robust7/full9."""
    src: dict[str, dict] = {}
    docs: dict[str, list[str]] = defaultdict(list)
    for line in (folder / "01_source_items.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        for fact in row["facts"]:
            src[fact["sent_id"]] = fact
            docs[row["doc_id"]].append(fact["sent_id"])
    ok: dict[str, dict[str, dict[str, bool]]] = defaultdict(dict)
    for line in (folder / "02_transformations.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        t = json.loads(line)
        tag = t["transform_id"].rsplit("-", 1)[1]
        lang = _LANG.get(tag)
        sid = t["sent_id"]
        if lang is None or sid not in src:
            continue
        got = extract_invariants(t.get("output_text", ""), lang)
        ok[tag][sid] = {f: got[f] == src[sid][f] for f in FIELDS}
    flags = {}
    for name, fields in CONTRACTS.items():
        flags[name] = {cond: {sid: all(d[f] for f in fields) for sid, d in ok[cond].items()}
                       for cond in CLOSED_CONDS}
    return flags, {d: sorted(s) for d, s in sorted(docs.items())}


def _cluster_sums(pairs_by_key: dict[str, tuple[int, int, bool]], keys: list[str],
                  cluster_of: dict[str, str]) -> list[tuple[int, int, int]]:
    acc: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for k in keys:
        s1, s2, present = pairs_by_key[k]
        if not present:
            continue
        c = cluster_of[k]
        acc[c][0] += s1
        acc[c][1] += s2
        acc[c][2] += 1
    return [tuple(v) for _, v in sorted(acc.items())]


# --------------------------------------------------------------------------- #
# Open-domain loaders
# --------------------------------------------------------------------------- #
def load_open(folder: Path):
    docs = sorted((json.loads(l) for l in (folder / "01_documents.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()),
                  key=lambda r: r["sent_id"])
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}
    sid_to_doc = {r["sent_id"]: r["doc_id"] for r in docs}
    sids = [r["sent_id"] for r in docs]
    docids = sorted(set(sid_to_doc.values()))
    edits = {r["sent_id"]: r for r in (json.loads(l) for l in (folder / "04_edits.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    pred = {}
    for line in (folder / "05_extractions.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("extractor") != "X1":
            continue
        pred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    contracts = dict(CONTRACTS)
    contracts.update(CLOSED_EXTRA)
    flags = {}
    for name in OPEN_CONTRACTS:
        fields = contracts[name]
        flags[name] = {c: {s: (pred.get((c, s)) is not None and
                               all(pred[(c, s)].get(f) == gold[s].get(f) for f in fields))
                           for s in sids} for c in OPEN_CONDS}
    edit_acc = {}
    for name in OPEN_CONTRACTS:
        fields = contracts[name]
        edit_acc[name] = {s: all(pred[("edit", s)].get(f) == gold[s].get(f) for f in fields)
                          for s in sids}
    return flags, edit_acc, edits, sids, docids, sid_to_doc


# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #
def analyse(closed_folder: Path = CLOSED_FOLDER, open_folder: Path = OPEN_FOLDER) -> dict:
    cf, cdocs = load_closed(closed_folder)
    of, edit_acc, edits, osids, odocids, osid_to_doc = load_open(open_folder)

    result: dict = {
        "config": {
            "seed": SEED, "bootstrap_resamples": BOOTSTRAP, "digits": DIGITS,
            "closed_run": "paper/results/realmt_b2",
            "open_run": "paper/results/open_domain",
            "open_extractor": "X1",
            "closed_conditions": list(CLOSED_CONDS),
            "open_conditions": list(OPEN_CONDS),
            "test": "exact two-sided McNemar; paired risk difference with document-cluster bootstrap 95% CI; Holm within family",
        },
        "families": {},
    }
    seed_counter = [0]

    def next_seed() -> int:
        seed_counter[0] += 1
        return SEED + seed_counter[0]

    # ---- closed: sentence-level contract width (pooled over 4,800) -------- #
    fam = []
    for arm1, arm2 in (("core6", "robust7"), ("core6", "full9"), ("robust7", "full9")):
        a = {f"{c}/{s}": cf[arm1][c][s] for c in CLOSED_CONDS for s in cf[arm1][c]}
        b = {f"{c}/{s}": cf[arm2][c][s] for c in CLOSED_CONDS for s in cf[arm2][c]}
        cluster_of = {k: k.split("/")[1].rsplit("-", 1)[0] for k in a}
        clusters = _cluster_sums({k: (int(a[k]), int(b[k]), True) for k in a}, list(a), cluster_of)
        fam.append(paired_entry(f"{arm1} vs {arm2}", arm1, arm2, "sentence",
                                "pooled_6_conditions", a, b, clusters, next_seed()))
    holm(fam)
    result["families"]["closed_sentence_contracts"] = fam

    # ---- closed: sentence-level language pairs (core6, n=800) -------------- #
    fam = []
    for i in range(len(CLOSED_CONDS)):
        for j in range(i + 1, len(CLOSED_CONDS)):
            c1, c2 = CLOSED_CONDS[i], CLOSED_CONDS[j]
            a, b = cf["core6"][c1], cf["core6"][c2]
            cluster_of = {s: s.rsplit("-", 1)[0] for s in cf["core6"][c1]}
            clusters = _cluster_sums({s: (int(a[s]), int(b[s]), True) for s in a}, list(a), cluster_of)
            fam.append(paired_entry(f"{arm_label(c1)} vs {arm_label(c2)}", c1, c2, "sentence",
                                    c1, a, b, clusters, next_seed()))
    holm(fam)
    result["families"]["closed_sentence_languages"] = fam

    # ---- closed: document attribution, core6 vs full9 ---------------------- #
    def cdoc_flags(name: str, cond: str) -> dict[str, bool]:
        return {d: sum(1 for s in cdocs[d] if cf[name][cond][s]) >= 8 for d in cdocs}

    fam = []
    for cond in CLOSED_CONDS:
        a = cdoc_flags("core6", cond)
        b = cdoc_flags("full9", cond)
        clusters = [(int(a[d]), int(b[d]), 1) for d in sorted(cdocs)]
        fam.append(paired_entry(f"core6 vs full9 [{cond}]", "core6", "full9", "document",
                                cond, a, b, clusters, next_seed()))
    a = {f"{c}/{d}": cdoc_flags("core6", c)[d] for c in CLOSED_CONDS for d in cdocs}
    b = {f"{c}/{d}": cdoc_flags("full9", c)[d] for c in CLOSED_CONDS for d in cdocs}
    cluster_of = {k: k.split("/")[1] for k in a}
    clusters = _cluster_sums({k: (int(a[k]), int(b[k]), True) for k in a}, list(a), cluster_of)
    fam.append(paired_entry("core6 vs full9", "core6", "full9", "document",
                            "pooled_300_doc_conditions", a, b, clusters, next_seed()))
    holm(fam)
    result["families"]["closed_document_contracts"] = fam

    # ---- open: sentence-level contract width -------------------------------- #
    pools = (("clean", ("clean",)), ("para", ("para",)), ("trans", OPEN_TRANS))
    fam = []
    for pool_name, conds in pools:
        A = {name: {f"{c}/{s}": of[name][c][s] for c in conds for s in osids}
             for name in OPEN_MAIN}
        for arm1, arm2 in OPEN_PAIRS:
            a, b = A[arm1], A[arm2]
            cluster_of = {k: osid_to_doc[k.split("/")[1]] for k in a}
            clusters = _cluster_sums({k: (int(a[k]), int(b[k]), True) for k in a}, list(a), cluster_of)
            fam.append(paired_entry(f"{arm1} vs {arm2} [{pool_name}]", arm1, arm2, "sentence",
                                    pool_name, a, b, clusters, next_seed()))
    holm(fam)
    result["families"]["open_sentence_contracts"] = fam

    # ---- open: translation vs paraphrase, paired on the same sentence ------- #
    fam = []
    for name in OPEN_MAIN:
        for lang in OPEN_TRANS:
            a, b = of[name][lang], of[name]["para"]
            cluster_of = {s: osid_to_doc[s] for s in a}
            clusters = _cluster_sums({s: (int(a[s]), int(b[s]), True) for s in a}, list(a), cluster_of)
            fam.append(paired_entry(f"{name}: {arm_label(lang)} vs para", lang, "para", "sentence",
                                    lang, a, b, clusters, next_seed()))
    holm(fam)
    result["families"]["open_sentence_trans_vs_para"] = fam

    # ---- open: document attribution ----------------------------------------- #
    def odoc_flags(name: str, cond: str) -> dict[str, bool]:
        return {d: sum(1 for s in osids if osid_to_doc[s] == d and of[name][cond][s]) >= 5
                for d in odocids}

    fam = []
    for arm1, arm2 in (("cat4", "core6"), ("core6", "full9")):
        for pool_name, conds in pools:
            a = {f"{d}/{c}": odoc_flags(arm1, c)[d] for c in conds for d in odocids}
            b = {f"{d}/{c}": odoc_flags(arm2, c)[d] for c in conds for d in odocids}
            cluster_of = {k: k.split("/")[0] for k in a}
            clusters = _cluster_sums({k: (int(a[k]), int(b[k]), True) for k in a}, list(a), cluster_of)
            fam.append(paired_entry(f"{arm1} vs {arm2} [{pool_name}]", arm1, arm2, "document",
                                    pool_name, a, b, clusters, next_seed()))
    for lang in OPEN_TRANS:
        a = odoc_flags("cat4", lang)
        b = odoc_flags("core6", lang)
        clusters = [(int(a[d]), int(b[d]), 1) for d in odocids]
        fam.append(paired_entry(f"cat4 vs core6 [{lang}]", "cat4", "core6", "document",
                                lang, a, b, clusters, next_seed()))
    holm(fam)
    result["families"]["open_document_contracts"] = fam

    # ---- open: edits on the shared 80 core6-field edit family --------------- #
    core_fields = set(CONTRACTS["core6"])
    shared = sorted(s for s, e in edits.items() if e["field"] in core_fields)
    fam = []
    for arm1, arm2 in (("core6", "full9"), ("cat4", "core6"), ("cat4", "full9"), ("cat6", "full9")):
        a = {s: edit_acc[arm1][s] for s in shared}
        b = {s: edit_acc[arm2][s] for s in shared}
        cluster_of = {s: osid_to_doc[s] for s in shared}
        clusters = _cluster_sums({s: (int(a[s]), int(b[s]), True) for s in a}, list(a), cluster_of)
        fam.append(paired_entry(f"{arm1} vs {arm2} (false accept)", arm1, arm2, "edit",
                                "shared_80_core6_field_edits", a, b, clusters, next_seed()))
    holm(fam)
    result["families"]["open_edits_shared"] = fam

    return result


def arm_label(code: str) -> str:
    return {"rt": "RT", "ko": "KO", "hi": "HI", "zh": "ZH", "ar": "AR", "de": "DE",
            "clean": "clean", "para": "para"}.get(code, code)


# --------------------------------------------------------------------------- #
# Markdown rendering
# --------------------------------------------------------------------------- #
def _fmt_or(value) -> str:
    if value is None:
        return "—"
    if value == "inf":
        return "∞"
    return f"{value:.2f}"


def render_md(r: dict) -> str:
    L = ["# Paired significance tests and effect sizes", "",
         "Derived from the committed closed-domain run (`paper/results/realmt_b2/`, 4,800 NLLB "
         "translations, six conditions) and the open-domain benchmark (`paper/results/open_domain/`, "
         "120 sentences, extractor X1); no new measurement. Each row compares the same items "
         "(sentences, documents or edits) with the exact two-sided McNemar test on discordant "
         "pairs and reports the paired risk difference with a 95% document-cluster bootstrap CI "
         f"({r['config']['bootstrap_resamples']} resamples, seed {r['config']['seed']}); p-values "
         "are Holm-adjusted within each family.", ""]
    fams = r["families"]
    for key in ("closed_sentence_contracts", "closed_sentence_languages",
                "closed_document_contracts", "open_sentence_contracts",
                "open_sentence_trans_vs_para", "open_document_contracts",
                "open_edits_shared"):
        L += [f"## {key}", "",
              "| Contrast | pool | n | rate1 | rate2 | Δ [95% CI] | b01/b10 | OR | p (exact) | p (Holm) |",
              "|---|---|---:|---:|---:|---|---:|---:|---:|---:|"]
        for e in fams[key]:
            lo, hi = e["delta_ci95"]
            L.append(f"| {e['contrast']} | {e['pool']} | {e['n_pairs']} | {e['rate1']:.3f} | "
                     f"{e['rate2']:.3f} | {e['delta']:+.3f} [{lo:+.3f}, {hi:+.3f}] | "
                     f"{e['discordant_01']}/{e['discordant_10']} | {_fmt_or(e['discordant_odds_ratio'])} | "
                     f"{e['p_exact']} | {e['p_holm']} |")
        L.append("")
    return "\n".join(L) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(RESULTS))
    args = parser.parse_args()
    result = analyse()
    out = Path(args.out)
    (out / "paired_stats.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n",
                                            encoding="utf-8")
    md = render_md(result)
    (out / "paired_stats.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
