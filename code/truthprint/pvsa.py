"""Publicly Verifiable Semantic Attestation (PVSA).

Generalizes the keyed-tag ledger of :mod:`truthprint.provenance` from a
symmetric MAC (verifier must hold the secret key) to a public-key,
selectively disclosing attestation:

* each sentence/field pair is committed with a 128-bit salt:
  ``c_{i,f} = H(sent_id_i, field, canonical(value), salt_{i,f})``;
* the commitments of one document form a binary Merkle tree whose root
  ``R`` is signed once with Ed25519 (64-byte signature, public key);
* a ledger entry is ``(key_id, doc_id, contract, nonce, R, sigma)`` and can
  be published; its integrity no longer depends on a trusted ledger operator
  (an append-only hash chain makes modification/removal detectable);
* a holder reveals only a chosen field subset ``S`` (selective disclosure):
  salts, Merkle inclusion paths and, if desired, the values.  A verifier
  with only the public key re-extracts the fields from transformed text and
  checks each recomputed commitment against the signed root.

The false-positive floor is unchanged from Proposition 4 of the paper: an
unrelated query is accepted iff its projection on the disclosed fields
collides with a registered entry (probability ``f_S``), because a contract
collision reproduces the same commitment.  What changes is the second term:
in MAC mode it is ``2**-tau`` (32-bit tag); in PVSA mode a fresh root must
carry a valid signature, so it is the EUF-CMA advantage of Ed25519
(~2**-128 security level).  Section 7 of the paper states this as
Proposition 5.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
from dataclasses import dataclass
from typing import Any, Iterable, Sequence

from . import ed25519_ref
from .provenance import CONTRACTS

__all__ = [
    "PVSA_CONTRACTS", "SCHEME", "GENESIS_HEAD", "SigningKey",
    "keygen", "key_id_of", "salt_for", "field_commitment", "merkle_root",
    "merkle_proof", "verify_inclusion",
    "attest_document", "sign_record", "verify_record", "make_evidence",
    "check_sentence", "verify_document",
    "pack_evidence", "unpack_evidence",
    "full_disclosure_minimal", "pack_minimal", "unpack_minimal", "verify_full_disclosure",
    "batch_root", "attest_batch", "verify_batch",
    "ledger_entry_hash", "extend_ledger_head", "verify_ledger",
    "acceptance_probability", "crossover_bits", "salt_guessing_work",
]

SCHEME = "truthprint-pvsa-v1"
GENESIS_HEAD = b"\x00" * 32
SALT_BYTES = 16

# Field subset contracts: the three of the provenance module plus the two
# open-domain tiers used in Section 8.4 of the paper.
PVSA_CONTRACTS: dict[str, list[str]] = {
    **{k: list(v) for k, v in CONTRACTS.items()},
    "cat4": ["polarity", "quantity", "time_dir", "attribution"],
    "cat6": ["polarity", "quantity", "time_dir", "attribution", "modality", "causation"],
}

try:  # optional fast backend; the pure-Python reference is always available
    from cryptography.exceptions import InvalidSignature as _InvalidSignature
    from cryptography.hazmat.primitives.asymmetric import ed25519 as _crypto_ed
    HAS_CRYPTOGRAPHY = True
except Exception:  # pragma: no cover - depends on the environment
    _crypto_ed = None
    _InvalidSignature = Exception
    HAS_CRYPTOGRAPHY = False


def _lp(data: bytes) -> bytes:
    return len(data).to_bytes(4, "big") + data


def _canon_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


@dataclass(frozen=True)
class SigningKey:
    seed: bytes
    key_id: str
    public: bytes


def _sign_raw(seed: bytes, msg: bytes, backend: str = "pure") -> bytes:
    if backend == "auto":
        backend = "cryptography" if HAS_CRYPTOGRAPHY else "pure"
    if backend == "cryptography":
        if not HAS_CRYPTOGRAPHY:
            raise RuntimeError("cryptography backend is not installed")
        sk = _crypto_ed.Ed25519PrivateKey.from_private_bytes(seed)
        return sk.sign(msg)
    if backend != "pure":
        raise ValueError("backend must be 'pure', 'cryptography' or 'auto'")
    return ed25519_ref.sign(seed, msg)


def _verify_raw(public: bytes, msg: bytes, sig: bytes, backend: str = "pure") -> bool:
    if backend == "auto":
        backend = "cryptography" if HAS_CRYPTOGRAPHY else "pure"
    if backend == "cryptography":
        if not HAS_CRYPTOGRAPHY:
            raise RuntimeError("cryptography backend is not installed")
        try:
            pk = _crypto_ed.Ed25519PublicKey.from_public_bytes(public)
            pk.verify(sig, msg)
            return True
        except Exception:
            return False
    if backend != "pure":
        raise ValueError("backend must be 'pure', 'cryptography' or 'auto'")
    return ed25519_ref.verify(public, msg, sig)


def key_id_of(public: bytes) -> str:
    return "ed25519:" + hashlib.sha256(b"truthprint-pvsa-key-v1" + public).hexdigest()[:16]


def keygen(seed: bytes | None = None, key_id: str | None = None) -> SigningKey:
    """Return a signing key; ``seed=None`` draws 32 random bytes."""
    if seed is None:
        seed = os.urandom(32)
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    public = ed25519_ref.public_key_from_seed(seed)
    kid = key_id or key_id_of(public)
    return SigningKey(seed=seed, key_id=kid, public=public)


# --------------------------------------------------------------------------- #
# Field commitments and the Merkle tree
# --------------------------------------------------------------------------- #
def salt_for(salt_seed: bytes, sent_id: str, field: str) -> bytes:
    """Deterministic 128-bit salt derived from a private master seed."""
    msg = (b"truthprint-pvsa-salt-v1" + _lp(sent_id.encode("utf-8"))
           + _lp(field.encode("utf-8")))
    return hmac.new(salt_seed, msg, hashlib.sha256).digest()[:SALT_BYTES]


def field_commitment(sent_id: str, field: str, value: Any, salt: bytes) -> bytes:
    """Leaf hash binding (sent_id, field, value, salt)."""
    if len(salt) != SALT_BYTES:
        raise ValueError(f"salt must be {SALT_BYTES} bytes")
    data = (b"\x00" + b"truthprint-pvsa-field-v1"
            + _lp(sent_id.encode("utf-8")) + _lp(field.encode("utf-8"))
            + _lp(_canon_json(value)) + salt)
    return hashlib.sha256(data).digest()


def _node_hash(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + left + right).digest()


def _build_tree(leaves: Sequence[bytes]) -> tuple[bytes, dict]:
    """Build the recursive Merkle tree once; cache sibling pairs per node."""
    n = len(leaves)
    if n == 0:
        raise ValueError("empty Merkle tree")
    cache: dict[tuple[int, int], tuple[bytes, bytes]] = {}

    def rec(start: int, length: int) -> bytes:
        if length == 1:
            return leaves[start]
        mid = length // 2
        left = rec(start, mid)
        right = rec(start + mid, length - mid)
        cache[(start, length)] = (left, right)
        return _node_hash(left, right)

    return rec(0, n), cache


def merkle_root(leaves: Sequence[bytes]) -> bytes:
    """Root of the binary Merkle tree (split at ``len // 2`` recursively)."""
    return _build_tree(list(leaves))[0]


def _proof_from_cache(cache: dict[tuple[int, int], tuple[bytes, bytes]],
                      n: int, index: int) -> list[tuple[bytes, str]]:
    path: list[tuple[bytes, str]] = []
    start, length, idx = 0, n, index
    while length > 1:
        mid = length // 2
        left, right = cache[(start, length)]
        if idx < mid:
            path.append((right, "R"))
            length = mid
        else:
            path.append((left, "L"))
            start += mid
            idx -= mid
            length -= mid
    path.reverse()
    return path


def merkle_proof(leaves: Sequence[bytes], index: int) -> list[tuple[bytes, str]]:
    """Bottom-up inclusion path for ``leaves[index]``: ``(sibling, side)``."""
    leaves = list(leaves)
    n = len(leaves)
    if not (0 <= index < n):
        raise IndexError("leaf index out of range")
    _root, cache = _build_tree(leaves)
    return _proof_from_cache(cache, n, index)


def _expected_depth(n: int, index: int) -> int:
    depth = 0
    while n > 1:
        mid = n // 2
        if index < mid:
            n = mid
        else:
            index -= mid
            n -= mid
        depth += 1
    return depth


def verify_inclusion(leaf: bytes, index: int, n_leaves: int,
                     path: Sequence[tuple[bytes, str]], root: bytes) -> bool:
    """Check a Merkle inclusion path against ``root`` (exact depth enforced)."""
    if not (0 <= index < n_leaves) or n_leaves < 1:
        return False
    if len(path) != _expected_depth(n_leaves, index):
        return False
    h = leaf
    for sibling, side in path:
        if len(sibling) != 32:
            return False
        if side == "R":
            h = _node_hash(h, sibling)
        elif side == "L":
            h = _node_hash(sibling, h)
        else:
            return False
    return hmac.compare_digest(h, root)


# --------------------------------------------------------------------------- #
# Record signing and verification
# --------------------------------------------------------------------------- #
def _record_message(record: dict) -> bytes:
    parts = [SCHEME.encode("ascii"),
             _lp(record["key_id"].encode("utf-8")),
             _lp(record["doc_id"].encode("utf-8")),
             _lp(record["contract"].encode("utf-8")),
             _lp(bytes.fromhex(record["nonce"])),
             int(record["n_sentences"]).to_bytes(4, "big"),
             int(record["n_fields"]).to_bytes(4, "big"),
             bytes.fromhex(record["doc_root"])]
    return b"truthprint-pvsa-record-v1" + b"".join(parts)


def sign_record(sk: SigningKey, record_without_signature: dict,
                backend: str = "pure") -> str:
    return _sign_raw(sk.seed, _record_message(record_without_signature),
                     backend=backend).hex()


def verify_record(record: dict, public: bytes, backend: str = "pure") -> bool:
    """Verify the Ed25519 signature and key binding of a ledger record."""
    try:
        if record.get("scheme") != SCHEME:
            return False
        if record["key_id"] != key_id_of(public):
            return False
        sig = bytes.fromhex(record["signature"])
        return _verify_raw(public, _record_message(record), sig, backend=backend)
    except (KeyError, ValueError, TypeError):
        return False


def attest_document(sk: SigningKey, doc_id: str, contract: str,
                    sentences: Sequence[tuple[str, dict]], nonce: bytes,
                    salt_seed: bytes | None = None,
                    backend: str = "pure") -> tuple[dict, dict]:
    """Producer side: commit a document's contract fields and sign its root.

    ``sentences`` is an ordered list of ``(sent_id, invariants_dict)``.
    Returns ``(record, witness)``: the record is public/ledger-ready; the
    witness (salt seed and registered values) stays with the producer and is
    only opened per field for selective disclosure.
    """
    if contract not in PVSA_CONTRACTS:
        raise ValueError(f"unknown contract {contract!r}")
    fields = PVSA_CONTRACTS[contract]
    if not sentences:
        raise ValueError("a document needs at least one sentence")
    sent_ids = [sid for sid, _ in sentences]
    if len(set(sent_ids)) != len(sent_ids):
        raise ValueError("duplicate sent_id in document")
    if salt_seed is None:
        salt_seed = os.urandom(32)
    if len(salt_seed) < 16:
        raise ValueError("salt_seed must be at least 16 bytes")

    leaves: list[bytes] = []
    for sid, inv in sentences:
        for field in fields:
            leaves.append(field_commitment(sid, field, inv.get(field),
                                           salt_for(salt_seed, sid, field)))
    root = merkle_root(leaves)
    record = {
        "scheme": SCHEME,
        "doc_id": doc_id,
        "key_id": sk.key_id,
        "contract": contract,
        "nonce": bytes(nonce).hex(),
        "doc_root": root.hex(),
        "n_sentences": len(sentences),
        "n_fields": len(fields),
    }
    record["signature"] = sign_record(sk, record, backend=backend)
    witness = {
        "doc_id": doc_id,
        "contract": contract,
        "salt_seed": bytes(salt_seed).hex(),
        "sent_ids": sent_ids,
        "fields": list(fields),
        "gold": {sid: {f: inv.get(f) for f in fields} for sid, inv in sentences},
    }
    return record, witness


def _leaves_from_witness(witness: dict) -> list[bytes]:
    fields = PVSA_CONTRACTS[witness["contract"]]
    seed = bytes.fromhex(witness["salt_seed"])
    leaves: list[bytes] = []
    for sid in witness["sent_ids"]:
        gold = witness["gold"][sid]
        for field in fields:
            leaves.append(field_commitment(sid, field, gold.get(field),
                                           salt_for(seed, sid, field)))
    return leaves


def make_evidence(record: dict, witness: dict,
                  sent_ids: Sequence[str] | None = None,
                  fields: Sequence[str] | None = None,
                  include_values: bool = False) -> dict:
    """Reveal salts + Merkle paths for a chosen sentence/field subset.

    With ``fields=None`` all contract fields are disclosed (full
    verification); a subset gives selective disclosure (e.g. cat4 from a
    core6 record).  ``include_values=True`` also embeds the registered
    values, so a holder can prove the record to a human without extraction.
    """
    if witness["doc_id"] != record["doc_id"] or witness["contract"] != record["contract"]:
        raise ValueError("witness does not match record")
    fields_all = PVSA_CONTRACTS[record["contract"]]
    if record["n_fields"] != len(fields_all):
        raise ValueError("record field count mismatch")
    chosen_fields = list(fields_all if fields is None else fields)
    for f in chosen_fields:
        if f not in fields_all:
            raise ValueError(f"field {f!r} is outside the contract")
    chosen_sids = list(witness["sent_ids"] if sent_ids is None else sent_ids)
    pos = {sid: i for i, sid in enumerate(witness["sent_ids"])}
    fpos = {f: j for j, f in enumerate(fields_all)}
    leaves = _leaves_from_witness(witness)
    _root, cache = _build_tree(leaves)
    seed = bytes.fromhex(witness["salt_seed"])
    n_leaves = len(leaves)
    sentences: dict[str, list[dict]] = {}
    for sid in chosen_sids:
        if sid not in pos:
            raise ValueError(f"unknown sent_id {sid!r}")
        items = []
        for field in chosen_fields:
            idx = pos[sid] * len(fields_all) + fpos[field]
            path = _proof_from_cache(cache, n_leaves, idx)
            item = {
                "sent_id": sid,
                "field": field,
                "salt": salt_for(seed, sid, field).hex(),
                "leaf_index": idx,
                "path": [[sib.hex(), side] for sib, side in path],
            }
            if include_values:
                item["value"] = witness["gold"][sid].get(field)
                item["has_value"] = True
            items.append(item)
        sentences[sid] = items
    return {
        "scheme": SCHEME,
        "doc_id": record["doc_id"],
        "contract": record["contract"],
        "fields": chosen_fields,
        "sentences": sentences,
    }


_MISSING = object()


def _proof_value(item: dict, extracted: dict | None) -> Any:
    if extracted is not None:
        return extracted.get(item["field"], None)
    if item.get("has_value"):
        return item.get("value")
    return _MISSING


def check_sentence(record: dict, sentence_proofs: Sequence[dict],
                   extracted: dict | None = None,
                   required_fields: Sequence[str] | None = None) -> bool:
    """Verify one sentence's disclosed field commitments against the root."""
    fields_all = PVSA_CONTRACTS[record["contract"]]
    n_leaves = int(record["n_sentences"]) * int(record["n_fields"])
    try:
        root = bytes.fromhex(record["doc_root"])
    except (KeyError, ValueError):
        return False
    seen: set[str] = set()
    for item in sentence_proofs:
        field = item["field"]
        if field not in fields_all or field in seen:
            return False
        seen.add(field)
        value = _proof_value(item, extracted)
        if value is _MISSING:
            return False
        try:
            salt = bytes.fromhex(item["salt"])
            path = [(bytes.fromhex(sib), side) for sib, side in item["path"]]
            leaf = field_commitment(item["sent_id"], field, value, salt)
            idx = int(item["leaf_index"])
        except (KeyError, ValueError, TypeError):
            return False
        if not verify_inclusion(leaf, idx, n_leaves, path, root):
            return False
    if required_fields is not None:
        req = set(required_fields)
        if not req:
            return False
        return req.issubset(seen)
    return bool(seen)


def verify_document(record: dict, public: bytes, evidence: dict,
                    extracted_by_sent: dict[str, dict] | None = None,
                    disclosed_fields: Sequence[str] | None = None,
                    backend: str = "pure") -> dict:
    """Publicly verify a document's evidence (signature + per-sentence).

    The document is attributed when at least half of its ``n_sentences``
    (signed in the record) verify; missing evidence counts as failure, as in
    the keyed-tag ledger.
    """
    sig_ok = verify_record(record, public, backend=backend)
    if not sig_ok:
        return {"signature_valid": False, "sentence_flags": {},
                "accepted": 0, "attributed": False}
    if evidence.get("doc_id") != record["doc_id"] or evidence.get("contract") != record["contract"]:
        return {"signature_valid": True, "sentence_flags": {},
                "accepted": 0, "attributed": False}
    req = list(disclosed_fields if disclosed_fields is not None else evidence.get("fields", []))
    flags: dict[str, bool] = {}
    for sid, proofs in evidence.get("sentences", {}).items():
        extracted = None if extracted_by_sent is None else extracted_by_sent.get(sid)
        flags[sid] = check_sentence(record, proofs, extracted, required_fields=req)
    accepted = sum(1 for v in flags.values() if v)
    attributed = accepted * 2 >= int(record["n_sentences"])
    return {"signature_valid": True, "sentence_flags": flags,
            "accepted": accepted, "attributed": attributed}


# --------------------------------------------------------------------------- #
# Tamper-evident public ledger (append-only hash chain)
# --------------------------------------------------------------------------- #
def ledger_entry_hash(record: dict) -> bytes:
    payload = dict(record)
    return hashlib.sha256(b"truthprint-pvsa-entry-v1" + _canon_json(payload)).digest()


def extend_ledger_head(head: bytes, record: dict) -> bytes:
    return hashlib.sha256(b"truthprint-pvsa-head-v1" + head + ledger_entry_hash(record)).digest()


def ledger_head(records: Iterable[dict]) -> bytes:
    head = GENESIS_HEAD
    for r in records:
        head = extend_ledger_head(head, r)
    return head


def verify_ledger(records: Sequence[dict], public_keys: dict[str, bytes],
                  expected_head: bytes | None = None,
                  backend: str = "pure") -> bool:
    """Every entry must verify under its published key, in chain order."""
    head = GENESIS_HEAD
    for r in records:
        pub = public_keys.get(r.get("key_id"))
        if pub is None or not verify_record(r, pub, backend=backend):
            return False
        head = extend_ledger_head(head, r)
    return expected_head is None or hmac.compare_digest(head, expected_head)


# --------------------------------------------------------------------------- #
# Floor helpers (Proposition 5)
# --------------------------------------------------------------------------- #
def acceptance_probability(f: float, security_bits: float) -> float:
    """``a_pub = f + (1 - f) * 2**-security_bits`` (security_bits = lambda)."""
    return f + (1.0 - f) * 2.0 ** (-security_bits)


def crossover_bits(f: float) -> float:
    """Contract entropy at which the signature term stops dominating ``f``."""
    return -math.log2(f) if f > 0 else float("inf")


def salt_guessing_work(salt_bits: int = SALT_BYTES * 8) -> float:
    """Hash evaluations needed to guess an undisclosed field's 128-bit salt.

    In the random-oracle model a commitment ``H(v || salt)`` with a uniform
    ``salt_bits``-bit salt cannot be reproduced without the salt except by
    guessing it (``2**salt_bits`` hash evaluations); hiding is therefore a
    computational parameter set by the salt, not by the value's entropy.
    """
    return float(2 ** salt_bits)


# --------------------------------------------------------------------------- #
# Compact binary evidence encoding, minimal full-disclosure proofs and batch
# root sharing (added for operational cost accounting; see eval_pvsa.py).
# --------------------------------------------------------------------------- #
_MIN_MAGIC = b"TPM1"


def _uv(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _rv(buf: bytes, pos: int) -> tuple[int, int]:
    shift = 0
    val = 0
    while True:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7


def _put_lp(out: bytearray, data: bytes) -> None:
    out.extend(_uv(len(data)))
    out.extend(data)


def _get_lp(buf: bytes, pos: int) -> tuple[bytes, int]:
    n, pos = _rv(buf, pos)
    return buf[pos:pos + n], pos + n


def pack_evidence(evidence: dict) -> bytes:
    """Binary encoding of a standard (path-bearing) evidence dict.

    Field names are mapped to a bitmask over the evidence's ``fields`` list,
    salts and Merkle siblings are stored as raw bytes (not hex), inclusion
    sides become a bitmask, and the whole record is a varint length-prefixed
    stream.  The encoding is lossless and deterministic.
    """
    out = bytearray(b"TPE1")
    _put_lp(out, evidence["scheme"].encode("utf-8"))
    _put_lp(out, evidence["doc_id"].encode("utf-8"))
    _put_lp(out, evidence["contract"].encode("utf-8"))
    fields = list(evidence["fields"])
    out.extend(_uv(len(fields)))
    fpos = {f: i for i, f in enumerate(fields)}
    for f in fields:
        _put_lp(out, f.encode("utf-8"))
    sents = evidence["sentences"]
    out.extend(_uv(len(sents)))
    for sid, items in sents.items():
        _put_lp(out, sid.encode("utf-8"))
        out.extend(_uv(len(items)))
        for it in items:
            has_val = bool(it.get("has_value"))
            out.extend(_uv(int(fpos[it["field"]])))
            out.extend(_uv(1 if has_val else 0))
            salt = bytes.fromhex(it["salt"])
            assert len(salt) == SALT_BYTES
            out.extend(salt)
            out.extend(_uv(int(it["leaf_index"])))
            path = it["path"]
            out.extend(_uv(len(path)))
            sides = bytearray((len(path) + 7) // 8)
            sibs = bytearray()
            for k, (sib_hex, side) in enumerate(path):
                if side in ("R", "right"):
                    sides[k // 8] |= 1 << (k % 8)
                elif side not in ("L", "left"):
                    raise ValueError(f"bad side {side!r}")
                sibs.extend(bytes.fromhex(sib_hex))
            out.extend(sides)
            out.extend(sibs)
            if has_val:
                _put_lp(out, json.dumps(it.get("value"), ensure_ascii=False).encode("utf-8"))
    return bytes(out)


def unpack_evidence(blob: bytes) -> dict:
    """Inverse of :func:`pack_evidence`."""
    if not blob.startswith(b"TPE1"):
        raise ValueError("bad evidence magic")
    pos = 4
    scheme_b, pos = _get_lp(blob, pos)
    doc_b, pos = _get_lp(blob, pos)
    con_b, pos = _get_lp(blob, pos)
    nf, pos = _rv(blob, pos)
    fields = []
    for _ in range(nf):
        fb, pos = _get_lp(blob, pos)
        fields.append(fb.decode("utf-8"))
    ns, pos = _rv(blob, pos)
    sentences: dict[str, list[dict]] = {}
    for _ in range(ns):
        sb, pos = _get_lp(blob, pos)
        sid = sb.decode("utf-8")
        ni, pos = _rv(blob, pos)
        items = []
        for _ in range(ni):
            fidx, pos = _rv(blob, pos)
            hv, pos = _rv(blob, pos)
            field = fields[fidx] if fidx < len(fields) else f"__f{fidx}"
            has_val = bool(hv)
            salt = blob[pos:pos + SALT_BYTES]; pos += SALT_BYTES
            leaf_index, pos = _rv(blob, pos)
            depth, pos = _rv(blob, pos)
            nb = (depth + 7) // 8
            sides = blob[pos:pos + nb]; pos += nb
            path = []
            for k in range(depth):
                sib = blob[pos:pos + 32]; pos += 32
                side = "R" if (sides[k // 8] >> (k % 8)) & 1 else "L"
                path.append([sib.hex(), side])
            item = {"sent_id": sid, "field": field, "salt": salt.hex(),
                    "leaf_index": leaf_index, "path": path}
            if has_val:
                vb, pos = _get_lp(blob, pos)
                item["value"] = json.loads(vb.decode("utf-8"))
                item["has_value"] = True
            items.append(item)
        sentences[sid] = items
    return {"scheme": scheme_b.decode("utf-8"), "doc_id": doc_b.decode("utf-8"),
            "contract": con_b.decode("utf-8"), "fields": fields, "sentences": sentences}


def full_disclosure_minimal(record: dict, witness: dict) -> dict:
    """Salt-only evidence for a *full* disclosure (all sentences, all fields).

    When every leaf is disclosed, the verifier rebuilds the whole tree from the
    recomputed leaves, so inclusion paths are redundant: only the 16-byte salt
    per (sentence, field) leaf is needed.  The proof stays bound to the signed
    ``doc_root``: any change of a value, a ``sent_id``, the sentence order or a
    salt changes the computed root.
    """
    fields_all = PVSA_CONTRACTS[record["contract"]]
    if record["doc_id"] != witness["doc_id"] or record["contract"] != witness["contract"]:
        raise ValueError("witness does not match record")
    if len(witness["sent_ids"]) != int(record["n_sentences"]):
        raise ValueError("sentence count mismatch")
    seed = bytes.fromhex(witness["salt_seed"])
    salts = {}
    for sid in witness["sent_ids"]:
        salts[sid] = {f: salt_for(seed, sid, f).hex() for f in fields_all}
    return {"scheme": SCHEME, "doc_id": record["doc_id"], "contract": record["contract"],
            "fields": list(fields_all), "mode": "full_minimal", "salts": salts}


def pack_minimal(ev: dict) -> bytes:
    """Binary encoding of a minimal full-disclosure evidence (magic TPM1)."""
    out = bytearray(_MIN_MAGIC)
    _put_lp(out, ev["doc_id"].encode("utf-8"))
    _put_lp(out, ev["contract"].encode("utf-8"))
    fields = list(ev["fields"])
    out.extend(_uv(len(fields)))
    for f in fields:
        _put_lp(out, f.encode("utf-8"))
    sents = ev["salts"]
    out.extend(_uv(len(sents)))
    for sid, sal in sents.items():
        _put_lp(out, sid.encode("utf-8"))
        for f in fields:
            out.extend(bytes.fromhex(sal[f]))
    return bytes(out)


def unpack_minimal(blob: bytes) -> dict:
    if not blob.startswith(_MIN_MAGIC):
        raise ValueError("bad minimal evidence magic")
    pos = 4
    db, pos = _get_lp(blob, pos)
    cb, pos = _get_lp(blob, pos)
    nf, pos = _rv(blob, pos)
    fields = []
    for _ in range(nf):
        fb, pos = _get_lp(blob, pos)
        fields.append(fb.decode("utf-8"))
    ns, pos = _rv(blob, pos)
    salts = {}
    for _ in range(ns):
        sb, pos = _get_lp(blob, pos)
        sid = sb.decode("utf-8")
        salts[sid] = {}
        for f in fields:
            salts[sid][f] = blob[pos:pos + SALT_BYTES].hex(); pos += SALT_BYTES
    return {"scheme": SCHEME, "doc_id": db.decode("utf-8"), "contract": cb.decode("utf-8"),
            "fields": fields, "mode": "full_minimal", "salts": salts}


def verify_full_disclosure(record: dict, public: bytes, ev_min: dict,
                           extracted_by_sent: dict[str, dict],
                           backend: str = "pure") -> dict:
    """Verify a salt-only full-disclosure proof against the signed root."""
    if not verify_record(record, public, backend=backend):
        return {"signature_valid": False, "accepted": 0, "attributed": False, "root_ok": False}
    if ev_min.get("doc_id") != record["doc_id"] or ev_min.get("contract") != record["contract"]:
        return {"signature_valid": True, "accepted": 0, "attributed": False, "root_ok": False}
    fields_all = PVSA_CONTRACTS[record["contract"]]
    salts = ev_min.get("salts", {})
    n_sent = int(record["n_sentences"])
    leaves: list[bytes] = []
    flags: dict[str, bool] = {}
    # salts are stored in the document's sentence order; when extracted text
    # is supplied it must cover exactly those sentences
    order = list(salts.keys())
    if len(order) != n_sent or len(salts) != n_sent:
        return {"signature_valid": True, "accepted": 0, "attributed": False, "root_ok": False}
    for sid in order:
        ex = extracted_by_sent.get(sid) if extracted_by_sent else None
        ok = True
        for f in fields_all:
            try:
                salt = bytes.fromhex(salts[sid][f])
            except Exception:
                ok = False
                break
            val = None if ex is None else ex.get(f, None)
            if ex is None:
                ok = False
            leaves.append(field_commitment(sid, f, val, salt))
        flags[sid] = ok
    if not leaves:
        return {"signature_valid": True, "accepted": 0, "attributed": False, "root_ok": False}
    root = merkle_root(leaves)
    root_ok = root.hex() == record["doc_root"]
    accepted = sum(1 for v in flags.values() if v) if root_ok else 0
    return {"signature_valid": True, "accepted": accepted, "root_ok": root_ok,
            "attributed": root_ok and accepted * 2 >= n_sent, "sentence_flags": flags}


def batch_root(records: Sequence[dict]) -> bytes:
    """Merkle root over the ``doc_root`` values of a batch of records."""
    if not records:
        raise ValueError("empty batch")
    return merkle_root([bytes.fromhex(r["doc_root"]) for r in records])


def attest_batch(sk: SigningKey, records: Sequence[dict], nonce: bytes,
                 doc_prefixes: Sequence[dict] | None = None,
                 backend: str = "pure") -> dict:
    """One Ed25519 signature covering many document roots (batch signing).

    ``records`` are already-attested document records (their own signatures are
    then optional); the batch record binds their ``doc_id``/``doc_root`` list in
    order under a single root signature.  ``doc_prefixes`` optionally lists the
    signed record fields (without signature) so a verifier can check them.
    """
    if not records:
        raise ValueError("empty batch")
    roots = [r["doc_root"] for r in records]
    ids = [r["doc_id"] for r in records]
    br = batch_root(records)
    body = [SCHEME.encode("ascii") + b"-batch", _lp(sk.key_id.encode("utf-8")),
            _lp(bytes(nonce)), len(records).to_bytes(4, "big")]
    for did, ro in zip(ids, roots):
        body.append(_lp(did.encode("utf-8")))
        body.append(bytes.fromhex(ro))
    msg = b"truthprint-pvsa-batch-v1" + b"".join(body)
    sig = _sign_raw(sk.seed, msg, backend=backend).hex()
    return {"scheme": SCHEME + "-batch", "key_id": sk.key_id, "nonce": bytes(nonce).hex(),
            "n_docs": len(records), "batch_root": br.hex(),
            "doc_ids": ids, "doc_roots": roots, "signature": sig}


def verify_batch(batch: dict, records: Sequence[dict], public: bytes,
                 backend: str = "pure") -> bool:
    """Check a batch signature and that ``records`` match the signed roots."""
    try:
        if batch.get("scheme") != SCHEME + "-batch":
            return False
        if batch["key_id"] != key_id_of(public):
            return False
        if int(batch["n_docs"]) != len(records):
            return False
        ids = [r["doc_id"] for r in records]
        roots = [r["doc_root"] for r in records]
        if ids != batch["doc_ids"] or roots != batch["doc_roots"]:
            return False
        if batch_root(records).hex() != batch["batch_root"]:
            return False
        body = [SCHEME.encode("ascii") + b"-batch", _lp(batch["key_id"].encode("utf-8")),
                _lp(bytes.fromhex(batch["nonce"])), len(records).to_bytes(4, "big")]
        for did, ro in zip(ids, roots):
            body.append(_lp(did.encode("utf-8")))
            body.append(bytes.fromhex(ro))
        msg = b"truthprint-pvsa-batch-v1" + b"".join(body)
        return _verify_raw(public, msg, bytes.fromhex(batch["signature"]), backend=backend)
    except (KeyError, ValueError, TypeError):
        return False
