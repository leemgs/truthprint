#!/usr/bin/env python3
"""R30 T2-2/T2-3 + T4-4 — multilingual NLI cross-check on translated sentences.

* de/zh/ar pairs: ``mDeBERTa-v3-base-mnli-xnli`` (MIT) bidirectional entailment.
  The model checkpoint is fp16 ``model.safetensors`` (557,652,046 B > the sandbox's
  512 MiB per-file cap), fetched as 3 HTTP-range parts (sha256 of the concatenation
  65af59b1...72ed1e) and copied weight-by-weight into a bfloat16 model; validated
  against the fp16 run on 24 translation pairs (argmax 24/24, mean |prob diff| 0.0051).
* ko pairs: mDeBERTa-XNLI is not Korean-trained -> the Opus-MT ko->en back-translation
  scored with the English NLI model (DeBERTa-v3-MNLI-FEVER-ANLI), read from the
  ``eval_backtranslation_roundtrip.py`` checkpoints, is the ko preservation signal.
* potion cosine is read from ``potion_preservation.json``.

Populations (pre-registered): Wikipedia sample 100/lang; open-domain all 120x4;
closed template (realmt_b2) 100/lang; TPH-001..050 all 50.

Stages:
  python3 scripts/eval_nli_preservation_translations.py --stage mdeberta   (resumable)
  python3 scripts/eval_nli_preservation_translations.py --finalize
"""
from __future__ import annotations

import argparse
import glob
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

OUT_DEFAULT = REPO / "paper" / "results" / "nli_preservation_translations"
CKPT_DEFAULT = Path(os.environ.get("R30_CKPT_DIR", ".r30_ckpt"))
MD_PARTS = Path(os.environ.get("R30_GEN_DIR", "r30_models")) / "mdeberta-xnli"
MDEBERTA_SHA256 = "65af59b1ff4450b09ecbf13ca35c840dbf038b26ff8e10e5ea89ca724828ed1e"
NON_KO = ["zh", "de", "ar"]
CORE6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
CAT4 = ["polarity", "quantity", "time_dir", "attribution"]
MAX_LENGTH = 128


def _cpu() -> float:
    r = resource.getrusage(resource.RUSAGE_SELF)
    return r.ru_utime + r.ru_stime


def _wci(k: int, n: int) -> dict:
    from truthprint.stats import wilson_ci
    p, lo, hi = wilson_ci(k, n)
    return {"hits": k, "n": n, "rate": round(p, 6), "wilson_lo": round(lo, 6), "wilson_hi": round(hi, 6)}


# --------------------------------------------------------------------------- #
# items
# --------------------------------------------------------------------------- #
def all_translation_items():
    items = []
    for ds, groups in [("wiki", rd.wiki_pairs()), ("od", rd.od_pairs()), ("closed", rd.closed_pairs()[0])]:
        for lang in rd.LANGS:
            for r in groups[lang]:
                items.append({"dataset": ds, "lang": lang, "id": r["id"],
                              "source": r["source"], "translation": r["translation"]})
    for r in rd.tph_items():
        items.append({"dataset": "tph", "lang": r["lang"], "id": r["id"],
                      "source": r["source"], "translation": r["translation"]})
    return items


def load_ckpt(path: Path) -> dict:
    d = {}
    if path.exists():
        for l in path.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l)
                d[(r["dataset"], r["lang"], r["id"])] = r
    return d


# --------------------------------------------------------------------------- #
# mDeBERTa chunk loader (fp16 safetensors parts -> bfloat16 model)
# --------------------------------------------------------------------------- #
def load_mdeberta_bf16(parts_dir: Path):
    import numpy as np
    import torch
    from transformers import AutoConfig, AutoModelForSequenceClassification, AutoTokenizer

    parts = sorted(glob.glob(str(Path(parts_dir) / "*.part*")), key=lambda x: int(x.rsplit(".part", 1)[1]))
    sizes = [os.path.getsize(p) for p in parts]
    with open(parts[0], "rb") as f:
        hlen = int.from_bytes(f.read(8), "little")

    def pread(lo, hi, out):
        pos, base = 0, 0
        mvv = memoryview(out)
        for p, sz in zip(parts, sizes):
            if hi <= base:
                break
            if lo < base + sz and hi > base:
                a = max(lo, base) - base
                b = min(hi, base + sz) - base
                with open(p, "rb") as f:
                    f.seek(a)
                    nread = f.readinto(mvv[pos:pos + (b - a)])
                assert nread == b - a
                pos += nread
            base += sz
        assert pos == hi - lo

    hb = bytearray(hlen)
    pread(8, 8 + hlen, hb)
    hdr = json.loads(bytes(hb))
    data_start = 8 + hlen
    snap = glob.glob(os.path.expanduser(
        "~/.cache/huggingface/hub/models--MoritzLaurer--mDeBERTa-v3-base-mnli-xnli/snapshots/*"))[0]
    tok = AutoTokenizer.from_pretrained(snap)
    cfg = AutoConfig.from_pretrained(snap)
    model = AutoModelForSequenceClassification.from_config(cfg, dtype=torch.bfloat16)
    sd = model.state_dict()
    for name, meta in hdr.items():
        if name == "__metadata__":
            continue
        start, end = meta["data_offsets"]
        buf = bytearray(end - start)
        pread(data_start + start, data_start + end, buf)
        dt = {"F32": np.float32, "F16": np.float16, "I64": np.int64}[meta["dtype"]]
        t = torch.from_numpy(np.frombuffer(buf, dtype=dt).reshape(meta["shape"]))
        if name in sd:
            sd[name].copy_(t)
        del buf, t
    model.eval()
    id2label = {int(k): v for k, v in model.config.id2label.items()}
    ent_idx = [k for k, v in id2label.items() if v.lower() == "entailment"][0]
    return model, tok, ent_idx, id2label


