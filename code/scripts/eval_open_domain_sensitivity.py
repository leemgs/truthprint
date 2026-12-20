#!/usr/bin/env python3
"""Deterministic sensitivity analyses on the committed open-domain benchmark.

Re-scores the cached extractions of ``paper/results/open_domain`` (no API,
no network) to answer follow-up questions a reviewer put to the open-domain
result:

1. **Open-domain contract ablation (leave-one-field-out).**  Price each field
   of the open-domain contracts the way the closed-domain ablation prices
   core6: contract-collision floor ``f`` and ``H2`` on the gold specs, clean /
   paraphrase / pooled-translation sentence TPR, translated document
   attribution, measured id-free false matches, and tamper rejection on the
   edits that fall inside the contract.
2. **Error decomposition (abstention vs misread).**  For the main extractor,
   split every field error into an abstention (extracted as null) or a
   misread (a wrong non-null value), per condition and per field.
3. **Subset representativeness and extractor agreement.**  The two slower
   cross-check extractors scored only a 6-sentence subset (24 texts each).
   Restrict the main extractor to the same subset and compare; measure
   field-level agreement among the three extractors on the shared texts; and
   state the Wilson interval width at n = 6 so the subset's power is explicit.

Usage:
    python3 scripts/eval_open_domain_sensitivity.py ../paper/results/open_domain \
        --out ../paper/results/open_domain_sensitivity
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from truthprint.open_domain import (  # noqa: E402
    FIELDS, canonical_open_invariants, contract_collision_floor,
)
from truthprint.provenance import contract_digest  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402
import hashlib  # noqa: E402
import hmac  # noqa: E402

_SK = importlib.util.spec_from_file_location(
    "eval_open_domain", str(Path(__file__).resolve().parent / "eval_open_domain.py"))
EO = importlib.util.module_from_spec(_SK)
_SK.loader.exec_module(EO)

CONTRACTS = EO.CONTRACTS_EXT
KEY, NONCE, TAG_BITS = EO.KEY, EO.NONCE, EO.TAG_BITS
TRANS = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
CONDS_TEXT = ["clean", "para"] + TRANS


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _tag(fields, inv, sid):
    d = contract_digest(inv, fields)
    full = hmac.new(KEY, d + NONCE + str(sid).encode("utf-8"), hashlib.sha256).digest()
    return full[:(TAG_BITS + 7) // 8]


def _auth(fields, inv, sid, gold_tag=None):
    if gold_tag is None:
        raise ValueError("gold_tag required")
    return hmac.compare_digest(_tag(fields, inv, sid), gold_tag)


def evaluate(work: Path) -> dict:
    docs = sorted(_jsonl(work / "01_documents.jsonl"), key=lambda x: x["sent_id"])
    sid_list = [r["sent_id"] for r in docs]
    sid_to_doc = {r["sent_id"]: r["doc_id"] for r in docs}
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}
    edits = {r["sent_id"]: r for r in _jsonl(work / "04_edits.jsonl")}
    gold_edit = {sid: canonical_open_invariants(e["gold_edited"]) for sid, e in edits.items()}
    pred = {}
    for r in _jsonl(work / "05_extractions.jsonl"):
        pred[(r["extractor"], r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    gold_records = [gold[s] for s in sid_list]

    def auth(fields, inv, sid):
        return _auth(fields, inv, sid, _tag(fields, gold[sid], sid))

    # ---- contract variants ----
    variants = {}
    for base, fields in CONTRACTS.items():
        variants[base] = list(fields)
    for base in ("cat4", "cat6", "core6", "full9"):
        for f in CONTRACTS[base]:
            fields = [x for x in CONTRACTS[base] if x != f]
            if fields:
                variants[f"{base}-{f}"] = fields

    ablation = {}
    for name, fields in variants.items():
        ent = contract_collision_floor(gold_records, fields)
        row = {"fields": fields, "n_fields": len(fields),
               "collision_floor": ent["collision_floor"], "H2_bits": ent["collision_entropy_bits"]}
        per_cond = {}
        for cond in CONDS_TEXT + ["edit"]:
            h = n = 0
            doc_flags = defaultdict(list)
            for sid in sid_list:
                p = pred.get(("X1", cond, sid))
                if p is None:
                    continue
                ok = auth(fields, p, sid)
                h += int(ok); n += 1
                if cond != "edit":
                    doc_flags[sid_to_doc[sid]].append(ok)
            row[cond] = wilson_ci(h, n)
            row[cond + "_n"] = n
            if cond in TRANS:
                row[cond + "_doc"] = wilson_ci(sum(EO.document_attribution(v, 0.5) for v in doc_flags.values()),
                                               len(doc_flags))
        h = n = 0
        docs_ok = 0
        for cond in TRANS:
            for sid in sid_list:
                p = pred.get(("X1", cond, sid))
                if p is None:
                    continue
                h += int(auth(fields, p, sid)); n += 1
            docs_ok += row[cond + "_doc"][0]
        row["translated"] = wilson_ci(h, n)
        row["translated_doc"] = round(docs_ok / len(TRANS), 6)
        # measured id-free false matches (all non-edit conditions, all sentence pairs)
        fp_h = fp_n = 0
        for cond in CONDS_TEXT:
            for sid in sid_list:
                p = pred.get(("X1", cond, sid))
                if p is None:
                    continue
                for other in sid_list:
                    if other == sid:
                        continue
                    fp_n += 1
                    fp_h += int(auth(fields, p, other))
        row["id_free_fp"] = {"count": fp_h, "n": fp_n, "rate": wilson_ci(fp_h, fp_n)}
        # tamper: edits inside the contract
        in_h = in_n = rd = 0
        for sid in sid_list:
            p = pred.get(("X1", "edit", sid)); e = edits.get(sid)
            if p is None or e is None:
                continue
            if e["field"] in fields:
                in_n += 1
                in_h += int(auth(fields, p, sid))
                rd += int(all(p.get(f) == gold_edit[sid].get(f) for f in fields))
        row["edit_in_contract"] = {"n": in_n,
                                   "false_accept": wilson_ci(in_h, in_n) if in_n else [0.0, 0.0, 0.0],
                                   "tamper_rejection": wilson_ci(in_n - in_h, in_n) if in_n else [0.0, 0.0, 0.0],
                                   "reads_edit": wilson_ci(rd, in_n) if in_n else [0.0, 0.0, 0.0]}
        ablation[name] = row

    # ---- error decomposition (abstention vs misread), X1 ----
    groups = {"clean": ["clean"], "para": ["para"], "translated": TRANS, "edit": ["edit"]}
    tax = {}
    for gname, conds in groups.items():
        per_field = {}
        for f in FIELDS:
            c = Counter()
            for cond in conds:
                for sid in sid_list:
                    p = pred.get(("X1", cond, sid))
                    if p is None:
                        continue
                    if p.get(f) == gold[sid].get(f):
                        c["correct"] += 1
                    elif p.get(f) is None:
                        c["abstain"] += 1
                    else:
                        c["misread"] += 1
            per_field[f] = dict(c)
        tax[gname] = per_field
    # sentence-level: core6 failure due to abstention only vs any misread
    sent_tax = {}
    core6 = CONTRACTS["core6"]
    for gname, conds in groups.items():
        c = Counter()
        for cond in conds:
            for sid in sid_list:
                p = pred.get(("X1", cond, sid))
                if p is None:
                    continue
                wrong = [f for f in core6 if p.get(f) != gold[sid].get(f)]
                if not wrong:
                    c["correct"] += 1
                elif all(p.get(f) is None for f in wrong):
                    c["abstention_only"] += 1
                else:
                    c["any_misread"] += 1
        sent_tax[gname] = dict(c)

    # ---- subset representativeness + extractor agreement ----
    subset = sorted(set(EO._SUBSET_IDS))
    sub_conds = ["clean", "para", "t1_ko", "edit"]
    subset_rows = {}
    for cname in ("cat4", "core6", "full9"):
        fields = CONTRACTS[cname]
        row = {}
        for scope, sids in (("full120", sid_list), ("subset6", subset)):
            for cond in sub_conds:
                h = n = 0
                for sid in sids:
                    p = pred.get(("X1", cond, sid))
                    if p is None:
                        continue
                    n += 1
                    h += int(auth(fields, p, sid))
                row[f"{scope}:{cond}"] = {"rate": wilson_ci(h, n), "n": n}
        subset_rows[cname] = row
    # extractor agreement on the shared 24 texts
    shared = [(ext, cond, sid) for ext in ("X1", "X2", "X3") for cond in sub_conds for sid in subset]
    agreement = {}
    for a, b in (("X1", "X2"), ("X1", "X3"), ("X2", "X3")):
        per_field = {}
        for f in FIELDS:
            n = h = 0
            for cond in sub_conds:
                for sid in subset:
                    pa = pred.get((a, cond, sid)); pb = pred.get((b, cond, sid))
                    if pa is None or pb is None:
                        continue
                    n += 1
                    h += int(pa.get(f) == pb.get(f))
            per_field[f] = {"agree": h, "n": n, "rate": h / n if n else None}
        # core6 sentence-verdict agreement (both authenticate the gold tag or neither)
        v_h = v_n = 0
        for cond in sub_conds:
            for sid in subset:
                pa = pred.get((a, cond, sid)); pb = pred.get((b, cond, sid))
                if pa is None or pb is None:
                    continue
                va = auth(CONTRACTS["core6"], pa, sid); vb = auth(CONTRACTS["core6"], pb, sid)
                v_n += 1
                v_h += int(va == vb)
        agreement[f"{a}-{b}"] = {"per_field": per_field,
                                 "core6_verdict_agreement": {"agree": v_h, "n": v_n,
                                                             "rate": v_h / v_n if v_n else None}}
    # Wilson width illustration at n=6 (a 5/6 subset rate)
    width_note = {"n6_rate_5_6_ci": wilson_ci(5, 6), "n120_rate_100_120_ci": wilson_ci(100, 120)}
    return {"ablation": ablation, "field_error_taxonomy": tax, "sentence_error_taxonomy": sent_tax,
            "subset": subset_rows, "subset_ids": subset, "extractor_agreement": agreement,
            "subset_power": width_note, "n_shared_texts": len(shared) // 3}


def _f3(x):
    return f"{x[0]:.3f}"


def render(r: dict) -> str:
    L = ["# Open-domain sensitivity analyses (deterministic re-score of committed extractions)", "",
         "No API call, no network: every number recomputes from `paper/results/open_domain/05_extractions.jsonl` "
         "and the gold specs by `scripts/eval_open_domain_sensitivity.py`.", "",
         "## Leave-one-field-out contract ablation (main extractor X1)", "",
         "| Variant | Fields | f | H2 (bits) | Clean | Para | Translated | Trans. doc attr. | id-free FP | Edit in-contract rej. |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    order = ["cat4", "cat4-polarity", "cat4-quantity", "cat4-time_dir", "cat4-attribution",
             "cat6", "cat6-modality", "cat6-causation", "core6", "core6-polarity", "core6-quantity",
             "core6-time_dir", "core6-attribution", "core6-predicate", "core6-agent",
             "full9", "full9-agent", "full9-patient", "full9-predicate", "full9-modality",
             "full9-causation", "full9-attribution", "full9-time_dir", "full9-quantity", "full9-polarity"]
    for name in order:
        if name not in r["ablation"]:
            continue
        a = r["ablation"][name]
        e = a["edit_in_contract"]
        L.append(f"| {name} | {len(a['fields'])} | {a['collision_floor']:.2e} | {a['H2_bits']:.2f} | "
                 f"{_f3(a['clean'])} | {_f3(a['para'])} | {_f3(a['translated'])} | {a['translated_doc']:.3f} | "
                 f"{a['id_free_fp']['count']}/{a['id_free_fp']['n']} | "
                 f"{_f3(e['tamper_rejection'])} (n={e['n']}) |")
    L += ["", "## Field error decomposition, X1 (correct / abstain / misread)", ""]
    for g, pf in r["field_error_taxonomy"].items():
        L.append(f"**{g}**")
        L.append("")
        L.append("| Field | correct | abstain | misread |")
        L.append("|---|---|---|---|")
        for f in FIELDS:
            c = pf[f]
            L.append(f"| {f} | {c.get('correct', 0)} | {c.get('abstain', 0)} | {c.get('misread', 0)} |")
        L.append("")
    L += ["Core6 sentence failures, X1:", ""]
    for g, c in r["sentence_error_taxonomy"].items():
        L.append(f"- {g}: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    L += ["", "## Six-sentence subset vs full 120 (main extractor)", ""]
    L.append("| Contract | Scope | Clean | Para | KO | Edit |")
    L.append("|---|---|---|---|---|---|")
    for cname, rows in r["subset"].items():
        for scope in ("full120", "subset6"):
            L.append(f"| {cname} | {scope} | " + " | ".join(
                f"{_f3(rows[f'{scope}:{c}']['rate'])} (n={rows[f'{scope}:{c}']['n']})"
                for c in ("clean", "para", "t1_ko", "edit")) + " |")
    L += ["", "## Extractor agreement on the shared 24 texts", ""]
    L.append("| Pair | Field agreement (mean over 9 fields) | core6 sentence-verdict agreement |")
    L.append("|---|---|---|")
    for pair, d in r["extractor_agreement"].items():
        rates = [v["rate"] for v in d["per_field"].values() if v["rate"] is not None]
        cv = d["core6_verdict_agreement"]
        L.append(f"| {pair} | {sum(rates) / len(rates):.3f} | {cv['rate']:.3f} ({cv['agree']}/{cv['n']}) |")
    p = r["subset_power"]
    L += ["", f"Subset power illustration: 5/6 has Wilson 95% CI [{p['n6_rate_5_6_ci'][1]:.3f}, "
              f"{p['n6_rate_5_6_ci'][2]:.3f}] vs 100/120 [{p['n120_rate_100_120_ci'][1]:.3f}, "
              f"{p['n120_rate_100_120_ci'][2]:.3f}]."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", help="open-domain work dir (paper/results/open_domain)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    res = evaluate(Path(args.work))
    md = render(res)
    if args.out:
        Path(args.out + ".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        Path(args.out + ".md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
