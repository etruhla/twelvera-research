"""Článek B, analýzy 2.5.1–2.5.3 nad D4 (20 000 syntetických narození).

  python3 -I analyza_d4.py d4-polohy.csv.gz výstupní_složka/

Čte polohy z Go programu (studieb.go.txt), nic nepočítá z efemeridy znovu.
Všechny orbové konvence, míry shody a modely síly jsou tady, aby šly
přepočítat bez privátního enginu (zadání 0.3).
"""
import csv
import gzip
import io
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

SRC = sys.argv[1]
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
OUT.mkdir(parents=True, exist_ok=True)

BODIES = ["SUN", "MOON", "MERCURY", "VENUS", "MARS", "JUPITER", "SATURN", "URANUS", "NEPTUNE", "PLUTO"]
AXES = ["ASC", "MC"]
FAST = set(BODIES[:5])  # Slunce..Mars podle zadání 2.5.1
TRAD = set(BODIES[:7])
ANG = np.array([0.0, 60.0, 90.0, 120.0, 180.0])
ASP = ["CONJUNCTION", "SEXTILE", "SQUARE", "TRINE", "OPPOSITION"]

# Lilly, Christian Astrology (1647), s. 107, poloviny orbů; moderní planety
# a osy jsou konvence enginu (astro.Moiety), stejně jako strop 6° pro dvojice
# mimo sedm tradičních těles (astro.UntraditionalOrbCap). Kopie, ne import,
# aby skript běžel bez monorepa.
MOIETY = {"SUN": 8.5, "MOON": 6.25, "MERCURY": 3.5, "VENUS": 4.0, "MARS": 3.75, "JUPITER": 6.0,
          "SATURN": 5.0, "URANUS": 2.5, "NEPTUNE": 2.5, "PLUTO": 2.5, "ASC": 5.0, "MC": 5.0}
CAP = 6.0

# --- data ------------------------------------------------------------------
op = gzip.open if SRC.endswith(".gz") else open
with op(SRC, "rt", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
N = len(rows)
lon = {b: np.array([float(r[f"{b}_lon_deg"]) for r in rows]) for b in BODIES + AXES}
replacements = int(sum(int(r["replacements"]) for r in rows))

PAIRS_B = list(itertools.combinations(BODIES, 2))  # 45
PAIRS_A = [(b, a) for b in BODIES for a in AXES]  # 20; ASC–MC vynecháno jako v enginu
PAIRS = PAIRS_B + PAIRS_A
NB = len(PAIRS_B)


def sep(a, b):
    x = np.abs(lon[a] - lon[b]) % 360.0
    return np.where(x > 180.0, 360.0 - x, x)


SEP = np.stack([sep(a, b) for a, b in PAIRS])  # P x N
DEV = np.abs(SEP[:, :, None] - ANG[None, None, :])
ASPI = DEV.argmin(2)  # nejbližší aspekt; při orbech < 15° je jednoznačný
D = DEV.min(2)  # P x N, odchylka od nejbližšího přesného aspektu (°)


def ptype(p):
    a, b = p
    if b in AXES:
        return "axis"
    fa, fb = a in FAST, b in FAST
    return "fast-fast" if fa and fb else ("slow-slow" if not fa and not fb else "fast-slow")


PTYPE = np.array([ptype(p) for p in PAIRS])
LUM = np.array([("SUN" in p or "MOON" in p) for p in PAIRS])


def lilly_orb(a, b):
    o = MOIETY[a] + MOIETY[b]
    return o if (a in TRAD and b in TRAD) else min(o, CAP)


# Orb jako matice dvojice x aspekt.
def conv_matrix(kind, x=None):
    M = np.zeros((len(PAIRS), 5))
    for i, (a, b) in enumerate(PAIRS):
        if kind == "L":
            M[i, :] = lilly_orb(a, b)
        elif kind == "F":
            M[i, :] = x
        elif kind == "FAS":
            # Doporučení Faculty of Astrological Studies, jak ho uvádí Tarvainen (2020, Correlation 32(2), s. 59)
            # s odkazem na Tompkins (1989, s. 66): hlavní aspekty 8°, sextil 4°, se Sluncem nebo Lunou +2°.
            # Přidáno až po rešerši (28. 11. 2026), není v původním plánu.
            M[i, :] = [8, 4, 8, 8, 8]
            if a in ("SUN", "MOON") or b in ("SUN", "MOON"):
                M[i, :] += 2
        elif kind in ("AD", "AD+L"):
            # Ilustrativní orby podle aspektu (zadání 2.4), bez připsání škole.
            M[i, :] = [8, 5, 7, 7, 8]
            if kind == "AD+L" and (a in ("SUN", "MOON") or b in ("SUN", "MOON")):
                M[i, :] += 2  # „světla mají větší orb", jednou i u dvojice Slunce–Luna
    return M


CONVS = {"L": conv_matrix("L")}
for o in (10, 8, 6, 4, 2):
    CONVS[f"F{o}"] = conv_matrix("F", o)
CONVS["AD"] = conv_matrix("AD")
CONVS["AD+L"] = conv_matrix("AD+L")
CONVS["FAS"] = conv_matrix("FAS")
SWEEP = [1.0 + 0.5 * k for k in range(23)]  # 1..12


def orbs_for(M):
    return np.take_along_axis(M, ASPI, axis=1)  # P x N


ORB = {k: orbs_for(M) for k, M in CONVS.items()}
IN = {k: D <= O for k, O in ORB.items()}

SUBSETS = {"no_axes": slice(0, NB), "with_axes": slice(0, len(PAIRS))}


# --- míry -------------------------------------------------------------------
def jacc(a, b):
    i = (a & b).sum(0)
    u = (a | b).sum(0)
    return np.where(u > 0, i / np.maximum(u, 1), 1.0)


def wjacc(a, b):
    mn = np.minimum(a, b).sum(0)
    mx = np.maximum(a, b).sum(0)
    return np.where(mx > 0, mn / np.maximum(mx, 1e-300), 1.0)


def spearman_cols(a, b):
    """Spearman po sloupcích (horoskopech); konstantní vektor dá NaN."""
    ra = stats.rankdata(a, axis=0)
    rb = stats.rankdata(b, axis=0)
    ra = ra - ra.mean(0)
    rb = rb - rb.mean(0)
    den = np.sqrt((ra ** 2).sum(0) * (rb ** 2).sum(0))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, (ra * rb).sum(0) / den, np.nan)


