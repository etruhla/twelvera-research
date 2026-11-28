"""Kapitola 1.5.1 a 1.5.2: tabulky O/E se 95% CI z blokového bootstrapu po
rocích a podíl času v aspektu po dekádách. Vstup D1 (denní vzorek).

Výstupy:
  oe_vsechny_skoly.csv   3 školy × 2 sady aspektů × 45 dvojic × aspekty
  oe_lilly_engine_poradi.csv  citlivost: pravidlo prvního shodného aspektu jako engine
  oe_top20_lilly.csv     20 nejvýraznějších odchylek (Lilly, hlavní aspekty)
  dekady.csv             podíl dní v orbu po dekádách 1900–2099
  sun_mars_histogram.csv histogram úhlu Slunce–Mars po 1°
  oe_souhrn.txt          souhrnná čísla
"""
import numpy as np, csv
from spolecne import *

SEED = 20261125
NBOOT = 1000

t, lon, spd = load_d1()
yr = years_of_unix(t)
sep = separations(lon)  # 45 × n
n = sep.shape[1]
years = np.arange(1900, 2101)
yidx = yr - 1900
days = np.bincount(yidx, minlength=201).astype(float)
rng = np.random.default_rng(SEED)
# Blokový bootstrap: celé kalendářní roky s vracením; matice násobností 1000 × 201.
boot_idx = rng.integers(0, 201, size=(NBOOT, 201))
M = np.zeros((NBOOT, 201))
for r in range(NBOOT):
    M[r] = np.bincount(boot_idx[r], minlength=201)
den = M @ days

out = open(OUT + 'oe_vsechny_skoly.csv', 'w', newline='')
w = csv.writer(out)
w.writerow(['school', 'aspect_set', 'pair', 'aspect', 'exact_angle', 'orb_deg', 'O', 'O_ci_low', 'O_ci_high',
            'E_uniform', 'OE', 'OE_ci_low', 'OE_ci_high', 'E_formula'])
dec = open(OUT + 'dekady.csv', 'w', newline='')
wd = csv.writer(dec)
dec_starts = list(range(1900, 2100, 10))
wd.writerow(['school', 'aspect_set', 'pair', 'aspect', 'orb_deg'] + ['d%d' % y for y in dec_starts])

summary = []
tables = {}
for school in SCHOOLS:
    orbs = school_orbs(school)
    for setname, aset in (('major', MAJOR), ('all9', ALL9)):
        rules = ['nearest'] + (['engine'] if (school == 'lilly' and setname == 'all9') else [])
        for rule in rules:
            code = assign(sep, orbs, aset, rule)
            E = uniform_E(orbs, aset, rule)
            rows = []
            for i in range(45):
                for k in aset:
                    m = code[i] == k
                    cy = np.bincount(yidx[m], minlength=201).astype(float)
                    O = m.mean()
                    Ob = (M @ cy) / den
                    lo, hi = np.percentile(Ob, [2.5, 97.5])
                    Ef = orbs[i, k] / 180 if ANG[k] in (0, 180) else 2 * orbs[i, k] / 180
                    rows.append((school, setname, PAIR_NAMES[i], ASP[k], ANG[k], orbs[i, k], O, lo, hi, E[i, k],
                                 O / E[i, k], lo / E[i, k], hi / E[i, k], Ef))
                    if rule == 'nearest':
                        decv = [m[(yr >= y) & (yr < y + 10)].mean() for y in dec_starts]
                        wd.writerow([school, setname, PAIR_NAMES[i], ASP[k], orbs[i, k]] + ['%.4f' % v for v in decv])
            tables[(school, setname, rule)] = rows
            target = w if rule == 'nearest' else None
            if rule == 'engine':
                with open(OUT + 'oe_lilly_engine_poradi.csv', 'w', newline='') as fe:
                    we = csv.writer(fe)
                    we.writerow(['school', 'aspect_set', 'pair', 'aspect', 'exact_angle', 'orb_deg', 'O', 'O_ci_low',
                                 'O_ci_high', 'E_uniform', 'OE', 'OE_ci_low', 'OE_ci_high', 'E_formula'])
                    for r in rows:
                        we.writerow(list(r[:4]) + ['%g' % r[4], '%g' % r[5]] + ['%.6f' % v for v in r[6:]])
            else:
                for r in rows:
                    w.writerow(list(r[:4]) + ['%g' % r[4], '%g' % r[5]] + ['%.6f' % v for v in r[6:]])
            oe = np.array([r[10] for r in rows]); cl = np.array([r[11] for r in rows]); ch = np.array([r[12] for r in rows])
            outside = ((oe < 0.9) | (oe > 1.1)).sum()
            ci_out = ((ch < 0.9) | (cl > 1.1)).sum()
            ci_excl1 = ((ch < 1) | (cl > 1)).sum()
            summary.append('%-6s %-5s %-7s n=%3d  O/E mimo 0,9–1,1: %3d (%.1f %%)  CI celé mimo 0,9–1,1: %3d  CI bez 1: %3d  O=0: %d  O/E<0,5: %d  O/E>1,5: %d'
                           % (school, setname, rule, len(rows), outside, 100 * outside / len(rows), ci_out, ci_excl1,
                              (oe == 0).sum(), (oe < 0.5).sum(), (oe > 1.5).sum()))
