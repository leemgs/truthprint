#!/usr/bin/env python3
"""Contract-width ablation and fidelity/specificity frontier on the committed run.

Every number here is derived from files already in the repository -- the raw
NLLB run under ``paper/results/realmt_b2/`` and the closed-domain fact
generator used for the collision floor (800 facts, seed 7). No model is run.

The paper evaluates three named contracts (core6, robust7, full9). This script
asks the mechanism question a reviewer is likely to ask next: *which protected
field buys what?* For a contract ``C``:

  * **coverage** -- sentence TPR on the 4,800 real NLLB translations and
    document attribution under the majority rule, re-extracted with the
    committed Stage-2 lexicon (identical to ``eval_provenance.py``);
  * **specificity** -- the contract-collision floor ``f_C`` (unbiased pairwise
    collision probability over 800 generated facts), its Shannon and
    collision (Renyi-2) entropy, and the per-pair false-attribution prediction
    of the collision model at 16 sentences (``eval_scale_model.py``);
  * **boundary fragility** -- documents sitting exactly on the majority
    boundary (8/16), i.e. what one extra sentence error would flip.

Contracts: the three named ones, every leave-one-field-out subset of core6,
and core6 plus each field it leaves out (patient, modality, causation).

It also reports two dependence diagnostics behind the binomial model: the
pairwise phi correlation between core6 field errors and the share of core6
sentence failures in which each field is wrong.

Usage:
    python3 scripts/eval_contract_ablation.py
"""
from __future__ import annotations

import json
import math
import random
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))

from truthprint.challenge import ext_invariants, sample_fact  # noqa: E402
from truthprint.multilingual import FIELDS, extract_invariants  # noqa: E402
from truthprint.provenance import CONTRACTS, contract_digest  # noqa: E402
from truthprint.semantic_fp import space_size  # noqa: E402

RESULTS = ROOT / "paper" / "results"
DIGITS = 12
CONDITIONS = ("rt", "ko", "hi", "zh", "ar", "de")
_LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
N_FACTS = 800
SEED = 7
TAU_BITS = 32
SENTENCES_PER_DOC = 16
THRESHOLD = 8  # ceil(16 / 2): the majority document rule


def quantize(value: float) -> float:
    return round(value, DIGITS)


def _canon(fields: list[str]) -> list[str]:
    return [f for f in FIELDS if f in fields]


def contract_set() -> dict[str, list[str]]:
    """Named contracts plus leave-one-out and add-one neighbours of core6."""
    core = CONTRACTS["core6"]
    out: dict[str, list[str]] = {name: _canon(fields) for name, fields in CONTRACTS.items()}
    for drop in core:
        out[f"core6_minus_{drop}"] = _canon([f for f in core if f != drop])
    for add in ("patient", "modality", "causation"):
        name = f"core6_plus_{add}"
        out[name] = _canon(core + [add])
    return out


