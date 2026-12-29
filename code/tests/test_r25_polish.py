"""R25: polish for the R24 third blind review's minor deductions.

Pins:
  * Limitations introduces no appendix-only number: every numeric token in
    Limitations also appears in the body (the percentage form ``99.78%`` is
    gone too; R29); the removed appendix-only values (``0.9634``,
    ``0.275/0.142``, ``$0.017/doc``) do not reappear there;
  * Table 2's equal clean ``0.767`` for cat4 and core6 is a property of the
    committed extractions (same 92/120 sentences, zero discordant pairs) and
    the caption says so;
  * the Gemini model identifiers in the paper match the committed per-row
    ``model`` fields (X1 ``gemini-3.1-flash-lite`` 840 rows; X2
    ``gemini-3.6-flash`` 24 rows; spec/attacks ``gemini-3.5-flash-lite``)
    and the paper states they are three distinct role-assigned identifiers,
    not snapshots;
  * the document-rule convention is stated: >=8/16 for the 16-sentence
    template documents, >=5/10 for the 10-sentence open-domain and Wikipedia
    documents, >=1/16 at the 1% per-sentence threshold of Sec. 8.7.
No model, no network.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"
PAPER = RESULTS.parent
CODE = Path(__file__).resolve().parents[1]


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_limitations_has_no_body_absent_numbers():
    tex = _paper_tex()
    body = tex[tex.index("\\section{Experiments}"):tex.index("\\section*{Limitations}")]
    lim = tex[tex.index("\\section*{Limitations}"):tex.index("\\section*{Ethical Considerations}")]
    for gone in ("0.9634", "0.275", "0.142", "0.017/doc", "MAD", "notes overlap", "fluency QWK"):
        assert gone not in lim, gone
    # R29: appendix-only details no longer appear in Limitations (they stay in
    # Appendix Y / T): the raw/alpha 1.000 pair, the 99.78% form, the cell ids,
    # the 50-unit pooling phrase, the extractor-subset count and T4x2.
    for gone in ("99.78", "raw $1.000$", "\\alpha{=}1.000", "TPH-002", "TPH-042",
                 "one of $50$ units", "Krippendorff", "six sentences", "T4$\\times2$"):
        assert gone not in lim, gone
    toks = []
    for t in re.findall(r"\d+(?:[\.,{}]+\d+)*(?:\\%|%)?", lim):
        if t not in toks:
            toks.append(t)
    missing = [t for t in toks if t not in body]
    # every numeric token in Limitations now also appears in the body
    assert missing == [], missing
    assert "449/450" in body


def test_table2_clean_equality_recomputed_from_committed_extractions():
    sys.path.insert(0, str(CODE))
    from truthprint.open_domain import canonical_open_invariants
    work = RESULTS / "open_domain"
    docs = sorted(_read_jsonl(work / "01_documents.jsonl"), key=lambda r: r["sent_id"])
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}
    recs = {}
    for r in _read_jsonl(work / "05_extractions.jsonl"):
        if r["extractor"] == "X1" and r["condition"] == "clean":
            recs[r["sent_id"]] = canonical_open_invariants(r.get("pred") or {})
    cat4 = ["polarity", "quantity", "time_dir", "attribution"]
    core6 = ["polarity", "quantity", "time_dir", "attribution", "predicate", "agent"]
    sids = [r["sent_id"] for r in docs]
    ok4 = {s: all(recs[s].get(f) == gold[s].get(f) for f in cat4) for s in sids}
    ok6 = {s: all(recs[s].get(f) == gold[s].get(f) for f in core6) for s in sids}
    assert (sum(ok4.values()), sum(ok6.values()), len(sids)) == (92, 92, 120)
    assert round(sum(ok4.values()) / len(sids), 3) == 0.767
    assert round(sum(ok6.values()) / len(sids), 3) == 0.767
    # zero discordant pairs: no sentence passes one contract and fails the other
    assert all(ok4[s] == ok6[s] for s in sids)
    # every miss fails on a shared closed categorical, never only on open fields
    misses = [s for s in sids if not ok6[s]]
    assert len(misses) == 28
    assert all(not ok4[s] for s in misses)


def test_table2_caption_states_rule_and_clean_equality():
    tex = _paper_tex()
    i = tex.index("\\label{tab:opendomain}")
    table = tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]
    cap = table[:table.index("\\label{tab:opendomain}")]
    assert "$\\ge5/10$ rule" in cap
    assert "Clean cat4 $=$ core6 $=0.767$" in cap
    assert "same $92/120$ sentences" in cap
    assert "zero discordant pairs" in cap


def test_model_identifiers_match_committed_logs_and_are_distinguished():
    cfg = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))["config"]["models"]
    assert cfg["spec"]["model"] == cfg["T1"]["model"] == cfg["P"]["model"] == cfg["F"]["model"] == "gemini-3.5-flash-lite"
    assert cfg["X1"]["model"] == "gemini-3.1-flash-lite"
    assert cfg["X2"]["model"] == "gemini-3.6-flash"
    cnt = Counter((r["extractor"], r["model"]) for r in _read_jsonl(RESULTS / "open_domain" / "05_extractions.jsonl"))
    assert cnt[("X1", "gemini-3.1-flash-lite")] == 840
    assert cnt[("X2", "gemini-3.6-flash")] == 24
    assert cnt[("X3", "nvidia/nemotron-3-ultra-550b-a55b:free")] == 24
    tex = _paper_tex()
    assert "\\texttt{gemini-3.1-\\allowbreak flash-\\allowbreak lite}, extractor X1" in tex
    ai = tex[tex.index("Use of AI assistants"):]
    for s in ("three distinct role-assigned model identifiers",
              "\\texttt{gemini-3.6-flash} is not a lite variant",
              "committed per-row \\texttt{model} fields and the benchmark config",
              "no provider snapshot ID was recorded"):
        assert s in ai, s


def test_document_rule_convention_stated():
    tex = _paper_tex()
    setup_i = tex.index("\\paragraph{Setup.}")
    setup = tex[setup_i:tex.index("\\subsection{Surface carriers", setup_i)]
    assert "Document rules are majorities by length" in setup
    assert "$\\ge8/16$ for these $16$-sentence template documents" in setup
    assert "$\\ge5/10$ for the $10$-sentence open-domain and Wikipedia documents" in setup
    assert "$\\ge1/16$ at the $1\\%$ per-sentence threshold of Sec.~\\ref{sec:baselines}" in setup
    i = tex.index("\\label{tab:holdout}")
    t1 = tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]
    assert "$\\ge8/16$ rule" in t1
    i = tex.index("\\label{tab:opendomain}")
    t2 = tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]
    assert "$\\ge5/10$ rule" in t2
    assert "$0.0625{=}1/16$-sentence document rule, not the $\\ge8/16$ rule" in tex
