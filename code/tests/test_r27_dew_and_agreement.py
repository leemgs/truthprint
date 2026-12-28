"""R27: DEW label correction (App. F) and human-eval agreement wording.

Fixes the fifth blind review's concrete comment strings without any new
experiment or changed number:
  * App. F names DEW correctly as Dual-Embedding Watermarking (Schaefer et al.,
    Findings of EMNLP 2026); the simulator's token-level row is a proxy, not
    the published method;
  * 449/450 is reported as field-cell inter-annotator agreement (not "field
    accuracy"), with the 444-445/450 ones kept visible;
  * the reported multi-rater Krippendorff alpha 0.0428 is kept and explained
    as the sentence-level pooling of nine fields into one unit (50 units);
    the field-cell level alpha (450 field-cells x 2 raters) is recomputed from
    the committed returned sheets as 0.9081 (= pooled Cohen's kappa 0.908);
  * the low human-vs-automatic correlations (r=0.116/0.0846), the
    after-submission collection and the 7-row note overlap stay in the text.
No model, no network.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
HUM = PAPER / "results" / "human_validation_tph"
sys.path.insert(0, str(ROOT / "code" / "scripts"))

from score_tph_human import cohen_kappa, krippendorff_alpha_nominal  # noqa: E402


def _paper_tex():
    src = PAPER / "main.tex"
    if not src.exists():  # the anonymous artifact ships only the ACL source
        src = PAPER / "acl_main.tex"
    return src.read_text(encoding="utf-8")


def _all_tex():
    parts = [_paper_tex()]
    moved = PAPER / "appendix_moved"
    for f in sorted(moved.glob("S*.tex")):
        parts.append(f.read_text(encoding="utf-8"))
    return "\n".join(parts)


def _read_sheets():
    a = list(csv.DictReader(next(HUM.glob("Annotator_A_completed*.csv")).open(encoding="utf-8")))
    b = list(csv.DictReader(next(HUM.glob("Annotator_B_completed*.csv")).open(encoding="utf-8")))
    return a, b


def _cell_ratings():
    a, b = _read_sheets()
    A, B = {r["tph_id"]: r for r in a}, {r["tph_id"]: r for r in b}
    cols = [c for c in a[0] if c.startswith("acc_")]
    units, pa, pb = [], [], []
    for tid in A:
        for c in cols:
            va, vb = A[tid][c], B[tid][c]
            if va in ("0", "1") and vb in ("0", "1"):
                units.append([int(va), int(vb)])
                pa.append(int(va))
                pb.append(int(vb))
    return units, pa, pb


def test_dew_is_named_dual_embedding_watermarking():
    tex = _all_tex()
    # the mislabel is gone and the published expansion is in App. F
    assert "edit-aligned token watermark (DEW)" not in tex
    assert r"\emph{Dual-Embedding Watermarking}~\cite{schaefer2026dew}" in tex
    assert "the published DEW" in tex
    assert "not a token watermark" in tex
    assert r"simulator's ``DEW'' row is this token-level proxy" in tex
    # bibliography keeps the DEW paper (IEEE manual bibitem and ACL bib)
    refs = (PAPER / "references.bib").read_text(encoding="utf-8")
    assert "schaefer2026dew" in refs
    assert "Dual Semantic Embeddings" in refs
    assert "2026.findings-emnlp.959" in refs
    if (PAPER / "main.tex").exists():
        main = (PAPER / "main.tex").read_text(encoding="utf-8")
        assert "schaefer2026dew" in main
        assert "dual semantic embeddings" in main
    # the simulator code no longer defines DEW as an edit-aligned token watermark
    base = (ROOT / "code" / "truthprint" / "baselines.py").read_text(encoding="utf-8")
    assert "Dual-Embedding Watermarking" in base
    assert "not the published DEW" in base


def test_human_agreement_label_and_kept_limits():
    tex = _all_tex()
    # 449/450 is inter-annotator agreement between the two raters, not accuracy
    assert "field accuracy $449/450$" not in tex
    assert "pooled field accuracy $449/450$" not in tex
    assert "field-cell inter-annotator agreement" in tex
    assert "field-cell inter-annotator agreement $449/450" in tex
    # the inaccurate causal claim is gone
    assert "extreme class imbalance depresses" not in tex
    assert "under extreme imbalance" not in tex
    assert "under imbalance" not in tex
    # numbers and the transparent limits stay visible
    for needle in ("$444/450$", "$445/450$", "0.0428", "0.908", "0.116", "0.085",
                   "after submission", "seven rows"):
        assert needle in tex, needle


def test_cell_level_alpha_recomputed_from_returned_sheets():
    units, pa, pb = _cell_ratings()
    assert len(units) == 450  # 50 sentences x 9 acc_<field> cells
    alpha = krippendorff_alpha_nominal(units)
    kappa = cohen_kappa(pa, pb, [0, 1])
    assert round(alpha, 4) == 0.9081
    assert round(kappa, 3) == 0.908
    assert abs(sum(a == b for a, b in zip(pa, pb)) / len(pa) - 449 / 450) < 1e-12
    # the committed scoring records both values: the unchanged sentence-pooled
    # 0.0428 and the added field-cell-level 0.9081
    official = json.loads((HUM / "scoring-20261228.json").read_text(encoding="utf-8"))
    mr = official["iaa"]["multi_rater"]
    assert mr["acc_pooled_krippendorff_alpha_nominal"] == 0.0428
    assert mr["acc_pooled_cell_level_krippendorff_alpha_nominal"] == 0.9081
    # reproduce the 0.0428: pooling all nine fields of a sentence into one unit
    a, b = _read_sheets()
    A, B = {r["tph_id"]: r for r in a}, {r["tph_id"]: r for r in b}
    cols = [c for c in a[0] if c.startswith("acc_")]
    per_sent = [[int(A[t][c]) for c in cols if A[t][c] in ("0", "1")]
                + [int(B[t][c]) for c in cols if B[t][c] in ("0", "1")] for t in A]
    assert len(per_sent) == 50
    assert round(krippendorff_alpha_nominal(per_sent), 4) == 0.0428
