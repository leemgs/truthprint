#!/usr/bin/env python3
"""R30 T1-1 — natural-text error taxonomy for the pre-registered Wikipedia test.

Offline (standard library + the local ``truthprint`` package); reads only committed
files and writes ``paper/results/realdoc_2b_taxonomy.{json,md}``.

Definitions (fixed in ``paper/results/SEMANTIC_PRESERVATION_PREREGISTRATION.md`` §2 before running):

* gold record of a sentence = its clean-condition X1' extraction record (canonical
  nine-field view, exactly the record the scorer compares; extracted-record gold,
  NOT human labels).
* ``complete-clean`` set = the clean sentences whose clean X1' record has all six
  core6 fields non-null (raw extraction; 816 of 1,200).
* For one core6 field on the complete-clean set, a condition row is
      match      canonicalised pred field == canonicalised gold field
      abstention raw pred field is None           (gold is non-null by construction)
      misread    raw pred field is not None and the canonicalised values differ
  ``strict_raw_match`` repeats the split with raw equality (no canonicalisation)
  as a sensitivity, because two rows differ only through canonical_predicate
  ('DRES' vs 'DRE').
* ``None-match``: on the full translated pool (present rows, exclude convention)
  a reported core6 match whose gold record has at least one core6 field that is
  None in the raw clean extraction.

Usage: python3 scripts/eval_realdoc_2b_taxonomy.py [--out PREFIX]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))

from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

BASE = REPO / "paper" / "results" / "realdoc_2b"
OUT_DEFAULT = REPO / "paper" / "results" / "realdoc_2b_taxonomy"

CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
TRANS = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
CONDS = ["clean", "para"] + TRANS


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def q(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def rate(k: int, n: int) -> dict:
    p, lo, hi = wilson_ci(k, n)
    return {"hits": k, "n": n, "rate": q(p), "wilson_lo": q(lo), "wilson_hi": q(hi)}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(base: Path = BASE) -> dict:
    sents = read_jsonl(base / "data" / "02_sentences.jsonl")
    sids = [r["sent_id"] for r in sents]
    x1 = [r for r in read_jsonl(base / "runs" / "05_extractions.jsonl") if r["extractor"] == "X1"]
    raw = {(r["condition"], r["sent_id"]): (r.get("pred") or {}) for r in x1}
    can = {k: canonical_open_invariants(v) for k, v in raw.items()}

    gold_raw = {s: raw[("clean", s)] for s in sids}
    gold_can = {s: can[("clean", s)] for s in sids}
    complete = [s for s in sids if all(gold_raw[s].get(f) is not None for f in CORE6)]
    complete_set = set(complete)

    # ---- gold-side abstentions on clean -----------------------------------
    clean_null = Counter()
    for s in sids:
        for f in CORE6:
            if gold_raw[s].get(f) is None:
                clean_null[f] += 1
    incomplete = [s for s in sids if s not in complete_set]

    # ---- reported core6 matches on the translated pool: None-match split --
    rep_rows = 0
    rep_match = 0
    rep_none_match = 0
    none_fields_in_match = Counter()
    rep_complete_n = 0
    rep_complete_match = 0
    per_cond_match_split = {}
    for cond in CONDS:
        present = [s for s in sids if (cond, s) in can]
        cm = 0
        cn = 0
        cc_n = 0
        cc_m = 0
        for s in present:
            m = all(can[(cond, s)][f] == gold_can[s][f] for f in CORE6)
            if cond in TRANS:
                rep_rows += 1
                if m:
                    rep_match += 1
                    nf = [f for f in CORE6 if gold_raw[s].get(f) is None]
                    if nf:
                        rep_none_match += 1
                        none_fields_in_match.update(nf)
            if m:
                cm += 1
            if s in complete_set:
                cc_n += 1
                if m:
                    cc_m += 1
        if cond in TRANS:
            rep_complete_n += cc_n
            rep_complete_match += cc_m
        per_cond_match_split[cond] = {
            "present_rows": len(present),
            "core6_matches": cm,
            "core6_match_rate": rate(cm, len(present)),
            "clean_complete_rows": cc_n,
            "clean_complete_core6_matches": cc_m,
            "clean_complete_core6_match_rate": rate(cc_m, cc_n) if cc_n else None,
            "gold_none_matches": cm - cc_m,
        }

    # ---- field decomposition on the complete-clean set --------------------
    def field_split(conds, fields):
        out = {}
        for f in fields:
            c = Counter()
            strict = 0
            for cond in conds:
                for s in complete:
                    if (cond, s) not in can:
                        continue
                    pv = raw[(cond, s)].get(f)
                    gv = gold_raw[s].get(f)
                    if can[(cond, s)][f] == gold_can[s][f]:
                        c["match"] += 1
                    elif pv is None:
                        c["abstention"] += 1
                    else:
                        c["misread"] += 1
                    if pv == gv:
                        strict += 1
            n = c["match"] + c["abstention"] + c["misread"]
            out[f] = {
                "n": n,
                "match": c["match"],
                "abstention": c["abstention"],
                "misread": c["misread"],
                "match_rate": rate(c["match"], n),
                "abstention_share": q(c["abstention"] / n) if n else None,
                "misread_share": q(c["misread"] / n) if n else None,
                "strict_raw_match": strict,
                "strict_raw_match_rate": q(strict / n) if n else None,
            }
        return out

    trans_pool_core6 = field_split(TRANS, CORE6)
    trans_pool_cat4 = field_split(TRANS, CAT4)
    para_core6 = field_split(["para"], CORE6)
    per_trans_cond_core6 = {c: field_split([c], CORE6) for c in TRANS}

    # ---- sentence-level flags ---------------------------------------------
    def sent_flags(cond, fields):
        present = [s for s in sids if (cond, s) in can]
        any_ab = any_mi = only_mi = only_ab = neither = 0
        for s in present:
            ab = any(raw[(cond, s)].get(f) is None and gold_raw[s].get(f) is not None for f in fields)
            mi = any(raw[(cond, s)].get(f) is not None and can[(cond, s)][f] != gold_can[s][f]
                     for f in fields)
            any_ab += ab
            any_mi += mi
            only_mi += (mi and not ab)
            only_ab += (ab and not mi)
            neither += (not ab and not mi)
        return {
            "rows": len(present),
            "any_abstention": rate(any_ab, len(present)),
            "any_misread": rate(any_mi, len(present)),
            "only_misread": rate(only_mi, len(present)),
            "only_abstention": rate(only_ab, len(present)),
            "neither": rate(neither, len(present)),
        }

    flags = {c: sent_flags(c, CORE6) for c in CONDS}

    # ---- core6 record-level abstention/misread (complete-clean pool) ------
    # a translated row "matches" only when all six fields match; the remaining
    # rows are split by whether they contain any abstention / any misread.
    pool_ab = pool_mi = pool_both = pool_only_mi = pool_only_ab = 0
    for cond in TRANS:
        for s in complete:
            if (cond, s) not in can:
                continue
            ab = any(raw[(cond, s)].get(f) is None for f in CORE6)
            mi = any(raw[(cond, s)].get(f) is not None and can[(cond, s)][f] != gold_can[s][f]
                     for f in CORE6)
            pool_ab += ab
            pool_mi += mi
            pool_both += (ab and mi)
            pool_only_mi += (mi and not ab)
            pool_only_ab += (ab and not mi)

    res = {
        "experiment": "R30 T1-1 natural-text error taxonomy (Wikipedia realdoc_2b, X1')",
        "protocol": "paper/results/SEMANTIC_PRESERVATION_PREREGISTRATION.md §2",
        "inputs": {
            "02_sentences.jsonl": sha256(base / "data" / "02_sentences.jsonl"),
            "05_extractions.jsonl": sha256(base / "runs" / "05_extractions.jsonl"),
        },
        "definitions": {
            "gold": "clean-condition X1' record (canonical nine-field view; extracted-record gold, not human labels)",
            "complete_clean": "clean X1' sentences with all six core6 raw fields non-null",
            "match": "canonicalised pred field == canonicalised gold field (the scorer's comparison)",
            "abstention": "raw pred field is None (gold non-null; complete-clean set)",
            "misread": "raw pred field is non-None and canonicalised values differ",
            "strict_raw_match": "raw equality sensitivity (no canonicalisation)",
            "missing_rows": "absent extraction rows are whole-document translation abstentions (exclude convention)",
        },
        "gold": {
            "n_sentences": len(sids),
            "n_clean_complete_core6": len(complete),
            "n_incomplete_clean": len(incomplete),
            "clean_core6_null_counts": {f: clean_null[f] for f in CORE6},
            "clean_sentences_with_field_null": clean_null.most_common(),
        },
        "reported_core6_match_on_translated_pool": {
            "rows_present": rep_rows,
            "core6_matches": rep_match,
            "core6_match_rate": rate(rep_match, rep_rows),
            "gold_none_match": rep_none_match,
            "gold_none_match_share_of_matches": q(rep_none_match / rep_match) if rep_match else None,
            "none_fields_in_matches": dict(none_fields_in_match),
            "clean_complete_rows": rep_complete_n,
            "clean_complete_core6_matches": rep_complete_match,
            "clean_complete_core6_match_rate": rate(rep_complete_match, rep_complete_n),
        },
        "per_condition_core6": per_cond_match_split,
        "core6_field_decomposition": {
            "translated_pooled_clean_complete": trans_pool_core6,
            "para_clean_complete": para_core6,
            "per_translated_condition_clean_complete": per_trans_cond_core6,
        },
        "cat4_field_decomposition": {"translated_pooled_clean_complete": trans_pool_cat4},
        "sentence_flags_core6": flags,
        "complete_clean_translated_row_flags": {
            "rows": sum(v["n"] for v in trans_pool_core6.values()),
            "any_abstention_rows": pool_ab,
            "any_misread_rows": pool_mi,
            "both_abstention_and_misread": pool_both,
            "misread_only": pool_only_mi,
            "abstention_only": pool_only_ab,
            "fully_matching_rows": sum(v["match"] for v in trans_pool_core6.values()) // len(CORE6),
        },
    }
    return res


def render_md(r: dict) -> str:
    g = r["gold"]
    rep = r["reported_core6_match_on_translated_pool"]
    tp = r["core6_field_decomposition"]["translated_pooled_clean_complete"]
    L = [
        "# R30 T1-1 — natural-text error taxonomy (Wikipedia realdoc_2b, X1')",
        "",
        "Offline decomposition of the pre-registered Wikipedia test (`realdoc_2b`) into",
        "**match / abstention / misread** for the six core6 fields, computed from the committed",
        "`runs/05_extractions.jsonl` (7,070 rows; no new model call). Pre-registered in",
        "`SEMANTIC_PRESERVATION_PREREGISTRATION.md` §2. Gold = clean-condition X1' record (extracted-record gold,",
        "not human labels).",
        "",
        "## Gold records and the None-match share",
        "",
        f"- 1,200 clean sentences; **{g['n_clean_complete_core6']} (68.0%) have all six core6 fields** "
        f"non-null in the raw clean extraction; {g['n_incomplete_clean']} are clean-extraction abstentions "
        f"({', '.join(f'{k} {v}' for k, v in g['clean_sentences_with_field_null'])}) .",
        f"- Reported translated-pool core6 matches: **{rep['core6_matches']}/{rep['rows_present']} = {rep['core6_match_rate']['rate']:.4f}** "
        f"(Wilson [{rep['core6_match_rate']['wilson_lo']:.5f}, {rep['core6_match_rate']['wilson_hi']:.5f}]).",
        f"- Of those {rep['core6_matches']} matches, **{rep['gold_none_match']} ({100 * rep['gold_none_match_share_of_matches']:.1f}%) are matches on a gold record that has at least one None core6 field** "
        f"(None==None / default matches; `{', '.join(f'{k}:{v}' for k, v in rep['none_fields_in_matches'].items())}`).",
        f"- Restricting to the clean-complete set: **{rep['clean_complete_core6_matches']}/{rep['clean_complete_rows']} = {rep['clean_complete_core6_match_rate']['rate']:.4f}** "
        f"(Wilson [{rep['clean_complete_core6_match_rate']['wilson_lo']:.5f}, {rep['clean_complete_core6_match_rate']['wilson_hi']:.5f}]).",
        "",
        "| Condition | present rows | core6 matches | rate [Wilson] | clean-complete rows | clean-complete matches | rate [Wilson] | gold-None matches |",
        "|---|---:|---:|---|---:|---:|---|---:|",
    ]
    for c, v in r["per_condition_core6"].items():
        cc = v["clean_complete_core6_match_rate"]
        L.append(
            f"| {c} | {v['present_rows']} | {v['core6_matches']} | {v['core6_match_rate']['rate']:.4f} "
            f"[{v['core6_match_rate']['wilson_lo']:.4f}, {v['core6_match_rate']['wilson_hi']:.4f}] | "
            f"{v['clean_complete_rows']} | {v['clean_complete_core6_matches']} | "
            + (f"{cc['rate']:.4f} [{cc['wilson_lo']:.4f}, {cc['wilson_hi']:.4f}]" if cc else "--")
            + f" | {v['gold_none_matches']} |")
    L += [
        "",
        "## core6 field decomposition — translated pool, clean-complete sentences "
        f"(n = {next(iter(tp.values()))['n']})",
        "",
        "| core6 field | match | abstention | misread | match rate [Wilson] | strict raw match (sensitivity) |",
        "|---|---:|---:|---:|---|---:|",
    ]
    for f in sorted(CORE6, key=lambda x: -tp[x]["match"]):
        v = tp[f]
        L.append(f"| {f} | {v['match']} | {v['abstention']} | {v['misread']} | "
                 f"{v['match_rate']['rate']:.4f} [{v['match_rate']['wilson_lo']:.4f}, {v['match_rate']['wilson_hi']:.4f}] | "
                 f"{v['strict_raw_match']} ({v['strict_raw_match_rate']:.4f}) |")
    L += [
        "",
        "Reading: the closed-domain profile is dominated by abstention (79.5% of residual core6 errors);",
        "on natural text the dominant failure is **misreading** the open-vocabulary `agent` / `predicate` fields",
        "(plus a large `agent` abstention), so the natural-text failure shares its root with lexical coverage.",
        "",
        "### Paraphrase condition (clean-complete, n=%d)" % next(iter(r["core6_field_decomposition"]["para_clean_complete"].values()))["n"],
        "",
        "| core6 field | match | abstention | misread | match rate |",
        "|---|---:|---:|---:|---:|",
    ]
    for f in CORE6:
        v = r["core6_field_decomposition"]["para_clean_complete"][f]
        L.append(f"| {f} | {v['match']} | {v['abstention']} | {v['misread']} | {v['match_rate']['rate']:.4f} |")
    L += [
        "",
        "### cat4 field decomposition — translated pool, clean-complete (n=%d)" % next(iter(r["cat4_field_decomposition"]["translated_pooled_clean_complete"].values()))["n"],
        "",
        "| cat4 field | match | abstention | misread | match rate |",
        "|---|---:|---:|---:|---:|",
    ]
    for f in CAT4:
        v = r["cat4_field_decomposition"]["translated_pooled_clean_complete"][f]
        L.append(f"| {f} | {v['match']} | {v['abstention']} | {v['misread']} | {v['match_rate']['rate']:.4f} |")
    L += [
        "",
        "## Sentence-level flags (core6, present rows per condition)",
        "",
        "| condition | rows | any abstention | any misread | misread only | abstention only | neither |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for c, v in r["sentence_flags_core6"].items():
        L.append(f"| {c} | {v['rows']} | {v['any_abstention']['hits']} ({v['any_abstention']['rate']:.3f}) | "
                 f"{v['any_misread']['hits']} ({v['any_misread']['rate']:.3f}) | "
                 f"{v['only_misread']['hits']} ({v['only_misread']['rate']:.3f}) | "
                 f"{v['only_abstention']['hits']} ({v['only_abstention']['rate']:.3f}) | "
                 f"{v['neither']['hits']} ({v['neither']['rate']:.3f}) |")
    fl = r["complete_clean_translated_row_flags"]
    L += [
        "",
        f"Complete-clean translated rows (n = {fl['rows']}): any abstention {fl['any_abstention_rows']}, "
        f"any misread {fl['any_misread_rows']}, both {fl['both_abstention_and_misread']}, "
        f"misread-only {fl['misread_only']}, abstention-only {fl['abstention_only']}, fully matching {fl['fully_matching_rows']}.",
        "",
        "Fairness note: a reported core6 TPR of 0.032 mixes two things — 67 of the 120 matches come from",
        "gold records whose clean extraction itself abstained (None==None / default), while only 53 of 2,542",
        "translated rows on the clean-complete subset match (0.0209). Both denominators are reported above",
        "and in the appendix; no result above changes the pre-registered H2B-a verdict (FAIL).",
        "",
        "Reproduce: `python3 code/scripts/eval_realdoc_2b_taxonomy.py` (standard library only, offline).",
        "",
    ]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument("--base", default=str(BASE))
    args = ap.parse_args()
    res = run(Path(args.base))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
