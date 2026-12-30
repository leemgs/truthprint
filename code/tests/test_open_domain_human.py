"""Open-domain 50-sentence human verification sheet and scorer."""
import csv
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "paper" / "results" / "open_domain"


def _load(name: str, filename: str):
    path = ROOT / "code" / "scripts" / filename
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_human_sheet_is_deterministic_stratified_and_matches_committed_files():
    gen = _load("mk_human", "make_open_domain_human_sheet.py")
    blobs = gen.outputs(WORK)
    for name, text in blobs.items():
        assert (WORK / name).exists(), name
        assert (WORK / name).read_text(encoding="utf-8") == text, name

    sheet = list(csv.DictReader((WORK / "human_verification_50.csv").open(encoding="utf-8")))
    key = list(csv.DictReader((WORK / "human_verification_50_key.csv").open(encoding="utf-8")))
    meta = json.loads((WORK / "human_verification_50_meta.json").read_text(encoding="utf-8"))
    assert len(sheet) == len(key) == meta["n"] == 50
    assert [r["blinded_id"] for r in sheet] == [f"ODH-{i:03d}" for i in range(1, 51)]
    assert len({r["blinded_id"] for r in sheet}) == 50
    assert [r["blinded_id"] for r in key] == sorted(r["blinded_id"] for r in key)

    # stratification: 12 topics at 4/5, writers 25/25, languages 13/13/12/12
    topics = meta["topics"]
    assert len(topics) == 12 and set(topics.values()) == {4, 5}
    assert sum(topics.values()) == 50
    assert meta["writers"] == {"W1": 25, "W2": 25}
    assert sorted(meta["languages"].values()) == [12, 12, 13, 13]
    assert meta["seed"] == 20261220

    # the annotation sheet exposes no original ids; every row joins the key
    sheet_text = (WORK / "human_verification_50.csv").read_text(encoding="utf-8")
    for leak in ("OD01", "OD12", "-s1"):
        assert leak not in sheet_text
    key_by_id = {r["blinded_id"]: r for r in key}
    for row in sheet:
        k = key_by_id[row["blinded_id"]]
        assert row["target_language"] == k["target_language"]
        assert row["source_sentence"]
        assert row["translated_sentence"]
        for f in ("agent", "patient", "predicate", "polarity", "quantity",
                  "time_dir", "modality", "attribution", "causation"):
            assert row[f"ext_{f}"] == "" or row[f"ext_{f}"] is not None
            assert f"gold_{f}" in k
        # annotation slots are empty in the committed template
        assert row["semantic_preservation"] == row["fluency"] == row["field_accuracy"] == ""
        assert row["annotator_id"] == "" and row["notes"] == ""
    assert sum(int(r["clean_core6_match"]) for r in key) == meta["clean_core6_match"]


