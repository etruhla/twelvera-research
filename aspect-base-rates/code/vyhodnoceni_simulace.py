"""Souhrn simulace (simulace.py) do CSV:

  simulace_souhrn.csv      W × N × škola × kontrola: podíl falešně pozitivních
                           testů (všech 225 i jen „testovatelných“ s E2 > 0),
                           podíl studií s ≥ 1 významným výsledkem, totéž po BH,
                           mediány O/E a |h| u falešných pozitiv
  simulace_po_testech.csv  podíl FP po jednotlivých testech (dvojice × aspekt)
  simulace_top5.csv        Tabulka 2: pět kombinací s nejvíc FP u K1 a K2
                           (průměr přes všech 20 kombinací W × N, Lilly)
  simulace_souhrn.txt      čitelné shrnutí a kontrola K3
"""
import csv, glob, os
import numpy as np
from spolecne import *

SIM = DATA + os.environ.get('SIM_DIR', 'sim/')
WS = [10, 20, 40, 80, 200]; NS = [100, 300, 1000, 3000]
CTL = ['K1', 'K2', 'K3', 'K4']
TESTS = ['%s|%s' % (p, ASP[k]) for p in PAIR_NAMES for k in range(5)]

R = {}
for W in WS:
    for N in NS:
        fn = SIM + 'W%d_N%d.npz' % (W, N)
        if os.path.exists(fn):
            R[(W, N)] = dict(np.load(fn))
missing = [(W, N) for W in WS for N in NS if (W, N) not in R]

rows = []
for (W, N), d in sorted(R.items()):
    for s in ('lilly', 'u8'):
        ok = d['%s_E2' % s] > 0
        for c in CTL:
            k = '%s_%s_' % (s, c)
            rows.append(dict(W=W, N=N, school=s, control=c,
                             fp_rate='%.5f' % d[k + 'sig'].mean(),
                             fp_rate_testable='%.5f' % d[k + 'sig'][ok].mean(),
                             fp_rate_central_test='%.5f' % d[k + 'sig_central'].mean(),
                             share_studies_any_sig='%.4f' % d[k + 'anysig'],
                             share_studies_any_bh='%.4f' % d[k + 'anybh'],
                             mean_sig_per_study='%.2f' % d[k + 'nsig_mean'],
                             fp_median_OE='%.3f' % d[k + 'fp_oe_median'],
                             fp_median_OE_excess='%.3f' % d[k + 'fp_oe_over_median'],
                             fp_median_OE_deficit='%.3f' % d[k + 'fp_oe_under_median'],
                             fp_share_excess='%.3f' % d[k + 'fp_share_over'],
                             fp_median_abs_cohen_h='%.4f' % d[k + 'fp_abs_h_median'],
                             attainable_size_central=('%.5f' % d['%s_%s_size' % (s, c)].mean()) if c != 'K4' else ''))
