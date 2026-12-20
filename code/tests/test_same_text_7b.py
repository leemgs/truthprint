""">=7B same-text matched-FPR script: pure helpers and protocol constants."""
import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"


def _load():
    path = ROOT / "code" / "scripts" / "eval_same_text_7b.py"
    spec = importlib.util.spec_from_file_location("eval_same_text_7b", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_threshold_at_fpr_uses_order_statistic():
    mod = _load()
    null = [float(x) for x in range(1, 101)]  # 100 null scores
    # k = floor(fpr * n): 1% leaves at most 1 null above -> 2nd largest = 99
    assert mod.threshold_at_fpr(null, 0.01) == 99.0
    # 5% leaves at most 5 nulls above -> 6th largest = 95
    assert mod.threshold_at_fpr(null, 0.05) == 95.0
    # with 50 nulls the 1% cut is the maximum (empirical FPR 0/50)
    n50 = [float(x) for x in range(1, 51)]
    assert mod.threshold_at_fpr(n50, 0.01) == 50.0
    assert mod.threshold_at_fpr(n50, 0.05) == 48.0  # k=2 -> 3rd largest
    assert mod.threshold_at_fpr([], 0.01) == float("inf")


def test_unigram_green_set_is_deterministic_exact_and_context_free():
    mod = _load()
    green = mod.unigram_green_set(1000)
    assert isinstance(green, frozenset)
    assert len(green) == 250
    assert green == mod.unigram_green_set(1000)
    assert green != mod.unigram_green_set(1000, key=mod.UNIGRAM_KEY + 1)
    assert 0 <= min(green) and max(green) < 1000
    # z-score: all-green tokens give a positive z, no-green tokens negative
    z_hi = mod.unigram_z(sorted(green), 1000)
    z_lo = mod.unigram_z(sorted(set(range(1000)) - green), 1000)
    assert z_hi > 0 and z_lo < 0
    # exact mean formula for half-green, half-not
    ids = sorted(green)[:100] + sorted(set(range(1000)) - green)[:100]
    p = 0.25
    expected = (100 - p * 200) / math.sqrt(200 * p * (1 - p))
    assert math.isclose(mod.unigram_z(ids, 1000), expected, rel_tol=1e-12)


def test_matched_fpr_block_reports_both_levels_and_bootstrap_ci():
    mod = _load()
    pos = [3.0, 2.0, 4.0, 1.5, 2.5]
    null = [0.0, 0.5, -0.5, 1.0, 0.2]
    row = mod.matched_fpr_block(pos, null, resamples=50, seed=7)
    assert row["n_pos"] == 5 and row["n_null"] == 5
    assert row["roc_auc"] == 1.0
    for key in ("threshold_fpr_1pct", "tpr_at_1pct_fpr", "empirical_fpr_1pct",
                "tpr_at_1pct_fpr_joint_ci", "threshold_fpr_5pct",
                "tpr_at_5pct_fpr", "tpr_at_5pct_fpr_joint_ci", "tpr_above_max_null"):
        assert key in row, key
    assert row["tpr_at_1pct_fpr"][0] == 1.0
    assert row["tpr_above_max_null"][0] == row["tpr_at_1pct_fpr"][0]
    assert row["tpr_at_5pct_fpr"][0] == 1.0
    assert len(row["tpr_at_1pct_fpr_joint_ci"]) == 2


def test_protocol_constants_and_read_sources():
    mod = _load()
    assert mod.VARIANTS == ["none", "kgw", "unigram", "synthid"]
    assert mod.FPR_LEVELS == {"1pct": 0.01, "5pct": 0.05}
    assert mod.DEFAULT_GEN_MODEL == "Qwen/Qwen2.5-7B-Instruct"
    assert mod.NLLB == {"en": "eng_Latn", "ko": "kor_Hang", "ar": "arb_Arab",
                        "de": "deu_Latn", "zh": "zho_Hans", "hi": "hin_Deva"}
    sources = mod._read_sources(RESULTS / "realmt_b2", 50)
    assert len(sources) == 800
    assert len({s["doc_id"] for s in sources}) == 50
    assert all({"sent_id", "doc_id", "gold", "source_text"} <= set(s) for s in sources)


def test_render_md_contains_matched_fpr_columns():
    mod = _load()
    zero = [0.0, 0.0, 0.0]
    row = {
        "KGW": {"n_pos": 50, "n_null": 50, "roc_auc": 0.5,
                "tpr_at_1pct_fpr": zero, "tpr_at_5pct_fpr": zero,
                "tpr_above_max_null": zero, "tpr_at_1pct_fpr_joint_ci": [0.0, 0.0],
                "tpr_at_5pct_fpr_joint_ci": [0.0, 0.0]},
        "Unigram": {"n_pos": 50, "n_null": 50, "roc_auc": 0.5,
                    "tpr_at_1pct_fpr": zero, "tpr_at_5pct_fpr": zero,
                    "tpr_above_max_null": zero, "tpr_at_1pct_fpr_joint_ci": [0.0, 0.0],
                    "tpr_at_5pct_fpr_joint_ci": [0.0, 0.0]},
        "SynthID-Text": {"n_pos": 50, "n_null": 50, "roc_auc": 0.5,
                         "tpr_at_1pct_fpr": zero, "tpr_at_5pct_fpr": zero,
                         "tpr_above_max_null": zero,
                         "tpr_at_1pct_fpr_joint_ci": [0.0, 0.0],
                         "tpr_at_5pct_fpr_joint_ci": [0.0, 0.0]},
        "Truthprint (core6)": {"document_attribution": zero,
                               "sentence_authentication": zero,
                               "docs_with_false_attribution": zero},
    }
    res = {"generator": "Qwen/Qwen2.5-7B-Instruct", "translator": mod.MT_MODEL,
           "docs": 50, "sentences": 800, "protocol": {}, "conditions": {"clean": row},
           "truthprint_valid_realization": [1.0, 0.9, 1.0]}
    md = mod.render_md(res)
    for s in ("KGW TPR@1%", "KGW TPR@5%", "Unigram TPR@1%", "SynthID TPR@5%",
              "Joint bootstrap", "Truthprint on the same unwatermarked text"):
        assert s in md
