"""Command-line interface: ``truthprint {selftest,demo-core,demo-linguistic,repro-table}``."""
from __future__ import annotations

import argparse
import random

from .core import Truthprint
from .invariants import canonical_digest
from .linguistic import (Fact, LinguisticCodec, invariant_preserving_transform,
                         negate_transform, doc_invariants)
from .payload import verify_payload
from .util import zero_success_upper_bound

_KEY = b"truthprint-demo-key-0123456789abc"


def _demo_core(seed: int = 7) -> bool:
    rng = random.Random(seed)
    tp = Truthprint(_KEY, msg_len=16, tag_bits=32, code_n=96)
    inv = {"events": [{"predicate": "FIX", "agent": "developer",
                       "patient": "server_error", "polarity": "positive"}]}
    msg = [rng.randint(0, 1) for _ in range(16)]
    nonce = tp.new_nonce()
    options = tp.encode(inv, msg, nonce)

    n_erase = int(0.30 * tp.n_carriers)
    erased = set(rng.sample(range(tp.n_carriers), n_erase))
    mask = [j in erased for j in range(tp.n_carriers)]
    r = tp.detect(inv, options, nonce, mask)
    print(f"[P1] {n_erase}/{tp.n_carriers} erased -> attributed={r.attributed} "
          f"msg_ok={r.message == msg}")

    tampered = {"events": [{"predicate": "FIX", "agent": "developer",
                            "patient": "server_error", "polarity": "negative"}]}
    rt = tp.detect(tampered, options, nonce, mask)
    print(f"[P2] invariant tamper -> attributed={rt.attributed} (expect False)")

    fp = 0
    trials = 20000
    for _ in range(trials):
        rinv = {"events": [{"predicate": "SAY", "agent": f"x{rng.randint(0,9)}",
                            "polarity": rng.choice(["positive", "negative"])}]}
        ropts = [rng.randint(0, 1) for _ in range(tp.n_carriers)]
        if tp.detect(rinv, ropts, tp.new_nonce()).attributed:
            fp += 1
    observed_upper = zero_success_upper_bound(trials)
    print(f"[P3] authenticated false positives over {trials} docs -> {fp}; "
          f"95% zero-count upper bound={observed_upper:.1e}; "
          f"per-test tag bound=2^-32={2**-32:.1e}")
    return r.attributed and r.message == msg and not rt.attributed and fp == 0


def _demo_linguistic(seed: int = 23) -> bool:
    rng = random.Random(seed)
    agents = ["the developer", "the auditor", "the operator", "the vendor"]
    patients = ["the server error", "the config drift", "the data leak",
                "the build failure"]
    n = 32
    facts = [Fact(agents[i % 4], patients[(i * 3) % 4]) for i in range(n)]
    codec = LinguisticCodec(_KEY, n_sentences=n, msg_len=12, tag_bits=20)
    msg = [rng.randint(0, 1) for _ in range(12)]
    nonce = codec.core.new_nonce()
    sentences = codec.encode(facts, msg, nonce)
    print(f"[example] {sentences[0]!r}")

    transformed, reliability = [], []
    for s in sentences:
        s2, rel = invariant_preserving_transform(s, rng, 0.30)
        transformed.append(s2)
        reliability.append(rel)
    r = codec.detect(transformed, nonce, reliability)
    print(f"[L1/L2] erasures={r.erasures}/{2*n} -> attributed={r.attributed} "
          f"msg_ok={r.message == msg}")

    tampered = [negate_transform(sentences[0])] + sentences[1:]
    rt = codec.detect(tampered, nonce)
    print(f"[L3] negation tamper -> attributed={rt.attributed} (expect False)")
    return r.attributed and r.message == msg and not rt.attributed


def _repro_table(seed: int = 11) -> bool:
    rng = random.Random(seed)
    tp = Truthprint(_KEY, msg_len=16, tag_bits=32, code_n=96)
    inv = {"events": [{"predicate": "FIX", "polarity": "positive"}]}
    print("erasure_frac  recovery_rate (500 trials)")
    for frac in (0.10, 0.20, 0.30, 0.40, 0.42, 0.44, 0.45, 0.46, 0.48, 0.50, 0.52, 0.55, 0.60):
        ok = 0
        trials = 500
        for _ in range(trials):
            msg = [rng.randint(0, 1) for _ in range(16)]
            nonce = tp.new_nonce()
            opts = tp.encode(inv, msg, nonce)
            ne = int(frac * tp.n_carriers)
            er = set(rng.sample(range(tp.n_carriers), ne))
            mask = [j in er for j in range(tp.n_carriers)]
            r = tp.detect(inv, opts, nonce, mask)
            ok += int(r.attributed and r.message == msg)
        print(f"   {frac:.2f}          {ok/trials:.3f}")
    return True


