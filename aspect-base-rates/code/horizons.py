"""Kapitola 0.3 / 1.5.5: nezávislé ověření poloh proti JPL Horizons.

100 náhodných okamžiků z D1 (semínko 20261125), 10 těles. Dotaz na Horizons
API: EPHEM_TYPE=OBSERVER, CENTER='500@399' (geocentrum), QUANTITIES='31'
(ObsEcLon: „Observer-centered IAU76/80 ecliptic-of-date longitude … of the
target centers' apparent position, with light-time, gravitational deflection
of light, and stellar aberration“ — citace z hlavičky odpovědi), APPARENT=
AIRLESS, TIME_TYPE=UT, časy jako juliánské datum UT. Horizons bere UT před
rokem 1962 jako UT1, potom UTC; D1 jsou časy UTC, takže u starých dat se
projeví i rozdíl modelu ΔT/UT1 (u Luny 1 s ≈ 0,00015°).

Surové odpovědi se ukládají do DATA/horizons/, porovnání do horizons_porovnani.csv.
Bez sítě skript skončí chybou při stažení; vše ostatní je připravené.
"""
import os, time, csv
import numpy as np
import requests
from spolecne import *

SEED = 20261125
NPTS = 100
IDS = {'SUN': '10', 'MOON': '301', 'MERCURY': '199', 'VENUS': '299', 'MARS': '499', 'JUPITER': '599',
       'SATURN': '699', 'URANUS': '799', 'NEPTUNE': '899', 'PLUTO': '999'}
RAW = DATA + 'horizons/'
os.makedirs(RAW, exist_ok=True)

t, lon, spd = load_d1()
rng = np.random.default_rng(SEED)
idx = np.sort(rng.choice(len(t), NPTS, replace=False))
jd = t[idx] / 86400.0 + 2440587.5


def fetch(body):
    # Horizons vrátil z dlouhého TLIST jen prvních 80 časů; proto dávky po 50.
    return [fetch_part(body, k, jd[k:k + 50]) for k in range(0, NPTS, 50)]


def fetch_part(body, k, jd):
    fn = RAW + '%s_%03d.txt' % (body, k)
    if os.path.exists(fn):
        return open(fn).read()
    p = dict(format='text', COMMAND="'%s'" % IDS[body], OBJ_DATA="'NO'", MAKE_EPHEM="'YES'",
             EPHEM_TYPE="'OBSERVER'", CENTER="'500@399'", TLIST_TYPE="'JD'", TIME_TYPE="'UT'",
             TLIST=' '.join("'%.9f'" % x for x in jd), QUANTITIES="'31'", ANG_FORMAT="'DEG'",
             EXTRA_PREC="'YES'", CSV_FORMAT="'YES'", APPARENT="'AIRLESS'")
    r = requests.post('https://ssd.jpl.nasa.gov/api/horizons.api', data=p, timeout=120)
    r.raise_for_status()
    open(fn, 'w').write(r.text)
    time.sleep(1)
    return r.text


def parse(parts):
    out = []
    for txt in parts:
        body = txt.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()
        out += [float(l.split(',')[3]) for l in body]
    return np.array(out)


rows = []
worst = {}
for j, b in enumerate(B):
    ref = parse(fetch(b))
    assert len(ref) == NPTS, (b, len(ref))
    d = (lon[idx, j] - ref + 180.0) % 360.0 - 180.0
    worst[b] = np.abs(d).max()
    for i in range(NPTS):
        rows.append([b, '%.9f' % jd[i], np.datetime_as_string(np.datetime64(int(t[idx[i]] * 1000), 'ms'), unit='ms'),
                     '%.7f' % lon[idx[i], j], '%.7f' % ref[i], '%.7f' % d[i], '%.3f' % (3600 * d[i])])
with open(OUT + 'horizons_porovnani.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['body', 'jd_ut', 'utc', 'engine_lon_deg', 'horizons_lon_deg', 'diff_deg', 'diff_arcsec'])
    w.writerows(rows)
with open(OUT + 'horizons_souhrn.txt', 'w') as f:
    f.write('Horizons: %d okamžiků × 10 těles, QUANTITIES=31 (apparent, ecliptic of date), geocentrum, UT\n' % NPTS)
    for b in B:
        f.write('%-8s max |rozdíl| %.7f° (%.3f″)\n' % (b, worst[b], 3600 * worst[b]))
    f.write('celkové maximum %.7f° — cíl < 0,001°: %s\n' % (max(worst.values()), 'splněn' if max(worst.values()) < 0.001 else 'NESPLNĚN'))
write_provenance('horizons', {'seed': SEED, 'n_points': NPTS})
print(open(OUT + 'horizons_souhrn.txt').read())