def ci_mean(x):
    x = x[~np.isnan(x)]
    m = x.mean()
    se = x.std(ddof=1) / np.sqrt(len(x))
    return m, x.std(ddof=1), m - 1.96 * se, m + 1.96 * se, len(x)


def wilson(k, n):
    p = k / n
    z = 1.96
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


R = {"N": N, "replacements": replacements, "pairs_no_axes": NB, "pairs_with_axes": len(PAIRS)}

# 1) Počty aspektů
counts = []
for sub, sl in SUBSETS.items():
    for k, m in IN.items():
        c = m[sl].sum(0)
        counts.append([sub, k, f"{c.mean():.3f}", f"{c.std(ddof=1):.3f}", int(c.min()), int(np.median(c)), int(c.max())])
with open(OUT / "pocty_aspektu.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["subset", "convention", "mean_aspects", "sd", "min", "median", "max"])
    w.writerows(counts)

# 2) Matice shody 2.5.1
names = list(CONVS)
mat_rows = []
MAT = {}
for sub, sl in SUBSETS.items():
    J = np.zeros((len(names), len(names)))
    for i, a in enumerate(names):
        for j, b in enumerate(names):
            ja = jacc(IN[a][sl], IN[b][sl])
            dc = IN[a][sl].sum(0).astype(int) - IN[b][sl].sum(0).astype(int)
            J[i, j] = ja.mean()
            if i < j:
                mat_rows.append([sub, a, b, f"{ja.mean():.4f}", f"{ja.std(ddof=1):.4f}",
                                 f"{100 * (ja == 1).mean():.2f}", f"{dc.mean():.3f}", f"{np.abs(dc).mean():.3f}"])
    MAT[sub] = J
with open(OUT / "matice_shody.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["subset", "convention_a", "convention_b", "mean_jaccard", "sd_jaccard",
                "pct_identical_sets", "mean_count_diff_a_minus_b", "mean_abs_count_diff"])
    w.writerows(mat_rows)

# 3) Sweep 1–12° (shoda vs. rozdíl orbů)
sweep_rows = []
for sub, sl in SUBSETS.items():
    Ds = D[sl]
    INS = {o: Ds <= o for o in SWEEP}
    for o1 in SWEEP:
        for o2 in SWEEP:
            if o2 <= o1:
                continue
            ja = jacc(INS[o1], INS[o2])
            sweep_rows.append([sub, o1, o2, o2 - o1, f"{ja.mean():.4f}", f"{100 * (ja == 1).mean():.2f}"])
