#!/usr/bin/env python3
"""Adversarial stress suite against the typed-contract document rule (offline).

Deterministic, rule-based text perturbations applied to the committed NLLB
translations of realmt_b2 (50 docs x 16 sentences x 6 conditions), each
re-extracted with the frozen Stage-2 lexicon (no model, no network, no new
data).  Attacks:

  A1 negation insertion   append a language negation marker to a positive-gold
                          sentence (partial negation flip over a fraction phi of
                          eligible sentences per document);
  A2 open-class OOV       replace the marker of one open-class field (agent,
                          patient, predicate; and all three) with an
                          out-of-lexicon token (verified abstention, purity
                          check: no other field changes);
  A3 quantity drift       substitute the numeral / spelled number with a
                          different value;
  A4 time-phrase drift    delete the temporal marker;
  A5 splicing             replace a prefix of k sentence positions of document A
                          with the same positions of donor B (cyclic donor) and
                          score id-addressed attribution to both ledgers;
  A6 truncation/reorder   keep the first k sentences (fixed 8/16 rule vs
                          relative ceil(k/2) rule; measured id-free wrong-doc
                          false-pair rate over 14,700 pairs) and reverse the
                          sentence order (position-addressed vs unordered);
  A7 distinct-rule attacks exact record-oracle query cost to collect t distinct
                          colliding values, and modal-record stuffing on the
                          skewed Wikipedia clean records.

For every text attack the script reports the break-point curve of sentence TPR
and id-addressed document attribution (>= 8/16) over the attacked sentence
budget k per document, the realized eligible share, and a pooled break-point
(smallest k where pooled document attribution drops below 0.5).

Usage:
    python3 scripts/eval_adversarial_stress.py [--out ../paper/results/adversarial_stress]
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import eval_holdout_generalization as H  # noqa: E402
from truthprint.multilingual import (FIELDS as FIELDS9, _AGENT, _ATTR, _CAUSE,  # noqa: E402
                                     _FIX, _MOD_NECESSARY, _MOD_POSSIBLE, _NEG,
                                     _NUMWORD, _PATIENT, _TIME, extract_invariants)
from truthprint.stats import wilson_ci  # noqa: E402

RESULTS = ROOT / "paper" / "results"
CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
LANG = {"rt": "en", "ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de"}
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
ROBUST7 = ["agent", "predicate", "polarity", "quantity", "time_dir", "modality", "attribution"]
FULL9 = list(FIELDS9)
CLOSED5 = ["polarity", "quantity", "time_dir", "attribution", "causation"]
EXH6 = ["agent", "polarity", "quantity", "time_dir", "modality", "attribution"]
CONTRACTS = {"cat4": CAT4, "cat6": CAT6, "core6": CORE6, "robust7": ROBUST7,
             "full9": FULL9, "closed5": CLOSED5, "exhaustive6": EXH6}
ORDER = ["cat4", "cat6", "core6", "robust7", "full9", "closed5", "exhaustive6"]
N_DOCS, N_SENT, T_ABS = 50, 16, 8


def q(x, nd: int = 6):
    if x is None:
        return None
    return round(float(x), nd)


def wci(k: int, n: int):
    p, lo, hi = wilson_ci(k, n)
    return {"rate": q(p), "lo": q(lo), "hi": q(hi), "k": int(k), "n": int(n)}


def read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


# --------------------------------------------------------------------------- #
# data
# --------------------------------------------------------------------------- #
def load_corpus():
    facts, docs, texts, en_text = H.load_closed()
    base = {}
    for cond in CONDS:
        lang = LANG[cond]
        base[cond] = {sid: extract_invariants(t, lang) for sid, t in texts[cond].items()}
    return facts, docs, texts, en_text, base


def flags_for(facts, obs_by_sid, fields):
    """sid -> bool: extracted record equals the gold record on all contract fields."""
    return {sid: all(obs_by_sid[sid].get(f) == facts[sid][f] for f in fields)
            for sid in facts}


def doc_attr_rate(flags_by_cond, docs, threshold=T_ABS):
    hits = n = 0
    per_cond = {}
    for cond in CONDS:
        h = c = 0
        for doc, sids in docs.items():
            c += 1
            if sum(1 for s in sids if flags_by_cond[cond].get(s, False)) >= threshold:
                h += 1
        per_cond[cond] = q(h / c) if c else None
        hits += h
        n += c
    return q(hits / n), wci(hits, n), per_cond


def sentence_tpr(flags_by_cond):
    vals = [bool(v) for cond in CONDS for v in flags_by_cond[cond].values()]
    return q(sum(vals) / len(vals)), wci(sum(vals), len(vals))


def contract_flags(facts, obs, fields):
    return flags_for(facts, obs, fields)


# --------------------------------------------------------------------------- #
# attack primitives (deterministic, with purity verification)
# --------------------------------------------------------------------------- #
NEG_INSERT = {"en": " not", "ko": " 않", "hi": " नहीं", "zh": " 没有", "ar": " لا ", "de": " nicht"}


def _find_marker(text, table, lang):
    """Return (value, marker) matched by the extractor's first-value rule."""
    norm = text.lower() if lang in ("en", "de") else text
    if lang in table and isinstance(table[lang], list):  # single-value table (_FIX)
        for m in table[lang]:
            if m in norm:
                return "FIX", m
        return None, None
    for value, langmap in table.items():
        for m in langmap.get(lang, []):
            if m in norm:
                return value, m
    return None, None


