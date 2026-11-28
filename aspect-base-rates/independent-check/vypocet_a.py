"""Nezávislé přepočítání studie A bez našeho enginu.

Proč: engine i efemeridu go-orbitalis má Twelvera jako privátní kód, takže
recenzent by musel čísla studie A brát na víru. Tady se polohy počítají
veřejnou knihovnou Skyfield (Rhodes, ascl:1907.024) nad zveřejněnou
efemeridou JPL DE440s a aspekty se přiřazují vlastním kódem, který nesdílí
nic se skripty studie A (spolecne.py). Ze studie A se přebírají jen
vstupy: okamžiky vzorku D1 a definice orbů (Lilly, Christian Astrology,
1647, s. 107; Uran, Neptun a Pluto 2,5° a strop 6° jsou konvence studie).

Použití:
    python3 vypocet_a.py DE440S.bsp D1.bin VYSTUPNI_ADRESAR [OE_STUDIE_A.csv]

D1.bin: little-endian float64, řádek = unix čas + 10 × (délka, rychlost);
čte se jen sloupec času. Čtvrtý argument je tabulka oe_vsechny_skoly.csv
studie A, se kterou se výsledek porovná.
"""
import csv
import sys

import numpy as np
from skyfield.api import load
from skyfield.framelib import ecliptic_frame

BODIES = ['sun', 'moon', 'mercury', 'venus', 'mars barycenter', 'jupiter barycenter',
          'saturn barycenter', 'uranus barycenter', 'neptune barycenter', 'pluto barycenter']
NAMES = ['SUN', 'MOON', 'MERCURY', 'VENUS', 'MARS', 'JUPITER', 'SATURN', 'URANUS', 'NEPTUNE', 'PLUTO']
ASPECTS = [('CONJUNCTION', 0), ('SEXTILE', 60), ('SQUARE', 90), ('TRINE', 120), ('OPPOSITION', 180),
           ('SEMISEXTILE', 30), ('SEMISQUARE', 45), ('SESQUIQUADRATE', 135), ('QUINCUNX', 150)]
HALF_ORB = {'SUN': 8.5, 'MOON': 6.25, 'MERCURY': 3.5, 'VENUS': 4.0, 'MARS': 3.75,
            'JUPITER': 6.0, 'SATURN': 5.0, 'URANUS': 2.5, 'NEPTUNE': 2.5, 'PLUTO': 2.5}
MODERN = {'URANUS', 'NEPTUNE', 'PLUTO'}


def orb(school, a, b, aspect_index):
    minor = aspect_index >= 5
    if school == 'lilly':
        o = HALF_ORB[a] + HALF_ORB[b]
        return min(o, 6.0) if (a in MODERN or b in MODERN) else o
    if school == 'u8':
        return 2.0 if minor else 8.0
    return 1.0 if minor else 3.0


def longitudes(eph_path, unix):
    ts = load.timescale()
    eph = load(eph_path)
    earth = eph['earth']
    # Unixový čas přestupné sekundy nepočítá, kdežto ts.utc(1970, …, sekundy)
    # by je přičetl (po roce 2017 o 27 s). Proto se čas rozloží na kalendářní
    # den a sekundy dne; ΔT si Skyfield dopočítá sám (vlastní tabulka IERS).
    days = np.floor(unix / 86400.0)
    dt = np.datetime64('1970-01-01', 'D') + days.astype('int64').astype('timedelta64[D]')
    y = dt.astype('datetime64[Y]').astype(int) + 1970
    m = dt.astype('datetime64[M]').astype(int) % 12 + 1
    d = (dt - dt.astype('datetime64[M]')).astype(int) + 1
    t = ts.utc(y, m, d, 0, 0, unix - days * 86400.0)
    out = np.zeros((len(unix), 10))
    for j, name in enumerate(BODIES):
        app = earth.at(t).observe(eph[name]).apparent()
        _, lon, _ = app.frame_latlon(ecliptic_frame)
        out[:, j] = lon.degrees % 360.0
    return out


