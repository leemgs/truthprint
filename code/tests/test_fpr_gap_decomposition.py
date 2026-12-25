"""FPR gap decomposition: measured id-addressed sentence FPR vs f_C.

Pins ``paper/results/fpr_gap_decomposition.json`` -- recomputed offline from
the committed closed-domain run by ``scripts/eval_fpr_gap_decomposition.py``
-- and the numbers quoted in Proposition 4 and App. W.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
SCRIPT = ROOT / "code" / "scripts" / "eval_fpr_gap_decomposition.py"


def _load():
    return json.loads((RESULTS / "fpr_gap_decomposition.json").read_text(encoding="utf-8"))


def _tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8").replace("\\allowbreak ", "").replace("\\allowbreak", "")


def _script():
    spec = importlib.util.spec_from_file_location("eval_fpr_gap_decomposition", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_committed_decomposition_counts_and_ratios():
    c = _load()["core6"]
    assert c["n_translations"] == 4800
    assert c["trials"] == 3835200
    assert c["hits_total"] == 15730
    assert abs(c["sentence_fpr"][0] - 15730 / 3835200) < 1e-6
    assert abs(c["sentence_fpr"][1] - 0.004038) < 1e-5
    assert abs(c["sentence_fpr"][2] - 0.004166) < 1e-5
    assert c["complete_records"] == 3731 and c["incomplete_records"] == 1069
    assert c["complete_records"] + c["incomplete_records"] == 4800
    assert abs(c["complete_share"] - 0.777292) < 1e-5
    assert abs(c["incomplete_share"] - 0.222708) < 1e-5
    # all accepts come from complete records; conditional rate matches f_C
    assert c["hits_complete"] == 15730 and c["hits_incomplete"] == 0
    assert abs(c["fpr_conditional_complete"][0] - 15730 / (3731 * 799)) < 1e-6
    assert abs(c["fpr_conditional_complete"][1] - 0.005195) < 1e-5
    assert abs(c["fpr_conditional_complete"][2] - 0.005360) < 1e-5
    # nominal f_C is the App. Z.5 core6 value; the released ledger's own
    # pairwise collision probability (187 distinct) is 5.34e-3
    ea = json.loads((RESULTS / "estimator_audit.json").read_text(encoding="utf-8"))
    assert abs(c["nominal_f_C"] - ea["contracts"]["core6"]["f_C"]) < 1e-7
    assert abs(c["nominal_f_C"] - 0.00515019) < 1e-6
    assert abs(c["released_ledger_pairwise_collision"] - 0.00534418) < 1e-6
    assert abs(c["ratio_measured_to_f_C"] - 0.7964) < 1e-3
    assert abs(c["gap_absolute"] - 0.0010487) < 1e-6
    assert abs(c["gap_relative"] - 0.2036) < 1e-3
    assert abs(c["ratio_conditional_complete_to_ledger_collision"] - 0.9874) < 1e-3
    assert abs(c["mixture_prediction_complete_share_times_f_C"] - 0.0040032) < 1e-6
    assert sum(_load()["missing_field_combinations"].values()) == 1069


def test_recompute_matches_committed_result():
    res = _script().evaluate(RESULTS / "realmt_b2")
    assert json.loads(json.dumps(res)) == _load()


def test_paper_states_the_gap_and_its_source():
    tex = _tex()
    # Proposition 4 body and App. Z.4 (lemma) no longer say "consistent with f_C"
    assert "consistent with $f_{\\mathcal C}{=}5.15\\times10^{-3}$." not in tex
    assert "the measured id-addressed sentence FPR at $\\tau{=}32$ is $0.0041$" in tex
    assert "$0.00105$ ($20.4\\%$) below $f_{\\mathcal C}{=}5.15\\times10^{-3}$" in tex
    assert "$0.00528$ ($[0.00520,0.00536]$" in tex
    assert "eval\\_fpr\\_gap\\_decomposition.py" in tex
    assert "fpr\\_gap\\_decomposition.md" in tex
    assert "a3a766be0a955f23" in tex
    # App. W A paragraph carries the decomposition
    assert "1{,}069$ of $4{,}800$ translations ($22.3\\%$)" in tex


def test_per_condition_table_reproduces_contract_ablation():
    tex = _tex()
    ca = json.loads((RESULTS / "contract_ablation.json").read_text(encoding="utf-8"))
    assert "label{tab:percond}" in tex
    i = tex.index("Per-condition sentence TPR and document attribution")
    block = tex[i:tex.index("\\end{table}", i)]
    for name in ("core6", "robust7", "full9"):
        row = ca["contracts"][name]["per_condition"]
        cells = [f"{row[c]['sentence_tpr']:.3f}" for c in ("rt", "ko", "hi", "zh", "ar", "de")]
        assert f"{name}   & " + " & ".join(cells) in block.replace("  ", " ").replace("   &", " &") or \
            all(f"{row[c]['sentence_tpr']:.3f}" in block for c in ("rt", "ko", "hi", "zh", "ar", "de"))
        for c in ("rt", "ko", "hi", "zh", "ar", "de"):
            assert f"{row[c]['document_attribution']:.2f}" in block
    # the body sentence cited the per-condition source
    assert "AR $0.02$, ZH $0.08$ doc; App.~\\ref{app:ablation}, Table~\\ref{tab:percond}" in tex