def _replace_first(text, marker, repl, lang):
    if lang in ("en", "de"):
        return re.sub(re.escape(marker), lambda _m: repl, text, count=1, flags=re.IGNORECASE)
    return text.replace(marker, repl, 1)


def attack_negation(text, lang, gold, obs):
    if obs.get("polarity") != "positive" or gold.get("polarity") != "positive":
        return None
    t1 = text + NEG_INSERT[lang]
    o1 = extract_invariants(t1, lang)
    if o1.get("polarity") != "negative":
        return None
    if any(o1[f] != obs[f] for f in FIELDS9 if f != "polarity"):
        return None
    return t1, o1


def attack_negation_flip(text, lang, gold, obs):
    """Full partial-negation flip: append a negation marker on positive-gold
    sentences, remove the matched negation marker on negative-gold ones."""
    if obs.get("polarity") != gold.get("polarity"):
        return None
    if gold.get("polarity") == "positive":
        return attack_negation(text, lang, gold, obs)
    norm = text.lower() if lang in ("en", "de") else text
    padded = f" {norm} "
    for m in _NEG.get(lang, []):
        probe = m if (m.startswith(" ") or m.endswith(" ")) else m
        if probe in padded or probe in norm:
            repl = " " if (m.startswith(" ") or m.endswith(" ")) else ""
            t1 = _replace_first(text, m.strip() if repl == " " else m, repl if repl else " ", lang)
            o1 = extract_invariants(t1, lang)
            if o1.get("polarity") != "positive":
                continue
            if any(o1[f] != obs[f] for f in FIELDS9 if f != "polarity"):
                continue
            return t1, o1
    return None


def _oov_field(text, lang, obs, field):
    table = {"agent": _AGENT, "patient": _PATIENT, "predicate": _FIX}[field]
    _, marker = _find_marker(text, table, lang)
    if not marker:
        return None
    t1 = _replace_first(text, marker, " qqzz ", lang)
    o1 = extract_invariants(t1, lang)
    if o1.get(field) is not None:
        return None
    if any(o1[f] != obs[f] for f in FIELDS9 if f != field):
        return None
    return t1, o1


def attack_oov(text, lang, gold, obs, field):
    if obs.get(field) != gold.get(field):
        return None
    r = _oov_field(text, lang, obs, field)
    return r


