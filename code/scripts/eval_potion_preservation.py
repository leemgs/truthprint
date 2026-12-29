#!/usr/bin/env python3
"""R30 T2-2/T2-3/T1-3 embedding preservation — potion-multilingual-128M cosine.

Static multilingual embeddings (``minishlab/potion-multilingual-128M``, MIT; model2vec
distilled from BAAI/bge-m3): mean-pooled token embeddings, L2-normalised, cosine
reported; *preserved* = cosine >= 0.80 (pre-registered, SEMANTIC_PRESERVATION_PREREGISTRATION.md §1).

The model is loaded directly from its ``model.safetensors`` (512,361,560 B, fp32
500,353 x 256) plus ``tokenizer.json`` because the model2vec wrapper exceeded the
sandbox memory cap; the arithmetic is the documented model2vec forward pass
(tokenizer -> mean pooling -> L2 normalisation).

Computes cosine for
  * translations (source EN vs translated text): Wikipedia all present translations
    (4 languages, 3,760), open-domain all 480, closed-domain 100/lang sample (400)
    + full 3,200 as reference, TPH 50;
  * back-translation round trips (source EN vs back-translated EN): all 2,130 pairs
    of the roundtrip file (also saved per pair for nllb_roundtrip_realdoc.json);
  * paraphrase operators on the 4,400 pre-registered pairs (calibration of the
    embedding threshold on benign/adaptive/altering edits).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import r30_data as rd  # noqa: E402

OUT_DEFAULT = REPO / "paper" / "results" / "potion_preservation"
CKPT_DEFAULT = Path(os.environ.get("R30_CKPT_DIR", ".r30_ckpt"))
POTION_DIR = glob.glob(os.path.expanduser(
    "~/.cache/huggingface/hub/models--minishlab--potion-multilingual-128M/snapshots/*"))[0]


def _wci(k: int, n: int) -> dict:
    from truthprint.stats import wilson_ci
    p, lo, hi = wilson_ci(k, n)
    return {"hits": k, "n": n, "rate": round(p, 6), "wilson_lo": round(lo, 6), "wilson_hi": round(hi, 6)}


class PotionEmbedder:
    def __init__(self):
        import numpy as np
        from tokenizers import Tokenizer
        from safetensors.numpy import load_file
        self.np = np
        self.tok = Tokenizer.from_file(os.path.join(POTION_DIR, "tokenizer.json"))
        self.W = load_file(os.path.join(POTION_DIR, "model.safetensors"))["embeddings"]
        self.dim = self.W.shape[1]

    def encode(self, texts, batch=256):
        np = self.np
        out = np.empty((len(texts), self.dim), dtype=np.float32)
        for i in range(0, len(texts), batch):
            chunk = texts[i:i + batch]
            encs = self.tok.encode_batch(chunk)
            for j, e in enumerate(encs):
                ids = e.ids
                if not ids:
                    out[i + j] = 0.0
                    continue
                v = np.zeros(self.dim, dtype=np.float32)
                for k in ids:
                    v += self.W[k]
                v /= len(ids)
                nrm = float(np.linalg.norm(v))
                out[i + j] = v / (nrm if nrm > 0 else 1.0)
        return out


def _stats(cos: list[float]) -> dict:
    if not cos:
        return {"n": 0}
    cs = sorted(cos)
    n = len(cos)
    ge = sum(1 for c in cos if c >= 0.80)
    return {"n": n, "mean": round(sum(cos) / n, 4), "median": round(cs[n // 2], 4),
            "min": round(cs[0], 4), "max": round(cs[-1], 4),
            "ge_0.80": _wci(ge, n)}


def run(out: Path, ckpt_dir: Path) -> int:
    emb = PotionEmbedder()
    np = emb.np
    res = {
        "experiment": "R30 T2-2/T2-3 embedding preservation — potion-multilingual-128M cosine",
        "protocol": "paper/results/SEMANTIC_PRESERVATION_PREREGISTRATION.md §1, §5, §6",
        "model": {
            "repo": "minishlab/potion-multilingual-128M", "licence": "MIT",
            "weights": "model.safetensors 512,361,560 B fp32 (500,353 x 256), loaded directly",
            "pooling": "mean token embedding, L2-normalised, cosine",
        },
        "definition": {"preserved": "cosine >= 0.80 (pre-registered)"},
        "translations": {},
        "translations_per_pair": {},
        "roundtrip_cosine": {},
        "roundtrip_stats": {},
        "paraphrase": {},
    }

    # ---------------- translations -----------------------------------------
    def add_translation_group(ds, lang, pairs, keep_pairs=True):
        if not pairs:
            return
        texts = [p["source"] for p in pairs] + [p["translation"] for p in pairs]
        E = emb.encode(texts)
        n = len(pairs)
        cos = [float(np.dot(E[i], E[n + i])) for i in range(n)]
        res["translations"].setdefault(ds, {})[lang] = _stats(cos)
        if keep_pairs:
            res["translations_per_pair"][ds] = {
                f"{lang}|{p['id']}": round(c, 5) for p, c in zip(pairs, cos)}

    # Wikipedia sample (pre-registered 100/lang) and all present translations (reference)
    ws = rd.wiki_pairs()
    wa = rd.wiki_pairs_all()
    for lang in rd.LANGS:
        add_translation_group("wiki_sample", lang, ws[lang])
        add_translation_group("wiki_all", lang, wa[lang], keep_pairs=False)
    od = rd.od_pairs()
    for lang in rd.LANGS:
        add_translation_group("od_all", lang, od[lang])
    closed, _ = rd.closed_pairs()
    for lang in rd.LANGS:
        add_translation_group("closed_sample", lang, closed[lang])
    # closed full population (reference)
    allc, _ = rd.closed_pairs(per_lang=800)
    for lang in rd.LANGS:
        add_translation_group("closed_all", lang, allc[lang], keep_pairs=False)
    tph = rd.tph_items()
    # tph translations come from open-domain per sentence id? use sheets directly
    for lang in rd.LANGS:
        add_translation_group("tph", lang, [t for t in tph if t["lang"] == lang])

    for ds, groups in [("wiki_sample", ws), ("od_all", od), ("closed_sample", closed),
                       ("tph", {l: [t for t in tph if t["lang"] == l] for l in rd.LANGS})]:
        pairs_all = [p for lang in rd.LANGS for p in groups.get(lang, [])]
        texts = [p["source"] for p in pairs_all] + [p["translation"] for p in pairs_all]
        E = emb.encode(texts)
        n = len(pairs_all)
        cos = [float(np.dot(E[i], E[n + i])) for i in range(n)]
        res["translations"][ds]["pooled"] = _stats(cos)
    # pooled for the all-population references
    for ds, groups in [("wiki_all", wa), ("closed_all", allc)]:
        pairs_all = [p for lang in rd.LANGS for p in groups.get(lang, [])]
        texts = [p["source"] for p in pairs_all] + [p["translation"] for p in pairs_all]
        E = emb.encode(texts)
        n = len(pairs_all)
        cos = [float(np.dot(E[i], E[n + i])) for i in range(n)]
        res["translations"][ds]["pooled"] = _stats(cos)

    # ---------------- round trip -------------------------------------------
    import eval_backtranslation_roundtrip as R  # noqa: E402
    mt_done = R.load_ckpt(ckpt_dir / "roundtrip_mt.jsonl")
    ritems = R.all_roundtrip_items(mt_done)
    E = emb.encode([it["source"] for it in ritems] + [it["back_translation"] for it in ritems])
    n = len(ritems)
    for i, it in enumerate(ritems):
        c = float(np.dot(E[i], E[n + i]))
        res["roundtrip_cosine"][f"{it['dataset']}|{it['lang']}|{it['id']}"] = round(c, 5)
    for ds in ["wiki", "od", "closed", "tph", "closed_rt"]:
        its = [it for it in ritems if it["dataset"] == ds]
        for lang in ["ko", "zh", "de", "ar"]:
            sub = [it for it in its if it["lang"] == lang]
            if sub:
                cs = [res["roundtrip_cosine"][f"{it['dataset']}|{it['lang']}|{it['id']}"] for it in sub]
                res["roundtrip_stats"].setdefault(ds, {})[lang] = _stats(cs)
        if ds == "closed_rt":
            cs = [res["roundtrip_cosine"][f"{it['dataset']}|{it['lang']}|{it['id']}"] for it in its]
            res["roundtrip_stats"][ds]["ko"] = _stats(cs)
        cs = [res["roundtrip_cosine"][f"{it['dataset']}|{it['lang']}|{it['id']}"] for it in its]
        res["roundtrip_stats"].setdefault(ds, {})["pooled"] = _stats(cs)

    # ---------------- paraphrase -------------------------------------------
    sample = rd.paraphrase_sample()
    for op, info in sample["operators"].items():
        pairs = info["pairs"]
        E = emb.encode([p["ref"] for p in pairs] + [p["text"] for p in pairs])
        m = len(pairs)
        cos = [float(np.dot(E[i], E[m + i])) for i in range(m)]
        res["paraphrase"][op] = {"mode": info["mode"], **_stats(cos)}

    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    out.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return 0


def render_md(r: dict) -> str:
    L = [
        "# R30 embedding preservation — potion-multilingual-128M cosine",
        "",
        "Static multilingual embeddings (`minishlab/potion-multilingual-128M`, MIT; mean-pooled token",
        "embeddings, L2-normalised). *Preserved* = cosine >= 0.80 (pre-registered).",
        "",
        "## Translations (source EN vs translated text)",
        "",
        "| population | lang | n | mean | median | cos>=0.80 [Wilson] |",
        "|---|---|---:|---:|---:|---|",
    ]
    for ds in ["wiki_sample", "wiki_all", "od_all", "closed_sample", "closed_all", "tph"]:
        for lang in ["ko", "zh", "de", "ar", "pooled"]:
            v = r["translations"].get(ds, {}).get(lang)
            if not v:
                continue
            g = v["ge_0.80"]
            L.append(f"| {ds} | {lang} | {v['n']} | {v['mean']:.3f} | {v['median']:.3f} | "
                     f"{g['rate']:.3f} ({g['hits']}/{g['n']}) |")
    L += [
        "",
        "## Back-translation round trip (source EN vs back-translated EN)",
        "",
        "| population | lang | n | mean | median | cos>=0.80 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for ds in ["wiki", "od", "closed", "tph", "closed_rt"]:
        for lang in ["ko", "zh", "de", "ar", "pooled"]:
            v = r["roundtrip_stats"].get(ds, {}).get(lang)
            if not v:
                continue
            L.append(f"| {ds} | {lang} | {v['n']} | {v['mean']:.3f} | {v['median']:.3f} | {v['ge_0.80']['rate']:.3f} |")
    L += [
        "",
        "## Paraphrase operators (calibration; embedding cosine of the 4,400 pre-registered pairs)",
        "",
        "| operator | mode | n | mean cosine | median | cos>=0.80 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for op, v in r["paraphrase"].items():
        L.append(f"| {op} | {v['mode']} | {v['n']} | {v['mean']:.3f} | {v['median']:.3f} | {v['ge_0.80']['rate']:.3f} |")
    L += [
        "",
        "Reading: cosine embedding similarity is a soft signal — it stays high under single-field altering",
        "edits (see the `alter` row) and under negation, so an embedding threshold cannot replace the typed",
        "contract; on translations the cosine is high where meaning survives but says nothing about whether",
        "the closed-lexicon extractor recovers the record.",
        "",
        "Reproduce: `python3 code/scripts/eval_potion_preservation.py` (needs `tokenizers`, `numpy`, `safetensors` and the cached potion model).",
        "",
    ]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument("--ckpt-dir", default=str(CKPT_DEFAULT))
    args = ap.parse_args()
    return run(Path(args.out), Path(args.ckpt_dir))


if __name__ == "__main__":
    raise SystemExit(main())
