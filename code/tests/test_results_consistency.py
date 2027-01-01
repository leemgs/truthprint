"""Committed result summaries must agree with the runs they are derived from."""
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "paper" / "results"


def test_baselines_truthprint_rows_match_committed_provenance_run():
    prov = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    core6 = prov["contracts"]["core6"]["conditions"]
    row = json.loads((RESULTS / "baselines_real.json").read_text(encoding="utf-8"))[
        "methods"]["Truthprint (meaning-digest, core6)"]
    for cond, measured in core6.items():
        assert row["document_attribution"][cond] == round(measured["document_attribution"][0], 3)
        assert row["sentence_tpr"][cond] == round(measured["sentence_tpr"][0], 3)


def test_same_text_table_matches_committed_run():
    res = json.loads((RESULTS / "same_text_nllb.json").read_text(encoding="utf-8"))
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    tex = src.read_text(encoding="utf-8")
    i = tex.index("\\label{tab:sametext}")
    table = tex[tex.rindex("\\begin{table*}", 0, i):]
    table = table[: table.index("\\end{table*}")]
    for cond, label in (("clean", "clean"), ("ko", "KO"), ("ar", "AR"), ("de", "DE")):
        r = res["conditions"][cond]
        k, s, t = r["KGW"], r["SynthID-Text"], r["Truthprint (core6)"]
        ci = lambda c: f"{c[0]:.3f} [{c[1]:.3f},{c[2]:.3f}]"  # noqa: E731
        row = (f"{label} & {ci(k['tpr_above_max_null'])} & {k['roc_auc']:.3f} & "
               f"{ci(s['tpr_above_max_null'])} & {s['roc_auc']:.3f} & "
               f"{ci(t['document_attribution'])} & {t['sentence_authentication'][0]:.3f} \\\\")
        assert row in table, row
        assert t["docs_with_false_attribution"][0] == 0.0
    v = res["truthprint_valid_realization"]
    assert f"${v[0]:.3f}$ $[{v[1]:.3f},{v[2]:.3f}]$" in table


