#!/usr/bin/env python3
"""Same-text matched-FPR watermark contrast with a >=7B instruction generator.

Reviewers asked for a fairer same-text control: a 7B-class generator, the
context-free Unigram watermark in addition to KGW, and TPR reported at matched
1% and 5% FPR operating points rather than only at empirical FPR 0.  This
script repeats the ``eval_same_text.py`` protocol on a 7B/8B instruction model
(default ``Qwen/Qwen2.5-7B-Instruct``; ``Llama-3.1-8B-Instruct`` is supported)
and adds:

* four generation arms per sentence: ``none`` (unwatermarked; the Truthprint
  arm, accepting a sample only if Stage-2 reads back its core6 record within
  ``--tries`` draws), ``kgw`` (gamma 0.25, delta 2), ``unigram`` (context-free
  Unigram watermark: a fixed keyed 25% of the vocabulary boosted by delta 2)
  and ``synthid`` (open SynthID-Text through ``transformers``, tournament
  sampling, mean g-value detector);
* NLLB-200-distilled-600M translation into the same five target languages
  (ko, ar, de, zh, hi);
* scoring at **matched FPR**: for each token-watermark method, the decision
  threshold is calibrated on the 50 unwatermarked null documents at FPR 1%
  and 5% (order statistic ``threshold_at_fpr``), and TPR with a Wilson 95% CI
  is reported at both operating points together with ROC-AUC, the conventional
  TPR above max null, and a joint bootstrap CI that resamples both the null
  threshold and the positives.  Truthprint is scored as before (document
  attribution and sentence authentication against registered facts, id-free
  false attributions).

With 50 null documents the 1% threshold is the maximum null score (the same
order statistic as "TPR above max null", empirical FPR 0/50) and the 5%
threshold is the third-largest null score; the joint bootstrap CI reflects
this calibration uncertainty.  Increase ``--docs`` for a finer 1% cut.

Stages cache to ``--work`` (``generations.jsonl``, ``translations.jsonl``) and
resume deterministically.  On a single 16 GB T4/P100 the 7B model needs 8-bit
quantization (``--quant auto`` selects it); on two T4s it loads in fp16.

Usage:
    python3 scripts/eval_same_text_7b.py ../paper/results/realmt_b2 --docs 50 \
        --tries 4 --seed 20261023 --model Qwen/Qwen2.5-7B-Instruct \
        --conds ko ar de zh hi --work ../paper/results/same_text_qwen7b \
        --out ../paper/results/same_text_qwen7b/same_text_7b
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import eval_same_text as base  # noqa: E402
from truthprint.multilingual import extract_invariants  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

DEFAULT_GEN_MODEL = "Qwen/Qwen2.5-7B-Instruct"
ALT_GEN_MODEL = "meta-llama/Llama-3.1-8B-Instruct"
MT_MODEL = base.MT_MODEL
NLLB = base.NLLB
GAMMA, DELTA, KGW_KEY = base.GAMMA, base.DELTA, base.KGW_KEY
SYNTHID_KEYS, NGRAM = base.SYNTHID_KEYS, base.NGRAM
CORE6 = base.CORE6
PROMPT = base.PROMPT
UNIGRAM_KEY = 32452843
VARIANTS = ["none", "kgw", "unigram", "synthid"]
FPR_LEVELS = {"1pct": 0.01, "5pct": 0.05}
DEFAULT_RESAMPLES = 1000
DEFAULT_SEED = 20261023


# ---------------------------------------------------------------- unigram arm
@lru_cache(maxsize=8)
def unigram_green_set(vocab: int, gamma: float = GAMMA, key: int = UNIGRAM_KEY) -> frozenset[int]:
    """Deterministic keyed ``gamma`` fraction of the vocabulary (Unigram arm).

    Token ids are ordered by a keyed BLAKE2b digest and the first ``floor(gamma
    * vocab)`` are green, so the set is identical on every platform and across
    generation/detection without a torch dependency.
    """
    k = max(1, int(gamma * vocab))

    def _key(tok: int) -> bytes:
        return hashlib.blake2b(f"{key}:{tok}".encode("ascii"), digest_size=8).digest()

    order = sorted(range(vocab), key=_key)
    return frozenset(order[:k])


def unigram_z(ids: list[int], vocab: int) -> float:
    """Context-free Unigram watermark z-score (fixed green set over all tokens)."""
    n = len(ids)
    if n <= 0:
        return 0.0
    green = unigram_green_set(vocab)
    p = len(green) / vocab
    hits = sum(1 for t in ids if t in green)
    return (hits - p * n) / math.sqrt(n * p * (1.0 - p))


class UnigramProcessor:
    """Logit processor that adds ``delta`` to the fixed keyed green set."""

    def __init__(self, vocab: int):
        import torch
        self.torch = torch
        self._green = torch.tensor(sorted(unigram_green_set(vocab)), dtype=torch.long)
        self._cache: dict = {}

    def green_for(self, device):
        key = str(device)
        t = self._cache.get(key)
        if t is None:
            t = self._green.to(device)
            self._cache[key] = t
        return t

    def __call__(self, input_ids, scores):
        idx = self.green_for(scores.device)
        scores[:, idx] += DELTA
        return scores


# ------------------------------------------------------------ matched-FPR math
def threshold_at_fpr(null_scores: list[float], fpr: float) -> float:
    """Smallest threshold t such that P(null > t) <= fpr (strict comparison).

    With ``s`` the sorted null scores and ``k = floor(fpr * n)``, the decision
    ``score > t`` must leave at most ``k`` nulls above ``t``; the smallest such
    cut is the ``(k+1)``-th largest null score (the same order statistic used
    by ``eval_baselines_real.py``).
    """
    if not null_scores:
        return float("inf")
    s = sorted(null_scores)
    n = len(s)
    k = int(fpr * n)
    return s[n - k - 1] if k < n else s[0]


def _percentile_ci(boots: list[float]) -> list[float]:
    boots = sorted(boots)
    if not boots:
        return [0.0, 0.0]
    lo = boots[int(0.025 * len(boots))]
    hi = boots[int(0.975 * len(boots)) - 1]
    return [round(lo, 4), round(hi, 4)]


def joint_tpr_bootstrap(pos: list[float], null: list[float], fpr: float,
                        resamples: int = DEFAULT_RESAMPLES, seed: int = 13) -> list[float] | None:
    """95% percentile CI for TPR@FPR resampling both threshold and positives."""
    if not pos or not null:
        return None
    rng = random.Random(seed)
    n_null, n_pos = len(null), len(pos)
    boots = []
    for _ in range(resamples):
        null_s = [null[rng.randrange(n_null)] for _ in range(n_null)]
        thr = threshold_at_fpr(null_s, fpr)
        pos_s = [pos[rng.randrange(n_pos)] for _ in range(n_pos)]
        boots.append(sum(1 for x in pos_s if x > thr) / n_pos)
    return _percentile_ci(boots)


def matched_fpr_block(pos: list[float], null: list[float], *,
                      resamples: int = DEFAULT_RESAMPLES, seed: int = 13) -> dict:
    """Token-watermark metrics at matched FPR, AUC and TPR above max null."""
    if not pos or not null:
        return {}
    row: dict = {
        "n_pos": len(pos), "n_null": len(null),
        "roc_auc": round(base.roc_auc(pos, null), 4),
        "mean_pos": round(sum(pos) / len(pos), 4),
        "mean_null": round(sum(null) / len(null), 4),
        "tpr_above_max_null": list(wilson_ci(sum(p > max(null) for p in pos), len(pos))),
    }
    for name, fpr in FPR_LEVELS.items():
        thr = threshold_at_fpr(null, fpr)
        hits = sum(1 for p in pos if p > thr)
        row[f"threshold_fpr_{name}"] = round(thr, 4)
        row[f"tpr_at_{name}_fpr"] = [round(x, 4) for x in wilson_ci(hits, len(pos))]
        row[f"empirical_fpr_{name}"] = round(sum(1 for x in null if x > thr) / len(null), 4)
        row[f"tpr_at_{name}_fpr_joint_ci"] = joint_tpr_bootstrap(
            pos, null, fpr, resamples=resamples, seed=seed)
    # round the max-null CI too (wilson_ci returns raw floats)
    row["tpr_above_max_null"] = [round(x, 4) for x in row["tpr_above_max_null"]]
    return row


# ----------------------------------------------------------------- generation
def _device():
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


def load_generator(gen_model: str, quant: str = "auto"):
    """Load a causal LM with fp16 on multi-GPU/large GPU or 8/4-bit on 16 GB."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(gen_model)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    if _device() == "cpu":
        model = AutoModelForCausalLM.from_pretrained(gen_model).eval()
        return tok, model, "cpu", "cpu"
    n_gpu = torch.cuda.device_count()
    mem_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
    if quant == "auto":
        quant = "none" if (n_gpu >= 2 or mem_gb >= 24.0) else ("8bit" if mem_gb >= 14.0 else "4bit")
    kwargs: dict = {"device_map": "auto"}
    if quant == "none":
        try:
            kwargs["torch_dtype"] = torch.float16
            model = AutoModelForCausalLM.from_pretrained(gen_model, **kwargs).eval()
        except TypeError:  # newer transformers renamed torch_dtype -> dtype
            kwargs.pop("torch_dtype", None)
            kwargs["dtype"] = torch.float16
            model = AutoModelForCausalLM.from_pretrained(gen_model, **kwargs).eval()
    else:
        from transformers import BitsAndBytesConfig
        if quant == "8bit":
            kwargs["quantization_config"] = BitsAndBytesConfig(load_in_8bit=True)
        elif quant == "4bit":
            kwargs["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True)
        else:
            raise ValueError(f"unknown quant mode {quant!r}")
        try:
            model = AutoModelForCausalLM.from_pretrained(gen_model, **kwargs).eval()
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"quantized load failed ({exc}); on Kaggle run "
                "`pip install -q accelerate bitsandbytes` or use a 2xT4/P100 config") from exc
    return tok, model, "cuda", quant


