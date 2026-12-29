"""Open-domain (LLM-written) document-level null: committed result and paper agree."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
WORK = RESULTS / "open_domain"
SCRIPT = ROOT / "code" / "scripts" / "eval_open_domain_doc_null.py"


def _load():
    return json.loads((RESULTS / "open_domain_doc_null.json").read_text(encoding="utf-8"))


def _tex():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _module():
    spec = importlib.util.spec_from_file_location("eval_open_domain_doc_null", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_evaluate_reproduces_committed_result():
    res = _module().evaluate(WORK)
    committed = _load()
    assert json.loads(json.dumps(res)) == committed


def test_sentence_null_matches_open_domain_counts():
    res = _load()
    ref = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))["false_positive"]["X1"]
    for cname, v in res["contracts"].items():
        assert v["sentence_null"]["hits"] == ref[cname]["count"]
        assert v["sentence_null"]["trials"] == ref[cname]["n"] == 85680
        assert v["doc_null"]["pairs"] == 792
        assert v["doc_null"]["false_pairs"] == 0
        assert v["doc_null"]["query_docs_with_any_false_doc"] == [0, 72]
        g = v["repetition"]["gold"]
        assert g["mean_distinct_per_doc"] == 10.0 and g["repeat_share"] == 0.0
    c = res["contracts"]
    assert c["cat4"]["sentence_null"]["hits"] == 817
    assert c["cat4"]["doc_null"]["max_sentence_matches_in_a_wrong_pair"] == 4
    assert c["cat6"]["doc_null"]["max_sentence_matches_in_a_wrong_pair"] == 2
    assert c["core6"]["sentence_null"]["hits"] == 0
    assert c["cat4"]["iid_prediction_from_sentence_floor"]["expected_false_pairs_of_792"] == 0.8569


def test_paper_states_the_open_domain_document_null_and_prop4_fix():
    tex = _tex()
    assert "tab:odpdocnull" in tex
    assert "Open-domain (LLM-written) document-level null." in tex
    assert "$0/792$ pairs" in tex
    # Proposition 4: id-addressed mode keeps a(tau), not only 2^-tau
    assert "In id-addressed mode only $2^{-\\tau}$ remains" not in tex
    assert "In id-addressed mode the search and union terms drop out" in tex
    assert "core6 measured sentence FPR $0.0041$ is below $f_{\\mathcal C}{=}5.15\\times10^{-3}$" in tex
    assert "because $22.3\\%$ of translations have an unread field" in tex
    assert "The historical plug-in $B_n(1-(1-f)^n)$ is an approximation, not a bound" in tex
    assert "The exact complete-record, semantic-only id-free pair null is $\\mathbb E_D[B_n(q_D)]$" in tex
    # notation moved to Sec. 1
    assert "\\paragraph{Notation.} A \\emph{contract} is a subset of the nine typed fields" in tex
