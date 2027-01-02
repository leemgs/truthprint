#!/usr/bin/env python3
"""Build the anonymized supplementary artifact for the ACL submission.

The public repository identifies the author (repository URL, CITATION file,
author block of the IEEE/Nature sources, review notes). This script never
modifies the repository: it copies an allow-list of git-tracked files into a
fresh directory, scrubs repository URLs, writes an anonymous README and paper
Makefile, refuses to finish if any identifying string survives, and zips the
result.

Usage:
    python3 tools/make_anonymous_artifact.py [--out dist/truthprint-anonymous-artifact.zip]
                                             [--keep-dir DIR] [--self-test]
"""
from __future__ import annotations

import argparse
import fnmatch
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP = "truthprint-artifact"

# Allow-list of git-tracked paths (fnmatch patterns, matched against the repo path).
INCLUDE = [
    "code/*",
    "paper/results/*",
    "data/*",
    "human_eval_packet/*",
    "DATA_CARD.md", "CACHE_SCHEMA_AUDIT.md",
    "paper/acl_main.tex", "paper/references.bib", "paper/acl.sty", "paper/acl_natbib.bst",
    "paper/appendix_moved/*",
    "paper/tools/ink_audit.py", "paper/tools/check_refs.py", "paper/tools/verify_claims.py",
    "handoff/*.ipynb", "handoff/schemas/*", "handoff/samples/*", "handoff/validate_handoff.py",
]
EXCLUDE = [
    "code/CITATION.cff",          # names the repository owner
    "*_KO.md",                    # Korean-language working notes
    "handoff/Truthprint_Handoff_Colab.ipynb",    # generic hand-off notebooks,
    "handoff/Truthprint_Handoff_Kaggle.ipynb",   # not used by any paper result
    "paper/appendix_moved/appendix_moved.aux", "paper/appendix_moved/appendix_moved.log",
    "paper/appendix_moved/appendix_moved.bbl", "paper/appendix_moved/appendix_moved.blg",
    "paper/appendix_moved/appendix_moved.out",
    "*/__pycache__/*", "*.pyc",
]

# Identifying strings: the build fails if any of these survive (case-insensitive).
FORBIDDEN = [r"leemgs", r"geunsik", r"gmail\.com", r"independent researcher",
             r"\blim,\s*g\b", r"/home/user", r"claude-0", r"scratchpad"]

ANON_URL = "<ANONYMIZED-REPOSITORY-URL>"
SCRUB = [
    # badge / homepage lines are dropped entirely
    (re.compile(r"^.*actions/workflows/ci\.yml/badge\.svg.*\n", re.M), ""),
    (re.compile(r"^(Homepage|Repository) = \"https://github\.com/leemgs/truthprint\"\n", re.M), ""),
    (re.compile(r"https://colab\.research\.google\.com/github/leemgs/truthprint/blob/main/"), ANON_URL + "/"),
    (re.compile(r"https://raw\.githubusercontent\.com/leemgs/truthprint/main/"), ANON_URL + "/"),
    (re.compile(r"https://github\.com/leemgs/truthprint(\.git)?"), ANON_URL),
    # workflow wording in the hand-off tooling
    (re.compile(r"before sending it to Claude"), "before running the evaluation"),
    (re.compile(r"\(provided by Claude; "), "(provided with the artifact; "),
    (re.compile(r"hand this folder to Claude"), "run the evaluation scripts on this folder"),
    # the commercial assistant's product name is not needed in the anonymous artifact
    (re.compile(r"\bClaude\b"), "a commercial LLM"),
]
HANGUL = re.compile("[\uac00-\ud7a3]")
# Annotator instructions in the blind packet are written in the annotators'
# language (Korean) by design: an evaluation artifact, not a working note.
# human_eval_packet/INSTRUCTIONS_1PAGE_EN.md is the English convenience
# rendering of the same one-page instructions; it is ordinary English, carries
# no identifying string, and is scanned like every other file (no exemption).
HANGUL_EXEMPT = {"human_eval_packet/INSTRUCTIONS_1PAGE.md"}

# The handoff notebooks are already written in English; no runtime translation is needed.

