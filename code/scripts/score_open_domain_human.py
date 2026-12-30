#!/usr/bin/env python3
"""Score annotations of the blinded 50-sentence open-domain sheet.

NOTE: the committed returned sheet (``human_verification_50_annotations.csv``,
``annotator_id`` A1) was filled by one LLM assistant (Claude); it is an LLM
evaluation, NOT a human rater, and must never be reported as human annotation.
Human returns exist separately for the frozen TPH-001--050 packet under
``paper/results/human_validation_tph/``.

Input is one or more filled copies of
``paper/results/open_domain/human_verification_50.csv`` (column semantics in
``HUMAN_VERIFICATION_README.md``):

* ``semantic_preservation`` : 1 (the translation preserves every fact of the
  English source) or 0;
* ``fluency``               : 1-5 ordinal;
* ``field_accuracy``        : 0-9 number of extracted fields that correctly
  read the source (and optional per-field ``acc_<field>`` 0/1 columns).

The script joins ``blinded_id`` to ``human_verification_50_key.csv`` and reports

* per-annotator and pooled preservation / fluency / field-accuracy rates with
  Wilson 95% CIs (bootstrap CIs for means);
* inter-annotator agreement (Cohen's kappa; quadratic-weighted kappa for
  fluency) when two or more annotators overlap on items;
* human--automatic agreement: human ``semantic_preservation`` against the
  automatic contract matches (cat4 / core6 / full9) and human per-field
  accuracy against the automatic gold match of the extractor;
* preservation statistics by target language, writer role, topic, and clean
  core6 realization.

All statistics are deterministic (no RNG except the fixed-seed bootstrap) and
need only the standard library plus the ``truthprint`` package.

Usage:
    python3 scripts/score_open_domain_human.py \
        --sheet ../paper/results/open_domain/human_verification_50.csv \
        --key ../paper/results/open_domain/human_verification_50_key.csv \
        --annotations ../path/annotator_A.csv ../path/annotator_B.csv \
        --out ../paper/results/open_domain/human_verification_50_scores
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import FIELDS  # noqa: E402
from truthprint.stats import bootstrap_ci, wilson_ci  # noqa: E402

AUTO_MATCH_COLUMNS = [f"auto_match_{f}" for f in FIELDS]
AUTO_CONTRACT_COLUMNS = ["trans_cat4_match", "trans_core6_match", "trans_full9_match"]


def _round3(x: float) -> float:
    return round(float(x), 3)


def _wilson(successes: int, n: int) -> list[float]:
    if n == 0:
        return [0.0, 0.0, 0.0]
    p, lo, hi = wilson_ci(successes, n)
    return [round(p, 4), round(lo, 4), round(hi, 4)]


def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _parse_binary(value: str, field: str, row: dict, path: Path) -> int | None:
    s = (value or "").strip()
    if s == "":
        return None
    if s not in {"0", "1"}:
        raise ValueError(f"{path.name}: {row.get('blinded_id')}: {field}={s!r} is not 0/1")
    return int(s)


def _parse_int_range(value: str, lo: int, hi: int, field: str, row: dict,
                     path: Path) -> int | None:
    s = (value or "").strip()
    if s == "":
        return None
    try:
        v = int(s)
    except ValueError as exc:
        raise ValueError(f"{path.name}: {row.get('blinded_id')}: {field}={s!r} is not an integer") from exc
    if not lo <= v <= hi:
        raise ValueError(f"{path.name}: {row.get('blinded_id')}: {field}={v} outside [{lo},{hi}]")
    return v


def load_annotations(sheet_paths: list[Path], key_by_id: dict[str, dict]) -> tuple[dict, list[str]]:
    """Return ``{annotator: {blinded_id: record}}`` and a list of warnings."""
    records: dict[str, dict[str, dict]] = defaultdict(dict)
    warnings: list[str] = []
    for path in sheet_paths:
        rows = _read_csv(path)
        if rows and "blinded_id" not in rows[0]:
            raise ValueError(f"{path}: missing blinded_id column")
        for row in rows:
            bid = (row.get("blinded_id") or "").strip()
            if not bid:
                continue
            if bid not in key_by_id:
                raise ValueError(f"{path.name}: unknown blinded_id {bid!r}")
            annotator = (row.get("annotator_id") or "").strip() or path.stem
            semantic = _parse_binary(row.get("semantic_preservation", ""),
                                     "semantic_preservation", row, path)
            fluency = _parse_int_range(row.get("fluency", ""), 1, 5, "fluency", row, path)
            acc = {f: _parse_binary(row.get(f"acc_{f}", ""), f"acc_{f}", row, path)
                   for f in FIELDS}
            field_accuracy = _parse_int_range(row.get("field_accuracy", ""), 0, 9,
                                              "field_accuracy", row, path)
            if field_accuracy is None and any(v is not None for v in acc.values()):
                if all(v is not None for v in acc.values()):
                    field_accuracy = sum(acc.values())
            if semantic is None and fluency is None and field_accuracy is None \
                    and all(v is None for v in acc.values()):
                continue  # unannotated template row
            if bid in records[annotator]:
                raise ValueError(f"duplicate annotation for annotator {annotator!r}, blinded_id {bid!r}")
            records[annotator][bid] = {
                "blinded_id": bid,
                "semantic_preservation": semantic,
                "fluency": fluency,
                "field_accuracy": field_accuracy,
                "acc": acc,
                "notes": (row.get("notes") or "").strip(),
            }
        if len(rows) != len(key_by_id):
            warnings.append(f"{path.name}: {len(rows)} rows (key has {len(key_by_id)})")
    return dict(records), warnings


def _mean_with_bootstrap(values: list[float], seed: int = 0xB007) -> dict:
    if not values:
        return {"n": 0, "mean": None, "ci95": None}
    point, lo, hi = bootstrap_ci(values, num_resamples=2000, ci=0.95, seed=seed)
    return {"n": len(values), "mean": round(point, 4),
            "ci95": [round(lo, 4), round(hi, 4)]}


def summarize_rows(rows: list[dict]) -> dict:
    """Basic human statistics for a list of annotation records."""
    n = len(rows)
    sem = [r["semantic_preservation"] for r in rows if r["semantic_preservation"] is not None]
    flu = [r["fluency"] for r in rows if r["fluency"] is not None]
    fac = [r["field_accuracy"] for r in rows if r["field_accuracy"] is not None]
    all9 = [r for r in rows if r["field_accuracy"] is not None]
    out = {
        "n_rows": n,
        "semantic_preservation": {
            "n": len(sem), "successes": sum(sem),
            "rate": _wilson(sum(sem), len(sem)),
        },
        "fluency": {
            **_mean_with_bootstrap(flu),
            "median": (sorted(flu)[len(flu) // 2] if flu else None),
            "distribution": {str(k): sum(1 for v in flu if v == k) for k in range(1, 6)},
        },
        "field_accuracy": {
            **_mean_with_bootstrap(fac),
            "mean_fraction_correct": (_round3(sum(fac) / (9 * len(fac))) if fac else None),
            "all9_correct": {"n": len(all9),
                             "successes": sum(1 for r in all9 if r["field_accuracy"] == 9),
                             "rate": _wilson(sum(1 for r in all9 if r["field_accuracy"] == 9), len(all9))},
        },
        "per_field_accuracy": {},
    }
    for f in FIELDS:
        vals = [r["acc"][f] for r in rows if r["acc"].get(f) is not None]
        out["per_field_accuracy"][f] = {
            "n": len(vals), "successes": sum(vals),
            "rate": _wilson(sum(vals), len(vals)),
        }
    return out


def cohen_kappa(a: list, b: list, weights: str | None = None) -> dict:
    """Cohen's kappa (optionally quadratic/linear weighted) and agreement."""
    if len(a) != len(b):
        raise ValueError("paired ratings must have equal length")
    n = len(a)
    if n == 0:
        return {"n": 0, "agreement": None, "kappa": None}
    cats = sorted(set(a) | set(b))
    index = {c: i for i, c in enumerate(cats)}
    k = len(cats)
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[index[x]][index[y]] += 1
    ra = [sum(obs[i]) for i in range(k)]
    rb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    if weights is None:
        w = [[1.0 if i == j else 0.0 for j in range(k)] for i in range(k)]
    elif weights == "linear":
        w = [[1.0 - abs(i - j) / (k - 1) if k > 1 else 1.0 for j in range(k)] for i in range(k)]
    elif weights == "quadratic":
        w = [[1.0 - ((i - j) / (k - 1)) ** 2 if k > 1 else 1.0 for j in range(k)] for i in range(k)]
    else:
        raise ValueError(f"unknown weights {weights!r}")
    po = sum(w[i][j] * obs[i][j] for i in range(k) for j in range(k)) / n
    pe = sum(w[i][j] * ra[i] * rb[j] for i in range(k) for j in range(k)) / (n * n)
    kappa = 1.0 if pe == 1.0 and po == 1.0 else ((po - pe) / (1.0 - pe) if pe < 1.0 else 0.0)
    exact = sum(1 for x, y in zip(a, b) if x == y) / n
    return {"n": n, "agreement": round(exact, 4), "weighted_agreement": round(po, 4),
            "kappa": round(kappa, 4)}


