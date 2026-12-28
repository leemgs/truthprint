#!/usr/bin/env python3
"""W6-B — Official SemStamp arm on the 50-document Wikipedia natural-text corpus.

Runs ONLY inside the isolated SemStamp environment and ONLY if
semstamp_official_smoke.py returned status=OK.  Pre-registered in
PREREG_TRUTHPRINT_W4_W6.md §W6-B.

Official components used (abehou/SemStamp @ 97db73d):
  * SBERTLSHModel(AbeHou/SemStamp-c4-sbert, lsh_dim=3) — official LSH partition
    (NearPy RandomBinaryProjections, rand_seed=1234);
  * official rejection sampling `sampling_lsh_utils.lsh_reject_completion`
    (lmbd=0.25, margin delta=0.02, 195-205 new tokens, temperature 0.7, top_k 0,
    repetition_penalty 1.05) with the official generator AbeHou/opt-1.3b-semstamp;
  * official sentence-level LSH chain statistic (detection_utils.detect_lsh
    chain, computed from official get_mask_from_seed + lsh_model.get_hash).
  The official detection.py CLI is not used because it requires a dataset with a
  `para_text` column and a `--human_text` dataset; this arm uses NLLB
  translations instead of paraphrase.  Custom code is never called official:
  the only non-official part is the loop that feeds our corpus and computes
  the z-threshold/TPR summaries.

Arms and endpoints (same as W6-A):
  - 50 docs RD001-RD050; prompt text = title + first 3 sentences; the corpus
    sent_id order is fixed.
  - `none`: unwatermarked opt-1.3b-semstamp continuation (official gen_sent loop,
    same generation config, no LSH filter) -> tokenizer-matched null;
  - `semstamp_official`: official LSH rejection-sampled continuation;
  - detector z per document = official LSH chain on nltk sentence tokens of the
    full generated text; threshold at 1% FPR = max of the 50 null z-scores.
  - clean sanity: TPR@1% >= 0.80.  If sanity passes: NLLB-200-distilled-600M
    translates both arms' continuations into ko, ar, de, zh, hi sentence by
    sentence; translation TPR@1% reported per condition; PASS if mean <= 0.20.
  - --max-minutes guards the Kaggle session; partial runs are recorded as
    PARTIAL with the exact number of documents finished (no extrapolation).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
import traceback
from pathlib import Path

NLLB = {"en": "eng_Latn", "ko": "kor_Hang", "ar": "arb_Arab", "de": "deu_Latn",
        "zh": "zho_Hans", "hi": "hin_Deva"}
MT_MODEL = "facebook/nllb-200-distilled-600M"
_ABBREV = ["Mr.", "Mrs.", "Ms.", "Dr.", "Prof.", "St.", "Inc.", "Ltd.", "Co.",
           "U.S.", "U.K.", "e.g.", "i.e.", "et al.", "vs.", "No.", "Jr.", "Sr."]


def read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def append_jsonl(p: Path, rows: list[dict]) -> None:
    if not rows:
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def split_sentences(text: str) -> list[str]:
    masked = text
    marks = []
    for i, ab in enumerate(_ABBREV):
        token = f"\u2063{i}\u2063"
        if ab in masked:
            masked = masked.replace(ab, token)
            marks.append((token, ab))
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", masked)
    out = []
    for p in parts:
        for token, ab in marks:
            p = p.replace(token, ab)
        p = " ".join(p.split()).strip()
        if p:
            out.append(p)
    return out or ([text.strip()] if text.strip() else [])


def wilson(k: int, n: int, z: float = 1.959963985):
    if n == 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(p, 4), round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def detect_lsh_component(sents, lsh_model, get_mask_from_seed, lmbd, lsh_dim):
    n_sent = len(sents)
    if n_sent < 2:
        return float("nan")
    n_watermark = 0
    lsh_seed = lsh_model.get_hash([sents[0]])[0]
    accept_mask = get_mask_from_seed(lsh_dim, lmbd, lsh_seed)
    for i in range(1, len(sents)):
        lsh_candidate = lsh_model.get_hash([sents[i]])[0]
        if lsh_candidate in accept_mask:
            n_watermark += 1
        lsh_seed = lsh_candidate
        accept_mask = get_mask_from_seed(lsh_dim, lmbd, lsh_seed)
    n_test = n_sent - 1
    num = n_watermark - lmbd * n_test
    denom = math.sqrt(n_test * lmbd * (1 - lmbd))
    return float(num / denom) if denom else float("nan")


def prompt_text_for(doc: dict) -> str:
    return f"{doc.get('title', '')}. " + " ".join(doc["sentences"][:3])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/tmp/SemStamp")
    ap.add_argument("--docs-file", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", default="AbeHou/opt-1.3b-semstamp")
    ap.add_argument("--embedder", default="AbeHou/SemStamp-c4-sbert")
    ap.add_argument("--sp-dim", type=int, default=3)
    ap.add_argument("--delta", type=float, default=0.02)
    ap.add_argument("--lmbd", type=float, default=0.25)
    ap.add_argument("--max-new-tokens", type=int, default=205)
    ap.add_argument("--min-new-tokens", type=int, default=195)
    ap.add_argument("--conds", nargs="+", default=["ko", "ar", "de", "zh", "hi"])
    ap.add_argument("--max-minutes", type=float, default=80.0)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    status_path = out_dir / "semstamp_official_w6b.json"
    t_start = time.time()
    res: dict = {"stage": "semstamp_official_w6b", "status": "FAILED",
                 "protocol": {"repo": "https://github.com/abehou/SemStamp @ 97db73d",
                              "model": args.model, "embedder": args.embedder,
                              "sp_mode": "lsh", "sp_dim": args.sp_dim, "delta": args.delta,
                              "lmbd": args.lmbd, "max_new_tokens": args.max_new_tokens,
                              "min_new_tokens": args.min_new_tokens,
                              "temperature": 0.7, "top_k": 0, "repetition_penalty": 1.05,
                              "threshold_rule": "1% FPR = max of 50 null z-scores",
                              "clean_sanity": "TPR@1% >= 0.80",
                              "translation_pass": "mean TPR@1% over 5 conds <= 0.20"}}
    try:
        import torch  # noqa: PLC0415
        from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig  # noqa: PLC0415
        from nltk.tokenize import sent_tokenize  # noqa: PLC0415
        import nltk  # noqa: PLC0415
        try:
            nltk.data.find("tokenizers/punkt")
        except LookupError:
            nltk.download("punkt", quiet=True)
        sys.path.insert(0, str(Path(args.repo).resolve()))
        from sampling_utils import extract_prompt_from_text, SentenceEndCriteria, gen_sent  # noqa: PLC0415
        from sampling_lsh_utils import lsh_reject_completion, get_mask_from_seed  # noqa: PLC0415
        from sbert_lsh_model import SBERTLSHModel  # noqa: PLC0415

        device = "cuda"
        docs = sorted(read_jsonl(Path(args.docs_file)), key=lambda r: r["doc_id"])
        gen_path = out_dir / "semstamp_generations.jsonl"
        done = {(r["doc_id"], r["variant"]) for r in read_jsonl(gen_path)}
        lsh_model = SBERTLSHModel(lsh_model_path=args.embedder, device=device, batch_size=1,
                                  lsh_dim=args.sp_dim, sbert_type="base")
        tokenizer = AutoTokenizer.from_pretrained(args.model)
        model = AutoModelForCausalLM.from_pretrained(args.model, use_safetensors=False)
        model.to(device).eval()
        gen_config = GenerationConfig(max_new_tokens=args.max_new_tokens,
                                      min_new_tokens=args.min_new_tokens, do_sample=True,
                                      temperature=0.7, top_k=0, repetition_penalty=1.05)

        def gen_null(prompt: str) -> str:
            text = prompt
            text_ids = tokenizer.encode(prompt, return_tensors="pt").to(device)
            prompt_length = len(text_ids[0])
            crit = SentenceEndCriteria(tokenizer)
            crit.update(text)
            from transformers import StoppingCriteriaList  # noqa: PLC0415
            while True:
                new_text, new_ids = gen_sent(model=model, tokenizer=tokenizer, text_ids=text_ids,
                                             gen_config=gen_config,
                                             stopping_criteria=StoppingCriteriaList([crit]))
                if not new_text:
                    break
                text += new_text
                text_ids = new_ids
                crit.update(text)
                if len(text_ids[0]) - prompt_length >= gen_config.max_new_tokens - 1:
                    break
            return " ".join(text.split())

        stopped_budget = False
        for doc in docs:
            if time.time() - t_start > args.max_minutes * 60:
                stopped_budget = True
                break
            if all((doc["doc_id"], v) in done for v in ("none", "semstamp_official")):
                continue
            prompt = extract_prompt_from_text(prompt_text_for(doc), 32)
            rows = []
            if (doc["doc_id"], "semstamp_official") not in done:
                t0 = time.time()
                resp = lsh_reject_completion(prompt, model, tokenizer, gen_config, lsh_model,
                                             args.sp_dim, lmbd=args.lmbd, device=device,
                                             margin=args.delta)
                rows.append({"doc_id": doc["doc_id"], "variant": "semstamp_official",
                             "prompt": prompt, "text": " ".join(resp.split()),
                             "gen_s": round(time.time() - t0, 1)})
            if (doc["doc_id"], "none") not in done:
                t0 = time.time()
                resp = gen_null(prompt)
                rows.append({"doc_id": doc["doc_id"], "variant": "none", "prompt": prompt,
                             "text": resp, "gen_s": round(time.time() - t0, 1)})
            append_jsonl(gen_path, rows)
            done |= {(doc["doc_id"], r["variant"]) for r in rows}
            print(f"[semstamp] {doc['doc_id']} done ({len(done)}/{2 * len(docs)}) "
                  f"elapsed={time.time() - t_start:.0f}s", flush=True)

        gens = read_jsonl(gen_path)
        text = {(g["doc_id"], g["variant"]): g["text"] for g in gens}
        complete_docs = [d["doc_id"] for d in docs
                         if all((d["doc_id"], v) in text for v in ("none", "semstamp_official"))]

        def z_doc(txt: str) -> float:
            return detect_lsh_component(sent_tokenize(txt), lsh_model, get_mask_from_seed,
                                        args.lmbd, args.sp_dim)

        z_pos = [z_doc(text[(d, "semstamp_official")]) for d in complete_docs]
        z_null = [z_doc(text[(d, "none")]) for d in complete_docs]
        res["n_docs_complete"] = len(complete_docs)
        res["clean"] = {"z_pos": [round(x, 4) for x in z_pos],
                        "z_null": [round(x, 4) for x in z_null],
                        "mean_pos": round(sum(z_pos) / len(z_pos), 4) if z_pos else None,
                        "mean_null": round(sum(z_null) / len(z_null), 4) if z_null else None}
        if complete_docs:
            thr1 = max(z_null)
            k1 = sum(1 for z in z_pos if z > thr1)
            res["clean"]["threshold_1pct"] = round(thr1, 4)
            res["clean"]["tpr_at_1pct"] = wilson(k1, len(z_pos))
            sanity = (k1 / len(z_pos)) >= 0.80
            res["clean"]["sanity_clean_geq_0.80"] = sanity
        else:
            sanity = False
            res["clean"]["sanity_clean_geq_0.80"] = False

        if sanity and not stopped_budget:
            # translate both arms' continuations sentence by sentence and re-detect
            from transformers import AutoModelForSeq2SeqLM  # noqa: PLC0415
            mt_tok = AutoTokenizer.from_pretrained(MT_MODEL)
            mt_tok.src_lang = NLLB["en"]
            mt = AutoModelForSeq2SeqLM.from_pretrained(MT_MODEL).to(device).eval()
            tr_path = out_dir / "semstamp_translations.jsonl"
            tr_cache = {(r["doc_id"], r["variant"], r["condition"]): r["text"]
                        for r in read_jsonl(tr_path)}
            trans_block = {}
            for cond in args.conds:
                zt_pos, zt_null = [], []
                new_rows = []
                for d in complete_docs:
                    for variant, acc in (("semstamp_official", zt_pos), ("none", zt_null)):
                        key = (d, variant, cond)
                        if key in tr_cache:
                            acc.append(z_doc(tr_cache[key]))
                            continue
                        sents = split_sentences(text[(d, variant)])
                        out_s = []
                        for j in range(0, len(sents), 16):
                            chunk = sents[j:j + 16]
                            enc = mt_tok(chunk, return_tensors="pt", padding=True,
                                         truncation=True, max_length=128).to(device)
                            with torch.no_grad():
                                ids = mt.generate(**enc,
                                                  forced_bos_token_id=mt_tok.convert_tokens_to_ids(NLLB[cond]),
                                                  max_length=160)
                            out_s.extend(mt_tok.batch_decode(ids, skip_special_tokens=True))
                        joined = " ".join(out_s)
                        tr_cache[key] = joined
                        new_rows.append({"doc_id": d, "variant": variant,
                                         "condition": cond, "text": joined})
                        acc.append(z_doc(joined))
                    append_jsonl(tr_path, new_rows)
                    new_rows = []
                thr = max(zt_null)
                k = sum(1 for z in zt_pos if z > thr)
                trans_block[cond] = {"mean_pos": round(sum(zt_pos) / len(zt_pos), 4),
                                     "mean_null": round(sum(zt_null) / len(zt_null), 4),
                                     "tpr_at_1pct": wilson(k, len(zt_pos)), "n": len(zt_pos)}
                print(f"[semstamp] {cond}: tpr@1%={trans_block[cond]['tpr_at_1pct']}", flush=True)
            res["translation"] = trans_block
            mean_tr = sum(v["tpr_at_1pct"][0] for v in trans_block.values()) / len(trans_block)
            res["translation_mean_tpr_at_1pct"] = round(mean_tr, 4)
            res["verdict"] = ("PASS_TRANSLATION_COLLAPSE_REPRODUCED" if mean_tr <= 0.20 else
                              "NOT_REPRODUCED_MEAN_ABOVE_0.50" if mean_tr > 0.50 else
                              "PARTIAL_0.20_TO_0.50")
        else:
            res["verdict"] = ("SANITY_PASS_TRANSLATION_SKIPPED" if sanity else
                              "SANITY_FAIL_CLEAN_BELOW_0.80")
        res["status"] = "PARTIAL_TIME_BUDGET" if stopped_budget else "COMPLETE"
    except Exception as exc:  # noqa: BLE001
        res["status"] = "FAILED"
        res["error"] = f"{type(exc).__name__}: {exc}"
        res["traceback_tail"] = traceback.format_exc()[-2000:]
    res["elapsed_s"] = round(time.time() - t_start, 1)
    status_path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "traceback_tail"}, indent=1)[:3000])
    return 0 if res["status"] in ("COMPLETE", "PARTIAL_TIME_BUDGET") else 2


if __name__ == "__main__":
    raise SystemExit(main())
