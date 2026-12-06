"""Běh studie C na lokálním base modelu Prelude 9B přes Ollama (raw completion).
Úlohy: hlavní experiment P0–P2 (40 narození × 3 opakování, angličtina) a jazyková kontrola
(P2, prvních 10 narození se známým časem, 7 jazyků × 2 opakování; angličtina = hlavní P2 r1, r2).
P3 se nespouští: vstup má 9–10 tisíc tokenů a model má kontext 4096.
Výstup: readings.jsonl (navazuje, hotové cid přeskočí)."""
import gzip, json, os, sys, time, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from prompt import build, STOP, LANGS
MODEL = os.environ.get('PRELUDE_MODEL', 'hf.co/mradermacher/prelude-base-GGUF:Q4_K_M')
TAG = os.environ.get('PRELUDE_TAG', '')  # např. '-q8' pro druhou kvantizaci
ONLY_MAIN = bool(os.environ.get('PRELUDE_ONLY_MAIN'))
CONDS = os.environ.get('PRELUDE_CONDS', 'P0,P1,P2').split(',')
CTX = {'P0': 4096, 'P1': 4096, 'P2': 4096, 'P3': 12288, 'P4': 24576}
NUM_PREDICT = 1000
OUT = os.path.join(H, f'readings{TAG}.jsonl')
births = json.load(open(os.path.join(H, '..', 'correlation-c', 'births.json')))
inp = json.load(gzip.open(os.path.join(H, '..', 'repo', 'data', 'inputs-p0-p3.json.gz')))
SYSTEM_EN = inp['system']
sys.path.insert(0, os.path.join(H, '..', 'correlation-c'))
P4 = {}
if 'P4' in CONDS:  # původní vstup P4 (glosář a pravidla Twelvera, nepublikuje se)
    for l in open(os.path.join(H, '..', 'luna', 'requests-p3p4.jsonl')):
        q = json.loads(l)
        if q['model'] == 'claude-sonnet-5-5' and q['condition'] == 'P4' and q['rep'] == 1: P4[q['birth']] = (q['system'], q['user'])
def system_for(lang): return SYSTEM_EN.replace('Write English prose', f'Write {LANGS[lang]} prose')
jobs = []
for cond in CONDS:
    for rep in (1, 2, 3):
        for b in births:
            jobs.append(dict(cid=f"main-prelude-9b-base{TAG}-{cond}-{b['id']}-en-r{rep}", part='main', cond=cond, birth=b['id'], lang='en', rep=rep))
for lang in ([] if ONLY_MAIN else LANGS):
    if lang == 'en': continue
    for rep in (1, 2):
        for b in [x for x in births if x['timeKnown']][:10]:
            jobs.append(dict(cid=f"lang-prelude-9b-base{TAG}-P2-{b['id']}-{lang}-r{rep}", part='lang', cond='P2', birth=b['id'], lang=lang, rep=rep))
done = set()
if os.path.exists(OUT):
    for l in open(OUT):
        try: done.add(json.loads(l)['cid'])
        except ValueError: pass
def gen(prompt, ctx=4096):
    req = urllib.request.Request('http://localhost:11434/api/generate', json.dumps({'model': MODEL, 'prompt': prompt, 'raw': True, 'stream': True,
        'options': {'num_predict': NUM_PREDICT, 'stop': STOP, 'num_ctx': ctx}}).encode())
    text, last = '', {}
    for line in urllib.request.urlopen(req, timeout=900):
        o = json.loads(line); text += o.get('response', '')
        if o.get('error'): raise RuntimeError(o['error'])
        if o.get('done'): last = o
    return text, last
todo = [j for j in jobs if j['cid'] not in done]
print(f'{len(jobs)} úloh, hotovo {len(done)}, zbývá {len(todo)}', flush=True)
for i, j in enumerate(todo):
    if j['cond'] == 'P4': prompt = build(*P4[j['birth']], j['lang'])
    else: prompt = build(system_for(j['lang']), inp['user'][j['birth']][j['cond']], j['lang'])
    t0 = time.time()
    for attempt in range(3):
        try: text, meta = gen(prompt, CTX[j['cond']]); break
        except Exception as e:
            print('chyba', j['cid'], e, flush=True); time.sleep(10)
    else: continue
    rec = dict(j, model='prelude-9b-base' + TAG, prompt=prompt if j['cond'] != 'P4' else '(P4: nepublikovaný vstup)', raw=text, done_reason=meta.get('done_reason'),
               prompt_tokens=meta.get('prompt_eval_count'), output_tokens=meta.get('eval_count'), seconds=round(time.time() - t0, 1),
               created=time.strftime('%Y-%m-%dT%H:%M:%S%z'))
    with open(OUT, 'a') as f: f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(i + 1, len(todo), j['cid'], rec['done_reason'], rec['output_tokens'], rec['seconds'], flush=True)
print('HOTOVO', flush=True)
