""">=7B same-text official KGW arm: protocol constants and pure helpers (no torch)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
PROTOCOL = RESULTS / "kgw_semstamp_official_r6_protocol.md"


def _load():
    path = ROOT / "code" / "scripts" / "eval_same_text_official_kgw.py"
    spec = importlib.util.spec_from_file_location("eval_same_text_official_kgw", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_protocol_constants_are_frozen():
    mod = _load()
    assert mod.VARIANTS == ["none", "kgw_official"]
    assert mod.GAMMA == 0.25 and mod.DELTA == 2.0
    assert mod.SEEDING_SCHEME == "selfhash"
    assert mod.SELECT_GREEN_TOKENS is True
    assert mod.DETECTOR_IGNORE_REPEATED_NGRAMS is True
    assert mod.DETECTOR_NORMALIZERS == []
    assert mod.DETECTOR_Z_THRESHOLD == 4.0
    assert mod.DEFAULT_GEN_MODEL == "Qwen/Qwen2.5-7B-Instruct"
    assert mod.DEFAULT_SEED == 20261023
    assert mod.DEFAULT_CONDS == ["ko", "ar", "de", "zh", "hi"]
    assert mod.CLEAN_TPR_MIN == 0.80
    assert mod.TRANSLATION_MEAN_TPR_MAX == 0.20
    assert mod.TRANSLATION_MEAN_TPR_NONREPRO == 0.50
    assert mod.OFFICIAL_COMMIT == "82922516930c02f8aa322765defdb5863d07a00e"
    assert mod.FPR_LEVELS == {"1pct": 0.01, "5pct": 0.05}
    assert mod.METHOD == "Official KGW"


def test_protocol_document_records_the_same_frozen_values():
    mod = _load()
    text = PROTOCOL.read_text(encoding="utf-8")
    for needle in (mod.OFFICIAL_COMMIT, "selfhash", "0.80", "0.20", "0.50",
                   "Qwen/Qwen2.5-7B-Instruct", "20261023",
                   mod.OFFICIAL_FILE_SHA256["extended_watermark_processor.py"]):
        assert needle in text, needle


def test_protocol_addendum_registers_the_exploratory_delta4_arm():
    text = PROTOCOL.read_text(encoding="utf-8")
    assert "Addendum A" in text
    assert "exploratory" in text.lower()
    assert "4.0" in text and "--delta" in text
    assert "4be1bde58a80c5d24426425d036a9cf256b5510d225e06bd7d7ba66d7c076e3d" in text
    assert "same_text_official_kgw_delta4" in text


def _res(clean_tpr: float, tprs: list[float]):
    conds = ["ko", "ar", "de", "zh", "hi"]
    conditions = {"clean": {"Official KGW": {"tpr_at_1pct_fpr": [clean_tpr, 0.0, 1.0]}}}
    for c, t in zip(conds, tprs):
        conditions[c] = {"Official KGW": {"tpr_at_1pct_fpr": [t, 0.0, 1.0]}}
    return {"conditions": conditions}, conds


def test_summarize_primary_verdict_bands():
    mod = _load()
    res, conds = _res(1.0, [0.0, 0.0, 0.0, 0.0, 0.0])
    out = mod.summarize_primary(res, conds)
    assert out["verdict"] == "PASS_TRANSLATION_COLLAPSE_REPRODUCED"
    assert out["translation_mean_tpr_at_1pct"] == 0.0

    res, conds = _res(1.0, [0.3, 0.3, 0.3, 0.3, 0.3])
    assert mod.summarize_primary(res, conds)["verdict"] == "PARTIAL_0.20_TO_0.50"

    res, conds = _res(1.0, [0.6, 0.6, 0.6, 0.6, 0.6])
    assert mod.summarize_primary(res, conds)["verdict"] == "NOT_REPRODUCED_MEAN_ABOVE_0.50"

    res, conds = _res(0.5, [0.0, 0.0, 0.0, 0.0, 0.0])
    assert mod.summarize_primary(res, conds)["verdict"] == "SANITY_FAIL_CLEAN_BELOW_0.80"

    res, conds = _res(0.8, [0.2, 0.2, 0.2, 0.2, 0.2])  # boundary values are inside PASS
    assert mod.summarize_primary(res, conds)["verdict"] == "PASS_TRANSLATION_COLLAPSE_REPRODUCED"


def test_detect_doc_uses_official_score_fields():
    mod = _load()

    class FakeDet:
        def detect(self, text=None, return_prediction=True, return_z_at_T=False):
            assert return_prediction is True and return_z_at_T is False
            return {"z_score": 5.5, "num_tokens_scored": 40, "num_green_tokens": 20,
                    "green_fraction": 0.5, "p_value": 1e-8}

    row = mod._detect_doc(FakeDet(), "text")
    assert row["z_score"] == 5.5
    assert row["num_tokens_scored"] == 40
    assert row["num_green_tokens"] == 20
    assert row["prediction_z4"] is True


def test_render_md_reports_verdict_and_condition_rows():
    mod = _load()
    block = {
        "n_pos": 50, "n_null": 50, "roc_auc": 0.95, "mean_pos": 4.2, "mean_null": 0.1,
        "median_pos": 4.0, "median_null": 0.0,
        "tpr_at_1pct_fpr": [0.9, 0.8, 0.96], "tpr_at_5pct_fpr": [0.94, 0.83, 0.98],
        "tpr_above_max_null": [0.9, 0.8, 0.96], "tpr_at_1pct_fpr_joint_ci": [0.8, 0.96],
        "tpr_at_5pct_fpr_joint_ci": [0.83, 0.98],
        "z_gt_4_pos": [0.9, 0.8, 0.96], "z_gt_4_null": [0.0, 0.0, 0.07],
    }
    block_tr = dict(block, tpr_at_1pct_fpr=[0.05, 0.01, 0.15],
                    tpr_at_5pct_fpr=[0.08, 0.02, 0.19], tpr_above_max_null=[0.05, 0.01, 0.15])
    conditions = {"clean": {"Official KGW": block}}
    for c in ("ko", "ar", "de", "zh", "hi"):
        conditions[c] = {"Official KGW": block_tr}
    res = {
        "generator": "Qwen/Qwen2.5-7B-Instruct", "translator": mod.MT_MODEL,
        "docs": 50, "sentences": 800,
        "protocol": {"official": mod.official_protocol_block(None, str(ROOT))},
        "conditions": conditions,
        "primary_2a": mod.summarize_primary(
            {"conditions": conditions}, ["ko", "ar", "de", "zh", "hi"]),
    }
    md = mod.render_md(res)
    assert "Official KGW" in md and "Pre-registered H2A-a" in md
    assert "PASS_TRANSLATION_COLLAPSE_REPRODUCED" in md
    assert "| clean |" in md and "| ko |" in md


def test_read_sources_same_eight_hundred_sentences():
    mod = _load()
    sources = mod.st7._read_sources(RESULTS / "realmt_b2", 50)
    assert len(sources) == 800
    assert len({s["doc_id"] for s in sources}) == 50


def test_median():
    mod = _load()
    assert mod._median([3.0, 1.0, 2.0]) == 2.0
    assert mod._median([1.0, 2.0, 3.0, 4.0]) == 2.5
    assert mod._median([]) != mod._median([])  # nan
