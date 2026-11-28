"""Kapitola 1.5.3: simulace studií bez skutečného účinku.

Každá virtuální studie: okno W let (začátek celé číslo roku, rovnoměrně tak,
aby okno leželo v 1900–2100), N časů narození rovnoměrně ze spojitého času
okna, polohy z D2 kubickou Hermitovou interpolací mezi celými hodinami
(používá délku i rychlost, takže Luna se interpoluje přes rychlost; u ostatních
těles je to zpřesnění lineární interpolace). Pro 225 testů (45 dvojic × 5
hlavních aspektů) a školy Lilly a jednotný 8° se počet členů v aspektu testuje
proti čtyřem kontrolám:

  K1 naivní            rovnoměrné E (stejné pravidlo přiřazení, viz spolecne.uniform_E)
  K2 dlouhodobá         podíl hodin v aspektu v D2 1900–2100
  K3 stejné okno        podíl hodin v aspektu v D2 ve stejném okně let
  K4 promíchání         kontrola 10·N z vlastního vzorku: rok, den v roce a čas
                        dne se promíchají nezávisle (10 nezávislých permutací),
                        test Fisher mezi vzorkem a kontrolou

Testy jsou přesné a oboustranné metodou „minlike“ (stejně jako
scipy.stats.binomtest a fisher_exact): binomický pro K1–K3, Fisher pro K4.
Pro srovnání se ukládá i konzervativnější zdvojený chvost (central) a jeho
dosažitelná hladina α* (pravděpodobnost p < 0,05 při platné nulové hypotéze).

Použití: python3 simulace.py [REPS] [PROCESY]
"""
import sys, time, csv, os
import numpy as np
from scipy import stats
from scipy.special import gammaln, xlogy, xlog1py
from multiprocessing import Pool
from spolecne import *

SEED = 20261125
REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
NPROC = int(sys.argv[2]) if len(sys.argv) > 2 else 3
WS = [10, 20, 40, 80, 200]
NS = [100, 300, 1000, 3000]
SIM_SCHOOLS = ['lilly', 'u8']
ALPHA = 0.05
TMP = DATA + os.environ.get('SIM_DIR', 'sim/')

LON = SPD = None
H = None
YEAR_START = None  # hodinový index 1. 1. roku 1900…2101


def init():
    global LON, SPD, H, YEAR_START
    LON, SPD = load_d2(mmap=True)
    H = LON.shape[0]
    ys = np.array(['%d-01-01T00:00' % y for y in range(1900, 2102)], dtype='datetime64[s]')
    YEAR_START = ((ys - D2_START) / np.timedelta64(1, 'h')).astype(np.int64)


def interp(u):
    """Délky 10 těles v časech u (hodiny od 1900-01-01T00 UTC), n × 10."""
    h = np.floor(u).astype(np.int64)
    f = (u - h)[:, None]
    L0 = LON[h]; L1 = LON[h + 1]
    V0 = SPD[h]; V1 = SPD[h + 1]
    dt = 1.0 / 24.0
    d = (L1 - L0 + 180.0) % 360.0 - 180.0
    f2 = f * f; f3 = f2 * f
    p = L0 + (f3 - 2 * f2 + f) * dt * V0 + (-2 * f3 + 3 * f2) * d + (f3 - f2) * dt * V1
    return p % 360.0


def year_counts(orbs):
    """Počet hodin D2 v každém hlavním aspektu po kalendářních letech: 201 × 45 × 5."""
    out = np.zeros((201, 45, 5))
    for y in range(201):
        a, b = YEAR_START[y], YEAR_START[y + 1]
        s = separations(np.asarray(LON[a:b]))
        c = assign(s, orbs, MAJOR)
        for k in range(5):
            out[y, :, k] = (c == k).sum(1)
    return out


def counts_for(u, study, nstud, orbs):
    s = separations(interp(u))
    c = assign(s, orbs, MAJOR).astype(np.int64)  # 45 × n
    idx = study[None, :] * 270 + np.arange(45)[:, None] * 6 + (c + 1)
    return np.bincount(idx.ravel(), minlength=nstud * 270).reshape(nstud, 45, 6)[:, :, 1:].reshape(nstud, 225)


