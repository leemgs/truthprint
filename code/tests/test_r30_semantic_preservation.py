"""R30: independent semantic-preservation checks, natural-text error taxonomy, threshold
sweep and back-translation round trip — committed results and paper text.

Standard library only (no model, no network).  Pins the six result JSON files written
by ``code/scripts/{eval_realdoc_2b_taxonomy,eval_realdoc_2b_threshold_sweep,
eval_nli_preservation_paraphrase,eval_nli_preservation_translations,
eval_potion_preservation,eval_backtranslation_roundtrip}.py``, the App. Z.14 section
(kept in ``main.tex`` and mirrored verbatim in ``appendix_moved/S6_lexical_audit.tex``),
the guide label bridge and the dataset manifest entry.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
RESULTS = PAPER / "results"


def _json(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


# --------------------------------------------------------------------------- #
# T1-1 taxonomy
# --------------------------------------------------------------------------- #
def test_taxonomy_reported_matches_and_none_gold_split():
    t = _json("realdoc_2b_taxonomy.json")
    g = t["gold"]
    assert (g["n_sentences"], g["n_clean_complete_core6"], g["n_incomplete_clean"]) == (1200, 816, 384)
    rep = t["reported_core6_match_on_translated_pool"]
    assert (rep["rows_present"], rep["core6_matches"], rep["gold_none_match"]) == (3760, 120, 67)
    assert rep["clean_complete_rows"] == 2542 and rep["clean_complete_core6_matches"] == 53
    assert round(rep["clean_complete_core6_match_rate"]["rate"], 4) == 0.0209
    # the 53 clean-complete + 67 gold-None matches partition the 120 reported matches
    assert rep["clean_complete_core6_matches"] + rep["gold_none_match"] == rep["core6_matches"]


def test_taxonomy_field_decomposition_is_misread_dominated():
    t = _json("realdoc_2b_taxonomy.json")
    tp = t["core6_field_decomposition"]["translated_pooled_clean_complete"]
    expect = {
        "polarity": (2354, 0, 188), "quantity": (2138, 183, 221),
        "time_dir": (1882, 0, 660), "attribution": (2419, 0, 123),
        "predicate": (350, 559, 1633), "agent": (407, 1157, 978),
    }
    for f, (m, a, mi) in expect.items():
        v = tp[f]
        assert (v["match"], v["abstention"], v["misread"]) == (m, a, mi), f
        assert v["n"] == 2542
    assert tp["predicate"]["strict_raw_match"] == 348
    assert round(tp["predicate"]["match_rate"]["rate"], 3) == 0.138
    assert round(tp["agent"]["match_rate"]["rate"], 3) == 0.160
    flags = t["complete_clean_translated_row_flags"]
    assert (flags["misread_only"], flags["abstention_only"], flags["both_abstention_and_misread"]) == (1185, 403, 901)


# --------------------------------------------------------------------------- #
# T1-4 threshold sweep
# --------------------------------------------------------------------------- #
def test_threshold_sweep_reproduces_t5_and_shows_negative_result():
    s = _json("realdoc_2b_threshold_sweep.json")
    assert s["cross_check_ok"] is True
    assert s["thresholds"] == [5, 6, 7, 8, 9, 10]
    cat4 = s["contracts"]["cat4"]
    core6 = s["contracts"]["core6"]
    assert [cat4["false_pairs_by_threshold"][str(t)]["exclude"]["hits"] for t in s["thresholds"]] == [
        57306, 49117, 39277, 26689, 14509, 5833]
    assert [round(cat4["doc_tpr_by_threshold"][str(t)]["translated_pooled"]["rate"], 3) for t in s["thresholds"]] == [
        0.673, 0.479, 0.298, 0.189, 0.066, 0.019]
    assert [core6["false_pairs_by_threshold"][str(t)]["exclude"]["hits"] for t in s["thresholds"]] == [
        40, 12, 3, 1, 0, 0]
    assert all(core6["doc_tpr_by_threshold"][str(t)]["translated_pooled"]["rate"] == 0.0 for t in s["thresholds"])
    assert core6["max_distinct_matches_in_wrong_pair"] == 8


# --------------------------------------------------------------------------- #
# T2-1 English paraphrase NLI
# --------------------------------------------------------------------------- #
def test_paraphrase_nli_alter_pass_rates():
    p = _json("nli_preservation_paraphrase.json")
    assert p["corpus"]["n_pairs_scored"] == 4400 and p["corpus"]["n_positions_per_operator"] == 400
    ap = p["alter_pass_rate"]
    assert (ap["deberta"]["hits"], ap["deberta"]["n"]) == (6, 400)
    assert (ap["minilm"]["hits"], ap["minilm"]["n"]) == (85, 400)
    assert ap["both_models"]["hits"] == 1
    assert ap["truthprint_closed_core6_auth_on_alter"]["hits"] == 0
    ops = p["operators"]
    for op in ("voice", "time_reflow", "verb_syn", "time_syn", "combo_benign"):
        assert ops[op]["deberta"]["both_direction_preserved"]["hits"] == 400
        assert ops[op]["truthprint_closed_core6_auth"]["hits"] == 400
    assert ops["combo_benign"]["minilm"]["both_direction_preserved"]["hits"] == 400
    assert ops["hedge"]["minilm"]["both_direction_preserved"]["hits"] == 343
    for op in ("adv_verb", "adv_time", "adv_combo", "adv_novel"):
        assert ops[op]["truthprint_closed_core6_auth"]["hits"] == 0
    assert ops["adv_combo"]["deberta"]["both_direction_preserved"]["hits"] == 340
    assert ops["adv_novel"]["deberta"]["both_direction_preserved"]["hits"] == 385


# --------------------------------------------------------------------------- #
# T2-2/T2-3 translations NLI
# --------------------------------------------------------------------------- #
def test_translation_nli_preservation_and_joint_reading():
    tr = _json("nli_preservation_translations.json")
    pr = tr["preservation"]
    assert pr["wiki"]["zh"]["mdeberta_both_direction_preserved"]["hits"] == 94
    assert pr["wiki"]["de"]["mdeberta_both_direction_preserved"]["hits"] == 93
    assert pr["wiki"]["ar"]["mdeberta_both_direction_preserved"]["hits"] == 89
    assert pr["wiki"]["ko"]["ko_backtranslation_english_nli_preserved"]["hits"] == 28
    assert pr["od"]["pooled"]["preserved_combined"]["hits"] == 419
    assert pr["od"]["pooled"]["preserved_combined"]["n"] == 480
    j = tr["truthprint_joint"]
    assert j["wiki"]["truthprint_core6_match"]["hits"] == 10
    assert j["wiki"]["truthprint_cat4_match"]["hits"] == 220
    assert j["wiki"]["core6_joint"]["nli_preserved_core6_fail"] == 295
    assert j["od"]["truthprint_core6_match"]["hits"] == 215
    ts = tr["tph_summary"]
    assert (ts["nli_preserved"]["hits"], ts["n"]) == (39, 50)
    assert ts["a1_miss_n"] == 6 and ts["a1_miss_nli_preserved"] == 6
    assert ts["a1_hit_n"] == 44 and ts["a1_hit_nli_preserved"] == 33


# --------------------------------------------------------------------------- #
# T1-3 round trip + potion
# --------------------------------------------------------------------------- #
def test_roundtrip_records_nllb_block_and_opus_mt_results():
    rt = _json("nllb_roundtrip_realdoc.json")
    assert rt["nllb_attempt"]["status"] == "blocked_file_size_512MiB_and_2GiB_memory_cap"
    assert "2460457927" in rt["nllb_attempt"]["detail"].replace(",", "")
    rr = rt["roundtrip_preservation"]
    assert rr["od"]["pooled"]["deberta"]["both_direction_preserved"]["hits"] == 361
    assert rr["wiki"]["pooled"]["deberta"]["both_direction_preserved"]["hits"] == 202
    assert rr["closed_rt"]["pooled"]["deberta"]["both_direction_preserved"]["hits"] == 354
    cr = rt["closed_domain_lexicon_recovery"]
    assert (cr["direct_translation_core6"]["hits"], cr["back_translation_core6"]["hits"]) == (264, 236)
    assert cr["direct_translation_cat4"]["hits"] == 358 and cr["back_translation_cat4"]["hits"] == 304
    assert rt["raw_outputs_lines"] == 2130


def test_potion_cosine_is_soft_language_dependent_signal():
    po = _json("potion_preservation.json")
    alt = po["paraphrase"]["alter"]
    assert alt["n"] == 400 and alt["ge_0.80"]["hits"] == 372
    assert round(alt["mean"], 3) == 0.890
    assert po["paraphrase"]["combo_benign"]["ge_0.80"]["hits"] == 394
    assert po["translations"]["wiki_sample"]["pooled"]["mean"] < 0.60  # cross-lingual cosine is low
    assert po["roundtrip_stats"]["od"]["pooled"]["ge_0.80"]["hits"] == 396


# --------------------------------------------------------------------------- #
# Paper text, guide bridge and manifest
# --------------------------------------------------------------------------- #
def test_paper_body_and_appendix_carry_r30_results():
    tex = _paper_tex()
    assert "Independent checks (App.~\\ref{app:r30}): on $816$ clean-complete sentences" in tex
    assert "predicate/agent match $0.138$/$0.160$" in tex
    assert "bidirectional NLI preserves $276/300$ translations while core6 recovers $10/400$" in tex
    assert "passes $6/400$ altering edits" in tex
    assert "$t{=}9$ zeroes the $40$ core6 wrong pairs only at core6 document TPR $0.000$" in tex
    # appendix subsection (App. Z.14, moved to the supplementary archive) in the main source
    # (main.tex when present, else the generated anonymous acl_main.tex) and the S6 copy
    main_src = PAPER / "main.tex"
    if not main_src.exists():
        main_src = PAPER / "acl_main.tex"
    for src_path in (main_src, PAPER / "appendix_moved" / "S6_lexical_audit.tex"):
        fname = src_path.name
        src = src_path.read_text(encoding="utf-8")
        assert "\\subsection{Independent semantic-preservation checks, natural-text error taxonomy, and round-trip tests}\\label{app:r30}" in src, fname
        for lab in ("tab:r30tax", "tab:r30nli", "tab:r30trans", "tab:r30sweep", "tab:r30round"):
            assert "\\label{%s}" % lab in src, (fname, lab)
        assert "\\begin{table}[t]" in src
    assert "R30" not in tex  # no internal round token in the paper source


def test_guide_lists_all_appendices_and_archive_cover_states_range():
    guide = (PAPER / "appendix_moved" / "guide.tex").read_text(encoding="utf-8")
    assert "Tables~1--97" in guide
    assert "\\@currentlabel" not in guide  # all appendix labels live in the sections
    cover = (PAPER / "appendix_moved" / "appendix_moved.tex").read_text(encoding="utf-8")
    assert "Tables~1--97" in cover
    assert "Tables~9--12, 21--23, 28--57 and 70--97" in cover


def test_manifest_lists_the_roundtrip_outputs_file():
    rows = list(csv.DictReader((ROOT / "data" / "MANIFEST_SHA256.csv").open(encoding="utf-8")))
    hit = [r for r in rows if r["path"] == "paper/results/nllb_roundtrip_realdoc_outputs.jsonl"]
    assert len(hit) == 1
    assert int(hit[0]["rows"]) == 2130
    assert hit[0]["dataset"] == "nllb_roundtrip_realdoc"