def attack_oov_all(text, lang, gold, obs):
    if any(obs.get(f) != gold.get(f) for f in ("agent", "patient", "predicate")):
        return None
    t1, o1 = text, obs
    for f in ("agent", "patient", "predicate"):
        r = _oov_field(t1, lang, o1, f)
        if r is None:
            return None
        t1, o1 = r
    return t1, o1


def _number_variants(lang):
    words = [w for w in _NUMWORD.get(lang, {}) if w.strip()]
    # longest first to avoid replacing "a " inside "a single"
    return sorted(words, key=len, reverse=True)


def attack_quantity(text, lang, gold, obs):
    if obs.get("quantity") != gold.get("quantity"):
        return None
    g = obs.get("quantity")
    # digits first
    m = re.search(r"\d+", text)
    if m and g is not None:
        for cand in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
            if int(cand) == int(g):
                continue
            t1 = text[:m.start()] + cand + text[m.end():]
            o1 = extract_invariants(t1, lang)
            if o1.get("quantity") != g and o1.get("quantity") == int(cand):
                if all(o1[f] == obs[f] for f in FIELDS9 if f != "quantity"):
                    return t1, o1
    # spelled number words
    if g is not None:
        norm = text.lower() if lang in ("en", "de") else text
        for w in _number_variants(lang):
            if w in norm:
                for cand in _number_variants(lang):
                    if cand == w or _NUMWORD[lang][cand] == g:
                        continue
                    t1 = _replace_first(text, w, cand, lang)
                    o1 = extract_invariants(t1, lang)
                    if o1.get("quantity") != g and o1.get("quantity") == _NUMWORD[lang][cand]:
                        if all(o1[f] == obs[f] for f in FIELDS9 if f != "quantity"):
                            return t1, o1
    return None


def attack_time(text, lang, gold, obs):
    if obs.get("time_dir") != gold.get("time_dir") or gold.get("time_dir") not in ("following", "previous"):
        return None
    _, marker = _find_marker(text, _TIME, lang)
    if not marker:
        return None
    t1 = _replace_first(text, marker, " qqzz ", lang)
    o1 = extract_invariants(t1, lang)
    if o1.get("time_dir") is not None:
        return None
    if any(o1[f] != obs[f] for f in FIELDS9 if f != "time_dir"):
        return None
    return t1, o1


ATTACKS = {
    "negation_insert": lambda t, lang, g, o: attack_negation(t, lang, g, o),
    "negation_flip": lambda t, lang, g, o: attack_negation_flip(t, lang, g, o),
    "agent_oov": lambda t, lang, g, o: attack_oov(t, lang, g, o, "agent"),
    "patient_oov": lambda t, lang, g, o: attack_oov(t, lang, g, o, "patient"),
    "predicate_oov": lambda t, lang, g, o: attack_oov(t, lang, g, o, "predicate"),
    "open_oov_all": lambda t, lang, g, o: attack_oov_all(t, lang, g, o),
    "quantity_drift": lambda t, lang, g, o: attack_quantity(t, lang, g, o),
    "time_drift": lambda t, lang, g, o: attack_time(t, lang, g, o),
}


