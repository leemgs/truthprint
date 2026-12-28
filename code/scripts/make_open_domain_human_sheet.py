#!/usr/bin/env python3
"""Build the blinded 50-sentence open-domain human verification sheet.

The 120-sentence open-domain benchmark (``paper/results/open_domain/``) has
LLM-generated gold records that no human has checked, and its translation /
extraction failures concentrate on open-vocabulary lexemes.  This script draws
a deterministic stratified 50-sentence sample and writes two CSV files:

* ``human_verification_50.csv`` -- the blinded annotation sheet handed to
  annotators.  Each row pairs the English source sentence with one translated
  sentence (ko/zh/de/ar), the nine fields extracted from that translation by
  the main independent extractor (X1, ``gemini-3.1-flash-lite``), and empty
  columns for semantic preservation, fluency, field accuracy, annotator id and
  notes.  Sentence/document ids and the condition/language mapping are hidden
  behind ``ODH-001`` .. ``ODH-050`` ids and shuffled row order.
* ``human_verification_50_key.csv`` -- the blinding key (sent_id, doc_id,
  topic, writer, gold record, per-field automatic matches).  The scoring script
  (``score_open_domain_human.py``) joins annotations on ``blinded_id`` and
  computes human agreement and preservation statistics.

Selection is deterministic (fixed seed, sorted inputs):

* stratified by the 12 topics / two writers: every topic contributes 4
  sentences, and one topic per writer contributes 5 (25 sentences per writer);
* target language is balanced within each writer (7/6/6/6, two languages at 13
  and two at 12 overall) by a seeded shuffle;
* rows are shuffled before ``ODH-###`` ids are assigned so ids carry no stratum
  or document-order information.

Usage:
    python3 scripts/make_open_domain_human_sheet.py \
        --work ../paper/results/open_domain --out ../paper/results/open_domain
    python3 scripts/make_open_domain_human_sheet.py --check   # verify committed files
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import FIELDS  # noqa: E402
from truthprint.open_domain import canonical_open_invariants  # noqa: E402

DEFAULT_SEED = 20261220
N_ITEMS = 50
LANGS = ["ko", "zh", "de", "ar"]
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
FULL9 = list(FIELDS)

SHEET_COLUMNS = (
    ["blinded_id", "target_language", "source_sentence", "translated_sentence"]
    + [f"ext_{f}" for f in FIELDS]
    + ["semantic_preservation", "fluency", "field_accuracy"]
    + [f"acc_{f}" for f in FIELDS]
    + ["annotator_id", "notes"]
)
KEY_COLUMNS = (
    ["blinded_id", "sent_id", "doc_id", "topic", "writer_role", "writer_model",
     "target_language", "condition", "translator_model", "extractor_model"]
    + [f"gold_{f}" for f in FIELDS]
    + [f"auto_match_{f}" for f in FIELDS]
    + ["clean_core6_match", "trans_cat4_match", "trans_core6_match",
       "trans_full9_match", "trans_field_match_count"]
)


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def _match_contract(pred: dict, gold: dict, fields: list[str]) -> bool:
    return all(pred.get(f) == gold.get(f) for f in fields)


def build(work: Path, n: int = N_ITEMS, seed: int = DEFAULT_SEED) -> tuple[list[dict], list[dict], dict]:
    """Deterministically build annotation-sheet rows, key rows and metadata."""
    docs = sorted(read_jsonl(work / "01_documents.jsonl"), key=lambda r: r["sent_id"])
    if len(docs) != 120:
        raise ValueError(f"expected 120 open-domain sentences, found {len(docs)}")
    by_sid = {r["sent_id"]: r for r in docs}
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}

    translations = {}
    for r in read_jsonl(work / "03_translations.jsonl"):
        translations[(r["lang"], r["sent_id"])] = r
    extractions = {}
    for r in read_jsonl(work / "05_extractions.jsonl"):
        if r.get("extractor") != "X1":
            continue
        extractions[(r["condition"], r["sent_id"])] = r

    # Group sentence ids by the 12 documents (one topic / writer each).
    doc_ids = sorted({r["doc_id"] for r in docs})
    by_doc: dict[str, list[str]] = {}
    doc_meta: dict[str, dict] = {}
    for r in docs:
        by_doc.setdefault(r["doc_id"], []).append(r["sent_id"])
        doc_meta[r["doc_id"]] = r
    for d in by_doc:
        by_doc[d].sort()

    writer_of_doc = {d: doc_meta[d]["writer_role"] for d in doc_ids}
    writers = sorted(set(writer_of_doc.values()))
    if len(writers) != 2:
        raise ValueError(f"expected two writer roles, found {writers}")
    writer_docs = {w: sorted(d for d in doc_ids if writer_of_doc[d] == w) for w in writers}

    # Quotas: 4 per topic (12 x 4 = 48) + one extra topic per writer (2 x 1 = 50).
    rng_extra = random.Random(seed)
    quota = {d: 4 for d in doc_ids}
    extra_docs = []
    for w in writers:
        cand = writer_docs[w]
        pick = cand[rng_extra.randrange(len(cand))]
        quota[pick] += 1
        extra_docs.append(pick)
    if sum(quota.values()) != n:
        raise ValueError(f"quota sum {sum(quota.values())} != {n}")

    # Pick the sentences within each document with a fixed seed.
    rng_sel = random.Random(seed + 101)
    chosen: list[str] = []
    for d in doc_ids:
        sids = by_doc[d]
        k = quota[d]
        chosen.extend(sorted(rng_sel.sample(sids, k)))
    chosen.sort()
    if len(chosen) != n:
        raise ValueError(f"selected {len(chosen)} sentences, expected {n}")

    # Balanced target languages within each writer; different extra language per writer.
    rng_lang = random.Random(seed + 202)
    extras = rng_lang.sample(LANGS, len(writers))
    lang_of_sid: dict[str, str] = {}
    for wi, w in enumerate(writers):
        sids_w = sorted(s for s in chosen if doc_meta[by_sid[s]["doc_id"]]["writer_role"] == w)
        langs = LANGS * (len(sids_w) // len(LANGS)) + [extras[wi]]
        langs = langs[: len(sids_w)]
        rng_lang.shuffle(langs)
        for s, lg in zip(sids_w, langs):
            lang_of_sid[s] = lg

    # Shuffle rows, then assign blinded ids so ids carry no ordering information.
    items = sorted(lang_of_sid.items())
    rng_rows = random.Random(seed + 303)
    rng_rows.shuffle(items)

    sheet_rows: list[dict] = []
    key_rows: list[dict] = []
    for idx, (sid, lang) in enumerate(items, 1):
        blinded = f"ODH-{idx:03d}"
        doc = by_sid[sid]
        cond = f"t1_{lang}"
        tr = translations.get((lang, sid))
        ex = extractions.get((cond, sid))
        if tr is None:
            raise ValueError(f"missing translation for {lang} {sid}")
        if ex is None:
            raise ValueError(f"missing X1 extraction for {cond} {sid}")
        pred = canonical_open_invariants(ex.get("pred") or {})
        g = gold[sid]
        auto_match = {f: (1 if pred.get(f) == g.get(f) else 0) for f in FIELDS}
        n_match = sum(auto_match.values())
        clean_ex = extractions.get(("clean", sid))
        clean_pred = canonical_open_invariants(clean_ex.get("pred") or {}) if clean_ex else {}
        sheet_rows.append({
            "blinded_id": blinded,
            "target_language": lang,
            "source_sentence": doc["text"],
            "translated_sentence": tr["text"],
            **{f"ext_{f}": ("" if pred.get(f) is None else pred.get(f)) for f in FIELDS},
            "semantic_preservation": "",
            "fluency": "",
            "field_accuracy": "",
            **{f"acc_{f}": "" for f in FIELDS},
            "annotator_id": "",
            "notes": "",
        })
        key_rows.append({
            "blinded_id": blinded,
            "sent_id": sid,
            "doc_id": doc["doc_id"],
            "topic": doc["topic"],
            "writer_role": doc["writer_role"],
            "writer_model": doc["writer_model"],
            "target_language": lang,
            "condition": cond,
            "translator_model": tr.get("model", ""),
            "extractor_model": ex.get("model", ""),
            **{f"gold_{f}": ("" if g.get(f) is None else g.get(f)) for f in FIELDS},
            **{f"auto_match_{f}": auto_match[f] for f in FIELDS},
            "clean_core6_match": 1 if _match_contract(clean_pred, g, CORE6) else 0,
            "trans_cat4_match": 1 if _match_contract(pred, g, CAT4) else 0,
            "trans_core6_match": 1 if _match_contract(pred, g, CORE6) else 0,
            "trans_full9_match": 1 if _match_contract(pred, g, FULL9) else 0,
            "trans_field_match_count": n_match,
        })

    # Deterministic ordering of key rows follows the blinded id order.
    key_rows.sort(key=lambda r: r["blinded_id"])

    meta = {
        "seed": seed,
        "n": n,
        "source_sentences": len(docs),
        "blinded_id_prefix": "ODH-",
        "topics": dict(sorted(Counter(doc_meta[by_sid[s]["doc_id"]]["topic"] for s in chosen).items())),
        "writers": dict(sorted(Counter(doc_meta[by_sid[s]["doc_id"]]["writer_role"] for s in chosen).items())),
        "languages": dict(sorted(Counter(lang_of_sid.values()).items())),
        "extra_topic_docs": sorted(extra_docs),
        "clean_core6_match": sum(r["clean_core6_match"] for r in key_rows),
        "trans_full9_match": sum(r["trans_full9_match"] for r in key_rows),
        "selection_sha256": hashlib.sha256(
            "\n".join(f"{r['blinded_id']}:{r['sent_id']}:{r['target_language']}" for r in key_rows).encode()
        ).hexdigest(),
    }
    return sheet_rows, key_rows, meta


def _to_csv(rows: list[dict], columns: list[str]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
    return buf.getvalue()


def outputs(work: Path, n: int = N_ITEMS, seed: int = DEFAULT_SEED):
    sheet_rows, key_rows, meta = build(work, n=n, seed=seed)
    return {
        "human_verification_50.csv": _to_csv(sheet_rows, SHEET_COLUMNS),
        "human_verification_50_key.csv": _to_csv(key_rows, KEY_COLUMNS),
        "human_verification_50_meta.json": json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=str(Path(__file__).resolve().parents[2]
                                          / "paper" / "results" / "open_domain"))
    ap.add_argument("--out", default=None, help="output directory (default: --work)")
    ap.add_argument("--n", type=int, default=N_ITEMS)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--check", action="store_true",
                    help="fail if the committed files differ from the deterministic build")
    args = ap.parse_args()
    work = Path(args.work)
    out = Path(args.out) if args.out else work
    blobs = outputs(work, n=args.n, seed=args.seed)
    if args.check:
        stale = []
        for name, text in blobs.items():
            path = out / name
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        if stale:
            print("stale human verification files:", ", ".join(stale))
            return 1
        print("human verification sheet is in sync:", ", ".join(sorted(blobs)))
        return 0
    out.mkdir(parents=True, exist_ok=True)
    for name, text in blobs.items():
        (out / name).write_text(text, encoding="utf-8")
        print("wrote", out / name)
    meta = json.loads(blobs["human_verification_50_meta.json"])
    print(json.dumps({k: meta[k] for k in
                      ("n", "topics", "writers", "languages", "clean_core6_match",
                       "trans_full9_match", "selection_sha256")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
