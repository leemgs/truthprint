#!/usr/bin/env python3
"""Document-level robustness of the ledger path, recomputed from committed data.

No model, no network, no new label.  Addresses review W2/Q2 (lexicon
dependence), W4/Q4 (document dependence and threshold calibration) and the
deployment question of what happens when a translated document loses
sentences or mixes translation conditions:

  A. Lexicon-dependence curve (W2/Q2).  The 4,800 NLLB translations are
     re-scored with the frozen Stage-2 lexicon after deleting a fraction of
     the open-class (agent/patient/predicate) surface markers per language,
     after deleting one lexical value at a time, and with a single-marker
     lexicon.  The closed-tier contract cat4 needs no open-class lexicon and
     is reported as the anchor.  This quantifies how much of the core6
     headline the 99.6% vocabulary overlap carries.

  B. Dependence and threshold calibration (W4/Q4).  The analytic block-null of
     the paper (App. W, Table 53) is validated by direct Monte Carlo on
     (i) the 800-fact generator ledger and (ii) the released 800-entry gold
     ledger, and by (iii) a repeated-block null built from the real extractor
     output on the 4,800 translations.  A document-attribution threshold sweep
     (t = 5..12 of 16) reports real attribution next to the exact i.i.d. null
     (per pair and any-of-50), and sentence-drop robustness compares the fixed
     >=8/16 rule with a relative >=50%-of-remaining rule.

  C. Mixed-condition documents.  A document whose 16 sentences come partly
     from one translation condition and partly from another still attributes
     at the same rate (4/8/12 swapped sentences, all 30 ordered condition
     pairs).

  D. Field-correlation-aware document bootstrap.  Resampling whole 6-field
     correctness vectors (not independent fields) gives a document-level
     interval for attribution and compares it with the product-of-rates
     binomial prediction.

  E. Hosted cache metadata audit (Q5): whether any committed hosted-output
     cache stores response ids or timestamps (none does).

Usage:
    python3 scripts/eval_document_robustness.py \
        --out ../paper/results/document_robustness
"""
from __future__ import annotations

import argparse
import copy
import glob
import hashlib
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))

import truthprint.multilingual as ml  # noqa: E402
from truthprint import challenge as ch  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS, contract_digest  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

RESULTS = ROOT / "paper" / "results"
FOLDER = RESULTS / "realmt_b2"
CONDITIONS = ("ko", "hi", "zh", "ar", "de", "rt")
_LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
CONTRACTS_EXT = {"cat4": CAT4, "cat6": CAT6, **CONTRACTS}
DOC_SENTS = 16
THRESHOLD = 8
SEED = 20261224
FRACS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0)
FRAC_SEEDS = 12
DIGITS = 12


def q(x: float) -> float:
    return round(float(x), DIGITS)


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def load_corpus(folder: Path):
    facts: dict[str, dict] = {}
    docs: dict[str, list[str]] = {}
    doc_order: list[str] = []
    for r in read_jsonl(folder / "01_source_items.jsonl"):
        doc_order.append(r["doc_id"])
        docs[r["doc_id"]] = []
        for f in r["facts"]:
            facts[f["sent_id"]] = {k: f[k] for k in FIELDS}
            docs[r["doc_id"]].append(f["sent_id"])
    trs = read_jsonl(folder / "02_transformations.jsonl")
    parsed = []
    for t in trs:
        tag = t["transform_id"].rsplit("-", 1)[1]
        parsed.append((tag, t["sent_id"], t["output_text"]))
    return facts, docs, doc_order, parsed


def score(parsed, facts, docs, doc_order, contracts=("cat4", "core6", "full9")) -> dict:
    """Sentence TPR and >=8/16 document attribution per condition and contract."""
    ex = {}
    for tag, sid, text in parsed:
        ex[(tag, sid)] = extract_invariants(text, _LANG[tag])
    out = {}
    for cname in contracts:
        fs = CONTRACTS_EXT[cname]
        per = {}
        for cond in CONDITIONS:
            flags = {sid: all(ex[(cond, sid)][f] == facts[sid][f] for f in fs) for sid in facts}
            tpr = sum(flags.values()) / len(flags)
            ks = [sum(1 for s in docs[d] if flags[s]) for d in doc_order]
            attr = sum(1 for k in ks if k >= THRESHOLD) / len(ks)
            per[cond] = {"sentence_tpr": q(tpr), "document_attribution": q(attr),
                         "n_sent": len(flags), "n_doc": len(ks)}
        tprs = [per[c]["sentence_tpr"] for c in CONDITIONS]
        attrs = [per[c]["document_attribution"] for c in CONDITIONS]
        out[cname] = {
            "per_condition": per,
            "mean_sentence_tpr": q(sum(tprs) / len(tprs)),
            "mean_document_attribution": q(sum(attrs) / len(attrs)),
            "min_document_attribution": q(min(attrs)),
            "max_document_attribution": q(max(attrs)),
        }
    return out


