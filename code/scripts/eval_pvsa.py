#!/usr/bin/env python3
"""Publicly Verifiable Semantic Attestation (PVSA): protocol evaluation.

Measures, from committed data only (no network, no model calls):

1. **End-to-end public verification on the real-MT corpus.**  Each of the 50
   documents of ``realmt_b2`` is attested with per-field salted commitments
   in a Merkle tree and one Ed25519 signature.  Re-extracted translation
   fields are verified through Merkle inclusion paths by a verifier holding
   only the public key.  Sentence TPR, document attribution, tamper
   rejection and false positives are recomputed for core6/robust7/full9 and
   compared with the committed MAC ledger run (``provenance_realmt.json``);
   the sentence-level verdict agreement between MAC and PVSA is counted over
   all 14,400 (contract, translation) pairs.
2. **Selective disclosure.**  From the same core6 records only the cat4
   category tier is disclosed (salts + paths); entity fields stay hidden and
   the category-tier verdict is measured.  Collision floors ``f_S`` of
   disclosed subsets are measured from the 800 gold records.
3. **Security probes.**  Nine tampering/forging attempts (wrong key, altered
   signature, root, doc id, nonce, salt, value, path, ledger reorder) are run
   against the protocol and must all be rejected.
4. **Benchmarks.**  Wall-clock timings of HMAC-SHA256 (32-bit tag), pure
   Python Ed25519, the optional ``cryptography`` backend, Merkle construction,
   inclusion-proof verification, document attestation and public
   verification, plus exact proof/evidence sizes.  Timings are machine
   dependent; they are recorded with the interpreter/back-end used.

Outputs ``paper/results/pvsa.json`` and ``pvsa.md``.

Usage:
    python3 scripts/eval_pvsa.py [--folder ../paper/results/realmt_b2]
        [--out ../paper/results/pvsa] [--no-bench]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import hmac
import importlib.util
import json
import platform
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from truthprint import pvsa  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.provenance import (CONTRACTS, authenticate,  # noqa: E402
                                   document_attribution, register_tag)
from truthprint.stats import wilson_ci  # noqa: E402

REFERENCE_KEY = b"truthprint-challenge-key-01234567"[:32]
NONCE = b"prov-nonce-01"
TAG_BITS = 32
PVSA_NONCE = b"pvsa-eval-nonce-01"
CONTRACT_ORDER = ["core6", "robust7", "full9"]
CONDS = ["ko", "hi", "zh", "ar", "de", "rt"]
LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
KEY_SEED = hashlib.sha256(b"truthprint-pvsa-eval-key-2026").digest()


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _tamper(inv: dict, fields: list[str], rng: random.Random) -> dict:
    """Same meaning-altering edit generator as eval_provenance.py."""
    alts = {
        "polarity": ["positive", "negative"],
        "time_dir": ["previous", "following"],
        "modality": ["asserted", "necessary", "possible"],
        "attribution": ["none", "report", "vendor"],
        "predicate": ["FIX", "BREAK"],
        "agent": ["the developer", "the engineer", "the operator", "the analyst"],
        "quantity": [1, 2, 3, 5, 8],
        "patient": ["server error", "memory leak", "config drift", "cache miss"],
        "causation": ["none", "cause", "purpose"],
    }
    f = rng.choice([x for x in fields if x in alts])
    cur = inv.get(f)
    choices = [v for v in alts[f] if v != cur] or alts[f]
    out = dict(inv)
    out[f] = rng.choice(choices)
    return out


def _salt_seed(label: str) -> bytes:
    return hashlib.sha256(b"truthprint-pvsa-salt:" + label.encode("utf-8")).digest()


def _collision(facts: list[dict], fields: list[str]) -> dict:
    n = len(facts)
    keys = Counter(tuple(f.get(x) for x in fields) for f in facts)
    joint = sum(c * (c - 1) for c in keys.values()) / (n * (n - 1))
    import math
    return {
        "n": n,
        "distinct": len(keys),
        "collision_prob_unbiased": joint,
        "H2_bits": -math.log2(joint) if joint > 0 else None,
    }


def _floor_table(closed_facts: list[dict], semantic_fp: dict, floor_refine: dict) -> dict:
    """Acceptance floors: MAC tag term 2^-32 vs PVSA signature security."""
    rows = {}
    # closed domain: cat4 computed from gold; core6/robust7/full9 from semantic_fp
    closed = {
        "cat4": _collision(closed_facts, pvsa.PVSA_CONTRACTS["cat4"]),
    }
    for name in ("core6", "robust7", "full9"):
        blk = semantic_fp["contracts"][name]
        closed[name] = {"n": closed_facts and len(closed_facts),
                        "distinct": blk["distinct_observed"],
                        "collision_prob_unbiased": blk["collision_prob"],
                        "H2_bits": blk["collision_entropy_bits"]}
    for name, blk in closed.items():
        f = blk["collision_prob_unbiased"]
        rows[f"closed_{name}"] = {
            "floor_f": f, "H2_bits": blk["H2_bits"],
            "mac_tau32_term": 2.0 ** -32,
            "pvsa_lambda128_term": 2.0 ** -128,
            "acceptance_mac_tau32": pvsa.acceptance_probability(f, 32),
            "acceptance_pvsa_lambda128": pvsa.acceptance_probability(f, 128),
            "crossover_bits": pvsa.crossover_bits(f),
        }
    # open domain floors from floor_refine.json (plug-in estimates, as in body)
    od = floor_refine.get("open_domain_bias", {}).get("contracts", {})
    for name in ("cat4", "cat6", "core6", "full9"):
        if name not in od:
            continue
        f = od[name]["plugin_floor"]
        rows[f"open_{name}"] = {
            "floor_f": f,
            "H2_bits": -__import__("math").log2(f) if f > 0 else None,
            "mac_tau32_term": 2.0 ** -32,
            "pvsa_lambda128_term": 2.0 ** -128,
            "acceptance_mac_tau32": pvsa.acceptance_probability(f, 32),
            "acceptance_pvsa_lambda128": pvsa.acceptance_probability(f, 128),
            "crossover_bits": pvsa.crossover_bits(f),
            "corrected_floor_f": od[name].get("corrected_floor"),
        }
    return rows


def evaluate(folder: Path) -> dict:
    """Deterministic PVSA re-scoring of the committed real-MT corpus."""
    items = _jsonl(folder / "01_source_items.jsonl")
    src: dict[str, dict] = {}
    docs: dict[str, list[str]] = {}
    for r in items:
        docs[r["doc_id"]] = []
        for fct in r["facts"]:
            src[fct["sent_id"]] = {k: fct[k] for k in FIELDS}
            docs[r["doc_id"]].append(fct["sent_id"])
    tf = _jsonl(folder / "02_transformations.jsonl")
    obs: dict[str, dict] = {}
    for t in tf:
        cond = t["transform_id"].rsplit("-", 1)[1]
        if cond in LANG and t["sent_id"] in src:
            obs[t["transform_id"]] = extract_invariants(t["output_text"], LANG[cond])

    sk = pvsa.keygen(seed=KEY_SEED)
    all_sents = sorted(src)
    sid_to_doc = {sid: doc for doc, sids in docs.items() for sid in sids}

    rng = random.Random(7)  # identical stream to eval_provenance.evaluate
    out_contracts: dict[str, dict] = {}
    agreement = {"own": [0, 0], "tamper": [0, 0], "fp": [0, 0]}
    ledger_records: list[dict] = []
    selective: dict = {}

    for cname in CONTRACT_ORDER:
        fields = CONTRACTS[cname]
        records, witnesses, evidence = {}, {}, {}
        reg_tags = {}
        for doc, sids in docs.items():
            sentences = [(sid, src[sid]) for sid in sids]
            rec, wit = pvsa.attest_document(sk, doc, cname, sentences, PVSA_NONCE,
                                            salt_seed=_salt_seed(f"doc:{doc}"))
            records[doc] = rec
            witnesses[doc] = wit
            ledger_records.append(rec)
            ev = pvsa.make_evidence(rec, wit)
            for sid, proofs in ev["sentences"].items():
                evidence[sid] = (doc, proofs)
            for sid, _ in sentences:
                reg_tags[sid] = register_tag(REFERENCE_KEY, src[sid], NONCE, sid,
                                             cname, TAG_BITS)

        # First pass: generate tamper values and FP partners in exact order of
        # eval_provenance.py (tamper draw, then other-sentence choice).
        tampered_by_key: dict[tuple[str, str], dict] = {}
        fp_partner: dict[str, str] = {}
        for t in tf:
            cond = t["transform_id"].rsplit("-", 1)[1]
            if cond not in LANG or t["sent_id"] not in src:
                continue
            sid = t["sent_id"]
            tampered_by_key[(cond, sid)] = _tamper(src[sid], fields, rng)
            pool = [s for s in src if s != sid]
            fp_partner[t["transform_id"]] = rng.choice(pool)

        # Tampered records: one per (condition, contract) over the 800 sentences.
        tamper_rec, tamper_ev = {}, {}
        for cond in CONDS:
            sents = [(sid, tampered_by_key[(cond, sid)]) for sid in all_sents]
            rec, wit = pvsa.attest_document(sk, f"tamper-{cname}-{cond}", cname, sents,
                                            PVSA_NONCE,
                                            salt_seed=_salt_seed(f"tamper:{cname}:{cond}"))
            ev = pvsa.make_evidence(rec, wit)
            tamper_rec[cond] = rec
            tamper_ev[cond] = ev["sentences"]

        per = defaultdict(lambda: {"tp": 0, "n": 0, "tamper_rej": 0, "tamper_n": 0,
                                   "fp": 0, "fp_n": 0,
                                   "doc_flags": defaultdict(list)})
        for t in tf:
            cond = t["transform_id"].rsplit("-", 1)[1]
            if cond not in LANG or t["sent_id"] not in src:
                continue
            sid = t["sent_id"]
            o = obs[t["transform_id"]]
            doc = sid_to_doc[sid]
            own_ok = pvsa.check_sentence(records[doc], evidence[sid][1], extracted=o,
                                         required_fields=fields)
            p = per[cond]
            p["tp"] += int(own_ok); p["n"] += 1
            p["doc_flags"][doc].append(own_ok)
            arrangement = agreement["own"]
            arrangement[1] += 1
            mac_ok = authenticate(REFERENCE_KEY, o, NONCE, sid, reg_tags[sid], cname, TAG_BITS)
            arrangement[0] += int(mac_ok == own_ok)

            t_ok = pvsa.check_sentence(tamper_rec[cond], tamper_ev[cond][sid], extracted=o,
                                       required_fields=fields)
            p["tamper_rej"] += int(not t_ok); p["tamper_n"] += 1
            arr = agreement["tamper"]; arr[1] += 1
            ttag = register_tag(REFERENCE_KEY, tampered_by_key[(cond, sid)], NONCE, sid,
                                cname, TAG_BITS)
            mac_t = authenticate(REFERENCE_KEY, o, NONCE, sid, ttag, cname, TAG_BITS)
            arr[0] += int(mac_t == t_ok)

            other = fp_partner[t["transform_id"]]
            f_ok = pvsa.check_sentence(records[sid_to_doc[other]], evidence[other][1],
                                       extracted=o, required_fields=fields)
            p["fp"] += int(f_ok); p["fp_n"] += 1
            arr = agreement["fp"]; arr[1] += 1
            mac_f = authenticate(REFERENCE_KEY, o, NONCE, other, reg_tags[other], cname, TAG_BITS)
            arr[0] += int(mac_f == f_ok)

        conds = {}
        for cond in CONDS:
            p = per[cond]
            doc_ok = sum(1 for flags in p["doc_flags"].values()
                         if document_attribution(flags, 0.5))
            conds[cond] = {
                "lang": LANG[cond],
                "sentence_tpr": wilson_ci(p["tp"], p["n"]),
                "tamper_rejection": wilson_ci(p["tamper_rej"], p["tamper_n"]),
                "document_attribution": wilson_ci(doc_ok, len(p["doc_flags"])),
                "false_positive": wilson_ci(p["fp"], p["fp_n"]),
                "n_sent": p["n"], "n_doc": len(p["doc_flags"]),
            }
        out_contracts[cname] = {"fields": fields, "conditions": conds}

        # Selective disclosure of the cat4 tier from the core6 records.
        if cname == "core6":
            cat4_fields = pvsa.PVSA_CONTRACTS["cat4"]
            sel_ev = {}
            for doc, wit in witnesses.items():
                ev = pvsa.make_evidence(records[doc], wit, fields=cat4_fields)
                for sid, proofs in ev["sentences"].items():
                    sel_ev[sid] = (doc, proofs)
            sel_per = defaultdict(lambda: {"tp": 0, "n": 0, "doc_flags": defaultdict(list)})
            for t in tf:
                cond = t["transform_id"].rsplit("-", 1)[1]
                if cond not in LANG or t["sent_id"] not in src:
                    continue
                sid = t["sent_id"]
                ok = pvsa.check_sentence(records[sid_to_doc[sid]], sel_ev[sid][1],
                                         extracted=obs[t["transform_id"]],
                                         required_fields=cat4_fields)
                sp = sel_per[cond]
                sp["tp"] += int(ok); sp["n"] += 1
                sp["doc_flags"][sid_to_doc[sid]].append(ok)
            selective = {"contract": "core6", "disclosed_fields": cat4_fields,
                         "conditions": {}}
            for cond in CONDS:
                sp = sel_per[cond]
                doc_ok = sum(1 for flags in sp["doc_flags"].values()
                             if document_attribution(flags, 0.5))
                selective["conditions"][cond] = {
                    "sentence_tpr": wilson_ci(sp["tp"], sp["n"]),
                    "document_attribution": wilson_ci(doc_ok, len(sp["doc_flags"])),
                }

    # ledger chain on the 150 signed records (50 docs x 3 contracts)
    head = pvsa.ledger_head(ledger_records)
    keys = {sk.key_id: sk.public}
    ledger_ok = pvsa.verify_ledger(ledger_records, keys, expected_head=head)
    tampered_records = copy.deepcopy(ledger_records)
    tampered_records[10]["doc_id"] = tampered_records[10]["doc_id"] + "-x"
    ledger_tamper_detected = not pvsa.verify_ledger(tampered_records, keys, expected_head=head)
    reordered = list(ledger_records)
    reordered[0], reordered[1] = reordered[1], reordered[0]
    ledger_reorder_detected = not pvsa.verify_ledger(reordered, keys, expected_head=head)

    # Security probes on one miniature document.
    gold = {sid: src[sid] for sid in docs[next(iter(docs))][:2]}
    sids = list(gold)
    mrec, mwit = pvsa.attest_document(sk, "probe", "core6",
                                      [(s, gold[s]) for s in sids], PVSA_NONCE,
                                      salt_seed=_salt_seed("probe"))
    mev = pvsa.make_evidence(mrec, mwit)
    ext = {s: dict(gold[s]) for s in sids}
    probes = []

    def probe(name, fn):
        probes.append({"name": name, "rejected": bool(fn())})

    bad = copy.deepcopy(mrec); bad["signature"] = "00" * 64
    probe("altered_signature", lambda: not pvsa.verify_record(bad, sk.public))
    bad = copy.deepcopy(mrec); bad["doc_root"] = ("00" if bad["doc_root"][:2] != "00" else "11") + bad["doc_root"][2:]
    probe("altered_root", lambda: not pvsa.verify_record(bad, sk.public))
    bad = copy.deepcopy(mrec); bad["doc_id"] = "probe-2"
    probe("altered_doc_id", lambda: not pvsa.verify_record(bad, sk.public))
    bad = copy.deepcopy(mrec); bad["nonce"] = (bytes.fromhex(bad["nonce"]) + b"x").hex()
    probe("altered_nonce", lambda: not pvsa.verify_record(bad, sk.public))
    other = pvsa.keygen(seed=bytes([8] * 32))
    probe("wrong_key", lambda: not pvsa.verify_record(mrec, other.public))
    ev = copy.deepcopy(mev); ev["sentences"][sids[0]][0]["salt"] = "00" * 16
    probe("altered_salt", lambda: not pvsa.check_sentence(mrec, ev["sentences"][sids[0]],
                                                          extracted=ext[sids[0]],
                                                          required_fields=CONTRACTS["core6"]))
    ev = copy.deepcopy(mev); ev["sentences"][sids[0]][0]["path"][0][0] = "ff" * 32
    probe("altered_merkle_path", lambda: not pvsa.check_sentence(
        mrec, ev["sentences"][sids[0]], extracted=ext[sids[0]],
        required_fields=CONTRACTS["core6"]))
    edited = copy.deepcopy(ext)
    edited[sids[0]]["quantity"] = 99
    probe("altered_field_value", lambda: not pvsa.check_sentence(
        mrec, mev["sentences"][sids[0]], extracted=edited[sids[0]],
        required_fields=CONTRACTS["core6"]))
    probe("ledger_reorder", lambda: ledger_reorder_detected)

    closed_facts = list(src.values())
    results = {
        "scheme": pvsa.SCHEME,
        "evaluated_contracts": CONTRACT_ORDER,
        "tag_bits_mac": TAG_BITS,
        "signature_security_bits": 128,
        "key_id": sk.key_id,
        "public_key": sk.public.hex(),
        "contracts": out_contracts,
        "verdict_agreement_mac_vs_pvsa": {
            k: {"agree": v[0], "total": v[1], "rate": v[0] / v[1] if v[1] else None}
            for k, v in agreement.items()
        },
        "selective_disclosure": selective,
        "security_probes": {"total": len(probes),
                            "rejected": sum(1 for p in probes if p["rejected"]),
                            "probes": probes},
        "ledger": {"records": len(ledger_records),
                   "head": head.hex(),
                   "chain_valid": ledger_ok,
                   "tamper_detected": ledger_tamper_detected,
                   "reorder_detected": ledger_reorder_detected},
    }
    return results


def floors(folder: Path) -> dict:
    """Acceptance-floor table and proof-size accounting (deterministic)."""
    items = _jsonl(folder / "01_source_items.jsonl")
    closed_facts = [{k: fct[k] for k in FIELDS} for r in items for fct in r["facts"]]
    res_dir = folder.parent
    semantic_fp = json.loads((res_dir / "semantic_fp.json").read_text(encoding="utf-8"))
    floor_refine = json.loads((res_dir / "floor_refine.json").read_text(encoding="utf-8"))
    table = _floor_table(closed_facts, semantic_fp, floor_refine)

    sk = pvsa.keygen(seed=KEY_SEED)
    sizes = {}
    for cname in ("core6", "full9"):
        fields = pvsa.PVSA_CONTRACTS[cname]
        sents = [(f"D{i:04d}-s{j}", closed_facts[(i * 16 + j) % len(closed_facts)])
                 for i in range(1) for j in range(16)]
        rec, wit = pvsa.attest_document(sk, "size-doc", cname, sents, PVSA_NONCE,
                                        salt_seed=_salt_seed("size"))
        ev_full = pvsa.make_evidence(rec, wit)
        ev_cat4 = pvsa.make_evidence(rec, wit, fields=pvsa.PVSA_CONTRACTS["cat4"])
        leaves = len(sents) * len(fields)
        path = pvsa.merkle_proof([b"\x00" * 32] * leaves, 0)
        sizes[cname] = {
            "n_sentences": 16,
            "n_fields": len(fields),
            "n_leaves": leaves,
            "merkle_depth_first_leaf": len(path),
            "record_bytes_json": len(json.dumps(rec, separators=(",", ":"))),
            "full_evidence_bytes_json": len(json.dumps(ev_full, separators=(",", ":"))),
            "cat4_evidence_bytes_json": len(json.dumps(ev_cat4, separators=(",", ":"))),
            "per_field_proof_bytes": len(path) * 32 + 16 + 2,
            "mac_tags_bytes_32bit": 16 * 4,
            "signature_bytes": 64,
            "salt_bytes": 16,
        }
    return {"floors": table, "sizes": sizes}


def benchmark(reps_sign: int = 15, reps_hmac: int = 2000) -> dict:
    """Measured wall-clock timings on this machine (not deterministic)."""
    sk = pvsa.keygen(seed=KEY_SEED)
    msg = b"truthprint-pvsa benchmark message"
    # HMAC-SHA256 32-bit tag
    t0 = time.perf_counter()
    for _ in range(reps_hmac):
        hmac.new(REFERENCE_KEY, msg, hashlib.sha256).digest()
    hmac_us = (time.perf_counter() - t0) / reps_hmac * 1e6

    def _bench_sign(backend):
        pvsa._sign_raw(sk.seed, msg, backend=backend)
        t0 = time.perf_counter()
        for _ in range(reps_sign):
            sig = pvsa._sign_raw(sk.seed, msg, backend=backend)
        sign_ms = (time.perf_counter() - t0) / reps_sign * 1000
        pvsa._verify_raw(sk.public, msg, sig, backend=backend)
        t0 = time.perf_counter()
        for _ in range(reps_sign):
            assert pvsa._verify_raw(sk.public, msg, sig, backend=backend)
        verify_ms = (time.perf_counter() - t0) / reps_sign * 1000
        return {"sign_ms": sign_ms, "verify_ms": verify_ms}
    backends = {"pure_python": _bench_sign("pure")}
    if pvsa.HAS_CRYPTOGRAPHY:
        backends["cryptography"] = _bench_sign("cryptography")

    # Merkle + PVSA document benchmark on 16 sentences x core6 (96 leaves)
    fields = pvsa.PVSA_CONTRACTS["core6"]
    base = {"polarity": "positive", "quantity": 3, "time_dir": "following",
            "attribution": "report", "predicate": "FIX", "agent": "the developer"}
    sents = [(f"S{i}", dict(base)) for i in range(16)]
    salt_seed = _salt_seed("bench")
    # warm-up
    rec, wit = pvsa.attest_document(sk, "bench", "core6", sents, PVSA_NONCE,
                                    salt_seed=salt_seed, backend="pure")
    ev = pvsa.make_evidence(rec, wit)
    extracted = {sid: dict(base) for sid, _ in sents}
    pvsa.verify_document(rec, sk.public, ev, extracted, backend="pure")

    t0 = time.perf_counter()
    for _ in range(10):
        pvsa.attest_document(sk, "bench", "core6", sents, PVSA_NONCE,
                             salt_seed=salt_seed, backend="pure")
    attest_ms = (time.perf_counter() - t0) / 10 * 1000

    t0 = time.perf_counter()
    for _ in range(10):
        pvsa.make_evidence(rec, wit)
    evidence_ms = (time.perf_counter() - t0) / 10 * 1000

    t0 = time.perf_counter()
    for _ in range(10):
        pvsa.verify_document(rec, sk.public, ev, extracted, backend="pure")
    verify_doc_ms = (time.perf_counter() - t0) / 10 * 1000

    # single inclusion proof verification
    sid = "S0"
    proofs = ev["sentences"][sid]
    t0 = time.perf_counter()
    for _ in range(500):
        pvsa.check_sentence(rec, proofs, extracted=extracted[sid],
                            required_fields=fields)
    check_sentence_us = (time.perf_counter() - t0) / 500 * 1e6

    # Merkle tree construction only (96 leaves)
    leaves = []
    for sid, inv in sents:
        for f in fields:
            leaves.append(pvsa.field_commitment(sid, f, inv[f], pvsa.salt_for(salt_seed, sid, f)))
    t0 = time.perf_counter()
    for _ in range(50):
        pvsa.merkle_root(leaves)
    merkle_us = (time.perf_counter() - t0) / 50 * 1e6

    return {
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cryptography_available": pvsa.HAS_CRYPTOGRAPHY,
        },
        "hmac_sha256_tag32_us": hmac_us,
        "ed25519": backends,
        "merkle_build_96_leaves_us": merkle_us,
        "pvsa_attest_document_core6_16_ms": attest_ms,
        "pvsa_make_evidence_full_ms": evidence_ms,
        "pvsa_verify_document_full_ms": verify_doc_ms,
        "pvsa_check_sentence_core6_6_fields_us": check_sentence_us,
        "probe_sizes": floors_for_sizes(),
    }


def floors_for_sizes() -> dict:
    sk = pvsa.keygen(seed=KEY_SEED)
    base = {"polarity": "positive", "quantity": 3, "time_dir": "following",
            "attribution": "report", "predicate": "FIX", "agent": "the developer"}
    sents = [(f"S{i}", dict(base)) for i in range(16)]
    rec, wit = pvsa.attest_document(sk, "bench", "core6", sents, PVSA_NONCE,
                                    salt_seed=_salt_seed("bench"))
    ev = pvsa.make_evidence(rec, wit)
    return {
        "record_json_bytes": len(json.dumps(rec, separators=(",", ":"))),
        "evidence_json_bytes": len(json.dumps(ev, separators=(",", ":"))),
    }


def _pct(x: float) -> str:
    return f"{x:.3f}"


def render(res: dict, fl: dict, bench: dict | None) -> str:
    L = ["# Publicly Verifiable Semantic Attestation (PVSA): evaluation", "",
         f"Scheme `{res['scheme']}`; Ed25519 key id `{res['key_id']}`; "
         f"MAC tag {res['tag_bits_mac']} bits vs signature security level ~"
         f"2^{{-{res['signature_security_bits']}}}.", ""]
    L += ["## 1. Public verification on the committed real-MT corpus", "",
          "Sentence TPR / document attribution / tamper rejection / false positives "
          "under Merkle + Ed25519 verification (full-contract disclosure), compared "
          "with the committed MAC ledger (`provenance_realmt.json`).", ""]
    for cname in CONTRACT_ORDER:
        L.append(f"### {cname}")
        L.append("")
        L.append("| cond | sentence TPR | doc attribution | tamper rejection | false positive |")
        L.append("|---|---|---|---|---|")
        for cond in CONDS:
            c = res["contracts"][cname]["conditions"][cond]
            L.append(f"| {cond} | {_pct(c['sentence_tpr'][0])} | "
                     f"{_pct(c['document_attribution'][0])} | "
                     f"{_pct(c['tamper_rejection'][0])} | {_pct(c['false_positive'][0])} |")
        L.append("")
    L += ["Verdict agreement MAC vs PVSA (a sentence/verdict pair agrees when both accept "
          "or both reject):", ""]
    for k, v in res["verdict_agreement_mac_vs_pvsa"].items():
        L.append(f"- {k}: {v['agree']}/{v['total']} = {v['rate']:.6f}")
    L += ["", "## 2. Selective disclosure (core6 record, cat4 tier revealed)", "",
          "| cond | cat4 sentence TPR | cat4 document attribution |", "|---|---|---|"]
    for cond in CONDS:
        c = res["selective_disclosure"]["conditions"][cond]
        L.append(f"| {cond} | {_pct(c['sentence_tpr'][0])} | {_pct(c['document_attribution'][0])} |")
    L += ["", "## 3. Security probes", ""]
    L.append(f"{res['security_probes']['rejected']}/{res['security_probes']['total']} "
             "tampering/forging probes rejected:")
    for p in res["security_probes"]["probes"]:
        L.append(f"- {p['name']}: {'rejected' if p['rejected'] else 'ACCEPTED'}")
    L += ["", "## 4. Ledger chain (append-only hash chain over 150 signed records)", "",
          f"- chain valid: {res['ledger']['chain_valid']}; tamper detected: "
          f"{res['ledger']['tamper_detected']}; reorder detected: {res['ledger']['reorder_detected']}",
          f"- head: `{res['ledger']['head']}`", ""]
    L += ["## 5. Acceptance floors: MAC (tau = 32) vs PVSA (lambda = 128)", "",
          "| contract | floor f | H2 bits | a_MAC(32) | a_PVSA(128) | crossover bits |",
          "|---|---|---|---|---|---|"]
    for name, row in fl["floors"].items():
        h2 = "n/a" if row["H2_bits"] is None else f"{row['H2_bits']:.2f}"
        L.append(f"| {name} | {row['floor_f']:.3e} | {h2} | "
                 f"{row['acceptance_mac_tau32']:.3e} | {row['acceptance_pvsa_lambda128']:.3e} | "
                 f"{row['crossover_bits']:.2f} |")
    L += ["", "## 6. Record and evidence sizes (16 sentences, JSON)", "",
          "| contract | leaves | depth | record bytes | full evidence bytes | cat4 evidence bytes | MAC tags (32-bit) |",
          "|---|---|---|---|---|---|---|"]
    for cname, s in fl["sizes"].items():
        L.append(f"| {cname} | {s['n_leaves']} | {s['merkle_depth_first_leaf']} | "
                 f"{s['record_bytes_json']} | {s['full_evidence_bytes_json']} | "
                 f"{s['cat4_evidence_bytes_json']} | {s['mac_tags_bytes_32bit']} |")
    if bench:
        L += ["", "## 7. Measured timings (this machine; not a deterministic gate)", "",
              f"- Python {bench['environment']['python']}, {bench['environment']['platform']}",
              f"- HMAC-SHA256 32-bit tag: {bench['hmac_sha256_tag32_us']:.2f} us/op",
              f"- Merkle root, 96 leaves: {bench['merkle_build_96_leaves_us']:.1f} us",
              f"- PVSA attest 16 sentences (core6): {bench['pvsa_attest_document_core6_16_ms']:.2f} ms",
              f"- PVSA make_evidence full: {bench['pvsa_make_evidence_full_ms']:.2f} ms",
              f"- PVSA verify_document full (signature + 16 sentences x 6 fields): "
              f"{bench['pvsa_verify_document_full_ms']:.2f} ms",
              f"- check_sentence (6 fields, 7-deep paths): "
              f"{bench['pvsa_check_sentence_core6_6_fields_us']:.1f} us"]
        for bname, b in bench["ed25519"].items():
            L.append(f"- Ed25519 {bname}: sign {b['sign_ms']:.2f} ms, verify {b['verify_ms']:.2f} ms")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=str(ROOT.parent / "paper" / "results" / "realmt_b2"))
    ap.add_argument("--out", default=str(ROOT.parent / "paper" / "results" / "pvsa"))
    ap.add_argument("--no-bench", action="store_true")
    args = ap.parse_args()
    folder = Path(args.folder)
    res = evaluate(folder)
    fl = floors(folder)
    bench = None if args.no_bench else benchmark()
    payload = {"results": res, "floors": fl}
    if bench is not None:
        payload["timings"] = bench
    out_base = Path(args.out)
    out_base.with_suffix(".json").write_text(
        json.dumps(payload, indent=2, sort_keys=False), encoding="utf-8")
    out_base.with_suffix(".md").write_text(render(res, fl, bench), encoding="utf-8")
    print(render(res, fl, bench))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