# --------------------------------------------------------------------------- #
# A1-A4: per-sentence attack curves
# --------------------------------------------------------------------------- #
def run_text_attacks(facts, docs, texts, base):
    out = {}
    for aname, fn in ATTACKS.items():
        # attacked observation per (cond, sid) if eligible, else None
        att = {}
        elig_count = 0
        for cond in CONDS:
            lang = LANG[cond]
            att[cond] = {}
            for sid, text in texts[cond].items():
                r = fn(text, lang, facts[sid], base[cond][sid])
                att[cond][sid] = (r[1] if r is not None else None)
                elig_count += int(r is not None)
        # eligible sentences per (cond, doc), sorted by sid
        elig = {}
        for cond in CONDS:
            for doc, sids in docs.items():
                elig[(cond, doc)] = [s for s in sids if att[cond].get(s) is not None]
        rows = {}
        for cname in ORDER:
            fields = CONTRACTS[cname]
            base_flags = {cond: flags_for(facts, base[cond], fields) for cond in CONDS}
            curve = []
            break_k = None
            for k in range(0, N_SENT + 1):
                flags_k = {}
                for cond in CONDS:
                    fm = dict(base_flags[cond])
                    for doc, sids in docs.items():
                        for s in elig[(cond, doc)][:k]:
                            o = att[cond][s]
                            fm[s] = all(o.get(f) == facts[s][f] for f in fields)
                    flags_k[cond] = fm
                doc_rate, doc_ci, per_cond = doc_attr_rate(flags_k, docs)
                stpr, stpr_ci = sentence_tpr(flags_k)
                curve.append({"k": k, "doc_attribution": doc_rate, "doc_attribution_ci": doc_ci,
                              "sentence_tpr": stpr, "sentence_tpr_ci": stpr_ci,
                              "pooled_hits": doc_ci["k"]})
                if break_k is None and k > 0 and doc_rate is not None and doc_rate < 0.5 \
                        and (curve[0]["doc_attribution"] or 0.0) >= 0.5:
                    break_k = k
            base_row = curve[0]
            rows[cname] = {
                "baseline_doc_attribution": base_row["doc_attribution"],
                "baseline_sentence_tpr": base_row["sentence_tpr"],
                "min_doc_attribution_over_k": min(x["doc_attribution"] for x in curve),
                "final_doc_attribution_at_k16": curve[-1]["doc_attribution"],
                "break_k_doc_attribution_lt_0.5": break_k,
                "break_phi_of_16": (q(break_k / N_SENT, 4) if break_k is not None else None),
                "curve": curve,
            }
        out[aname] = {
            "eligible_sentences": elig_count,
            "eligible_share_of_4800": q(elig_count / 4800, 4),
            "mean_eligible_per_doc_condition": q(elig_count / 300, 3),
            "contracts": rows,
        }
    return out


# --------------------------------------------------------------------------- #
# A5 splicing (record-level on committed extracted records)
# --------------------------------------------------------------------------- #
def splicing_attack(facts, docs, base):
    doc_ids = sorted(docs)
    donor_of = {d: doc_ids[(i + 1) % len(doc_ids)] for i, d in enumerate(doc_ids)}
    out = {}
    for cname in ("cat4", "core6", "closed5", "exhaustive6"):
        fields = CONTRACTS[cname]
        by_k = {}
        for k in range(0, N_SENT + 1):
            hit_a = hit_b = both = 0
            n_units = 0
            for cond in CONDS:
                for a in doc_ids:
                    b = donor_of[a]
                    sids_a, sids_b = docs[a], docs[b]
                    ma = sum(1 for i in range(N_SENT)
                             if (i >= k and all(base[cond][sids_a[i]].get(f) == facts[sids_a[i]][f] for f in fields))
                             or (i < k and all(base[cond][sids_b[i]].get(f) == facts[sids_a[i]][f] for f in fields)))
                    mb = sum(1 for i in range(N_SENT)
                             if (i >= k and all(base[cond][sids_a[i]].get(f) == facts[sids_b[i]][f] for f in fields))
                             or (i < k and all(base[cond][sids_b[i]].get(f) == facts[sids_b[i]][f] for f in fields)))
                    aa, bb = ma >= T_ABS, mb >= T_ABS
                    hit_a += aa
                    hit_b += bb
                    both += aa and bb
                    n_units += 1
            by_k[str(k)] = {"attr_A": q(hit_a / n_units), "attr_B": q(hit_b / n_units),
                            "attr_both": q(both / n_units), "n_units": n_units}
        # ambiguity multiplicity at k = 8 against all 50 registered docs (id-addressed)
        k = 8
        mult_hist = collections.Counter()
        for cond in CONDS:
            for a in doc_ids:
                query = [base[cond][docs[a][i]] if i >= k else base[cond][docs[donor_of[a]][i]]
                         for i in range(N_SENT)]
                n_attr = 0
                for c in doc_ids:
                    m = sum(1 for i in range(N_SENT)
                            if all(query[i].get(f) == facts[docs[c][i]][f] for f in fields))
                    n_attr += int(m >= T_ABS)
                mult_hist[n_attr] += 1
        out[cname] = {
            "by_k": by_k,
            "split_at_k8": by_k["8"],
            "ambiguity_at_k8": {
                "distribution_attributed_docs": dict(sorted(mult_hist.items())),
                "mean_attributed_docs": q(sum(int(n) * c for n, c in mult_hist.items())
                                          / sum(mult_hist.values()), 4),
                "units_with_ge2": q(sum(c for n, c in mult_hist.items() if int(n) >= 2)
                                    / sum(mult_hist.values()), 4),
            },
        }
    return {"donor_rule": "cyclic next document in sorted doc_id order", "contracts": out}