def test_scorer_reads_empty_template_and_computes_filled_stats(tmp_path):
    gen = _load("mk_human2", "make_open_domain_human_sheet.py")
    scor = _load("sc_human", "score_open_domain_human.py")
    key_path = WORK / "human_verification_50_key.csv"
    sheet_path = WORK / "human_verification_50.csv"
    key = list(csv.DictReader(key_path.open(encoding="utf-8")))
    key_by_id = {r["blinded_id"]: r for r in key}
    rows = list(csv.DictReader(sheet_path.open(encoding="utf-8")))
    fields = list(rows[0].keys())

    empty = scor.score([sheet_path], key_path)
    assert empty["n_annotated_rows"] == 0
    assert "No annotation rows are filled" in scor.render_md(empty)

    def write_sheet(name: str, annotator: str, rule) -> Path:
        out_rows = []
        for r in rows:
            k = key_by_id[r["blinded_id"]]
            r = dict(r)
            vals = rule(r, k)
            r.update(vals)
            r["annotator_id"] = annotator
            out_rows.append(r)
        path = tmp_path / f"{name}.csv"
        with path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(out_rows)
        return path

    fields9 = ("agent", "patient", "predicate", "polarity", "quantity",
               "time_dir", "modality", "attribution", "causation")

    def perf(r, k):
        vals = {
            "semantic_preservation": k["trans_core6_match"],
            "fluency": "4",
            "field_accuracy": k["trans_field_match_count"],
        }
        vals.update({f"acc_{f}": k[f"auto_match_{f}"] for f in fields9})
        return vals

    a_path = write_sheet("annotator_A", "A1", perf)
    res_a = scor.score([a_path], key_path)
    assert res_a["n_annotated_rows"] == 50
    ha = res_a["human_automatic_agreement"]["A1"]
    assert ha["trans_core6_match"]["agreement"] == 1.0
    assert ha["trans_core6_match"]["kappa"] == 1.0
    assert ha["per_field_accuracy"]["agent"]["agreement"] == 1.0
    assert ha["per_field_accuracy"]["predicate"]["human_positive_rate"] == \
        ha["per_field_accuracy"]["predicate"]["auto_positive_rate"]
    ann_a = res_a["annotators"]["A1"]
    n_pos = sum(int(k["trans_core6_match"]) for k in key)
    assert ann_a["semantic_preservation"]["successes"] == n_pos
    assert ann_a["field_accuracy"]["mean"] == round(
        sum(int(k["trans_field_match_count"]) for k in key) / 50, 4)
    assert ann_a["fluency"]["mean"] == 4.0

    # second annotator: identical except one semantic label flipped
    flip = {"blinded_id": rows[0]["blinded_id"]}

    def perf_b(r, k):
        vals = perf(r, k)
        if r["blinded_id"] == flip["blinded_id"]:
            vals["semantic_preservation"] = str(1 - int(vals["semantic_preservation"]))
        return vals

    b_path = write_sheet("annotator_B", "A2", perf_b)
    res_ab = scor.score([a_path, b_path], key_path)
    pair = res_ab["inter_annotator_agreement"]["A1 vs A2"]
    assert pair["semantic_preservation"]["n"] == 50
    assert pair["semantic_preservation"]["agreement"] == 49 / 50
    assert pair["semantic_preservation"]["kappa"] < 1.0
    assert pair["fluency"]["kappa"] == 1.0
    assert pair["all9_correct"]["kappa"] == 1.0

    md = scor.render_md(res_ab)
    for heading in ("Inter-annotator agreement", "Annotator vs. automatic agreement",
                    "Per-field annotator accuracy", "Preservation by stratum"):
        assert heading in md

    # validation: out-of-range values are rejected
    bad = write_sheet("bad", "A3", lambda r, k: {"semantic_preservation": "1", "fluency": "7"})
    try:
        scor.score([bad], key_path)
    except ValueError as exc:
        assert "fluency" in str(exc)
    else:
        raise AssertionError("invalid fluency value was accepted")


def test_cohen_kappa_known_values():
    scor = _load("sc_kappa", "score_open_domain_human.py")
    out = scor.cohen_kappa([1, 1, 0, 0], [1, 0, 1, 0])
    assert out["agreement"] == 0.5
    assert math.isclose(out["kappa"], 0.0, abs_tol=1e-9)
    perfect = scor.cohen_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5], weights="quadratic")
    assert perfect["kappa"] == 1.0


def test_committed_scores_reproduce_from_committed_annotations():
    scor = _load("sc_committed", "score_open_domain_human.py")
    key_path = WORK / "human_verification_50_key.csv"
    ann_path = WORK / "human_verification_50_annotations.csv"
    res = scor.score([ann_path], key_path)
    committed = json.loads((WORK / "human_verification_50_scores.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(res)) == committed
    assert (WORK / "human_verification_50_scores.md").read_text(encoding="utf-8") == scor.render_md(res)

    ann = list(csv.DictReader(ann_path.open(encoding="utf-8")))
    assert len(ann) == 50 and {r["annotator_id"] for r in ann} == {"A1"}
    pool = res["pooled"]
    assert pool["semantic_preservation"]["successes"] == 44
    assert pool["semantic_preservation"]["rate"] == [0.88, 0.762, 0.9438]
    assert pool["fluency"]["mean"] == 4.62
    assert pool["fluency"]["ci95"] == [4.46, 4.76]
    assert pool["field_accuracy"]["mean"] == 8.84
    assert pool["field_accuracy"]["all9_correct"]["successes"] == 43
    assert res["inter_annotator_agreement"] == {}
    ha = res["human_automatic_agreement"]["A1"]
    assert ha["trans_cat4_match"]["kappa"] == 0.0741
    assert ha["trans_core6_match"]["kappa"] == 0.0669
    assert ha["trans_full9_match"]["kappa"] == 0.1007
    strata = res["by_strata"]["A1"]["target_language"]
    assert {k: v["n"] for k, v in strata.items()} == {"ar": 13, "de": 12, "ko": 12, "zh": 13}
    assert strata["ar"]["semantic_preservation"]["successes"] == 13
    assert strata["de"]["semantic_preservation"]["successes"] == 9
    assert res["by_strata"]["A1"]["writer_role"]["W1"]["semantic_preservation"]["successes"] == 21
    assert res["by_strata"]["A1"]["writer_role"]["W2"]["semantic_preservation"]["successes"] == 23
