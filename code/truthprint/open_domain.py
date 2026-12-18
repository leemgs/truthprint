"""Open-domain (natural, open-vocabulary) invariant contracts for Truthprint.

The closed-domain evaluation uses a template generator over four agents, four
patients and one predicate, so the Stage-2 extractor and the corpus share a
fixed vocabulary.  This module supports the open-domain counterpart: the same
nine typed fields, but the three *open* fields (agent, patient, predicate) hold
arbitrary English noun phrases / verb lemmas, and the record is read by an
independent instruction-LLM extractor that shares no lexicon with the corpus.

It provides:

* :func:`canonical_open_invariants` -- canonicalise an open-domain record so
  that surface variation (case, leading articles, word order inside a noun
  phrase, plural inflection, verb inflection) compares equal across models and
  languages while the meaning fields stay intact;
* :func:`build_batch_prompt` -- the deterministic schema-guided extraction
  prompt for a batch of numbered sentences (any language);
* :func:`parse_batch_response` -- robustly parse a JSON-array reply into
  per-sentence canonical records (a missing field becomes ``None``, an honest
  abstention);
* :func:`field_entropy` / :func:`contract_collision_floor` -- empirical field
  entropy and the plug-in contract-collision floor used by the open-domain
  analysis (Proposition 3 of the paper).

Standard library only.
"""
from __future__ import annotations

import json
import math
import re

from .multilingual import FIELDS  # canonical 9-field schema

__all__ = [
    "OPEN_FIELDS", "canonical_open_invariants", "canonical_entity",
    "canonical_predicate", "build_batch_prompt", "parse_batch_response",
    "field_entropy", "contract_collision_floor", "crossover_vocabulary",
]

OPEN_FIELDS = list(FIELDS)

_STOP_TOKENS = {"the", "a", "an", "of", "and", "&", "its", "their", "this", "that", "these", "those"}
_NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "a single": 1, "single": 1,
}
_NEG_WORDS = {"no", "not", "none"}

_POLARITY = {"positive": "positive", "negative": "negative", "pos": "positive",
             "neg": "negative", "true": "positive", "false": "negative"}
_TIME = {"previous": "previous", "following": "following", "none": "none",
         "before": "previous", "after": "following", "past": "previous",
         "future": "following", "prior": "previous", "next": "following",
         "last year": "previous", "last quarter": "previous", "last month": "previous",
         "earlier": "previous", "previously": "previous", "already": "previous",
         "ago": "previous", "yesterday": "previous", "recently": "previous",
         "next year": "following", "next quarter": "following", "next month": "following",
         "later": "following", "soon": "following", "tomorrow": "following",
         "will": "following", "upcoming": "following", "in the future": "following",
         "no time": "none", "unspecified": "none", "null": "none", "na": "none",
         "n/a": "none", "": "none"}
_MODALITY = {"asserted": "asserted", "necessary": "necessary", "possible": "possible",
             "must": "necessary", "required": "necessary", "should": "necessary",
             "need": "necessary", "needs": "necessary", "has to": "necessary",
             "have to": "necessary", "ought": "necessary",
             "may": "possible", "might": "possible", "could": "possible",
             "possibly": "possible", "perhaps": "possible", "likely": "possible",
             "certain": "asserted", "fact": "asserted", "plain": "asserted",
             "": "asserted"}
_ATTRIBUTION = {"none": "none", "report": "report", "vendor": "vendor",
                "no source": "none", "null": "none", "study": "report",
                "researchers": "report", "report/study": "report",
                "according to a report": "report", "according to a study": "report",
                "report says": "report", "study says": "report",
                "company": "vendor", "supplier": "vendor", "industry": "vendor",
                "industry group": "vendor", "according to the company": "vendor",
                "according to the vendor": "vendor", "": "none"}
_CAUSATION = {"none": "none", "cause": "cause", "purpose": "purpose",
              "because": "cause", "because of": "cause", "due to": "cause",
              "owing to": "cause", "as a result of": "cause", "caused by": "cause",
              "reason": "cause", "goal": "purpose", "in order to": "purpose",
              "to prevent": "purpose", "to avoid": "purpose", "so as to": "purpose",
              "to protect": "purpose", "null": "none", "": "none"}


