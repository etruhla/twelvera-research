"""Kapitola 1.5.4: dataset D3 — epizody pobytu v orbu (škola Lilly, hlavní
aspekty, všech 45 dvojic). Hranice se najdou na hodinové mřížce D2
a zpřesní bisekcí v enginu (Go režim `refine`, 7 kroků, chyba < 30 s).
Přesný průchod = průchod znaménkové odchylky (délka A − délka B) přes ±úhel
aspektu mezi dvěma hodinovými vzorky uvnitř epizody.

Omezení: epizoda kratší než hodina, která začne i skončí mezi dvěma vzorky,
se nezachytí; epizody useknuté začátkem nebo koncem D2 se vyřazují.

Výstupy: epizody_souhrn.csv (všechny dvojice × aspekty), epizody_vybrane.csv
(Tabulka 3), /tmp/.../d3_epizody.npz (D3).
"""
import os, subprocess, csv
import numpy as np
from spolecne import *

GO = os.environ.get('STUDIE_A_GO', DATA + 'zzstudya')
lon, spd = load_d2(mmap=False)
H = lon.shape[0]
unix0 = (D2_START - np.datetime64('1970-01-01T00:00:00', 's')).astype(np.int64)
orbs = school_orbs('lilly')

tasks = []
meta = []  # (pair, aspect, entry_hour_idx, exit_hour_idx, passes)
for i, (a, b) in enumerate(PAIRS):
    d = (lon[:, a] - lon[:, b] + 180.0) % 360.0 - 180.0  # znaménková odchylka
    s = np.abs(d)
    for k in MAJOR:
        A = ANG[k]
        ins = np.abs(s - A) <= orbs[i, k]
        tr = np.flatnonzero(ins[1:] != ins[:-1])  # přechod mezi h a h+1
        if len(tr) == 0:
            continue
        entries = tr[~ins[tr]]; exits = tr[ins[tr]]
        if len(exits) and len(entries) and exits[0] < entries[0]:
            exits = exits[1:]  # useknutá na začátku
        m = min(len(entries), len(exits))
        entries, exits = entries[:m], exits[:m]
        # průchody přesným úhlem: g = d ∓ A přes nulu, bez skoku přes ±180
        targets = [A] if A in (0, 180) else [A, -A]
        cross = np.zeros(H - 1, bool)
        for T in targets:
            g = (d - T + 180.0) % 360.0 - 180.0
            cross |= (np.sign(g[1:]) != np.sign(g[:-1])) & (np.abs(g[1:] - g[:-1]) < 90)
        cc = np.concatenate([[0], np.cumsum(cross)])
        for e0, e1 in zip(entries, exits):
            passes = cc[e1 + 1] - cc[e0]
            side = 0 if A in (0, 180) else int(np.sign(d[e0 + 1]))
            meta.append((i, k, e0, e1, passes, side))
            tasks.append((unix0 + 3600.0 * e0, a, b, A, orbs[i, k], 0.0))
            tasks.append((unix0 + 3600.0 * e1, a, b, A, orbs[i, k], 1.0))
meta = np.array(meta, np.int64)
tasks = np.array(tasks, '<f8')
print('epizod', len(meta), 'úloh bisekce', len(tasks), flush=True)
tasks.tofile(DATA + 'd3_tasks.bin')
if not (os.path.exists(DATA + 'd3_refined.bin') and os.path.getsize(DATA + 'd3_refined.bin') == 8 * len(tasks)):
    subprocess.run([GO, 'refine', DATA + 'd3_tasks.bin', DATA + 'd3_refined.bin'], check=True)
ref = np.fromfile(DATA + 'd3_refined.bin', '<f8').reshape(-1, 2)
dur_days = (ref[:, 1] - ref[:, 0]) / 86400.0
np.savez_compressed(DATA + 'd3_epizody.npz', pair=meta[:, 0], aspect=meta[:, 1], entry_unix=ref[:, 0],
                    exit_unix=ref[:, 1], duration_days=dur_days, exact_passes=meta[:, 4], side=meta[:, 5])

