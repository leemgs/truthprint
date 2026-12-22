"""Tests for the pre-registered independent human-evaluation protocol helpers.

Every row constructed in this file is a synthetic in-memory unit-test fixture
only (labeled ``UNIT-TEST-ONLY``): it is not data, not an annotation, and is
never written to disk or reported in the paper.  The frozen blind packet lives
outside the repository and its response columns are empty by design.
"""
from scripts import human_eval_protocol as hep


def _blank_template_fixture():
    """Synthetic 50-row in-memory unit-test fixture of the blind schema (only)."""
    langs = ["zh"] * 13 + ["ar"] * 13 + ["de"] * 12 + ["ko"] * 12
    rows = []
    for i in range(1, 51):
        row = {c: "" for c in hep.BLIND_COLUMNS}
        row.update(
            {
                "tph_id": f"TPH-{i:03d}",
                "target_language": langs[i - 1],
                "source_sentence": f"UNIT-TEST-ONLY source {i}",
                "translated_sentence": f"UNIT-TEST-ONLY translation {i}",
            }
        )
        for c in hep.EXT_COLUMNS:
            row[c] = "UNIT-TEST-ONLY"
        rows.append(row)
    return rows


def test_design_summary_matches_the_paper_numbers():
    s = hep.design_summary()
    assert s["sample_size"] == 50
    assert s["wilson_half_width_by_p"] == {
        "0.50": 0.134,
        "0.70": 0.123,
        "0.85": 0.099,
        "0.90": 0.085,
    }
    assert s["kappa_ci95_half_width"]["prevalence_0.5"] == {
        "kappa_0.6": 0.222,
        "kappa_0.7": 0.198,
        "kappa_0.8": 0.166,
        "kappa_0.9": 0.121,
    }
    assert s["kappa_ci95_half_width"]["prevalence_0.7"] == {
        "kappa_0.6": 0.243,
        "kappa_0.7": 0.217,
        "kappa_0.8": 0.182,
        "kappa_0.9": 0.132,
    }
    mde = s["mcnemar_exact_mde"]
    assert mde["discordant_rate_0.2"]["delta"] == 0.88
    assert mde["discordant_rate_0.2"]["implied_rate_difference"] == 0.176
    assert mde["discordant_rate_0.3"]["delta"] == 0.73
    assert mde["discordant_rate_0.1"]["delta"] is None
    assert mde["discordant_rate_0.1"]["max_power_at_delta_1"] == 0.384


def test_wilson_and_kappa_helpers_are_consistent():
    lo, hi = hep.wilson_interval(25, 50)
    assert round(lo, 3) == 0.366 and round(hi, 3) == 0.634
    assert round((hi - lo) / 2, 3) == round(hep.wilson_half_width(50, 0.5), 3)
    for k in (0.6, 0.7, 0.8, 0.9):
        for p in (0.5, 0.7):
            cells = hep.kappa_symmetric_cells(p, k)
            assert abs(hep.kappa_from_cells(cells) - k) < 1e-12
            # delta-method gradient agrees with finite differences
            eps = 1e-6
            for i in range(4):
                up, dn = list(cells), list(cells)
                up[i] += eps
                dn[i] -= eps
                fd = (hep.kappa_from_cells(tuple(up)) - hep.kappa_from_cells(tuple(dn))) / (2 * eps)
                assert abs(fd - hep.kappa_grad(cells)[i]) < 1e-5


def test_exact_mcnemar_threshold_and_power():
    # two-sided exact McNemar at n=50: 6 one-direction discordant items is the
    # smallest rejecting count (p = 2 * 0.5**6 = 0.03125)
    assert hep._two_sided_exact_crit(5) == -1
    assert hep._two_sided_exact_crit(6) == 0
    assert hep.mcnemar_exact_power(50, 0.2, 0.88) >= 0.80
    assert hep.mcnemar_min_detectable_delta(50, 0.2) == 0.88
    assert hep.mcnemar_min_detectable_delta(50, 0.3) == 0.73
    assert hep.mcnemar_min_detectable_delta(50, 0.1) is None


def test_blind_template_validator_accepts_the_schema_and_rejects_leaks():
    rows = _blank_template_fixture()
    assert hep.validate_blind_template(rows) == []
    # a leaked key column must be rejected
    bad = [dict(r) for r in rows]
    bad[0]["gold_agent"] = "UNIT-TEST-ONLY"
    assert any("leaked key columns" in e for e in hep.validate_blind_template(bad))
    # a pre-filled response cell in the template must be rejected
    bad = [dict(r) for r in rows]
    bad[3]["semantic_preservation"] = "1"
    assert any("not empty" in e for e in hep.validate_blind_template(bad))
    # wrong row count
    assert any("expected 50 rows" in e for e in hep.validate_blind_template(rows[:2]))


def test_return_sheet_validator_accepts_valid_and_flags_invalid_cells():
    rows = _blank_template_fixture()
    # synthetic unit-test fixture: one fully answered row, one partially blank
    r0 = rows[0]
    r0["annotator_id"] = "UNIT-TEST-ONLY-RATER"
    r0["semantic_preservation"] = "1"
    r0["fluency"] = "5"
    for c in hep.ACC_COLUMNS:
        r0[c] = "1"
    r0["field_accuracy"] = "9"
    r1 = rows[1]
    r1["annotator_id"] = "UNIT-TEST-ONLY-RATER"
    r1["semantic_preservation"] = "0"
    errors, summary = hep.validate_return_sheet(rows)
    assert errors == []
    assert summary["n_semantic_preservation_filled"] == 2
    assert summary["n_all_nine_acc_filled"] == 1
    assert summary["annotator_ids"] == ["UNIT-TEST-ONLY-RATER"]
    # invalid values are flagged
    bad = [dict(r) for r in rows]
    bad[0]["fluency"] = "9"
    bad[0]["semantic_preservation"] = "x"
    errors, _ = hep.validate_return_sheet(bad)
    assert any("fluency" in e for e in errors)
    assert any("semantic_preservation" in e for e in errors)
    # field_accuracy must equal the sum of the nine acc_* entries when all filled
    bad = [dict(r) for r in rows]
    for c in hep.ACC_COLUMNS:
        bad[0][c] = "1"
    bad[0]["field_accuracy"] = "8"
    errors, _ = hep.validate_return_sheet(bad)
    assert any("field_accuracy" in e for e in errors)
