"""GPT-6 Luna v2: odpovědi -> readings-luna.csv (P3, formát results/readings.csv), luna-texts.jsonl (texty pro
jazykovou kontrolu, včetně angličtiny = hlavní P2 r1, r2 z v1) a tokens-luna.csv (cena: 0,10/0,50 USD za 1M
tokenů, ceník z v1, bez dávkové slevy, protože v2 volal API přímo)."""
import json, csv, os, gzip, sys, collections as C
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from detektor import detect
B = {b['id']: b for b in json.load(open(os.path.join(H, '..', 'correlation-c', 'births.json')))}
R = [json.loads(l) for l in open(os.path.join(H, '..', 'luna', 'responses.jsonl'))]
def text(resp): return ''.join(k.get('text', '') for o in resp.get('output', []) if o['type'] == 'message' for k in o['content'])
rows, texts = [], []; tok = C.defaultdict(C.Counter)
for r in R:
    resp = r['response']; t = text(resp); trunc = resp.get('status') != 'completed'
    stav = 'nedokonceno' if trunc and not t.strip() else 'useknuto' if trunc else 'prazdne' if not t.strip() else 'ok'
    u = resp.get('usage') or {}; a = tok[r['cond'] if r['part'] == 'main' else 'P2-lang']
    a['n'] += 1; a['ok'] += stav == 'ok'; a['inp'] += u.get('input_tokens', 0); a['out'] += u.get('output_tokens', 0)
    a['reas'] += (u.get('output_tokens_details') or {}).get('reasoning_tokens', 0); a['cached'] += (u.get('input_tokens_details') or {}).get('cached_tokens', 0)
    if r['part'] == 'main':
        row = dict(cid=r['cid'], model='gpt-6-luna', provider='openai', cond=r['cond'], birth=r['birth'], rep=r['rep'], cas=int(B[r['birth']]['timeKnown']), zdroj='v2', stav=stav)
        d, _ = detect(t, B[r['birth']])
        if stav != 'ok': d = {k: 0 for k in d}
        row.update(d); rows.append(row)
    elif stav == 'ok': texts.append(dict(model='gpt-6-luna', cid=r['cid'], part='lang', cond='P2', birth=r['birth'], lang=r['lang'], rep=r['rep'], text=t))
for l in gzip.open(os.path.join(H, '..', 'repo', 'data', 'readings-p0-p3.jsonl.gz')):
    r = json.loads(l)
    if r['model'] == 'gpt-6-luna' and r['part'] == 'main' and r['cond'] == 'P2' and r['rep'] in (1, 2) and not r['truncated'] and not r['cid'].startswith('x'):
        texts.append(dict(model='gpt-6-luna', cid=r['cid'], part='main', cond='P2', birth=r['birth'], lang='en', rep=r['rep'], text=r['text']))
if rows:
    with open(os.path.join(H, 'readings-luna.csv'), 'w') as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
with open(os.path.join(H, 'luna-texts.jsonl'), 'w') as f:
    for t in texts: f.write(json.dumps(t, ensure_ascii=False) + '\n')
tr = [dict(model='gpt-6-luna', podminka=c, pozadavku=a['n'], z_toho_opakovani=0, dokonceno=a['ok'], input_prumer=round(a['inp']/a['n']), cached_prumer=round(a['cached']/a['n']),
           output_prumer=round(a['out']/a['n']), reasoning_prumer=round(a['reas']/a['n']), usd_celkem=round((a['inp']*0.1 + a['out']*0.5)/1e6, 3), usd_neuspesne='',
           usd_na_dokonceny=round((a['inp']*0.1 + a['out']*0.5)/1e6/a['ok'], 5) if a['ok'] else '') for c, a in sorted(tok.items())]
if tr:
    with open(os.path.join(H, 'tokens-luna.csv'), 'w') as f: w = csv.DictWriter(f, list(tr[0])); w.writeheader(); w.writerows(tr)
print(len(rows), len(texts), tr)
