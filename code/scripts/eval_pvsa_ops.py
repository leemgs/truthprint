#!/usr/bin/env python3
"""PVSA operational-cost probes: compact evidence, minimal full disclosure, batch signing, splicing.

Offline, deterministic except for the measured timings.  Reads only the committed
closed-domain facts (``paper/results/realmt_b2/01_source_items.jsonl``).

Reports
  1. Evidence size for a 16-sentence core6 document:
       JSON evidence            (baseline, 57.6 KB)
       packed binary evidence   (Pvsa.pack_evidence: raw bytes, varints, side bitmasks)
       + zlib level 9
       minimal full-disclosure  (salts only, no Merkle paths; Pvsa.full_disclosure_minimal)
     plus verification latency (ms per document) for each encoding.
  2. Batch signing: one Ed25519 signature over a Merkle root of 100 document roots
     (``attest_batch`` / ``verify_batch``) vs 100 per-record signatures.
  3. Splicing / cross-document sentence-mixing attacks, each repeated over 16
     sentence positions: cross-document evidence, relabelled cross-document
     evidence, sentence substitution, leaf-index swap, path swap, value swap,
     minimal-proof salt substitution, and ledger entry replay.
"""
from __future__ import annotations

import argparse
import copy
import json
import time
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from truthprint import pvsa  # noqa: E402
from truthprint.multilingual import FIELDS  # noqa: E402

NONCE = b"\x11" * 16
KEY_SEED = bytes(range(1, 33))


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _facts(folder: Path) -> list[dict]:
    out = []
    for r in _jsonl(folder / "01_source_items.jsonl"):
        for f in r["facts"]:
            out.append({k: f[k] for k in FIELDS})
    return out


def _doc(sk, doc_id: str, facts: list[dict], offset: int, contract: str = "core6"):
    fields = pvsa.PVSA_CONTRACTS[contract]
    sents = [(f"{doc_id}-s{j + 1}", {k: facts[(offset + j) % len(facts)][k] for k in fields})
             for j in range(16)]
    rec, wit = pvsa.attest_document(sk, doc_id, contract, sents, NONCE,
                                    salt_seed=bytes.fromhex(doc_id.encode("ascii").hex()[:64].ljust(64, "0"))[:16])
    return rec, wit, sents


def _ms(fn, reps: int = 10) -> float:
    t0 = time.perf_counter()
    for _ in range(reps):
        fn()
    return (time.perf_counter() - t0) / reps * 1000.0


