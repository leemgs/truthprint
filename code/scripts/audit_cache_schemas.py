#!/usr/bin/env python3
"""Cache-schema consistency audit of the 37 committed JSONL response caches (W9).

Review W9 notes that the hosted-API response caches are not schema-documented
and that only a few carry a model identifier while none carries a response id,
timestamp or model revision.  This script enumerates every ``*.jsonl`` file
under ``paper/results`` (37 files), and for each records:

  * path (relative to paper/results), rows, bytes, SHA-256;
  * columns (ordered union over all rows) and whether every row has the same
    key set (``schema_consistent``), plus any rows with keys outside the union
    or ragged row lengths;
  * identifier fields present: model / system / provider / extractor / impl /
    translator / writer_model, and whether their values are non-empty;
  * response-level provenance fields: response id, timestamp, revision,
    snapshot (presence and count);
  * JSON parse errors, NaN/Infinity tokens.

Outputs ``paper/results/cache_schema_audit.json`` and a markdown summary
``CACHE_SCHEMA_AUDIT.md`` at the repository root.  No network, no model.

Usage:
    python3 scripts/audit_cache_schemas.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
MODEL_FIELDS = ("model", "system", "provider", "extractor", "impl", "translator",
                "writer_model", "writer")
PROVENANCE_FIELDS = ("response_id", "id", "timestamp", "ts", "created", "revision",
                     "snapshot", "request_id", "usage")


def audit_file(p: Path) -> dict:
    raw = p.read_bytes()
    text = raw.decode("utf-8")
    lines = [l for l in text.splitlines() if l.strip()]
    rows, errors, nan = [], [], 0
    for i, l in enumerate(lines):
        if "NaN" in l or "Infinity" in l:
            nan += 1
        try:
            rows.append(json.loads(l))
        except Exception as e:  # noqa: BLE001
            errors.append({"line": i + 1, "error": str(e)[:120]})
    cols = []
    seen = set()
    keysets = []
    for r in rows:
        ks = tuple(r.keys())
        keysets.append(ks)
        for k in ks:
            if k not in seen:
                seen.add(k)
                cols.append(k)
    consistent = len(set(keysets)) == 1 if keysets else True
    key_groups = []
    if not consistent:
        from collections import Counter
        cnt = Counter(keysets)
        for ks, c in cnt.most_common():
            variants = sorted({str(r.get("variant")) for r in rows if tuple(r.keys()) == ks
                               and "variant" in r})[:6]
            key_groups.append({"n_keys": len(ks), "rows": c,
                               "extra_keys": sorted(set(ks) - set(cnt.most_common()[0][0])),
                               "variants": variants})
    id_fields_present = [f for f in MODEL_FIELDS if f in seen]
    id_values = {}
    for f in id_fields_present:
        vals = sorted({str(r.get(f)) for r in rows if r.get(f) not in (None, "")})
        id_values[f] = {"n_nonempty": sum(1 for r in rows if r.get(f) not in (None, "")),
                        "values": vals[:8], "n_distinct": len(vals)}
    prov_present = [f for f in PROVENANCE_FIELDS if f in seen]
    return {
        "path": str(p.relative_to(RESULTS)),
        "rows": len(rows),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "columns": cols,
        "schema_consistent": consistent,
        "key_set_groups": key_groups,
        "distinct_key_orders": len(set(keysets)),
        "parse_errors": errors,
        "nan_inf_lines": nan,
        "model_id_fields": id_fields_present,
        "model_id_values": id_values,
        "carries_model_field": "model" in seen,
        "carries_model_id": bool(id_fields_present),
        "provenance_fields_present": prov_present,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "cache_schema_audit.json"))
    ap.add_argument("--md", default=str(ROOT / "CACHE_SCHEMA_AUDIT.md"))
    args = ap.parse_args()
    files = sorted(RESULTS.rglob("*.jsonl"))
    rows = [audit_file(p) for p in files]
    total_rows = sum(r["rows"] for r in rows)
    with_model_field = sum(1 for r in rows if r["carries_model_field"])
    with_model = sum(1 for r in rows if r["carries_model_id"])
    with_prov = sum(1 for r in rows if r["provenance_fields_present"])
    inconsistent = [r["path"] for r in rows if not r["schema_consistent"]]
    parse_err = [r["path"] for r in rows if r["parse_errors"]]
    out = {
        "config": {"n_jsonl_files": len(rows), "root": "paper/results",
                   "model_fields": list(MODEL_FIELDS),
                   "provenance_fields": list(PROVENANCE_FIELDS)},
        "summary": {
            "files": len(rows), "rows_total": total_rows,
            "files_with_model_field": with_model_field,
            "files_with_any_identifier_field": with_model,
            "files_without_model_id": len(rows) - with_model,
            "files_with_provenance_field": with_prov,
            "files_with_response_id": sum(1 for r in rows if "response_id" in r["columns"] or "id" in r["columns"]),
            "files_with_timestamp": sum(1 for r in rows if "timestamp" in r["columns"] or "created" in r["columns"] or "ts" in r["columns"]),
            "files_with_revision_or_snapshot": sum(1 for r in rows if "revision" in r["columns"] or "snapshot" in r["columns"]),
            "schema_inconsistent_files": inconsistent,
            "parse_error_files": parse_err,
            "nan_inf_lines_total": sum(r["nan_inf_lines"] for r in rows),
            "per_directory": {},
        },
        "files": rows,
    }
    per_dir = {}
    for r in rows:
        d = r["path"].split("/")[0] if "/" in r["path"] else "."
        x = per_dir.setdefault(d, {"files": 0, "rows": 0, "with_model_field": 0,
                                   "with_any_identifier_field": 0})
        x["files"] += 1
        x["rows"] += r["rows"]
        x["with_model_field"] += 1 if r["carries_model_field"] else 0
        x["with_any_identifier_field"] += 1 if r["carries_model_id"] else 0
    out["summary"]["per_directory"] = per_dir

    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    L = [f"# Cache schema audit — {len(rows)} committed JSONL response caches (W9)", "",
         f"- Files audited: **{len(rows)}** `*.jsonl` under `paper/results/` "
         f"({total_rows:,} rows total)",
         f"- Files with a per-row `model` field: **{with_model_field} of {len(rows)}** "
         f"(the six the paper names plus the four 2B open-weight run files). Files with any identifier field "
         f"(model/system/impl/extractor/translator/writer_model/writer): **{with_model} of {len(rows)}** "
         "(NLLB `system` on the translation caches, `impl` on baseline outputs, writer/extractor labels "
         "on the open-domain caches)",
         f"- Files carrying a response id / timestamp / revision or snapshot: "
         f"({out['summary']['files_with_response_id']}/{out['summary']['files_with_timestamp']}/"
         f"{out['summary']['files_with_revision_or_snapshot']} files; the one timestamp is the "
         "client-side UTC call time `ts` of the 2B raw-reply log, not a provider timestamp)",
         f"- Files whose rows do not share one key set: "
         f"{', '.join('`%s`' % x for x in inconsistent) if inconsistent else 'none'} "
         "(each is a generation cache whose `variant = none` rows add `valid`, `tries`, `first_text`; "
         "the token-watermark variant rows carry only the four common columns — documented structure, "
         "not a defect)",
         f"- Parse errors: {', '.join(parse_err) if parse_err else 'none'}; NaN/Infinity lines: "
         f"{out['summary']['nan_inf_lines_total']}",
         "- Regenerate: `python3 code/scripts/audit_cache_schemas.py` "
         "(deterministic; hashes and row counts are recomputed from the committed files).", "",
         "| file | rows | bytes | sha256 (12) | cols | schema ok | model-id fields | provenance fields |",
         "|---|---:|---:|---|---:|---|---|---|"]
    for r in rows:
        mid = ", ".join(r["model_id_fields"]) or "—"
        prov = ", ".join(r["provenance_fields_present"]) or "—"
        L.append(f"| `{r['path']}` | {r['rows']} | {r['bytes']} | `{r['sha256'][:12]}` | "
                 f"{len(r['columns'])} | {'yes' if r['schema_consistent'] else 'NO'} | {mid} | {prov} |")
    L += ["", "## Key-set groups of the four generation caches", ""]
    for r in rows:
        if r["key_set_groups"]:
            L.append(f"- `{r['path']}`")
            for g in r["key_set_groups"]:
                L.append(f"  - {g['rows']} rows, {g['n_keys']} keys, extra: "
                         f"{', '.join(g['extra_keys']) or '—'}, variants: {', '.join(g['variants']) or '—'}")
    L += ["", "## Columns per file", ""]
    for r in rows:
        L.append(f"- `{r['path']}`: {', '.join('`%s`' % c for c in r['columns'])}")
    L.append("")
    Path(args.md).write_text("\n".join(L), encoding="utf-8")
    print(json.dumps(out["summary"], indent=1)[:1500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