README = """# Truthprint — anonymized supplementary artifact

Code, committed data and result files for the anonymous ACL 2027 submission
*Truthprint: Contract-Collision Entropy Sets a Conditional Floor for
Semantic Provenance Under Translation---A Closed-Domain Feasibility Study*.
Every number of the paper's Truthprint results recomputes on a CPU from the files here.

## Contents

| Path | What |
|---|---|
| `code/` | Python package `truthprint` (extractors, provenance scheme, coding layer), evaluation scripts in `code/scripts/`, tests |
| `paper/results/` | Committed result files and the raw real-MT run (`realmt_b2/`: 50 source documents x 16 sentences, 4,800 NLLB-200-distilled-600M translations); `open_domain/` holds the open-domain benchmark (120 LLM-written sentences, attacks, cached LLM extractions); `realdoc_2b/` holds the pre-registered Wikipedia stress test (120 human-written documents, open-weight runs, both missing-row scorings) |
| `data/` | `MANIFEST_SHA256.csv` (59 dataset files with rows, bytes and SHA-256) and `dataset_audit.json` (hygiene, lexical-overlap audit, two returned independent human TPH-001--050 sheets, blank archival packet) |
| `DATA_CARD.md` | Datasheet-style card: provenance, schemas, licences, snapshot gaps, lexical-overlap audit, and a deployment preconditions checklist |
| `human_eval_packet/` | Pre-registered blank blind packet (TPH-001...TPH-050; 6 archival blind files, `checksums.sha256`, deterministic builder, README, English convenience rendering of the Korean instructions); archival 0 filled cells; returned human sheets under `paper/results/human_validation_tph/` |
| `paper/acl_main.tex` | Paper source (anonymous, all appendices A--Z in the single PDF); `make -C paper` builds `main.pdf` |
| `paper/appendix_moved/` | Supplementary copies of Apps. G, N, Q, T, U, Z (also printed in `main.pdf`): verbatim `S1`--`S6` sources, standalone `appendix_moved.pdf`, `guide.tex` (unified Appendix Guide) and `manifest.json` |
| `handoff/` | GPU notebooks used to produce the translations, the token-watermark (KGW) baseline and the cached neural extractions; schemas and samples |

Repository URLs in the notebooks were replaced by `<ANONYMIZED-REPOSITORY-URL>`;
upload this folder instead of cloning.

## Reproduce

```bash
cd code && pip install -e ".[dev]" && pytest -q          # unit and consistency tests
python3 -m truthprint.cli selftest                         # P1-P4, L1-L3, 0/20,000 tag acceptances
cd code
python3 scripts/eval_multilingual.py ../paper/results/realmt_b2          # Stage-2 field recovery
python3 scripts/eval_provenance.py   ../paper/results/realmt_b2          # authentication by contract
python3 scripts/eval_ledger_search.py ../paper/results/realmt_b2         # verification without an identifier
python3 scripts/eval_ledger_scale.py ../paper/results/realmt_b2 --validate   # ledgers up to 100,050 documents
python3 scripts/eval_cat4_measured_fpr.py --folder ../paper/results/realmt_b2 --out ../paper/results/cat4_measured_fpr   # measured cat4 FPR and id-free ledger-size envelope (App. W part D)
python3 scripts/eval_handoff.py      ../paper/results/realmt_b2 --objective   # surface-carrier parse coverage
pip install model2vec   # optional embedding backend for the baselines below
python3 scripts/eval_semantic_baselines.py --b2 ../paper/results/realmt_b2   # matched-FPR comparison (Table 1)
pip install sentence-transformers   # optional paraphrase-tuned encoder (Table 1, rows marked *)
python3 scripts/eval_semantic_baselines.py --b2 ../paper/results/realmt_b2 --model st:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
python3 scripts/eval_same_text.py ../paper/results/realmt_b2 --docs 30 --work ../paper/results/same_text --stage score   # same-text KGW/SynthID-Text vs Truthprint (cached generations)
python3 scripts/eval_same_text_fidelity.py ../paper/results/realmt_b2 ../paper/results/same_text   # same-text fact fidelity and draws per sentence
python3 scripts/eval_same_text_noresample.py ../paper/results/realmt_b2 ../paper/results/same_text   # same-text, Truthprint on one sample (first draws stored)
python3 scripts/eval_same_text_diagnosis.py ../paper/results/realmt_b2 ../paper/results/same_text --out ../paper/results/same_text_diagnosis --generator Qwen/Qwen2.5-0.5B-Instruct   # deterministic same-text gap diagnosis: realization drift vs translation loss vs lexicon normalisation (5 languages)
python3 scripts/eval_same_text.py ../paper/results/realmt_b2 --docs 50 --tries 4 --seed 20261023 --model Qwen/Qwen2.5-3B-Instruct --conds ko ar de zh hi --work ../paper/results/same_text_qwen3b --out ../paper/results/same_text_qwen3b/same_text --stage score   # re-score the Qwen2.5-3B same-text run from its committed raw generations/translations (CPU re-score; needs transformers)
python3 scripts/eval_same_text_noresample.py ../paper/results/realmt_b2 ../paper/results/same_text_qwen3b --out ../paper/results/same_text_qwen3b/same_text_noresample   # 3B first-sample control
python3 scripts/eval_same_text_diagnosis.py ../paper/results/realmt_b2 ../paper/results/same_text_qwen3b --out ../paper/results/same_text_qwen3b/same_text_diagnosis --generator Qwen/Qwen2.5-3B-Instruct   # 3B gap diagnosis (no model, no network)
python3 scripts/eval_threshold_sensitivity.py   # document-attribution threshold sensitivity (re-scores the committed corpus)
python3 scripts/eval_doc_rule.py            # document rule and the field-product check (derived, no model)
python3 scripts/eval_field_errors.py ../paper/results/realmt_b2   # field errors split into abstentions and misreads
python3 scripts/eval_semantic_fp.py         # per-sentence contract-collision floor and entropy crossover
python3 scripts/eval_scale_model.py         # document-level false attribution vs. length and ledger size
python3 scripts/eval_floor_refine.py       # field-specificity bits, plug-in bias, exact tag-length acceptance, majority rule (derived, no model)
python3 scripts/eval_frontier_analysis.py  # survival/tamper plane, CI widths, open-domain failure dissection, contract frontier (derived, no model)
python3 scripts/eval_paired_stats.py           # paired exact McNemar tests, cluster-bootstrap CIs, effect sizes (derived, no model)
python3 scripts/eval_pvsa.py                   # public verification: end-to-end real-MT re-score, selective disclosure, probes, benchmarks
python3 scripts/eval_tradeoff.py               # contract frontier knapsack, translation-channel MI, Figure 2 (derived, no model)
python3 scripts/eval_normalization.py          # extractor error decomposition across vocabulary-independent levels (derived, no model)
python3 scripts/eval_matched_fpr_calibration.py  # calibration bounds of the 50-null matched-FPR thresholds and pooled-null sensitivity (offline re-score; cached Qwen2.5 tokenizer + transformers on CPU)
python3 scripts/eval_contract_ablation.py   # contract-width ablation, field dependence and boundary fragility
python3 scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain   # open-domain benchmark (cached extractions, no key): tables and numbers
python3 scripts/eval_open_domain_sensitivity.py ../paper/results/open_domain ../paper/results/open_domain_sensitivity   # leave-one-field-out ablation, abstention/misread, subset vs full, extractor agreement (derived, no model)
python3 scripts/eval_realdoc_2b.py --missing exclude   # 2B Wikipedia stress test: primary missing-row convention (writes ../paper/results/realdoc_2b/verify/)
python3 scripts/eval_realdoc_2b.py --missing nomatch   # 2B sensitivity: full denominator, missing never matches
python3 scripts/eval_neural_defense.py --local --model Qwen/Qwen2.5-1.5B-Instruct --n 100 --seed 20261216 --cache ../paper/results/neural_defense_cache_local.jsonl --out ../paper/results/neural_defense_local_qwen15b.md   # local-model neural-defense negative control (cached extractions, no key)
python3 scripts/eval_same_text_quality.py ../paper/results/same_text   # GPT-2 perplexity fluency proxy
python3 scripts/eval_edited_tamper.py ../paper/results/realmt_b2 ../paper/results/edited_tamper   # edited-text tamper re-translated by NLLB
python3 scripts/eval_kgw_gpt2.py --work ../paper/results/kgw_gpt2 --stage summarize   # KGW GPT-2 row from the released raw scores
python3 scripts/eval_llm_edited_tamper.py ../paper/results/realmt_b2 ../paper/results/edited_tamper --work ../paper/results/llm_edited_tamper --stage score   # edited facts reworded by an LLM, then translated
python3 scripts/eval_plural_artifact.py ../paper/results/realmt_b2_legacy ../paper/results/realmt_b2   # generator plural fix: legacy vs corrected corpus
python3 scripts/make_realmt.py /tmp/realmt_rebuild --compare ../paper/results/realmt_b2   # optional: re-translate on CPU (~30 min, 4 threads)
python3 scripts/eval_retrieval.py --real-embedding                       # retrieval / NLI baselines
```

The GPT-2 KGW baseline is the W4 notebook run on a Kaggle GPU T4
(`handoff/Truthprint_W4_Baselines_Kaggle.ipynb`); its source sentences, translations,
provenance and 700 raw detector scores are committed under `paper/results/w4_kaggle_gpu/`,
and its table is re-scored by
`python3 scripts/eval_baselines_real.py ../paper/results/w4_kaggle_gpu/05_baseline_outputs.jsonl --truthprint ../paper/results/w4_kaggle_gpu/provenance.json --out ../paper/results/w4_kaggle_gpu`
(also regenerates `robustness.json`: ROC-AUC/PR-AUC, TPR at 5% FPR, threshold and
joint bootstrap CIs, fixed-z operating points and exact paired McNemar tests). The
revised W4 notebook pins per-document seeds, saves the generations and logs the git
SHA and config hash in the output JSON.
A seeded CPU re-run of the same protocol
(`python3 scripts/eval_kgw_gpt2.py --work ../paper/results/kgw_gpt2`, about 45 min on four
threads; the released generations, translations and raw scores let `--stage summarize`
reproduce that row) agrees with it. A `transformers` SynthID-Text arm on the same GPT-2
protocol (`paper/results/w4_kaggle_gpu/06_synthid_outputs.jsonl`) shows no mean g-value
signal above chance; MarkLLM SynthID/SIR were not run (MarkLLM did not install on Kaggle).
"""

