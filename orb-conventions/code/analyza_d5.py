"""Článek B, analýza 2.5.4 (RQ4, H4): tranzity k radixu v čase.

  python3 -I analyza_d5.py d4-polohy.csv.gz d5-obloha-2027-10m.csv.gz výstupní_složka/

D5 = 50 horoskopů z D4 (id 0–49, D4 je už náhodně zamíchaný) × rok 2027.
Obloha se počítá jednou v kroku 10 minut; hodinová řada zadání (8760 bodů na
horoskop, 438 000 celkem) je každý šestý vzorek téže řady, takže obě
rozlišení porovnávají stejnou funkci.

Orb tranzitu je dnešní tranzitní orb enginu (astro.PtolemaicAspects.TransitOrb:
3°, sextil 2°), tedy stejný jako v grafu vývoje (docs/astrologicky-vyvoj.md 2.3).
Tranzitující tělesa: 10; radix: 10 těles + ASC + MC, tj. 120 dvojic.
"""
import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np

D4, SKY = sys.argv[1], sys.argv[2]
OUT = Path(sys.argv[3] if len(sys.argv) > 3 else ".")
BODIES = ["SUN", "MOON", "MERCURY", "VENUS", "MARS", "JUPITER", "SATURN", "URANUS", "NEPTUNE", "PLUTO"]
NATAL = BODIES + ["ASC", "MC"]
ANG = np.array([0.0, 60.0, 90.0, 120.0, 180.0])
ASP = ["CONJUNCTION", "SEXTILE", "SQUARE", "TRINE", "OPPOSITION"]
TORB = np.array([3.0, 2.0, 3.0, 3.0, 3.0])
NCH = 50
SUB = 6  # 6 × 10 min = 1 h


