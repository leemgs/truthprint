"""Document-attribution threshold sensitivity on the committed NLLB corpus.

Re-scores the id-addressed core6/robust7/full9 runs of eval_provenance.py with
the half-of-sentences rule replaced by other fractions. Pure CPU, no new data.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
_spec = importlib.util.spec_from_file_location("ep", ROOT / "code/scripts/eval_provenance.py")
ep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ep)

FRACTIONS = (0.25, 0.375, 0.5, 0.625, 0.75)
SENTS = 16            # sentences per document in the corpus
P_FP_MAX = 0.007      # worst sentence-level false-positive rate in provenance_realmt


def doc_fp_bound(frac: float, n: int = SENTS, p: float = P_FP_MAX) -> float:
    """Binomial upper tail P[X >= ceil(frac*n)] for independent sentence false positives."""
    k = -int(-frac * n // 1)
    return sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))


def main() -> int:
    folder = str(ROOT / "paper/results/realmt_b2")
    orig = ep.document_attribution
    out = {"fractions": list(FRACTIONS), "sentences_per_doc": SENTS,
           "p_fp_sentence_max": P_FP_MAX, "contracts": {}, "doc_false_positive_bound": {}}
    for f in FRACTIONS:
        ep.document_attribution = lambda flags, m, f=f: orig(flags, f)
        res = ep.evaluate(folder)
        for name, c in res["contracts"].items():
            out["contracts"].setdefault(name, {})[str(f)] = {
                k: round(v["document_attribution"][0], 3) for k, v in c["conditions"].items()}
        out["doc_false_positive_bound"][str(f)] = doc_fp_bound(f)
    ep.document_attribution = orig
    res_dir = ROOT / "paper/results"
    (res_dir / "threshold_sensitivity.json").write_text(
        json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    langs = ("ko", "hi", "zh", "ar", "de", "rt")
    L = ["# Document-attribution threshold sensitivity (NLLB, 50 documents x 16 sentences)", "",
         "Fraction of a document's sentences that must verify. The paper uses 0.5.", ""]
    for name in ("core6", "robust7", "full9"):
        L += [f"## {name}", "", "| fraction | " + " | ".join(langs) + " | doc FP bound |",
              "|---|" + "---|" * (len(langs) + 1)]
        for f in FRACTIONS:
            row = out["contracts"][name][str(f)]
            L.append(f"| {f} | " + " | ".join(f"{row[l]:.2f}" for l in langs)
                     + f" | {out['doc_false_positive_bound'][str(f)]:.1e} |")
        L.append("")
    (res_dir / "threshold_sensitivity.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
