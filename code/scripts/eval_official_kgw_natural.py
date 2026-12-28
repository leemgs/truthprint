#!/usr/bin/env python3
"""W6-A — Official KGW (jwkirchenbauer/lm-watermarking) on high-entropy natural
documents (Wikipedia continuations) — pre-registered in PREREG_TRUTHPRINT_W4_W6.md.

Why: the R6/R7 official KGW same-text arm (delta=2.0; Exploratory delta=4.0)
failed the pre-registered clean sanity bar (TPR@1% 0.060 / 0.140) because the
rewritten template sentences have very low spike entropy (612/800 generated
sentences byte-identical to the null at delta=2.0).  This arm runs the SAME
official implementation and detector on *high-entropy natural-text
continuations* of 50 Wikipedia articles instead of template sentences.

Protocol (frozen; see PREREG_TRUTHPRINT_W4_W6.md §W6-A)
- Corpus: 50 English Wikipedia articles RD001-RD050 of the committed 2B corpus
  (120 docs x 10 sentences, CC BY-SA 4.0, seed 20261225; embedded as
  wiki50.jsonl).  Prompt per doc = title + the article's first 3 sentences;
  the model writes ~256 new tokens of encyclopedia continuation.
- Generator: Qwen/Qwen2.5-7B-Instruct, chat template, fp16 on 2x T4
  (--quant auto), batch 4, do_sample=True, top_k=0, temperature 0.7,
  max_new_tokens 256, seed 20261023 with torch.manual_seed(seed + i) before
  each arm's generate call for batch i (same seeding rule as the 2A arm).
- Arms: `none` (unwatermarked = tokenizer-matched null) and `kgw_official`
  (official WatermarkLogitsProcessor; gamma=0.25, delta as passed, seeding
  scheme selfhash = anchored_minhash_prf h=4 key 15485863).
- Translation: NLLB-200-distilled-600M, sentence-split continuation translated
  sentence by sentence into ko, ar, de, zh, hi, joined with a space.
- Detection: official WatermarkDetector (normalizers=[], ignore_repeated_ngrams
  True, z_threshold 4.0 descriptive) on the document text; matched-FPR
  threshold calibrated on the 50 unwatermarked null documents of the same
  condition (threshold_at_fpr: 1% = max null, 5% = third-largest null).
- Primary endpoint (per arm): clean doc TPR@1% >= 0.80 (sanity) AND mean over
  the five translation conditions doc TPR@1% <= 0.20 (collapse reproduced);
  clean < 0.80 -> SANITY_FAIL; clean >= 0.80 and mean > 0.50 -> NOT_REPRODUCED.
- Pre-registered ladder (arms run in this fixed order; the FIRST arm that
  passes clean sanity is the confirmatory arm whose translation conditions are
  translated and scored; if none passes, the verdict is SANITY_FAIL_ALL_ARMS):
      A: delta=2.0, temperature=0.7
      B: delta=4.0, temperature=0.7
      C: delta=2.0, temperature=1.0
- The ladder orchestration lives in the notebook; this script executes exactly
  one arm per work directory (resumable; cached JSONL).

Usage:
    python3 eval_official_kgw_natural.py --docs-file wiki50.jsonl \
        --truthprint-code /tmp/truthprint/code --official-repo /tmp/lm-watermarking \
        --work /tmp/work_w6a --out /tmp/out_w6a/w6a --arm A --stage generate
    ... --stage score
    python3 eval_official_kgw_natural.py --self-test
    python3 eval_official_kgw_natural.py --dry-run --docs-file wiki50.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

GAMMA = 0.25
SEEDING_SCHEME = "selfhash"
SELECT_GREEN_TOKENS = True
OFFICIAL_COMMIT = "82922516930c02f8aa322765defdb5863d07a00e"
OFFICIAL_FILE_SHA256 = {
    "extended_watermark_processor.py":
        "a07b845b5f483c4e12123f6b51dcb2f327b5c01e6a30899febd4fc71fd6b30bc",
    "alternative_prf_schemes.py":
        "f330a63b6994821e5dd2ae454d5dc5a473cb6fa912b2a2ffbe92253ad7355554",
    "normalizers.py":
        "ce1c25759f777fdb32a34f8feeba40266762bbe805dbdbbdbc0cb12fc68ae6ff",
}
DETECTOR_NORMALIZERS: list[str] = []
DETECTOR_IGNORE_REPEATED_NGRAMS = True
DETECTOR_Z_THRESHOLD = 4.0
VARIANTS = ["none", "kgw_official"]
METHOD = "Official KGW (natural docs)"
DEFAULT_MODEL = "Qwen/Qwen2.5-7B-Instruct"
DEFAULT_SEED = 20261023
DEFAULT_CONDS = ["ko", "ar", "de", "zh", "hi"]
NLLB = {"en": "eng_Latn", "ko": "kor_Hang", "ar": "arb_Arab", "de": "deu_Latn",
        "zh": "zho_Hans", "hi": "hin_Deva"}
MT_MODEL = "facebook/nllb-200-distilled-600M"

CLEAN_TPR_MIN = 0.80
TRANSLATION_MEAN_TPR_MAX = 0.20
TRANSLATION_MEAN_TPR_NONREPRO = 0.50

ARMS = {
    "A": {"delta": 2.0, "temperature": 0.7},
    "B": {"delta": 4.0, "temperature": 0.7},
    "C": {"delta": 2.0, "temperature": 1.0},
}

PROMPT = (
    "You are writing an encyclopedia passage. Continue the following English "
    "Wikipedia article excerpt in fluent, factual, plain encyclopedia prose. "
    "Write about 200 words (8-12 sentences) of new content that continues "
    "naturally from the excerpt. Do not repeat the excerpt. Do not use lists, "
    "headings, markdown or commentary. Output only the continuation.\n\n"
    "Title: {title}\nExcerpt: {excerpt}\n\nContinuation:"
)

_ABBREV = ["Mr.", "Mrs.", "Ms.", "Dr.", "Prof.", "St.", "Inc.", "Ltd.", "Co.",
           "U.S.", "U.K.", "e.g.", "i.e.", "et al.", "vs.", "No.", "Jr.", "Sr.",
           "a.m.", "p.m."]


def read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def append_jsonl(p: Path, rows: list[dict]) -> None:
    if not rows:
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def build_doc_prompt(doc: dict) -> str:
    sents = doc["sentences"]
    excerpt = " ".join(sents[:3])
    return PROMPT.format(title=doc.get("title", ""), excerpt=excerpt)


def split_sentences(text: str) -> list[str]:
    """Deterministic sentence split (same style as the 2B valid-sentence rule)."""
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


def import_truthprint(truthprint_code: str):
    code = Path(truthprint_code).resolve()
    if str(code / "scripts") not in sys.path:
        sys.path.insert(0, str(code / "scripts"))
    if str(code) not in sys.path:
        sys.path.insert(0, str(code))
    import eval_same_text as base  # noqa: PLC0415
    import eval_same_text_7b as st7  # noqa: PLC0415
    return base, st7


def import_official(official_repo: str):
    repo = Path(official_repo).resolve()
    if not (repo / "extended_watermark_processor.py").exists():
        raise FileNotFoundError(f"official lm-watermarking checkout not found at {repo}")
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    import extended_watermark_processor as ewp  # noqa: PLC0415
    return ewp


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def official_block(ewp, official_repo: str, delta: float) -> dict:
    return {
        "repo": "https://github.com/jwkirchenbauer/lm-watermarking",
        "pinned_commit": OFFICIAL_COMMIT,
        "license": "Apache-2.0",
        "files_sha256": dict(OFFICIAL_FILE_SHA256),
        "processor": "extended_watermark_processor.WatermarkLogitsProcessor",
        "detector": "extended_watermark_processor.WatermarkDetector",
        "seeding_scheme": SEEDING_SCHEME, "prf_type": "anchored_minhash_prf",
        "context_width": 4, "hash_key": 15485863,
        "gamma": GAMMA, "delta": delta, "select_green_tokens": SELECT_GREEN_TOKENS,
        "detector_normalizers": list(DETECTOR_NORMALIZERS),
        "ignore_repeated_ngrams": DETECTOR_IGNORE_REPEATED_NGRAMS,
        "detector_z_threshold": DETECTOR_Z_THRESHOLD,
        "statistic": "official WatermarkDetector z_score of the whole continuation text",
        "vocab_rule": "list(tokenizer.get_vocab().values()) as in the official demo",
    }


def make_processor(ewp, tok, delta: float):
    return ewp.WatermarkLogitsProcessor(
        vocab=list(tok.get_vocab().values()), gamma=GAMMA, delta=delta,
        seeding_scheme=SEEDING_SCHEME, select_green_tokens=SELECT_GREEN_TOKENS)


def make_detector(ewp, tok, device, delta: float):
    return ewp.WatermarkDetector(
        vocab=list(tok.get_vocab().values()), gamma=GAMMA, delta=delta,
        seeding_scheme=SEEDING_SCHEME, select_green_tokens=SELECT_GREEN_TOKENS,
        device=device, tokenizer=tok, z_threshold=DETECTOR_Z_THRESHOLD,
        normalizers=list(DETECTOR_NORMALIZERS),
        ignore_repeated_ngrams=DETECTOR_IGNORE_REPEATED_NGRAMS)


# ------------------------------------------------------------------ generation
def stage_generate(docs: list[dict], work: Path, args, delta: float, temperature: float) -> dict:
    import torch  # noqa: PLC0415
    from transformers import LogitsProcessorList  # noqa: PLC0415

    base, st7 = import_truthprint(args.truthprint_code)
    ewp = import_official(args.official_repo)
    out = work / "generations.jsonl"
    existing = {(r["doc_id"], r["variant"]): r for r in read_jsonl(out)}
    if all((d["doc_id"], v) in existing for d in docs for v in VARIANTS):
        print(f"[generate] complete ({len(existing)} rows)", flush=True)
        return {"rows": len(existing), "cached": True}

    tok, model, device, quant_eff = st7.load_generator(args.model, quant=args.quant)
    wm = make_processor(ewp, tok, delta)
    input_device = torch.device(device)
    eos = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    B = max(1, int(args.batch_size))
    t0 = time.time()
    n_new = 0
    for i in range(0, len(docs), B):
        batch = docs[i:i + B]
        if all((d["doc_id"], v) in existing for d in batch for v in VARIANTS):
            continue
        msgs = [[{"role": "user", "content": build_doc_prompt(d)}] for d in batch]
        enc = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt",
                                      padding=True, return_dict=True)
        enc = {k: v.to(input_device) for k, v in enc.items()}
        prompt_len = enc["input_ids"].shape[1]
        rows = []
        for variant in VARIANTS:
            torch.manual_seed(args.seed + i)
            kw = {} if variant == "none" else {"logits_processor": LogitsProcessorList([wm])}
            with torch.no_grad():
                ids = model.generate(**enc, max_new_tokens=args.max_new_tokens, do_sample=True,
                                     top_k=0, temperature=temperature, pad_token_id=eos, **kw)
            texts = [" ".join(tok.decode(x[prompt_len:], skip_special_tokens=True).split())
                     for x in ids]
            for d, text in zip(batch, texts):
                key = (d["doc_id"], variant)
                if key in existing:
                    continue
                row = {"doc_id": d["doc_id"], "title": d.get("title", ""), "variant": variant,
                       "text": text, "n_words": len(text.split()),
                       "prompt_sha256": hashlib.sha256(build_doc_prompt(d).encode()).hexdigest()}
                rows.append(row)
                existing[key] = row
        append_jsonl(out, rows)
        n_new += len(rows)
        print(f"[generate] {min(i + B, len(docs))}/{len(docs)} ({n_new} new, "
              f"{time.time() - t0:.0f}s)", flush=True)
    return {"rows": len(existing), "new": n_new, "model": args.model, "quant": quant_eff,
            "elapsed_s": round(time.time() - t0, 1)}


# ------------------------------------------------------------------ translation
def stage_translate(docs: list[dict], work: Path, args) -> dict:
    import torch  # noqa: PLC0415
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer  # noqa: PLC0415

    gens = read_jsonl(work / "generations.jsonl")
    out = work / "translations.jsonl"
    existing = {(r["doc_id"], r["variant"], r["condition"]) for r in read_jsonl(out)}
    # build sentence jobs: split each doc continuation into sentences
    sent_jobs = []  # (doc_id, variant, cond, sent_idx, sentence)
    for g in gens:
        sents = split_sentences(g["text"])
        for cond in args.conds:
            if (g["doc_id"], g["variant"], cond) in existing:
                continue
            for k, s in enumerate(sents):
                sent_jobs.append((g["doc_id"], g["variant"], cond, k, s))
    if not sent_jobs:
        print("[translate] complete", flush=True)
        return {"cached": True}
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MT_MODEL)
    model = AutoModelForSeq2SeqLM.from_pretrained(MT_MODEL).to(device).eval()
    tok.src_lang = NLLB["en"]
    B = max(1, int(args.translate_batch_size))
    cache_path = work / "sentence_translations.jsonl"
    cache = {(r["doc_id"], r["variant"], r["condition"], r["sent_idx"]): r["text"]
             for r in read_jsonl(cache_path)}
    todo = [j for j in sent_jobs if (j[0], j[1], j[2], j[3]) not in cache]
    print(f"[translate] {len(todo)} sentences to translate ({len(sent_jobs)} needed)", flush=True)
    new_cache_rows = []
    for i in range(0, len(todo), B):
        chunk = todo[i:i + B]
        enc = tok([c[4] for c in chunk], return_tensors="pt", padding=True,
                  truncation=True, max_length=128)
        enc = {k: v.to(device) for k, v in enc.items()}
        langs = sorted({c[2] for c in chunk})
        for cond in langs:
            idxs = [k for k, c in enumerate(chunk) if c[2] == cond]
            sub = {k: v[idxs] for k, v in enc.items()}
            with torch.no_grad():
                ids = model.generate(**sub, forced_bos_token_id=tok.convert_tokens_to_ids(NLLB[cond]),
                                     max_length=160)
            texts = tok.batch_decode(ids, skip_special_tokens=True)
            for k, t in zip(idxs, texts):
                c = chunk[k]
                key = (c[0], c[1], c[2], c[3])
                cache[key] = t
                new_cache_rows.append({"doc_id": c[0], "variant": c[1], "condition": c[2],
                                       "sent_idx": c[3], "text": t})
        append_jsonl(cache_path, new_cache_rows)
        new_cache_rows = []
        if (i // B) % 10 == 0:
            print(f"[translate] {min(i + B, len(todo))}/{len(todo)}", flush=True)
    # assemble document translations
    rows = []
    done_keys = set(existing)
    for g in gens:
        sents = split_sentences(g["text"])
        for cond in args.conds:
            key = (g["doc_id"], g["variant"], cond)
            if key in done_keys:
                continue
            tr = [cache.get((g["doc_id"], g["variant"], cond, k), "") for k in range(len(sents))]
            rows.append({"doc_id": g["doc_id"], "variant": g["variant"], "condition": cond,
                         "text": " ".join(x for x in tr if x), "n_sentences": len(sents)})
    append_jsonl(out, rows)
    print(f"[translate] wrote {len(rows)} document translations", flush=True)
    return {"new_docs": len(rows)}


# ---------------------------------------------------------------------- scoring
def _detect_doc(det, text: str) -> dict:
    score = det.detect(text=text, return_prediction=True, return_z_at_T=False)
    return {"z_score": round(float(score["z_score"]), 6),
            "num_tokens_scored": int(score["num_tokens_scored"]),
            "num_green_tokens": int(score["num_green_tokens"]),
            "green_fraction": round(float(score["green_fraction"]), 6),
            "p_value": round(float(score["p_value"]), 6),
            "prediction_z4": bool(float(score["z_score"]) > DETECTOR_Z_THRESHOLD)}


def summarize_verdict(res: dict, conds: list[str]) -> dict:
    c = res["conditions"]
    clean = c["clean"][METHOD]["tpr_at_1pct_fpr"][0]
    per_cond = {k: c[k][METHOD]["tpr_at_1pct_fpr"][0] for k in conds if k in c}
    mean_tr = round(sum(per_cond.values()) / len(per_cond), 4) if (len(conds) > 0 and len(per_cond) == len(conds)) else None
    sanity = clean >= CLEAN_TPR_MIN
    if not sanity:
        verdict = "SANITY_FAIL_CLEAN_BELOW_0.80"
    elif mean_tr is None:
        verdict = "SANITY_PASS_TRANSLATION_NOT_SCORED"
    elif mean_tr <= TRANSLATION_MEAN_TPR_MAX:
        verdict = "PASS_TRANSLATION_COLLAPSE_REPRODUCED"
    elif mean_tr > TRANSLATION_MEAN_TPR_NONREPRO:
        verdict = "NOT_REPRODUCED_MEAN_ABOVE_0.50"
    else:
        verdict = "PARTIAL_0.20_TO_0.50"
    return {"criterion": "clean doc TPR@1% >= 0.80 (sanity) AND mean over 5 translation "
                         "conditions doc TPR@1% <= 0.20 -> collapse reproduced",
            "clean_tpr_at_1pct": clean, "sanity_clean_geq_0.80": sanity,
            "translation_mean_tpr_at_1pct": mean_tr,
            "translation_tpr_at_1pct": per_cond, "verdict": verdict}


def stage_score(docs: list[dict], work: Path, args, delta: float, temperature: float) -> dict:
    import torch  # noqa: PLC0415
    from transformers import AutoTokenizer  # noqa: PLC0415

    base, st7 = import_truthprint(args.truthprint_code)
    ewp = import_official(args.official_repo)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(args.model)
    det = make_detector(ewp, tok, device, delta)
    gens = read_jsonl(work / "generations.jsonl")
    trans = read_jsonl(work / "translations.jsonl")
    if not gens:
        raise RuntimeError("no generations.jsonl; run --stage generate first")
    text = {(g["variant"], "clean", g["doc_id"]): g["text"] for g in gens}
    for t in trans:
        text[(t["variant"], t["condition"], t["doc_id"])] = t["text"]
    cond_list = ["clean"] + [c for c in args.conds
                             if all((v, c, d["doc_id"]) in text for v in VARIANTS for d in docs)]
    doc_ids = [d["doc_id"] for d in docs]
    rows_out = []
    res = {
        "experiment": "W6-A official KGW natural-document arm",
        "arm": args.arm, "generator": args.model, "translator": MT_MODEL,
        "docs": len(doc_ids), "continuation_max_new_tokens": args.max_new_tokens,
        "temperature": temperature,
        "benchmark": "Wikipedia natural continuation, 50 docs RD001-RD050 of the committed 2B corpus",
        "protocol": {
            "variants": list(VARIANTS),
            "official": official_block(ewp, args.official_repo, delta),
            "fpr_levels": st7.FPR_LEVELS,
            "threshold_rule": "threshold_at_fpr on the 50 unwatermarked null documents (same generator/condition)",
            "sampling": {"do_sample": True, "top_k": 0, "temperature": temperature,
                         "max_new_tokens": args.max_new_tokens},
            "seed": args.seed,
            "generation_seeding": "torch.manual_seed(seed + i) before each arm per batch",
            "document_rule": "the continuation text (prompt excluded) tokenized by the generating tokenizer",
            "prompt_template": PROMPT,
        },
        "conditions": {},
    }
    for cond in cond_list:
        z_pos = [_detect_doc(det, text[("kgw_official", cond, d)]) for d in doc_ids]
        z_null = [_detect_doc(det, text[("none", cond, d)]) for d in doc_ids]
        pos = [x["z_score"] for x in z_pos]
        null = [x["z_score"] for x in z_null]
        block = st7.matched_fpr_block(pos, null, resamples=args.resamples, seed=13)
        block["z_pos"] = pos
        block["z_null"] = null
        block["z_gt_4_pos"] = [round(x, 4) for x in base.wilson_ci(sum(1 for z in pos if z > DETECTOR_Z_THRESHOLD), len(pos))]
        block["z_gt_4_null"] = [round(x, 4) for x in base.wilson_ci(sum(1 for z in null if z > DETECTOR_Z_THRESHOLD), len(null))]
        block["mean_unique_scored_ngrams_pos"] = round(sum(x["num_tokens_scored"] for x in z_pos) / len(z_pos), 2)
        block["mean_unique_scored_ngrams_null"] = round(sum(x["num_tokens_scored"] for x in z_null) / len(z_null), 2)
        res["conditions"][cond] = {METHOD: block}
        for variant, arr, txts in (("kgw_official", z_pos, text), ("none", z_null, text)):
            for d, sc in zip(doc_ids, arr):
                rows_out.append({"condition": cond, "variant": variant, "doc_id": d,
                                 "n_chars": len(txts[(variant, cond, d)]), **sc})
        print(f"[score] {cond}: tpr@1%={block['tpr_at_1pct_fpr']} auc={block['roc_auc']} "
              f"mean_pos={block['mean_pos']} mean_null={block['mean_null']}", flush=True)
    # diagnostics: identical texts between arms
    same = sum(1 for d in doc_ids
               if text[("kgw_official", "clean", d)].strip() == text[("none", "clean", d)].strip())
    res["diagnostics"] = {"identical_clean_docs_none_vs_kgw": same, "docs": len(doc_ids),
                          "mean_words_pos_clean": round(sum(len(text[("kgw_official", "clean", d)].split()) for d in doc_ids) / len(doc_ids), 1),
                          "mean_words_null_clean": round(sum(len(text[("none", "clean", d)].split()) for d in doc_ids) / len(doc_ids), 1)}
    res["primary_w6a"] = summarize_verdict(res, [c for c in args.conds if c in cond_list])
    out_prefix = Path(args.out) if args.out else (work / f"w6a_arm{args.arm}")
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    out_prefix.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    out_prefix.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    (out_prefix.parent / f"doc_scores_arm{args.arm}.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows_out), encoding="utf-8")
    print(f"[score] wrote {out_prefix}.json/.md", flush=True)
    return res


def _ci3(t: list[float]) -> str:
    return f"{t[0]:.3f} [{t[1]:.3f},{t[2]:.3f}]"


def render_md(res: dict) -> str:
    o = res["protocol"]["official"]
    lines = [
        f"# W6-A — Official KGW on high-entropy natural documents (arm {res['arm']})",
        "",
        f"Official `jwkirchenbauer/lm-watermarking` @ `{o['pinned_commit']}` (Apache-2.0), "
        f"gamma={o['gamma']}, **delta={o['delta']}**, seeding_scheme={o['seeding_scheme']} "
        f"(anchored_minhash_prf h={o['context_width']}, key={o['hash_key']}), "
        f"ignore_repeated_ngrams={o['ignore_repeated_ngrams']}, normalizers={o['detector_normalizers']}.",
        "",
        f"Generator `{res['generator']}` (temperature {res['temperature']}, "
        f"max_new_tokens {res['continuation_max_new_tokens']}), {res['docs']} Wikipedia "
        f"continuations (RD001-RD050); translator `{res['translator']}`.",
        "",
        f"- **Verdict: `{res['primary_w6a']['verdict']}`**",
        f"- clean doc TPR@1% = **{res['primary_w6a']['clean_tpr_at_1pct']:.3f}** (sanity >= 0.80)",
        f"- mean translation doc TPR@1% = **{res['primary_w6a']['translation_mean_tpr_at_1pct']}**",
        f"- identical clean docs none vs kgw: {res['diagnostics']['identical_clean_docs_none_vs_kgw']}/{res['diagnostics']['docs']}",
        "",
        "| Condition | z mean pos | z mean null | TPR@1% [Wilson 95% CI] | TPR@5% | AUC | TPR>max null | z>4 pos | unique 4-grams pos |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for cond, row in res["conditions"].items():
        m = row[METHOD]
        lines.append(
            f"| {cond} | {m['mean_pos']:.3f} | {m['mean_null']:.3f} | {_ci3(m['tpr_at_1pct_fpr'])} | "
            f"{_ci3(m['tpr_at_5pct_fpr'])} | {m['roc_auc']:.3f} | {_ci3(m['tpr_above_max_null'])} | "
            f"{_ci3(m['z_gt_4_pos'])} | {m['mean_unique_scored_ngrams_pos']} |")
    lines += ["", "Notes: 1% FPR threshold = max of the 50 unwatermarked null z-scores (order "
                  "statistic); 5% = third-largest null. z>4 is the official demo fixed threshold "
                  "(descriptive). Numbers are measured once; no tuning after seeing results.", ""]
    return "\n".join(lines)


# ------------------------------------------------------------------- self-test
def self_test() -> None:
    base, st7 = None, None
    # minimal reimplementation-free checks: threshold order statistic & split
    zs = sorted([0.1, 0.2, 0.3, 1.0, 2.0])
    # replicate threshold_at_fpr semantics (smallest t with P(null>t) <= fpr)
    def thr(null, fpr):
        s = sorted(null)
        k = int(fpr * len(s))
        return s[len(s) - k - 1]
    assert abs(thr(zs, 0.01) - 2.0) < 1e-12      # 1% with 5 nulls -> max
    assert abs(thr(zs, 0.05) - 2.0) < 1e-12      # k=0 -> max (same for n=5)
    zs10 = list(range(10))
    assert thr(zs10, 0.05) == 9 and thr(zs10, 0.2) == 7
    s = split_sentences("The school was founded in 1911. Its name changed in 2015! "
                        "It is in Montana, U.S. and has 100 students.")
    assert len(s) == 3 and s[1].startswith("Its name"), s
    assert split_sentences("") == []
    # verdict logic with synthetic dicts
    def mk(clean, trans):
        conds = {"clean": {METHOD: {"tpr_at_1pct_fpr": [clean]}}}
        for k, v in trans.items():
            conds[k] = {METHOD: {"tpr_at_1pct_fpr": [v]}}
        return {"conditions": conds}
    v = summarize_verdict(mk(0.90, {"ko": 0.1, "ar": 0.1, "de": 0.1, "zh": 0.1, "hi": 0.1}),
                          ["ko", "ar", "de", "zh", "hi"])
    assert v["verdict"] == "PASS_TRANSLATION_COLLAPSE_REPRODUCED", v
    v = summarize_verdict(mk(0.50, {"ko": 0.1, "ar": 0.1, "de": 0.1, "zh": 0.1, "hi": 0.1}),
                          ["ko", "ar", "de", "zh", "hi"])
    assert v["verdict"] == "SANITY_FAIL_CLEAN_BELOW_0.80", v
    v = summarize_verdict(mk(0.90, {"ko": 0.6, "ar": 0.6, "de": 0.6, "zh": 0.6, "hi": 0.6}),
                          ["ko", "ar", "de", "zh", "hi"])
    assert v["verdict"] == "NOT_REPRODUCED_MEAN_ABOVE_0.50", v
    v = summarize_verdict(mk(0.90, {"ko": 0.3, "ar": 0.3, "de": 0.3, "zh": 0.3, "hi": 0.3}),
                          ["ko", "ar", "de", "zh", "hi"])
    assert v["verdict"] == "PARTIAL_0.20_TO_0.50", v
    v = summarize_verdict(mk(0.95, {}), ["ko", "ar", "de", "zh", "hi"])
    assert v["verdict"] == "SANITY_PASS_TRANSLATION_NOT_SCORED", v
    print("SELF_TEST_OK (synthetic fixtures only; not a result)")


def dry_run(docs: list[dict], args) -> None:
    assert len(docs) == 50, f"expected 50 docs, got {len(docs)}"
    assert docs[0]["doc_id"] == "RD001" and docs[-1]["doc_id"] == "RD050"
    assert all(len(d.get("sentences", [])) >= 3 for d in docs)
    prompts = [build_doc_prompt(d) for d in docs]
    lens = [len(p) for p in prompts]
    all_sents = [len(split_sentences(" ".join(d["sentences"]))) for d in docs]
    print(f"DRY_RUN_OK calls=0 docs={len(docs)} prompt_chars min/mean/max="
          f"{min(lens)}/{sum(lens)//len(lens)}/{max(lens)} "
          f"prompt_sha_first={hashlib.sha256(prompts[0].encode()).hexdigest()[:12]} "
          f"arms={json.dumps(ARMS)}")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({
            "docs": len(docs), "doc_ids": [d["doc_id"] for d in docs],
            "prompt_chars": lens, "arms": ARMS,
            "prompt_sha256": [hashlib.sha256(p.encode()).hexdigest() for p in prompts],
            "max_new_tokens": args.max_new_tokens, "conds": args.conds,
            "seed": args.seed}, indent=1), encoding="utf-8")


def load_docs(docs_file: Path, n_docs: int) -> list[dict]:
    rows = read_jsonl(docs_file)
    rows = sorted(rows, key=lambda r: r["doc_id"])[:n_docs]
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs-file", type=Path, default=None)
    ap.add_argument("--docs", type=int, default=50)
    ap.add_argument("--truthprint-code", default="/tmp/truthprint/code")
    ap.add_argument("--official-repo", default="/tmp/lm-watermarking")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--quant", choices=["auto", "none", "8bit", "4bit"], default="auto")
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--translate-batch-size", type=int, default=16)
    ap.add_argument("--max-new-tokens", type=int, default=256)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--conds", nargs="+", default=DEFAULT_CONDS)
    ap.add_argument("--arm", choices=list(ARMS), default="A")
    ap.add_argument("--delta", type=float, default=None)
    ap.add_argument("--temperature", type=float, default=None)
    ap.add_argument("--resamples", type=int, default=1000)
    ap.add_argument("--work", type=Path, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--stage", choices=["generate", "translate", "score", "all"], default="all")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        self_test()
        return 0
    if args.docs_file is None:
        raise SystemExit("--docs-file is required (wiki50.jsonl)")
    docs = load_docs(args.docs_file, args.docs)
    if args.dry_run:
        dry_run(docs, args)
        return 0
    delta = args.delta if args.delta is not None else ARMS[args.arm]["delta"]
    temperature = args.temperature if args.temperature is not None else ARMS[args.arm]["temperature"]
    work = Path(args.work) if args.work else Path("/tmp") / f"work_w6a_arm{args.arm}"
    work.mkdir(parents=True, exist_ok=True)
    if args.stage in ("all", "generate"):
        meta = stage_generate(docs, work, args, delta, temperature)
        (work / "run_meta.json").write_text(json.dumps(
            {"arm": args.arm, "delta": delta, "temperature": temperature,
             "model": args.model, "max_new_tokens": args.max_new_tokens,
             "seed": args.seed, "conds": args.conds, **meta}, indent=1), encoding="utf-8")
    if args.stage in ("all", "translate"):
        stage_translate(docs, work, args)
    if args.stage in ("all", "score"):
        stage_score(docs, work, args, delta, temperature)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
