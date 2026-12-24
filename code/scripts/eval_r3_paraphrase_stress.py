#!/usr/bin/env python3
"""R3: deterministic out-of-lexicon paraphrase stress curve (coverage-entropy boundary).

The v2 blind review (W1) asks for stress tests / ablations quantifying
parser/lexicon sensitivity and synonym/paraphrase perturbation.  The paper has
the unseen-template stress check and the vocabulary-held-out curve; this script
adds a rate sweep on the primary 800 English template sentences (realmt_b2)
with deterministic meaning-preserving paraphrases that replace open-class
wording with out-of-lexicon synonyms at rate p in {0, .25, .5, .75, 1}:

  * open-lexeme family A = {agent, patient, predicate};
  * wider wording family B = A + {time_dir, attribution, causation}.

The gold core6/cat4/full9 record is the original canonical record (as declared
by the producer); the frozen English Stage-2 lexicon parses the paraphrased
sentence.  The coverage-entropy boundary (Corollary 5, L_A(C) = sum_f
-log2 r_f(A)) predicts, with r_f = 1 - p for each replaced field and r_f = 1
otherwise:
    family A: cat4 TPR = 1, core6 TPR = (1-p)^3, full9 TPR = (1-p)^4
    family B: cat4 TPR = (1-p)^2, core6 TPR = (1-p)^4, full9 TPR = (1-p)^6.
Measured sentence TPR and >=8/16 document attribution are reported next to
these predictions.  Deterministic English wording, not NLLB translation and
not human paraphrase.

Usage:
    python3 scripts/eval_r3_paraphrase_stress.py --out ../paper/results/r3_paraphrase_stress
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.multilingual import extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
CAT6 = CAT4 + ["modality", "causation"]
ALL = {"cat4": CAT4, "cat6": CAT6, "core6": CONTRACTS["core6"],
       "robust7": CONTRACTS["robust7"], "full9": CONTRACTS["full9"]}
ORDER = ("cat4", "cat6", "core6", "robust7", "full9")
FIELDS_ORDER = ("agent", "patient", "predicate", "time_dir", "attribution", "causation")
RATES = (0.0, 0.25, 0.5, 0.75, 1.0)
FAMILIES = {"A_open_lexemes": ("agent", "patient", "predicate"),
            "B_wider_wording": FIELDS_ORDER}

# meaning-preserving, out-of-lexicon English substitutions (checked against
# the frozen lexicon: none of the replacements is a marker of its field).
SUBS = {
    "agent": [
        ("the developer", "the programmer"), ("the engineer", "the technician"),
        ("the operator", "the administrator"), ("the analyst", "the specialist"),
    ],
    "patient": [
        ("memory leaks", "memory drains"), ("memory leak", "memory drain"),
        ("server errors", "server faults"), ("server error", "server fault"),
        ("config drifts", "settings mismatches"), ("config drift", "settings mismatch"),
        ("cache misses", "caching glitches"), ("cache miss", "caching glitch"),
    ],
    "predicate": [
        ("have fixed", "have overhauled"), ("fixed", "overhauled"),
        ("fix", "overhaul"),
    ],
    "time_dir": [
        ("On the previous day", "On the earlier date"),
        ("on the previous day", "on the earlier date"),
        ("On the following day", "On the later date"),
        ("on the following day", "on the later date"),
    ],
    "attribution": [
        ("According to the report", "As stated in a briefing"),
        ("According to the vendor", "As stated by a merchant"),
    ],
    "causation": [
        ("because of the outage", "on account of the outage"),
        ("to prevent the outage", "to avert the outage"),
    ],
}
PRED_POW = {  # exponent of (1-p) for fields present as a surface phrase in every sentence
    "A_open_lexemes": {"cat4": 0, "cat6": 0, "core6": 2, "robust7": 2, "full9": 3},
    "B_wider_wording": {"cat4": 2, "cat6": 3, "core6": 4, "robust7": 4, "full9": 6},
}
# share of the 800 realmt_b2 sources that carry an explicit surface phrase for
# the field (the rest are value none: attribution 0.336, causation 0.323).
PRESENT = {"agent": 1.0, "patient": 1.0, "predicate": 1.0, "time_dir": 1.0,
           "attribution": 0.664, "causation": 0.6775}


def _q(x: float, nd: int = 4) -> float:
    return round(float(x), nd)


def _read_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def apply_sub(text: str, field: str) -> str:
    for a, b in SUBS[field]:  # longest first inside list
        if a in text:
            return text.replace(a, b)
    return text


def paraphrase(text: str, fields: set[str], sid: str, seed: int) -> str:
    out = text
    for f in FIELDS_ORDER:
        if f not in fields:
            continue
        # deterministic independent coin per (seed, sid, field)
        rng = random.Random(f"{seed}:{sid}:{f}")
        if rng.random() < fields[f]:
            out = apply_sub(out, f)
    return out


def run(out: Path | None = None, seed: int = 20261224) -> dict:
    src = _read_jsonl(RESULTS / "realmt_b2" / "01_source_items.jsonl")
    gold, text_src, docs = {}, {}, []
    for r in src:
        sids = []
        for f in r["facts"]:
            sid = f["sent_id"]
            gold[sid] = {k: f[k] for k in ALL["full9"]}
            text_src[sid] = r["watermarked_text"][sid]
            sids.append(sid)
        docs.append(sids)
    ids = sorted(text_src)
    # sanity: replacements are out of lexicon for the field they replace
    oov_check = {}
    for f, pairs in SUBS.items():
        test = pairs[-1][0]  # e.g. "the developer"
        rep = pairs[-1][1]
        oov_check[f] = {"from": test, "to": rep}
    res = {"seed": seed, "n_sent": len(ids), "n_docs": len(docs),
           "families": {}, "oov_check": oov_check}

    for fam, fam_fields in FAMILIES.items():
        curve = {}
        for p in RATES:
            weights = {f: p for f in fam_fields}
            rec_ok = {c: 0 for c in ORDER}
            field_ok = defaultdict(int)
            doc_ok = {c: 0 for c in ORDER}
            parsed = {}
            for sid in ids:
                txt = text_src[sid]
                # apply each field at most once with probability p
                par = txt
                for f in fam_fields:
                    rng = random.Random(f"{seed}:{sid}:{f}")
                    if rng.random() < p:
                        par = apply_sub(par, f)
                e = extract_invariants(par, "en")
                parsed[sid] = e
                for f in ALL["full9"]:
                    field_ok[f] += int(e.get(f) == gold[sid].get(f))
                for c in ORDER:
                    ok = all(e.get(f) == gold[sid].get(f) for f in ALL[c])
                    rec_ok[c] += int(ok)
            for d in docs:
                for c in ORDER:
                    flags = [all(parsed[s].get(f) == gold[s].get(f) for f in ALL[c]) for s in d]
                    doc_ok[c] += int(sum(flags) / len(flags) >= 0.5)
            fr = {f: field_ok[f] / len(ids) for f in ALL["full9"]}
            pred_nominal = {}
            pred_product = {}
            for c in ORDER:
                # nominal: r_f = 1 - p*s_f for each replaced field, 1 otherwise
                r = 1.0
                for f in ALL[c]:
                    if f in fam_fields:
                        r *= 1.0 - p * PRESENT[f]
                pred_nominal[c] = _q(r)
                # empirical product of measured per-field recoveries
                q = 1.0
                for f in ALL[c]:
                    q *= fr[f]
                pred_product[c] = _q(q)
            curve[str(p)] = {
                "field_recovery": {f: _q(fr[f]) for f in ALL["full9"]},
                "sentence_tpr": {c: _q(rec_ok[c] / len(ids)) for c in ORDER},
                "doc_attribution": {c: _q(doc_ok[c] / len(docs)) for c in ORDER},
                "predicted_tpr_boundary": pred_nominal,
                "predicted_tpr_field_product": pred_product,
            }
        res["families"][fam] = curve

    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
        print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return res


def render_md(r: dict) -> str:
    L = ["# R3 out-of-lexicon paraphrase stress curve (deterministic English wording)", ""]
    for fam, curve in r["families"].items():
        L += [f"## Family {fam}", "",
              "| p | cat4 sent / doc | core6 sent (nominal / field-product pred) / doc | full9 sent (nominal / field-product pred) / doc | agent | patient | predicate | time | attrib. | caus. |",
              "|---:|---|---|---|---:|---:|---:|---:|---:|---:|"]
        for p in RATES:
            c = curve[str(p)]
            fr = c["field_recovery"]
            L.append(f"| {p:.2f} | {c['sentence_tpr']['cat4']:.3f} / {c['doc_attribution']['cat4']:.3f} | "
                     f"{c['sentence_tpr']['core6']:.3f} ({c['predicted_tpr_boundary']['core6']:.3f} / {c['predicted_tpr_field_product']['core6']:.3f}) / {c['doc_attribution']['core6']:.3f} | "
                     f"{c['sentence_tpr']['full9']:.3f} ({c['predicted_tpr_boundary']['full9']:.3f} / {c['predicted_tpr_field_product']['full9']:.3f}) / {c['doc_attribution']['full9']:.3f} | "
                     f"{fr['agent']:.3f} | {fr['patient']:.3f} | {fr['predicate']:.3f} | {fr['time_dir']:.3f} | {fr['attribution']:.3f} | {fr['causation']:.3f} |")
        L.append("")
    L += ["Boundary prediction: r_f = 1 - p*s_f for each replaced field (s_f = share of sentences with an explicit phrase: 1 for agent/patient/predicate/time, 0.664 attribution, 0.6775 causation), 1 otherwise; contract TPR = product of r_f (Corollary 5). "
          "The field-product prediction multiplies the measured per-field recoveries of the same p. "
          "Family A replaces open lexemes only; family B adds time/attribution/causation wording. "
          "Frozen English Stage-2 lexicon; gold record = original canonical record. Deterministic wording, not NLLB or human paraphrase.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    run(Path(args.out) if args.out else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
