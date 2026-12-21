#!/usr/bin/env python3
"""Decompose extractor errors and test vocabulary-independent normalization.

Uses only committed data (no model, no network).  Four cumulative extractor
levels are compared on three committed text sets and the open-domain run:

* ``frozen``   -- the primary Stage-2 lexicon (:mod:`truthprint.multilingual`);
* ``surface``  -- vocabulary-independent surface canonicalization (NFKC,
                  whitespace, case, Arabic diacritics/clitics, boundary-aware
                  numeral matching);
* ``canonical``-- ``surface`` + standard morphology of numerals already in the
                  lexicon (Korean attributive, Arabic construct-state/dual);
* ``extended`` -- ``canonical`` + extra dictionary renderings (vocabulary
                  expansion; reported as a ceiling, not vocabulary-free).

Outputs, per dataset and language: sentence authentication at each level,
sentence/field transition counts (which level fixed which frozen error), and
for the open-domain LLM extractions the remaining mismatch taxonomy (abstain
vs misread; shared-token vs disjoint lexeme pairs).  Frozen numbers are
cross-checked against the committed runs they come from.

Usage:
    python3 scripts/eval_normalization.py [--out ../paper/results/normalization]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from truthprint.canonical import extract_invariants_canonical  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402

LEVELS = ["frozen", "surface", "canonical", "extended"]
CORE6 = CONTRACTS["core6"]
LANGS = ["ko", "ar", "de", "zh", "hi"]
TEMPLATE_LANGS = ["ko", "hi", "zh", "ar", "de", "rt"]
LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
DIGITS = 9


def q(x: float) -> float:
    if x == 0.0 or x != x:
        return x
    return round(x, DIGITS - 1 - int(math.floor(math.log10(abs(x)))))


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _extract(text: str, lang: str, level: str) -> dict:
    if level == "frozen":
        return extract_invariants(text, lang)
    return extract_invariants_canonical(text, lang, level)


def _rec(inv: dict) -> tuple:
    return tuple(inv.get(f) for f in CORE6)


def _gold(folder: Path) -> dict[str, dict]:
    gold = {}
    for r in _jsonl(folder / "01_source_items.jsonl"):
        for f in r["facts"]:
            gold[f["sent_id"]] = {k: f[k] for k in FIELDS}
    return gold


def _transitions(level_ok: list[bool]) -> str:
    """Classify a frozen-false item by the first level that fixes it."""
    if level_ok[0]:
        return "correct_frozen"
    for idx, lvl in enumerate(LEVELS[1:], start=1):
        if level_ok[idx]:
            return f"fixed_at_{lvl}"
    return "still_wrong"


# --------------------------------------------------------------------------- #
# 1. Closed-domain template corpus (4,800 NLLB translations)
# --------------------------------------------------------------------------- #
def _template_pack(folder: Path) -> dict:
    gold = _gold(folder)
    rows = _jsonl(folder / "02_transformations.jsonl")
    by_cond = defaultdict(list)
    for r in rows:
        cond = r["transform_id"].rsplit("-", 1)[1]
        if cond in LANG and r["sent_id"] in gold:
            by_cond[cond].append(r)

    out = {"conditions": {}, "sentence_transitions": {}, "field_transitions": {}}
    sent_tot = Counter()
    field_tot = {f: Counter() for f in CORE6}
    for cond in TEMPLATE_LANGS:
        sub = by_cond.get(cond, [])
        if not sub:
            continue
        level_ok = {lvl: [] for lvl in LEVELS}
        field_ok = {lvl: {f: [] for f in CORE6} for lvl in LEVELS}
        for r in sub:
            g = gold[r["sent_id"]]
            for lvl in LEVELS:
                inv = _extract(r["output_text"], LANG[cond], lvl)
                ok = _rec(inv) == _rec(g)
                level_ok[lvl].append(ok)
                for f in CORE6:
                    field_ok[lvl][f].append(inv[f] == g[f])
        n = len(sub)
        out["conditions"][cond] = {
            "n": n,
            **{lvl: q(sum(level_ok[lvl]) / n) for lvl in LEVELS},
        }
        # sentence transition counts
        st = Counter()
        for i in range(n):
            st[_transitions([level_ok[lvl][i] for lvl in LEVELS])] += 1
        out["sentence_transitions"][cond] = dict(st)
        sent_tot.update(st)
        # field transition counts
        ft_cond = {}
        for f in CORE6:
            ft = Counter()
            for i in range(n):
                ft[_transitions([field_ok[lvl][f][i] for lvl in LEVELS])] += 1
            ft_cond[f] = dict(ft)
            field_tot[f].update(ft)
        out["field_transitions"][cond] = ft_cond
    out["sentence_transitions_total"] = dict(sent_tot)
    out["field_transitions_total"] = {f: dict(field_tot[f]) for f in CORE6}
    # per-level per-field accuracy pooled over all six conditions
    pooled = {}
    for lvl in LEVELS:
        acc = {}
        for f in CORE6:
            ok = sum(v for cond in out["field_transitions"]
                     for k, v in out["field_transitions"][cond][f].items()
                     if k == "correct_frozen" or (k.startswith("fixed_at_")
                     and LEVELS.index(k.split("_at_")[1]) <= LEVELS.index(lvl)))
            n_tot = sum(sum(out["field_transitions"][cond][f].values())
                        for cond in out["field_transitions"])
            acc[f] = q(ok / n_tot)
        pooled[lvl] = acc
    out["pooled_field_accuracy"] = pooled
    return out


# --------------------------------------------------------------------------- #
# 2. Same-text generators (0.5B first-sample, 3B, 7B validated)
# --------------------------------------------------------------------------- #
def _first_sample_05b(work: Path, folder: Path, committed_diag: dict) -> dict:
    gold = _gold(folder)
    gens_all = _jsonl(work / "generations.jsonl")
    gens = [g for g in gens_all if g["variant"] == "none"]
    draw1 = [g for g in gens if g["valid"] and g["tries"] == 1]
    first_tr = {}
    tr_rows = _jsonl(work / "translations.jsonl")
    extra = work / "translations_extra.jsonl"
    if extra.exists():
        tr_rows += _jsonl(extra)
    for r in tr_rows:
        if r.get("variant", "none") == "none":
            first_tr[(r["condition"], r["sent_id"])] = r["text"]
    for name in ("first_translations.jsonl", "first_translations_extra.jsonl"):
        p = work / name
        if p.exists():
            for r in _jsonl(p):
                first_tr[(r["condition"], r["sent_id"])] = r["text"]
    out = {"n_draw1": len(draw1), "conditions": {}}
    for cond in LANGS:
        keys = [(cond, g["sent_id"]) for g in draw1 if (cond, g["sent_id"]) in first_tr]
        if len(keys) != len(draw1):
            continue
        vals = {}
        for lvl in LEVELS:
            hits = 0
            for g in draw1:
                sid = g["sent_id"]
                inv = _extract(first_tr[(cond, sid)], cond, lvl)
                hits += int(_rec(inv) == _rec(gold[sid]))
            vals[lvl] = q(hits / len(draw1))
        committed = committed_diag["conditions"].get(cond, {}).get("levels", {})
        out["conditions"][cond] = {
            "n": len(draw1), **vals,
            "committed_frozen": q(committed["frozen"]["sentence_auth_en_valid"])
            if "frozen" in committed else None,
            "frozen_matches_committed": (
                abs(vals["frozen"] - committed["frozen"]["sentence_auth_en_valid"]) < 1e-9
                if "frozen" in committed else None),
        }
    return out


def _same_text_validated(work: Path, folder: Path, committed: dict) -> dict:
    gold = _gold(folder)
    gens = [g for g in _jsonl(work / "generations.jsonl")
            if g.get("variant") == "none" and g.get("valid")]
    valid_ids = {g["sent_id"] for g in gens}
    by = {}
    for r in _jsonl(work / "translations.jsonl"):
        if r.get("variant", "none") == "none" and r["sent_id"] in valid_ids:
            by[(r["condition"], r["sent_id"])] = r["text"]
    out = {"n": len(valid_ids), "conditions": {}}
    for cond in LANGS:
        sids = [s for s in sorted(valid_ids) if (cond, s) in by]
        if len(sids) != len(valid_ids):
            continue
        vals = {}
        for lvl in LEVELS:
            hits = sum(1 for s in sids
                       if _rec(_extract(by[(cond, s)], cond, lvl)) == _rec(gold[s]))
            vals[lvl] = q(hits / len(sids))
        committed_rate = committed["conditions"][cond]["Truthprint (core6)"]["sentence_authentication"][0]
        out["conditions"][cond] = {
            "n": len(sids), **vals,
            "committed_frozen": q(committed_rate),
            "frozen_matches_committed": abs(vals["frozen"] - committed_rate) <= 5e-5,
        }
    return out


# --------------------------------------------------------------------------- #
# 3. Open-domain LLM extractor mismatch taxonomy (X1, committed extractions)
# --------------------------------------------------------------------------- #
def _open_taxonomy(work: Path) -> dict:
    docs = _jsonl(work / "01_documents.jsonl")
    gold = {d["sent_id"]: canonical_open_invariants(d["gold"]) for d in docs}
    pred = {}
    for r in _jsonl(work / "05_extractions.jsonl"):
        if r["extractor"] == "X1":
            pred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    lexemes = ("agent", "patient", "predicate")
    conds = ["clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"]
    out = {"conditions": {}, "lexeme_overlap_total": {}}
    ov_tot = Counter()
    for cond in conds:
        sids = sorted(gold)
        if not all((cond, s) in pred for s in sids):
            continue
        agg = Counter()
        per_field = defaultdict(Counter)
        for s in sids:
            for f in FIELDS:
                g, p = gold[s].get(f), pred[(cond, s)].get(f)
                per_field[f]["n"] += 1
                if g == p:
                    per_field[f]["correct"] += 1
                    continue
                if p is None:
                    per_field[f]["abstain"] += 1
                    agg["abstain"] += 1
                else:
                    per_field[f]["misread"] += 1
                    agg["misread"] += 1
                if f in lexemes:
                    tg = set(str(g or "").lower().split())
                    tp = set(str(p or "").lower().split())
                    if tg & tp:
                        per_field[f]["overlap"] += 1
                        agg["lexeme_overlap"] += 1
                    else:
                        per_field[f]["disjoint"] += 1
                        agg["lexeme_disjoint"] += 1
        lex_n = agg["lexeme_overlap"] + agg["lexeme_disjoint"]
        out["conditions"][cond] = {
            "n": len(sids),
            "field_mismatches": agg["abstain"] + agg["misread"],
            "abstain": agg["abstain"], "misread": agg["misread"],
            "lexeme_mismatch": lex_n,
            "lexeme_overlap": agg["lexeme_overlap"],
            "lexeme_disjoint": agg["lexeme_disjoint"],
            "lexeme_overlap_share": q(agg["lexeme_overlap"] / lex_n) if lex_n else None,
            "per_field": {f: dict(per_field[f]) for f in FIELDS},
        }
        ov_tot.update(agg)
    lex_n = ov_tot["lexeme_overlap"] + ov_tot["lexeme_disjoint"]
    out["lexeme_overlap_total"] = {
        "lexeme_mismatch": lex_n, "lexeme_overlap": ov_tot["lexeme_overlap"],
        "lexeme_disjoint": ov_tot["lexeme_disjoint"],
        "abstain": ov_tot["abstain"], "misread": ov_tot["misread"],
        "lexeme_overlap_share": q(ov_tot["lexeme_overlap"] / lex_n) if lex_n else None,
    }
    return out


def _edited_gold(folder: Path) -> dict[str, dict]:
    gold = {}
    for r in _jsonl(folder / "01_edited_items.jsonl"):
        for f in r["facts"]:
            gold[f["sent_id"]] = {k: f[k] for k in FIELDS}
    return gold


def _heldout_edited(results: Path) -> dict:
    """Held-out check: the 4,800 later NLLB translations of edited sentences
    (paper/results/edited_tamper, committed 2026-11-09, before the canonicalizer
    was designed) and the 2,400 LLM-reworded translations (llm_edited_tamper)."""
    folder = results / "edited_tamper"
    out = {"edited_tamper": {"conditions": {}, "sentence_transitions_total": {}},
           "llm_edited_tamper": {"conditions": {}}}
    if not (folder / "01_edited_items.jsonl").exists():
        return out
    gold = _edited_gold(folder)
    rows = _jsonl(folder / "02_transformations.jsonl")
    by_cond = defaultdict(list)
    for r in rows:
        cond = r["transform_id"].rsplit("-", 1)[1]
        if cond in LANG and r["sent_id"] in gold:
            by_cond[cond].append(r)
    sent_tot = Counter()
    for cond in TEMPLATE_LANGS:
        sub = by_cond.get(cond, [])
        if not sub:
            continue
        ok = {lvl: [] for lvl in LEVELS}
        for r in sub:
            g = gold[r["sent_id"]]
            for lvl in LEVELS:
                ok[lvl].append(_rec(_extract(r["output_text"], LANG[cond], lvl)) == _rec(g))
        for i in range(len(sub)):
            sent_tot[_transitions([ok[lvl][i] for lvl in LEVELS])] += 1
        n = len(sub)
        out["edited_tamper"]["conditions"][cond] = {"n": n, **{lvl: q(sum(ok[lvl]) / n) for lvl in LEVELS}}
    out["edited_tamper"]["sentence_transitions_total"] = dict(sent_tot)
    llm = results / "llm_edited_tamper"
    if (llm / "translations.jsonl").exists():
        trows = _jsonl(llm / "translations.jsonl")
        tby = defaultdict(list)
        for r in trows:
            tby[r["condition"]].append(r)
        for cond in ("ko", "ar", "de"):
            sub = [r for r in tby.get(cond, []) if r["sent_id"] in gold]
            if not sub:
                continue
            ok = {lvl: [] for lvl in LEVELS}
            for r in sub:
                g = gold[r["sent_id"]]
                for lvl in LEVELS:
                    ok[lvl].append(_rec(_extract(r["text"], LANG[cond], lvl)) == _rec(g))
            n = len(sub)
            out["llm_edited_tamper"]["conditions"][cond] = {"n": n, **{lvl: q(sum(ok[lvl]) / n) for lvl in LEVELS}}
    return out


def _mistral_same_text(results: Path, folder: Path) -> dict:
    """Held-out generator family: Mistral-7B same-text validated sentences.

    Only 742 of the 800 sentences are validated realizations; the committed
    sentence-authentication rate divides by all 800 (invalid = fail), so both
    the validated-only and the per-800 rates are reported."""
    work = results / "same_text_mistral7b"
    if not (work / "same_text_7b.json").exists():
        return {}
    committed = json.loads((work / "same_text_7b.json").read_text(encoding="utf-8"))
    out = _same_text_validated(work, folder, committed)
    for cond, row in out.get("conditions", {}).items():
        n = row["n"]
        row["per800"] = {lvl: q(row[lvl] * n / 800) for lvl in LEVELS}
        row["frozen_matches_committed_800"] = abs(row["per800"]["frozen"] - row["committed_frozen"]) <= 5e-5
    return out


def evaluate(folder: Path, results: Path) -> dict:
    same = results / "same_text"
    diag = json.loads((results / "same_text_diagnosis.json").read_text(encoding="utf-8"))
    c3 = json.loads((results / "same_text_qwen3b" / "same_text.json").read_text(encoding="utf-8"))
    c7 = json.loads((results / "same_text_qwen7b" / "same_text_7b.json").read_text(encoding="utf-8"))
    res = {
        "levels": LEVELS,
        "vocabulary_independent_levels": ["surface", "canonical"],
        "template_nllb": _template_pack(folder),
        "same_text_0.5b_first_sample": _first_sample_05b(same, folder, diag),
        "same_text_3b_validated": _same_text_validated(results / "same_text_qwen3b", folder, c3),
        "same_text_7b_validated": _same_text_validated(results / "same_text_qwen7b", folder, c7),
        "same_text_mistral_validated": _mistral_same_text(results, folder),
        "open_domain_taxonomy": _open_taxonomy(results / "open_domain"),
        "heldout_edited": _heldout_edited(results),
    }
    st = res["template_nllb"]["sentence_transitions_total"]
    n_total = sum(st.values())
    fixed = st.get("fixed_at_surface", 0) + st.get("fixed_at_canonical", 0) + st.get("fixed_at_extended", 0)
    res["template_nllb"]["sentence_transitions_summary"] = {
        "total_sentences": n_total,
        "correct_frozen": st.get("correct_frozen", 0),
        "frozen_failures": n_total - st.get("correct_frozen", 0),
        "fixed_at_surface": st.get("fixed_at_surface", 0),
        "fixed_at_canonical": st.get("fixed_at_canonical", 0),
        "fixed_at_extended": st.get("fixed_at_extended", 0),
        "still_wrong": st.get("still_wrong", 0),
        "vocabulary_independent_fixed": st.get("fixed_at_surface", 0) + st.get("fixed_at_canonical", 0),
        "all_levels_fixed": fixed,
    }
    return res


def render(res: dict) -> str:
    L = ["# Extractor error decomposition and vocabulary-independent normalization", ""]
    L += ["## 1. Template corpus (4,800 NLLB translations, core6 sentence auth)", "",
          "| cond | frozen | surface | canonical | extended |", "|---|---|---|---|---|"]
    for cond, row in res["template_nllb"]["conditions"].items():
        L.append(f"| {cond} | {row['frozen']:.4f} | {row['surface']:.4f} | "
                 f"{row['canonical']:.4f} | {row['extended']:.4f} |")
    L.append("")
    st = res["template_nllb"]["sentence_transitions_total"]
    sm = res["template_nllb"]["sentence_transitions_summary"]
    L.append("Sentence transitions (frozen-correct vs first level that fixes a frozen failure):")
    for k, v in sorted(st.items()):
        L.append(f"- {k}: {v}")
    L.append("")
    L.append(f"Frozen failures = {sm['total_sentences']} - {sm['correct_frozen']} = {sm['frozen_failures']} "
             f"= {sm['fixed_at_surface']} surface + {sm['fixed_at_canonical']} canonical + "
             f"{sm['fixed_at_extended']} extended + {sm['still_wrong']} still wrong. "
             f"Vocabulary-independent levels fix {sm['vocabulary_independent_fixed']}/{sm['frozen_failures']} "
             f"({100 * sm['vocabulary_independent_fixed'] / sm['frozen_failures']:.1f}%); all levels fix "
             f"{sm['all_levels_fixed']}/{sm['frozen_failures']} "
             f"({100 * sm['all_levels_fixed'] / sm['frozen_failures']:.1f}%).")
    L += ["", "Field transitions (pooled, core6 fields):", "",
          "| field | correct@frozen | fixed@surface | fixed@canonical | fixed@extended | still wrong |",
          "|---|---|---|---|---|---|"]
    for f, c in res["template_nllb"]["field_transitions_total"].items():
        L.append(f"| {f} | {c.get('correct_frozen', 0)} | {c.get('fixed_at_surface', 0)} | "
                 f"{c.get('fixed_at_canonical', 0)} | {c.get('fixed_at_extended', 0)} | "
                 f"{c.get('still_wrong', 0)} |")
    L += ["", "## 2. 0.5B same-text first-sample (English-valid draws, n=487)", "",
          "| cond | frozen | surface | canonical | extended | frozen matches committed |",
          "|---|---|---|---|---|---|"]
    for cond, row in res["same_text_0.5b_first_sample"]["conditions"].items():
        L.append(f"| {cond} | {row['frozen']:.4f} | {row['surface']:.4f} | "
                 f"{row['canonical']:.4f} | {row['extended']:.4f} | "
                 f"{row['frozen_matches_committed']} |")
    for title, key in (("3B validated (n=800)", "same_text_3b_validated"),
                       ("7B validated (n=800)", "same_text_7b_validated")):
        L += ["", f"## 3. {title}", "",
              "| cond | frozen | surface | canonical | extended | frozen matches committed |",
              "|---|---|---|---|---|---|"]
        for cond, row in res[key]["conditions"].items():
            L.append(f"| {cond} | {row['frozen']:.4f} | {row['surface']:.4f} | "
                     f"{row['canonical']:.4f} | {row['extended']:.4f} | "
                     f"{row['frozen_matches_committed']} |")
    L += ["", "## 4. Open-domain LLM extractor mismatch taxonomy (X1)", "",
          "| cond | mismatches | abstain | misread | lexeme mismatch | shared token | disjoint | share shared |",
          "|---|---|---|---|---|---|---|---|"]
    for cond, row in res["open_domain_taxonomy"]["conditions"].items():
        share = "n/a" if row["lexeme_overlap_share"] is None else f"{row['lexeme_overlap_share']:.3f}"
        L.append(f"| {cond} | {row['field_mismatches']} | {row['abstain']} | {row['misread']} | "
                 f"{row['lexeme_mismatch']} | {row['lexeme_overlap']} | {row['lexeme_disjoint']} | {share} |")
    tot = res["open_domain_taxonomy"]["lexeme_overlap_total"]
    L += ["", f"Pooled lexeme mismatches: {tot['lexeme_mismatch']} (shared token "
          f"{tot['lexeme_overlap']}, disjoint {tot['lexeme_disjoint']}; share "
          f"{tot['lexeme_overlap_share']})."]
    L += ["", "## 5. Held-out check: later translations of edited sentences (before the canonicalizer was designed)", "",
          "| dataset | cond | n | frozen | surface | canonical | extended |", "|---|---|---:|---|---|---|---|"]
    ho = res.get("heldout_edited", {})
    for name in ("edited_tamper", "llm_edited_tamper"):
        for cond, row in ho.get(name, {}).get("conditions", {}).items():
            L.append(f"| {name} | {cond} | {row['n']} | {row['frozen']:.4f} | {row['surface']:.4f} | "
                     f"{row['canonical']:.4f} | {row['extended']:.4f} |")
    sm = res.get("same_text_mistral_validated", {})
    for cond, row in sm.get("conditions", {}).items():
        p8 = row.get("per800", row)
        L.append(f"| same_text_mistral | {cond} | {row['n']} | {p8['frozen']:.4f} | {p8['surface']:.4f} | "
                 f"{p8['canonical']:.4f} | {p8['extended']:.4f} |")
    tr = ho.get("edited_tamper", {}).get("sentence_transitions_total", {})
    if tr:
        L.append("")
        L.append("edited_tamper sentence transitions: " + ", ".join(f"{k}={v}" for k, v in sorted(tr.items())) + ".")
    L.append("")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=str(ROOT.parent / "paper" / "results" / "realmt_b2"))
    ap.add_argument("--out", default=str(ROOT.parent / "paper" / "results" / "normalization"))
    args = ap.parse_args()
    folder = Path(args.folder)
    results = folder.parent
    res = evaluate(folder, results)
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    out.with_suffix(".md").write_text(render(res), encoding="utf-8")
    print(render(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