# --------------------------------------------------------------------------- #
# A. Lexicon-dependence curve
# --------------------------------------------------------------------------- #
def _open_entries() -> dict[str, list[tuple[str, str, int]]]:
    """Per-language list of open-class lexicon marker entries."""
    by_lang: dict[str, list[tuple[str, str, int]]] = {l: [] for l in ("en", "ko", "hi", "zh", "ar", "de")}
    tables = (("agent", ml._AGENT), ("patient", ml._PATIENT), ("predicate", {"FIX": ml._FIX}))
    for fname, table in tables:
        for value, langmap in table.items():
            for lang, markers in langmap.items():
                for i in range(len(markers)):
                    by_lang[lang].append((fname, value, i))
    return by_lang


def _apply_mask(removed: dict[str, set[tuple[str, str, int]]]):
    """Return a context manager that temporarily removes lexicon entries."""
    orig = (ml._AGENT, ml._PATIENT, ml._FIX)
    A = copy.deepcopy(orig[0])
    P = copy.deepcopy(orig[1])
    F = copy.deepcopy(orig[2])
    for lang, rem in removed.items():
        for fname, value, i in rem:
            if fname == "agent":
                A[value][lang][i] = None
            elif fname == "patient":
                P[value][lang][i] = None
            else:
                F[lang][i] = None
    for t in (A, P):
        for value in t:
            for lang in t[value]:
                t[value][lang] = [x for x in t[value][lang] if x is not None]
    for lang in F:
        F[lang] = [x for x in F[lang] if x is not None]

    class _Ctx:
        def __enter__(self_inner):
            ml._AGENT, ml._PATIENT, ml._FIX = A, P, F
            return self_inner

        def __exit__(self_inner, *a):
            ml._AGENT, ml._PATIENT, ml._FIX = orig

    return _Ctx()


def lexicon_dependence(parsed, facts, docs, doc_order) -> dict:
    by_lang = _open_entries()
    base = score(parsed, facts, docs, doc_order)
    out: dict = {
        "n_open_markers": {k: len(v) for k, v in by_lang.items()},
        "n_open_markers_total": sum(len(v) for v in by_lang.values()),
        "baseline": base,
    }

    # random coverage decay, per language
    decay = []
    for frac in FRACS:
        rows = []
        for seed in range(FRAC_SEEDS):
            rng = random.Random(SEED + seed)
            removed = {}
            for lang, entries in by_lang.items():
                k = round(frac * len(entries))
                removed[lang] = set(rng.sample(entries, k))
            with _apply_mask(removed):
                s = score(parsed, facts, docs, doc_order, contracts=("cat4", "core6", "full9"))
            rows.append(s)
        per_cond_tpr, per_cond_doc = defaultdict(list), defaultdict(list)
        for r in rows:
            for c in CONDITIONS:
                per_cond_tpr[c].append(r["core6"]["per_condition"][c]["sentence_tpr"])
                per_cond_doc[c].append(r["core6"]["per_condition"][c]["document_attribution"])
        tpr_mean = sum(sum(v) / len(v) for v in per_cond_tpr.values()) / len(CONDITIONS)
        doc_mean = sum(sum(v) / len(v) for v in per_cond_doc.values()) / len(CONDITIONS)
        doc_min = min(sum(v) / len(v) for v in per_cond_doc.values())
        base_tpr = base["core6"]["mean_sentence_tpr"]
        cat4_tpr = base["cat4"]["mean_sentence_tpr"]
        decay.append({
            "removed_fraction_per_language": frac,
            "seeds": FRAC_SEEDS,
            "core6_mean_sentence_tpr": q(tpr_mean),
            "core6_doc_attribution_mean": q(doc_mean),
            "core6_doc_attribution_min_condition": q(doc_min),
            "per_condition_sentence_tpr": {c: q(sum(per_cond_tpr[c]) / len(per_cond_tpr[c])) for c in CONDITIONS},
            "per_condition_doc_attribution": {c: q(sum(per_cond_doc[c]) / len(per_cond_doc[c])) for c in CONDITIONS},
            "tpr_relative_to_baseline": q(tpr_mean / base_tpr) if base_tpr else None,
            "full9_mean_sentence_tpr": q(sum(r["full9"]["mean_sentence_tpr"] for r in rows) / len(rows)),
            "full9_doc_attribution_mean": q(sum(r["full9"]["mean_document_attribution"] for r in rows) / len(rows)),
        })
    out["coverage_decay"] = decay

    # leave-one-value-out (all languages, all markers of one open-class value)
    loo = []
    for value in list(ml._AGENT) + list(ml._PATIENT) + ["FIX"]:
        removed = {}
        for lang, entries in by_lang.items():
            removed[lang] = {e for e in entries if e[1] == value}
        with _apply_mask(removed):
            s = score(parsed, facts, docs, doc_order, contracts=("core6", "full9"))
        contract = "full9" if value in ml._PATIENT else "core6"
        field = "patient" if value in ml._PATIENT else ("agent" if value in ml._AGENT else "predicate")
        loo.append({
            "field": field, "value": value, "contract": contract,
            "n_markers_removed": sum(len(v) for v in removed.values()),
            "mean_sentence_tpr": s[contract]["mean_sentence_tpr"],
            "delta_sentence_tpr": q(s[contract]["mean_sentence_tpr"] - base[contract]["mean_sentence_tpr"]),
            "mean_document_attribution": s[contract]["mean_document_attribution"],
            "delta_document_attribution": q(s[contract]["mean_document_attribution"] - base[contract]["mean_document_attribution"]),
            "per_condition_document_attribution": {c: s[contract]["per_condition"][c]["document_attribution"] for c in CONDITIONS},
        })
    out["leave_one_value_out"] = loo

    # single-marker lexicon: keep only the first marker per (field, value, language)
    removed = {}
    for lang, entries in by_lang.items():
        first = {}
        rem = set()
        for e in entries:
            key = (e[0], e[1])
            if key not in first:
                first[key] = e[2]
            elif e[2] != first[key]:
                rem.add(e)
        removed[lang] = rem
    with _apply_mask(removed):
        s1 = score(parsed, facts, docs, doc_order, contracts=("cat4", "core6", "full9"))
    out["single_marker"] = {
        "markers_removed": sum(len(v) for v in removed.values()),
        "core6_mean_sentence_tpr": s1["core6"]["mean_sentence_tpr"],
        "core6_mean_document_attribution": s1["core6"]["mean_document_attribution"],
        "core6_min_document_attribution": s1["core6"]["min_document_attribution"],
        "per_condition_doc_attribution": {c: s1["core6"]["per_condition"][c]["document_attribution"] for c in CONDITIONS},
    }
    return out


