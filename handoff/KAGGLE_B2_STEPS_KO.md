# Kaggle B2 Run Guide — Multilingual (6-language) Meaning-Based Measurement

> **B2 requires no human annotation.** The meaning extractor recovers invariants directly
> from the translations, and the ground truth lives in the sources (`01`), so you only need
> **generate sources → translate → eval → zip**.
>
> **✅ Easiest way — Run All in the notebook:**
> [`Truthprint_B2_Multilingual_Kaggle.ipynb`](Truthprint_B2_Multilingual_Kaggle.ipynb)
> — On Kaggle: New Notebook → File → Import Notebook → paste
> `https://raw.githubusercontent.com/leemgs/truthprint/main/handoff/Truthprint_B2_Multilingual_Kaggle.ipynb`
> into Link and **Run All** → download `b2_results.zip` from the last cell → send it to me.
>
> **Settings (right panel):** Settings → **Internet: On**, Accelerator → **GPU T4 x2**
> (recommended; CPU also works). With the default `N_DOCS=50`, it takes roughly 5–10
> minutes on a GPU.

---

Below is a **copy/paste version of the same content** as the notebook. Paste it cell by
cell into a new notebook and run.

### Cell 1 — Detect environment + clone + install
```python
import os, sys, subprocess
BASE = '/kaggle/working' if os.path.isdir('/kaggle/working') else (
        '/content' if os.path.isdir('/content') else os.getcwd())
REPO = os.path.join(BASE, 'truthprint')
if not os.path.isdir(REPO):
    r = subprocess.run(['git','clone','--depth','1',
                        'https://github.com/leemgs/truthprint', REPO])
    if r.returncode != 0:
        raise RuntimeError('git clone failed -> check Internet: On.')
subprocess.run([sys.executable,'-m','pip','install','-q','-e', os.path.join(REPO,'code')])
sys.path.insert(0, os.path.join(REPO,'code'))
WORK = os.path.join(BASE, 'b2_data'); os.makedirs(WORK, exist_ok=True)
SCRIPTS = os.path.join(REPO,'code','scripts')
print('BASE =', BASE); print('WORK =', WORK); print('setup OK')
```

### Cell 2 — Generate real-scale English sources
```python
import json, random
from truthprint import challenge as ch
N_DOCS, SENTS = 50, 16     # more documents = tighter CIs. 50 recommended; pilot: 10.
rng = random.Random(20260924); rows = []
for d in range(N_DOCS):
    doc = f'D{d+1:04d}'; facts = [ch.sample_fact(rng) for _ in range(SENTS)]
    wm, fr = {}, []
    for i, f in enumerate(facts):
        sid = f'{doc}-s{i+1}'; wm[sid] = ch.realize(f, 0, 0)
        fr.append(dict(ch.ext_invariants(f), sent_id=sid))
    rows.append({'doc_id': doc, 'lang_src': 'en', 'facts': fr, 'watermarked_text': wm})
with open(os.path.join(WORK,'01_source_items.jsonl'),'w',encoding='utf-8') as fh:
    for r in rows: fh.write(json.dumps(r, ensure_ascii=False) + '\n')
print(f'generated {N_DOCS} docs x {SENTS} sents')
```