def _agreement_section(pairs: list[tuple], left_name: str, right_name: str,
                       weights: str | None = None) -> dict:
    a = [x for x, y in pairs]
    b = [y for x, y in pairs]
    res = cohen_kappa(a, b, weights=weights)
    return {left_name: res}


def inter_annotator(records: dict[str, dict[str, dict]]) -> dict:
    annotators = sorted(records)
    out = {}
    for i, a in enumerate(annotators):
        for b in annotators[i + 1:]:
            shared = sorted(set(records[a]) & set(records[b]))
            if not shared:
                continue
            pair = {}
            sem = [(records[a][s]["semantic_preservation"], records[b][s]["semantic_preservation"])
                   for s in shared]
            sem = [(x, y) for x, y in sem if x is not None and y is not None]
            pair["semantic_preservation"] = cohen_kappa([x for x, _ in sem], [y for _, y in sem])
            flu = [(records[a][s]["fluency"], records[b][s]["fluency"]) for s in shared]
            flu = [(x, y) for x, y in flu if x is not None and y is not None]
            pair["fluency"] = cohen_kappa([x for x, _ in flu], [y for _, y in flu], weights="quadratic")
            all9 = []
            for s in shared:
                fa, fb = records[a][s]["field_accuracy"], records[b][s]["field_accuracy"]
                if fa is not None and fb is not None:
                    all9.append((int(fa == 9), int(fb == 9)))
            pair["all9_correct"] = cohen_kappa([x for x, _ in all9], [y for _, y in all9])
            per_field = {}
            for f in FIELDS:
                vals = [(records[a][s]["acc"].get(f), records[b][s]["acc"].get(f)) for s in shared]
                vals = [(x, y) for x, y in vals if x is not None and y is not None]
                per_field[f] = cohen_kappa([x for x, _ in vals], [y for _, y in vals])
            pair["per_field_accuracy"] = per_field
            out[f"{a} vs {b}"] = pair
    return out


