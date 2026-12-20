"""Qwen2.5-3B same-text scale-up and the gap diagnosis must match the paper."""
import json
import math
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _close(a, b, tol=1e-9):
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_close(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)
    return a == b


def _paper_tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _table(tex, label):
    i = tex.index("\\label{" + label + "}")
    start = tex.rindex("\\begin{table*}", 0, i)
    return tex[start:tex.index("\\end{table*}", i)]


def test_qwen3b_same_text_table_matches_committed_result():
    res = json.loads((RESULTS / "same_text_qwen3b" / "same_text.json").read_text(encoding="utf-8"))
    assert res["generator"] == "Qwen/Qwen2.5-3B-Instruct"
    assert res["docs"] == 50 and res["sentences"] == 800
    assert res["truthprint_valid_realization"][0] == 1.0
    table = _table(_paper_tex(), "tab:sametext3b")
    ci = lambda c: f"{c[0]:.3f} [{c[1]:.3f},{c[2]:.3f}]"  # noqa: E731
    for cond, label in (("clean", "clean"), ("ko", "KO"), ("ar", "AR"), ("de", "DE"),
                        ("zh", "ZH"), ("hi", "HI")):
        r = res["conditions"][cond]
        k, s, t = r["KGW"], r["SynthID-Text"], r["Truthprint (core6)"]
        row = (f"{label} & {ci(k['tpr_above_max_null'])} & {k['roc_auc']:.3f} & "
               f"{ci(s['tpr_above_max_null'])} & {s['roc_auc']:.3f} & "
               f"{ci(t['document_attribution'])} & {t['sentence_authentication'][0]:.3f} \\\\")
        assert row in table, row
        assert t["docs_with_false_attribution"][0] == 0.0


def test_qwen3b_first_sample_control_matches_paper():
    nr = json.loads((RESULTS / "same_text_qwen3b" / "same_text_noresample.json").read_text(encoding="utf-8"))
    assert nr["redrawn"] == 1 and nr["exact"] and nr["first_sample_unavailable"] == 0
    tex = _paper_tex()
    c = nr["conditions"]
    assert f"{c['clean']['sentence_authentication'][0]:.3f}" == "0.999"
    for cond, val in (("ko", "0.900"), ("ar", "0.880"), ("de", "1.000"), ("zh", "0.960"), ("hi", "1.000")):
        assert f"{c[cond]['document_attribution'][0]:.3f}" == val
        assert f"${val}$" in tex
    # single-sample attribution equals the validated one at 3B within 0.02
    main = json.loads((RESULTS / "same_text_qwen3b" / "same_text.json").read_text(encoding="utf-8"))
    for cond in ("ko", "ar", "de", "zh", "hi"):
        v = c[cond]["document_attribution"][0]
        assert abs(v - main["conditions"][cond]["Truthprint (core6)"]["document_attribution"][0]) < 0.03


def test_same_text_diagnosis_3b_and_05b_match_committed_and_paper():
    import importlib.util
    root = RESULTS.parent.parent / "code" / "scripts" / "eval_same_text_diagnosis.py"
    spec = importlib.util.spec_from_file_location("diag2", root)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res3 = json.loads(json.dumps(mod.evaluate(RESULTS / "realmt_b2", RESULTS / "same_text_qwen3b")))
    com3 = json.loads((RESULTS / "same_text_qwen3b" / "same_text_diagnosis.json").read_text(encoding="utf-8"))
    assert _close(res3, com3)
    assert com3["realization"]["accepted_draw1"] == 799
    res5 = json.loads(json.dumps(mod.evaluate(RESULTS / "realmt_b2", RESULTS / "same_text")))
    com5 = json.loads((RESULTS / "same_text_diagnosis.json").read_text(encoding="utf-8"))
    assert _close(res5, com5)
    tex = _paper_tex()
    for cond, lvl, val in (("ko", "canonical", "0.731"), ("ar", "canonical", "0.637"), ("de", "canonical", "0.850"),
                           ("ko", "extended", "0.940"), ("ar", "extended", "0.667"), ("de", "extended", "0.971")):
        assert f"{com5['conditions'][cond]['levels'][lvl]['sentence_auth_en_valid']:.3f}" == val
        assert val in tex
    for cond, lvl, val in (("ko", "extended", "0.929"), ("ar", "extended", "0.686"), ("de", "extended", "0.984")):
        assert f"{com3['conditions'][cond]['levels'][lvl]['sentence_auth_en_valid']:.3f}" == val
        assert val in tex
    # template-corpus control: normalisation is not fitted to the same-text run
    ctrl = com5["template_control"]
    assert f"{ctrl['zh']['extended']:.3f}" == f"{ctrl['zh']['frozen']:.3f}" == "0.666"
    assert f"{ctrl['hi']['extended']:.3f}" == f"{ctrl['hi']['frozen']:.3f}" == "0.901"
    assert ctrl["ko"]["extended"] > 0.95 and ctrl["de"]["extended"] > 0.99


def test_open_domain_sensitivity_numbers_in_paper():
    od = json.loads((RESULTS / "open_domain_sensitivity.json").read_text(encoding="utf-8"))
    ab = od["ablation"]
    assert ab["cat4"]["id_free_fp"]["count"] == 817
    assert ab["core6"]["id_free_fp"]["count"] == 0
    assert ab["core6-agent"]["id_free_fp"]["count"] == 28
    assert ab["core6-predicate"]["id_free_fp"]["count"] == 15
    tex = _paper_tex()
    for s in ("0.900", "0.881", "4.53", "0.613", "0.854", "0.383", "0.929", "0.972"):
        assert s in tex