def shuffled(u, rng, mult):
    """Kontrola z promíchání složek data: rok, den v roce a čas dne zvlášť."""
    yi = np.searchsorted(YEAR_START, u, side='right') - 1
    off = u - YEAR_START[yi]
    doy = np.floor(off / 24.0).astype(np.int64)
    tod = off - 24.0 * doy
    n = len(u)
    out = []
    for _ in range(mult):
        y = yi[rng.permutation(n)]; d = doy[rng.permutation(n)]; t = tod[rng.permutation(n)]
        ylen = (YEAR_START[y + 1] - YEAR_START[y]) // 24
        # 366. den v nepřestupném roce nemá kam padnout; přesune se na poslední den.
        d = np.minimum(d, ylen - 1)
        out.append(YEAR_START[y] + 24.0 * d + t)
    # Poslední hodina D2 nemá následníka pro interpolaci; posun je pod hodinu.
    return np.minimum(np.concatenate(out), H - 1 - 1e-6)


def minlike(k, pmf, cdf, sf, lo, hi, mode):
    """Oboustranná přesná p-hodnota metodou „minlike“ (jako scipy.binomtest
    a fisher_exact): součet pravděpodobností výsledků, které nejsou
    pravděpodobnější než pozorovaný. Hranice na druhé straně módu se hledá
    vektorovou bisekcí, protože rozdělení je unimodální."""
    k = np.asarray(k, np.int64)
    shape = np.broadcast_shapes(k.shape, np.shape(lo), np.shape(hi), np.shape(mode))
    k, lo, hi, mode = [np.broadcast_to(np.asarray(v, np.int64), shape) for v in (k, lo, hi, mode)]
    # pmf je tu logaritmus pravděpodobnosti (rychlejší přes gammaln než stats.*.pmf).
    thr = pmf(k) + np.log1p(1e-7)
    below = k < mode
    # pod módem: nejmenší j v [mode, hi] s pmf(j) <= thr (jinak hi+1)
    a = mode.copy(); b = hi + 1
    # nad módem: nejmenší j v [lo, mode] s pmf(j) > thr; hranice je j-1
    c = lo.copy(); d = mode.copy()
    for _ in range(int(np.ceil(np.log2(max(2, int(hi.max()) + 2)))) + 1):
        m1 = (a + b) // 2
        ok = pmf(np.minimum(m1, hi)) <= thr
        act = a < b
        b = np.where(act & ok, m1, b); a = np.where(act & ~ok, m1 + 1, a)
        m2 = (c + d) // 2
        ok2 = pmf(m2) > thr
        act2 = c < d
        d = np.where(act2 & ok2, m2, d); c = np.where(act2 & ~ok2, m2 + 1, c)
    p_below = cdf(k) + sf(a - 1)
    p_above = sf(k - 1) + cdf(c - 1)
    p = np.where(below, p_below, np.where(k > mode, p_above, 1.0))
    return np.minimum(1.0, p)


def binom_ml(k, n, p0):
    p0 = np.broadcast_to(p0, np.shape(k))
    mode = np.minimum(np.floor((n + 1) * p0), n).astype(np.int64)
    lc = gammaln(n + 1)
    lp = lambda j: lc - gammaln(j + 1) - gammaln(n - j + 1) + xlogy(j, p0) + xlog1py(n - j, -p0)
    return minlike(k, lp, lambda j: stats.binom.cdf(j, n, p0),
                   lambda j: stats.binom.sf(j, n, p0), 0, n, mode)


def fisher_ml(k, n, c, m):
    """Fisher exact (minlike) pro 2×2: k z n ve vzorku, c z m v kontrole."""
    tot = k + c
    M = n + m
    lo = np.maximum(0, n - (M - tot)); hi = np.minimum(tot, n)
    mode = np.floor((n + 1) * (tot + 1) / (M + 2)).astype(np.int64)
    mode = np.clip(mode, lo, hi)
    lcomb = lambda a, b: gammaln(a + 1) - gammaln(b + 1) - gammaln(a - b + 1)
    base = lcomb(M, n)
    lp = lambda j: lcomb(tot, j) + lcomb(M - tot, n - j) - base
    return minlike(k, lp, lambda j: stats.hypergeom.cdf(j, M, tot, n),
                   lambda j: stats.hypergeom.sf(j, M, tot, n), lo, hi, mode)