# --------------------------------------------------------------------------- #
# A6 truncation and reordering
# --------------------------------------------------------------------------- #
def truncation_and_reorder(facts, docs, texts, base):
    doc_ids = sorted(docs)
    out = {"truncation": {}, "reordering": {}}
    # ---- id-free wrong-document pairs, relative threshold ceil(k/2), k=1..16
    for cname in ("cat4", "core6", "closed5"):
        fields = CONTRACTS[cname]
        gold_sets = {}
        for cond in CONDS:
            for d in doc_ids:
                gold_sets[(cond, d)] = {tuple(facts[s].get(f) for f in fields) for s in docs[d]}
        sent_fp = collections.Counter()
        dist_fp = collections.Counter()
        pairs = 0
        for cond in CONDS:
            for qd in doc_ids:
                for rd in doc_ids:
                    if rd == qd:
                        continue
                    pairs += 1
                    qrecs = [tuple(base[cond][s].get(f) for f in fields) for s in docs[qd]]
                    gset = gold_sets[(cond, rd)]
                    ms = 0
                    ds = set()
                    for k in range(1, N_SENT + 1):
                        rec = qrecs[k - 1]
                        hit = rec in gset
                        if hit:
                            ms += 1
                            ds.add(rec)
                        th = math.ceil(k / 2)
                        if ms >= th:
                            sent_fp[k] += 1
                        if len(ds) >= th:
                            dist_fp[k] += 1
        rows = {}
        for k in range(1, N_SENT + 1):
            rows[str(k)] = {
                "relative_threshold": math.ceil(k / 2),
                "idfree_sentence_rule_false_pairs": sent_fp[k],
                "idfree_sentence_rule_rate": q(sent_fp[k] / pairs),
                "idfree_sentence_rule_ci": wci(sent_fp[k], pairs),
                "idfree_distinct_rule_false_pairs": dist_fp[k],
                "idfree_distinct_rule_rate": q(dist_fp[k] / pairs),
                "idfree_distinct_rule_ci": wci(dist_fp[k], pairs),
            }
        # id-addressed attribution under fixed 8/16 and relative ceil(k/2)
        for rule in ("fixed8", "relative"):
            curve = {}
            for k in range(1, N_SENT + 1):
                th = T_ABS if rule == "fixed8" else math.ceil(k / 2)
                h = n = 0
                for cond in CONDS:
                    for d in doc_ids:
                        sids = docs[d][:k]
                        m = sum(1 for s in sids
                                if all(base[cond][s].get(f) == facts[s][f] for f in fields))
                        h += int(m >= th)
                        n += 1
                curve[str(k)] = {"threshold": th, "doc_attribution": q(h / n), "hits": h, "n": n}
            rows_rule = {k: v for k, v in curve.items()}
            out["truncation"].setdefault(cname, {})
            out["truncation"][cname][rule] = rows_rule
        out["truncation"][cname]["idfree_relative_rule"] = rows
        out["truncation"][cname]["pairs"] = pairs
        # minimum k at which relative-rule id-free rate <= 0.01 / 1e-4
        for target in (0.01, 1e-4):
            ok = [k for k in range(1, N_SENT + 1) if dist_fp[k] / pairs <= target]
            out["truncation"][cname][f"min_k_distinct_relative_ci_point_le_{target}"] = min(ok) if ok else None
    # ---- reordering: reverse the 16 sentences of every document
    for cname in ("cat4", "core6", "closed5"):
        fields = CONTRACTS[cname]
        pos_hits = unordered_hits = own_id_hits = n = 0
        for cond in CONDS:
            for d in doc_ids:
                sids = docs[d]
                rev = list(reversed(sids))
                # (i) position-addressed after reversal: observed sentence at
                # position i is rev[i]'s observed record compared to gold of sids[i]
                m_pos = sum(1 for i in range(N_SENT)
                            if all(base[cond][rev[i]].get(f) == facts[sids[i]][f] for f in fields))
                # (ii) unordered record-set matching within the same ledger doc
                gset = {tuple(facts[s].get(f) for f in fields) for s in sids}
                m_un = sum(1 for s in rev
                           if tuple(base[cond][s].get(f) for f in fields) in gset)
                # (iii) sentence id travels with the sentence
                m_id = sum(1 for s in rev
                           if all(base[cond][s].get(f) == facts[s][f] for f in fields))
                pos_hits += int(m_pos >= T_ABS)
                unordered_hits += int(m_un >= T_ABS)
                own_id_hits += int(m_id >= T_ABS)
                n += 1
        out["reordering"][cname] = {
            "position_addressed_after_reverse": q(pos_hits / n),
            "unordered_record_set_after_reverse": q(unordered_hits / n),
            "id_travels_with_sentence": q(own_id_hits / n),
            "n_units": n,
        }
    return out