out.close(); dec.close()


# Tabulka 1: 20 nejvýraznějších odchylek (Lilly, hlavní aspekty) podle |ln O/E|;
# O = 0 (astronomicky nemožný aspekt) se řadí nahoru, uvnitř podle E.
def cause(pair, aspect):
    a, b = pair.split('-')
    inner = {'MERCURY', 'VENUS'}
    slow = {'JUPITER', 'SATURN', 'URANUS', 'NEPTUNE', 'PLUTO'}
    if {a, b} <= {'SUN', 'MERCURY', 'VENUS'}:
        return 'geometric (elongation limit)'
    if a == 'SUN' and b in slow | {'MARS'}:
        return 'retrograde motion'
    if (a in inner or b in inner) and (a in slow | {'MARS'} or b in slow | {'MARS'}):
        return 'solar coupling (inner planet near Sun) + retrograde'
    if a in slow and b in slow:
        return 'long cycle (few synodic cycles in 200 y)'
    return 'other'


rows = tables[('lilly', 'major', 'nearest')]
key = lambda r: (-(np.inf if r[6] == 0 else abs(np.log(r[10]))), -r[9])
top = sorted(rows, key=key)[:20]
with open(OUT + 'oe_top20_lilly.csv', 'w', newline='') as f:
    wt = csv.writer(f)
    wt.writerow(['rank', 'pair', 'aspect', 'orb_deg', 'O_pct', 'O_ci_low_pct', 'O_ci_high_pct', 'E_pct', 'OE',
                 'OE_ci_low', 'OE_ci_high', 'cause_class'])
    for i, r in enumerate(top):
        wt.writerow([i + 1, r[2], r[3], '%g' % r[5], '%.3f' % (100 * r[6]), '%.3f' % (100 * r[7]), '%.3f' % (100 * r[8]),
                     '%.3f' % (100 * r[9]), '%.3f' % r[10], '%.3f' % r[11], '%.3f' % r[12], cause(r[2], r[3])])

pi = {p: i for i, p in enumerate(PAIR_NAMES)}
s = sep[pi['SUN-MARS']]
h, edges = np.histogram(s, bins=180, range=(0, 180))
with open(OUT + 'sun_mars_histogram.csv', 'w', newline='') as f:
    wh = csv.writer(f)
    wh.writerow(['bin_low_deg', 'bin_high_deg', 'days', 'fraction', 'uniform_fraction'])
    for i in range(180):
        wh.writerow([i, i + 1, h[i], '%.6f' % (h[i] / n), '%.6f' % (1 / 180)])

with open(OUT + 'oe_souhrn.txt', 'w') as f:
    f.write('D1: %d denních vzorků, %d–%d\n' % (n, yr.min(), yr.max()))
    f.write('Max. úhel SUN-MERCURY %.2f°, SUN-VENUS %.2f°, MERCURY-VENUS %.2f°\n' % (
        sep[pi['SUN-MERCURY']].max(), sep[pi['SUN-VENUS']].max(), sep[pi['MERCURY-VENUS']].max()))
    for b in ['MARS', 'JUPITER', 'SATURN', 'URANUS', 'NEPTUNE', 'PLUTO']:
        x = sep[pi['SUN-' + b]]
        f.write('SUN-%s: do 10° (konjunkce) %.2f %%, od 170° (opozice) %.2f %% (rovnoměrně 5,56 %%)\n'
                % (b, 100 * (x <= 10).mean(), 100 * (x >= 170).mean()))
    f.write('\nPočty kombinací (pravidlo nearest = nejbližší z aspektů v orbu; engine = první v pořadí enginu):\n')
    f.write('\n'.join(summary) + '\n')
    # Kontrola E: pro sady bez překryvu musí numerické E sedět se vzorcem.
    for (school, setname, rule), rr in tables.items():
        dev = max(abs(r[9] - r[13]) for r in rr)
        f.write('max |E_numer − E_vzorec| %s %s %s: %.2e\n' % (school, setname, rule, dev))
write_provenance('oe', {'seed_d1_times': 20261125, 'seed_bootstrap': SEED, 'n_boot': NBOOT})
print(open(OUT + 'oe_souhrn.txt').read())