def binom_p(k, n, p0):
    lo = stats.binom.cdf(k, n, p0)
    hi = stats.binom.sf(k - 1, n, p0)
    return np.minimum(1.0, 2 * np.minimum(lo, hi))


def binom_size(n, p0):
    """Dosažitelná hladina α* přesného testu při nulové hypotéze."""
    p0 = np.asarray(p0, float)
    kl = stats.binom.ppf(ALPHA / 2, n, p0)
    lower = np.where(kl >= 1, stats.binom.cdf(kl - 1, n, p0), 0.0)
    ku = stats.binom.isf(ALPHA / 2, n, p0)
    upper = stats.binom.sf(ku, n, p0)
    a = lower + upper
    return np.where((p0 <= 0) | (p0 >= 1), 0.0, a)


def fisher_p(k, n, c, m):
    """Přesný test 2×2 (k z n ve vzorku, c z m v kontrole), zdvojený chvost."""
    tot = k + c
    lo = stats.hypergeom.cdf(k, n + m, tot, n)
    hi = stats.hypergeom.sf(k - 1, n + m, tot, n)
    return np.minimum(1.0, 2 * np.minimum(lo, hi))


def bh_any(p, q=0.05):
    """Má studie po Benjamini–Hochberg aspoň jeden objev? p: reps × m."""
    m = p.shape[1]
    ps = np.sort(p, axis=1)
    thr = q * np.arange(1, m + 1) / m
    return (ps <= thr).any(axis=1), (ps <= thr)[:, ::-1].argmax(axis=1)