def human_automatic(records: dict[str, dict[str, dict]], key_by_id: dict[str, dict]) -> dict:
    out = {}
    for annotator in sorted(records):
        rows = records[annotator]
        block = {}
        for col in AUTO_CONTRACT_COLUMNS:
            pairs = []
            for bid, rec in rows.items():
                if rec["semantic_preservation"] is None:
                    continue
                key = key_by_id[bid]
                auto = int(key.get(col, "0") or 0)
                pairs.append((rec["semantic_preservation"], auto))
            k = cohen_kappa([x for x, _ in pairs], [y for _, y in pairs])
            k["auto_positive_rate"] = round(sum(y for _, y in pairs) / len(pairs), 4) if pairs else None
            block[col] = k
        # all-9 field accuracy vs automatic full9 match
        pairs = []
        for bid, rec in rows.items():
            if rec["field_accuracy"] is None:
                continue
            key = key_by_id[bid]
            pairs.append((int(rec["field_accuracy"] == 9), int(key.get("trans_full9_match", "0") or 0)))
        block["all9_correct_vs_trans_full9_match"] = cohen_kappa([x for x, _ in pairs], [y for _, y in pairs])
        per_field = {}
        for f in FIELDS:
            pairs = []
            for bid, rec in rows.items():
                hv = rec["acc"].get(f)
                if hv is None:
                    continue
                key = key_by_id[bid]
                auto = int(key.get(f"auto_match_{f}", "0") or 0)
                pairs.append((hv, auto))
            pf = cohen_kappa([x for x, _ in pairs], [y for _, y in pairs])
            pf["human_positive_rate"] = round(sum(x for x, _ in pairs) / len(pairs), 4) if pairs else None
            pf["auto_positive_rate"] = round(sum(y for _, y in pairs) / len(pairs), 4) if pairs else None
            per_field[f] = pf
        block["per_field_accuracy"] = per_field
        out[annotator] = block
    return out


