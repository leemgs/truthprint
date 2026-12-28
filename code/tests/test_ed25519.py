"""RFC 8032 Ed25519 test vectors for the stdlib reference implementation."""
from __future__ import annotations

import pytest

from truthprint import ed25519_ref as ed

# RFC 8032, Section 7.1 (Ed25519 TEST 1-3): (seed, public, message, signature)
VECTORS = [
    ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
     "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
     "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
     "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
    ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
     "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
     "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
     "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
    ("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
     "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025",
     "af82",
     "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac"
     "18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a"),
]


@pytest.mark.parametrize("seed,pub,msg,sig", VECTORS)
def test_rfc8032_vectors(seed, pub, msg, sig):
    seed_b, msg_b = bytes.fromhex(seed), bytes.fromhex(msg)
    assert ed.public_key_from_seed(seed_b).hex() == pub
    produced = ed.sign(seed_b, msg_b)
    assert produced.hex() == sig
    assert ed.verify(bytes.fromhex(pub), msg_b, produced)


def test_verify_rejects_tampering():
    seed = bytes(range(32))
    pub = ed.public_key_from_seed(seed)
    msg = b"truthprint pvsa message"
    sig = ed.sign(seed, msg)
    assert ed.verify(pub, msg, sig)
    assert not ed.verify(pub, msg + b"!", sig)
    bad = bytearray(sig)
    bad[0] ^= 1
    assert not ed.verify(pub, msg, bytes(bad))
    bad = bytearray(sig)
    bad[63] ^= 1
    assert not ed.verify(pub, msg, bytes(bad))
    other_pub = ed.public_key_from_seed(bytes(range(1, 33)))
    assert not ed.verify(other_pub, msg, sig)
    assert not ed.verify(pub, msg, sig[:-1])


def test_sign_is_deterministic_and_rejects_bad_sizes():
    seed = bytes([7] * 32)
    assert ed.sign(seed, b"x") == ed.sign(seed, b"x")
    with pytest.raises(ValueError):
        ed.public_key_from_seed(b"short")
    with pytest.raises(ValueError):
        ed.sign(b"short", b"x")
