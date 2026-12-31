#!/usr/bin/env python3
"""Run the local open-weight Qwen3-0.6B neural frontend on the closed-domain NLLB corpus.

Model: unsloth/Qwen3-0.6B-GGUF, Qwen3-0.6B-Q4_K_M.gguf
       (HF repository commit 50968a4468ef4233ed78cd7c3de230dd1d61a56b;
        file SHA-256 ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a)
Runner: llama.cpp b13869 llama-server (CPU, 4 threads, -c 768, greedy, n_predict 90)
Prompt: truthprint.neural_parser.build_prompt (frozen) wrapped in the Qwen3 chat
        template with the /no_think suffix.
Output: one JSONL record per sentence (gold, raw reply, parsed prediction, seconds).

Usage (from this directory):
    python3 run_local_qwen3_0.6b.py --mode sample --limit 1200     # seeded random 1,200 (seed 20270101)
    python3 run_local_qwen3_0.6b.py --mode docs   --docs D0001-D0012
The script resumes from the output JSONL; it restarts llama-server every 25
requests to bound the server's memory growth on a 4 GB machine.
"""
import argparse
import json
import os
import random
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "code"))
from truthprint.neural_parser import build_prompt, parse_response  # noqa: E402

RES = REPO / "paper/results/realmt_b2"
LANG = {"ko": "ko", "hi": "hi", "zh": "zh", "ar": "ar", "de": "de", "rt": "en"}
FIELDS = ["agent", "patient", "predicate", "polarity", "quantity", "time_dir",
          "modality", "attribution", "causation"]


def items():
    src = {}
    for line in open(RES / "01_source_items.jsonl", encoding="utf-8"):
        rec = json.loads(line)
        for fact in rec["facts"]:
            src[fact["sent_id"]] = fact
    out = []
    for line in open(RES / "02_transformations.jsonl", encoding="utf-8"):
        rec = json.loads(line)
        cond = rec["transform_id"].split("-")[-1]
        gold = {k: src[rec["sent_id"]][k] for k in FIELDS}
        out.append({"transform_id": rec["transform_id"], "doc_id": rec["doc_id"],
                    "sent_id": rec["sent_id"], "condition": cond, "lang": LANG[cond],
                    "text": rec["output_text"], "gold": gold})
    random.Random(20270101).shuffle(out)
    return out


def post(port, obj, timeout=30):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/completion",
                                 data=json.dumps(obj).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llama-server", default="/workspace/scratch/llama/llama-b13869/llama-server")
    ap.add_argument("--model", default="/workspace/scratch/llama/qwen3-06b-q4km.gguf")
    ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--out", default=str(HERE / "extractions_run.jsonl"))
    ap.add_argument("--mode", choices=["sample", "docs"], default="sample")
    ap.add_argument("--limit", type=int, default=1200)
    ap.add_argument("--docs", default="D0001-D0012")
    ap.add_argument("--budget", type=float, default=250.0)
    a = ap.parse_args()
    start = time.time()
    allit = items()
    if a.mode == "sample":
        allit = allit[:a.limit]
    else:
        lo, hi = a.docs.split("-")
        lo_i, hi_i = int(lo[1:]), int(hi[1:])
        keep = {f"D{i:04d}" for i in range(lo_i, hi_i + 1)}
        allit = [x for x in allit if x["doc_id"] in keep]
    done = set()
    outp = Path(a.out)
    if outp.exists():
        for line in open(outp, encoding="utf-8"):
            if line.strip():
                done.add(json.loads(line)["transform_id"])
    todo = [x for x in allit if x["transform_id"] not in done]
    print(f"total={len(allit)} done={len(done)} todo={len(todo)}", flush=True)
    if not todo:
        return
    env = dict(os.environ)
    env.setdefault("LD_LIBRARY_PATH",
                   "/workspace/scratch/llama/llama-b13869:/workspace/scratch/tp_venv/lib/python3.12/site-packages/torch/lib")

    def start_server():
        srv = subprocess.Popen([a.llama_server, "-m", a.model, "-c", "768", "-t", "4",
                                "--host", "127.0.0.1", "--port", str(a.port), "--no-warmup", "-np", "1"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        for _ in range(120):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{a.port}/health", timeout=1).read()
                return srv
            except Exception:
                time.sleep(0.25)
        srv.kill()
        return None

    srv = start_server()
    if srv is None:
        raise SystemExit("server did not start")
    try:
        n = since = 0
        with open(outp, "a", encoding="utf-8") as fh:
            for it in todo:
                if time.time() - start > a.budget:
                    break
                if since >= 25:
                    srv.terminate()
                    try:
                        srv.wait(timeout=5)
                    except Exception:
                        srv.kill()
                    srv = start_server()
                    since = 0
                    if srv is None:
                        break
                prompt = build_prompt(it["text"], it["lang"])
                chat = "<|im_start|>user\n" + prompt + "/no_think<|im_end|>\n<|im_start|>assistant\n"
                payload = {"prompt": chat, "n_predict": 90, "temperature": 0.0, "top_k": 1,
                           "cache_prompt": False, "stop": ["<|im_end|>", "<|endoftext|>"]}
                raw = None
                for attempt in range(3):
                    try:
                        raw = post(a.port, payload).get("content", "")
                        break
                    except Exception:
                        time.sleep(0.5 + attempt)
                        if srv.poll() is not None:
                            srv = start_server()
                            since = 0
                if raw is None:
                    break
                rec = dict(it)
                rec["raw"] = raw
                rec["pred"] = parse_response(raw)
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                n += 1
                since += 1
        print(f"processed {n} in {time.time() - start:.1f}s", flush=True)
    finally:
        try:
            srv.terminate()
            srv.wait(timeout=5)
        except Exception:
            try:
                srv.kill()
            except Exception:
                pass


if __name__ == "__main__":
    main()
