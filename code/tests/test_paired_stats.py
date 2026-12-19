"""`paper/results/paired_stats.json` must regenerate from the committed inputs.

The file holds the paired significance tests (exact McNemar on discordant pairs,
paired risk difference with a document-cluster bootstrap CI, discordant odds
ratio, Cohen's h, Holm-adjusted p) for the closed-domain NLLB run and the
open-domain benchmark.  No model is run; the test regenerates the file and
checks the numbers the paper quotes.
"""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def _load():
    path = Path(__file__).resolve().parent.parent / "scripts" / "eval_paired_stats.py"
    spec = importlib.util.spec_from_file_location("paired_stats", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _result() -> dict:
    return json.loads((RESULTS / "paired_stats.json").read_text(encoding="utf-8"))


def _find(family: str, contrast: str, pool: str | None = None) -> dict:
    for e in _result()["families"][family]:
        if e["contrast"] == contrast and (pool is None or e["pool"] == pool):
            return e
    raise AssertionError(f"missing contrast {family}/{contrast}/{pool}")


def test_paired_stats_matches_committed_result():
    mod = _load()
    regenerated = json.loads(json.dumps(mod.analyse(), sort_keys=True))
    committed = json.loads((RESULTS / "paired_stats.json").read_text(encoding="utf-8"))
    assert regenerated == committed


def test_mcnemar_exact_matches_known_binomial_tails():
    mod = _load()
    # 0 vs 5 discordant pairs: two-sided exact p = 2 * (1/2)^5 = 0.0625
    assert math.isclose(math.exp(mod.mcnemar_exact(0, 5)), 0.0625, rel_tol=1e-12)
    # 0 vs 3: 2 * (1/2)^3 = 0.25
    assert math.isclose(math.exp(mod.mcnemar_exact(0, 3)), 0.25, rel_tol=1e-12)
    # symmetric and no discordant pairs -> p = 1
    assert mod.mcnemar_exact(0, 0) == 0.0
    assert math.isclose(mod.mcnemar_exact(7, 12), mod.mcnemar_exact(12, 7), rel_tol=1e-12)


def test_closed_domain_contract_width_is_significant_in_both_directions():
    e = _find("closed_sentence_contracts", "core6 vs robust7", "pooled_6_conditions")
    assert e["n_pairs"] == 4800 and e["discordant_01"] == 0 and e["discordant_10"] == 500
    assert e["rate1"] == 0.74 and abs(e["rate2"] - 0.635833) < 1e-6
    assert abs(e["delta"] - 0.104167) < 1e-6
    e = _find("closed_sentence_contracts", "core6 vs full9", "pooled_6_conditions")
    assert abs(e["delta"] - 0.284583) < 1e-6
    assert e["p_exact"] == "<1e-300" and e["significant_holm_0.05"]
    e = _find("closed_document_contracts", "core6 vs full9", "pooled_300_doc_conditions")
    assert e["rate1"] == 0.96 and e["rate2"] == 0.43 and abs(e["delta"] - 0.53) < 1e-6
    assert e["p_exact"] == "2.7e-48"
    # the 50-document language gap is underpowered (3/5 discordant docs)
    e = _find("closed_document_contracts", "core6 vs full9 [hi]")
    assert e["p_exact"] == "2.5e-1"
    e = _find("closed_document_contracts", "core6 vs full9 [ar]")
    assert abs(e["rate1"] - 0.9) < 1e-9 and abs(e["rate2"] - 0.02) < 1e-9


def test_closed_domain_language_disparity():
    e = _find("closed_sentence_languages", "HI vs AR")
    assert e["n_pairs"] == 800
    assert abs(e["delta"] - 0.2825) < 1e-6
    assert e["p_exact"] == "2.1e-37" and e["significant_holm_0.05"]
    # KO and ZH do not differ after Holm adjustment
    e = _find("closed_sentence_languages", "KO vs ZH")
    assert not e["significant_holm_0.05"]
    # RT vs KO is borderline (unadjusted 0.013, Holm 0.051)
    e = _find("closed_sentence_languages", "RT vs KO")
    assert not e["significant_holm_0.05"]


def test_open_domain_contract_width_and_tier_contrasts():
    e = _find("open_sentence_contracts", "cat4 vs core6 [trans]", "trans")
    assert e["n_pairs"] == 480 and abs(e["delta"] - 0.397917) < 1e-6
    assert e["p_exact"] == "6.4e-58" and e["significant_holm_0.05"]
    e = _find("open_sentence_contracts", "cat4 vs core6 [para]", "para")
    assert abs(e["delta"] - 0.633333) < 1e-6 and e["p_exact"] == "2.6e-23"
    e = _find("open_sentence_contracts", "core6 vs full9 [trans]", "trans")
    assert abs(e["delta"] - 0.158333) < 1e-6 and e["p_exact"] == "2.6e-23"
    # on clean English cat4 and core6 are the same 92 sentences (0 discordant)
    e = _find("open_sentence_contracts", "cat4 vs core6 [clean]", "clean")
    assert e["discordant_01"] == 0 and e["discordant_10"] == 0 and e["p_exact"] == "1.0"
    # paraphrase is not the same as core6 vs full9 (3 discordant, n.s.)
    e = _find("open_sentence_contracts", "core6 vs full9 [para]", "para")
    assert not e["significant_holm_0.05"]
    # document level: cat4 holds all translated and paraphrased documents
    e = _find("open_document_contracts", "cat4 vs core6 [trans]", "trans")
    assert e["rate1"] == 1.0 and e["rate2"] == 0.25 and abs(e["delta"] - 0.75) < 1e-6
    e = _find("open_document_contracts", "cat4 vs core6 [para]", "para")
    assert e["rate1"] == 1.0 and e["rate2"] == 0.0


def test_open_domain_translation_beats_paraphrase_for_closed_fields():
    # cat4 is higher under translation than paraphrase: ZH survives Holm; KO does not
    sig = {}
    for lang in ("t1_ko", "t1_zh", "t1_de", "t1_ar"):
        e = _find("open_sentence_trans_vs_para", f"cat4: {lang} vs para")
        sig[lang] = e["significant_holm_0.05"]
    assert sig == {"t1_ko": False, "t1_zh": True, "t1_de": False, "t1_ar": False}
    for lang in ("t1_ko", "t1_zh", "t1_de", "t1_ar"):
        e = _find("open_sentence_trans_vs_para", f"core6: {lang} vs para")
        assert e["significant_holm_0.05"] and e["delta"] >= 0.299


def test_shared_edit_false_accepts():
    e = _find("open_edits_shared", "core6 vs full9 (false accept)")
    assert e["n_pairs"] == 80 and e["rate1"] == 0.0625 and e["rate2"] == 0.05
    assert not e["significant_holm_0.05"]
    e = _find("open_edits_shared", "cat4 vs core6 (false accept)")
    assert abs(e["delta"] - 0.275) < 1e-6 and e["p_exact"] == "4.8e-7"


def test_paper_quotes_paired_statistics():
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    tex = src.read_text(encoding="utf-8")
    assert "app:paired" in tex
    assert "0.398$" in tex and "$6.4\\times10^{-58}$" in tex
    assert "$+0.285$" in tex and "$p<10^{-150}$" in tex
    assert "paired\\_stats.json" in tex
