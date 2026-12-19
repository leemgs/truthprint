#!/usr/bin/env python3
"""Derived analysis: typed predicate vs. metric proximity, the contract frontier,
and the open-domain failure dissection (no model run, no network).

The paper contrasts a *metric* acceptance rule (an embedding ball) with a
*typed predicate* contract (an invariant-equivalence class).  This script
derives, from committed result files only, the measurements that back the
contrast and the trade-off it implies:

1. **The (benign survival, tamper rejection) plane.**  From
   ``semantic_baselines_nllb800.json`` (static encoder) and
   ``semantic_baselines_nllb800_paraphrase_encoder.json`` (paraphrase-tuned
   encoder): each method's mean translation TPR at the matched 1% FPR and its
   single-field tamper-rejection rate.  A paraphrase-tuned SimHash reaches the
   typed contract's translation survival while rejecting 0.005 of edits; the
   exact hash rejects every edit and survives no translation; only the typed
   contract occupies both corners.

2. **Confidence-interval widths.**  Wilson 95% CI widths for the matched-FPR
   table (every method and condition) and for the open-domain contract-width
   table (clean, paraphrase, pooled and per-language translation).

3. **Open-domain failure dissection.**  From ``open_domain/01_documents.jsonl``
   and ``open_domain/05_extractions.jsonl`` (extractor X1), every mismatch is
   attributed to a closed categorical or an open lexeme, under exactly the
   paper's contract definitions (core6, cat4, full9).  On clean English the
   extractor reads agent and predicate exactly (120/120) and every core6 miss
   is writer-side realization drift in a closed categorical; on the 92
   clean-realized sentences, translation failures are open lexemes while cat4
   holds, and paraphrase breaks open lexemes in every one of its failures.
   Predicate edits, which the closed template cannot generate, are scored too.

4. **The specificity--tamper--recall contract frontier.**  From
   ``contract_ablation.json``: specificity bits bought (collision-entropy gain)
   against robustness bits spent (``-log2`` sentence-rate loss, the currency of
   Corollary 1) for every leave-one-out and add-one field, plus the document
   attribution range each contract preserves.

Inputs: ``semantic_baselines_nllb800.json``,
``semantic_baselines_nllb800_paraphrase_encoder.json``, ``open_domain.json``,
``contract_ablation.json``, ``open_domain/01_documents.jsonl``,
``open_domain/05_extractions.jsonl``.  Nothing is re-measured.

Usage:
    python3 scripts/eval_frontier_analysis.py
"""
from __future__ import annotations

import argparse
import collections
import json
from math import floor, log10, log2
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from truthprint.open_domain import canonical_open_invariants  # noqa: E402

DIGITS = 9
CONDS = ("rt", "ko", "hi", "zh", "ar", "de")
LANGS = ("t1_ko", "t1_zh", "t1_de", "t1_ar")
METHODS = ("meaning-digest", "SemStamp", "SimHash-hash", "MinHash-hash", "exact-hash")
OPEN_LEXEMES = ("agent", "patient", "predicate")
CATEGORICALS = ("polarity", "quantity", "time_dir", "modality", "attribution", "causation")
CORE6 = ("polarity", "quantity", "time_dir", "attribution", "predicate", "agent")
CAT4 = ("polarity", "quantity", "time_dir", "attribution")
FIELDS = ("agent", "patient", "predicate", "polarity", "quantity", "time_dir",
          "modality", "attribution", "causation")
ADD_ONE = ("modality", "patient", "causation")


def q(value: float) -> float:
    """Round to DIGITS significant digits (stable across Python builds)."""
    if value == 0.0 or value != value:  # zero or nan
        return value
    return round(value, DIGITS - 1 - int(floor(log10(abs(value)))))


def _ok(pred: dict, gold: dict, fields) -> bool:
    return all(pred.get(f) == gold.get(f) for f in fields)


def _lexeme_overlap(gold_value, pred_value) -> str:
    """Token-level relation between two canonical open-lexeme values."""
    a = set(str(gold_value or "").split())
    b = set(str(pred_value or "").split())
    return "overlap" if (a & b) else "disjoint"


