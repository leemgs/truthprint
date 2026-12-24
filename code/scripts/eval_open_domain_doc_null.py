#!/usr/bin/env python3
"""Document-level id-free null on the open-domain (LLM-written) benchmark.

The closed-domain document-level null (50 x 49 x 6 = 14,700 pairs, 0 false)
is measured on a template corpus whose 16-sentence documents hold 15.3/16
distinct core6 records, so it cannot test within-document dependence.  This
script measures the analogous document-level null on the open-vocabulary
benchmark that is committed in the artifact: 12 documents x 10 sentences
(120 LLM-written sentences, two writers, read by extractor X1 in the six text
conditions clean/para/t1_ko/t1_zh/t1_de/t1_ar).

Scope and honesty constraints
-----------------------------
* The text is LLM-written from generated specs (open vocabulary), NOT
  human-authored natural text.  Results are labelled accordingly.
* No API call, no model, no new label: everything is re-scored offline from
  ``paper/results/open_domain/01_documents.jsonl`` (gold specs) and
  ``05_extractions.jsonl`` (cached X1 extractions), the same files that back
  ``paper/results/open_domain.json``.
* The protocol is the committed open-domain one (key, nonce, 32-bit HMAC tag,
  contract digest of ``truthprint.provenance.contract_digest``).  The
  sentence-level cross-document null is re-derived here and asserted against
  the committed ``open_domain.json`` false-positive counts.
* A query document is attributed to an unrelated gold document when at least
  half of its sentences (>= 5 of 10) re-authenticate against some sentence of
  that document (id-free, unordered), the same rule as the closed-domain
  evaluation (>= 8 of 16).
* Repetition: the open-domain specs spread their fields so every contract
  record is distinct within a document (10/10 for cat4, cat6, core6, robust7,
  full9; 0% repeated).  The repeated-contract block regime is therefore NOT
  exercised here either, and the output says so.  The per-field distinctness
  of the gold specs is reported as the block-dependence summary.

Usage: python3 scripts/eval_open_domain_doc_null.py \
           --work ../paper/results/open_domain \
           --out ../paper/results/open_domain_doc_null
"""
from __future__ import annotations

import argparse
import hashlib as _hl
import hmac as _hm
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.provenance import contract_digest  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

# --- protocol constants: identical to scripts/eval_open_domain.py ---------- #
KEY = b"truthprint-open-domain-key-01234"[:32]
NONCE = b"open-domain-nonce-01"
TAG_BITS = 32
CONDS = ["clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar"]
EXTRACTOR = "X1"
N_SENT = 10
MIN_FRAC = 0.5

CONTRACTS_EXT = {
    "cat4": ["polarity", "quantity", "time_dir", "attribution"],
    "cat6": ["polarity", "quantity", "time_dir", "attribution", "modality", "causation"],
    "core6": ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"],
    "robust7": ["agent", "predicate", "polarity", "quantity", "time_dir", "modality",
                "attribution"],
    "full9": ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
              "modality", "attribution", "causation"],
}
FIELDS9 = ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
           "modality", "attribution", "causation"]


