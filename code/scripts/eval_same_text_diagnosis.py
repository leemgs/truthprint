#!/usr/bin/env python3
"""Diagnose the same-text gap: realization drift vs translation loss vs normalization.

The same-text control (``eval_same_text.py``) showed that on Qwen2.5-0.5B free
wording the frozen Stage-2 lexicon attributes only 0.580/0.580/0.960 of
documents after KO/AR/DE translation with validation resampling, and
0.160/0.180/0.660 on a single (first) sample.  This deterministic script answers
*why* it is low, from the committed run alone (no model, no network):

1. **Realization drift at generation.**  How often does the first English
   sample already fail read-back (which core6 fields), and how many draws does
   validation need?
2. **Translation loss on English-valid sentences.**  Among sentences whose
   first sample reads back, how many keep a correct core6 record after each
   translation, and which fields break (abstention vs misread)?
3. **Majority-rule amplification.**  The document verdict needs >= 50% of the
   16 sentences; given the measured per-sentence rate, what does the binomial
   rule predict against the measured document attribution?
4. **Normalization probe.**  Re-score the same texts with the diagnostic
   canonicalizer (``truthprint.canonical``): level ``canonical`` (surface
   normalization only) and ``extended`` (+ standard dictionary renderings).
   The probe is post hoc --- it was designed after looking at these failures ---
   so it is a ceiling / mechanism check, not a held-out claim.  The frozen
   lexicon stays the primary result.  The same probe is also run on the
   closed-domain template corpus as a control.

Usage:
    python3 scripts/eval_same_text_diagnosis.py ../paper/results/realmt_b2 \
        ../paper/results/same_text --out ../paper/results/same_text_diagnosis
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.canonical import extract_invariants_canonical  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402

CORE6 = CONTRACTS["core6"]
LANG_ORDER = ["ko", "ar", "de", "zh", "hi"]
LEVELS = ["frozen", "canonical", "extended"]


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def _record(inv: dict) -> tuple:
    return tuple(inv.get(f) for f in CORE6)


def _extract(text: str, lang: str, level: str) -> dict:
    return extract_invariants(text, lang) if level == "frozen" else extract_invariants_canonical(text, lang, level)


def _binomial_tail(n: int, p: float, k: int) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def _load_gold(folder: Path, used: set[str]) -> dict:
    gold = {}
    for r in _jsonl(folder / "01_source_items.jsonl"):
        for f in r["facts"]:
            if not used or f["sent_id"] in used:
                gold[f["sent_id"]] = {k: v for k, v in f.items() if k != "sent_id"}
    return gold


def _merge_translations(work: Path, base_name: str, extra_name: str, none_only: bool = False,
                        extra_dir: Path | None = None) -> dict:
    text = {}
    for d, name in ((work, base_name), (extra_dir or work, extra_name)):
        for r in _jsonl(d / name):
            if none_only and r.get("variant", "none") != "none":
                continue
            text[(r["condition"], r["sent_id"])] = r["text"]
    return text


def evaluate(folder: Path, work: Path, extra_dir: Path | None = None) -> dict:
    gens_all = _jsonl(work / "generations.jsonl")
    gens = [g for g in gens_all if g["variant"] == "none"]
    used = {g["sent_id"] for g in gens}
    gold = _load_gold(folder, used)
    docs = defaultdict(list)
    for r in _jsonl(folder / "01_source_items.jsonl"):
        for f in r["facts"]:
            if f["sent_id"] in used:
                docs[r["doc_id"]].append(f["sent_id"])
    if not gens:
        raise SystemExit("no generations.jsonl in work dir")

    draw1 = [g for g in gens if g["valid"] and g["tries"] == 1]
    redrawn = [g for g in gens if g.get("first_text") is not None and g["first_text"] != g["text"]]
    invalid = [g for g in gens if not g["valid"]]
    mean_draws = sum(g["tries"] for g in gens) / len(gens)
    # what the first English sample of a redrawn sentence got wrong
    first_en_fail = {f: Counter() for f in FIELDS}
    for g in redrawn:
        inv = extract_invariants(g["first_text"], "en")
        for f in FIELDS:
            if inv[f] != gold[g["sent_id"]].get(f):
                first_en_fail[f]["abstain" if inv[f] is None else "misread"] += 1
    realization = {
        "sentences": len(gens), "accepted_draw1": len(draw1), "redrawn_draw2_4": len(redrawn),
        "no_valid_within_tries": len(invalid),
        "accepted_draw1_rate": len(draw1) / len(gens), "mean_draws": mean_draws,
        "first_sample_fail_fields_on_redrawn": {f: dict(c) for f, c in first_en_fail.items()},
        "first_sample_fail_any_time_dir": first_en_fail["time_dir"].get("abstain", 0)
        + first_en_fail["time_dir"].get("misread", 0),
    }

    # translations: kept (validated) text and first samples
    kept_tr = _merge_translations(work, "translations.jsonl", "translations_extra.jsonl", none_only=True,
                                  extra_dir=extra_dir)
    first_extra = _merge_translations(work, "first_translations.jsonl", "first_translations_extra.jsonl",
                                      extra_dir=extra_dir)
    first_tr = dict(kept_tr)
    first_tr.update(first_extra)  # redrawn sentences: their stored/translated first sample
    conds = [c for c in LANG_ORDER if any(k[0] == c for k in kept_tr) or any(k[0] == c for k in first_extra)]
    valid = {g["sent_id"]: g["valid"] for g in gens}

    def first_text(g: dict) -> str:
        return g.get("first_text") or g["text"]

    out = {"realization": realization, "conditions": {}, "documents": len(docs)}
    for cond in conds:
        row = {}
        # --- first-sample control over all sentences (frozen) ---
        ok_first = 0
        ok_first_eng_valid = 0
        n_first_eng_valid = 0
        field_err = {f: Counter() for f in CORE6}
        for g in gens:
            sid = g["sent_id"]
            inv = extract_invariants(first_tr[(cond, sid)], cond)
            good = _record(inv) == _record(gold[sid])
            ok_first += good
            if g["valid"] and g["tries"] == 1:
                n_first_eng_valid += 1
                ok_first_eng_valid += good
                for f in CORE6:
                    if inv[f] != gold[sid].get(f):
                        field_err[f]["abstain" if inv[f] is None else "misread"] += 1
        row["first_sample_frozen"] = {
            "sentence_auth_all": ok_first / len(gens),
            "en_valid_n": n_first_eng_valid,
            "en_valid_retained": ok_first_eng_valid,
            "en_valid_retained_rate": ok_first_eng_valid / n_first_eng_valid,
            "en_invalid_n": len(gens) - n_first_eng_valid,
            "field_errors_on_en_valid": {f: dict(c) for f, c in field_err.items()},
        }
        # --- normalization probe on the English-valid first samples ---
        levels = {}
        for lvl in LEVELS:
            ok = 0
            fld = {f: Counter() for f in CORE6}
            for g in draw1:
                sid = g["sent_id"]
                inv = _extract(first_tr[(cond, sid)], cond, lvl)
                if _record(inv) == _record(gold[sid]):
                    ok += 1
                else:
                    for f in CORE6:
                        if inv[f] != gold[sid].get(f):
                            fld[f]["abstain" if inv[f] is None else "misread"] += 1
            levels[lvl] = {"sentence_auth_en_valid": ok / len(draw1), "k": ok,
                           "field_errors": {f: dict(c) for f, c in fld.items()}}
        # probe on the validated (resampled) text as well
        for lvl in LEVELS:
            ok = sum(_record(_extract(kept_tr[(cond, g["sent_id"])], cond, lvl)) == _record(gold[g["sent_id"]])
                     for g in gens if valid[g["sent_id"]])
            levels[lvl]["sentence_auth_validated"] = ok / max(1, sum(valid.values()))
        row["levels"] = levels
        # --- majority-rule prediction from the frozen sentence rate ---
        p = row["first_sample_frozen"]["sentence_auth_all"]
        n_per_doc = len(next(iter(docs.values())))
        row["majority_rule_prediction"] = {
            "sentences_per_doc": n_per_doc, "p_sentence": p,
            "predicted_doc_rate_if_independent": _binomial_tail(n_per_doc, p, math.ceil(n_per_doc / 2)),
        }
        out["conditions"][cond] = row

    # template-corpus control: same probe on the committed real-MT corpus
    rows = _jsonl(folder / "02_transformations.jsonl")
    by_cond = defaultdict(list)
    for r in rows:
        if r.get("transform_type") != "translation":
            continue
        cond = r["transform_id"].split("-")[-1]
        if cond in LANG_ORDER and r["sent_id"] in gold:
            by_cond[cond].append(r)
    control = {}
    for cond in LANG_ORDER:
        if not by_cond.get(cond):
            continue
        control[cond] = {}
        for lvl in LEVELS:
            ok = sum(_record(_extract(r["output_text"], cond, lvl)) == _record(gold[r["sent_id"]])
                     for r in by_cond[cond])
            control[cond][lvl] = ok / len(by_cond[cond])
    out["template_control"] = control
    return out


def render(res: dict, generator: str) -> str:
    r, c = res["realization"], res["conditions"]
    L = [f"# Same-text gap diagnosis ({generator})", "",
         "Deterministic re-analysis of the committed run: no model, no network. "
         "Frozen lexicon = the primary Stage-2 extractor. `canonical` and `extended` "
         "are post-hoc diagnostic levels of `truthprint.canonical` (not held-out).", "",
         f"- sentences {r['sentences']}; accepted at draw 1: {r['accepted_draw1']} "
         f"({r['accepted_draw1_rate']:.3f}); redrawn at draws 2-4: {r['redrawn_draw2_4']}; "
         f"no valid realization within 4 draws: {r['no_valid_within_tries']}; "
         f"mean draws/sentence: {r['mean_draws']:.2f}",
         f"- first English sample of the {r['redrawn_draw2_4']} redrawn sentences fails read-back on: "
         + ", ".join(f"{f} {sum(v.values())}" for f, v in r["first_sample_fail_fields_on_redrawn"].items()
                     if sum(v.values())), ""]
    L += ["## First-sample control (800 sentences, frozen lexicon)", "",
          "| Cond | sentence auth | of English-valid (n=" + str(r["accepted_draw1"]) + ") retained | "
          "majority-rule prediction |",
          "|---|---|---|---|"]
    for cond, d in c.items():
        f = d["first_sample_frozen"]
        L.append(f"| {cond} | {f['sentence_auth_all']:.3f} | {f['en_valid_retained']}/{f['en_valid_n']} "
                 f"= {f['en_valid_retained_rate']:.3f} | {d['majority_rule_prediction']['predicted_doc_rate_if_independent']:.3f} |")
    L += ["", "## Post-translation sentence authentication on English-valid first samples", "",
          "| Cond | frozen | canonical | extended |", "|---|---|---|---|"]
    for cond, d in c.items():
        lv = d["levels"]
        L.append(f"| {cond} | {lv['frozen']['sentence_auth_en_valid']:.3f} | "
                 f"{lv['canonical']['sentence_auth_en_valid']:.3f} | {lv['extended']['sentence_auth_en_valid']:.3f} |")
    L += ["", "Validated (resampled) text, frozen / canonical / extended:", ""]
    for cond, d in c.items():
        lv = d["levels"]
        L.append(f"- {cond}: {lv['frozen']['sentence_auth_validated']:.3f} / "
                 f"{lv['canonical']['sentence_auth_validated']:.3f} / {lv['extended']['sentence_auth_validated']:.3f}")
    L += ["", "## Field errors on English-valid first samples (frozen; abstain/misread)", ""]
    for cond, d in c.items():
        f = d["first_sample_frozen"]["field_errors_on_en_valid"]
        L.append(f"- {cond}: " + ", ".join(f"{k} {v.get('abstain', 0)}/{v.get('misread', 0)}"
                                           for k, v in f.items() if v))
    L += ["", "Remaining field errors at `extended`:", ""]
    for cond, d in c.items():
        f = d["levels"]["extended"]["field_errors"]
        L.append(f"- {cond}: " + (", ".join(f"{k} {v.get('abstain', 0)}/{v.get('misread', 0)}"
                                            for k, v in f.items() if v) or "none"))
    if res.get("template_control"):
        L += ["", "## Template-corpus control (same probe, core6 sentence auth)", "",
              "| Cond | frozen | canonical | extended |", "|---|---|---|---|"]
        for cond, v in res["template_control"].items():
            L.append(f"| {cond} | {v['frozen']:.3f} | {v['canonical']:.3f} | {v['extended']:.3f} |")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="committed real-MT run (01_source_items.jsonl)")
    ap.add_argument("work", help="same-text work dir (generations.jsonl, translations)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--generator", default=None)
    ap.add_argument("--extra-dir", default=None,
                    help="optional directory with translations_extra.jsonl / first_translations_extra.jsonl")
    args = ap.parse_args()
    res = evaluate(Path(args.folder), Path(args.work), Path(args.extra_dir) if args.extra_dir else None)
    gen = args.generator or json.loads((Path(args.work) / "run_meta.json").read_text())["model"] \
        if (Path(args.work) / "run_meta.json").exists() else args.generator or "Qwen/Qwen2.5-0.5B-Instruct"
    md = render(res, gen)
    if args.out:
        Path(args.out + ".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        Path(args.out + ".md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
