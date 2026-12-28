#!/usr/bin/env python3
"""W6-B — Official SemStamp (abehou/SemStamp @ 97db73d) environment smoke test.

Runs ONLY inside the isolated SemStamp environment created by the W6 notebook
(Python 3.11 + torch==2.3.0 + transformers==4.35.2 + tokenizers==0.15.2 +
sentence-transformers==3.0.1 + nltk punkt), because the official repository pins
PyTorch 2.3.0 (wheels only up to CPython 3.12) and transformers 4.35.2.

Checks (all must pass for status=OK):
  1. import official modules from the cloned repo (sampling_utils,
     sampling_lsh_utils, sbert_lsh_model, detection_utils NOT imported because
     it instantiates BERTScorer(microsoft/deberta-xlarge-mnli) at module import);
  2. load the official embedder AbeHou/SemStamp-c4-sbert (SBERTLSHModel, lsh_dim=3,
     rand_seed=1234 hyperplanes from the official LSHModel);
  3. load the official generator AbeHou/opt-1.3b-semstamp and tokenizer;
  4. run ONE official rejection-sampled continuation (195-205 new tokens,
     temperature 0.7, top_k 0, repetition_penalty 1.05, lmbd=0.25, margin=0.02)
     on one Wikipedia prompt and compute the official-component LSH z-statistic
     (the exact 11-line chain of detection_utils.detect_lsh using the official
     sampling_lsh_utils.get_mask_from_seed and lsh_model.get_hash);
  5. report wall-clock seconds so the notebook can project the 50-document run
     against the GPU-session budget.

The JSON result is written to --out (status OK | FAILED, error, versions,
timings, smoke text hash and z).  No fabricated number: a failure is recorded
verbatim and the official SemStamp arm is then reported as ENVIRONMENT_BLOCKED.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path


def detect_lsh_component(sents, lsh_model, get_mask_from_seed, lmbd, lsh_dim):
    """Exact statistic of official detection_utils.detect_lsh (module import there
    builds BERTScorer(deberta-xlarge-mnli); only that module-level side effect is
    avoided — the chain below is line-for-line the official function)."""
    n_sent = len(sents)
    n_watermark = 0
    lsh_seed = lsh_model.get_hash([sents[0]])[0]
    accept_mask = get_mask_from_seed(lsh_dim, lmbd, lsh_seed)
    for i in range(1, len(sents)):
        lsh_candidate = lsh_model.get_hash([sents[i]])[0]
        if lsh_candidate in accept_mask:
            n_watermark += 1
        lsh_seed = lsh_candidate
        accept_mask = get_mask_from_seed(lsh_dim, lmbd, lsh_seed)
    n_test_sent = n_sent - 1
    num = n_watermark - lmbd * (n_test_sent)
    denom = (n_test_sent * lmbd * (1 - lmbd)) ** 0.5
    return float(num / denom) if denom else float("nan")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/tmp/SemStamp")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="AbeHou/opt-1.3b-semstamp")
    ap.add_argument("--embedder", default="AbeHou/SemStamp-c4-sbert")
    ap.add_argument("--sp-dim", type=int, default=3)
    ap.add_argument("--delta", type=float, default=0.02)
    ap.add_argument("--lmbd", type=float, default=0.25)
    ap.add_argument("--max-new-tokens", type=int, default=205)
    ap.add_argument("--min-new-tokens", type=int, default=195)
    ap.add_argument("--prompt-file", default=None,
                    help="optional text file whose first line is the smoke prompt")
    args = ap.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    res: dict = {"stage": "semstamp_official_smoke", "status": "FAILED",
                 "repo": args.repo, "model": args.model, "embedder": args.embedder}
    t_all = time.time()
    try:
        import torch  # noqa: PLC0415
        import transformers  # noqa: PLC0415
        import tokenizers  # noqa: PLC0415
        import sentence_transformers  # noqa: PLC0415
        import nltk  # noqa: PLC0415
        res["versions"] = {"python": sys.version.split()[0], "torch": torch.__version__,
                           "transformers": transformers.__version__,
                           "tokenizers": tokenizers.__version__,
                           "sentence_transformers": sentence_transformers.__version__,
                           "cuda": bool(torch.cuda.is_available()),
                           "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
        try:
            nltk.data.find("tokenizers/punkt")
        except LookupError:
            nltk.download("punkt", quiet=True)
        repo = Path(args.repo).resolve()
        sys.path.insert(0, str(repo))
        from sampling_utils import extract_prompt_from_text, SentenceEndCriteria, gen_sent  # noqa: PLC0415
        from sampling_lsh_utils import lsh_reject_completion, get_mask_from_seed  # noqa: PLC0415
        from sbert_lsh_model import SBERTLSHModel  # noqa: PLC0415
        from transformers import (AutoModelForCausalLM, AutoTokenizer,  # noqa: PLC0415
                                  GenerationConfig)
        from nltk.tokenize import sent_tokenize  # noqa: PLC0415

        device = "cuda"
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA required (official sampling_lsh_utils hard-codes device='cuda')")
        t0 = time.time()
        lsh_model = SBERTLSHModel(lsh_model_path=args.embedder, device=device, batch_size=1,
                                  lsh_dim=args.sp_dim, sbert_type="base")
        res["load_embedder_s"] = round(time.time() - t0, 1)
        t0 = time.time()
        tokenizer = AutoTokenizer.from_pretrained(args.model)
        model = AutoModelForCausalLM.from_pretrained(args.model, use_safetensors=False)
        model.to(device).eval()
        res["load_generator_s"] = round(time.time() - t0, 1)
        gen_config = GenerationConfig(max_new_tokens=args.max_new_tokens,
                                      min_new_tokens=args.min_new_tokens, do_sample=True,
                                      temperature=0.7, top_k=0, repetition_penalty=1.05)
        prompt_text = ("The Alexander Blewett III School of Law is a law school at the "
                       "University of Montana in Missoula. It was established in 1911.")
        if args.prompt_file and Path(args.prompt_file).exists():
            lines = Path(args.prompt_file).read_text(encoding="utf-8").splitlines()
            if lines:
                prompt_text = lines[0]
        prompt = extract_prompt_from_text(prompt_text, 32)
        res["smoke_prompt"] = prompt
        t0 = time.time()
        response = lsh_reject_completion(prompt, model, tokenizer, gen_config, lsh_model,
                                         args.sp_dim, lmbd=args.lmbd, device=device,
                                         margin=args.delta)
        res["generation_s"] = round(time.time() - t0, 1)
        text = response.strip()
        res["smoke_text_chars"] = len(text)
        res["smoke_text_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        res["smoke_text_head"] = text[:300]
        sents = sent_tokenize(text)
        res["n_sentences"] = len(sents)
        t0 = time.time()
        z = detect_lsh_component(sents, lsh_model, get_mask_from_seed, args.lmbd, args.sp_dim)
        res["detect_s"] = round(time.time() - t0, 1)
        res["smoke_z"] = round(z, 4)
        res["status"] = "OK" if len(text) > 0 and len(sents) >= 2 else "FAILED"
        if res["status"] != "OK":
            res["error"] = "empty or single-sentence smoke generation"
    except Exception as exc:  # noqa: BLE001
        res["error"] = f"{type(exc).__name__}: {exc}"
        res["traceback_tail"] = traceback.format_exc()[-2000:]
    res["total_s"] = round(time.time() - t_all, 1)
    out_path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "traceback_tail"}, indent=1))
    return 0 if res["status"] == "OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
