"""Test rozdílu mezi podmínkami na úrovni narození.

Tři opakování jednoho narození nejsou nezávislá, takže McNemarův test nad 84 páry významnost nadsazuje.
Tady je jednotkou narození: d_b = součet (po − před) přes dokončené páry daného narození a pod nulovou
hypotézou je znaménko d_b libovolné. Rozdělení součtu se počítá přesně (konvoluce), bez simulace.
Výstup: cluster-tests.csv a tabulka v Markdownu na standardní výstup.
"""
import csv, os, collections as C
H = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(H, 'tables.py'), encoding='utf-8').read().split('PR = C.defaultdict')[0].split('R = list(csv.DictReader')[0])  # wilson, holm
IDS = None
src = open(os.path.join(H, 'tables.py'), encoding='utf-8').read(); exec(src[src.index('IDS = {'):src.index('PR = C.defaultdict')])
D = {}
for t in csv.DictReader(open(os.path.join(H, '..', 'revize-mac', 'texty.csv'))):
    if t['cas'] == '1' and t['stav'] == 'ok': D[(IDS[t['model']], t['cond'], t['birth'], t['rep'])] = int(t['nalez'])
ORDER = list(dict.fromkeys(IDS.values()))
def exact_p(ds):
    ds = [abs(d) for d in ds if d]; obs = abs(sum_signed)
    dist = {0: 1}
    for d in ds:
        nd = C.Counter()
        for s, c in dist.items(): nd[s + d] += c; nd[s - d] += c
        dist = nd
    tot = sum(dist.values()); return sum(c for s, c in dist.items() if abs(s) >= obs) / tot if ds else 1.0
rows = []
for a, b in (('P0', 'P1'), ('P1', 'P2'), ('P1', 'P3'), ('P3', 'P4')):
    fam = []
    for m in ORDER:
        d = C.Counter(); n = 0
        for (mm, c, bi, rp), v in D.items():
            if mm == m and c == a and (m, b, bi, rp) in D: d[bi] += D[(m, b, bi, rp)] - v; n += 1
        if not n: continue
        sum_signed = sum(d.values()); p = exact_p(list(d.values()))
        fam.append(dict(comparison=f'{a} to {b}', model=m, pairs=n, births=len(d), births_lower=sum(v < 0 for v in d.values()), births_higher=sum(v > 0 for v in d.values()), p=p))
    adj = holm([r['p'] for r in fam])
    for r, q in zip(fam, adj): r['p_holm'] = q
    rows += fam
w = csv.DictWriter(open(os.path.join(H, 'cluster-tests.csv'), 'w'), list(rows[0])); w.writeheader(); w.writerows(rows)
fp = lambda p: '<0.001' if p < 0.001 else f'{p:.3f}'
o = ['Unit of analysis: the birth. For each birth the flagged readings in the second condition minus those in the first are summed over its completed pairs; under the null hypothesis the sign of each per-birth sum is arbitrary, and the two-sided p-value is computed exactly from all sign assignments. Holm adjustment across the models within each comparison.', '',
     '| Comparison | Model | Pairs | Births | Births with fewer flagged readings | Births with more | p | p (Holm) |', '|---|---|---|---|---|---|---|---|']
for r in rows: o.append(f"| {r['comparison']} | {r['model']} | {r['pairs']} | {r['births']} | {r['births_lower']} | {r['births_higher']} | {fp(r['p'])} | {fp(r['p_holm'])} |")
open(os.path.join(H, 'cluster-tests.md'), 'w', encoding='utf-8').write('\n'.join(o) + '\n')
