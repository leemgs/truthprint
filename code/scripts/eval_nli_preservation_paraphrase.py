#!/usr/bin/env python3
"""R30 T2-1 — independent English NLI cross-check of the rule paraphrase operators.

Scores the pre-registered sample (400 sentence positions x 11 operators = 4,400 pairs,
seed 20261229 over the committed paraphrase corpus seed 20270201) with two real NLI
models from the local cache, in both directions (reference -> variant, variant ->
reference).  This is a real entailment model, NOT the token-overlap "NLI proxy" of
``eval_retrieval.py`` (that proxy is a directional token-coverage score).

Models (local HF cache, fp32 checkpoint run in bfloat16 on the avx512_bf16 CPU):
  * MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli (MIT)
  * cross-encoder/nli-MiniLM2-L6-H768 (Apache-2.0)

Also re-runs the deterministic closed-lexicon extraction on the same sampled variant
texts to report Truthprint core6 authentication (contract match vs. the reference
sentence's extracted record) inside / outside the NLI-preserved subset.

Usage (resumable; each call stops after --budget-cpu CPU-seconds):
  python3 scripts/eval_nli_preservation_paraphrase.py --model deberta
  python3 scripts/eval_nli_preservation_paraphrase.py --model minilm
  python3 scripts/eval_nli_preservation_paraphrase.py --finalize
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import r30_data as rd  # noqa: E402

OUT_DEFAULT = REPO / "paper" / "results" / "nli_preservation_paraphrase"
CKPT_DEFAULT = Path(os.environ.get("R30_CKPT_DIR", ".r30_ckpt"))
MODELS = {
    "deberta": {"name": "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli", "licence": "MIT"},
    "minilm": {"name": "cross-encoder/nli-MiniLM2-L6-H768", "licence": "Apache-2.0"},
}
CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
MAX_LENGTH = 128
BATCH = 32  # pairs -> 64 forward passes


def _cpu() -> float:
    r = resource.getrusage(resource.RUSAGE_SELF)
    return r.ru_utime + r.ru_stime


def ckpt_path(ckpt_dir: Path, model_key: str) -> Path:
    return ckpt_dir / f"nli_paraphrase_{model_key}.jsonl"


def load_done(path: Path) -> dict:
    done = {}
    if path.exists():
        for l in path.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l)
                done[(r["op"], r["pos"])] = r
    return done


def score_model(model_key: str, ckpt_dir: Path, budget_cpu: float) -> dict:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification

    torch.set_num_threads(4)
    sample = rd.paraphrase_sample()
    path = ckpt_path(ckpt_dir, model_key)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    done = load_done(path)

    todo = []
    for op, info in sample["operators"].items():
        for p in info["pairs"]:
            if (op, p["pos"]) not in done:
                todo.append((op, p))
    if not todo:
        print(f"[{model_key}] already complete: {len(done)} pairs", flush=True)
        return {"done": len(done), "remaining": 0}

    name = MODELS[model_key]["name"]
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForSequenceClassification.from_pretrained(name)
    model.eval()
    model = model.to(torch.bfloat16)
    id2label = {int(k): v for k, v in model.config.id2label.items()}
    ent_idx = [k for k, v in id2label.items() if v.lower() == "entailment"][0]

    c0 = _cpu()
    t0 = time.time()
    n_new = 0
    with open(path, "a", encoding="utf-8") as fh, torch.no_grad():
        for i in range(0, len(todo), BATCH):
            chunk = todo[i:i + BATCH]
            fwd = []
            for op, p in chunk:
                fwd.append((p["ref"], p["text"]))
                fwd.append((p["text"], p["ref"]))
            enc = tok([a for a, _ in fwd], [b for _, b in fwd], padding=True, truncation=True,
                      max_length=MAX_LENGTH, return_tensors="pt")
            probs = torch.softmax(model(**enc).logits.float(), dim=-1).tolist()
            for j, (op, p) in enumerate(chunk):
                r = {"model": model_key, "op": op, "pos": p["pos"],
                     "p_rv": probs[2 * j], "p_vr": probs[2 * j + 1], "ent_idx": ent_idx,
                     "id2label": id2label}
                fh.write(json.dumps(r) + "\n")
                done[(op, p["pos"])] = r
            fh.flush()
            n_new += len(chunk)
            if _cpu() - c0 >= budget_cpu:
                break
    print(f"[{model_key}] scored {n_new} pairs this call ({time.time() - t0:.1f}s wall, "
          f"{_cpu() - c0:.1f} CPU-s); total {len(done)}/4400", flush=True)
    return {"done": len(done), "remaining": 4400 - len(done)}


# --------------------------------------------------------------------------- #
def _wci(k: int, n: int) -> dict:
    from truthprint.stats import wilson_ci
    p, lo, hi = wilson_ci(k, n)
    return {"hits": k, "n": n, "rate": round(p, 6), "wilson_lo": round(lo, 6), "wilson_hi": round(hi, 6)}


def finalize(ckpt_dir: Path, out: Path) -> int:
    from truthprint.multilingual import extract_invariants as extract_closed

    sample = rd.paraphrase_sample()
    ops = list(sample["operators"])
    data = {}
    for mk in MODELS:
        d = load_done(ckpt_path(ckpt_dir, mk))
        if len(d) != len(ops) * rd.PARA_PER_OP:
            raise SystemExit(f"{mk}: incomplete checkpoint {len(d)}/{len(ops) * rd.PARA_PER_OP}")
        data[mk] = d

    # closed-lexicon Truthprint authentication of the same sampled variants
    auth = {}
    auth_by_op = {}
    for op in ops:
        n_auth = 0
        for p in sample["operators"][op]["pairs"]:
            ref_rec = extract_closed(p["ref"], "en")
            var_rec = extract_closed(p["text"], "en")
            ok = all(var_rec.get(f) == ref_rec.get(f) for f in CORE6)
            auth[(op, p["pos"])] = ok
            n_auth += ok
        auth_by_op[op] = n_auth

    res_ops = {}
    for op in ops:
        mode = sample["operators"][op]["mode"]
        row = {"mode": mode, "n": rd.PARA_PER_OP}
        for mk in MODELS:
            d = data[mk]
            ent = d[(op, sample["positions"][0])]["ent_idx"]
            rv = [d[(op, p["pos"])]["p_rv"][ent] >= 0.5 for p in sample["operators"][op]["pairs"]]
            vr = [d[(op, p["pos"])]["p_vr"][ent] >= 0.5 for p in sample["operators"][op]["pairs"]]
            both = [a and b for a, b in zip(rv, vr)]
            rv_p = [d[(op, p["pos"])]["p_rv"][ent] for p in sample["operators"][op]["pairs"]]
            vr_p = [d[(op, p["pos"])]["p_vr"][ent] for p in sample["operators"][op]["pairs"]]
            row[mk] = {
                "ref_to_var_entail": _wci(sum(rv), len(rv)),
                "var_to_ref_entail": _wci(sum(vr), len(vr)),
                "both_direction_preserved": _wci(sum(both), len(both)),
                "mean_entail_ref_to_var": round(sum(rv_p) / len(rv_p), 4),
                "mean_entail_var_to_ref": round(sum(vr_p) / len(vr_p), 4),
            }
        # both models preserved
        ent_d = data["deberta"][(op, sample["positions"][0])]["ent_idx"]
        ent_m = data["minilm"][(op, sample["positions"][0])]["ent_idx"]
        both_models = []
        auth_vals = []
        for p in sample["operators"][op]["pairs"]:
            dd = data["deberta"][(op, p["pos"])]
            mm = data["minilm"][(op, p["pos"])]
            pb = (dd["p_rv"][ent_d] >= 0.5 and dd["p_vr"][ent_d] >= 0.5
                  and mm["p_rv"][ent_m] >= 0.5 and mm["p_vr"][ent_m] >= 0.5)
            both_models.append(pb)
            auth_vals.append(auth[(op, p["pos"])])
        row["both_models_preserved"] = _wci(sum(both_models), len(both_models))
        row["truthprint_closed_core6_auth"] = _wci(sum(auth_vals), len(auth_vals))
        # joint table (DeBERTa primary): preserved & auth
        jp = sum(1 for b, a in zip(both_models, auth_vals) if b and a)
        jn = sum(1 for b, a in zip(both_models, auth_vals) if b and not a)
        ja = sum(1 for b, a in zip(both_models, auth_vals) if (not b) and a)
        nj = sum(1 for b, a in zip(both_models, auth_vals) if (not b) and (not a))
        row["joint_nli_both_models_vs_truthprint_auth"] = {
            "nli_preserved_and_auth": jp, "nli_preserved_auth_fail": jn,
            "nli_not_preserved_and_auth": ja, "neither": nj}
        res_ops[op] = row

    alter = res_ops["alter"]
    res = {
        "experiment": "R30 T2-1 independent English NLI cross-check of rule paraphrase operators (closed domain)",
        "protocol": "paper/results/SEMANTIC_PRESERVATION_PREREGISTRATION.md §4 + Addendum A",
        "corpus": {
            "source": "truthprint.challenge / truthprint.paraphrase corpus as in eval_paraphrase.py",
            "corpus_seed": rd.PARA_CORPUS_SEED, "n_docs": rd.PARA_N_DOCS,
            "sents_per_doc": rd.PARA_SENTS_PER_DOC, "n_positions_per_operator": rd.PARA_PER_OP,
            "sample_seed": rd.SAMPLE_SEED, "sample_positions": sample["positions"],
            "n_operators": len(ops), "n_pairs_scored": len(ops) * rd.PARA_PER_OP,
            "operators": ops,
        },
        "models": {
            "deberta": {**MODELS["deberta"], "precision": "fp32 loaded, bfloat16 CPU run",
                        "max_length": MAX_LENGTH, "batch_pairs": BATCH},
            "minilm": {**MODELS["minilm"], "precision": "fp32 loaded, bfloat16 CPU run",
                       "max_length": MAX_LENGTH, "batch_pairs": BATCH},
        },
        "definitions": {
            "preserved": "P(entail) >= 0.5 for BOTH directions (ref->variant and variant->ref)",
            "alter_pass_rate": "share of single-field altering edits that NLI calls preserved (i.e. NLI fails to flag the semantic change)",
            "truthprint_auth": "closed-lexicon core6 extraction of the variant equals that of the reference sentence",
            "nli_proxy_distinction": "these scores come from real entailment models; the 'NLI proxy' of eval_retrieval.py is a directional token-coverage approximation and is NOT used here",
        },
        "precision_notes": {
            "validation_vs_fp32": "6 probe pairs: bf16-fp32 max |prob diff| 0.0006 (DeBERTa) / 0.0001 (MiniLM), argmax 6/6",
        },
        "alter_pass_rate": {
            "deberta": alter["deberta"]["both_direction_preserved"],
            "minilm": alter["minilm"]["both_direction_preserved"],
            "both_models": alter["both_models_preserved"],
            "truthprint_closed_core6_auth_on_alter": alter["truthprint_closed_core6_auth"],
        },
        "operators": res_ops,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return 0


def render_md(r: dict) -> str:
    L = [
        "# R30 T2-1 — independent English NLI cross-check of rule paraphrase operators",
        "",
        "Real bidirectional entailment models (DeBERTa-v3-MNLI-FEVER-ANLI and nli-MiniLM2-L6-H768,",
        "bfloat16 CPU runs of the fp32 cached checkpoints) on the pre-registered sample:",
        f"{r['corpus']['n_positions_per_operator']} sentence positions x {r['corpus']['n_operators']} operators "
        f"= {r['corpus']['n_pairs_scored']:,} pairs (sample seed {r['corpus']['sample_seed']}, corpus seed {r['corpus']['corpus_seed']}).",
        "These scores are **not** the token-overlap \"NLI proxy\" of `eval_retrieval.py`.",
        "A pair is *NLI-preserved* iff P(entail) >= 0.5 in both directions.",
        "",
        "| operator | mode | DeBERTa preserved | MiniLM preserved | both models | Truthprint core6 auth |",
        "|---|---|---:|---:|---:|---:|",
    ]
    order = sorted(r["operators"], key=lambda o: (0 if r["operators"][o]["mode"] == "benign" else
                                                   1 if r["operators"][o]["mode"] == "adaptive" else 2, o))
    for op in order:
        v = r["operators"][op]
        L.append(f"| {op} | {v['mode']} | {v['deberta']['both_direction_preserved']['hits']}/{v['n']} "
                 f"({v['deberta']['both_direction_preserved']['rate']:.3f}) | "
                 f"{v['minilm']['both_direction_preserved']['hits']}/{v['n']} ({v['minilm']['both_direction_preserved']['rate']:.3f}) | "
                 f"{v['both_models_preserved']['rate']:.3f} | {v['truthprint_closed_core6_auth']['rate']:.3f} |")
    ap = r["alter_pass_rate"]
    L += [
        "",
        "## Headline — altering edits that NLI fails to flag (pass rate)",
        "",
        f"- DeBERTa-v3-MNLI-FEVER-ANLI: **{ap['deberta']['hits']}/{ap['deberta']['n']} = {ap['deberta']['rate']:.3f}** "
        f"(Wilson [{ap['deberta']['wilson_lo']:.3f}, {ap['deberta']['wilson_hi']:.3f}]) of single-field altering edits are called *preserved* by NLI.",
        f"- nli-MiniLM2-L6-H768: **{ap['minilm']['hits']}/{ap['minilm']['n']} = {ap['minilm']['rate']:.3f}** "
        f"(Wilson [{ap['minilm']['wilson_lo']:.3f}, {ap['minilm']['wilson_hi']:.3f}]).",
        f"- Both models agree on passing {ap['both_models']['rate']:.3f} of altering edits.",
        f"- Truthprint closed-lexicon core6 authentication on the same altering edits: {ap['truthprint_closed_core6_auth_on_alter']['hits']}/{ap['truthprint_closed_core6_auth_on_alter']['n']} "
        f"= {ap['truthprint_closed_core6_auth_on_alter']['rate']:.3f} (correctly rejected).",
        "",
        "Reading: NLI confirms meaning preservation for benign/adaptive in- and out-of-lexicon paraphrases",
        "and is a soft, complementary signal — it misses a non-trivial share of single-field semantic changes",
        "(illustrated above), which is the gap a typed contract closes. The rule attacks remain deterministic",
        "English wording, not human paraphrases.",
        "",
        "## Per-direction entail rates (DeBERTa / MiniLM)",
        "",
        "| operator | DeBERTa ref->var | DeBERTa var->ref | MiniLM ref->var | MiniLM var->ref |",
        "|---|---:|---:|---:|---:|",
    ]
    for op in order:
        v = r["operators"][op]
        L.append(f"| {op} | {v['deberta']['ref_to_var_entail']['rate']:.3f} | {v['deberta']['var_to_ref_entail']['rate']:.3f} | "
                 f"{v['minilm']['ref_to_var_entail']['rate']:.3f} | {v['minilm']['var_to_ref_entail']['rate']:.3f} |")
    L += [
        "",
        "## Joint reading: NLI (both models) x Truthprint closed-lexicon core6 authentication",
        "",
        "| operator | NLI preserved & auth | NLI preserved, auth fails (meaning kept, closed lexicon misses) | NLI not preserved & auth | neither |",
        "|---|---:|---:|---:|---:|",
    ]
    for op in order:
        j = r["operators"][op]["joint_nli_both_models_vs_truthprint_auth"]
        L.append(f"| {op} | {j['nli_preserved_and_auth']} | {j['nli_preserved_auth_fail']} | {j['nli_not_preserved_and_auth']} | {j['neither']} |")
    L += [
        "",
        "Reproduce: `python3 code/scripts/eval_nli_preservation_paraphrase.py --model deberta` (and `--model minilm`),",
        "then `--finalize` (needs `torch`/`transformers` and the two cached NLI checkpoints; not part of CI).",
        "",
    ]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=list(MODELS), default=None)
    ap.add_argument("--finalize", action="store_true")
    ap.add_argument("--budget-cpu", type=float, default=230.0)
    ap.add_argument("--ckpt-dir", default=str(CKPT_DEFAULT))
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    args = ap.parse_args()
    ckpt_dir = Path(args.ckpt_dir)
    if args.finalize:
        return finalize(ckpt_dir, Path(args.out))
    if args.model:
        score_model(args.model, ckpt_dir, args.budget_cpu)
        return 0
    ap.error("pass --model or --finalize")


if __name__ == "__main__":
    raise SystemExit(main())
