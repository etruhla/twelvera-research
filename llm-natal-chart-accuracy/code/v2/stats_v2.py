"""Statistika preprintu v2: výsledky v1 (results/readings.csv) + nové výklady (Prelude 9B base; GPT-6 Luna P3,
pokud existují). Stejné metody jako v1: Wilsonovy intervaly, test na úrovni narození (přesný sign-flip),
Holm napříč modely v rámci srovnání. Výstup: tables-stats-v2.csv, cluster-tests-v2.csv, stats-v2.md."""
import csv, math, os, collections as C, json
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '..', 'repo', 'results')
NAME = dict(json.loads(open(os.path.join(H, 'nazvy.json')).read()))
rows = list(csv.DictReader(open(os.path.join(R, 'readings.csv'))))
for f in ('readings-prelude.csv', 'readings-luna.csv'):
    p = os.path.join(H, f)
    if os.path.exists(p): rows += list(csv.DictReader(open(p)))
for r in rows:
    for k in ('rep','cas','slov','znameni','znameni_chyba','znam_uhly','znam_uhly_chyba','dum','dum_chyba','aspekt','aspekt_chyba','zakazane','nalez'): r[k] = int(r[k])
PROP = ['claude-fable-5-2','gpt-6.1-sol','gpt-6.2-sol','gpt-6.1-terra','claude-opus-5-5','claude-sonnet-5-5','gpt-6-luna','gpt-5.6-terra']
CL = ('znameni','znam_uhly','dum','aspekt')
def wilson(k, n, z=1.959964):
    if n == 0: return float('nan'), float('nan')
    p = k/n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d; return max(0, c-h), min(1, c+h)
def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0]*len(ps); run = 0
    for rank, i in enumerate(o): run = max(run, min(1, ps[i]*(len(ps)-rank))); adj[i] = run
    return adj
g = C.defaultdict(list)
for r in rows: g[r['model'], r['cond']].append(r)
cost = {}
for r in csv.DictReader(open(os.path.join(H, '..', 'repo', 'results', 'tables-stats.csv'))): cost[r['model'], r['cond']] = r['usd_per_1000']
stats = []
for (m, c), v in g.items():
    kt = [r for r in v if r['cas'] == 1 and r['stav'] == 'ok']; n = len(kt)
    if not n: continue
    k = sum(r['nalez'] for r in kt); lo, hi = wilson(k, n)
    N = sum(r[x] for r in kt for x in CL); E = sum(r[x + '_chyba'] for r in kt for x in CL)
    ut = [r for r in v if r['cas'] == 0 and r['stav'] == 'ok']
    stats.append(dict(model=NAME[m], model_id=m, cond=c, group='proprietary' if m in PROP else 'open', k=k, n=n, p=k/n, lo=lo, hi=hi, claims_flagged=E, claims=N,
                      claims_per_reading=N/n, usd_per_1000=cost.get((NAME[m], c), ''), requested=len(v), completed=sum(r['stav'] == 'ok' for r in v),
                      words=round(sum(r['slov'] for r in kt)/n), prohibited_readings=sum(r['zakazane'] > 0 for r in ut), unknown_time_completed=len(ut)))
p1 = {s['model_id']: s['p'] for s in stats if s['cond'] == 'P1'}
order = PROP + sorted({s['model_id'] for s in stats} - set(PROP), key=lambda m: (p1.get(m, 1), m))
stats.sort(key=lambda s: (order.index(s['model_id']), s['cond']))
with open(os.path.join(H, 'tables-stats-v2.csv'), 'w') as f: w = csv.DictWriter(f, list(stats[0])); w.writeheader(); w.writerows(stats)
# test na úrovni narození
D = {(r['model'], r['cond'], r['birth'], r['rep']): r['nalez'] for r in rows if r['cas'] == 1 and r['stav'] == 'ok'}
def exact_p(ds):
    obs = abs(sum(ds)); ds = [abs(d) for d in ds if d]
    if not ds: return 1.0
    dist = {0: 1}
    for d in ds:
        nd = C.Counter()
        for s, cnt in dist.items(): nd[s+d] += cnt; nd[s-d] += cnt
        dist = nd
    return sum(cnt for s, cnt in dist.items() if abs(s) >= obs)/sum(dist.values())
tests = []
for a, b in (('P0','P1'), ('P1','P2'), ('P1','P3'), ('P3','P4')):
    fam = []
    for m in order:
        d = C.Counter(); n = 0; fa = fb = 0
        for (mm, c, bi, rp), v in D.items():
            if mm == m and c == a and (m, b, bi, rp) in D: w2 = D[(m, b, bi, rp)]; d[bi] += w2 - v; n += 1; fa += v; fb += w2
        if not n: continue
        fam.append(dict(comparison=f'{a} to {b}', model=NAME[m], pairs=n, births=len(d), flagged_before=fa, flagged_after=fb, diff_pp=round(100*(fb-fa)/n, 1),
                        births_lower=sum(v < 0 for v in d.values()), births_higher=sum(v > 0 for v in d.values()), p=exact_p(list(d.values()))))
    for r, q in zip(fam, holm([r['p'] for r in fam])): r['p_holm'] = q
    tests += fam
with open(os.path.join(H, 'cluster-tests-v2.csv'), 'w') as f: w = csv.DictWriter(f, list(tests[0])); w.writeheader(); w.writerows(tests)
fp = lambda p: '<0.001' if p < 0.001 else f'{p:.3f}'
o = ['## Flagged known-time readings (all models)', '', '| Model | Cond | Completed | k/n (%; 95 % CI) | Claims/reading | Words | Prohibited (unknown time) |', '|---|---|---|---|---|---|---|']
for s in stats:
    o.append(f"| {s['model']} | {s['cond']} | {s['completed']}/{s['requested']} | {s['k']}/{s['n']} ({100*s['p']:.1f}; {100*s['lo']:.1f}–{100*s['hi']:.1f}) | {s['claims_per_reading']:.1f} | {s['words']} | {s['prohibited_readings']}/{s['unknown_time_completed']} |")
o += ['', '## Birth-level tests', '', '| Comparison | Model | Pairs | Before | After | Diff pp | Births lower/higher | p | p Holm |', '|---|---|---|---|---|---|---|---|---|']
for t in tests: o.append(f"| {t['comparison']} | {t['model']} | {t['pairs']} | {t['flagged_before']} | {t['flagged_after']} | {t['diff_pp']:+.1f} | {t['births_lower']}/{t['births_higher']} | {fp(t['p'])} | {fp(t['p_holm'])} |")
open(os.path.join(H, 'stats-v2.md'), 'w').write('\n'.join(o) + '\n')
print(len(stats), len(tests))