def extract_correctness(folder: Path) -> dict[str, dict[str, dict[str, bool]]]:
    """cond -> sent_id -> {field: recovered correctly} on the committed raw run."""
    src: dict[str, dict] = {}
    docs: dict[str, list[str]] = defaultdict(list)
    for line in (folder / "01_source_items.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        for fact in row["facts"]:
            src[fact["sent_id"]] = fact
            docs[row["doc_id"]].append(fact["sent_id"])
    ok: dict[str, dict[str, dict[str, bool]]] = defaultdict(dict)
    for line in (folder / "02_transformations.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        t = json.loads(line)
        tag = t["transform_id"].rsplit("-", 1)[1]
        lang = _LANG.get(tag)
        sid = t["sent_id"]
        if lang is None or sid not in src:
            continue
        got = extract_invariants(t.get("output_text", ""), lang)
        ok[tag][sid] = {f: got[f] == src[sid][f] for f in FIELDS}
    ok["__docs__"] = docs  # type: ignore[assignment]
    return ok


def contract_coverage(ok, docs, fields: list[str]) -> dict:
    per_cond = {}
    for cond in CONDITIONS:
        flags = {sid: all(d[f] for f in fields) for sid, d in ok[cond].items()}
        n = len(flags)
        hits = sum(1 for v in flags.values() if v)
        ks = [sum(1 for sid in docs[d] if flags.get(sid)) for d in sorted(docs)
              if any(sid in flags for sid in docs[d])]
        attributed = sum(1 for k in ks if k >= THRESHOLD)
        at_boundary = sum(1 for k in ks if k == THRESHOLD)
        one_more = sum(1 for k in ks if k >= THRESHOLD + 1)
        per_cond[cond] = {
            "n_sent": n,
            "sentence_tpr": quantize(hits / n),
            "n_doc": len(ks),
            "document_attribution": quantize(attributed / len(ks)),
            "docs_at_boundary": at_boundary,
            "attribution_after_one_more_sentence_error": quantize(one_more / len(ks)),
        }
    tprs = [per_cond[c]["sentence_tpr"] for c in CONDITIONS]
    docs_attr = [per_cond[c]["document_attribution"] for c in CONDITIONS]
    return {
        "per_condition": per_cond,
        "mean_sentence_tpr": quantize(sum(tprs) / len(tprs)),
        "min_sentence_tpr": min(tprs),
        "max_sentence_tpr": max(tprs),
        "min_document_attribution": min(docs_attr),
        "max_document_attribution": max(docs_attr),
    }


def contract_floor(facts: list[dict], fields: list[str]) -> dict:
    digests = [contract_digest(inv, fields).hex() for inv in facts]
    counts = Counter(digests)
    n = len(digests)
    probs = [c / n for c in counts.values()]
    pairwise = (sum(c * (c - 1) for c in counts.values()) / (n * (n - 1))) if n > 1 else float("nan")
    shannon = -sum(p * math.log2(p) for p in probs)
    renyi2 = -math.log2(sum(p * p for p in probs))
    return {
        "space_size": space_size(fields),
        "distinct_observed": len(counts),
        # math.log2 is libm-dependent in its last bits; 6 decimals keeps the
        # committed file byte-stable across Python/libm builds (the paper
        # quotes two decimals). The collision probability itself is a rational
        # of integer counts and stays at 12 decimals.
        "shannon_entropy_bits": round(shannon, 6),
        "collision_entropy_bits": round(renyi2, 6),
        "collision_prob": quantize(pairwise),
    }


def binom_tail(p: float, n: int) -> float:
    k = (n + 1) // 2
    return sum(comb(n, i) * p**i * (1.0 - p) ** (n - i) for i in range(k, n + 1))


def predicted_pair_rate(floor: float, n: int = SENTENCES_PER_DOC) -> tuple[float, float]:
    """(quantized, raw) per-pair false-attribution prediction at n sentences."""
    q = 1.0 - (1.0 - floor) ** n
    raw = binom_tail(q, n)
    return quantize(raw), raw


def _phi(a: list[int], b: list[int]) -> float:
    n = len(a)
    ea, eb = sum(a) / n, sum(b) / n
    eab = sum(x * y for x, y in zip(a, b)) / n
    den = math.sqrt(ea * (1 - ea) * eb * (1 - eb))
    return (eab - ea * eb) / den if den else 0.0


def dependence_diagnostics(ok) -> dict:
    core = CONTRACTS["core6"]
    pairs = [(a, b) for i, a in enumerate(core) for b in core[i + 1:]]
    pooled = {f: [] for f in core}
    per_cond = {}
    for cond in CONDITIONS:
        e = {f: [0 if d[f] else 1 for d in ok[cond].values()] for f in core}
        for f in core:
            pooled[f].extend(e[f])
        phis = {f"{a}~{b}": quantize(_phi(e[a], e[b])) for a, b in pairs}
        top = max(phis.items(), key=lambda kv: abs(kv[1]))
        per_cond[cond] = {"pairwise_phi": phis, "max_abs_phi": quantize(abs(top[1])),
                          "max_abs_pair": top[0]}
    pooled_phi = {f"{a}~{b}": quantize(_phi(pooled[a], pooled[b])) for a, b in pairs}
    top_pooled = max(pooled_phi.items(), key=lambda kv: abs(kv[1]))
    failure_share = {}
    for cond in CONDITIONS:
        fails = [sid for sid, d in ok[cond].items() if not all(d[f] for f in core)]
        failure_share[cond] = {
            "n_fail": len(fails),
            **{f: quantize(sum(1 for sid in fails if not ok[cond][sid][f]) / len(fails))
               for f in core},
        } if fails else {"n_fail": 0, **{f: 0.0 for f in core}}
    return {
        "pooled_pairwise_phi": pooled_phi,
        "pooled_max_abs_phi": quantize(abs(top_pooled[1])),
        "pooled_max_abs_pair": top_pooled[0],
        "per_condition": per_cond,
        "core6_failure_share_by_field": failure_share,
    }


def tag_length_sensitivity(floors: dict[str, float]) -> dict:
    """Sentence-level acceptance floor max(2^-tau, f_C) for a range of tag lengths."""
    taus = (8, 16, 24, 32, 48, 64)
    out = {}
    for name, f in floors.items():
        out[name] = {str(t): quantize(max(2.0 ** (-t), f)) for t in taus}
    return out


def analyse(folder: str | Path = RESULTS / "realmt_b2") -> dict:
    folder = Path(folder)
    ok = extract_correctness(folder)
    docs = ok.pop("__docs__")
    rng = random.Random(SEED)
    facts = [ext_invariants(sample_fact(rng)) for _ in range(N_FACTS)]

    result: dict = {
        "folder": "paper/results/realmt_b2" if folder.name == "realmt_b2" else folder.name,
        "n_facts": N_FACTS, "seed": SEED, "tau_bits": TAU_BITS,
        "sentences_per_doc": SENTENCES_PER_DOC, "threshold": THRESHOLD,
        "conditions": list(CONDITIONS),
        "contracts": {},
    }
    floors: dict[str, float] = {}
    for name, fields in contract_set().items():
        floor = contract_floor(facts, fields)
        floors[name] = floor["collision_prob"]
        pred, raw_pred = predicted_pair_rate(floor["collision_prob"])
        result["contracts"][name] = {
            "fields": fields,
            "n_fields": len(fields),
            **floor,
            "predicted_false_attribution_per_pair_n16": pred,
            # 1/raw_pred amplifies a 1-ulp libm difference in the tiny full9
            # tail; 6 significant digits keep the file identical across builds.
            "ledger_docs_for_one_false_attribution_n16":
                float(f"{1.0 / raw_pred:.6g}") if raw_pred > 0 else None,
            **contract_coverage(ok, docs, fields),
        }
    result["dependence"] = dependence_diagnostics(ok)
    result["tag_length_floor"] = tag_length_sensitivity(
        {k: floors[k] for k in CONTRACTS})
    return result


# ---------------------------------------------------------------- formatting

def _fmt_md(r: dict) -> str:
    L = ["# Contract-width ablation and fidelity/specificity frontier", "",
         "Derived from the committed raw NLLB run (`paper/results/realmt_b2/`) and the "
         f"closed-domain generator ({r['n_facts']} facts, seed {r['seed']}); no model is run. "
         "Sentence TPR and document attribution (majority of "
         f"{r['sentences_per_doc']} sentences) are re-extracted with the Stage-2 lexicon; "
         "the floor is the unbiased pairwise contract-collision probability; the per-pair "
         "prediction is the collision model at 16 sentences (`eval_scale_model.py`).", ""]
    names = ["core6"] + [f"core6_minus_{f}" for f in CONTRACTS["core6"]] + \
            ["core6_plus_patient", "core6_plus_modality", "core6_plus_causation", "full9"]
    L += ["## Frontier: coverage vs. specificity (mean over the six conditions)", "",
          "| Contract | Fields | floor f | H2 (b) | mean TPR | doc attr. (range) | pred. FA/pair | ledger for 1 FA |",
          "|---|---|---:|---:|---:|---:|---:|---:|"]
    for name in names:
        c = r["contracts"][name]
        fa = c["predicted_false_attribution_per_pair_n16"]
        led = c["ledger_docs_for_one_false_attribution_n16"]
        led_s = "—" if led is None else (f"{led:.3e}" if led >= 1e5 else f"{led:,.0f}")
        L.append(f"| `{name}` | {', '.join(c['fields'])} | {c['collision_prob']:.2e} | "
                 f"{c['collision_entropy_bits']:.2f} | {c['mean_sentence_tpr']:.3f} | "
                 f"{c['min_document_attribution']:.2f}–{c['max_document_attribution']:.2f} | "
                 f"{fa:.2e} | {led_s} |")
    L += ["", "## Per-condition sentence TPR and document attribution", ""]
    for name in ("core6", "core6_minus_predicate", "robust7", "core6_plus_patient", "full9"):
        c = r["contracts"][name]
        tpr = " | ".join(f"{c['per_condition'][k]['sentence_tpr']:.3f}" for k in r["conditions"])
        doc = " | ".join(f"{c['per_condition'][k]['document_attribution']:.2f}" for k in r["conditions"])
        L += [f"`{name}`", "", "| | " + " | ".join(r["conditions"]) + " |", "|---|" + "---|" * 6,
              "| sentence TPR | " + tpr + " |", "| doc attribution | " + doc + " |", ""]
    core = r["contracts"]["core6"]
    L += ["## Majority-boundary fragility (core6)", "",
          "| Cond. | docs | attributed | exactly 8/16 | attribution if one more sentence fails |",
          "|---|---:|---:|---:|---:|"]
    for k in r["conditions"]:
        p = core["per_condition"][k]
        L.append(f"| {k} | {p['n_doc']} | {p['document_attribution']:.2f} | {p['docs_at_boundary']} | "
                 f"{p['attribution_after_one_more_sentence_error']:.2f} |")
    dep = r["dependence"]
    L += ["", "## Dependence diagnostics (core6)", "",
          f"Pooled pairwise error correlation: max |phi| = {dep['pooled_max_abs_phi']:.3f} "
          f"({dep['pooled_max_abs_pair']}). Per-condition max |phi|: " +
          ", ".join(f"{k} {dep['per_condition'][k]['max_abs_phi']:.3f}" for k in r["conditions"]) + ".", "",
          "Share of core6 sentence failures in which each field is wrong:", "",
          "| Cond. | failures | " + " | ".join(CONTRACTS["core6"]) + " |",
          "|---|---:|" + "---:|" * 6]
    for k in r["conditions"]:
        f = dep["core6_failure_share_by_field"][k]
        L.append(f"| {k} | {f['n_fail']} | " + " | ".join(f"{f[x]:.2f}" for x in CONTRACTS["core6"]) + " |")
    L += ["", "## Tag-length sensitivity: sentence-level floor max(2^-tau, f_C)", "",
          "| Contract | " + " | ".join(f"tau={t}" for t in (8, 16, 24, 32, 48, 64)) + " |",
          "|---|" + "---:|" * 6]
    for name in ("core6", "robust7", "full9"):
        row = r["tag_length_floor"][name]
        L.append(f"| `{name}` | " + " | ".join(f"{row[str(t)]:.2e}" for t in (8, 16, 24, 32, 48, 64)) + " |")
    return "\n".join(L) + "\n"


def main() -> int:
    result = analyse()
    out_dir = RESULTS
    (out_dir / "contract_ablation.json").write_text(
        json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    md = _fmt_md(result)
    (out_dir / "contract_ablation.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