# U pomalých dvojic smyčka retrográdnosti rozseká jeden pobyt u hranice orbu
# na řadu krátkých vstupů a výstupů. Proto i „sloučená“ varianta: spojí se
# po sobě jdoucí epizody na stejné straně (+A / −A) oddělené mezerou kratší
# než min(1 rok, polovina střední synodické periody dvojice). Dvojice se
# Sluncem nebo Lunou se nespojují: jejich úhel se mění monotónně (Slunce
# je vždy rychlejší než Mars a vnější planety, Luna je rychlejší než vše),
# takže smyčky nevznikají. Práh je heuristika, ne doktrína.
MEAN_SPEED = spd.mean(0)


def merge_gap_days(i):
    a, b = PAIRS[i]
    if 0 in (a, b) or 1 in (a, b):
        return 0.0
    rel = abs(MEAN_SPEED[a] - MEAN_SPEED[b])
    psyn = np.inf if rel < 1e-3 else 360.0 / rel
    return min(365.25, psyn / 2)


def merged(entry, exit_, passes, side, gap):
    o = np.argsort(entry)
    e0, e1, p, sd = entry[o], exit_[o], passes[o], side[o]
    out = []
    cs, ce, cp, cside = e0[0], e1[0], p[0], sd[0]
    for a, b, q, x in zip(e0[1:], e1[1:], p[1:], sd[1:]):
        if x == cside and (a - ce) / 86400.0 < gap:
            ce, cp = max(ce, b), cp + q
        else:
            out.append((cs, ce, cp)); cs, ce, cp, cside = a, b, q, x
    out.append((cs, ce, cp))
    o = np.array(out)
    return (o[:, 1] - o[:, 0]) / 86400.0, o[:, 2]


hdr = ['pair', 'aspect', 'orb_deg', 'episodes', 'median_days', 'p90_days', 'min_days', 'max_days',
       'share_0_passes', 'share_1_pass', 'share_2_passes', 'share_3plus_passes', 'mean_passes',
       'merge_gap_days', 'merged_episodes', 'merged_median_days', 'merged_p90_days', 'merged_share_1_pass', 'merged_share_3plus_passes',
       'merged_mean_passes']
rows = []
for i in range(45):
    for k in MAJOR:
        m = (meta[:, 0] == i) & (meta[:, 1] == k)
        if not m.any():
            rows.append([PAIR_NAMES[i], ASP[k], '%g' % orbs[i, k], 0] + [''] * 16)
            continue
        x = dur_days[m]; p = meta[m, 4]
        rows.append([PAIR_NAMES[i], ASP[k], '%g' % orbs[i, k], m.sum(), '%.4f' % np.median(x), '%.4f' % np.percentile(x, 90),
                     '%.4f' % x.min(), '%.4f' % x.max(), '%.3f' % (p == 0).mean(), '%.3f' % (p == 1).mean(),
                     '%.3f' % (p == 2).mean(), '%.3f' % (p >= 3).mean(), '%.3f' % p.mean()])
        g = merge_gap_days(i)
        md, mp = merged(ref[m, 0], ref[m, 1], p, meta[m, 5], g)
        rows[-1] += ['%.1f' % g, len(md), '%.4f' % np.median(md), '%.4f' % np.percentile(md, 90), '%.3f' % (mp == 1).mean(),
                     '%.3f' % (mp >= 3).mean(), '%.3f' % mp.mean()]
with open(OUT + 'epizody_souhrn.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
sel = ['SUN-MOON', 'MOON-MARS', 'SUN-MERCURY', 'SUN-MARS', 'VENUS-MARS', 'SUN-JUPITER', 'SUN-SATURN',
       'MARS-SATURN', 'JUPITER-SATURN', 'SATURN-URANUS', 'URANUS-PLUTO', 'NEPTUNE-PLUTO']
with open(OUT + 'epizody_vybrane.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(hdr)
    for r in rows:
        if r[0] in sel and r[1] in ('CONJUNCTION', 'SQUARE', 'SEXTILE') and r[3]:
            w.writerow(r)
# Kontrola přesnosti zpřesnění: hranice musí ležet v hodině, ze které vyšla.
off = ref - tasks[:, 0].reshape(-1, 2)
print('zpřesnění mimo hodinu:', ((off < 0) | (off > 3600)).sum())
write_provenance('epizody', {'school': 'lilly', 'aspects': 'major', 'bisection_steps': 7, 'merge_rule': 'same side, gap < min(365.25 d, P_syn/2), not for Sun/Moon pairs'})