MAKEFILE = """.PHONY: all audit clean

all:
\tpdflatex -interaction=nonstopmode -halt-on-error acl_main.tex
\tbibtex acl_main
\tpdflatex -interaction=nonstopmode -halt-on-error acl_main.tex
\tpdflatex -interaction=nonstopmode -halt-on-error acl_main.tex
\tmv -f acl_main.pdf main.pdf

audit: all
\tpython3 tools/ink_audit.py main.pdf

clean:
\trm -f *.aux *.log *.out *.bbl *.blg acl_main.pdf main.pdf
"""


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, check=True,
                         capture_output=True, text=True).stdout.splitlines()
    keep = []
    for f in out:
        if any(fnmatch.fnmatch(f, p) for p in EXCLUDE):
            continue
        if any(fnmatch.fnmatch(f, p) for p in INCLUDE):
            keep.append(f)
    return keep


def is_text(data: bytes) -> bool:
    return b"\0" not in data[:4096]


def build(dest: Path) -> list[str]:
    files = tracked_files()
    for f in files:
        src, dst = ROOT / f, dest / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        if is_text(data):
            text = data.decode("utf-8")
            for pat, rep in SCRUB:
                text = pat.sub(rep, text)
            dst.write_text(text, encoding="utf-8")
        else:
            dst.write_bytes(data)
    (dest / "README.md").write_text(README, encoding="utf-8")
    (dest / "paper" / "Makefile").write_text(MAKEFILE, encoding="utf-8")
    return files