def generate(sources: list[dict], work: Path, tries: int, seed: int,
             gen_model: str = DEFAULT_GEN_MODEL, quant: str = "auto",
             batch_size: int = 8) -> dict:
    """Generate all four arms per source sentence; returns run metadata."""
    import torch
    from transformers import LogitsProcessorList, SynthIDTextWatermarkingConfig
    out = work / "generations.jsonl"
    existing = {(r["sent_id"], r["variant"]): r for r in base.read_jsonl(out)}
    if all((s["sent_id"], v) in existing for s in sources for v in VARIANTS):
        print(f"[generate] complete ({len(existing)} rows) from {out}", flush=True)
        return _gen_meta(existing, gen_model, quant)
    tok, model, device, quant = load_generator(gen_model, quant=quant)
    if device == "cpu":
        torch.set_num_threads(4)
    vocab = model.get_output_embeddings().weight.shape[0]
    kgw = LogitsProcessorList([base.KGWProcessor(vocab)])
    unigram = LogitsProcessorList([UnigramProcessor(vocab)])
    synth = SynthIDTextWatermarkingConfig(keys=SYNTHID_KEYS, ngram_len=NGRAM)
    input_device = torch.device(device)

    def run(batch: list[dict], **kw) -> list[str]:
        msgs = [[{"role": "user", "content": PROMPT.format(src=s["source_text"])}] for s in batch]
        enc = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt",
                                      padding=True, return_dict=True)
        enc = {k: v.to(input_device) for k, v in enc.items()}
        with torch.no_grad():
            ids = model.generate(**enc, max_new_tokens=60, do_sample=True, top_k=0,
                                 temperature=0.7, pad_token_id=tok.pad_token_id or tok.eos_token_id,
                                 **kw)
        return [tok.decode(x[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip().split("\n")[0]
                for x in ids]

    B = max(1, int(batch_size))
    n_new = 0
    for i in range(0, len(sources), B):
        batch = sources[i:i + B]
        if all((s["sent_id"], v) in existing for s in batch for v in VARIANTS):
            continue
        torch.manual_seed(seed + i)  # per-batch seed: a resumed run matches an uninterrupted one
        rows = []
        # Truthprint arm: unwatermarked candidates accepted on core6 read-back
        accepted = {s["sent_id"]: None for s in batch}
        first: dict[str, str] = {}
        for t in range(tries):
            pending = [s for s in batch if accepted[s["sent_id"]] is None]
            if not pending:
                break
            for s, text in zip(pending, run(pending)):
                first.setdefault(s["sent_id"], text)
                if base.record(extract_invariants(text, "en")) == base.record(s["gold"]):
                    accepted[s["sent_id"]] = (text, t + 1)
        for s in batch:
            a = accepted[s["sent_id"]]
            rows.append({"sent_id": s["sent_id"], "doc_id": s["doc_id"], "variant": "none",
                         "text": a[0] if a else first[s["sent_id"]], "valid": a is not None,
                         "tries": a[1] if a else tries, "first_text": first[s["sent_id"]]})
        for s, text in zip(batch, run(batch, logits_processor=kgw)):
            rows.append({"sent_id": s["sent_id"], "doc_id": s["doc_id"], "variant": "kgw",
                         "text": text})
        for s, text in zip(batch, run(batch, logits_processor=unigram)):
            rows.append({"sent_id": s["sent_id"], "doc_id": s["doc_id"], "variant": "unigram",
                         "text": text})
        for s, text in zip(batch, run(batch, watermarking_config=synth)):
            rows.append({"sent_id": s["sent_id"], "doc_id": s["doc_id"], "variant": "synthid",
                         "text": text})
        new_rows = [r for r in rows if (r["sent_id"], r["variant"]) not in existing]
        base.append_jsonl(out, new_rows)
        for r in new_rows:
            existing[(r["sent_id"], r["variant"])] = r
        n_new += len(new_rows)
        print(f"[generate] {min(i + B, len(sources))}/{len(sources)} ({n_new} new rows)", flush=True)
    return _gen_meta(existing, gen_model, quant)


def _gen_meta(rows: dict, gen_model: str, quant: str) -> dict:
    return {"model": gen_model, "quant": quant, "rows": len(rows),
            "valid": sum(1 for r in rows.values() if r.get("variant") == "none" and r.get("valid")),
            "none": sum(1 for r in rows.values() if r.get("variant") == "none")}


# ---------------------------------------------------------------- translation
def translate(work: Path, conds: list[str], batch_size: int = 16) -> None:
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    gens = base.read_jsonl(work / "generations.jsonl")
    out = work / "translations.jsonl"
    existing = {(r["sent_id"], r["variant"], r["condition"]): r for r in base.read_jsonl(out)}
    jobs = [g for g in gens for c in conds if (g["sent_id"], g["variant"], c) not in existing]
    if not jobs:
        print(f"[translate] complete ({len(existing)} rows) from {out}", flush=True)
        return
    device = _device()
    if device == "cpu":
        torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(MT_MODEL)
    model = AutoModelForSeq2SeqLM.from_pretrained(MT_MODEL).to(device).eval()
    tok.src_lang = NLLB["en"]
    B = max(1, int(batch_size))
    for c in conds:
        for i in range(0, len(gens), B):
            batch = gens[i:i + B]
            if all((g["sent_id"], g["variant"], c) in existing for g in batch):
                continue
            enc = tok([g["text"] for g in batch], return_tensors="pt", padding=True,
                      truncation=True, max_length=128)
            enc = {k: v.to(device) for k, v in enc.items()}
            with torch.no_grad():
                ids = model.generate(**enc, forced_bos_token_id=tok.convert_tokens_to_ids(NLLB[c]),
                                     max_length=160)
            texts = tok.batch_decode(ids, skip_special_tokens=True)
            new_rows = []
            for g, t in zip(batch, texts):
                key = (g["sent_id"], g["variant"], c)
                if key in existing:
                    continue
                row = {"sent_id": g["sent_id"], "doc_id": g["doc_id"], "variant": g["variant"],
                       "condition": c, "text": t}
                new_rows.append(row)
                existing[key] = row
            base.append_jsonl(out, new_rows)
            print(f"[translate {c}] {min(i + B, len(gens))}/{len(gens)}", flush=True)


# -------------------------------------------------------------------- scoring
def score(sources: list[dict], work: Path, conds: list[str], gen_model: str = DEFAULT_GEN_MODEL,
          resamples: int = DEFAULT_RESAMPLES, bootstrap_seed: int = 13) -> dict:
    import torch
    from transformers import AutoConfig, AutoTokenizer
    from transformers.generation.logits_process import SynthIDTextWatermarkLogitsProcessor
    device = _device()
    tok = AutoTokenizer.from_pretrained(gen_model)
    vocab = AutoConfig.from_pretrained(gen_model).vocab_size
    gens = base.read_jsonl(work / "generations.jsonl")
    trans = base.read_jsonl(work / "translations.jsonl")
    text = {}  # (variant, condition, sent_id) -> text
    for g in gens:
        text[(g["variant"], "clean", g["sent_id"])] = g["text"]
    for t in trans:
        text[(t["variant"], t["condition"], t["sent_id"])] = t["text"]
    valid = {g["sent_id"]: g.get("valid", False) for g in gens if g["variant"] == "none"}
    docs = defaultdict(list)
    gold = {}
    for s in sources:
        docs[s["doc_id"]].append(s["sent_id"])
        gold[s["sent_id"]] = s["gold"]
    kgw = base.KGWProcessor(vocab)
    synth = SynthIDTextWatermarkLogitsProcessor(
        ngram_len=NGRAM, keys=SYNTHID_KEYS, sampling_table_size=65536,
        sampling_table_seed=0, context_history_size=1024, device=torch.device(device))

    def ids_of(doc: str, variant: str, cond: str) -> list[int]:
        joined = " ".join(text[(variant, cond, sid)] for sid in docs[doc])
        return tok(joined, add_special_tokens=False)["input_ids"]

    def kgw_z(ids: list[int]) -> float:
        n = len(ids) - 1
        if n <= 0:
            return 0.0
        hits = sum(1 for a, b in zip(ids, ids[1:]) if kgw.is_green(a, b))
        return (hits - GAMMA * n) / math.sqrt(n * GAMMA * (1 - GAMMA))

    def unigram_score(ids: list[int]) -> float:
        return unigram_z(ids, vocab)

    def synth_mean(ids: list[int]) -> float:
        x = torch.tensor([ids], device=device)
        g = synth.compute_g_values(x)                      # (1, T-NGRAM+1, depth)
        m = synth.compute_context_repetition_mask(x)       # (1, T-NGRAM+1)
        m = m[:, :g.shape[1]].unsqueeze(-1).to(g.dtype)
        denom = m.sum() * g.shape[-1]
        return float((g * m).sum() / denom) if denom > 0 else 0.5

    methods = (("KGW", kgw_z, "kgw"), ("Unigram", unigram_score, "unigram"),
               ("SynthID-Text", synth_mean, "synthid"))
    res = {
        "generator": gen_model,
        "translator": MT_MODEL,
        "docs": len(docs),
        "sentences": len(sources),
        "protocol": {
            "variants": list(VARIANTS),
            "kgw": {"gamma": GAMMA, "delta": DELTA, "key": KGW_KEY},
            "unigram": {"gamma": GAMMA, "delta": DELTA, "key": UNIGRAM_KEY,
                        "vocab": vocab,
                        "green_fraction": round(len(unigram_green_set(vocab)) / vocab, 6)},
            "synthid": {"ngram_len": NGRAM, "keys": "eval_same_text.SYNTHID_KEYS",
                        "detector": "mean g-value"},
            "fpr_levels": FPR_LEVELS,
            "threshold_rule": "threshold_at_fpr: smallest t with P(null > t) <= fpr "
                              "(order statistic of the unwatermarked null documents)",
            "bootstrap_resamples": resamples,
            "bootstrap_seed": bootstrap_seed,
        },
        "truthprint_valid_realization": [round(x, 4) for x in
                                         wilson_ci(sum(valid.values()), len(valid))],
        "conditions": {},
    }
    for cond in ["clean"] + list(conds):
        row: dict = {}
        for method, fn, variant in methods:
            pos = [fn(ids_of(d, variant, cond)) for d in docs]
            neg = [fn(ids_of(d, "none", cond)) for d in docs]
            row[method] = matched_fpr_block(pos, neg, resamples=resamples, seed=bootstrap_seed)
        # Truthprint: registered facts, extraction from the translated validated text
        index = defaultdict(set)
        for d, sids in docs.items():
            for sid in sids:
                index[base.record(gold[sid])].add(d)
        lang = "en" if cond == "clean" else cond
        own = false_docs = sent_ok = sent_n = 0
        for d, sids in docs.items():
            hits = Counter()
            for sid in sids:
                sent_n += 1
                obs = (base.record(extract_invariants(text[("none", cond, sid)], lang))
                       if valid[sid] else None)
                if obs is not None and obs == base.record(gold[sid]):
                    sent_ok += 1
                for doc in (index.get(obs, ()) if obs is not None else ()):
                    hits[doc] += 1
            attributed = {doc for doc, c in hits.items() if c >= 0.5 * len(sids)}
            own += d in attributed
            false_docs += bool(attributed - {d})
        row["Truthprint (core6)"] = {
            "document_attribution": [round(x, 4) for x in wilson_ci(own, len(docs))],
            "sentence_authentication": [round(x, 4) for x in wilson_ci(sent_ok, sent_n)],
            "docs_with_false_attribution": [round(x, 4) for x in wilson_ci(false_docs, len(docs))],
        }
        res["conditions"][cond] = row
    return res


def _ci(t: list[float]) -> str:
    return f"{t[0]:.3f} [{t[1]:.3f},{t[2]:.3f}]"


def render_md(res: dict) -> str:
    p = res["protocol"]
    n_null = res["conditions"]["clean"]["KGW"]["n_null"] if "KGW" in res["conditions"]["clean"] else 0
    lines = [
        "# Same-text matched-FPR contrast on one >=7B generator",
        "",
        f"Generator `{res['generator']}` rewords the source facts of {res['docs']} committed "
        f"documents ({res['sentences']} sentences) in four variants (unwatermarked/Truthprint arm, "
        f"KGW, Unigram, SynthID-Text); translator `{res['translator']}`; five languages as in the "
        f"3B run. Token-watermark thresholds are calibrated on the {n_null} unwatermarked null "
        "documents at matched **1% and 5% FPR** (smallest t with P(null > t) <= FPR); TPR is "
        "reported with Wilson 95% CIs, together with ROC-AUC, TPR above max null, and a joint "
        "bootstrap 95% CI over threshold calibration and positives.",
        "",
        f"Truthprint validated realizations (Stage-2 reads back the core6 record within the try "
        f"budget): {_ci(res['truthprint_valid_realization'])}",
        "",
        "## Token watermarks at matched FPR (TPR [95% CI])",
        "",
        "| Condition | KGW TPR@1% | KGW TPR@5% | KGW AUC | Unigram TPR@1% | Unigram TPR@5% | "
        "Unigram AUC | SynthID TPR@1% | SynthID TPR@5% | SynthID AUC |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for cond, row in res["conditions"].items():
        cells = [cond]
        for method in ("KGW", "Unigram", "SynthID-Text"):
            m = row[method]
            t1 = m.get("tpr_at_1pct_fpr")
            t5 = m.get("tpr_at_5pct_fpr")
            cells += [_ci(t1) if t1 else "---", _ci(t5) if t5 else "---",
                      f"{m['roc_auc']:.3f}"]
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        "Joint bootstrap 95% CIs (resampling the null pool and positives) per method and condition:",
        "",
        "| Condition | Method | TPR@1% joint 95% CI | TPR@5% joint 95% CI | TPR above max null |",
        "|---|---|---|---|---|",
    ]
    for cond, row in res["conditions"].items():
        for method in ("KGW", "Unigram", "SynthID-Text"):
            m = row[method]
            j1 = m.get("tpr_at_1pct_fpr_joint_ci")
            j5 = m.get("tpr_at_5pct_fpr_joint_ci")
            fmt = lambda j: f"[{j[0]:.3f},{j[1]:.3f}]" if j else "---"  # noqa: E731
            lines.append(f"| {cond} | {method} | {fmt(j1)} | {fmt(j5)} | "
                         f"{_ci(m['tpr_above_max_null'])} |")
    lines += [
        "",
        "## Truthprint on the same unwatermarked text (core6)",
        "",
        "| Condition | Document attribution | Sentence authentication | Docs w/ false attribution |",
        "|---|---|---|---|",
    ]
    for cond, row in res["conditions"].items():
        t = row["Truthprint (core6)"]
        lines.append(f"| {cond} | {_ci(t['document_attribution'])} | "
                     f"{_ci(t['sentence_authentication'])} | "
                     f"{_ci(t['docs_with_false_attribution'])} |")
    lines += ["",
              "Notes: with 50 null documents the 1% FPR threshold is the maximum null score (the "
              "same order statistic as 'TPR above max null', empirical FPR 0/50) and the 5% FPR "
              "threshold is the third-largest null score; increase `--docs` for a finer 1% cut. "
              "SynthID-Text is the open `transformers` tournament-sampling implementation scored "
              "by the mean g-value (not a trained detector).", ""]
    return "\n".join(lines)


def _read_sources(folder: Path, docs: int) -> list[dict]:
    sources = []
    for doc in base.read_jsonl(folder / "01_source_items.jsonl")[:docs]:
        for f in doc["facts"]:
            sources.append({"sent_id": f["sent_id"], "doc_id": doc["doc_id"],
                            "gold": {k: v for k, v in f.items() if k != "sent_id"},
                            "source_text": doc["watermarked_text"][f["sent_id"]]})
    return sources


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="committed real-MT run with 01_source_items.jsonl")
    ap.add_argument("--docs", type=int, default=50)
    ap.add_argument("--conds", nargs="+", default=["ko", "ar", "de", "zh", "hi"])
    ap.add_argument("--tries", type=int, default=4)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--bootstrap-seed", type=int, default=13)
    ap.add_argument("--resamples", type=int, default=DEFAULT_RESAMPLES)
    ap.add_argument("--model", default=DEFAULT_GEN_MODEL)
    ap.add_argument("--quant", choices=["auto", "none", "8bit", "4bit"], default="auto")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--translate-batch-size", type=int, default=16)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--stage", choices=["all", "generate", "translate", "score"], default="all")
    args = ap.parse_args()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    folder = Path(args.folder)
    sources = _read_sources(folder, args.docs)
    gen_meta = None
    if args.stage in ("all", "generate"):
        gen_meta = generate(sources, work, args.tries, args.seed, gen_model=args.model,
                            quant=args.quant, batch_size=args.batch_size)
        print("[generate] meta:", json.dumps(gen_meta), flush=True)
    if args.stage in ("all", "translate"):
        translate(work, args.conds, batch_size=args.translate_batch_size)
    if args.stage in ("all", "score"):
        res = score(sources, work, args.conds, gen_model=args.model,
                    resamples=args.resamples, bootstrap_seed=args.bootstrap_seed)
        if gen_meta is not None:
            res["generation"] = gen_meta
        md = render_md(res)
        if args.out:
            Path(args.out + ".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
            Path(args.out + ".md").write_text(md, encoding="utf-8")
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
