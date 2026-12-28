""">=7B same-text official KGW arm: committed results must match the protocol and the paper."""
import importlib.util
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"
DIR = RESULTS / "same_text_official_kgw"
M = "Official KGW"
LABELS = (("clean", "clean"), ("ko", "KO"), ("ar", "AR"), ("de", "DE"), ("zh", "ZH"), ("hi", "HI"))
TRANS = ["ko", "ar", "de", "zh", "hi"]


def _load_7b():
    path = ROOT / "code" / "scripts" / "eval_same_text_7b.py"
    spec = importlib.util.spec_from_file_location("eval_same_text_7b", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_official():
    path = ROOT / "code" / "scripts" / "eval_same_text_official_kgw.py"
    spec = importlib.util.spec_from_file_location("eval_same_text_official_kgw", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _paper_tex():
    for name in ("main.tex", "acl_main.tex"):
        p = RESULTS.parent / name
        if p.exists():
            return p.read_text(encoding="utf-8")
    raise FileNotFoundError("paper source not found")


def _table(tex, label):
    i = tex.index("\\label{" + label + "}")
    start = tex.rindex("\\begin{table*}", 0, i)
    return tex[start:tex.index("\\end{table*}", i)]


def _json():
    return json.loads((DIR / "same_text_official_kgw.json").read_text(encoding="utf-8"))


def _rows():
    return [json.loads(l) for l in (DIR / "doc_scores.jsonl").open(encoding="utf-8")]


def test_result_files_and_run_metadata():
    meta = json.loads((DIR / "run_meta.json").read_text(encoding="utf-8"))
    assert meta["model"] == "Qwen/Qwen2.5-7B-Instruct"
    assert meta["conds"] == TRANS
    assert meta["docs"] == 50 and meta["sents"] == 16 and meta["seed"] == 20261023
    assert meta["gpus"] == ["Tesla T4", "Tesla T4"]
    ok = meta["official_kgw"]
    assert ok["commit"] == "82922516930c02f8aa322765defdb5863d07a00e"
    assert ok["seeding_scheme"] == "selfhash" and ok["prf_type"] == "anchored_minhash_prf"
    assert ok["context_width"] == 4 and ok["hash_key"] == 15485863
    assert ok["gamma"] == 0.25 and ok["delta"] == 2.0
    assert ok["select_green_tokens"] is True and ok["ignore_repeated_ngrams"] is True
    assert ok["detector_normalizers"] == [] and ok["detector_z_threshold"] == 4.0
    assert ok["files_sha256"]["extended_watermark_processor.py"] == \
        "a07b845b5f483c4e12123f6b51dcb2f327b5c01e6a30899febd4fc71fd6b30bc"

    gens = [json.loads(l) for l in (DIR / "generations.jsonl").open(encoding="utf-8")]
    assert len(gens) == 1600
    assert {r["variant"] for r in gens} == {"none", "kgw_official"}
    assert len({r["doc_id"] for r in gens}) == 50
    assert sum(1 for r in gens if r["variant"] == "kgw_official") == 800
    assert sum(1 for r in gens if r["variant"] == "none") == 800

    trans = [json.loads(l) for l in (DIR / "translations.jsonl").open(encoding="utf-8")]
    assert len(trans) == 8000
    assert {r["condition"] for r in trans} == set(TRANS)

    rows = _rows()
    assert len(rows) == 600
    assert {r["condition"] for r in rows} == {"clean", *TRANS}
    assert {r["variant"] for r in rows} == {"kgw_official", "none"}
    assert all(len([r for r in rows if r["condition"] == c and r["variant"] == v]) == 50
               for c in ["clean", *TRANS] for v in ("kgw_official", "none"))


def test_committed_aggregates_recompute_from_document_scores():
    mod7 = _load_7b()
    res = _json()
    rows = _rows()
    for cond in ["clean", *TRANS]:
        block = res["conditions"][cond][M]
        pos = [r["z_score"] for r in rows if r["condition"] == cond and r["variant"] == "kgw_official"]
        null = [r["z_score"] for r in rows if r["condition"] == cond and r["variant"] == "none"]
        assert block["z_pos"] == pos and block["z_null"] == null
        thr1 = mod7.threshold_at_fpr(null, 0.01)
        assert round(thr1, 4) == block["threshold_fpr_1pct"]
        assert thr1 == max(null)  # 50 nulls: the 1% order statistic is the maximum
        hits1 = sum(1 for z in pos if z > thr1)
        assert block["tpr_at_1pct_fpr"][0] == round(hits1 / 50, 4)
        assert block["empirical_fpr_1pct"] == 0.0
        thr5 = mod7.threshold_at_fpr(null, 0.05)
        assert round(thr5, 4) == block["threshold_fpr_5pct"]
        assert block["tpr_at_5pct_fpr"][0] == round(
            sum(1 for z in pos if z > thr5) / 50, 4)
        assert res["conditions"][cond][M]["n_pos"] == 50
        assert res["conditions"][cond][M]["n_null"] == 50
        # recompute the whole matched-FPR block (same rule, same bootstrap seed)
        re = mod7.matched_fpr_block(pos, null, resamples=1000, seed=13)
        for key in ("roc_auc", "mean_pos", "mean_null", "tpr_at_1pct_fpr",
                    "tpr_at_5pct_fpr", "tpr_at_1pct_fpr_joint_ci", "tpr_above_max_null"):
            assert re[key] == block[key], (cond, key)


def test_primary_verdict_matches_pre_registered_bands():
    mod = _load_official()
    res = _json()
    p = res["primary_2a"]
    clean = res["conditions"]["clean"][M]["tpr_at_1pct_fpr"][0]
    mean_tr = round(statistics.mean(res["conditions"][c][M]["tpr_at_1pct_fpr"][0] for c in TRANS), 4)
    assert p["clean_tpr_at_1pct"] == clean
    assert p["translation_mean_tpr_at_1pct"] == mean_tr
    assert p["translation_tpr_at_1pct"] == {c: res["conditions"][c][M]["tpr_at_1pct_fpr"][0] for c in TRANS}
    assert p["sanity_clean_geq_0.80"] is (clean >= 0.80)
    assert p["verdict"] == mod.summarize_primary(res, TRANS)["verdict"]
    # the committed verdict of this run: clean TPR@1% below the pre-registered sanity bar
    assert clean == 0.06 and mean_tr == 0.016
    assert p["verdict"] == "SANITY_FAIL_CLEAN_BELOW_0.80"


def test_paper_table_matches_committed_result():
    res = _json()
    tex = _paper_tex()
    table = _table(tex, "tab:officialkgw")

    def num(x):
        s = f"{x:.3f}"
        return f"${s}$" if s.startswith("-") else s

    for cond, label in LABELS:
        m = res["conditions"][cond][M]
        j1 = m["tpr_at_1pct_fpr_joint_ci"]
        c1, c5 = m["tpr_at_1pct_fpr"], m["tpr_at_5pct_fpr"]
        row = (f"{label} & {num(m['mean_pos'])} / {num(m['mean_null'])} & "
               f"{c1[0]:.3f} [{c1[1]:.3f},{c1[2]:.3f}] & [{j1[0]:.3f},{j1[1]:.3f}] & "
               f"{c5[0]:.3f} & {m['roc_auc']:.3f} & "
               f"{m['z_gt_4_pos'][0]:.3f} / {m['z_gt_4_null'][0]:.3f} \\\\")
        assert row in table, row
    mean_pos = statistics.mean(res["conditions"][c][M]["mean_pos"] for c in TRANS)
    mean_null = statistics.mean(res["conditions"][c][M]["mean_null"] for c in TRANS)
    mean_t1 = statistics.mean(res["conditions"][c][M]["tpr_at_1pct_fpr"][0] for c in TRANS)
    mean_t5 = statistics.mean(res["conditions"][c][M]["tpr_at_5pct_fpr"][0] for c in TRANS)
    mean_auc = statistics.mean(res["conditions"][c][M]["roc_auc"] for c in TRANS)
    mrow = (f"Mean translation & $-{abs(mean_pos):.3f}$ / $-{abs(mean_null):.3f}$ & "
            f"{mean_t1:.3f} & --- & {mean_t5:.3f} & {mean_auc:.3f} & 0.000 / 0.000 \\\\")
    assert mrow in table, mrow
    assert "sanity\\_fail\\_clean\\_below\\_0.80" in tex


def test_paper_text_states_the_official_kgw_result():
    tex = _paper_tex()
    for needle in ("app:officialkgw", "tab:officialkgw",
                   "$0.060$ clean, $0.016$ translated TPR@$1\\%$",
                   "official SemStamp"):
        assert needle in tex, needle


# --------------------------------------------------------------------------- #
# Exploratory post-hoc delta=4.0 arm (Addendum A)
# --------------------------------------------------------------------------- #
DIR4 = RESULTS / "same_text_official_kgw_delta4"


def _json4():
    return json.loads((DIR4 / "same_text_official_kgw_delta4.json").read_text(encoding="utf-8"))


def test_delta4_result_files_and_run_metadata():
    meta = json.loads((DIR4 / "run_meta.json").read_text(encoding="utf-8"))
    assert meta["official_kgw"]["delta"] == 4.0
    assert meta["official_kgw"]["commit"] == "82922516930c02f8aa322765defdb5863d07a00e"
    assert meta["official_kgw"]["seeding_scheme"] == "selfhash"
    assert meta["official_kgw"]["gamma"] == 0.25
    assert meta["official_kgw"]["ignore_repeated_ngrams"] is True
    assert meta["model"] == "Qwen/Qwen2.5-7B-Instruct" and meta["docs"] == 50
    gens = [json.loads(l) for l in (DIR4 / "generations.jsonl").open(encoding="utf-8")]
    assert len(gens) == 1600
    assert sum(1 for r in gens if r["variant"] == "kgw_official") == 800
    trans = [json.loads(l) for l in (DIR4 / "translations.jsonl").open(encoding="utf-8")]
    assert len(trans) == 8000
    rows = [json.loads(l) for l in (DIR4 / "doc_scores.jsonl").open(encoding="utf-8")]
    assert len(rows) == 600


def test_delta4_null_reproduces_primary_and_gain_is_small():
    r2 = _rows()
    r4 = [json.loads(l) for l in (DIR4 / "doc_scores.jsonl").open(encoding="utf-8")]
    for cond in ["clean", *TRANS]:
        n2 = [r["z_score"] for r in r2 if r["condition"] == cond and r["variant"] == "none"]
        n4 = [r["z_score"] for r in r4 if r["condition"] == cond and r["variant"] == "none"]
        assert n2 == n4, cond  # same seeding reproduces the unwatermarked null exactly
    g2 = [json.loads(l) for l in (DIR / "generations.jsonl").open(encoding="utf-8")]
    g4 = [json.loads(l) for l in (DIR4 / "generations.jsonl").open(encoding="utf-8")]
    b2 = {(r["sent_id"], r["variant"]): r["text"] for r in g2}
    b4 = {(r["sent_id"], r["variant"]): r["text"] for r in g4}
    sids = sorted({r["sent_id"] for r in g2})
    assert all(b2[(s, "none")] == b4[(s, "none")] for s in sids)
    ident2 = sum(1 for s in sids if b2[(s, "kgw_official")] == b2[(s, "none")])
    ident4 = sum(1 for s in sids if b4[(s, "kgw_official")] == b4[(s, "none")])
    assert ident2 == 612 and ident4 == 486
    assert sum(1 for s in sids if b2[(s, "kgw_official")] == b4[(s, "kgw_official")]) == 653


def test_delta4_aggregates_and_paper_table_match():
    mod7 = _load_7b()
    mod = _load_official()
    res = _json4()
    rows = [json.loads(l) for l in (DIR4 / "doc_scores.jsonl").open(encoding="utf-8")]
    for cond in ["clean", *TRANS]:
        block = res["conditions"][cond][M]
        pos = [r["z_score"] for r in rows if r["condition"] == cond and r["variant"] == "kgw_official"]
        null = [r["z_score"] for r in rows if r["condition"] == cond and r["variant"] == "none"]
        re = mod7.matched_fpr_block(pos, null, resamples=1000, seed=13)
        for key in ("roc_auc", "mean_pos", "mean_null", "tpr_at_1pct_fpr",
                    "tpr_at_5pct_fpr", "tpr_at_1pct_fpr_joint_ci"):
            assert re[key] == block[key], (cond, key)
    assert res["primary_2a"]["clean_tpr_at_1pct"] == 0.14
    assert res["primary_2a"]["translation_mean_tpr_at_1pct"] == 0.032
    assert res["primary_2a"]["verdict"] == "SANITY_FAIL_CLEAN_BELOW_0.80"
    assert res["primary_2a"]["verdict"] == mod.summarize_primary(res, TRANS)["verdict"]

    tex = _paper_tex()
    table = _table(tex, "tab:officialkgw_delta4")

    def num(x):
        s = f"{x:.3f}"
        return f"${s}$" if s.startswith("-") else s

    for cond, label in LABELS:
        m = res["conditions"][cond][M]
        j1 = m["tpr_at_1pct_fpr_joint_ci"]
        c1, c5 = m["tpr_at_1pct_fpr"], m["tpr_at_5pct_fpr"]
        row = (f"{label} & {num(m['mean_pos'])} / {num(m['mean_null'])} & "
               f"{c1[0]:.3f} [{c1[1]:.3f},{c1[2]:.3f}] & [{j1[0]:.3f},{j1[1]:.3f}] & "
               f"{c5[0]:.3f} & {m['roc_auc']:.3f} & "
               f"{m['z_gt_4_pos'][0]:.3f} / {m['z_gt_4_null'][0]:.3f} \\\\")
        assert row in table, row
    mean_pos = statistics.mean(res["conditions"][c][M]["mean_pos"] for c in TRANS)
    mean_null = statistics.mean(res["conditions"][c][M]["mean_null"] for c in TRANS)
    mean_t1 = statistics.mean(res["conditions"][c][M]["tpr_at_1pct_fpr"][0] for c in TRANS)
    mean_t5 = statistics.mean(res["conditions"][c][M]["tpr_at_5pct_fpr"][0] for c in TRANS)
    mean_auc = statistics.mean(res["conditions"][c][M]["roc_auc"] for c in TRANS)
    mrow = (f"Mean translation & $-{abs(mean_pos):.3f}$ / $-{abs(mean_null):.3f}$ & "
            f"{mean_t1:.3f} & --- & {mean_t5:.3f} & {mean_auc:.3f} & 0.000 / 0.000 \\\\")
    assert mrow in table, mrow
    for needle in ("app:officialkgw_delta4", "tab:officialkgw_delta4",
                   "diag\\_\\allowbreak selfhash\\_\\allowbreak delta.py"):
        assert needle in tex, needle