def by_strata(records: dict[str, dict[str, dict]], key_by_id: dict[str, dict],
              strata_columns: list[str]) -> dict:
    out = {}
    for annotator in sorted(records):
        ann_block = {}
        rows = records[annotator]
        for col in strata_columns:
            groups = defaultdict(list)
            for bid, rec in rows.items():
                groups[str(key_by_id[bid].get(col, ""))].append(rec)
            block = {}
            for val in sorted(groups):
                grp = groups[val]
                sem = [r["semantic_preservation"] for r in grp if r["semantic_preservation"] is not None]
                fa = [r["field_accuracy"] for r in grp if r["field_accuracy"] is not None]
                flu = [r["fluency"] for r in grp if r["fluency"] is not None]
                block[val] = {
                    "n": len(grp),
                    "semantic_preservation": {"n": len(sem), "successes": sum(sem),
                                              "rate": _wilson(sum(sem), len(sem))},
                    "all9_correct": {
                        "n": len(fa), "successes": sum(1 for v in fa if v == 9),
                        "rate": _wilson(sum(1 for v in fa if v == 9), len(fa))},
                    "field_accuracy_mean": _round3(sum(fa) / (9 * len(fa))) if fa else None,
                    "fluency_mean": _round3(sum(flu) / len(flu)) if flu else None,
                }
            ann_block[col] = block
        out[annotator] = ann_block
    return out


def score(annotation_paths: list[Path], key_path: Path) -> dict:
    key_rows = _read_csv(key_path)
    key_by_id = {r["blinded_id"]: r for r in key_rows}
    if len(key_by_id) != len(key_rows):
        raise ValueError(f"{key_path}: duplicate blinded_id in key")
    records, warnings = load_annotations(annotation_paths, key_by_id)
    all_rows = [rec for ann in sorted(records) for rec in records[ann].values()]
    res = {
        "key": str(key_path.name),
        "annotation_files": [p.name for p in annotation_paths],
        "n_items_in_key": len(key_by_id),
        "n_annotated_rows": len(all_rows),
        "annotators": {},
        "pooled": summarize_rows(all_rows),
        "inter_annotator_agreement": inter_annotator(records),
        "human_automatic_agreement": human_automatic(records, key_by_id),
        "by_strata": by_strata(records, key_by_id,
                               ["target_language", "writer_role", "topic", "clean_core6_match"]),
        "warnings": warnings,
    }
    for annotator in sorted(records):
        res["annotators"][annotator] = summarize_rows(list(records[annotator].values()))
    return res


def _fmt_ci(c: list[float] | None) -> str:
    if not c:
        return "---"
    return f"{c[0]:.3f} [{c[1]:.3f},{c[2]:.3f}]"


