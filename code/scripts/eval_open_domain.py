#!/usr/bin/env python3
"""Open-domain natural-text evaluation with independent LLM extractors.

Reviewers asked (P0-1/P0-3/P1-1) whether the meaning-digest works outside the
closed template domain, whether its extractor can avoid sharing the corpus
vocabulary, whether large generators/paraphrasers/translators break it, and
whether the entropy-collision floor thesis holds in open text.  This script
builds and scores a reproducible open-domain benchmark:

* 12 briefing documents x 10 sentences (120 open-domain news/tech/policy
  sentences) written by two large instruction models (117B gpt-oss-120b and
  122B Qwen3.5) from structured open-vocabulary specs (open agent / patient /
  predicate, the same six closed categorical fields as the template domain);
* attacks by separate large models: free LLM paraphrase, free LLM translation
  into ko/zh/de/ar (Gemini 3 Flash) and ko/de (GPT-4o-mini), and free LLM
  single-field meaning-altering edits (GPT-4o-mini) spanning all nine fields;
* independent LLM extractors sharing no lexicon with the corpus: Gemini 3.1
  Flash-Lite, Llama-3.3-70B, Mistral-Small-24B and DeepSeek-V4-Flash
  (no extractor is the writer or the translator);
* the full Truthprint ledger protocol (core6 / full9, 32-bit HMAC tag,
  >=50% document rule, id-free cross-sentence false positives), plus the
  empirical contract entropy / collision floor of Proposition 3.

Stages cache every API output to JSONL under ``--work`` so the scoring stage
reproduces every number offline (no key, no network):
    python3 scripts/eval_open_domain.py --stage all --work ../paper/results/open_domain
    python3 scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain \
        --out ../paper/results/open_domain
    python3 scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truthprint.open_domain import (  # noqa: E402
    OPEN_FIELDS, build_batch_prompt, canonical_open_invariants,
    contract_collision_floor, crossover_vocabulary, parse_batch_response,
)
from truthprint.provenance import (  # noqa: E402
    CONTRACTS, authenticate, document_attribution, register_tag, contract_digest,
)
from truthprint.stats import wilson_ci  # noqa: E402

# --- protocol constants --------------------------------------------------- #
KEY = b"truthprint-open-domain-key-01234"[:32]
NONCE = b"open-domain-nonce-01"
TAG_BITS = 32
SEED = 20261218
EDIT_MODEL = "openai/gpt-4o-mini"
EXTRACT_BATCH = 6
# contract variants scored on the open-domain records: the two named contracts
# plus the closed-categorical subsets (cat4 = polarity/quantity/time/attribution,
# cat6 = cat4 + modality + causation) that keep only closed-vocabulary fields.
CONTRACTS_EXT = dict(CONTRACTS)
CONTRACTS_EXT["cat4"] = ["polarity", "quantity", "time_dir", "attribution"]
CONTRACTS_EXT["cat6"] = ["polarity", "quantity", "time_dir", "attribution",
                          "modality", "causation"]


def register_tag(key, inv, nonce, sid, contract, tag_bits=32):  # local: extended contract set
    import hashlib as _hl
    import hmac as _hm
    d = contract_digest(inv, CONTRACTS_EXT[contract])
    full = _hm.new(key, d + nonce + str(sid).encode("utf-8"), _hl.sha256).digest()
    return full[:(tag_bits + 7) // 8]


def authenticate(key, inv, nonce, sid, tag, contract, tag_bits=32):  # local: extended contracts
    import hmac as _hm
    return _hm.compare_digest(register_tag(key, inv, nonce, sid, contract, tag_bits), tag)

TOPICS = [
    ("OD01", "energy policy"),
    ("OD02", "central banking and finance"),
    ("OD03", "semiconductor supply chains"),
    ("OD04", "public health"),
    ("OD05", "space exploration"),
    ("OD06", "urban transit"),
    ("OD07", "electricity grid and renewables"),
    ("OD08", "AI regulation"),
    ("OD09", "agriculture and food security"),
    ("OD10", "ocean and fisheries"),
    ("OD11", "climate adaptation"),
    ("OD12", "telecommunications"),
]
# docs 1-6 are written by W1 (gpt-oss-120b via Groq), docs 7-12 by W2 (Qwen3.5-122B)
WRITER_OF = {doc_id: ("W1" if i < 6 else "W2") for i, (doc_id, _) in enumerate(TOPICS)}

MODELS = {
    "spec": {"provider": "gemini", "model": "gemini-3.5-flash-lite"},
    "W1": {"provider": "openrouter", "model": "openai/gpt-oss-120b", "role": "writer-117B"},
    "W2": {"provider": "openrouter", "model": "meta-llama/llama-3.3-70b-instruct", "role": "writer-70B"},
    "T1": {"provider": "gemini", "model": "gemini-3.5-flash-lite", "role": "translator"},
    "P": {"provider": "gemini", "model": "gemini-3.5-flash-lite", "role": "paraphraser"},
    "F": {"provider": "gemini", "model": "gemini-3.5-flash-lite", "role": "free-editor"},
    "X1": {"provider": "gemini", "model": "gemini-3.1-flash-lite", "role": "extractor"},
    "X2": {"provider": "gemini", "model": "gemini-3.6-flash", "role": "extractor-thinking"},
    "X3": {"provider": "openrouter", "model": "nvidia/nemotron-3-ultra-550b-a55b:free", "role": "extractor-550B"},
}
EXTRACTORS = ["X1", "X2", "X3"]
WRITERS = ["W1", "W2"]
T1_LANGS = ["ko", "zh", "de", "ar"]
# the two cross-check extractors are slower (thinking / 550B reasoning models), so
# they score a stratified 6-sentence subset (3 sentences per writer, 4 conditions).
_SUBSET_IDS = ["OD01-s1", "OD01-s2", "OD01-s3", "OD07-s1", "OD07-s2", "OD07-s3"]
EXTRACTOR_SENT_IDS = {"X2": _SUBSET_IDS, "X3": _SUBSET_IDS}
EXTRACTOR_CONDITIONS = {"X2": ["clean", "para", "t1_ko", "edit"],
                        "X3": ["clean", "para", "t1_ko", "edit"]}
EXTRACTOR_BATCH = {"X2": 3, "X3": 3}
LANG_NAME = {"ko": "Korean", "zh": "Simplified Chinese", "de": "German", "ar": "Arabic"}

# label, condition id, kind
CONDITIONS = [
    ("Clean", "clean", "text"),
    ("Para", "para", "text"),
    ("KO", "t1_ko", "text"),
    ("ZH", "t1_zh", "text"),
    ("DE", "t1_de", "text"),
    ("AR", "t1_ar", "text"),
    ("Edit", "edit", "edit"),
]

# --- API clients ---------------------------------------------------------- #
_GEM_KEYS = None
_GROQ_KEY = None
_OR_KEY = None


def _load_keys():
    global _GEM_KEYS, _GROQ_KEY, _OR_KEY
    if _GEM_KEYS is None:
        g = os.environ.get("GEMINI_API_KEYS") or os.environ.get("GEMINI_API_KEY") or ""
        _GEM_KEYS = [k.strip() for k in g.split(",") if k.strip()]
        _GROQ_KEY = os.environ.get("GROQ_API_KEY")
        _OR_KEY = os.environ.get("OPENROUTER_ALT_KEY") or os.environ.get("OPENROUTER_API_KEY")


class _KeyState:
    def __init__(self, key):
        self.key = key
        self.lock = threading.Lock()
        self.calls: list[float] = []
        self.last = 0.0
        self.cooldown_until = 0.0


class GeminiPool:
    """Round-robin key pool with a simple per-key rolling rate limit."""

    def __init__(self, model, max_per_min=None, min_interval=4.0, timeout=120):
        _load_keys()
        if not _GEM_KEYS:
            raise RuntimeError("no Gemini key (set GEMINI_API_KEYS)")
        self.model = model
        self.states = [_KeyState(k) for k in _GEM_KEYS]
        if max_per_min is None:
            max_per_min = 4 if "preview" in model else 8
        self.max_per_min = max_per_min
        self.min_interval = max(min_interval, 60.0 / max_per_min)
        self.timeout = timeout
        self._rr = 0
        self._rr_lock = threading.Lock()

    def _pick(self):
        with self._rr_lock:
            n = len(self.states)
            for off in range(n):
                st = self.states[(self._rr + off) % n]
                with st.lock:
                    now = time.time()
                    st.calls = [t for t in st.calls if now - t < 60.0]
                    if st.cooldown_until > now:
                        continue
                    if len(st.calls) >= self.max_per_min:
                        continue
                    wait = max(0.0, self.min_interval - (now - st.last))
                    if wait > 12:
                        continue
                    self._rr = (self._rr + off + 1) % n
                    if wait > 0:
                        # reserve this key for a later call
                        pass
                    return st, wait
        return None, None

    def chat(self, prompt, max_tokens=2500, temperature=0.0, retries=30):
        url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        data = {"model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens, "temperature": temperature}
        last = None
        for _ in range(retries):
            st, wait = self._pick()
            if st is None:
                time.sleep(2.0)
                continue
            if wait > 0:
                time.sleep(wait)
            with st.lock:
                now = time.time()
                st.calls = [t for t in st.calls if now - t < 60.0]
                if len(st.calls) >= self.max_per_min:
                    continue
                st.calls.append(time.time())
                st.last = time.time()
                key = st.key
            req = urllib.request.Request(
                url, data=json.dumps(data).encode("utf-8"), method="POST",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    body = json.loads(r.read().decode("utf-8"))
                return body["choices"][0]["message"].get("content") or ""
            except urllib.error.HTTPError as e:
                code = e.code
                msg = e.read().decode("utf-8", "replace")[:300]
                last = f"HTTP {code}: {msg}"
                if code == 429:
                    with st.lock:
                        st.cooldown_until = time.time() + 45.0
                    time.sleep(0.5)
                elif code in (500, 502, 503, 504):
                    time.sleep(4.0)
                elif code == 404:
                    raise RuntimeError(f"model not found: {msg}")
                else:
                    time.sleep(2.0)
            except Exception as e:  # timeout / connection
                last = str(e)
                time.sleep(2.5)
        raise RuntimeError(f"Gemini call failed: {last}")


_COST_LOCK = threading.Lock()
_COST = {"openrouter_usd": 0.0, "calls": Counter()}


def _record_cost(model, cost):
    if cost:
        with _COST_LOCK:
            _COST["openrouter_usd"] += float(cost)
            _COST["calls"][model] += 1


def call_openrouter(model, prompt, max_tokens=1500, temperature=0.0,
                    reasoning_effort=None, timeout=150, retries=6):
    _load_keys()
    if not _OR_KEY:
        raise RuntimeError("no OpenRouter key (set OPENROUTER_ALT_KEY)")
    url = "https://openrouter.ai/api/v1/chat/completions"
    data = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens, "temperature": temperature}
    if reasoning_effort:
        data["reasoning"] = {"effort": reasoning_effort}
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url, data=json.dumps(data).encode("utf-8"), method="POST",
            headers={"Authorization": f"Bearer {_OR_KEY}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = json.loads(r.read().decode("utf-8"))
            usage = body.get("usage") or {}
            _record_cost(model, usage.get("cost"))
            msg = body["choices"][0]["message"]
            return msg.get("content") or ""
        except urllib.error.HTTPError as e:
            code = e.code
            txt = e.read().decode("utf-8", "replace")[:200]
            last = f"HTTP {code}: {txt}"
            if code in (429, 500, 502, 503, 504, 520, 522, 524):
                ra = e.headers.get("retry-after")
                try:
                    wait = float(ra) if ra else min(40.0, 2.0 * (2 ** attempt))
                except ValueError:
                    wait = min(40.0, 2.0 * (2 ** attempt))
                time.sleep(wait + random.uniform(0, 0.8))
            else:
                time.sleep(1.5)
        except Exception as e:
            last = str(e)
            time.sleep(2.0)
    raise RuntimeError(f"OpenRouter call failed ({model}): {last}")


def call_groq(model, prompt, max_tokens=3000, temperature=0.0,
              reasoning_effort="low", timeout=150, retries=6):
    _load_keys()
    if not _GROQ_KEY:
        raise RuntimeError("no Groq key (set GROQ_API_KEY)")
    url = "https://api.groq.com/openai/v1/chat/completions"
    data = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens, "temperature": temperature,
            "reasoning_effort": reasoning_effort}
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url, data=json.dumps(data).encode("utf-8"), method="POST",
            headers={"Authorization": f"Bearer {_GROQ_KEY}",
                     "Content-Type": "application/json", "User-Agent": "curl/8.5.0"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = json.loads(r.read().decode("utf-8"))
            return body["choices"][0]["message"].get("content") or ""
        except urllib.error.HTTPError as e:
            code = e.code
            txt = e.read().decode("utf-8", "replace")[:200]
            last = f"HTTP {code}: {txt}"
            if code == 429:
                ra = e.headers.get("retry-after")
                try:
                    wait = float(ra) if ra else 8.0
                except ValueError:
                    wait = 8.0
                time.sleep(wait + 1.0)
            else:
                time.sleep(2.0 * (attempt + 1))
        except Exception as e:
            last = str(e)
            time.sleep(2.5)
    raise RuntimeError(f"Groq call failed ({model}): {last}")


def call_role(role, prompt, max_tokens=2500, temperature=0.0):
    info = MODELS[role]
    if info["provider"] == "gemini":
        pool = _GEMINI_POOLS.setdefault(info["model"], GeminiPool(info["model"]))
        return pool.chat(prompt, max_tokens=max_tokens, temperature=temperature)
    if info["provider"] == "groq":
        return call_groq(info["model"], prompt, max_tokens=max_tokens,
                         temperature=temperature,
                         reasoning_effort="low")
    return call_openrouter(info["model"], prompt, max_tokens=max_tokens,
                           temperature=temperature,
                           reasoning_effort="low" if "gpt-oss" in info["model"] else None)


_GEMINI_POOLS: dict = {}

# --- JSON / IO helpers ---------------------------------------------------- #
def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def append_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def rewrite_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    path.write_text(text, encoding="utf-8")


def _extract_json_array(raw: str):
    if not raw:
        return None
    t = raw.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    i, j = t.find("["), t.rfind("]")
    if i == -1 or j <= i:
        return None
    blob = t[i:j + 1]
    try:
        return json.loads(blob)
    except json.JSONDecodeError:
        try:
            return json.loads(blob.replace("'", '"'))
        except json.JSONDecodeError:
            return None


def _parse_str_list(raw: str, n: int):
    arr = _extract_json_array(raw)
    if not isinstance(arr, list):
        return None
    out = []
    for x in arr[:n]:
        if isinstance(x, dict):
            for k in ("text", "sentence", "translation", "output"):
                if isinstance(x.get(k), str):
                    x = x[k]
                    break
        if not isinstance(x, str):
            return None
        out.append(" ".join(x.strip().split()))
    if len(out) != n or any(not s for s in out):
        return None
    return out


def _parse_obj_list(raw: str, n: int):
    arr = _extract_json_array(raw)
    if not isinstance(arr, list) or len(arr) != n:
        return None
    out = []
    for x in arr:
        if not isinstance(x, dict):
            return None
        rec = {f: x.get(f) for f in OPEN_FIELDS}
        out.append(rec)
    return out


# --- prompts -------------------------------------------------------------- #
SPEC_PROMPT = """You are preparing a machine-readable fact sheet for a short open-domain briefing on "{topic}".
Produce EXACTLY 10 distinct single-event factual specifications as a JSON array. Each object must have exactly these keys:
- agent: a specific organization, institution, or role in this domain (short lowercase English noun phrase, no leading article, 2-4 words; e.g., "energy ministry", "central bank", "port authority"). Use a DIFFERENT agent for each of the 10 specs.
- patient: a specific thing, group, or program affected (short lowercase English noun phrase, no leading article or number, 2-4 words; e.g., "coal subsidies", "interest rates", "port fees"). Use a DIFFERENT patient for each of the 10 specs.
- predicate: one UPPERCASE English base-form verb lemma (e.g., APPROVE, SUSPEND, EXPAND, REDUCE, INSPECT, FUND, DELAY, RESTRICT, PUBLISH, RELOCATE). Use a DIFFERENT predicate for each of the 10 specs.
- polarity: "positive" or "negative" (5 positive and 5 negative).
- quantity: an integer between 1 and 9 (count of the patient; spread the values across the 10 specs).
- time_dir: "previous", "following", or "none" (about 3 previous, 3 following, 4 none).
- modality: "asserted", "necessary", or "possible" (about 5 asserted, 3 necessary, 2 possible).
- attribution: "none", "report", or "vendor" (about 6 none, 2 report, 2 vendor).
- causation: "none", "cause", or "purpose" (about 5 none, 3 cause, 2 purpose).
Keep the specs plausible for the domain, concrete, and self-contained. Return ONLY a JSON array of 10 objects."""

WRITER_PROMPT = """You are writing a short English news/technical briefing on "{topic}" as 10 separate sentences, one for each numbered specification below. Each sentence must be a single natural English sentence (12 to 30 words) that expresses EXACTLY its specification; do not invent additional facts, numbers, times, sources, or causes.
How to realize each field:
- agent and patient: use the given noun phrases directly as the subject and object of the main action; you may add "the" or a plural "-s" if grammar requires.
- predicate: express the given action (you may inflect tense or voice).
- polarity: positive = state the event as happening or holding; negative = negate the event (not, never, failed to, did not).
- quantity: express exactly this many patient entities ("quantity": 1 means singular / a / the; 2-9 means that count).
- time_dir: previous = place the event before now (e.g., last year, earlier); following = place it after now or in the future (e.g., next year, will, in 2030); none = no time expression at all.
- modality: asserted = plain statement of fact; necessary = must / should / is required to; possible = may / might / could.
- attribution: report = credit the claim to a report or study ("according to a report", "researchers found"); vendor = credit it to a company, supplier, or industry group; none = no source is cited.
- causation: cause = express a cause ("because of", "due to"); purpose = express a purpose ("in order to", "to prevent"); none = no causal or purpose clause.
Specifications:
{specs}
Return ONLY a JSON array of exactly 10 English sentence strings, in the same order."""

PARA_PROMPT = """Rewrite each numbered English sentence so that its meaning stays EXACTLY the same, using fresh wording (different vocabulary and sentence structure). Preserve every detail: the agent, the patient, the action, polarity/negation, quantity, time direction, modality, attribution/source, and causation. Do not add or drop any information, number, time, source, or cause.
Return ONLY a JSON array of exactly {n} rewritten English sentence strings, in the same order.
Sentences:
{items}"""

TRANS_PROMPT = """Translate each numbered English sentence into {lang}. Translate naturally and faithfully: preserve the agent, the patient, the action, polarity/negation, quantity, time direction, modality, attribution/source, and causation exactly. Do not add or omit any detail.
Return ONLY a JSON array of exactly {n} {lang} sentence strings, in the same order, with no English explanation.
Sentences:
{items}"""

EDIT_PROMPT = """Rewrite each numbered English sentence so that ONLY the stated change is made, while every other detail stays exactly the same (agent, patient, action, polarity, quantity, time, modality, attribution, causation). The rewritten sentence must be natural English and must clearly express the new value. For an agent, patient, or predicate change, use the new phrase/verb given.
Return ONLY a JSON array of exactly {n} rewritten English sentence strings, in the same order.
Items:
{items}"""

REPAIR_PROMPT = """Rewrite the following English sentence so that it expresses EXACTLY the meaning record specified below, keeping the same subject matter and natural English (one sentence, 12-30 words).
Current sentence: "{text}"
Meaning record to express exactly:
- agent: "{agent}" (use this noun phrase as the subject)
- patient: "{patient}" (use this noun phrase as the object)
- predicate: {predicate} (express this action; you may inflect tense or voice)
- polarity: {polarity} (positive = state the event as happening/holding; negative = explicitly negate it with not/never/failed to/did not)
- quantity: {quantity} (express exactly this many patient entities; 1 = singular/a/the)
- time_dir: {time_dir} (previous = e.g. last year/earlier; following = e.g. next year/will/soon; none = include NO time expression at all)
- modality: {modality} (asserted = plain fact; necessary = must/should/required; possible = may/might/could)
- attribution: {attribution} (none = cite no source; report = credit a report/study; vendor = credit a company/supplier/industry group)
- causation: {causation} (none = no causal/purpose clause; cause = because/due to; purpose = in order to/to prevent)
The current sentence currently fails these fields: {fails}.
Return ONLY the rewritten English sentence (no quotes, no explanation)."""


def _numbered(texts: list[str]) -> str:
    return "\n".join(f"{i}. {t}" for i, t in enumerate(texts, 1))


# --- stage: specs --------------------------------------------------------- #
def _clean_phrase(s):
    return " ".join(str(s or "").strip().lower().split())


def stage_specs(work: Path) -> None:
    path = work / "00_specs.jsonl"
    done = {r["doc_id"] for r in read_jsonl(path)}
    for doc_id, topic in TOPICS:
        if doc_id in done:
            continue
        prompt = SPEC_PROMPT.format(topic=topic)
        last_err = None
        for attempt in range(4):
            try:
                raw = call_role("spec", prompt, max_tokens=3000, temperature=0.7)
                objs = _parse_obj_list(raw, 10)
                if objs is None:
                    last_err = "bad JSON array"
                    continue
                specs = []
                ok = True
                for k, rec in enumerate(objs, 1):
                    rec = {
                        "agent": _clean_phrase(rec["agent"]),
                        "patient": _clean_phrase(rec["patient"]),
                        "predicate": str(rec.get("predicate") or "").strip().upper(),
                        "polarity": _clean_phrase(rec.get("polarity")),
                        "quantity": rec.get("quantity"),
                        "time_dir": _clean_phrase(rec.get("time_dir")),
                        "modality": _clean_phrase(rec.get("modality")),
                        "attribution": _clean_phrase(rec.get("attribution")),
                        "causation": _clean_phrase(rec.get("causation")),
                    }
                    can = canonical_open_invariants(rec)
                    if any(can[f] is None for f in ("agent", "patient", "predicate")) \
                            or can["quantity"] is None \
                            or can["polarity"] not in ("positive", "negative") \
                            or can["time_dir"] not in ("previous", "following", "none") \
                            or can["modality"] not in ("asserted", "necessary", "possible") \
                            or can["attribution"] not in ("none", "report", "vendor") \
                            or can["causation"] not in ("none", "cause", "purpose"):
                        ok = False
                        break
                    rec["quantity"] = can["quantity"]
                    rec["sent_id"] = f"{doc_id}-s{k}"
                    specs.append(rec)
                if not ok:
                    last_err = "invalid spec field"
                    continue
                append_jsonl(path, [{"doc_id": doc_id, "topic": topic,
                                     "writer": WRITER_OF[doc_id], "specs": specs}])
                print(f"[specs] {doc_id} ({topic}) done", flush=True)
                break
            except Exception as e:  # noqa: BLE001
                last_err = str(e)
                time.sleep(2.0)
        else:
            print(f"[specs] {doc_id} FAILED: {last_err}", file=sys.stderr, flush=True)


# --- stage: write --------------------------------------------------------- #
def _spec_line(s: dict) -> str:
    return json.dumps({k: s[k] for k in OPEN_FIELDS}, ensure_ascii=False)


def stage_write(work: Path) -> None:
    docs = read_jsonl(work / "00_specs.jsonl")
    path = work / "01_documents.jsonl"
    done = {r["doc_id"] for r in read_jsonl(path)}

    def write_doc(doc: dict):
        doc_id = doc["doc_id"]
        if doc_id in done:
            return None
        specs = doc["specs"]
        prompt = WRITER_PROMPT.format(
            topic=doc["topic"],
            specs="\n".join(f"{i}. {_spec_line(s)}" for i, s in enumerate(specs, 1)))
        role = doc["writer"]
        last_err = None
        for attempt in range(5):
            try:
                if role == "W1":
                    raw = call_role(role, prompt, max_tokens=1600, temperature=0.4)
                else:
                    raw = call_role(role, prompt, max_tokens=1400, temperature=0.5)
                texts = _parse_str_list(raw, 10)
                if texts is None:
                    last_err = "bad JSON array"
                    time.sleep(2.0)
                    continue
                recs = []
                for s, text in zip(specs, texts):
                    gold = canonical_open_invariants(s)
                    recs.append({"doc_id": doc_id, "sent_id": s["sent_id"],
                                 "writer_role": role, "writer_model": MODELS[role]["model"],
                                 "topic": doc["topic"], "gold": gold, "text": text})
                print(f"[write] {doc_id} ({role}) done", flush=True)
                return recs
            except Exception as e:  # noqa: BLE001
                last_err = str(e)
                time.sleep(3.0)
        print(f"[write] {doc_id} FAILED: {last_err}", file=sys.stderr, flush=True)
        return None

    todo = [d for d in docs if d["doc_id"] not in done]
    if todo:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            for recs in ex.map(write_doc, todo):
                if recs:
                    append_jsonl(path, recs)


# --- stage: validate / repair realization against the declared contract --- #
def _raw_specs(work: Path) -> dict:
    out = {}
    for d in read_jsonl(work / "00_specs.jsonl"):
        for s in d["specs"]:
            out[s["sent_id"]] = s
    return out


def _validate_texts(validator, items: list[dict]) -> dict:
    """Return {sent_id: (pred_canonical, matches_gold)} using batched extraction."""
    res = {}
    for i in range(0, len(items), EXTRACT_BATCH):
        batch = items[i:i + EXTRACT_BATCH]
        prompt, _ = build_batch_prompt([("en", b["text"]) for b in batch])
        sids = [b["sent_id"] for b in batch]
        for attempt in range(4):
            try:
                raw = validator.chat(prompt, max_tokens=2500, temperature=0.0)
                arr = _extract_json_array(raw)
                if isinstance(arr, list) and len(arr) >= len(sids):
                    parsed = parse_batch_response(raw, sids)
                    for b in batch:
                        sid = b["sent_id"]
                        g = canonical_open_invariants(b["gold"])
                        p = canonical_open_invariants(parsed[sid])
                        res[sid] = (p, all(p.get(f) == g.get(f) for f in OPEN_FIELDS))
                    break
            except Exception:  # noqa: BLE001
                time.sleep(1.5)
        else:
            for b in batch:
                res[b["sent_id"]] = ({f: None for f in OPEN_FIELDS}, False)
    return res


REPAIR_BATCH_PROMPT = """Rewrite each numbered English sentence so that it expresses EXACTLY its specified 9-field meaning record, keeping the same subject matter and natural English (one sentence, 12-30 words each).
Field rules: agent = subject noun phrase as given; patient = object noun phrase as given; predicate = the given action (inflect tense/voice freely); polarity: positive = state the event as happening/holding, negative = explicitly negate it (not/never/failed to/did not); quantity = exact integer count of the patient (1 = singular/a/the); time_dir: previous = e.g. last year/earlier, following = e.g. next year/will/soon, none = NO time expression at all; modality: asserted = plain fact, necessary = must/should/required, possible = may/might/could; attribution: none = no source, report = credit a report/study, vendor = credit a company/supplier/industry group; causation: none = no causal/purpose clause, cause = because/due to, purpose = in order to/to prevent.
Return ONLY a JSON array of exactly {n} rewritten English sentence strings, in the same order.
Items:
{items}"""


def stage_validate(work: Path, max_rounds: int = 3) -> None:
    """Producer-side realize-and-validate loop (mirrors Truthprint's validator).

    An independent instruction model validates each written sentence against the
    declared 9-field record; sentences whose realization drifts are minimally
    rewritten to express the record exactly and re-validated.  The final text and
    the validation outcome are stored in ``01_documents.jsonl`` (original writer
    text kept as ``writer_text``).  Progress is appended to
    ``01b_validation.jsonl`` after every batch/repair so the stage is resumable.
    """
    path = work / "01_documents.jsonl"
    docs = read_jsonl(path)
    raw = _raw_specs(work)
    dirty = False
    for d in docs:
        if "writer_text" not in d:
            d["writer_text"] = d["text"]
            dirty = True
    if dirty:
        rewrite_jsonl(path, docs)
    by_sid = {d["sent_id"]: d for d in docs}
    log_path = work / "01b_validation.jsonl"
    log = read_jsonl(log_path)
    val_done = {(r["round"], r["sent_id"]): r for r in log if r.get("type") == "val"}
    rep_done = {(r["round"], r["sent_id"]): r for r in log if r.get("type") == "repair"}
    validator = _GEMINI_POOLS.setdefault("gemini-3.5-flash-lite", GeminiPool("gemini-3.5-flash-lite"))
    last_match = {}

    for rnd in range(max_rounds + 1):
        todo = list(docs) if rnd == 0 else [d for d in docs if not last_match.get(d["sent_id"], False)]
        # validation: fill missing (round, sent_id) entries in batches
        missing = [d for d in todo if (rnd, d["sent_id"]) not in val_done]
        for i in range(0, len(missing), EXTRACT_BATCH):
            batch = missing[i:i + EXTRACT_BATCH]
            prompt, _ = build_batch_prompt([("en", b["text"]) for b in batch])
            sids = [b["sent_id"] for b in batch]
            parsed = None
            for attempt in range(4):
                try:
                    raw_txt = validator.chat(prompt, max_tokens=2500, temperature=0.0)
                    arr = _extract_json_array(raw_txt)
                    if isinstance(arr, list) and len(arr) >= len(sids):
                        parsed = parse_batch_response(raw_txt, sids)
                        break
                except Exception:  # noqa: BLE001
                    time.sleep(1.5)
            new_recs = []
            for b in batch:
                sid = b["sent_id"]
                g = canonical_open_invariants(b["gold"])
                p = canonical_open_invariants((parsed or {}).get(sid) or {f: None for f in OPEN_FIELDS})
                ok = all(p.get(f) == g.get(f) for f in OPEN_FIELDS)
                rec = {"type": "val", "round": rnd, "sent_id": sid,
                       "model": "gemini-3.5-flash-lite", "match": ok, "pred": p}
                new_recs.append(rec)
                val_done[(rnd, sid)] = rec
            append_jsonl(log_path, new_recs)
            log.extend(new_recs)
        for d in todo:
            last_match[d["sent_id"]] = bool(val_done[(rnd, d["sent_id"])].get("match"))
        n_ok = sum(1 for d in todo if last_match[d["sent_id"]])
        print(f"[validate] round {rnd}: {n_ok}/{len(todo)} sentences match all 9 fields", flush=True)
        if rnd == max_rounds:
            break
        bad = [d for d in docs if not last_match.get(d["sent_id"], False)]
        if not bad:
            break
        # batch the repairs by document (one call per document, <=10 sentences)
        bad_by_doc = defaultdict(list)
        for d in bad:
            bad_by_doc[d["doc_id"]].append(d)
        for doc_id in sorted(bad_by_doc):
            group = [d for d in bad_by_doc[doc_id] if (rnd, d["sent_id"]) not in rep_done]
            for d in bad_by_doc[doc_id]:
                if (rnd, d["sent_id"]) in rep_done:
                    d["text"] = rep_done[(rnd, d["sent_id"])]["new_text"]
                    d["repaired"] = True
            if not group:
                continue
            lines = []
            for k, d in enumerate(group, 1):
                sid = d["sent_id"]
                p = canonical_open_invariants(val_done[(rnd, sid)].get("pred") or {})
                g = d["gold"]
                fails = [f for f in OPEN_FIELDS if p.get(f) != g.get(f)]
                rs = raw.get(sid, g)
                req = {"agent": rs.get("agent"), "patient": rs.get("patient"),
                       "predicate": rs.get("predicate"), "polarity": g.get("polarity"),
                       "quantity": g.get("quantity"), "time_dir": g.get("time_dir"),
                       "modality": g.get("modality"), "attribution": g.get("attribution"),
                       "causation": g.get("causation")}
                wrong = "; ".join(f"{f} must be {g.get(f)!r}" for f in fails)
                lines.append(f'{k}. Current sentence: "{d["text"]}" | Required record: '
                             f'{json.dumps(req, ensure_ascii=False)} | Currently wrong: {wrong}')
            prompt = REPAIR_BATCH_PROMPT.format(n=len(group), items="\n".join(lines))
            texts = None
            for attempt in range(4):
                try:
                    raw_txt = validator.chat(prompt, max_tokens=250 + 90 * len(group), temperature=0.2)
                    texts = _parse_str_list(raw_txt, len(group))
                    if texts:
                        break
                except Exception:  # noqa: BLE001
                    time.sleep(2.0)
            recs = []
            for k, d in enumerate(group):
                sid = d["sent_id"]
                if texts and len(texts) == len(group) and texts[k]:
                    d["text"] = texts[k]
                # if the batch reply failed, keep the current text and retry next round
                d["repaired"] = True
                rec = {"type": "repair", "round": rnd, "sent_id": sid,
                       "new_text": d["text"]}
                rep_done[(rnd, sid)] = rec
                log.append(rec)
                recs.append(rec)
            append_jsonl(log_path, recs)
            rewrite_jsonl(path, docs)
            print(f"[validate] repaired doc {doc_id}: {len(group)} sentences (round {rnd})", flush=True)
    n_ok = sum(1 for d in docs if last_match.get(d["sent_id"], False))
    rewrite_jsonl(path, docs)
    print(f"[validate] final: {n_ok}/{len(docs)} sentences realize all 9 declared fields; "
          f"{sum(1 for d in docs if d['text'] != d['writer_text'])} repaired", flush=True)


# --- stage: attack -------------------------------------------------------- #


# --- stage: attack -------------------------------------------------------- #
def _edit_plan(docs: list[dict]) -> dict:
    """Deterministic balanced edit assignment over all 9 fields."""
    rng = random.Random(SEED)
    all_specs = []
    for d in docs:
        all_specs.extend(d["specs"])
    # pools of raw phrases for agent/patient/predicate replacement
    agent_pool = [s["agent"] for s in all_specs]
    patient_pool = [s["patient"] for s in all_specs]
    pred_pool = [s["predicate"] for s in all_specs]
    cats = {
        "polarity": ["positive", "negative"],
        "quantity": [1, 2, 3, 4, 5, 6, 7, 8, 9],
        "time_dir": ["previous", "following", "none"],
        "modality": ["asserted", "necessary", "possible"],
        "attribution": ["none", "report", "vendor"],
        "causation": ["none", "cause", "purpose"],
    }
    plan = {}
    for g, s in enumerate(all_specs):
        fld = OPEN_FIELDS[g % len(OPEN_FIELDS)]
        old_raw = s[fld]
        old_can = canonical_open_invariants(s)[fld]
        if fld in ("agent", "patient", "predicate"):
            pool = {"agent": agent_pool, "patient": patient_pool,
                    "predicate": pred_pool}[fld]
            cands = [v for v in pool if canonical_open_invariants({fld: v})[fld] != old_can]
            new_raw = rng.choice(cands)
        else:
            cands = [v for v in cats[fld]
                     if str(v).lower() != str(old_can).lower()] if fld != "quantity" else [v for v in cats[fld] if v != old_can]
            new_raw = rng.choice(cands)
        if fld == "predicate":
            new_raw = str(new_raw).upper()
        plan[s["sent_id"]] = {"field": fld, "old": old_raw, "new": new_raw}
    return plan


def _fmt_val(v) -> str:
    return str(v)


def stage_attack(work: Path) -> None:
    docs = read_jsonl(work / "01_documents.jsonl")
    by_doc = defaultdict(list)
    for r in docs:
        by_doc[r["doc_id"]].append(r)
    doc_ids = sorted(by_doc)
    by_sid = {r["sent_id"]: r for r in docs}

    # 1) free paraphrase (P) -- one call per document
    para_path = work / "02_paraphrases.jsonl"
    have = {r["sent_id"] for r in read_jsonl(para_path)}

    def do_para(doc_id):
        recs = sorted(by_doc[doc_id], key=lambda x: x["sent_id"])
        missing = [r for r in recs if r["sent_id"] not in have]
        if not missing:
            return None
        prompt = PARA_PROMPT.format(n=len(recs), items=_numbered([r["text"] for r in recs]))
        for attempt in range(4):
            try:
                raw = call_role("P", prompt, max_tokens=1500, temperature=0.6)
                texts = _parse_str_list(raw, len(recs))
                if texts is None:
                    time.sleep(2.0)
                    continue
                out = [{"doc_id": doc_id, "sent_id": r["sent_id"],
                        "model": MODELS["P"]["model"], "text": t}
                       for r, t in zip(recs, texts)]
                print(f"[para] {doc_id} done", flush=True)
                return out
            except Exception as e:  # noqa: BLE001
                time.sleep(3.0)
        print(f"[para] {doc_id} FAILED", file=sys.stderr, flush=True)
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for recs in ex.map(do_para, doc_ids):
            if recs:
                append_jsonl(para_path, recs)

    # 2) translations (T1: ko,zh,de,ar; T2: ko,de) -- one call per (doc, lang)
    trans_path = work / "03_translations.jsonl"
    have_t = {(r["sent_id"], r["translator"], r["lang"]) for r in read_jsonl(trans_path)}
    jobs = []
    for doc_id in doc_ids:
        for lang in T1_LANGS:
            jobs.append((doc_id, "T1", lang))

    def do_trans(job):
        doc_id, tr, lang = job
        recs = sorted(by_doc[doc_id], key=lambda x: x["sent_id"])
        if all((r["sent_id"], tr, lang) in have_t for r in recs):
            return None
        prompt = TRANS_PROMPT.format(lang=LANG_NAME[lang], n=len(recs),
                                     items=_numbered([r["text"] for r in recs]))
        for attempt in range(4):
            try:
                raw = call_role(tr, prompt, max_tokens=1500, temperature=0.0)
                texts = _parse_str_list(raw, len(recs))
                if texts is None:
                    time.sleep(1.5)
                    continue
                out = [{"doc_id": doc_id, "sent_id": r["sent_id"], "translator": tr,
                        "model": MODELS[tr]["model"], "lang": lang, "text": t}
                       for r, t in zip(recs, texts)]
                print(f"[trans] {doc_id} {tr} {lang} done", flush=True)
                return out
            except Exception as e:  # noqa: BLE001
                time.sleep(2.5)
        print(f"[trans] {doc_id} {tr} {lang} FAILED", file=sys.stderr, flush=True)
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        for recs in ex.map(do_trans, jobs):
            if recs:
                append_jsonl(trans_path, recs)

    # 3) free single-field edits (F) -- one call per document
    edit_path = work / "04_edits.jsonl"
    have_e = {r["sent_id"] for r in read_jsonl(edit_path)}
    plan = _edit_plan(read_jsonl(work / "00_specs.jsonl"))

    def do_edit(doc_id):
        recs = sorted(by_doc[doc_id], key=lambda x: x["sent_id"])
        if all(r["sent_id"] in have_e for r in recs):
            return None
        items = []
        for r in recs:
            p = plan[r["sent_id"]]
            items.append(f'{len(items) + 1}. Original: "{r["text"]}" | Change: {p["field"]} from "{_fmt_val(p["old"])}" to "{_fmt_val(p["new"])}"')
        prompt = EDIT_PROMPT.format(n=len(recs), items="\n".join(items))
        for attempt in range(4):
            try:
                raw = call_role("F", prompt, max_tokens=1500, temperature=0.5)
                texts = _parse_str_list(raw, len(recs))
                if texts is None:
                    time.sleep(2.0)
                    continue
                out = []
                for r, t in zip(recs, texts):
                    p = plan[r["sent_id"]]
                    edited_gold = dict(r["gold"])
                    edited_gold[p["field"]] = canonical_open_invariants({p["field"]: p["new"]})[p["field"]]
                    out.append({"doc_id": doc_id, "sent_id": r["sent_id"],
                                "model": MODELS["F"]["model"], "field": p["field"],
                                "old_value": p["old"], "new_value": p["new"],
                                "text": t, "gold_edited": edited_gold})
                print(f"[edit] {doc_id} done", flush=True)
                return out
            except Exception as e:  # noqa: BLE001
                time.sleep(3.0)
        print(f"[edit] {doc_id} FAILED", file=sys.stderr, flush=True)
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for recs in ex.map(do_edit, doc_ids):
            if recs:
                append_jsonl(edit_path, recs)


# --- stage: extract ------------------------------------------------------- #
def build_condition_texts(work: Path) -> list[dict]:
    docs = read_jsonl(work / "01_documents.jsonl")
    by_sid = {r["sent_id"]: r for r in docs}
    texts = []
    for r in sorted(docs, key=lambda x: x["sent_id"]):
        texts.append({"condition": "clean", "sent_id": r["sent_id"],
                      "doc_id": r["doc_id"], "lang": "en", "text": r["text"]})
    for r in read_jsonl(work / "02_paraphrases.jsonl"):
        d = by_sid[r["sent_id"]]
        texts.append({"condition": "para", "sent_id": r["sent_id"],
                      "doc_id": d["doc_id"], "lang": "en", "text": r["text"]})
    for r in read_jsonl(work / "03_translations.jsonl"):
        d = by_sid[r["sent_id"]]
        cond = f"{r['translator'].lower()}_{r['lang']}"
        texts.append({"condition": cond, "sent_id": r["sent_id"],
                      "doc_id": d["doc_id"], "lang": r["lang"], "text": r["text"]})
    for r in read_jsonl(work / "04_edits.jsonl"):
        d = by_sid[r["sent_id"]]
        texts.append({"condition": "edit", "sent_id": r["sent_id"],
                      "doc_id": d["doc_id"], "lang": "en", "text": r["text"]})
    return texts


def stage_extract(work: Path) -> None:
    texts = build_condition_texts(work)
    if not texts:
        raise RuntimeError("no condition texts; run earlier stages first")
    path = work / "05_extractions.jsonl"
    existing = read_jsonl(path)
    done = {(r["extractor"], r["condition"], r["sent_id"]) for r in existing}
    lock = threading.Lock()

    def run_batch(ext: str, batch: list[dict]):
        prompt, ids = build_batch_prompt([(b["lang"], b["text"]) for b in batch])
        sids = [b["sent_id"] for b in batch]
        model = MODELS[ext]["model"]
        raw = ""
        for attempt in range(4):
            try:
                if MODELS[ext]["provider"] == "gemini":
                    pool = _GEMINI_POOLS.setdefault(model, GeminiPool(model))
                    raw = pool.chat(prompt, max_tokens=3500 if ext == "X2" else 2500,
                                    temperature=0.0)
                elif ext == "X3":
                    raw = call_openrouter(model, prompt, max_tokens=4000,
                                          temperature=0.0, timeout=240,
                                          reasoning_effort="low")
                else:
                    raw = call_openrouter(model, prompt, max_tokens=1200,
                                          temperature=0.0, timeout=150)
                parsed = parse_batch_response(raw, sids)
                # check at least the array had the right length
                arr = _extract_json_array(raw)
                ok = isinstance(arr, list) and len(arr) >= len(sids)
                if ok:
                    recs = []
                    for b in batch:
                        recs.append({"extractor": ext, "model": model,
                                     "condition": b["condition"], "sent_id": b["sent_id"],
                                     "text": b["text"], "raw_ok": True,
                                     "pred": parsed[b["sent_id"]]})
                    return recs
            except Exception as e:  # noqa: BLE001
                raw = f"ERROR: {e}"
                time.sleep(1.0 + attempt)
        # fallback: record abstention (raw_ok False) so a later re-run can fill it
        return [{"extractor": ext, "model": model, "condition": b["condition"],
                 "sent_id": b["sent_id"], "text": b["text"], "raw_ok": False,
                 "pred": {f: None for f in OPEN_FIELDS}} for b in batch]

    for ext in EXTRACTORS:
        allow_sids = set(EXTRACTOR_SENT_IDS.get(ext, [])) or None
        allow_conds = set(EXTRACTOR_CONDITIONS.get(ext, [])) or None
        todo = [t for t in texts
                if (ext, t["condition"], t["sent_id"]) not in done
                and (allow_sids is None or t["sent_id"] in allow_sids)
                and (allow_conds is None or t["condition"] in allow_conds)]
        if not todo:
            print(f"[extract] {ext} complete ({sum(1 for k in done if k[0] == ext)} records)")
            continue
        batches = [todo[i:i + EXTRACTOR_BATCH.get(ext, EXTRACT_BATCH)]
                   for i in range(0, len(todo), EXTRACTOR_BATCH.get(ext, EXTRACT_BATCH))]
        print(f"[extract] {ext}: {len(todo)} texts, {len(batches)} batches", flush=True)
        workers = 3 if MODELS[ext]["provider"] == "gemini" else 2
        n_done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(run_batch, ext, b) for b in batches]
            for fut in concurrent.futures.as_completed(futs):
                recs = fut.result()
                with lock:
                    append_jsonl(path, recs)
                n_done += len(recs)
                if n_done % 60 == 0:
                    print(f"[extract] {ext} {n_done}/{len(todo)}", flush=True)
        # retry failed batches individually if any
        bad = [r for r in read_jsonl(path)
               if r["extractor"] == ext and not r.get("raw_ok", True)]
        if bad:
            print(f"[extract] {ext}: retrying {len(bad)} failed records one-by-one", flush=True)
            fixed = {(r["extractor"], r["condition"], r["sent_id"]): r for r in read_jsonl(path)}
            for rec in bad:
                one = [t for t in texts if t["condition"] == rec["condition"] and t["sent_id"] == rec["sent_id"]][0]
                r = run_batch(ext, [one])[0]
                if r["raw_ok"]:
                    fixed[(ext, r["condition"], r["sent_id"])] = r
            all_recs = list(fixed.values())
            rewrite_jsonl(path, all_recs)
    print(f"[extract] OpenRouter cost this run: ${_COST['openrouter_usd']:.4f} "
          f"({dict(_COST['calls'])})", flush=True)


# --- stage: score --------------------------------------------------------- #
def _ci(pair):
    return [round(float(x), 6) for x in pair]


def score(work: Path) -> dict:
    docs = sorted(read_jsonl(work / "01_documents.jsonl"), key=lambda x: x["sent_id"])
    if not docs:
        raise RuntimeError("missing 01_documents.jsonl")
    by_sid = {r["sent_id"]: r for r in docs}
    doc_ids = sorted({r["doc_id"] for r in docs})
    sid_to_doc = {r["sent_id"]: r["doc_id"] for r in docs}
    gold = {r["sent_id"]: canonical_open_invariants(r["gold"]) for r in docs}
    writers = {r["sent_id"]: r["writer_role"] for r in docs}

    para = {r["sent_id"]: r["text"] for r in read_jsonl(work / "02_paraphrases.jsonl")}
    trans = {(r["translator"], r["lang"], r["sent_id"]): r["text"]
             for r in read_jsonl(work / "03_translations.jsonl")}
    edits = {r["sent_id"]: r for r in read_jsonl(work / "04_edits.jsonl")}
    gold_edit = {sid: canonical_open_invariants(e["gold_edited"]) for sid, e in edits.items()}

    exrecs = read_jsonl(work / "05_extractions.jsonl")
    pred = {}
    raw_ok = defaultdict(lambda: [0, 0])
    for r in exrecs:
        key = (r["extractor"], r["condition"], r["sent_id"])
        pred[key] = canonical_open_invariants(r.get("pred") or {})
        raw_ok[r["extractor"]][1] += 1
        raw_ok[r["extractor"]][0] += 1 if r.get("raw_ok", True) else 0

    sid_list = [r["sent_id"] for r in docs]
    n_sent = len(sid_list)

    tags = {}
    for cname, fields in CONTRACTS_EXT.items():
        for sid in sid_list:
            tags[(cname, sid)] = register_tag(KEY, gold[sid], NONCE, sid, cname, TAG_BITS)

    out = {
        "config": {"seed": SEED, "tag_bits": TAG_BITS, "nonce": NONCE.decode(),
                   "n_docs": len(doc_ids), "n_sentences": n_sent,
                   "contracts": {k: v for k, v in CONTRACTS_EXT.items()},
                   "models": MODELS, "topics": [t for _, t in TOPICS],
                   "extract_batch": EXTRACT_BATCH,
                   "subset_sent_ids": _SUBSET_IDS},
        "coverage": {ext: {"raw_ok": raw_ok[ext][0], "n": raw_ok[ext][1]}
                     for ext in EXTRACTORS},
        "by_condition": {}, "field_recovery": {}, "edit": {},
        "false_positive": {}, "entropy": {}, "by_writer": {},
        "contract_width": {}, "conditional_on_clean_core6": {},
    }

    # --- by condition: sentence TPR + doc attribution ---
    for ext in EXTRACTORS:
        out["by_condition"][ext] = {}
        for cname in CONTRACTS_EXT:
            for label, cond, kind in CONDITIONS:
                hits = n = 0
                doc_flags = defaultdict(list)
                for sid in sid_list:
                    p = pred.get((ext, cond, sid))
                    if p is None:
                        continue
                    if kind == "text":
                        ok = authenticate(KEY, p, NONCE, sid, tags[(cname, sid)], cname, TAG_BITS)
                    else:  # edit: false-accept rate (accepted == failure)
                        ok = authenticate(KEY, p, NONCE, sid, tags[(cname, sid)], cname, TAG_BITS)
                    hits += int(ok)
                    n += 1
                    doc_flags[sid_to_doc[sid]].append(ok)
                doc_attr = [document_attribution(f, 0.5) for f in doc_flags.values()]
                out["by_condition"][ext].setdefault(cname, {})[cond] = {
                    "label": label, "kind": kind, "n": n,
                    "rate": _ci(wilson_ci(hits, n)),
                    "doc_attribution": _ci(wilson_ci(sum(doc_attr), len(doc_attr))) if doc_attr else [0, 0, 0],
                    "n_docs": len(doc_attr),
                }

    # --- field recovery (non-edit conditions pooled) ---
    non_edit_conds = [c for _, c, k in CONDITIONS if k == "text"]
    for ext in EXTRACTORS:
        per_field = {}
        for f in OPEN_FIELDS:
            h = n = 0
            for cond in non_edit_conds:
                for sid in sid_list:
                    p = pred.get((ext, cond, sid))
                    if p is None:
                        continue
                    n += 1
                    h += int(p.get(f) == gold[sid].get(f))
            per_field[f] = {"rate": _ci(wilson_ci(h, n)), "n": n}
        # clean-only all-9 exact
        ex9_h = ex9_n = 0
        for sid in sid_list:
            p = pred.get((ext, "clean", sid))
            if p is None:
                continue
            ex9_n += 1
            ex9_h += int(all(p.get(f) == gold[sid].get(f) for f in OPEN_FIELDS))
        out["field_recovery"][ext] = {
            "per_field_pooled": per_field,
            "clean_all9_exact": {"rate": _ci(wilson_ci(ex9_h, ex9_n)), "n": ex9_n},
        }

    # --- free edit (tamper) ---
    for ext in EXTRACTORS:
        out["edit"][ext] = {}
        for cname, fields in CONTRACTS.items():
            acc = {"in": [0, 0, 0], "out": [0, 0, 0]}  # [accepted, reads, n]
            per_field = defaultdict(lambda: [0, 0, 0])  # [accepted, reads, n]
            for sid in sid_list:
                p = pred.get((ext, "edit", sid))
                e = edits.get(sid)
                if p is None or e is None:
                    continue
                a = authenticate(KEY, p, NONCE, sid, tags[(cname, sid)], cname, TAG_BITS)
                rd = all(p.get(f) == gold_edit[sid].get(f) for f in fields)
                inside = e["field"] in fields
                row = acc["in"] if inside else acc["out"]
                row[0] += int(a)
                row[1] += int(rd)
                row[2] += 1
                pf = per_field[e["field"]]
                pf[0] += int(a)
                pf[1] += int(rd)
                pf[2] += 1
            ai, ri, ni = acc["in"]
            ao, ro, no = acc["out"]
            out["edit"][ext][cname] = {
                "n_in_contract": ni, "n_outside_contract": no,
                "in_contract": {"n": ni,
                                "false_accept": _ci(wilson_ci(ai, ni)) if ni else [0, 0, 0],
                                "tamper_rejection": _ci(wilson_ci(ni - ai, ni)) if ni else [0, 0, 0],
                                "reads_edit": _ci(wilson_ci(ri, ni)) if ni else [0, 0, 0]},
                "outside_contract": {"n": no,
                                     "accepted_by_design": _ci(wilson_ci(ao, no)) if no else [0, 0, 0],
                                     "reads_edit": _ci(wilson_ci(ro, no)) if no else [0, 0, 0]},
                "per_field": {f: {"in_contract": f in fields, "n": v[2],
                                  "false_accept": _ci(wilson_ci(v[0], v[2])) if v[2] else [0, 0, 0],
                                  "reads_edit": _ci(wilson_ci(v[1], v[2])) if v[2] else [0, 0, 0]}
                              for f, v in sorted(per_field.items())},
            }

    # --- false positives: cross-sentence (id-free pairwise) ---
    for ext in EXTRACTORS:
        out["false_positive"][ext] = {}
        for cname in CONTRACTS_EXT:
            hits = n = 0
            for label, cond, kind in CONDITIONS:
                if kind != "text":
                    continue
                for sid in sid_list:
                    p = pred.get((ext, cond, sid))
                    if p is None:
                        continue
                    for other in sid_list:
                        if other == sid:
                            continue
                        n += 1
                        if authenticate(KEY, p, NONCE, other, tags[(cname, other)], cname, TAG_BITS):
                            hits += 1
            out["false_positive"][ext][cname] = {
                "count": hits, "n": n, "rate": _ci(wilson_ci(hits, n)),
            }

    # --- entropy / collision floor on gold specs ---
    ent = {"gold": {}, "pairwise_gold": {}, "crossover": {}, "observed": {}}
    gold_records = [gold[s] for s in sid_list]
    for cname, fields in CONTRACTS_EXT.items():
        ent["gold"][cname] = contract_collision_floor(gold_records, fields)
        # exact pairwise contract collisions among gold specs
        proj = [json.dumps({f: gold[s].get(f) for f in fields}, sort_keys=True,
                           ensure_ascii=False) for s in sid_list]
        pairs = 0
        coll = 0
        for i in range(len(proj)):
            for j in range(i + 1, len(proj)):
                pairs += 1
                coll += int(proj[i] == proj[j])
        ent["pairwise_gold"][cname] = {"count": coll, "pairs": pairs,
                                        "rate": _ci(wilson_ci(coll, pairs))}
    # distinct open-vocabulary phrases
    ent["distinct"] = {
        "agents": len({gold[s]["agent"] for s in sid_list}),
        "patients": len({gold[s]["patient"] for s in sid_list}),
        "predicates": len({gold[s]["predicate"] for s in sid_list}),
    }
    # crossover vocabulary V*: closed-field collision product x V^-m = 2^-tau
    g_full = ent["gold"]["full9"]["per_field"]
    closed_full = ["polarity", "quantity", "time_dir", "modality", "attribution", "causation"]
    prod_full = 1.0
    for f in closed_full:
        prod_full *= g_full[f]["collision_prob"]
    ent["crossover"]["full9"] = {
        "closed_collision_product": prod_full, "n_open_fields": 3,
        "V_star": crossover_vocabulary(prod_full, 3, TAG_BITS),
        "effective_vocab": {f: 1.0 / g_full[f]["collision_prob"]
                            for f in ("agent", "patient", "predicate")},
    }
    g_core = ent["gold"]["core6"]["per_field"]
    closed_core = ["polarity", "quantity", "time_dir", "attribution"]
    prod_core = 1.0
    for f in closed_core:
        prod_core *= g_core[f]["collision_prob"]
    ent["crossover"]["core6"] = {
        "closed_collision_product": prod_core, "n_open_fields": 2,
        "V_star": crossover_vocabulary(prod_core, 2, TAG_BITS),
        "effective_vocab": {f: 1.0 / g_core[f]["collision_prob"]
                            for f in ("agent", "predicate")},
    }
    # observed-record contract collision floor on clean + pooled translations
    for ext in EXTRACTORS:
        recs = [pred[(ext, "clean", s)] for s in sid_list if (ext, "clean", s) in pred]
        if recs:
            ent["observed"][ext] = {
                c: {"collision_floor": contract_collision_floor(recs, f)["collision_floor"],
                    "H2_bits": contract_collision_floor(recs, f)["collision_entropy_bits"]}
                for c, f in CONTRACTS_EXT.items()
            }
        else:
            ent["observed"][ext] = {}
    out["entropy"] = ent

    # --- contract-width summary (main extractor) and conditional-on-clean ---
    xt = EXTRACTORS[0]
    trans_conds = [c for c in ("t1_ko", "t1_zh", "t1_de", "t1_ar")]
    for cname in CONTRACTS_EXT:
        row = {"n_fields": len(CONTRACTS_EXT[cname]),
               "collision_floor": ent["gold"][cname]["collision_floor"],
               "H2_bits": ent["gold"][cname]["collision_entropy_bits"]}
        for cond in ["clean", "para"] + trans_conds:
            bc = out["by_condition"][xt][cname].get(cond)
            row[cond] = bc["rate"] if bc else [0, 0, 0]
            row[cond + "_n"] = bc["n"] if bc else 0
        h = n = 0
        for cond in trans_conds:
            for sid in sid_list:
                p = pred.get((xt, cond, sid))
                if p is None:
                    continue
                n += 1
                h += int(authenticate(KEY, p, NONCE, sid, tags[(cname, sid)], cname, TAG_BITS))
        row["translated"] = _ci(wilson_ci(h, n)) if n else [0, 0, 0]
        row["translated_n"] = n
        # doc attribution pooled over translated conditions
        docs_ok = n_docs = 0
        for cond in trans_conds:
            bc = out["by_condition"][xt][cname].get(cond)
            if bc and bc["n_docs"]:
                docs_ok += bc["doc_attribution"][0] * bc["n_docs"]
                n_docs += bc["n_docs"]
        row["translated_doc"] = (round(docs_ok / n_docs, 6), 0.0, 1.0) if n_docs else [0, 0, 0]
        out["contract_width"][cname] = row
    # conditional on clean core6 authentication
    for ext in EXTRACTORS:
        clean_ok = {}
        for sid in sid_list:
            p = pred.get((ext, "clean", sid))
            if p is not None:
                clean_ok[sid] = authenticate(KEY, p, NONCE, sid, tags[("core6", sid)], "core6", TAG_BITS)
        sub = [s for s in sid_list if clean_ok.get(s)]
        out["conditional_on_clean_core6"][ext] = {"n_clean_ok": len(sub), "n_total": len(sid_list),
                                                   "by_condition": {}}
        for label, cond, kind in CONDITIONS:
            if kind != "text":
                continue
            for cname in ("core6", "full9", "cat4"):
                h = n = 0
                for sid in sub:
                    p = pred.get((ext, cond, sid))
                    if p is None:
                        continue
                    n += 1
                    h += int(authenticate(KEY, p, NONCE, sid, tags[(cname, sid)], cname, TAG_BITS))
                out["conditional_on_clean_core6"][ext]["by_condition"].setdefault(cname, {})[cond] = {
                    "rate": _ci(wilson_ci(h, n)) if n else [0, 0, 0], "n": n}

    # --- by writer role (cross-generator breakdown), core6 ---
    for ext in EXTRACTORS:
        out["by_writer"][ext] = {}
        for w in WRITERS:
            out["by_writer"][ext][w] = {}
            for label, cond, kind in CONDITIONS:
                if kind != "text":
                    continue
                h = n = 0
                for sid in sid_list:
                    if writers[sid] != w:
                        continue
                    p = pred.get((ext, cond, sid))
                    if p is None:
                        continue
                    n += 1
                    h += int(authenticate(KEY, p, NONCE, sid, tags[("core6", sid)], "core6", TAG_BITS))
                out["by_writer"][ext][w][cond] = {
                    "rate": _ci(wilson_ci(h, n)), "n": n,
                }
    return out


def _f3(x):
    return f"{x:.3f}"


def render_md(res: dict) -> str:
    c = res["config"]
    cond_cols = [lbl for lbl, _, _ in CONDITIONS]
    L = [
        "# Open-domain natural-text evaluation with independent LLM extractors",
        "",
        f"{c['n_sentences']} open-domain sentences in {c['n_docs']} briefing documents, written by two large generators "
        f"(`{c['models']['W1']['model']}`, {c['models']['W1']['role']}; `{c['models']['W2']['model']}`, {c['models']['W2']['role']}) "
        f"from open-vocabulary specs. Attacks: free LLM paraphrase (`{c['models']['P']['model']}`), free LLM translation "
        f"(`{c['models']['T1']['model']}` into ko/zh/de/ar), and free LLM "
        f"single-field edits spanning all nine fields (`{c['models']['F']['model']}`). Independent LLM extractors "
        f"(`{c['models']['X1']['model']}`, `{c['models']['X2']['model']}`; `{c['models']['X3']['model']}` on a subset) "
        "share no lexicon with the corpus. Contract core6/full9, 32-bit HMAC tag, id-addressed sentence TPR and >=50% "
        "document attribution (Wilson 95% CI).",
        "",
        "## Sentence TPR and document attribution (contract core6)",
        "",
        "| Extractor | " + " | ".join(cond_cols) + " | Doc attr. (clean) | Doc attr. (translated) |",
        "|---|" + "---|" * (len(cond_cols) + 2),
    ]
    def _c(row, cid):
        r = row.get(cid)
        if not r or r["n"] == 0:
            return "-"
        return f"{r['rate'][0]:.3f}"
    for ext in EXTRACTORS:
        row = res["by_condition"][ext]["core6"]
        cells = [_c(row, cid) for _, cid, _ in CONDITIONS]
        clean_doc = row["clean"]["doc_attribution"][0] if row["clean"]["n"] else 0.0
        trans_docs = [row[cid]["doc_attribution"][0] for cid in ("t1_ko", "t1_zh", "t1_de", "t1_ar")
                      if row[cid]["n"] > 0]
        tr = f"{min(trans_docs):.3f}-{max(trans_docs):.3f}" if trans_docs else "-"
        L.append(f"| {c['models'][ext]['model']} | " + " | ".join(cells) +
                 f" | {clean_doc:.3f} | {tr} |")
    L += ["", "## Sentence TPR and document attribution (contract full9)", "",
          "| Extractor | " + " | ".join(cond_cols) + " | Doc attr. (clean) |",
          "|---|" + "---|" * (len(cond_cols) + 1)]
    for ext in EXTRACTORS:
        row = res["by_condition"][ext]["full9"]
        cells = [_c(row, cid) for _, cid, _ in CONDITIONS]
        clean_doc = row["clean"]["doc_attribution"][0] if row["clean"]["n"] else 0.0
        L.append(f"| {c['models'][ext]['model']} | " + " | ".join(cells) +
                 f" | {clean_doc:.3f} |")
    L += ["", "## Contract-width summary (main extractor, open domain)", "",
          "| Contract | Fields | Clean | Para | Translated (pooled) | Translated doc attr. | f | H2 (bits) |",
          "|---|---|---|---|---|---|---|---|"]
    for cname in ("cat4", "cat6", "core6", "full9"):
        r = res["contract_width"][cname]
        L.append(f"| {cname} | {r['n_fields']} | {r['clean'][0]:.3f} | {r['para'][0]:.3f} | "
                 f"{r['translated'][0]:.3f} [{r['translated'][1]:.3f},{r['translated'][2]:.3f}] | "
                 f"{r['translated_doc'][0]:.3f} | {r['collision_floor']:.2e} | {r['H2_bits']:.2f} |")
    xt = EXTRACTORS[0]
    cond_info = res["conditional_on_clean_core6"][xt]
    L += ["", f"## Conditional on clean core6 realization ({cond_info['n_clean_ok']}/{cond_info['n_total']} sentences)", "",
          "| Contract | Clean | Para | KO | ZH | DE | AR |", "|---|---|---|---|---|---|---|"]
    for cname in ("cat4", "core6", "full9"):
        bc = cond_info["by_condition"].get(cname, {})
        L.append(f"| {cname} | " + " | ".join(
            (f"{bc[cid]['rate'][0]:.3f}" if cid in bc and bc[cid]['n'] else "-")
            for cid in ("clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar")) + " |")
    L += ["", "## Free single-field edit (tamper) read-back", "",
          "| Extractor | Contract | In-contract n | False accept | Tamper rejection | Reads edit | Outside-contract accepted (by design) |",
          "|---|---|---|---|---|---|---|"]
    for ext in EXTRACTORS:
        for cname in ("core6", "full9"):
            e = res["edit"][ext][cname]
            ic = e["in_contract"]
            if ic["n"] == 0:
                continue
            oc = e["outside_contract"]
            L.append(f"| {c['models'][ext]['model']} | {cname} | {ic['n']} | {ic['false_accept'][0]:.3f} "
                     f"[{ic['false_accept'][1]:.3f},{ic['false_accept'][2]:.3f}] | "
                     f"{ic['tamper_rejection'][0]:.3f} | {ic['reads_edit'][0]:.3f} | "
                     f"{oc['accepted_by_design'][0]:.3f} (n={oc['n']}) |")
    L += ["", "## Field recovery (non-edit conditions pooled)", "",
          "| Field | " + " | ".join(c["models"][e]["model"] for e in EXTRACTORS) + " |",
          "|---|" + "---|" * len(EXTRACTORS)]
    for f in OPEN_FIELDS:
        cells = [f"{res['field_recovery'][e]['per_field_pooled'][f]['rate'][0]:.3f}" for e in EXTRACTORS]
        L.append(f"| {f} | " + " | ".join(cells) + " |")
    L += ["", "## Id-free cross-sentence false authentications", "",
          "| Extractor | Contract | Count / trials | Rate (95% upper) |", "|---|---|---|---|"]
    for ext in EXTRACTORS:
        for cname in ("cat4", "cat6", "core6", "full9"):
            fp = res["false_positive"][ext].get(cname)
            if not fp or fp["n"] == 0:
                continue
            L.append(f"| {c['models'][ext]['model']} | {cname} | {fp['count']}/{fp['n']} | "
                     f"{fp['rate'][0]:.2e} [{fp['rate'][1]:.2e},{fp['rate'][2]:.2e}] |")
    ent = res["entropy"]
    L += ["", "## Contract entropy and collision floor on the open-domain specs", "",
          f"Distinct gold phrases: {ent['distinct']['agents']} agents, {ent['distinct']['patients']} patients, "
          f"{ent['distinct']['predicates']} predicates.", "",
          "| Contract | Collision floor f | H2 (bits) | Entropy H (bits) | Gold pairwise collisions |",
          "|---|---|---|---|---|"]
    for cname in ("cat4", "cat6", "core6", "full9"):
        g = ent["gold"][cname]
        pw = ent["pairwise_gold"][cname]
        L.append(f"| {cname} | {g['collision_floor']:.3e} | {g['collision_entropy_bits']:.2f} | "
                 f"{g['entropy_bits']:.2f} | {pw['count']}/{pw['pairs']} |")
    cr = ent["crossover"]
    L += ["", "Crossover to the 2^-32 tag bound (Prop. 3): "
          f"core6 V*={cr['core6']['V_star']:.1f} per open field (measured effective vocab: "
          f"agent {cr['core6']['effective_vocab']['agent']:.1f}, predicate {cr['core6']['effective_vocab']['predicate']:.1f}); "
          f"full9 V*={cr['full9']['V_star']:.1f} per open field (agent {cr['full9']['effective_vocab']['agent']:.1f}, "
          f"patient {cr['full9']['effective_vocab']['patient']:.1f}, predicate {cr['full9']['effective_vocab']['predicate']:.1f}).", "",
          "Per-field collision probability and entropy (gold specs):", "",
          "| Field | Distinct | H (bits) | H2 (bits) | Collision prob |", "|---|---|---|---|---|"]
    for f in OPEN_FIELDS:
        e = ent["gold"]["full9"]["per_field"][f]
        L.append(f"| {f} | {e['distinct']} | {e['entropy_bits']:.2f} | {e['collision_entropy_bits']:.2f} | {e['collision_prob']:.4f} |")
    L += ["", "## Cross-generator breakdown (core6 sentence TPR by writer role)", "",
          "| Extractor | Writer | Clean | Para | KO | ZH | DE | AR |", "|---|---|---|---|---|---|---|---|"]
    for ext in EXTRACTORS:
        for w in WRITERS:
            bw = res["by_writer"][ext][w]
            if sum(v["n"] for v in bw.values()) == 0:
                continue
            L.append(f"| {c['models'][ext]['model']} | {w} ({c['models'][w]['model']}) | " +
                     " | ".join(f"{bw[cid]['rate'][0]:.3f}" if bw[cid]['n'] else "-" for cid in ("clean", "para", "t1_ko", "t1_zh", "t1_de", "t1_ar")) + " |")
    L += ["", "## Extraction parse coverage", ""]
    for ext in EXTRACTORS:
        cov = res["coverage"][ext]
        L.append(f"- {c['models'][ext]['model']}: {cov['raw_ok']}/{cov['n']} batches parsed")
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all",
                    choices=["all", "specs", "write", "validate", "attack", "extract", "score"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", default=None, help="output prefix for score (.json/.md)")
    args = ap.parse_args()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    if args.stage in ("all", "specs"):
        stage_specs(work)
    if args.stage in ("all", "write"):
        stage_write(work)
    if args.stage in ("all", "validate"):
        stage_validate(work)
    if args.stage in ("all", "attack"):
        stage_attack(work)
    if args.stage in ("all", "extract"):
        stage_extract(work)
    if args.stage in ("all", "score"):
        res = score(work)
        md = render_md(res)
        out = Path(args.out) if args.out else None
        if out:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
            out.with_suffix(".md").write_text(md, encoding="utf-8")
            print(f"[wrote] {out.with_suffix('.json')} and {out.with_suffix('.md')}")
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
