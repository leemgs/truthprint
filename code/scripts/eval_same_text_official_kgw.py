#!/usr/bin/env python3
"""Official KGW same-text arm (reviewer W5/Q4, R6 experiment 2A).

The reviewer asked for at least one *official* watermark implementation on the
same text, after noting that every baseline in the paper is an own
re-implementation.  This script runs the authors' reference implementation of
KGW (``jwkirchenbauer/lm-watermarking``, Apache-2.0, file
``extended_watermark_processor.py``) on the identical same-text protocol used
by ``eval_same_text_7b.py``:

* generator ``Qwen/Qwen2.5-7B-Instruct`` (fp16 on 2x T4; ``--quant auto``);
* the same 50 committed ``realmt_b2`` documents x 16 sentences = 800 source
  sentences, the same rewrite prompt (``eval_same_text.PROMPT``), sampling
  settings (``do_sample=True, top_k=0, temperature=0.7, max_new_tokens=60``),
  seed (20261023) and per-batch seeding (``torch.manual_seed(seed + i)``);
* two arms per sentence: ``none`` (unwatermarked, the tokenizer-matched null
  for threshold calibration) and ``kgw_official`` (official
  ``WatermarkLogitsProcessor``: gamma=0.25, delta=2.0, seeding_scheme
  ``selfhash`` = ff-anchored_minhash_prf-4-True-15485863, select_green_tokens
  True -- the repository defaults plus the protocol's gamma/delta);
* NLLB-200-distilled-600M translation into ko, ar, de, zh, hi (the same
  ``eval_same_text_7b.translate`` call);
* document-level detection with the official ``WatermarkDetector``
  (``normalizers=[]``, ``ignore_repeated_ngrams=True``, ``z_threshold=4.0``;
  the statistic is its z-score), a document being the 16 sentences joined
  with a space and tokenized by the generating tokenizer;
* the pre-registered threshold rule of ``eval_same_text_7b.threshold_at_fpr``
  calibrated on the 50 unwatermarked documents of the same generator and
  condition (1% FPR = max null with 50 nulls; 5% FPR = third-largest null),
  Wilson 95% CIs, ROC-AUC and the joint bootstrap CI.

Pre-registered primary endpoint (H2A-a, see
``paper/results/kgw_semstamp_official_r6_protocol.md``): the official KGW arm
reproduces the translation collapse iff cleaned-text document TPR@1%FPR >=
0.80 (watermark sanity) and the mean across the five translation conditions is
<= 0.20; a mean > 0.50 is a non-reproduction that would weaken the claim.

The official implementation is not vendored: pass ``--official-repo`` pointing
at a checkout of the repository at the pinned commit recorded in the protocol
(``OFFICIAL_COMMIT`` below).

Usage:
    python3 scripts/eval_same_text_official_kgw.py ../paper/results/realmt_b2 \
        --official-repo /kaggle/working/lm-watermarking \
        --docs 50 --seed 20261023 --model Qwen/Qwen2.5-7B-Instruct \
        --conds ko ar de zh hi --work ../paper/results/same_text_official_kgw \
        --out ../paper/results/same_text_official_kgw/same_text_official_kgw \
        --stage all
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import eval_same_text as base  # noqa: E402
import eval_same_text_7b as st7  # noqa: E402

DEFAULT_GEN_MODEL = "Qwen/Qwen2.5-7B-Instruct"
MT_MODEL = base.MT_MODEL
GAMMA, DELTA = 0.25, 2.0
SEEDING_SCHEME = "selfhash"
SELECT_GREEN_TOKENS = True
OFFICIAL_REPO = "https://github.com/jwkirchenbauer/lm-watermarking"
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
METHOD = "Official KGW"
FPR_LEVELS = st7.FPR_LEVELS
DEFAULT_SEED = st7.DEFAULT_SEED
DEFAULT_RESAMPLES = st7.DEFAULT_RESAMPLES
DEFAULT_CONDS = ["ko", "ar", "de", "zh", "hi"]

# Pre-registered H2A-a bands (fractions of the 50 documents at 1% FPR).
CLEAN_TPR_MIN = 0.80
TRANSLATION_MEAN_TPR_MAX = 0.20
TRANSLATION_MEAN_TPR_NONREPRO = 0.50

# Official demo defaults passed through unchanged: demo_watermark.py calls
# WatermarkLogitsProcessor(vocab=list(tokenizer.get_vocab().values()), ...).
# The green-list vocabulary is therefore the tokenizer vocabulary as the
# official code reads it (no edit).


def import_official(official_repo: str):
    """Import the official ``extended_watermark_processor`` from its checkout."""
    repo = Path(official_repo).resolve()
    if not (repo / "extended_watermark_processor.py").exists():
        raise FileNotFoundError(
            f"official lm-watermarking checkout not found at {repo}; "
            "clone jwkirchenbauer/lm-watermarking at "
            f"{OFFICIAL_COMMIT} and pass it as --official-repo")
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    import extended_watermark_processor as ewp  # noqa: E402
    if not (hasattr(ewp, "WatermarkLogitsProcessor") and hasattr(ewp, "WatermarkDetector")):
        raise ImportError(f"{repo}/extended_watermark_processor.py lacks the official classes")
    return ewp


def official_repo_sha(official_repo: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(official_repo), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=20)
        return out.stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


def repo_sha(repo_dir: str | None) -> str | None:
    if not repo_dir:
        return None
    try:
        out = subprocess.run(["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=20)
        return out.stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


def official_protocol_block(ewp, official_repo: str, delta: float = DELTA) -> dict:
    """The exact official-implementation settings, read from the instance."""
    return {
        "repo": OFFICIAL_REPO,
        "commit": official_repo_sha(official_repo) or OFFICIAL_COMMIT,
        "pinned_commit": OFFICIAL_COMMIT,
        "license": "Apache-2.0",
        "files_sha256": dict(OFFICIAL_FILE_SHA256),
        "processor": "extended_watermark_processor.WatermarkLogitsProcessor",
        "detector": "extended_watermark_processor.WatermarkDetector",
        "seeding_scheme": SEEDING_SCHEME,
        "prf_type": "anchored_minhash_prf",
        "context_width": 4,
        "hash_key": 15485863,
        "gamma": GAMMA,
        "delta": delta,
        "select_green_tokens": SELECT_GREEN_TOKENS,
        "detector_normalizers": list(DETECTOR_NORMALIZERS),
        "ignore_repeated_ngrams": DETECTOR_IGNORE_REPEATED_NGRAMS,
        "detector_z_threshold": DETECTOR_Z_THRESHOLD,
        "statistic": "official WatermarkDetector z_score (document level, 16 sentences joined by ' ')",
        "vocab_rule": "list(tokenizer.get_vocab().values()) as in the official demo",
    }


def make_processor(ewp, tok, delta: float = DELTA):
    vocab = list(tok.get_vocab().values())
    return ewp.WatermarkLogitsProcessor(
        vocab=vocab, gamma=GAMMA, delta=delta,
        seeding_scheme=SEEDING_SCHEME, select_green_tokens=SELECT_GREEN_TOKENS)


def make_detector(ewp, tok, device, delta: float = DELTA):
    vocab = list(tok.get_vocab().values())
    return ewp.WatermarkDetector(
        vocab=vocab, gamma=GAMMA, delta=delta,
        seeding_scheme=SEEDING_SCHEME, select_green_tokens=SELECT_GREEN_TOKENS,
        device=device, tokenizer=tok, z_threshold=DETECTOR_Z_THRESHOLD,
        normalizers=list(DETECTOR_NORMALIZERS),
        ignore_repeated_ngrams=DETECTOR_IGNORE_REPEATED_NGRAMS)


# ------------------------------------------------------------------ generation
def generate(sources: list[dict], work: Path, seed: int,
             gen_model: str = DEFAULT_GEN_MODEL, quant: str = "auto",
             batch_size: int = 8, official_repo: str = "",
             max_new_tokens: int = 60, delta: float = DELTA) -> dict:
    """Generate the unwatermarked null and the official-KGW arm per sentence."""
    import torch
    from transformers import LogitsProcessorList

    ewp = import_official(official_repo)
    out = work / "generations.jsonl"
    existing = {(r["sent_id"], r["variant"]): r for r in base.read_jsonl(out)}
    if all((s["sent_id"], v) in existing for s in sources for v in VARIANTS):
        print(f"[generate] complete ({len(existing)} rows) from {out}", flush=True)
        return _gen_meta(existing, gen_model, quant)

    tok, model, device, quant_eff = st7.load_generator(gen_model, quant=quant)
    wm = make_processor(ewp, tok, delta=delta)
    input_device = torch.device(device)
    eos = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id

    B = max(1, int(batch_size))
    n_new = 0
    t_start = time.time()
    for i in range(0, len(sources), B):
        batch = sources[i:i + B]
        if all((s["sent_id"], v) in existing for s in batch for v in VARIANTS):
            continue
        msgs = [[{"role": "user", "content": st7.PROMPT.format(src=s["source_text"])}]
                for s in batch]
        enc = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt",
                                      padding=True, return_dict=True)
        enc = {k: v.to(input_device) for k, v in enc.items()}
        prompt_len = enc["input_ids"].shape[1]
        new_rows = []
        for variant in VARIANTS:
            # Official demo default --seed_separately=True: the same seed is set
            # before both the unwatermarked and the watermarked generate call.
            torch.manual_seed(seed + i)
            kw = {} if variant == "none" else {"logits_processor": LogitsProcessorList([wm])}
            with torch.no_grad():
                ids = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=True,
                                     top_k=0, temperature=0.7, pad_token_id=eos, **kw)
            texts = [tok.decode(x[prompt_len:], skip_special_tokens=True).strip().split("\n")[0]
                     for x in ids]
            for s, text in zip(batch, texts):
                key = (s["sent_id"], variant)
                if key in existing:
                    continue
                row = {"sent_id": s["sent_id"], "doc_id": s["doc_id"],
                       "variant": variant, "text": text}
                new_rows.append(row)
                existing[key] = row
        base.append_jsonl(out, new_rows)
        n_new += len(new_rows)
        elapsed = time.time() - t_start
        print(f"[generate] {min(i + B, len(sources))}/{len(sources)} "
              f"({n_new} new rows, {elapsed:.0f}s)", flush=True)
    meta = _gen_meta(existing, gen_model, quant_eff)
    meta["quant_requested"] = quant
    meta["elapsed_s"] = round(time.time() - t_start, 1)
    return meta


def _gen_meta(rows: dict, gen_model: str, quant: str) -> dict:
    return {"model": gen_model, "quant": quant, "rows": len(rows),
            "none": sum(1 for r in rows.values() if r["variant"] == "none"),
            "kgw_official": sum(1 for r in rows.values() if r["variant"] == "kgw_official")}


# -------------------------------------------------------------------- scoring
def _detect_doc(det, text: str) -> dict:
    """Official detector on one document text (returns its z-score fields)."""
    score = det.detect(text=text, return_prediction=True, return_z_at_T=False)
    z = float(score["z_score"])
    return {
        "z_score": round(z, 6),
        "num_tokens_scored": int(score["num_tokens_scored"]),
        "num_green_tokens": int(score["num_green_tokens"]),
        "green_fraction": round(float(score["green_fraction"]), 6),
        "p_value": round(float(score["p_value"]), 6),
        "prediction_z4": bool(z > DETECTOR_Z_THRESHOLD),
    }


def summarize_primary(res: dict, conds: list[str]) -> dict:
    """Pre-registered H2A-a verdict from the 1% FPR document TPRs."""
    c = res["conditions"]
    clean = c["clean"][METHOD]["tpr_at_1pct_fpr"][0]
    per_cond = {k: c[k][METHOD]["tpr_at_1pct_fpr"][0] for k in conds}
    mean_tr = round(sum(per_cond.values()) / len(per_cond), 4) if per_cond else 0.0
    sanity = clean >= CLEAN_TPR_MIN
    if not sanity:
        verdict = "SANITY_FAIL_CLEAN_BELOW_0.80"
    elif mean_tr <= TRANSLATION_MEAN_TPR_MAX:
        verdict = "PASS_TRANSLATION_COLLAPSE_REPRODUCED"
    elif mean_tr > TRANSLATION_MEAN_TPR_NONREPRO:
        verdict = "NOT_REPRODUCED_MEAN_ABOVE_0.50"
    else:
        verdict = "PARTIAL_0.20_TO_0.50"
    return {
        "criterion": "clean cleaned-text document TPR@1%FPR >= 0.80 AND mean over the five "
                     "translation conditions doc TPR@1%FPR <= 0.20 -> translation collapse "
                     "reproduced (PASS); mean > 0.50 -> NOT reproduced; else partial",
        "clean_tpr_at_1pct": clean,
        "translation_mean_tpr_at_1pct": mean_tr,
        "translation_tpr_at_1pct": per_cond,
        "sanity_clean_geq_0.80": sanity,
        "verdict": verdict,
    }


def score(sources: list[dict], work: Path, conds: list[str],
          gen_model: str = DEFAULT_GEN_MODEL, official_repo: str = "",
          resamples: int = DEFAULT_RESAMPLES, bootstrap_seed: int = 13,
          out_prefix: Path | None = None, delta: float = DELTA) -> dict:
    import torch
    from transformers import AutoTokenizer

    ewp = import_official(official_repo)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(gen_model)
    det = make_detector(ewp, tok, device, delta=delta)

    gens = base.read_jsonl(work / "generations.jsonl")
    trans = base.read_jsonl(work / "translations.jsonl")
    text: dict = {}
    for g in gens:
        text[(g["variant"], "clean", g["sent_id"])] = g["text"]
    for t in trans:
        text[(t["variant"], t["condition"], t["sent_id"])] = t["text"]
    docs: dict[str, list[str]] = {}
    for s in sources:
        docs.setdefault(s["doc_id"], []).append(s["sent_id"])
    doc_ids = list(docs)

    rows_out = []
    res: dict = {
        "generator": gen_model,
        "translator": MT_MODEL,
        "docs": len(docs),
        "sentences": len(sources),
        "benchmark": "same-text protocol of eval_same_text_7b.py (50 realmt_b2 documents x 16 sentences)",
        "protocol": {
            "variants": list(VARIANTS),
            "official": official_protocol_block(ewp, official_repo, delta=delta),
            "fpr_levels": FPR_LEVELS,
            "threshold_rule": "threshold_at_fpr: smallest t with P(null > t) <= fpr "
                              "(order statistic of the 50 unwatermarked null documents)",
            "bootstrap_resamples": resamples,
            "bootstrap_seed": bootstrap_seed,
            "seed": DEFAULT_SEED,
            "sampling": {"do_sample": True, "top_k": 0, "temperature": 0.7,
                         "max_new_tokens": 60},
            "generation_seeding": "torch.manual_seed(seed + i) before each arm per batch "
                                  "(official demo --seed_separately=True)",
            "document_rule": "16 sentence texts joined by a single space; tokenized by the "
                             "generating tokenizer (add_special_tokens=False, as official detect())",
            "primary_endpoint": "H2A-a: clean doc TPR@1% >= 0.80 and mean translation doc "
                                "TPR@1% <= 0.20",
        },
        "conditions": {},
    }
    t0 = time.time()
    for cond in ["clean"] + list(conds):
        z_pos, z_null = [], []
        for d in doc_ids:
            pos_txt = " ".join(text[("kgw_official", cond, sid)] for sid in docs[d])
            null_txt = " ".join(text[("none", cond, sid)] for sid in docs[d])
            sp = _detect_doc(det, pos_txt)
            sn = _detect_doc(det, null_txt)
            z_pos.append(sp["z_score"])
            z_null.append(sn["z_score"])
            for variant, sc, txt in (("kgw_official", sp, pos_txt), ("none", sn, null_txt)):
                rows_out.append({"condition": cond, "variant": variant, "doc_id": d,
                                 "n_chars": len(txt), **sc})
        block = st7.matched_fpr_block(z_pos, z_null, resamples=resamples, seed=bootstrap_seed)
        block["z_pos"] = z_pos
        block["z_null"] = z_null
        block["median_pos"] = round(_median(z_pos), 4)
        block["median_null"] = round(_median(z_null), 4)
        block["z_gt_4_pos"] = [round(x, 4) for x in
                               base.wilson_ci(sum(1 for z in z_pos if z > DETECTOR_Z_THRESHOLD), len(z_pos))]
        block["z_gt_4_null"] = [round(x, 4) for x in
                                base.wilson_ci(sum(1 for z in z_null if z > DETECTOR_Z_THRESHOLD), len(z_null))]
        res["conditions"][cond] = {METHOD: block}
        print(f"[score] {cond}: tpr@1%={block['tpr_at_1pct_fpr']} auc={block['roc_auc']} "
              f"mean_pos={block['mean_pos']} mean_null={block['mean_null']} "
              f"({time.time() - t0:.0f}s)", flush=True)

    res["primary_2a"] = summarize_primary(res, list(conds))
    if out_prefix is not None:
        out_prefix = Path(out_prefix)
        out_prefix.parent.mkdir(parents=True, exist_ok=True)
        out_prefix.with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        out_prefix.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
        doc_path = out_prefix.parent / "doc_scores.jsonl"
        doc_path.write_text("".join(json.dumps(r) + "\n" for r in rows_out), encoding="utf-8")
        print(f"[score] wrote {out_prefix}.json/.md and {doc_path}", flush=True)
    return res


def _median(xs: list[float]) -> float:
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return float("nan")
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _ci3(t: list[float]) -> str:
    return f"{t[0]:.3f} [{t[1]:.3f},{t[2]:.3f}]"


def render_md(res: dict) -> str:
    p = res["protocol"]
    o = p["official"]
    lines = [
        "# Official KGW arm on the same-text protocol (Qwen2.5-7B-Instruct)",
        "",
        f"Official implementation: `{o['repo']}` @ `{o['commit']}` (Apache-2.0), "
        f"`{o['processor']}` with seeding_scheme `{o['seeding_scheme']}` "
        f"({o['prf_type']}, h={o['context_width']}, key={o['hash_key']}), "
        f"gamma={o['gamma']}, delta={o['delta']}; `{o['detector']}` with "
        f"ignore_repeated_ngrams={o['ignore_repeated_ngrams']}, normalizers={o['detector_normalizers']}.",
        "",
        f"Generator `{res['generator']}` rewrites the facts of {res['docs']} committed documents "
        f"({res['sentences']} sentences) in two arms (unwatermarked `none` = tokenizer-matched "
        f"null; `kgw_official`); translator `{res['translator']}`; five languages as in the "
        f"7B run. Document-level z-score of the official detector on the 16 joined sentences; "
        f"thresholds calibrated on the 50 unwatermarked documents of the same generator and "
        f"condition at matched **1% and 5% FPR** (smallest t with P(null > t) <= FPR).",
        "",
        "## Pre-registered H2A-a",
        "",
        f"- clean doc TPR@1% = **{res['primary_2a']['clean_tpr_at_1pct']:.3f}** (sanity >= 0.80: "
        f"{res['primary_2a']['sanity_clean_geq_0.80']})",
        f"- mean translation doc TPR@1% = **{res['primary_2a']['translation_mean_tpr_at_1pct']:.3f}** "
        f"(<= 0.20 PASS; > 0.50 NOT reproduced)",
        f"- verdict: **{res['primary_2a']['verdict']}**",
        "",
        "## Official KGW at matched FPR (document level, TPR [Wilson 95% CI])",
        "",
        "| Condition | z mean pos | z mean null | TPR@1% | TPR@1% joint 95% CI | TPR@5% | AUC | TPR>max null | z>4 pos | z>4 null |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for cond, row in res["conditions"].items():
        m = row[METHOD]
        j1 = m.get("tpr_at_1pct_fpr_joint_ci") or [0.0, 0.0]
        lines.append(
            f"| {cond} | {m['mean_pos']:.3f} | {m['mean_null']:.3f} | {_ci3(m['tpr_at_1pct_fpr'])} | "
            f"[{j1[0]:.3f},{j1[1]:.3f}] | {_ci3(m['tpr_at_5pct_fpr'])} | {m['roc_auc']:.3f} | "
            f"{_ci3(m['tpr_above_max_null'])} | {_ci3(m['z_gt_4_pos'])} | {_ci3(m['z_gt_4_null'])} |")
    lines += [
        "",
        "Notes: with 50 null documents the 1% FPR threshold is the maximum null z-score "
        "(empirical FPR 0/50) and the 5% threshold is the third-largest null z-score. "
        "`z>4` is the official demo's fixed z_threshold=4.0 decision, reported descriptively. "
        "This is the official implementation on the paper's own same-text protocol; the "
        "own-implementation KGW rows of Table `tab:sametext7b` are a different stack and are "
        "not replaced by this run.", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="committed real-MT run with 01_source_items.jsonl")
    ap.add_argument("--official-repo", required=True,
                    help="checkout of jwkirchenbauer/lm-watermarking at the pinned commit")
    ap.add_argument("--docs", type=int, default=50)
    ap.add_argument("--conds", nargs="+", default=DEFAULT_CONDS)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--bootstrap-seed", type=int, default=13)
    ap.add_argument("--resamples", type=int, default=DEFAULT_RESAMPLES)
    ap.add_argument("--model", default=DEFAULT_GEN_MODEL)
    ap.add_argument("--quant", choices=["auto", "none", "8bit", "4bit"], default="auto")
    ap.add_argument("--delta", type=float, default=DELTA,
                    help="official logit bias delta (default 2.0; 4.0 is the post-hoc exploratory arm)")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--translate-batch-size", type=int, default=16)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--stage", choices=["all", "generate", "translate", "score"], default="all")
    args = ap.parse_args()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    folder = Path(args.folder)
    sources = st7._read_sources(folder, args.docs)
    gen_meta = None
    if args.stage in ("all", "generate"):
        gen_meta = generate(sources, work, args.seed, gen_model=args.model,
                            quant=args.quant, batch_size=args.batch_size,
                            official_repo=args.official_repo, delta=args.delta)
        print("[generate] meta:", json.dumps(gen_meta), flush=True)
    if args.stage in ("all", "translate"):
        st7.translate(work, args.conds, batch_size=args.translate_batch_size)
    if args.stage in ("all", "score"):
        res = score(sources, work, args.conds, gen_model=args.model,
                    official_repo=args.official_repo, resamples=args.resamples,
                    bootstrap_seed=args.bootstrap_seed,
                    out_prefix=Path(args.out) if args.out else None,
                    delta=args.delta)
        if gen_meta is not None:
            res["generation"] = gen_meta
            if args.out:
                Path(args.out + ".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