def evaluate(folder: Path) -> dict:
    facts = _facts(folder)
    sk = pvsa.keygen(seed=KEY_SEED)
    pub = sk.public

    rec, wit, sents = _doc(sk, "size-doc", facts, 0)
    ext = {sid: inv for sid, inv in sents}
    ev_full = pvsa.make_evidence(rec, wit)
    ev_cat4 = pvsa.make_evidence(rec, wit, fields=pvsa.PVSA_CONTRACTS["cat4"])
    blob_full = pvsa.pack_evidence(ev_full)
    blob_cat4 = pvsa.pack_evidence(ev_cat4)
    z_full = zlib.compress(blob_full, 9)
    z_cat4 = zlib.compress(blob_cat4, 9)
    ev_min = pvsa.full_disclosure_minimal(rec, wit)
    blob_min = pvsa.pack_minimal(ev_min)

    j_full = len(json.dumps(ev_full, separators=(",", ":")))
    j_cat4 = len(json.dumps(ev_cat4, separators=(",", ":")))
    j_min = len(json.dumps(ev_min, separators=(",", ":")))

    unpacked_full = pvsa.unpack_evidence(blob_full)
    v_full_json = pvsa.verify_document(rec, pub, ev_full, ext)
    v_full_bin = pvsa.verify_document(rec, pub, unpacked_full, ext)
    v_full_z = pvsa.verify_document(rec, pub, pvsa.unpack_evidence(zlib.decompress(z_full)), ext)
    v_min = pvsa.verify_full_disclosure(rec, pub, pvsa.unpack_minimal(blob_min), ext)

    def verify_json():
        pvsa.verify_document(rec, pub, ev_full, ext, backend="pure")

    def verify_bin():
        pvsa.verify_document(rec, pub, unpacked_full, ext, backend="pure")

    def verify_min():
        pvsa.verify_full_disclosure(rec, pub, ev_min, ext, backend="pure")

    compression = {
        "n_sentences": 16, "contract": "core6",
        "record_json_bytes": len(json.dumps(rec, separators=(",", ":"))),
        "full_json_bytes": j_full,
        "full_binary_bytes": len(blob_full),
        "full_binary_zlib_bytes": len(z_full),
        "cat4_json_bytes": j_cat4,
        "cat4_binary_bytes": len(blob_cat4),
        "cat4_binary_zlib_bytes": len(z_cat4),
        "minimal_json_bytes": j_min,
        "minimal_binary_bytes": len(blob_min),
        "reduction_full_binary": round(j_full / len(blob_full), 2),
        "reduction_full_binary_zlib": round(j_full / len(z_full), 2),
        "reduction_minimal_binary": round(j_full / len(blob_min), 2),
        "reduction_cat4_binary_zlib": round(j_cat4 / len(z_cat4), 2),
        "verify_ok": {
            "json": bool(v_full_json["attributed"]),
            "binary": bool(v_full_bin["attributed"]) and v_full_bin["accepted"] == 16,
            "binary_zlib": bool(v_full_z["attributed"]),
            "minimal": bool(v_min["root_ok"] and v_min["attributed"]),
        },
        "verify_ms": {
            "json": round(_ms(verify_json), 3),
            "binary": round(_ms(verify_bin), 3),
            "minimal": round(_ms(verify_min), 3),
        },
    }

    # ---- batch signing over 100 document roots
    n_batch = 100
    docs = [_doc(sk, f"batch-{i:03d}", facts, (i * 16) % len(facts)) for i in range(n_batch)]
    records = [d[0] for d in docs]
    batch = pvsa.attest_batch(sk, records, NONCE)
    batch_ok = pvsa.verify_batch(batch, records, pub)
    swapped = list(records)
    swapped[0], swapped[1] = swapped[1], swapped[0]
    batch_swap_rejected = not pvsa.verify_batch(batch, swapped, pub)
    bad = copy.deepcopy(records)
    bad[0]["doc_root"] = "00" * 32
    batch_tamper_rejected = not pvsa.verify_batch(batch, bad, pub)
    batch_record_bytes = len(json.dumps(batch, separators=(",", ":")))
    # per-doc signature footprint: 100 separate signatures vs one batch record (no per-doc signatures)
    per_record_records = [{k: v for k, v in r.items() if k != "signature"} for r in records]
    no_sig_bytes = sum(len(json.dumps(r, separators=(",", ":"))) for r in per_record_records)
    with_sig_bytes = sum(len(json.dumps(r, separators=(",", ":"))) for r in records)
    batch_total = no_sig_bytes + batch_record_bytes
    batch = {
        "n_docs": n_batch,
        "batch_valid": batch_ok,
        "reorder_rejected": batch_swap_rejected,
        "root_tamper_rejected": batch_tamper_rejected,
        "single_signature_bytes": 64,
        "individual_signature_bytes_100_docs": 100 * 64,
        "batch_record_bytes": batch_record_bytes,
        "batch_signature_bytes_per_doc": round(batch_record_bytes / n_batch, 1),
        "records_bytes_without_signatures": no_sig_bytes,
        "records_bytes_with_signatures": with_sig_bytes,
        "records_plus_batch_bytes": batch_total,
        "saved_bytes": with_sig_bytes - batch_total,
        "saved_share": round((with_sig_bytes - batch_total) / with_sig_bytes, 4),
    }

    # ---- splicing probes
    recA, witA, sA = _doc(sk, "doc-A", facts, 0)
    recB, witB, sB = _doc(sk, "doc-B", facts, 32)
    extA = {sid: inv for sid, inv in sA}
    extB = {sid: inv for sid, inv in sB}
    evA = pvsa.make_evidence(recA, witA)
    evB = pvsa.make_evidence(recB, witB)
    minA = pvsa.full_disclosure_minimal(recA, witA)
    minB = pvsa.full_disclosure_minimal(recB, witB)
    sidA = [s for s, _ in sA]
    sidB = [s for s, _ in sB]
    probes = []

    def add(name: str, rejected_all: bool, total: int, rejected: int) -> None:
        probes.append({"name": name, "rejected": rejected_all, "rejected_count": rejected, "total": total})

    # 1. cross-document evidence (record A + evidence B as is)
    r = pvsa.verify_document(recA, pub, evB, extB)
    add("cross_document_evidence", not r["attributed"] and r["accepted"] == 0, 1, int(not r["attributed"]))
    # 2. relabel evidence B's doc_id/contract to A, keep B sentences/salts
    e = copy.deepcopy(evB)
    e["doc_id"], e["contract"] = recA["doc_id"], recA["contract"]
    r = pvsa.verify_document(recA, pub, e, extB)
    add("cross_document_relabelled", not r["attributed"] and r["accepted"] == 0, 1, int(not r["attributed"]))
    # 3. sentence substitution: for each sentence position i, put B's proof (relabelled to A's sent_id) into A's evidence
    rej = 0
    for i in range(16):
        e = copy.deepcopy(evA)
        stolen = copy.deepcopy(evB["sentences"][sidB[i]])
        for it in stolen:
            it["sent_id"] = sidA[i]
        e["sentences"][sidA[i]] = stolen
        ext = dict(extA)
        ext[sidA[i]] = extB[sidB[i]]
        r = pvsa.verify_document(recA, pub, e, ext)
        rej += int(not r["sentence_flags"].get(sidA[i], False))
    add("sentence_substitution", rej == 16, 16, rej)
    # 4. path-side flip: the Merkle position is bound by the sibling sides, not by
    #    the informational leaf_index field (swapping leaf_index alone leaves leaf and
    #    path intact, so verification still holds; flipping one side is the attack)
    e0 = copy.deepcopy(evA)
    for it in e0["sentences"][sidA[0]]:
        it["leaf_index"] = 999999
    leaf_index_ignored = bool(pvsa.verify_document(recA, pub, e0, extA)["attributed"])
    rej = 0
    for i in range(16):
        e = copy.deepcopy(evA)
        for it in e["sentences"][sidA[i]]:
            path = it["path"]
            side0 = path[-1][1]
            path[-1][1] = "L" if side0 == "R" else "R"
        r = pvsa.verify_document(recA, pub, e, extA)
        rej += int(not r["sentence_flags"].get(sidA[i], False))
    add("path_side_flip", rej == 16, 16, rej)
    # 5. path swap between two sentences (item keeps own sent_id/salt, path from the other sentence)
    rej = 0
    for i in range(16):
        j = (i + 1) % 16
        e = copy.deepcopy(evA)
        for it in e["sentences"][sidA[i]]:
            other = next(x for x in evA["sentences"][sidA[j]] if x["field"] == it["field"])
            it["path"], it["leaf_index"] = other["path"], other["leaf_index"]
        r = pvsa.verify_document(recA, pub, e, extA)
        rej += int(not r["sentence_flags"].get(sidA[i], False))
    add("merkle_path_swap", rej == 16, 16, rej)
    # 6. value swap: claims sentence i's text is sentence j's fact (same doc)
    rej = 0
    for i in range(16):
        j = (i + 1) % 16
        ext = dict(extA)
        ext[sidA[i]] = extA[sidA[j]]
        r = pvsa.verify_document(recA, pub, evA, ext)
        rej += int(not r["sentence_flags"].get(sidA[i], False))
    add("value_swap", rej == 16, 16, rej)
    # 7. minimal-proof salt substitution: A's salts with sentence i taken from B
    rej = 0
    for i in range(16):
        m = copy.deepcopy(minA)
        m["salts"][sidA[i]] = minB["salts"][sidB[i]]
        r = pvsa.verify_full_disclosure(recA, pub, m, extA)
        rej += int(not r["root_ok"])
    add("minimal_salt_substitution", rej == 16, 16, rej)
    # 8. minimal-proof sentence reordering (swap two sentences' salts)
    rej = 0
    for i in range(16):
        j = (i + 1) % 16
        m = copy.deepcopy(minA)
        order = list(m["salts"].keys())
        si, sj = sidA[i], sidA[j]
        sa_i, sa_j = m["salts"][si], m["salts"][sj]
        new_salts = {}
        for k in order:
            if k == si:
                new_salts[k] = sa_j
            elif k == sj:
                new_salts[k] = sa_i
            else:
                new_salts[k] = m["salts"][k]
        m["salts"] = new_salts
        r = pvsa.verify_full_disclosure(recA, pub, m, extA)
        rej += int(not r["root_ok"])
    add("minimal_sentence_swap", rej == 16, 16, rej)
    # 9. ledger replay: swap two signed records in the chain / replace one with the other doc
    chain = [recA, recB]
    head = pvsa.ledger_head(chain)
    keys = {sk.key_id: pub}
    chain_ok = pvsa.verify_ledger(chain, keys, expected_head=head)
    replayed = [recB, recA]
    replay_rejected = not pvsa.verify_ledger(replayed, keys, expected_head=head)
    replaced = [recB, recB]
    replace_rejected = not pvsa.verify_ledger(replaced, keys, expected_head=head)
    add("ledger_reorder_replay", (not replay_rejected) is False and (not replace_rejected) is False, 2,
        int(replay_rejected) + int(replace_rejected))

    splicing = {
        "probes": probes,
        "total": sum(p["total"] for p in probes),
        "rejected": sum(p["rejected_count"] for p in probes),
        "all_rejected": all(p["rejected"] for p in probes),
        "ledger_chain_valid": chain_ok,
        "leaf_index_field_is_informational": leaf_index_ignored,
    }
    return {"compression": compression, "batch": batch, "splicing": splicing}


