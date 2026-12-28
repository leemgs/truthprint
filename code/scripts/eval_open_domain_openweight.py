#!/usr/bin/env python3
"""W4-B — Independent open-weight extractor X5 on the Truthprint open-domain
benchmark (ACL ARR #394), $0 on Kaggle T4 x2.

Pre-registered in PREREG_TRUTHPRINT_W4_W6.md §W4-B.  The R7 review (W4) notes
that the whole 840-text open-domain grid rests on one hosted extractor
(gemini-3.1-flash-lite = X1); this script adds an independent open-weight
instruction model as extractor X5 with the **frozen** X1 prompt
(`truthprint.open_domain.build_batch_prompt`, verbatim), batches of 6
(EXTRACT_BATCH of X1), greedy decoding, and the same authentication scoring
as `code/scripts/eval_open_domain.py`.

Model: `--model` default `Qwen/Qwen2.5-7B-Instruct` (Apache-2.0, no gate; fits
2x T4 in fp16).  Other ungated 7-9B instruction models can be passed
(`mistralai/Mistral-7B-Instruct-v0.3`); gated models (meta-llama/Llama-3.1-8B-
Instruct, google/gemma-2-9b-it) need HF licence acceptance and a Kaggle secret
HF token — the script then needs HF_TOKEN in the environment.

Stages:
  --dry-run   (0 model loads) build the 140 batches, hash the prompts, check
              the parser round-trip on gold records and re-score X1 against
              paper/results/open_domain.json (scorer validation).
  --stage extract   generate X5 extractions (resumable, extractions.jsonl)
  --stage score     score X5 and X1, X1-X5 agreement -> <out>.json/.md
  --self-test       synthetic fixtures only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = b"truthprint-open-domain-key-01234"[:32]
NONCE = b"open-domain-nonce-01"
TAG_BITS = 32
CONDITIONS = [("Clean", "clean", "text"), ("Para", "para", "text"), ("KO", "t1_ko", "text"),
              ("ZH", "t1_zh", "text"), ("DE", "t1_de", "text"), ("AR", "t1_ar", "text"),
              ("Edit", "edit", "edit")]
COND_ORDER = [c for _, c, _ in CONDITIONS]
TEXT_CONDS = [c for _, c, k in CONDITIONS if k == "text"]
TRANS_CONDS = ["t1_ko", "t1_zh", "t1_de", "t1_ar"]
CONTRACT_EXTRA = {"cat4": ["polarity", "quantity", "time_dir", "attribution"],
                  "cat6": ["polarity", "quantity", "time_dir", "attribution", "modality", "causation"]}
DEFAULT_BATCH = 6
DEFAULT_MAX_NEW = 700
SYSTEM_MSG = ("You are a precise semantic parser. Extract the nine requested invariant "
              "fields for every numbered sentence and return ONLY a JSON array with one "
              "object per sentence in input order, exactly the keys: idx, agent, patient, "
              "predicate, polarity, quantity, time_dir, modality, attribution, causation.")


class TP:
    def __init__(self, code_dir: Path):
        code_dir = Path(code_dir).resolve()
        if not (code_dir / "truthprint" / "open_domain.py").exists():
            raise FileNotFoundError(f"truthprint code not found at {code_dir}")
        if str(code_dir) not in sys.path:
            sys.path.insert(0, str(code_dir))
        import truthprint.open_domain as od  # noqa: PLC0415
        import truthprint.provenance as pv  # noqa: PLC0415
        import truthprint.stats as st  # noqa: PLC0415
        self.od, self.pv, self.st = od, pv, st
        self.contracts = dict(pv.CONTRACTS)
        self.contracts.update(CONTRACT_EXTRA)


def read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def append_jsonl(p: Path, rows: list[dict]) -> None:
    if not rows:
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def sha256_text(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def build_condition_texts(od_dir: Path) -> list[dict]:
    docs = read_jsonl(od_dir / "01_documents.jsonl")
    by_sid = {r["sent_id"]: r for r in docs}
    texts = []
    for r in docs:
        texts.append({"condition": "clean", "sent_id": r["sent_id"], "doc_id": r["doc_id"],
                      "lang": "en", "text": r["text"]})
    for r in read_jsonl(od_dir / "02_paraphrases.jsonl"):
        d = by_sid[r["sent_id"]]
        texts.append({"condition": "para", "sent_id": r["sent_id"], "doc_id": d["doc_id"],
                      "lang": "en", "text": r["text"]})
    for r in read_jsonl(od_dir / "03_translations.jsonl"):
        d = by_sid[r["sent_id"]]
        texts.append({"condition": f"{r['translator'].lower()}_{r['lang']}",
                      "sent_id": r["sent_id"], "doc_id": d["doc_id"], "lang": r["lang"],
                      "text": r["text"]})
    for r in read_jsonl(od_dir / "04_edits.jsonl"):
        d = by_sid[r["sent_id"]]
        texts.append({"condition": "edit", "sent_id": r["sent_id"], "doc_id": d["doc_id"],
                      "lang": "en", "text": r["text"]})
    order = {c: i for i, c in enumerate(COND_ORDER)}
    texts.sort(key=lambda x: (order.get(x["condition"], 99), x["sent_id"]))
    return texts


def make_batches(texts, batch_size):
    out = []
    for cond in COND_ORDER:
        rows = [t for t in texts if t["condition"] == cond]
        for j in range(0, len(rows), batch_size):
            out.append({"batch_id": f"{cond}-b{j // batch_size + 1:02d}", "condition": cond,
                        "items": rows[j:j + batch_size]})
    return out


def register_tag(tp, inv, sid, contract):
    import hashlib as _hl  # noqa: PLC0415
    import hmac as _hm  # noqa: PLC0415
    d = tp.pv.contract_digest(inv, tp.contracts[contract])
    return _hm.new(KEY, d + NONCE + str(sid).encode("utf-8"), _hl.sha256).digest()[:4]


def auth(tp, inv, sid, tag, contract):
    import hmac as _hm  # noqa: PLC0415
    return _hm.compare_digest(register_tag(tp, inv, sid, contract), tag)


def _ci(t):
    return [round(float(x), 6) for x in t]


def load_benchmark(tp, od_dir):
    docs = sorted(read_jsonl(od_dir / "01_documents.jsonl"), key=lambda x: x["sent_id"])
    edits = {r["sent_id"]: r for r in read_jsonl(od_dir / "04_edits.jsonl")}
    gold = {r["sent_id"]: tp.od.canonical_open_invariants(r["gold"]) for r in docs}
    gold_edit = {sid: tp.od.canonical_open_invariants(e["gold_edited"]) for sid, e in edits.items()}
    sid_list = [r["sent_id"] for r in docs]
    sid_to_doc = {r["sent_id"]: r["doc_id"] for r in docs}
    tags = {(c, sid): register_tag(tp, gold[sid], sid, c) for c in tp.contracts for sid in sid_list}
    return {"docs": docs, "edits": edits, "gold": gold, "gold_edit": gold_edit,
            "sid_list": sid_list, "sid_to_doc": sid_to_doc, "tags": tags}


def score_extractor(tp, bench, pred, raw_ok):
    sid_list, sid_to_doc, tags = bench["sid_list"], bench["sid_to_doc"], bench["tags"]
    gold, gold_edit, edits = bench["gold"], bench["gold_edit"], bench["edits"]
    out = {"coverage": {}, "by_condition": {}, "field_recovery": {}, "edit": {},
           "false_positive": {}, "field_accuracy_vs_gold": {}}
    for _, cond, _ in CONDITIONS:
        out["coverage"][cond] = {"raw_ok": sum(1 for s in sid_list if raw_ok.get((cond, s))),
                                 "n": sum(1 for s in sid_list if (cond, s) in pred),
                                 "n_expected": len(sid_list)}
    for cname in tp.contracts:
        out["by_condition"][cname] = {}
        for _, cond, _ in CONDITIONS:
            hits = n = 0
            doc_flags = defaultdict(list)
            for sid in sid_list:
                p = pred.get((cond, sid))
                if p is None:
                    continue
                ok = auth(tp, p, sid, tags[(cname, sid)], cname)
                hits += int(ok); n += 1; doc_flags[sid_to_doc[sid]].append(ok)
            da = [tp.pv.document_attribution(f, 0.5) for f in doc_flags.values()]
            out["by_condition"][cname][cond] = {
                "n": n, "rate": _ci(tp.st.wilson_ci(hits, n)) if n else [0, 0, 0],
                "doc_attribution": _ci(tp.st.wilson_ci(sum(da), len(da))) if da else [0, 0, 0],
                "n_docs": len(da)}
    per_field = {}
    for f in tp.od.OPEN_FIELDS:
        h = n = 0
        for cond in TEXT_CONDS:
            for sid in sid_list:
                p = pred.get((cond, sid))
                if p is None:
                    continue
                n += 1; h += int(p.get(f) == gold[sid].get(f))
        per_field[f] = {"rate": _ci(tp.st.wilson_ci(h, n)) if n else [0, 0, 0], "n": n}
    ex9_h = ex9_n = 0
    for sid in sid_list:
        p = pred.get(("clean", sid))
        if p is None:
            continue
        ex9_n += 1
        ex9_h += int(all(p.get(f) == gold[sid].get(f) for f in tp.od.OPEN_FIELDS))
    out["field_recovery"] = {"per_field_pooled": per_field,
                             "clean_all9_exact": {"rate": _ci(tp.st.wilson_ci(ex9_h, ex9_n)) if ex9_n else [0, 0, 0],
                                                  "n": ex9_n}}
    for cname, fields in tp.contracts.items():
        acc = {"in": [0, 0, 0], "out": [0, 0, 0]}
        for sid in sid_list:
            p = pred.get(("edit", sid)); e = edits.get(sid)
            if p is None or e is None:
                continue
            a = auth(tp, p, sid, tags[(cname, sid)], cname)
            rd = all(p.get(f) == gold_edit[sid].get(f) for f in fields)
            row = acc["in"] if e["field"] in fields else acc["out"]
            row[0] += int(a); row[1] += int(rd); row[2] += 1
        ai, ri, ni = acc["in"]; ao, ro, no = acc["out"]
        out["edit"][cname] = {
            "n_in_contract": ni, "n_outside_contract": no,
            "in_contract": {"n": ni,
                            "false_accept": _ci(tp.st.wilson_ci(ai, ni)) if ni else [0, 0, 0],
                            "tamper_rejection": _ci(tp.st.wilson_ci(ni - ai, ni)) if ni else [0, 0, 0],
                            "reads_edit": _ci(tp.st.wilson_ci(ri, ni)) if ni else [0, 0, 0]},
            "outside_contract": {"n": no,
                                 "accepted_by_design": _ci(tp.st.wilson_ci(ao, no)) if no else [0, 0, 0],
                                 "reads_edit": _ci(tp.st.wilson_ci(ro, no)) if no else [0, 0, 0]}}
    for cname in tp.contracts:
        hits = n = 0
        for _, cond, kind in CONDITIONS:
            if kind != "text":
                continue
            for sid in sid_list:
                p = pred.get((cond, sid))
                if p is None:
                    continue
                for other in sid_list:
                    if other == sid:
                        continue
                    n += 1
                    if auth(tp, p, other, tags[(cname, other)], cname):
                        hits += 1
        out["false_positive"][cname] = {"count": hits, "n": n,
                                        "rate": _ci(tp.st.wilson_ci(hits, n)) if n else [0, 0, 0]}
    for f in tp.od.OPEN_FIELDS:
        h = n = 0
        for _, cond, kind in CONDITIONS:
            for sid in sid_list:
                p = pred.get((cond, sid))
                if p is None:
                    continue
                g = (gold_edit if kind == "edit" else gold)[sid]
                n += 1; h += int(p.get(f) == g.get(f))
        out["field_accuracy_vs_gold"][f] = {"rate": _ci(tp.st.wilson_ci(h, n)) if n else [0, 0, 0], "n": n}
    return out


def agreement_with_x1(tp, bench, x5, x1):
    sid_list, tags = bench["sid_list"], bench["tags"]
    out = {"auth_outcome_agreement": {}, "record_agreement_core6": {}}
    for cname in tp.contracts:
        out["auth_outcome_agreement"][cname] = {}
        for _, cond, _ in CONDITIONS:
            h = n = 0
            for sid in sid_list:
                p5, p1 = x5.get((cond, sid)), x1.get((cond, sid))
                if p5 is None or p1 is None:
                    continue
                a5 = auth(tp, p5, sid, tags[(cname, sid)], cname)
                a1 = auth(tp, p1, sid, tags[(cname, sid)], cname)
                h += int(a5 == a1); n += 1
            out["auth_outcome_agreement"][cname][cond] = {
                "agree": h, "n": n, "rate": _ci(tp.st.wilson_ci(h, n)) if n else [0, 0, 0]}
    core6 = tp.contracts["core6"]
    for _, cond, _ in CONDITIONS:
        h = n = 0
        for sid in sid_list:
            p5, p1 = x5.get((cond, sid)), x1.get((cond, sid))
            if p5 is None or p1 is None:
                continue
            n += 1; h += int(all(p5.get(f) == p1.get(f) for f in core6))
        out["record_agreement_core6"][cond] = {
            "agree": h, "n": n, "rate": _ci(tp.st.wilson_ci(h, n)) if n else [0, 0, 0]}
    return out


def summary_table(res):
    out = {}
    for cname, conds in res["by_condition"].items():
        s = {c: conds[c]["rate"][0] for c in conds}
        d = {c: conds[c]["doc_attribution"][0] for c in conds}
        out[cname] = {"sentence_rate": s, "doc_attribution": d,
                      "sentence_tpr_mean_text": round(sum(s[c] for c in TEXT_CONDS) / len(TEXT_CONDS), 4),
                      "sentence_tpr_mean_trans": round(sum(s[c] for c in TRANS_CONDS) / len(TRANS_CONDS), 4),
                      "doc_attr_mean_trans": round(sum(d[c] for c in TRANS_CONDS) / len(TRANS_CONDS), 4),
                      "clean_all9_exact": res["field_recovery"]["clean_all9_exact"]["rate"][0]}
    return out


def render_md(result):
    lines = ["# W4-B — independent open-weight extractor X5 on the Truthprint open-domain benchmark", "",
             f"- Model: `{result['meta']['model']}` (X5), frozen X1 prompt, batch {result['meta']['batch_size']}, "
             f"greedy, max_new_tokens {result['meta']['max_new_tokens']}",
             f"- Coverage X5 (raw_ok / n): {json.dumps(result['coverage_x5'])}", ""]
    for ext, tab in (("X5 (open weights)", result["summary_x5"]),
                     ("X1 (gemini-3.1-flash-lite, committed)", result["summary_x1"])):
        lines += [f"## {ext}", "",
                  "| Contract | Clean sent | Para sent | Trans sent (mean) | Trans doc attr (mean) | Clean all-9 exact |",
                  "|---|---|---|---|---|---|"]
        for c, v in tab.items():
            lines.append(f"| {c} | {v['sentence_rate']['clean']:.3f} | {v['sentence_rate']['para']:.3f} | "
                         f"{v['sentence_tpr_mean_trans']:.3f} | {v['doc_attr_mean_trans']:.3f} | {v['clean_all9_exact']:.3f} |")
        lines.append("")
    lines += ["## X5–X1 agreement (core6 record agreement per condition)", "",
              "| Condition | agree | n | rate |", "|---|---|---|---|"]
    for cond, v in result["agreement"]["record_agreement_core6"].items():
        lines.append(f"| {cond} | {v['agree']} | {v['n']} | {v['rate'][0]:.3f} |")
    lines += ["", "Notes: gold is the declared open-domain specification (not human labels); "
                  "authentication uses the same KEY/NONCE/tag_bits/contracts as eval_open_domain.py; "
                  "document attribution = >= half (>= 5/10) of a document's sentences authenticate.", ""]
    return "\n".join(lines)


def stage_extract(tp, od_dir, work, args):
    import torch  # noqa: PLC0415
    from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: PLC0415
    texts = build_condition_texts(od_dir)
    batches = make_batches(texts, args.batch_size)
    out_path = work / "extractions.jsonl"
    done = {(r["condition"], r["sent_id"]) for r in read_jsonl(out_path) if r.get("raw_ok")}
    tok = AutoTokenizer.from_pretrained(args.model)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    dtype = torch.float16 if torch.cuda.is_available() else torch.float32
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=dtype,
                                                 device_map="auto").eval()
    def chat(system, user):
        if getattr(tok, "chat_template", None):
            return tok.apply_chat_template([{"role": "system", "content": system},
                                            {"role": "user", "content": user}],
                                           add_generation_prompt=True, tokenize=False)
        return system + "\n\n" + user
    t0 = time.time()
    n_new = 0
    for b in batches:
        todo = [it for it in b["items"] if (it["condition"], it["sent_id"]) not in done]
        if not todo:
            continue
        prompt, _ = tp.od.build_batch_prompt([(x["lang"], x["text"]) for x in todo])
        sids = [x["sent_id"] for x in todo]
        parsed, ok = None, False
        for attempt in range(2):
            text = chat(SYSTEM_MSG, prompt) if attempt == 0 else chat(
                SYSTEM_MSG, prompt + "\nReturn only the JSON array.")
            enc = tok(text, return_tensors="pt").to(model.device)
            with torch.no_grad():
                ids = model.generate(**enc, max_new_tokens=args.max_new_tokens, do_sample=False,
                                     pad_token_id=tok.pad_token_id)
            reply = tok.decode(ids[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)
            arr = tp.od._loads_json_array(reply)  # noqa: SLF001
            ok = isinstance(arr, list) and len(arr) >= len(sids)
            parsed = tp.od.parse_batch_response(reply, sids)
            if ok:
                break
        rows = []
        for it in todo:
            rows.append({"extractor": "X5", "model": args.model, "condition": it["condition"],
                         "sent_id": it["sent_id"], "doc_id": it["doc_id"], "lang": it["lang"],
                         "text": it["text"], "raw_ok": bool(ok),
                         "pred": parsed[it["sent_id"]] if ok else {f: None for f in tp.od.OPEN_FIELDS},
                         "batch_id": b["batch_id"], "prompt_sha256": sha256_text(prompt),
                         "ts_utc_ns": time.time_ns()})
            if ok:
                done.add((it["condition"], it["sent_id"]))
        append_jsonl(out_path, rows)
        n_new += len(rows)
        print(f"[extract] {b['batch_id']} {'ok' if ok else 'FAIL'} ({n_new} rows, "
              f"{time.time() - t0:.0f}s)", flush=True)
    return {"rows": n_new}


def stage_score(tp, od_dir, work, args):
    bench = load_benchmark(tp, od_dir)
    x5, x5ok = {}, {}
    for r in read_jsonl(work / "extractions.jsonl"):
        k = (r["condition"], r["sent_id"])
        if k in x5 and not r.get("raw_ok"):
            continue
        x5[k] = tp.od.canonical_open_invariants(r.get("pred") or {})
        x5ok[k] = bool(r.get("raw_ok", True))
    x1, x1ok = {}, {}
    for r in read_jsonl(od_dir / "05_extractions.jsonl"):
        if r["extractor"] != "X1":
            continue
        k = (r["condition"], r["sent_id"])
        x1[k] = tp.od.canonical_open_invariants(r.get("pred") or {})
        x1ok[k] = bool(r.get("raw_ok", True))
    r5 = score_extractor(tp, bench, x5, x5ok)
    r1 = score_extractor(tp, bench, x1, x1ok)
    agr = agreement_with_x1(tp, bench, x5, x1)
    result = {"meta": {"model": args.model, "batch_size": args.batch_size,
                       "max_new_tokens": args.max_new_tokens, "extractor": "X5"},
              "contracts": list(tp.contracts.keys()), "coverage_x5": r5["coverage"],
              "x5": r5, "x1": r1, "agreement": agr,
              "summary_x5": summary_table(r5), "summary_x1": summary_table(r1)}
    prefix = Path(args.out) if args.out else work / "w4_openweight_open_domain"
    prefix.parent.mkdir(parents=True, exist_ok=True)
    prefix.with_suffix(".json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    prefix.with_suffix(".md").write_text(render_md(result), encoding="utf-8")
    print(f"[score] wrote {prefix}.json/.md")
    return result


def self_test(tp):
    bench = load_benchmark(tp, tp.od_dir) if hasattr(tp, "od_dir") else None
    # synthetic auth round-trip
    rec = tp.od.canonical_open_invariants(
        {"agent": "energy ministry", "patient": "coal subsidy", "predicate": "REDUC",
         "polarity": "negative", "quantity": 3, "time_dir": "previous", "modality": "asserted",
         "attribution": "none", "causation": "none"})
    tag = register_tag(tp, rec, "S-1", "core6")
    assert auth(tp, dict(rec), "S-1", tag, "core6")
    assert not auth(tp, dict(rec, polarity="positive"), "S-1", tag, "core6")
    print("SELF_TEST_OK (synthetic fixtures only; not a result)")


def dry_run(tp, od_dir):
    texts = build_condition_texts(od_dir)
    batches = make_batches(texts, DEFAULT_BATCH)
    bench = load_benchmark(tp, od_dir)
    plan = [{"batch_id": b["batch_id"], "n": len(b["items"]),
             "prompt_sha256": sha256_text(tp.od.build_batch_prompt([(x["lang"], x["text"]) for x in b["items"]])[0])}
            for b in batches]
    sids = [x["sent_id"] for x in batches[0]["items"]]
    mock = [{"idx": i + 1, **{f: bench["gold"][sid].get(f) for f in tp.od.OPEN_FIELDS}}
            for i, sid in enumerate(sids)]
    parsed = tp.od.parse_batch_response(json.dumps(mock), sids)
    assert all(parsed[sid] == bench["gold"][sid] for sid in sids)
    x1, x1ok = {}, {}
    for r in read_jsonl(od_dir / "05_extractions.jsonl"):
        if r["extractor"] != "X1":
            continue
        k = (r["condition"], r["sent_id"])
        x1[k] = tp.od.canonical_open_invariants(r.get("pred") or {})
        x1ok[k] = bool(r.get("raw_ok", True))
    r1 = score_extractor(tp, bench, x1, x1ok)
    committed = json.loads((od_dir.parent / "open_domain.json").read_text(encoding="utf-8"))
    for cname in ("cat4", "core6", "full9"):
        for _, cond, _ in CONDITIONS:
            a = r1["by_condition"][cname][cond]; b = committed["by_condition"]["X1"][cname][cond]
            assert abs(a["rate"][0] - b["rate"][0]) < 1e-6 and abs(a["doc_attribution"][0] - b["doc_attribution"][0]) < 1e-6
    print(f"DRY_RUN_OK texts={len(texts)} batches={len(batches)} batch_size={DEFAULT_BATCH} "
          f"calls_if_run={len(batches)} x1_rescore=OK parser_roundtrip=OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code-dir", type=Path, default=Path("/tmp/truthprint/code"))
    ap.add_argument("--open-domain", type=Path, default=Path("/tmp/truthprint/paper/results/open_domain"))
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--batch", dest="batch_size", type=int, default=DEFAULT_BATCH)
    ap.add_argument("--max-new-tokens", type=int, default=DEFAULT_MAX_NEW)
    ap.add_argument("--work", type=Path, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--stage", choices=["extract", "score", "all"], default="all")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    tp = TP(args.code_dir)
    if args.self_test:
        self_test(tp); return 0
    if args.dry_run:
        dry_run(tp, args.open_domain); return 0
    work = args.work or Path("/tmp") / ("w4_x5_" + args.model.split("/")[-1].lower())
    work.mkdir(parents=True, exist_ok=True)
    if args.stage in ("extract", "all"):
        stage_extract(tp, args.open_domain, work, args)
    if args.stage in ("score", "all"):
        stage_score(tp, args.open_domain, work, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