def test_same_text_fidelity_matches_committed_run_and_paper():
    import importlib.util
    root = RESULTS.parent.parent / "code" / "scripts" / "eval_same_text_fidelity.py"
    spec = importlib.util.spec_from_file_location("fid", root)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res = mod.evaluate(RESULTS / "realmt_b2", RESULTS / "same_text")
    committed = json.loads((RESULTS / "same_text_fidelity.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(res)) == committed
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    tex = src.read_text(encoding="utf-8")
    ci = lambda c: f"${c[0]:.3f}$ $[{c[1]:.3f},{c[2]:.3f}]$"  # noqa: E731
    for key in ("unwatermarked_first_sample", "kgw", "synthid"):
        assert ci(res[key]) in tex, key
    assert f"${res['draws_per_sentence_mean']:.2f}$" in tex


def test_plural_artifact_matches_committed_runs_and_paper():
    import importlib.util
    root = RESULTS.parent.parent / "code" / "scripts" / "eval_plural_artifact.py"
    spec = importlib.util.spec_from_file_location("plural", root)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res = json.loads(json.dumps(mod.evaluate(str(RESULTS / "realmt_b2_legacy"), str(RESULTS / "realmt_b2"))))
    assert res == json.loads((RESULTS / "plural_artifact.json").read_text(encoding="utf-8"))
    # the fix changes exactly the affected sources and removes the misspelling
    assert res["changed_equals_affected"] and not res["fixed_contains_token"]
    # the corrected run's "all sentences" column must reproduce the committed provenance run
    prov = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    core6 = prov["contracts"]["core6"]["conditions"]
    for cond, d in res["fixed"]["doc_attribution_all_vs_without_affected"].items():
        assert abs(d["all"][0] - core6[cond]["document_attribution"][0]) < 1e-9, cond
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    tex = src.read_text(encoding="utf-8")
    ar_old = res["legacy"]["conditions"]["ar"]["affected"]
    ar_new = res["fixed"]["conditions"]["ar"]["affected"]
    assert f"${ar_old['patient'][0]:.3f}\\to{ar_new['patient'][0]:.3f}$" in tex
    assert f"${ar_old['core6'][0]:.3f}\\to{ar_new['core6'][0]:.3f}$" in tex
    assert f"${res['affected_sources']}$ of the $800$" in tex


def test_cpu_rebuild_reproduces_unchanged_translations():
    chk = json.loads((RESULTS / "realmt_b2" / "rebuild_check.json").read_text(encoding="utf-8"))
    assert chk["changed_sources"] == 153
    assert chk["identical_to_old_run"] == chk["unchanged_translations"] == 647 * 6


def _paper_tex() -> str:
    src = RESULTS.parent / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = RESULTS.parent / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _load_script(name: str):
    import importlib.util
    root = RESULTS.parent.parent / "code" / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, root)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_same_text_noresample_matches_committed_run_and_paper():
    mod = _load_script("eval_same_text_noresample")
    res = json.loads(json.dumps(mod.evaluate(RESULTS / "realmt_b2", RESULTS / "same_text")))
    assert res == json.loads((RESULTS / "same_text_noresample.json").read_text(encoding="utf-8"))
    tex = _paper_tex()
    c = res["conditions"]
    assert (f"${c['ko']['document_attribution'][0]:.3f}$/${c['ar']['document_attribution'][0]:.3f}$/"
            f"${c['de']['document_attribution'][0]:.3f}$") in tex
    assert res["exact"] and res["first_sample_unavailable"] == 0
    assert f"${res['redrawn']}$ redrawn sentences" in tex
    # the first-sample clean sentence rate equals the committed fidelity proxy
    fid = json.loads((RESULTS / "same_text_fidelity.json").read_text(encoding="utf-8"))
    assert abs(c["clean"]["sentence_authentication"][0] - fid["unwatermarked_first_sample"][0]) < 1e-9


def test_edited_tamper_matches_committed_run_and_paper():
    mod = _load_script("eval_edited_tamper")
    res = json.loads(json.dumps(mod.evaluate(str(RESULTS / "realmt_b2"), str(RESULTS / "edited_tamper"))))
    assert res == json.loads((RESULTS / "edited_tamper_eval.json").read_text(encoding="utf-8"))
    tex = _paper_tex()
    c6, f9 = res["contracts"]["core6"], res["contracts"]["full9"]
    fa = c6["false_accept_in_contract"]
    assert f"$0.002$ (CI $[{fa[1]:.3f},{fa[2]:.3f}]$, $n{{=}}3{{,}}000$; Table~\\ref{{tab:tamperfield}})" in tex and f"{fa[0]:.3f}" == "0.002"
    assert f"${c6['reads_edit_in_contract'][0]:.3f}$" in tex
    assert f"${c6['accepted_outside_contract'][0]:.3f}$" in tex
    assert f"${f9['false_accept_in_contract'][0]:.3f}$" in tex
    pf = f9["per_field"]
    assert f"${pf['modality']['accepted'][0]:.3f}$/${pf['causation']['accepted'][0]:.3f}$" in tex
    # the abstract's 0.998 is 1 - core6 in-contract false accept
    assert f"${1 - fa[0]:.3f}$" in tex


def test_same_text_quality_numbers_in_paper():
    res = json.loads((RESULTS / "same_text_quality.json").read_text(encoding="utf-8"))
    tex = _paper_tex()
    for v in ("first", "kgw", "synthid", "none"):
        assert f"${res['variants'][v]['ppl_geomean'][0]:.1f}$" in tex, v


def test_llm_edited_tamper_matches_committed_run_and_paper():
    mod = _load_script("eval_llm_edited_tamper")
    src = mod.sources(RESULTS / "edited_tamper")
    res = json.loads(json.dumps(mod.score(RESULTS / "realmt_b2", src, RESULTS / "llm_edited_tamper")))
    assert res == json.loads((RESULTS / "llm_edited_tamper_eval.json").read_text(encoding="utf-8"))
    tex = _paper_tex()
    d = res["contracts"]["core6"]["in_contract"]
    t, c = d["translated"]["accepted"], d["clean"]["accepted"]
    assert f"${t[0]:.3f}$ $[{t[1]:.3f},{t[2]:.3f}]$" in tex
    assert f"(${c[0]:.3f}$ English; not human-checked" in tex
    assert f"tamper rejection ${1 - t[0]:.3f}$" in tex


def test_same_text_appendix_table_matches_committed_run():
    res = json.loads((RESULTS / "same_text_nllb.json").read_text(encoding="utf-8"))
    tex = _paper_tex()
    i = tex.index("\\label{tab:sametext}")
    table = tex[tex.rindex("\\begin{table*}", 0, i):tex.index("\\end{table*}", i)]
    for cond, label in (("clean", "clean"), ("ko", "KO"), ("ar", "AR"), ("de", "DE")):
        r = res["conditions"][cond]
        k = r["KGW"]
        s = r["SynthID-Text"]
        t = r["Truthprint (core6)"]["document_attribution"]
        line = next(l for l in table.splitlines() if l.startswith(label + " &"))
        cells = [c.strip(" \\") for c in line.split("&")]
        assert cells[1].startswith(f"{k['tpr_above_max_null'][0]:.3f}"), (label, cells)
        assert cells[2].strip() == f"{k['roc_auc']:.3f}", (label, cells)
        assert cells[3].startswith(f"{s['tpr_above_max_null'][0]:.3f}"), (label, cells)
        assert cells[4].strip() == f"{s['roc_auc']:.3f}", (label, cells)
        assert cells[5].startswith(f"{t[0]:.3f}"), (label, cells)
    nr = json.loads((RESULTS / "same_text_noresample.json").read_text(encoding="utf-8"))
    c = nr["conditions"]
    assert (f"${c['ko']['document_attribution'][0]:.3f}$/${c['ar']['document_attribution'][0]:.3f}$/"
            f"${c['de']['document_attribution'][0]:.3f}$") in tex


def test_core6_read_back_generalization_in_paper():
    res = json.loads((RESULTS / "edited_tamper_eval.json").read_text(encoding="utf-8"))
    g = res["core6_read_back"]
    # the original-corpus figure must equal the pooled sentence TPR of the committed provenance run
    prov = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    conds = prov["contracts"]["core6"]["conditions"]
    ok = sum(round(c["sentence_tpr"][0] * c["n_sent"]) for c in conds.values())
    assert (g["original_corpus"]["k"], g["original_corpus"]["n"]) == (ok, sum(c["n_sent"] for c in conds.values()))
    tex = _paper_tex()
    assert f"${g['edited_corpus']['k'] / g['edited_corpus']['n']:.3f}$ on the $4{{,}}800$ later translations" in tex
    assert f"against ${g['original_corpus']['k'] / g['original_corpus']['n']:.3f}$ on the original corpus" in tex


def test_kgw_rows_reproduce_from_released_raw_scores_and_paper():
    mod = _load_script("eval_kgw_gpt2")
    # the CPU re-run summary is recomputed from the committed raw scores (no model is run)
    saved = json.loads((RESULTS / "kgw_gpt2" / "kgw_summary.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(mod.compute_summary(RESULTS / "kgw_gpt2"))) == saved
    base = json.loads((RESULTS / "baselines_real.json").read_text(encoding="utf-8"))["methods"]
    cpu = base["KGW (CPU re-run)"]
    for cond, v in saved["conditions"].items():
        assert cpu["tpr_at_1pct_fpr"][cond] == round(v["tpr"][0], 3), cond
    # W4 Kaggle GPU run: rescored here from the released raw detector scores
    ebr = _load_script("eval_baselines_real")
    w4_rows = [json.loads(l) for l in (RESULTS / "w4_kaggle_gpu" / "05_baseline_outputs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(w4_rows) == 700  # 50 documents x 7 conditions x watermarked/unwatermarked
    scored = ebr.score(w4_rows, fpr=0.01)["methods"]["KGW"]["conditions"]
    gpu = base["KGW"]
    for cond, v in scored.items():
        assert gpu["tpr_at_1pct_fpr"][cond] == round(v["tpr_at_fpr"][0], 3), cond
        assert gpu["tpr_ci"][cond] == [round(x, 3) for x in v["tpr_at_fpr"][1:]], cond
        assert gpu["roc_auc"][cond] == round(v["roc_auc"][0], 3), cond
        assert gpu["roc_auc_ci"][cond] == [round(x, 3) for x in v["roc_auc"][1:]], cond
    # same-run meaning-digest provenance agrees with the released provenance.json
    prov = json.loads((RESULTS / "w4_kaggle_gpu" / "provenance.json").read_text(encoding="utf-8"))["contracts"]["core6"]["conditions"]
    tp = base["Truthprint (meaning-digest, core6; W4 same-run)"]
    for cond, v in prov.items():
        assert tp["sentence_tpr"][cond] == round(v["sentence_tpr"][0], 3), cond
        assert tp["document_attribution"][cond] == round(v["document_attribution"][0], 3), cond
    tex = _paper_tex()
    conds = ("clean", "rt", "ko", "hi", "zh", "ar", "de")
    row = "KGW (token), W4 GPU run & " + " & ".join(f"{scored[c]['tpr_at_fpr'][0]:.3f}" for c in conds)
    assert row in tex, row
    cpu_row = "KGW (token), CPU re-run & " + " & ".join(f"{saved['conditions'][c]['tpr'][0]:.3f}" for c in conds)
    assert cpu_row in tex, cpu_row
    direct = [scored[c]["tpr_at_fpr"][0] for c in conds[1:]]
    assert f"${scored['clean']['tpr_at_fpr'][0]:.3f}$ clean to ${min(direct):.3f}$--${max(direct):.3f}$" in tex
    # the W4 table carries per-condition TPR and AUC with CIs
    for c in conds[1:]:
        t = scored[c]
        cell = f"{t['tpr_at_fpr'][0]:.3f} [{t['tpr_at_fpr'][1]:.3f},{t['tpr_at_fpr'][2]:.3f}]"
        assert cell in tex, (c, cell)
        auc = f"{t['roc_auc'][0]:.3f} [{t['roc_auc'][1]:.3f},{t['roc_auc'][2]:.3f}]"
        assert auc in tex, (c, auc)


def test_local_neural_defense_row_matches_committed_run():
    d = json.loads((RESULTS / "neural_defense_local_qwen15b.json").read_text(encoding="utf-8"))
    n = d["frontends"]["neural"]
    tex = _paper_tex()
    def f(x):
        return x if isinstance(x, (int, float)) else x[0]
    for key in ("benign_tpr", "adaptive_seen_valid_removal", "held_out_novel_valid_removal", "tamper_rejection"):
        assert f"${f(n[key]):.3f}$" in tex, key
    assert d["config"]["local"] is True


def test_doc_rule_prediction_matches_committed_runs_and_paper():
    """The binomial majority rule and the core6 field-rate product are re-derivable."""
    mod = _load_script("eval_doc_rule")
    stage2 = json.loads((RESULTS / "stage2_multilingual.json").read_text(encoding="utf-8"))
    prov = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    res = mod.analyse(stage2, prov)
    saved = json.loads((RESULTS / "doc_rule_prediction.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(res)) == saved
    # every quoted value follows from the released files
    core = res["document_rule"]["core6"]["conditions"]
    assert core["ar"]["field_rate_product"] == saved["field_independence"]["product"]["ar"]
    assert res["field_independence"]["max_abs_difference"] < 0.02
    tex = _paper_tex()
    assert f"${core['ar']['field_rate_product']:.3f}$ vs.\\ ${core['ar']['sentence_tpr']:.3f}$" in tex
    assert f"${core['de']['field_rate_product']:.3f}$ vs.\\ ${core['de']['sentence_tpr']:.3f}$" in tex
    # The tolerance statement now lives in the appendix check of Corollary 1
    # (Table tab:lemmas, panel d), and the body points there.
    assert "reproduces the measured document attribution from the sentence rate alone" in tex
    assert "\\ref{app:lemmas}" in tex
    # the prediction explains the full9 collapse rather than replacing it
    full9 = res["document_rule"]["full9"]["conditions"]["ar"]
    assert abs(full9["predicted_document_attribution"][0] - full9["measured_document_attribution"][0]) < 0.02


def test_threshold_sensitivity_matches_provenance_and_paper():
    ts = json.loads((RESULTS / "threshold_sensitivity.json").read_text(encoding="utf-8"))
    prov = json.loads((RESULTS / "provenance_realmt.json").read_text(encoding="utf-8"))
    for name, c in prov["contracts"].items():
        for lang, v in c["conditions"].items():
            assert abs(ts["contracts"][name]["0.5"][lang] - v["document_attribution"][0]) < 1e-3
    tex = _paper_tex()
    core = ts["contracts"]["core6"]
    assert f"Arabic ${core['0.375']['ar']:.2f}$" in tex
    for lang, name in (("ko", "Korean"), ("zh", "Chinese"), ("ar", "Arabic"), ("de", "German")):
        assert f"{name} ${core['0.75'][lang]:.2f}$" in tex
    assert f"${ts['doc_false_positive_bound']['0.5'] * 1e14:.1f}\\times10^{{-14}}$" in tex
    assert f"${ts['doc_false_positive_bound']['0.25'] * 1e6:.1f}\\times10^{{-6}}$" in tex


def test_w4_robustness_matches_released_scores_and_paper():
    """robustness.json is recomputed from the raw W4 scores; the paper quotes it."""
    ebr = _load_script("eval_baselines_real")
    rows = [json.loads(l) for l in (RESULTS / "w4_kaggle_gpu" / "05_baseline_outputs.jsonl")
            .read_text(encoding="utf-8").splitlines()]
    rob = ebr.robustness(rows)
    saved = json.loads((RESULTS / "w4_kaggle_gpu" / "robustness.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(rob)) == saved
    cpu_rows = [json.loads(l) for l in (RESULTS / "kgw_gpt2" / "05_baseline_outputs.jsonl")
                .read_text(encoding="utf-8").splitlines()]
    cpu_saved = json.loads((RESULTS / "kgw_gpt2" / "robustness.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(ebr.robustness(cpu_rows))) == cpu_saved

    kgw = saved["methods"]["KGW"]
    c = kgw["conditions"]
    rt = c["rt"]
    direct = [c[x] for x in ("ko", "hi", "zh", "ar", "de")]
    tci = kgw["threshold_bootstrap"]["ci95"]
    jc = rt["tpr_at_1pct_fpr_joint_ci"]
    tex = _paper_tex()
    # threshold interval, joint CI, threshold-free metrics, 5% operating point
    assert f"$[{tci[0]:.2f},{tci[1]:.2f}]$" in tex
    assert f"$[{jc[1]:.2f},{jc[2]:.2f}]$" in tex
    assert f"${rt['roc_auc'][0]:.3f}$ $[{rt['roc_auc'][1]:.3f},{rt['roc_auc'][2]:.3f}]$" in tex
    auc_lo = min(d["roc_auc"][0] for d in direct)
    auc_hi = max(d["roc_auc"][0] for d in direct)
    assert f"${auc_lo:.3f}$--${auc_hi:.3f}$" in tex
    assert f"PR-AUC is ${rt['pr_auc'][0]:.3f}$ for RT" in tex
    pr_lo = min(d["pr_auc"][0] for d in direct)
    pr_hi = max(d["pr_auc"][0] for d in direct)
    assert f"${pr_lo:.3f}$--${pr_hi:.3f}$" in tex
    t5 = rt["tpr_at_5pct_fpr"][0]
    d5 = [d["tpr_at_5pct_fpr"][0] for d in direct]
    assert f"${t5:.3f}$ RT and" in tex
    assert f"${min(d5):.3f}$--${max(d5):.3f}$" in tex
    # threshold sensitivity (1.9 grid point) and exact McNemar p-values
    sens = kgw["threshold_sensitivity"]["1.900"]
    assert f"${sens['rt']:.3f}$" in tex
    d19 = [sens[x] for x in ("ko", "hi", "zh", "ar", "de")]
    assert f"${min(d19):.3f}$--${max(d19):.3f}$" in tex
    m = kgw["paired_mcnemar_doc_level"]
    assert f"$p{{=}}{m['rt_vs_ko']['p_value']:.3f}$" in tex
    assert f"$p{{=}}{m['rt_vs_de']['p_value']:.3f}$" in tex
    assert "ZH/AR $p{<}0.001$" in tex
    # seeded CPU re-run numbers quoted next to the GPU row
    ck = cpu_saved["methods"]["KGW"]
    crt = ck["conditions"]["rt"]
    assert f"${ck['threshold']:.3f}$" in tex
    assert f"${crt['roc_auc'][0]:.3f}$" in tex
    assert f"${crt['pr_auc'][0]:.3f}$" in tex
    assert f"${crt['tpr_at_5pct_fpr'][0]:.3f}$" in tex
    cjc = crt["tpr_at_1pct_fpr_joint_ci"]
    assert f"$[{cjc[1]:.2f},{cjc[2]:.2f}]$" in tex


def test_w4_notebook_pins_seeds_and_logs_run_config():
    root = RESULTS.parents[1]
    nb = json.loads((root / "handoff" / "Truthprint_W4_Baselines_Kaggle.ipynb")
                    .read_text(encoding="utf-8"))
    src = "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    assert "SEED = 20261220" in src
    assert "torch.manual_seed(seed)" in src
    assert "03_generations.jsonl" in src and "run_config.json" in src
    assert "config_hash" in src and "git_sha" in src
    assert "--run-config" in src
