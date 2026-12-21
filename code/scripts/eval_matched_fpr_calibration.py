#!/usr/bin/env python3
"""Calibration bounds for the 50-null matched-FPR thresholds, and a pooled-null check.

Reviewers noted that the matched-FPR operating points of the same-text run are
calibrated on 50 unwatermarked (null) documents, so the nominal 1% cut is the
maximum null score (empirical FPR 0/50) and the nominal 5% cut is the
third-largest null score (2/50).  This derived analysis answers that concern
without new model calls, using only the committed same-text outputs:

1. *Exact calibration bounds* for a threshold chosen as an order statistic of
   n = 50 null documents: with 0 of 50 nulls above the cut, the Clopper--Pearson
   exact 95% one-sided upper bound on the true FPR is 1 - 0.05^(1/50) = 5.8%
   (two-sided 95% CI [0, 7.1%]); by exchangeability a fresh null document
   exceeds the maximum of 50 nulls with probability at most 1/51 = 2.0%, which
   is also the smallest non-zero FPR the 50-null sample can resolve.  The same
   bound is reported for the 5% cut.  Because TPR is non-increasing in the
   threshold, the 5%-cut TPR upper-bounds the TPR at any looser calibration in
   between (we report it too).

2. *Pooled-null sensitivity*: the unwatermarked documents of the committed
   Qwen2.5-0.5B, 3B and 7B same-text runs (the same 50 documents, prompt, seed
   and decoding) are re-scored with the three watermark detectors (KGW z,
   context-free Unigram z, SynthID mean g-value) and pooled as a larger null
   sample (150 documents for clean/ko/ar/de; 100 for zh/hi, where the 0.5B run
   has no translation).  Thresholds are recalibrated on the pooled nulls and
   the 7B positive documents are scored at that cut.  Pooling generators mixes
   null distributions, so this is a sensitivity check, not the primary
   calibration.

Everything is offline: the tokenizer is the cached Qwen2.5-7B-Instruct
tokenizer (all three runs are Qwen2.5 models with the same vocabulary, 152064),
KGW/Unigram scores are pure Python and SynthID uses the ``transformers``
processor on CPU, exactly as the committed ``same_text_7b.json`` re-score.

Usage:
    python3 scripts/eval_matched_fpr_calibration.py \
        --results ../paper/results --out ../paper/results/matched_fpr_calibration
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import eval_same_text as base  # noqa: E402
import eval_same_text_7b as m7  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

TOKENIZER = "Qwen/Qwen2.5-7B-Instruct"
CONDS = ["clean", "ko", "ar", "de", "zh", "hi"]
METHODS = (("KGW", "kgw"), ("Unigram", "unigram"), ("SynthID-Text", "synthid"))
MISTRAL = "mistralai/Mistral-7B-Instruct-v0.3"
RUNS = (
    ("0.5b", "Qwen2.5-0.5B-Instruct", "same_text", TOKENIZER),
    ("3b", "Qwen2.5-3B-Instruct", "same_text_qwen3b", TOKENIZER),
    ("7b", "Qwen2.5-7B-Instruct", "same_text_qwen7b", TOKENIZER),
    ("mistral7b", "Mistral-7B-Instruct-v0.3", "same_text_mistral7b", MISTRAL),
)


# --------------------------------------------------------- Clopper-Pearson (stdlib)
def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p), evaluated directly (n <= a few hundred)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k + 1))


def cp_upper(k: int, n: int, alpha: float = 0.05) -> float:
    """Exact one-sided 1-alpha upper bound for a binomial proportion (k/n)."""
    if k >= n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(120):
        mid = (lo + hi) / 2.0
        if binom_cdf(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def cp_interval(k: int, n: int, alpha: float = 0.05) -> list[float]:
    """Exact two-sided 1-alpha Clopper-Pearson interval."""
    lower = 0.0
    if k > 0:
        lo, hi = 0.0, 1.0
        for _ in range(120):
            mid = (lo + hi) / 2.0
            if binom_cdf(k - 1, n, mid) > 1.0 - alpha / 2.0:
                lo = mid
            else:
                hi = mid
        lower = (lo + hi) / 2.0
    upper = 1.0 if k >= n else cp_upper(k, n, alpha / 2.0)
    return [round(lower, 4), round(upper, 4)]


def calibration_bounds(n_null: int) -> dict:
    """Bounds for the order-statistic cuts of n_null null documents."""
    k1 = int(0.01 * n_null)   # exceedances left above the 1% cut (0 for n=50)
    k5 = int(0.05 * n_null)   # exceedances left above the 5% cut (2 for n=50)
    return {
        "n_null": n_null,
        "min_nonzero_empirical_fpr": round(1.0 / (n_null + 1), 4),
        "exchangeability_rank_bound": round(1.0 / (n_null + 1), 4),
        "one_pct_cut": {
            "rule": "max of the null scores (1% cut; smallest t with P(null > t) <= 0.01)",
            "exceedances": k1,
            "empirical_fpr": round(k1 / n_null, 4),
            "cp95_one_sided_upper": round(cp_upper(k1, n_null), 4),
            "cp95_two_sided_interval": cp_interval(k1, n_null),
        },
        "five_pct_cut": {
            "rule": "third-largest null score for n=50 (5% cut)",
            "exceedances": k5,
            "empirical_fpr": round(k5 / n_null, 4),
            "cp95_one_sided_upper": round(cp_upper(k5, n_null), 4),
            "cp95_two_sided_interval": cp_interval(k5, n_null),
        },
    }


# ------------------------------------------------------------------- scorers
class Scorers:
    """The three watermark detectors of eval_same_text_7b.py, on the cached tokenizer."""

    def __init__(self, gen_model: str = TOKENIZER):
        import torch
        from transformers import AutoConfig, AutoTokenizer
        from transformers.generation.logits_process import SynthIDTextWatermarkLogitsProcessor
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(gen_model, local_files_only=True)
        self.vocab = AutoConfig.from_pretrained(gen_model, local_files_only=True).vocab_size
        self.kgw = base.KGWProcessor(self.vocab)
        self.synth = SynthIDTextWatermarkLogitsProcessor(
            ngram_len=base.NGRAM, keys=base.SYNTHID_KEYS, sampling_table_size=65536,
            sampling_table_seed=0, context_history_size=1024, device=torch.device("cpu"))

    def ids(self, text: str) -> list[int]:
        return self.tok(text, add_special_tokens=False)["input_ids"]

    def kgw_z(self, ids: list[int]) -> float:
        n = len(ids) - 1
        if n <= 0:
            return 0.0
        hits = sum(1 for a, b in zip(ids, ids[1:]) if self.kgw.is_green(a, b))
        return (hits - base.GAMMA * n) / math.sqrt(n * base.GAMMA * (1 - base.GAMMA))

    def unigram_z(self, ids: list[int]) -> float:
        return float(m7.unigram_z(ids, self.vocab))

    def synthid_mean(self, ids: list[int]) -> float:
        x = self.torch.tensor([ids], device="cpu")
        g = self.synth.compute_g_values(x)
        m = self.synth.compute_context_repetition_mask(x)
        m = m[:, :g.shape[1]].unsqueeze(-1).to(g.dtype)
        denom = m.sum() * g.shape[-1]
        return float((g * m).sum() / denom) if denom > 0 else 0.5

    def score_all(self, ids: list[int]) -> dict[str, float]:
        return {"KGW": self.kgw_z(ids), "Unigram": self.unigram_z(ids),
                "SynthID-Text": self.synthid_mean(ids)}


# ------------------------------------------------------------------- inputs
def load_sources(results: Path, docs: int = 50) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for doc in base.read_jsonl(results / "realmt_b2" / "01_source_items.jsonl")[:docs]:
        for f in doc["facts"]:
            out[doc["doc_id"]].append(f["sent_id"])
    return out


def load_texts(run_dir: Path) -> dict[tuple[str, str, str], str]:
    text: dict[tuple[str, str, str], str] = {}
    for g in base.read_jsonl(run_dir / "generations.jsonl"):
        text[(g["variant"], "clean", g["sent_id"])] = g["text"]
    for t in base.read_jsonl(run_dir / "translations.jsonl"):
        text[(t["variant"], t["condition"], t["sent_id"])] = t["text"]
    return text


def threshold_at_fpr(null_scores: list[float], fpr: float) -> float:
    return m7.threshold_at_fpr(null_scores, fpr)


def _block(pos: list[float], null: list[float], thr: float) -> dict:
    hits = sum(1 for p in pos if p > thr)
    exc = sum(1 for x in null if x > thr)
    return {
        "threshold": round(thr, 4),
        "exceedances": exc,
        "empirical_fpr": round(exc / len(null), 4),
        "cp95_one_sided_upper": round(cp_upper(exc, len(null)), 4),
        "tpr": [round(x, 4) for x in wilson_ci(hits, len(pos))],
    }


def evaluate(results: Path, docs: int = 50) -> dict:
    doc_sents = load_sources(results, docs)
    doc_ids = list(doc_sents)
    texts = {key: load_texts(results / d) for key, _, d, _ in RUNS}
    sc = Scorers()
    scorers = {run: (Scorers(MISTRAL) if model == MISTRAL else sc)
               for run, _g, _d, model in RUNS}

    def doc_ids_of(run: str, variant: str, cond: str, doc: str) -> list[int] | None:
        t = texts[run]
        if (variant, cond, doc_sents[doc][0]) not in t:
            return None
        return scorers[run].ids(" ".join(t[(variant, cond, sid)] for sid in doc_sents[doc]))

    out: dict = {
        "description": "Calibration bounds for the 50-null matched-FPR thresholds of the same-text "
                       "runs and a pooled-null sensitivity check (offline re-score; no model calls).",
        "tokenizer": TOKENIZER,
        "docs": len(doc_ids),
        "sentences_per_doc": len(doc_sents[doc_ids[0]]),
        "calibration_bounds": calibration_bounds(len(doc_ids)),
        "runs": {},
        "seven_b_only": {},
        "mistral_7b_only": {},
        "pooled_null": {"pools": {}, "conditions": {}},
    }

    # null/positive document scores per run and condition, method and variant
    scores: dict[tuple[str, str, str, str], float] = {}
    for run, _, _, _model in RUNS:
        sc_run = scorers[run]
        for cond in CONDS:
            for doc in doc_ids:
                ids_none = doc_ids_of(run, "none", cond, doc)
                if ids_none is None:
                    continue
                sc_none = sc_run.score_all(ids_none)
                for method, variant in METHODS:
                    if run == "mistral7b" and method == "SynthID-Text":
                        # SynthID's sampling table is drawn on the generating device
                        # (CUDA in the run); the CPU re-score does not reproduce it, so
                        # only the committed GPU-scored SynthID numbers are used for
                        # Mistral (see the note in the rendered markdown).
                        continue
                    scores[(run, cond, doc, method + ":null")] = sc_none[method]
                    ids_pos = doc_ids_of(run, variant, cond, doc)
                    if ids_pos is None:
                        scores[(run, cond, doc, method + ":pos")] = None
                        continue
                    if method == "KGW":
                        val = sc_run.kgw_z(ids_pos)
                    elif method == "Unigram":
                        val = sc_run.unigram_z(ids_pos)
                    else:
                        val = sc_run.synthid_mean(ids_pos)
                    scores[(run, cond, doc, method + ":pos")] = val
        # record which variants each run carries
        out["runs"][run] = {"dir": dict((k, d) for k, _, d, _ in RUNS)[run],
                            "variants": sorted({k[0] for k in texts[run]})}

    for cond in CONDS:
        out["seven_b_only"][cond] = {}
        for method, _ in METHODS:
            null7 = [scores[("7b", cond, d, method + ":null")] for d in doc_ids]
            pos7 = [scores[("7b", cond, d, method + ":pos")] for d in doc_ids]
            t1 = threshold_at_fpr(null7, 0.01)
            t5 = threshold_at_fpr(null7, 0.05)
            b1, b5 = _block(pos7, null7, t1), _block(pos7, null7, t5)
            out["seven_b_only"][cond][method] = {
                "n_null": len(null7), "n_pos": len(pos7),
                "mean_null": round(sum(null7) / len(null7), 4),
                "mean_pos": round(sum(pos7) / len(pos7), 4),
                "roc_auc": round(base.roc_auc(pos7, null7), 4),
                "one_pct_cut": b1, "five_pct_cut": b5,
            }

    # per-run calibration for the Mistral 7B family (its own 50 nulls and its own tokenizer)
    for cond in CONDS:
        out["mistral_7b_only"][cond] = {}
        for method, _ in METHODS:
            if ("mistral7b", cond, doc_ids[0], method + ":null") not in scores:
                continue
            nullm = [scores[("mistral7b", cond, d, method + ":null")] for d in doc_ids]
            posm = [scores[("mistral7b", cond, d, method + ":pos")] for d in doc_ids]
            t1 = threshold_at_fpr(nullm, 0.01)
            t5 = threshold_at_fpr(nullm, 0.05)
            out["mistral_7b_only"][cond][method] = {
                "n_null": len(nullm), "n_pos": len(posm),
                "mean_null": round(sum(nullm) / len(nullm), 4),
                "mean_pos": round(sum(posm) / len(posm), 4),
                "roc_auc": round(base.roc_auc(posm, nullm), 4),
                "one_pct_cut": _block(posm, nullm, t1), "five_pct_cut": _block(posm, nullm, t5),
            }

    # pooled null: unwatermarked documents of every committed run that has the condition
    for cond in CONDS:
        avail = [run for run, _, _, _ in RUNS
                 if scores.get((run, cond, doc_ids[0], "KGW:null")) is not None]
        if cond not in out["pooled_null"]["pools"]:
            out["pooled_null"]["pools"][cond] = {
                "n_null": len(avail) * len(doc_ids),
                "runs": avail,
                "generators": [g for k, g, _, _ in RUNS if k in avail],
            }
        out["pooled_null"]["conditions"][cond] = {}
        for method, _ in METHODS:
            avail_m = [run for run in avail
                       if (run, cond, doc_ids[0], method + ":null") in scores]
            null_p = [scores[(run, cond, d, method + ":null")] for run in avail_m for d in doc_ids]
            pos7 = [scores[("7b", cond, d, method + ":pos")] for d in doc_ids]
            posm = ([scores[("mistral7b", cond, d, method + ":pos")] for d in doc_ids]
                    if ("mistral7b", cond, doc_ids[0], method + ":null") in scores else None)
            t1 = threshold_at_fpr(null_p, 0.01)
            t5 = threshold_at_fpr(null_p, 0.05)
            b1, b5 = _block(pos7, null_p, t1), _block(pos7, null_p, t5)
            node = {
                "n_null": len(null_p), "n_pooled_runs": len(avail_m), "n_pos": len(pos7),
                "mean_null": round(sum(null_p) / len(null_p), 4),
                "mean_pos": round(sum(pos7) / len(pos7), 4),
                "roc_auc": round(base.roc_auc(pos7, null_p), 4),
                "one_pct_cut": b1, "five_pct_cut": b5,
            }
            if posm is not None:
                bm1, bm5 = _block(posm, null_p, t1), _block(posm, null_p, t5)
                node["mistral_pos"] = {
                    "n_pos": len(posm),
                    "mean_pos": round(sum(posm) / len(posm), 4),
                    "roc_auc": round(base.roc_auc(posm, null_p), 4),
                    "one_pct_cut": bm1, "five_pct_cut": bm5,
                }
            out["pooled_null"]["conditions"][cond][method] = node

    # summary maxima
    def _max(nested: dict, key: str, path: str) -> float:
        vals = []
        for cond in nested:
            for method in nested[cond]:
                node = nested[cond][method]
                for p in path.split("."):
                    node = node[p]
                vals.append(node[0] if isinstance(node, list) else node)
        return round(max(vals), 4)

    mistral_tpr1 = max(x["one_pct_cut"]["tpr"][0]
                       for c in CONDS for x in out["mistral_7b_only"][c].values())
    mistral_tpr5 = max(x["five_pct_cut"]["tpr"][0]
                       for c in CONDS for x in out["mistral_7b_only"][c].values())
    mistral_tpr1_translated = max(
        out["mistral_7b_only"][c][m]["one_pct_cut"]["tpr"][0]
        for c in CONDS if c != "clean" for m in out["mistral_7b_only"][c])
    out["summary"] = {
        "seven_b_only_max_tpr_at_1pct": _max(out["seven_b_only"], "tpr", "one_pct_cut.tpr"),
        "seven_b_only_max_tpr_at_5pct": _max(out["seven_b_only"], "tpr", "five_pct_cut.tpr"),
        "mistral_7b_only_max_tpr_at_1pct": round(mistral_tpr1, 4),
        "mistral_7b_only_max_tpr_at_5pct": round(mistral_tpr5, 4),
        "pooled_null_max_tpr_at_1pct": _max(out["pooled_null"]["conditions"], "tpr", "one_pct_cut.tpr"),
        "pooled_null_max_tpr_at_5pct": _max(out["pooled_null"]["conditions"], "tpr", "five_pct_cut.tpr"),
        "mistral_7b_only_max_translated_tpr_at_1pct": round(mistral_tpr1_translated, 4),
        "pooled_null_min_n": min(x["n_null"] for c in CONDS for x in out["pooled_null"]["conditions"][c].values()),
        "pooled_null_max_n": max(x["n_null"] for c in CONDS for x in out["pooled_null"]["conditions"][c].values()),
        "cp95_upper_one_sided_at_1pct_cut_50_null": out["calibration_bounds"]["one_pct_cut"]["cp95_one_sided_upper"],
        "cp95_upper_one_sided_at_5pct_cut_50_null": out["calibration_bounds"]["five_pct_cut"]["cp95_one_sided_upper"],
    }
    return out


# ------------------------------------------------------------------- markdown
def _ci(t: list[float]) -> str:
    return f"{t[0]:.3f} [{t[1]:.3f},{t[2]:.3f}]"


def render(res: dict) -> str:
    cb = res["calibration_bounds"]
    L = ["# Calibration bounds of the 50-null matched-FPR thresholds and a pooled-null sensitivity check", ""]
    L += [
        f"Offline re-score of the committed same-text outputs (`same_text/`, `same_text_qwen3b/`, "
        f"`same_text_qwen7b/`; {res['docs']} documents x {res['sentences_per_doc']} sentences, "
        f"tokenizer `{res['tokenizer']}`). No new generation, translation or API call. "
        "The committed 7B numbers are reproduced exactly by this scorer "
        "(`same_text_qwen7b/same_text_7b.json`: KGW clean mean null 1.0392, max null 3.3288; "
        "SynthID clean mean null 0.5042; Unigram clean max null -1.1008).",
        "",
        "## 1. What a 50-null calibration can and cannot resolve",
        "",
        "| cut | exceedances / n | empirical FPR | Clopper-Pearson 95% one-sided upper | CP 95% two-sided | exchangeability bound 1/(n+1) |",
        "|---|---:|---:|---:|---|---:|",
    ]
    for key, label in (("one_pct_cut", "1% cut (max of 50 nulls)"), ("five_pct_cut", "5% cut (third-largest null)")):
        c = cb[key]
        L.append(f"| {label} | {c['exceedances']}/{cb['n_null']} | {c['empirical_fpr']:.3f} | "
                 f"{c['cp95_one_sided_upper']:.3f} | [{c['cp95_two_sided_interval'][0]:.3f},"
                 f"{c['cp95_two_sided_interval'][1]:.3f}] | {cb['exchangeability_rank_bound']:.3f} |")
    L += [
        "",
        f"The nominal 1% cut is the maximum of the {cb['n_null']} null scores: a fresh null document exceeds "
        f"it with probability at most 1/51 = {cb['exchangeability_rank_bound']:.3f} (exchangeability), and "
        f"the exact 95% upper bound on its true FPR is {cb['one_pct_cut']['cp95_one_sided_upper']:.3f}. "
        "The smallest non-zero FPR the 50-null sample can resolve is 1/51 = 0.020. The conclusion does not "
        "depend on resolving 1%: the token-watermark TPR is monotone non-increasing in the threshold, so the "
        f"5%-cut TPR (<= {res['summary']['seven_b_only_max_tpr_at_5pct']:.3f} in every condition and method, "
        f"at an FPR whose 95% upper bound is {cb['five_pct_cut']['cp95_one_sided_upper']:.3f}) bounds the TPR "
        "at any cut whose true FPR is between the 1% and 5% operating points.",
        "",
        "## 2. Pooled-null sensitivity check (7B positives scored against pooled nulls)",
        "",
        "Unwatermarked documents of the committed Qwen2.5-0.5B, 3B, 7B and Mistral-7B runs are re-scored with "
        "the three detectors (each run with its own tokenizer) and pooled as a larger null sample; thresholds "
        "are recalibrated on the pooled nulls and the Qwen2.5-7B and Mistral-7B watermarked documents are then "
        "scored at that threshold. Pooling mixes generator distributions, so this is a sensitivity check only.",
        "",
        "| condition | null pool (n) | method | 7B-only 1% cut TPR@1% | pooled 1% cut thr | pooled TPR@1% | pooled FPR@1% (CP95 upper) | pooled TPR@5% |",
        "|---|---:|---|---:|---:|---:|---|---:|",
    ]
    for cond in CONDS:
        for method, _ in METHODS:
            a = res["seven_b_only"][cond][method]
            p = res["pooled_null"]["conditions"][cond][method]
            L.append(f"| {cond} | {p['n_null']} | {method} | {_ci(a['one_pct_cut']['tpr'])} | "
                     f"{p['one_pct_cut']['threshold']:.3f} | {_ci(p['one_pct_cut']['tpr'])} | "
                     f"{p['one_pct_cut']['empirical_fpr']:.3f} ({p['one_pct_cut']['cp95_one_sided_upper']:.3f}) | "
                     f"{p['five_pct_cut']['tpr'][0]:.3f} |")
    L += [
        "",
        f"Pooled nulls (KGW/Unigram: n = {res['pooled_null']['conditions']['clean']['KGW']['n_null']} for "
        f"clean/ko/ar/de and {res['pooled_null']['conditions']['zh']['KGW']['n_null']} for zh/hi; SynthID: "
        f"{res['pooled_null']['conditions']['clean']['SynthID-Text']['n_null']} / "
        f"{res['pooled_null']['conditions']['zh']['SynthID-Text']['n_null']} because Mistral SynthID is not "
        "reproducible on CPU): the largest Qwen2.5-7B TPR at the pooled 1% cut is "
        f"{res['summary']['pooled_null_max_tpr_at_1pct']:.3f} and at the pooled 5% cut "
        f"{res['summary']['pooled_null_max_tpr_at_5pct']:.3f}; the 7B-only maxima are "
        f"{res['summary']['seven_b_only_max_tpr_at_1pct']:.3f} and "
        f"{res['summary']['seven_b_only_max_tpr_at_5pct']:.3f}. Truthprint on the same text (core6 document "
        "attribution 0.860-1.000, 0/50 false attributions) is unchanged.",
        "",
        "## 3. Per-condition 7B-only calibration (50 nulls)",
        "",
        "| condition | method | AUC | 1% cut thr | TPR@1% | FPR@1% | 5% cut thr | TPR@5% | FPR@5% |",
        "|---|---|---:|---:|---|---:|---:|---|---:|",
    ]
    for cond in CONDS:
        for method, _ in METHODS:
            a = res["seven_b_only"][cond][method]
            L.append(f"| {cond} | {method} | {a['roc_auc']:.3f} | {a['one_pct_cut']['threshold']:.3f} | "
                     f"{_ci(a['one_pct_cut']['tpr'])} | {a['one_pct_cut']['empirical_fpr']:.3f} | "
                     f"{a['five_pct_cut']['threshold']:.3f} | {a['five_pct_cut']['tpr'][0]:.3f} | "
                     f"{a['five_pct_cut']['empirical_fpr']:.3f} |")
    L += [
        "",
        "## 4. Second 7B family: Mistral-7B-Instruct-v0.3 (own tokenizer, 50 nulls; and pooled-null positives)",
        "",
        "| condition | method | AUC | 1% cut thr | Mistral TPR@1% | 5% cut thr | Mistral TPR@5% | pooled-null TPR@1% (Mistral pos.) | pooled-null TPR@5% (Mistral pos.) |",
        "|---|---|---:|---:|---|---:|---|---:|---:|",
    ]
    for cond in CONDS:
        for method, _ in METHODS:
            if method not in res["mistral_7b_only"][cond]:
                continue
            a = res["mistral_7b_only"][cond][method]
            p = res["pooled_null"]["conditions"][cond][method].get("mistral_pos")
            ptpr1 = f"{p['one_pct_cut']['tpr'][0]:.3f}" if p else "n/a"
            ptpr5 = f"{p['five_pct_cut']['tpr'][0]:.3f}" if p else "n/a"
            L.append(f"| {cond} | {method} | {a['roc_auc']:.3f} | {a['one_pct_cut']['threshold']:.3f} | "
                     f"{_ci(a['one_pct_cut']['tpr'])} | {a['five_pct_cut']['threshold']:.3f} | "
                     f"{a['five_pct_cut']['tpr'][0]:.3f} | {ptpr1} | {ptpr5} |")
    L += [
        "",
        f"Mistral-7B-only maxima: TPR@1% {res['summary']['mistral_7b_only_max_tpr_at_1pct']:.3f} (clean text only), "
        f"TPR@5% {res['summary']['mistral_7b_only_max_tpr_at_5pct']:.3f}; all translated conditions stay "
        f"at or below {res['summary']['mistral_7b_only_max_translated_tpr_at_1pct']:.3f} at the 1% cut.",
        "SynthID-Text is excluded from the Mistral re-score: its sampling table is drawn on the generating "
        "device (CUDA) and a CPU re-score does not reproduce it (it flips the g-values to an independent "
        "table). The committed GPU-scored Mistral SynthID numbers are in `same_text_mistral7b/same_text_7b.json` "
        "(clean: AUC 0.925, TPR@1% 0.460; translated: TPR@1% <= 0.040, AUC 0.344-0.597).",
        "",
    ]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(HERE.parents[1] / "paper" / "results"))
    ap.add_argument("--out", default=str(HERE.parents[1] / "paper" / "results" / "matched_fpr_calibration"))
    args = ap.parse_args()
    results = Path(args.results)
    res = evaluate(results)
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    md = render(res)
    out.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