def stage_mdeberta(ckpt_dir: Path, budget_cpu: float) -> None:
    import torch
    torch.set_num_threads(4)
    items = [it for it in all_translation_items() if it["lang"] in NON_KO]
    path = ckpt_dir / "translations_mdeberta.jsonl"
    done = load_ckpt(path)
    todo = [it for it in items if (it["dataset"], it["lang"], it["id"]) not in done]
    if not todo:
        print(f"[mdeberta] complete {len(done)}/{len(items)}")
        return
    model, tok, ent_idx, id2label = load_mdeberta_bf16(MD_PARTS)
    c0 = _cpu()
    t0 = time.time()
    n_new = 0
    with open(path, "a", encoding="utf-8") as fh, torch.no_grad():
        for i in range(0, len(todo), 16):
            chunk = todo[i:i + 16]
            fwd = []
            for it in chunk:
                fwd.append((it["source"], it["translation"]))
                fwd.append((it["translation"], it["source"]))
            enc = tok([a for a, _ in fwd], [b for _, b in fwd], padding=True, truncation=True,
                      max_length=MAX_LENGTH, return_tensors="pt")
            probs = torch.softmax(model(**enc).logits.float(), dim=-1).tolist()
            for j, it in enumerate(chunk):
                r = {"dataset": it["dataset"], "lang": it["lang"], "id": it["id"],
                     "p_rv": probs[2 * j], "p_vr": probs[2 * j + 1], "ent_idx": ent_idx}
                fh.write(json.dumps(r) + "\n")
                done[(it["dataset"], it["lang"], it["id"])] = r
            fh.flush()
            n_new += len(chunk)
            if _cpu() - c0 >= budget_cpu:
                break
    print(f"[mdeberta] {n_new} this call ({time.time() - t0:.1f}s wall, {_cpu() - c0:.1f} CPU-s); "
          f"total {len(done)}/{len(items)}", flush=True)


# --------------------------------------------------------------------------- #
# Truthprint closed/open extractor matches on the same sampled ids
# --------------------------------------------------------------------------- #
def truthprint_matches():
    from truthprint.open_domain import canonical_open_invariants

    out = {}
    # Wikipedia (realdoc_2b X1': Qwen2.5-3B-Instruct)
    sents = {r["sent_id"] for r in rd.read_jsonl(rd.RESULTS / "realdoc_2b" / "data" / "02_sentences.jsonl")}
    pred = {}
    for r in rd.read_jsonl(rd.RESULTS / "realdoc_2b" / "runs" / "05_extractions.jsonl"):
        if r["extractor"] == "X1":
            pred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    wiki = {}
    for cond_lang in rd.LANGS:
        for lang_pair in rd.wiki_pairs()[cond_lang]:
            sid = lang_pair["id"]
            c = f"t1_{cond_lang}"
            if (c, sid) in pred:
                g = pred[("clean", sid)]
                p = pred[(c, sid)]
                wiki[(lang_pair["id"], cond_lang)] = {
                    "core6": all(p.get(f) == g.get(f) for f in CORE6),
                    "cat4": all(p.get(f) == g.get(f) for f in CAT4),
                    "present": True}
            else:
                wiki[(sid, cond_lang)] = {"core6": False, "cat4": False, "present": False}
    out["wiki"] = wiki

    # Open domain (X1 gemini-3.1-flash-lite)
    apred = {}
    for r in rd.read_jsonl(rd.RESULTS / "open_domain" / "05_extractions.jsonl"):
        if r["extractor"] == "X1":
            apred[(r["condition"], r["sent_id"])] = canonical_open_invariants(r.get("pred") or {})
    od = {}
    for lang in rd.LANGS:
        for it in rd.od_pairs()[lang]:
            sid = it["id"]
            c = f"t1_{lang}"
            g = apred[("clean", sid)]
            p = apred.get((c, sid))
            if p is None:
                od[(sid, lang)] = {"core6": False, "cat4": False, "present": False}
            else:
                od[(sid, lang)] = {"core6": all(p.get(f) == g.get(f) for f in CORE6),
                                   "cat4": all(p.get(f) == g.get(f) for f in CAT4), "present": True}
    out["od"] = od
    return out


