#!/usr/bin/env python3
"""R24 — local operational-cost benchmark for the Truthprint verification path.

Measures on the local CPU (standard library only, no network/API):
  * deterministic contract normalization + SHA-256 contract digest;
  * id-addressed typed-predicate verifier (normalize, digest, HMAC-32 tag
    check, >=5/10 document rule);
  * id-free digest-index lookup (normalize, digest, dict-index candidate
    lookup, >=5/10 document rule);
  * serialized ledger storage per record: compact JSON and zlib-9 compressed
    (whole ledger and per-record), for a full digest+tag record and for a
    tag-only id-addressed record;
at ledger sizes N = 1,000 / 10,000 / 100,000 sentence records (10 records per
document, so 100 / 1,000 / 10,000 documents).  Latency is reported per document
(ms/doc) as p50 / p95 / p99 over 1,000 query-document samples per size.

The ledger is built deterministically from the 1,200 committed clean-text
extraction records of ``paper/results/realdoc_2b/runs/05_extractions.jsonl``
(extractor X1'); to make every ledger record unique at N=100,000, a
deterministic alphabetic token ``q<base26(i)>x`` (ending in x so the light
plural stemmer leaves it intact) is appended to the open ``agent`` field before
normalization (all other fields are unchanged).  The
query record is the raw record before normalization, so normalization cost is
actually measured.

Also converts the committed realdoc_2b GPU run record into extraction
throughput (sec/doc, docs/hour) and reports it next to the sub-millisecond
verification path.  Any external cloud-price figure is labelled explicitly as
an assumption, not a measured bill.

Usage:
  cd code
  python3 scripts/eval_r24_cost_benchmark.py
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import os
import platform
import random
import statistics
import sys
import time
import zlib
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))

from truthprint.open_domain import canonical_open_invariants  # noqa: E402

BASE = REPO / "paper" / "results" / "realdoc_2b"
RESULTS = REPO / "paper" / "results"

KEY = b"truthprint-r24-bench-key-0123456"[:32]
NONCE = b"r24-bench-nonce"
CONTRACT = "core6"
FIELDS = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
DOC_LEN = 10
DOC_THRESHOLD = 5
SEED = 20261228
DEFAULT_SIZES = (1000, 10000, 100000)


def canonical_digest(rec: dict) -> bytes:
    proj = {k: rec.get(k) for k in FIELDS}
    blob = json.dumps(proj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).digest()


def tag32(digest: bytes, sent_id: str) -> bytes:
    return hmac.new(KEY, digest + NONCE + sent_id.encode("utf-8"), hashlib.sha256).digest()[:4]


def alpha_token(i: int) -> str:
    s = ""
    x = i
    while True:
        s = chr(97 + (x % 26)) + s
        x //= 26
        if x == 0:
            break
    return "q" + s + "x"


def load_pool() -> list[dict]:
    rows = [json.loads(line) for line in
            (BASE / "runs" / "05_extractions.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return [r["pred"] for r in rows
            if r["extractor"] == "X1" and r["condition"] == "clean"]


def build_ledger(n_records: int, pool: list[dict]):
    """Return (recs, tag_index, digest_index).

    Each rec is (doc_id, sent_id, raw_record, canonical_record, digest, tag).
    """
    recs = []
    tag_index = {}
    digest_index = defaultdict(list)
    for i in range(n_records):
        raw = json.loads(json.dumps(pool[i % len(pool)]))
        raw["agent"] = f"{raw.get('agent') or 'entity'} {alpha_token(i)}"
        canon = canonical_open_invariants(raw)
        dg = canonical_digest(canon)
        doc_id = f"D{i // DOC_LEN:07d}"
        sent_id = f"{doc_id}-s{i % DOC_LEN}"
        tg = tag32(dg, sent_id)
        recs.append((doc_id, sent_id, raw, canon, dg, tg))
        tag_index[sent_id] = tg
        digest_index[dg].append(doc_id)
    return recs, tag_index, digest_index


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return float("nan")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(math.floor(k))
    c = min(f + 1, len(sorted_vals) - 1)
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def latency_stats(samples_ms: list[float]) -> dict:
    s = sorted(samples_ms)
    return {
        "n_samples": len(s),
        "p50_ms_per_doc": round(percentile(s, 50), 4),
        "p95_ms_per_doc": round(percentile(s, 95), 4),
        "p99_ms_per_doc": round(percentile(s, 99), 4),
        "mean_ms_per_doc": round(statistics.fmean(s), 4),
        "max_ms_per_doc": round(s[-1], 4),
    }


def query_doc_indices(n_docs: int, n_samples: int, rng: random.Random):
    """Deterministic document indices, cycling over all docs when n_docs < n_samples."""
    out = []
    passes = [list(range(n_docs)) for _ in range(max(1, math.ceil(n_samples / n_docs)))]
    for p in passes:
        rng.shuffle(p)
        out.extend(p)
    return out[:n_samples]


def time_latency(doc_recs: list[list[tuple]], fn, n_samples: int, rng: random.Random) -> dict:
    n_docs = len(doc_recs)
    idxs = query_doc_indices(n_docs, n_samples, rng)
    # warm-up (not recorded)
    for i in idxs[:min(20, len(idxs))]:
        fn(doc_recs[i])
    samples = []
    for i in idxs:
        t0 = time.perf_counter_ns()
        fn(doc_recs[i])
        samples.append((time.perf_counter_ns() - t0) / 1_000_000.0)
    return latency_stats(samples)


def normalize_only(doc_recs: list[tuple]) -> None:
    for _doc, _sid, raw, _canon, _dg, _tg in doc_recs:
        rec = canonical_open_invariants(raw)
        canonical_digest(rec)


def mac_verify_doc(doc_recs: list[tuple], tag_index: dict, tamper: bool = False) -> bool:
    hits = 0
    for j, (_doc, sid, raw, _canon, _dg, _tg) in enumerate(doc_recs):
        rec = dict(raw)
        if tamper and j == 0:
            rec["polarity"] = "negative" if rec.get("polarity") == "positive" else "positive"
        norm = canonical_open_invariants(rec)
        dg = canonical_digest(norm)
        exp = tag32(dg, sid)
        if hmac.compare_digest(exp, tag_index[sid]):
            hits += 1
    return hits >= DOC_THRESHOLD


def sentence_tamper_rejected(doc_recs: list[tuple], tag_index: dict) -> bool:
    """Flip one sentence's polarity and return True iff its tag fails."""
    _doc, sid, raw, _canon, _dg, _tg = doc_recs[0]
    rec = dict(raw)
    rec["polarity"] = "negative" if rec.get("polarity") == "positive" else "positive"
    dg = canonical_digest(canonical_open_invariants(rec))
    return not hmac.compare_digest(tag32(dg, sid), tag_index[sid])


