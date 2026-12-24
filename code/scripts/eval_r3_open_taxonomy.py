#!/usr/bin/env python3
"""R3: document-level failure taxonomy of the 120 open-domain sentences.

The v2 blind review (W1) asks for an exact failure taxonomy of the 120
open-domain sentences (core6 paraphrase TPR 0.042, full9 document attribution
0.062) and a diagnostic of when an invariant contract survives vs. collapses.

This script re-scores the committed open-domain extractions (X1, gemini-3.1-
flash-lite; 05_extractions.jsonl) offline, with no new model call:

  * sentence-level and document-level rates for cat4/cat6/core6/robust7/full9
    in clean, paraphrase, each translation language (ko/zh/de/ar) and pooled
    translation, with Wilson 95% CIs over the 120 sentences / 12 documents /
    48 document-language units (10 sentences per document; >=5/10 rule);
  * the document-level failure taxonomy: for every non-attributed document-
    language unit, the majority cause among its failing contract sentences
    (open_lexeme_only / closed_only / both / abstention);
  * the binomial-majority prediction P[Bin(10, sentence TPR) >= 5] against the
    measured document attribution, the empirical check of the propagation law;
  * full9's 3/48 attributed units named explicitly (which documents/languages).

Usage:
    python3 scripts/eval_r3_open_taxonomy.py --out ../paper/results/r3_open_taxonomy
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "paper" / "results" / "open_domain"
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL = {"cat4": CAT4, "cat6": CAT6, "core6": CONTRACTS["core6"],
       "robust7": CONTRACTS["robust7"], "full9": CONTRACTS["full9"]}
ORDER = ("cat4", "cat6", "core6", "robust7", "full9")
OPEN_F = ("agent", "patient", "predicate")
CONDS = ("clean", "para", "ko", "zh", "de", "ar")


def _q(x: float, nd: int = 5) -> float:
    return round(float(x), nd)


def _read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _ci(k: int, n: int):
    p, lo, hi = wilson_ci(k, n)
    return [_q(p, 4), _q(lo, 4), _q(hi, 4)]


def binom_tail(p: float, n: int, need: int) -> float:
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(need, n + 1))


def load():
    docs = _read_jsonl(WORK / "01_documents.jsonl")
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}
    doc_of = {r["sent_id"]: r["doc_id"] for r in docs}
    sids = [r["sent_id"] for r in docs]
    para = {r["sent_id"] for r in _read_jsonl(WORK / "02_paraphrases.jsonl")}
    trans = _read_jsonl(WORK / "03_translations.jsonl")
    translangs = defaultdict(set)
    for r in trans:
        translangs[r["lang"]].add(r["sent_id"])
    # X1 extractions only (main extractor); condition labels in cache
    pred = defaultdict(dict)  # cond -> sid -> canonical pred
    cmap = {"clean": "clean", "para": "para", "t1_ko": "ko", "t1_zh": "zh",
            "t1_de": "de", "t1_ar": "ar"}
    for r in _read_jsonl(WORK / "05_extractions.jsonl"):
        if r.get("extractor") != "X1":
            continue
        cond = cmap.get(r["condition"])
        if cond:
            pred[cond][r["sent_id"]] = canonical_open_invariants(r.get("pred") or {})
    return docs, gold, doc_of, sids, pred


def classify_fail(pred: dict, gold: dict, cname: str) -> str:
    fields = ALL[cname]
    if any(pred.get(f) is None for f in fields):
        return "abstention"
    bad = [f for f in fields if pred.get(f) != gold.get(f)]
    if not bad:
        return "pass"
    open_bad = [f for f in bad if f in OPEN_F]
    closed_bad = [f for f in bad if f not in OPEN_F]
    if open_bad and closed_bad:
        return "both"
    if open_bad:
        return "open_only"
    return "closed_only"


def run(out: Path | None = None) -> dict:
    docs, gold, doc_of, sids, pred = load()
    doc_ids = sorted(set(doc_of.values()))
    docs_by_doc = {d: [s for s in sids if doc_of[s] == d] for d in doc_ids}
    n_docs = len(doc_ids)
    res = {"n_sentences": len(sids), "n_docs": n_docs, "doc_len": 10,
           "sentence_level": {}, "document_level": {}, "failure_taxonomy": {},
           "full9_attributed_units": [], "binomial_prediction": {}}

    # sentence level
    for cname in ORDER:
        res["sentence_level"][cname] = {}
        for cond in CONDS:
            ok = n = 0
            for s in sids:
                p = pred.get(cond, {}).get(s)
                if p is None:
                    continue
                n += 1
                ok += int(all(p.get(f) == gold[s].get(f) for f in ALL[cname]))
            if n:
                res["sentence_level"][cname][cond] = {"pass": ok, "n": n,
                                                      "rate": _ci(ok, n)}

    # document level: per language n=12, pooled translation n=48
    for cname in ORDER:
        res["document_level"][cname] = {}
        for cond, units in (
            ("clean", [("clean", d) for d in doc_ids]),
            ("para", [("para", d) for d in doc_ids]),
            ("ko", [("ko", d) for d in doc_ids]),
            ("zh", [("zh", d) for d in doc_ids]),
            ("de", [("de", d) for d in doc_ids]),
            ("ar", [("ar", d) for d in doc_ids]),
            ("trans_pooled", [(c, d) for c in ("ko", "zh", "de", "ar") for d in doc_ids]),
        ):
            att = 0
            for c, d in units:
                flags = [all(pred.get(c, {}).get(s, {}).get(f) == gold[s].get(f)
                             for f in ALL[cname]) for s in docs_by_doc[d]]
                att += int(sum(flags) / len(flags) >= 0.5)
            res["document_level"][cname][cond] = {
                "attributed": att, "units": len(units), "rate": _ci(att, len(units))}
            if cname == "full9" and cond == "trans_pooled":
                res["full9_attributed_units"] = [
                    f"{c}:{d}" for c, d in units
                    if sum(all(pred.get(c, {}).get(s, {}).get(f) == gold[s].get(f)
                               for f in ALL[cname]) for s in docs_by_doc[d]) / 10 >= 0.5]

    # failure taxonomy at document level for core6/full9/cat4 across conditions
    for cname in ("cat4", "core6", "full9"):
        res["failure_taxonomy"][cname] = {}
        for cond in ("clean", "para", "ko", "zh", "de", "ar"):
            unit_years = []
            maj_counter = Counter()
            field_bad = Counter()
            for d in doc_ids:
                sent_classes = [classify_fail(pred.get(cond, {}).get(s, {}), gold[s], cname)
                                for s in docs_by_doc[d] if s in pred.get(cond, {})]
                n_pass = sum(1 for c in sent_classes if c == "pass")
                if n_pass / max(1, len(sent_classes)) >= 0.5:
                    continue
                fails = [c for c in sent_classes if c != "pass"]
                cnt = Counter(fails)
                maj = cnt.most_common(1)[0][0] if cnt else "no_data"
                maj_counter[maj] += 1
                unit_years.append({"doc": d, "n_pass": n_pass, "causes": dict(cnt)})
                for s in docs_by_doc[d]:
                    p = pred.get(cond, {}).get(s)
                    if p is None:
                        continue
                    for f in ALL[cname]:
                        if p.get(f) != gold[s].get(f):
                            field_bad[f] += 1
            res["failure_taxonomy"][cname][cond] = {
                "failed_units": len(unit_years),
                "majority_cause_counts": dict(maj_counter),
                "field_mismatch_counts": dict(field_bad),
                "units": unit_years,
            }

    # binomial majority prediction from sentence TPR
    for cname in ("cat4", "cat6", "core6", "robust7", "full9"):
        res["binomial_prediction"][cname] = {}
        for cond in ("clean", "para", "trans_pooled"):
            if cond == "trans_pooled":
                tot_pass = sum(res["sentence_level"][cname][c]["pass"] for c in ("ko", "zh", "de", "ar"))
                tot_n = sum(res["sentence_level"][cname][c]["n"] for c in ("ko", "zh", "de", "ar"))
            else:
                tot_pass = res["sentence_level"][cname][cond]["pass"]
                tot_n = res["sentence_level"][cname][cond]["n"]
            p = tot_pass / tot_n
            res["binomial_prediction"][cname][cond] = {
                "sentence_tpr": _q(p, 4),
                "predicted_doc_attr": _q(binom_tail(p, 10, 5), 4),
                "measured_doc_attr": res["document_level"][cname][cond]["rate"][0],
            }

    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
        print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return res


def render_md(r: dict) -> str:
    L = ["# R3 open-domain document-level failure taxonomy (X1, 120 sentences, 12 docs x 10)", ""]
    L += ["| Contract | clean sent/doc | para sent/doc | transl. sent | transl. doc | full9-like units |",
          "|---|---|---|---|---|---|"]
    for c in ORDER:
        s = r["sentence_level"][c]
        d = r["document_level"][c]
        tp_s = sum(s[x]["pass"] for x in ("ko", "zh", "de", "ar")) / max(1, sum(s[x]["n"] for x in ("ko", "zh", "de", "ar")))
        L.append(f"| {c} | {s['clean']['rate'][0]:.3f} / {d['clean']['rate'][0]:.3f} | "
                 f"{s['para']['rate'][0]:.3f} / {d['para']['rate'][0]:.3f} | {tp_s:.3f} | "
                 f"{d['trans_pooled']['rate'][0]:.3f} ({d['trans_pooled']['attributed']}/{d['trans_pooled']['units']}) | "
                 f"{d['clean']['attributed']}/{d['clean']['units']} clean, {d['para']['attributed']}/{d['para']['units']} para |")
    L += ["", "## Per-language document attribution", "",
          "| Contract | clean | para | ko | zh | de | ar | trans pooled |", "|---|---|---|---|---|---|---|---|"]
    for c in ORDER:
        d = r["document_level"][c]
        L.append(f"| {c} | " + " | ".join(f"{d[x]['rate'][0]:.3f} ({d[x]['attributed']}/{d[x]['units']})"
                                           for x in ("clean", "para", "ko", "zh", "de", "ar", "trans_pooled")) + " |")
    L += ["", "## Document-level failure taxonomy (majority cause among the failing sentences of a non-attributed unit)", "",
          "| Contract | condition | failed units | open_only | closed_only | both | abstention | top mismatched fields |",
          "|---|---|---:|---:|---:|---:|---:|---|"]
    for c in ("cat4", "core6", "full9"):
        for cond in ("clean", "para", "ko", "zh", "de", "ar"):
            t = r["failure_taxonomy"][c][cond]
            mc = t["majority_cause_counts"]
            fb = sorted(t["field_mismatch_counts"].items(), key=lambda kv: -kv[1])[:4]
            L.append(f"| {c} | {cond} | {t['failed_units']} | {mc.get('open_only', 0)} | {mc.get('closed_only', 0)} | "
                     f"{mc.get('both', 0)} | {mc.get('abstention', 0)} | " +
                     ", ".join(f"{k} {v}" for k, v in fb) + " |")
    L += ["", "## Binomial majority prediction vs measured document attribution", "",
          "| Contract | cond | sentence TPR | P[Bin(10,p)>=5] | measured doc attr |", "|---|---|---:|---:|---:|"]
    for c in ("cat4", "cat6", "core6", "robust7", "full9"):
        for cond in ("clean", "para", "trans_pooled"):
            b = r["binomial_prediction"][c][cond]
            L.append(f"| {c} | {cond} | {b['sentence_tpr']:.3f} | {b['predicted_doc_attr']:.3f} | {b['measured_doc_attr']:.3f} |")
    L += ["", f"Full9 attributed document-language units (of 48): {r['full9_attributed_units']}.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    run(Path(args.out) if args.out else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
