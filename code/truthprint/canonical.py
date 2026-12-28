"""Diagnostic canonicalizer for the Stage-2 extractor (post-hoc probe).

The primary numbers in the paper use the frozen lexicon
(:func:`truthprint.multilingual.extract_invariants`).  This module is a
*separate*, clearly labelled diagnostic probe built to answer one question a
reviewer asked: when free LLM wording is translated and the frozen extractor
misses a field, how much of the loss is a *normalization* artefact
(orthography, morphology, word-boundary matching) and how much is genuine
lexical / translation drift?

It offers two cumulative levels, both applied symmetrically to the input text
and to the lexicon markers so that matching stays a plain string comparison:

``level="surface"``
    Language-general surface canonicalization only, no new vocabulary and no
    numeral morphology: Unicode NFKC and whitespace folding; lower-casing for
    English/German; Arabic diacritics (tashkeel) and tatweel removal,
    alef/ya/ta-marbuta unification and stripping of the definite article and
    conjunction/preposition clitics; boundary-aware word matching with
    explicit numerals preferred over the indefinite-article homograph
    (German ``ein``, English ``a``).

``level="canonical"``
    Surface canonicalization plus the standard morphological variants of the
    numerals already in the lexicon: Korean attributive 두/세/네/한; Arabic
    construct-state numerals ثلاث/خمس/... and the dual suffix ـين/ـان on a
    counted lexicon noun; Korean so an attached case particle or counter
    cannot break a match.

``level="extended"``
    Canonicalization plus standard dictionary renderings that the frozen
    lexicon lacks (e.g. Korean 고치다/정비하다/정하다 for FIX and 사업자 for
    "operator"; Arabic فشل/عدم as negators; German festsetzen/festlegen for
    fixing a configuration).

Only ``surface`` and ``canonical`` are vocabulary-independent; ``extended``
adds dictionary entries.  The levels are designed *after* inspecting the
failures of the same-text 0.5B run; they are a diagnostic ceiling, not a
held-out estimate, and the frozen-lexicon numbers remain the primary results.
"""
from __future__ import annotations

import re
import unicodedata

from truthprint import multilingual as ml

__all__ = ["extract_invariants_canonical", "ARABIC_NORM_NOTE", "LEVELS"]

LEVELS = ("surface", "canonical", "extended")

ARABIC_NORM_NOTE = (
    "diacritics/tatweel removed; alef/ya/ta-marbuta unified; definite article "
    "and conjunction/preposition clitics stripped"
)

_AR_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_AR_CLITIC_PREFIX = ("وال", "فال", "بال", "كال", "لل")
_AR_UNI = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})

# --- extra morphology / dictionary coverage (extended level only) ----------- #
_KO_FIX_EXT = ["고치", "고쳐", "정비", "정하", "정해"]
_KO_AGENT_OPERATOR_EXT = ["사업자"]
_AR_NEG_EXT = ["فشل", "عدم"]
_DE_FIX_EXT = ["festsetz", "festgesetz", "festleg", "festgeleg", "festgestellt", "anpass",
               "beseitig", "bereinig"]


def _ar_norm_phrase(s: str) -> str:
    s = _AR_DIACRITICS.sub("", s).translate(_AR_UNI)
    words = []
    for w in s.split():
        if len(w) > 4:
            for p in _AR_CLITIC_PREFIX:
                if w.startswith(p) and len(w) - len(p) >= 3:
                    w = "ال" + w[len(p):] if p == "لل" else w[len(p):]
                    break
        if w.startswith("ال") and len(w) > 4:
            w = w[2:]
        words.append(w)
    return " ".join(words)


def _norm(text: str, lang: str, strip: bool = True) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", " ", text)
    if strip:
        text = text.strip()
    if lang in ("en", "de"):
        text = text.lower()
    if lang == "ar":
        text = _ar_norm_phrase(text)
    return text


def _norm_marker(m: str, lang: str) -> str:
    # markers such as the Chinese "得 " rely on their trailing space; keep outer
    # whitespace intact (NFKC + internal whitespace folding only)
    return _norm(m, lang, strip=False)


# --- numeral extraction ----------------------------------------------------- #
_KO_NUMERAL_VARIANTS = {"두": 2, "세": 3, "네": 4, "한": 1}
_KO_PATTERN = re.compile(r"(?:^|\s)(두|세|네|한)(?=\s|개|가지|번|명|건|회|차례|달|일|주)")
_AR_NUMERAL_VARIANTS = {
    "ثلاث": 3, "خمس": 5, "ست": 6, "سبع": 7, "ثمن": 8, "ثماني": 8, "تسع": 9, "عشر": 10,
    "اثن": 2, "اثني": 2, "اثنتي": 2, "اربع": 4,
}


