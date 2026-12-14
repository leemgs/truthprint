#!/usr/bin/env python3
"""Re-derivable KGW token-watermark baseline on GPT-2 under NLLB translation (CPU).

Re-implements the protocol of ``handoff/Truthprint_W4_Baselines_Kaggle.ipynb`` so
that the KGW row of the paper can be reproduced from committed data instead of a
GPU notebook whose raw scores were never saved:

* GPT-2 (124M), prompt ``"Write a short factual incident report.\\n"``, 60 new
  tokens, ``top_k=50``, sampling; one KGW-watermarked (gamma=0.25, delta=2.0,
  green list seeded by the previous token) and one unwatermarked generation per
  document, 50 documents, per-document seeds;
* each text is translated by NLLB-200-distilled-600M into ko/hi/zh/ar/de and
  round-tripped en->ko->en (batched, 16 texts per batch);
* every (document, condition, watermarked?) text is scored with the KGW
  z-statistic under the GPT-2 tokenizer and written to
  ``05_baseline_outputs.jsonl`` for ``eval_baselines_real.py`` (TPR at a 1% FPR
  threshold calibrated on all unwatermarked scores).

Stages cache to ``--work`` (``generations.jsonl``, ``translations.jsonl``) so an
interrupted run resumes; generation and batching are seeded.

Usage: python3 scripts/eval_kgw_gpt2.py --work ../paper/results/kgw_gpt2 \
           [--stage all|generate|translate|score|summarize]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

GPT = "gpt2"
MT = "facebook/nllb-200-distilled-600M"
PROMPT = "Write a short factual incident report.\n"
GAMMA, DELTA, KEY = 0.25, 2.0, 15485863
N_DOCS, NEW_TOKENS, SEED = 50, 60, 20261215
LANG = {"ko": "kor_Hang", "hi": "hin_Deva", "zh": "zho_Hans", "ar": "arb_Arab",
        "de": "deu_Latn", "en": "eng_Latn"}
CONDS = ["clean", "rt", "ko", "hi", "zh", "ar", "de"]
IMPL = (f"self-contained KGW (Kirchenbauer 2023), gamma={GAMMA} delta={DELTA}, LLM={GPT}, "
        "NLLB=distilled-600M (CPU re-run, scripts/eval_kgw_gpt2.py)")


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def _append(p: Path, rows: list[dict]) -> None:
    with p.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def generate(work: Path) -> None:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, LogitsProcessor, LogitsProcessorList
    out = work / "generations.jsonl"
    done = {r["doc_id"] for r in _jsonl(out)}
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(GPT)
    model = AutoModelForCausalLM.from_pretrained(GPT).eval()
    vocab = model.config.vocab_size
    cache: dict = {}

    def green(prev: int):
        if prev not in cache:
            g = torch.Generator()
            g.manual_seed((int(prev) * KEY) % (2 ** 63))
            cache[prev] = torch.randperm(vocab, generator=g)[: int(GAMMA * vocab)]
        return cache[prev]

    class KGW(LogitsProcessor):
        def __call__(self, input_ids, scores):
            for b in range(input_ids.shape[0]):
                scores[b, green(input_ids[b, -1].item())] += DELTA
            return scores

    enc = tok(PROMPT, return_tensors="pt")

    def gen(watermark: bool) -> str:
        with torch.no_grad():
            o = model.generate(**enc, do_sample=True, top_k=50, max_new_tokens=NEW_TOKENS,
                               logits_processor=LogitsProcessorList([KGW()]) if watermark else None,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(o[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)

    for d in range(N_DOCS):
        doc = f"D{d + 1:04d}"
        if doc in done:
            continue
        torch.manual_seed(SEED + d)
        wm = gen(True)
        torch.manual_seed(SEED + 1000 + d)
        nl = gen(False)
        _append(out, [{"doc_id": doc, "watermarked": True, "text": wm},
                      {"doc_id": doc, "watermarked": False, "text": nl}])
        print(f"[generate] {d + 1}/{N_DOCS}", flush=True)


def translate(work: Path) -> None:
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    gens = _jsonl(work / "generations.jsonl")
    out = work / "translations.jsonl"
    done = {(r["doc_id"], r["watermarked"], r["condition"]) for r in _jsonl(out)}
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(MT)
    model = AutoModelForSeq2SeqLM.from_pretrained(MT).eval()

    def tr(texts: list[str], src: str, tgt: str) -> list[str]:
        tok.src_lang = LANG[src]
        res = []
        for i in range(0, len(texts), 16):
            enc = tok(texts[i:i + 16], return_tensors="pt", padding=True, truncation=True, max_length=200)
            with torch.no_grad():
                o = model.generate(**enc, forced_bos_token_id=tok.convert_tokens_to_ids(LANG[tgt]),
                                   max_length=220)
            res += tok.batch_decode(o, skip_special_tokens=True)
        return res

    for cond in CONDS[1:]:
        todo = [g for g in gens if (g["doc_id"], g["watermarked"], cond) not in done]
        if not todo:
            continue
        texts = [g["text"] for g in todo]
        res = tr(tr(texts, "en", "ko"), "ko", "en") if cond == "rt" else tr(texts, "en", cond)
        _append(out, [{"doc_id": g["doc_id"], "watermarked": g["watermarked"], "condition": cond, "text": t}
                      for g, t in zip(todo, res)])
        print(f"[translate {cond}] {len(todo)}", flush=True)


def score(work: Path) -> int:
    import torch
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(GPT)
    vocab = 50257
    cache: dict = {}

    def green(prev: int) -> set:
        if prev not in cache:
            g = torch.Generator()
            g.manual_seed((int(prev) * KEY) % (2 ** 63))
            cache[prev] = set(torch.randperm(vocab, generator=g)[: int(GAMMA * vocab)].tolist())
        return cache[prev]

    def z(text: str) -> float:
        ids = tok(text).input_ids
        T = len(ids) - 1
        if T <= 0:
            return 0.0
        hits = sum(1 for i in range(1, len(ids)) if ids[i] in green(ids[i - 1]))
        return (hits - GAMMA * T) / math.sqrt(T * GAMMA * (1 - GAMMA))

    texts = {(g["doc_id"], g["watermarked"], "clean"): g["text"] for g in _jsonl(work / "generations.jsonl")}
    texts.update({(t["doc_id"], t["watermarked"], t["condition"]): t["text"]
                  for t in _jsonl(work / "translations.jsonl")})
    rows = [{"method": "KGW", "impl": IMPL, "doc_id": d, "condition": c, "watermarked": w,
             "score": round(z(t), 4)} for (d, w, c), t in sorted(texts.items())]
    (work / "05_baseline_outputs.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print(f"wrote {len(rows)} scores", flush=True)
    return len(rows)


# Values reported earlier from the GPU notebook run (raw scores were not saved), kept for comparison.
GPU_NOTEBOOK = {"clean": 0.96, "rt": 0.38, "ko": 0.04, "hi": 0.04, "zh": 0.02, "ar": 0.0, "de": 0.08}


def compute_summary(work: Path) -> dict:
    """Pure recomputation from ``05_baseline_outputs.jsonl`` (no model, no network)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from eval_baselines_real import score as score_records
    res = score_records(_jsonl(work / "05_baseline_outputs.jsonl"))["methods"]["KGW"]
    out = {"impl": res["impl"], "threshold": res["threshold"], "n_null": res["n_null"],
           "conditions": {c: {"tpr": v["tpr_at_fpr"], "n_pos": v["n_pos"], "roc_auc": v["roc_auc"]}
                          for c, v in res["conditions"].items()},
           "gpu_notebook_run_tpr": GPU_NOTEBOOK,
           "note": "CPU re-run of the W4 notebook protocol; gpu_notebook_run_tpr are the earlier "
                   "GPU values, whose raw scores were not saved."}
    return out


def summarize(work: Path) -> dict:
    out = compute_summary(work)
    (work / "kgw_summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--stage", choices=["all", "generate", "translate", "score", "summarize"], default="all")
    args = ap.parse_args()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    if args.stage in ("all", "generate"):
        generate(work)
    if args.stage in ("all", "translate"):
        translate(work)
    if args.stage in ("all", "score"):
        score(work)
    if args.stage in ("all", "summarize"):
        r = summarize(work)
        print({c: round(v["tpr"][0], 3) for c, v in r["conditions"].items()}, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
