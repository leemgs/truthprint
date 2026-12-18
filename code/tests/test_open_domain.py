"""Open-domain natural-text benchmark: units and paper consistency.

Covers the open-vocabulary canonicaliser, the batch extraction prompt/parser,
the contract-collision-floor helpers, and verifies that the committed
``paper/results/open_domain.json`` reproduces offline from the committed raw
records and matches the tables and numbers in the manuscript.
"""
import importlib.util
import json
import math
from pathlib import Path

from truthprint.open_domain import (
    build_batch_prompt, canonical_entity, canonical_open_invariants,
    canonical_predicate, contract_collision_floor, crossover_vocabulary,
    parse_batch_response,
)

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
WORK = RESULTS / "open_domain"


def _paper_tex() -> str:
    src = ROOT / "paper" / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = ROOT / "paper" / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _load_script():
    path = ROOT / "code" / "scripts" / "eval_open_domain.py"
    spec = importlib.util.spec_from_file_location("eval_open_domain", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_canonical_open_invariants_surface_normalisation():
    a = canonical_open_invariants({
        "agent": "The Ministry of Energy", "patient": "three coal subsidy programs",
        "predicate": "suspended", "polarity": "Positive", "quantity": "3",
        "time_dir": "last year", "modality": "plain fact",
        "attribution": "none", "causation": "because"})
    b = canonical_open_invariants({
        "agent": "energy ministries", "patient": "coal subsidy program",
        "predicate": "SUSPEND", "polarity": "positive", "quantity": 3,
        "time_dir": "previous", "modality": "asserted",
        "attribution": "none", "causation": "cause"})
    assert a == b
    assert canonical_entity("The Ministry of Energy") == "energy ministry"
    assert canonical_entity("three energy ministries") == "energy ministry"
    assert canonical_predicate("phased out") == canonical_predicate("PHASE OUT") == "PHAS OUT"
    assert canonical_predicate("reduced") == canonical_predicate("reduce") == "REDUC"
    assert canonical_open_invariants({})["quantity"] is None


def test_batch_prompt_and_parser():
    prompt, ids = build_batch_prompt([("en", "One sentence."), ("ko", "한 문장.")])
    assert ids == [1, 2]
    assert "[ko]" in prompt and "One sentence." in prompt
    raw = ('```json\n[{"idx":2,"agent":"Ministry of Energy","patient":"coal subsidies",'
           '"predicate":"suspended","polarity":"negative","quantity":"2","time_dir":"last year",'
           '"modality":"possible","attribution":"report","causation":"none"},'
           '{"idx":1,"agent":"grain board","patient":"export quotas","predicate":"SUSPEND",'
           '"polarity":"positive","quantity":5,"time_dir":"none","modality":"asserted",'
           '"attribution":"none","causation":"purpose"}]```')
    out = parse_batch_response(raw, ["s1", "s2"])
    assert out["s2"]["agent"] == "energy ministry"
    assert out["s2"]["patient"] == "coal subsidy"
    assert out["s2"]["predicate"] == "SUSPEND"
    assert out["s2"]["time_dir"] == "previous"
    assert out["s1"]["predicate"] == "SUSPEND" and out["s1"]["quantity"] == 5
    # unparsable reply -> honest all-None abstention
    empty = parse_batch_response("not json", ["s1"])
    assert all(v is None for v in empty["s1"].values())


def test_collision_floor_and_crossover():
    recs = [{"a": 1, "b": "x"}, {"a": 2, "b": "x"}, {"a": 1, "b": "y"}]
    floor = contract_collision_floor(recs, ["a", "b"])
    # P(a) = (1/3, 2/3) -> collision 5/9; P(b) = (2/3, 1/3) -> collision 5/9
    assert math.isclose(floor["collision_floor"], 25.0 / 81.0)
    assert math.isclose(floor["per_field"]["a"]["collision_prob"], 5.0 / 9.0)
    assert math.isclose(floor["collision_entropy_bits"], -math.log2(25.0 / 81.0))
    v = crossover_vocabulary(0.5, 2, 32)
    assert math.isclose(0.5 * v ** -2, 2.0 ** -32)


def test_open_domain_score_reproduces_committed_run():
    mod = _load_script()
    res = mod.score(WORK)
    saved = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))
    assert json.dumps(res, sort_keys=True) == json.dumps(saved, sort_keys=True)


def test_open_domain_contract_width_table_matches_committed_run():
    res = json.loads((RESULTS / "open_domain.json").read_text(encoding="utf-8"))
    tex = _paper_tex()
    i = tex.index("\\label{tab:opendomain}")
    table = tex[tex.rindex("\\begin{table}", 0, i):tex.index("\\end{table}", i)]
    rows = {}
    for line in table.splitlines():
        if "&" in line and line.rstrip().endswith("\\\\"):
            cells = [c.strip() for c in line.rstrip()[:-2].split("&")]
            rows[cells[0]] = cells[1:]
    for cname in ("cat4", "cat6", "core6", "full9"):
        w = res["contract_width"][cname]
        cells = rows[cname]
        assert cells[0] == f"{w['clean'][0]:.3f}", (cname, cells)
        assert cells[1] == f"{w['para'][0]:.3f}", (cname, cells)
        assert cells[2] == f"{w['translated'][0]:.3f}", (cname, cells)
        assert cells[3] == f"{w['translated_doc'][0]:.3f}", (cname, cells)
        f = w["collision_floor"]
        exp = int(math.floor(math.log10(f)))
        assert cells[4] == f"${f / 10 ** exp:.1f}\\times10^{{{exp}}}$", (cname, cells[4], f)
        assert cells[5] == f"{w['H2_bits']:.2f}", (cname, cells)
    # collision floors, measured id-free false matches and free-edit rejection in the text
    for s in ("$0.767$", "$0.042$", "$0.608$", "$0.360$", "$0.202$", "$0.758$", "$0.675$",
              "$0.938$", "$0.950$", "817/85{,}680", "202/85{,}680", "0/85{,}680",
              "92/120", "0.062 [0.027,0.138]", "0.050 [0.023,0.105]"):
        assert s in tex, s
    assert res["edit"]["X1"]["core6"]["in_contract"]["false_accept"][0] == 0.0625
    assert res["edit"]["X1"]["core6"]["in_contract"]["tamper_rejection"][0] == 0.9375
    assert res["edit"]["X1"]["full9"]["in_contract"]["tamper_rejection"][0] == 0.95
    assert res["false_positive"]["X1"]["core6"]["count"] == 0
    assert res["false_positive"]["X1"]["cat4"]["count"] == 817
    assert res["conditional_on_clean_core6"]["X1"]["n_clean_ok"] == 92
