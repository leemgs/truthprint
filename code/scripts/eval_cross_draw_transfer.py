#!/usr/bin/env python3
"""Symmetric cross-draw transfer of the frozen nested selection rule.

Offline and deterministic: no model, no network, no new data.  Two committed
50-document draws from the same synthetic template generator are used:

  * primary draw  -- ``paper/results/realmt_b2`` (documents D0000--D0049)
  * second draw   -- ``paper/results/w4_kaggle_gpu`` (documents D0000--D0049)

Both are re-extracted with the frozen six-language Stage-2 lexicon through the
same functions as ``eval_holdout_generalization.py``; the rule is the nested
selection rule committed 2026-12-24 (lattice: 5 contracts x thresholds
6/16..10/16; admissible iff worst-condition loss L_max <= 1 bit and the
analytic id-addressed document-null bound <= 1e-9 per pair; maximize mean
development document attribution; tie-break higher H2, then stricter
threshold).

The committed analyses report one direction (the primary selection cat4 at
8/16 applied to the W4 draw: ``eval_w4_frozen_rule.py``,
``paper/results/w4_frozen_rule.json``).  This script closes the symmetric
direction: the selection made on the W4 draw (cat6 at 7/16) applied unchanged
to the primary draw.  It also re-derives the forward direction from the
committed primary extraction so that both cells of the 2x2 table (own draw /
other draw) come from one re-extraction.

Reported (``paper/results/cross_draw_transfer.json`` / ``.md``):
  1. primary_selection -- rule selected on the primary draw; own-draw and
     other-draw (W4) document attribution.
  2. w4_selection -- rule selected on the W4 draw; own-draw and other-draw
     (primary) document attribution, per condition.
  3. verification -- cross-checks against ``holdout_generalization.json``
     (in-sample lattice) and ``w4_frozen_rule.json`` (forward direction).

Limits: both draws come from the same template generator (same 4x4 entity
inventory, one predicate, same frozen lexicon); neither is a new domain or
human-written text.  The corpus (2026-11-02) and the W4 run (2026-12-19) both
predate the rule commit (2026-12-24), so this is a frozen-rule transfer check,
not a pre-registered evaluation.

Usage:
    python3 scripts/eval_cross_draw_transfer.py --out ../paper/results/cross_draw_transfer
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_holdout_generalization as H  # noqa: E402
import eval_w4_frozen_rule as W  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "paper" / "results"


def attribution_block(flags, docs, threshold):
    """Pooled + per-condition document attribution for one (contract, threshold)."""
    per = H.doc_attribution(flags, docs, threshold)
    vals = list(per.values())
    by_cond = {}
    for cond in H.CONDS:
        cv = [v for (d, k), v in per.items() if k == cond]
        by_cond[cond] = {"hits": int(sum(cv)), "n": len(cv), "rate": H.q(sum(cv) / len(cv))}
    return {
        "hits": int(sum(vals)),
        "n": len(vals),
        "pooled": H.q(sum(vals) / len(vals)),
        "per_condition": by_cond,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "cross_draw_transfer"))
    args = ap.parse_args()

    floors = H.contract_floors()  # frozen generator-sample floors (seed 7)

    # --- primary draw (realmt_b2) -------------------------------------------
    p_facts, p_docs, p_texts, _ = H.load_closed()
    p_field_ok = H.field_ok_for(p_facts, p_texts)
    p_flags = {c: H.contract_ok(p_field_ok, H.ALL_CONTRACTS[c]) for c in H.CONTRACT_ORDER}
    p_stats = H.dev_stats_from(p_flags, p_docs, floors)
    p_sel = H.select_rule(p_stats)

    # --- W4 draw -------------------------------------------------------------
    w_facts, w_docs, w_texts = W.load_w4()
    w_field_ok = H.field_ok_for(w_facts, w_texts)
    w_flags = {c: H.contract_ok(w_field_ok, H.ALL_CONTRACTS[c]) for c in H.CONTRACT_ORDER}
    w_stats = H.dev_stats_from(w_flags, w_docs, floors)
    w_sel = H.select_rule(w_stats)

    primary_selection = {
        "contract": p_sel["contract"],
        "threshold": p_sel["threshold"],
        "threshold_of_16": int(round(p_sel["threshold"] * 16)),
        "L_max_bits": p_sel["dev_loss_max"],
        "H2_bits": p_sel["H2_bits"],
        "doc_null_bound": p_sel["doc_null_bound"],
        "own_draw_doc_attribution": attribution_block(p_flags[p_sel["contract"]], p_docs, p_sel["threshold"]),
        "other_draw_doc_attribution": attribution_block(w_flags[p_sel["contract"]], w_docs, p_sel["threshold"]),
        "other_draw_sentence_tpr": H.sentence_tpr_by_cond(w_flags[p_sel["contract"]]),
    }
    w4_selection = {
        "contract": w_sel["contract"],
        "threshold": w_sel["threshold"],
        "threshold_of_16": int(round(w_sel["threshold"] * 16)),
        "L_max_bits": w_sel["dev_loss_max"],
        "H2_bits": w_sel["H2_bits"],
        "doc_null_bound": w_sel["doc_null_bound"],
        "own_draw_doc_attribution": attribution_block(w_flags[w_sel["contract"]], w_docs, w_sel["threshold"]),
        "other_draw_doc_attribution": attribution_block(p_flags[w_sel["contract"]], p_docs, w_sel["threshold"]),
        "other_draw_sentence_tpr": H.sentence_tpr_by_cond(p_flags[w_sel["contract"]]),
    }

    # --- verification against the committed analyses ------------------------
    hg = json.loads((RESULTS / "holdout_generalization.json").read_text(encoding="utf-8"))
    w4 = json.loads((RESULTS / "w4_frozen_rule.json").read_text(encoding="utf-8"))

    ref_primary_own = hg["in_sample"][p_sel["contract"]]["doc_attribution"][str(p_sel["threshold"])]["pooled"]
    ref_w4_other = w4["frozen_primary_rule"]["w4_doc_attribution"]["pooled"]
    ref_w4_own = w4["selection_on_w4"]["w4_doc_attribution"]["pooled"]
    ref_primary_other = hg["in_sample"][w_sel["contract"]]["doc_attribution"][str(w_sel["threshold"])]["pooled"]

    checks = {
        "primary_own_vs_holdout_generalization_in_sample": {
            "recomputed": primary_selection["own_draw_doc_attribution"]["pooled"],
            "committed": ref_primary_own,
            "abs_diff": H.q(abs(primary_selection["own_draw_doc_attribution"]["pooled"] - ref_primary_own)),
        },
        "forward_W4_vs_w4_frozen_rule": {
            "recomputed": primary_selection["other_draw_doc_attribution"]["pooled"],
            "committed": ref_w4_other,
            "abs_diff": H.q(abs(primary_selection["other_draw_doc_attribution"]["pooled"] - ref_w4_other)),
        },
        "W4_own_vs_w4_frozen_rule_selection_on_w4": {
            "recomputed": w4_selection["own_draw_doc_attribution"]["pooled"],
            "committed": ref_w4_own,
            "abs_diff": H.q(abs(w4_selection["own_draw_doc_attribution"]["pooled"] - ref_w4_own)),
        },
        "reverse_primary_vs_holdout_generalization_in_sample": {
            "recomputed": w4_selection["other_draw_doc_attribution"]["pooled"],
            "committed": ref_primary_other,
            "abs_diff": H.q(abs(w4_selection["other_draw_doc_attribution"]["pooled"] - ref_primary_other)),
        },
    }
    verification = {
        "reference_files": [
            "paper/results/holdout_generalization.json (in_sample lattice, primary draw)",
            "paper/results/w4_frozen_rule.json (forward rule application, W4 draw)",
        ],
        "checks": checks,
        "matches": bool(all(c["abs_diff"] < 1e-9 for c in checks.values())),
    }

    cross = [
        primary_selection["other_draw_doc_attribution"]["pooled"],
        w4_selection["other_draw_doc_attribution"]["pooled"],
    ]
    out = {
        "config": {
            "primary_run": "paper/results/realmt_b2 (doc ids D0000--D0049)",
            "second_run": "paper/results/w4_kaggle_gpu (doc ids D0000--D0049)",
            "n_docs": len(p_docs),
            "n_sentences": len(p_facts),
            "n_translations_primary": sum(len(p_texts[c]) for c in H.CONDS),
            "n_translations_second": sum(len(w_texts[c]) for c in H.CONDS),
            "thresholds": list(H.THRESHOLDS),
            "conditions": list(H.CONDS),
            "rule": ("admissible iff L_max(C) <= 1 bit on dev and analytic id-addressed "
                     "document-null bound P[Bin(16,a)>=ceil(16t)] <= 1e-9 per pair; objective: "
                     "maximize mean dev document attribution; tie-break higher H2(C), then "
                     "stricter threshold; lattice: 5 contracts x 6/16..10/16"),
            "caveat": ("both draws are the same synthetic template generator (shared 4x4 entity "
                       "inventory, one predicate, frozen lexicon); the primary corpus (2026-11-02) "
                       "and the W4 run (2026-12-19) both predate the rule commit (2026-12-24), so "
                       "this is a frozen-rule transfer check, not a pre-registered evaluation."),
        },
        "contracts": {c: {"fields": H.ALL_CONTRACTS[c], **floors[c]} for c in H.CONTRACT_ORDER},
        "primary_selection": primary_selection,
        "w4_selection": w4_selection,
        "symmetric_summary": {
            "contract_selected_on_primary": p_sel["contract"],
            "contract_selected_on_w4": w_sel["contract"],
            "contract_identity_stable": bool(p_sel["contract"] == w_sel["contract"]),
            "other_draw_doc_attribution_min": H.q(min(cross)),
            "other_draw_doc_attribution_max": H.q(max(cross)),
            "own_draw_doc_attribution_min": H.q(min(
                primary_selection["own_draw_doc_attribution"]["pooled"],
                w4_selection["own_draw_doc_attribution"]["pooled"])),
        },
        "verification": verification,
    }

    outp = Path(args.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.with_suffix(".json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    def fmt(blk):
        return ", ".join(f"{k} {v['hits']}/{v['n']}" for k, v in blk["per_condition"].items())

    md = [
        "# Symmetric cross-draw transfer of the frozen nested selection rule",
        "",
        "Offline, deterministic re-scoring (`code/scripts/eval_cross_draw_transfer.py`); no model, no network.",
        "Two committed 50-document draws from the same synthetic template generator:",
        "primary `paper/results/realmt_b2` and second draw `paper/results/w4_kaggle_gpu`.",
        "The rule is the nested selection rule committed 2026-12-24 (same lattice, admissibility,",
        "objective and tie-breaks as `eval_holdout_generalization.py` / `eval_w4_frozen_rule.py`).",
        "",
        "## 2x2 table: rule selected on one draw, scored on its own and on the other draw",
        "",
        "| Selected on | Rule | Own draw | Other draw |",
        "|---|---|---|---|",
        f"| primary (`realmt_b2`) | {p_sel['contract']} at {int(round(p_sel['threshold']*16))}/16 | "
        f"**{primary_selection['own_draw_doc_attribution']['hits']}/{primary_selection['own_draw_doc_attribution']['n']} "
        f"= {primary_selection['own_draw_doc_attribution']['pooled']}** | "
        f"W4: **{primary_selection['other_draw_doc_attribution']['hits']}/{primary_selection['other_draw_doc_attribution']['n']} "
        f"= {primary_selection['other_draw_doc_attribution']['pooled']}** ({fmt(primary_selection['other_draw_doc_attribution'])}) |",
        f"| W4 (`w4_kaggle_gpu`) | {w_sel['contract']} at {int(round(w_sel['threshold']*16))}/16 | "
        f"**{w4_selection['own_draw_doc_attribution']['hits']}/{w4_selection['own_draw_doc_attribution']['n']} "
        f"= {w4_selection['own_draw_doc_attribution']['pooled']}** | "
        f"primary: **{w4_selection['other_draw_doc_attribution']['hits']}/{w4_selection['other_draw_doc_attribution']['n']} "
        f"= {w4_selection['other_draw_doc_attribution']['pooled']}** ({fmt(w4_selection['other_draw_doc_attribution'])}) |",
        "",
        "## Reverse direction (new): W4 selection (cat6 at 7/16) applied to the primary draw",
        "",
        f"- W4 selection: {w_sel['contract']} at {int(round(w_sel['threshold']*16))}/16 "
        f"(L_max = {w_sel['dev_loss_max']} bits, H2 = {w_sel['H2_bits']} bits, doc-null bound = {w_sel['doc_null_bound']:.2e})",
        f"- Primary document attribution: **{w4_selection['other_draw_doc_attribution']['hits']}/"
        f"{w4_selection['other_draw_doc_attribution']['n']} = {w4_selection['other_draw_doc_attribution']['pooled']}** "
        f"({fmt(w4_selection['other_draw_doc_attribution'])})",
        f"- Primary sentence TPR of cat6: " + ", ".join(f"{k} {v}" for k, v in w4_selection["other_draw_sentence_tpr"].items()),
        "",
        "## Forward direction (already committed; re-derived here)",
        "",
        f"- Primary selection: {p_sel['contract']} at {int(round(p_sel['threshold']*16))}/16 "
        f"(L_max = {p_sel['dev_loss_max']} bits, H2 = {p_sel['H2_bits']} bits, doc-null bound = {p_sel['doc_null_bound']:.2e})",
        f"- W4 document attribution: **{primary_selection['other_draw_doc_attribution']['hits']}/"
        f"{primary_selection['other_draw_doc_attribution']['n']} = {primary_selection['other_draw_doc_attribution']['pooled']}** "
        f"({fmt(primary_selection['other_draw_doc_attribution'])})",
        "",
        "## Verification",
        "",
    ]
    for name, c in checks.items():
        md.append(f"- `{name}`: recomputed {c['recomputed']} vs. committed {c['committed']} (abs diff {c['abs_diff']}).")
    md += [
        "",
        "## Interpretation limits",
        "",
        "- Both draws come from the **same** synthetic template generator (same 4x4 entity inventory,",
        "  one predicate, same frozen lexicon): this is not a new domain and not human-written text.",
        "- The contract selected is not stable across the two draws (cat4 at 8/16 on the primary draw,",
        "  cat6 at 7/16 on W4); attribution of a closed-categorical contract is stable (0.933--1.000 in",
        "  both directions). The reverse direction is lower (0.933; zh 41/50, ko 47/50, rt 43/50): it",
        "  carries the six-field cat6 contract, whose sentence TPR on the primary draw is 0.508--0.878",
        "  (mean 0.678) against 0.764--0.988 (mean 0.918) for cat4; the forward direction (0.993) is",
        "  the frozen cat4 rule.",
        "- The corpus (2026-11-02) and the W4 run (2026-12-19) both predate the rule commit (2026-12-24):",
        "  a frozen-rule transfer check, not a pre-registered evaluation.",
        "",
    ]
    outp.with_suffix(".md").write_text("\n".join(md), encoding="utf-8")

    print(json.dumps({"primary_selection": primary_selection["contract"] + f"@{primary_selection['threshold_of_16']}/16",
                      "w4_selection": w4_selection["contract"] + f"@{w4_selection['threshold_of_16']}/16",
                      "own": [primary_selection["own_draw_doc_attribution"]["pooled"],
                              w4_selection["own_draw_doc_attribution"]["pooled"]],
                      "other": cross,
                      "verification": verification["matches"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