def rd(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return list(csv.DictReader(f))


d4 = rd(D4)[:NCH]
sky = rd(SKY)
T = len(sky)
utc = np.array([np.datetime64(r["utc"].replace("Z", "")) for r in sky])
tlon = np.stack([np.array([float(r[f"{b}_lon_deg"]) for r in sky]) for b in BODIES])  # 10 x T
tspd = np.stack([np.array([float(r[f"{b}_speed_deg_per_day"]) for r in sky]) for b in BODIES])
nlon = np.array([[float(r[f"{p}_lon_deg"]) for p in NATAL] for r in d4])  # NCH x 12


def dev(c):
    """d(t) a index nejbližšího aspektu pro horoskop c: (10*12) x T."""
    x = np.abs(tlon[:, None, :] - nlon[c][None, :, None]) % 360.0
    s = np.where(x > 180, 360 - x, x).reshape(-1, T)
    dv = np.abs(s[:, :, None] - ANG[None, None, :])
    ai = dv.argmin(2)
    return dv.min(2), ai


def models(d, ai):
    o = TORB[ai]
    inn = d <= o
    x = d / o
    return {
        "binary": inn.astype(float),
        "kernel_orb_scaled": np.where(inn, (1 - x ** 2) ** 2, 0.0),
        "linear_orb_scaled": np.where(inn, 1 - x, 0.0),
        "gauss_sigma_half_orb_cut": np.where(inn, np.exp(-2 * x ** 2), 0.0),
        "kernel_fixed_w6_cut": np.where(inn, (1 - (d / 6.0) ** 2) ** 2, 0.0),
    }


MODELS = ["binary", "kernel_orb_scaled", "linear_orb_scaled", "gauss_sigma_half_orb_cut", "kernel_fixed_w6_cut"]
acc = {m: {r: {"jumps": 0, "maxd1": 0.0, "maxd2": 0.0, "sizes": {}} for r in ("1h", "10m")} for m in MODELS}
per_chart_jumps = {m: [] for m in MODELS}
# Luna se pohybuje ~0,5° za hodinu, takže v hodinovém kroku dá i hladká
# funkce velký rozdíl sousedních vzorků. Kontrola bez tranzitující Luny.
NOMOON = np.array([b != "MOON" for b in BODIES for _ in NATAL])
nomoon = {m: {"jumps_1h": 0, "maxd1_1h": 0.0} for m in MODELS}

# Stanice tranzitujících těles: změna směru pohybu po délce. Rychlost
# z CSV nestačí, u Urana a Pluta se kolem stanice zaokrouhlí na 0,000000
# a znaménko zmizí; rozdíl rozbalené délky mezi vzorky takový problém nemá.
stations = []
for i, b in enumerate(BODIES):
    dl = np.diff(np.unwrap(np.radians(tlon[i])))
    sg = np.sign(dl)
    nz = np.nonzero(sg)[0]
    for a_, b_ in zip(nz[:-1], nz[1:]):
        if sg[a_] * sg[b_] < 0:
            j = int((a_ + b_) // 2 + 1)
            stations.append({"body": b, "idx": j, "utc": str(utc[j]) + "Z",
                             "kind": "retrograde" if sg[a_] > 0 else "direct"})

events = []
W3 = 3 * 24 * 6  # ±3 dny v 10min vzorcích
W60 = 60 * 24 * 6
for c in range(NCH):
    d, ai = dev(c)
    M = models(d, ai)
    for m in MODELS:
        S = M[m].sum(0)
        for res, step in (("1h", SUB), ("10m", 1)):
            s = S[::step]
            d1 = np.abs(np.diff(s))
            d2 = np.abs(np.diff(s, 2))
            a = acc[m][res]
            a["jumps"] += int((d1 > 0.5).sum())
            a["maxd1"] = max(a["maxd1"], float(d1.max()))
            a["maxd2"] = max(a["maxd2"], float(d2.max()))
            if m == "binary":
                vals, cnt = np.unique(np.round(d1[d1 > 0.5]).astype(int), return_counts=True)
                for v, n in zip(vals, cnt):
                    a["sizes"][int(v)] = a["sizes"].get(int(v), 0) + int(n)
            if res == "1h":
                per_chart_jumps[m].append(int((d1 > 0.5).sum()))
        e1 = np.abs(np.diff(M[m][NOMOON].sum(0)[::SUB]))
        nomoon[m]["jumps_1h"] += int((e1 > 0.5).sum())
        nomoon[m]["maxd1_1h"] = max(nomoon[m]["maxd1_1h"], float(e1.max()))
    for st in stations:
        bi = BODIES.index(st["body"])
        j = st["idx"]
        if j - W3 < 0 or j + W3 >= T:
            continue
        for p in range(len(NATAL)):
            row = bi * len(NATAL) + p
            dd = d[row]
            o = TORB[ai[row, j]]
            if dd[j] > o:
                continue
            lo, hi = max(0, j - W60), min(T, j + W60)
            seg = (dd[lo:hi] <= TORB[ai[row, lo:hi]]).astype(int)
            kind = "near_miss_min" if (dd[j - W3] > dd[j] and dd[j + W3] > dd[j]) else (
                "local_max" if (dd[j - W3] < dd[j] and dd[j + W3] < dd[j]) else "other")
            ex = bool((dd[lo:hi] < 0.05).any())
            events.append({"chart": c, "transit_body": st["body"], "natal_point": NATAL[p],
                           "aspect": ASP[ai[row, j]], "station_utc": st["utc"], "station_kind": st["kind"],
                           "d_at_station_deg": round(float(dd[j]), 4), "orb_deg": float(o), "stationary_type": kind,
                           "exact_within_60d": ex,
                           "binary_value_at_station": 1,
                           "kernel_value_at_station": round(float((1 - (dd[j] / o) ** 2) ** 2), 4),
                           "binary_switches_within_60d": int(np.abs(np.diff(seg)).sum())})

# Výběr pro obrázek: blízké minimum bez přesnosti u pomalejšího tělesa,
# s odchylkou kolem 1°, aby byl vrchol spojité křivky zřetelně pod 1.
cand = [e for e in events if e["stationary_type"] == "near_miss_min" and not e["exact_within_60d"]
        and e["transit_body"] in ("MARS", "JUPITER", "SATURN") and 0.7 <= e["d_at_station_deg"] <= 2.0]
pref = {"JUPITER": 0, "SATURN": 1, "MARS": 2}
cand.sort(key=lambda e: (pref[e["transit_body"]], abs(e["d_at_station_deg"] - 1.2), e["chart"]))
sel = cand[0]
c = sel["chart"]
d, ai = dev(c)
M = models(d, ai)
slow = np.array([BODIES.index(b) >= 4 for b in BODIES for _ in NATAL])  # Mars..Pluto
row = BODIES.index(sel["transit_body"]) * len(NATAL) + NATAL.index(sel["natal_point"])
with open(OUT / "d5_vybrany_horoskop.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["utc", "S_binary_all", "S_kernel_all", "S_binary_mars_to_pluto", "S_kernel_mars_to_pluto",
                "station_pair_deviation_deg", "station_pair_binary", "station_pair_kernel"])
    for t in range(0, T, SUB):
        w.writerow([str(utc[t]) + "Z", int(M["binary"][:, t].sum()), f"{M['kernel_orb_scaled'][:, t].sum():.5f}",
                    int(M["binary"][slow, t].sum()), f"{M['kernel_orb_scaled'][slow, t].sum():.5f}",
                    f"{d[row, t]:.5f}", int(M["binary"][row, t]), f"{M['kernel_orb_scaled'][row, t]:.5f}"])

summary = {"n_charts": NCH, "n_samples_10m_per_chart": T, "n_samples_1h_per_chart": len(range(0, T, SUB)),
           "n_points_1h_total": NCH * len(range(0, T, SUB)), "pairs_per_chart": 120,
           "transit_orb": "3 deg (sextile 2 deg), engine TransitOrb",
           "models": {}, "stations_2027": [{k: v for k, v in s.items() if k != "idx"} for s in stations],
           "figure_event": sel}
for m in MODELS:
    a1, a10 = acc[m]["1h"], acc[m]["10m"]
    pc = np.array(per_chart_jumps[m])
    summary["models"][m] = {
        "jumps_gt_0.5_1h_total": a1["jumps"], "jumps_gt_0.5_1h_per_chart_year_mean": float(pc.mean()),
        "jumps_gt_0.5_1h_per_chart_min_max": [int(pc.min()), int(pc.max())],
        "jumps_gt_0.5_10m_total": a10["jumps"],
        "max_abs_dS_1h": a1["maxd1"], "max_abs_dS_10m": a10["maxd1"],
        "ratio_max_dS_1h_over_10m": a1["maxd1"] / a10["maxd1"] if a10["maxd1"] else None,
        "max_abs_d2S_1h": a1["maxd2"], "max_abs_d2S_10m": a10["maxd2"],
        "ratio_max_d2S_1h_over_10m": a1["maxd2"] / a10["maxd2"] if a10["maxd2"] else None,
        "max_slope_per_hour_from_10m": a10["maxd1"] * 6,
        "without_transiting_moon_jumps_gt_0.5_1h_total": nomoon[m]["jumps_1h"],
        "without_transiting_moon_max_abs_dS_1h": nomoon[m]["maxd1_1h"],
    }
    if m == "binary":
        summary["models"][m]["jump_size_counts_1h"] = acc[m]["1h"]["sizes"]
        summary["models"][m]["jump_size_counts_10m"] = acc[m]["10m"]["sizes"]
nm = [e for e in events if e["stationary_type"] == "near_miss_min"]
nm_noexact = [e for e in nm if not e["exact_within_60d"]]
summary["station_events"] = {
    "pairs_in_orb_at_station": len(events),
    "near_miss_min": len(nm), "near_miss_min_without_exact_60d": len(nm_noexact),
    "local_max": sum(e["stationary_type"] == "local_max" for e in events),
    "kernel_value_at_station_near_miss_noexact_mean": float(np.mean([e["kernel_value_at_station"] for e in nm_noexact])) if nm_noexact else None,
    "kernel_value_at_station_near_miss_noexact_min_max": [min(e["kernel_value_at_station"] for e in nm_noexact),
                                                          max(e["kernel_value_at_station"] for e in nm_noexact)] if nm_noexact else None,
    "binary_switches_within_60d_counts": {str(k): sum(e["binary_switches_within_60d"] == k for e in events)
                                          for k in sorted({e["binary_switches_within_60d"] for e in events})},
}
with open(OUT / "d5_souhrn.json", "w") as f:
    json.dump(summary, f, indent=1)
with open(OUT / "d5_stanice_udalosti.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(events[0]))
    w.writeheader()
    w.writerows(events)
print(json.dumps({k: v for k, v in summary.items() if k != "stations_2027"}, indent=1))
