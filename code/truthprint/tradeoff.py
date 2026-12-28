"""Reliability-specificity trade-off of typed contracts (information theory).

A contract ``C`` (a subset of the nine typed fields) has two measured
coordinates under a transformation ``A``:

* **specificity** ``B(C) = H_2(C)`` in bits (collision entropy); it fixes the
  false-positive floor ``f_C = 2**-H_2(C)``;
* **reliability loss** ``L_A(C) = -log2 s_A(C)`` in bits, where ``s_A(C)`` is
  the measured sentence preservation rate; by the majority-rule corollary the
  document verdict needs ``L_A(C) <= 1`` bit.

Under field independence (Assumption 2 of the paper) both coordinates are
additive over fields: ``B(C) = sum_f h_f`` and ``L_A(C) = sum_f l_f(A)`` with
``h_f = H_2(f)`` and ``l_f(A) = -log2 r_f(A)``.  The achievable (L, B) set is
therefore a 0–1 knapsack over field subsets; its Pareto frontier is obtained
by maximizing ``sum h_f`` subject to ``sum l_f <= budget``.  The module
provides the empirical estimators and the exact subset enumeration used by
``scripts/eval_tradeoff.py``.
"""
from __future__ import annotations

import math
from collections import Counter
from itertools import combinations
from typing import Iterable, Sequence

__all__ = [
    "entropy_bits", "collision_entropy_bits", "collision_probability",
    "mutual_information_bits", "conditional_entropy_bits", "binomial_tail",
    "knapsack_exact", "pareto_front", "exchange_rates",
]


def _counts(values: Iterable) -> tuple[Counter, int]:
    c = Counter(values)
    return c, sum(c.values())


def entropy_bits(values: Iterable) -> float:
    """Plug-in Shannon entropy (bits)."""
    c, n = _counts(values)
    return -sum((k / n) * math.log2(k / n) for k in c.values()) if n else 0.0


def collision_probability(values: Iterable, unbiased: bool = True) -> float:
    """Collision probability sum_v p(v)^2 (unbiased pairwise estimate)."""
    c, n = _counts(values)
    if n < 2:
        return 0.0
    if unbiased:
        return sum(k * (k - 1) for k in c.values()) / (n * (n - 1))
    return sum((k / n) ** 2 for k in c.values())


def collision_entropy_bits(values: Iterable, unbiased: bool = True) -> float:
    c = collision_probability(values, unbiased=unbiased)
    return -math.log2(c) if c > 0 else float("inf")


def _joint_counts(pairs: Sequence[tuple]) -> tuple[Counter, int]:
    c = Counter(pairs)
    return c, len(pairs)


def mutual_information_bits(pairs: Sequence[tuple]) -> float:
    """Empirical mutual information I(X; Y) in bits (plug-in)."""
    c, n = _joint_counts(pairs)
    if n == 0:
        return 0.0
    cx = Counter(x for x, _ in pairs)
    cy = Counter(y for _, y in pairs)
    mi = 0.0
    for (x, y), k in c.items():
        pxy = k / n
        mi += pxy * math.log2(pxy / ((cx[x] / n) * (cy[y] / n)))
    return mi


def conditional_entropy_bits(pairs: Sequence[tuple]) -> float:
    """``H(X | Y) = H(X) - I(X; Y)`` from pairs ``(x, y)``."""
    if not pairs:
        return 0.0
    return entropy_bits([x for x, _ in pairs]) - mutual_information_bits(pairs)


def binomial_tail(n: int, p: float) -> float:
    """Majority-rule attribution probability P[Binom(n, p) >= ceil(n/2)]."""
    k = (n + 1) // 2
    return sum(math.comb(n, i) * p ** i * (1.0 - p) ** (n - i)
               for i in range(k, n + 1))


def knapsack_exact(items: Sequence[dict], budget: float,
                   value_key: str = "bits", weight_key: str = "loss") -> dict:
    """Exhaustive 0–1 knapsack over ≤ 20 items; returns best feasible subset.

    Each item is a dict with a name (``name``), a value in bits and a weight
    in loss bits.  Ties keep the subset with fewer items (more parsimonious);
    if no non-empty subset fits, the empty subset is returned.
    """
    n = len(items)
    if n > 20:
        raise ValueError("exhaustive knapsack supports at most 20 items")
    best = {"names": [], "value": 0.0, "weight": 0.0}
    for r in range(1, n + 1):
        for combo in combinations(range(n), r):
            weight = sum(items[i][weight_key] for i in combo)
            if weight > budget + 1e-12:
                continue
            value = sum(items[i][value_key] for i in combo)
            if (value > best["value"] + 1e-12 or
                    (abs(value - best["value"]) <= 1e-12 and weight < best["weight"] - 1e-12)):
                best = {"names": [items[i]["name"] for i in combo],
                        "value": value, "weight": weight}
    return best


def pareto_front(points: Sequence[dict], loss_key: str = "loss",
                 bits_key: str = "bits") -> list[dict]:
    """Non-dominated points: no other point has <= loss and >= bits."""
    out = []
    for p in points:
        dominated = any(
            q is not p and q[loss_key] <= p[loss_key] and q[bits_key] >= p[bits_key]
            and (q[loss_key] < p[loss_key] or q[bits_key] > p[bits_key])
            for q in points)
        if not dominated:
            out.append(p)
    return sorted(out, key=lambda x: x[loss_key])


def exchange_rates(front: Sequence[dict], loss_key: str = "loss",
                   bits_key: str = "bits") -> list[dict]:
    """Marginal bits bought per additional loss bit along the frontier."""
    rows = []
    for a, b in zip(front, front[1:]):
        dl = b[loss_key] - a[loss_key]
        db = b[bits_key] - a[bits_key]
        rows.append({
            "from": a.get("name"), "to": b.get("name"),
            "delta_bits": db, "delta_loss_bits": dl,
            "bits_per_loss_bit": (db / dl) if dl > 1e-12 else None,
        })
    return rows