with open(OUT / "sweep_shoda.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["subset", "orb_low_deg", "orb_high_deg", "orb_diff_deg", "mean_jaccard", "pct_identical_sets"])
    w.writerows(sweep_rows)

# 4) Rozpad podle typu dvojice
KEYPAIRS = [("L", "F8"), ("L", "F6"), ("AD", "L"), ("AD+L", "L"), ("AD", "F8"), ("F8", "F6"), ("FAS", "L"), ("FAS", "F8")]
br_rows = []
groups = {"fast-fast": PTYPE == "fast-fast", "fast-slow": PTYPE == "fast-slow",
          "slow-slow": PTYPE == "slow-slow", "axis": PTYPE == "axis",
          "luminary (body-body)": LUM & (PTYPE != "axis"),
          "non-luminary (body-body)": ~LUM & (PTYPE != "axis")}
for a, b in KEYPAIRS:
    A, B = IN[a], IN[b]
    xor_all = (A ^ B).sum()
    xor_nb = (A[:NB] ^ B[:NB]).sum()
    for g, msk in groups.items():
        inter = (A[msk] & B[msk]).sum()
        uni = (A[msk] | B[msk]).sum()
        xor = (A[msk] ^ B[msk]).sum()
        br_rows.append([a, b, g, int(msk.sum()), f"{inter / uni:.4f}",
                        f"{xor / (msk.sum() * N):.4f}",
                        f"{100 * xor / xor_all:.2f}",
                        f"{100 * xor / xor_nb:.2f}" if g not in ("axis",) else ""])
with open(OUT / "rozpad_typ_dvojice.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["convention_a", "convention_b", "pair_group", "n_pairs", "pooled_jaccard",
                "disagreements_per_pair_per_chart", "pct_of_all_disagreements_with_axes",
                "pct_of_body_body_disagreements"])
    w.writerows(br_rows)


# 5) Top 1 a top 3 podle relativní těsnosti d/orb
def ranks(k, sl):
    rel = np.where(IN[k][sl], D[sl] / ORB[k][sl], np.inf)
    order = np.argsort(rel, axis=0, kind="stable")
    nasp = IN[k][sl].sum(0)
    return order, nasp


top_rows = []
TOP = {}
for sub, sl in SUBSETS.items():
    for a, b in itertools.combinations(names, 2):
        oa, na = ranks(a, sl)
        ob, nb = ranks(b, sl)
        ok1 = (na >= 1) & (nb >= 1)
        same1 = (oa[0] == ob[0])[ok1]
        ok3 = (na >= 3) & (nb >= 3)
        t3a = oa[:3, ok3]
        t3b = ob[:3, ok3]
        ov = np.array([len(set(t3a[:, i]) & set(t3b[:, i])) for i in range(t3a.shape[1])]) / 3.0
        k1 = int(same1.sum())
        lo, hi = wilson(k1, len(same1))
        top_rows.append([sub, a, b, len(same1), f"{100 * same1.mean():.2f}", f"{100 * lo:.2f}", f"{100 * hi:.2f}",
                         int(ok3.sum()), f"{ov.mean():.4f}", f"{100 * (ov == 1).mean():.2f}"])
        TOP[(sub, a, b)] = (k1, len(same1), ov.mean())
with open(OUT / "top_aspekty.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["subset", "convention_a", "convention_b", "n_charts_top1", "pct_same_top1", "ci95_low", "ci95_high",
                "n_charts_top3", "mean_top3_overlap", "pct_identical_top3_set"])
    w.writerows(top_rows)


# 6) Modely síly
def strength(model, k, sl):
    d = D[sl]
    o = ORB[k][sl]
    inn = d <= o
    if model == "binary":
        return inn.astype(float)
    if model == "kernel_orb_scaled":
        return np.where(inn, (1 - (d / o) ** 2) ** 2, 0.0)
    if model.startswith("kernel_fixed_w"):
        wdt = float(model.rsplit("w", 1)[1])
        return np.where(d <= np.minimum(o, wdt), (1 - (d / wdt) ** 2) ** 2, 0.0)
    if model == "linear_orb_scaled":
        return np.where(inn, 1 - d / o, 0.0)
    if model == "gauss_sigma_half_orb":
        s = o / 2
        return np.where(inn, np.exp(-d ** 2 / (2 * s ** 2)), 0.0)
    if model == "gauss_sigma_3_fixed":
        return np.where(inn, np.exp(-d ** 2 / 18.0), 0.0)
    raise ValueError(model)


