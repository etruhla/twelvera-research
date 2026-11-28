"""Nezávislý přepočet 40 referenčních horoskopů ve Swiss Ephemeris.

Použití: python3 swisseph_check.py <adresář se soubory sepl_18.se1 a semo_18.se1>
Porovnává to, co kontroluje detektor (znamení, domy, osy, úhly aspektů), a k tomu
převod místního času na UTC přes zoneinfo, aby kontrola nestála na stejném převodu jako engine.
"""
import json, os, sys, datetime as dt, zoneinfo
import swisseph as swe

H = os.path.dirname(os.path.abspath(__file__))
swe.set_ephe_path(sys.argv[1])
B = json.load(open(os.path.join(H, '..', 'births.json')))
BODIES = dict(SUN=swe.SUN, MOON=swe.MOON, MERCURY=swe.MERCURY, VENUS=swe.VENUS, MARS=swe.MARS, JUPITER=swe.JUPITER,
              SATURN=swe.SATURN, URANUS=swe.URANUS, NEPTUNE=swe.NEPTUNE, PLUTO=swe.PLUTO)
SIGNS = 'ARIES TAURUS GEMINI CANCER LEO VIRGO LIBRA SCORPIO SAGITTARIUS CAPRICORN AQUARIUS PISCES'.split()
d = lambda a, b: abs((a - b + 180) % 360 - 180)
MOIETY = dict(SUN=8.5, MOON=6.25, MERCURY=3.5, VENUS=4, MARS=3.75, JUPITER=6, SATURN=5, URANUS=2.5, NEPTUNE=2.5, PLUTO=2.5, NORTH_NODE=2, ASC=5, MC=5)
TRAD = {'SUN', 'MOON', 'MERCURY', 'VENUS', 'MARS', 'JUPITER', 'SATURN'}
ASPECTS = dict(CONJUNCTION=0, SEXTILE=60, SQUARE=90, TRINE=120, OPPOSITION=180)
def house(lon, cusps):
    for i in range(12):
        a, b = cusps[i], cusps[(i + 1) % 12]
        if (lon - a) % 360 < (b - a) % 360: return i + 1