# --------------------------------------------------------------------------- #
# B. Dependence validation, threshold sweep, sentence-drop robustness
# --------------------------------------------------------------------------- #
def _presence_masks(ledger_docs: list[list[int]]) -> list[int]:
    n_docs = len(ledger_docs)
    masks: dict[int, int] = defaultdict(int)
    for j, doc in enumerate(ledger_docs):
        for v in set(doc):
            masks[v] |= 1 << j
    return masks, n_docs


def mc_block_null(ledger_docs, space: int, s: int, n_query: int, seed: int) -> dict:
    """Monte Carlo per-pair and any-of-50 false attribution for the block null.

    A query document has m = 16/s independent contract values (drawn uniformly
    from the ``space`` contract values), each repeated s times; it is attributed
    to a ledger document when >= 8 of its 16 sentences match (a block matches
    when its value is among the ledger document's records).
    """
    masks, n_docs = _presence_masks(ledger_docs)
    rng = random.Random(seed)
    m = DOC_SENTS // s
    need = (THRESHOLD + s - 1) // s
    pair_hits = 0
    any_hits = 0
    for _ in range(n_query):
        counts = [0] * n_docs
        for _b in range(m):
            v = rng.randrange(space)
            mask = masks.get(v, 0)
            while mask:
                lsb = mask & -mask
                j = lsb.bit_length() - 1
                counts[j] += 1
                mask ^= lsb
        h = sum(1 for c in counts if c >= need)
        pair_hits += h
        if h:
            any_hits += 1
    pairs = n_query * n_docs
    rate = pair_hits / pairs
    pw = wilson_ci(pair_hits, pairs)
    aw = wilson_ci(any_hits, n_query)
    return {
        "n_query_docs": n_query,
        "pairs": pairs,
        "pair_hits": pair_hits,
        "pair_false_attribution_mc": q(rate),
        "pair_false_attribution_wilson": [q(pw[1]), q(pw[2])],
        "any_of_50_mc": q(any_hits / n_query),
        "any_of_50_wilson": [q(aw[1]), q(aw[2])],
    }