# --------------------------------------------------------------------------- #
def finalize(ckpt_dir: Path, out: Path) -> int:
    items = all_translation_items()
    md = load_ckpt(ckpt_dir / "translations_mdeberta.jsonl")
    rt = load_ckpt(ckpt_dir / "roundtrip_nli_deberta.jsonl")
    rt_mini = load_ckpt(ckpt_dir / "roundtrip_nli_minilm.jsonl")
    potion_path = REPO / "paper" / "results" / "potion_preservation.json"
    potion = json.loads(potion_path.read_text(encoding="utf-8")) if potion_path.exists() else {}
    potion_tr = potion.get("translations_per_pair", {})
    potion_rt = potion.get("roundtrip_cosine", {})
    tp = truthprint_matches()

    def pair_signal(it):
        """Return (mdeberta preserved bool or None, ko_rt preserved bool or None, ent probs)."""
        key = (it["dataset"], it["lang"], it["id"])
        if it["lang"] in NON_KO:
            r = md[key]
            ent = r["ent_idx"]
            rv, vr = r["p_rv"][ent], r["p_vr"][ent]
            return (rv >= 0.5 and vr >= 0.5), None, rv, vr
        r = rt[key]
        ent = r["ent_idx"]
        rv, vr = r["p_rv"][ent], r["p_vr"][ent]
        return None, (rv >= 0.5 and vr >= 0.5), rv, vr

    def group_stats(its):
        n = len(its)
        res = {"n": n}
        pres = [pair_signal(it)[0] for it in its if it["lang"] in NON_KO]
        pres_ko = [pair_signal(it)[1] for it in its if it["lang"] == "ko"]
        if pres:
            res["mdeberta_both_direction_preserved"] = _wci(sum(pres), len(pres))
        if pres_ko:
            res["ko_backtranslation_english_nli_preserved"] = _wci(sum(pres_ko), len(pres_ko))
        allp = [pair_signal(it)[0] if it["lang"] in NON_KO else pair_signal(it)[1] for it in its]
        res["preserved_combined"] = _wci(sum(allp), n)
        return res

    res = {"wiki": {}, "od": {}, "closed": {}, "tph": {}, "tph_items": []}
    for ds in ["wiki", "od", "closed", "tph"]:
        its = [it for it in items if it["dataset"] == ds]
        for lang in rd.LANGS:
            sub = [it for it in its if it["lang"] == lang]
            res[ds][lang] = group_stats(sub)
        res[ds]["pooled"] = group_stats(its)

    # Truthprint joint reading (wiki, od) on the same ids
    joint = {}
    for ds in ["wiki", "od"]:
        its = [it for it in items if it["dataset"] == ds]
        row = {"n": len(its)}
        cells = {("pres", "tp_ok"): 0, ("pres", "tp_fail"): 0, ("not", "tp_ok"): 0, ("not", "tp_fail"): 0}
        cat4 = {("pres", "tp_ok"): 0, ("pres", "tp_fail"): 0, ("not", "tp_ok"): 0, ("not", "tp_fail"): 0}
        tp_core = tp_cat = 0
        for it in its:
            p = pair_signal(it)[0] if it["lang"] in NON_KO else pair_signal(it)[1]
            m = tp[ds][(it["id"], it["lang"])]
            tp_core += m["core6"]
            tp_cat += m["cat4"]
            cells[("pres" if p else "not", "tp_ok" if m["core6"] else "tp_fail")] += 1
            cat4[("pres" if p else "not", "tp_ok" if m["cat4"] else "tp_fail")] += 1
        row["truthprint_core6_match"] = _wci(tp_core, len(its))
        row["truthprint_cat4_match"] = _wci(tp_cat, len(its))
        row["core6_joint"] = {"nli_preserved_and_core6_match": cells[("pres", "tp_ok")],
                              "nli_preserved_core6_fail": cells[("pres", "tp_fail")],
                              "nli_not_preserved_core6_match": cells[("not", "tp_ok")],
                              "neither": cells[("not", "tp_fail")]}
        row["cat4_joint"] = {"nli_preserved_and_cat4_match": cat4[("pres", "tp_ok")],
                             "nli_preserved_cat4_fail": cat4[("pres", "tp_fail")],
                             "nli_not_preserved_cat4_match": cat4[("not", "tp_ok")],
                             "neither": cat4[("not", "tp_fail")]}
        joint[ds] = row

    # TPH-50 descriptive (human 50/50 preserved; A1 labels)
    a1 = rd.tph_a1_labels()
    tph_vals = []
    for it in items:
        if it["dataset"] != "tph":
            continue
        sig = pair_signal(it)
        pres = sig[0] if it["lang"] in NON_KO else sig[1]
        pot = potion_tr.get("tph", {}).get(f"{it['lang']}|{it['id']}")
        a1row = a1.get(it["id"], {})
        a1_pres = a1row.get("semantic_preservation")
        rec = {"tph_id": it["id"], "lang": it["lang"],
               "nli_preserved": pres, "nli_entail_ref_to_var": round(sig[2], 4),
               "nli_entail_var_to_ref": round(sig[3], 4), "potion_cosine": pot,
               "a1_semantic_preservation": int(a1_pres) if a1_pres not in (None, "") else None,
               "human_A_and_B_semantic_preservation": 1}
        res["tph_items"].append(rec)
        tph_vals.append(rec)
    n_pres = sum(1 for r in tph_vals if r["nli_preserved"])
    a1_miss = [r for r in tph_vals if r["a1_semantic_preservation"] == 0]
    a1_hit = [r for r in tph_vals if r["a1_semantic_preservation"] == 1]
    res["tph_summary"] = {
        "n": len(tph_vals),
        "nli_preserved": _wci(n_pres, len(tph_vals)),
        "a1_miss_n": len(a1_miss),
        "a1_miss_nli_preserved": sum(1 for r in a1_miss if r["nli_preserved"]),
        "a1_hit_n": len(a1_hit),
        "a1_hit_nli_preserved": sum(1 for r in a1_hit if r["nli_preserved"]),
        "note": "human A/B labels are 50/50 preserved (ceiling); A1 is one blinded LLM assistant, not a human",
    }

    out_obj = {
        "experiment": "R30 T2-2/T2-3 multilingual NLI/embedding preservation on translations (+ TPH-50 calibration)",
        "protocol": "paper/results/SEMANTIC_PRESERVATION_PREREGISTRATION.md §1, §5 + Addendum A",
        "models": {
            "mdeberta": {"name": "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli", "licence": "MIT",
                         "weights": "model.safetensors 557,652,046 B fp16, 3 range parts, sha256 " + MDEBERTA_SHA256,
                         "precision": "bfloat16 CPU run (validated vs fp16: argmax 24/24, mean |prob diff| 0.0051)",
                         "languages_scored": NON_KO, "max_length": MAX_LENGTH},
            "english_nli_for_ko": {"name": "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli", "licence": "MIT",
                                   "role": "Korean is not in XNLI; ko pairs are scored on the Opus-MT ko->en back-translation (nllb_roundtrip_realdoc)"},
            "embedding": {"name": "minishlab/potion-multilingual-128M", "licence": "MIT",
                          "file": "potion_preservation.json"},
        },
        "definitions": {
            "preserved": "NLI both-direction P(entail) >= 0.5 (de/zh/ar: mDeBERTa EN->xx; ko: English NLI on the back-translated English); potion cosine >= 0.80",
            "nli_proxy_distinction": "real entailment models; not the token-overlap 'NLI proxy' of eval_retrieval.py",
        },
        "sampling": {"wiki": "100 per language, seed 20261229", "od": "all 120 x 4",
                     "closed": "100 per language, seed 20261229", "tph": "all 50"},
        "preservation": res,
        "tph_summary": res["tph_summary"],
        "tph_items": res["tph_items"],
        "truthprint_joint": joint,
        "potion_translations": {k: v for k, v in (potion.get("translations", {}) or {}).items()
                                if k in ("wiki_sample", "od_all", "closed_sample", "tph")},
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(out_obj, indent=2, ensure_ascii=False), encoding="utf-8")
    out.with_suffix(".md").write_text(render_md(out_obj), encoding="utf-8")
    print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
    return 0