mx = dict(planets=0, moon=0, node_true=0, node_mean=0, asc=0, mc=0, cusps=0, orb=0); worst = {}
n = dict(asp_exp=0, asp_missing=[], asp_extra=[], utc=0, sign=0, sign_bad=[], house=0, house_bad=[], angle_sign=0, angle_bad=[], asp=0, charts=0, known=0)
for b in B:
    known = b['timeKnown']; ch = b['chart']['chart']; n['charts'] += 1
    if known:  # převod místního času nezávisle na enginu
        loc = dt.datetime.fromisoformat(b['localDate'] + 'T' + b['localTime']).replace(tzinfo=zoneinfo.ZoneInfo(b['timezone']))
        assert loc.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') == b['utc'], b['id']; n['utc'] += 1
    else:
        loc = dt.datetime.fromisoformat(b['localDate'] + 'T12:00').replace(tzinfo=zoneinfo.ZoneInfo(b['timezone']))
        assert loc.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') == b['utc'], b['id']
    t = dt.datetime.strptime(ch['utc'], '%Y-%m-%dT%H:%M:%SZ')
    _, jd = swe.utc_to_jd(t.year, t.month, t.day, t.hour, t.minute, t.second, swe.GREG_CAL)
    lon = {}
    for k, body in BODIES.items():
        xx, ret = swe.calc_ut(jd, body, swe.FLG_SWIEPH | swe.FLG_SPEED)
        assert not ret & swe.FLG_MOSEPH, 'chybí soubory efemerid'
        lon[k] = xx[0]; e = ch['positions'][k]
        key = 'moon' if k == 'MOON' else 'planets'; x = d(xx[0], e['longitude'])
        if x > mx[key]: mx[key] = x; worst[key] = (b['id'], k)
        if known or k != 'MOON':
            n['sign'] += 1
            if SIGNS[int(xx[0] // 30)] != e['sign']: n['sign_bad'].append((b['id'], k))
        assert (xx[3] < 0) == e['retrograde'], (b['id'], k)
    e = ch['positions']['NORTH_NODE']
    tn = swe.calc_ut(jd, swe.TRUE_NODE, swe.FLG_SWIEPH)[0][0]; mn = swe.calc_ut(jd, swe.MEAN_NODE, swe.FLG_SWIEPH)[0][0]
    mx['node_true'] = max(mx['node_true'], d(tn, e['longitude'])); mx['node_mean'] = max(mx['node_mean'], d(mn, e['longitude']))
    lon['NORTH_NODE'] = tn
    n['sign'] += 1
    if SIGNS[int(tn // 30)] != e['sign']: n['sign_bad'].append((b['id'], 'NORTH_NODE'))
    if known:
        n['known'] += 1
        cusps, ascmc = swe.houses(jd, ch['latitude'], ch['longitude'], b'P')
        mx['asc'] = max(mx['asc'], d(ascmc[0], ch['asc'])); mx['mc'] = max(mx['mc'], d(ascmc[1], ch['mc']))
        mx['cusps'] = max(mx['cusps'], max(d(a, c) for a, c in zip(cusps, ch['cusps'])))
        lon['ASC'], lon['MC'] = ascmc[0], ascmc[1]
        for k, v in (('ASC', ascmc[0]), ('MC', ascmc[1])):
            n['angle_sign'] += 1
            if SIGNS[int(v // 30)] != ch['positions'][k]['sign']: n['angle_bad'].append((b['id'], k))
        for k in list(BODIES) + ['NORTH_NODE']:
            n['house'] += 1
            if house(lon[k], cusps) != ch['positions'][k]['house']: n['house_bad'].append((b['id'], k, round(min(d(lon[k], c) for c in cusps), 3)))
    # opačný směr: aspekty spočítané z poloh Swiss Ephemeris podle pravidla orbů z přílohy C musí dát stejný seznam
    exp = set(); keys = [k for k in list(BODIES) + ['NORTH_NODE', 'ASC', 'MC'] if k in lon]
    for i, p in enumerate(keys):
        for q in keys[i + 1:]:
            if {p, q} == {'ASC', 'MC'}: continue
            lim = MOIETY[p] + MOIETY[q]
            if not (p in TRAD and q in TRAD): lim = min(lim, 6)
            for name, ang in ASPECTS.items():
                if abs(d(lon[p], lon[q]) - ang) <= lim: exp.add((frozenset((p, q)), name))
    got = {(frozenset((a['bodyA'], a['bodyB'])), a['type']) for a in b['chart']['aspects']}
    n['asp_exp'] += len(exp); n['asp_missing'] += [(b['id'], sorted(k[0]), k[1]) for k in exp - got]; n['asp_extra'] += [(b['id'], sorted(k[0]), k[1]) for k in got - exp]
    for a in b['chart']['aspects']:
        if a['bodyA'] in lon and a['bodyB'] in lon:
            n['asp'] += 1; x = abs(d(lon[a['bodyA']], lon[a['bodyB']]) - a['exactAngle']); mx['orb'] = max(mx['orb'], abs(x - a['orb']))
            assert x <= a['maxOrb'] + 0.01, (b['id'], a)
print('Swiss Ephemeris', swe.version, '| charts', n['charts'], '| known time', n['known'], '| local time to UTC agrees for all')
print('max difference, arcsec:', {k: round(v * 3600, 2) for k, v in mx.items() if k != 'orb'}, '| worst', worst)
print(f"signs of bodies: {n['sign'] - len(n['sign_bad'])}/{n['sign']} agree", n['sign_bad'])
print(f"signs of Ascendant and Midheaven: {n['angle_sign'] - len(n['angle_bad'])}/{n['angle_sign']} agree", n['angle_bad'])
print(f"houses: {n['house'] - len(n['house_bad'])}/{n['house']} agree", n['house_bad'])
print(f"aspects listed by the engine: {n['asp']}, all within the stated orb limit; max orb difference {mx['orb']:.4f} deg (engine orbs are rounded to 0.01)")
print(f"aspects recomputed from Swiss Ephemeris positions with the orb rule: {n['asp_exp']}; missing from the engine list: {n['asp_missing']}; listed by the engine only: {n['asp_extra']}")
