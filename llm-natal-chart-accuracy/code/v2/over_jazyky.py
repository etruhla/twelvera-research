"""Ověření přepsané jazykové kontroly na datech v1: srovnání s results/multilingual-check.csv."""
import gzip, json, csv, collections as C, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jazyky import check
R = '/Volumes/P7/studie-c-prelude/repo/'
U = json.load(gzip.open(R + 'data/inputs-p0-p3.json.gz'))['user']
births = [b for b in json.load(open(R + '../correlation-c/births.json')) if b['timeKnown']][:10]; B10 = {b['id'] for b in births}
agg = C.defaultdict(C.Counter)
for l in gzip.open(R + 'data/readings-p0-p3.jsonl.gz'):
    r = json.loads(l); r['model'] = r['model'].replace('/', '__')
    if r['cond'] != 'P2' or r['birth'] not in B10 or r.get('truncated'): continue
    if r['part'] == 'lang' or (r['part'] == 'main' and r['rep'] in (1, 2) and not r['cid'].startswith('x')):
        x = check(r['text'], r['birth'], r['lang']); a = agg[(r['model'], r['lang'])]; a['n'] += 1; a.update(x)
for l in gzip.open(R + 'data/readings-multilingual-raw.jsonl.gz'):
    r = json.loads(l); cid = r['custom_id']; parts = cid.split('-'); lang = parts[-2]; birth = parts[-3]; model = cid[len('lang-'):cid.index('-P2-')]
    ch = r['response']['choices'][0]
    if ch.get('finish_reason') != 'stop' or birth not in B10: continue
    x = check(ch['message'].get('content') or '', birth, lang); a = agg[(model, lang)]; a['n'] += 1; a.update(x)
ref = {(r['model'], r['jazyk']): r for r in csv.DictReader(open(R + 'results/multilingual-check.csv'))}
for k in sorted(ref):
    a = agg.get(k, {}); r = ref[k]
    print(f"{k[0][:22]:22} {k[1]} n {a.get('n',0):2}/{r['vykladu']}  checked {a.get('checked',0):4}/{r['vet_se_znamenim_a_odkazem']:4}  bad {a.get('bad',0):3}/{r['neodpovida_odkazu']:3}  uncited {a.get('uncited',0):3}/{r['vet_se_znamenim_bez_odkazu']}")