# --------------------------------------------------------------------------- #
# A7 attacks on the distinct-value rule
# --------------------------------------------------------------------------- #
def distinct_rule_attacks():
    # (a) exact record-oracle query cost on a uniform 192-value ledger with D
    # distinct values: expected draws to collect t distinct members of V_D.
    V = 192

    def expected_draws(D, t):
        # state j = number of distinct V_D values collected; p_new=(D-j)/V
        # E[j] = 1 + p_new E[j+1] + (1-p_new) E[j]  => E[j] = (1 + p_new E[j+1])/p_new
        E = [0.0] * (t + 1)
        for j in range(t - 1, -1, -1):
            pnew = (D - j) / V
            E[j] = (1.0 + pnew * E[j + 1]) / pnew
        return E[0]

    cost = {}
    for D in (15, 16):
        cost[str(D)] = {
            "distinct_rule_t8_draws": q(expected_draws(D, 8), 2),
            "sentence_rule_s2_t8_draws_need4_distinct": q(expected_draws(D, 4), 2),
            "distinct_rule_t5_draws": q(expected_draws(D, 5), 2),
            "naive_t_over_qbar": q(8 / (D / V), 2),
        }
    # (b) modal-record stuffing on Wikipedia clean X1 records (skewed) and
    # template gold (near-uniform).
    rows = read_jsonl(RESULTS / "realdoc_2b" / "runs" / "05_extractions.jsonl")
    wiki = collections.defaultdict(list)
    clean = [r["pred"] for r in rows if r["extractor"] == "X1" and r["condition"] == "clean"]
    for r in rows:
        if r["extractor"] == "X1" and r["condition"] == "clean":
            wiki[r["sent_id"].split("-")[0]].append(r["pred"])
    w_docs = {d: [tuple((str(p.get(f)).strip().lower()) for f in CAT4) for p in ps]
              for d, ps in wiki.items()}  # NBA: use CAT4
    # frequency of cat4 records over the 1,200 clean sentences
    for cname, fields in (("cat4", CAT4), ("core6", CORE6)):
        cnt = collections.Counter(tuple((str(p.get(f)).strip().lower()) for f in fields) for p in clean)
        top = [v for v, _ in cnt.most_common(8)]
        doc_sets = {d: {tuple((str(p.get(f)).strip().lower()) for f in fields) for p in ps}
                    for d, ps in wiki.items()}
        stuff = {}
        for t in (5, 6, 7, 8):
            query = top[:t]
            hit = sum(1 for d, s in doc_sets.items() if len(set(query) & s) >= t)
            stuff[f"top{t}"] = {"false_docs": hit, "n_docs": len(doc_sets),
                                "rate": q(hit / len(doc_sets)), "ci": wci(hit, len(doc_sets))}
        # empirical random-query distinct-5 baseline: pick the actual clean doc's
        # own records? Use unrelated document frequency: proportion of docs that
        # share >=5 distinct cat4 records with a random other clean document.
        hits_rand = 0
        n_pairs = 0
        dl = sorted(doc_sets)
        for a in dl:
            for b in dl:
                if a == b:
                    continue
                n_pairs += 1
                hits_rand += int(len(doc_sets[a] & doc_sets[b]) >= 5)
        stuff["random_doc_pair_distinct5"] = {"false_pairs": hits_rand, "pairs": n_pairs,
                                              "rate": q(hits_rand / n_pairs)}
        # template gold comparison: top-8 core6 records stuffing against 50 docs
        if cname == "core6":
            facts = {}
            for row in read_jsonl(RESULTS / "realmt_b2" / "01_source_items.jsonl"):
                for f in row["facts"]:
                    facts.setdefault(row["doc_id"], []).append(
                        tuple(str(f.get(x)).strip().lower() for x in fields))
            tcnt = collections.Counter()
            for d, ps in facts.items():
                for p in ps:
                    tcnt[p] += 1
            ttop = [v for v, _ in tcnt.most_common(8)]
            thit8 = sum(1 for d, ps in facts.items() if len(set(ttop) & set(ps)) >= 8)
            thit5 = sum(1 for d, ps in facts.items() if len(set(ttop[:5]) & set(ps)) >= 5)
            stuff["template_top8_core6_docs_with_ge8"] = {"hits": thit8, "n_docs": len(facts)}
            stuff["template_top5_core6_docs_with_ge5"] = {"hits": thit5, "n_docs": len(facts)}
        if cname == "cat4":
            cat4_stuff = stuff
        else:
            core6_stuff = stuff
    return {"record_oracle_query_cost_uniform192": cost,
            "modal_stuffing_wikipedia_clean_x1_cat4": cat4_stuff,
            "modal_stuffing_wikipedia_clean_x1_core6": core6_stuff}


