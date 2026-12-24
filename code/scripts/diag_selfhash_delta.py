#!/usr/bin/env python3
"""Diagnostic: does the official selfhash logit bias take effect on synthetic logits?

Runs the official ``WatermarkLogitsProcessor`` (``jwkirchenbauer/lm-watermarking``
at ``8292251``, ``extended_watermark_processor.py``; NOT vendored -- pass the
checkout with ``--official-repo``) on a synthetic vocabulary (V=2000, gamma 0.25,
delta 0 / 2 / 4, seeding_scheme ``selfhash``) and reports the measured green
fraction at temperature 0.7 for three next-token logit regimes:

* ``flat``     -- i.i.d. N(0,1) logits (high entropy);
* ``moderate`` -- i.i.d. N(0,3) logits;
* ``peaked``   -- N(0,1) logits with one token at +10 (overconfident, as in the
                  short templated rewrite sentences of the same-text protocol).

The point: the processor is active and delta raises the green fraction on
flat/moderate logits, but a single dominant logit leaves delta=2 and delta=4
without effect -- the official README notes that watermark strength is
proportional to the spike entropy of the distribution (its Theorem 4.2).

CPU only, deterministic (torch.manual_seed(0)); no model download.
Usage: python3 code/scripts/diag_selfhash_delta.py --official-repo <checkout>
"""
from __future__ import annotations

import argparse
import sys

import torch

V = 2000
STEPS = 300
T = 0.7
REGIMES = ("flat", "moderate", "peaked")
DELTAS = (0.0, 2.0, 4.0)


def _run(ewp, delta: float, regime: str) -> float:
    torch.manual_seed(0)
    vocab = list(range(V))
    proc = ewp.WatermarkLogitsProcessor(vocab=vocab, gamma=0.25, delta=delta,
                                        seeding_scheme="selfhash", select_green_tokens=True)
    seq = torch.randint(0, V, (8,)).tolist()
    for _ in range(STEPS):
        if regime == "peaked":
            logits = torch.randn(V) * 1.0
            logits[torch.randperm(V)[:1]] = 10.0
        elif regime == "moderate":
            logits = torch.randn(V) * 3.0
        else:
            logits = torch.randn(V) * 1.0
        x = torch.tensor(seq[-8:])[None]
        out = proc(x, logits[None].clone())[0]
        p = torch.softmax(out / T, dim=-1)
        seq.append(torch.multinomial(p, 1).item())
    green, n = 0, 0
    for t in range(len(seq) - STEPS + 3, len(seq)):
        ng = torch.tensor(seq[t - 3:t + 1])   # selfhash 4-gram = 3 context tokens + token
        gl = proc._get_greenlist_ids(ng)
        green += int(seq[t] in gl.tolist())
        n += 1
    return green / n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--official-repo", required=True,
                    help="path to a checkout of jwkirchenbauer/lm-watermarking at 8292251")
    args = ap.parse_args()
    sys.path.insert(0, args.official_repo)
    import extended_watermark_processor as ewp  # noqa: E402

    print(f"V={V} steps={STEPS} T={T} gamma=0.25 seeding_scheme=selfhash")
    for regime in REGIMES:
        for delta in DELTAS:
            print(f"{regime:9s} delta={delta:4.1f} green_fraction={_run(ewp, delta, regime):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
