"""Publicly Verifiable Semantic Attestation: commitments, Merkle proofs,
selective disclosure, signatures, tamper evidence and ledger chain."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from truthprint import pvsa

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"

GOLD = {
    "D1-s1": {"polarity": "positive", "quantity": 3, "time_dir": "following",
              "attribution": "report", "predicate": "FIX", "agent": "the developer"},
    "D1-s2": {"polarity": "negative", "quantity": 5, "time_dir": "previous",
              "attribution": "vendor", "predicate": "FIX", "agent": "the operator"},
}
NONCE = b"pvsa-test-nonce"


def _doc():
    sk = pvsa.keygen(seed=bytes(range(32)))
    sentences = [(sid, GOLD[sid]) for sid in ("D1-s1", "D1-s2")]
    record, witness = pvsa.attest_document(sk, "D1", "core6", sentences, NONCE,
                                           salt_seed=bytes([9] * 32))
    return sk, record, witness


def test_merkle_inclusion_all_sizes():
    leaves = [pvsa.field_commitment(f"s{i}", "agent", f"v{i}", bytes([i] * 16))
              for i in range(7)]
    for n in range(1, len(leaves) + 1):
        sub = leaves[:n]
        root = pvsa.merkle_root(sub)
        for idx in range(n):
            path = pvsa.merkle_proof(sub, idx)
            assert pvsa.verify_inclusion(sub[idx], idx, n, path, root)
            # a wrong leaf, index, truncated path or altered sibling fails
            assert not pvsa.verify_inclusion(leaves[-1], idx, n, path, root) or leaves[-1] == sub[idx]
            assert not pvsa.verify_inclusion(sub[idx], idx, n, path[:-1], root) if path else True
            if path:
                bad = list(path)
                sib, side = bad[0]
                bad[0] = (bytes([sib[0] ^ 1]) + sib[1:], side)
                assert not pvsa.verify_inclusion(sub[idx], idx, n, bad, root)
    with pytest.raises(IndexError):
        pvsa.merkle_proof(leaves, len(leaves))
    with pytest.raises(ValueError):
        pvsa.merkle_root([])


def test_backend_equivalence():
    sk = pvsa.keygen(seed=bytes([3] * 32))
    record, _ = pvsa.attest_document(sk, "D", "core6",
                                     [("s", GOLD["D1-s1"])], NONCE,
                                     salt_seed=bytes([1] * 32), backend="pure")
    assert pvsa.verify_record(record, sk.public, backend="pure")
    if pvsa.HAS_CRYPTOGRAPHY:
        record2, _ = pvsa.attest_document(sk, "D", "core6",
                                          [("s", GOLD["D1-s1"])], NONCE,
                                          salt_seed=bytes([1] * 32), backend="cryptography")
        assert record2["signature"] == record["signature"]
        assert pvsa.verify_record(record, sk.public, backend="cryptography")


def test_record_signature_binds_every_field():
    sk, record, _ = _doc()
    assert pvsa.verify_record(record, sk.public)
    for field in ("doc_id", "contract", "nonce", "doc_root", "n_sentences", "n_fields"):
        bad = copy.deepcopy(record)
        if isinstance(bad[field], int):
            bad[field] += 1
        elif field == "contract":
            bad[field] = "full9"
        elif field == "nonce":
            bad[field] = (bytes.fromhex(bad[field]) + b"x").hex()
        elif field == "doc_root":
            raw = bytearray(bytes.fromhex(bad[field]))
            raw[0] ^= 1
            bad[field] = bytes(raw).hex()
        else:
            bad[field] = bad[field] + "X"
        assert not pvsa.verify_record(bad, sk.public), field
    bad = copy.deepcopy(record)
    bad["signature"] = ("00" if bad["signature"][:2] != "00" else "01") + bad["signature"][2:]
    assert not pvsa.verify_record(bad, sk.public)
    other = pvsa.keygen(seed=bytes([4] * 32))
    assert not pvsa.verify_record(record, other.public)
    bad = copy.deepcopy(record)
    bad["key_id"] = other.key_id
    assert not pvsa.verify_record(bad, other.public)


def test_full_evidence_accepts_gold_and_rejects_any_field_edit():
    sk, record, witness = _doc()
    evidence = pvsa.make_evidence(record, witness)
    extracted = dict(GOLD)
    res = pvsa.verify_document(record, sk.public, evidence, extracted)
    assert res["signature_valid"] and res["accepted"] == 2 and res["attributed"]

    edited = copy.deepcopy(extracted)
    edited["D1-s2"]["quantity"] = 4
    res = pvsa.verify_document(record, sk.public, evidence, edited)
    assert res["accepted"] == 1  # 1/2 sentences still meets the >= 50% rule
    edited["D1-s1"]["agent"] = "the auditor"
    res = pvsa.verify_document(record, sk.public, evidence, edited)
    assert res["accepted"] == 0 and not res["attributed"]


def test_evidence_tampering_on_salt_path_index_and_signature():
    sk, record, witness = _doc()
    evidence = pvsa.make_evidence(record, witness)
    extracted = dict(GOLD)
    assert pvsa.verify_document(record, sk.public, evidence, extracted)["accepted"] == 2

    def _fails(mutator):
        ev = copy.deepcopy(evidence)
        mutator(ev["sentences"]["D1-s1"][0])
        res = pvsa.verify_document(record, sk.public, ev, extracted)
        return res["sentence_flags"].get("D1-s1") is False

    assert _fails(lambda item: item.__setitem__("salt", "00" * 16))
    assert _fails(lambda item: item.__setitem__("leaf_index", item["leaf_index"] + 1))
    assert _fails(lambda item: item["path"].pop())
    assert _fails(lambda item: item["path"][0].__setitem__(0, "ff" * 32))
    ev = copy.deepcopy(evidence)
    ev["sentences"]["D1-s1"][0]["field"] = "patient"  # outside core6
    assert not pvsa.verify_document(record, sk.public, ev, extracted)["sentence_flags"]["D1-s1"]
    # signature altered -> nothing verifies
    bad_rec = copy.deepcopy(record)
    bad_rec["signature"] = "00" * 64
    res = pvsa.verify_document(bad_rec, sk.public, evidence, extracted)
    assert not res["signature_valid"] and not res["attributed"]


def test_selective_disclosure_cat4_hides_entities():
    sk, record, witness = _doc()
    # disclose only the four closed categoricals of the core6 record
    ev = pvsa.make_evidence(record, witness, fields=pvsa.PVSA_CONTRACTS["cat4"])
    assert ev["fields"] == ["polarity", "quantity", "time_dir", "attribution"]
    extracted = {sid: dict(v) for sid, v in GOLD.items()}
    extracted["D1-s1"]["agent"] = "wrong agent"
    extracted["D1-s1"]["predicate"] = "BREAK"
    res = pvsa.verify_document(record, sk.public, ev, extracted,
                               disclosed_fields=pvsa.PVSA_CONTRACTS["cat4"])
    assert res["accepted"] == 2 and res["attributed"]
    # asking for a full-contract verdict from cat4 evidence fails
    res = pvsa.verify_document(record, sk.public, ev, extracted,
                               disclosed_fields=pvsa.PVSA_CONTRACTS["core6"])
    assert res["accepted"] == 0


def test_disclosure_with_embedded_values_needs_no_extractor():
    sk, record, witness = _doc()
    ev = pvsa.make_evidence(record, witness, include_values=True)
    res = pvsa.verify_document(record, sk.public, ev, extracted_by_sent=None)
    assert res["accepted"] == 2 and res["attributed"]
    # if values are not embedded and no extraction is supplied, nothing verifies
    ev2 = pvsa.make_evidence(record, witness)
    res = pvsa.verify_document(record, sk.public, ev2, extracted_by_sent=None)
    assert res["accepted"] == 0


def test_ledger_chain_detects_modification_removal_reorder():
    sk, record, _ = _doc()
    sk2 = pvsa.keygen(seed=bytes([5] * 32))
    rec2, _ = pvsa.attest_document(sk2, "D2", "core6", [("D2-s1", GOLD["D1-s1"])],
                                   NONCE, salt_seed=bytes([2] * 32))
    records = [record, rec2]
    head = pvsa.ledger_head(records)
    keys = {sk.key_id: sk.public, sk2.key_id: sk2.public}
    assert pvsa.verify_ledger(records, keys, expected_head=head)
    assert not pvsa.verify_ledger([rec2, record], keys, expected_head=head)
    assert not pvsa.verify_ledger(records[1:], keys, expected_head=head)
    tampered = copy.deepcopy(record)
    tampered["doc_id"] = "D1-fake"
    assert not pvsa.verify_ledger([tampered, rec2], keys)
    assert not pvsa.verify_ledger(records, {}, expected_head=head)


def test_floor_helpers_match_proposition():
    f = 1.0 / 192.0
    assert pvsa.acceptance_probability(f, 32) == pytest.approx(f + (1 - f) * 2**-32)
    assert pvsa.acceptance_probability(f, 128) - f < 1e-38
    assert pvsa.crossover_bits(f) == pytest.approx(7.584962500721156)
    assert pvsa.salt_guessing_work() == 2.0**128


def test_compact_evidence_roundtrip_and_minimal_full_disclosure():
    sk = pvsa.keygen(seed=bytes([3] * 32))
    sents = [(f"D-s{j}", dict(GOLD["D1-s1"], quantity=j)) for j in range(4)]
    rec, wit = pvsa.attest_document(sk, "D", "core6", sents, NONCE, salt_seed=bytes([7] * 32))
    ext = {sid: inv for sid, inv in sents}
    ev = pvsa.make_evidence(rec, wit)
    blob = pvsa.pack_evidence(ev)
    assert pvsa.unpack_evidence(blob) == ev
    assert pvsa.verify_document(rec, sk.public, pvsa.unpack_evidence(blob), ext)["attributed"]
    assert len(blob) < len(json.dumps(ev, separators=(",", ":"))) / 2
    mn = pvsa.full_disclosure_minimal(rec, wit)
    mb = pvsa.pack_minimal(mn)
    assert pvsa.unpack_minimal(mb) == mn
    res = pvsa.verify_full_disclosure(rec, sk.public, pvsa.unpack_minimal(mb), ext)
    assert res["root_ok"] and res["attributed"] and res["accepted"] == 4
    # tampering a value or a salt breaks the recomputed root
    bad = dict(ext)
    bad["D-s0"] = dict(ext["D-s0"], quantity=99)
    assert not pvsa.verify_full_disclosure(rec, sk.public, mn, bad)["root_ok"]
    mn2 = copy.deepcopy(mn)
    mn2["salts"]["D-s0"]["polarity"] = "00" * 16
    assert not pvsa.verify_full_disclosure(rec, sk.public, mn2, ext)["root_ok"]
    # a spliced minimal proof takes one sentence's salts from another document
    recB, witB = pvsa.attest_document(
        sk, "DB", "core6", [(f"B-s{j}", dict(GOLD["D1-s1"], quantity=j + 10)) for j in range(4)],
        NONCE, salt_seed=bytes([8] * 32))
    mnB = pvsa.full_disclosure_minimal(recB, witB)
    spliced = copy.deepcopy(mn)
    spliced["salts"]["D-s0"] = mnB["salts"]["B-s0"]
    assert not pvsa.verify_full_disclosure(rec, sk.public, spliced, ext)["root_ok"]


def test_batch_signing_and_batch_evidence():
    sk = pvsa.keygen(seed=bytes([4] * 32))
    recs = []
    for i in range(5):
        r, _ = pvsa.attest_document(sk, f"B{i}", "core6",
                                    [(f"B{i}-s1", dict(GOLD["D1-s1"], quantity=i))], NONCE,
                                    salt_seed=bytes([i + 1] * 32))
        recs.append(r)
    batch = pvsa.attest_batch(sk, recs, NONCE)
    assert pvsa.verify_batch(batch, recs, sk.public)
    assert not pvsa.verify_batch(batch, list(reversed(recs)), sk.public)
    bad = copy.deepcopy(recs)
    bad[0]["doc_root"] = "00" * 32
    assert not pvsa.verify_batch(batch, bad, sk.public)


def test_pvsa_ops_probe_results_are_committed():
    ops = json.loads((RESULTS / "pvsa_ops.json").read_text(encoding="utf-8"))
    c = ops["compression"]
    assert c["verify_ok"] == {"json": True, "binary": True, "binary_zlib": True, "minimal": True}
    assert c["full_json_bytes"] > 55000
    assert c["full_binary_bytes"] < c["full_json_bytes"] / 2
    assert c["full_binary_zlib_bytes"] < c["full_json_bytes"] / 6
    assert c["minimal_binary_bytes"] < c["full_json_bytes"] / 25
    assert ops["batch"]["batch_valid"] and ops["batch"]["reorder_rejected"] and ops["batch"]["root_tamper_rejected"]
    s = ops["splicing"]
    assert s["all_rejected"] and s["rejected"] == s["total"] == 100
    assert s["ledger_chain_valid"]