# --------------------------------------------------------------------------- #
# 1. The (benign survival, tamper rejection) plane
# --------------------------------------------------------------------------- #
def pareto_plane(static: dict, para: dict) -> dict:
    out = {}
    for key, sem in (("static_encoder", static), ("paraphrase_tuned_encoder", para)):
        points = {}
        for m in METHODS:
            vals = [sem["conditions"][c][m]["tpr_at_fpr"] for c in CONDS]
            tr = sem["tamper_rejection"].get(m)
            points[m] = {
                "translation_mean_tpr_at_1pct_fpr": q(sum(vals) / len(vals)),
                "translation_min_tpr": q(min(vals)),
                "translation_max_tpr": q(max(vals)),
                "tamper_rejection": None if tr is None else q(tr[0]),
                "tamper_rejection_ci": None if tr is None else [q(tr[1]), q(tr[2])],
            }
        out[key] = {
            "model": sem["config"]["model"],
            "tamper_n": sem["tamper_n"],
            "points": points,
        }
    return out


# --------------------------------------------------------------------------- #
# 2. Confidence-interval widths
# --------------------------------------------------------------------------- #
def ci_widths(static: dict, open_domain: dict) -> dict:
    matched = {}
    for c in CONDS:
        for m in METHODS:
            blk = static["conditions"][c][m]
            matched.setdefault(m, {})[c] = {
                "rate": q(blk["tpr_at_fpr"]),
                "ci": [q(blk["ci"][0]), q(blk["ci"][1])],
                "width": q(blk["ci"][1] - blk["ci"][0]),
            }
    opened = {}
    for cname, blk in open_domain["contract_width"].items():
        row = {}
        for cond in ("clean", "para") + LANGS + ("translated",):
            if cond not in blk:
                continue
            v = blk[cond]
            row[cond] = {
                "rate": q(v[0]),
                "ci": [q(v[1]), q(v[2])],
                "width": q(v[2] - v[1]),
                "n": blk.get(cond + "_n"),
            }
        opened[cname] = row
    return {"matched_fpr": matched, "open_domain": opened}


# --------------------------------------------------------------------------- #
# 3. Open-domain failure dissection
# --------------------------------------------------------------------------- #
def _conditions(clean_ok, pred, gold, cond):
    fails = [s for s in clean_ok if not _ok(pred[("X1", cond, s)], gold[s], CORE6)]
    kinds = collections.Counter()
    field_mismatch = collections.Counter()
    fail_field_mismatch = collections.Counter()
    mismatch_direction = collections.Counter()
    overlap = collections.defaultdict(collections.Counter)
    for s in clean_ok:
        p, g = pred[("X1", cond, s)], gold[s]
        m = [f for f in FIELDS if p.get(f) != g.get(f)]
        for f in m:
            field_mismatch[f] += 1
            if f in OPEN_LEXEMES:
                overlap[f][_lexeme_overlap(g.get(f), p.get(f))] += 1
        if s in fails:
            for f in m:
                fail_field_mismatch[f] += 1
                mismatch_direction[f"{f}:{g.get(f)}->{p.get(f)}"] += 1
            has_open = any(f in OPEN_LEXEMES for f in m)
            has_cat = any(f in CATEGORICALS for f in m)
            kind = "open_only" if (has_open and not has_cat) else (
                "closed_only" if (has_cat and not has_open) else "both")
            kinds[kind] += 1
    return {
        "n": len(clean_ok),
        "core6_pass": len(clean_ok) - len(fails),
        "core6_fails": len(fails),
        "cat4_pass": sum(1 for s in clean_ok if _ok(pred[("X1", cond, s)], gold[s], CAT4)),
        "fail_kind": {k: kinds.get(k, 0) for k in ("open_only", "both", "closed_only")},
        "field_mismatches_all92": {f: field_mismatch.get(f, 0) for f in FIELDS},
        "field_mismatches_in_fails": {f: fail_field_mismatch.get(f, 0) for f in FIELDS},
        "open_lexeme_relations_in_fails": {f: {k: overlap[f].get(k, 0) for k in ("overlap", "disjoint")}
                                           for f in OPEN_LEXEMES},
        "fail_direction_top": dict(mismatch_direction.most_common(12)),
    }


