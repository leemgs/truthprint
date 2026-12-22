#!/usr/bin/env python3
"""Unseen-template stress check: same gold facts, unseen out-of-lexicon wording.

The closed-domain results use synthetic template sentences whose open-class
words (agent, patient, predicate, time phrase, attribution, causation) are the
ones the hand-built six-language lexicon was built for.  How much of the result
is the mechanism and how much is that shared vocabulary?

This script renders the *same* 800 gold facts of ``realmt_b2`` two ways,
deterministically (no model, no network):

  * ``seen_template``   -- the paper's in-lexicon realization
                           (``truthprint.challenge.realize``) with voice and
                           time-position reflow: a positive control that the
                           extractor and the renderer agree;
  * ``unseen_template`` -- the same facts realized with out-of-inventory
                           wording for every open-class field: novel verbs
                           (iron out / put right / lay to rest / knock out /
                           square away), novel time phrases (the day just past /
                           24 hours prior / ...), novel agents and patients,
                           novel attribution and causation phrases, novel
                           must/should and may phrasings.

It then reads every sentence with the frozen Stage-2 lexicon, the three
canonicalization levels and the extended-coverage lexicon, and reports field
recovery, full-record accuracy, and core6/full9 provenance authentication --
both the successes (seen template, closed-class fields such as polarity) and
the failures (open-class fields under unseen wording), with Wilson 95% CIs.
Negation and numeric quantifiers are closed-class function words kept from the
template; the stress varies the open-class content words.

Usage:
    python3 scripts/eval_unseen_template_stress.py \
        --folder ../paper/results/realmt_b2 --out ../paper/results/unseen_template_stress
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint import challenge as ch  # noqa: E402
from truthprint.canonical import extract_invariants_canonical  # noqa: E402
from truthprint.multilingual import extract_invariants, FIELDS  # noqa: E402
from truthprint.multilingual_ext import extract_invariants as extract_ext  # noqa: E402
from truthprint.provenance import CONTRACTS  # noqa: E402
from truthprint.stats import wilson_ci  # noqa: E402

VERBS = [("iron out", "ironed out"), ("put right", "put right"),
         ("lay to rest", "laid to rest"), ("knock out", "knocked out"),
         ("square away", "squared away")]
TIME_NOVEL = {"previous": ["the day just past", "24 hours prior", "the day gone by"],
              "following": ["the day yet to come", "24 hours hence", "the day coming up"]}
ATTR = {"none": [""],
        "report": ["as the write-up put it, ", "per the internal memo, "],
        "vendor": ["as the merchant put it, ", "per the outside firm, "]}
CAUSE = {"none": "", "cause": " thanks to the blackout", "purpose": " to ward off the outage"}
AGENT_NOVEL = {"the developer": "the sysadmin", "the engineer": "the technician",
               "the operator": "the SRE", "the analyst": "the data wrangler"}
PATIENT_NOVEL = {"server error": "server fault", "memory leak": "memory drain",
                 "config drift": "settings imbalance", "cache miss": "caching glitch"}
LEVELS = ("frozen", "surface", "canonical", "extended", "multilingual_ext")


def _h(s: str, mod: int) -> int:
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16) % mod


def _plural(w: str) -> str:
    return w + ("es" if w.endswith(("s", "x", "z", "ch", "sh")) else "s")


def realize_unseen(g: dict, sid: str) -> str:
    base, past = VERBS[_h(sid + "|verb", len(VERBS))]
    vb = _h(sid + "|v", 2)
    tb = _h(sid + "|t", 2)
    attrs = ATTR[g["attribution"]]
    attr = attrs[_h(sid + "|attr", len(attrs))]
    time = TIME_NOVEL[g["time_dir"]][_h(sid + "|time", 3)]
    agent = AGENT_NOVEL[g["agent"]]
    patient = PATIENT_NOVEL[g["patient"]]
    q = g["quantity"]
    pphrase = f"the {patient}" if q == 1 else f"{q} {_plural(patient)}"
    neg = g["polarity"] == "negative"
    mod = g["modality"]
    if mod == "asserted" and vb == 1:
        core = f"{pphrase} was" + (" not" if neg else "") + f" {past} by {agent}"
    elif mod == "asserted":
        core = f"{agent} " + ("did not " if neg else "") + f"{base} {pphrase}"
    elif mod == "necessary":
        core = f"{agent} was obliged " + ("not " if neg else "") + f"to {base} {pphrase}"
    else:
        core = f"{agent} was likely " + ("not " if neg else "") + f"to {base} {pphrase}"
    core += CAUSE[g["causation"]]
    if tb == 0:
        body = f"{attr}{time}, {core}" if attr else f"{time.capitalize()}, {core}"
    else:
        body = f"{attr}{core}, {time}"
    return body[0].upper() + body[1:] + "."


def realize_seen(g: dict, sid: str) -> str:
    ef = ch.ExtFact(agent=g["agent"], patient=g["patient"], quantity=g["quantity"],
                    polarity=g["polarity"], time_dir=g["time_dir"],
                    modality=g["modality"], attribution=g["attribution"],
                    causation=g["causation"])
    return ch.realize(ef, _h(sid + "|v", 2), _h(sid + "|t", 2))


def _extract(level: str, text: str) -> dict:
    if level == "multilingual_ext":
        return extract_ext(text, "en")
    if level == "frozen":
        return extract_invariants(text, "en")
    return extract_invariants_canonical(text, "en", level)


def _rec(d: dict, fields: list[str]) -> tuple:
    return tuple(d.get(k) for k in fields)


def evaluate(folder: Path) -> dict:
    gold = {}
    for r in (json.loads(l) for l in (folder / "01_source_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()):
        for f in r["facts"]:
            gold[f["sent_id"]] = {k: f[k] for k in FIELDS}
    core6, full9 = CONTRACTS["core6"], CONTRACTS["full9"]
    out = {"n_facts": len(gold), "levels": list(LEVELS),
           "templates": {"seen_template": {}, "unseen_template": {}}}
    for tname, fn in (("seen_template", realize_seen), ("unseen_template", realize_unseen)):
        texts = {sid: fn(g, sid) for sid, g in gold.items()}
        for level in LEVELS:
            recov = Counter()
            n = c6 = f9 = 0
            by_time = defaultdict(lambda: [0, 0])
            for sid, g in gold.items():
                obs = _extract(level, texts[sid])
                n += 1
                for fld in FIELDS:
                    recov[fld] += int(obs.get(fld) == g[fld])
                c6 += int(_rec(obs, core6) == _rec(g, core6))
                f9 += int(_rec(obs, full9) == _rec(g, full9))
                tv = TIME_NOVEL[g["time_dir"]][_h(sid + "|time", 3)]
                by_time[tv][0] += int(obs.get("quantity") == g["quantity"])
                by_time[tv][1] += 1
            out["templates"][tname][level] = {
                "field_recovery": {fld: round(recov[fld] / n, 4) for fld in FIELDS},
                "core6_exact": [round(x, 4) for x in wilson_ci(c6, n)],
                "full9_exact": [round(x, 4) for x in wilson_ci(f9, n)],
                "quantity_recovery_by_time_phrase": {
                    k: round(v[0] / v[1], 4) for k, v in sorted(by_time.items())},
            }
    return out


def _ci(t) -> str:
    return f"{t[0]:.3f} [{t[1]:.3f},{t[2]:.3f}]"


def render(res: dict) -> str:
    L = ["# Unseen-template stress check (same 800 gold facts, two deterministic realizations)", "",
         "Offline, deterministic; no model, no network, no new labels.", ""]
    for tname in ("seen_template", "unseen_template"):
        L += [f"## {tname}", "",
              "| Level | " + " | ".join(FIELDS) + " | core6 exact | full9 exact |",
              "|---|" + "---|" * (len(FIELDS) + 2)]
        for level in LEVELS:
            v = res["templates"][tname][level]
            fr = [f"{v['field_recovery'][f]:.3f}" for f in FIELDS]
            L.append(f"| {level} | " + " | ".join(fr) + f" | {_ci(v['core6_exact'])} | "
                     f"{_ci(v['full9_exact'])} |")
        L.append("")
        v = res["templates"][tname]["frozen"]
        L += ["quantity recovery by time phrase (frozen lexicon): " + ", ".join(
            f"{k!r} {val:.3f}" for k, val in v["quantity_recovery_by_time_phrase"].items()), ""]
    L += ["Negation and numeric quantifiers are closed-class function words kept from the "
          "template; the unseen realization varies every open-class content word.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="../paper/results/realmt_b2")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    res = evaluate(Path(args.folder))
    md = render(res)
    print(md)
    if args.out:
        Path(args.out + ".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        Path(args.out + ".md").write_text(md, encoding="utf-8")
        print(f"[written] {args.out}.json / .md", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