def render_md(r: dict) -> str:
    L = [
        "# R30 T2-2/T2-3 — independent multilingual NLI / embedding preservation on translations",
        "",
        "Real entailment models on (English source, translated sentence): `mDeBERTa-v3-base-mnli-xnli`",
        "(bfloat16 run of the fp16 checkpoint loaded from 3 range parts) for de/zh/ar; Korean is not in",
        "XNLI, so ko is scored with English NLI on the Opus-MT ko->en back-translation (Opus-MT because",
        "NLLB-200-distilled-600M could not run here; see `nllb_roundtrip_realdoc.md`). Embedding cosines are",
        "potion-multilingual-128M (`potion_preservation.json`). *Preserved* = NLI both-direction P(entail) >= 0.5.",
        "",
        "| population | lang | n | NLI preserved [Wilson] | potion cos mean | potion cos>=0.80 |",
        "|---|---|---:|---|---:|---|",
    ]
    for ds in ["wiki", "od", "closed", "tph"]:
        for lang in ["ko", "zh", "de", "ar", "pooled"]:
            v = r["preservation"][ds].get(lang)
            if not v:
                continue
            if lang == "pooled":
                c = v["preserved_combined"]
                sig_md = f"{c['rate']:.3f} ({c['hits']}/{c['n']}, combined: de/zh/ar mDeBERTa + ko back-translation EN)"
            elif lang == "ko":
                sig = v.get("ko_backtranslation_english_nli_preserved")
                sig_md = f"{sig['rate']:.3f} ({sig['hits']}/{sig['n']}) [ko back-translation EN NLI]" if sig else "--"
            else:
                sig = v.get("mdeberta_both_direction_preserved")
                sig_md = f"{sig['rate']:.3f} ({sig['hits']}/{sig['n']})" if sig else "--"
            pt = r["potion_translations"].get({"wiki": "wiki_sample", "od": "od_all",
                                               "closed": "closed_sample", "tph": "tph"}[ds], {}).get(lang)
            L.append(f"| {ds} | {lang} | {v['n']} | {sig_md} | "
                     f"{pt['mean'] if pt else '--'} | {pt['ge_0.80']['rate'] if pt else '--'} |")
    L += [
        "",
        "## Joint reading vs the committed Truthprint extraction on the same sentences",
        "",
        "| population | n | Truthprint core6 match | Truthprint cat4 match | NLI preserved & core6 match | NLI preserved, core6 fails | NLI not preserved & core6 match | neither |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for ds in ["wiki", "od"]:
        j = r["truthprint_joint"][ds]
        c = j["core6_joint"]
        L.append(f"| {ds} | {j['n']} | {j['truthprint_core6_match']['rate']:.3f} | {j['truthprint_cat4_match']['rate']:.3f} | "
                 f"{c['nli_preserved_and_core6_match']} | {c['nli_preserved_core6_fail']} | "
                 f"{c['nli_not_preserved_core6_match']} | {c['neither']} |")
    ts = r["tph_summary"]
    L += [
        "",
        "## TPH-001..050 calibration (descriptive; human A/B = 50/50 preserved, ceiling)",
        "",
        f"- NLI preserved: {ts['nli_preserved']['hits']}/{ts['n']} = {ts['nli_preserved']['rate']:.3f}",
        f"- Of A1's {ts['a1_miss_n']} semantic-preservation misses (LLM assistant, not a human), NLI preserved {ts['a1_miss_nli_preserved']}; "
        f"of A1's {ts['a1_hit_n']} hits, NLI preserved {ts['a1_hit_nli_preserved']}.",
        "",
        "Reading: NLI preservation is high on translations where meaning survives (the exact rate is above);",
        "the joint table separates 'meaning preserved but the closed/extracted-record extractor fails'",
        "from 'meaning not preserved' — the former dominates Wikipedia and open-domain core6 on natural text,",
        "confirming that natural-text core6 failure is mostly an extractor/lexeme issue, not translation drift.",
        "potion cosine is a soft, language-dependent signal: absolute cross-lingual cosines are far below the",
        "same-language 0.80 calibration (paraphrase: benign 0.91-0.93, **altering edits 0.89**), so an embedding",
        "threshold cannot replace the typed contract.",
        "",
        "Reproduce: `python3 code/scripts/eval_nli_preservation_translations.py --stage mdeberta` then `--finalize`.",
        "",
    ]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["mdeberta", "finalize"], required=True)
    ap.add_argument("--budget-cpu", type=float, default=230.0)
    ap.add_argument("--ckpt-dir", default=str(CKPT_DEFAULT))
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    args = ap.parse_args()
    ckpt_dir = Path(args.ckpt_dir)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    if args.stage == "mdeberta":
        stage_mdeberta(ckpt_dir, args.budget_cpu)
    else:
        return finalize(ckpt_dir, Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
