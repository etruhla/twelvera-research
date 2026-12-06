"""Jazyková kontrola (jazyky-v2.csv) a tokeny (tokens-new.csv) pro nové výklady v2."""
import csv, json, os, gzip, sys, collections as C
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from jazyky import check
from prelude_texty import load, MIN_WORDS
U = json.load(gzip.open(os.path.join(H, '..', 'repo', 'data', 'inputs-p0-p3.json.gz')))['user']
births = [b for b in json.load(open(os.path.join(H, '..', 'correlation-c', 'births.json'))) if b['timeKnown']][:10]; B10 = {b['id'] for b in births}
recs = [dict(r, model='prelude-9b-base') for r in load()]
pl = os.path.join(H, 'luna-texts.jsonl')
if os.path.exists(pl): recs += [json.loads(l) for l in open(pl)]
agg = C.defaultdict(C.Counter)
for r in recs:
    if r['cond'] != 'P2' or r['birth'] not in B10: continue
    if not (r['part'] == 'lang' or (r['part'] == 'main' and r['rep'] in (1, 2))): continue
    if len(r['text'].split()) < MIN_WORDS: continue
    x = check(r['text'], r['birth'], r['lang']); a = agg[(r['model'], r['lang'])]; a['n'] += 1; a.update(x)
LANGS = ['en','cs','sk','pl','de','es','fr','it']
out = []
for (m, l) in sorted(agg, key=lambda k: (k[0], LANGS.index(k[1]))):
    a = agg[(m, l)]
    out.append(dict(model=m, jazyk=l, vykladu=a['n'], vet_se_znamenim_a_odkazem=a['checked'], neodpovida_odkazu=a['bad'], vet_se_znamenim_bez_odkazu=a['uncited'], odkazu=a['cites'], odkaz_na_neexistujici_radek=a['cites_bad']))
if out:
    with open(os.path.join(H, 'jazyky-v2.csv'), 'w') as f: w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
# tokeny Prelude (lokálně, bez ceny)
t = C.defaultdict(lambda: C.Counter())
for r in load():
    if r['part'] != 'main': continue
    a = t[r['cond']]; a['n'] += 1; a['ok'] += len(r['text'].split()) >= MIN_WORDS; a['inp'] += r['prompt_tokens'] or 0; a['out'] += r['output_tokens'] or 0; a['len'] += r['done_reason'] == 'length'; a['sec'] += r['seconds']
rows = [dict(model='prelude-9b-base', podminka=c, pozadavku=a['n'], z_toho_opakovani=0, dokonceno=a['ok'], input_prumer=round(a['inp']/a['n']), cached_prumer=0, output_prumer=round(a['out']/a['n']),
             reasoning_prumer=0, usd_celkem='n/a', usd_neuspesne='n/a', usd_na_dokonceny='n/a', limit_1000=a['len'], sekund_prumer=round(a['sec']/a['n'], 1)) for c, a in sorted(t.items())]
pt = os.path.join(H, 'tokens-luna.csv')
if os.path.exists(pt): rows += list(csv.DictReader(open(pt)))
if rows:
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(H, 'tokens-new.csv'), 'w') as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
print(out[:3], rows[:3])