def render(res: dict) -> str:
    c, b, s = res["compression"], res["batch"], res["splicing"]
    L = ["# PVSA operational costs: compact evidence, batch signing, splicing probes", ""]
    L += ["## 1. Evidence size and verification latency (16 sentences, core6)", "",
          "| encoding | bytes | reduction vs JSON | verify ok | verify ms/doc |",
          "|---|---:|---:|---|---:|",
          f"| JSON evidence (baseline) | {c['full_json_bytes']} | 1.00x | {c['verify_ok']['json']} | {c['verify_ms']['json']:.3f} |",
          f"| packed binary (`pack_evidence`) | {c['full_binary_bytes']} | {c['reduction_full_binary']:.2f}x | {c['verify_ok']['binary']} | {c['verify_ms']['binary']:.3f} |",
          f"| packed binary + zlib-9 | {c['full_binary_zlib_bytes']} | {c['reduction_full_binary_zlib']:.2f}x | {c['verify_ok']['binary_zlib']} | - |",
          f"| minimal full disclosure (salts only) | {c['minimal_binary_bytes']} | {c['reduction_minimal_binary']:.2f}x | {c['verify_ok']['minimal']} | {c['verify_ms']['minimal']:.3f} |",
          "",
          f"cat4 selective disclosure: JSON {c['cat4_json_bytes']} B -> binary {c['cat4_binary_bytes']} B -> zlib {c['cat4_binary_zlib_bytes']} B ({c['reduction_cat4_binary_zlib']:.2f}x). "
          f"Record JSON size: {c['record_json_bytes']} B.",
          "", "## 2. Batch signing (one Ed25519 signature over 100 document roots)", "",
          f"- batch valid: {b['batch_valid']}; reorder rejected: {b['reorder_rejected']}; root tamper rejected: {b['root_tamper_rejected']}",
          f"- individual signatures: {b['individual_signature_bytes_100_docs']} B; batch record: {b['batch_record_bytes']} B ({b['batch_signature_bytes_per_doc']} B/doc)",
          f"- records with 100 signatures: {b['records_bytes_with_signatures']} B; records without + batch record: {b['records_plus_batch_bytes']} B; saved {b['saved_bytes']} B ({100 * b['saved_share']:.2f}%)",
          "", "## 3. Splicing / cross-document sentence-mixing probes", "",
          "| attack | rejected | rejected/total |", "|---|---|---:|"]
    for p in s["probes"]:
        L.append(f"| {p['name']} | {p['rejected']} | {p['rejected_count']}/{p['total']} |")
    L += ["", f"Total rejected: {s['rejected']}/{s['total']}; all rejected: {s['all_rejected']}; ledger chain valid: {s['ledger_chain_valid']}.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=str(ROOT.parent / "paper" / "results" / "realmt_b2"))
    ap.add_argument("--out", default=str(ROOT.parent / "paper" / "results" / "pvsa_ops"))
    args = ap.parse_args()
    res = evaluate(Path(args.folder))
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    out.with_suffix(".md").write_text(render(res), encoding="utf-8")
    print(render(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