def classify(sep, school, a, b, aspect_set):
    """Index aspektu pro každý úhel; při překryvu oken vyhraje nejbližší přesný úhel."""
    best = np.full(sep.shape, np.inf)
    code = np.full(sep.shape, -1)
    for k in aspect_set:
        dev = np.abs(sep - ASPECTS[k][1])
        hit = (dev <= orb(school, a, b, k)) & (dev < best)
        code = np.where(hit, k, code)
        best = np.where(hit, dev, best)
    return code


def oe_rows(lon):
    """Tabulka O/E pro všechny školy a sady; E stejným pravidlem na jemné mřížce úhlů 0–180°."""
    grid = (np.arange(1_800_000) + 0.5) * 1e-4
    rows = []
    for school in ['lilly', 'u8', 'u3']:
        for set_name, aspect_set in [('major', range(5)), ('all9', range(9))]:
            for i in range(10):
                for j in range(i + 1, 10):
                    a, b = NAMES[i], NAMES[j]
                    sep = np.abs((lon[:, i] - lon[:, j] + 180.0) % 360.0 - 180.0)
                    c = classify(sep, school, a, b, aspect_set)
                    cg = classify(grid, school, a, b, aspect_set)
                    for k in aspect_set:
                        O = float((c == k).mean())
                        E = float((cg == k).mean())
                        rows.append([school, set_name, f'{a}-{b}', ASPECTS[k][0], O, E, O / E if E else ''])
    return rows


def write_rows(rows, path):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['school', 'aspect_set', 'pair', 'aspect', 'O', 'E', 'OE'])
        w.writerows(rows)


def main():
    eph_path, d1_path, out_dir = sys.argv[1:4]
    unix = np.fromfile(d1_path, '<f8').reshape(-1, 21)[:, 0]
    lon = longitudes(eph_path, unix)
    np.save(out_dir + '/polohy_skyfield.npy', lon)
    rows = oe_rows(lon)
    write_rows(rows, out_dir + '/oe_skyfield.csv')
    if len(sys.argv) > 4:
        compare(lon, d1_path, rows, sys.argv[4], out_dir, 'skyfield')


def compare(lon, d1_path, rows, oe_path, out_dir, tag):
    engine_lon = np.fromfile(d1_path, '<f8').reshape(-1, 21)[:, 1::2]
    diff = np.abs((lon - engine_lon + 180.0) % 360.0 - 180.0)
    ref = {}
    with open(oe_path) as f:
        for r in csv.DictReader(f):
            aset = 'all9' if r['aspect_set'] != 'major' else 'major'
            ref[(r['school'], aset, r['pair'], r['aspect'])] = r
    lines = ['Polohy %s proti enginu (D1, %d okamžiků × 10 těles):' % (tag, len(lon))]
    for j, n in enumerate(NAMES):
        lines.append('  %-8s max %.6f°  medián %.7f°' % (n, diff[:, j].max(), np.median(diff[:, j])))
    lines.append('  celkem max %.6f° (%.2f″)' % (diff.max(), diff.max() * 3600))
    lines.append('')
    for school in ['lilly', 'u8', 'u3']:
        for set_name in ['major', 'all9']:
            sel = [r for r in rows if r[0] == school and r[1] == set_name]
            dO, dOE, out_own, out_ref, flips, missing = [], [], 0, 0, 0, 0
            for r in sel:
                q = ref.get((r[0], r[1], r[2], r[3]))
                if q is None:
                    missing += 1
                    continue
                dO.append(abs(r[4] - float(q['O'])))
                own_out = r[6] != '' and not (0.9 <= r[6] <= 1.1)
                ref_out = q['OE'] != '' and not (0.9 <= float(q['OE']) <= 1.1)
                out_own += own_out
                out_ref += ref_out
                flips += own_out != ref_out
                if r[6] != '' and q['OE'] != '':
                    dOE.append(abs(r[6] - float(q['OE'])))
            lines.append('%s/%s: kombinací %d, chybí ve studii A %d; max |ΔO| %.6f (podíl času), max |ΔO/E| %.5f; '
                         'mimo 0,9–1,1: %s %d, studie A %d, jinak zařazených %d'
                         % (school, set_name, len(sel), missing, max(dO), max(dOE), tag, out_own, out_ref, flips))
    text = '\n'.join(lines) + '\n'
    open('%s/porovnani_a_%s.txt' % (out_dir, tag), 'w').write(text)
    print(text)


if __name__ == '__main__':
    main()
