"""Offline claim audit: paper/tools/verify_claims.py must pass on the ACL source."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "paper" / "tools" / "verify_claims.py"


def test_claim_audit_passes():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "claim_audit.json"
        r = subprocess.run([sys.executable, str(TOOL), "--out", str(out)],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        d = json.loads(out.read_text(encoding="utf-8"))
    assert d["passed"] == d["total"]
    assert d["total"] >= 60
    ids = {c["id"] for c in d["checks"]}
    for must in ("cat4_floor_2.12e-2", "core6_floor_5.15e-3", "nested_298_of_300",
                 "soft_neural_cat4_0.020_to_0.823", "wiki_core6_40_of_73304",
                 "exhaustive_heldout_300", "exhaustive_with_predicate_core6_299",
                 "disclosure_monotone", "wiki_core6_cluster_ci",
                 "human_449_of_450_kappa_0.908"):
        assert must in ids, must
