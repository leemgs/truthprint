#!/usr/bin/env python3
"""R30 shared deterministic sampling and dataset loaders (standard library only).

Used by the R30 independent semantic-preservation scripts and their tests.
Every sample is defined in ``paper/results/SEMANTIC_PRESERVATION_PREREGISTRATION.md``:

* Wikipedia translations: 100 sentence ids per language, ``random.Random(20261229).sample``;
* Open-domain translations: all 120 sentences x 4 languages = 480 pairs;
* Closed-domain NLLB translations (realmt_b2): 100 sentence ids per language, seed 20261229;
* TPH-001..050: all 50 items of the frozen human-validation packet;
* English paraphrase operators: 400 sentence positions per operator, seed 20261229
  (identical positions for every operator), corpus seed 20270201 as in eval_paraphrase.py.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RESULTS = REPO / "paper" / "results"

SAMPLE_SEED = 20261229
WIKI_PER_LANG = 100
CLOSED_PER_LANG = 100
PARA_CORPUS_SEED = 20270201
PARA_N_DOCS = 200
PARA_SENTS_PER_DOC = 16
PARA_PER_OP = 400
LANGS = ["ko", "zh", "de", "ar"]


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def sample_ids(ids, k: int, seed: int = SAMPLE_SEED) -> list[str]:
    ids = sorted(ids)
    return sorted(random.Random(seed).sample(ids, k))


# --------------------------------------------------------------------------- #
# Wikipedia real-document corpus (realdoc_2b)
# --------------------------------------------------------------------------- #
def load_wiki_sentences() -> dict[str, str]:
    return {r["sent_id"]: r["text"] for r in read_jsonl(RESULTS / "realdoc_2b" / "data" / "02_sentences.jsonl")}


def load_wiki_translations():
    """All present translations: dict[(lang, sent_id)] = translated text."""
    out = {}
    for r in read_jsonl(RESULTS / "realdoc_2b" / "runs" / "04_translations.jsonl"):
        if r.get("text"):
            out[(r["lang"], r["sent_id"])] = r["text"]
    return out


def wiki_pairs(seed: int = SAMPLE_SEED, per_lang: int = WIKI_PER_LANG):
    """Pre-registered Wikipedia sample: per_lang sentence ids per language."""
    src = load_wiki_sentences()
    tr = load_wiki_translations()
    out = {}
    for lang in LANGS:
        avail = [s for (l, s) in tr if l == lang]
        ids = sample_ids(avail, per_lang, seed)
        out[lang] = [{"id": s, "source": src[s], "translation": tr[(lang, s)]} for s in ids]
    return out


def wiki_pairs_all():
    src = load_wiki_sentences()
    tr = load_wiki_translations()
    out = {lang: [] for lang in LANGS}
    for (l, s), t in sorted(tr.items()):
        out[l].append({"id": s, "source": src[s], "translation": t})
    return out


# --------------------------------------------------------------------------- #
# Open-domain benchmark (120 sentences x 4 translations)
# --------------------------------------------------------------------------- #
def load_open_domain() -> dict[str, dict]:
    return {r["sent_id"]: r for r in read_jsonl(RESULTS / "open_domain" / "01_documents.jsonl")}


def od_pairs():
    docs = load_open_domain()
    out = {lang: [] for lang in LANGS}
    for r in read_jsonl(RESULTS / "open_domain" / "03_translations.jsonl"):
        if not r.get("text"):
            continue
        d = docs[r["sent_id"]]
        out[r["lang"]].append({"id": r["sent_id"], "doc_id": d["doc_id"], "source": d["text"],
                               "translation": r["text"]})
    return out


# --------------------------------------------------------------------------- #
# Closed-domain NLLB corpus (realmt_b2, 800 sentences)
# --------------------------------------------------------------------------- #
def _closed_sources():
    src = {}
    order = []
    for r in read_jsonl(RESULTS / "realmt_b2" / "01_source_items.jsonl"):
        for f in r["facts"]:
            sid = f["sent_id"]
            src[sid] = r["watermarked_text"][sid]
            order.append(sid)
    return src, order


def closed_pairs(seed: int = SAMPLE_SEED, per_lang: int = CLOSED_PER_LANG):
    src, order = _closed_sources()
    by_lang = {lang: {} for lang in LANGS}
    roundtrip = {}
    for r in read_jsonl(RESULTS / "realmt_b2" / "02_transformations.jsonl"):
        if r["transform_type"] == "roundtrip_translation":
            roundtrip[r["sent_id"]] = r["output_text"]
            continue
        direction = r.get("direction", "")
        if direction.startswith("en->") and direction[4:] in by_lang:
            by_lang[direction[4:]][r["sent_id"]] = r["output_text"]
    ids = sample_ids(order, per_lang, seed)
    out = {lang: [{"id": s, "source": src[s], "translation": by_lang[lang][s]} for s in ids]
           for lang in LANGS}
    rt = [{"id": s, "source": src[s], "translation": roundtrip[s]} for s in order]
    return out, rt


# --------------------------------------------------------------------------- #
# TPH-001..050 verification sheet (sources and translations in the blank sheet)
# --------------------------------------------------------------------------- #
def tph_items():
    import csv
    p = REPO / "human_eval_packet" / "annotator_A_sheet.csv"
    with open(p, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        out.append({"id": r["tph_id"], "lang": r["target_language"],
                    "source": r["source_sentence"], "translation": r["translated_sentence"]})
    return out


def tph_a1_labels():
    import csv
    p = RESULTS / "human_validation_tph" / "KEY_DO_NOT_OPEN" / "A1_LLM_reference_labels.csv"
    with open(p, encoding="utf-8-sig", newline="") as f:
        return {r["tph_id"]: r for r in csv.DictReader(f)}


def tph_mapping():
    import csv
    p = RESULTS / "human_validation_tph" / "KEY_DO_NOT_OPEN" / "KEY_TPH_blinded_mapping.csv"
    with open(p, encoding="utf-8-sig", newline="") as f:
        return {r["tph_id"]: r for r in csv.DictReader(f)}


# --------------------------------------------------------------------------- #
# English paraphrase / attack operators (closed domain, rule-based)
# --------------------------------------------------------------------------- #
def paraphrase_sample(n_per_op: int = PARA_PER_OP, seed: int = SAMPLE_SEED):
    """Re-build the corpus of eval_paraphrase.py (seed 20270201) and return the
    pre-registered 400-position sample for each of the 11 operators."""
    import sys
    sys.path.insert(0, str(HERE.parent))
    from truthprint import challenge as ch
    from truthprint import paraphrase as pp

    rng = random.Random(PARA_CORPUS_SEED)
    refs, ops = [], {op: [] for op in pp.OPERATORS + ["adv_novel"]}
    modes = {}
    for di in range(PARA_N_DOCS):
        for si in range(PARA_SENTS_PER_DOC):
            f = ch.sample_fact(rng)
            vb, tb = rng.randrange(2), rng.randrange(2)
            ref = ch.realize(f, vb, tb)
            variants = {v["op"]: v for v in pp.paraphrase_variants(f, vb, tb, rng)}
            novel = pp.novel_adaptive_variant(f, vb, tb, rng)
            refs.append(ref)
            for v in list(variants.values()) + [novel]:
                ops[v["op"]].append(v["text"])
                modes[v["op"]] = v["mode"]
    positions = sorted(random.Random(seed).sample(range(len(refs)), n_per_op))
    out = {"positions": positions, "corpus_seed": PARA_CORPUS_SEED, "sample_seed": seed,
           "n_docs": PARA_N_DOCS, "sents_per_doc": PARA_SENTS_PER_DOC,
           "operators": {}}
    for op, texts in ops.items():
        out["operators"][op] = {"mode": modes[op],
                                "pairs": [{"pos": i, "ref": refs[i], "text": texts[i]} for i in positions]}
    return out


if __name__ == "__main__":
    w = wiki_pairs()
    od = od_pairs()
    c, rt = closed_pairs()
    t = tph_items()
    p = paraphrase_sample(5)
    print("wiki", {k: len(v) for k, v in w.items()})
    print("od", {k: len(v) for k, v in od.items()})
    print("closed", {k: len(v) for k, v in c.items()}, "roundtrip", len(rt))
    print("tph", len(t), {l: sum(1 for x in t if x['lang'] == l) for l in LANGS})
    print("para ops", list(p["operators"]), p["operators"]["alter"]["pairs"][0]["ref"][:60],
          "->", p["operators"]["alter"]["pairs"][0]["text"][:60])
