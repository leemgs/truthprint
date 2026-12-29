"""Tests for the public data release: manifest, blind packet, audit, anonymity.

These tests pin the public-data claims made in DATA_CARD.md and Appendix Y:
every committed dataset file is in the manifest with a matching SHA-256 and
row count, the JSONL/CSV files are well formed with no NaN/Infinity, the blind
packet has zero filled response cells, the six blind files reproduce the
digests printed in Table 53 of the ACL source, the deterministic builder
regenerates the three CSV sheets byte-for-byte, and no new public-data file
leaks an author identifier.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parent.parent
REPO = CODE.parent
sys.path.insert(0, str(CODE))

from scripts import audit_datasets as audit  # noqa: E402
from scripts.human_eval_protocol import validate_blind_template  # noqa: E402

PACKET = REPO / "human_eval_packet"
SHEET_FILES = (
    "truthprint_human_validation_sheet.csv",
    "annotator_A_sheet.csv",
    "annotator_B_sheet.csv",
)

# The six SHA-256 digests printed in Table 53 of the paper (Appendix Y).
TABLE53_DIGESTS = {
    "truthprint_human_validation_sheet.csv": "514fabdac469a636b2bc41b4930bc336f0b5b42b8f4e620b8c2d1eed0c49b949",
    "annotator_A_sheet.csv": "9254295f1cacd332d2c0232bf5e705ee78262a501157e925a808e8672b83c8ad",
    "annotator_B_sheet.csv": "e8b1793c9d8e1d4c3889c520f2150141d47378024976ba3de8d9182b439e0990",
    "truthprint_human_validation_kit.xlsx": "cf05b7de0456591f4d7961b2121a9e48cd99757cf53db3d32ab742499dc3803b",
    "INSTRUCTIONS_1PAGE.md": "95044c34b6d9345200f7c3b4e8d4cdc6eaf5b61a1bfc1da12bcca270bc0432e6",
    "INSTRUCTIONS_1PAGE.pdf": "1169e4429e4125c86bd361be044d0b7d13f01df6dc4fad91bdee755bec46a66d",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------- #
# Manifest and audit
# --------------------------------------------------------------------------- #
def test_manifest_matches_committed_files_and_audit():
    files = audit.discover_data_files()
    manifest = audit.build_manifest()
    assert len(files) == len(manifest) == 61
    assert (REPO / "data" / "MANIFEST_SHA256.csv").read_text(encoding="utf-8") == audit.render_manifest(manifest)
    audit_doc = audit.build_audit(files, manifest)
    assert (REPO / "data" / "dataset_audit.json").read_text(encoding="utf-8") == audit.render_json(audit_doc)
    for e in manifest:
        p = REPO / e["path"]
        assert p.exists(), e["path"]
        assert p.stat().st_size == e["bytes"], e["path"]
        assert sha256(p) == e["sha256"], e["path"]
        assert e["rows"] > 0 and e["columns"]


def test_hygiene_zero_nan_or_broken_json():
    files = audit.discover_data_files()
    h = audit.hygiene_audit(files)
    assert h["jsonl_parse_errors"] == 0
    assert h["nan_or_infinity_tokens"] == 0
    assert h["csv_width_errors"] == 0
    assert h["rows_total"] == 133718


def test_audit_cli_check_passes():
    r = subprocess.run([sys.executable, str(CODE / "scripts" / "audit_datasets.py"), "--check"],
                       cwd=CODE, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "independent human responses = 100 (2 returned TPH-001..050 sheets)" in r.stdout
    assert "blind-packet filled cells = 0" in r.stdout
    assert "AI-assisted C reference rows = 50 (NOT human)" in r.stdout


# --------------------------------------------------------------------------- #
# Archival blind packet stays blank; two returned human sheets exist
# --------------------------------------------------------------------------- #
def test_human_responses_and_archival_blind_packet():
    summary = audit.response_audit()["summary"]
    assert summary["blind_packet_filled_response_cells"] == 0
    assert summary["odh50_sheet_filled_response_cells"] == 0
    assert summary["returned_human_sheet_rows"] == 100
    assert summary["returned_human_sheets"] == 2
    assert summary["returned_human_annotators"] == ["Annotator_A", "Annotator_B"]
    assert summary["independent_human_response_rows"] == 100
    assert summary["llm_assistant_A1_annotation_rows"] == 50
    assert summary["ai_assisted_C_reference_rows"] == 50


def test_ai_assisted_c_is_separate_reference_with_frozen_inputs_and_missing_cells():
    path = REPO / "paper/results/human_validation_tph/Annotator_C_completed_AI-assisted.csv"
    rel = path.relative_to(REPO).as_posix()
    assert sha256(path) == "8f33713999cb26ba4a42283e725b34cfaed35e1f79d4263a3ed2b91a5df90ebb"
    info = audit.file_summary(rel)
    assert info["tier"] == "reference"
    assert info["split"] == "tph_ai_assisted_reference_C"
    assert "non-human" in info["generator"]
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    with (PACKET / "annotator_A_sheet.csv").open(encoding="utf-8-sig", newline="") as fh:
        blind = list(csv.DictReader(fh))
    assert len(rows) == len(blind) == 50
    protected = ["tph_id", "target_language", "source_sentence", "translated_sentence"]
    protected.extend(k for k in rows[0] if k.startswith("ext_"))
    assert all(all(r[k] == b[k] for k in protected) for r, b in zip(rows, blind))
    assert all(r["annotator_id"] == "Annotator_C" for r in rows)
    assert all("AI-assisted independent annotation (not human)" in r["notes"] for r in rows)
    c = audit.response_audit()[rel]
    assert c["provenance"] == "AI-assisted reference, NOT human"
    assert c["ai_disclaimer_rows"] == 50
    assert (c["semantic_preservation_filled"], c["fluency_filled"],
            c["field_accuracy_filled"], c["acc_fields_filled"]) == (49, 50, 47, 447)
    assert [r["tph_id"] for r in rows if not r["semantic_preservation"]] == ["TPH-040"]
    sp = [int(r["semantic_preservation"]) for r in rows if r["semantic_preservation"]]
    acc = [int(v) for r in rows for k, v in r.items() if k.startswith("acc_") and v]
    assert (sum(sp), len(sp), sum(acc), len(acc)) == (38, 49, 432, 447)
    from scripts.score_tph_human import parse_annotator_sheet
    with pytest.raises(ValueError, match="AI-labelled"):
        parse_annotator_sheet(path)


@pytest.mark.parametrize("name", SHEET_FILES)
def test_blind_packet_schema_and_empty_responses(name):
    with (PACKET / name).open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 50
    assert len(rows[0]) == 27
    assert validate_blind_template(rows) == []
    assert [r["tph_id"] for r in rows] == [f"TPH-{i:03d}" for i in range(1, 51)]
    for r in rows:
        for c in r:
            if c.startswith("acc_") or c in ("semantic_preservation", "fluency", "field_accuracy", "notes"):
                assert r[c] == "", (name, r["tph_id"], c)
    if name == "truthprint_human_validation_sheet.csv":
        assert all(r["annotator_id"] == "" for r in rows)
    else:
        expected = "Annotator_A" if "annotator_A" in name else "Annotator_B"
        assert all(r["annotator_id"] == expected for r in rows)


def test_packet_checksums_and_table53_digests():
    # checksums.sha256 covers every file in the packet directory (except itself).
    listed = {}
    for line in (PACKET / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(None, 1)
            listed[name.strip()] = digest
    on_disk = {p.name for p in PACKET.iterdir() if p.is_file() and p.name != "checksums.sha256"}
    assert set(listed) == on_disk
    for name, digest in listed.items():
        assert sha256(PACKET / name) == digest, name
    # The six blind files equal the archival digests printed in Table 53.
    for name, digest in TABLE53_DIGESTS.items():
        assert listed[name] == digest, name
        assert sha256(PACKET / name) == digest, name


def test_table53_in_paper_matches_committed_packet():
    tex = (REPO / "paper" / "acl_main.tex").read_text(encoding="utf-8")
    flat = re.sub(r"\\allowbreak|\\texttt\{|\}", "", tex)
    for name, digest in TABLE53_DIGESTS.items():
        assert digest in flat, f"{name} digest not in Table 53 of acl_main.tex"


def test_blind_packet_builder_reproduces_csvs_byte_for_byte():
    r = subprocess.run([sys.executable, str(PACKET / "build_blind_packet.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "reproduce byte-for-byte" in r.stderr
    for name in SHEET_FILES:
        assert sha256(PACKET / name) == TABLE53_DIGESTS[name]


# --------------------------------------------------------------------------- #
# Lexical-overlap audit key facts
# --------------------------------------------------------------------------- #
def _overlap(name: str) -> dict:
    doc = json.loads((REPO / "data" / "dataset_audit.json").read_text(encoding="utf-8"))
    return {r["name"]: r for r in doc["lexical_overlap"]["rows"]}[name]


def test_lexical_overlap_key_facts():
    closed_en = _overlap("closed_en_source")
    assert closed_en["family_hit_rates"]["agent"] == 1.0
    assert closed_en["family_hit_rates"]["patient"] == 1.0
    assert closed_en["open_class_any"] == 1.0
    unseen = _overlap("unseen_template_stress_en")
    # Every open-class family is 0.000 on the out-of-inventory wording; only the
    # closed-class negation function words match (the stress keeps them).
    assert unseen["open_class_any"] == 0.0
    assert unseen["family_hit_rates"]["negation"] == 0.5138
    for fam in ("agent", "patient", "predicate", "time", "modality", "attribution", "causation"):
        assert unseen["family_hit_rates"][fam] == 0.0
    pooled = _overlap("closed_nllb_pooled")
    assert pooled["n"] == 4800 and pooled["open_class_any"] > 0.95
    open_pooled = _overlap("open_domain_pooled_840")
    assert open_pooled["n"] == 840 and open_pooled["open_class_any"] < 0.10
    assert _overlap("open_domain_en_clean")["family_hit_rates"]["patient"] == 0.0


# --------------------------------------------------------------------------- #
# Anonymity of the new public-data artifacts
# --------------------------------------------------------------------------- #
def test_new_public_data_files_have_no_author_identifiers():
    # Built from pieces so this test file does not match its own scan.
    forbidden = ["leem" + "gs", "geun" + "sik", "gmail" + r"\.com",
                 "/work" + "space", "\uc784\uadfc\uc2dd", "acls" + "trength"]
    rx = re.compile("|".join(forbidden), re.I)
    files = [REPO / "DATA_CARD.md", REPO / "data" / "MANIFEST_SHA256.csv",
             REPO / "data" / "dataset_audit.json",
             PACKET / "README.md", PACKET / "build_blind_packet.py",
             PACKET / "checksums.sha256", PACKET / "INSTRUCTIONS_1PAGE.md",
             PACKET / "INSTRUCTIONS_1PAGE_EN.md",
             CODE / "scripts" / "audit_datasets.py",
             Path(__file__)]
    for p in files:
        if p is None or not p.exists():
            continue
        text = p.read_text(encoding="utf-8-sig", errors="replace")
        assert not rx.search(text), f"{p.relative_to(REPO)} contains an identifying/private string"