def block_model_exact(space: int = 192) -> dict:
    """Exact occupancy enumeration of the paper's block null (s=1,2,4,8,16)."""
    n = DOC_SENTS
    stir = [[0] * (n + 1) for _ in range(n + 1)]
    stir[0][0] = 1
    for i in range(1, n + 1):
        for k in range(1, i + 1):
            stir[i][k] = stir[i - 1][k - 1] + k * stir[i - 1][k]
    occ = {}
    for d in range(1, n + 1):
        falling = 1.0
        for j in range(d):
            falling *= (space - j)
        occ[d] = falling * stir[n][d] / (space ** n)
    out = {}
    for s in (1, 2, 4, 8, 16):
        m = n // s
        need = (THRESHOLD + s - 1) // s
        rate = 0.0
        for d, pd in occ.items():
            p_hit = d / space
            tail = sum(math.comb(m, k) * p_hit ** k * (1 - p_hit) ** (m - k) for k in range(need, m + 1))
            rate += pd * tail
        out[str(s)] = q(rate)
    return out


def _ledger_docs_from_facts(facts_dict: dict, docs: dict, doc_order: list[str], fields: list[str]):
    """Map each gold record to an integer id over the observed distinct values."""
    tuples = {}
    for sid in facts_dict:
        t = tuple(facts_dict[sid][f] for f in fields)
        tuples[sid] = t
    uniq = sorted(set(tuples.values()))
    idx = {t: i for i, t in enumerate(uniq)}
    ledger = [[idx[tuples[s]] for s in docs[d]] for d in doc_order]
    return ledger, len(uniq)


