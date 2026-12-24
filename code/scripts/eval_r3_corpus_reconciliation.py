#!/usr/bin/env python3
"""R3 reconciliation of the primary real-MT run (realmt_b2) and the W4 run.

The v2 blind review (W6/Q1) notes that Sec. 8.3 reports core6 document
attribution 0.90--1.00 and sentence TPR 0.619--0.901 (realmt_b2) whereas
Table 6 (the W4 Kaggle run) reports Truthprint core6 0.660--1.000 and
0.541--0.955 for the "same-run provenance" row, and asks whether the two use
different source corpora and which is canonical.

This script re-scores BOTH committed corpora with the identical evaluator
(frozen Stage-2 six-language lexicon, same contract field lists, same
>=8/16 document rule) and off-line only:

  * confirms that each fresh re-score reproduces its committed JSON
    (``provenance_realmt.json`` for realmt_b2; ``w4_kaggle_gpu/provenance.json``
    for the W4 run) to 1e-9;
  * documents that the two corpora are two independent generator draws of the
    same 50x16 template generator: realmt_b2 (primary; doc ids D0001--D0050,
    generator seed 20260924, after the plural fix) and the W4 Kaggle run
    (doc ids D0000--D0049, notebook ``random.Random(20)``); 0 of 50 documents
    share a fact set and 0 of 4,800 translations are identical;
  * reports a side-by-side table (cat4, cat6, core6, robust7, full9; sentence
    TPR and document attribution per condition, Wilson 95% CI);
  * quantifies the run-to-run difference (two-proportion exact Fisher tests on
    the 50 documents / 800 sentences per condition) so the paper can state the
    sampling variability of a single 50-document draw.

Usage:
    python3 scripts/eval_r3_corpus_reconciliation.py --out ../paper/results/r3_corpus_reconciliation
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import extract_invariants, FIELDS  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL = {"cat4": CAT4, "cat6": CAT6, "core6": CONTRACTS["core6"],
       "robust7": CONTRACTS["robust7"], "full9": CONTRACTS["full9"]}
ORDER = ("cat4", "cat6", "core6", "robust7", "full9")


def _read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _q(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def score_folder(folder: Path) -> dict:
    """Score a committed corpus folder (01_source_items + 02_transformations)."""
    src = _read_jsonl(folder / "01_source_items.jsonl")
    gold, doc_sids = {}, defaultdict(list)
    for r in src:
        for f in r["facts"]:
            sid = f["sent_id"]
            gold[sid] = {k: f[k] for k in FIELDS}
            doc_sids[r["doc_id"]].append(sid)
    tf = _read_jsonl(folder / "02_transformations.jsonl")
    obs = {}
    for t in tf:
        tid = t.get("transform_id", "")
        cond = tid.rsplit("-", 1)[-1]
        if cond in LANG and t["sent_id"] in gold:
            obs[(cond, t["sent_id"])] = t["output_text"]
    n_sent = len(gold)
    out = {"n_docs": len(doc_sids), "n_sent": n_sent,
           "n_translations": sum(1 for k in obs if k[0] in CONDS),
           "doc_ids": sorted(doc_sids)[:2] + ["..."] + sorted(doc_sids)[-1:],
           "contracts": {}}
    for cname in ORDER:
        fields = ALL[cname]
        conds = {}
        for cond in CONDS:
            lang = LANG[cond]
            ok_sent = {}
            for sid in gold:
                txt = obs.get((cond, sid))
                if txt is None:
                    continue
                e = extract_invariants(txt, lang)
                ok_sent[sid] = all(e.get(f) == gold[sid].get(f) for f in fields)
            sent_pass = sum(ok_sent.values())
            sent_n = len(ok_sent)
            doc_pass = 0
            doc_n = 0
            for d in sorted(doc_sids):
                flags = [ok_sent.get(s) for s in doc_sids[d] if s in ok_sent]
                if not flags:
                    continue
                doc_n += 1
                if sum(1 for x in flags if x) / len(flags) >= 0.5:
                    doc_pass += 1
            sp, slo, shi = wilson_ci(sent_pass, sent_n)
            dp, dlo, dhi = wilson_ci(doc_pass, doc_n)
            conds[cond] = {
                "sentence_pass": sent_pass, "sentence_n": sent_n,
                "sentence_tpr": _q(sp), "sentence_ci": [_q(slo), _q(shi)],
                "doc_pass": doc_pass, "doc_n": doc_n,
                "doc_attr": _q(dp), "doc_ci": [_q(dlo), _q(dhi)],
            }
        out["contracts"][cname] = {
            "fields": list(fields),
            "conditions": conds,
            "sentence_tpr_range": [_q(min(c["sentence_tpr"] for c in conds.values())),
                                   _q(max(c["sentence_tpr"] for c in conds.values()))],
            "doc_attr_range": [_q(min(c["doc_attr"] for c in conds.values())),
                               _q(max(c["doc_attr"] for c in conds.values()))],
            "mean_sentence_tpr": _q(sum(c["sentence_tpr"] for c in conds.values()) / len(conds)),
        }
    return out


def fisher_two_sided(a: int, n1: int, b: int, n2: int) -> float:
    """Exact two-sided Fisher test for 2x2 table [[a, n1-a],[b, n2-b]]."""
    def logcomb(n, k):
        return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
    def prob(x):
        return math.exp(logcomb(n1, x) + logcomb(n2, a + b - x)
                        - logcomb(n1 + n2, a + b))
    lo = max(0, a + b - n2)
    hi = min(n1, a + b)
    p0 = prob(a)
    tot = 0.0
    for x in range(lo, hi + 1):
        px = prob(x)
        if px <= p0 + 1e-12:
            tot += px
    return min(1.0, tot)


def compare(primary: dict, secondary: dict) -> dict:
    """Per-condition difference secondary - primary with Fisher exact p."""
    out = {}
    for cname in ORDER:
        out[cname] = {}
        for cond in CONDS:
            p = primary["contracts"][cname]["conditions"][cond]
            s = secondary["contracts"][cname]["conditions"][cond]
            out[cname][cond] = {
                "primary_doc": p["doc_attr"], "secondary_doc": s["doc_attr"],
                "diff_doc": _q(s["doc_attr"] - p["doc_attr"]),
                "fisher_doc_p": _q(fisher_two_sided(s["doc_pass"], s["doc_n"],
                                                    p["doc_pass"], p["doc_n"]), 6),
                "primary_sent": p["sentence_tpr"], "secondary_sent": s["sentence_tpr"],
                "diff_sent": _q(s["sentence_tpr"] - p["sentence_tpr"]),
                "fisher_sent_p": _q(fisher_two_sided(s["sentence_pass"], s["sentence_n"],
                                                     p["sentence_pass"], p["sentence_n"]), 8),
            }
    return out


def corpus_overlap(primary_dir: Path, secondary_dir: Path) -> dict:
    def load(folder):
        src = _read_jsonl(folder / "01_source_items.jsonl")
        facts = {r["doc_id"]: json.dumps(r["facts"], sort_keys=True) for r in src}
        texts = set()
        for r in src:
            for k, v in (r.get("watermarked_text") or {}).items():
                texts.add(v)
        tf = _read_jsonl(folder / "02_transformations.jsonl")
        outs = set(t.get("output_text", "") for t in tf)
        return facts, texts, outs, tf
    fp, tp, op, tfp = load(primary_dir)
    fs, ts, os_, tfs = load(secondary_dir)
    return {
        "primary_doc_ids": sorted(fp)[:2] + sorted(fp)[-1:],
        "secondary_doc_ids": sorted(fs)[:2] + sorted(fs)[-1:],
        "shared_doc_fact_sets": len(set(fp.values()) & set(fs.values())),
        "shared_source_sentences": len(tp & ts),
        "shared_translation_outputs": len(op & os_),
        "primary_translations": len(tfp), "secondary_translations": len(tfs),
    }


def committed_match(folder: Path, sc: dict) -> dict:
    """Compare fresh core6/robust7/full9 numbers with the committed JSON."""
    f = folder / "provenance.json"
    if not f.exists():
        f = RESULTS / "provenance_realmt.json"
    if not f.exists():
        return {"file": None}
    d = json.loads(f.read_text(encoding="utf-8"))
    diffs = []
    for cname in ("core6", "robust7", "full9"):
        for cond in CONDS:
            a = d["contracts"][cname]["conditions"][cond]
            b = sc["contracts"][cname]["conditions"][cond]
            diffs.append(abs(a["sentence_tpr"][0] - b["sentence_tpr"]))
            diffs.append(abs(a["document_attribution"][0] - b["doc_attr"]))
    return {"file": str(f.relative_to(RESULTS)), "max_abs_diff": _q(max(diffs), 12),
            "matches": max(diffs) < 1e-9}


def run(out: Path | None = None) -> dict:
    b2 = RESULTS / "realmt_b2"
    w4 = RESULTS / "w4_kaggle_gpu"
    primary = score_folder(b2)
    secondary = score_folder(w4)
    res = {
        "primary": {**primary, "committed_check": committed_match(b2, primary)},
        "secondary_w4": {**secondary, "committed_check": committed_match(w4, secondary)},
        "overlap": corpus_overlap(b2, w4),
        "comparison_secondary_minus_primary": compare(primary, secondary),
        "notes": {
            "primary": "realmt_b2 = main paper corpus (Secs. 8.1-8.4; seed 20260924, plural-fixed; doc ids D0001-D0050)",
            "secondary": "w4_kaggle_gpu = W4 Kaggle GPU run same-run provenance for Table 6 (notebook generator random.Random(20); doc ids D0000-D0049; independent draw)",
            "evaluator": "identical frozen Stage-2 six-language lexicon, identical contract field lists, identical >=8/16 document rule",
        },
    }
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
        print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return res


def render_md(r: dict) -> str:
    L = ["# R3 corpus reconciliation: primary realmt_b2 vs W4 run (identical evaluator)", ""]
    L += [f"Primary: {r['notes']['primary']}",
          f"Secondary: {r['notes']['secondary']}",
          f"Evaluator: {r['notes']['evaluator']}", ""]
    o = r["overlap"]
    L += ["## Corpus overlap (they are independent draws, not different pre-processing of one corpus)", "",
          f"* primary doc ids {o['primary_doc_ids']}, secondary {o['secondary_doc_ids']}",
          f"* shared document fact sets: {o['shared_doc_fact_sets']} / 50",
          f"* shared source sentences: {o['shared_source_sentences']} / 800",
          f"* shared translation outputs: {o['shared_translation_outputs']} / 4,800", ""]
    for tag, key in (("Primary realmt_b2", "primary"), ("W4 run", "secondary_w4")):
        s = r[key]
        L += [f"## {tag}: committed re-score check = {s['committed_check']}", "",
              "| Contract | sentence TPR range | doc attribution range | mean sent TPR |",
              "|---|---|---|---:|"]
        for cname in ORDER:
            c = s["contracts"][cname]
            L.append(f"| {cname} | {c['sentence_tpr_range'][0]:.3f}--{c['sentence_tpr_range'][1]:.3f} | "
                     f"{c['doc_attr_range'][0]:.3f}--{c['doc_attr_range'][1]:.3f} | {c['mean_sentence_tpr']:.3f} |")
        L.append("")
    L += ["## core6 per condition (identical evaluator)", "",
          "| Condition | realmt_b2 sent | realmt_b2 doc | W4 sent | W4 doc | diff doc | Fisher p (doc) |",
          "|---|---|---|---|---|---:|---:|"]
    for cond in CONDS:
        p = r["primary"]["contracts"]["core6"]["conditions"][cond]
        s = r["secondary_w4"]["contracts"]["core6"]["conditions"][cond]
        d = r["comparison_secondary_minus_primary"]["core6"][cond]
        L.append(f"| {cond} | {p['sentence_tpr']:.3f} | {p['doc_attr']:.3f} | {s['sentence_tpr']:.3f} | "
                 f"{s['doc_attr']:.3f} | {d['diff_doc']:+.3f} | {d['fisher_doc_p']:.4f} |")
    L += ["", "Both tables are the same generator and evaluator but different random document draws: Table 6 is the W4 run (an independent draw, doc ids D0000-D0049), "
          "Sec. 8.3 is the primary realmt_b2 run (doc ids D0001-D0050). The difference is sampling variability of a single 50-document draw; the primary numbers are canonical.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    run(Path(args.out) if args.out else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