def _plural_stem(tok: str) -> str:
    """Light English number normalisation for noun-phrase tokens."""
    w = tok
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith(("ses", "xes", "zes", "ches", "shes")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _verb_stem(tok: str) -> str:
    """Light English inflection normalisation for a verb lemma token."""
    w = tok
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    if len(w) > 3 and w.endswith("e"):
        w = w[:-1]
    return w


def canonical_entity(value) -> str | None:
    """Canonical open-vocabulary entity phrase (agent / patient).

    Lowercases, drops articles/numbers/stop tokens, singularises tokens, and
    sorts the remaining content tokens so that e.g. "the Ministry of Energy",
    "energy ministry" and "three energy ministries" compare equal.  Returns
    ``None`` for an empty or missing value.
    """
    if value is None:
        return None
    s = str(value).strip().lower()
    if not s or s in {"null", "none", "n/a", "na", "unknown"}:
        return None
    s = s.replace("’", "'")
    s = re.sub(r"[^a-z0-9\s\-]", " ", s)
    toks = []
    for tok in s.split():
        tok = tok.strip("-")
        if not tok or tok in _STOP_TOKENS or tok in _NEG_WORDS:
            continue
        if tok.isdigit() or tok in _NUMBER_WORDS:
            continue
        toks.append(_plural_stem(tok))
    if not toks:
        return None
    return " ".join(sorted(toks))


def canonical_predicate(value) -> str | None:
    """Canonical open-vocabulary predicate: uppercase, inflection-normalised."""
    if value is None:
        return None
    s = str(value).strip().lower()
    if not s or s in {"null", "none", "n/a", "na", "unknown"}:
        return None
    s = re.sub(r"[^a-z0-9\s\-]", " ", s)
    toks = [_verb_stem(t) for t in s.split() if t]
    if not toks:
        return None
    return " ".join(toks).upper()


def _norm_choice(value, table, default=None):
    if value is None:
        return default
    s = str(value).strip().lower()
    if not s:
        return default
    return table.get(s, default)


def _norm_quantity(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    s = str(value).strip().lower()
    m = re.search(r"-?\d+", s)
    if m:
        return int(m.group())
    for w, v in _NUMBER_WORDS.items():
        if s == w:
            return v
    return None


def canonical_open_invariants(inv: dict) -> dict:
    """Canonicalise a nine-field open-domain invariant record."""
    inv = inv or {}
    return {
        "agent": canonical_entity(inv.get("agent")),
        "patient": canonical_entity(inv.get("patient")),
        "predicate": canonical_predicate(inv.get("predicate")),
        "polarity": _norm_choice(inv.get("polarity"), _POLARITY, "positive"),
        "quantity": _norm_quantity(inv.get("quantity")),
        "time_dir": _norm_choice(inv.get("time_dir"), _TIME, "none"),
        "modality": _norm_choice(inv.get("modality"), _MODALITY, "asserted"),
        "attribution": _norm_choice(inv.get("attribution"), _ATTRIBUTION, "none"),
        "causation": _norm_choice(inv.get("causation"), _CAUSATION, "none"),
    }


_SCHEMA_DOC = """You extract the meaning of each numbered sentence into a 9-field invariant record.
For every sentence use exactly these fields:
- agent: the entity that performs the main action, as a short lowercase English noun phrase without a leading article or number (e.g., "energy ministry"). Translate to English if the sentence is in another language.
- patient: the entity that the action affects, as a short lowercase English noun phrase without a leading article or number (e.g., "coal subsidies"). Translate to English if needed.
- predicate: the main action as an UPPERCASE English base-form verb lemma (e.g., APPROVE, PHASE OUT).
- polarity: "positive" if the sentence states the event as happening or holding; "negative" if the event is negated (not, never, failed to, did not, no longer).
- quantity: the integer count of the patient entities (singular or "one" = 1).
- time_dir: "previous" if the event is placed before the reference time (last year, earlier, already, ago); "following" if after it (next year, will, in 2030); "none" if there is no time reference.
- modality: "asserted" for a plain fact; "necessary" for must / should / required / need to; "possible" for may / might / could / possibly.
- attribution: "report" if the claim is credited to a report, study, or researchers; "vendor" if credited to a company, supplier, vendor, or industry group; "none" if no source is cited.
- causation: "cause" for because / due to / owing to / as a result of / caused by; "purpose" for in order to / to prevent / to avoid / so as to; "none" otherwise.
Use null only if a field truly cannot be determined.
Return ONLY a JSON array with one object per sentence, in order. Every object has exactly the keys: idx, agent, patient, predicate, polarity, quantity, time_dir, modality, attribution, causation.

Sentences:
"""


def build_batch_prompt(sentences: list[tuple[str, str]]):
    """Deterministic extraction prompt for ``[(lang, text), ...]``.

    Returns ``(prompt, local_ids)`` where ``local_ids`` are 1-based indexes
    matching the ``idx`` field of the reply objects.
    """
    lines = []
    for i, (lang, text) in enumerate(sentences, 1):
        text = " ".join(str(text).split())
        lines.append(f"{i}. [{lang}] {text}")
    return _SCHEMA_DOC + "\n".join(lines) + "\n", list(range(1, len(sentences) + 1))


def _loads_json_array(raw: str):
    if not raw:
        return None
    text = raw.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end > start:
        blob = text[start:end + 1]
        try:
            return json.loads(blob)
        except json.JSONDecodeError:
            try:
                return json.loads(blob.replace("'", '"'))
            except json.JSONDecodeError:
                return None
    # accept a single object or an object wrapper {"results": [...]}
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            d = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None
        if isinstance(d, dict):
            for key in ("results", "sentences", "items", "data"):
                if isinstance(d.get(key), list):
                    return d[key]
            return [d]
    return None


def parse_batch_response(raw: str, sent_ids: list[str]) -> dict:
    """Parse an LLM reply into ``{sent_id: canonical record}``.

    Missing/unparsable records become all-``None`` dictionaries (abstention).
    Objects are matched by ``idx`` (1-based) when present, otherwise in order.
    """
    empty = {f: None for f in FIELDS}
    out = {sid: dict(empty) for sid in sent_ids}
    arr = _loads_json_array(raw)
    if not isinstance(arr, list):
        return out
    n = len(sent_ids)
    for pos, item in enumerate(arr[:n]):
        if not isinstance(item, dict):
            continue
        idx = item.get("idx", item.get("id"))
        try:
            k = int(idx) - 1 if idx is not None else pos
        except (TypeError, ValueError):
            k = pos
        if 0 <= k < n:
            sid = sent_ids[k]
            rec = {f: item.get(f) for f in FIELDS}
            out[sid] = canonical_open_invariants(rec)
    return out


# --- contract entropy / collision floor ----------------------------------- #

def field_entropy(values: list) -> dict:
    """Empirical Shannon entropy, collision probability and collision entropy."""
    vals = [json.dumps(v, ensure_ascii=False, sort_keys=True) if isinstance(v, (dict, list)) else v
            for v in values]
    n = len(vals)
    if n == 0:
        return {"n": 0, "distinct": 0, "entropy_bits": 0.0,
                "collision_prob": 1.0, "collision_entropy_bits": 0.0}
    counts: dict = {}
    for v in vals:
        key = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
        counts[key] = counts.get(key, 0) + 1
    h = 0.0
    coll = 0.0
    for c in counts.values():
        p = c / n
        h -= p * math.log2(p)
        coll += p * p
    return {
        "n": n,
        "distinct": len(counts),
        "entropy_bits": h,
        "collision_prob": coll,
        "collision_entropy_bits": -math.log2(coll) if coll > 0 else float("inf"),
    }


def contract_collision_floor(records: list[dict], contract_fields: list[str]) -> dict:
    """Plug-in pairwise contract-collision floor under field independence.

    ``f = prod_f sum_v p_f(v)^2`` from the empirical marginals of ``records``.
    Because a finite sample under-counts unseen open-vocabulary values, this
    plug-in estimate is an *upper bound* on the true collision probability
    (a conservative direction for a false-positive floor).
    """
    per_field = {}
    f = 1.0
    h = 0.0
    for fld in contract_fields:
        e = field_entropy([r.get(fld) for r in records])
        per_field[fld] = e
        f *= e["collision_prob"]
        h += e["entropy_bits"]
    return {
        "fields": list(contract_fields),
        "per_field": per_field,
        "collision_floor": f,
        "collision_entropy_bits": -math.log2(f) if f > 0 else float("inf"),
        "entropy_bits": h,
    }


def crossover_vocabulary(closed_collision_product: float, n_open_fields: int,
                         tag_bits: int = 32) -> float:
    """Per-field effective vocabulary V* at which f_C = 2^-tau.

    With ``n_open_fields`` open fields each having collision probability 1/V and
    the closed fields contributing ``closed_collision_product``:
    ``f_C(V) = closed_collision_product * V^-n``; solve for ``f_C = 2^-tag_bits``.
    """
    if closed_collision_product <= 0 or n_open_fields <= 0:
        return float("inf")
    return (closed_collision_product * (2.0 ** tag_bits)) ** (1.0 / n_open_fields)