def open_domain_dissection(docs: list[dict], extractions: list[dict]) -> dict:
    gold = {d["sent_id"]: canonical_open_invariants(d["gold"]) for d in docs}
    pred = {(e["extractor"], e["condition"], e["sent_id"]):
            canonical_open_invariants(e.get("pred") or {}) for e in extractions}
    sids = sorted(gold)

    clean_mismatch = collections.Counter()
    clean_direction = collections.defaultdict(collections.Counter)
    core6_fail_fields = collections.Counter()
    core6_fail_sids = []
    for s in sids:
        p, g = pred[("X1", "clean", s)], gold[s]
        m = [f for f in FIELDS if p.get(f) != g.get(f)]
        for f in m:
            clean_mismatch[f] += 1
            clean_direction[f][f"{g.get(f)}->{p.get(f)}"] += 1
        if not _ok(p, g, CORE6):
            core6_fail_sids.append(s)
            for f in CORE6:
                if p.get(f) != g.get(f):
                    core6_fail_fields[f] += 1

    clean_ok = [s for s in sids if _ok(pred[("X1", "clean", s)], gold[s], CORE6)]
    by_cond = {cond: _conditions(clean_ok, pred, gold, cond)
               for cond in ("para",) + LANGS}

    cat4_fail_fields = collections.Counter()
    cat4_fail = 0
    for s in sids:
        p, g = pred[("X1", "clean", s)], gold[s]
        if not _ok(p, g, CAT4):
            cat4_fail += 1
            for f in CAT4:
                if p.get(f) != g.get(f):
                    cat4_fail_fields[f] += 1

    return {
        "extractor": "X1",
        "clean": {
            "n": len(sids),
            "core6_pass": len(clean_ok),
            "cat4_pass": len(sids) - cat4_fail,
            "all9_pass": sum(1 for s in sids if _ok(pred[("X1", "clean", s)], gold[s], FIELDS)),
            "sentences_with_any_mismatch": sum(1 for s in sids
                                               if not _ok(pred[("X1", "clean", s)], gold[s], FIELDS)),
            "field_mismatches": {f: clean_mismatch.get(f, 0) for f in FIELDS},
            "core6_fail_sentences": len(core6_fail_sids),
            "core6_fail_fields": {f: core6_fail_fields.get(f, 0) for f in CORE6},
            "mismatch_directions": {f: dict(clean_direction[f].most_common())
                                    for f in FIELDS if clean_direction.get(f)},
            "agent_exact": len(sids) - clean_mismatch.get("agent", 0),
            "predicate_exact": len(sids) - clean_mismatch.get("predicate", 0),
        },
        "clean_realized_by_condition": by_cond,
    }


# --------------------------------------------------------------------------- #
# 4. The contract frontier (specificity -- tamper -- recall)
# --------------------------------------------------------------------------- #
def contract_frontier(ablation: dict) -> dict:
    contracts = ablation["contracts"]
    base = contracts["core6"]
    h2_core = base["collision_entropy_bits"]
    tpr_core = base["mean_sentence_tpr"]
    loss_core = -log2(tpr_core)

    rows = {}
    for name, blk in contracts.items():
        h2 = blk["collision_entropy_bits"]
        tpr = blk["mean_sentence_tpr"]
        loss = -log2(tpr)
        rows[name] = {
            "fields": blk["n_fields"],
            "collision_entropy_bits": q(h2),
            "collision_floor": q(blk["collision_prob"]),
            "mean_sentence_tpr": q(tpr),
            "doc_attribution_min": q(blk["min_document_attribution"]),
            "doc_attribution_max": q(blk["max_document_attribution"]),
            "specificity_bits_vs_core6": q(h2 - h2_core),
            "loss_bits_vs_core6": q(loss - loss_core),
            "mean_loss_bits": q(loss),
        }

    leave_one_out = {}
    for field in base["fields"]:
        key = f"core6_minus_{field}"
        if key not in contracts:
            continue
        blk = contracts[key]
        bits = h2_core - blk["collision_entropy_bits"]
        loss = log2(blk["mean_sentence_tpr"] / tpr_core)
        leave_one_out[field] = {
            "bits_bought": q(bits),
            "tpr_without_field": q(blk["mean_sentence_tpr"]),
            "loss_bits_spent": q(loss),
            "bits_per_loss_bit": q(bits / loss) if loss > 0 else None,
        }

    add_one = {}
    for field in ADD_ONE:
        key = f"core6_plus_{field}"
        if key not in contracts:
            continue
        blk = contracts[key]
        bits = blk["collision_entropy_bits"] - h2_core
        loss = log2(tpr_core / blk["mean_sentence_tpr"])
        add_one[field] = {
            "bits_bought": q(bits),
            "tpr_with_field": q(blk["mean_sentence_tpr"]),
            "loss_bits_spent": q(loss),
            "bits_per_loss_bit": q(bits / loss) if loss > 0 else None,
        }

    full9 = contracts["full9"]
    full9_bits = full9["collision_entropy_bits"] - h2_core
    full9_loss = log2(tpr_core / full9["mean_sentence_tpr"])

    return {
        "contracts": rows,
        "leave_one_out": leave_one_out,
        "add_one": add_one,
        "full9_over_core6": {
            "bits_bought": q(full9_bits),
            "loss_bits_spent": q(full9_loss),
            "bits_per_loss_bit": q(full9_bits / full9_loss),
        },
    }