def _word_in(text: str, word: str) -> bool:
    return re.search(r"(?:^|[\s\.,،;:!?()\"'])(" + re.escape(word) + r")(?=$|[\s\.,،;:!?()\"'])",
                     text) is not None


def _strip_time(text: str, lang: str, mk) -> str:
    out = text
    for tv in ml._TIME.values():
        for tm in tv.get(lang, []):
            out = out.replace(mk(tm), " ")
    return re.sub(r"\s+", " ", out)


def _quantity(text: str, lang: str, mk, morphology: bool = True) -> int:
    qtext = _strip_time(text, lang, mk)
    digits = qtext.translate(ml._ARABIC_DIGITS)
    m = re.search(r"\d+", digits)
    if m:
        return int(m.group())
    table = ml._NUMWORD.get(lang, {})
    if lang == "de":
        # explicit numerals first; "ein/eine" (also the indefinite article) only as fallback
        order = [w for w in table if not w.strip().startswith("ein")] + \
                [w for w in table if w.strip().startswith("ein")]
    elif lang == "en":
        order = [w for w in table if w.strip() != "a"] + \
                [w for w in table if w.strip() == "a"]
    else:
        order = list(table)
    for w in order:
        ww = mk(w).strip()
        if lang in ("zh", "ja"):
            if ww and ww in qtext:
                return table[w]
        elif _word_in(qtext, ww):
            return table[w]
    if not morphology:
        return 1
    if lang == "ko":
        m2 = _KO_PATTERN.search(qtext)
        if m2:
            return _KO_NUMERAL_VARIANTS[m2.group(1)]
    if lang == "ar":
        for w, v in _AR_NUMERAL_VARIANTS.items():
            if _word_in(qtext, w):
                return v
        # dual suffix on a counted lexicon noun (e.g. خطأين "two errors")
        for mk_list in (ml._PATIENT["server error"]["ar"], ml._AGENT["the developer"]["ar"]):
            for x in mk_list:
                x = mk(x)
                if x and re.search(re.escape(x) + r"(?:ين|ان)(?=$|\s)", qtext):
                    return 2
    return 1


def extract_invariants_canonical(text: str, lang: str, level: str = "canonical") -> dict:
    """Canonicalized variant of :func:`truthprint.multilingual.extract_invariants`."""
    if lang not in ml.LANGS:
        raise ValueError(f"lang must be one of {ml.LANGS}")
    if level not in LEVELS:
        raise ValueError("level must be 'surface', 'canonical' or 'extended'")
    norm = _norm(text, lang)

    def mk(m: str) -> str:
        return _norm_marker(m, lang)

    def first(table: dict):
        for value, langmap in table.items():
            if any(mk(m) in norm for m in langmap.get(lang, [])):
                return value
        return None

    out = {f: None for f in ml.FIELDS}
    out["agent"] = first(ml._AGENT)
    if out["agent"] is None and level == "extended" and lang == "ko":
        if any(m in norm for m in _KO_AGENT_OPERATOR_EXT):
            out["agent"] = "the operator"
    out["patient"] = first(ml._PATIENT)
    fix_markers = list(ml._FIX.get(lang, []))
    if level == "extended":
        if lang == "ko":
            fix_markers += _KO_FIX_EXT
        elif lang == "de":
            fix_markers += _DE_FIX_EXT
    if any(mk(m) in norm for m in fix_markers):
        out["predicate"] = "FIX"
    padded = f" {norm} "
    neg_markers = list(ml._NEG.get(lang, []))
    if level == "extended" and lang == "ar":
        neg_markers += _AR_NEG_EXT
    if lang == "ar":
        neg_hit = any(mk(m).strip() in norm.split() for m in neg_markers)
    else:
        neg_hit = any(mk(m) in padded for m in neg_markers)
    out["polarity"] = "negative" if neg_hit else "positive"
    out["quantity"] = _quantity(norm, lang, mk, morphology=(level != "surface"))
    out["time_dir"] = first(ml._TIME)
    if any(mk(m) in norm for m in ml._MOD_POSSIBLE.get(lang, [])):
        out["modality"] = "possible"
    elif any(mk(m) in norm for m in ml._MOD_NECESSARY.get(lang, [])):
        out["modality"] = "necessary"
    else:
        out["modality"] = "asserted"
    out["attribution"] = first(ml._ATTR) or "none"
    out["causation"] = first(ml._CAUSE) or "none"
    return out