with open(OUT + 'simulace_souhrn.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

with open(OUT + 'simulace_po_testech.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['W', 'N', 'school', 'control', 'pair', 'aspect', 'E_uniform', 'E_longterm', 'fp_rate', 'fp_median_OE'])
    for (W, N), d in sorted(R.items()):
        for s in ('lilly', 'u8'):
            for c in CTL:
                for j, t in enumerate(TESTS):
                    p, a = t.split('|')
                    w.writerow([W, N, s, c, p, a, '%.6f' % d['%s_E1' % s][j], '%.6f' % d['%s_E2' % s][j],
                                '%.4f' % d['%s_%s_sig' % (s, c)][j], '%.3f' % d['%s_%s_fp_oe_by_test' % (s, c)][j]])

# Tabulka 2: průměrný podíl FP přes všech 20 kombinací W × N (Lilly), řazeno podle K1 + K2.
s = 'lilly'
fp = {c: np.mean([d['%s_%s_sig' % (s, c)] for d in R.values()], axis=0) for c in CTL}
oe = {c: np.nanmedian(np.array([d['%s_%s_fp_oe_by_test' % (s, c)] for d in R.values()]), axis=0) for c in ('K1', 'K2')}
d0 = next(iter(R.values()))
order = np.argsort(-(fp['K1'] + fp['K2']))
with open(OUT + 'simulace_top5.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['rank', 'pair', 'aspect', 'E_uniform_pct', 'E_longterm_pct', 'fp_K1', 'fp_K2', 'fp_K3', 'fp_K4',
                'typical_false_OE_K1', 'typical_false_OE_K2'])
    for r, j in enumerate(order[:5]):
        p, a = TESTS[j].split('|')
        w.writerow([r + 1, p, a, '%.3f' % (100 * d0['lilly_E1'][j]), '%.3f' % (100 * d0['lilly_E2'][j])]
                   + ['%.4f' % fp[c][j] for c in CTL] + ['%.3f' % oe['K1'][j], '%.3f' % oe['K2'][j]])
    # Bez astronomicky nemožných a geometricky vázaných kombinací (E2 = 0) je pořadí jiné; uvádíme i to.
    w.writerow([])
    w.writerow(['# varianta bez kombinací s E_longterm = 0'])
    k2order = [j for j in np.argsort(-fp['K2']) if d0['lilly_E2'][j] > 0][:5]
    for r, j in enumerate(k2order):
        p, a = TESTS[j].split('|')
        w.writerow([r + 1, p, a, '%.3f' % (100 * d0['lilly_E1'][j]), '%.3f' % (100 * d0['lilly_E2'][j])]
                   + ['%.4f' % fp[c][j] for c in CTL] + ['%.3f' % oe['K1'][j], '%.3f' % oe['K2'][j]])

with open(OUT + 'simulace_souhrn.txt', 'w') as f:
    if missing:
        f.write('CHYBÍ kombinace: %s\n' % missing)
    reps = None
    for line in open(OUT + 'provenance_simulace.txt') if os.path.exists(OUT + 'provenance_simulace.txt') else []:
        if line.startswith('reps'):
            reps = line.split(':')[1].strip()
    f.write('Opakování na kombinaci W × N: %s; testů na studii: 225 (Lilly) a 225 (8°)\n\n' % reps)
    for s in ('lilly', 'u8'):
        f.write('== škola %s: podíl falešně pozitivních testů (%%), řádky W, sloupce N ==\n' % s)
        for c in CTL:
            f.write('%s\n' % c)
            f.write('   W\\N ' + ' '.join('%7d' % N for N in NS) + '\n')
            for W in WS:
                v = [next((float(r['fp_rate']) for r in rows if r['W'] == W and r['N'] == N and r['school'] == s and r['control'] == c), np.nan) for N in NS]
                f.write('  %4d ' % W + ' '.join('%7.2f' % (100 * x) for x in v) + '\n')
        f.write('\n')
        for key, lab in (('share_studies_any_sig', 'studie s ≥1 p<0,05'), ('share_studies_any_bh', 'studie s ≥1 objevem po BH 5 %')):
            f.write('-- %s (%%) --\n' % lab)
            for c in CTL:
                f.write('%s\n' % c)
                for W in WS:
                    v = [next((float(r[key]) for r in rows if r['W'] == W and r['N'] == N and r['school'] == s and r['control'] == c), np.nan) for N in NS]
                    f.write('  %4d ' % W + ' '.join('%7.1f' % (100 * x) for x in v) + '\n')
        f.write('\n')
    # Kontrola K3 a H3
    for s in ('lilly', 'u8'):
        k3 = [float(r['fp_rate']) for r in rows if r['school'] == s and r['control'] == 'K3']
        k3t = [float(r['fp_rate_testable']) for r in rows if r['school'] == s and r['control'] == 'K3']
        k4 = [float(r['fp_rate']) for r in rows if r['school'] == s and r['control'] == 'K4']
        k4t = [float(r['fp_rate_testable']) for r in rows if r['school'] == s and r['control'] == 'K4']
        f.write('%s K3: rozsah %.2f–%.2f %% (testovatelné %.2f–%.2f %%); K4: %.2f–%.2f %% (testovatelné %.2f–%.2f %%)\n'
                % (s, 100 * min(k3), 100 * max(k3), 100 * min(k3t), 100 * max(k3t), 100 * min(k4), 100 * max(k4),
                   100 * min(k4t), 100 * max(k4t)))
    # Referenční hladina přesného testu: pravděpodobnost p < 0,05 při platné
    # nulové hypotéze s p0 = dlouhodobé E (K2), průměr přes 225 testů. Je pod 5 %
    # kvůli diskrétnosti; K3 u W = 200 (kde se K3 ≈ K2) na ni má sedět.
    from scipy import stats
    from simulace import binom_ml
    f.write('\nDosažitelná hladina minlike testu při p0 = E_longterm (průměr přes 225 testů; v závorce jen E > 0):\n')
    for s_ in ('lilly', 'u8'):
        E2 = d0['%s_E2' % s_]
        for N in NS:
            k = np.arange(N + 1)[None, :]
            pp = binom_ml(np.broadcast_to(k, (225, N + 1)), N, np.broadcast_to(E2[:, None], (225, N + 1)))
            size = (stats.binom.pmf(k, N, E2[:, None]) * (pp < 0.05)).sum(1)
            f.write('  %s N=%d: %.2f %% (%.2f %%)\n' % (s_, N, 100 * size.mean(), 100 * size[E2 > 0].mean()))
    # Přesná referenční hladina pro K3: pro 40 náhodných oken každé délky
    # spočítat P(p < 0,05) při p0 = E ve stejném okně (z ročních počtů D2) a
    # zprůměrovat. Pokud simulace nemá chybu, pozorovaný podíl K3 má sedět
    # v mezích Monte Carlo chyby. Okna s E = 0 dávají hladinu 0 (test nemůže
    # zamítnout), proto je u krátkých oken referenční hladina nižší.
    f.write('\nReferenční hladina K3 (40 náhodných oken na W, semínko 7) vs. pozorovaný podíl K3, Lilly:\n')
    yc = np.load(SIM + 'yearcounts_lilly.npy')
    ys = np.array(['%d-01-01T00:00' % y for y in range(1900, 2102)], dtype='datetime64[s]')
    hy = np.diff(((ys - D2_START) / np.timedelta64(1, 'h')).astype(np.int64)).astype(float)
    rng7 = np.random.default_rng(7)
    for W in WS:
        st = rng7.integers(1900, 2101 - W + 1, size=40) - 1900
        E3s = np.array([yc[a:a + W].sum(0).reshape(225) / hy[a:a + W].sum() for a in st])
        zero = (E3s == 0).mean()
        for N in NS:
            k = np.arange(N + 1)[None, :]
            sz = []
            for E3 in E3s:
                pp = binom_ml(np.broadcast_to(k, (225, N + 1)), N, np.broadcast_to(E3[:, None], (225, N + 1)))
                sz.append((stats.binom.pmf(k, N, E3[:, None]) * (pp < 0.05)).sum(1).mean())
            obs = next(float(r['fp_rate']) for r in rows if r['W'] == W and r['N'] == N and r['school'] == 'lilly' and r['control'] == 'K3') if (W, N) in R else np.nan
            f.write('  W=%3d N=%4d: reference %.2f %% (sd přes okna %.2f), pozorováno %.2f %%; testů s E=0 v okně %.1f %%\n'
                    % (W, N, 100 * np.mean(sz), 100 * np.std(sz), 100 * obs, 100 * zero))
    secs = sum(float(d['seconds']) for d in R.values())
    f.write('\nCPU čas simulace (součet přes kombinace): %.0f s\n' % secs)
print(open(OUT + 'simulace_souhrn.txt').read())
