#!/usr/bin/env python3
"""Meaning-preserving alternatives vs. statistical similarity baselines (W1/W3/W7).

The review asks (W1/W3) for more than the marker-deletion curve: real
meaning-preserving *alternative realizations* (lexical substitution, syntactic
transformation) and locally runnable rule/statistical baselines (BM25,
char-ngram, TF-IDF cosine, LSA cosine, Jaccard) against which the differential
defence advantage and the failure boundary of Truthprint can be quantified.

Everything is deterministic, stdlib + numpy/scikit-learn, no network, no model
download.  Starting from the 800 committed closed-domain gold facts and their
English source sentences (``paper/results/realmt_b2/01_source_items.jsonl``),
this script renders, per sentence:

  benign, meaning-preserving (every locked invariant unchanged):
    benign_voice     active -> passive voice flip
    benign_timepos   time phrase front -> end reflow
    benign_verb      in-lexicon verb synonym (repaired/resolved/corrected/addressed)
    benign_time      in-lexicon time synonym (the day before / the next day / ...)
    benign_attr      in-lexicon attribution phrasing (the report states that ...)
    benign_combo     all of the above combined (hardest in-lexicon paraphrase)

  out-of-lexicon meaning-preserving (content words replaced by synonyms the
  frozen English Stage-2 lexicon does NOT contain; isolated per field family):
    ood_entity       agent and patient replaced (programmer / server fault ...)
    ood_predicate    out-of-lexicon verb only
    ood_time         out-of-lexicon time expression only
    ood_attr         out-of-lexicon attribution phrasing only
    ood_open         entity + predicate out-of-lexicon (closed fields in-lexicon)
    ood_all          entity + predicate + time + attribution all out-of-lexicon

  meaning-altering tamper (real committed single-field edits):
    tamper           the 800 English edited sentences of ``edited_tamper``
                     (100 edits per field; conditionally scored on the edits
                     that touch the contract)

Every variant is read by the frozen Stage-2 English extractor and scored
against the ORIGINAL gold contract: per-field recovery and per-contract
authentication (cat4, cat6, core6, robust7, full9).  For the tamper family we
report the rejection rate ``1 - FA`` among the edits whose edited field lies in
the contract (edits outside the contract pass by design).

The same (original, variant) pairs are scored by seven local similarity
baselines: character 3-gram cosine, TF-IDF word cosine, TF-IDF char_wb cosine,
BM25 (Okapi, k1=1.5, b=0.75), token-set Jaccard, LSA cosine (SVD of the word
TF-IDF) and difflib edit similarity.  For each baseline and each benign family
we report AUROC (benign vs tamper) and the tamper acceptance rate at a
threshold that accepts 95% (and 100%) of that benign family -- i.e. the same
benign operating point at which Truthprint accepts 100%.

Usage:
    python3 scripts/eval_paraphrase_baselines.py \
        --out ../paper/results/paraphrase_baselines
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint import challenge as ch  # noqa: E402
from truthprint import paraphrase as P  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
CLOSED = RESULTS / "realmt_b2"
EDITED = RESULTS / "edited_tamper"

CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL_CONTRACTS = {"cat4": CAT4, "cat6": CAT6, "core6": CONTRACTS["core6"],
                 "robust7": CONTRACTS["robust7"], "full9": CONTRACTS["full9"]}
CONTRACT_ORDER = ("cat4", "cat6", "core6", "robust7", "full9")
BENIGN_FAMILIES = ("benign_voice", "benign_timepos", "benign_verb", "benign_time",
                   "benign_attr", "benign_combo")
OOD_FAMILIES = ("ood_entity", "ood_predicate", "ood_time", "ood_attr",
                "ood_open", "ood_all")
TAMPER = "tamper"
METRICS = ("char3_cosine", "tfidf_word_cosine", "tfidf_char_cosine", "bm25",
           "jaccard", "lsa_cosine", "edit_similarity")
SEED = 20261224
DIGITS = 6

# out-of-lexicon synonyms (absent from the frozen English lexicon; _assert_ood)
AGENT_OOD = {"the developer": "the programmer", "the engineer": "the technician",
             "the operator": "the administrator", "the analyst": "the reviewer"}
PATIENT_OOD = {"server error": "server fault", "memory leak": "memory drain",
               "config drift": "settings mismatch", "cache miss": "lookup miss"}
CAUSE_OOD = {"cause": "thanks to the outage", "purpose": "to ward off the outage"}
ATTR_OOD = {"none": "", "report": "as the write-up put it, ",
            "vendor": "as the merchant put it, "}
# "straightened out" is dropped from the OOD verb pool: the frozen lexicon's
# number-word substring matcher reads "ten" inside "straightened" (a quantity
# artifact unrelated to the contract under test); the remaining four verbs are
# clean.  Recorded in the result JSON.
OOD_VERBS = [v for v in P.ADAPTIVE_VERBS if v.past != "straightened out"]


def q(x: float) -> float:
    return round(float(x), DIGITS)


def _h(s: str, mod: int) -> int:
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16) % mod


def _read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _extfact(g: dict) -> ch.ExtFact:
    return ch.ExtFact(agent=g["agent"], patient=g["patient"], quantity=g["quantity"],
                      polarity=g["polarity"], time_dir=g["time_dir"],
                      modality=g["modality"], attribution=g["attribution"],
                      causation=g["causation"])


def _assert_ood():
    """The OOD pools must not contain any frozen English lexicon marker."""
    import truthprint.multilingual as M
    bad = []
    for v in AGENT_OOD.values():
        low = v.lower()
        for name, lm in M._AGENT.items():
            for m in lm.get("en", []):
                if m in low:
                    bad.append(("agent-marker", v, name, m))
    for v in PATIENT_OOD.values():
        low = v.lower()
        for name, lm in M._PATIENT.items():
            for m in lm.get("en", []):
                if m in low:
                    bad.append(("patient-marker", v, name, m))
    for p in OOD_VERBS:
        for m in M._FIX.get("en", []):
            if m in (p.past + " " + p.participle + " " + p.base).lower():
                bad.append(("verb-marker", p.past, m))
    for k, lst in P.ADAPTIVE_TIME.items():
        for t in lst:
            for dirn, lm in M._TIME.items():
                for m in lm.get("en", []):
                    if m in t.lower():
                        bad.append(("time-marker", t, dirn, m))
    for v in ATTR_OOD.values():
        low = v.lower()
        for name, lm in M._ATTR.items():
            for m in lm.get("en", []):
                if m in low:
                    bad.append(("attr-marker", v, name, m))
    for v in CAUSE_OOD.values():
        low = v.lower()
        for name, lm in M._CAUSE.items():
            for m in lm.get("en", []):
                if m in low:
                    bad.append(("cause-marker", v, name, m))
    return bad


def make_variants(sid: str, g: dict, orig_text: str):
    """All rule variants for one gold fact (deterministic in sid)."""
    f = _extfact(g)
    # the committed English sources are the canonical active, time-front realization
    v0, t0 = 0, 0
    canon_verb = P.VerbForms("fixed", "fixed", "fix")
    canon_time = {"previous": "the previous day", "following": "the following day"}[f.time_dir]
    canon_attr = {"none": "", "report": "according to the report, ",
                  "vendor": "according to the vendor, "}[f.attribution]
    if ch.realize(f, 0, 0) != orig_text:
        raise AssertionError(f"source reconstruction mismatch {sid}: {ch.realize(f, 0, 0)!r} != {orig_text!r}")
    if P.realize_surface(f, canon_verb, v0, t0, canon_time, canon_attr) != orig_text:
        raise AssertionError(f"surface realization mismatch {sid}")

    bverb = P.BENIGN_VERBS[1 + _h(sid + "|bv", len(P.BENIGN_VERBS) - 1)]
    btime = P.BENIGN_TIME[f.time_dir][_h(sid + "|bt", len(P.BENIGN_TIME[f.time_dir]))]
    battr_list = P._BENIGN_ATTR[f.attribution]
    battr = battr_list[_h(sid + "|ba", len(battr_list))]
    hedge = P._HEDGES[_h(sid + "|hd", len(P._HEDGES))] if f.attribution == "none" else ""
    averb = OOD_VERBS[_h(sid + "|av", len(OOD_VERBS))]
    atime = P.ADAPTIVE_TIME[f.time_dir][_h(sid + "|at", len(P.ADAPTIVE_TIME[f.time_dir]))]
    aattr = ATTR_OOD[f.attribution]

    f_ent = ch.ExtFact(agent=AGENT_OOD[f.agent], patient=PATIENT_OOD[f.patient],
                       quantity=f.quantity, polarity=f.polarity, time_dir=f.time_dir,
                       modality=f.modality, attribution=f.attribution, causation=f.causation)

    def cause_ood(text: str) -> str:
        if f.causation == "cause":
            return text.replace("because of the outage", CAUSE_OOD["cause"])
        if f.causation == "purpose":
            return text.replace("to prevent the outage", CAUSE_OOD["purpose"])
        if f.causation == "none":
            return text
        return text

    out = {}
    # ---- benign, meaning-preserving (in-lexicon) -------------------------- #
    out["benign_voice"] = P.realize_surface(f, canon_verb, 1 - v0, t0, canon_time, canon_attr)
    out["benign_timepos"] = P.realize_surface(f, canon_verb, v0, 1 - t0, canon_time, canon_attr)
    out["benign_verb"] = P.realize_surface(f, bverb, v0, t0, canon_time, canon_attr)
    out["benign_time"] = P.realize_surface(f, canon_verb, v0, t0, btime, canon_attr)
    out["benign_attr"] = P.realize_surface(f, canon_verb, v0, t0, canon_time, battr)
    out["benign_combo"] = P.realize_surface(f, bverb, 1 - v0, 1 - t0, btime, battr, hedge)
    # ---- out-of-lexicon, meaning-preserving (isolated field families) ----- #
    out["ood_entity"] = P.realize_surface(f_ent, canon_verb, v0, t0, canon_time, canon_attr)
    out["ood_predicate"] = P.realize_surface(f, averb, v0, t0, canon_time, canon_attr)
    out["ood_time"] = P.realize_surface(f, canon_verb, v0, t0, atime, canon_attr)
    out["ood_attr"] = P.realize_surface(f, canon_verb, v0, t0, canon_time, aattr)
    out["ood_open"] = P.realize_surface(f_ent, averb, v0, t0, canon_time, canon_attr)
    out["ood_all"] = cause_ood(P.realize_surface(f_ent, averb, v0, t0, atime, aattr))
    return out


# --------------------------------------------------------------------------- #
# Similarity baselines (all local)
# --------------------------------------------------------------------------- #
def _char_ngrams(s: str, n: int = 3):
    s = " " + s.lower() + " "
    return Counter(s[i:i + n] for i in range(max(0, len(s) - n + 1)))


def _cos_counter(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def compute_baselines(originals: list[str], variants: dict[str, list[str]]):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.decomposition import TruncatedSVD
    from sklearn.preprocessing import normalize

    vec_w = TfidfVectorizer(lowercase=True, ngram_range=(1, 1), sublinear_tf=False)
    Xw0 = vec_w.fit_transform(originals)
    Xw0n = normalize(Xw0)
    vec_c = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)
    Xc0 = vec_c.fit_transform(originals)
    Xc0n = normalize(Xc0)
    ncomp = min(32, Xw0.shape[1] - 1)
    svd = TruncatedSVD(n_components=ncomp, random_state=0)
    Z0 = normalize(svd.fit_transform(Xw0))
    docs_tok = [t.lower().split() for t in originals]
    N = len(docs_tok)
    avgdl = sum(len(d) for d in docs_tok) / N
    df = Counter()
    for d in docs_tok:
        for w in set(d):
            df[w] += 1
    k1, b = 1.5, 0.75
    doc_tf = [Counter(d) for d in docs_tok]

    def bm25(query_txt: str, i: int) -> float:
        qt = query_txt.lower().split()
        s = 0.0
        for w in qt:
            if df.get(w, 0) == 0:
                continue
            idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
            f = doc_tf[i].get(w, 0)
            if f == 0:
                continue
            s += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * len(docs_tok[i]) / avgdl))
        return s

    n = len(originals)
    scores = {}
    for fam, texts in variants.items():
        Vw = normalize(vec_w.transform(texts))
        Vc = normalize(vec_c.transform(texts))
        Vz = normalize(svd.transform(vec_w.transform(texts)))
        arr = {m: [] for m in METRICS}
        for i in range(n):
            o = originals[i]
            v = texts[i]
            arr["char3_cosine"].append(_cos_counter(_char_ngrams(o), _char_ngrams(v)))
            arr["tfidf_word_cosine"].append(float(Xw0n[i].multiply(Vw[i]).sum()))
            arr["tfidf_char_cosine"].append(float(Xc0n[i].multiply(Vc[i]).sum()))
            arr["bm25"].append(bm25(v, i))
            so, sv = set(o.lower().split()), set(v.lower().split())
            arr["jaccard"].append(len(so & sv) / len(so | sv) if (so | sv) else 0.0)
            arr["lsa_cosine"].append(float(np.dot(Z0[i], Vz[i])))
            arr["edit_similarity"].append(SequenceMatcher(None, o.lower(), v.lower()).ratio())
        scores[fam] = {m: [float(x) for x in arr[m]] for m in METRICS}
    return scores, {"lsa_components": ncomp, "word_vocab": int(Xw0.shape[1])}


def auroc(benign, tamper):
    """P(benign score > tamper score) + 0.5 ties (Mann-Whitney)."""
    b = np.asarray(benign, dtype=float)
    t = np.asarray(tamper, dtype=float)
    allv = np.concatenate([b, t])
    order = allv.argsort(kind="mergesort")
    ranks = np.empty_like(order, dtype=float)
    sv = allv[order]
    i = 0
    while i < len(sv):
        j = i
        while j + 1 < len(sv) and sv[j + 1] == sv[i]:
            j += 1
        r = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = r
        i = j + 1
    rb = ranks[:len(b)].sum()
    u = rb - len(b) * (len(b) + 1) / 2.0
    return float(u / (len(b) * len(t)))


def baseline_summary(scores):
    benign_fams = [f for f in BDENIGN if f in scores]
    out = {}
    for m in METRICS:
        tam = scores[TAMPER][m]
        row = {"by_benign_family": {}, "tamper_scores": {"mean": q(float(np.mean(tam)))},
               "union_threshold_95all_benign": None}
        thresholds95 = []
        for fam in benign_fams:
            xs = scores[fam][m]
            thr95 = float(np.percentile(xs, 5))
            thr100 = float(min(xs))
            thresholds95.append(thr95)
            row["by_benign_family"][fam] = {
                "benign_mean": q(float(np.mean(xs))),
                "threshold_95benign": q(thr95),
                "tamper_accept_at_95benign": q(float(np.mean([x >= thr95 for x in tam]))),
                "tamper_accept_at_100benign": q(float(np.mean([x >= thr100 for x in tam]))),
                "auroc_vs_tamper": q(auroc(xs, tam)),
            }
        thr_union = min(thresholds95)  # accept 95% of every benign family
        row["union_threshold_95all_benign"] = q(thr_union)
        row["tamper_accept_at_union95"] = q(float(np.mean([x >= thr_union for x in tam])))
        out[m] = row
    return out


BDENIGN = list(BENIGN_FAMILIES)


# --------------------------------------------------------------------------- #
def truthprint_summary(variants, gold, edited_gold):
    out = {}
    for fam, texts in variants.items():
        per_field = {f: [] for f in FIELDS}
        per_contract = {c: [] for c in CONTRACT_ORDER}
        per_contract_applicable = {c: [] for c in CONTRACT_ORDER}
        for i, t in enumerate(texts):
            g = gold[i]
            got = extract_invariants(t, "en")
            ok = {f: (got.get(f) == g[f]) for f in FIELDS}
            for f in FIELDS:
                per_field[f].append(1.0 if ok[f] else 0.0)
            for c in CONTRACT_ORDER:
                auth = 1.0 if all(ok[f] for f in ALL_CONTRACTS[c]) else 0.0
                per_contract[c].append(auth)
                if fam == TAMPER:
                    edited_field = edited_gold[i]["_edited_field"]
                    if edited_field in ALL_CONTRACTS[c]:
                        per_contract_applicable[c].append(auth)
        rec = {"n": len(texts),
               "field_recovery": {f: q(sum(v) / len(v)) for f, v in per_field.items()},
               "auth_rate": {c: q(sum(v) / len(v)) for c, v in per_contract.items()}}
        if fam == TAMPER:
            rec["tamper_rejection"] = {
                c: {"n_edits_in_contract": len(per_contract_applicable[c]),
                    "rejection": q(1.0 - (sum(per_contract_applicable[c]) /
                                          len(per_contract_applicable[c])))
                    if per_contract_applicable[c] else None}
                for c in CONTRACT_ORDER}
            rec["note"] = ("auth_rate[contract] over all 800 edits = acceptance (the edit lies outside "
                           "the contract or is not read back); tamper_rejection is 1 - auth among the "
                           "edits whose edited field is inside the contract")
        out[fam] = rec
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "paraphrase_baselines"))
    args = ap.parse_args()

    facts, gold_list, originals = {}, [], []
    for row in _read_jsonl(CLOSED / "01_source_items.jsonl"):
        for f in row["facts"]:
            sid = f["sent_id"]
            facts[sid] = {k: f[k] for k in FIELDS}
            gold_list.append(sid)
            originals.append(row["watermarked_text"][sid])

    bad = _assert_ood()
    if bad:
        raise SystemExit(f"OOD pool overlaps frozen lexicon: {bad[:5]}")

    variants = {fam: [] for fam in BENIGN_FAMILIES + OOD_FAMILIES + (TAMPER,)}
    postedited = {}
    for row in _read_jsonl(EDITED / "01_edited_items.jsonl"):
        for f in row["facts"]:
            sid = f["sent_id"]
            changed = [k for k in FIELDS if f[k] != facts[sid][k]]
            if len(changed) != 1:
                raise AssertionError(f"edited item {sid} changed {changed}")
            postedited[sid] = {"_edited_field": changed[0], "_text": row["watermarked_text"][sid]}
            postedited[sid].update({k: f[k] for k in FIELDS})
    for sid, orig in zip(gold_list, originals):
        v = make_variants(sid, facts[sid], orig)
        for fam in BENIGN_FAMILIES + OOD_FAMILIES:
            variants[fam].append(v[fam])
        variants[TAMPER].append(postedited[sid]["_text"])

    gold_arr = [facts[sid] for sid in gold_list]
    edited_arr = [postedited[sid] for sid in gold_list]
    tp = truthprint_summary(variants, gold_arr, edited_arr)
    scores, binfo = compute_baselines(originals, variants)
    bs = baseline_summary(scores)

    out = {
        "config": {"seed": SEED, "n": len(originals), "binfo": binfo,
                   "source": "paper/results/realmt_b2/01_source_items.jsonl (English sources)",
                   "tamper_source": "paper/results/edited_tamper/01_edited_items.jsonl (English)",
                   "benign_families": list(BENIGN_FAMILIES),
                   "ood_families": list(OOD_FAMILIES),
                   "metrics": list(METRICS),
                   "ood_verb_pool": [v.past for v in OOD_VERBS],
                   "excluded_ood_verb": "straightened out (lexicon number-word substring reads 'ten')",
                   "lexicon": "frozen Stage-2 English lexicon (truthprint.multilingual)",
                   "note": ("accept_at_95benign: threshold = 5th percentile of that benign family's "
                            "similarity; tamper_accept = fraction of the 800 committed single-field "
                            "edits whose similarity to the original stays above the threshold.")},
        "truthprint": tp,
        "baselines": bs,
        "examples": {fam: {"original": originals[0], "variant": variants[fam][0]} for fam in variants},
    }
    outp = Path(args.out)
    outp.with_suffix(".json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print("Truthprint auth rate per family (cat4/cat6/core6/robust7/full9):")
    for fam in variants:
        r = tp[fam]["auth_rate"]
        print(f"  {fam:15s} {r['cat4']:.3f} {r['cat6']:.3f} {r['core6']:.3f} {r['robust7']:.3f} {r['full9']:.3f}")
    print("tamper rejection (conditioned on edited field in contract):",
          {c: tp[TAMPER]["tamper_rejection"][c] for c in CONTRACT_ORDER})
    print("tamper field recovery:", tp[TAMPER]["field_recovery"])
    print("\nBaselines (benign_combo AUC | tamper accept @95% of benign_combo | @union95):")
    for m in METRICS:
        row = bs[m]["by_benign_family"]["benign_combo"]
        print(f"  {m:18s} AUC {row['auroc_vs_tamper']:.3f} | tamper {row['tamper_accept_at_95benign']:.3f} "
              f"| union95 tamper {bs[m]['tamper_accept_at_union95']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