def run(job):
    wi, ni = job
    W, N = WS[wi], NS[ni]
    fn = TMP + 'W%d_N%d.npz' % (W, N)
    if os.path.exists(fn):
        return fn
    init()
    rng = np.random.default_rng([SEED, W, N])
    t0 = time.time()
    res = {}
    orbs = {s: school_orbs(s) for s in SIM_SCHOOLS}
    yc = {s: np.load(TMP + 'yearcounts_%s.npy' % s) for s in SIM_SCHOOLS}
    hours_y = np.diff(YEAR_START).astype(float)
    E1 = {s: uniform_E(orbs[s], MAJOR)[:, :5].reshape(225) for s in SIM_SCHOOLS}
    E2 = {s: yc[s].sum(0).reshape(225) / hours_y.sum() for s in SIM_SCHOOLS}
    starts = rng.integers(1900, 2101 - W + 1, size=REPS)
    K = {s: np.zeros((REPS, 225), np.int64) for s in SIM_SCHOOLS}
    C = {s: np.zeros((REPS, 225), np.int64) for s in SIM_SCHOOLS}
    E3 = {s: np.zeros((REPS, 225)) for s in SIM_SCHOOLS}
    batch = max(1, 300_000 // (11 * N))
    for r0 in range(0, REPS, batch):
        r1 = min(REPS, r0 + batch)
        us, cs, st, sc = [], [], [], []
        for r in range(r0, r1):
            y0 = starts[r] - 1900
            a = YEAR_START[y0]; b = min(YEAR_START[y0 + W], H - 1)
            u = rng.uniform(a, b, size=N)
            us.append(u); st.append(np.full(N, r - r0))
            cu = shuffled(u, rng, 10)
            cs.append(cu); sc.append(np.full(len(cu), r - r0))
            for s in SIM_SCHOOLS:
                E3[s][r] = yc[s][y0:y0 + W].sum(0).reshape(225) / hours_y[y0:y0 + W].sum()
        u = np.concatenate(us); st = np.concatenate(st)
        cu = np.concatenate(cs); sc = np.concatenate(sc)
        for s in SIM_SCHOOLS:
            K[s][r0:r1] = counts_for(u, st, r1 - r0, orbs[s])
            C[s][r0:r1] = counts_for(cu, sc, r1 - r0, orbs[s])
    for s in SIM_SCHOOLS:
        k = K[s]
        P = {'K1': binom_ml(k, N, E1[s][None, :]),
             'K2': binom_ml(k, N, E2[s][None, :]),
             'K3': binom_ml(k, N, E3[s]),
             'K4': fisher_ml(k, N, C[s], 10 * N)}
        # Konzervativnější zdvojený chvost jen pro srovnání citlivosti na volbu testu.
        Pc = {'K1': binom_p(k, N, E1[s][None, :]), 'K2': binom_p(k, N, E2[s][None, :]),
              'K3': binom_p(k, N, E3[s]), 'K4': fisher_p(k, N, C[s], 10 * N)}
        for ctl in Pc:
            res['%s_%s_sig_central' % (s, ctl)] = (Pc[ctl] < ALPHA).mean(0)
        res['%s_E1' % s] = E1[s]; res['%s_E2' % s] = E2[s]
        P0 = {'K1': np.broadcast_to(E1[s][None, :], k.shape), 'K2': np.broadcast_to(E2[s][None, :], k.shape),
              'K3': E3[s], 'K4': C[s] / (10.0 * N)}
        for ctl in P:
            p = P[ctl]
            sig = p < ALPHA
            anyb, _ = bh_any(p)
            pobs = k / N
            with np.errstate(divide='ignore', invalid='ignore'):
                oe = pobs / P0[ctl]
            hh = 2 * np.arcsin(np.sqrt(pobs)) - 2 * np.arcsin(np.sqrt(P0[ctl]))
            res['%s_%s_sig' % (s, ctl)] = sig.mean(0)  # podíl FP po testech (225)
            res['%s_%s_anysig' % (s, ctl)] = sig.any(1).mean()
            res['%s_%s_anybh' % (s, ctl)] = anyb.mean()
            res['%s_%s_nsig_mean' % (s, ctl)] = sig.sum(1).mean()
            res['%s_%s_fp_oe_median' % (s, ctl)] = np.median(oe[sig]) if sig.any() else np.nan
            res['%s_%s_fp_abs_h_median' % (s, ctl)] = np.median(np.abs(hh[sig])) if sig.any() else np.nan
            res['%s_%s_fp_oe_over_median' % (s, ctl)] = np.median(oe[sig & (hh > 0)]) if (sig & (hh > 0)).any() else np.nan
            res['%s_%s_fp_oe_under_median' % (s, ctl)] = np.median(oe[sig & (hh < 0)]) if (sig & (hh < 0)).any() else np.nan
            res['%s_%s_fp_share_over' % (s, ctl)] = (sig & (hh > 0)).sum() / max(1, sig.sum())
            # O/E u falešných pozitiv po testech (medián), pro Tabulku 2
            med = np.full(225, np.nan)
            for j in np.where(sig.any(0))[0]:
                med[j] = np.median(oe[sig[:, j], j])
            res['%s_%s_fp_oe_by_test' % (s, ctl)] = med
        # Dosažitelná hladina pro K3 (průměr přes studie a testy) a K2.
        res['%s_K3_size' % s] = binom_size(N, E3[s]).mean(0)
        res['%s_K2_size' % s] = binom_size(N, E2[s])
        res['%s_K1_size' % s] = binom_size(N, E1[s])
    res['seconds'] = time.time() - t0
    np.savez(fn, **res)
    print('hotovo W=%d N=%d za %.0f s' % (W, N, res['seconds']), flush=True)
    return fn


if __name__ == '__main__':
    os.makedirs(TMP, exist_ok=True)
    init()
    for s in SIM_SCHOOLS:
        f = TMP + 'yearcounts_%s.npy' % s
        if not os.path.exists(f):
            t0 = time.time()
            np.save(f, year_counts(school_orbs(s)))
            print('roční počty', s, '%.0f s' % (time.time() - t0), flush=True)
    jobs = [(wi, ni) for ni in reversed(range(len(NS))) for wi in range(len(WS))]
    with Pool(NPROC) as pool:
        for fn in pool.imap_unordered(run, jobs):
            pass
    write_provenance('simulace', {'seed': SEED, 'reps': REPS, 'windows': WS, 'sizes': NS, 'schools': SIM_SCHOOLS})