def dependence_validation(parsed, facts, docs, doc_order, baseline) -> dict:
    out: dict = {"block_model_exact": block_model_exact(192)}
    core = CONTRACTS["core6"]

    # (i) generator ledger (seed 7; 800 facts; same source as App. I floor)
    rng = random.Random(7)
    gen_facts = {}
    gen_docs, gen_order = {}, []
    for di in range(50):
        did = f"G{di + 1:04d}"
        gen_order.append(did)
        gen_docs[did] = []
        for si in range(DOC_SENTS):
            inv = ch.ext_invariants(ch.sample_fact(rng))
            sid = f"{did}-s{si + 1}"
            gen_facts[sid] = inv
            gen_docs[did].append(sid)
    led_gen, D_gen = _ledger_docs_from_facts(gen_facts, gen_docs, gen_order, core)
    led_rel, D_rel = _ledger_docs_from_facts(facts, docs, doc_order, core)
    out["generator_ledger"] = {"distinct_values": D_gen, "n_docs": len(led_gen), "n_records": sum(len(d) for d in led_gen)}
    out["released_ledger"] = {"distinct_values": D_rel, "n_docs": len(led_rel), "n_records": sum(len(d) for d in led_rel)}

    n_map = {1: 400000, 2: 200000, 4: 100000, 8: 50000, 16: 50000}
    val = {"generator_ledger": {}, "released_ledger": {}}
    for label, led, D in (("generator_ledger", led_gen, D_gen), ("released_ledger", led_rel, D_rel)):
        for s, nq in n_map.items():
            res = mc_block_null(led, D, s, nq, SEED + 100 + s)
            exact = out["block_model_exact"][str(s)]
            res["exact_model"] = exact
            res["ratio_mc_to_model"] = q(res["pair_false_attribution_mc"] / exact) if exact else None
            val[label][str(s)] = res
    out["block_model_validation"] = val

    # (ii) repeated-block null with the real extractor output on the translations
    ex = {}
    for tag, sid, text in parsed:
        ex[(tag, sid)] = extract_invariants(text, _LANG[tag])
    complete = []
    for tag, sid, _ in parsed:
        got = ex[(tag, sid)]
        if all(got[f] is not None for f in core):
            complete.append(tuple(got[f] for f in core))
    uniq_rel = sorted({tuple(facts[s][f] for f in core) for s in facts})
    rel_idx = {t: i for i, t in enumerate(uniq_rel)}
    # map complete extracted records into the released ledger's value space if they equal a gold value
    val_map = rel_idx
    complete_ids = [val_map[t] for t in complete if t in val_map]
    masks, n_docs = _presence_masks(led_rel)
    rng = random.Random(SEED + 500)
    # how skewed is the extractor's emitted-record distribution relative to the
    # uniform-contract model?  (weighted presence per value and the per-sentence
    # cross-collision probability with the released gold ledger)
    from collections import Counter as _Counter
    ext_cnt = _Counter(complete_ids)
    gold_cnt = _Counter(rel_idx[tuple(facts[s][f] for f in core)] for s in facts)
    n_comp = max(1, sum(ext_cnt.values()))
    weighted_presence = sum(c * bin(masks[v]).count("1") for v, c in ext_cnt.items()) / n_comp
    cross = sum(c / n_comp * gold_cnt[v] / len(facts) for v, c in ext_cnt.items())
    real_null = {
        "complete_records": len(complete), "n_translations": len(parsed),
        "complete_fraction": q(len(complete) / len(parsed)),
        "complete_share_in_released_space": q(len(complete_ids) / max(1, len(complete))),
        "distinct_emitted_records": len(ext_cnt),
        "weighted_presence_docs_of_50": q(weighted_presence),
        "uniform_presence_docs_of_50": q(sum(bin(m).count("1") for m in masks.values()) / max(1, len(masks))),
        "cross_collision_probability_with_gold": q(cross),
        "gold_collision_floor": q(sum(v * (v - 1) for v in gold_cnt.values()) / (len(facts) * (len(facts) - 1))),
    }
    for s in (1, 2, 4, 8, 16):
        m = DOC_SENTS // s
        need = (THRESHOLD + s - 1) // s
        nq = 200000 if s == 1 else 100000
        pair_hits = any_hits = 0
        for _ in range(nq):
            counts = [0] * n_docs
            for _b in range(m):
                if not complete_ids:
                    continue
                v = complete_ids[rng.randrange(len(complete_ids))]
                mask = masks.get(v, 0)
                while mask:
                    lsb = mask & -mask
                    j = lsb.bit_length() - 1
                    counts[j] += 1
                    mask ^= lsb
            h = sum(1 for c in counts if c >= need)
            pair_hits += h
            if h:
                any_hits += 1
        pairs = nq * n_docs
        pw = wilson_ci(pair_hits, pairs)
        real_null[str(s)] = {
            "n_query_docs": nq, "pairs": pairs, "pair_hits": pair_hits,
            "pair_false_attribution": q(pair_hits / pairs),
            "pair_false_attribution_wilson": [q(pw[1]), q(pw[2])],
            "any_of_50": q(any_hits / nq),
            "exact_model": out["block_model_exact"][str(s)],
            "ratio_to_model": q((pair_hits / pairs) / out["block_model_exact"][str(s)]),
        }
    out["real_extractor_repeated_block"] = real_null

    # (iii) threshold sweep: real attribution vs exact i.i.d. null
    space = 192
    n = DOC_SENTS
    stir = [[0] * (n + 1) for _ in range(n + 1)]
    stir[0][0] = 1
    for i in range(1, n + 1):
        for k in range(1, i + 1):
            stir[i][k] = stir[i - 1][k - 1] + k * stir[i - 1][k]
    occ = {}
    for d in range(1, n + 1):
        falling = 1.0
        for j in range(d):
            falling *= (space - j)
        occ[d] = falling * stir[n][d] / (space ** n)
    ex_flags = {c: {sid: all(ex[(c, sid)][f] == facts[sid][f] for f in core) for sid in facts} for c in CONDITIONS}
    sweep = []
    for t in range(5, 13):
        per = {}
        for c in CONDITIONS:
            ks = [sum(1 for s in docs[d] if ex_flags[c][s]) for d in doc_order]
            per[c] = q(sum(1 for k in ks if k >= t) / len(ks))
        p_null = 0.0
        for d, pd in occ.items():
            p = d / space
            p_null += pd * sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(t, n + 1))
        sweep.append({
            "threshold": t,
            "per_condition_document_attribution": per,
            "mean_document_attribution": q(sum(per.values()) / len(per)),
            "min_document_attribution": q(min(per.values())),
            "iid_null_pair": q(p_null),
            "iid_null_any_of_50": q(1 - (1 - p_null) ** 50),
        })
    out["threshold_sweep"] = sweep

    # (iv) sentence-drop robustness: fixed >=8/16 vs relative >=50% of remaining
    rng = random.Random(SEED + 700)
    drops = []
    for d in (0, 1, 2, 4, 6, 8):
        keep = DOC_SENTS - d
        for rule in ("fixed_8_of_16", "relative_half"):
            per = {}
            for c in CONDITIONS:
                tot = 0.0
                reps = 1 if d == 0 else 200
                for _ in range(reps):
                    att = 0
                    for doc in doc_order:
                        sids = docs[doc][:]
                        if d:
                            sids = rng.sample(sids, keep)
                        k = sum(1 for s in sids if ex_flags[c][s])
                        need = THRESHOLD if rule == "fixed_8_of_16" else math.ceil(keep / 2)
                        att += k >= need
                    tot += att / len(doc_order)
                per[c] = q(tot / reps)
            need_abs = THRESHOLD if rule == "fixed_8_of_16" else math.ceil(keep / 2)
            p_null = 0.0
            for dd, pd in occ.items():
                p = dd / space
                p_null += pd * sum(math.comb(keep, k) * p ** k * (1 - p) ** (keep - k) for k in range(need_abs, keep + 1))
            drops.append({
                "dropped": d, "kept": keep, "rule": rule,
                "per_condition_document_attribution": per,
                "mean_document_attribution": q(sum(per.values()) / len(per)),
                "min_document_attribution": q(min(per.values())),
                "iid_null_pair": q(p_null),
                "iid_null_any_of_50": q(1 - (1 - p_null) ** 50),
            })
    out["sentence_drop"] = drops
    return out


