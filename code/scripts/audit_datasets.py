#!/usr/bin/env python3
"""Dataset manifest, hygiene checks and lexical-overlap audit for Truthprint.

This script is the single, deterministic source of the dataset inventory that
backs ``DATA_CARD.md`` and ``data/MANIFEST_SHA256.csv``.  It reads only files
committed to the repository and runs offline with the standard library plus the
``truthprint`` package (no model, no network, no API key).

What it does
------------
1. **Manifest** (``data/MANIFEST_SHA256.csv``): every committed dataset file
   (``paper/results/**/*.jsonl``, ``paper/results/**/*.csv`` and the blind
   packet CSV sheets in ``human_eval_packet/``) with path, dataset, split, tier,
   format, row count, byte size, SHA-256, column list, generator and a note.
2. **Hygiene**: every JSONL line parses, no NaN / Infinity token is present,
   every CSV row has the header width, every manifest file exists.
3. **Human-response audit**: the blind packet sheets and the ODH-050 sheet have
   zero filled response cells; the only filled annotation sheet in the
   repository (``human_verification_50_annotations.csv``) carries the labels of
   one LLM assistant (id ``A1``), not a human rater.  Independent human
   responses collected to date = 0.
4. **Lexical-overlap audit**: how often the hand-built six-language Stage-2
   lexicon (``truthprint.multilingual``) matches each text family, per field
   family and language, on (a) the closed-domain templates, (b) the unseen-
   template stress wording, and (c) the open-domain 120 sentences (clean,
   paraphrase, edit, translation).  The stress wording is regenerated
   deterministically by ``scripts/eval_unseen_template_stress.realize_unseen``.
5. **Model inventory**: generator / snapshot identifiers recorded in the
   committed corpora (``run_meta.json`` files, per-row ``model`` / ``system``
   fields) and whether an immutable provider snapshot ID was recorded.

Usage
-----
    python3 scripts/audit_datasets.py --write     # regenerate data/ artifacts
    python3 scripts/audit_datasets.py --check     # verify committed artifacts
    python3 scripts/audit_datasets.py --markdown  # print summary tables
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import hashlib
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "code"))

from truthprint import multilingual as ml  # noqa: E402
from scripts.eval_unseen_template_stress import realize_seen, realize_unseen  # noqa: E402

RESULTS = REPO / "paper" / "results"
PACKET = REPO / "human_eval_packet"
DATA = REPO / "data"
MANIFEST = DATA / "MANIFEST_SHA256.csv"
AUDIT_JSON = DATA / "dataset_audit.json"

MANIFEST_COLUMNS = ["path", "dataset", "split", "tier", "format", "rows", "bytes",
                    "sha256", "columns", "generator", "notes"]

# --------------------------------------------------------------------------- #
# Declarative dataset registry (matched by repository-relative path)
# --------------------------------------------------------------------------- #
NLLB = "facebook/nllb-200-distilled-600M"
RENDER = "deterministic template renderer (truthprint.challenge / scripts/make_realmt.py; no model)"

# (path, dataset, split, tier, generator, notes)
REGISTRY = [
    ("paper/results/realmt_b2/01_source_items.jsonl", "realmt_b2", "closed_template_source", "primary", RENDER,
     "50 docs x 16 facts = 800 English source sentences in watermarked_text; gold fields per fact"),
    ("paper/results/realmt_b2/02_transformations.jsonl", "realmt_b2", "closed_template_translation", "primary", NLLB,
     "4,800 = 800 sentences x 6 conditions (en->ko/hi/zh/ar/de and en->ko->en round trip); system field = HuggingFace/facebook/nllb-200-distilled-600M"),
    ("paper/results/realmt_b2_legacy/01_source_items.jsonl", "realmt_b2_legacy", "closed_template_source", "superseded", RENDER,
     "pre-plural-fix sources (153 of 800 sentences changed); kept for the plural-artifact check"),
    ("paper/results/realmt_b2_legacy/02_transformations.jsonl", "realmt_b2_legacy", "closed_template_translation", "superseded", NLLB,
     "pre-plural-fix NLLB translations (4,800); all paper numbers use realmt_b2"),
    ("paper/results/edited_tamper/01_edited_items.jsonl", "edited_tamper", "closed_template_edited_source", "primary", RENDER,
     "50 docs, 800 facts; edited_field maps sent_id -> one edited field; edited sentences re-realized"),
    ("paper/results/edited_tamper/02_transformations.jsonl", "edited_tamper", "closed_template_edited_translation", "primary", NLLB,
     "4,800 NLLB translations of the edited-source corpus (800 sentences x 6 conditions)"),
    ("paper/results/llm_edited_tamper/generations.jsonl", "llm_edited_tamper", "closed_edited_llm_rewording", "primary", "Qwen/Qwen2.5-0.5B-Instruct",
     "800 edited sentences reworded by an instruction LLM (one sample each)"),
    ("paper/results/llm_edited_tamper/translations.jsonl", "llm_edited_tamper", "closed_edited_llm_rewording_translation", "primary", NLLB,
     "2,400 = 800 reworded sentences x 3 languages (ko, ar, de)"),
    ("paper/results/w4_kaggle_gpu/01_source_items.jsonl", "w4_kaggle_gpu", "closed_template_source_w4", "primary", RENDER,
     "W4 provenance corpus: 50 docs x 16 facts (doc ids D0000.., seed 20); no watermarked_text"),
    ("paper/results/w4_kaggle_gpu/02_transformations.jsonl", "w4_kaggle_gpu", "closed_template_translation_w4", "primary", NLLB,
     "4,800 translations (ko, hi, zh, ar, de, rt) of the W4 source corpus"),
    ("paper/results/w4_kaggle_gpu/05_baseline_outputs.jsonl", "w4_kaggle_gpu", "baseline_scores", "derived", "gpt2 (124M) + KGW self-contained + NLLB",
     "700 detector rows: KGW self-contained on GPT-2, 100 docs x 7 conditions (clean, rt, ko, hi, zh, ar, de)"),
    ("paper/results/w4_kaggle_gpu/05_baseline_outputs_all.jsonl", "w4_kaggle_gpu", "baseline_scores", "derived", "gpt2 (124M) + KGW / transformers SynthID-Text + NLLB",
     "1,400 rows = KGW arm (700) + SynthID-Text arm (700)"),
    ("paper/results/w4_kaggle_gpu/06_synthid_outputs.jsonl", "w4_kaggle_gpu", "baseline_scores", "derived", "gpt2 (124M) + transformers SynthID-Text + NLLB",
     "700 SynthID-Text detector rows on the same 100 GPT-2 generations"),
    ("paper/results/kgw_gpt2/generations.jsonl", "kgw_gpt2", "baseline_generations", "primary", "gpt2 (124M) + KGW self-contained",
     "100 GPT-2 generations: 50 watermarked + 50 unwatermarked (seeded CPU re-run)"),
    ("paper/results/kgw_gpt2/translations.jsonl", "kgw_gpt2", "baseline_generations_translation", "primary", NLLB,
     "600 translations = 100 generations x 6 conditions (clean generation then rt/ko/hi/zh/ar/de)"),
    ("paper/results/kgw_gpt2/05_baseline_outputs.jsonl", "kgw_gpt2", "baseline_scores", "derived", "gpt2 (124M) + KGW self-contained",
     "700 detector rows re-scored from the seeded CPU run"),
    ("paper/results/same_text/generations.jsonl", "same_text", "same_text_generation", "primary", "Qwen/Qwen2.5-0.5B-Instruct",
     "2,400 = 800 sentences x 3 variants (none, kgw, synthid); columns valid/tries/first_text"),
    ("paper/results/same_text/translations.jsonl", "same_text", "same_text_translation", "primary", NLLB,
     "7,200 = 2,400 x 3 conditions (ko, ar, de)"),
    ("paper/results/same_text/translations_extra.jsonl", "same_text", "same_text_translation", "primary", NLLB,
     "1,600 = 2,400 x 2 extra conditions (zh, hi)"),
    ("paper/results/same_text/first_translations.jsonl", "same_text", "same_text_first_sample_translation", "derived", NLLB,
     "621 validated first-sample sentences translated (ko, ar, de), rows with cond fields only"),
    ("paper/results/same_text/first_translations_extra.jsonl", "same_text", "same_text_first_sample_translation", "derived", NLLB,
     "414 validated first-sample sentences translated (zh, hi)"),
    ("paper/results/same_text_qwen3b/first_translations.jsonl", "same_text_qwen3b", "same_text_first_sample_translation", "derived", NLLB,
     "5 first-sample translations stored with the 3B run"),
    ("paper/results/same_text_qwen3b/generations.jsonl", "same_text_qwen3b", "same_text_generation", "primary", "Qwen/Qwen2.5-3B-Instruct",
     "2,400 = 800 sentences x 3 variants (none, kgw, synthid); run_meta.json records git_sha/transformers/seed"),
    ("paper/results/same_text_qwen3b/translations.jsonl", "same_text_qwen3b", "same_text_translation", "primary", NLLB,
     "12,000 = 2,400 x 5 conditions (ko, ar, de, zh, hi)"),
    ("paper/results/same_text_qwen7b/generations.jsonl", "same_text_qwen7b", "same_text_generation", "primary", "Qwen/Qwen2.5-7B-Instruct",
     "3,200 = 800 sentences x 4 variants (none, kgw, unigram, synthid)"),
    ("paper/results/same_text_qwen7b/translations.jsonl", "same_text_qwen7b", "same_text_translation", "primary", NLLB,
     "16,000 = 3,200 x 5 conditions (ko, ar, de, zh, hi)"),
    ("paper/results/same_text_mistral7b/generations.jsonl", "same_text_mistral7b", "same_text_generation", "primary", "mistralai/Mistral-7B-Instruct-v0.3",
     "3,200 = 800 sentences x 4 variants (none, kgw, unigram, synthid)"),
    ("paper/results/same_text_mistral7b/translations.jsonl", "same_text_mistral7b", "same_text_translation", "primary", NLLB,
     "16,000 = 3,200 x 5 conditions (ko, ar, de, zh, hi)"),
    ("paper/results/same_text_official_kgw/generations.jsonl", "same_text_official_kgw", "same_text_generation", "primary", "Qwen/Qwen2.5-7B-Instruct + official jwkirchenbauer/lm-watermarking@8292251",
     "1,600 = 800 sentences x 2 variants (none, kgw_official; gamma 0.25, delta 2.0, selfhash, ignore_repeated_ngrams)"),
    ("paper/results/same_text_official_kgw/translations.jsonl", "same_text_official_kgw", "same_text_translation", "primary", NLLB,
     "8,000 = 1,600 x 5 conditions (ko, ar, de, zh, hi)"),
    ("paper/results/same_text_official_kgw/doc_scores.jsonl", "same_text_official_kgw", "same_text_official_kgw_scores", "primary", "official KGW WatermarkDetector @8292251",
     "600 = 6 conditions x 2 variants (kgw_official, none) x 50 documents; official detector z-score fields"),
    ("paper/results/same_text_official_kgw_delta4/generations.jsonl", "same_text_official_kgw_delta4", "same_text_generation", "exploratory", "Qwen/Qwen2.5-7B-Instruct + official jwkirchenbauer/lm-watermarking@8292251",
     "1,600 = 800 sentences x 2 variants (none, kgw_official; gamma 0.25, delta 4.0, selfhash, ignore_repeated_ngrams); post-hoc Addendum A arm"),
    ("paper/results/same_text_official_kgw_delta4/translations.jsonl", "same_text_official_kgw_delta4", "same_text_translation", "exploratory", NLLB,
     "8,000 = 1,600 x 5 conditions (ko, ar, de, zh, hi)"),
    ("paper/results/same_text_official_kgw_delta4/doc_scores.jsonl", "same_text_official_kgw_delta4", "same_text_official_kgw_scores", "exploratory", "official KGW WatermarkDetector @8292251",
     "600 = 6 conditions x 2 variants (kgw_official, none) x 50 documents; official detector z-score fields"),
    ("paper/results/open_domain/00_specs.jsonl", "open_domain", "open_domain_specs", "primary", "gemini-3.5-flash-lite (hosted API)",
     "12 briefing documents x 10 open-vocabulary nine-field specs (declared gold specs)"),
    ("paper/results/open_domain/01_documents.jsonl", "open_domain", "open_domain_documents", "primary", "openai/gpt-oss-120b (60), meta-llama/llama-3.3-70b-instruct (60)",
     "120 LLM-written sentences; gold = declared spec, not human-validated"),
    ("paper/results/open_domain/02_paraphrases.jsonl", "open_domain", "open_domain_paraphrase", "primary", "gemini-3.5-flash-lite (hosted API)",
     "120 free LLM paraphrases"),
    ("paper/results/open_domain/03_translations.jsonl", "open_domain", "open_domain_translation", "primary", "gemini-3.5-flash-lite (hosted API)",
     "480 = 120 sentences x 4 languages (ko, zh, de, ar)"),
    ("paper/results/open_domain/04_edits.jsonl", "open_domain", "open_domain_edit", "primary", "gemini-3.5-flash-lite (hosted API)",
     "120 free single-field edits spanning all nine fields; gold_edited recorded"),
    ("paper/results/open_domain/05_extractions.jsonl", "open_domain", "open_domain_extraction", "primary", "gemini-3.1-flash-lite (840), gemini-3.6-flash (24), nvidia/nemotron-3-ultra-550b-a55b:free (24)",
     "888 cached LLM extractor outputs (X1 840, X2 24, X3 24); condition clean/edit/para/t1_*; raw_ok + pred"),
    ("paper/results/open_domain/human_verification_50.csv", "open_domain", "open_domain_verification_sheet", "annotation", "none (sheet built deterministically by scripts/make_open_domain_human_sheet.py)",
     "Blinded 50-row sheet ODH-001..050, annotation columns empty (no human responses)"),
    ("paper/results/open_domain/human_verification_50_annotations.csv", "open_domain", "open_domain_verification_annotations", "annotation", "one blinded LLM assistant (id A1; NOT a human rater)",
     "50/50 rows labelled by LLM assistant A1; reference only, never human validation"),
    ("paper/results/open_domain/human_verification_50_key.csv", "open_domain", "open_domain_verification_key", "key", "none",
     "Blinding key for ODH-050: sent_id/doc_id/topic/writer/condition, gold fields, per-field automatic matches; do not hand to annotators"),
    ("paper/results/neural_defense_cache.jsonl", "neural_defense", "neural_defense_extractions", "primary", "openai/gpt-4o-mini|prov-schema-v1 (240), meta-llama/llama-3.3-70b-instruct|prov-schema-v1 (60)",
     "300 cached neural-frontend extractions (English)"),
    ("paper/results/neural_defense_cache_local.jsonl", "neural_defense", "neural_defense_extractions", "primary", "local:Qwen/Qwen2.5-1.5B-Instruct|prov-schema-v1",
     "600 cached local-model extractions (English); negative control"),
    ("paper/results/neural_parser_llmmt_outputs.jsonl", "neural_parser", "neural_parser_outputs", "primary", "LLM-assisted parser outputs (see paper App. N)",
     "96 rows: 60 template + 36 open-domain over 6 conditions, gold + pred recorded"),
    ("paper/results/realdoc_2b/data/01_documents.jsonl", "realdoc_2b", "realdoc_2b_documents", "primary", "English Wikipedia (MediaWiki API, CC BY-SA 4.0; seed 20261225)",
     "120 Wikipedia articles x 10 valid sentences: doc_id, title, pageid, revid, oldid URL, licence, fetch time"),
    ("paper/results/realdoc_2b/data/02_sentences.jsonl", "realdoc_2b", "realdoc_2b_sentences", "primary", "English Wikipedia (CC BY-SA 4.0; seed 20261225)",
     "1,200 human-written sentences (120 docs x 10; sent_id RD001-s1 .. RD120-s10)"),
    ("paper/results/realdoc_2b/runs/03_paraphrases.jsonl", "realdoc_2b", "realdoc_2b_paraphrase", "primary", "Qwen/Qwen2.5-7B-Instruct",
     "1,200 free paraphrases (one per sentence; 1,194 raw_ok, one abstention batch)"),
    ("paper/results/realdoc_2b/runs/04_translations.jsonl", "realdoc_2b", "realdoc_2b_translation", "primary", "Qwen/Qwen2.5-7B-Instruct",
     "4,800 = 1,200 sentences x 4 languages (ko, zh, de, ar); 3,760 raw_ok, 104 whole-document pairs abstained"),
    ("paper/results/realdoc_2b/runs/05_extractions.jsonl", "realdoc_2b", "realdoc_2b_extraction", "primary", "Qwen/Qwen2.5-3B-Instruct (X1', 6,160 rows), Qwen/Qwen2.5-7B-Instruct (X2', 910 rows)",
     "7,070 cached open-weight extractor outputs: X1' clean 1,200 / para 1,200 / t1_ko 900 / t1_zh 1,010 / t1_de 1,100 / t1_ar 750 + X2' clean 240 / para 240 / t1_ko 190 / t1_zh 240; rows absent for translation abstentions"),
    ("paper/results/realdoc_2b/runs/raw_responses.jsonl", "realdoc_2b", "realdoc_2b_raw_responses", "primary", "Qwen/Qwen2.5-3B-Instruct (1,027), Qwen/Qwen2.5-7B-Instruct (645)",
     "1,672 raw model replies (ts/task/key/model/content) from the text and extraction stages"),
    ("paper/results/nllb_roundtrip_realdoc_outputs.jsonl", "nllb_roundtrip_realdoc", "r30_backtranslation_outputs", "derived", "Helsinki-NLP/opus-mt-{ko,zh,de,ar}-en (1,330 rows) + committed facebook/nllb-200-distilled-600M en->ko->en round trips (800 rows)",
     "R30 T1-3 back-translation round-trip outputs (2,130 rows: wiki 400, od 480, closed 400, tph 50, closed_rt 800): dataset, lang, id, source, translation, back_translation; pre-registered sample seed 20261229; NLLB-200-distilled-600M could not be run in the sandbox (single 2.46 GB file above the 512 MiB cap), so the new back-translations are Opus-MT"),
    ("human_eval_packet/truthprint_human_validation_sheet.csv", "human_eval_packet", "human_eval_packet_blind_sheet", "annotation", "none (built deterministically by human_eval_packet/build_blind_packet.py)",
     "Pre-registered blind sheet TPH-001..050, 27 columns, ALL response columns empty; human responses = 0"),
    ("human_eval_packet/annotator_A_sheet.csv", "human_eval_packet", "human_eval_packet_blind_sheet", "annotation", "none (same rows as master sheet)",
     "Annotator A copy; annotator_id pre-filled 'Annotator_A', response columns empty; human responses = 0"),
    ("human_eval_packet/annotator_B_sheet.csv", "human_eval_packet", "human_eval_packet_blind_sheet", "annotation", "none (same rows as master sheet)",
     "Annotator B copy; annotator_id pre-filled 'Annotator_B', response columns empty; human responses = 0"),
    ("paper/results/human_validation_tph/Annotator_A_completed-b76d239ddc5943b893483450f26c21e0.csv", "human_validation_tph", "tph_human_annotations_A", "annotation", "independent non-author volunteer Annotator_A (unpaid in-kind contribution; KEY_DO_NOT_OPEN not provided)",
     "Returned frozen TPH-001..050 sheet (50/50 rows); original preserved verbatim, sha256 7b5730d1...; 550 filled scoring cells"),
    ("paper/results/human_validation_tph/Annotator_B_completed-b581f43c4c7d46f4b66968acd1aafa93.csv", "human_validation_tph", "tph_human_annotations_B", "annotation", "independent non-author volunteer Annotator_B (unpaid in-kind contribution; KEY_DO_NOT_OPEN not provided)",
     "Returned frozen TPH-001..050 sheet (50/50 rows); original preserved verbatim, sha256 28be0355...; 550 filled scoring cells"),
    ("paper/results/human_validation_tph/Annotator_C_completed_AI-assisted.csv", "human_validation_tph", "tph_ai_assisted_reference_C", "reference", "AI-assisted Annotator_C (explicitly non-human; never an independent human annotator or adjudicator)",
     "50 rows; original preserved verbatim, sha256 8f337139...; preservation filled 49, field_accuracy filled 47, acc_* cells filled 447; no missing values imputed"),
    ("paper/results/human_validation_tph/KEY_DO_NOT_OPEN/KEY_TPH_blinded_mapping.csv", "human_validation_tph", "tph_blinding_key", "key", "none (frozen TPH packet key; sealed until scoring)",
     "Mapping TPH-001..050 to sentence/doc/topic/writer/language/gold and automatic match flags; not provided to annotators"),
    ("paper/results/human_validation_tph/KEY_DO_NOT_OPEN/A1_LLM_reference_labels.csv", "human_validation_tph", "tph_llm_reference", "reference", "one blinded LLM assistant (id A1; NOT a human annotator)",
     "50 rows of A1 LLM-assistant reference labels; comparison only, never counted as human annotation"),
]
REGISTRY_BY_PATH = {r[0]: r for r in REGISTRY}

RESPONSE_COLUMNS = ("semantic_preservation", "fluency", "field_accuracy", "notes",
                    *[f"acc_{f}" for f in ml.FIELDS])

FAMILIES = ("agent", "patient", "predicate", "negation", "time", "modality",
            "attribution", "causation")
OPEN_CLASS = ("agent", "patient", "predicate")


# --------------------------------------------------------------------------- #
# IO helpers
# --------------------------------------------------------------------------- #
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_jsonl(path: Path) -> tuple[list[dict], list[str]]:
    rows, errors = [], []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line, parse_constant=_reject_constant)
        except Exception as exc:  # pragma: no cover - reported as a hygiene issue
            errors.append(f"{path.name}:{i}: {exc}")
            continue
        if not isinstance(obj, dict):
            errors.append(f"{path.name}:{i}: non-object JSON line")
            continue
        rows.append(obj)
    return rows, errors


def _reject_constant(token: str):
    raise ValueError(f"non-finite JSON constant {token!r}")


def read_csv_rows(path: Path) -> tuple[list[dict], list[str], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = list(reader.fieldnames or [])
        rows, errors = [], []
        for i, r in enumerate(reader, 2):
            if None in r or any(v is None for v in r.values()):
                errors.append(f"{path.name}:{i}: ragged row")
            rows.append(r)
    return rows, header, errors


def discover_data_files() -> list[str]:
    rels = []
    for pattern in ("paper/results/**/*.jsonl", "paper/results/**/*.csv"):
        rels.extend(Path(p).resolve().relative_to(REPO).as_posix()
                    for p in glob.glob(str(REPO / pattern), recursive=True))
    rels.extend("human_eval_packet/" + name for name in
                ("truthprint_human_validation_sheet.csv", "annotator_A_sheet.csv",
                 "annotator_B_sheet.csv"))
    return sorted(set(rels))


def file_summary(rel: str) -> dict:
    path = REPO / rel
    if rel not in REGISTRY_BY_PATH:
        raise KeyError(f"unregistered dataset file {rel}")
    _, dataset, split, tier, generator, notes = REGISTRY_BY_PATH[rel]
    data = path.read_bytes()
    if rel.endswith(".jsonl"):
        rows, errors = read_jsonl(path)
        columns = list(rows[0].keys()) if rows else []
        fmt = "jsonl"
    else:
        rows, header, errors = read_csv_rows(path)
        columns = header
        fmt = "csv"
    if errors:
        raise ValueError("; ".join(errors[:5]))
    return {
        "path": rel, "dataset": dataset, "split": split, "tier": tier, "format": fmt,
        "rows": len(rows), "bytes": len(data), "sha256": sha256_bytes(data),
        "columns": "|".join(columns), "generator": generator, "notes": notes,
    }


def build_manifest() -> list[dict]:
    return [file_summary(rel) for rel in discover_data_files()]


def render_manifest(entries: list[dict]) -> str:
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=MANIFEST_COLUMNS, lineterminator="\n")
    w.writeheader()
    for e in entries:
        w.writerow(e)
    return buf.getvalue()


# --------------------------------------------------------------------------- #
# Hygiene and human-response audit
# --------------------------------------------------------------------------- #
def hygiene_audit(files: list[str]) -> dict:
    jsonl_errors = 0
    csv_width_errors = 0
    nonfinite_tokens = 0
    rows_total = 0
    for rel in files:
        path = REPO / rel
        raw = path.read_text(encoding="utf-8-sig", errors="replace")
        nonfinite_tokens += sum(raw.count(tok) for tok in ("NaN", "Infinity"))
        if rel.endswith(".jsonl"):
            rows, errors = read_jsonl(path)
            jsonl_errors += len(errors)
        else:
            rows, _, errors = read_csv_rows(path)
            csv_width_errors += len(errors)
        rows_total += len(rows)
    return {
        "n_files": len(files),
        "rows_total": rows_total,
        "jsonl_parse_errors": jsonl_errors,
        "nan_or_infinity_tokens": nonfinite_tokens,
        "csv_width_errors": csv_width_errors,
    }


def response_audit() -> dict:
    """Audit known human returns separately from explicit non-human references."""
    out = {}
    human_returns = (
        "paper/results/human_validation_tph/Annotator_A_completed-b76d239ddc5943b893483450f26c21e0.csv",
        "paper/results/human_validation_tph/Annotator_B_completed-b581f43c4c7d46f4b66968acd1aafa93.csv",
    )
    ai_c = "paper/results/human_validation_tph/Annotator_C_completed_AI-assisted.csv"
    a1_path = "paper/results/open_domain/human_verification_50_annotations.csv"
    for rel in ("human_eval_packet/truthprint_human_validation_sheet.csv",
                "human_eval_packet/annotator_A_sheet.csv",
                "human_eval_packet/annotator_B_sheet.csv",
                "paper/results/open_domain/human_verification_50.csv",
                a1_path, *human_returns, ai_c):
        rows, header, _ = read_csv_rows(REPO / rel)
        resp_cols = [c for c in header if c in RESPONSE_COLUMNS]
        filled = sum(1 for r in rows for c in resp_cols if (r.get(c) or "").strip())
        annotators = sorted({(r.get("annotator_id") or "").strip() for r in rows} - {""})
        out[rel] = {"rows": len(rows), "response_cells": len(rows) * len(resp_cols),
                    "filled_response_cells": filled, "annotator_ids": annotators}
        if rel == ai_c:
            # C is an explicitly AI-labelled reference, not an additional human.
            # Missing ratings are counted rather than imputed.
            out[rel].update({
                "provenance": "AI-assisted reference, NOT human",
                "ai_disclaimer_rows": sum("AI-assisted independent annotation (not human)" in r.get("notes", "") for r in rows),
                "semantic_preservation_filled": sum(bool(r.get("semantic_preservation", "").strip()) for r in rows),
                "fluency_filled": sum(bool(r.get("fluency", "").strip()) for r in rows),
                "field_accuracy_filled": sum(bool(r.get("field_accuracy", "").strip()) for r in rows),
                "acc_fields_filled": sum(bool(r.get(c, "").strip()) for r in rows for c in resp_cols if c.startswith("acc_")),
            })
    a1 = out[a1_path]
    returned_rows = sum(out[k]["rows"] for k in human_returns)
    # Only the two explicitly registered human originals enter the human
    # totals; the A1 and C references cannot be inferred human from filenames or counts.
    out["summary"] = {
        "blind_packet_filled_response_cells": sum(
            out[k]["filled_response_cells"] for k in out if k.startswith("human_eval_packet/")),
        "odh50_sheet_filled_response_cells": out["paper/results/open_domain/human_verification_50.csv"]["filled_response_cells"],
        "llm_assistant_A1_annotation_rows": a1["rows"] if a1["annotator_ids"] == ["A1"] else 0,
        "ai_assisted_C_reference_rows": out[ai_c]["rows"],
        "independent_human_response_rows": returned_rows,
        "returned_human_sheet_rows": returned_rows,
        "returned_human_sheets": len(human_returns),
        "returned_human_annotators": sorted({a for k in human_returns for a in out[k]["annotator_ids"]}),
        "note": ("A1 labels and the AI-assisted C sheet are non-human reference labels; "
                 "the archival TPH-001..050 blind packet remains blank (0 filled cells), and two "
                 "independent non-author volunteers returned completed TPH-001..050 sheets "
                 "(100 annotated rows, preserved verbatim in paper/results/human_validation_tph/). "
                 "C has 50 reference rows and missing values remain unfilled; it is not a third human annotator."),
    }
    return out

# --------------------------------------------------------------------------- #
# Lexical-overlap audit
# --------------------------------------------------------------------------- #
def _lexicon_tables():
    return {
        "agent": ml._AGENT,
        "patient": ml._PATIENT,
        "predicate": {"FIX": ml._FIX},
        "negation": {"neg": ml._NEG},
        "time": ml._TIME,
        "modality": {"possible": ml._MOD_POSSIBLE, "necessary": ml._MOD_NECESSARY},
        "attribution": ml._ATTR,
        "causation": ml._CAUSE,
    }


def family_hits(text: str, lang: str) -> dict[str, bool]:
    """Same marker matching as truthprint.multilingual.extract_invariants."""
    norm = text.lower() if lang in ("en", "de") else text
    padded = f" {norm} "
    tab = _lexicon_tables()
    out = {}
    for fam in ("agent", "patient", "attribution", "causation", "time"):
        out[fam] = any(any(m in norm for m in v.get(lang, [])) for v in tab[fam].values())
    out["predicate"] = any(m in norm for m in tab["predicate"]["FIX"].get(lang, []))
    out["negation"] = any(m in padded for m in tab["negation"]["neg"].get(lang, []))
    out["modality"] = any(m in norm for m in tab["modality"]["possible"].get(lang, [])
                          + tab["modality"]["necessary"].get(lang, []))
    return out


def lexicon_marker_counts() -> dict[str, dict[str, int]]:
    tab = _lexicon_tables()
    counts = {}
    for lang in ml.LANGS:
        c = {}
        for fam, values in tab.items():
            c[fam] = sum(len(v.get(lang, [])) for v in values.values())
        c["total"] = sum(c.values())
        counts[lang] = c
    return counts


def overlap_row(name: str, texts: list[str], lang: str) -> dict:
    n = len(texts)
    counts = collections.Counter()
    fam_sum = 0
    for t in texts:
        h = family_hits(t, lang)
        for f in FAMILIES:
            counts[f] += int(h[f])
        fam_sum += sum(int(h[f]) for f in FAMILIES)
    rates = {f: round(counts[f] / n, 4) for f in FAMILIES}
    return {
        "name": name, "lang": lang, "n": n,
        "family_hit_rates": rates,
        "open_class_any": round(sum(1 for t in texts if any(family_hits(t, lang)[f] for f in OPEN_CLASS)) / n, 4),
        "any_family": round(sum(1 for t in texts if any(family_hits(t, lang).values())) / n, 4),
        "mean_families_per_sentence": round(fam_sum / n, 3),
    }


def lexical_overlap_audit() -> dict:
    src = [json.loads(l) for l in (RESULTS / "realmt_b2/01_source_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    en_src = [sid_t for r in src for sid_t in r["watermarked_text"].values()]
    trans = [json.loads(l) for l in (RESULTS / "realmt_b2/02_transformations.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    by_dir = collections.defaultdict(list)
    for r in trans:
        by_dir[r["direction"]].append(r["output_text"])

    gold = {}
    for r in src:
        for f in r["facts"]:
            gold[f["sent_id"]] = {k: f[k] for k in ml.FIELDS}
    unseen = [realize_unseen(g, sid) for sid, g in gold.items()]
    seen = [realize_seen(g, sid) for sid, g in gold.items()]

    def js(p):
        return [json.loads(l) for l in (RESULTS / p).read_text(encoding="utf-8").splitlines() if l.strip()]

    od = js("open_domain/01_documents.jsonl")
    op = js("open_domain/02_paraphrases.jsonl")
    oe = js("open_domain/04_edits.jsonl")
    ot = js("open_domain/03_translations.jsonl")

    rows = [
        overlap_row("closed_en_source", en_src, "en"),
        overlap_row("closed_nllb_ko", by_dir["en->ko"], "ko"),
        overlap_row("closed_nllb_hi", by_dir["en->hi"], "hi"),
        overlap_row("closed_nllb_zh", by_dir["en->zh"], "zh"),
        overlap_row("closed_nllb_ar", by_dir["en->ar"], "ar"),
        overlap_row("closed_nllb_de", by_dir["en->de"], "de"),
        overlap_row("closed_nllb_en_roundtrip", by_dir["en->ko->en"], "en"),
    ]
    # Pooled across the six NLLB conditions (each row in its own language).
    pooled = {}
    for lang, direction in (("ko", "en->ko"), ("hi", "en->hi"), ("zh", "en->zh"),
                            ("ar", "en->ar"), ("de", "en->de"), ("en", "en->ko->en")):
        pooled[lang] = by_dir[direction]
    all_trans = [(lang, t) for lang, texts in pooled.items() for t in texts]
    c = collections.Counter()
    for lang, t in all_trans:
        for f, hit in family_hits(t, lang).items():
            c[f] += int(hit)
    n = len(all_trans)
    rows.append({
        "name": "closed_nllb_pooled", "lang": "6-cond pooled", "n": n,
        "family_hit_rates": {f: round(c[f] / n, 4) for f in FAMILIES},
        "open_class_any": round(sum(1 for lang, t in all_trans
                                    if any(family_hits(t, lang)[f] for f in OPEN_CLASS)) / n, 4),
        "any_family": round(sum(1 for lang, t in all_trans
                                if any(family_hits(t, lang).values())) / n, 4),
        "mean_families_per_sentence": round(sum(sum(family_hits(t, lang).values())
                                                for lang, t in all_trans) / n, 3),
    })
    rows.append(overlap_row("unseen_template_stress_en", unseen, "en"))
    rows.append(overlap_row("open_domain_en_clean", [x["text"] for x in od], "en"))
    rows.append(overlap_row("open_domain_en_paraphrase", [x["text"] for x in op], "en"))
    rows.append(overlap_row("open_domain_en_edit", [x["text"] for x in oe], "en"))
    for lang in ("ko", "zh", "de", "ar"):
        rows.append(overlap_row(f"open_domain_transl_{lang}", [x["text"] for x in ot if x["lang"] == lang], lang))

    # Pooled open-domain (all 840 texts: 120 clean + 120 para + 120 edit + 480 translations).
    open_all = [("en", x["text"]) for x in od] + [("en", x["text"]) for x in op] \
        + [("en", x["text"]) for x in oe] + [(x["lang"], x["text"]) for x in ot]
    n = len(open_all)
    c = collections.Counter()
    for lang, t in open_all:
        for f, hit in family_hits(t, lang).items():
            c[f] += int(hit)
    rows.append({
        "name": "open_domain_pooled_840", "lang": "en+ko+zh+de+ar pooled", "n": n,
        "family_hit_rates": {f: round(c[f] / n, 4) for f in FAMILIES},
        "open_class_any": round(sum(1 for lang, t in open_all
                                    if any(family_hits(t, lang)[f] for f in OPEN_CLASS)) / n, 4),
        "any_family": round(sum(1 for lang, t in open_all
                                if any(family_hits(t, lang).values())) / n, 4),
        "mean_families_per_sentence": round(sum(sum(family_hits(t, lang).values())
                                                for lang, t in open_all) / n, 3),
    })

    # Positive control: the seen-template realization regenerated for the same 800 facts.
    rows.append(overlap_row("seen_template_control_en", seen, "en"))
    return {
        "definition": ("A field-family hit means the sentence contains at least one surface marker of "
                       "the frozen Stage-2 lexicon (truthprint.multilingual) for that family in that "
                       "language, matched exactly as the extractor matches (lower-cased for en/de, "
                       "space-padded negation markers). Hit rate is lexical overlap, not extraction "
                       "accuracy. Unseen-template wording is regenerated deterministically from the "
                       "same 800 gold facts with scripts/eval_unseen_template_stress.realize_unseen."),
        "lexicon_marker_counts": lexicon_marker_counts(),
        "rows": rows,
    }


# --------------------------------------------------------------------------- #
# Model inventory (recorded identifiers only)
# --------------------------------------------------------------------------- #
def model_inventory() -> list[dict]:
    items = []

    def add(corpus: str, role: str, identifier: str, evidence: str, snapshot: str) -> None:
        items.append({"corpus": corpus, "role": role, "model_identifier": identifier,
                      "evidence_file": evidence, "immutable_snapshot_recorded": snapshot})

    add("realmt_b2, edited_tamper, w4_kaggle_gpu, kgw_gpt2, same_text*", "translator", NLLB,
        "paper/results/realmt_b2/02_transformations.jsonl (system field)", "no (public HF weights; no revision hash stored)")
    add("same_text_qwen3b, same_text_qwen7b, same_text_mistral7b, same_text_official_kgw, same_text_official_kgw_delta4", "translator", "facebook/nllb-200-distilled-600M",
        "*/run_meta.json (translator field)", "no")
    add("closed_template sources", "generator", "deterministic renderer (no model)",
        "paper/results/realmt_b2/01_source_items.jsonl", "n/a (deterministic code)")
    add("llm_edited_tamper", "reworder", "Qwen/Qwen2.5-0.5B-Instruct (eval_llm_edited_tamper.GEN_MODEL)",
        "code/scripts/eval_llm_edited_tamper.py", "no (HF id only)")
    for meta_name in ("same_text_qwen3b", "same_text_qwen7b", "same_text_mistral7b", "same_text_official_kgw", "same_text_official_kgw_delta4"):
        meta = json.loads((RESULTS / meta_name / "run_meta.json").read_text(encoding="utf-8"))
        add(meta_name, "same-text generator", meta["model"],
            f"paper/results/{meta_name}/run_meta.json (git_sha {meta['git_sha'][:7]}, transformers {meta['transformers']}, torch {meta['torch']})",
            "no (git_sha is the repo commit at run time; HF revision not stored)")
    add("same_text", "same-text generator", "Qwen/Qwen2.5-0.5B-Instruct",
        "code/scripts/eval_same_text.py (GEN_MODEL)", "no")
    add("kgw_gpt2", "token-watermark generator", "gpt2 (124M) + self-contained KGW",
        "code/scripts/eval_kgw_gpt2.py (GPT='gpt2')", "no")
    add("w4_kaggle_gpu", "token-watermark generator", "gpt2 (124M) + self-contained KGW; transformers SynthID-Text",
        "paper/results/w4_kaggle_gpu/05_baseline_outputs.jsonl (impl field)", "no")
    add("open_domain/00_specs, 02_paraphrases, 03_translations, 04_edits", "spec drafter, paraphraser, translator, free editor",
        "gemini-3.5-flash-lite (hosted API)", "paper/results/open_domain/*.jsonl (model field)", "no (hosted API; model id only, may drift)")
    add("open_domain/01_documents", "writer", "openai/gpt-oss-120b (60 sentences)", "01_documents.jsonl (writer_model field)", "no (hosted/router; model id only)")
    add("open_domain/01_documents", "writer", "meta-llama/llama-3.3-70b-instruct (60 sentences)", "01_documents.jsonl (writer_model field)", "no")
    add("open_domain/05_extractions", "extractor X1 (all 840 texts)", "gemini-3.1-flash-lite (hosted API)", "05_extractions.jsonl (model field)", "no")
    add("open_domain/05_extractions", "extractor X2 (24 texts)", "gemini-3.6-flash (hosted API)", "05_extractions.jsonl (model field)", "no")
    add("open_domain/05_extractions", "extractor X3 (24 texts)", "nvidia/nemotron-3-ultra-550b-a55b:free", "05_extractions.jsonl (model field)", "no")
    add("neural_defense_cache", "neural frontends", "openai/gpt-4o-mini|prov-schema-v1 (240), meta-llama/llama-3.3-70b-instruct|prov-schema-v1 (60)",
        "neural_defense_cache.jsonl (model field)", "no")
    add("neural_defense_cache_local", "local negative control", "local:Qwen/Qwen2.5-1.5B-Instruct|prov-schema-v1",
        "neural_defense_cache_local.jsonl (model field)", "no")
    return items


# --------------------------------------------------------------------------- #
# Audit document
# --------------------------------------------------------------------------- #
def build_audit(files: list[str], manifest: list[dict]) -> dict:
    corpora = collections.OrderedDict()
    for e in manifest:
        c = corpora.setdefault(e["dataset"], {"files": 0, "rows": 0, "bytes": 0, "splits": []})
        c["files"] += 1
        c["rows"] += e["rows"]
        c["bytes"] += e["bytes"]
        if e["split"] not in c["splits"]:
            c["splits"].append(e["split"])
    return {
        "schema": "truthprint-dataset-audit/1",
        "script": "code/scripts/audit_datasets.py",
        "manifest": "data/MANIFEST_SHA256.csv",
        "summary": {
            "n_data_files": len(files),
            "total_rows": sum(e["rows"] for e in manifest),
            "total_bytes": sum(e["bytes"] for e in manifest),
            "corpora": corpora,
        },
        "hygiene": hygiene_audit(files),
        "human_responses": response_audit(),
        "lexical_overlap": lexical_overlap_audit(),
        "models": model_inventory(),
    }


def render_json(obj) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def markdown_tables(audit: dict) -> str:
    lo = audit["lexical_overlap"]
    lines = ["### Lexicon marker counts (number of surface markers per language)", "",
             "| lang | " + " | ".join(FAMILIES) + " | total |",
             "|---|" + "---|" * (len(FAMILIES) + 1)]
    for lang, c in lo["lexicon_marker_counts"].items():
        lines.append(f"| {lang} | " + " | ".join(str(c[f]) for f in FAMILIES) + f" | {c['total']} |")
    lines += ["", "### Lexical overlap: share of sentences with >=1 lexicon marker for the field family", "",
              "| corpus | lang | n | " + " | ".join(FAMILIES) + " | open-class any | any family | mean families |",
              "|---|---|---|" + "---|" * len(FAMILIES) + "---|---|---|"]
    for r in lo["rows"]:
        fr = r["family_hit_rates"]
        lines.append(f"| {r['name']} | {r['lang']} | {r['n']} | "
                     + " | ".join(f"{fr[f]:.3f}" for f in FAMILIES)
                     + f" | {r['open_class_any']:.3f} | {r['any_family']:.3f} | {r['mean_families_per_sentence']:.2f} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="regenerate data/MANIFEST_SHA256.csv and data/dataset_audit.json")
    ap.add_argument("--check", action="store_true", help="verify committed data/ artifacts against the repository")
    ap.add_argument("--markdown", action="store_true", help="print the lexical-overlap summary tables")
    args = ap.parse_args()
    if not (args.write or args.check or args.markdown):
        ap.error("pass --write, --check and/or --markdown")

    files = discover_data_files()
    manifest = build_manifest()
    manifest_text = render_manifest(manifest)
    audit = build_audit(files, manifest)
    audit_text = render_json(audit)

    if args.markdown:
        print(markdown_tables(audit))

    if args.write:
        DATA.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(manifest_text, encoding="utf-8")
        AUDIT_JSON.write_text(audit_text, encoding="utf-8")
        print(f"[written] {MANIFEST.relative_to(REPO)} ({len(manifest)} entries), "
              f"{AUDIT_JSON.relative_to(REPO)}")

    if args.check:
        problems = []
        if not MANIFEST.exists() or MANIFEST.read_text(encoding="utf-8") != manifest_text:
            problems.append("data/MANIFEST_SHA256.csv is missing or out of date (run --write)")
        if not AUDIT_JSON.exists() or AUDIT_JSON.read_text(encoding="utf-8") != audit_text:
            problems.append("data/dataset_audit.json is missing or out of date (run --write)")
        listed = set()
        if MANIFEST.exists():
            for r in csv.DictReader(io.StringIO(MANIFEST.read_text(encoding="utf-8"))):
                listed.add(r["path"])
                p = REPO / r["path"]
                if not p.exists():
                    problems.append(f"missing file {r['path']}")
                    continue
                data = p.read_bytes()
                if sha256_bytes(data) != r["sha256"]:
                    problems.append(f"sha256 mismatch {r['path']}")
                if str(len(data)) != r["bytes"]:
                    problems.append(f"byte-size mismatch {r['path']}")
        unlisted = sorted(set(files) - listed)
        if unlisted:
            problems.append("unlisted data files: " + ", ".join(unlisted))
        h = audit["hygiene"]
        if h["jsonl_parse_errors"] or h["nan_or_infinity_tokens"] or h["csv_width_errors"]:
            problems.append(f"hygiene issues: {h}")
        hr = audit["human_responses"]["summary"]
        if hr["blind_packet_filled_response_cells"] or hr["odh50_sheet_filled_response_cells"]:
            problems.append(f"unexpected filled cells in archival blank packet: {hr}")
        if (hr["independent_human_response_rows"] != 100 or hr["returned_human_sheets"] != 2
                or hr["returned_human_annotators"] != ["Annotator_A", "Annotator_B"]):
            problems.append(f"unexpected returned human sheets: {hr}")
        c = audit["human_responses"]["paper/results/human_validation_tph/Annotator_C_completed_AI-assisted.csv"]
        if (hr["llm_assistant_A1_annotation_rows"] != 50
                or hr["ai_assisted_C_reference_rows"] != 50
                or c["ai_disclaimer_rows"] != 50
                or c["annotator_ids"] != ["Annotator_C"]
                or (c["semantic_preservation_filled"], c["fluency_filled"],
                    c["field_accuracy_filled"], c["acc_fields_filled"]) != (49, 50, 47, 447)):
            problems.append(f"unexpected AI reference provenance or coverage: {c}")
        if problems:
            print("CHECK FAILED:\n  " + "\n  ".join(problems), file=sys.stderr)
            return 1
        print(f"OK: {len(manifest)} manifest files verified; hygiene clean; "
              f"independent human responses = {hr['independent_human_response_rows']} "
              f"({hr['returned_human_sheets']} returned TPH-001..050 sheets); "
              f"blind-packet filled cells = {hr['blind_packet_filled_response_cells']}; "
              f"AI-assisted C reference rows = {hr['ai_assisted_C_reference_rows']} (NOT human)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
