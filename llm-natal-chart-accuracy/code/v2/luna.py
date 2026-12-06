"""Doplnění GPT-6 Luna pro v2: P3 a P4 (40 narození × 3) a jazyková kontrola P2 (10 narození × 7 jazyků × 2).
Přímá (nedávková) volání OpenAI Responses API, stejné parametry jako v1: instructions = systémová instrukce,
input = zpráva uživatele, max_output_tokens 8000, bez teploty a reasoning effort. Klíč: proměnná OPENAI_API_KEY
nebo soubor zadaný jako první argument (řádek OPENAI_API_KEY=...). Klíč se nikam nevypisuje.
Výstup: responses.jsonl (navazuje)."""
import json, os, sys, gzip, time, urllib.request, urllib.error
H = os.path.dirname(os.path.abspath(__file__))
def key():
    if os.environ.get('OPENAI_API_KEY'): return os.environ['OPENAI_API_KEY']
    for line in open(sys.argv[1]):
        k, _, v = line.strip().partition('=')
        if k == 'OPENAI_API_KEY' and v: return v.strip().strip('"')
    sys.exit('Chybí OPENAI_API_KEY')
K = key()
inp = json.load(gzip.open(os.path.join(H, '..', 'repo', 'data', 'inputs-p0-p3.json.gz')))
births = json.load(open(os.path.join(H, '..', 'correlation-c', 'births.json')))
LANGS = {'cs': 'Czech', 'sk': 'Slovak', 'pl': 'Polish', 'de': 'German', 'es': 'Spanish', 'fr': 'French', 'it': 'Italian'}
# P3 a P4: přesně stejné vstupy jako u ostatních modelů (requests-p3p4.jsonl z původního běhu, řádky Sonnetu)
Q34 = [json.loads(l) for l in open(os.path.join(H, 'requests-p3p4.jsonl'))]
jobs = [dict(cid=f"main-gpt-6-luna-{q['condition']}-{q['birth']}-en-r{q['rep']}", part='main', cond=q['condition'], birth=q['birth'], lang='en', rep=q['rep'], system=q['system'], user=q['user'])
        for q in Q34 if q['model'] == 'claude-sonnet-5-5']
for lang, ln in LANGS.items():
    for rep in (1, 2):
        for b in [x for x in births if x['timeKnown']][:10]:
            jobs.append(dict(cid=f"lang-gpt-6-luna-P2-{b['id']}-{lang}-r{rep}", part='lang', cond='P2', birth=b['id'], lang=lang, rep=rep, system=inp['system'].replace('Write English prose', f'Write {ln} prose')))
OUT = os.path.join(H, 'responses.jsonl'); done = set()
if os.path.exists(OUT): done = {json.loads(l)['cid'] for l in open(OUT)}
def call(j):
    body = {'model': 'gpt-6-luna', 'instructions': j['system'], 'input': j.get('user') or inp['user'][j['birth']][j['cond']], 'max_output_tokens': 8000}
    req = urllib.request.Request('https://api.openai.com/v1/responses', json.dumps(body).encode(), {'Authorization': 'Bearer ' + K, 'content-type': 'application/json'})
    for a in range(5):
        try:
            with urllib.request.urlopen(req, timeout=600) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:300]
            if e.code in (429, 500, 502, 503) and a < 4: time.sleep(5 * 2 ** a); continue
            raise RuntimeError(f'HTTP {e.code}: {msg}')
from concurrent.futures import ThreadPoolExecutor
todo = [j for j in jobs if j['cid'] not in done]; print(len(jobs), 'úloh, zbývá', len(todo), flush=True)
def run(j):
    try: resp = call(j)
    except Exception as e: print('chyba', j['cid'], e, flush=True); return
    rec = {k: v for k, v in j.items() if k not in ('system', 'user')}; rec['response'] = resp; rec['created'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    with open(OUT, 'a') as f: f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(j['cid'], resp.get('status'), flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(run, todo))
print('HOTOVO')