def leaks(dest: Path) -> list[str]:
    rx = re.compile("|".join(FORBIDDEN + [r"\bclaude\b"]), re.I)
    found = []
    for p in sorted(dest.rglob("*")):
        if p.is_file():
            data = p.read_bytes().decode("utf-8", "replace")
            for m in rx.finditer(data):
                line = data.count("\n", 0, m.start()) + 1
                found.append(f"{p.relative_to(dest)}:{line}: {m.group(0)!r}")
            # Korean is an evaluation language (data, lexicon, tests); only prose
            # documents must not carry Korean-language working notes.
            rel = p.relative_to(dest).as_posix()
            h = HANGUL.search(data) if (p.suffix in (".md", ".ipynb") and rel not in HANGUL_EXEMPT) else None
            if h:
                found.append(f"{p.relative_to(dest)}: Korean text {h.group(0)!r}")
    return found


def self_test(dest: Path) -> None:
    """The artifact must build the paper and pass its tests on its own."""
    subprocess.run(["make", "-C", "paper", "all"], cwd=dest, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log = (dest / "paper" / "acl_main.log").read_text(errors="replace")
    bad = [l for l in log.splitlines() if re.search(r"Overfull|Float too large|undefined", l)]
    if bad:
        raise SystemExit("paper build warnings in artifact:\n" + "\n".join(bad[:10]))
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=dest / "code",
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("tests failed in artifact:\n" + r.stdout[-2000:])
    print("[self-test] paper builds cleanly;", r.stdout.strip().splitlines()[-1])
    for junk in ("acl_main.aux", "acl_main.log", "acl_main.out", "acl_main.bbl",
                 "acl_main.blg", "acl_main.pdf", "main.pdf"):
        (dest / "paper" / junk).unlink(missing_ok=True)
    for cache in dest.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)
    for egg in dest.rglob("*.egg-info"):
        shutil.rmtree(egg, ignore_errors=True)
    shutil.rmtree(dest / "code" / ".pytest_cache", ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "dist" / "truthprint-anonymous-artifact.zip"))
    ap.add_argument("--keep-dir", default=None, help="also leave the unpacked tree here")
    ap.add_argument("--self-test", action="store_true",
                    help="build the paper and run the tests inside the artifact")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / TOP
        files = build(dest)
        found = leaks(dest)
        if found:
            print("identifying strings remain; artifact NOT written:", *found, sep="\n  ")
            return 1
        if args.self_test:
            self_test(dest)
            found = leaks(dest)
            if found:
                print("identifying strings after self-test:", *found, sep="\n  ")
                return 1
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(dest.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(dest.parent))
        if args.keep_dir:
            shutil.copytree(dest, Path(args.keep_dir) / TOP, dirs_exist_ok=True)
        size = out.stat().st_size / 1e6
        print(f"[written] {out} ({len(files)} repository files + README + Makefile, {size:.1f} MB); "
              "no identifying strings found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