def idfree_lookup_doc(doc_recs: list[tuple], digest_index: dict) -> bool:
    counts = defaultdict(int)
    for _doc, _sid, raw, _canon, _dg, _tg in doc_recs:
        norm = canonical_open_invariants(raw)
        dg = canonical_digest(norm)
        for rd in digest_index.get(dg, ()):
            counts[rd] += 1
    return any(v >= DOC_THRESHOLD for v in counts.values())


def storage_stats(recs: list[tuple]) -> dict:
    full_rows = []
    addr_rows = []
    for doc_id, sent_id, _raw, _canon, dg, tg in recs:
        full_rows.append(json.dumps(
            {"doc": doc_id, "sent": sent_id, "contract": CONTRACT,
             "digest": dg.hex(), "tag": tg.hex()},
            separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        addr_rows.append(json.dumps(
            {"doc": doc_id, "sent": sent_id, "contract": CONTRACT, "tag": tg.hex()},
            separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    n = len(recs)
    full_blob = b"\n".join(full_rows)
    addr_blob = b"\n".join(addr_rows)
    full_z = zlib.compress(full_blob, 9)
    addr_z = zlib.compress(addr_blob, 9)
    full_per_rec_z = sum(len(zlib.compress(r, 9)) for r in full_rows) / n
    addr_per_rec_z = sum(len(zlib.compress(r, 9)) for r in addr_rows) / n
    return {
        "n_records": n,
        # full ledger record: digest (needed for id-free index) + 32-bit tag
        "full_record_json_bytes_per_record": round(sum(len(r) for r in full_rows) / n, 2),
        "full_ledger_json_total_bytes": len(full_blob),
        "full_record_zlib9_ledger_bytes_per_record": round(len(full_z) / n, 2),
        "full_record_zlib9_ledger_total_bytes": len(full_z),
        "full_record_zlib9_per_record_bytes": round(full_per_rec_z, 2),
        # id-addressed tag-only record (no digest stored)
        "tag_only_json_bytes_per_record": round(sum(len(r) for r in addr_rows) / n, 2),
        "tag_only_ledger_json_total_bytes": len(addr_blob),
        "tag_only_zlib9_ledger_bytes_per_record": round(len(addr_z) / n, 2),
        "tag_only_zlib9_ledger_total_bytes": len(addr_z),
        "tag_only_zlib9_per_record_bytes": round(addr_per_rec_z, 2),
    }


def gpu_extraction_throughput() -> dict:
    """Committed realdoc_2b run-record facts converted to throughput.

    Primary measurement: resumed GPU extraction block (2026-12-27 18:43:54 KST
    start, about 7 h 08 min on Kaggle T4x2, 696 remaining batches = 4,166
    sentences; RUN_RECORD.md section 2 item 3 and realdoc_2b.md).  The total
    7,070-row extraction file aggregates three phases (12 h batch-limit phase
    + 14 min single-GPU continuation + 7 h 08 min resumed phase) and is not
    divided by the 7 h 08 min alone.
    """
    duration_s = 7 * 3600 + 8 * 60          # 25,680 s (about 7 h 08 min)
    rows = 4166
    batches = 696
    gpus = 2
    docs = rows / DOC_LEN
    res = {
        "source": "paper/results/realdoc_2b/RUN_RECORD.md + realdoc_2b.md",
        "measured_phase": "resumed extraction, 2026-12-27 18:43:54 KST start",
        "duration_s": duration_s,
        "duration_h": round(duration_s / 3600, 4),
        "sentences": rows,
        "batches": batches,
        "sentences_per_batch": round(rows / batches, 3),
        "gpus": gpus,
        "gpu_type": "NVIDIA T4",
        "documents_at_10_sentences": docs,
        "rows_per_s": round(rows / duration_s, 4),
        "rows_per_h": round(rows / duration_s * 3600, 2),
        "docs_per_h": round(docs / (duration_s / 3600), 2),
        "sec_per_doc": round(duration_s / docs, 2),
        "gpu_sec_per_doc": round(duration_s * gpus / docs, 2),
        "docs_per_gpu_h": round(docs / ((duration_s / 3600) * gpus), 2),
        "note": ("The 7,070-row extraction file (6,160 X1' + 910 X2') aggregates three phases; "
                 "7,070 rows over 7 h 08 min alone would be 99.1 docs/h, which is NOT used "
                 "because only the 4,166 resumed rows were produced in that phase."),
    }
    # Secondary measured phase: single-GPU continuation 09:57 -> 10:11 (+33 batches, +198 rows)
    d2 = 14 * 60
    r2 = 198
    res["single_gpu_continuation"] = {
        "source": "RUN_RECORD.md section 2 item 2 (09:57 -> 10:11 KST, 33 batches, +198 rows)",
        "duration_s": d2, "rows": r2, "batches": 33, "gpus": 1,
        "rows_per_s": round(r2 / d2, 4),
        "docs_per_h": round((r2 / DOC_LEN) / (d2 / 3600), 2),
        "sec_per_doc": round(d2 / (r2 / DOC_LEN), 2),
    }
    res["file_total_extraction_rows"] = 7070
    return res


def cloud_cost_reference(gpu: dict) -> dict:
    assumed = 0.50  # USD per T4 GPU-hour, PUBLIC-LIST-PRICE REFERENCE ASSUMPTION
    gpu_h_per_doc = gpu["gpu_sec_per_doc"] / 3600.0
    return {
        "label": "ASSUMPTION — reference illustration only, NOT a measured bill",
        "assumed_usd_per_t4_gpu_hour": assumed,
        "measured_gpu_hours_per_doc": round(gpu_h_per_doc, 5),
        "illustrative_usd_per_doc": round(gpu_h_per_doc * assumed, 4),
        "illustrative_usd_per_100k_docs": round(gpu_h_per_doc * assumed * 100000, 1),
        "note": ("Measured input is the 123.2 GPU-sec/doc T4x2 extraction phase "
                 "from the committed run record; the $0.50/T4-GPU-hour price is an "
                 "assumption for illustration (provider on-demand prices vary)."),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "r24_cost_benchmark"))
    ap.add_argument("--sizes", default=",".join(str(x) for x in DEFAULT_SIZES))
    ap.add_argument("--samples", type=int, default=1000)
    args = ap.parse_args()
    out_prefix = Path(args.out)
    sizes = [int(x) for x in args.sizes.split(",") if x.strip()]
    pool = load_pool()
    if len(pool) != 1200:
        raise SystemExit(f"expected 1,200 clean X1' records, found {len(pool)}")

    result = {
        "config": {
            "script": "code/scripts/eval_r24_cost_benchmark.py",
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "seed": SEED,
            "contract": CONTRACT,
            "fields": FIELDS,
            "doc_len_sentences": DOC_LEN,
            "doc_threshold": DOC_THRESHOLD,
            "tag_bits": 32,
            "samples_per_size": args.samples,
            "ledger_source": ("paper/results/realdoc_2b/runs/05_extractions.jsonl "
                              "(1,200 X1' clean raw extraction records)"),
            "uniqueness_construction": ("raw agent field gets deterministic suffix 'q<base26(i)>x' "
                                        "(ends in x so the light plural stemmer never alters it) "
                                        "before normalization so each of 100,000 ledger records has a "
                                        "unique core6 digest; all other fields are committed values"),
            "key_sha256_prefix": hashlib.sha256(KEY).hexdigest()[:16],
            "note": "Wall-clock timings are machine-dependent; deterministic counts/sizes are exact.",
        },
        "by_ledger_size": {},
        "gpu_extraction_throughput": gpu_extraction_throughput(),
    }
    result["cloud_cost_reference"] = cloud_cost_reference(result["gpu_extraction_throughput"])

    for n in sizes:
        t_build0 = time.perf_counter()
        recs, tag_index, digest_index = build_ledger(n, pool)
        build_ms = (time.perf_counter() - t_build0) * 1000.0
        n_docs = n // DOC_LEN
        doc_recs = [recs[i * DOC_LEN:(i + 1) * DOC_LEN] for i in range(n_docs)]
        # Bucket statistics of the digest index
        bucket_sizes = [len(v) for v in digest_index.values()]
        rng = random.Random(SEED + n)
        norm_stats = time_latency(doc_recs, normalize_only, args.samples, rng)
        verify_stats = time_latency(doc_recs, lambda d: mac_verify_doc(d, tag_index), args.samples, rng)
        idfree_stats = time_latency(doc_recs, lambda d: idfree_lookup_doc(d, digest_index), args.samples, rng)

        # correctness checks on a deterministic sample of up to 200 docs
        check_rng = random.Random(SEED + 17)
        check_docs = check_rng.sample(range(n_docs), min(200, n_docs))
        mac_ok = sum(1 for i in check_docs if mac_verify_doc(doc_recs[i], tag_index))
        idfree_ok = sum(1 for i in check_docs if idfree_lookup_doc(doc_recs[i], digest_index))
        tamper_ok = sum(1 for i in check_docs if sentence_tamper_rejected(doc_recs[i], tag_index))
        tamper_doc_fail = sum(1 for i in check_docs if not mac_verify_doc(doc_recs[i], tag_index, tamper=True))
        result["by_ledger_size"][str(n)] = {
            "records": n,
            "documents": n_docs,
            "index_build_ms": round(build_ms, 2),
            "index_unique_digests": len(digest_index),
            "index_max_bucket": max(bucket_sizes),
            "index_mean_bucket": round(sum(bucket_sizes) / len(bucket_sizes), 3),
            "normalize_digest": norm_stats,
            "typed_predicate_verify_mac_id_addressed": verify_stats,
            "digest_index_lookup_id_free": idfree_stats,
            "storage": storage_stats(recs),
            "correctness": {
                "checked_docs": len(check_docs),
                "mac_doc_attribution_rate": round(mac_ok / len(check_docs), 4),
                "idfree_own_doc_attributed_rate": round(idfree_ok / len(check_docs), 4),
                "single_sentence_tamper_rejected_rate": round(tamper_ok / len(check_docs), 4),
                "one_of_ten_sentence_tampered_doc_still_attributed_rate": round(
                    (len(check_docs) - tamper_doc_fail) / len(check_docs), 4),
            },
        }

    # Summary comparison: verification path vs GPU extraction path
    mid = result["by_ledger_size"].get(str(sizes[-1]), next(iter(result["by_ledger_size"].values())))
    v_ms = mid["typed_predicate_verify_mac_id_addressed"]["p50_ms_per_doc"]
    gpu = result["gpu_extraction_throughput"]
    result["summary"] = {
        "verify_p50_ms_per_doc_at_largest_ledger": v_ms,
        "verify_p95_ms_per_doc_at_largest_ledger": mid["typed_predicate_verify_mac_id_addressed"]["p95_ms_per_doc"],
        "extraction_sec_per_doc_measured": gpu["sec_per_doc"],
        "extraction_over_verify_ratio_at_p50": round((gpu["sec_per_doc"] * 1000.0) / v_ms, 1) if v_ms else None,
        "bottleneck": ("post-hoc LLM IR extraction (61.6 sec/doc on 2x T4); the MAC/typed-predicate "
                       "verification path is sub-millisecond per document"),
    }

    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    out_prefix.with_suffix(".json").write_text(json.dumps(result, indent=1, ensure_ascii=False),
                                                encoding="utf-8")
    write_markdown(result, out_prefix.with_suffix(".md"))
    print(f"[wrote] {out_prefix.with_suffix('.json')}")
    for n in sizes:
        e = result["by_ledger_size"][str(n)]
        print(f"N={n:,} nodes={e['documents']:,} "
              f"verify p50/p95/p99={e['typed_predicate_verify_mac_id_addressed']['p50_ms_per_doc']}/"
              f"{e['typed_predicate_verify_mac_id_addressed']['p95_ms_per_doc']}/"
              f"{e['typed_predicate_verify_mac_id_addressed']['p99_ms_per_doc']} ms/doc "
              f"JSON={e['storage']['full_record_json_bytes_per_record']} B/rec "
              f"zlib9={e['storage']['full_record_zlib9_ledger_bytes_per_record']} B/rec")
    print("GPU extraction:", json.dumps(result["gpu_extraction_throughput"], ensure_ascii=False))
    return 0


def write_markdown(r: dict, path: Path) -> None:
    cfg = r["config"]
    lines = []
    lines.append("# R24 — Local computational-cost benchmark (verification path + extraction throughput)\n")
    lines.append(f"Python {cfg['python']} · {cfg['platform']} · {cfg['cpu_count']} logical CPUs · "
                 f"contract `{cfg['contract']}` · {cfg['doc_len_sentences']} sentences/doc · "
                 f"≥{cfg['doc_threshold']}/{cfg['doc_len_sentences']} document rule · "
                 f"{cfg['samples_per_size']} query-document samples per size.\n")
    lines.append(f"Ledger records are built from the committed {cfg['ledger_source']}; "
                 f"uniqueness: {cfg['uniqueness_construction']}.\n")
    lines.append("\n## 1. Latency and storage by ledger size\n")
    lines.append("| Ledger records | Docs | Index build ms | Normalize+digest p50/p95/p99 (ms/doc) | MAC verify p50/p95/p99 (ms/doc) | Id-free lookup p50/p95/p99 (ms/doc) | JSON B/rec (full / tag-only) | zlib-9 B/rec (full / tag-only) |\n")
    lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    for n in sorted(r["by_ledger_size"], key=int):
        e = r["by_ledger_size"][n]
        nd = e["normalize_digest"]
        vv = e["typed_predicate_verify_mac_id_addressed"]
        il = e["digest_index_lookup_id_free"]
        st = e["storage"]
        lines.append(
            f"| {int(n):,} | {e['documents']:,} | {e['index_build_ms']} | "
            f"{nd['p50_ms_per_doc']}/{nd['p95_ms_per_doc']}/{nd['p99_ms_per_doc']} | "
            f"{vv['p50_ms_per_doc']}/{vv['p95_ms_per_doc']}/{vv['p99_ms_per_doc']} | "
            f"{il['p50_ms_per_doc']}/{il['p95_ms_per_doc']}/{il['p99_ms_per_doc']} | "
            f"{st['full_record_json_bytes_per_record']} / {st['tag_only_json_bytes_per_record']} | "
            f"{st['full_record_zlib9_ledger_bytes_per_record']} / {st['tag_only_zlib9_ledger_bytes_per_record']} |\n")
    lines.append("\n- **Full record** = `{doc, sent, contract, digest(64 hex), tag(8 hex)}` (supports id-free digest lookup). "
                 "**Tag-only record** = `{doc, sent, contract, tag(8 hex)}` (id-addressed MAC ledger).\n")
    lines.append("- zlib-9 is one compressed stream of the whole ledger; per-record zlib-9 is also in the JSON.\n")
    lines.append("\n### Correctness checks (deterministic sample of 200 docs per size)\n")
    for n in sorted(r["by_ledger_size"], key=int):
        c = r["by_ledger_size"][n]["correctness"]
        lines.append(f"- N={int(n):,}: MAC doc attribution {c['mac_doc_attribution_rate']:.3f}, "
                     f"id-free own-doc attribution {c['idfree_own_doc_attributed_rate']:.3f}, "
                     f"single-sentence tamper rejected {c['single_sentence_tamper_rejected_rate']:.3f}, "
                     f"1/10 tampered doc still attributed {c['one_of_ten_sentence_tampered_doc_still_attributed_rate']:.3f}\n")
    lines.append("\n## 2. GPU extraction throughput (committed realdoc_2b run record — measured)\n")
    g = r["gpu_extraction_throughput"]
    lines.append(f"- Resumed phase ({g['measured_phase']}): {g['sentences']:,} sentences in {g['batches']} batches, "
                 f"~{g['duration_h']:.3f} h on {g['gpus']}× {g['gpu_type']} → "
                 f"**{g['sec_per_doc']:.1f} sec/doc**, **{g['docs_per_h']:.1f} docs/h** "
                 f"({g['rows_per_s']:.3f} sentences/s), {g['gpu_sec_per_doc']:.1f} GPU-sec/doc.\n")
    sg = g["single_gpu_continuation"]
    lines.append(f"- Single-GPU continuation ({sg['duration_s']} s, {sg['rows']} rows, 33 batches): "
                 f"{sg['sec_per_doc']:.1f} sec/doc, {sg['docs_per_h']:.1f} docs/h.\n")
    lines.append(f"- Total extraction rows in the file: {g['file_total_extraction_rows']:,} "
                 f"(aggregates three phases; not divided by 7 h 08 min alone).\n")
    lines.append("\n## 3. Reference cloud-price illustration (ASSUMPTION, not a measured bill)\n")
    c = r["cloud_cost_reference"]
    lines.append(f"- Assumed price: ${c['assumed_usd_per_t4_gpu_hour']:.2f}/T4-GPU-hour (public-list-price reference assumption). "
                 f"Measured GPU time: {c['measured_gpu_hours_per_doc']:.4f} GPU-h/doc → "
                 f"≈${c['illustrative_usd_per_doc']:.4f}/doc (≈${c['illustrative_usd_per_100k_docs']:,.0f} per 100k docs).\n")
    lines.append("\n## 4. Verification vs extraction\n")
    s = r["summary"]
    lines.append(f"- Largest ledger N: MAC verify p50 {s['verify_p50_ms_per_doc_at_largest_ledger']} ms/doc "
                 f"(p95 {s['verify_p95_ms_per_doc_at_largest_ledger']}), vs measured extraction "
                 f"{s['extraction_sec_per_doc_measured']} sec/doc → extraction is "
                 f"~{s['extraction_over_verify_ratio_at_p50']:,.0f}× slower (bottleneck: {s['bottleneck']}).\n")
    path.write_text("".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