def _tag(inv: dict, fields: list[str], sid: str) -> bytes:
    """Same tag as eval_open_domain.register_tag (32-bit truncated HMAC)."""
    d = contract_digest(inv, fields)
    full = _hm.new(KEY, d + NONCE + str(sid).encode("utf-8"), _hl.sha256).digest()
    return full[: (TAG_BITS + 7) // 8]


def _auth(inv: dict, fields: list[str], sid: str, tag: bytes) -> bool:
    return _hm.compare_digest(_tag(inv, fields, sid), tag)


def _digest_key(inv: dict, fields: list[str]) -> str:
    return json.dumps({k: inv.get(k) for k in fields}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False)


def _binom_tail(n: int, q: float, k: int) -> float:
    return sum(math.comb(n, i) * q ** i * (1.0 - q) ** (n - i) for i in range(k, n + 1))


def _load(work: Path):
    docs = [json.loads(l) for l in (work / "01_documents.jsonl").read_text(encoding="utf-8").splitlines()]
    ext = [json.loads(l) for l in (work / "05_extractions.jsonl").read_text(encoding="utf-8").splitlines()]
    gold = {r["sent_id"]: r["gold"] for r in docs}
    doc_of = {r["sent_id"]: r["doc_id"] for r in docs}
    by_doc = defaultdict(list)
    for r in docs:
        by_doc[r["doc_id"]].append(r["sent_id"])
    pred = {(r["condition"], r["sent_id"]): r["pred"] for r in ext
            if r["extractor"] == EXTRACTOR and r["condition"] in CONDS}
    return docs, gold, doc_of, dict(by_doc), pred


def evaluate(work: Path) -> dict:
    docs, gold, doc_of, by_doc, pred = _load(work)
    doc_ids = sorted(by_doc)
    sids = [s for d in doc_ids for s in by_doc[d]]
    assert len(doc_ids) == 12 and len(sids) == 120, (len(doc_ids), len(sids))
    out = {
        "config": {
            "extractor": EXTRACTOR,
            "conditions": CONDS,
            "docs": len(doc_ids), "sentences": len(sids),
            "sentences_per_doc": N_SENT,
            "doc_rule": f">= {int(N_SENT * MIN_FRAC)}/{N_SENT} sentences (>= 50%)",
            "tag_bits": TAG_BITS, "nonce": NONCE.decode("utf-8"),
            "text": "120 LLM-written open-domain sentences (12 docs x 10; writers "
                    "gpt-oss-120b and llama-3.3-70b-instruct); NOT human-authored text",
            "block_regime": "gold specs spread fields: every contract record is 10/10 "
                            "distinct within every document (0% repeated), so the "
                            "repeated-contract block regime is NOT exercised",
        },
        "contracts": {},
        "field_distinctness_gold": {},
    }

    # per-field within-document distinctness of the open-domain gold specs
    for f in FIELDS9:
        ds, rep = [], []
        for d in doc_ids:
            vals = [_digest_key(gold[s], [f]) for s in by_doc[d]]
            c = Counter(vals)
            ds.append(len(c))
            rep.append(1.0 - len(c) / len(vals))
        out["field_distinctness_gold"][f] = {
            "mean_distinct_per_doc": round(sum(ds) / len(doc_ids), 4),
            "repeat_share": round(sum(rep) / len(doc_ids), 4),
        }

    doc_pairs_per_contract = len(CONDS) * len(doc_ids) * (len(doc_ids) - 1)
    query_docs = len(CONDS) * len(doc_ids)
    for cname, fields in CONTRACTS_EXT.items():
        gtag = {(c, s): _tag(gold[s], fields, s) for c in [cname] for s in sids}
        gtag = {s: gtag[(cname, s)] for s in sids}
        # --- sentence-level cross-sentence null (all other sentences) -------
        hits = n = 0
        per_cond_hits = defaultdict(int)
        per_cond_n = defaultdict(int)
        # --- document-level id-free null (wrong documents) -------------------
        pair_counts = defaultdict(int)  # (cond, qdoc, rdoc) -> matched sentences
        for cond in CONDS:
            for qs in sids:
                p = pred[(cond, qs)]
                qd = doc_of[qs]
                for os_ in sids:
                    if os_ == qs:
                        continue
                    n += 1
                    per_cond_n[cond] += 1
                    if _auth(p, fields, os_, gtag[os_]):
                        hits += 1
                        per_cond_hits[cond] += 1
                        od = doc_of[os_]
                        if od != qd:
                            pair_counts[(cond, qd, od)] += 1
        # attribute a query document to a wrong document if >= 5/10 sentences
        min_hits = int(math.ceil(N_SENT * MIN_FRAC))
        false_pairs = []
        any_false_doc = set()
        for cond in CONDS:
            for qd in doc_ids:
                for rd in doc_ids:
                    if rd == qd:
                        continue
                    c = pair_counts.get((cond, qd, rd), 0)
                    if c >= min_hits:
                        false_pairs.append([cond, qd, rd, c])
                        any_false_doc.add((cond, qd))
        max_pair = max(pair_counts.values()) if pair_counts else 0
        dist = Counter(pair_counts.values())
        fp_rate = wilson_ci(len(false_pairs), doc_pairs_per_contract)
        srate = wilson_ci(hits, n)
        # i.i.d. binomial prediction from the measured sentence-level floor
        q10 = 1.0 - (1.0 - (hits / n)) ** N_SENT if n else 0.0
        p_pair = _binom_tail(N_SENT, q10, min_hits)
        # --- within-document repetition (gold and X1 clean) -------------------
        rep_block = {}
        for src_name, recs in (("gold", gold),
                               ("X1_clean", {s: pred[("clean", s)] for s in sids})):
            distinct, maxmult, rep = [], [], []
            for d in doc_ids:
                vals = [_digest_key(recs[s], fields) for s in by_doc[d]]
                c = Counter(vals)
                distinct.append(len(c))
                maxmult.append(max(c.values()))
                rep.append(1.0 - len(c) / len(vals))
            rep_block[src_name] = {
                "mean_distinct_per_doc": round(sum(distinct) / len(doc_ids), 3),
                "repeat_share": round(sum(rep) / len(doc_ids), 4),
                "mean_max_block": round(sum(maxmult) / len(doc_ids), 3),
            }
        out["contracts"][cname] = {
            "fields": fields,
            "sentence_null": {
                "hits": hits, "trials": n,
                "rate": [round(x, 6) for x in srate],
                "by_condition": {c: [per_cond_hits[c], per_cond_n[c]] for c in CONDS},
            },
            "doc_null": {
                "pairs": doc_pairs_per_contract,
                "false_pairs": len(false_pairs),
                "rate_per_pair": [round(x, 6) for x in fp_rate],
                "query_docs_with_any_false_doc": [len(any_false_doc), query_docs],
                "max_sentence_matches_in_a_wrong_pair": max_pair,
                "pair_match_count_histogram": {str(k): dist.get(k, 0)
                                               for k in range(0, min_hits + 1)},
                "false_pairs_detail": false_pairs,
            },
            "iid_prediction_from_sentence_floor": {
                "q_any_of_10": round(q10, 6),
                "p_pair": p_pair,
                "expected_false_pairs_of_792": round(doc_pairs_per_contract * p_pair, 4),
                "p_at_least_one_false_pair": round(1.0 - (1.0 - p_pair) ** doc_pairs_per_contract, 4),
            },
            "repetition": rep_block,
        }
    out["config"]["doc_pairs_per_contract"] = doc_pairs_per_contract
    return out


def render(res: dict) -> str:
    L = ["## Open-domain (LLM-written) document-level id-free null", ""]
    c = res["config"]
    L += [f"- Text: {c['text']}",
          f"- Extractor: {c['extractor']} (cached); conditions: {', '.join(c['conditions'])}",
          f"- Document rule: {c['doc_rule']}; {c['docs']} documents x {c['sentences_per_doc']} sentences; "
          f"{c['doc_pairs_per_contract']} ordered wrong-document pairs per contract",
          f"- Block structure: {c['block_regime']}", ""]
    L += ["| Contract | Sentence null | Per-pair doc null | Max sent. in a wrong pair | "
          "i.i.d. expected false pairs |",
          "|---|---|---|---|---|"]
    for cname, v in res["contracts"].items():
        s = v["sentence_null"]; d = v["doc_null"]; i = v["iid_prediction_from_sentence_floor"]
        L.append(f"| {cname} | {s['hits']}/{s['trials']} ({s['rate'][0]:.5f}) | "
                 f"{d['false_pairs']}/{d['pairs']} (Wilson hi {d['rate_per_pair'][2]:.4f}) | "
                 f"{d['max_sentence_matches_in_a_wrong_pair']}/10 | "
                 f"{i['expected_false_pairs_of_792']:.3f} |")
    L += ["", "Within-document record repetition (mean distinct records per 10-sentence document):", ""]
    L += ["| Contract | gold distinct | gold repeat | X1 clean distinct | X1 clean repeat |",
          "|---|---|---|---|---|"]
    for cname, v in res["contracts"].items():
        g = v["repetition"]["gold"]; x = v["repetition"]["X1_clean"]
        L.append(f"| {cname} | {g['mean_distinct_per_doc']}/10 | {100*g['repeat_share']:.1f}% | "
                 f"{x['mean_distinct_per_doc']}/10 | {100*x['repeat_share']:.1f}% |")
    L += ["", "Gold field-level within-document distinctness (mean of 12 docs, out of 10):", ""]
    L += ["| Field | distinct/10 | repeat |", "|---|---|---|"]
    for f, v in res["field_distinctness_gold"].items():
        L.append(f"| {f} | {v['mean_distinct_per_doc']:.2f} | {100*v['repeat_share']:.1f}% |")
    L.append("")
    return "\n".join(L)


def validate(res: dict, open_domain_json: Path) -> None:
    """Sentence-level counts must reproduce the committed open_domain.json."""
    ref = json.loads(open_domain_json.read_text(encoding="utf-8"))["false_positive"]["X1"]
    for cname, v in res["contracts"].items():
        assert v["sentence_null"]["hits"] == ref[cname]["count"], (cname, v["sentence_null"]["hits"], ref[cname]["count"])
        assert v["sentence_null"]["trials"] == ref[cname]["n"], (cname, v["sentence_null"]["trials"], ref[cname]["n"])
    print("[validate] sentence-level null reproduces open_domain.json false_positive counts exactly")


def main() -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=str(here.parents[1] / "paper" / "results" / "open_domain"))
    ap.add_argument("--out", default=str(here.parents[1] / "paper" / "results" / "open_domain_doc_null"))
    ap.add_argument("--validate", action="store_true")
    args = ap.parse_args()
    work = Path(args.work)
    res = evaluate(work)
    if args.validate:
        validate(res, work.parent / "open_domain.json")
    md = render(res)
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    out.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
