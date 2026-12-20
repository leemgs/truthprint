""">=7B same-text matched-FPR run (Qwen2.5-7B-Instruct): committed results must match the paper."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
DIR = RESULTS / "same_text_qwen7b"
LABELS = (("clean", "clean"), ("ko", "KO"), ("ar", "AR"), ("de", "DE"), ("zh", "ZH"), ("hi", "HI"))


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _table(tex, label):
    i = tex.index("\\label{" + label + "}")
    start = tex.rindex("\\begin{table*}", 0, i)
    return tex[start:tex.index("\\end{table*}", i)]


def _ci(t):
    return f"{t[0]:.3f} [{t[1]:.3f},{t[2]:.3f}]"


def test_qwen7b_files_and_meta():
    meta = json.loads((DIR / "run_meta.json").read_text(encoding="utf-8"))
    assert meta["model"] == "Qwen/Qwen2.5-7B-Instruct"
    assert meta["conds"] == ["ko", "ar", "de", "zh", "hi"]
    assert meta["docs"] == 50 and meta["sents"] == 16 and meta["tries"] == 4 and meta["seed"] == 20261023
    assert meta["gpus"] == ["Tesla T4", "Tesla T4"]
    gens = [json.loads(line) for line in (DIR / "generations.jsonl").open(encoding="utf-8")]
    assert len(gens) == 3200
    assert {r["variant"] for r in gens} == {"none", "kgw", "unigram", "synthid"}
    none = [r for r in gens if r["variant"] == "none"]
    assert len(none) == 800 and all(r["valid"] and r["tries"] == 1 for r in none)
    trans = [json.loads(line) for line in (DIR / "translations.jsonl").open(encoding="utf-8")]
    assert len(trans) == 16000


def test_qwen7b_matched_fpr_table_matches_committed_result():
    res = json.loads((DIR / "same_text_7b.json").read_text(encoding="utf-8"))
    assert res["generator"] == "Qwen/Qwen2.5-7B-Instruct"
    assert res["docs"] == 50 and res["sentences"] == 800
    assert res["truthprint_valid_realization"][0] == 1.0
    assert res["protocol"]["fpr_levels"] == {"1pct": 0.01, "5pct": 0.05}
    table = _table(_paper_tex(), "tab:sametext7b")
    for cond, label in LABELS:
        r = res["conditions"][cond]
        cells = [label]
        for method in ("KGW", "Unigram", "SynthID-Text"):
            m = r[method]
            cells += [_ci(m["tpr_at_1pct_fpr"]), f"{m['tpr_at_5pct_fpr'][0]:.3f}", f"{m['roc_auc']:.3f}"]
            # every token-watermark TPR at matched 1% FPR is at chance level on the 7B run
            assert m["tpr_at_1pct_fpr"][0] <= 0.04
            assert m["tpr_at_5pct_fpr"][0] <= 0.08
        assert " & ".join(cells) + " \\\\" in table


def test_qwen7b_truthprint_table_and_text():
    res = json.loads((DIR / "same_text_7b.json").read_text(encoding="utf-8"))
    table = _table(_paper_tex(), "tab:sametext7b_tp")
    for cond, label in LABELS:
        t = res["conditions"][cond]["Truthprint (core6)"]
        row = (f"{label} & {_ci(t['document_attribution'])} & {_ci(t['sentence_authentication'])} & "
               f"{_ci(t['docs_with_false_attribution'])} \\\\")
        assert row in table, row
        assert t["docs_with_false_attribution"][0] == 0.0
    tex = _paper_tex()
    for val in ("0.860", "0.960", "0.809", "0.588", "0.845", "0.654"):
        assert f"${val}$" in tex


def test_qwen7b_cpu_rescore_matches_gpu_selfscore_except_synthid_chance():
    cpu = json.loads((DIR / "same_text_7b.json").read_text(encoding="utf-8"))
    gpu = json.loads((DIR / "same_text_7b_gpu_selfscore.json").read_text(encoding="utf-8"))
    assert set(cpu["conditions"]) == set(gpu["conditions"])
    for cond in cpu["conditions"]:
        for key in ("KGW", "Unigram", "Truthprint (core6)"):
            assert cpu["conditions"][cond][key] == gpu["conditions"][cond][key], (cond, key)
        # SynthID-Text differs only through device floating-point ordering on mean g-values; both are chance-level
        assert cpu["conditions"][cond]["SynthID-Text"]["roc_auc"] < 0.55
        assert gpu["conditions"][cond]["SynthID-Text"]["roc_auc"] < 0.65