# --------------------------------------------------------------------------- #
# C. Mixed-condition documents
# --------------------------------------------------------------------------- #
def mixed_condition(parsed, facts, docs, doc_order) -> dict:
    ex = {}
    for tag, sid, text in parsed:
        ex[(tag, sid)] = extract_invariants(text, _LANG[tag])
    core = CONTRACTS["core6"]
    flags = {c: {sid: all(ex[(c, sid)][f] == facts[sid][f] for f in core) for sid in facts} for c in CONDITIONS}
    out = {"k_swapped": {}}
    for k in (0, 4, 8, 12, 16):
        pair_vals = []
        for c1 in CONDITIONS:
            for c2 in CONDITIONS:
                if c1 == c2:
                    continue
                rep_vals = []
                for seed in range(10):
                    rng = random.Random(SEED + 900 + seed)
                    att = 0
                    for doc in doc_order:
                        sids = docs[doc][:]
                        swap = set(rng.sample(sids, k)) if k else set()
                        cnt = sum(flags[c2][s] if s in swap else flags[c1][s] for s in sids)
                        att += cnt >= THRESHOLD
                    rep_vals.append(att / len(doc_order))
                pair_vals.append(sum(rep_vals) / len(rep_vals))
        out["k_swapped"][str(k)] = {
            "n_ordered_pairs": len(pair_vals),
            "mean_document_attribution": q(sum(pair_vals) / len(pair_vals)),
            "min_pair_document_attribution": q(min(pair_vals)),
            "max_pair_document_attribution": q(max(pair_vals)),
        }
    return out


# --------------------------------------------------------------------------- #
# D. Field-correlation-aware bootstrap of document attribution
# --------------------------------------------------------------------------- #
def field_correlation_bootstrap(parsed, facts, docs, doc_order) -> dict:
    ex = {}
    for tag, sid, text in parsed:
        ex[(tag, sid)] = extract_invariants(text, _LANG[tag])
    core = CONTRACTS["core6"]
    out = {}
    for c in CONDITIONS:
        sids = list(facts)
        vecs = [tuple(1 if ex[(c, s)][f] == facts[s][f] else 0 for f in core) for s in sids]
        # measured on the 50 real documents
        by_sid = dict(zip(sids, vecs))
        meas = sum(1 for d in doc_order if sum(1 for s in docs[d] if all(by_sid[s])) >= THRESHOLD) / len(doc_order)
        # pairwise phi
        phi_max = 0.0
        for i in range(len(core)):
            for j in range(i + 1, len(core)):
                a = [v[i] for v in vecs]
                b = [v[j] for v in vecs]
                pa = sum(a) / len(a)
                pb = sum(b) / len(b)
                if pa in (0.0, 1.0) or pb in (0.0, 1.0):
                    continue
                p11 = sum(x * y for x, y in zip(a, b)) / len(a)
                phi = (p11 - pa * pb) / math.sqrt(pa * (1 - pa) * pb * (1 - pb))
                phi_max = max(phi_max, abs(phi))
        rng = random.Random(SEED + 1100)
        n_boot = 5000
        counts = []
        for _ in range(n_boot):
            ok = 0
            for _d in range(len(doc_order)):
                good = 0
                for _s in range(DOC_SENTS):
                    if all(vecs[rng.randrange(len(vecs))]):
                        good += 1
                ok += good >= THRESHOLD
            counts.append(ok / len(doc_order))
        counts.sort()
        prod = 1.0
        for i in range(len(core)):
            prod *= sum(v[i] for v in vecs) / len(vecs)
        qs = prod
        tail = sum(math.comb(DOC_SENTS, k) * qs ** k * (1 - qs) ** (DOC_SENTS - k) for k in range(THRESHOLD, DOC_SENTS + 1))
        out[c] = {
            "measured_document_attribution": q(meas),
            "max_abs_phi": q(phi_max),
            "bootstrap_mean": q(sum(counts) / len(counts)),
            "bootstrap_ci95": [q(counts[int(0.025 * n_boot)]), q(counts[int(0.975 * n_boot)])],
            "product_of_rates_prediction": q(tail),
            "n_boot": n_boot,
        }
    return out


