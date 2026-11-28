"""Vyrobí tables.md pro rukopis studie A z výstupních CSV o složku výš a zkontroluje čísla, která
jsou v textu rukopisu opsaná ručně. Spuštění: python3 tables.py"""
import csv, os, re
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, '..')
rows = lambda f: list(csv.DictReader(l for l in open(os.path.join(P, f), encoding='utf-8') if l.strip() and not l.startswith('#')))
BODY = {'SUN': 'Sun', 'MOON': 'Moon', 'MERCURY': 'Mercury', 'VENUS': 'Venus', 'MARS': 'Mars', 'JUPITER': 'Jupiter', 'SATURN': 'Saturn', 'URANUS': 'Uranus', 'NEPTUNE': 'Neptune', 'PLUTO': 'Pluto'}
pair = lambda p: '–'.join(BODY[x] for x in p.split('-'))
f = lambda x, d=2: f'{float(x):.{d}f}'
out = []
# Tabulka 1: počty kombinací mimo pásmo
oe = rows('oe_vsechny_skoly.csv')
LAB = {'lilly': 'Moiety orbs', 'u8': 'Uniform 8° (2° minor)', 'u3': 'Narrow 3° (1° minor)'}
t = ['| Orb convention | Aspect set | Combinations | O/E outside 0.9–1.1 | Whole 95% interval outside 0.9–1.1 | Never observed (O = 0) |', '| --- | --- | ---: | ---: | ---: | ---: |']
CNT = {}
for s in ('lilly', 'u8', 'u3'):
    for a, al in (('major', 'Five major'), ('all9', 'All nine')):
        r = [x for x in oe if x['school'] == s and x['aspect_set'] == a]
        o = [x for x in r if not 0.9 <= float(x['OE']) <= 1.1]
        w = [x for x in r if float(x['OE_ci_high']) < 0.9 or float(x['OE_ci_low']) > 1.1]
        z = [x for x in r if float(x['O']) == 0]
        CNT[s, a] = (len(r), len(o), len(w), len(z))
        t.append(f'| {LAB[s]} | {al} | {len(r)} | {len(o)} ({100*len(o)/len(r):.1f}%) | {len(w)} | {len(z)} |')
out.append(('Table 1. Pair-and-aspect combinations whose observed share of time in orb differs from the uniform expectation, 1900–2100', 'O = observed share of 73,414 daily samples in orb; E = share expected if the angular separation were uniformly distributed; intervals from a block bootstrap over calendar years.', t))
# Tabulka 2: dvacet největších odchylek
CAUSE = {'geometric (elongation limit)': 'Elongation limit', 'long cycle (few synodic cycles in 200 y)': 'Long cycle', 'retrograde motion': 'Retrograde motion', 'solar coupling (inner planet near Sun) + retrograde': 'Retrograde motion, inner planet near the Sun'}
t = ['| Pair | Aspect | Orb (degrees) | Observed (% of days) | Expected, uniform (% of days) | O/E (95% interval) | Cause |', '| --- | --- | ---: | ---: | ---: | ---: | --- |']
# Meze intervalu se berou z plné tabulky, ne ze zaokrouhleného výpisu top 20, jinak se s tabulkou S5 rozejdou o setinu.
FULL = {(x['pair'], x['aspect']): x for x in rows('oe_vsechny_skoly.csv') if x['school'] == 'lilly' and x['aspect_set'] == 'major'}
for x in rows('oe_top20_lilly.csv'):
    y = FULL[x['pair'], x['aspect']]
    ci = '–' if float(x['O_pct']) == 0 else f"({f(y['OE_ci_low'])}–{f(y['OE_ci_high'])})"
    t.append(f"| {pair(x['pair'])} | {x['aspect'].capitalize()} | {float(x['orb_deg']):g} | {f(x['O_pct'])} | {f(x['E_pct'])} | {f(x['OE'])} {ci} | {CAUSE[x['cause_class']]} |")
out.append(('Table 2. The twenty largest departures from the uniform expectation, moiety orbs, major aspects', 'Ranked by the absolute logarithm of O/E; combinations that never occurred come first. Intervals for the Neptune–Pluto pair understate the uncertainty because the period covers less than one cycle of the pair.', t))
# Tabulka 3: falešně pozitivní testy
sim = {(int(x['W']), int(x['N']), x['school'], x['control']): x for x in rows('simulace_souhrn.csv')}
NAME = {'K1': 'K1 uniform expectation', 'K2': 'K2 long-term empirical rate', 'K3': 'K3 same-window empirical rate', 'K4': 'K4 shuffled components'}
def fp_table(school):
    t = ['| Baseline | Window (years) | N = 100 | N = 300 | N = 1,000 | N = 3,000 |', '| --- | ---: | ---: | ---: | ---: | ---: |']
    for k in ('K1', 'K2', 'K3', 'K4'):
        for w in (10, 20, 40, 80, 200):
            t.append(f'| {NAME[k]} | {w} | ' + ' | '.join(f"{100*float(sim[w, n, school, k]['fp_rate']):.1f}" for n in (100, 300, 1000, 3000)) + ' |')
    return t
