"""Pure-Python RFC 8032 Ed25519 (stdlib only).

The Truthprint core has no runtime dependencies, so the publicly verifiable
attestation layer (:mod:`truthprint.pvsa`) ships its own reference Ed25519.
It follows RFC 8032 (``Ed25519``: SHA-512, twisted Edwards curve with
``a = -1``, extended coordinates) and is checked against the RFC 8032
section 7.1 test vectors in ``tests/test_ed25519.py``.  A faster library
backend (``cryptography``) is used by :mod:`truthprint.pvsa` when available;
Ed25519 signatures are deterministic, so both backends return byte-identical
signatures.
"""
from __future__ import annotations

import hashlib

__all__ = ["public_key_from_seed", "sign", "verify"]

P = 2**255 - 19
L = 2**252 + 27742317777372353535851937790883648493
D = (-121665 * pow(121666, P - 2, P)) % P
I = pow(2, (P - 1) // 4, P)


def _inv(x: int) -> int:
    return pow(x, P - 2, P)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * _inv(D * y * y + 1) % P
    x = pow(xx, (P + 3) // 8, P)
    if (x * x - xx) % P != 0:
        x = (x * I) % P
    if (x * x - xx) % P != 0:
        raise ValueError("not a point on the Edwards curve")
    return x


def _decode_point(s: bytes) -> tuple[int, int, int, int]:
    if len(s) != 32:
        raise ValueError("point encoding must be 32 bytes")
    y = int.from_bytes(s, "little")
    sign = (y >> 255) & 1
    y &= (1 << 255) - 1
    if y >= P:
        raise ValueError("point y coordinate out of range")
    x = _xrecover(y)
    if x == 0 and sign:
        raise ValueError("invalid sign bit for x = 0")
    if (x & 1) != sign:
        x = P - x
    return x, y, 1, (x * y) % P


def _encode_point(pt: tuple[int, int, int, int]) -> bytes:
    X, Y, Z, _T = pt
    zi = _inv(Z)
    x = (X * zi) % P
    y = (Y * zi) % P
    out = bytearray(y.to_bytes(32, "little"))
    out[31] |= (x & 1) << 7
    return bytes(out)


def _point_add(p: tuple[int, int, int, int], q: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    X1, Y1, Z1, T1 = p
    X2, Y2, Z2, T2 = q
    A = (Y1 - X1) * (Y2 - X2) % P
    B = (Y1 + X1) * (Y2 + X2) % P
    C = 2 * D * T1 * T2 % P
    Dd = 2 * Z1 * Z2 % P
    E = (B - A) % P
    F = (Dd - C) % P
    G = (Dd + C) % P
    H = (B + A) % P
    return (E * F) % P, (G * H) % P, (F * G) % P, (E * H) % P


def _point_double(p: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    X1, Y1, Z1, _T1 = p
    A = X1 * X1 % P
    B = Y1 * Y1 % P
    C = 2 * Z1 * Z1 % P
    H = (-(A + B)) % P
    E = ((X1 + Y1) * (X1 + Y1) - A - B) % P
    G = (B - A) % P
    F = (G - C) % P
    return (E * F) % P, (G * H) % P, (F * G) % P, (E * H) % P


# Base point B: y = 4/5, even x.
_BY = 4 * _inv(5) % P
_BX = _xrecover(_BY)
if _BX & 1:
    _BX = P - _BX
_B = (_BX, _BY, 1, (_BX * _BY) % P)
_IDENTITY = (0, 1, 1, 0)


def _scalar_mult(scalar: int, point: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    scalar %= L
    result = _IDENTITY
    addend = point
    while scalar:
        if scalar & 1:
            result = _point_add(result, addend)
        addend = _point_double(addend)
        scalar >>= 1
    return result


def _clamp(h32: bytes) -> int:
    b = bytearray(h32)
    b[0] &= 248
    b[31] &= 127
    b[31] |= 64
    return int.from_bytes(b, "little")


def _sha512(*parts: bytes) -> bytes:
    h = hashlib.sha512()
    for part in parts:
        h.update(part)
    return h.digest()


def public_key_from_seed(seed: bytes) -> bytes:
    """32-byte Ed25519 public key from a 32-byte seed (private key)."""
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    h = _sha512(seed)
    a = _clamp(h[:32])
    return _encode_point(_scalar_mult(a, _B))


def sign(seed: bytes, message: bytes) -> bytes:
    """Deterministic Ed25519 signature (64 bytes) of ``message``."""
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    h = _sha512(seed)
    a = _clamp(h[:32])
    prefix = h[32:]
    pub = _encode_point(_scalar_mult(a, _B))
    r = int.from_bytes(_sha512(prefix, message), "little") % L
    R = _encode_point(_scalar_mult(r, _B))
    k = int.from_bytes(_sha512(R, pub, message), "little") % L
    S = (r + k * a) % L
    return R + S.to_bytes(32, "little")


def verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """Return True iff ``signature`` is a valid Ed25519 signature."""
    if len(public) != 32 or len(signature) != 64:
        return False
    S = int.from_bytes(signature[32:], "little")
    if S >= L:
        return False
    try:
        A = _decode_point(public)
        R = _decode_point(signature[:32])
    except ValueError:
        return False
    k = int.from_bytes(_sha512(signature[:32], public, message), "little") % L
    lhs = _scalar_mult(S, _B)
    rhs = _point_add(R, _scalar_mult(k, A))
    try:
        return _encode_point(lhs) == _encode_point(rhs)
    except ValueError:
        return False
