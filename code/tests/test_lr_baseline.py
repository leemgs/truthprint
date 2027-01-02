"""Counterfactual likelihood-ratio verifier baseline (R7, 2027-01-02).

Pins ``paper/results/lr_baseline.json`` and the App. Z.16 reporting.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
PAPER = RESULTS.parent
CODE = Path(__file__).resolve().parents[1]


def _load():
    return json.loads((RESULTS / "lr_baseline.json").read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_template_exact_reference_reproduces_committed():
    t = _load()["template"]
    assert t["cat4"]["exact_d0"]["doc_tpr_idaddressed"] == 1.0
    assert t["cat4"]["exact_d0"]["idfree_false_pairs"] == 742
    assert abs(t["core6"]["exact_d0"]["doc_tpr_idaddressed"] - 0.96) < 1e-9
    assert t["core6"]["exact_d0"]["idfree_false_pairs"] == 0
    assert abs(t["core6"]["exact_d0"]["edit_false_accept"] - 0.002333) < 1e-6
    assert abs(t["closed5"]["exact_d0"]["doc_tpr_idaddressed"] - 0.983333) < 1e-5
    assert t["closed5"]["exact_d0"]["idfree_false_pairs"] == 9
    assert abs(t["full9"]["exact_d0"]["doc_tpr_idaddressed"] - 0.43) < 1e-9
    assert abs(t["full9"]["exact_d0"]["edit_false_accept"] - 0.009375) < 1e-6


def test_template_lr_at_1pct_and_half_pct():
    t = _load()["template"]
    lr = t["core6"]["lr"]
    assert abs(lr["sentence_tpr"] - 0.983958) < 1e-5
    assert lr["doc_tpr_idaddressed"] == 1.0
    assert lr["idfree_false_pairs"] == 10 and lr["idfree_pairs"] == 14700
    assert abs(lr["edit_false_accept"] - 0.105667) < 1e-5
    # the 0.5%-FPR operating point with zero id-free false pairs and 0.47% edit FA
    s = [m for m in t["core6"]["lr_sweep"] if m["target_sentence_fpr"] == 0.005][0]
    assert abs(s["sentence_tpr"] - 0.841458) < 1e-5
    assert s["doc_tpr_idaddressed"] == 1.0
    assert s["idfree_false_pairs"] == 0
    assert abs(s["edit_false_accept"] - 0.004667) < 1e-5
    # full9 at 0.1% FPR: TPR 0.969, edit FA 20.8%
    f = [m for m in t["full9"]["lr_sweep"] if m["target_sentence_fpr"] == 0.001][0]
    assert abs(f["sentence_tpr"] - 0.968958) < 1e-5
    assert abs(f["edit_false_accept"] - 0.208333) < 1e-5
    # cat4 LR at 1% FPR
    c = t["cat4"]["lr"]
    assert abs(c["sentence_tpr"] - 0.521875) < 1e-5
    assert abs(c["doc_tpr_idaddressed"] - 0.636667) < 1e-5
    assert abs(c["edit_false_accept"] - 0.000833) < 1e-5


def test_wikipedia_and_open_domain():
    w = _load()["wikipedia"]
    assert w["cat4"]["exact_d0"]["idfree_false_pairs"] == 57306
    assert w["core6"]["exact_d0"]["idfree_false_pairs"] == 40
    assert w["core6"]["exact_d0"]["idfree_pairs"] == 73304
    assert w["full9"]["exact_d0"]["idfree_false_pairs"] == 14
    assert abs(w["core6"]["exact_d0"]["idfree_false_pair_rate"] - 0.000546) < 1e-6
    # no LR operating point is usable on Wikipedia
    assert not any(m["usable_docTPR>=0.5_and_idfree_falsepair<=0.01"]
                   for c in w for m in w[c]["lr_sweep"])
    o = _load()["open_domain"]
    assert o["cat4"]["exact_d0"]["doc_tpr_idaddressed"] == 1.0
    assert abs(o["core6"]["exact_d0"]["doc_tpr_idaddressed"] - 1 / 3) < 1e-6
    assert abs(o["core6"]["lr"]["sentence_tpr"] - 0.115278) < 1e-5
    assert o["core6"]["lr"]["doc_tpr_idaddressed"] == 0.0
    # closed contracts keep a usable LR point on open-domain paraphrase/translation
    usable = [(c, m["target_sentence_fpr"]) for c in o for m in o[c]["lr_sweep"]
              if m["usable_docTPR>=0.5_and_idfree_falsepair<=0.01"]]
    assert ("cat4", 0.01) in usable
    assert ("closed5", 0.01) in usable


def test_recomputes_deterministically():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "lr_baseline"
        subprocess.run([sys.executable, str(CODE / "scripts" / "eval_lr_baseline.py"),
                        "--out", str(out)], check=True, capture_output=True)
        got = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert got == _load()


def test_paper_reports_lr_baseline():
    tex = _paper_tex()
    for s in ("likelihood-ratio", "0.984", "0.841", "10.6\\%", "0.47\\%", "73{,}304"):
        assert s in tex, s
