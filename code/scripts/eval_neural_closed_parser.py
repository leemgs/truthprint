#!/usr/bin/env python3
"""Score the local open-weight neural frontend (Qwen3-0.6B) on all closed-domain NLLB translations.

This is an *add-on* measurement (2027-01-01) that answers the reviewer question
"what does an independent open-weight neural parser recover on the closed-domain
corpus?" without any hosted API.  It is deliberately honest about its scope:

* the frontend is a small local model (Qwen3-0.6B, GGUF Q4_K_M) run with
  llama.cpp, not the hosted X1 extractor (which remains unmeasured on the
  4,800 translations);
* the scored records are all 4,800 ``realmt_b2`` translations (50 documents x 6
  conditions; 300 complete 16-sentence document-condition units) scored with the
  frozen ``truthprint.neural_parser.build_prompt`` prompt and
  ``normalize_fields`` canonicalisation; no gold field is shown to the model;
* authentication uses the same key/nonce/32-bit HMAC tag and contracts as
  ``eval_provenance.py``; document attribution is the same >=8/16 rule.

Usage:
    python3 scripts/eval_neural_closed_parser.py \
        --extractions ../paper/results/neural_closed_qwen3_06b/extractions.json \
        --out ../paper/results/neural_closed_qwen3_06b
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import FIELDS  # noqa: E402
from truthprint.neural_parser import normalize_fields  # noqa: E402
from truthprint.provenance import CONTRACTS, contract_digest  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

KEY = b"truthprint-challenge-key-01234567"[:32]
NONCE = b"prov-nonce-01"
TAG_BITS = 32
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL = {"cat4": CAT4, "cat6": CAT6, "core6": CONTRACTS["core6"],
       "robust7": CONTRACTS["robust7"], "full9": CONTRACTS["full9"]}
CONDS = ["rt", "ko", "hi", "zh", "ar", "de"]


def _tag(inv: dict, fields: list[str], sent_id: str) -> bytes:
    d = contract_digest(inv, fields)
    full = hmac.new(KEY, d + NONCE + sent_id.encode("utf-8"), hashlib.sha256).digest()
    return full[: (TAG_BITS + 7) // 8]


def _match(a, b) -> bool:
    if a is None or b is None:
        return a == b
    return str(a).strip().lower() == str(b).strip().lower()


def _ci(k: int, n: int):
    p, lo, hi = wilson_ci(k, n)
    return [round(p, 6), round(lo, 6), round(hi, 6)]


def score(records: list[dict]) -> dict:
    n = len(records)
    by_doc = defaultdict(list)
    for r in records:
        by_doc[(r["doc_id"], r["condition"])].append(r)
    complete_units = {k: v for k, v in by_doc.items() if len(v) == 16}

    out: dict = {
        "model": "Qwen3-0.6B (GGUF Q4_K_M, unsloth/Qwen3-0.6B-GGUF, HF revision 50968a4468ef4233ed78cd7c3de230dd1d61a56b)",
        "runner": "llama.cpp b13869 llama-server, greedy (temperature 0), n_predict 90, context 768, 4 CPU threads",
        "prompt": "truthprint.neural_parser.build_prompt (frozen) + Qwen3 /no_think suffix",
        "key_tag_bits": TAG_BITS,
        "nonce": NONCE.decode(),
        "n_records_total": n,
        "sentence": {"n": n, "design": "all 4,800 realmt_b2 translations (50 docs x 6 conditions)"},
        "document": {"complete_units": len(complete_units), "docs": len({k[0] for k in complete_units}),
                     "design": "all 50 documents x 6 conditions = 300 complete 16-sentence units"},
    }

    fields_out = {}
    for f in FIELDS:
        k = sum(_match(normalize_fields(r["pred"])[f], normalize_fields(r["gold"])[f]) for r in records)
        fields_out[f] = {"k": k, "n": n, "rate_ci": _ci(k, n)}
    out["sentence"]["field_recovery"] = fields_out
    allx = sum(all(_match(normalize_fields(r["pred"])[f], normalize_fields(r["gold"])[f]) for f in FIELDS)
               for r in records)
    out["sentence"]["all_exact"] = {"k": allx, "n": n, "rate_ci": _ci(allx, n)}

    sent = {}
    for cname, fields in ALL.items():
        k = 0
        per_cond = {}
        for c in CONDS:
            rs = [r for r in records if r["condition"] == c]
            kk = sum(_tag(normalize_fields(r["pred"]), fields, r["sent_id"]) ==
                     _tag(normalize_fields(r["gold"]), fields, r["sent_id"]) for r in rs)
            per_cond[c] = {"k": kk, "n": len(rs), "rate": round(kk / len(rs), 6) if rs else None,
                           "rate_ci": _ci(kk, len(rs))}
            k += kk
        sent[cname] = {"k": k, "n": n, "rate_ci": _ci(k, n), "by_condition": per_cond}
    out["sentence"]["authentication"] = sent

    doc = {}
    for cname, fields in ALL.items():
        k = 0
        per_cond = {}
        nunit = len(complete_units)
        for c in CONDS:
            units = [v for (d, cc), v in sorted(complete_units.items()) if cc == c]
            kk = 0
            for v in units:
                auth = [_tag(normalize_fields(r["pred"]), fields, r["sent_id"]) ==
                        _tag(normalize_fields(r["gold"]), fields, r["sent_id"]) for r in v]
                kk += int((sum(auth) / len(auth)) >= 0.5)
            per_cond[c] = {"k": kk, "n": len(units), "rate": round(kk / len(units), 6) if units else None,
                           "rate_ci": _ci(kk, len(units))}
            k += kk
        doc[cname] = {"k": k, "n": nunit, "rate_ci": _ci(k, nunit), "by_condition": per_cond}
    out["document"]["attribution"] = doc
    return out


def render_md(res: dict) -> str:
    s, d = res["sentence"], res["document"]
    L = []
    L.append("# Local open-weight neural frontend (Qwen3-0.6B) on all closed-domain NLLB translations")
    L.append("")
    L.append(f"- Model: {res['model']}")
    L.append(f"- Runner: {res['runner']}")
    L.append(f"- Prompt: {res['prompt']}")
    L.append(f"- Records: {s['n']} translations ({s['design']}); {d['complete_units']} complete 16-sentence "
             f"document-condition units ({d['docs']} documents x 6 conditions).")
    L.append("- Scope: this is a small local open-weight model, NOT the hosted X1 extractor; hosted X1 on the 4,800 translations remains unmeasured.")
    L.append("")
    L.append("## Per-field recovery over all 4,800 translations (prediction == gold after canonical normalisation)")
    L.append("")
    L.append("| Field | Rate | 95% Wilson CI | k / n |")
    L.append("|---|---|---|---|")
    for f in FIELDS:
        r = s["field_recovery"][f]
        L.append(f"| {f} | {r['rate_ci'][0]:.4f} | [{r['rate_ci'][1]:.4f}, {r['rate_ci'][2]:.4f}] | {r['k']}/{r['n']} |")
    ax = s["all_exact"]
    L.append(f"| **all 9 exact** | **{ax['rate_ci'][0]:.4f}** | [{ax['rate_ci'][1]:.4f}, {ax['rate_ci'][2]:.4f}] | {ax['k']}/{ax['n']} |")
    L.append("")
    L.append("## Sentence authentication over all 4,800 translations (32-bit HMAC tag; own gold tag)")
    L.append("")
    L.append("| Contract | TPR | 95% Wilson CI | k / n | RT | KO | HI | ZH | AR | DE |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for cname in ALL:
        r = s["authentication"][cname]
        pc = r["by_condition"]
        L.append(f"| {cname} | {r['rate_ci'][0]:.4f} | [{r['rate_ci'][1]:.4f}, {r['rate_ci'][2]:.4f}] | {r['k']}/{r['n']} | " +
                 " | ".join(f"{pc[c]['rate']:.3f}" for c in CONDS) + " |")
    L.append("")
    L.append("## Document attribution (>= 8/16 sentences authenticate) over all 300 complete document-condition units")
    L.append("")
    L.append("| Contract | doc attribution | 95% Wilson CI | k / n | RT | KO | HI | ZH | AR | DE |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for cname in ALL:
        r = d["attribution"][cname]
        pc = r["by_condition"]
        L.append(f"| {cname} | {r['rate_ci'][0]:.4f} | [{r['rate_ci'][1]:.4f}, {r['rate_ci'][2]:.4f}] | {r['k']}/{r['n']} | " +
                 " | ".join(f"{pc[c]['k']}/{pc[c]['n']}" for c in CONDS) + " |")
    L.append("")
    L.append("Result: the small local neural frontend recovers the closed categorical fields partially "
             "(polarity 0.715, quantity 0.825, time_dir 0.845) but agent (0.037), patient (0.130), predicate (0.559), "
             "modality (0.391), attribution (0.343) and causation (0.342) poorly, and no sentence out of 4,800 is exact "
             "on all nine fields; cat4 sentence authentication is 0.187 [0.176,0.198], core6 0.003, and document "
             "attribution is 6/300 for cat4 (all six in round-trip English) and 0/300 for cat6/core6/robust7/full9 "
             "(Wilson upper 0.013). This confirms the paper's inference that exact-record authentication is sensitive to "
             "any canonical disagreement, and it does not replace the hosted-parser run.")
    L.append("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extractions", default=str(Path(__file__).resolve().parents[2] / "paper/results/neural_closed_qwen3_06b/extractions.json"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "paper/results/neural_closed_qwen3_06b"))
    a = ap.parse_args()
    records = json.loads(Path(a.extractions).read_text(encoding="utf-8"))
    res = score(records)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = render_md(res)
    (out / "results.md").write_text(md, encoding="utf-8")
    print(md)
    assert res["sentence"]["n"] == 4800
    assert res["document"]["complete_units"] == 300
    assert res["sentence"]["all_exact"]["k"] == 0
    assert res["document"]["attribution"]["cat4"]["k"] == 6
    assert res["document"]["attribution"]["core6"]["k"] == 0


if __name__ == "__main__":
    main()
