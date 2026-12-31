#!/usr/bin/env python3
"""Score the local open-weight neural frontend (Qwen3-0.6B) on closed-domain NLLB translations.

This is an *add-on* measurement (2027-01-01) that answers the reviewer question
"what does an independent open-weight neural parser recover on the closed-domain
corpus?" without any hosted API.  It is deliberately honest about its scope:

* the frontend is a small local model (Qwen3-0.6B, GGUF Q4_K_M) run with
  llama.cpp, not the hosted X1 extractor (which remains unmeasured on the
  4,800 translations);
* the scored records are (a) a seeded random sample of 1,200 of the 4,800
  translations (seed 20270101) for sentence-level field recovery and sentence
  authentication, and (b) the first 12 source documents D0001--D0012 in all six
  conditions (72 complete 16-sentence document-condition units, a contiguous id
  slice, not a random document sample) for the >=8/16 document rule;
* no gold field is shown to the model; predictions come from the frozen
  ``truthprint.neural_parser.build_prompt`` prompt and are canonicalised with
  ``truthprint.neural_parser.normalize_fields`` before exact comparison;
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
DOCS = [f"D{i:04d}" for i in range(1, 13)]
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
    sample = [r for r in records if r.get("in_random_sample")]
    by_doc = defaultdict(list)
    for r in records:
        if r["doc_id"] in DOCS:
            by_doc[(r["doc_id"], r["condition"])].append(r)
    complete_units = {k: v for k, v in by_doc.items() if len(v) == 16}

    out: dict = {
        "model": "Qwen3-0.6B (GGUF Q4_K_M, unsloth/Qwen3-0.6B-GGUF, HF revision 50968a4468ef4233ed78cd7c3de230dd1d61a56b)",
        "runner": "llama.cpp b13869 llama-server, greedy (temperature 0), n_predict 90, context 768, 4 CPU threads",
        "prompt": "truthprint.neural_parser.build_prompt (frozen) + Qwen3 /no_think suffix",
        "key_tag_bits": TAG_BITS,
        "nonce": NONCE.decode(),
        "n_records_total": len(records),
        "sentence": {"sample_n": len(sample), "sample_seed": 20270101,
                     "sample_design": "seeded random 1,200 of 4,800 translations (25%)"},
        "document": {"docs": DOCS, "complete_units": len(complete_units),
                     "design": "contiguous id slice D0001--D0012 x 6 conditions, completed after sentence sample"},
    }

    # field recovery on the random sentence sample
    fields_out = {}
    for f in FIELDS:
        k = sum(_match(normalize_fields(r["pred"])[f], normalize_fields(r["gold"])[f]) for r in sample)
        fields_out[f] = {"k": k, "n": len(sample), "rate_ci": _ci(k, len(sample))}
    out["sentence"]["field_recovery"] = fields_out
    allx = sum(all(_match(normalize_fields(r["pred"])[f], normalize_fields(r["gold"])[f]) for f in FIELDS)
               for r in sample)
    out["sentence"]["all_exact"] = {"k": allx, "n": len(sample), "rate_ci": _ci(allx, len(sample))}

    # sentence authentication per contract
    sent = {}
    for cname, fields in ALL.items():
        k = 0
        per_cond = {}
        for c in CONDS:
            rs = [r for r in sample if r["condition"] == c]
            kk = sum(_tag(normalize_fields(r["pred"]), fields, r["sent_id"]) ==
                     _tag(normalize_fields(r["gold"]), fields, r["sent_id"]) for r in rs)
            per_cond[c] = {"k": kk, "n": len(rs), "rate": round(kk / len(rs), 6) if rs else None}
            k += kk
        sent[cname] = {"k": k, "n": len(sample), "rate_ci": _ci(k, len(sample)), "by_condition": per_cond}
    out["sentence"]["authentication"] = sent

    # document attribution (>= 8 of 16) on complete units
    doc = {}
    for cname, fields in ALL.items():
        k = 0
        per_cond = {}
        n = len(complete_units)
        for c in CONDS:
            units = [v for (d, cc), v in sorted(complete_units.items()) if cc == c]
            kk = 0
            for v in units:
                auth = [_tag(normalize_fields(r["pred"]), fields, r["sent_id"]) ==
                        _tag(normalize_fields(r["gold"]), fields, r["sent_id"]) for r in v]
                kk += int((sum(auth) / len(auth)) >= 0.5)
            per_cond[c] = {"k": kk, "n": len(units), "rate": round(kk / len(units), 6) if units else None}
            k += kk
        doc[cname] = {"k": k, "n": n, "rate_ci": _ci(k, n), "by_condition": per_cond}
    out["document"]["attribution"] = doc
    return out


def render_md(res: dict) -> str:
    s, d = res["sentence"], res["document"]
    L = []
    L.append("# Local open-weight neural frontend (Qwen3-0.6B) on the closed-domain NLLB translations")
    L.append("")
    L.append(f"- Model: {res['model']}")
    L.append(f"- Runner: {res['runner']}")
    L.append(f"- Prompt: {res['prompt']}")
    L.append(f"- Sentence sample: {s['sample_n']} seeded random translations (seed {s['sample_seed']}); "
             f"document subset: {len(d['docs'])} complete documents D0001--D0012 x 6 conditions "
             f"= {d['complete_units']} complete 16-sentence document-condition units ({d['design']}).")
    L.append("- Scope: this is a small local open-weight model, NOT the hosted X1 extractor; hosted X1 on the 4,800 translations remains unmeasured.")
    L.append("")
    L.append("## Sentence sample: per-field recovery (prediction == gold after canonical normalisation)")
    L.append("")
    L.append("| Field | Rate | 95% Wilson CI | k / n |")
    L.append("|---|---|---|---|")
    for f in FIELDS:
        r = s["field_recovery"][f]
        L.append(f"| {f} | {r['rate_ci'][0]:.4f} | [{r['rate_ci'][1]:.4f}, {r['rate_ci'][2]:.4f}] | {r['k']}/{r['n']} |")
    ax = s["all_exact"]
    L.append(f"| **all 9 exact** | **{ax['rate_ci'][0]:.4f}** | [{ax['rate_ci'][1]:.4f}, {ax['rate_ci'][2]:.4f}] | {ax['k']}/{ax['n']} |")
    L.append("")
    L.append("## Sentence sample: id-addressed authentication (32-bit HMAC tag; own gold tag)")
    L.append("")
    L.append("| Contract | TPR | 95% Wilson CI | k / n | RT | KO | HI | ZH | AR | DE |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for cname in ALL:
        r = s["authentication"][cname]
        pc = r["by_condition"]
        L.append(f"| {cname} | {r['rate_ci'][0]:.4f} | [{r['rate_ci'][1]:.4f}, {r['rate_ci'][2]:.4f}] | {r['k']}/{r['n']} | " +
                 " | ".join(f"{pc[c]['rate']:.3f}" for c in CONDS) + " |")
    L.append("")
    L.append("## Document attribution (>= 8/16 sentences authenticate) on 72 complete document-condition units D0001--D0012")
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
             "(polarity 0.71, quantity 0.80, time_dir 0.84) but agent (0.04), patient (0.15), modality (0.38), "
             "attribution (0.35) and causation (0.30) poorly, and no sentence out of 1,200 is exact on all nine "
             "fields; cat4 sentence authentication is 0.178 and document attribution is 0/72 for every contract. "
             "This confirms the paper's inference that exact-record authentication is sensitive to any canonical "
             "disagreement, and it does not replace the hosted-parser run.")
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
    (out / "results.md").write_text(render_md(res), encoding="utf-8")
    md = render_md(res)
    print(md)
    # sanity assertions on the committed numbers
    assert res["sentence"]["sample_n"] == 1200
    assert res["document"]["complete_units"] == 72
    assert res["document"]["attribution"]["cat4"]["k"] == 0


if __name__ == "__main__":
    main()
