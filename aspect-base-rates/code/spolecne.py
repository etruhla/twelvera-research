"""Společné definice studie A: tělesa, dvojice, aspekty, orbové školy,
pravidlo přiřazení aspektu a načtení datasetů D1/D2.

Datasety vyrábí dočasný Go program (efemerida_a.go.txt) nad
astroengine/internal/ephem.Longitude (JPL DE442s přes go-orbitalis).
"""
import itertools, os, subprocess, datetime
import numpy as np

DATA = os.environ.get('STUDIE_A_DATA', '/tmp/claude-0/studie-a/')
OUT = os.path.dirname(os.path.abspath(__file__)) + '/'

B = ['SUN', 'MOON', 'MERCURY', 'VENUS', 'MARS', 'JUPITER', 'SATURN', 'URANUS', 'NEPTUNE', 'PLUTO']
BN = {'SUN': 'Sun', 'MOON': 'Moon', 'MERCURY': 'Mercury', 'VENUS': 'Venus', 'MARS': 'Mars',
      'JUPITER': 'Jupiter', 'SATURN': 'Saturn', 'URANUS': 'Uranus', 'NEPTUNE': 'Neptune', 'PLUTO': 'Pluto'}
PAIRS = list(itertools.combinations(range(10), 2))
PAIR_NAMES = ['%s-%s' % (B[a], B[b]) for a, b in PAIRS]

# Pořadí: nejdřív pět hlavních (ptolemaiovských), pak čtyři vedlejší.
ASP = ['CONJUNCTION', 'SEXTILE', 'SQUARE', 'TRINE', 'OPPOSITION',
       'SEMISEXTILE', 'SEMISQUARE', 'SESQUIQUADRATE', 'QUINCUNX']
ANG = np.array([0, 60, 90, 120, 180, 30, 45, 135, 150], float)
MAJOR = np.arange(5)
ALL9 = np.arange(9)
# Pořadí, ve kterém aspekty zkouší engine (astro.AspectSet + FindAspect bere
# první vyhovující, ne nejbližší); použito jen pro citlivostní variantu.
ENGINE_ORDER = [0, 4, 2, 3, 1, 5, 6, 7, 8]

# Moiety podle astro.Moiety (Lilly, Christian Astrology 1647, s. 107, poloviny
# orbů; Uran, Neptun a Pluto 2,5° jsou konvence enginu) a strop 6° pro dvojici
# s netradičním tělesem (astro.UntraditionalOrbCap).
MOIETY = {'SUN': 8.5, 'MOON': 6.25, 'MERCURY': 3.5, 'VENUS': 4.0, 'MARS': 3.75,
          'JUPITER': 6.0, 'SATURN': 5.0, 'URANUS': 2.5, 'NEPTUNE': 2.5, 'PLUTO': 2.5}
TRAD = set(B[:7])


def moiety_orb(a, b):
    o = MOIETY[B[a]] + MOIETY[B[b]]
    return o if (B[a] in TRAD and B[b] in TRAD) else min(o, 6.0)


def school_orbs(school):
    """Matice orbů 45 × 9 (dvojice × aspekt) pro školu."""
    o = np.zeros((45, 9))
    for i, (a, b) in enumerate(PAIRS):
        if school == 'lilly':
            # Engine (AspectsWithin) používá moietu i pro vedlejší aspekty.
            o[i, :] = moiety_orb(a, b)
        elif school == 'u8':
            o[i, :5], o[i, 5:] = 8.0, 2.0
        elif school == 'u3':
            o[i, :5], o[i, 5:] = 3.0, 1.0
    return o


SCHOOLS = ['lilly', 'u8', 'u3']
SCHOOL_LABEL = {'lilly': 'Lilly moiety', 'u8': 'uniform 8/2', 'u3': 'narrow 3/1'}


def assign(sep, orbs, aset, rule='nearest'):
    """Kód aspektu (index do ASP) pro úhly sep (45 × n), -1 = žádný.

    rule='nearest': z aspektů, jejichž okno úhel obsahuje, se vybere ten
    s nejmenší odchylkou od přesného úhlu (tak se řeší překryv oken u orbů
    nad 7,5° s vedlejšími aspekty). rule='engine': první vyhovující
    v pořadí enginu.
    """
    sep = np.asarray(sep)
    code = np.full(sep.shape, -1, np.int8)
    best = np.full(sep.shape, np.inf)
    order = aset if rule == 'nearest' else [k for k in ENGINE_ORDER if k in set(aset)]
    for k in order:
        d = np.abs(sep - ANG[k])
        ok = d <= orbs[:, k][:, None] if sep.ndim == 2 else d <= orbs[k]
        if rule == 'nearest':
            ok &= d < best
        else:
            ok &= code < 0
        code[ok] = k
        best = np.where(ok, d, best)
    return code


def uniform_E(orbs, aset, rule='nearest', n=1_800_000):
    """Rovnoměrné očekávání E (45 × 9) stejným pravidlem přiřazení na mřížce
    n rovnoměrně rozložených úhlů 0–180° (středy intervalů po 0,0001°).
    Rozdíl úhlových délek dvou nezávislých rovnoměrných délek je rovnoměrný
    na kružnici, takže nejkratší oblouk je rovnoměrný na 0–180°."""
    g = (np.arange(n) + 0.5) * (180.0 / n)
    E = np.zeros((45, 9))
    # Orby jsou po dvojicích různé jen u Lillyho; jedinečné řádky stačí spočítat jednou.
    uniq, inv = np.unique(orbs, axis=0, return_inverse=True)
    for u, row in enumerate(uniq):
        c = assign(g, row, aset, rule)
        for k in aset:
            E[inv.ravel() == u, k] = (c == k).mean()
    return E


def separations(lon):
    """lon: n × 10 → úhly nejkratšího oblouku 45 × n (0–180°)."""
    a = np.array([p[0] for p in PAIRS]); b = np.array([p[1] for p in PAIRS])
    d = np.abs((lon[:, a] - lon[:, b] + 180.0) % 360.0 - 180.0)
    return d.T


def load_d1():
    x = np.fromfile(DATA + 'd1.bin', '<f8').reshape(-1, 21)
    t = x[:, 0]
    return t, x[:, 1::2], x[:, 2::2]


D2_START = np.datetime64('1900-01-01T00:00', 's')


def load_d2(mmap=True):
    x = np.memmap(DATA + 'd2.bin', '<f8', 'r').reshape(-1, 20) if mmap else \
        np.fromfile(DATA + 'd2.bin', '<f8').reshape(-1, 20)
    return x[:, 0::2], x[:, 1::2]


def years_of_unix(t):
    return (np.datetime64('1970-01-01T00:00:00', 's') + t.astype('int64').astype('timedelta64[s]')).astype('datetime64[Y]').astype(int) + 1970


def provenance():
    root = os.path.abspath(OUT + '../..')
    try:
        commit = subprocess.check_output(['git', '-C', root, 'rev-parse', 'HEAD'], text=True).strip()
    except Exception:
        commit = 'unknown'
    ver = 'unknown'
    try:
        for line in open(root + '/api-server/go.mod'):
            if 'go-orbitalis' in line:
                ver = line.split()[-1]
    except Exception:
        pass
    return {'monorepo_commit': commit, 'go_orbitalis': ver,
            'run_utc': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}


def write_provenance(name, extra=None):
    p = provenance()
    if extra:
        p.update(extra)
    with open(OUT + 'provenance_%s.txt' % name, 'w') as f:
        for k, v in p.items():
            f.write('%s: %s\n' % (k, v))