def open_domain_edits(open_domain: dict) -> dict:
    out = {}
    for cname in ("core6", "full9"):
        blk = open_domain["edit"]["X1"][cname]["per_field"]
        out[cname] = {
            f: {
                "in_contract": v["in_contract"],
                "n": v["n"],
                "false_accept": q(v["false_accept"][0]),
                "reads_edit": q(v["reads_edit"][0]),
            }
            for f, v in blk.items()
        }
    return out


def analyse(static: dict, para: dict, open_domain: dict, ablation: dict,
            docs: list[dict], extractions: list[dict]) -> dict:
    return {
        "pareto_plane": pareto_plane(static, para),
        "ci_widths": ci_widths(static, open_domain),
        "open_domain_dissection": open_domain_dissection(docs, extractions),
        "contract_frontier": contract_frontier(ablation),
        "open_domain_edits": open_domain_edits(open_domain),
    }


# --------------------------------------------------------------------------- #
# Markdown rendering
# --------------------------------------------------------------------------- #
def render(result: dict) -> str:
    lines = [
        "# Typed predicate vs. metric proximity, the contract frontier, and the open-domain dissection",
        "",
        "Derived from committed result files; no model run. "
        "`scripts/eval_frontier_analysis.py` regenerates this file and `frontier_analysis.json`.",
        "",
        "## 1. The (benign survival, tamper rejection) plane",
        "",
        "Mean translation TPR at the matched 1% FPR over the six conditions (rt, ko, hi, zh, ar, de) "
        "and single-field tamper rejection (n=200). SemStamp has no tamper row in the committed run.",
        "",
        "| Encoder | Method | mean TPR@1%FPR | min | max | tamper rejection |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for enc_key, enc_label in (("static_encoder", "static"), ("paraphrase_tuned_encoder", "paraphrase-tuned")):
        blk = result["pareto_plane"][enc_key]
        for m, row in blk["points"].items():
            tr = "---" if row["tamper_rejection"] is None else f"{row['tamper_rejection']:.3f}"
            lines.append(
                f"| {enc_label} | `{m}` | {row['translation_mean_tpr_at_1pct_fpr']:.3f} | "
                f"{row['translation_min_tpr']:.3f} | {row['translation_max_tpr']:.3f} | {tr} |")
    lines += [
        "",
        "## 2. Wilson 95% CI widths",
        "",
        "Open-domain contract width (pooled translation n=480; clean/para n=120):",
        "",
        "| Contract | clean | para | translated | translated CI | width |",
        "|---|---:|---:|---:|---|---:|",
    ]
    for cname, row in result["ci_widths"]["open_domain"].items():
        tr = row["translated"]
        lines.append(
            f"| `{cname}` | {row['clean']['rate']:.3f} (w {row['clean']['width']:.3f}) | "
            f"{row['para']['rate']:.3f} (w {row['para']['width']:.3f}) | "
            f"{tr['rate']:.3f} | [{tr['ci'][0]:.3f},{tr['ci'][1]:.3f}] | {tr['width']:.3f} |")
    lines += ["", "Matched-FPR meaning-digest CI width per condition: "
              + ", ".join(f"{c} {result['ci_widths']['matched_fpr']['meaning-digest'][c]['width']:.4f}"
                          for c in CONDS) + "."]

    d = result["open_domain_dissection"]
    clean = d["clean"]
    lines += [
        "",
        "## 3. Open-domain failure dissection (extractor X1)",
        "",
        f"Clean English (n={clean['n']}): core6 pass {clean['core6_pass']}, cat4 pass {clean['cat4_pass']}, "
        f"all-9 exact {clean['all9_pass']}; sentences with any mismatch {clean['sentences_with_any_mismatch']}; "
        f"core6 misses {clean['core6_fail_sentences']}.",
        "",
        "Field mismatches on clean English: "
        + ", ".join(f"{f} {clean['field_mismatches'][f]}" for f in FIELDS) + ".",
        "",
        f"Agent exact {clean['agent_exact']}/{clean['n']}; predicate exact {clean['predicate_exact']}/{clean['n']}.",
        "",
        "Core6-failure decomposition (clean): "
        + ", ".join(f"{f} {clean['core6_fail_fields'][f]}" for f in CORE6 if clean['core6_fail_fields'][f]) + ".",
        "",
        "Mismatch directions on clean English:",
        "",
    ]
    for f, dirs in clean["mismatch_directions"].items():
        lines.append(f"- {f}: " + ", ".join(f"{k} x{v}" for k, v in dirs.items()))

    lines += [
        "",
        "Among the 92 clean-realized sentences (lexeme columns: sentences failing on that field):",
        "",
        "| Condition | core6 pass | cat4 pass | fails | open only | both | closed only | agent | patient | predicate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cond, row in d["clean_realized_by_condition"].items():
        fm = row["field_mismatches_in_fails"]
        lines.append(
            f"| {cond} | {row['core6_pass']} | {row['cat4_pass']} | {row['core6_fails']} | "
            f"{row['fail_kind']['open_only']} | {row['fail_kind']['both']} | {row['fail_kind']['closed_only']} | "
            f"{fm['agent']} | {fm['patient']} | {fm['predicate']} |")

    ed = result["open_domain_edits"]
    lines += [
        "",
        "Open-domain free single-field edits (predicate is editable here, unlike the template):",
        "",
        "| Edited field | core6 false accept (n) | core6 reads | full9 false accept (n) | full9 reads |",
        "|---|---:|---:|---:|---:|",
    ]
    for f, row in ed["core6"].items():
        r9 = ed["full9"][f]
        lines.append(
            f"| {f} | {row['false_accept']:.3f} ({row['n']}) | {row['reads_edit']:.3f} | "
            f"{r9['false_accept']:.3f} ({r9['n']}) | {r9['reads_edit']:.3f} |")

    cf = result["contract_frontier"]
    lines += [
        "",
        "## 4. The contract frontier (closed domain, 800 facts)",
        "",
        "Specificity bits bought against robustness bits spent (`-log2` sentence-rate loss, "
        "Corollary 1's currency).",
        "",
        "| Contract | fields | H2 | floor | mean TPR | doc attr. | dBits | dLoss |",
        "|---|---:|---:|---:|---:|---|---:|---:|",
    ]
    for name, row in cf["contracts"].items():
        lines.append(
            f"| `{name}` | {row['fields']} | {row['collision_entropy_bits']:.3f} | "
            f"{row['collision_floor']:.3e} | {row['mean_sentence_tpr']:.3f} | "
            f"{row['doc_attribution_min']:.2f}-{row['doc_attribution_max']:.2f} | "
            f"{row['specificity_bits_vs_core6']:+.3f} | {row['loss_bits_vs_core6']:+.3f} |")
    lines += [
        "",
        "Leave-one-out exchange rate (what each core6 field buys for what it costs):",
        "",
        "| Field | bits bought | TPR without | loss bits spent | bits per loss bit |",
        "|---|---:|---:|---:|---:|",
    ]
    for f, row in cf["leave_one_out"].items():
        ratio = "---" if row["bits_per_loss_bit"] is None else f"{row['bits_per_loss_bit']:.1f}"
        lines.append(f"| {f} | {row['bits_bought']:.3f} | {row['tpr_without_field']:.3f} | "
                     f"{row['loss_bits_spent']:.3f} | {ratio} |")
    lines += [
        "",
        "Add-one exchange rate:",
        "",
        "| Field | bits bought | TPR with | loss bits spent | bits per loss bit |",
        "|---|---:|---:|---:|---:|",
    ]
    for f, row in cf["add_one"].items():
        lines.append(f"| {f} | {row['bits_bought']:.3f} | {row['tpr_with_field']:.3f} | "
                     f"{row['loss_bits_spent']:.3f} | {row['bits_per_loss_bit']:.1f} |")
    lines += [
        "",
        f"full9 over core6: {cf['full9_over_core6']['bits_bought']:.3f} bits bought for "
        f"{cf['full9_over_core6']['loss_bits_spent']:.3f} loss bits "
        f"({cf['full9_over_core6']['bits_per_loss_bit']:.1f} bits per loss bit).",
        "",
    ]
    return "\n".join(lines)


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    default = ROOT.parent / "paper" / "results"
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(default))
    ap.add_argument("--out", default=str(default / "frontier_analysis"))
    args = ap.parse_args()
    res = Path(args.results)
    static = json.loads((res / "semantic_baselines_nllb800.json").read_text(encoding="utf-8"))
    para = json.loads((res / "semantic_baselines_nllb800_paraphrase_encoder.json").read_text(encoding="utf-8"))
    open_domain = json.loads((res / "open_domain.json").read_text(encoding="utf-8"))
    ablation = json.loads((res / "contract_ablation.json").read_text(encoding="utf-8"))
    docs = _read_jsonl(res / "open_domain" / "01_documents.jsonl")
    extractions = _read_jsonl(res / "open_domain" / "05_extractions.jsonl")

    result = analyse(static, para, open_domain, ablation, docs, extractions)
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    out.with_suffix(".md").write_text(render(result), encoding="utf-8")
    print(f"[written] {out.with_suffix('.json')}")
    print(f"[written] {out.with_suffix('.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