def _challenge(seed: int = 20270101) -> bool:
    """Field-level tamper vs. embedding-similarity ablation (Stage-1)."""
    from .challenge import run_challenge, FIELDS
    r = run_challenge(n_docs=150, seed=seed, num_resamples=500)
    a, b = r["aggregate"], r["benign"]
    print(f"[challenge] theta*={r['embedding_theta']:.3f} "
          f"benign_retention={b['typed_retention'][0]:.3f} "
          f"embed_false_reject={b['embed_false_reject'][0]:.3f}")
    print(f"[challenge] tamper-detect: typed={a['typed_tamper_detect'][0]:.3f} "
          f"no_mac={a['nomac_tamper_detect'][0]:.3f} "
          f"embed={a['embed_tamper_detect'][0]:.3f} "
          f"threshold_inversion={a['threshold_inversion_rate'][0]:.3f}")
    for f in FIELDS:
        d = r["per_field"][f]
        print(f"    {f:<12} typed={d['typed_tamper_detect'][0]:.2f} "
              f"no_mac={d['nomac_tamper_detect'][0]:.2f} "
              f"embed={d['embed_tamper_detect'][0]:.2f} "
              f"tamper_cos={d['mean_cosine_tamper'][0]:.3f}")
    ok = (a["typed_tamper_detect"][0] == 1.0
          and a["nomac_tamper_detect"][0] == 0.0
          and a["embed_tamper_detect"][0] < 0.1
          and b["typed_retention"][0] >= 0.95)
    return ok


def _paraphrase(seed: int = 20270201) -> bool:
    """Paraphrase (RQ4) and schema-aware adaptive-attack (RQ7) robustness."""
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "eval_paraphrase",
        Path(__file__).resolve().parent.parent / "scripts" / "eval_paraphrase.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from .multilingual import extract_invariants as closed
    from .multilingual_ext import extract_invariants as extended
    r = mod.evaluate(n_docs=120, sents_per_doc=12, contracts=("core6",),
                     seed=seed, num_resamples=400, extractor=closed,
                     frontend="closed")
    re = mod.evaluate(n_docs=120, sents_per_doc=12, contracts=("core6",),
                      seed=seed, num_resamples=400, extractor=extended,
                      frontend="extended")
    a = r["contracts"]["core6"]["aggregate"]
    e = re["contracts"]["core6"]["aggregate"]
    print(f"[paraphrase] benign auth TPR={a['benign_auth_tpr'][0]:.3f} "
          f"(RQ4)  altering tamper-rej={a['altering_tamper_rejection'][0]:.3f}")
    print(f"[paraphrase] adaptive ValidRemoval (RQ7): closed="
          f"{a['adaptive_valid_removal'][0]:.3f} -> extended="
          f"{e['adaptive_valid_removal'][0]:.3f} (defended); "
          f"held-out novel={e['adaptive_novel_valid_removal'][0]:.3f} "
          f"(coverage bound); literal-Eq4={a['adaptive_valid_removal_literalEq4'][0]:.3f}")
    # closed vulnerable, extended defends without breaking tamper/benign, novel bound
    return (a["benign_auth_tpr"][0] >= 0.99
            and a["altering_tamper_rejection"][0] >= 0.99
            and a["adaptive_valid_removal"][0] >= 0.9
            and a["adaptive_valid_removal_literalEq4"][0] == 0.0
            and e["adaptive_valid_removal"][0] <= 0.02
            and e["altering_tamper_rejection"][0] >= 0.99
            and e["adaptive_novel_valid_removal"][0] >= 0.9)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="truthprint",
                                     description="Truthprint reference CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest", help="run both core and linguistic demos")
    sub.add_parser("demo-core", help="crypto/coding core demo")
    sub.add_parser("demo-linguistic", help="sentence-level round-trip demo")
    sub.add_parser("repro-table", help="regenerate the erasure-cliff table")
    sub.add_parser("challenge", help="field-level tamper vs. embedding ablation")
    sub.add_parser("paraphrase", help="paraphrase (RQ4) + adaptive-attack (RQ7) robustness")
    args = parser.parse_args(argv)

    if args.cmd == "demo-core":
        return 0 if _demo_core() else 1
    if args.cmd == "demo-linguistic":
        return 0 if _demo_linguistic() else 1
    if args.cmd == "repro-table":
        return 0 if _repro_table() else 1
    if args.cmd == "challenge":
        return 0 if _challenge() else 1
    if args.cmd == "paraphrase":
        return 0 if _paraphrase() else 1
    if args.cmd == "selftest":
        core_ok = _demo_core()
        linguistic_ok = _demo_linguistic()
        ok = core_ok and linguistic_ok
        print("SELFTEST:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