def render_md(res: dict) -> str:
    lines = ["# Open-domain 50-sentence verification sheet (A1 = LLM assistant, not a human rater)", "",
             f"- Key: `{res['key']}` ({res['n_items_in_key']} items)",
             f"- Annotation files: {', '.join(f'`{p}`' for p in res['annotation_files'])}",
             f"- Annotated rows: {res['n_annotated_rows']} across {len(res['annotators'])} annotator(s)", ""]
    if not res["n_annotated_rows"]:
        lines += ["No annotation rows are filled yet. Fill `semantic_preservation`, `fluency`, "
                  "`field_accuracy` (and optionally `acc_<field>`) and `annotator_id`, then re-run "
                  "`scripts/score_open_domain_human.py`.", ""]
        return "\n".join(lines)

    lines += ["## Annotator preservation and quality statistics (A1 = LLM assistant, not human)", "",
              "| Annotator | n | Semantic preservation | Fluency (1-5, mean [95% CI]) | "
              "Field accuracy (0-9, mean) | All 9 correct |", "|---|---|---|---|---|---|"]
    rows = [("pooled", res["pooled"])] + [(a, res["annotators"][a]) for a in sorted(res["annotators"])]
    for name, s in rows:
        sem = s["semantic_preservation"]["rate"]
        flu = s["fluency"]
        fac = s["field_accuracy"]
        a9 = fac["all9_correct"]["rate"]
        flu_txt = (f"{flu['mean']:.2f} [{flu['ci95'][0]:.2f},{flu['ci95'][1]:.2f}]"
                   if flu["n"] else "---")
        fac_txt = (f"{fac['mean']:.2f} ({fac['mean_fraction_correct']:.3f} of 9)"
                   if fac["n"] else "---")
        lines.append(f"| {name} | {s['n_rows']} | {_fmt_ci(sem)} | {flu_txt} | {fac_txt} | "
                     f"{_fmt_ci(a9)} |")
    lines += ["", "Fluency is a 1-5 ordinal scale (5 = fully natural); field accuracy is the number "
              "of the nine extracted fields judged correct against the source sentence.", ""]

    if res["inter_annotator_agreement"]:
        lines += ["## Inter-annotator agreement", "",
                  "| Pair | Semantic preservation (kappa / agreement) | Fluency (quadratic kappa) | "
                  "All-9 correct (kappa) |", "|---|---|---|---|"]
        for pair, blk in res["inter_annotator_agreement"].items():
            sem = blk["semantic_preservation"]
            flu = blk["fluency"]
            a9 = blk["all9_correct"]
            lines.append(f"| {pair} | {sem['kappa']:.3f} / {sem['agreement']:.3f} (n={sem['n']}) | "
                         f"{flu['kappa']:.3f} (n={flu['n']}) | "
                         f"{a9['kappa']:.3f} / {a9['agreement']:.3f} (n={a9['n']}) |")
        lines.append("")

    lines += ["## Annotator vs. automatic agreement", "",
              "Annotator `semantic_preservation` is compared with the automatic contract match of the "
              "extractor on the translation (cat4 = polarity, quantity, time, attribution; core6 adds "
              "predicate and agent; full9 adds patient, modality, causation).", "",
              "| Annotator | Automatic criterion | n | Agreement | Cohen's kappa | Auto-positive rate |",
              "|---|---|---|---|---|---|"]
    for ann in sorted(res["human_automatic_agreement"]):
        block = res["human_automatic_agreement"][ann]
        for col in AUTO_CONTRACT_COLUMNS + ["all9_correct_vs_trans_full9_match"]:
            m = block[col]
            lines.append(f"| {ann} | {col} | {m['n']} | {m['agreement']} | {m['kappa']} | "
                         f"{m.get('auto_positive_rate', '---')} |")
    lines += ["", "### Per-field annotator accuracy vs. automatic gold match", "",
              "| Annotator | Field | n | Annotator accuracy | Auto gold match | Agreement | kappa |",
              "|---|---|---|---|---|---|---|"]
    for ann in sorted(res["human_automatic_agreement"]):
        for f in FIELDS:
            m = res["human_automatic_agreement"][ann]["per_field_accuracy"][f]
            lines.append(f"| {ann} | {f} | {m['n']} | {m['human_positive_rate']} | "
                         f"{m['auto_positive_rate']} | {m['agreement']} | {m['kappa']} |")
    lines.append("")

    first_ann = sorted(res["by_strata"])[0] if res["by_strata"] else None
    if first_ann:
        lines += [f"## Preservation by stratum ({first_ann})", ""]
        for col, title in (("target_language", "Target language"), ("writer_role", "Writer role"),
                           ("topic", "Topic"), ("clean_core6_match", "Clean core6 realized")):
            block = res["by_strata"][first_ann].get(col, {})
            if not block:
                continue
            lines += [f"### {title}", "",
                      "| Stratum | n | Semantic preservation | All-9 correct | Field accuracy mean/9 | Fluency mean |",
                      "|---|---|---|---|---|---|"]
            for val, s in block.items():
                lines.append(f"| {val} | {s['n']} | {_fmt_ci(s['semantic_preservation']['rate'])} | "
                             f"{_fmt_ci(s['all9_correct']['rate'])} | "
                             f"{s['field_accuracy_mean'] if s['field_accuracy_mean'] is not None else '---'} | "
                             f"{s['fluency_mean'] if s['fluency_mean'] is not None else '---'} |")
            lines.append("")
    if res["warnings"]:
        lines += ["## Warnings", ""] + [f"- {w}" for w in res["warnings"]] + [""]
    return "\n".join(lines)


def main() -> int:
    default_dir = Path(__file__).resolve().parents[2] / "paper" / "results" / "open_domain"
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", default=str(default_dir / "human_verification_50.csv"))
    ap.add_argument("--key", default=None,
                    help="blinding key (default: human_verification_50_key.csv next to --sheet)")
    ap.add_argument("--annotations", nargs="*", default=None,
                    help="filled annotation CSV(s) (default: --sheet itself)")
    ap.add_argument("--out", default=None, help="output prefix for .json and .md")
    args = ap.parse_args()
    sheet = Path(args.sheet)
    key = Path(args.key) if args.key else sheet.parent / "human_verification_50_key.csv"
    ann_paths = [Path(p) for p in args.annotations] if args.annotations else [sheet]
    res = score(ann_paths, key)
    md = render_md(res)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n",
                                            encoding="utf-8")
        out.with_suffix(".md").write_text(md, encoding="utf-8")
        print("wrote", out.with_suffix(".json"), "and", out.with_suffix(".md"))
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