# --------------------------------------------------------------------------- #
# E. Hosted cache metadata audit
# --------------------------------------------------------------------------- #
def hosted_cache_audit() -> dict:
    pats = ("response_id", "created", "timestamp", "request_id", "revision", "snapshot", "usage", "created_at")
    files = []
    meta_fields_found = 0
    model_files = 0
    for f in sorted(glob.glob(str(RESULTS / "**" / "*.jsonl"), recursive=True)):
        p = Path(f)
        rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        keys = set()
        for r in rows[:200]:
            keys |= set(r.keys())
        has_model = "model" in keys
        model_files += int(has_model)
        hits = sorted(k for k in keys if any(pat == k.lower() or pat in k.lower() for pat in pats))
        meta_fields_found += len(hits)
        if has_model or hits:
            files.append({
                "path": str(p.relative_to(ROOT)),
                "rows": len(rows),
                "model_field": has_model,
                "response_metadata_fields": hits,
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            })
    return {
        "n_jsonl_files_scanned": len(glob.glob(str(RESULTS / "**" / "*.jsonl"), recursive=True)),
        "n_files_with_model_field": model_files,
        "response_metadata_fields_found": meta_fields_found,
        "response_id_or_timestamp_recorded": False if meta_fields_found == 0 else True,
        "files": files,
    }


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #
def render_md(res: dict) -> str:
    L = ["# Document-level robustness: lexicon dependence, dependence validation, thresholds, sentence loss, mixed conditions",
         "", "Recomputed from committed data only (no model, no API): `scripts/eval_document_robustness.py`.", ""]
    a = res["lexicon_dependence"]
    L += ["## A. Lexicon-dependence curve (core6, 4,800 NLLB translations)", "",
          f"Open-class lexicon markers: {a['n_open_markers_total']} ({a['n_open_markers']}). "
          f"Baseline: cat4 sentence TPR {a['baseline']['cat4']['mean_sentence_tpr']:.3f}, doc {a['baseline']['cat4']['mean_document_attribution']:.2f}--{a['baseline']['cat4']['max_document_attribution']:.2f}; "
          f"core6 sentence TPR {a['baseline']['core6']['mean_sentence_tpr']:.3f}, doc {a['baseline']['core6']['min_document_attribution']:.2f}--{a['baseline']['core6']['max_document_attribution']:.2f}.", "",
          "| Removed per language | core6 sent. TPR | core6 doc mean | core6 doc min cond. | TPR / baseline | full9 doc mean |",
          "|---|---|---|---|---|---|"]
    for r in a["coverage_decay"]:
        L.append(f"| {r['removed_fraction_per_language']:.0%} | {r['core6_mean_sentence_tpr']:.3f} | {r['core6_doc_attribution_mean']:.3f} | "
                 f"{r['core6_doc_attribution_min_condition']:.3f} | {r['tpr_relative_to_baseline']:.3f} | {r['full9_doc_attribution_mean']:.3f} |")
    L += ["", "Leave-one-value-out (all languages):", "",
          "| Field | Value | Contract | removed | sent. TPR | d TPR | doc attr | d doc |", "|---|---|---|---:|---:|---:|---:|---:|"]
    for r in a["leave_one_value_out"]:
        L.append(f"| {r['field']} | {r['value']} | {r['contract']} | {r['n_markers_removed']} | {r['mean_sentence_tpr']:.3f} | "
                 f"{r['delta_sentence_tpr']:+.3f} | {r['mean_document_attribution']:.3f} | {r['delta_document_attribution']:+.3f} |")
    sm = a["single_marker"]
    L += ["", f"Single-marker lexicon (one marker per field-value-language, {sm['markers_removed']} removed): "
          f"core6 sent. TPR {sm['core6_mean_sentence_tpr']:.3f}, doc {sm['core6_mean_document_attribution']:.3f} (min {sm['core6_min_document_attribution']:.3f}).", ""]

    b = res["dependence_validation"]
    L += ["## B. Dependence validation, threshold sweep, sentence-drop robustness", "",
          f"Generator ledger: {b['generator_ledger']}; released ledger: {b['released_ledger']}.", "",
          "### Block-null Monte Carlo vs exact model (per-pair false attribution)", "",
          "| s | exact model | gen. ledger MC | ratio | released ledger MC | ratio |", "|---|---:|---:|---:|---:|---:|"]
    for s in ("1", "2", "4", "8", "16"):
        g = b["block_model_validation"]["generator_ledger"][s]
        r = b["block_model_validation"]["released_ledger"][s]
        L.append(f"| {s} | {g['exact_model']:.2e} | {g['pair_false_attribution_mc']:.2e} | {g['ratio_mc_to_model']:.2f} | "
                 f"{r['pair_false_attribution_mc']:.2e} | {r['ratio_mc_to_model']:.2f} |")
    rn = b["real_extractor_repeated_block"]
    L += ["", f"Real-extractor repeated-block null (complete extracted records {rn['complete_records']}/{rn['n_translations']} = {rn['complete_fraction']:.3f}; "
          f"{rn['complete_share_in_released_space']:.3f} of complete records lie in the released 187-value space; "
          f"emitted records: {rn['distinct_emitted_records']} distinct, cross-collision with gold {rn['cross_collision_probability_with_gold']:.5f} vs gold floor {rn['gold_collision_floor']:.5f}, "
          f"weighted presence {rn['weighted_presence_docs_of_50']:.2f}/50 vs uniform {rn['uniform_presence_docs_of_50']:.2f}/50):", "",
          "| s | pair false attribution [Wilson] | exact model | ratio |", "|---|---:|---:|---:|"]
    for s in ("1", "2", "4", "8", "16"):
        r = rn[s]
        L.append(f"| {s} | {r['pair_false_attribution']:.2e} [{r['pair_false_attribution_wilson'][0]:.2e}, {r['pair_false_attribution_wilson'][1]:.2e}] | {r['exact_model']:.2e} | {r['ratio_to_model']:.2f} |")
    L += ["", "### Document-attribution threshold sweep (core6)", "",
          "| threshold t | mean attribution | min cond. | per condition (ko/hi/zh/ar/de/rt) | i.i.d. null per pair | any-of-50 |", "|---:|---:|---:|---|---:|---:|"]
    for r in b["threshold_sweep"]:
        pc = "/".join(f"{r['per_condition_document_attribution'][c]:.2f}" for c in CONDITIONS)
        L.append(f"| {r['threshold']} | {r['mean_document_attribution']:.3f} | {r['min_document_attribution']:.2f} | {pc} | {r['iid_null_pair']:.2e} | {r['iid_null_any_of_50']:.2e} |")
    L += ["", "### Sentence-drop robustness (random removal of d sentences, 200 draws)", "",
          "| dropped | kept | rule | mean attribution | min cond. | i.i.d. null per pair | any-of-50 |", "|---:|---:|---|---:|---:|---:|---:|"]
    for r in b["sentence_drop"]:
        L.append(f"| {r['dropped']} | {r['kept']} | {r['rule']} | {r['mean_document_attribution']:.3f} | {r['min_document_attribution']:.2f} | {r['iid_null_pair']:.2e} | {r['iid_null_any_of_50']:.2e} |")
    L.append("")

    c = res["mixed_condition"]["k_swapped"]
    L += ["## C. Mixed-condition documents (k sentences from a second language translation)", "",
          "| k swapped | mean doc attr | min pair | max pair |", "|---:|---:|---:|---:|"]
    for k, v in c.items():
        L.append(f"| {k} | {v['mean_document_attribution']:.3f} | {v['min_pair_document_attribution']:.3f} | {v['max_pair_document_attribution']:.3f} |")
    L.append("")

    d = res["field_correlation_bootstrap"]
    L += ["## D. Field-correlation-aware document bootstrap (5,000 resamples of 16-sentence documents)", "",
          "| cond | measured doc attr | max abs phi | bootstrap mean | bootstrap 95% CI | product-of-rates prediction |", "|---|---:|---:|---:|---|---:|"]
    for cond, v in d.items():
        L.append(f"| {cond} | {v['measured_document_attribution']:.3f} | {v['max_abs_phi']:.3f} | {v['bootstrap_mean']:.3f} | "
                 f"[{v['bootstrap_ci95'][0]:.3f}, {v['bootstrap_ci95'][1]:.3f}] | {v['product_of_rates_prediction']:.3f} |")
    L.append("")

    e = res["hosted_cache_audit"]
    L += ["## E. Hosted cache metadata audit", "",
          f"{e['n_jsonl_files_scanned']} JSONL files scanned; {e['n_files_with_model_field']} carry a `model` field; "
          f"response-metadata fields found: {e['response_metadata_fields_found']} "
          f"(`response_id_or_timestamp_recorded = {e['response_id_or_timestamp_recorded']}`).", ""]
    return "\n".join(L)


def run(out_base: Path) -> dict:
    facts, docs, doc_order, parsed = load_corpus(FOLDER)
    res = {
        "config": {"seed": SEED, "frac_seeds": FRAC_SEEDS, "contracts": {k: v for k, v in CONTRACTS_EXT.items()},
                   "doc_sents": DOC_SENTS, "threshold": THRESHOLD, "conditions": list(CONDITIONS)},
        "lexicon_dependence": lexicon_dependence(parsed, facts, docs, doc_order),
    }
    base = res["lexicon_dependence"]["baseline"]
    res["dependence_validation"] = dependence_validation(parsed, facts, docs, doc_order, base)
    res["mixed_condition"] = mixed_condition(parsed, facts, docs, doc_order)
    res["field_correlation_bootstrap"] = field_correlation_bootstrap(parsed, facts, docs, doc_order)
    res["hosted_cache_audit"] = hosted_cache_audit()
    out_base.parent.mkdir(parents=True, exist_ok=True)
    out_base.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    out_base.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "document_robustness"))
    args = ap.parse_args()
    res = run(Path(args.out))
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
