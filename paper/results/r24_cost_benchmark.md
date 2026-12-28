# R24 — Local computational-cost benchmark (verification path + extraction throughput)
Python 3.12.16 · Linux-6.12.123-guest-1.2-x86_64-with-glibc2.41 · 4 logical CPUs · contract `core6` · 10 sentences/doc · ≥5/10 document rule · 1000 query-document samples per size.
Ledger records are built from the committed paper/results/realdoc_2b/runs/05_extractions.jsonl (1,200 X1' clean raw extraction records); uniqueness: raw agent field gets deterministic suffix 'q<base26(i)>x' (ends in x so the light plural stemmer never alters it) before normalization so each of 100,000 ledger records has a unique core6 digest; all other fields are committed values.

## 1. Latency and storage by ledger size
| Ledger records | Docs | Index build ms | Normalize+digest p50/p95/p99 (ms/doc) | MAC verify p50/p95/p99 (ms/doc) | Id-free lookup p50/p95/p99 (ms/doc) | JSON B/rec (full / tag-only) | zlib-9 B/rec (full / tag-only) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 100 | 14.43 | 0.0821/0.095/0.1254 | 0.0974/0.1083/0.1152 | 0.0841/0.0953/0.1017 | 151.0 / 75.0 | 50.51 / 9.48 |
| 10,000 | 1,000 | 166.54 | 0.0901/0.1146/0.1628 | 0.1031/0.1193/0.1459 | 0.0925/0.108/0.1492 | 151.0 / 75.0 | 50.33 / 9.44 |
| 100,000 | 10,000 | 1893.19 | 0.0895/0.1002/0.1077 | 0.1042/0.1147/0.1223 | 0.0941/0.1064/0.1129 | 151.0 / 75.0 | 50.32 / 9.43 |

- **Full record** = `{doc, sent, contract, digest(64 hex), tag(8 hex)}` (supports id-free digest lookup). **Tag-only record** = `{doc, sent, contract, tag(8 hex)}` (id-addressed MAC ledger).
- zlib-9 is one compressed stream of the whole ledger; per-record zlib-9 is also in the JSON.

### Correctness checks (deterministic sample of 200 docs per size)
- N=1,000: MAC doc attribution 1.000, id-free own-doc attribution 1.000, single-sentence tamper rejected 1.000, 1/10 tampered doc still attributed 1.000
- N=10,000: MAC doc attribution 1.000, id-free own-doc attribution 1.000, single-sentence tamper rejected 1.000, 1/10 tampered doc still attributed 1.000
- N=100,000: MAC doc attribution 1.000, id-free own-doc attribution 1.000, single-sentence tamper rejected 1.000, 1/10 tampered doc still attributed 1.000

## 2. GPU extraction throughput (committed realdoc_2b run record — measured)
- Resumed phase (resumed extraction, 2026-12-27 18:43:54 KST start): 4,166 sentences in 696 batches, ~7.133 h on 2× NVIDIA T4 → **61.6 sec/doc**, **58.4 docs/h** (0.162 sentences/s), 123.3 GPU-sec/doc.
- Single-GPU continuation (840 s, 198 rows, 33 batches): 42.4 sec/doc, 84.9 docs/h.
- Total extraction rows in the file: 7,070 (aggregates three phases; not divided by 7 h 08 min alone).

## 3. Reference cloud-price illustration (ASSUMPTION, not a measured bill)
- Assumed price: $0.50/T4-GPU-hour (public-list-price reference assumption). Measured GPU time: 0.0342 GPU-h/doc → ≈$0.0171/doc (≈$1,712 per 100k docs).

## 4. Verification vs extraction
- Largest ledger N: MAC verify p50 0.1042 ms/doc (p95 0.1147), vs measured extraction 61.64 sec/doc → extraction is ~591,555× slower (bottleneck: post-hoc LLM IR extraction (61.6 sec/doc on 2x T4); the MAC/typed-predicate verification path is sub-millisecond per document).