out.append(('Table 3. Share of tests with p < .05 in simulated studies with no effect (per cent), moiety orbs', 'Each cell is based on 2,000 simulated studies with 225 tests each. N = number of births per study; window = length of the range of birth years. The nominal level is 5%.', fp_table('lilly')))
# Tabulka 4: nejnebezpečnější kombinace
t = ['| Pair and aspect | Expected, uniform (% of days) | Long-term rate, 1900–2100 (% of days) | K1 | K2 | K3 | K4 |', '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
top = [l for l in open(os.path.join(P, 'simulace_top5.csv'), encoding='utf-8').read().split('\n\n')[0].split('\n')]
for x in csv.DictReader(top):
    t.append(f"| {pair(x['pair'])} {x['aspect'].lower()} | {f(x['E_uniform_pct'])} | {f(x['E_longterm_pct'])} | " + ' | '.join(f"{100*float(x['fp_' + k]):.1f}" for k in ('K1', 'K2', 'K3', 'K4')) + ' |')
out.append(('Table 4. The five combinations with the highest combined rejection rate under the uniform and long-term baselines', 'Combinations are ranked by the sum of columns K1 and K2. Columns K1–K4 give the share of simulated studies in which the test of this combination had p < .05 (per cent), averaged over the 20 combinations of window length and sample size; moiety orbs.', t))
# Tabulka 5: epizody
ep = {(x['pair'], x['aspect']): x for x in rows('epizody_souhrn.csv')}
t = ['| Pair and aspect | Orb (degrees) | Episodes | Median length (days) | 90th percentile (days) | Merged episodes: median / 90th percentile (days) | Merged episodes with three or more exact passes |', '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
for p, a in [('SUN-MOON', 'CONJUNCTION'), ('MOON-SATURN', 'SQUARE'), ('SUN-SATURN', 'CONJUNCTION'), ('SUN-MARS', 'CONJUNCTION'), ('JUPITER-SATURN', 'CONJUNCTION'), ('JUPITER-SATURN', 'SQUARE'), ('SATURN-PLUTO', 'SQUARE'), ('URANUS-NEPTUNE', 'SQUARE')]:
    x = ep[p, a]; mer = float(x['merge_gap_days']) > 0
    t.append(f"| {pair(p)} {a.lower()} | {float(x['orb_deg']):g} | {x['episodes']} | {f(x['median_days'], 1)} | {f(x['p90_days'], 1)} | " + (f"{f(x['merged_median_days'], 1)} / {f(x['merged_p90_days'], 1)} (n = {x['merged_episodes']})" if mer else '–') + f" | {100*float(x['merged_share_3plus_passes']):.0f}% |")
out.append(('Table 5. Length of stay within orb for selected pairs, moiety orbs, 1900–2100', 'An episode runs from entry into the orb to exit. For pairs without the Sun or Moon, consecutive episodes on the same side of the exact angle separated by less than one year or half the mean synodic period are also reported merged; the merging threshold is a heuristic.', t))
# Doplňkové tabulky
S = [('Table S1. Share of tests with p < .05 in simulated studies with no effect (per cent), uniform 8° orb', 'As Table 3, with a uniform orb of 8° for all pairs.', fp_table('u8'))]
def studies(col, title, note):
    t = ['| Baseline | Window (years) | N = 100 | N = 300 | N = 1,000 | N = 3,000 |', '| --- | ---: | ---: | ---: | ---: | ---: |']
    for k in ('K1', 'K2', 'K3', 'K4'):
        for w in (10, 20, 40, 80, 200):
            t.append(f'| {NAME[k]} | {w} | ' + ' | '.join(f"{100*float(sim[w, n, 'lilly', k][col]):.1f}" for n in (100, 300, 1000, 3000)) + ' |')
    return (title, note, t)
S.append(studies('share_studies_any_sig', 'Table S2. Simulated studies with at least one of 225 tests at p < .05 (per cent), moiety orbs', 'No correction for multiple testing.'))
S.append(studies('share_studies_any_bh', 'Table S3. Simulated studies with at least one discovery after the Benjamini–Hochberg procedure at 5% (per cent), moiety orbs', 'The procedure was applied to the 225 tests of each study.'))
t = ['| Body | Largest absolute difference (degrees) | Largest absolute difference (arcseconds) |', '| --- | ---: | ---: |']
hz = {}
for x in rows('horizons_porovnani.csv'): hz[x['body']] = max(hz.get(x['body'], 0), abs(float(x['diff_deg'])))
for b in BODY: t.append(f'| {BODY[b]} | {hz[b]:.7f} | {hz[b]*3600:.3f} |')
S.append(('Table S4. Engine longitudes against JPL Horizons at 100 random instants', 'Apparent geocentric ecliptic longitude of date. Horizons reports DE441 as its source; the engine uses DE442s.', t))
t = ['| Pair | Aspect | Orb (degrees) | Observed (% of days) | Expected, uniform (% of days) | O/E | 95% interval of O/E |', '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
for x in oe:
    if x['school'] == 'lilly' and x['aspect_set'] == 'major':
        t.append(f"| {pair(x['pair'])} | {x['aspect'].capitalize()} | {float(x['orb_deg']):g} | {100*float(x['O']):.2f} | {100*float(x['E_uniform']):.2f} | {f(x['OE'])} | {f(x['OE_ci_low'])}–{f(x['OE_ci_high'])} |")
S.append(('Table S5. Observed and expected share of time in orb for all 225 combinations, moiety orbs, major aspects', 'Intervals from a block bootstrap over calendar years; for pairs of slow planets they understate the uncertainty.', t))
k4 = {(int(x['W']), int(x['N']), x['variant']): 100 * float(x['fp_rate']) for x in rows('simulace_k4.csv')}
t = ['| Window (years) | Sample size | K4: own sample, Fisher exact test | K4i: independent sample, Fisher exact test | K4p: own sample, Monte Carlo test | K3 same-window rate (main simulation) |', '| ---: | ---: | ---: | ---: | ---: | ---: |']
for w in (10, 20, 40, 80, 200):
    for n in (100, 300):
        t.append(f"| {w} | {n} | {k4[w, n, 'K4']:.1f} | {k4[w, n, 'K4i']:.1f} | {k4[w, n, 'K4p']:.1f} | {100*float(sim[w, n, 'lilly', 'K3']['fp_rate']):.1f} |")
S.append(('Table S6. Share of tests with p < .05 for three variants of the shuffled control (per cent), moiety orbs', 'Follow-up simulation, 1,000 studies with no effect per row, 225 tests each. The control of K4 and K4i has ten times the size of the sample; K4p uses 199 shuffled copies of the sample and measures distance from the mean of all 200 counts.', t))
rng = lambda v: (round(min(k4[w, n, v] for w in (10, 20, 40, 80, 200) for n in (100, 300)), 1), round(max(k4[w, n, v] for w in (10, 20, 40, 80, 200) for n in (100, 300)), 1))
assert (rng('K4'), rng('K4i'), rng('K4p')) == ((1.9, 3.1), (4.6, 5.4), (2.9, 3.6)), (rng('K4'), rng('K4i'), rng('K4p'))
assert (round(min(k4[w, 300, 'K4i'] for w in (10, 20, 40, 80, 200)), 1), round(max(k4[w, 300, 'K4i'] for w in (10, 20, 40, 80, 200)), 1)) == (5.1, 5.4)
with open(os.path.join(H, 'tables.md'), 'w', encoding='utf-8') as fh:
    for title, note, t in out + S: fh.write(f'## {title}\n\n{note}\n\n' + '\n'.join(t) + '\n\n')
# Kontrola čísel opsaných v textu
m = open(os.path.join(H, 'manuscript.md'), encoding='utf-8').read() if os.path.exists(os.path.join(H, 'manuscript.md')) else ''
assert CNT['lilly', 'major'] == (225, 57, 33, 13) and CNT['u8', 'major'][1] == 56 and CNT['u3', 'major'][1] == 63 and CNT['lilly', 'all9'][1] == 103, CNT
fp = lambda w, n, k, s='lilly': round(100 * float(sim[w, n, s, k]['fp_rate']), 1)
assert (fp(10, 300, 'K1'), fp(20, 300, 'K1'), fp(10, 300, 'K2'), fp(20, 300, 'K2')) == (33.0, 26.2, 22.4, 15.4), 'N=300'
assert (fp(10, 3000, 'K1'), fp(10, 3000, 'K2'), fp(200, 3000, 'K2'), fp(200, 100, 'K2')) == (53.0, 40.2, 4.6, 3.7)
k3 = [fp(w, n, 'K3') for w in (10, 20, 40, 80, 200) for n in (100, 300, 1000, 3000)]; k4 = [fp(w, n, 'K4') for w in (10, 20, 40, 80, 200) for n in (100, 300, 1000, 3000)]
assert (min(k3), max(k3), min(k4), max(k4)) == (3.4, 4.5, 1.9, 3.4), (min(k3), max(k3), min(k4), max(k4))
assert max(hz.values()) < 0.000122
print('tables.md', len(out), '+', len(S), 'tabulek; kontroly prošly; K3 v 4–6 %:', sum(1 for v in [100 * float(sim[w, n, 'lilly', 'K3']['fp_rate']) for w in (10, 20, 40, 80, 200) for n in (100, 300, 1000, 3000)] if 4 <= v <= 6))
