"""Same-text deterministic robust-hash baselines and unseen-template stress:
committed results reproduce the same-text Truthprint protocol and paper quotes."""
import importlib.util
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
STB = RESULTS / "same_text_deterministic_baselines.json"
UNSEEN = RESULTS / "unseen_template_stress.json"


def _load(name):
    root = RESULTS.parent.parent / "code" / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, root)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tex() -> str:
    src = RESULTS.parent / "main.tex"
    if not src.exists():
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def test_meaning_digest_row_reproduces_committed_same_text_runs():
    stb = json.loads(STB.read_text(encoding="utf-8"))["generators"]
    for key, sub in (("qwen7b", "same_text_qwen7b"), ("mistral7b", "same_text_mistral7b")):
        com = json.loads((RESULTS / sub / "same_text_7b.json").read_text(encoding="utf-8"))
        for cond, r in stb[key]["conditions"].items():
            ours = r["meaning-digest"]
            theirs = com["conditions"][cond]["Truthprint (core6)"]
            assert abs(ours["doc_attribution"][0] - theirs["document_attribution"][0]) < 1e-4, (key, cond)
            assert abs(ours["sentence_tpr"] - theirs["sentence_authentication"][0]) < 1e-4, (key, cond)


def test_deterministic_hash_baselines_fail_translation_at_matched_fpr():
    stb = json.loads(STB.read_text(encoding="utf-8"))["generators"]
    for key in ("qwen7b", "mistral7b"):
        for cond, r in stb[key]["conditions"].items():
            for m in ("SimHash-token", "MinHash-char3", "exact-hash"):
                assert r[m]["doc_attribution"][0] == 0.0, (key, cond, m)
            # exact hash rejects every tamper but does not survive translation
        assert stb[key]["tamper_rejection"]["exact-hash"][0] == 1.0
        for m in ("SimHash-token", "MinHash-char3", "lexical-coverage"):
            assert stb[key]["tamper_rejection"][m][0] <= 0.02, (key, m)


def test_robust_hash_validators_are_deterministic():
    mod = _load("eval_same_text_deterministic_baselines")
    t = "the developer must not have fixed the memory leak on the following day."
    a, b = mod.token_simhash(t), mod.token_simhash(t)
    assert a == b and 0 <= a < (1 << 64)
    assert mod.hamming64(a, a) == 0
    other = "the engineer fixed 3 server errors because of the outage."
    assert 0 < mod.hamming64(a, mod.token_simhash(other)) <= 64


def test_unseen_template_stress_recomputes_from_committed_facts():
    mod = _load("eval_unseen_template_stress")
    res = json.loads(json.dumps(mod.evaluate(RESULTS / "realmt_b2")))
    assert res == json.loads(UNSEEN.read_text(encoding="utf-8"))
    um = res["templates"]["unseen_template"]["frozen"]
    # success: closed-class polarity survives; failures: every open-class field at 0
    assert um["field_recovery"]["polarity"] == 1.0
    for fld in ("agent", "patient", "predicate", "time_dir"):
        assert um["field_recovery"][fld] == 0.0
    assert um["core6_exact"][0] == 0.0
    seen = res["templates"]["seen_template"]["frozen"]
    assert seen["core6_exact"][0] == 1.0
    # digit-bearing time phrases ("24 hours prior/hence") are misread as quantity
    assert um["quantity_recovery_by_time_phrase"]["24 hours prior"] < 0.5
    assert um["quantity_recovery_by_time_phrase"]["the day just past"] == 1.0


def test_paper_quotes_new_baseline_and_stress_numbers():
    tex = _tex()
    stb = json.loads(STB.read_text(encoding="utf-8"))["generators"]["qwen7b"]["conditions"]
    assert f"{stb['de']['meaning-digest']['doc_attribution'][0]:.3f}" in tex
    assert "unseen-template" in tex or "unseen template" in tex
