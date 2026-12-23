#!/usr/bin/env python3
"""Deterministic builder for the Truthprint 50-sentence blind human-evaluation packet.

The packet (TPH-001 ... TPH-050) is built only from data committed to this
repository: the open-domain benchmark in ``paper/results/open_domain/``
(``01_documents.jsonl``, ``03_translations.jsonl``, ``05_extractions.jsonl``)
and the stratified selection key ``human_verification_50_key.csv``.  No model,
network access, gold record, A1 (LLM-assistant) label or author file is read.

This is the cleaned public builder for the frozen blind packet.  It reproduces
the three blind CSV sheets byte-for-byte (same selection seed 20261220, same
row-shuffle seed 20261222, UTF-8 with BOM, CRLF line endings):

  truthprint_human_validation_sheet.csv   (blank sheet, 50 rows, 27 columns)
  annotator_A_sheet.csv                   (same rows, annotator_id = Annotator_A)
  annotator_B_sheet.csv                   (same rows, annotator_id = Annotator_B)

Every response column is empty by design: the packet is pre-registered and
zero independent human responses have been collected.  The two annotator copies
carry only the pre-filled annotator_id; that identifier is a label, not a
response.  The archival distribution copies made with a spreadsheet/PDF tool
(``truthprint_human_validation_kit.xlsx``, ``INSTRUCTIONS_1PAGE.md``,
``INSTRUCTIONS_1PAGE.pdf``) are committed as frozen files and verified by
``checksums.sha256``; they are not regenerated here.

Usage:
    python3 human_eval_packet/build_blind_packet.py --check
    python3 human_eval_packet/build_blind_packet.py --out /tmp/tph_packet
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / "paper" / "results" / "open_domain"
SELECTION_SEED = 20261220   # same stratified 50-sentence subset as the paper
PACKET_SEED = 20261222      # fresh row order + fresh blind ids for this packet
N_ITEMS = 50
LANGS = ["ko", "zh", "de", "ar"]
FIELDS = ["agent", "patient", "predicate", "polarity", "quantity",
          "time_dir", "modality", "attribution", "causation"]
PREFIX = "TPH-"

BLIND_COLUMNS = (
    ["tph_id", "target_language", "source_sentence", "translated_sentence"]
    + [f"ext_{f}" for f in FIELDS]
    + ["semantic_preservation", "fluency", "field_accuracy"]
    + [f"acc_{f}" for f in FIELDS]
    + ["annotator_id", "notes"]
)
RESPONSE_COLUMNS = (
    ("semantic_preservation", "fluency", "field_accuracy")
    + tuple(f"acc_{f}" for f in FIELDS)
    + ("annotator_id", "notes")
)

SHEET_FILES = (
    "truthprint_human_validation_sheet.csv",
    "annotator_A_sheet.csv",
    "annotator_B_sheet.csv",
)


def frozen_open_invariants(record: dict) -> dict:
    """Canonicalisation used when the packet was frozen (2026-12-22).

    The ext_* columns handed to annotators show the X1 extractor's nine fields
    with only light normalisation (agent/patient lowercased and token-sorted,
    predicate uppercased, quantity cast to int).  The later full canonicaliser
    in ``truthprint.open_domain`` applies additional verb stemming and entity
    normalisation; it would change 4 of the 450 ext_* cells, so it is
    deliberately not applied here: the sheet is the frozen archival artifact.
    """
    out = {}
    for f in FIELDS:
        v = record.get(f)
        if f in ("agent", "patient") and isinstance(v, str):
            v = " ".join(sorted(v.lower().split()))
        elif f == "predicate" and isinstance(v, str):
            v = v.upper().strip()
        elif f == "quantity" and v is not None and str(v).strip() != "":
            try:
                v = int(v)
            except (TypeError, ValueError):
                pass
        out[f] = v
    return out


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def select_stratified(docs: list[dict], seed: int) -> dict[str, str]:
    """Reproduce the paper's stratified 50-sentence sample -> {sent_id: lang}."""
    by_sid = {r["sent_id"]: r for r in docs}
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
    writer_docs = {w: sorted(d for d in doc_ids if writer_of_doc[d] == w) for w in writers}

    rng_extra = random.Random(seed)
    quota = {d: 4 for d in doc_ids}
    for w in writers:
        cand = writer_docs[w]
        quota[cand[rng_extra.randrange(len(cand))]] += 1
    rng_sel = random.Random(seed + 101)
    chosen: list[str] = []
    for d in doc_ids:
        chosen.extend(sorted(rng_sel.sample(by_doc[d], quota[d])))
    chosen.sort()
    rng_lang = random.Random(seed + 202)
    extras = rng_lang.sample(LANGS, len(writers))
    lang_of_sid: dict[str, str] = {}
    for wi, w in enumerate(writers):
        sids_w = sorted(s for s in chosen
                        if doc_meta[by_sid[s]["doc_id"]]["writer_role"] == w)
        langs = (LANGS * (len(sids_w) // len(LANGS)) + [extras[wi]])[: len(sids_w)]
        rng_lang.shuffle(langs)
        for s, lg in zip(sids_w, langs):
            lang_of_sid[s] = lg
    return lang_of_sid


def build_rows() -> list[dict]:
    """Return the 50 blind rows (response columns empty)."""
    docs = sorted(read_jsonl(WORK / "01_documents.jsonl"), key=lambda r: r["sent_id"])
    if len(docs) != 120:
        raise SystemExit(f"expected 120 open-domain documents, found {len(docs)}")
    by_sid = {r["sent_id"]: r for r in docs}
    translations = {(r["lang"], r["sent_id"]): r
                    for r in read_jsonl(WORK / "03_translations.jsonl")}
    extractions = {(r["condition"], r["sent_id"]): r
                   for r in read_jsonl(WORK / "05_extractions.jsonl")
                   if r.get("extractor") == "X1"}

    lang_of_sid = select_stratified(docs, SELECTION_SEED)
    if len(lang_of_sid) != N_ITEMS:
        raise SystemExit(f"selection returned {len(lang_of_sid)} items, expected {N_ITEMS}")

    # The reproduced stratified selection must equal the committed ODH-50 key.
    with (WORK / "human_verification_50_key.csv").open(encoding="utf-8-sig") as fh:
        old_key = list(csv.DictReader(fh))
    old_map = {r["sent_id"]: r["target_language"] for r in old_key}
    if old_map != lang_of_sid:
        raise SystemExit("reproduced stratified selection differs from committed ODH-50 key")

    items = sorted(lang_of_sid.items())
    random.Random(PACKET_SEED).shuffle(items)
    if [s for s, _ in items] == [s for s, _ in sorted(lang_of_sid.items())]:
        raise SystemExit("shuffle produced identity order")

    rows: list[dict] = []
    for idx, (sid, lang) in enumerate(items, 1):
        doc = by_sid[sid]
        condition = f"t1_{lang}"
        tr = translations[(lang, sid)]
        pred = frozen_open_invariants(extractions[(condition, sid)].get("pred") or {})
        rows.append({
            "tph_id": f"{PREFIX}{idx:03d}",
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
    return rows


def render_csv(rows: list[dict]) -> bytes:
    """Serialise rows exactly like the frozen sheets (UTF-8 BOM, CRLF)."""
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=BLIND_COLUMNS)
    writer.writeheader()
    for r in rows:
        writer.writerow({c: r.get(c, "") for c in BLIND_COLUMNS})
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def render_sheets() -> dict[str, bytes]:
    rows = build_rows()
    out = {"truthprint_human_validation_sheet.csv": render_csv(rows)}
    for tag in ("A", "B"):
        tagged = [dict(r, annotator_id=f"Annotator_{tag}") for r in rows]
        out[f"annotator_{tag}_sheet.csv"] = render_csv(tagged)
    return out


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=None, help="write the three rebuilt CSV sheets to this directory")
    ap.add_argument("--check", action="store_true",
                    help="verify that the committed CSV sheets equal the rebuilt bytes")
    args = ap.parse_args()
    if not args.out and not args.check:
        ap.error("pass --check and/or --out DIR")

    sheets = render_sheets()
    for name in SHEET_FILES:
        print(f"{sha256(sheets[name])}  {name}")

    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, data in sheets.items():
            (out_dir / name).write_bytes(data)
        print(f"[written] {len(sheets)} sheets -> {out_dir}", file=sys.stderr)

    if args.check:
        bad = []
        for name, data in sheets.items():
            committed = (HERE / name).read_bytes()
            if committed != data:
                bad.append(name)
        if bad:
            print("MISMATCH vs committed blind sheets: " + ", ".join(bad), file=sys.stderr)
            return 1
        print(f"OK: {len(sheets)} committed blind sheets reproduce byte-for-byte", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