MODELS = ["binary", "kernel_orb_scaled", "kernel_fixed_w6", "kernel_fixed_w8", "kernel_fixed_w10",
          "linear_orb_scaled", "gauss_sigma_half_orb", "gauss_sigma_3_fixed"]
TAB1 = [("L", "F8"), ("F8", "F6"), ("AD", "L"), ("L", "F6"), ("AD+L", "L"), ("L", "F10"), ("FAS", "L"), ("FAS", "F8")]
mod_rows = []
WJ = {}
for sub, sl in SUBSETS.items():
    for a, b in TAB1:
        for m in MODELS:
            sa, sb = strength(m, a, sl), strength(m, b, sl)
            wj = wjacc(sa, sb)
            rho = spearman_cols(sa, sb)
            WJ[(sub, a, b, m)] = wj
            mw, sw, lw, hw, _ = ci_mean(wj)
            mr, sr, lr, hr, nr = ci_mean(rho)
            mod_rows.append([sub, a, b, m, f"{mw:.4f}", f"{sw:.4f}", f"{lw:.4f}", f"{hw:.4f}",
                             f"{mr:.4f}", f"{sr:.4f}", nr])
with open(OUT / "modely_sily.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["subset", "convention_a", "convention_b", "model", "mean_weighted_jaccard", "sd", "ci95_low",
                "ci95_high", "mean_spearman", "sd_spearman", "n_charts_spearman_defined"])
    w.writerows(mod_rows)

# 7) Hypotézy
H = {}
for sub in SUBSETS:
    sl = SUBSETS[sub]
    jb = jacc(IN["L"][sl], IN["F8"][sl])
    t = stats.ttest_1samp(jb, 0.8, alternative="less")
    m, sd, lo, hi, n = ci_mean(jb)
    H[f"H1_{sub}"] = {"mean_jaccard_L_F8": m, "sd": sd, "ci95": [lo, hi], "n": n, "t": float(t.statistic),
                      "p_one_sided_lt_0.8": float(t.pvalue), "cohen_d_vs_0.8": (m - 0.8) / sd,
                      "holds": bool(hi < 0.8)}
    for b in ("F8", "F6", "F10"):
        k1, n1, ov = TOP[(sub, "L", b)]
        lo, hi = wilson(k1, n1)
        bt = stats.binomtest(k1, n1, 0.9, alternative="less")
        H[f"H2_{sub}_L_vs_{b}"] = {"pct_same_top1": 100 * k1 / n1, "ci95": [100 * lo, 100 * hi], "n": n1,
                                   "p_binom_lt_0.9": float(bt.pvalue), "mean_top3_overlap": ov,
                                   "holds": bool(hi < 0.9)}
    for a, b in TAB1:
        jbin = WJ[(sub, a, b, "binary")]
        for m in MODELS[1:]:
            dd = WJ[(sub, a, b, m)] - jbin
            md, sdd, lo, hi, n = ci_mean(dd)
            tt = stats.ttest_rel(WJ[(sub, a, b, m)], jbin)
            H[f"H3_{sub}_{a}_vs_{b}_{m}"] = {"diff_vs_binary": md, "sd": sdd, "ci95": [lo, hi],
                                             "cohen_dz": md / sdd if sdd > 0 else None,
                                             "p_paired_t": float(tt.pvalue)}
    # Pilotní kontrola: L vs F8 bez os, binární a jádrový Jaccard.
    if sub == "no_axes":
        H["pilot_check"] = {
            "jaccard_L_F8": float(jb.mean()), "pilot": 0.742,
            "weighted_kernel_L_F8": float(WJ[(sub, "L", "F8", "kernel_orb_scaled")].mean()), "pilot_w": 0.734,
            "within_0.01": bool(abs(jb.mean() - 0.742) <= 0.01 and abs(WJ[(sub, "L", "F8", "kernel_orb_scaled")].mean() - 0.734) <= 0.01)}

with open(OUT / "hypotezy_d4.json", "w") as f:
    json.dump(H, f, indent=1, default=float)
for sub, J in MAT.items():
    with open(OUT / f"matice_jaccard_{sub}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["convention"] + names)
        for n_, row in zip(names, J):
            w.writerow([n_] + [f"{v:.4f}" for v in row])
print(json.dumps(R))
print("pilot", json.dumps(H["pilot_check"]))