### Cell 3 — Translate into 5 languages + round-trip with NLLB (real MT, GPU automatic / batched)
```python
import subprocess, sys, json, torch
subprocess.run([sys.executable,'-m','pip','install','-q','transformers','sentencepiece'])
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
MODEL = 'facebook/nllb-200-distilled-600M'; SYSTEM = f'HuggingFace/{MODEL}'
TGT = ['ko','hi','zh','ar','de']
NLLB = {'en':'eng_Latn','ko':'kor_Hang','hi':'hin_Deva',
        'zh':'zho_Hans','ar':'arb_Arab','de':'deu_Latn'}
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
print('device:', DEV, '| loading model (~2.4GB, first time only)...')
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL).to(DEV).eval()
BATCH = 32   # keep on a GPU; lower to 8 if CPU memory is short.
def tr_batch(texts, s, g):
    tok.src_lang = NLLB[s]; bos = tok.convert_tokens_to_ids(NLLB[g]); out = []
    for i in range(0, len(texts), BATCH):
        chunk = texts[i:i+BATCH]
        enc = tok(chunk, return_tensors='pt', padding=True, truncation=True,
                  max_length=256).to(DEV)
        with torch.no_grad():
            o = model.generate(**enc, forced_bos_token_id=bos, max_length=256)
        out.extend(tok.batch_decode(o, skip_special_tokens=True))
        print(f'  {s}->{g}  {min(i+BATCH,len(texts))}/{len(texts)}')
    return out
rows = [json.loads(l) for l in open(os.path.join(WORK,'01_source_items.jsonl'),encoding='utf-8')]
items = [(r['doc_id'], sid, txt) for r in rows for sid, txt in r['watermarked_text'].items()]
srcs = [t for _,_,t in items]
print(f'translating {len(srcs)} sentences x ({len(TGT)} langs + round-trip)')
tf = []
for lg in TGT:
    outs = tr_batch(srcs, 'en', lg)
    for (doc, sid, _), o in zip(items, outs):
        tf.append({'transform_id':f'{sid}-{lg}','doc_id':doc,'sent_id':sid,
                   'transform_type':'translation','direction':f'en->{lg}','system':SYSTEM,
                   'params':{},'output_text':o,'round_trip':False})
ko_mid = tr_batch(srcs, 'en', 'ko'); back = tr_batch(ko_mid, 'ko', 'en')   # round-trip
for (doc, sid, _), o in zip(items, back):
    tf.append({'transform_id':f'{sid}-rt','doc_id':doc,'sent_id':sid,
               'transform_type':'roundtrip_translation','direction':'en->ko->en','system':SYSTEM,
               'params':{},'output_text':o,'round_trip':True})
with open(os.path.join(WORK,'02_transformations.jsonl'),'w',encoding='utf-8') as fh:
    for x in tf: fh.write(json.dumps(x, ensure_ascii=False) + '\n')
print('wrote', len(tf), 'translations')
```

### Cell 4 — Run the measurement (field recovery + meaning-based provenance authentication)
```python
import subprocess, sys, os
for name in ['eval_multilingual.py','eval_provenance.py']:
    print('='*72); print('RUN', name); print('='*72)
    out = os.path.join(WORK, name.replace('eval_','').replace('.py','')+'.md')
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS,name), WORK, '--out', out],
                       capture_output=True, text=True)
    print(r.stdout or r.stderr)
```

### Cell 5 — Build the results zip → send it to me
```python
import shutil, os
zip_path = shutil.make_archive(os.path.join(BASE,'b2_results'), 'zip', WORK)
print('created:', zip_path)
downloaded = False
try:
    from google.colab import files; files.download(zip_path); downloaded = True
except Exception:
    pass
if not downloaded:
    try:
        from IPython.display import FileLink, display
        print('Click the link below to download (Kaggle/local):'); display(FileLink(os.path.relpath(zip_path, os.getcwd())))
    except Exception:
        print('Manual download path:', zip_path)
    print('On Kaggle, you can also right-click b2_results.zip in the file panel -> Download.')
```

---

## After sending it
When you give me `b2_results.zip`, I will update the paper tables with the six-language
**field recovery + cross-lingual provenance TPR/tamper rejection/FPR** using **tighter
confidence intervals**.

## Tips / troubleshooting
- **Internet is required** (model download). Without it, cell 3 errors.
- **Speed:** On a GPU (T4), 50 documents (4,800 sentences) take roughly 5–10 minutes. CPU is
  much slower; lower `N_DOCS` to 20 or adjust `BATCH` to 8.
- The slow download in cell 3 happens only the first time. Re-running in the same session
  uses the cache.
- To preview the tables: `print(open(f"{WORK}/multilingual.md").read())`,
  `print(open(f"{WORK}/provenance_realmt.md").read())`