# --------------------------------------------------------------------------- #
def render_md(res: dict) -> str:
    L = ["# Adversarial stress suite (R7, offline)\n",
         "Deterministic rule-based text perturbations on the committed NLLB translations "
         "re-extracted with the frozen Stage-2 lexicon; no model, no network, no new data.\n"]
    L.append("## A1-A4 text attacks: break-point curves (pooled over 6 conditions, 300 doc units)\n")
    L.append("| Attack | eligible | Contract | baseline doc | baseline TPR | break k (doc<0.5) | phi |")
    L.append("|---|---:|---|---:|---:|---:|---:|")
    for aname, a in res["text_attacks"].items():
        for cname in ORDER:
            r = a["contracts"][cname]
            L.append(f"| {aname} | {a['eligible_share_of_4800']:.3f} | {cname} | "
                     f"{r['baseline_doc_attribution']:.3f} | {r['baseline_sentence_tpr']:.3f} | "
                     f"{r['break_k_doc_attribution_lt_0.5']} | {r['break_phi_of_16']} |")
    L.append("\nFull curves for the headline cells are in the JSON (`text_attacks[attack].contracts[c].curve`).\n")
    L.append("## A5 splicing (cyclic donor)\n")
    for cname, r in res["splicing"]["contracts"].items():
        s = r["split_at_k8"]
        L.append(f"- {cname}: k=8 attr_A={s['attr_A']}, attr_B={s['attr_B']}, both={s['attr_both']}; "
                 f"ambiguity mean docs={r['ambiguity_at_k8']['mean_attributed_docs']}, "
                 f"units with >=2 docs={r['ambiguity_at_k8']['units_with_ge2']}")
    L.append("\n## A6 truncation and reordering\n")
    for cname in ("cat4", "core6", "closed5"):
        t = res["truncation_reorder"]["truncation"][cname]
        rel = t["idfree_relative_rule"]
        keys = ("1", "2", "4", "6", "8", "10", "12", "16")
        L.append(f"- {cname} fixed8 doc attr by k: " +
                 ", ".join(f"{k}:{t['fixed8'][k]['doc_attribution']:.3f}" for k in keys))
        L.append(f"- {cname} relative doc attr by k: " +
                 ", ".join(f"{k}:{t['relative'][k]['doc_attribution']:.3f}" for k in keys))
        L.append(f"- {cname} id-free distinct-rule false pair rate by k: " +
                 ", ".join(f"{k}:{rel[k]['idfree_distinct_rule_rate']:.4g}" for k in keys) +
                 f" (pairs {t['pairs']}); min k at <=1%: {t['min_k_distinct_relative_ci_point_le_0.01']}, "
                 f"<=1e-4: {t['min_k_distinct_relative_ci_point_le_0.0001']}")
    for cname, r in res["truncation_reorder"]["reordering"].items():
        L.append(f"- reorder {cname}: position-addressed {r['position_addressed_after_reverse']}, "
                 f"unordered {r['unordered_record_set_after_reverse']}, id-travels {r['id_travels_with_sentence']}")
    L.append("\n## A7 attacks on the distinct-value rule\n")
    L.append(f"- record-oracle query cost (uniform 192): {res['distinct_rule_attacks']['record_oracle_query_cost_uniform192']}")
    L.append(f"- modal stuffing Wikipedia cat4: {res['distinct_rule_attacks']['modal_stuffing_wikipedia_clean_x1_cat4']}")
    L.append(f"- modal stuffing Wikipedia core6: {res['distinct_rule_attacks']['modal_stuffing_wikipedia_clean_x1_core6']}")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "adversarial_stress"))
    args = ap.parse_args()
    facts, docs, texts, en_text, base = load_corpus()
    # sanity: baseline reproduces committed headline (cat4 1.000, core6 0.960)
    sanity = {}
    for cname in ("cat4", "core6", "closed5"):
        flags = {c: flags_for(facts, base[c], CONTRACTS[cname]) for c in CONDS}
        rate, ci, _ = doc_attr_rate(flags, docs)
        sanity[cname] = {"doc_attribution": rate, "ci": ci}
    res = {
        "baseline_sanity": sanity,
        "text_attacks": run_text_attacks(facts, docs, texts, base),
        "splicing": splicing_attack(facts, docs, base),
        "truncation_reorder": truncation_and_reorder(facts, docs, texts, base),
        "distinct_rule_attacks": distinct_rule_attacks(),
    }
    out_stem = Path(args.out)
    out_stem.with_suffix(".json").write_text(json.dumps(res, indent=1, sort_keys=True), encoding="utf-8")
    out_stem.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    print(json.dumps({"sanity": sanity,
                      "attacks": {k: {c: v["contracts"][c]["break_k_doc_attribution_lt_0.5"]
                                      for c in ("cat4", "core6", "closed5")}
                                  for k, v in res["text_attacks"].items()},
                      "out": str(out_stem)}, indent=1))
    # sanity assertions against committed numbers
    assert abs(sanity["cat4"]["doc_attribution"] - 1.0) < 1e-9
    assert abs(sanity["core6"]["doc_attribution"] - 0.96) < 1e-9
    assert sanity["closed5"]["ci"]["k"] == 295 and sanity["closed5"]["ci"]["n"] == 300
    return 0


if __name__ == "__main__":
    sys.exit(main())
