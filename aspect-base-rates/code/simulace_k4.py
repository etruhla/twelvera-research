"""Doplněk k simulaci (kap. 1.5.3): proč je kontrola K4 konzervativní a zda ji spraví jiný test.

Stejné virtuální studie jako v simulace.py (okno W let, N narození rovnoměrně, 225 testů,
Lillyho orby), tři varianty kontroly z promíchání složek data:

  K4   původní: kontrola 10·N promíchaná z vlastního vzorku, Fisherův přesný test
  K4i  nezávislá: kontrola 10·N promíchaná z druhého, nezávislého vzorku téhož okna,
       Fisherův přesný test (ověřuje domněnku, že za konzervativnost může závislost
       kontroly na vzorku)
  K4p  Monte Carlo test: M promíchaných kopií vlastního vzorku o velikosti N; p-hodnota je
       (1 + počet kopií, jejichž počet je od společného průměru aspoň tak daleko jako počet
       ve vzorku) / (M + 1); průměr je ze všech M + 1 počtů včetně pozorovaného

Použití: python3 simulace_k4.py [REPS] [PROCESY] [M]
"""
import sys, os, csv, time
import numpy as np
from multiprocessing import Pool
import simulace as S
from spolecne import *

REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 500
NPROC = int(sys.argv[2]) if len(sys.argv) > 2 else 4
M = int(sys.argv[3]) if len(sys.argv) > 3 else 199
JOBS = [(W, N) for N in (100, 300) for W in (10, 20, 40, 80, 200)]
SEED = 20261128


def run(job):
    W, N = job
    S.init()
    rng = np.random.default_rng([SEED, W, N])
    orbs = school_orbs('lilly')
    starts = rng.integers(1900, 2101 - W + 1, size=REPS)
    sig = {k: np.zeros((REPS, 225), bool) for k in ('K4', 'K4i', 'K4p')}
    t0 = time.time()
    for r in range(REPS):
        y0 = starts[r] - 1900
        a = S.YEAR_START[y0]; b = min(S.YEAR_START[y0 + W], S.H - 1)
        u = rng.uniform(a, b, size=N)
        u2 = rng.uniform(a, b, size=N)
        one = np.zeros(N, np.int64)
        k = S.counts_for(u, one, 1, orbs)[0]
        c = S.counts_for(S.shuffled(u, rng, 10), np.zeros(10 * N, np.int64), 1, orbs)[0]
        ci = S.counts_for(S.shuffled(u2, rng, 10), np.zeros(10 * N, np.int64), 1, orbs)[0]
        sig['K4'][r] = S.fisher_ml(k, N, c, 10 * N) < S.ALPHA
        sig['K4i'][r] = S.fisher_ml(k, N, ci, 10 * N) < S.ALPHA
        cm = S.counts_for(S.shuffled(u, rng, M), np.repeat(np.arange(M), N), M, orbs)  # M × 225
        # Střed se počítá ze všech M + 1 počtů včetně pozorovaného, aby test zacházel se vzorkem
        # stejně jako s kopiemi (Hemerik & Goeman, 2018).
        mu = (cm.sum(0) + k) / (M + 1.0)
        p = (1 + (np.abs(cm - mu) >= np.abs(k - mu) - 1e-9).sum(0)) / (M + 1.0)
        sig['K4p'][r] = p < S.ALPHA
    print('hotovo W=%d N=%d za %.0f s' % (W, N, time.time() - t0), flush=True)
    return W, N, {k: (v.mean(), v.any(1).mean()) for k, v in sig.items()}


if __name__ == '__main__':
    with Pool(NPROC) as pool:
        res = sorted(pool.map(run, JOBS))
    with open(OUT + 'simulace_k4.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['W', 'N', 'variant', 'fp_rate', 'share_studies_any_sig', 'reps', 'mc_copies'])
        for W, N, d in res:
            for k, (fp, anys) in d.items():
                w.writerow([W, N, k, '%.5f' % fp, '%.4f' % anys, REPS, M if k == 'K4p' else ''])
    write_provenance('simulace_k4', {'seed': SEED, 'reps': REPS, 'mc_copies': M, 'jobs': JOBS, 'school': 'lilly'})
