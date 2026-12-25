#!/usr/bin/env python3
"""Measured false-positive rates for the closed-categorical contract cat4 (R16, W4/Q2).

The R15 blind review (W4, Q2) objects that the headline contract cat4
(polarity, quantity, time direction, attribution; H2 = 5.48 bits < tau = 32)
carries only an analytic sentence FPR (2.12e-2, the bias-corrected collision
estimate f_C of App. Z.5) and an analytic id-free pair null (6.2e-2), while
measured end-to-end FPRs were reported for core6/robust7/full9 only.

This script measures the missing rates on the committed real-MT run
``paper/results/realmt_b2`` (800 gold facts, 50 documents x 16 sentences,
4,800 NLLB translations in six conditions; frozen Stage-2 lexicon; no model,
no network, no new label), offline and deterministically:

  A. id-addressed sentence-level FPR: null trial = (real NLLB translation,
     unrelated gold ledger entry), 4,800 x 799 = 3,835,200 trials per policy;
     a trial accepts iff any candidate record's cat4 digest equals the
     unrelated entry's gold cat4 digest.  Five parser-search policies
     (single / ambig / variants / langs / all; q <= 5) reuse the candidate
     generator of ``eval_e2e_fpr_calibration.py``.  The single-parser rate is
     compared with the analytic floor a(tau) = f_C + (1-f_C) 2^-tau and
     decomposed by record completeness (a translation that leaves a cat4 field
     unread cannot collide), mirroring the core6 decomposition of
     ``eval_fpr_gap_decomposition.py``.

  B. id-addressed document-level FPR: a mismatched registered document entry
     supplied with sentence ids (position-aligned: query sentence i versus the
     wrong document's sentence i), 6 conditions x 50 query documents x 49
     wrong documents = 14,700 document pairs, >= 8/16 document rule.

  C. id-free: sentence level (matches any of the 800 ledger entries) and
     document level (unordered: a query sentence may match any of the wrong
     document's 16 records; falsely attributed when >= 8/16 sentences match),
     14,700 document pairs per policy.

  D. id-free ledger-size operating curve: family-wise expected false-match
     rate 1-(1-p_pair)^N for N in {10, 10^2, 10^3, 10^4, 10^5} and the
     largest ledger N_max at a 1% / 5% budget, for cat4, cat6, core6,
     robust7 and full9, from the analytic id-free pair null
     P[Bin(16, q) >= 8], q = 1-(1-f_C)^16 (measured for cat4 alongside).

Every number is recomputed from the committed corpus; nothing is simulated or
fabricated.

Usage:
    python3 scripts/eval_cat4_measured_fpr.py \
        --folder ../paper/results/realmt_b2 --out ../paper/results/cat4_measured_fpr
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import eval_e2e_fpr_calibration as E2E  # noqa: E402
import eval_holdout_generalization as HG  # noqa: E402
from truthprint.provenance import CONTRACTS, contract_digest  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

CONTRACT = "cat4"
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL_CONTRACTS = {"cat4": CAT4, "cat6": CAT6, **CONTRACTS}
CONTRACT_ORDER = ("cat4", "cat6", "core6", "robust7", "full9")
CONDS = ("ar", "de", "hi", "ko", "rt", "zh")
POLICIES = ("single", "ambig", "variants", "langs", "all")
N = 16
K_DOC = 8
TAU = 32
N_LEDGER_GRID = (10, 100, 1000, 10000, 100000)
BUDGETS = (0.01, 0.05)


def q(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def binom_tail(n: int, p: float, k: int) -> float:
    """P[Bin(n, p) >= k]."""
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0 if k <= n else 0.0
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def id_free_pair_null(f_sentence: float, n: int = N, k: int = K_DOC) -> float:
    """Analytic id-free document-pair null from a sentence collision floor.

    A query sentence matches at least one of the ledger document's n records
    with probability q = 1-(1-f)^n; the document is attributed when k of its n
    sentences match (Proposition ``prop:floor`` majority tail).
    """
    qq = 1.0 - (1.0 - f_sentence) ** n
    return binom_tail(n, qq, k)


def id_addressed_a(f_sentence: float, tau: int = TAU) -> float:
    """a(tau) = f + (1-f) 2^-tau (Lemma 3 / Proposition 4)."""
    return f_sentence + (1.0 - f_sentence) * (2.0 ** -tau)


def fwer(p_pair: float, ledger_n: int) -> float:
    """Family-wise expected false-match rate 1-(1-p_pair)^N (evaluated stably)."""
    if p_pair <= 0.0:
        return 0.0
    if p_pair >= 1.0:
        return 1.0
    return -math.expm1(ledger_n * math.log1p(-p_pair))


def n_max_budget(p_pair: float, budget: float) -> int:
    """Largest ledger size N with 1-(1-p_pair)^N <= budget (0 if none)."""
    if p_pair <= 0.0:
        return 10 ** 12  # no finite limit at this precision
    if p_pair >= 1.0:
        return 0
    n = math.floor(math.log1p(-budget) / math.log1p(-p_pair))
    return int(max(0, n))


def wilson_rate(successes: int, n: int) -> list[float]:
    p, lo, hi = wilson_ci(successes, n)
    return [q(p), q(lo), q(hi)]


# --------------------------------------------------------------------------- #
# Candidate records (shared with eval_e2e_fpr_calibration.py)
# --------------------------------------------------------------------------- #
def build_candidates(trs: list[dict]) -> dict[str, dict[str, list[dict]]]:
    cands: dict[str, dict[str, list[dict]]] = {}
    for t in trs:
        cond = t["transform_id"].rsplit("-", 1)[-1]
        cands[t["transform_id"]] = E2E.candidate_records(t["output_text"], E2E._LANG[cond])
    return cands


def candidate_set_sizes(cands, fields) -> dict:
    """q per policy: distinct contract digests per translation (and full records)."""
    out = {}
    for p in POLICIES:
        dig_sizes = []
        rec_sizes = []
        for bypol in cands.values():
            recs = {contract_digest(r, fields) for r in bypol[p]}
            dig_sizes.append(len(recs))
            rec_sizes.append(len({tuple(r.get(k) for k in E2E.FIELDS) for r in bypol[p]}))
        out[p] = {
            "mean_q_contract": q(sum(dig_sizes) / len(dig_sizes), 4),
            "max_q_contract": max(dig_sizes),
            "texts_with_q_gt_1": sum(1 for s in dig_sizes if s > 1),
            "mean_q_record": q(sum(rec_sizes) / len(rec_sizes), 4),
            "max_q_record": max(rec_sizes),
            "n_texts": len(dig_sizes),
        }
    return out


# --------------------------------------------------------------------------- #
# A. Sentence level (id-addressed null trials) and completeness decomposition
# --------------------------------------------------------------------------- #
def sentence_null(gold: dict, trs: list[dict], cands, fields) -> dict:
    gdig = {sid: contract_digest(g, fields) for sid, g in gold.items()}
    n_gold = len(gold)
    gold_count = Counter(gdig.values())
    res: dict = {"policies": {}}
    for p in POLICIES:
        hits = 0
        query_any = 0
        nq = 0
        per_cond = defaultdict(lambda: [0, 0])
        any_cond = defaultdict(lambda: [0, 0])
        for t in trs:
            cond = t["transform_id"].rsplit("-", 1)[-1]
            digs = {contract_digest(r, fields) for r in cands[t["transform_id"]][p]}
            h = sum(gold_count.get(d, 0) for d in digs)
            if gdig[t["sent_id"]] in digs:
                h -= 1
            hits += h
            query_any += (h > 0)
            nq += 1
            per_cond[cond][0] += h
            per_cond[cond][1] += n_gold - 1
            any_cond[cond][0] += int(h > 0)
            any_cond[cond][1] += 1
        trials = nq * (n_gold - 1)
        res["policies"][p] = {
            "sentence_null_trials": trials,
            "sentence_null_accepts": hits,
            "sentence_fpr": wilson_rate(hits, trials),
            "queries_with_any_unrelated_match": [query_any, nq, q(query_any / nq, 4)],
            "queries_with_any_unrelated_match_by_condition": {
                c: q(any_cond[c][0] / any_cond[c][1], 4) for c in CONDS},
            "sentence_fpr_by_condition": {c: q(per_cond[c][0] / per_cond[c][1]) for c in CONDS},
        }
    return res


def completeness_decomposition(gold: dict, trs: list[dict], f_nominal: float) -> dict:
    """Single-parser cat4 FPR decomposed by complete records (mirrors core6)."""
    fields = CAT4
    gdig = {sid: contract_digest(g, fields) for sid, g in gold.items()}
    n_gold = len(gold)
    gold_count = Counter(gdig.values())
    c_hat = sum(c * c for c in gold_count.values()) / (n_gold * n_gold)
    f_ledger = (n_gold * c_hat - 1.0) / (n_gold - 1.0)

    n = len(trs)
    trials = n * (n_gold - 1)
    hits = hits_complete = hits_incomplete = 0
    n_complete = n_incomplete = 0
    missing_records = Counter()
    cond = defaultdict(lambda: {"translations": 0, "complete": 0, "incomplete": 0,
                                "hits": 0, "hits_complete": 0})
    for t in trs:
        c = t["transform_id"].rsplit("-", 1)[-1]
        lang = E2E._LANG[c]
        rec = E2E.extract_invariants(t["output_text"], lang)
        missing = [f for f in fields if rec.get(f) is None]
        d = contract_digest(rec, fields)
        own = 1 if gdig[t["sent_id"]] == d else 0
        h = gold_count.get(d, 0) - own
        hits += h
        v = cond[c]
        v["translations"] += 1
        v["hits"] += h
        if missing:
            n_incomplete += 1
            hits_incomplete += h
            v["incomplete"] += 1
            missing_records["+".join(missing)] += 1
        else:
            n_complete += 1
            hits_complete += h
            v["complete"] += 1
            v["hits_complete"] += h

    fp_all = wilson_rate(hits, trials)
    complete_trials = n_complete * (n_gold - 1)
    fp_comp = wilson_rate(hits_complete, complete_trials)
    inc_trials = n_incomplete * (n_gold - 1)
    if hits_incomplete:
        fp_inc = wilson_rate(hits_incomplete, inc_trials)
    else:
        fp_inc = [0.0, 0.0, q(wilson_ci(0, inc_trials)[2])]
    complete_share = n_complete / n
    incomplete_share = n_incomplete / n
    mixture = complete_share * f_nominal
    a_tau = id_addressed_a(f_nominal)
    by_cond = {}
    for c in CONDS:
        v = cond[c]
        f_all = v["hits"] / (v["translations"] * (n_gold - 1))
        f_comp = v["hits_complete"] / (v["complete"] * (n_gold - 1)) if v["complete"] else 0.0
        by_cond[c] = {
            "translations": v["translations"],
            "complete": v["complete"],
            "incomplete": v["incomplete"],
            "complete_share": q(v["complete"] / v["translations"]),
            "hits": v["hits"],
            "hits_complete": v["hits_complete"],
            "sentence_fpr": q(f_all),
            "sentence_fpr_conditional_complete": q(f_comp),
        }
    return {
        "n_translations": n,
        "trials": trials,
        "hits_total": hits,
        "sentence_fpr": fp_all,
        "complete_records": n_complete,
        "complete_share": q(complete_share),
        "incomplete_records": n_incomplete,
        "incomplete_share": q(incomplete_share),
        "hits_complete": hits_complete,
        "hits_incomplete": hits_incomplete,
        "complete_trials": complete_trials,
        "fpr_conditional_complete": fp_comp,
        "fpr_incomplete": fp_inc,
        "released_ledger_c_hat": q(c_hat, 8),
        "released_ledger_pairwise_collision": q(f_ledger, 8),
        "nominal_f_C": q(f_nominal, 8),
        "a_tau_32": q(a_tau, 10),
        "tag_term_1_minus_f_2_minus_tau": q((1.0 - f_nominal) * 2.0 ** -TAU, 12),
        "ratio_measured_to_f_C": q(fp_all[0] / f_nominal, 4),
        "gap_absolute": q(f_nominal - fp_all[0], 7),
        "gap_relative": q(1.0 - fp_all[0] / f_nominal, 4),
        "ratio_measured_to_ledger_collision": q(fp_all[0] / f_ledger, 4),
        "ratio_conditional_complete_to_f_C": q(fp_comp[0] / f_nominal, 4),
        "ratio_conditional_complete_to_ledger_collision": q(fp_comp[0] / f_ledger, 4),
        "mixture_prediction_complete_share_times_f_C": q(mixture, 7),
        "ratio_measured_to_mixture": q(fp_all[0] / mixture, 4),
        "by_condition": by_cond,
        "missing_field_combinations": dict(missing_records.most_common()),
    }


# --------------------------------------------------------------------------- #
# B/C. Document level: id-addressed (aligned sentence ids) and id-free
# --------------------------------------------------------------------------- #
def _position(sid: str) -> int:
    return int(sid.rsplit("-s", 1)[1])


def document_level(gold: dict, docs: dict, trs: list[dict], cands, fields) -> dict:
    """id-addressed (aligned ids) and id-free (unordered) document-pair FPR."""
    gdig = {sid: contract_digest(g, fields) for sid, g in gold.items()}
    # gold digests per ledger document, ordered by sentence position
    doc_digs = {}
    for d, sids in docs.items():
        ordered = sorted(sids, key=_position)
        doc_digs[d] = [gdig[s] for s in ordered]
    dig_docs: dict[bytes, set[str]] = defaultdict(set)
    for d, digests in doc_digs.items():
        for dg in digests:
            dig_docs[dg].add(d)
    # translations indexed by (cond, doc_id, position)
    tr_by = {}
    for t in trs:
        cond = t["transform_id"].rsplit("-", 1)[-1]
        tr_by[(cond, t["doc_id"], _position(t["sent_id"]))] = t["transform_id"]

    doc_ids = sorted(docs)
    n_docs = len(doc_ids)
    pairs = len(CONDS) * n_docs * (n_docs - 1)
    out = {"doc_pairs": pairs, "policies": {}}
    for p in POLICIES:
        # per-translation distinct cat4 digest set
        digset = {}
        for tid, bypol in cands.items():
            digset[tid] = {contract_digest(r, fields) for r in bypol[p]}
        # id-addressed: position-aligned wrong document entry
        ia_false = 0
        ia_any_doc = 0
        ia_match_hist = Counter()
        # id-free: unordered search over the wrong document's 16 records
        if_false = 0
        if_any_doc = 0
        if_match_hist = Counter()
        if_max_wrong_per_doc = 0
        if_false_by_cond = Counter()
        ia_false_by_cond = Counter()
        for cond in CONDS:
            for qd in doc_ids:
                n_ia_any = False
                n_if_any = 0
                for rd in doc_ids:
                    if rd == qd:
                        continue
                    ia_hits = 0
                    if_hits = 0
                    rd_set = set(doc_digs[rd])
                    for pos in range(1, N + 1):
                        tid = tr_by[(cond, qd, pos)]
                        digs = digset[tid]
                        if doc_digs[rd][pos - 1] in digs:      # aligned id
                            ia_hits += 1
                        if digs & rd_set:                        # unordered ledger doc
                            if_hits += 1
                    ia_match_hist[ia_hits] += 1
                    if_match_hist[if_hits] += 1
                    if ia_hits >= K_DOC:
                        ia_false += 1
                        ia_false_by_cond[cond] += 1
                        n_ia_any = True
                    if if_hits >= K_DOC:
                        if_false += 1
                        if_false_by_cond[cond] += 1
                        n_if_any += 1
                ia_any_doc += int(n_ia_any)
                if if_any_doc_flag(n_if_any):
                    if_any_doc += 1
                if_max_wrong_per_doc = max(if_max_wrong_per_doc, n_if_any)
        out["policies"][p] = {
            "id_addressed": {
                "doc_pairs": pairs,
                "false_pairs": ia_false,
                "doc_fpr_per_pair": wilson_rate(ia_false, pairs),
                "query_docs_with_any_false_doc": ia_any_doc,
                "n_query_doc_condition_units": len(CONDS) * n_docs,
                "matches_per_pair_histogram": {str(k): v for k, v in sorted(ia_match_hist.items())},
                "mean_sentences_matched_per_pair": q(
                    sum(k * v for k, v in ia_match_hist.items()) / pairs, 4),
                "max_sentences_matched": max(ia_match_hist),
                "false_pairs_by_condition": {c: ia_false_by_cond.get(c, 0) for c in CONDS},
            },
            "id_free": {
                "doc_pairs": pairs,
                "false_pairs": if_false,
                "doc_fpr_per_pair": wilson_rate(if_false, pairs),
                "query_docs_with_any_false_doc": if_any_doc,
                "n_query_doc_condition_units": len(CONDS) * n_docs,
                "max_false_docs_per_query_doc": if_max_wrong_per_doc,
                "matches_per_pair_histogram": {str(k): v for k, v in sorted(if_match_hist.items())},
                "mean_sentences_matched_per_pair": q(
                    sum(k * v for k, v in if_match_hist.items()) / pairs, 4),
                "max_sentences_matched": max(if_match_hist),
                "false_pairs_by_condition": {c: if_false_by_cond.get(c, 0) for c in CONDS},
            },
        }
    return out


def if_any_doc_flag(n_if_any: int) -> bool:
    return n_if_any > 0


# --------------------------------------------------------------------------- #
# D. id-free ledger-size operating curve
# --------------------------------------------------------------------------- #
def operating_curve(measured: dict, floors: dict, measured_sentence_fpr: float | None = None) -> dict:
    """Family-wise expected false-match rate and N_max at 1%/5% budgets."""
    rows = {}
    for c in CONTRACT_ORDER:
        f = floors[c]["f_C"]
        qq = 1.0 - (1.0 - f) ** N
        p_pair = id_free_pair_null(f)
        rows[c] = {
            "kind": "analytic object-collision floor (estimator_audit f_C)",
            "f_C": q(f, 8),
            "f_C_ci95": [q(floors[c]["ci"]["f_C_lo"], 8), q(floors[c]["ci"]["f_C_hi"], 8)],
            "sentence_floor": q(f, 8),
            "q16_sentence_matches_a_16_record_doc": q(qq, 6),
            "pair_null_id_free_8_16": p_pair,
            "fwer_by_ledger_N": {str(nn): fwer(p_pair, nn) for nn in N_LEDGER_GRID},
            "expected_false_matches_by_ledger_N": {str(nn): nn * p_pair for nn in N_LEDGER_GRID},
            "n_max_at_budget": {f"{int(b * 100)}pct": n_max_budget(p_pair, b) for b in BUDGETS},
        }
    # cat4 also with the measured single-parser id-free per-pair rate
    m = measured_sentence_fpr
    if m is not None:
        p_meas = measured["doc_fpr_per_pair"]
        pm = measured["false_pairs"] / measured["doc_pairs"]
        rows["cat4_measured_single"] = {
            "kind": "measured id-free document pairs (cat4, single parser, >=8/16)",
            "sentence_floor": q(m, 8),
            "pair_null_id_free_8_16": q(pm, 8),
            "pair_null_ci95": p_meas,
            "fwer_by_ledger_N": {str(nn): fwer(pm, nn) for nn in N_LEDGER_GRID},
            "expected_false_matches_by_ledger_N": {str(nn): nn * pm for nn in N_LEDGER_GRID},
            "n_max_at_budget": {f"{int(b * 100)}pct": n_max_budget(pm, b) for b in BUDGETS},
        }
        # cat4 analytic from the measured sentence FPR (single parser)
        p_from_meas = id_free_pair_null(m)
        rows["cat4_from_measured_sentence_fpr"] = {
            "kind": "analytic id-free pair null from the measured cat4 sentence FPR",
            "sentence_floor": q(m, 8),
            "pair_null_id_free_8_16": p_from_meas,
            "fwer_by_ledger_N": {str(nn): fwer(p_from_meas, nn) for nn in N_LEDGER_GRID},
            "expected_false_matches_by_ledger_N": {str(nn): nn * p_from_meas for nn in N_LEDGER_GRID},
            "n_max_at_budget": {f"{int(b * 100)}pct": n_max_budget(p_from_meas, b) for b in BUDGETS},
        }
    return rows


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def evaluate(folder: Path) -> dict:
    gold, docs, docs_of, trs = E2E.load_closed(folder)
    cands = build_candidates(trs)
    sizes = candidate_set_sizes(cands, CAT4)
    sent = sentence_null(gold, trs, cands, CAT4)
    singles = sent["policies"]["single"]["sentence_fpr"][0]

    est_path = folder.parent / "estimator_audit.json"
    ea = json.loads(est_path.read_text(encoding="utf-8"))
    floors = {c: {"f_C": float(ea["contracts"][c]["f_C"]), "ci": ea["contracts"][c]["ci"]}
              for c in CONTRACT_ORDER}
    f_nom = floors[CONTRACT]["f_C"]

    decomp = completeness_decomposition(gold, trs, f_nom)
    doclev = document_level(gold, docs, trs, cands, CAT4)
    measured_single_if = doclev["policies"]["single"]["id_free"]

    curve = operating_curve(measured_single_if, floors, singles)

    # analytic benchmarks next to the measured cat4 numbers
    analytic = {
        "a_tau_32_from_nominal_f_C": q(id_addressed_a(f_nom), 10),
        "id_addressed_sentence_pred_from_nominal_f_C": q(f_nom, 8),
        "id_addressed_doc_pair_pred": id_addressed_pair_null(f_nom),
        "id_free_pair_pred_from_nominal_f_C": id_free_pair_null(f_nom),
        "id_free_sentence_any_of_800_pred": q(1.0 - (1.0 - f_nom) ** len(gold), 6),
        "id_addressed_doc_pair_pred_from_measured_sentence": id_addressed_pair_null(singles),
        "id_free_pair_pred_from_measured_sentence": id_free_pair_null(singles),
    }

    return {
        "config": {
            "folder": folder.name,
            "contract": CONTRACT,
            "fields": CAT4,
            "n_gold_entries": len(gold),
            "unrelated_entries_per_translation": len(gold) - 1,
            "n_translations": len(trs),
            "conditions": list(CONDS),
            "policies": list(POLICIES),
            "doc_len": N,
            "doc_rule_threshold": K_DOC,
            "doc_pairs": len(CONDS) * len(docs) * (len(docs) - 1),
            "tau": TAU,
            "complete_definition": "all four cat4 fields read (no None); otherwise incomplete",
            "offline": True,
            "seed": None,
            "deterministic": True,
            "source": "code/scripts/eval_cat4_measured_fpr.py (offline re-score; no model, no network)",
        },
        "candidate_set_sizes": sizes,
        "sentence_level": sent,
        "completeness_decomposition": decomp,
        "document_level": doclev,
        "analytic_benchmarks": analytic,
        "operating_curve": curve,
    }


def id_addressed_pair_null(f_sentence: float, n: int = N, k: int = K_DOC, tau: int = TAU) -> float:
    """P[Bin(n, a) >= k] with a = f + (1-f) 2^-tau (entry supplied)."""
    return binom_tail(n, id_addressed_a(f_sentence, tau), k)


def pct(x: float) -> str:
    return f"{100.0 * x:.3g}%"


def render_md(res: dict) -> str:
    cx = res["completeness_decomposition"]
    sizes = res["candidate_set_sizes"]
    an = res["analytic_benchmarks"]
    L = ["# Measured cat4 false-positive rates (R16, W4/Q2)", "",
         "Offline, deterministic re-score of the committed real NLLB run (`paper/results/realmt_b2`; "
         "800 gold facts, 50 documents x 16 sentences, 4,800 translations, six conditions) with the "
         "frozen Stage-2 lexicon, the shared candidate generator of `eval_e2e_fpr_calibration.py` and "
         "the 8/16 document rule. No model, no network, no new label.", "",
         "## A. id-addressed sentence-level FPR (unrelated ledger entry supplied; 4,800 x 799 = 3,835,200 trials)",
         "",
         "| Policy | mean q / max (cat4 digests) | accepts | sentence FPR [Wilson 95% CI] | any-query (matches >=1 unrelated entry) |",
         "|---|---:|---:|---|---:|"]
    for p in POLICIES:
        s = res["sentence_level"]["policies"][p]
        z = sizes[p]
        L.append(f"| {p} | {z['mean_q_contract']:.3f} / {z['max_q_contract']} | {s['sentence_null_accepts']} | "
                 f"{s['sentence_fpr'][0]:.6f} [{s['sentence_fpr'][1]:.6f}, {s['sentence_fpr'][2]:.6f}] | "
                 f"{s['queries_with_any_unrelated_match'][2]:.4f} |")
    L += ["",
          f"Analytic floor a(tau=32) = f_C + (1-f_C) 2^-32 = {cx['a_tau_32']:.4e} with nominal f_C = "
          f"{cx['nominal_f_C']:.6f} (tag term (1-f)2^-32 = {cx['tag_term_1_minus_f_2_minus_tau']:.3e}); "
          f"measured single-parser cat4 FPR = {cx['sentence_fpr'][0]:.6f}, "
          f"ratio to f_C = {cx['ratio_measured_to_f_C']:.4f} ({100 * cx['gap_relative']:.1f}% below).",
          "",
          "### Completeness decomposition (single parser)",
          "",
          "| Quantity | Value |", "|---|---:|",
          f"| trials | {cx['trials']:,} |",
          f"| accepts (hits) | {cx['hits_total']:,} |",
          f"| complete cat4 records | {cx['complete_records']} ({cx['complete_share']:.4f}) |",
          f"| incomplete records (a cat4 field None) | {cx['incomplete_records']} ({cx['incomplete_share']:.4f}) |",
          f"| hits complete / incomplete | {cx['hits_complete']} / {cx['hits_incomplete']} |",
          f"| FPR given complete record [Wilson 95% CI] | {cx['fpr_conditional_complete'][0]:.6f} "
          f"[{cx['fpr_conditional_complete'][1]:.6f}, {cx['fpr_conditional_complete'][2]:.6f}] |",
          f"| released ledger c_hat / pairwise collision | {cx['released_ledger_c_hat']:.8f} / "
          f"{cx['released_ledger_pairwise_collision']:.8f} |",
          f"| measured / f_C; FPR|complete / f_C | {cx['ratio_measured_to_f_C']:.4f}; "
          f"{cx['ratio_conditional_complete_to_f_C']:.4f} |",
          f"| mixture prediction complete_share x f_C | {cx['mixture_prediction_complete_share_times_f_C']:.7f} "
          f"(measured / mixture {cx['ratio_measured_to_mixture']:.4f}) |",
          f"| missing-field combinations | {json.dumps(cx['missing_field_combinations'], ensure_ascii=False)} |",
          "",
          "| Cond | translations | complete | incomplete | hits | sentence FPR | FPR given complete |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for c, v in cx["by_condition"].items():
        L.append(f"| {c} | {v['translations']} | {v['complete']} | {v['incomplete']} | {v['hits']} | "
                 f"{v['sentence_fpr']:.6f} | {v['sentence_fpr_conditional_complete']:.6f} |")
    L += ["",
          "## B/C. Document level (6 conditions x 50 query x 49 wrong = 14,700 document pairs, >=8/16 rule)",
          "",
          "| Policy | id-addressed false pairs [CI] | id-free false pairs [CI] | id-free query docs with any false doc | id-free mean / max sentences matched per pair |",
          "|---|---|---|---:|---:|"]
    for p in POLICIES:
        v = res["document_level"]["policies"][p]
        ia, ifr = v["id_addressed"], v["id_free"]
        L.append(f"| {p} | {ia['false_pairs']}/{ia['doc_pairs']} "
                 f"[{ia['doc_fpr_per_pair'][1]:.2e}, {ia['doc_fpr_per_pair'][2]:.2e}] | "
                 f"{ifr['false_pairs']}/{ifr['doc_pairs']} "
                 f"[{ifr['doc_fpr_per_pair'][1]:.4f}, {ifr['doc_fpr_per_pair'][2]:.4f}] | "
                 f"{ifr['query_docs_with_any_false_doc']}/{ifr['n_query_doc_condition_units']} | "
                 f"{ifr['mean_sentences_matched_per_pair']:.2f} / {ifr['max_sentences_matched']} |")
    L += ["", "### id-free false pairs by condition (single parser)", "",
          "| Cond | false pairs / 2,450 |", "|---|---:|"]
    for c, v in res["document_level"]["policies"]["single"]["id_free"]["false_pairs_by_condition"].items():
        L.append(f"| {c} | {v} / 2,450 |")
    L += ["",
          "### Analytic benchmarks",
          "",
          "| Quantity | Value |", "|---|---:|"]
    for k, v in an.items():
        L.append(f"| {k} | {v:.6g} |" if isinstance(v, float) else f"| {k} | {v} |")
    L += ["",
          "## D. id-free ledger-size operating curve (>=8/16 document rule, 16-sentence documents)",
          "",
          "Family-wise expected false-match rate 1-(1-p_pair)^N for a ledger of N documents and the largest N at a 1% / 5% budget.",
          "",
          "| Contract (source) | sentence floor | p_pair id-free | N=10 | N=10^2 | N=10^3 | N=10^4 | N=10^5 | N_max @1% | N_max @5% |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, r in res["operating_curve"].items():
        fw = r["fwer_by_ledger_N"]
        nm = r["n_max_at_budget"]
        cells = " | ".join(f"{fw[str(nn)]:.2e}" for nn in N_LEDGER_GRID)
        L.append(f"| {name} | {r['sentence_floor']:.3e} | {r['pair_null_id_free_8_16']:.3e} | {cells} | "
                 f"{nm['1pct']:,} | {nm['5pct']:,} |")
    L += ["", "Notes: cat4 rows: `cat4` is the analytic floor from the nominal f_C of the 800-fact generator sample; "
          "`cat4_measured_single` is the measured id-free document-pair rate at >=8/16 (single parser); "
          "`cat4_from_measured_sentence_fpr` applies the Proposition 4 tail to the measured cat4 sentence FPR. "
          "N_max = floor(ln(1-budget)/ln(1-p_pair)); 0 means no ledger of size >=1 meets the budget.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=str(Path(__file__).resolve().parents[2] / "paper" / "results" / "realmt_b2"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "paper" / "results" / "cat4_measured_fpr"))
    args = ap.parse_args()
    folder = Path(args.folder)
    out = Path(args.out)
    res = evaluate(folder)
    out_json = out.with_suffix(".json")
    out_md = out.with_suffix(".md")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(res, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    out_md.write_text(render_md(res) + "\n", encoding="utf-8")
    print(f"[cat4 measured FPR] wrote {out_json} and {out_md}")
    cx = res["completeness_decomposition"]
    print(f"  id-addressed sentence FPR (single): {cx['sentence_fpr'][0]:.6f} "
          f"[{cx['sentence_fpr'][1]:.6f},{cx['sentence_fpr'][2]:.6f}]  f_C={cx['nominal_f_C']:.6f} "
          f"ratio={cx['ratio_measured_to_f_C']:.4f}")
    print(f"  complete={cx['complete_records']} ({cx['complete_share']:.3f}), "
          f"FPR|complete={cx['fpr_conditional_complete'][0]:.6f} (ratio {cx['ratio_conditional_complete_to_f_C']:.4f})")
    d = res["document_level"]["policies"]
    print(f"  id-addressed doc false pairs: " + ", ".join(f"{p}={d[p]['id_addressed']['false_pairs']}" for p in POLICIES))
    print(f"  id-free doc false pairs: " + ", ".join(f"{p}={d[p]['id_free']['false_pairs']}/{d[p]['id_free']['doc_pairs']}" for p in POLICIES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
